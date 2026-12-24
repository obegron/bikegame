"""Bakes a postcard level into game/levels/<id>/.

    uv run --with numpy --with scipy --with pillow worldgen/bake.py [level ...]

Order: solve road heights -> flatten lots -> carve terrain -> street furniture ->
planting -> water edges and bridges -> navigation graph -> painted map.
Fails loudly when a delivery point cannot be reached by road.
"""
import gzip
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
from scipy import sparse
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

from levels import LEVELS, fbm, ss
from meshkit import Mesh, hexc

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game/levels"
KIT = json.loads((ROOT / "game/assets/kits/kits.json").read_text())
HALF, N = 256, 513
STEP = 1.0


def catmull(pts, step=STEP):
    """Centripetal spline through pts, resampled evenly; returns points and the index of each control point."""
    p = np.asarray(pts, float)
    if len(p) == 2:
        dense, marks = np.linspace(p[0], p[1], 200), [0, 199]
    else:
        q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
        dense, marks = [], [0]
        for i in range(1, len(q) - 2):
            a, b, c, d = q[i - 1:i + 3]
            t0, t1 = 0, np.linalg.norm(b - a) ** .5
            t2 = t1 + np.linalg.norm(c - b) ** .5
            t3 = t2 + np.linalg.norm(d - c) ** .5
            t = np.linspace(t1, t2, 60, endpoint=i == len(q) - 3)[:, None]
            A1, A2, A3 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b, (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c, (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
            B1, B2 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2, (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
            dense.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
            marks.append(marks[-1] + len(dense[-1]) - (1 if i == len(q) - 3 else 0))
        dense = np.vstack(dense)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))])
    n = max(2, int(round(s[-1] / step)) + 1)
    u = np.linspace(0, s[-1], n)
    out = np.stack([np.interp(u, s, dense[:, k]) for k in (0, 1)], 1)
    idx = [int(round(s[m] / s[-1] * (n - 1))) for m in marks]
    for i, m in zip(idx, p):
        out[i] = m
    return out, idx


def tangents(p):
    t = np.gradient(p, axis=0)
    return t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)


def bilinear(grid, x, z, half=HALF, cell=1.0):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    q = [np.atleast_1d((z + half) / cell), np.atleast_1d((x + half) / cell)]
    out = nd.map_coordinates(grid, q, order=1, mode="nearest")
    return out if x.ndim else out[0]


class Bake:
    def __init__(self, key):
        self.key, self.L = key, LEVELS[key]
        self.r = np.random.default_rng(self.L["seed"])
        self.inst, self.colliders, self.report = {}, [], []
        self.mesh = Mesh()
        ax = np.arange(N) - HALF
        self.X, self.Z = np.meshgrid(ax.astype(float), ax.astype(float))
        self.base = self.L["ground"](self.X, self.Z)
        self.water = self.L["water"]

    # ------------------------------------------------------------ roads
    def off_streets(self, bridge):
        """Indices of a bridge line that lie outside the streets it joins."""
        clear = np.full(len(bridge["line"]), 1e9)
        for o in self.R.values():
            if not o["bridge"]:
                clear = np.minimum(clear, cKDTree(o["line"]).query(bridge["line"])[0] - o["hw"] - o["walk"])
        i = np.flatnonzero(clear > -.5)
        return np.arange(i[0], i[-1] + 1)

    def settle_landmarks(self):
        """Nudges landmark buildings until their footprint is clear of every street."""
        out = []
        for key, x, z, yaw, extra in self.L["landmarks"]:
            kit, name = key.split("/")
            w, d = KIT[kit][name]["w"], KIT[kit][name]["d"]
            if name not in ("torii", "gate") and max(w, d) > 2.5:
                c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                u, v = np.meshgrid(np.linspace(-w / 2, w / 2, 7), np.linspace(-d / 2, d / 2, 7))
                foot = np.stack([u.ravel() * c + v.ravel() * s, -u.ravel() * s + v.ravel() * c], 1)
                for _ in range(80):
                    push = np.zeros(2)
                    for r in self.R.values():
                        dist, i = cKDTree(r["line"]).query(foot + (x, z))
                        k = int(dist.argmin()); need = r["hw"] + r["walk"] + .8 - dist[k]
                        if need > 0:
                            away = np.array([x, z]) - r["line"][i[k]]
                            push += away / max(np.linalg.norm(away), .01) * min(need, .6)
                    if not push.any():
                        break
                    x, z = x + push[0], z + push[1]
            out.append((key, float(x), float(z), yaw, extra))
        self.L["landmarks"] = out

    def roads(self):
        L = self.L
        coords, key_of, w_all = [], {}, []
        self.R = {}
        for name, rd in L["roads"].items():
            pts = [L["nodes"][p] if isinstance(p, str) else p for p in rd["pts"]]
            line, marks = catmull(pts)
            ids = []
            ctrl = {m: tuple(np.round(p, 2)) for m, p in zip(marks, pts)}
            for i, p in enumerate(line):
                k = ctrl.get(i)
                if k is not None and k in key_of:
                    ids.append(key_of[k]); continue
                coords.append(p)
                if k is not None:
                    key_of[k] = len(coords) - 1
                ids.append(len(coords) - 1)
            self.R[name] = dict(rd, line=line, ids=np.array(ids), hw=rd["w"] / 2, tan=tangents(line))
        P = np.array(coords)
        # Heights: least squares between the lay of the land, smoothness and a grade limit.
        soft = nd.gaussian_filter(self.base, 5)
        target = np.maximum(bilinear(soft, P[:, 0], P[:, 1]), self.water + 1.5)
        weight = np.full(len(P), .02)
        rows, segs = [], []
        for rd in self.R.values():
            i = rd["ids"]
            if rd["bridge"]:
                weight[i[1:-1]] = 1e-6
            rows += [(a, b, c) for a, b, c in zip(i, i[1:], i[2:])]
            segs += list(zip(i, i[1:]))
        rows, segs = np.array(rows), np.array(segs)
        m, k = len(P), np.arange(len(rows))
        D2 = sparse.csr_matrix((np.tile([1., -2., 1.], len(rows)), (np.repeat(k, 3), rows.ravel())), (len(rows), m))
        g = np.arange(len(segs))
        D1 = sparse.csr_matrix((np.tile([-1., 1.], len(segs)), (np.repeat(g, 2), segs.ravel())), (len(segs), m))
        ds = np.linalg.norm(P[segs[:, 0]] - P[segs[:, 1]], axis=1)
        for name, y in L.get("level_roads", {}).items():
            weight[self.R[name]["ids"]], target[self.R[name]["ids"]] = 400.0, y
        W, extra, goal = sparse.diags(weight), np.zeros(len(segs)), np.zeros(len(segs))
        lim = L["grade"] * ds
        for _ in range(60):
            A = W + 25 * D2.T @ D2 + D1.T @ sparse.diags(extra) @ D1
            h = spsolve(A.tocsc(), weight * target + D1.T @ (extra * goal))
            d = D1 @ h
            over = np.abs(d) > lim * 1.01
            if not over.any():
                break
            extra = np.where(over, extra * 2.2 + 1.0, extra)
            goal = np.where(over, np.sign(d) * lim * .97, goal)
        self.max_grade = float((np.abs(D1 @ h) / ds).max())
        for rd in self.R.values():
            rd["h"] = h[rd["ids"]].copy()
            if rd["bridge"]:
                t = np.linspace(0, 1, len(rd["h"]))
                on = self.off_streets(rd)
                t = np.clip((np.arange(len(t)) - on[0]) / max(on[-1] - on[0], 1), 0, 1)
                # Streets are level across, so meet each one at its own height.
                streets = [o for o in self.R.values() if not o["bridge"]]
                tree = cKDTree(np.vstack([o["line"] for o in streets]))
                level = np.concatenate([h[o["ids"]] for o in streets])[tree.query(rd["line"])[1]]
                gap = level - rd["h"]
                rd["h"] = np.where((t <= 0) | (t >= 1), level, rd["h"] + gap[on[0]] * (1 - t) + gap[on[-1]] * t)
                rd["h"] = rd["h"] + rd["arch"] * (1 - np.cos(2 * np.pi * t)) / 2
        self.P, self.Ph, self.segs = P, h, segs
        ground = [r for r in self.R.values() if not r["bridge"]]
        self.gp = np.vstack([r["line"] for r in ground])
        self.gh = np.concatenate([r["h"] for r in ground])
        self.ghw = np.concatenate([np.full(len(r["line"]), r["hw"]) for r in ground])
        self.gwalk = np.concatenate([np.full(len(r["line"]), r["walk"]) for r in ground])
        self.gpath = np.concatenate([np.full(len(r["line"]), 0.0 if r["town"] else 1.0) for r in ground])

    def distance_fields(self):
        """Signed distance to the road edge at 0.25 m, plus pavement width and path weight."""
        n = 2048
        ax = (np.arange(n) + .5) * .25 - HALF
        dense = []
        for r in self.R.values():
            if r["bridge"]:
                continue
            l = r["line"]
            u = np.linspace(0, len(l) - 1, (len(l) - 1) * 4 + 1)
            dense.append(np.column_stack([np.interp(u, np.arange(len(l)), l[:, 0]), np.interp(u, np.arange(len(l)), l[:, 1]), np.full(len(u), r["hw"]), np.full(len(u), r["walk"]), np.full(len(u), 0. if r["town"] else 1.)]))
        G = np.vstack(dense)
        x, z = np.meshgrid(ax, ax)
        q = np.stack([x, z], -1).reshape(-1, 2)
        sdf = np.full(n * n, 30.0); walk = np.zeros(n * n); path = np.zeros(n * n)
        for hw in np.unique(G[:, 2]):  # one nearest-query per road width keeps junctions exact
            sel = G[G[:, 2] == hw]
            d, i = cKDTree(sel[:, :2]).query(q, distance_upper_bound=30, workers=4)
            ok = np.isfinite(d)
            better = ok & (d - hw < sdf)
            sdf[better] = (d - hw)[better]
            walk[better] = sel[i[better], 3]; path[better] = sel[i[better], 4]
        self.sdf = sdf.reshape(n, n)
        half = lambda a: a.reshape(n, n).reshape(n // 2, 2, n // 2, 2).mean((1, 3))
        self.sdf_half = half(sdf)
        self.walk = nd.gaussian_filter(half(walk), 1.2)
        self.path = nd.gaussian_filter(half(path), 2.0)

    def E(self, x, z):
        return bilinear(self.sdf_half, np.asarray(x) - .25, np.asarray(z) - .25, HALF, .5)

    # --------------------------------------------------------------- lots
    def cells(self, x, z, yaw, w, d, pad=0.0):
        """Occupancy cells (0.5 m) covered by a rotated rectangle."""
        rad = math.hypot(w, d) / 2 + pad + 1
        i0, i1 = int((z - rad + HALF) * 2), int((z + rad + HALF) * 2) + 1
        j0, j1 = int((x - rad + HALF) * 2), int((x + rad + HALF) * 2) + 1
        if i0 < 2 or j0 < 2 or i1 > 1021 or j1 > 1021:
            return None
        zz, xx = np.mgrid[i0:i1, j0:j1]
        px, pz = (xx + .5) / 2 - HALF - x, (zz + .5) / 2 - HALF - z
        c, s = math.cos(yaw), math.sin(yaw)
        lx, lz = c * px - s * pz, s * px + c * pz
        m = (np.abs(lx) <= w / 2 + pad) & (np.abs(lz) <= d / 2 + pad)
        return zz[m], xx[m]

    def add(self, key, x, y, z, yaw=0.0, sx=1.0, sy=None, pitch=0.0, color=(0, 0, 0), seed=None):
        self.inst.setdefault(key, []).append([x, y, z, yaw, sx, sx if sy is None else sy, pitch, *color, self.r.random() if seed is None else seed])

    def wallcolor(self):
        h = self.L["walls"][self.r.integers(len(self.L["walls"]))].lstrip("#")
        c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
        return np.clip(c * self.r.uniform(.94, 1.05) + self.r.normal(0, .008, 3), .02, 1)

    def spot(self, name, t, side):
        r = self.R[name]
        i = int(np.clip(t, 0.01, .99) * (len(r["line"]) - 1))
        p, tan = r["line"][i], r["tan"][i]
        n = np.array([-tan[1], tan[0]]) * (1 if side == "R" else -1)  # +X heading, +Z is right
        return r, i, p, tan, n

    def try_house(self, kind, r, i, n, setback, force=False):
        full = kind if "/" in kind else f"{self.L['kit']}/{kind}"
        k, m = full.split("/")
        w, d = KIT[k][m]["w"], KIT[k][m]["d"]
        p = r["line"][i]
        off = r["hw"] + max(r["walk"], .8) + setback + d / 2 + .12
        x, z = p + n * off
        yaw = math.atan2(-n[0], -n[1])
        c = self.cells(x, z, yaw, w - .15, d - .1)
        if c is None or self.occ[c].any():
            return None
        if self.sdf_half[c].min() < (.5 if force else max(r["walk"] - .35, .6)):
            return None
        if bilinear(self.base, (c[1] + .5) / 2 - HALF, (c[0] + .5) / 2 - HALF).min() < self.water + .9:
            return None
        y = float(r["h"][i]) + (.10 if r["town"] else .22)
        self.occ[c] = True
        self.houses.append((x, z, yaw, w, d, KIT[k][m]["h"], y, full))
        self.add(full, x, y, z, yaw, color=self.wallcolor())
        self.colliders.append([x, y + 4, z, yaw, w, 10, d])
        return x, y, z, yaw, w, d

    def settle_places(self):
        """Pieces put down by hand: (kit piece, x, z, yaw, scale, height, solid boxes).

        A height of None stands the piece on the nearest street, "ground" on the land.
        Boxes are (x, z, width, depth) in the piece's own frame and block both bikes and houses.
        """
        self.places = []
        for key, x, z, yaw, scale, y, boxes in self.L.get("place", []):
            a = math.radians(yaw)
            if y is None:
                y = float(self.gh[cKDTree(self.gp).query([x, z])[1]])
            self.places.append((key, x, y, z, a, scale))
            for bx, bz, bw, bd in boxes:
                cx, cz = x + math.cos(a) * bx + math.sin(a) * bz, z - math.sin(a) * bx + math.cos(a) * bz
                c = self.cells(cx, cz, a, bw, bd, .3)
                if c is not None:
                    self.occ[c] = True
                self.colliders.append([cx, (float(bilinear(self.base, cx, cz)) if y == "ground" else y) + 4, cz, a, bw, 12, bd])

    def cluster(self, x0, z0, x1, z1, count, kinds, face):
        """Houses crowding a hillside away from any street, each at its own level."""
        got = 0
        for _ in range(count * 60):
            if got >= count:
                break
            x, z = self.r.uniform(x0, x1), self.r.uniform(z0, z1)
            kind = kinds[self.r.integers(len(kinds))]
            info = KIT[self.L["kit"]][kind]
            yaw = math.radians(face(x, z)) + self.r.normal(0, .10)
            c = self.cells(x, z, yaw, info["w"] - .1, info["d"] - .3)
            if c is None or self.occ[c].any() or self.sdf_half[c].min() < 2.2:
                continue
            ground = bilinear(self.base, (c[1] + .5) / 2 - HALF, (c[0] + .5) / 2 - HALF)
            if ground.min() < self.water + 1.6 or ground.max() - ground.min() > 7.5:
                continue
            y = float(np.quantile(ground, .55)) + self.r.uniform(-.4, .5)
            self.occ[c] = True
            full = f"{self.L['kit']}/{kind}"
            self.houses.append((x, z, yaw, info["w"], info["d"], info["h"], y, full))
            self.add(full, x, y, z, yaw, color=self.wallcolor())
            self.colliders.append([x, y + 4, z, yaw, info["w"], 10, info["d"]])
            got += 1

    def lots(self):
        self.occ = np.zeros((1024, 1024), bool)
        self.houses = []
        L = self.L
        for key, x, z, yaw, _ in L["landmarks"]:
            k, m = key.split("/")
            w, d = KIT[k][m]["w"], KIT[k][m]["d"]
            arch = m in ("torii", "gate")
            c = self.cells(x, z, math.radians(yaw), w, d, .5)
            if not arch:
                self.occ[c] = True
        self.settle_places()
        self.shops = []
        for name, rn, t, side, model in L["pickups"]:
            for dt in [0] + [s * k * .012 for k in range(1, 16) for s in (1, -1)]:
                r, i, p, tan, n = self.spot(rn, t + dt, side)
                got = self.try_house(model, r, i, n, 0, True)
                if got:
                    break
            else:
                raise SystemExit(f"{self.key}: no room for {name}")
            x, y, z, yaw, w, d = got
            stop = p + n * (r["hw"] - 1.3)
            self.shops.append(dict(name=name, position=[stop[0], float(r["h"][i]), stop[1]], sign=[x - n[0] * (d / 2 + .16), y + (2.72 if self.L["kit"] == "kasumi" else 2.95), z - n[1] * (d / 2 + .16)], yaw=yaw, width=w - 1.0 if self.L["kit"] != "kasumi" else w - 3.2))
        self.drops = []
        for name, rn, t, side in L["dropoffs"]:
            r, i, p, tan, n = self.spot(rn, t, side)
            a, b = p + n * (r["hw"] - 1.3), p + n * (r["hw"] + .9)
            self.drops.append(dict(name=name, position=[a[0], float(r["h"][i]), a[1]], person=[b[0], float(r["h"][i]) + .03, b[1]], yaw=math.atan2(-n[0], -n[1])))
            c = self.cells(b[0], b[1], 0, 1.6, 1.6)
            if c is not None:
                self.occ[c] = True
        for name, r in self.R.items():
            lt = r["lots"]
            if not lt or r["bridge"]:
                continue
            for side in lt["sides"]:
                s, last = lt["a"] * len(r["line"]) + 2, None
                while s < lt["b"] * len(r["line"]) - 2:
                    placed = False
                    for _ in range(5):
                        kind = lt["kinds"][self.r.integers(len(lt["kinds"]))]
                        if kind == last and len(set(lt["kinds"])) > 2:
                            continue
                        w = KIT[L["kit"]][kind]["w"]
                        i = int(s + w / 2)
                        if i >= len(r["line"]) - 1:
                            break
                        if self.r.random() < lt["skip"]:
                            break
                        tan = r["line"][min(i + 3, len(r["line"]) - 1)] - r["line"][max(i - 3, 0)]
                        tan /= np.linalg.norm(tan)
                        n = np.array([-tan[1], tan[0]]) * (1 if side == "R" else -1)
                        if self.try_house(kind, r, i, n, lt["setback"]):
                            s += w + self.r.uniform(*lt["gap"]); last = kind; placed = True
                            break
                    if not placed:
                        s += 2.0
        for spec in L.get("clusters", []):
            self.cluster(*spec)
        self.settle_vendors()

    def settle_vendors(self):
        """Food carts and little stores, squeezed into the finished town wherever there is room.

        Each is (name, dish, street, t, side, piece, vendor). A name makes it a pickup.
        """
        self.vendors, self.carts = [], []
        k = self.L["kit"]
        for name, dish, rn, t, side, piece, who in self.L.get("vendors", []):
            pen = piece == "pigpen"
            store = pen or piece.startswith("tindahan")
            w, d = (4.8, 3.8) if pen else ((KIT[k][piece]["w"] - .7, 2.4) if store else (1.75, .8))
            full, spots = f"{k}/{piece}", [0] + [s * q * .006 for q in range(1, 90) for s in (1, -1)]
            for dt in spots:
                if not .03 < t + dt < .97:
                    continue
                r, i, p, tan, n = self.spot(rn, t + dt, side)
                reach = max(r["walk"], .9)
                off = r["hw"] + (reach + (1.6 if pen else .55) + d / 2 if store else (reach - d / 2 - .05 if r["town"] else 1.15))
                c = p + n * off
                yaw = math.atan2(-n[0], -n[1])
                along = np.array([math.cos(yaw), -math.sin(yaw)])
                man = p + n * (r["hw"] + reach + .1) - along * (w / 2 + .35) if store else c - along * (w / 2 + .42)
                a = self.cells(c[0], c[1], yaw, w + (.5 if store else .1), d + (.5 if store else 0))
                b = self.cells(man[0], man[1], yaw, .6, .6)
                b = a if pen else b
                if a is None or b is None or not len(b[0]) or self.occ[a].any() or self.occ[b].any() or self.sdf_half[a].min() < .45:
                    continue
                if bilinear(self.base, c[0], c[1]) < self.water + .9 or self.sdf_half[b].min() < .3:
                    continue
                here = np.array([p[0] + n[0] * (r["hw"] - 1.3), p[1] + n[1] * (r["hw"] - 1.3)])
                if any(math.hypot(here[0] - o["position"][0], here[1] - o["position"][2]) < (7 if q else 11) for q, l in enumerate((self.shops, self.drops)) for o in l):
                    continue
                if any(math.hypot(c[0] - v[1], c[1] - v[2]) < 9 for v in self.carts):
                    continue
                break
            else:
                if name:
                    raise SystemExit(f"{self.key}: no room for {name}")
                self.report.append(f"no room for a {piece} on {rn}")
                continue
            y = float(r["h"][i])
            self.occ[a] = True; self.occ[b] = True
            if store:  # keep the counter in view: no bushes between it and the street
                q = p + n * (off - d / 2 - .9)
                self.occ[self.cells(q[0], q[1], yaw, w + .4, 1.8)] = True
            self.carts.append((full, float(c[0]), float(c[1]), yaw, store, y, who, man, name))
            if store:
                self.houses.append((c[0], c[1], yaw, w, d, 3.6, y + .06, full))
            if name:
                board, up = (d / 2 + .17, 2.52) if store else {"cart_ihaw": (.54, 1.80), "cart_taho": (.165, .27)}.get(piece, (.45, .68))
                self.shops.append(dict(name=name, dish=dish, position=[here[0], y, here[1]], sign=[c[0] - n[0] * board, y + up + (.06 if store else 0), c[1] - n[1] * board], yaw=yaw, width={"cart_ihaw": 2.05, "cart_taho": 1.3}.get(piece, w - .1 if store else 1.8)))

    def raise_vendors(self):
        for full, x, z, yaw, store, y, who, man, name in self.carts:
            y = y + .06 if store else float(self.h(x, z)) + .01
            tint = self.L["walls"][self.tone.integers(len(self.L["walls"]))]
            self.add(full, x, y, z, yaw, color=[int(tint[j:j + 2], 16) / 255 for j in (1, 3, 5)], seed=float(self.tone.random()))
            w, d = (KIT[full.split("/")[0]][full.split("/")[1]]["w"] - .7, 2.4) if store else (1.6, .8)
            if "pigpen" in full:
                self.colliders.append([x, y + .6, z, yaw, 5.0, 1.4, 4.0])
                for species, u, v in [("pig", -.9, -.5), ("pig", 1.0, .1)][: 1 + int(self.tone.random() < .6)] + [("piglet", .2 + .5 * q, -.7 + .45 * q) for q in range(int(self.tone.integers(2, 5)))]:
                    self.animals.append([species, round(x + math.cos(yaw) * u + math.sin(yaw) * v, 2), round(y + .03, 2), round(z - math.sin(yaw) * u + math.cos(yaw) * v, 2), .55])
                continue
            self.colliders.append([x, y + 1.2, z, yaw, w, 2.6, d])
            for s in self.shops:
                if name and s["name"] == name and not store:
                    s["sign"][1] += y - s["position"][1]
            self.vendors.append([who, round(float(man[0]), 2), round(float(self.h(*man)), 2), round(float(man[1]), 2), round(yaw, 3), full.split("/")[1], name, round(x, 2), round(y, 2), round(z, 2)])

    # ------------------------------------------------------------ terrain
    def terrain(self):
        L = self.L
        H0 = self.base.copy()
        w_acc, h_acc = np.zeros_like(H0), np.zeros_like(H0)
        marks = [(x, z, math.radians(yaw), KIT[k.split("/")[0]][k.split("/")[1]]["w"], KIT[k.split("/")[0]][k.split("/")[1]]["d"], None, k) for k, x, z, yaw, _ in L["landmarks"]]
        self.marks = []
        for x, z, yaw, w, d, y, k in [(h[0], h[1], h[2], h[3], h[4], h[6], h[7]) for h in self.houses] + marks:
            if y is None:
                e = float(self.E(x, z))
                q = cKDTree(self.gp).query([x, z])
                y = float(self.gh[q[1]]) if e < 9 else max(float(bilinear(nd.uniform_filter(self.base, 9), x, z)), self.water + 1.2)
                self.marks.append((k, x, y, z, yaw))
            c, s = math.cos(yaw), math.sin(yaw)
            px, pz = self.X - x, self.Z - z
            near = (np.abs(px) < 26) & (np.abs(pz) < 26)
            lx, lz = c * px[near] - s * pz[near], s * px[near] + c * pz[near]
            dist = np.hypot(np.maximum(np.abs(lx) - w / 2, 0), np.maximum(np.abs(lz) - d / 2, 0))
            f = ss(7, .8, dist) ** 1.5 + 1e-9
            w_acc[near] += f * f; h_acc[near] += f * f * (y - .12)
        t = np.clip(np.sqrt(w_acc), 0, 1)
        H1 = np.where(w_acc > 1e-6, H0 * (1 - t) + h_acc / np.maximum(w_acc, 1e-9) * t, H0)
        d, i = cKDTree(self.gp).query(np.stack([self.X, self.Z], -1).reshape(-1, 2), k=28, workers=4)
        e = d - self.ghw[i]
        near = e.min(1, keepdims=True)
        w = np.exp(-((e - near) / 2.2) ** 2)
        Hr = ((w * self.gh[i]).sum(1) / w.sum(1)).reshape(N, N)
        E0 = near.reshape(N, N)
        walk = (w * self.gwalk[i]).sum(1).reshape(N, N) / w.sum(1).reshape(N, N)
        out = E0 - walk - .9
        delta = H1 - Hr
        up = delta > 0
        width = np.clip(np.abs(delta) * np.where(up, 1.5, 2.0), 3, 26)
        f = np.clip(out / width, 0, 1); f = f * f * (3 - 2 * f)
        if L["retaining"]:
            # Uphill banks become masonry: a sharp step hidden behind a wall.
            step = np.minimum(delta, 1.2)  # low enough to look over from the saddle
            step = step * np.clip((out - .5) / 1.0, 0, 1)
            rest = np.maximum(delta - 1.2, 0) * ss(1.5, 20, out)
            H2 = np.where(up & (delta > .5), Hr + step + rest, Hr + delta * f)
        else:
            H2 = Hr + delta * f
        self.H = np.where(out <= 0, Hr, H2)
        self.Hr, self.E1 = Hr, E0
        for q in L.get("quays", []):
            if q.get("drop"):  # flat paving to the edge, deep water right below it
                past = self.Z - (q["coast"](self.X) - 1.3)
                along = (self.X >= q["pts"][0][0] - .1) & (self.X <= q["pts"][1][0] + .1)
                self.H = np.where(along & (past <= 0) & (past > -7) & (out > 0), q["top"] - .02, self.H)
                self.H = np.where(along & (past > 0) & (past < 40), np.minimum(self.H, -3.0), self.H)
        for c in L.get("canals", []):
            q = catmull(c["pts"], .5)[0]
            dd = cKDTree(q).query(np.stack([self.X, self.Z], -1).reshape(-1, 2), workers=4)[0].reshape(N, N)
            inland = (dd < c["w"] + 9) & (E0 > 0)
            self.H = np.where(inland & (dd >= c["w"] + 1.3), np.minimum(np.maximum(self.H, c["top"] - .1), np.maximum(Hr, c["top"])), self.H)
            self.H = np.where(dd < c["w"] + 1.15, -2.8, self.H)
        self.H = self.H.astype(np.float32)

    def h(self, x, z):
        return bilinear(self.H, x, z)

    # ------------------------------------------------- walls, quays, bridges
    def strip(self, pts, tops, bottom, thick, mat="stone", cap=.12, col=(1, 1, 1)):
        """A wall following pts. Face is on the left of travel, body extends right."""
        p = np.asarray(pts, float)
        if len(p) < 2:
            return
        t = tangents(p); n = np.stack([-t[:, 1], t[:, 0]], 1)
        a, b = p, p + n * thick
        bottom = np.broadcast_to(bottom, len(p))
        m = self.mesh
        for i in range(len(p) - 1):
            f = lambda q, y, k: (q[k][0], y[k], q[k][1])
            j = i + 1
            m.poly([f(a, tops, i), f(a, tops, j), f(a, bottom, j), f(a, bottom, i)][::-1], mat, col)
            m.poly([f(b, tops, i), f(b, tops, j), f(b, bottom, j), f(b, bottom, i)], mat, col)
            o = .06
            ca, cb = a - n * o, b + n * o
            T1 = tops + cap
            m.poly([f(ca, T1, i), f(ca, T1, j), f(cb, T1, j), f(cb, T1, i)], "capstone", col)
            m.poly([f(ca, tops, i), f(ca, tops, j), f(ca, T1, j), f(ca, T1, i)], "capstone", np.array(col) * .9)
            m.poly([f(cb, T1, i), f(cb, T1, j), f(cb, tops, j), f(cb, tops, i)], "capstone", np.array(col) * .9)
        for k, rev in ((0, False), (len(p) - 1, True)):
            q = [(a[k][0], bottom[k], a[k][1]), (b[k][0], bottom[k], b[k][1]), (b[k][0], tops[k] + cap, b[k][1]), (a[k][0], tops[k] + cap, a[k][1])]
            m.poly(q[::-1] if rev else q, mat, col)

    def walls(self):
        L = self.L
        self.wallspots = []
        spans = [r for r in self.R.values() if r["bridge"]]
        for r in self.R.values():
            if r["bridge"] or not r["wall"]:
                continue
            for sg in (-1, 1):
                n = np.stack([-r["tan"][:, 1], r["tan"][:, 0]], 1) * sg
                edge = r["hw"] + r["walk"]
                q = r["line"] + n * (edge + (.4 if r["walk"] else .85))
                e = self.E(q[:, 0], q[:, 1])
                far = r["line"] + n * (edge + 2.6)
                low = r["line"] + n * (edge + 5.0)
                rise = self.h(far[:, 0], far[:, 1]) - r["h"]
                drop = r["h"] - self.h(low[:, 0], low[:, 1])
                occ = self.occ[np.clip(((far[:, 1] + HALF) * 2).astype(int), 0, 1023), np.clip(((far[:, 0] + HALF) * 2).astype(int), 0, 1023)]
                clear = (e > r["walk"] + .22) & ~occ & (np.abs(q).max(1) < 250)
                for b in spans:  # leave bridge mouths open
                    clear &= cKDTree(b["line"]).query(q)[0] > b["hw"] + b["walk"] * .5 + .15
                up = clear & L["retaining"] & (rise > .55)
                down = clear & ~up & (drop > 1.5) & (r["town"] | L["retaining"])
                rail = clear & ~up & ~down & (drop > 1.3)
                for mask, kind in ((up, "up"), (down, "down"), (rail, "rail")):
                    mask = nd.binary_opening(mask, np.ones(4))
                    lab, k = nd.label(mask)
                    for g in range(1, k + 1):
                        ix = np.flatnonzero(lab == g)
                        if len(ix) < 5:
                            continue
                        pts = q[ix][:: 1]
                        if kind == "rail":
                            for a in range(0, len(ix) - 2, 3):
                                c = q[ix[a:a + 3]].mean(0); t = r["tan"][ix[a + 1]]
                                self.add("props/fence", c[0], float(self.h(*c)), c[1], math.atan2(-t[1], t[0]), 1.15, 1.0)
                            continue
                        hh = r["h"][ix]
                        tops = hh + (nd.gaussian_filter1d(np.clip(rise[ix], .5, 1.25), 2) + .12 if kind == "up" else .62)
                        ends = np.minimum(np.arange(len(ix)), np.arange(len(ix))[::-1])
                        if kind == "up":
                            tops = hh + (tops - hh) * np.clip(.35 + ends / 4, 0, 1)
                        if sg < 0:  # keep the body on the outside
                            pts, tops, hh = pts[::-1], tops[::-1], hh[::-1]
                        self.strip(pts, tops, hh - 1.4, .45, col=(1, .98, .95))
                        for a in range(0, len(ix) - 1, 2):
                            b = min(a + 2, len(ix) - 1)
                            c = (pts[a] + pts[b]) / 2; v = pts[b] - pts[a]
                            self.colliders.append([c[0], float(hh[a]) + .2, c[1], math.atan2(-v[1], v[0]), float(np.linalg.norm(v)) + .2, 2.4, .5])
                        if kind == "up":
                            self.wallspots += [(p[0], float(t), p[1]) for p, t in zip(q[ix] + n[ix] * .9, tops if sg > 0 else tops[::-1])]
        self.quaylines = []
        edges = []
        for c in L.get("canals", []):
            a = catmull(c["pts"], 1.0)[0]
            t = tangents(a); n = np.stack([-t[:, 1], t[:, 0]], 1)
            for sg in (-1, 1):
                l = a + n * sg * c["w"]
                along = l[:, 0] if abs(a[-1][0] - a[0][0]) > abs(a[-1][1] - a[0][1]) else l[:, 1]
                keep = (np.abs(l).max(1) < 255)
                for o in L["canals"]:  # openings where canals meet
                    if o is not c:
                        keep &= cKDTree(catmull(o["pts"], 1.0)[0]).query(l)[0] > o["w"] + .2
                ix = np.flatnonzero(keep)
                for run in np.split(ix, np.flatnonzero(np.diff(ix) > 1) + 1):
                    if len(run) > 3:
                        edges.append((l[run] if sg > 0 else l[run][::-1], c["top"], 1.75))
        for qd in L.get("quays", []):
            x = np.arange(qd["pts"][0][0], qd["pts"][1][0] + 1.0)
            edges.append((np.stack([x, qd["coast"](x)], 1)[::-1], qd["top"], 2.6))
        for l, top, cap in edges:
            y = np.full(len(l), top - .10)
            # Face toward water: the strip body extends to the right of travel.
            self.strip(l, y, -3.2, cap, "stone", .14, (.92, .92, .92))
            self.quaylines.append(l)

    def bridges(self):
        kit = self.L["kit"]
        style = {"kasumi": "lacquer", "nordlys": "wood", "alpen": "wood", "mayari": "wood"}.get(kit, "stone")
        deckm = {"stone": "cobbles", "lacquer": "planks", "wood": "planks"}[style]
        self.decks = []
        for name, r in self.R.items():
            if not r["bridge"]:
                continue
            p, h, hw = r["line"], r["h"], r["hw"] + r["walk"] * .5
            # The deck begins where it leaves the streets it joins, so neither
            # paving nor parapet reaches into the junction.
            on = self.off_streets(r)
            p, h = p[on], h[on]
            t = tangents(p); n = np.stack([-t[:, 1], t[:, 0]], 1)
            m, k = self.mesh, len(p)
            u = np.linspace(0, 1, k)
            length = np.linalg.norm(p[-1] - p[0])
            spans = 1 if length < 36 else int(round(length / 22))
            belly = self.water - 1.5 + 0 * h
            arch = np.abs(np.sin(np.pi * u * spans)) ** .55
            under = belly + (h - .55 - belly) * np.clip(arch * 1.12, 0, 1) if style == "stone" else h - .42
            a, b = p - n * hw, p + n * hw
            v = lambda q, y, i: (q[i][0], y[i], q[i][1])
            s = np.arange(k) * STEP
            for i in range(k - 1):
                j = i + 1
                m.poly([v(a, h, i), v(b, h, i), v(b, h, j), v(a, h, j)][::1], deckm, uv=[(s[i], 0), (s[i], 2 * hw), (s[j], 2 * hw), (s[j], 0)])
                m.poly([v(a, under, i), v(a, under, j), v(b, under, j), v(b, under, i)], style, (.6, .6, .6))
                m.poly([v(a, under, i), v(a, h, i), v(a, h, j), v(a, under, j)], style, (.95, .95, .95))
                m.poly([v(b, under, i), v(b, under, j), v(b, h, j), v(b, h, i)], style, (.95, .95, .95))
            for q, sg in ((a, -1), (b, 1)):
                inner = q - n * sg * .16
                if style == "stone":
                    line = inner if sg > 0 else inner[::-1]
                    self.strip(line - (0, 0), (h if sg > 0 else h[::-1]) + .72, (h if sg > 0 else h[::-1]) - .3, .3, "stone")
                else:
                    for y, th in ((.98, .075), (.55, .045)):
                        m.tube([(c[0], hh + y, c[1]) for c, hh in zip(inner, h)], th, style, n=6)
                    for i in range(0, k, 2):
                        m.box((inner[i][0], h[i] + .5, inner[i][1]), (.13, 1.0, .13), style)
                        if style == "lacquer" and i % 6 == 0:
                            m.box((inner[i][0], h[i] + 1.12, inner[i][1]), (.18, .16, .18), "paint", hexc("e0b04a"), ch=.05)
                for i in range(0, k - 1, 3):
                    j = min(i + 3, k - 1)
                    c = (inner[i] + inner[j]) / 2; vv = inner[j] - inner[i]
                    self.colliders.append([c[0], float((h[i] + h[j]) / 2) + .3, c[1], math.atan2(-vv[1], vv[0]), float(np.linalg.norm(vv)) + .3, 1.8, .3])
            if style != "stone" and length > 18:
                for i in range(6, k - 5, 9):
                    for q in (a, b):
                        m.tube([(q[i][0], -6, q[i][1]), (q[i][0], h[i] - .3, q[i][1])], .26, "wood", n=8)
            self.decks.append(dict(points=[[float(x), float(y), float(z)] for (x, z), y in zip(p, h)], half=float(hw)))

    # ------------------------------------------------------- street furniture
    def free(self, x, z, rad):
        c = self.cells(x, z, 0, rad * 2, rad * 2)
        return c is not None and not self.occ[c].any()

    def claim(self, x, z, rad):
        c = self.cells(x, z, 0, rad * 2, rad * 2)
        if c is not None:
            self.occ[c] = True

    def furniture(self):
        L, kit = self.L, self.L["kit"]
        self.lamps = []
        neon = ["ff5a7a", "4fd6ff", "ffd24f", "7dff9b", "ff8a3d", "c58bff"]
        self.glows = []
        for x, z, yaw, w, d, _, y, full in self.houses:
            f = np.array([math.sin(yaw), math.cos(yaw)]); right = np.array([math.cos(yaw), -math.sin(yaw)])
            if "block" in full:
                k = int(full[-1])
                q = np.array([x, z]) + f * (d / 2 + 1.3) + right * (-1) ** k * (w / 2 - .4)
                self.glows.append([q[0], y + 4.6, q[1], neon[k % 6], 1.0])
            elif "shop" in full:
                q = np.array([x, z]) + f * (d / 2 + 1.5)
                self.glows.append([q[0], y + 2.3, q[1], "ff9a4a" if kit == "kasumi" else "ffc27a", .8])
        lamp = {"kasumi": "kasumi/pole", "tamrit": "props/lamp_hook", "mayari": "mayari/parol"}.get(kit, "props/lamp")
        every = {"kasumi": 26}.get(kit, 19)
        busy = [np.array([s["position"][0], s["position"][2]]) for s in self.shops] + [np.array([s["position"][0], s["position"][2]]) for s in self.drops]
        away = lambda p, d: all(np.hypot(*(p - b)) > d for b in busy)
        for r in self.R.values():
            if r["bridge"]:  # nothing may stand in a bridge mouth
                for q in r["line"][::2]:
                    self.claim(q[0], q[1], r["hw"] + r["walk"] * .5 + .5)
        for name, r in self.R.items():
            k = len(r["line"])
            yaw = np.arctan2(-r["tan"][:, 1], r["tan"][:, 0])
            place = lambda i, sg, off: (r["line"][i] + np.array([-r["tan"][i][1], r["tan"][i][0]]) * sg * off)
            if r["lamps"] and not r["bridge"]:
                for q, i in enumerate(range(8, k - 6, every)):
                    sg = 1 if q % 2 else -1
                    p = place(i, sg, r["hw"] + .55)
                    if self.E(*p) < .3 or not self.free(p[0], p[1], .3) or not away(p, 2.5):
                        continue
                    y = float(self.h(*p))
                    inward = math.atan2(-sg * -r["tan"][i][1], -sg * r["tan"][i][0])
                    self.add(lamp, p[0], y, p[1], inward if kit in ("kasumi", "tamrit", "mayari") else yaw[i])
                    top = {"kasumi": 5.6, "tamrit": 3.4}.get(kit, 3.4)
                    o = {"kasumi": 1.5, "tamrit": .8, "mayari": .84}.get(kit, 0)
                    nn = -sg * np.array([-r["tan"][i][1], r["tan"][i][0]])
                    self.lamps.append([p[0] + nn[0] * o, y + top, p[1] + nn[1] * o]); self.claim(p[0], p[1], .3)
            if r["bunting"]:
                for i in range(14, k - 10, 23):
                    a, b = place(i, 1, r["hw"] + r["walk"] + 1.2), place(i, -1, r["hw"] + r["walk"] + 1.2)
                    hit = [self.occ[int((c[1] + HALF) * 2), int((c[0] + HALF) * 2)] for c in (a, b)]
                    if all(hit):
                        span = 2 * (r["hw"] + r["walk"]) + .3
                        self.add({"kasumi": "kasumi/lantern_string", "mayari": "mayari/banderitas"}.get(kit, "props/bunting"), r["line"][i][0], float(r["h"][i]) + 5.3, r["line"][i][1], yaw[i] + math.pi / 2, span / 8, 1.0)
            tr = r["trees"]
            if tr and not r["bridge"]:
                kind, gap, off = {"palm": ("palm", 13, 1.0), "canal": ("round", 11, -99), "sakura": ("blossom", 9, -99), "linden": ("round", 14, .8), "poplar": ("birch" if kit != "tulpen" else "round", 13, 2.2), "cypress": ("cypress", 10, 1.6), "lantern": ("kasumi/stone_lantern", 9, .9)}[tr]
                sides = (1, -1)
                for i in range(7, k - 6, gap):
                    for sg in sides:
                        if off == -99:  # between street and water
                            p = place(i, sg, r["hw"] + 1.7)
                            if min(np.abs(cKDTree(l).query(p)[0]) for l in self.quaylines) > 9:
                                continue
                        else:
                            p = place(i, sg, r["hw"] + (r["walk"] if off > 1.5 else 0) + off)
                        if np.abs(p).max() > 250 or self.E(*p) < .5 or not self.free(p[0], p[1], .7) or not away(p, 3) or self.h(*p) < self.water + .7:
                            continue
                        self.claim(p[0], p[1], .7)
                        if "/" in kind:
                            self.add(kind, p[0], float(self.h(*p)), p[1], yaw[i]); self.lamps.append([p[0], float(self.h(*p)) + 1.3, p[1]])
                        else:
                            self.tree(kind, p[0], p[1], self.r.uniform(.8, 1.05))
            if r["props"]:
                opts = {"porto": ["planter", "planter", "cafe", "bench", "bike", "crates", "stall"], "tulpen": ["bike", "bike", "planter", "bench", "bike", "cafe"], "alpen": ["planter", "bench", "crates", "cafe"],
                        "kasumi": ["vending", "bike", "planter", "crates", "bike"], "nordlys": ["crates", "buoys", "bench", "crates"], "tamrit": ["stall", "planter", "crates", "stall", "crates"],
                        "mayari": ["stall", "planter", "bike", "crates", "bench", "planter"], "vernara": ["planter", "planter", "cafe", "vespa", "bench", "crates", "vespa"]}[kit]
                for sg in (-1, 1):
                    i = 5
                    while i < k - 5:
                        if self.r.random() < r["props"]:
                            o = opts[self.r.integers(len(opts))]
                            cnt = {"planter": 4, "cafe": 3, "bike": 4, "crates": 2, "stall": 3, "vending": 3, "vespa": 3}.get(o)
                            rad = {"cafe": .9, "stall": 1.1, "bike": .5, "bench": .7, "vespa": .55}.get(o, .45)
                            p = place(i, sg, r["hw"] + r["walk"] - rad * .72)
                            if self.E(*p) > r["walk"] - rad * .72 - .25 and self.free(p[0], p[1], min(rad, .6)) and away(p, 3.2) and self.h(*p) > self.water + .7:
                                key = {"vending": "kasumi/", "vespa": "vernara/"}.get(o, "props/") + (f"{o}_{self.r.integers(cnt)}" if cnt else o)
                                face = math.atan2(sg * r["tan"][i][1], -sg * r["tan"][i][0])
                                self.add(key, p[0], float(self.h(*p)) + .02, p[1], (yaw[i] + (math.pi / 2 if o == "vespa" else 0) if o in ("bike", "vespa") else face) + self.r.normal(0, .08))
                                self.claim(p[0], p[1], rad)
                        i += int(self.r.integers(4, 9))

    # ------------------------------------------------------------- planting
    def tree(self, kind, x, z, s, y=None):
        y = float(self.h(x, z)) if y is None else y
        if kind.startswith("animal:"):
            self.animals.append([kind[7:], round(x, 2), round(y, 2), round(z, 2)])
            return
        key = f"props/rock_{self.r.integers(4)}" if kind == "rock" else ("props/haybale" if kind == "haybale" else f"flora/{kind}_{self.r.integers(3)}")
        self.add(key, x, y - (.15 * s if kind == "rock" else 0), z, self.r.uniform(0, 6.283), s, s * self.r.uniform(.9, 1.15))
        big = kind not in ("bush", "flowerbush", "rock", "haybale")
        if big:
            self.shade.append((x, z, 2.2 * s))
        if (big or (kind == "rock" and s > 1.1) or kind == "haybale") and self.E(x, z) < 9:
            self.colliders.append([x, y + 1, z, 0, .5 if big else 1.3 * s, 3, .5 if big else 1.3 * s])

    def planting(self):
        ax = (np.arange(1024) + .5) / 2 - HALF
        gx, gz = np.meshgrid(ax, ax)
        hh = self.h(gx, gz)
        gy, gxx = np.gradient(self.H)
        slope = bilinear(np.hypot(gx * 0 + 0, 0) if False else np.hypot(gy, gxx), gx, gz)
        noise = fbm(gx, gz, 46, self.L["seed"] + 5)
        noise = np.clip((noise - .5) * 1.5 + .5, 0, 1)
        blocked = self.occ | (self.sdf_half < self.walk + .5) | (hh < self.water + .25)
        for f in self.L.get("fields", []):
            blocked |= (gx > f[0]) & (gx < f[2]) & (gz > f[1]) & (gz < f[3])
        if "paddies" in self.L:
            blocked |= self.L["paddies"](gx, gz)
        for r in self.R.values():
            if r["bridge"]:
                near = cKDTree(r["line"]).query(np.stack([gx, gz], -1).reshape(-1, 2), workers=4)[0].reshape(gx.shape)
                blocked |= near < r["hw"] + r["walk"] + 1.0
        taken = blocked.copy()
        for sc in self.L["scatter"]:
            e = self.sdf_half - self.walk
            rock = sc["kind"] == "rock"
            p = sc["where"](gx, gz, hh, slope, e, noise) * (e > sc["e"][0]) * (e < sc["e"][1]) * ~(self.occ | (self.sdf_half < self.walk + .5) if rock else blocked)
            p = np.clip(p * 1.0, 0, 1) * (np.abs(gx) < 252) * (np.abs(gz) < 252)
            cand = np.flatnonzero(self.r.random(p.shape) < p)
            self.r.shuffle(cand)
            got = 0
            rad = max(1, int(sc["space"]))
            for c in cand:
                i, j = divmod(int(c), 1024)
                if taken[i, j]:
                    continue
                a0, a1, b0, b1 = max(i - rad, 0), i + rad + 1, max(j - rad, 0), j + rad + 1
                taken[a0:a1, b0:b1] = True
                self.tree(sc["kind"], float(ax[j] + self.r.uniform(-.25, .25)), float(ax[i] + self.r.uniform(-.25, .25)), self.r.uniform(*sc["scale"]))
                got += 1
                if got >= sc["n"]:
                    break
        bushes = "flowerbush" if self.L["kit"] in ("porto", "tamrit", "mayari", "vernara") else "bush"
        for x, y, z in self.wallspots[::2]:
            if self.r.random() < .55 and self.free(x, z, .3):
                self.tree(bushes if self.r.random() < .6 else "bush", x, z, self.r.uniform(.55, .95), y - .25)

    def crops(self):
        """Rows of vines that follow the contour of each terrace."""
        spec = self.L.get("vines")
        if not spec:
            return
        r = np.random.default_rng(self.L["seed"] + 7)
        ax = np.arange(-246, 247) * 1.0
        gx, gz = np.meshgrid(ax, ax)
        frac = spec["rows"](gx, gz)
        e = self.E(gx, gz)
        soft = nd.gaussian_filter(self.base, 4)
        dz, dx = np.gradient(soft)
        hits = np.argwhere((np.abs(frac - .5) < .16) & spec["where"](gx, gz) & (e > 3.0))
        r.shuffle(hits)
        taken = np.zeros_like(self.occ)
        for i, j in hits:
            x, z = float(gx[i, j]), float(gz[i, j])
            a, b = int((z + HALF) * 2), int((x + HALF) * 2)
            if taken[a - 2:a + 3, b - 2:b + 3].any() or not self.free(x, z, .7):
                continue
            taken[a, b] = True
            gxv, gzv = float(bilinear(dx, x, z)), float(bilinear(dz, x, z))
            self.add("flora/vine", x, float(self.h(x, z)) - .05, z, math.atan2(gxv, gzv), 1.0, r.uniform(.85, 1.1), seed=r.random())
            self.claim(x, z, .5)

    def wildlife(self):
        """Street cats, chickens and mountain goats; a separate random stream keeps the scenery as it was."""
        r = np.random.default_rng(self.L["seed"] + 99)
        for species, count, e0, e1, where in self.L.get("wildlife", []):
            species, _, brood = species.partition("+")  # "hen+chick" keeps her young around her
            got = 0
            for x, z in r.uniform(-240, 240, (40000, 2)):
                if got >= count:
                    break
                e = float(self.E(x, z))
                if not e0 < e < e1 or not self.free(x, z, .9) or self.h(x, z) < self.water + .5 or not where(x, z, float(self.h(x, z))):
                    continue
                if any(math.hypot(x - a[1], z - a[3]) < 3 for a in self.animals):
                    continue
                self.animals.append([species, round(float(x), 2), round(float(self.h(x, z)), 2), round(float(z), 2)])
                for _ in range(int(r.integers(3, 6)) if brood else 0):
                    a, q = r.uniform(0, 2 * math.pi), r.uniform(.4, 1.0)
                    u, v = float(x + math.cos(a) * q), float(z + math.sin(a) * q)
                    if self.free(u, v, .2) and self.E(u, v) > .5 and where(u, v, float(self.h(u, v))):
                        self.animals.append([brood, round(u, 2), round(float(self.h(u, v)), 2), round(v, 2), .8])
                got += 1

    def boats(self):
        for key, cnt, x0, x1, _ in [b if len(b) == 5 else (*b, 0) for b in self.L.get("boats", [])]:
            if self.L.get("quays") and "sail" in key:
                for x in np.arange(-78, 80, 13):
                    z = self.L["quays"][0]["coast"](x) + 6.5 + self.r.uniform(-1, 1.5)
                    self.add(f"{key}_{self.r.integers(cnt)}", x, .05, z, self.r.normal(0, .08), self.r.uniform(.95, 1.3))
                for _ in range(14):
                    self.add(f"{key}_{self.r.integers(cnt)}", self.r.uniform(-170, 170), .05, self.r.uniform(165, 420), self.r.uniform(0, 6.28), self.r.uniform(1, 1.5))
            elif self.L.get("quays"):
                for x in np.arange(-72, 74, 13):
                    self.add(f"{key}_{self.r.integers(cnt)}", x + 6.5, .05, self.L["quays"][0]["coast"](x + 6.5) + 1.4, math.pi / 2 + self.r.normal(0, .1))
            elif self.L.get("canals") and self.L["kit"] == "tulpen":
                for c in self.L["canals"]:
                    a = catmull(c["pts"], 1.0)[0]; t = tangents(a)
                    big = "narrow" in key
                    for i in range(20 if big else 26, len(a) - 20, 34 if big else 23):
                        if np.abs(a[i]).max() > 200:
                            continue
                        sg = 1 if self.r.random() < .5 else -1
                        p = a[i] + np.array([-t[i][1], t[i][0]]) * sg * (c["w"] - (1.75 if big else .95))
                        if min(np.abs(cKDTree(r["line"]).query(p)[0] - 0) for r in self.R.values() if r["bridge"]) < (10 if big else 5):
                            continue
                        self.add(f"{key}_{self.r.integers(cnt)}", p[0], .05, p[1], math.atan2(-t[i][0], -t[i][1]) + math.pi * self.r.integers(2))
        for x, z in self.L.get("boat_at", []):
            self.add(f"props/rowboat_{self.r.integers(4)}", x, .05, z, self.r.uniform(0, 6.28))
        for x, z in self.L.get("ships_at", []):
            self.add(f"porto/sailboat_{self.r.integers(3)}", x, .05, z, self.r.uniform(0, 6.28), 1.3)

    # ------------------------------------------------------------ navigation
    def navigation(self):
        n = len(self.P)
        w = np.linalg.norm(self.P[self.segs[:, 0]] - self.P[self.segs[:, 1]], axis=1)
        g = sparse.csr_matrix((w, (self.segs[:, 0], self.segs[:, 1])), (n, n))
        comps, lab = connected_components(g, directed=False)
        tree = cKDTree(self.P)
        stops = [(s["name"], tree.query([s["position"][0], s["position"][2]])[1]) for s in self.shops + self.drops]
        if comps != 1 and len({lab[i] for _, i in stops}) != 1:
            raise SystemExit(f"{self.key}: unreachable stops; {comps} road islands")
        dist = dijkstra(g, directed=False, indices=[i for _, i in stops])
        between = dist[: len(self.shops), [i for _, i in stops[len(self.shops):]]]
        self.report.append(f"grade {self.max_grade:.3f}; routes {between.min():.0f}-{between.max():.0f} m; islands {comps}")
        heights = self.Ph.copy()
        for r in self.R.values():
            heights[r["ids"][1:-1]] = r["h"][1:-1]
        return dict(points=np.column_stack([self.P[:, 0], heights, self.P[:, 1]]).round(2).ravel().tolist(), edges=self.segs.ravel().tolist())

    def traffic(self):
        """Closed driving circuits on the right-hand side, derived from the road graph."""
        out = []
        for name, r in self.R.items():
            if r["bridge"] or r["w"] < 5.0 or len(r["line"]) < 60:
                continue
            n = np.stack([-r["tan"][:, 1], r["tan"][:, 0]], 1)
            off = r["hw"] * .48
            a, b = r["line"] + n * off, (r["line"] - n * off)[::-1]
            pts = np.vstack([a[6:-6], b[6:-6]]); hh = np.concatenate([r["h"][6:-6], r["h"][::-1][6:-6]])
            out.append(np.column_stack([pts[:, 0], hh, pts[:, 1]])[::2].round(2).ravel().tolist())
        return out

    def footways(self):
        out = []
        for r in self.R.values():
            if r["bridge"] or not r["town"] or len(r["line"]) < 40:
                continue
            for sg in (-1, 1):
                n = np.stack([-r["tan"][:, 1], r["tan"][:, 0]], 1) * sg
                q = r["line"] + n * (r["hw"] + .95)
                ok = (self.E(q[:, 0], q[:, 1]) > .55)
                lab, k = nd.label(ok)
                for g in range(1, k + 1):
                    ix = np.flatnonzero(lab == g)
                    if len(ix) > 24:
                        out.append(np.column_stack([q[ix][:, 0], self.h(q[ix][:, 0], q[ix][:, 1]), q[ix][:, 1]])[::2].round(2).ravel().tolist())
        return out

    # ----------------------------------------------------------------- masks
    def masks(self):
        ax = (np.arange(1024) + .5) / 2 - HALF
        gx, gz = np.meshgrid(ax, ax)
        hh = self.h(gx, gz)
        th = self.L["theme"]
        gy, gxx = np.gradient(self.H)
        slope = bilinear(np.hypot(gy, gxx), gx, gz)
        field = np.zeros((1024, 1024))
        if "paddies" in self.L:
            field[self.L["paddies"](gx, gz)] = 1
        for f in self.L.get("fields", []):
            field[(gx > f[0]) & (gx < f[2]) & (gz > f[1]) & (gz < f[3])] = 1
        field *= (self.sdf_half > self.walk + 1.5) & ~nd.binary_dilation(self.occ, iterations=3) & (hh > self.water + .6)
        lush = np.ones_like(hh) * (self.sdf_half > self.walk + .1) * ~nd.binary_dilation(self.occ, iterations=1) * (slope < .75) * (hh > self.water + .55)
        if "oasis" in th:
            x, z, a, b = th["oasis"]
            lush *= ss(2.6, 1.5, np.hypot((gx - x) / a, (gz - z) / b)) * .9 + .035
        elif "lush" in th:
            lush *= .10
        for l in self.quaylines:
            d = cKDTree(l).query(np.stack([gx, gz], -1).reshape(-1, 2), distance_upper_bound=4, workers=4)[0].reshape(1024, 1024)
            lush[d < (2.9 if self.L.get("quays") else 2.0)] = 0
        if self.L.get("yards"):  # poultry and pigs scratch the ground bare around them
            spots = [(a[1], a[3]) for a in self.animals if a[0] in ("hen", "chick", "rooster", "pig", "piglet")]
            d = cKDTree(spots).query(np.stack([gx, gz], -1).reshape(-1, 2), distance_upper_bound=4, workers=4)[0].reshape(1024, 1024)
            lush = lush * (.10 + .90 * ss(1.1, 2.3, d + (fbm(gx, gz, 3, 5) - .5) * 1.4))
        shade = nd.gaussian_filter(self.occ.astype(float), 2.2) * .8
        for x, z, s in self.shade:
            i, j = int((z + HALF) * 2), int((x + HALF) * 2)
            k = int(s * 2)
            a, b = np.mgrid[-k:k + 1, -k:k + 1]
            ii, jj = np.clip(i + a, 0, 1023), np.clip(j + b, 0, 1023)
            np.maximum.at(shade, (ii, jj), .62 * np.clip(1 - np.hypot(a, b) / k, 0, 1))
        sand = np.zeros_like(hh)
        if self.L.get("quays"):  # paved harbour apron
            pass
        rock = self.L["cliffs"](gx, gz) if "cliffs" in self.L else np.zeros_like(hh)
        lush = lush * (1 - rock)
        self.splat = np.dstack([np.zeros_like(hh), self.path, sand, rock])
        self.zone = np.dstack([np.clip(self.walk / 4, 0, 1), nd.gaussian_filter(lush, .7), np.clip(shade, 0, 1), nd.gaussian_filter(field, .8)])
        self.map_layers = (gx, gz, hh, slope, field)

    def painted_map(self, path):
        """The courier map doubles as the postcard's back."""
        gx, gz, hh, slope, field = self.map_layers
        th = self.L["theme"]
        C = lambda h: np.array([int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], float)
        n = fbm(gx, gz, 40, 5)[..., None]
        img = C(th["grass"][0]) * (1 - n) + C(th["grass"][1]) * n
        if th.get("grassy", 1) == 0:
            img = C(th["sand_tint"]) * np.ones_like(n)
            x, z, a, b = th["oasis"]
            k = ss(2.4, 1.2, np.hypot((gx - x) / a, (gz - z) / b))[..., None]
            img = img * (1 - k) + C(th["grass"][0]) * k
        if th.get("snow"):
            img = np.array([232, 238, 246.]) * np.ones_like(n)
        img = img * .72 + np.array([250, 240, 220]) * .28
        g0, g1 = np.gradient(hh)
        img *= np.clip(1 - (g1 + g0) * .55, .72, 1.18)[..., None]
        if field.any():
            cols = np.array([C(c) for c in th["field"]])
            img = np.where(field[..., None] > .5, cols[(np.floor(gx / 7) % 4).astype(int)], img)
        wet = hh < self.water
        depth = np.clip((self.water - hh) / 7, 0, 1)[..., None]
        img = np.where(wet[..., None], C(th["water"][0]) * (1 - depth) + C(th["water"][1]) * depth, img)
        shore = nd.binary_dilation(wet, iterations=2) & ~wet
        img[shore] = img[shore] * .6
        s = self.sdf_half
        paper = np.array([253, 244, 224.])
        for lo, hi, c in ((-99, 1.2, np.array([92, 74, 62.])), (-99, .4, paper)):
            img[(s > lo) & (s < hi)] = c
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)).resize((2048, 2048), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        px = lambda x, z: ((x + HALF) * 4, (z + HALF) * 4)
        for r in self.R.values():
            if r["bridge"]:
                pts = [px(*q) for q in r["line"]]
                d.line(pts, fill=(92, 74, 62), width=int(r["w"] * 4 + 14)); d.line(pts, fill=(236, 214, 178), width=int(r["w"] * 4))
        for key, items in self.inst.items():
            if key.startswith("flora/") and not any(b in key for b in ("bush",)):
                kind = key.split("/")[1].rsplit("_", 1)[0]
                lit, dark = th["leaves"].get(kind, ["#88a050", "#305030"])
                for it in items:
                    x, z = px(it[0], it[2]); q = 7 * it[4]
                    d.ellipse([x - q + 3, z - q + 3, x + q + 3, z + q + 3], fill=tuple(int(v * .8) for v in C(dark)))
                    d.ellipse([x - q, z - q, x + q, z + q], fill=tuple(int(v) for v in C(lit) * .6 + C(dark) * .4))
        roof = C(th["mats"].get("kawara", th["mats"]["roof"]))
        for x, z, yaw, w, dd, hh_, y, full in self.houses:
            c, s_ = math.cos(yaw), math.sin(yaw)
            corner = lambda a, b: px(x + c * a + s_ * b, z - s_ * a + c * b)
            P = [corner(-w / 2, -dd / 2), corner(w / 2, -dd / 2), corner(w / 2, dd / 2), corner(-w / 2, dd / 2)]
            tone = roof * (.92 + .16 * ((x * 7.3) % 1))
            d.polygon([(a + 5, b + 5) for a, b in P], fill=(70, 58, 52))
            d.polygon(P, fill=tuple(int(min(255, v)) for v in tone), outline=(74, 56, 48))
            d.polygon([P[0], P[1], corner(w / 2, 0), corner(-w / 2, 0)], fill=tuple(int(v * .82) for v in tone))
        for k, x, y, z, yaw in self.marks:
            a, b = px(x, z)
            d.ellipse([a - 22, b - 22, a + 22, b + 22], fill=(250, 238, 210), outline=(92, 74, 62), width=5)
        im.resize((1024, 1024), Image.LANCZOS).save(path)

    # ------------------------------------------------------------------ save
    def save(self):
        out = OUT / self.key
        out.mkdir(parents=True, exist_ok=True)
        gz = lambda name, a: (out / name).write_bytes(gzip.compress(a.tobytes(), 6, mtime=0))
        gz("height.bin", self.H.astype("<f4"))
        gz("sdf.bin", np.clip(self.sdf, -8, 24).astype("<f2"))
        gz("splat.bin", (self.splat * 255 + .5).astype(np.uint8)); gz("zone.bin", (np.clip(self.zone, 0, 1) * 255 + .5).astype(np.uint8))
        ax = np.arange(-96, 97) * 32.0
        fx, fz = np.meshgrid(ax, ax)
        far = self.L["ground"](fx, fz)
        inner = np.maximum(np.abs(fx), np.abs(fz))
        far = np.where(inner < 250, far - 14, far)
        edge = (inner == 256)
        rim = np.inf  # the coarse outer land meets the lowest point nearby, so no sky shows through the seam
        for o in np.linspace(-32, 32, 33):
            along_x = np.abs(fz[edge]) == 256
            rim = np.minimum(rim, bilinear(self.H, np.clip(fx[edge] + o * along_x, -256, 256), np.clip(fz[edge] + o * ~along_x, -256, 256)))
        far[edge] = np.maximum(rim, bilinear(self.H, np.clip(fx[edge], -256, 256), np.clip(fz[edge], -256, 256)) - 5) - .3
        gz("far.bin", far.astype("<f4"))
        index, buf, at = {}, [], 0
        for key in sorted(self.inst):
            a = np.array(self.inst[key], "<f4")
            index[key] = [at, len(a)]; buf.append(a); at += len(a)
        gz("instances.bin", np.vstack(buf))
        kind = {}
        parts, at = [], 0
        for mat, dd in sorted(self.mesh.parts.items()):
            p, n, u, c, ix = (np.concatenate(dd[k]) for k in "pnuci")
            ix = ix[:, ::-1]  # Godot winds clockwise
            kind[mat] = [at, len(p), ix.size]
            v = np.hstack([p, n, u, c]).astype("<f4")
            parts += [v.tobytes(), ix.astype("<i4").tobytes()]; at += len(p) * 48 + ix.size * 4
        (out / "extras.bin").write_bytes(gzip.compress(b"".join(parts), 6, mtime=0))
        r, i, p, tan, n = self.spot(self.L["start"][0], self.L["start"][1], "R")
        s = p + n * r["hw"] * .4
        meta = dict(id=self.key, title=self.L["title"], tagline=self.L["tagline"], hour=self.L["hour"], water=self.water, theme=self.L["theme"], kit=self.L["kit"], instances=index, extras=kind,
                    start=dict(position=[float(s[0]), float(r["h"][i]), float(s[1])], yaw=math.atan2(-tan[0], -tan[1])), pickups=self.shops, dropoffs=self.drops, lamps=np.round(self.lamps, 2).tolist(), glows=[[round(float(a), 2), round(float(b), 2), round(float(c), 2), h, e] for a, b, c, h, e in self.glows], animals=self.animals, vendors=self.vendors,
                    colliders=np.round(np.array(self.colliders, float), 3).ravel().tolist(), decks=self.decks, nav=self.nav, traffic=self.traffic(), footways=self.footways(),
                    landmarks=[[k, float(x), float(y), float(z), float(w)] for k, x, y, z, w in self.marks])
        (out / "level.json").write_text(json.dumps(meta, separators=(",", ":"), default=float))
        self.painted_map(out / "map.png")

    def run(self):
        self.shade, self.animals = [], []
        self.roads(); self.settle_landmarks(); self.distance_fields(); self.lots(); self.terrain(); self.walls(); self.bridges()
        for k, x, y, z, yaw in self.marks:
            self.add(k, x, y, z, yaw, color=self.wallcolor())
            if not k.endswith(("torii", "gate")):
                kk, m = k.split("/")
                self.colliders.append([x, y + 4, z, yaw, KIT[kk][m]["w"] * .85, 12, KIT[kk][m]["d"] * .85])
        for key, x, y, z, a, scale in self.places:
            self.add(key, x, float(self.h(x, z)) if y == "ground" else y, z, a, scale, color=self.wallcolor(), seed=.5)
        self.tone = np.random.default_rng(self.L["seed"] + 41)
        self.raise_vendors()
        self.furniture(); self.crops(); self.planting(); self.boats(); self.wildlife(); self.masks()
        self.nav = self.navigation()
        self.save()
        c = {}
        for k, v in self.inst.items():
            g = "houses" if any(s in k for s in ("house", "shop", "block")) else k.split("/")[0]
            c[g] = c.get(g, 0) + len(v)
        return f"{self.key}: {"; ".join(self.report)}; {c}; lamps {len(self.lamps)}; colliders {len(self.colliders)}; extras {self.mesh.triangles()} tris"


def bake(key):
    return Bake(key).run()


if __name__ == "__main__":
    keys = sys.argv[1:] or list(LEVELS)
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(bake, keys):
            print(line)
