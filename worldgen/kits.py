"""Buildings, landmarks and street props for all eight postcard worlds.

    uv run --with numpy worldgen/kits.py      writes game/assets/kits/*.glb + kits.json
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from archi import *
from meshkit import Mesh, R, S, T, hexc, write_glb

OUT = Path(__file__).resolve().parents[1] / "game/assets/kits"
AWN = [(hexc("d6503f"), hexc("fbf2dc")), (hexc("2f7f7a"), hexc("fbf2dc")), (hexc("e2a33a"), hexc("fbf2dc")), (hexc("4a6da7"), hexc("fbf2dc"))]


def foundation(h, deep=5.0, mat="stone", grow=0.06, top=0.42):
    h.m.box((0, (top - deep) / 2, 0), (h.w + grow * 2, top + deep, h.d + grow * 2), mat, (0.95, 0.95, 0.95), skip="y")


def shopfront(h, w, awn, floor_h=3.2):
    """Openings for a shop ground floor plus a closure that dresses them."""
    r = h.r
    dw = 1.15
    side = r.choice([-1, 1])
    du = side * (w / 2 - 1.05)
    ww = w - 2.9
    wu = -side * (w / 2 - 0.65 - ww / 2)
    holes = [(du, 0.12, dw, 2.35, False), (wu, 0.62, ww, 1.95, False)]

    def dress():
        door(h, du, 0.12, dw, 2.35)
        window(h, wu, 0.62, ww, 1.95, frame="shutter", mull=(max(1, int(ww / 1.1)), 0), box=0.0, bar=0.06)
        signboard(h.m, 0, 2.95, w - 0.7, 0.5)
        awning(h.m, wu, 2.68, ww + 0.5, 1.15, awn)
        lantern(h.m, du - side * 0.85, 2.1, 0.02)
    return holes, dress


# =============================================================== Porto Limone

def med_house(seed, w=7.0, d=8.0, floors=3, shop=False, roof="hip", tower=False):
    h = House(seed, w, d)
    m, r = h.m, h.r
    fh = 2.95
    H = fh * floors + 0.35
    foundation(h, top=0.35)
    n = max(2, int(w / 2.15))
    us = bays(w, n, 1.15)
    for side in ("front", "back", "right", "left"):
        front = side == "front"
        sw = w if side in ("front", "back") else d
        sus = us if side in ("front", "back") else bays(d, max(1, int(d / 3.6)), 1.7)
        holes, todo = [], []
        with m(h.face(side)):
            for f in range(floors):
                v = f * fh
                if f == 0 and front and shop:
                    hs, dress = shopfront(h, w, AWN[seed % 4])
                    holes += hs; todo.append(dress)
                    continue
                dk = int(r.integers(len(sus))) if front and f == 0 else -1
                bal = front and f in (1, 2) and r.random() < 0.55
                bk = int(r.integers(len(sus)))
                for i, u in enumerate(sus):
                    if side in ("left", "right") and r.random() < 0.35:
                        continue
                    if i == dk:
                        holes.append((u, 0.12, 1.25, 2.5, True))
                        todo.append(lambda u=u: (door(h, u, 0.12, 1.25, 2.5, glass_top=False), lantern(m, u + 0.95, 2.2, 0)))
                    elif bal and i == bk:
                        holes.append((u, v + 0.15, 1.15, 2.25, False))
                        todo.append(lambda u=u, v=v: (window(h, u, v + .15, 1.15, 2.25, mull=(1, 2), shutters="shutter", sill=False), balcony(h, u, v + .12, 2.1)))
                    else:
                        ww, wh = (0.95, 1.5) if f < floors - 1 or floors < 3 else (0.85, 1.1)
                        arched = f == 0 and r.random() < 0.3
                        holes.append((u, v + 0.95, ww, wh, arched))
                        todo.append(lambda u=u, v=v, ww=ww, wh=wh, a=arched: window(h, u, v + .95, ww, wh, shutters=None if a else "shutter", arched=a, box=0.4 if front else 0.12, sill_mat="stone"))
            wall(m, sw, 0, H, holes, "wall")
            for t in todo:
                t()
            m.box((0, H - 0.12, 0.05), (sw + 0.18, 0.16, 0.2), "trim", CREAM, ch=0.03)
            if floors > 2:
                m.box((0, fh + 0.12, 0.02), (sw + 0.06, 0.1, 0.08), "trim", CREAM)
    if roof == "hip":
        hip_roof(h, H, 1.5 + w * 0.06, 0.5)
    elif roof == "gable":
        gable_roof(h, H, w * 0.2, 0.45, along="x" if seed % 2 else "z", board=None)
    else:  # roof terrace with pergola
        m.poly([(-w / 2, H - .3, d / 2), (w / 2, H - .3, d / 2), (w / 2, H - .3, -d / 2), (-w / 2, H - .3, -d / 2)], "tilefloor")
        for x, z, a, b in ((0, d / 2 - .1, w, .2), (0, -d / 2 + .1, w, .2), (w / 2 - .1, 0, .2, d), (-w / 2 + .1, 0, .2, d)):
            m.box((x, H + .25, z), (a, .7, b), "wall")
            m.box((x, H + .62, z), (a + .08, .08, b + .08), "trim")
        for x in (-w * .32, w * .32):
            for z in (-d * .3, d * .1):
                m.box((x, H + 1.1, z), (.13, 2.6, .13), "wood")
        for i in range(8):
            m.box((-w * .4 + i * w * .8 / 7, H + 2.45, -d * .1), (.08, .1, d * .55), "wood")
        for _ in range(16):
            leaf_tuft(m, r, (r.uniform(-w * .4, w * .4), H + 2.5, r.uniform(-d * .36, d * .15)), .9, 1, hexc("5b8f3e"))
            leaf_tuft(m, r, (r.uniform(-w * .4, w * .4), H + 2.6, r.uniform(-d * .3, d * .2)), .7, 1, hexc("d23f8e"), "bloom")
        leaf_tuft(m, r, (w * .3, H + .9, d * .36), 1.0, 5, hexc("7fae45"))
    if roof != "terrace":
        chimney(m, w * 0.22, H + 0.3, -d * 0.18, 1.7, mat="wall", pots=1)
    if seed % 3 == 0:  # bougainvillea climbing one corner
        for i in range(34):
            t = r.random()
            side = r.choice([-1, 1])
            c = (w / 2 * 0.98 - r.random() * 1.4 * t, 0.3 + t * min(H - 1, 5.6), d / 2 + 0.12)
            leaf_tuft(m, r, c, 0.8, 1, hexc("4f8a3c") if r.random() < 0.45 else hexc("d8408f"), "leaf" if r.random() < 0.3 else "bloom")
    h.crooked(0.05)
    return m


def med_church(seed=0):
    h = House(seed, 11, 18)
    m, r = h.m, h.r
    foundation(h)
    for side in ("front", "back", "right", "left"):
        sw = 11 if side in ("front", "back") else 18
        with m(h.face(side)):
            holes = [(0, .15, 2.4, 4.2, True)] if side == "front" else [(u, 3.6, 1.2, 3.0, True) for u in bays(sw, 4 if sw > 12 else 1, 2.4)]
            if side == "front":
                holes.append((0, 6.6, 1.9, 1.9, True))
            wall(m, sw, 0, 9, holes, "wall", depth=.35)
            for u, v, a, b, _ in holes:
                (door(h, u, v, a, b, depth=.35, glass_top=False) if v < 1 else window(h, u, v, a, b, depth=.35, mull=(1, 3), sill_mat="stone"))
            m.box((0, 8.9, .1), (sw + .4, .3, .4), "trim", ch=.05)
            for s in (-1, 1):
                m.box((s * (sw / 2 - .35), 4.5, .08), (.7, 9, .2), "trim")
    gable_roof(h, 9, 3.0, .4, along="z", board="trim")
    # Baroque front gable
    with m(T(0, 0, 9)):
        g = [(-5.6, 9), (5.6, 9), (5.2, 10.2), (3.4, 10.8), (2.6, 12.4), (1.2, 13.2), (0, 13.6), (-1.2, 13.2), (-2.6, 12.4), (-3.4, 10.8), (-5.2, 10.2)]
        m.prism(g, -.4, .25, "wall", side_mat="trim")
        m.box((0, 14.3, 0), (.12, 1.4, .12), "metal", hexc("d6a94a")); m.box((0, 14.5, 0), (.7, .12, .12), "metal", hexc("d6a94a"))
    # Campanile
    with m(T(8.2, 0, 3)):
        t = House(seed + 1, 4.4, 4.4); t.m = m
        m.box((0, -2, 0), (4.7, 5, 4.7), "stone")
        for side in ("front", "back", "right", "left"):
            with m(t.face(side)):
                holes = [(0, 14.6, 1.9, 3.4, True), (0, 7.5, .8, 1.6, True)]
                wall(m, 4.4, 0, 19.5, holes, "wall", depth=.45)
                window(t, 0, 7.5, .8, 1.6, depth=.45, sill_mat="stone")
                for y in (5.6, 12.6, 19.2):
                    m.box((0, y, .08), (4.8, .3, .35), "trim", ch=.05)
                with m(T(0, 11, .06)):
                    m.lathe([(0, 0)], "trim") if False else None
                    k = [(math.cos(a) * .95, math.sin(a) * .95) for a in np.linspace(0, 2 * math.pi, 25)[:-1]]
                    m.prism(k, 0, .08, "paint", hexc("fff4d8"))
                    m.box((0, .3, .1), (.07, .6, .04), "paint", hexc("2b2f33")); m.box((.22, 0, .1), (.44, .07, .04), "paint", hexc("2b2f33"))
        with m(T(0, 14.8, 0)):
            m.lathe([(.75, 0), (.6, .5), (.4, 1.2), (0, 1.35)], "metal", hexc("b9893c"), 14)
        with m(T(0, 19.5, 0)):
            m.lathe([(2.1, 0), (2.25, .9), (1.7, 2.0), (.55, 2.9), (.45, 3.7), (0, 4.6)], "roof", CREAM, 18)
            m.box((0, 5.2, 0), (.08, 1.3, .08), "metal", hexc("d6a94a"))
    return m


def sailboat(seed):
    m = Mesh(); r = np.random.default_rng(seed)
    hull(m, 6.2, 2.0, hexc(r.choice(["f4f1e6", "2f5f86", "c94c3b"])), hexc("a9794a"))
    m.tube([(0, .6, -.3), (0, 8.2, -.3)], [.07, .04], "paint", hexc("e9dfc8"))
    m.tube([(0, 1.5, -.3), (0, 1.4, 2.6)], [.05, .04], "paint", hexc("e9dfc8"))
    m.tube([(0, 1.6, -.2), (0, 1.62, 2.5)], [.17, .12], "cloth", hexc(r.choice(["2f5f86", "d6503f", "f4f1e6"])))
    return m


def hull(m, L, W, paint, deck):
    """Double-curved small boat hull with a wooden interior, bow toward -Z."""
    n = 10
    prev = None
    for i in range(n + 1):
        t = i / n
        z = L * (t - .5)
        b = W / 2 * (math.sin(math.pi * min(1, t * .62 + .0)) ** .75 if t > 0 else 0.02)
        y1 = .75 + .55 * (1 - t) ** 3
        ring = [np.array([s * b * f, y, z]) for s, f, y in ((-1, 1, y1), (-1, .78, .1), (0, 0, -.45), (1, .78, .1), (1, 1, y1))]
        if prev is not None:
            for k in range(4):
                m.poly([prev[k], ring[k], ring[k + 1], prev[k + 1]], "paint", paint if k in (0, 3) else paint * .7)
            m.poly([prev[0] * (1, 1, 1) - (0, .28, 0), prev[4] - (0, .28, 0), ring[4] - (0, .28, 0), ring[0] - (0, .28, 0)], "planks", deck * 1.6)
            for k in (0, 4):
                m.tube([prev[k], ring[k]], .06, "paint", hexc("efe3c6"), 5)
                q = [prev[k], ring[k], ring[k] - (0, .3, 0), prev[k] - (0, .3, 0)]
                m.poly(q if k else q[::-1], "planks", deck * 1.2)
        prev = ring
    m.poly([prev[0], prev[4], prev[3], prev[2], prev[1]][::-1], "paint", paint * .9)


def rowboat(seed):
    m = Mesh(); r = np.random.default_rng(seed)
    hull(m, 4.0, 1.5, hexc(["3f86a8", "d9583f", "e7b23f", "5c9a63"][seed % 4]), hexc("a9794a"))
    for z in (-.6, .7):
        m.box((0, .55, z), (1.25, .07, .3), "planks", hexc("c99a63") * 1.5)
    return m


def narrowboat(seed):
    m = Mesh(); r = np.random.default_rng(seed)
    c = hexc(["2e5d4b", "8c3230", "2f4f7d"][seed % 3])
    hull(m, 13, 3.0, c, hexc("a9794a"))
    m.box((0, 1.1, 1.0), (2.2, 1.3, 7.2), "paint", hexc("f1e2bf"), ch=.06)
    m.box((0, 1.8, 1.0), (2.5, .1, 7.6), "paint", c * 1.2, ch=.03)
    for s in (-1, 1):
        for i in range(5):
            with m(T(s * 1.11, .95, -1.9 + i * 1.4) @ R("y", s * 90)):
                m.poly([(-.35, 0, .01), (.35, 0, .01), (.35, .55, .01), (-.35, .55, .01)], "glass", (r.random(), .5, .1), uv=[(0, 1), (1, 1), (1, 0), (0, 0)])
    for i in range(6):
        planter_at(m, r, (r.uniform(-.8, .8), 1.86, -2 + i * 1.2), .35)
    return m


def planter_at(m, r, c, s, bloom=None):
    with m(T(*c)):
        m.lathe([(.32 * s, 0), (.42 * s, .55 * s), (.46 * s, .55 * s), (.46 * s, .66 * s), (0, .62 * s)], "paint", hexc("b8653f"), 10)
        leaf_tuft(m, r, (0, .95 * s, 0), 1.05 * s, 4, hexc("5f9440"))
        leaf_tuft(m, r, (0, 1.1 * s, 0), .95 * s, 4, hexc(bloom or r.choice(BLOOMS)), "bloom")


# ================================================================= Tulpendam

def dutch_house(seed, w=5.2, d=9.0, floors=3, shop=False, gable="step"):
    h = House(seed, w, d)
    m, r = h.m, h.r
    fh = 3.0
    H = fh * floors + .2
    foundation(h, top=.5)
    rise = w * .78
    us = bays(w, 3 if w > 5 else 2, .95)
    for side in ("front", "back", "right", "left"):
        front = side == "front"
        sw = w if side in ("front", "back") else d
        holes, todo = [], []
        with m(h.face(side)):
            for f in range(floors):
                v = f * fh
                if front and f == 0:
                    if shop:
                        hs, dress = shopfront(h, w, AWN[seed % 4]); holes += hs; todo.append(dress)
                    else:
                        k = 0 if r.random() < .5 else len(us) - 1
                        for i, u in enumerate(us):
                            if i == k:
                                holes.append((u, .4, 1.1, 2.4, False)); todo.append(lambda u=u: door(h, u, .4, 1.1, 2.4))
                            else:
                                holes.append((u, .85, 1.15, 1.85, False)); todo.append(lambda u=u: window(h, u, .85, 1.15, 1.85, mull=(1, 1), bar=.07, lintel=True, box=.5))
                    continue
                if side in ("left", "right"):
                    if f > 0 and r.random() < .5:
                        u = r.uniform(-d * .25, d * .25)
                        holes.append((u, v + .8, 1, 1.6, False)); todo.append(lambda u=u, v=v: window(h, u, v + .8, 1, 1.6, mull=(1, 1), bar=.07))
                    continue
                for u in us:
                    holes.append((u, v + .75, 1.15, 1.85, False))
                    todo.append(lambda u=u, v=v: window(h, u, v + .75, 1.15, 1.85, mull=(1, 1), bar=.075, lintel=True, box=.3 if front else 0, shutters="shutter" if front and seed % 3 == 0 and w < 5 else None))
            wall(m, sw, 0, H, holes, "wall", depth=.14)
            for t in todo:
                t()
            if front:
                m.box((0, fh + .1, .03), (w, .18, .12), "trim", ch=.02)
    gable_roof(h, H, rise, .0, .0, along="z", board=None, rafters=False, end_walls=True, d=d - .1)
    for s, z in ((1, d / 2), (-1, -d / 2)):
        if s < 0 and gable != "step":
            continue
        if gable == "step":
            n = 5
            out = []
            for i in range(n):
                y0, x = H + rise * i / n + .45, w / 2 * (1 - i / n) + .02
                out += [(x, y0 - rise / n if i else H), (x, y0)]
            top = [(w * .09, H + rise + .75)]
            pts = out + top
            pts = pts + [(-x, y) for x, y in pts[::-1]]
            m.prism(pts, z - .18 * s - .16, z - .18 * s + .16, "wall")
            for i in range(n):
                y0, x = H + rise * i / n + .45, w / 2 * (1 - i / n)
                for t in (-1, 1):
                    m.box((t * (x - w / n * .25), y0 + .05, z - .18 * s), (w / 2 / n + .16, .1, .46), "trim", ch=.02)
            m.box((0, H + rise + .8, z - .18 * s), (w * .18 + .16, .12, .46), "trim", ch=.02)
        elif gable == "bell":
            a = np.linspace(0, 1, 9)
            side_pts = [(w / 2 + .03, H)] + [(w / 2 * (1 - .62 * (t ** .55)) + .0, H + .35 + (rise * .82) * t) for t in a] + [(w * .2, H + rise * .95)]
            arc = [(w * .2 * math.cos(t), H + rise * .95 + w * .16 * math.sin(t)) for t in np.linspace(0, math.pi, 9)][1:-1]
            pts = side_pts + arc + [(-x, y) for x, y in side_pts[::-1]]
            m.prism(pts, z - .34, z + .02, "wall", side_mat="trim")
            m.box((0, H + rise * .93, z + .02), (w * .46, .12, .2), "trim", ch=.02)
            for t in (-1, 1):
                with m(T(t * w * .36, H + .42, z + .02)):
                    m.lathe([(0, -.3), (.3, -.2), (.3, .2), (0, .3)], "trim", CREAM, 10)
        else:  # neck gable with cornice
            pts = [(w / 2 + .03, H), (w / 2 + .03, H + .5), (w * .3, H + .9), (w * .27, H + rise * .85), (0, H + rise * 1.12), (-w * .27, H + rise * .85), (-w * .3, H + .9), (-w / 2 - .03, H + .5), (-w / 2 - .03, H)]
            m.prism(pts, z - .34, z + .02, "wall", side_mat="trim")
            m.box((0, H + rise * .84, z), (w * .62, .14, .3), "trim", ch=.03)
        if s > 0:
            with m(T(0, 0, z + (.02 if gable != "step" else -.02))):
                window(h, 0, H + .55, .95, 1.35, mull=(1, 1), bar=.07, depth=-.03, lintel=False)
                m.box((0, H + rise * .72, .3), (.12, .12, .8), "wood")
    chimney(m, w * .2, H + rise * .4, -d * .22, 2.0, .7, "wall", 2)
    h.crooked(.055)
    return m


def windmill(seed=0):
    m = Mesh(); h = House(seed, 8, 8); h.m = m
    m.lathe([(4.6, -3), (4.6, 0), (4.35, 3.6), (4.2, 3.7)], "wall", CREAM, 16)
    with m(T(0, 0, 4.4)):
        door(h, 0, .1, 1.3, 2.4, depth=0); window(h, 0, 0, .01, .01, depth=0) if False else None
    m.lathe([(5.6, 3.65), (5.6, 3.85), (3.8, 3.86)], "planks", CREAM, 16)
    for a in np.linspace(0, 2 * math.pi, 25)[:-1]:
        m.box((5.5 * math.sin(a), 4.3, 5.5 * math.cos(a)), (.07, 1, .07), "trim")
    for y in (4.35, 4.8):
        ring = [(5.5 * math.sin(a), y, 5.5 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 25)]
        m.tube(ring, .04, "trim", n=5)
    m.lathe([(4.0, 3.8), (3.3, 8), (2.65, 12.2)], "thatch", CREAM, 8, smooth=False)
    for y, rr in ((6.2, 3.55), (9.4, 3.02)):
        for k in range(4):
            with m(R("y", 90 * k + 22.5) @ T(0, 0, rr) @ R("x", -9)):
                window(h, 0, y, .9, 1.2, mull=(1, 1), depth=-.04)
    m.lathe([(2.8, 12.2), (2.9, 12.5), (2.5, 13.8), (1.2, 14.9), (0, 15.2)], "thatch", CREAM, 14)
    m.tube([(0, 13.3, 1.5), (0, 13.5, 3.9)], [.3, .22], "wood")
    return m


def windmill_sails(seed=0):
    m = Mesh()
    m.lathe([(0, -.35), (.4, -.2), (.4, .2), (0, .35)], "wood", n=10)
    for k in range(4):
        with m(R("z", 90 * k)):
            m.box((0, 4.6, 0), (.2, 9.2, .2), "wood")
            for i in range(17):
                m.box((.62, 1.7 + i * .44, .05), (1.3, .05, .05), "trim")
            for x in (.1, .68, 1.27):
                m.box((x, 5.2, .06), (.06, 7.2, .05), "trim")
            m.poly([(.12, 1.7, .1), (1.25, 1.7, .1), (1.25, 8.7, .1), (.12, 8.7, .1)], "cloth", hexc("f0e4cb"))
    return m


def barn(seed=0, w=11, d=16, mat="planks_paint", roof="thatch"):
    h = House(seed, w, d); m = h.m
    foundation(h, top=.6)
    for side in ("front", "back", "right", "left"):
        sw = w if side in ("front", "back") else d
        with m(h.face(side)):
            holes = [(0, .1, 3.6, 3.4, False)] if side in ("front", "back") else [(u, 1.4, 1.1, 1.1, False) for u in bays(sw, 4, 2)]
            wall(m, sw, 0, 4, holes, mat, depth=.12)
            for u, v, a, b, _ in holes:
                if a > 3:
                    for s in (-1, 1):
                        m.box((s * a / 4, v + b / 2, -.06), (a / 2 - .05, b, .08), "shutter")
                        with m(T(s * a / 4, v + b / 2, 0) @ R("z", s * 62)):
                            m.box((0, 0, 0), (3.6, .16, .05), "trim")
                        for y in (.12, b - .12):
                            m.box((s * a / 4, v + y, 0), (a / 2 - .1, .18, .05), "trim")
                else:
                    window(h, u, v, a, b, mull=(1, 1), depth=.12)
    gable_roof(h, 4, 5.2, .7, .5, along="z", mat=roof, wallmat=mat, thick=.32 if roof == "thatch" else .14, sag=.18)
    h.crooked(.06)
    return m


# ================================================================ Hinterberg

def chalet(seed, w=9.5, d=10, floors=2, shop=False, snow=0.0):
    h = House(seed, w, d)
    m, r = h.m, h.r
    foundation(h, top=.3)
    base = 2.8
    fh = 2.65
    H = base + fh * floors - .4
    rise = w * .26
    for side in ("front", "back", "right", "left"):
        front = side == "front"
        sw = w if side in ("front", "back") else d
        with m(h.face(side)):
            us = bays(sw, 3, 1.7)
            holes, todo = [], []
            if front and shop:
                hs, dress = shopfront(h, w, AWN[seed % 4]); holes += hs; todo.append(dress)
            else:
                for i, u in enumerate(us):
                    if front and i == seed % 3:
                        holes.append((u, .1, 1.3, 2.3, True)); todo.append(lambda u=u: (door(h, u, .1, 1.3, 2.3, glass_top=False), lantern(m, u + 1, 2, 0)))
                    elif r.random() < .75:
                        holes.append((u, .95, 1, 1.2, False)); todo.append(lambda u=u: window(h, u, .95, 1, 1.2, shutters="shutter", box=.6 if front else .2))
            wall(m, sw, 0, base, holes, "wall")
            for t in todo:
                t()
            holes, todo = [], []
            for f in range(floors):
                v = base + f * fh
                top = f == floors - 1
                for i, u in enumerate(us if not (top and front) else us):
                    if front and i == 1:
                        holes.append((u, v + .05, 1.3, 2.15, False)); todo.append(lambda u=u, v=v: window(h, u, v + .05, 1.3, 2.15, mull=(1, 2), sill=False, shutters="shutter"))
                    else:
                        holes.append((u, v + .8, .95, 1.2, False)); todo.append(lambda u=u, v=v: window(h, u, v + .8, .95, 1.2, shutters="shutter", box=.8 if front else .3))
            wall(m, sw, base, H, holes, "timber", depth=.13)
            for t in todo:
                t()
            m.box((0, base, .04), (sw + .2, .28, .3), "wood", ch=.03)
            for s in (-1, 1):  # interlocking log ends
                for k in range(int((H - base) / .5)):
                    m.box((s * (sw / 2 - .1), base + .35 + k * .5, .08), (.24, .24, .4), "wood", ch=.03)
            if front:
                for f in range(floors):
                    v = base + f * fh
                    bw, bd = w - .5, 1.25
                    m.box((0, v + .02, bd / 2), (bw, .12, bd), "planks")
                    for s in (-1, 0, 1):
                        m.box((s * bw * .45, v - .22, bd * .35), (.16, .35, bd * .7), "wood", ch=.04)
                    m.box((0, v + .98, bd), (bw, .1, .14), "wood", ch=.02)
                    k = int(bw / .24)
                    for i in range(k + 1):
                        x = -bw / 2 + bw * i / k
                        m.box((x, v + .52, bd), (.15 if i % 2 else .1, .86, .05), "wood", (.95, .95, .95), skip="yY")
                    for i in range(int(bw / .32)):
                        x = -bw / 2 + .2 + i * .32
                        leaf_tuft(m, r, (x, v + 1.03, bd + .12), .42, 2, hexc("5a8c3d"))
                        leaf_tuft(m, r, (x, v + 1.08, bd + .2), .38, 2, hexc("e23b3b") if (seed + f) % 2 else hexc("f283a8"), "bloom")
    gable_roof(h, H, rise, 1.1, 1.6, along="z", wallmat="timber", snow=snow, thick=.2, sag=.09, board="wood")
    with m(T(0, 0, d / 2 + .02)):
        m.box((0, H + rise * .45, .0), (.9, .9, .06), "wood", ch=.02)
        window(h, 0, H + rise * .45 - .35, .7, .7, depth=-.05, mull=(1, 1), sill=False)
    chimney(m, w * .22, H + .9, -d * .12, 1.7, .75, "stone", 0)
    if snow:
        m.box((w * .22, H + 2.68, -d * .12), (.95, .2, .8), "snow", ch=.09)
    for i in range(26):  # stacked firewood
        with m(T(w / 2 + .3, .18 + (i // 9) * .24, -2 + (i % 9) * .26)):
            m.box((0, 0, 0), (.55, .22, .24), "wood", (.8 + .3 * r.random(),) * 3, ch=.06)
    h.crooked(.04)
    return m


def alp_church(seed=0, snow=0.0):
    h = House(seed, 8, 14); m = h.m
    foundation(h)
    for side in ("front", "back", "right", "left"):
        sw = 8 if side in ("front", "back") else 14
        with m(h.face(side)):
            holes = [] if side == "front" else [(u, 1.9, 1, 2.9, True) for u in bays(sw, 4 if sw > 10 else 1, 2)]
            wall(m, sw, 0, 6, holes, "wall", depth=.3)
            for u, v, a, b, _ in holes:
                window(h, u, v, a, b, depth=.3, mull=(1, 3), sill_mat="stone")
    gable_roof(h, 6, 5.6, .5, .4, along="z", mat="shingle", snow=snow)
    with m(T(0, 0, 8.4)):
        t = House(1, 4.2, 4.2); t.m = m
        m.box((0, -2, 0), (4.5, 5, 4.5), "stone")
        for side in ("front", "back", "right", "left"):
            with m(t.face(side)):
                holes = [(0, 12.2, 1.4, 2.2, True)] + ([(0, .15, 1.6, 3, True)] if side == "front" else [])
                wall(m, 4.2, 0, 15.5, holes, "wall", depth=.35)
                if side == "front":
                    door(t, 0, .15, 1.6, 3, depth=.35, glass_top=False)
                window(t, 0, 12.2, 1.4, 2.2, depth=.35, sill_mat="stone")
                k = [(math.cos(a) * .85, 10.4 + math.sin(a) * .85) for a in np.linspace(0, 2 * math.pi, 21)[:-1]]
                m.prism(k, 0, .07, "paint", hexc("27465c"))
                m.box((0, 10.66, .1), (.07, .55, .04), "paint", hexc("e8c25a")); m.box((.2, 10.4, .1), (.4, .07, .04), "paint", hexc("e8c25a"))
                m.poly([(-2.1, 15.5, 0), (2.1, 15.5, 0), (0, 18.4, 0)], "wall")
        with m(T(0, 15.4, 0)):
            m.lathe([(3.0, 0), (2.1, 1.6), (1.3, 4.6), (.6, 9), (0, 13)], "shingle", CREAM, 8, smooth=False)
            if snow:
                m.lathe([(2.2, 1.7), (1.4, 4.7), (.7, 8), (.5, 8)], "snow", (1, 1, 1), 8)
            m.box((0, 13.6, 0), (.09, 1.7, .09), "metal", hexc("d6a94a")); m.box((0, 13.8, 0), (.7, .09, .09), "metal", hexc("d6a94a"))
    return m


# =================================================================== Kasumi

def kawara(h, y, rise, over, w=None, d=None, along="x"):
    """Curved Japanese gable roof."""
    gable_roof(h, y, rise, over, .55, along=along, mat="kawara", wallmat="plasterw", curve=.16, sag=-.10, w=w, d=d, board="wood")


def noren(m, u, v, w, col):
    n = max(3, int(w / .5))
    for i in range(n):
        x0, x1 = u - w / 2 + w * i / n + .02, u - w / 2 + w * (i + 1) / n - .02
        m.poly([(x0, v - .75, .05), (x1, v - .75, .05), (x1, v, .02), (x0, v, .02)], "cloth", col)
    m.box((u, v + .02, .03), (w + .2, .05, .05), "wood")


def chochin(m, x, y, z, col="d8432f", s=1.0):
    """Paper lantern."""
    with m(T(x, y, z) @ S(s)):
        m.lathe([(.1, 0), (.12, .04)], "paint", hexc("201c1a"), 10)
        m.lathe([(.12, .04), (.2, .12), (.235, .28), (.2, .44), (.12, .52)], "glow", hexc(col), 12)
        m.lathe([(.12, .52), (.1, .56), (0, .56)], "paint", hexc("201c1a"), 10)


def lattice(m, u, v, w, hh, z=0.05):
    k = int(w / .13)
    for i in range(k + 1):
        m.box((u - w / 2 + w * i / k, v + hh / 2, z), (.045, hh, .05), "wood", skip="yYz")
    for y in (0, .5, 1):
        m.box((u, v + hh * y, z + .01), (w + .05, .07, .06), "wood", skip="z")


def machiya(seed, w=6.4, d=9, shop=False):
    h = House(seed, w, d)
    m, r = h.m, h.r
    foundation(h, top=.3, grow=.1)
    H1, H2 = 3.0, 5.5
    for side in ("front", "back", "right", "left"):
        front = side == "front"
        sw = w if side in ("front", "back") else d
        with m(h.face(side)):
            holes, todo = [], []
            if front:
                du = (-1) ** seed * (w / 2 - 1.15)
                wu = -du * .42
                ww = w - 3.0
                holes = [(du, .15, 1.5, 2.2, False), (wu, .7, ww, 1.65, False), (0, H1 + .9, w - 1.6, 1.15, False)]
                todo = [lambda: door(h, du, .15, 1.5, 2.2, "wood", step=True), lambda: window(h, wu, .7, ww, 1.65, frame="wood", mull=(3, 0), sill_mat="wood"),
                        lambda: window(h, 0, H1 + .9, w - 1.6, 1.15, frame="wood", mull=(5, 1), sill_mat="wood"),
                        lambda: lattice(m, wu, .72, ww, 1.6) if seed % 2 else lattice(m, 0, H1 + .92, w - 1.6, 1.1),
                        lambda: noren(m, du, 2.42, 1.6, hexc(["27406b", "8d2b2b", "3f5d3a"][seed % 3])),
                        lambda: [chochin(m, x, 2.0, .75) for x in ((du - .95, du + .95) if shop else ())]]
                if shop:
                    todo.append(lambda: signboard(m, wu, 2.72, ww, .46, .08))
            else:
                for f, v in ((0, 1.0), (1, H1 + .9)):
                    if r.random() < .8:
                        u = r.uniform(-sw * .2, sw * .2)
                        holes.append((u, v, 1.5, 1.15, False)); todo.append(lambda u=u, v=v: window(h, u, v, 1.5, 1.15, frame="wood", mull=(1, 1), sill_mat="wood"))
            wall(m, sw, 0, H2, holes, "plasterw" if seed % 3 else "timber", depth=.12)
            for t in todo:
                t()
            m.box((0, .75, .02), (sw, 1.1, .05), "timber", skip="z") if not front else None
            for u in np.linspace(-sw / 2 + .08, sw / 2 - .08, 4):
                m.box((u, H2 / 2, .03), (.16, H2, .1), "wood", skip="z")
            m.box((0, H1, .03), (sw, .2, .1), "wood", skip="z")
    # Lower eave over the street
    with m(T(0, 0, d / 2)):
        slope(m, (-w / 2 - .3, 2.72, 1.35), (w / 2 + .3, 2.72, 1.35), (w / 2 + .3, 3.35, 0), (-w / 2 - .3, 3.35, 0), "kawara", nu=5, nv=3, sag=-.05, curve=.06, thick=.12)
        for x in np.linspace(-w / 2, w / 2, 8):
            with m(T(x, 2.95, .68) @ R("x", 25)):
                m.box((0, 0, 0), (.08, .09, 1.4), "wood")
    kawara(h, H2, 1.9, .95)
    m.box((w * .3, .55, d / 2 + .65), (.75, .5, .4), "wood", ch=.04)
    leaf_tuft(m, r, (w * .3, 1.05, d / 2 + .65), .85, 6, hexc("4f8040"))
    h.crooked(.025)
    return m


def jp_block(seed, w=7, d=9, floors=4):
    """Narrow mid-rise with glowing vertical signs, AC units and an outside stair."""
    h = House(seed, w, d)
    m, r = h.m, h.r
    foundation(h, top=.2)
    fh = 3.0
    H = fh * floors + .8
    signs = ["ff5a7a", "4fd6ff", "ffd24f", "7dff9b", "ff8a3d", "c58bff"]
    for side in ("front", "back", "right", "left"):
        front = side == "front"
        sw = w if side in ("front", "back") else d
        with m(h.face(side)):
            holes, todo = [], []
            for f in range(floors):
                v = f * fh
                if front and f == 0:
                    holes += [(-w * .16, .15, w * .56, 2.45, False), (w * .33, .15, 1.2, 2.3, False)]
                    todo += [lambda: window(h, -w * .16, .15, w * .56, 2.45, frame="metalf", mull=(2, 0), sill=False, bar=.045), lambda: door(h, w * .33, .15, 1.2, 2.3, "shutter"),
                             lambda: signboard(m, 0, 2.95, w - .3, .6, .12)]
                    continue
                if front:
                    holes.append((0, v + .75, w - 1.7, 1.6, False))
                    todo.append(lambda v=v: window(h, 0, v + .75, w - 1.7, 1.6, frame="metalf", mull=(3, 0), bar=.045))
                elif r.random() < .7:
                    u = r.uniform(-sw * .25, sw * .25)
                    holes.append((u, v + .9, 1.6, 1.3, False)); todo.append(lambda u=u, v=v: window(h, u, v + .9, 1.6, 1.3, frame="metalf", mull=(1, 0), bar=.045))
                    if r.random() < .6:
                        x = u + 1.35
                        todo.append(lambda x=x, v=v: (m.box((x, v + 1.0, .25), (.8, .6, .36), "paint", hexc("cfd2cd"), ch=.03), m.box((x - .1, v + 1.0, .44), (.45, .45, .02), "paint", hexc("6b7074"))))
            wall(m, sw, 0, H, holes, "wall", depth=.15)
            for t in todo:
                t()
            m.box((0, H, .0), (sw + .1, .14, .3), "trim")
            for f in range(1, floors):
                m.box((0, f * fh + .05, .02), (sw, .1, .08), "trim", (.85, .85, .85))
            if front:
                x = (-1) ** seed * (w / 2 - .05)
                hs = min(H - 3.6, 6)
                m.box((x, 3.4 + hs / 2, .55), (.22, hs, .85), "metalf", ch=.02)
                c = hexc(signs[seed % 6])
                for s in (-1, 1):
                    m.box((x + s * .115, 3.4 + hs / 2, .55), (.02, hs - .15, .72), "neon", c)
                    for i in range(int(hs / .8)):
                        k = r.uniform(.3, .55)
                        m.box((x + s * .13, 3.75 + i * .8, .55), (.02, .09, k), "neonink")
                        m.box((x + s * .13, 3.95 + i * .8, .55 + r.uniform(-.1, .1)), (.02, .3, .08), "neonink")
                        m.box((x + s * .13, 4.07 + i * .8, .55), (.02, .08, k * .7), "neonink")
    m.poly([(-w / 2, H - .35, d / 2), (w / 2, H - .35, d / 2), (w / 2, H - .35, -d / 2), (-w / 2, H - .35, -d / 2)], "tilefloor", (.7, .7, .7))
    m.lathe([(0, 0)], "paint") if False else None
    with m(T(-w * .2, H + .5, -d * .2)):
        m.lathe([(.85, 0), (.85, 1.7), (.3, 2.0), (0, 2.02)], "paint", hexc("b9c3c4"), 14)
        for s in (-1, 1):
            m.box((s * .6, -.5, 0), (.1, 1.2, .1), "metal", IRON)
    m.box((w * .22, H + .25, d * .1), (1.1, .9, .9), "paint", hexc("c3c6c0"), ch=.04)
    return m


def pagoda(seed=0):
    h = House(seed, 7, 7); m = h.m
    m.box((0, -1.6, 0), (10.5, 4.6, 10.5), "stone")
    y, w = .7, 7.0
    for k in range(4):
        hh = 3.1 - k * .2
        t = House(k, w, w); t.m = m
        for side in ("front", "back", "right", "left"):
            with m(T(0, y, 0) @ t.face(side)):
                a = w * .3
                holes = [(0, .15, a, hh * .72, False)]
                wall(m, w, 0, hh, holes, "plasterw", depth=.15)
                window(t, 0, .15, a, hh * .72, frame="wood", mull=(3, 3), sill=False)
                for u in np.linspace(-w / 2 + .12, w / 2 - .12, 4):
                    m.box((u, hh / 2, .05), (.24, hh, .16), "lacquer")
                m.box((0, hh - .15, .06), (w + .2, .26, .2), "lacquer")
                if k:
                    m.box((0, .5, .55), (w + 1, .08, .08), "lacquer"); m.box((0, .1, .3), (w + 1.1, .12, .7), "lacquer")
        with m(T(0, y, 0)):
            hip_roof(t, hh + .1, 1.55, 1.75, "kawara", w=w, d=w - .02, curve=.28, sag=-.08)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    chochin(m, sx * (w / 2 + 1.4), hh - .75, sz * (w / 2 + 1.4), "ffb545", .8)
        y += hh + 1.05
        w *= .83
    with m(T(0, y + .5, 0)):
        m.lathe([(.35, 0), (.1, .4), (.08, 3.4), (0, 4)], "metal", hexc("d6a94a"), 8)
        for i in range(5):
            with m(T(0, .8 + i * .45, 0)):
                m.lathe([(.12, 0), (.42 - i * .05, .05), (.12, .1)], "metal", hexc("d6a94a"), 12)
    return m


def torii(seed=0):
    m = Mesh()
    for s in (-1, 1):
        m.tube([(s * 3.4, -2, 0), (s * 3.1, 6.2, 0)], [.36, .30], "lacquer", n=12)
        m.lathe([(0, 0)], "stone") if False else None
        with m(T(s * 3.33, -.3, 0)):
            m.lathe([(.55, 0), (.5, .5), (0, .55)], "stone", n=12)
    m.box((0, 4.75, 0), (7.4, .42, .36), "lacquer", ch=.04)
    n = 12
    for i in range(n):
        x0, x1 = -4.7 + 9.4 * i / n, -4.7 + 9.4 * (i + 1) / n
        y0, y1 = 6.15 + .5 * abs(x0 / 4.7) ** 2.4, 6.15 + .5 * abs(x1 / 4.7) ** 2.4
        for dy, t, z, mat in ((0, .42, .5, "lacquer"), (.42, .2, .72, "kawara")):
            a = [(x0, y0 + dy), (x1, y1 + dy), (x1, y1 + dy + t), (x0, y0 + dy + t)]
            m.prism(a, -z / 2, z / 2, mat)
    m.box((0, 5.45, 0), (.7, 1.0, .3), "lacquer"); m.box((0, 5.45, 0), (.5, .8, .34), "paint", hexc("e8c25a"))
    return m


def vending(seed):
    m = Mesh(); r = np.random.default_rng(seed)
    c = hexc(["d8322f", "f2f2ee", "2d6fb3"][seed % 3])
    m.box((0, .95, 0), (1.05, 1.9, .75), "paint", c, ch=.03)
    m.box((0, 1.28, .37), (.88, .95, .04), "glow", hexc("dff2ff"))
    for y in range(3):
        for x in range(6):
            m.box((-.35 + x * .14, 1.0 + y * .3, .41), (.085, .2, .05), "paint", hexc(r.choice(["d8322f", "3f9e5a", "2d6fb3", "f0b429", "7a4b30"])), ch=.015)
    m.box((-.1, .45, .38), (.6, .22, .04), "paint", hexc("22262a"))
    return m


def utility_pole(seed):
    m = Mesh()
    m.tube([(0, -1, 0), (0, 9.2, 0)], [.17, .12], "paint", hexc("8d8a84"), 9)
    for y, w in ((8.7, 2.2), (7.9, 1.8)):
        m.box((0, y, 0), (w, .11, .11), "paint", hexc("6f6b66"))
        for x in (-w * .45, -w * .2, w * .2, w * .45):
            with m(T(x, y + .05, 0)):
                m.lathe([(.05, 0), (.06, .1), (.03, .16), (0, .18)], "paint", hexc("e8e4da"), 6)
    with m(T(.38, 6.2, 0)):
        m.lathe([(.28, 0), (.28, .9), (.2, 1), (0, 1)], "paint", hexc("9aa0a0"), 10)
    m.tube([(0, 5.6, 0), (0, 5.9, .8), (0, 5.8, 1.5)], .035, "metal", IRON, 5)
    m.box((0, 5.72, 1.55), (.2, .08, .5), "glow", hexc("fff0d0"))
    return m


def stone_lantern(seed=0):
    m = Mesh()
    m.lathe([(.38, -.2), (.38, .15), (.2, .2), (.16, .95), (.34, 1.05), (.34, 1.15)], "stone", n=8, smooth=False)
    m.lathe([(.2, 1.15), (.2, 1.5)], "glow", hexc("ffc36a"), 6, smooth=False)
    m.lathe([(.56, 1.48), (.5, 1.56), (.16, 1.85), (.1, 2.0), (0, 2.05)], "stone", n=6, smooth=False)
    return m


# ================================================================== Nordlys

def rorbu(seed, w=6.5, d=9, floors=1, shop=False):
    h = House(seed, w, d)
    m, r = h.m, h.r
    foundation(h, top=.35)
    fh = 2.75
    H = fh * floors + .5
    for side in ("front", "back", "right", "left"):
        front = side == "front"
        sw = w if side in ("front", "back") else d
        with m(h.face(side)):
            holes, todo = [], []
            if front and shop:
                hs, dress = shopfront(h, w, AWN[seed % 4]); holes += hs; todo.append(dress)
            for f in range(floors):
                if front and shop and f == 0:
                    continue
                v = f * fh
                us = bays(sw, 3 if sw > 6 else 2, 1.2)
                for i, u in enumerate(us):
                    if front and f == 0 and i == seed % len(us):
                        holes.append((u, .3, 1.05, 2.15, False)); todo.append(lambda u=u: (door(h, u, .3, 1.05, 2.15, depth=.08), m.box((u, 2.62, .35), (1.7, .1, .8), "wood"), m.box((u, 2.74, .36), (1.8, .18, .9), "snow", ch=.08), lantern(m, u + .85, 2.0, 0)))
                    elif front or r.random() < .75:
                        holes.append((u, v + 1.1, 1.0, 1.2, False)); todo.append(lambda u=u, v=v: (window(h, u, v + 1.1, 1.0, 1.2, mull=(1, 1), bar=.07, depth=.08), m.box((u, v + 1.12, .1), (1.15, .08, .2), "snow", ch=.03)))
            wall(m, sw, 0, H, holes, "clap", depth=.08, reveal="trim")
            for t in todo:
                t()
            for s in (-1, 1):
                m.box((s * (sw / 2 - .07), H / 2, .02), (.18, H, .08), "trim", skip="z")
    gable_roof(h, H, w * .52, .4, .35, along="z", mat="shingle", wallmat="clap", snow=.22, sag=.06)
    with m(T(0, 0, d / 2 + .02)):
        window(h, 0, H + .55, .8, .95, mull=(1, 1), depth=-.04, bar=.06)
    chimney(m, w * .18, H + w * .3, -d * .15, 1.3, .6, "wall", 0)
    m.box((w * .18, H + w * .3 + 1.42, -d * .15), (.75, .2, .62), "snow", ch=.08)
    h.crooked(.03)
    return m


def lighthouse(seed=0):
    m = Mesh(); h = House(seed, 6, 6); h.m = m
    m.lathe([(5.2, -4), (5.0, .3), (3.4, .6)], "stone", n=14, smooth=False)
    y = .5
    for i in range(6):
        r0, r1 = 3.0 - i * .24, 3.0 - (i + 1) * .24
        m.lathe([(r0, y), (r1, y + 2.6)], "paint", hexc("c9362e") if i % 2 == 0 else hexc("f4efe4"), 24)
        y += 2.6
    m.lathe([(2.5, y - .1), (2.6, y + .15), (0, y + .16)], "metal", IRON, 20)
    with m(T(0, y + .15, 0)):
        for a in np.linspace(0, 2 * math.pi, 15)[:-1]:
            m.box((2.4 * math.sin(a), .5, 2.4 * math.cos(a)), (.05, 1, .05), "metal", IRON)
        m.tube([(2.4 * math.sin(a), 1, 2.4 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 21)], .035, "metal", IRON, 5)
        m.lathe([(1.25, 0), (1.25, 2.0)], "glow", hexc("ffd98a"), 10, smooth=False)
        m.lathe([(1.7, 1.95), (1.3, 2.7), (.25, 3.3), (.2, 3.7), (0, 3.8)], "paint", hexc("c9362e"), 16)
    with m(T(0, 0, 3.0)):
        door(h, 0, .5, 1.1, 2.1, depth=-.03)
    return m


def drying_rack(seed=0):
    m = Mesh(); r = np.random.default_rng(seed)
    for z in np.linspace(-4, 4, 5):
        for s in (-1, 1):
            m.tube([(s * 1.7, -.3, z), (-s * .2, 3.9, z)], .07, "wood", n=6)
    for x, y in ((0, 3.6), (-.55, 2.6), (.55, 2.6), (-1.0, 1.7), (1.0, 1.7)):
        m.tube([(x, y, -4.6), (x, y, 4.6)], .05, "wood", n=5)
        for z in np.arange(-4.3, 4.4, .28):
            if r.random() < .85:
                ln = r.uniform(.5, .75)
                m.poly([(x - .09, y - ln, z), (x + .09, y - ln, z), (x + .03, y - .02, z), (x - .03, y - .02, z)], "cloth", hexc("c9b694") * r.uniform(.7, 1.1))
    return m


# ==================================================================== Tamrit

def adobe(seed, w=7.5, d=8.5, floors=2, shop=False):
    h = House(seed, w, d)
    m, r = h.m, h.r
    foundation(h, mat="wall", top=.2, grow=.12)
    fh = 3.1

    def block(cx, cz, bw, bd, y0, hh, is_ground):
        b = House(seed + 7, bw, bd); b.m, b.r = m, r
        with m(T(cx, y0, cz)):
            for side in ("front", "back", "right", "left"):
                front = side == "front"
                sw = bw if side in ("front", "back") else bd
                with m(b.face(side)):
                    holes, todo = [], []
                    if is_ground and front and shop:
                        hs, dress = shopfront(b, bw, AWN[seed % 4]); holes += hs; todo.append(dress)
                    elif is_ground and front:
                        u = (-1) ** seed * bw * .22
                        holes.append((u, .1, 1.5, 2.6, True))
                        todo.append(lambda: (door(b, u, .1, 1.5, 2.6, glass_top=False, depth=.3), m.box((u, 2.95, .04), (2.2, .1, .1), "mosaic"), lantern(m, u + 1.15, 2.3, 0, col=hexc("6b4a22"))))
                        holes.append((-u * 1.1, 1.3, .9, 1.3, True)); todo.append(lambda: (window(b, -u * 1.1, 1.3, .9, 1.3, frame="wood", mull=(2, 3), depth=.3, bar=.035, sill=False)))
                        if r.random() < .5:
                            todo.append(lambda: awning(m, -u * 1.1, 3.0, 1.9, 1.2, AWN[(seed + 1) % 4]))
                    else:
                        for u in bays(sw, 2, 1.8):
                            if r.random() < .7:
                                holes.append((u, 1.1, .8, 1.35, True)); todo.append(lambda u=u: window(b, u, 1.1, .8, 1.35, frame="shutter", mull=(2, 3), depth=.3, bar=.035, sill=False))
                    wall(m, sw, 0, hh, holes, "wall", depth=.3)
                    for t in todo:
                        t()
                    for i, u in enumerate(np.linspace(-sw / 2 + .7, sw / 2 - .7, max(3, int(sw / 1.3)))):  # vigas
                        m.tube([(u, hh - .55, -.1), (u, hh - .55, .42)], .085, "wood", n=7)
                    k = max(4, int(sw / 1.0))
                    for i in range(k):  # soft crenellation
                        x = -sw / 2 + sw * (i + .5) / k
                        m.box((x, hh + .18, -.14), (sw / k * .55, .42, .28), "wall", ch=.09)
            m.poly([(-bw / 2, hh - .15, bd / 2), (bw / 2, hh - .15, bd / 2), (bw / 2, hh - .15, -bd / 2), (-bw / 2, hh - .15, -bd / 2)], "tilefloor")
            for (x, z, a, c) in ((0, bd / 2 - .14, bw, .28), (0, -bd / 2 + .14, bw, .28), (bw / 2 - .14, 0, .28, bd), (-bw / 2 + .14, 0, .28, bd)):
                m.box((x, hh - .05, z), (a, .3, c), "wall", ch=.05)
    block(0, 0, w, d, 0, fh, True)
    if floors > 1:
        s = (-1) ** (seed // 2)
        block(s * w * .17, -d * .12, w * .66, d * .74, fh - .1, fh * .92, False)
        x = -s * w * .3
        for i in range(4):
            m.box((x + (i - 1.5) * .02, fh + 1.0, d * .1 + (i - 1.5) * .9), (.08, 2.2, .08), "wood")
        m.poly([(x - .9, fh + 2.0, d * .36), (x + .9, fh + 2.0, d * .36), (x + .9, fh + 2.15, -d * .25), (x - .9, fh + 2.15, -d * .25)], "cloth", hexc(["c94f3a", "2e7f86", "dfa640"][seed % 3]))
        planter_at(m, r, (x, fh - .1, d * .36), .9)
    h.crooked(.07)
    return m


def kasbah_tower(seed=0):
    m = Mesh(); h = House(seed, 6, 6); h.m = m
    m.box((0, -2, 0), (7, 5, 7), "wall")
    for k, (w, y0, y1) in enumerate(((6.0, 0, 15), (3.4, 15, 19.5))):
        t = House(k, w, w); t.m = m
        for side in ("front", "back", "right", "left"):
            with m(t.face(side)):
                holes = [(0, 9.8, 2.4, 3.2, True)] if k == 0 else [(0, 16.2, 1.2, 2.2, True)]
                if k == 0:
                    holes += [(0, 5, .8, 1.6, True)]
                    if side == "front":
                        holes += [(0, .1, 1.8, 3.0, True)]
                wall(m, w, y0, y1, holes, "wall", depth=.4)
                for u, v, a, b, _ in holes:
                    window(t, u, v, a, b, frame="wood", mull=(3, 4), bar=.045, sill=False, depth=.4) if v > 1 else door(t, u, v, a, b, depth=.4, glass_top=False)
                m.box((0, y1 - 1.0, .06), (w, .7, .14), "mosaic")
                if k == 0:
                    m.box((0, 13.4, .06), (w * .8, .16, .12), "trim"); m.box((0, 9.4, .06), (w * .8, .16, .12), "trim")
                n = 5 if k == 0 else 3
                for i in range(n):
                    x = -w / 2 + w * (i + .5) / n
                    m.box((x, y1 + .25, -.2), (w / n * .6, .7, .4), "wall", ch=.05)
                    m.box((x, y1 + .75, -.2), (w / n * .3, .4, .4), "wall", ch=.05)
        m.box((0, y1 - .1, 0), (w - .1, .1, w - .1), "tilefloor")
    with m(T(0, 19.5, 0)):
        m.lathe([(1.45, 0), (1.55, .7), (1.2, 1.5), (.5, 2.1), (.08, 2.5), (.06, 3.4), (0, 3.6)], "mosaic", CREAM, 18)
        for y, q in ((2.7, .2), (3.05, .14)):
            with m(T(0, y, 0)):
                m.lathe([(0, -q), (q, 0), (0, q)], "metal", hexc("e0b04a"), 10)
    return m


def city_gate(seed=0):
    m = Mesh()
    for s in (-1, 1):
        with m(T(s * 5.6, 0, 0)):
            m.box((0, 2.5, 0), (4.2, 13, 3.6), "wall", ch=.15)
            for y, mat in ((7.6, "mosaic"), (8.3, "trim")):
                m.box((0, y, 0), (4.35, .45, 3.75), mat)
            for i in range(3):
                for z in (-1.45, 1.45):
                    m.box((-1.4 + i * 1.4, 9.4, z), (.8, .9, .6), "wall", ch=.1)
    a = np.linspace(math.pi, 0, 17)
    pts = [(math.cos(t) * 3.6, 4.4 + math.sin(t) * 3.0) for t in a]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        m.prism([(x0, y0), (x1, y1), (x1, 9.0), (x0, 9.0)], -1.3, 1.3, "wall")
    m.box((0, 8.3, 0), (7.2, .5, 2.75), "mosaic")
    for i in range(6):
        m.box((-3 + i * 1.2, 9.35, 0), (.7, .8, 2.4), "wall", ch=.1)
    return m


# =================================================================== Mayari

FLAGS = ["e0523a", "f4c430", "2f8fb0", "f6f0e0", "e88bb0", "5aa05a"]


def star(m, x, y, z, s, col, mat="glow", tails=True):
    """A parol: the five-pointed Christmas star that hangs in every window."""
    pts = [(math.sin(i * math.pi / 5) * (s if i % 2 == 0 else s * .45), math.cos(i * math.pi / 5) * (s if i % 2 == 0 else s * .45)) for i in range(10)][::-1]
    with m(T(x, y, z)):
        for sg in (-1, 1):
            for i in range(10):
                a, b = pts[i], pts[(i + 1) % 10]
                q = [(a[0], a[1], 0), (b[0], b[1], 0), (0, 0, sg * s * .32)]
                m.poly(q if sg > 0 else q[::-1], mat, hexc(col) * (1.0 if i % 2 else .72))
        k = [(math.cos(a) * s * 1.04, math.sin(a) * s * 1.04, 0) for a in np.linspace(0, 2 * math.pi, 17)]
        m.tube(k, s * .035, "paint", hexc("f6e6b0"), 4)
        if tails:
            for sx in (-1, 1):
                for i in range(4):
                    o = (i - 1.5) * s * .07
                    m.poly([(sx * s * .55 + o - .02, -s * .8, .01), (sx * s * .55 + o + .02, -s * .8, .01), (sx * s * .62 + o * 1.8 + .02, -s * 1.55, .02), (sx * s * .62 + o * 1.8 - .02, -s * 1.55, .02)], "cloth", hexc("f4d9a0"))


def parol_lamp(seed=0):
    m = Mesh()
    m.tube([(0, -.4, 0), (0, 3.3, 0), (0, 3.95, .14), (0, 4.1, .52), (0, 3.98, .86)], [.062, .055, .045, .036, .026], "timber", (1.15, 1.1, .9), 7)
    for y in (.6, 1.3, 2.0, 2.7):
        m.box((0, y, 0), (.135, .035, .135), "timber", (.7, .65, .5))
    m.tube([(0, 3.98, .84), (0, 3.86, .84)], .008, "paint", IRON, 4)
    star(m, 0, 3.42, .84, .42, "ffd268")
    return m


def banderitas(seed=0, span=8.0):
    """Fiesta flags, two strings deep, with a parol in the middle."""
    m = Mesh()
    for k, z in enumerate((-.35, .35)):
        n = 22
        sag = lambda t: -(2.2 + .5 * k) * t * (1 - t) * 1.6
        pts = [(span * (i / n - .5), sag(i / n), z * (1 - 2 * abs(i / n - .5) * .6)) for i in range(n + 1)]
        m.tube(pts, .010, "paint", hexc("efe6d0"), 4)
        for i in range(n):
            a, b = np.array(pts[i]), np.array(pts[i + 1])
            a, b = a + (b - a) * .10, b - (b - a) * .10
            c = hexc(FLAGS[(i + k * 3) % 6]); d = np.array([0, -.34, 0]); q = (a + b) / 2
            m.poly([a, a + d, q + d * .72, b + d, b], "cloth", c)
    star(m, 0, -1.55, 0, .34, "ff9a5a")
    return m


def bamboo(m, a, b, r=.05, tint=1.0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    m.tube([a, b], [r, r * .92], "timber", (1.12 * tint, 1.08 * tint, .86 * tint), 7)
    n = int(np.linalg.norm(b - a) / .55)
    for i in range(1, n):
        p = a + (b - a) * i / n; e = (b - a) / np.linalg.norm(b - a) * .018
        m.tube([p - e, p + e], r * 1.14, "timber", (.8, .76, .6), 7)


def thatch(m, r, h, y, rise, over, w, d):
    """Steep nipa roof with shaggy layered eaves."""
    x, z = w / 2 + over, d / 2 + over
    top = max(w, d) * .16
    for k in range(4):
        t0, t1 = k / 4, (k + 1) / 4
        lo = lambda t: (x + (top - x) * t, z + (.10 - z) * t, y + (rise) * t)
        (x0, z0, y0), (x1, z1, y1) = lo(t0), lo(t1)
        y0 -= .16; drop = .12
        for s in (0, 1):
            for sg in (-1, 1):
                a0, a1, b0, b1 = (x0, x1, z0, z1) if s == 0 else (z0, z1, x0, x1)
                with m(R("y", (0 if s == 0 else 90) + (0 if sg > 0 else 180))):
                    n = 7
                    for i in range(n):
                        u0, u1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
                        j0, j1 = r.uniform(-.06, .06), r.uniform(-.06, .06)
                        c = np.array([1, 1, 1]) * r.uniform(.86, 1.10) * (.84 + .07 * k)
                        m.poly([(u0 * a0, y0 + j0, b0), (u1 * a0, y0 + j1, b0), (u1 * a1, y1, b1), (u0 * a1, y1, b1)], "thatch", c)
                        m.poly([(u0 * a0, y0 + j0 - drop, b0 - .04), (u1 * a0, y0 + j1 - drop, b0 - .04), (u1 * a0, y0 + j1, b0), (u0 * a0, y0 + j0, b0)], "thatch", c * .62)
                    m.poly([(-a0, y0 - drop, b0 - .04), (a0, y0 - drop, b0 - .04), (a1, y1 - .22, b1), (-a1, y1 - .22, b1)][::-1], "wood", (.7, .62, .5))
    along = (lambda t: (t, y + rise + .05, 0)) if w >= d else (lambda t: (0, y + rise + .05, t))
    e = top * 1.08 if w >= d else d * .0 + .5
    m.tube([along(-e), along(0), along(e)], [.13, .16, .13], "thatch", (.75, .72, .62), 7)


def nipa_hut(seed, w=6.0, d=6.0):
    """Bahay kubo: bamboo on stilts under a tall thatched roof."""
    h = House(seed, w, d); m, r = h.m, h.r
    f = 1.15
    ww, dd = w - .9, d - 1.0
    for x in np.linspace(-ww / 2, ww / 2, 3):
        for z in np.linspace(-dd / 2, dd / 2, 3):
            bamboo(m, (x, -3.5, z), (x, f + (2.5 if abs(x) > .1 or abs(z) > .1 else 0), z), .075, .9)
    m.box((0, f, .3), (ww + .3, .10, dd + .9), "planks", (1.1, 1.02, .82))
    g = House(seed + 3, ww, dd); g.m, g.r = m, r
    for side in ("front", "back", "right", "left"):
        front = side == "front"
        sw = ww if side in ("front", "back") else dd
        with m(g.face(side)):
            du = (-1) ** seed * sw * .22
            holes = [(du, f + .06, .95, 2.0, False), (-du * 1.15, f + .85, 1.35, 1.0, False)] if front else [(0, f + .85, min(1.6, sw * .4), 1.0, False)]
            wall(m, sw, f, f + 2.45, holes, "timber", depth=.08, col=(1.16, 1.10, .84))
            for u, v, a, b, _ in holes:
                if v < f + .2:
                    m.poly([(u - a / 2, v, -.05), (u + a / 2, v, -.05), (u + a / 2, v + b, -.05), (u - a / 2, v + b, -.05)], "glass", (r.random(), .8, .3), uv=[(0, 1), (1, 1), (1, 0), (0, 0)])
                    continue
                m.poly([(u - a / 2, v, -.05), (u + a / 2, v, -.05), (u + a / 2, v + b, -.05), (u - a / 2, v + b, -.05)], "glass", (r.random(), .5, .3), uv=[(0, 1), (1, 1), (1, 0), (0, 0)])
                with m(T(u, v + b + .04, .05) @ R("x", -52)):  # awning window propped on a stick
                    m.box((0, -b / 2, 0), (a + .14, b + .06, .05), "thatch", (1.02, .98, .82))
                    for s in (-1, 1):
                        m.box((s * (a / 2 + .04), -b / 2, .035), (.05, b + .08, .04), "timber", (.8, .74, .56))
                m.tube([(u + a * .4, v + .04, .06), (u + a * .4, v + b * .46, b * .74)], .018, "timber", n=5)
            for u in np.arange(-sw / 2, sw / 2 + .01, .42):
                m.box((u, f + 1.22, .025), (.045, 2.45, .05), "timber", (.92, .84, .62), skip="yYz")
            for y in (f + .1, f + .82, f + 2.4):
                m.box((0, y, .04), (sw + .1, .07, .07), "timber", (.80, .72, .52))
            if front:
                for i in range(5):  # ladder steps to the porch
                    m.box((du, .10 + i * .23, 1.42 - i * .20), (1.05, .05, .20), "planks", (1.05, .98, .8))
                for s in (-1, 1):
                    bamboo(m, (du + s * .56, -.2, 1.62), (du + s * .56, f + .1, .52), .045)
                for x0, x1 in (((-sw / 2, du - .58), (du + .58, sw / 2))):
                    if x1 - x0 > .3:
                        for y in (.45, .85):
                            bamboo(m, (x0, f + y, .72), (x1, f + y, .72), .030)
                        for x in np.linspace(x0, x1, max(2, int((x1 - x0) / .5))):
                            bamboo(m, (x, f, .72), (x, f + .87, .72), .026)
                star(m, -du * .2, f + 2.0, .55, .22, ["ffd268", "ff8f6a", "9fe0c0"][seed % 3])
    thatch(m, r, h, f + 2.42, 2.5 + .2 * (seed % 2), .85, ww, dd)
    for i in range(3):
        planter_at(m, r, (r.uniform(-w * .45, w * .45), .22, d / 2 + .1), .55)
    leaf_tuft(m, r, (-w * .5, .7, d * .2), 1.5, 5, hexc("5f9a40"))
    h.crooked(.05)
    return m


def capiz(h, u, v, w, hh, z=0.05):
    """A sliding capiz-shell window over a balustered ventanilla."""
    m = h.m
    window(h, u, v + .62, w, hh - .62, frame="wood", mull=(max(3, int(w / .30)), 4), bar=.028, sill_mat="wood", depth=.10)
    m.box((u, v + .60, z), (w + .16, .09, .16), "wood")
    for s in (-1, 1):  # two of the shell panels slid shut
        pw = w * .30
        x = u + s * (w / 2 - pw / 2)
        m.box((x, v + .62 + (hh - .62) / 2, -.03), (pw, hh - .70, .05), "wood", skip="z")
        nx, ny = max(2, round(pw / .19)), max(5, round((hh - .7) / .19))
        for i in range(nx):
            for j in range(ny):
                a, b = x - pw / 2 + pw * i / nx + .014, v + .66 + (hh - .70) * j / ny + .012
                c, d = a + pw / nx - .028, b + (hh - .70) / ny - .024
                m.poly([(a, b, .0), (c, b, .0), (c, d, .0), (a, d, .0)], "paint", hexc("f3ead4") * (.90 + .10 * ((i * 3 + j * 5 + int(w * 9)) % 4) / 3))
    k = max(4, int(w / .20))
    for i in range(k + 1):
        with m(T(u - w / 2 + w * i / k, v + .06, z - .01)):
            m.lathe([(.022, 0), (.045, .13), (.018, .25), (.040, .38), (.024, .50)], "trim", CREAM, 6)
    m.box((u, v + .02, z), (w + .16, .07, .14), "wood")


def bahay_na_bato(seed, w=8.4, d=9, shop=False, roof="roof"):
    """Stone below, timber and shell windows above, one great hipped roof."""
    h = House(seed, w, d); m, r = h.m, h.r
    foundation(h, top=.32)
    H1, H2 = 3.25, 6.35
    for side in ("front", "back", "right", "left"):
        front = side == "front"
        sw = w if side in ("front", "back") else d
        with m(h.face(side)):
            holes, todo = [], []
            if front and shop:
                hs, dress = shopfront(h, w, AWN[seed % 4]); holes += hs; todo.append(dress)
            elif front:
                holes = [(0, .12, 1.9, 2.7, True), (-w * .32, 1.0, 1.0, 1.55, True), (w * .32, 1.0, 1.0, 1.55, True)]
                todo.append(lambda: (door(h, 0, .12, 1.9, 2.7, mat="wood", glass_top=False, depth=.28), lantern(m, 1.35, 2.3, 0), [window(h, s * w * .32, 1.0, 1.0, 1.55, frame="wood", mull=(3, 0), depth=.28, sill_mat="stone") for s in (-1, 1)]))
            else:
                for u in bays(sw, 2, 2.2):
                    holes.append((u, 1.1, .95, 1.4, True)); todo.append(lambda u=u: window(h, u, 1.1, .95, 1.4, frame="wood", mull=(3, 0), depth=.28, sill_mat="stone"))
            wall(m, sw, 0, H1, holes, "wall", depth=.28)
            for t in todo:
                t()
            for s in (-1, 1):
                m.box((s * (sw / 2 - .22), H1 / 2, .05), (.48, H1, .16), "stone", ch=.02)
            m.box((0, H1, .22), (sw + .72, .22, .55), "wood")
        with m(h.face(side) @ T(0, 0, .30)):
            uw = sw + .60
            n = max(2, int(uw / 2.5))
            us = np.linspace(-uw / 2 + uw / n / 2, uw / 2 - uw / n / 2, n)
            bw = uw / n - .62
            wall(m, uw, H1, H2, [(u, H1 + .82, bw, 1.76, False) for u in us], "planks_paint", depth=.10)
            for u in us:
                capiz(h, u, H1 + .20, bw, 2.38)
                k = max(3, int(bw / .22))
                for i in range(k):  # pierced transom
                    with m(T(u - bw / 2 + bw * (i + .5) / k, H2 - .30, .03)):
                        m.prism([(-.07, 0), (0, -.09), (.07, 0), (0, .09)], 0, .03, "trim")
            for i in range(n + 1):
                m.box((-uw / 2 + uw * i / n, (H1 + H2) / 2, .05), (.20, H2 - H1, .14), "wood")
            m.box((0, H2 - .06, .06), (uw + .1, .16, .18), "wood")
    hip_roof(h, H2, 2.5, 1.05, mat=roof, w=w + .6, d=d + .6, curve=.10)
    for s in (-1, 1):
        star(m, s * w * .27, H1 + 2.65, d / 2 + .85, .26, ["ffd268", "ff8f6a", "9fe0c0", "ffb0c8"][(seed + s) % 4])
    if not shop:
        for s in (-1, 1):
            planter_at(m, r, (s * 1.7, .3, d / 2 + .35), .7)
    h.crooked(.04)
    return m


def barrio_house(seed, w=6.6, d=8, floors=1, shop=False):
    """Hollow-block house in a happy colour with a tin roof; the shop is a sari-sari store."""
    h = House(seed, w, d); m, r = h.m, h.r
    foundation(h, top=.25)
    fh = 2.95; H = fh * floors + .15
    for side in ("front", "back", "right", "left"):
        front = side == "front"
        sw = w if side in ("front", "back") else d
        with m(h.face(side)):
            holes, todo = [], []
            for f in range(floors):
                v = f * fh
                if f == 0 and front and shop:
                    ww = w - 2.6; wu = (-1) ** seed * .85; du = -(-1) ** seed * (w / 2 - .95)
                    holes += [(du, .12, 1.05, 2.25, False), (wu, .95, ww, 1.55, False)]

                    def sari(ww=ww, wu=wu, du=du):
                        door(h, du, .12, 1.05, 2.25, "wood")
                        window(h, wu, .95, ww, 1.55, frame="wood", mull=(1, 0), box=0)
                        m.box((wu, .90, .22), (ww + .2, .08, .55), "wood")
                        k = int(ww / .16)
                        for i in range(k + 1):  # grille
                            m.box((wu - ww / 2 + ww * i / k, 1.72, .06), (.018, 1.55, .018), "metal", hexc("f4f0e4"), skip="yY")
                        for i in range(int(ww / .13)):  # sachets hung in strips
                            c = hexc(FLAGS[(i * 5 + seed) % 6])
                            x = wu - ww / 2 + .10 + i * .13
                            L = r.uniform(.35, .85)
                            for j in range(int(L / .11)):
                                m.poly([(x - .045, 2.42 - j * .11 - .10, .10), (x + .045, 2.42 - j * .11 - .10, .10), (x + .045, 2.42 - j * .11, .10), (x - .045, 2.42 - j * .11, .10)], "paint", c * (.85 + .3 * (j % 2)))
                        for i in range(5):
                            with m(T(wu - ww * .4 + i * ww * .2, .94, .30)):
                                m.lathe([(.07, 0), (.085, .05), (.085, .20), (.05, .24), (.05, .27)], "paint", hexc(["d8432f", "f2c23a", "e88bb0", "7fb84a", "f6f0e0"][i]), 9)
                        signboard(m, 0, 2.95, w - .7, .5)
                        with m(T(0, 0, 0)):
                            slope(m, (-w / 2 - .1, 2.45, 1.7), (w / 2 + .1, 2.45, 1.7), (w / 2 + .1, 2.72, .05), (-w / 2 - .1, 2.72, .05), "tin", nu=4, nv=2, sag=.02, thick=.05)
                        for s in (-1, 1):
                            m.box((s * (w / 2 - .05), 1.2, 1.58), (.08, 2.5, .08), "timber")
                    todo.append(sari)
                    continue
                us = bays(sw, 2 if sw < 7.5 else 3, 1.45)
                dk = int(r.integers(len(us))) if front and f == 0 else -1
                for i, u in enumerate(us):
                    if i == dk:
                        holes.append((u, .12, 1.05, 2.3, False)); todo.append(lambda u=u: (door(h, u, .12, 1.05, 2.3), awning(m, u, 2.95, 1.8, .9, AWN[(seed + 1) % 4], .25)))
                    elif front or r.random() < .7:
                        holes.append((u, v + .95, 1.25, 1.25, False)); todo.append(lambda u=u, v=v: window(h, u, v + .95, 1.25, 1.25, frame="trim", mull=(1, 6), bar=.03, box=.4 if front else 0))
            wall(m, sw, 0, H, holes, "wall")
            for t in todo:
                t()
            m.box((0, .45, .02), (sw + .02, .9, .05), "trim", (.8, .84, .86), skip="z") if front and not shop else None
            if floors > 1 and front:
                m.box((0, fh + .02, .45), (sw, .14, .95), "trim")
                railing(m, sw - .1, .9, fh + .08, mat="paint", col=hexc(["f6f0e0", "2f7f7a", "e0523a"][seed % 3]))
    gable_roof(h, H, 1.15, .65, .5, along="x" if seed % 2 else "z", mat=["tinblue", "tingrey", "tin"][seed % 3], board="trim", thick=.06, sag=.02)
    if seed % 2:
        with m(T(w * .28, H + .5, -d * .18)):
            m.lathe([(.42, 0), (.45, .1), (.45, .95), (.30, 1.12), (0, 1.16)], "paint", hexc("4a90b8"), 14)
    star(m, -w * .3, 2.35, d / 2 + .42, .24, ["9fe0c0", "ffd268", "ff8f6a"][seed % 3])
    h.crooked(.04)
    return m


def mayari_church(seed=0):
    """Earthquake baroque: a broad gabled face, scroll buttresses and a stepped belfry."""
    h = House(seed, 12, 22); m = h.m
    foundation(h, top=.5, grow=.3)
    G = hexc("d9b25a")
    for side in ("front", "back", "right", "left"):
        sw = 12 if side in ("front", "back") else 22
        with m(h.face(side)):
            holes = [(0, .15, 2.6, 4.4, True), (-3.6, 5.0, 1.2, 2.2, True), (3.6, 5.0, 1.2, 2.2, True), (0, 6.3, 1.5, 1.5, True)] if side == "front" else [(u, 4.0, 1.2, 2.3, True) for u in bays(sw, 5 if sw > 15 else 1, 2.6)]
            wall(m, sw, 0, 8.6, holes, "stone_light", depth=.55)
            for u, v, a, b, _ in holes:
                door(h, u, v, a, b, mat="wood", depth=.55, glass_top=False) if v < 1 else window(h, u, v, a, b, depth=.55, mull=(1, 3), frame="wood", sill_mat="stone")
            m.box((0, 8.5, .14), (sw + .5, .34, .5), "stone", ch=.05)
            if side == "front":
                for x in (-5.4, -2.1, 2.1, 5.4):
                    for z in (.24,):
                        m.box((x, .55, z), (.95, 1.1, .62), "stone", ch=.04)
                        with m(T(x, 1.1, z)):
                            m.lathe([(.34, 0), (.30, .2), (.29, 6.6), (.42, 6.9), (.42, 7.2)], "trim", CREAM, 12)
                m.box((0, 5.0, .10), (sw + .1, .26, .34), "stone", ch=.04)
            elif sw > 15:
                for x in (-9.2, -4.4, 0, 4.4, 9.2):  # stepped scroll buttresses
                    with m(T(x, 0, 0) @ R("y", 90)):
                        m.prism([(-2.6, -1), (0.2, -1), (.2, 8.0), (-.5, 8.0), (-.7, 6.6), (-1.35, 5.6), (-1.45, 4.0), (-2.1, 3.0), (-2.3, 1.4), (-2.6, 1.2)][::1], -.55, .55, "stone")
    gable_roof(h, 8.6, 3.6, .3, .1, along="z", mat="tin", board=None)
    with m(T(0, 0, 11)):
        c = [(-6.1, 8.6), (6.1, 8.6), (6.0, 9.6), (5.0, 10.0), (4.6, 11.4), (3.4, 11.9), (3.0, 13.2), (1.6, 13.7), (1.0, 14.8), (0, 15.1), (-1.0, 14.8), (-1.6, 13.7), (-3.0, 13.2), (-3.4, 11.9), (-4.6, 11.4), (-5.0, 10.0), (-6.0, 9.6)]
        m.prism(c, -.5, .42, "stone_light", side_mat="stone")
        for x, y in ((-5.6, 10.0), (5.6, 10.0), (-3.9, 12.2), (3.9, 12.2)):
            with m(T(x, y, 0)):
                m.lathe([(.28, -.3), (.16, 0), (.30, .35), (.18, .7), (0, 1.15)], "stone", CREAM, 10)
        with m(T(0, 11.4, .44)):
            star(m, 0, 0, 0, .95, "ffd268")
        m.box((0, 15.9, 0), (.12, 1.5, .12), "metal", G); m.box((0, 16.1, 0), (.75, .12, .12), "metal", G)
    with m(T(-9.6, 0, 6.5)):  # belfry of shrinking octagons
        y = 0
        m.lathe([(3.5, -4), (3.5, .5), (3.2, .6)], "stone", CREAM, 8, smooth=False)
        for i, (rad, hh) in enumerate(((3.0, 5.2), (2.6, 4.4), (2.15, 3.8), (1.6, 2.8))):
            m.lathe([(rad, y), (rad, y + hh), (rad + .28, y + hh), (rad + .28, y + hh + .28), (rad - .3, y + hh + .34)], "stone_light", CREAM, 8, smooth=False)
            for k in range(8):
                a = (k + .5) * 45
                with m(R("y", a) @ T(0, 0, rad * math.cos(math.pi / 8) + .02)):
                    ow, oh = rad * .34, hh * .56
                    pts = [(-ow, y + hh * .2), (ow, y + hh * .2), (ow, y + hh * .2 + oh * .7)] + [(math.cos(t) * ow, y + hh * .2 + oh * .7 + math.sin(t) * ow) for t in np.linspace(.3, math.pi - .3, 6)] + [(-ow, y + hh * .2 + oh * .7)]
                    if i or k % 2:
                        m.poly([(p[0], p[1], .02) for p in pts], "paint", hexc("4a3a34") if i else hexc("6a5446"))
                    m.tube([(p[0], p[1], .05) for p in pts[2:]], .07, "stone", n=5)
            y += hh + .3
        with m(T(0, y, 0)):
            m.lathe([(1.75, 0), (1.55, .7), (1.0, 1.5), (.35, 2.1), (.28, 2.6), (0, 3.2)], "tin", CREAM, 16)
            m.box((0, 3.8, 0), (.1, 1.3, .1), "metal", G); m.box((0, 3.95, 0), (.6, .1, .1), "metal", G)
    return m


def court(seed=0):
    """The barangay basketball court, heart of every town."""
    m = Mesh(); r = np.random.default_rng(seed)
    m.box((0, -.6, 0), (11, 1.4, 18), "capstone", (.62, .74, .70))
    line = hexc("fbf3dc")
    y = .108
    for x, z, a, b in ((0, 8.6, 10.4, .09), (0, -8.6, 10.4, .09), (5.2, 0, .09, 17.2), (-5.2, 0, .09, 17.2), (0, 0, 10.4, .09), (1.8, 6.4, .08, 4.4), (-1.8, 6.4, .08, 4.4), (0, 4.2, 3.6, .08), (1.8, -6.4, .08, 4.4), (-1.8, -6.4, .08, 4.4), (0, -4.2, 3.6, .08)):
        m.box((x, y, z), (a, .012, b), "paint", line)
    for rad, z0 in ((1.6, 0), (1.8, 4.2), (1.8, -4.2)):
        pts = [(math.cos(a) * rad, y + .006, z0 + math.sin(a) * rad) for a in np.linspace(0, 2 * math.pi, 33)]
        m.tube(pts, .035, "paint", line, 4)
    for sg in (-1, 1):
        with m(R("y", 0 if sg > 0 else 180) @ T(0, 0, -8.9)):
            m.tube([(0, -.4, -.4), (0, 2.6, -.4), (0, 3.4, .5)], [.09, .08, .07], "paint", hexc("2f6f9a"), 8)
            m.box((0, 3.55, .55), (1.9, 1.15, .06), "paint", hexc("f8f2e2"))
            for x, yy, a, b in ((0, 3.40, .62, .05), (0, 3.80, .62, .05), (-.3, 3.6, .05, .44), (.3, 3.6, .05, .44), (0, 2.99, 1.9, .06), (0, 4.11, 1.9, .06), (-.93, 3.55, .06, 1.15), (.93, 3.55, .06, 1.15)):
                m.box((x, yy, .59), (a, b, .02), "paint", hexc("d8432f"))
            k = [(math.cos(a) * .24, 3.25, .86 + math.sin(a) * .24) for a in np.linspace(0, 2 * math.pi, 15)]
            m.tube(k, .018, "metal", hexc("e8602c"), 5)
            for i in range(14):
                a = i * 2 * math.pi / 14
                m.tube([(math.cos(a) * .24, 3.24, .86 + math.sin(a) * .24), (math.cos(a + .3) * .14, 2.84, .86 + math.sin(a + .3) * .14)], .006, "paint", line, 3)
    for k in range(3):  # painted bench seats
        m.box((-6.4 - k * .55, .30 + k * .34, 0), (.5, .10, 11), "planks", ch=.02)
        for z in np.linspace(-5, 5, 5):
            m.box((-6.4 - k * .55, k * .17 - .1, z), (.40, .8 + k * .34, .14), "stone")
    with m(T(1.4, .23, 2.2)):
        m.lathe([(0, -.12), (.07, -.10), (.12, 0), (.07, .10), (0, .12)], "paint", hexc("d8682c"), 14)
    return m


def kiosk(seed=0):
    """Plaza bandstand with a fluted tin roof."""
    m = Mesh()
    m.lathe([(3.5, -1.5), (3.5, .35), (3.3, .45), (3.0, .45), (3.0, .75), (0, .75)], "stone", CREAM, 8, smooth=False)
    for i in range(8):
        a = (i + .5) * math.pi / 4
        x, z = math.cos(a) * 2.6, math.sin(a) * 2.6
        with m(T(x, .75, z)):
            m.lathe([(.16, 0), (.10, .2), (.09, 2.4), (.18, 2.6)], "trim", CREAM, 8)
        if i != 1:
            b = a + math.pi / 4
            for y in (1.15, 1.6):
                m.tube([(x, y, z), (math.cos(b) * 2.6, y, math.sin(b) * 2.6)], .035, "trim", n=5)
    with m(T(0, 3.3, 0) @ R("y", 0)):
        m.lathe([(3.3, 0), (3.2, .16), (1.9, .9), (.75, 1.5), (.7, 2.2), (.9, 2.25), (0, 3.0)], "tin", CREAM, 16)
        m.lathe([(0, .02), (3.25, .02)], "wood", (.8, .7, .6), 16)
    for i in range(8):
        a = i * math.pi / 4
        star(m, math.cos(a) * 3.0, 2.95, math.sin(a) * 3.0, .22, FLAGS[i % 3] if i % 2 else "ffd268", tails=False)
    return m


def bangka(seed=0, sail=False):
    """Double-outrigger boat, painted like a sweet wrapper."""
    m = Mesh(); r = np.random.default_rng(seed)
    c = hexc(["f6f0e0", "2f8fb0", "f4c430", "e0523a"][seed % 4]); trim = hexc(["e0523a", "f4c430", "2f7f7a", "f6f0e0"][seed % 4])
    hull(m, 7.4, 1.05, c, hexc("a9794a"))
    m.tube([(0, .95, 3.4), (0, .7, 3.7)], [.10, .05], "paint", trim, 6)
    m.tube([(0, 1.2, -3.55), (0, 1.75, -4.2)], [.12, .03], "paint", trim, 6)
    for sx in (-1, 1):
        m.tube([(sx * .50, .74, z) for z in np.linspace(-2.6, 3.2, 7)], .055, "paint", trim, 5)
        pts = [(sx * 2.5, .02 + .35 * abs(t) ** 3, t * 3.3) for t in np.linspace(-1, 1, 9)]
        m.tube(pts, [.045, .07, .075, .08, .08, .08, .075, .07, .045], "timber", (1.2, 1.15, .92), 7)
    for z in (-1.5, 1.6):
        m.tube([(-2.5, .10, z), (-1.5, .85, z), (0, 1.02, z), (1.5, .85, z), (2.5, .10, z)], .048, "timber", (1.1, 1.0, .8), 6)
    if sail:
        m.tube([(0, .6, -.4), (0, 5.8, -.4)], [.06, .04], "timber", (1.1, 1, .8), 6)
        cols = [hexc(q) for q in ("e0523a", "f4c430", "2f8fb0", "f6f0e0")]
        A, B, C_ = np.array([.05, .95, -2.6]), np.array([.05, 6.3, .2]), np.array([.55, 1.15, 2.7])
        n = 7
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            a, b, c1, d = A + (B - A) * t0, A + (B - A) * t1, C_ + (B - C_) * t1, C_ + (B - C_) * t0
            m.poly([a, d, c1, b], "cloth", cols[(i + seed) % 4])
        m.tube([A, B], .04, "timber", n=5); m.tube([A, C_], .04, "timber", n=5)
    else:
        for x in (-.48, .48):
            for z in (-.9, 1.5):
                m.box((x, 1.25, z), (.045, 1.1, .045), "timber")
        k = [(math.cos(a) * .78, 1.72 + math.sin(a) * .28) for a in np.linspace(0, math.pi, 8)]
        for a, b in zip(k, k[1:]):
            m.poly([(a[0], a[1], 1.75), (a[0], a[1], -1.15), (b[0], b[1], -1.15), (b[0], b[1], 1.75)], "cloth", [trim, hexc("f6f0e0")][k.index(a) % 2])
    return m


def karst(seed=0, rad=10.0, hh=30.0):
    """Limestone tower with a wave-cut foot and a shaggy green crown."""
    m = Mesh(); r = np.random.default_rng(seed)
    n, k = 30, 20
    ph = r.uniform(0, 9, 6)

    def pt(i, j):
        a, t = 2 * math.pi * i / n, j / k
        prof = (.80 if t < .06 else (.80 + (t - .06) * 3.2 if t < .16 else 1.12 - .30 * (t - .16) - .62 * max(0, t - .72) ** 1.6 * 4))
        lobes = 1 + .20 * math.sin(a * 2 + ph[0]) + .13 * math.sin(a * 5 + ph[1] + t * 2) + .07 * math.sin(a * 9 + ph[2] - t * 5) + .05 * math.sin(t * 34 + a * 3 + ph[3])
        q = rad * max(prof, .02) * lobes
        return np.array([math.cos(a) * q + 1.6 * math.sin(t * 2.4 + ph[4]), -7 + t * (hh + 7) * (1 + .10 * math.sin(a * 3 + ph[5]) * t), math.sin(a) * q * .82])
    P = [[pt(i % n, j) for i in range(n + 1)] for j in range(k + 1)]
    for j in range(k):
        t = j / k
        for i in range(n):
            tone = (.62 if t < .24 and P[j][i][1] < 1.2 else 1.0) * (.92 + .16 * ((i * 7 + j * 3) % 5) / 5)
            m.poly([P[j][i], P[j + 1][i], P[j + 1][i + 1], P[j][i + 1]], "rock", (tone, tone * .99, tone * .96))
    m.poly([P[k][i] for i in range(n)][::-1], "rock", (.7, .85, .6))
    for _ in range(int(rad * 26)):
        i, t = r.integers(n), 1 - r.random() ** 1.7 * .62
        p = pt(int(i), t * k)
        g = hexc(r.choice(["4f8a3c", "6fa346", "3f7436", "86b050"]))
        leaf_tuft(m, r, p * (.97, 1, .97) + (0, .5, 0), r.uniform(2.0, 3.6), 2, g)
    return m


def ball(m, x, y, z, s, col, mat="paint"):
    with m(T(x, y, z)):
        m.lathe([(0, -s), (s * .8, -s * .55), (s, 0), (s * .8, s * .55), (0, s)], mat, col, 8)


def parasol(m, x, z, y=2.2, rad=1.15, cols=("e0523a", "f6f0e0")):
    m.tube([(x, 0, z), (x, y + .30, z)], .024, "paint", hexc("e8e2d2"), 6)
    n = 16
    P = [(x + math.cos(i * 2 * math.pi / n) * rad, y - .05 * (i % 2), z + math.sin(i * 2 * math.pi / n) * rad) for i in range(n)]
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        c = hexc(cols[(i // 2) % len(cols)])
        mid = lambda p: (x + (p[0] - x) * .52, y + .27, z + (p[2] - z) * .52)
        m.poly([b, a, mid(a), mid(b)], "cloth", c)
        m.poly([mid(b), mid(a), (x, y + .42, z)], "cloth", c)
        dn = lambda p: (p[0], p[1] - .13, p[2])
        m.poly([dn(b), dn(a), a, b], "cloth", c * .92)


def cart_body(m, col, trim, w=1.55, d=.74, top="metal"):
    """Pushcart: painted box on bicycle wheels with a push bar."""
    m.box((0, .68, 0), (w, .52, d), "paint", hexc(col), ch=.015)
    for y in (.44, .92):
        m.box((0, y, 0), (w + .05, .05, d + .05), "paint", hexc(trim))
    m.box((0, .955, 0), (w + .10, .03, d + .10), top, hexc("c9ced0") if top == "metal" else CREAM)
    for x in (-w * .30, w * .30):
        for z in (-d / 2 - .035, d / 2 + .035):
            ring = [(x + math.cos(a) * .27, .27 + math.sin(a) * .27, z) for a in np.linspace(0, 2 * math.pi, 19)]
            m.tube(ring, .022, "paint", hexc("26282a"), 5)
            for k in range(5):
                a = k * math.pi / 5
                m.tube([(x + math.cos(a) * .26, .27 + math.sin(a) * .26, z), (x - math.cos(a) * .26, .27 - math.sin(a) * .26, z)], .006, "metal", hexc("c9ced0"), 3)
    for z in (-d * .36, d * .36):
        m.tube([(w / 2, .86, z), (w / 2 + .24, .98, z)], .018, "metal", hexc("9aa0a2"), 5)
    m.tube([(w / 2 + .24, .98, -d * .40), (w / 2 + .24, .98, d * .40)], .022, "paint", hexc(trim), 6)
    m.box((0, .68, d / 2 + .055), (w - .10, .34, .03), "paint", hexc("fbf2dc"))


def pan(m, x, z, y=.98, rad=.24, fill="d99a3a"):
    m.box((x, y + .03, z), (rad * 1.5, .06, rad * 1.5), "paint", IRON)
    with m(T(x, y + .05, z)):
        m.lathe([(rad * .5, 0), (rad * .85, .05), (rad, .12), (rad * .95, .12), (rad * .80, .08), (0, .08)], "metal", hexc("4a4a4c"), 16)
        m.lathe([(rad * .86, .095), (0, .096)], "paint", hexc(fill), 16)


def jar(m, x, z, y, col, s=1.0, lid="c8483a"):
    with m(T(x, y, z)):
        m.lathe([(0, 0), (.062 * s, 0), (.066 * s, .02), (.066 * s, .15 * s), (.05 * s, .18 * s)], "paint", hexc(col), 10)
        m.lathe([(.054 * s, .18 * s), (.054 * s, .215 * s), (0, .22 * s)], "paint", hexc(lid), 10)


def skewer(m, a, b, cols, s=.026):
    """A stick from a to b with morsels along its upper part."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    m.tube([a, b], .006, "timber", (1.3, 1.2, .9), 4)
    for i, c in enumerate(cols):
        ball(m, *(a + (b - a) * (.42 + .56 * i / max(1, len(cols) - 1))), s, hexc(c) if isinstance(c, str) else c)


def cart_fishball(seed=0):
    m = Mesh(); r = np.random.default_rng(seed)
    cart_body(m, "f2b93a", "c8483a")
    pan(m, -.42, -.02)
    for _ in range(16):
        a, q = r.uniform(0, 6.28), .19 * math.sqrt(r.random())
        ball(m, -.42 + math.cos(a) * q, 1.135, -.02 + math.sin(a) * q, .030, hexc(r.choice(["f3dfae", "eec987", "e8b05a"])))
    m.box((.13, .99, -.02), (.42, .03, .46), "metal", hexc("c9ced0"))
    for i in range(5):  # kwek-kwek: quail eggs in orange batter
        for j in range(5):
            ball(m, -.02 + i * .075, 1.035 + .035 * ((i + j) % 2), -.17 + j * .075, .036, hexc("ee7a24") * r.uniform(.9, 1.1))
    for i, c in enumerate(("8a3018", "c8641e", "3a2016")):
        jar(m, .46 + (i % 2) * .15, .24 - i * .17, .97, c, 1.05, lid="e8e2d2")
    with m(T(.62, .97, -.24)):
        m.lathe([(0, 0), (.055, 0), (.065, .14)], "metal", hexc("c9ced0"), 10)
    for k in range(9):
        m.tube([(.62, .99, -.24), (.62 + math.cos(k) * .06, 1.26, -.24 + math.sin(k) * .06)], .004, "timber", (1.3, 1.2, .9), 3)
    for k in range(4):
        skewer(m, (-.12 + k * .11, 1.0, .30), (-.15 + k * .11, 1.24, .22), ["eec987"] * 4 if k % 2 else ["ee7a24"] * 3)
    parasol(m, .10, -.34, 2.15, 1.12, ("e0523a", "f6f0e0"))
    return m


def cart_ihaw(seed=0):
    """Charcoal grill under a striped tarpaulin: isaw, barbecue and grilled squid."""
    m = Mesh(); r = np.random.default_rng(seed)
    for sx in (-1, 1):
        for z, hh in ((-.42, 2.45), (.42, 2.18)):
            bamboo(m, (sx * .98, 0, z), (sx * .98, hh, z), .028)
    with m(T(0, 0, -.44)):
        awning(m, 0, 2.48, 2.15, 1.15, AWN[1], .32)
    for x in (-.80, .10):
        for z in (-.18, .22):
            m.box((x, .40, z), (.04, .80, .04), "metal", hexc("5a5a5c"))
    m.box((-.35, .80, .02), (1.02, .16, .50), "metal", hexc("4c4a4a"), skip="Y")
    m.box((-.35, .835, .02), (.94, .03, .42), "paint", hexc("2b2522"))
    for _ in range(34):
        m.box((-.35 + r.uniform(-.44, .44), .856, .02 + r.uniform(-.18, .18)), (.055, .03, .05), "glow", hexc(r.choice(["ff5a1e", "ff8a2a", "e03a14"])) * r.uniform(.6, 1.0))
    meat = [["a8542a", "7a3418", "a8542a", "8a3e1e"], ["c98a4a", "b8743a", "c98a4a", "b8743a", "c98a4a"], ["9a3f2a", "d8a03a", "9a3f2a", "5f8a3a"]]
    for i in range(10):
        x = -.80 + i * .10
        skewer(m, (x, .92, .46), (x + r.uniform(-.02, .02), .92, -.16), meat[i % 3], .030)
    m.box((.60, .42, .02), (.66, .84, .60), "planks", (1.1, 1.0, .85), ch=.01)
    m.poly([(.32, .85, .28), (.88, .85, .28), (.88, .85, -.24), (.32, .85, -.24)], "paint", hexc("5f9a3c"))
    for i in range(6):
        skewer(m, (.36 + i * .085, .88, .27), (.37 + i * .085, .88, -.18), [["b8483a", "c8604a", "b8483a"], ["d8b890", "c9a074", "d8b890", "c9a074"]][i % 2], .028)
    jar(m, .84, -.12, .85, "6a2a1a"); jar(m, .84, .06, .85, "e8dcc0")
    m.box((.60, .52, .335), (.62, .34, .03), "paint", hexc("fbf2dc"))
    m.box((0, 1.80, .50), (1.95, .30, .035), "wood", (1.05, 1, .9)); m.box((0, 1.80, .52), (1.88, .24, .01), "paint", hexc("fbf2dc"))
    return m


def cart_sorbetes(seed=0):
    """The hand-painted ice cream cart, three flavours under silver lids."""
    m = Mesh()
    cart_body(m, "f8f0dc", "2f8fb0")
    for i, c in enumerate(("8a5ab0", "f4c430", "f6e6d0")):  # ube, mango, coconut
        x = -.48 + i * .46
        with m(T(x, .97, -.02)):
            m.lathe([(.18, 0), (.18, .10)], "paint", hexc(c), 16)
            m.lathe([(.195, .10), (.195, .14), (.14, .24), (.05, .30), (.03, .36), (0, .37)], "metal", hexc("d5dadc"), 16)
    for sx in (-1, 1):  # painted sunbursts at the ends of the panel
        for k in range(9):
            a = math.pi * k / 8
            m.poly([(sx * .755, .47, .378), (sx * .755 - math.cos(a - .13) * .20 * sx, .47 + math.sin(a - .13) * .20, .378), (sx * .755 - math.cos(a + .13) * .20 * sx, .47 + math.sin(a + .13) * .20, .378)][::-sx], "paint", hexc(FLAGS[k % 5]))
    for k in range(6):  # cones, stacked
        with m(T(.70, 1.0 + k * .045, .25)):
            m.lathe([(0, 0), (.045, .11), (.04, .11), (0, .03)], "paint", hexc("d99a4e") * (1 - .05 * (k % 2)), 9)
    parasol(m, .05, -.35, 2.18, 1.18, ("8a5ab0", "f4c430", "f6f0e0", "e88bb0"))
    with m(T(-.82, 1.06, .20)):
        m.lathe([(.07, 0), (.05, .05), (.03, .09), (0, .10)], "metal", hexc("d8a83a"), 10)
    return m


def cart_taho(seed=0):
    """Warm bean curd carried in two aluminium pails on a shoulder pole."""
    m = Mesh()
    for x, lid in ((-.55, False), (.55, True)):
        with m(T(x, 0, 0)):
            m.lathe([(.21, .02), (.23, .06), (.23, .60), (.245, .62), (.245, .66)], "metal", hexc("d2d7d9"), 18)
            for y in (.18, .46):
                m.lathe([(.236, y), (.240, y + .015), (.236, y + .03)], "metal", hexc("aab0b2"), 18)
            m.lathe([(.235, .64), (.10, .70), (0, .71)] if lid else [(.225, .60), (0, .605)], "metal" if lid else "paint", hexc("dfe3e4" if lid else "fbf4e4"), 18)
        for s in (-1, 1):
            m.tube([(x, .66, s * .23), (x, 1.02, 0)], .008, "paint", hexc("8a6a42"), 4)
    m.tube([(-.86, 1.00, 0), (0, 1.07, 0), (.86, 1.00, 0)], .026, "timber", (1.2, 1.1, .85), 7)
    m.box((0, .24, -.05), (.46, .48, .36), "planks", (1.1, 1.02, .85), ch=.01)
    jar(m, -.12, .0, .48, "6a3214", 1.25); jar(m, .06, .0, .48, "e9dfd0", 1.25)  # syrup and sago pearls
    for k in range(5):
        with m(T(.18, .48 + k * .03, -.10)):
            m.lathe([(0, 0), (.030, 0), (.040, .09)], "paint", hexc("f2f4f2"), 9)
    m.box((0, .27, .145), (.92, .28, .025), "paint", hexc("fbf2dc"))
    return m


def cart_turon(seed=0):
    """Banana cue and turon, crackling in brown sugar."""
    m = Mesh(); r = np.random.default_rng(seed)
    cart_body(m, "7fb84a", "f4c430", top="planks")
    pan(m, -.46, 0, rad=.25, fill="b8641e")
    for i in range(6):
        with m(T(-.46 + r.uniform(-.12, .12), 1.13, r.uniform(-.12, .12)) @ R("y", r.uniform(0, 180))):
            m.box((0, 0, 0), (.13, .035, .05), "paint", hexc("c8742a"), ch=.012)
    m.box((.24, .985, .0), (.74, .025, .56), "paint", hexc("5f9a3c"))
    for i in range(5):  # skewered, caramelised bananas
        x = -.06 + i * .085
        skewer(m, (x, 1.02, .30), (x, 1.05, -.20), [hexc("d8872a") * q for q in (1, .82, 1.05)], .040)
    for k in range(3):
        for i in range(4 - k):
            with m(T(.56, 1.02 + k * .045, -.16 + i * .095 + k * .047)):
                m.box((0, 0, 0), (.22, .045, .075), "paint", hexc("cf8434") * r.uniform(.88, 1.1), ch=.015)
    for k in range(7):  # a hand of saba on the parasol pole
        a = k * .5 - 1.5
        m.tube([(.10, 1.62, -.30), (.10 + math.sin(a) * .09, 1.54, -.24), (.10 + math.sin(a) * .10, 1.44, -.23)], [.012, .024, .010], "paint", hexc("e8c83a"), 6)
    parasol(m, .10, -.34, 2.15, 1.12, ("2f8fb0", "f4c430"))
    return m


def cart_buko(seed=0):
    """Young coconuts, opened while you wait."""
    m = Mesh(); r = np.random.default_rng(seed)
    cart_body(m, "2f8f7a", "f4c430", top="planks")
    g = ["6fa544", "7db34e", "5d9440", "8abf58"]
    for lay, (nx, nz) in enumerate(((5, 3), (4, 2), (2, 1))):
        for i in range(nx):
            for j in range(nz):
                ball(m, -.18 + (i - (nx - 1) / 2) * .20, 1.07 + lay * .15, (j - (nz - 1) / 2) * .20, .108, hexc(r.choice(g)))
    for x, z in ((.52, .16), (.66, -.06)):  # two cut open, with straws
        with m(T(x, .97, z)):
            m.lathe([(0, 0), (.075, .02), (.105, .10), (.085, .17), (.05, .175), (.045, .12), (0, .12)], "paint", hexc("f3ecd6"), 11)
            m.lathe([(.0, 0), (.08, .02), (.109, .09), (.106, .11)], "paint", hexc("7db34e"), 11)
        m.tube([(x, 1.10, z), (x + .05, 1.27, z + .02)], .007, "paint", hexc("e0523a"), 4)
    for sx in (-1, 1):
        bamboo(m, (sx * .72, .95, -.30), (sx * .72, 2.12, -.30), .024)
        bamboo(m, (sx * .72, .95, .30), (sx * .72, 1.98, .30), .024)
    for i in range(12):  # palm-leaf roof
        x0, x1 = -.98 + i * .163, -.98 + (i + 1.12) * .163
        j = r.uniform(-.05, .05); c = np.ones(3) * r.uniform(.85, 1.12)
        m.poly([(x0, 1.86 + j, .66), (x1, 1.86 - j, .66), (x1, 2.28, -.05), (x0, 2.28, -.05)], "thatch", c)
        m.poly([(x1, 2.02 + j, -.62), (x0, 2.02 - j, -.62), (x0, 2.28, -.05), (x1, 2.28, -.05)], "thatch", c * .9)
    return m


def tindahan(seed=0, w=3.2, d=2.4, roof="nipa"):
    """Neighbourhood store the size of a wardrobe: grille, counter, sachets and cold drinks."""
    h = House(seed, w, d); m, r = h.m, h.r
    m.box((0, -.9, 0), (w + .5, 2.1, d + .7), "stone", (1.0, .98, .95), ch=.02)
    f, top = .16, 3.06
    wallm = "timber" if roof == "nipa" else "planks_paint"
    wc = (1.12, 1.06, .82) if roof == "nipa" else CREAM
    ow = w - .62
    for side in ("front", "back", "right", "left"):
        front = side == "front"
        sw = w if side in ("front", "back") else d
        with m(h.face(side)):
            holes = [(0, 1.0, ow, 1.22, False)] if front else ([(0, 1.25, .8, .75, False)] if side in ("right", "left") else [])
            wall(m, sw, f, top, holes, wallm, depth=.06, col=wc)
            for x in (-sw / 2, sw / 2):
                m.box((x, (f + top) / 2, .0), (.10, top - f, .10), "wood")
            if side in ("right", "left"):
                m.poly([(-.4, 1.25, -.05), (.4, 1.25, -.05), (.4, 2.0, -.05), (-.4, 2.0, -.05)], "paint", hexc("3a2c24"))
                for k in range(5):
                    m.box((-.32 + k * .16, 1.62, .0), (.02, .75, .02), "timber")
            if not front:
                continue
            # inside: shelves of tins, bottles and packets, lit by a bare bulb
            m.poly([(-ow / 2, 1.0, -.62), (ow / 2, 1.0, -.62), (ow / 2, 2.22, -.62), (-ow / 2, 2.22, -.62)], "wood", (.75, .66, .54))
            for s in (-1, 1):
                m.poly([(s * ow / 2, 1.0, -.06), (s * ow / 2, 1.0, -.62), (s * ow / 2, 2.22, -.62), (s * ow / 2, 2.22, -.06)][::-s], "wood", (.6, .52, .42))
            for j, y in enumerate((1.10, 1.46, 1.82)):
                m.box((0, y, -.48), (ow, .03, .26), "wood", (1.1, 1, .85))
                x = -ow / 2 + .09
                while x < ow / 2 - .06:
                    c = hexc(FLAGS[int(r.integers(6))]) * r.uniform(.85, 1.1)
                    if r.random() < .45:
                        with m(T(x, y + .015, -.46)):
                            m.lathe([(.045, 0), (.045, .13), (.020, .19), (.020, .23), (0, .235)], "paint", c, 8)
                        x += .115
                    else:
                        q = r.uniform(.10, .17)
                        m.box((x + q / 2 - .05, y + .015 + .10, -.46), (q, .20, .10), "paint", c)
                        x += q + .02
            ball(m, 0, 2.10, -.28, .045, hexc("ffd89a"), "glow")
            k = int(ow / .15)
            for i in range(k + 1):
                if abs(-ow / 2 + ow * i / k) > .24 or i == 0:  # a gap to hand things through
                    m.box((-ow / 2 + ow * i / k, 1.61, .0), (.014, 1.22, .014), "metal", hexc("f4f0e4"), skip="yY")
            for y in (1.30, 1.90):
                m.box((0, y, .0), (ow, .014, .014), "metal", hexc("f4f0e4"))
            m.box((0, .98, .16), (ow + .24, .06, .46), "wood", (1.1, 1.02, .88))
            for i in range(5):
                jar(m, -ow * .40 + i * ow * .17, .22, 1.01, ["d8432f", "f2c23a", "e88bb0", "7fb84a", "f6f0e0"][(i + seed) % 5], 1.15, ["2f8fb0", "c8483a"][i % 2])
            for i in range(int(ow / .15)):  # sachets in strips
                x, c = -ow / 2 + .09 + i * .15, hexc(FLAGS[(i * 5 + seed) % 6])
                for j in range(int(r.integers(3, 7))):
                    m.poly([(x - .048, 2.10 - j * .105, .035), (x + .048, 2.10 - j * .105, .035), (x + .048, 2.20 - j * .105, .035), (x - .048, 2.20 - j * .105, .035)], "paint", c * (.84 + .3 * (j % 2)))
            with m(T(0, 2.25, .06) @ R("x", -72)):  # shutter propped up as an awning
                m.box((0, -.50, 0), (ow + .16, 1.0, .04), "planks", hexc(["7fb8c4", "f0c860", "d98a70"][seed % 3]) * 1.5)
            for s in (-1, 1):
                m.tube([(s * ow * .46, 1.05, .10), (s * ow * .46, 1.93, .96)], .016, "timber", n=5)
            m.box((0, 2.52, .11), (w - .3, .36, .05), "wood", ch=.01); m.box((0, 2.52, .14), (w - .4, .28, .01), "paint", hexc("fbf2dc"))
            star(m, w * .5 - .1, 2.05, .30, .20, ["ffd268", "ff8f6a", "9fe0c0"][seed % 3])
            # bench on one side, soft-drink cases on the other
            m.box((-w * .27, .50, .92), (1.2, .06, .30), "planks", (1.1, 1, .85), ch=.01)
            for s in (-1, 1):
                m.box((-w * .27 + s * .48, .30, .92), (.06, .40, .26), "wood")
            for lay in range(2):
                y = .27 + lay * .25
                c = hexc(["d8432f", "2f8fb0"][(lay + seed) % 2])
                m.box((w * .34, y, .62), (.46, .22, .34), "paint", c, ch=.01)
                for a in range(4):
                    for b in range(3):
                        with m(T(w * .34 - .165 + a * .11, y + .08, .52 + b * .10)):
                            m.lathe([(.032, 0), (.032, .07), (.014, .14), (.014, .17), (0, .172)], "paint", hexc(["6a3a1e", "4f8a4a"][(lay + seed) % 2]), 7)
    if roof == "nipa":
        thatch(m, r, h, top + .02, 1.25, .42, w, d)
    else:
        gable_roof(h, top, .55, .42, .4, along="x", mat=["tinblue", "tin", "tingrey"][seed % 3], board="trim", thick=.05, sag=.02)
    return m


def pigpen(seed=0, w=4.8, d=3.8):
    """Backyard sty: bamboo rails, a trough and a nipa lean-to."""
    m = Mesh(); r = np.random.default_rng(seed)
    m.box((0, -.72, 0), (w, 1.5, d), "stone", (.62, .52, .42))
    for z in (-d / 2, d / 2):
        for x in np.linspace(-w / 2, w / 2, 5):
            bamboo(m, (x, -.4, z), (x, 1.02 + r.uniform(-.04, .08), z), .045)
        for y in (.24, .50, .76):
            bamboo(m, (-w / 2 - .15, y + r.uniform(-.02, .02), z + .05), (w / 2 + .15, y + r.uniform(-.02, .02), z + .05), .032)
    for x in (-w / 2, w / 2):
        bamboo(m, (x, -.4, 0), (x, 1.05, 0), .045)
        for y in (.24, .50, .76):
            bamboo(m, (x + .05, y + r.uniform(-.02, .02), -d / 2 - .1), (x + .05, y + r.uniform(-.02, .02), d / 2 + .1), .032)
    for x in (-w / 2, -.2):  # shade over the back corner
        bamboo(m, (x, 0, -d / 2), (x, 1.75, -d / 2), .045); bamboo(m, (x, 0, -.35), (x, 2.05, -.35), .045)
    n = 9
    for i in range(n):
        x0, x1 = -w / 2 - .3 + i * (w / 2 + .5) / n, -w / 2 - .3 + (i + 1.1) * (w / 2 + .5) / n
        j, c = r.uniform(-.05, .05), np.ones(3) * r.uniform(.85, 1.12)
        q = [(x0, 2.18 + j, .05), (x1, 2.18 - j, .05), (x1, 1.72, -d / 2 - .4), (x0, 1.72, -d / 2 - .4)]
        m.poly(q, "thatch", c); m.poly([(a, b - .06, e) for a, b, e in q][::-1], "thatch", c * .6)
    m.box((1.15, .16, d / 2 - .42), (1.7, .24, .42), "wood", (1.05, .95, .8), skip="Y", ch=.01)
    m.poly([(.36, .286, d / 2 - .24), (1.94, .286, d / 2 - .24), (1.94, .286, d / 2 - .60), (.36, .286, d / 2 - .60)], "paint", hexc("b89a62"))
    for _ in range(16):
        ball(m, r.uniform(.45, 1.85), .295, d / 2 - .42 + r.uniform(-.13, .13), r.uniform(.03, .05), hexc(r.choice(["7fa84a", "d8b45a", "c8643a"])))
    for _ in range(26):  # straw
        x, z, a = r.uniform(-w / 2 + .3, -.3), r.uniform(-d / 2 + .3, .1), r.uniform(0, 6.28)
        m.tube([(x, .05, z), (x + math.cos(a) * .3, .06, z + math.sin(a) * .3)], .010, "paint", hexc("d9bc6a"), 3)
    return m


# ================================================================== Vernara

def laundry(m, r, u0, u1, v, z=.55):
    """Washing on a line under the windows."""
    m.tube([(u0, v, .05), (u0, v, z), (u1, v, z), (u1, v, .05)], .010, "paint", hexc("3a3a3a"), 4)
    x = u0 + .12
    while x < u1 - .4:
        w, L = r.uniform(.28, .62), r.uniform(.45, .85)
        c = hexc(r.choice(["f8f4ea", "f8f4ea", "e88f7a", "8fb8d0", "f0cf6a", "b8d0a0", "d88fa8"]))
        q = [(x, v - L, z + .03), (x + w / 2, v - L - .02, z + .05), (x + w, v - L, z + .03), (x + w, v, z), (x, v, z)]
        m.poly(q, "cloth", c)
        x += w + r.uniform(.04, .16)


def tower_house(seed, w=5.4, d=7.5, floors=4, shop=False, roof="gable"):
    """The tall painted houses that climb over each other's shoulders."""
    m = med_house(seed, w, d, floors, shop, roof)
    r = np.random.default_rng(seed + 90)
    m.box((0, -6.5, 0), (w + .10, 13.3, d + .10), "wall", (.88, .86, .84), skip="yY")  # it runs down the rock below the street
    with m(T(0, 0, d / 2)):
        for f in range(1, floors):
            if r.random() < .55:
                a = r.uniform(-w * .42, 0)
                laundry(m, r, a, a + r.uniform(1.4, w * .5), f * 2.95 + .72)
    with m(R("y", 90) @ T(0, 0, w / 2)):
        if floors > 2:
            laundry(m, r, -1.6, 1.4, 2.95 * 2 + .6)
    return m


def vernara_church(seed=0):
    """Striped stone front with a rose window, and a bell tower standing apart."""
    h = House(seed, 9.5, 16); m = h.m
    foundation(h)
    for side in ("front", "back", "right", "left"):
        sw = 9.5 if side in ("front", "back") else 16
        with m(h.face(side)):
            holes = [(0, .15, 2.0, 3.8, True)] if side == "front" else [(u, 3.0, .8, 2.6, True) for u in bays(sw, 4 if sw > 12 else 1, 2.4)]
            wall(m, sw, 0, 7.6, holes, "stone", depth=.4)
            for u, v, a, b, _ in holes:
                door(h, u, v, a, b, depth=.4, glass_top=False) if v < 1 else window(h, u, v, a, b, depth=.4, mull=(1, 3), sill_mat="stone")
            if side == "front":
                for y in np.arange(.6, 7.4, .9):  # pale and dark courses
                    for x0, x1 in ((-4.75, -1.35), (1.35, 4.75)) if y < 4.4 else ((-4.75, 4.75),):
                        m.box(((x0 + x1) / 2, y, .015), (x1 - x0, .28, .05), "trim", skip="z")
    gable_roof(h, 7.6, 3.6, .3, .2, along="z", board="trim", wallmat="stone")
    with m(T(0, 7.9, 8.05)):  # rose window
        k = [(math.cos(a) * 1.35, math.sin(a) * 1.35) for a in np.linspace(0, 2 * math.pi, 29)[:-1]]
        m.prism(k, 0, .06, "glass", (.3, .95, .4))
        m.tube([(p[0], p[1], .08) for p in k + k[:1]], .13, "trim", n=6)
        for i in range(12):
            a = i * math.pi / 6
            m.tube([(math.cos(a) * .32, math.sin(a) * .32, .10), (math.cos(a) * 1.30, math.sin(a) * 1.30, .10)], .035, "trim", n=5)
        m.tube([(math.cos(a) * .32, math.sin(a) * .32, .10) for a in np.linspace(0, 2 * math.pi, 15)], .05, "trim", n=5)
    with m(T(8.6, 0, -2)):
        t = House(1, 3.6, 3.6); t.m = m
        m.box((0, -2, 0), (3.9, 5, 3.9), "stone")
        for side in ("front", "back", "right", "left"):
            with m(t.face(side)):
                holes = [(0, 12.8, 1.5, 2.8, True), (0, 6, .5, 1.3, True)]
                wall(m, 3.6, 0, 16.6, holes, "wall", depth=.4)
                window(t, 0, 6, .5, 1.3, depth=.4, sill_mat="stone")
                for y in (4.6, 11.4, 16.4):
                    m.box((0, y, .06), (3.9, .26, .30), "trim", ch=.04)
                with m(T(0, 10.0, .05)):
                    k = [(math.cos(a) * .8, math.sin(a) * .8) for a in np.linspace(0, 2 * math.pi, 23)[:-1]]
                    m.prism(k, 0, .07, "paint", hexc("fff4d8"))
                    m.box((0, .26, .09), (.06, .52, .03), "paint", hexc("2b2f33")); m.box((.18, 0, .09), (.36, .06, .03), "paint", hexc("2b2f33"))
        with m(T(0, 13.2, 0)):
            m.lathe([(.62, 0), (.5, .4), (.33, 1.0), (0, 1.1)], "metal", hexc("b9893c"), 14)
        b = House(2, 3.6, 3.6); b.m = m
        hip_roof(b, 16.6, 1.7, .35)
    return m


def column(m, x, z, y0, hh, r=.34, broken=False, mat="stone"):
    with m(T(x, y0, z)):
        m.lathe([(r * 1.5, 0), (r * 1.5, .16), (r * 1.25, .3), (r, .42), (r * .98, hh * .4), (r * .84, hh - (0 if broken else .75))], mat, CREAM, 14)
        if broken:
            m.lathe([(r * .84, hh), (r * .5, hh + .16), (0, hh + .05)], mat, (.95, .95, .95), 14)
        else:
            m.lathe([(r * .84, hh - .75), (r * 1.0, hh - .55), (r * .95, hh - .4), (r * 1.45, hh - .12)], mat, CREAM, 14)
            m.box((0, hh - .06, 0), (r * 3.0, .14, r * 3.0), mat)


def aqueduct(seed=0, bays_=5, step=10.8):
    """Two tiers of Roman arches striding over the valley, the last ones fallen."""
    m = Mesh(); r = np.random.default_rng(seed)
    W, D = bays_ * step, 2.2
    us = [(-W / 2 + step * (i + .5)) for i in range(bays_)]
    for face_ in (0, 180):
        with m(R("y", face_) @ T(0, 0, D / 2)):
            holes = [(u if face_ == 0 else -u, -16, step - 1.55, 16 + 8.6, True) for u in us]
            wall(m, W, -16, 10.4, holes, "stone", depth=D if face_ == 0 else .01)
            up = us[:-1] if face_ == 0 else [-u for u in us[:-1]]
            lo, hi = (-W / 2, W / 2 - step) if face_ == 0 else (-W / 2 + step, W / 2)
            with m(T((lo + hi) / 2, 0, 0)):
                c = (lo + hi) / 2
                wall(m, hi - lo, 10.4, 14.6, [(u + s * step / 8 - c, 10.7, step / 4 - .75, 3.1, True) for u in up for s in (-3, -1, 1, 3)], "stone", depth=D if face_ == 0 else .01)
                m.box((0, 14.7, -.05), (hi - lo + .2, .30, .5), "stone", ch=.03)
            m.box((0, 10.4, -.05), (W + .2, .34, .5), "stone", ch=.03)
            for u in us:  # voussoirs catch the light
                x = u if face_ == 0 else -u
                rad = (step - 1.55) / 2
                sp = 8.6 - rad * .9
                for k in range(17):
                    a = math.pi * (k + .5) / 17
                    with m(T(x + math.cos(a) * (rad + .24), sp + math.sin(a) * (rad * .9 + .24), .02) @ R("z", math.degrees(a) - 90)):
                        m.box((0, 0, 0), (rad * math.pi / 17 * .86, .46, .10), "stone", np.ones(3) * r.uniform(.86, 1.12), skip="z")
    x1 = W / 2 - step
    m.box((-step / 2, 15.1, 0), (W - step, .65, D * .8), "stone")
    m.box((W / 2 - step / 2, 10.55, 0), (step, .5, D), "stone", (.94, .94, .92))
    for i in range(9):  # the ragged end
        s = r.uniform(.5, 1.2)
        with m(T(x1 + r.uniform(-.3, 2.6) * (1 - i / 12), 10.8 + i * .42 * (1 if i < 7 else .8), r.uniform(-.5, .5)) @ R("y", r.uniform(-20, 20))):
            m.box((0, 0, 0), (s * 1.3, .55, 1.4), "stone", np.ones(3) * r.uniform(.85, 1.05), ch=.05)
    for _ in range(26):
        leaf_tuft(m, r, (r.uniform(-W / 2, W / 2), r.choice([10.9, 15.5]) if r.random() < .8 else 6, r.uniform(-.9, 1.0)), r.uniform(.6, 1.2), 2, hexc("6f9a48"))
    m.box((-W / 2, -3, 0), (1.4, 27, D), "stone"); m.box((W / 2, -3.2, 0), (1.4, 26.6, D), "stone")
    return m


def arena(seed=0):
    """What the hill kept of the amphitheatre."""
    m = Mesh(); r = np.random.default_rng(seed)
    n, rad, fh = 11, 15.0, 4.5
    tiers = [1, 1, 2, 3, 4, 4, 4, 3, 2, 2, 1]
    a0, a1 = -100, 100
    seg = math.radians((a1 - a0) / n)
    sw = 2 * rad * math.tan(seg / 2)
    for i in range(n):
        a = a0 + (a1 - a0) * (i + .5) / n
        with m(T(0, 0, 4) @ R("y", 180 + a) @ T(0, 0, rad * math.cos(0))):
            top = tiers[i] * fh
            m.box((0, -2.2, -1), (sw + .2, 4.6, 2.6), "stone", (.92, .92, .92))
            for f in range(tiers[i]):
                y = f * fh
                hole = [(0, y + .1, sw * .50, fh * .78, True)] if f < 3 else [(0, y + 1.6, .9, 1.1, False)]
                wall(m, sw, y, y + fh, hole, "stone", depth=1.5)
                with m(T(0, 0, -1.6) @ R("y", 180)):
                    wall(m, sw * .82, y, y + fh, hole, "stone", depth=.05)
                m.box((0, y + fh - .12, .10), (sw + .15, .34, .52), "stone", ch=.04)
                m.box((0, y + fh - .1, -.8), (sw * .95, .2, 1.8), "stone", (.95, .95, .95))
                for s in (-1, 1):
                    with m(T(s * sw / 2, y + .05, .08)):
                        m.lathe([(.30, 0), (.24, .15), (.22, fh - .7), (.34, fh - .4)], "stone", CREAM, 9)
            for k in range(3):  # broken crown
                m.box((r.uniform(-sw * .4, sw * .4), top + r.uniform(.1, .5), -.6), (r.uniform(.6, 1.3), r.uniform(.5, 1.3), 1.0), "stone", np.ones(3) * r.uniform(.85, 1.05), ch=.06)
            if tiers[i] < 4:
                leaf_tuft(m, r, (0, top + .5, -.4), 1.3, 4, hexc("6f9a48"))
    for k in range(4):  # seating
        ra = 10.5 - k * 1.9
        for i in range(n):
            a = a0 + (a1 - a0) * (i + .5) / n
            with m(T(0, 0, 4) @ R("y", 180 + a) @ T(0, 0, ra)):
                m.box((0, 1.6 - k * .62, 0), (2 * ra * math.tan(seg / 2) + .05, 2.4, 1.95), "stone", np.ones(3) * r.uniform(.88, 1.06))
    for x, z, L in ((5.5, 9, 3.2), (-6, 10, 2.4), (1, 7.5, 1.8)):
        with m(T(x, .4, z) @ R("y", r.uniform(0, 180)) @ R("z", 90)):
            m.lathe([(.42, -L / 2), (.42, L / 2)], "stone", CREAM, 12); m.lathe([(.42, L / 2), (0, L / 2)], "stone", CREAM, 12); m.lathe([(0, -L / 2), (.42, -L / 2)], "stone", CREAM, 12)
    column(m, -9.5, 8.5, 0, 5.2, .42, True); column(m, 9.6, 8.0, 0, 6.8, .42); column(m, 7.0, 10.5, 0, 3.0, .42, True)
    return m


def temple(seed=0):
    """A little round temple watching the sunset."""
    m = Mesh()
    m.lathe([(4.5, -5), (4.5, .2), (4.15, .2), (4.15, .45), (3.8, .45), (3.8, .7), (0, .7)], "stone", CREAM, 30)
    m.lathe([(1.95, .7), (1.95, 5.2)], "wall", CREAM, 22)
    with m(T(0, 0, 1.96)):
        m.poly([(-.6, .7, .02), (.6, .7, .02), (.6, 3.3, .02), (-.6, 3.3, .02)], "wood", (.7, .6, .5))
        m.box((0, 3.45, .05), (1.6, .28, .2), "stone")
    for i in range(12):
        a = (i + .5) * math.pi / 6
        column(m, math.cos(a) * 3.2, math.sin(a) * 3.2, .7, 4.7, .27, broken=i in (9,))
    m.lathe([(2.8, 5.4), (3.62, 5.4), (3.62, 5.75), (3.8, 5.8), (3.8, 6.0), (2.9, 6.2)], "stone", CREAM, 30)
    m.lathe([(3.95, 6.0), (2.2, 7.0), (.5, 7.6), (0, 7.7)], "roof", CREAM, 26)
    m.lathe([(0, 5.38), (3.6, 5.4)], "stone", (.8, .8, .8), 26)
    return m


def triumph(seed=0):
    """Roman arch at the top of the high street."""
    m = Mesh()
    W, D, ow = 15.4, 3.0, 9.0
    for a in (0, 180):
        with m(R("y", a) @ T(0, 0, D / 2)):
            wall(m, W, -4, 10.2, [(0, -4, ow, 4 + 8.4, True)], "stone", depth=D if a == 0 else .01)
            for x in (-7.1, -5.1, 5.1, 7.1):
                m.box((x, .7, .22), (.85, 1.7, .6), "stone", ch=.04)
                with m(T(x, 1.5, .30)):
                    m.lathe([(.36, 0), (.29, .2), (.26, 6.6), (.46, 7.2)], "trim", CREAM, 12)
            m.box((0, 9.2, .22), (W + .5, .55, .72), "stone", ch=.05)
            wall(m, W - .6, 9.4, 12.6, [], "stone")
            m.box((0, 12.7, .08), (W + .1, .36, .55), "stone", ch=.05)
            m.box((0, 11.0, .05), (7.6, 1.9, .10), "trim")
            for i in range(3):  # weathered lettering, unreadable from the saddle
                n = (17, 21, 13)[i]
                for k in range(n):
                    if (k * 7 + i) % 6:
                        m.box((-3.4 + k * 6.8 / n + (21 - n) * .06, 11.55 - i * .52, .11), (.16, .27 if k % 3 else .2, .03), "stone", (.62, .58, .52))
    m.box((0, 12.75, 0), (W, .3, D), "stone")
    for x in (-6.6, 6.6):
        m.box((x, 11, 0), (1.6, 3.2, D - .1), "stone")
    for x in (-7, 7):
        with m(T(x, 12.9, 0)):
            m.lathe([(.4, 0), (.25, .25), (.55, .9), (.5, 1.3), (.3, 1.5), (.42, 1.65), (0, 1.7)], "stone", CREAM, 14)
    return m


def obelisk(seed=0):
    m = Mesh()
    m.lathe([(2.6, -1), (2.6, .5), (2.75, .55), (2.75, .68), (2.35, .68), (2.35, .3), (0, .3)], "stone", CREAM, 8, smooth=False)
    m.lathe([(0, .48), (2.4, .48)][::-1], "waterd", CREAM, 20)
    m.box((0, .9, 0), (1.5, 1.4, 1.5), "stone", ch=.06); m.box((0, 1.7, 0), (1.15, .5, 1.15), "stone", ch=.04)
    m.lathe([(.56, 1.95), (.40, 7.2), (0, 7.9)], "stone", (1.05, 1.0, .95), 4, smooth=False)
    with m(T(0, 7.9, 0)):
        m.lathe([(0, 0), (.14, .14), (0, .28)], "metal", hexc("e0b04a"), 10)
    for i in range(4):
        with m(R("y", i * 90 + 45) @ T(0, .95, .85)):
            m.lathe([(.05, 0), (.22, .12), (.20, .24), (0, .3)], "metal", hexc("7a9a8a"), 10)
            m.tube([(0, .2, .2), (0, .22, .7), (0, -.4, 1.1)], [.035, .03, .02], "waterd", n=5)
    return m


def vespa(seed=0):
    """Parked scooter, sculpted like the ones in traffic."""
    import motors
    c, _ = motors.scooter(rider=False)
    k = hexc(["e8ddc0", "cf4a34", "7fb0a0"][seed % 3])
    for i, (shape, h, col, rough, rig, solid) in enumerate(c.pieces):
        c.pieces[i] = (shape, h * 1.35, k if rig[0] == 0 else col, rough, rig, solid)
    c.still = (0, 1, 2, 3, 4, 5, 6)
    return c.mesh(mat="paint")


# =================================================================== props

def lamp_classic(seed=0):
    m = Mesh()
    m.lathe([(.2, -.2), (.2, .25), (.1, .35), (.07, .5), (.055, 3.1), (.09, 3.15)], "metal", IRON, 10)
    m.lathe([(.13, 3.15), (.21, 3.65)], "glow", hexc("ffc877"), 6, smooth=False)
    m.lathe([(.27, 3.65), (.12, 3.85), (.03, 3.95), (0, 4.05)], "metal", IRON, 6, smooth=False)
    return m


def lamp_hook(seed=0):
    m = Mesh()
    m.tube([(0, -.3, 0), (0, 3.4, 0), (0, 3.75, .15), (0, 3.85, .5), (0, 3.7, .8)], [.07, .05, .045, .04, .035], "wood", n=8)
    lantern(m, 0, 3.5, .55, .25)
    return m


def bench(seed=0):
    m = Mesh()
    for x in (-.7, .7):
        m.box((x, .22, 0), (.07, .45, .42), "metal", IRON); m.box((x, .65, -.22), (.06, .5, .06), "metal", IRON)
    for i in range(4):
        m.box((0, .47, -.17 + i * .12), (1.7, .04, .1), "wood", (1.2, 1.1, 1), ch=.01)
    for i in range(3):
        m.box((0, .62 + i * .13, -.24), (1.7, .1, .04), "wood", (1.2, 1.1, 1), ch=.01)
    return m


def planter(seed):
    m = Mesh(); r = np.random.default_rng(seed)
    planter_at(m, r, (0, 0, 0), r.uniform(.9, 1.25), BLOOMS[seed % len(BLOOMS)])
    if seed % 2:
        planter_at(m, r, (.75, 0, .2), .7)
    return m


def cafe_table(seed):
    m = Mesh(); r = np.random.default_rng(seed)
    a, b = AWN[seed % 4]
    m.lathe([(.25, 0), (.04, .06), (.035, .72), (.42, .73), (.42, .77), (0, .77)], "paint", hexc("f3ecdc"), 12)
    m.tube([(0, .7, 0), (0, 2.6, 0)], .025, "wood", n=6)
    n = 8
    for i in range(n):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p0, p1 = (1.45 * math.sin(t0), 2.2, 1.45 * math.cos(t0)), (1.45 * math.sin(t1), 2.2, 1.45 * math.cos(t1))
        c = a if i % 2 else b
        m.poly([p0, p1, (0, 2.75, 0)], "cloth", c)
        m.poly([(p0[0], 2.02, p0[2]), (p1[0], 2.02, p1[2]), p1, p0], "cloth", c * .92)
    for t in (30, 150, 270):
        with m(R("y", t + seed * 20) @ T(0, 0, .8)):
            m.box((0, .45, 0), (.4, .05, .4), "wood", (1.2, 1.1, 1), ch=.01)
            m.box((0, .75, .19), (.4, .35, .04), "wood", (1.2, 1.1, 1), ch=.01)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    m.box((sx * .17, .22, sz * .17), (.035, .44, .035), "metal", IRON)
    return m


def stall(seed):
    m = Mesh(); r = np.random.default_rng(seed)
    a = AWN[seed % 4]
    for sx in (-1, 1):
        for z, hh in ((-.7, 2.6), (.7, 2.2)):
            m.box((sx * 1.4, hh / 2, z), (.09, hh, .09), "wood")
    with m(T(0, 0, -.75)):
        awning(m, 0, 2.65, 3.2, 1.9, a, .5)
    m.box((0, .45, .2), (2.9, .9, .9), "planks", (1.1, 1, .9))
    goods = ["f2a531", "d9392f", "8fbe3f", "f6dc55", "7a3b76", "e8743b"]
    for i in range(5):
        x = -1.15 + i * .575
        with m(T(x, .98, .3) @ R("x", 14)):
            m.box((0, 0, 0), (.52, .16, .75), "wood", (1.3, 1.2, 1))
            c = hexc(goods[(seed + i) % 6])
            for _ in range(13):
                with m(T(r.uniform(-.19, .19), .1 + r.uniform(0, .05), r.uniform(-.3, .3))):
                    m.lathe([(0, -.07), (.065, -.03), (.065, .03), (0, .07)], "paint", c * r.uniform(.8, 1.1), 6)
    return m


def crates(seed):
    m = Mesh(); r = np.random.default_rng(seed)
    for i, (x, y, z) in enumerate(((0, .22, 0), (.6, .22, .1), (.25, .66, .02))[: 2 + seed % 2]):
        with m(T(x, y, z) @ R("y", r.uniform(-15, 15))):
            m.box((0, 0, 0), (.52, .42, .42), "planks", (1.1, 1.05, 1), ch=.01)
            for sy in (-.16, .16):
                m.box((0, sy, .215), (.54, .07, .02), "wood", (1.3, 1.2, 1.1))
    with m(T(-.65, 0, .1)):
        m.lathe([(.24, 0), (.31, .3), (.31, .5), (.25, .8), (0, .8)], "planks", CREAM, 12)
    return m


def fence(seed=0):
    m = Mesh()
    for x in (-1.25, 1.25):
        m.box((x, .5, 0), (.12, 1.2, .12), "wood", (1.2, 1.15, 1.1), ch=.02)
    for y in (.45, .85):
        m.box((0, y, .03), (2.6, .1, .06), "wood", (1.2, 1.15, 1.1), ch=.015)
    return m


def picket(seed=0):
    m = Mesh()
    for i in range(10):
        x = -1.13 + i * .25
        m.prism([(x - .05, 0), (x + .05, 0), (x + .05, .78), (x, .88), (x - .05, .78)], 0, .03, "trim")
    for y in (.25, .62):
        m.box((0, y, -.03), (2.5, .07, .04), "trim")
    return m


def signpost(seed=0):
    m = Mesh()
    m.tube([(0, -.3, 0), (0, 3.0, 0)], .07, "wood", n=8)
    for i, (a, y) in enumerate(((20, 2.6), (-70, 2.25), (130, 1.95))):
        with m(R("y", a) @ T(.55, y, 0)):
            m.prism([(-.5, -.13), (.45, -.13), (.62, 0), (.45, .13), (-.5, .13)], -.02, .03, "wood", (1.5, 1.4, 1.2))
    return m


def haybale(seed=0):
    m = Mesh()
    with m(T(0, .65, 0) @ R("z", 90) @ T(0, -.6, 0)):
        m.lathe([(0, 0), (.65, 0), (.68, .1), (.68, 1.1), (.65, 1.2), (0, 1.2)], "thatch", (1.3, 1.2, .9), 16)
    return m


def well(seed=0):
    m = Mesh()
    m.lathe([(1.1, -.5), (1.1, .85), (.85, .85), (.85, .2), (0, .2)], "stone", n=14, smooth=False)
    for s in (-1, 1):
        m.box((s * .95, 1.5, 0), (.14, 2.2, .14), "wood")
    h = House(0, 2.2, 1.6); h.m = m
    gable_roof(h, 2.5, .7, .25, .2, along="x", rafters=False, end_walls=False, board="wood", thick=.1, sag=.02)
    m.tube([(-.95, 1.9, 0), (.95, 1.9, 0)], .06, "wood", n=7)
    return m


def fountain(seed=0):
    m = Mesh()
    m.lathe([(3.2, -.6), (3.2, .55), (3.35, .6), (3.35, .72), (2.9, .72), (2.9, .3), (0, .3)], "stone", n=20)
    m.lathe([(0, .5), (2.9, .5)][::-1], "waterd", CREAM, 20)
    m.lathe([(.5, .3), (.35, .9), (.3, 1.7), (1.3, 2.0), (1.35, 2.12), (.3, 2.05), (.22, 2.8), (.55, 3.0), (.1, 3.1), (0, 3.4)], "stone", n=16)
    return m


def cairn_rock(seed):
    m = Mesh(); r = np.random.default_rng(seed)
    n, k = 9, 6
    ph = r.uniform(0, 6.28, 6)
    rad = lambda a, b: 1 + .22 * math.sin(2 * a + ph[0]) + .16 * math.sin(3 * a + b * 2 + ph[1]) + .12 * math.sin(5 * b + ph[2]) + r.uniform(-.05, .05)
    g = [[None] * n for _ in range(k + 1)]
    for j in range(k + 1):
        b = -math.pi / 2 + math.pi * j / k
        for i in range(n):
            a = 2 * math.pi * i / n
            q = rad(a, b)
            g[j][i] = (q * math.cos(b) * math.cos(a), .62 * q * math.sin(b) + .2, q * math.cos(b) * math.sin(a))
    for j in range(k):
        for i in range(n):
            a, b, c, d = g[j][i], g[j][(i + 1) % n], g[j + 1][(i + 1) % n], g[j + 1][i]
            m.poly([a, b, c, d], "rock")
    return m


def parked_bike(seed):
    m = Mesh()
    c = hexc(["d9583f", "2f7f7a", "f0b83f", "4a6da7"][seed % 4])
    for x in (-.52, .52):
        with m(T(x, .34, 0) @ R("x", 90)):
            a = np.linspace(0, 2 * math.pi, 19)
            m.tube([(.33 * math.cos(t), 0, .33 * math.sin(t)) for t in a], .02, "paint", hexc("23272b"), 5)
            for t in a[::3]:
                m.tube([(0, 0, 0), (.32 * math.cos(t), 0, .32 * math.sin(t))], .004, "metal", hexc("b8bcc0"), 3)
    P = {"rear": (-.52, .34, 0), "bb": (-.08, .3, 0), "seat": (-.24, .82, 0), "head": (.34, .82, 0), "fork": (.52, .34, 0)}
    for a, b in (("rear", "bb"), ("rear", "seat"), ("bb", "seat"), ("bb", "head"), ("seat", "head"), ("head", "fork")):
        m.tube([P[a], P[b]], .022, "paint", c, 6)
    m.box((-.27, .93, 0), (.26, .06, .14), "paint", hexc("7a4b30"), ch=.025)
    m.tube([(.34, .82, 0), (.31, 1.0, 0)], .018, "metal", hexc("b8bcc0"), 5); m.tube([(.24, 1.03, -.26), (.31, 1.0, 0), (.24, 1.03, .26)], .015, "metal", hexc("b8bcc0"), 5)
    m.box((.55, .82, 0), (.28, .2, .34), "wood", (1.6, 1.4, 1.1), ch=.03)
    return m


def snowman(seed=0):
    m = Mesh()
    for y, s in ((.4, .5), (1.05, .36), (1.52, .24)):
        with m(T(0, y, 0)):
            m.lathe([(0, -s)] + [(s * math.cos(a), s * math.sin(a)) for a in np.linspace(-1.2, 1.2, 7)] + [(0, s)], "snow", n=14)
    m.tube([(0, 1.52, .22), (0, 1.5, .5)], [.04, .005], "paint", hexc("ee7a28"), 7)
    for x in (-.08, .08):
        m.box((x, 1.6, .22), (.04, .04, .04), "paint", hexc("1d1f22"))
    with m(T(0, 1.32, 0)):
        m.lathe([(.27, -.06), (.31, 0), (.27, .06)], "cloth", hexc("d8322f"), 12)
    with m(T(0, 1.7, 0)):
        m.lathe([(.32, 0), (.32, .03), (.2, .03), (.19, .33), (0, .34)], "paint", hexc("24282c"), 12)
    return m


def buoy_net(seed=0):
    m = crates(seed + 1)
    for i, c in enumerate(("e8743b", "f3ecdc", "d8322f")):
        with m(T(.9 + i * .28, .17, .3 - i * .2)):
            m.lathe([(0, -.17), (.14, -.1), (.17, 0), (.14, .1), (0, .17)], "paint", hexc(c), 10)
    return m


def bunting(seed=0, span=8.0):
    """A sagging string of flags along X, hung between facades."""
    m = Mesh()
    cs = ["d6503f", "f6dc55", "2f7f7a", "fbf2dc", "e88bb0", "4a6da7"]
    n = 18
    sag = lambda t: -4 * .7 * t * (1 - t)
    pts = [(span * (i / n - .5), sag(i / n), 0) for i in range(n + 1)]
    m.tube(pts, .012, "paint", hexc("efe6d0"), 4)
    for i in range(n):
        x0, x1 = pts[i][0] + .05, pts[i + 1][0] - .05
        y = (pts[i][1] + pts[i + 1][1]) / 2
        m.poly([(x0, y, 0), ((x0 + x1) / 2, y - .36, 0), (x1, y, 0)], "cloth", hexc(cs[(i + seed) % 6]))
    return m


def lantern_string(seed=0, span=8.0):
    m = Mesh()
    n = 7
    pts = [(span * (i / 14 - .5), -2.4 * (i / 14) * (1 - i / 14), 0) for i in range(15)]
    m.tube(pts, .012, "paint", hexc("2b2622"), 4)
    for i in range(1, 14, 2):
        chochin(m, pts[i][0], pts[i][1] - .5, 0, ["ffb04a", "e8503a", "ffd98a"][(i // 2 + seed) % 3], .8)
    return m


# ================================================================== the bike
# Authored around the rider's eye: origin is the camera, forward is -Z.

def ellipsoid(m, c, r, mat, col, rx=0.0, ry=0.0, n=12):
    with m(T(*c) @ R("y", ry) @ R("x", rx) @ S(*r)):
        a = np.linspace(-math.pi / 2, math.pi / 2, 9)
        m.lathe([(max(math.cos(t), 0), math.sin(t)) for t in a], mat, col, n)


def bike_frame(seed=0):
    m = Mesh()
    m.tube([(0, -.545, -.545), (0, -.98, -.42), (0, -1.30, -.24)], [.026, .030, .030], "frame", n=10)
    m.tube([(0, -.545, -.545), (0, -.52, -.57)], [.036, .036], "frame", n=12)
    m.tube([(0, -.86, -.45), (0, -1.02, .1)], [.026, .026], "frame", n=10)
    return m


def bike_bars(seed=0):
    m = Mesh()
    chrome = hexc("cfd3d2")
    half = lambda s: [(0, -.505, -.56), (s * .07, -.49, -.585), (s * .17, -.470, -.60), (s * .255, -.468, -.565), (s * .305, -.478, -.49), (s * .325, -.492, -.40), (s * .335, -.505, -.29)]
    for s in (-1, 1):
        m.tube(half(s), .0125, "chrome", chrome, 10)
        m.tube([(s * .3215, -.490, -.415), (s * .3345, -.505, -.283)], [.0195, .0205], "paint", hexc("7b4a2c"), 12)
        ellipsoid(m, (s * .3352, -.5058, -.281), (.0215, .0215, .008), "chrome", chrome)
        m.tube([(s * .300, -.485, -.505), (s * .322, -.508, -.47), (s * .352, -.520, -.375)], [.008, .007, .005], "chrome", chrome, 7)
        m.tube([(s * .300, -.482, -.505), (s * .22, -.50, -.68), (s * .05, -.62, -.70)], .004, "paint", hexc("23262a"), 6)
    with m(T(-.215, -.452, -.585)):  # brass bell
        m.lathe([(.029, 0), (.028, .010), (.021, .021), (.008, .027), (0, .028)], "brass", hexc("d9a441"), 18)
        m.box((.030, .006, .012), (.022, .006, .008), "chrome", chrome, ch=.002)
    m.lathe([(0, 0)], "paint") if False else None
    # wicker basket
    wick, dark = hexc("c39a5c"), hexc("8f6a3a")
    x0, x1, z0, z1, y0, y1 = .19, .215, -.93, -.665, -.735, -.535
    def ring(y, t):
        a, zc = x0 + (x1 - x0) * t, (z0 + z1) / 2
        b = (z1 - z0) / 2 * (.88 + .12 * t)
        q = np.linspace(0, 2 * math.pi, 29)
        sq = lambda v: np.sign(v) * abs(v) ** .55
        return [(a * sq(math.cos(k)), y, zc + b * sq(math.sin(k))) for k in q]
    for i in range(9):
        t = i / 8
        r = ring(y0 + (y1 - y0) * t, t)
        r = [(p[0] * (1 + (.012 if (k + i) % 2 else -.012)), p[1], p[2]) for k, p in enumerate(r)]
        r[-1] = r[0]
        m.tube(r, .0115 if i < 8 else .0165, "paint", wick * (.82 + .2 * ((i * 7) % 3) / 2) if i < 8 else dark, 6)
    lo, hi = ring(y0, 0), ring(y1, 1)
    for k in range(0, 28, 2):
        m.tube([lo[k], hi[k]], .007, "paint", dark, 5)
    m.poly([(p[0], y0 + .004, p[2]) for p in lo[:-1]], "planks", (.8, .7, .55))
    for s in (-1, 1):
        m.box((s * .06, -.60, -.655), (.022, .12, .006), "paint", hexc("7b4a2c"), ch=.002)
    # lamp
    ellipsoid(m, (0, -.70, -.985), (.044, .044, .05), "chrome", chrome)
    with m(T(0, -.70, -1.02) @ R("x", -90)):
        m.lathe([(.046, 0), (.046, .012), (.038, .014), (0, .016)], "glow", hexc("fff0c8"), 16)
    # mudguard and wheel
    a = np.linspace(.25, 2.6, 14)
    c = np.array([0, -1.28, -1.0])
    m.tube([c + np.array([0, .365 * math.sin(t), .365 * math.cos(t)]) for t in a], .024, "chrome", hexc("e9e2d0"), 8)
    m.tube([c + np.array([0, .335 * math.sin(t), .335 * math.cos(t)]) for t in np.linspace(0, 2 * math.pi, 33)], .02, "paint", hexc("26292d"), 8)
    for s in (-1, 1):
        m.tube([(s * .012, -.92, -.60), (s * .045, -1.05, -.72), (s * .045, -1.28, -1.0)], [.016, .015, .011], "chrome", chrome, 8)
    return m


def bike_hands(seed=0):
    m = Mesh()
    glove, stitch, cuff, sleeve = hexc("c98a4b"), hexc("8a5628"), hexc("e8dcc4"), hexc("2f5d73")
    for s in (-1, 1):
        g = np.array([s * .330, -.499, -.345])
        ellipsoid(m, g + (s * .006, .016, .014), (.043, .030, .056), "paint", glove, 14, s * 5)
        for i in range(4):  # fingers curl over the grip
            z = -.396 + i * .0245
            x = s * (.3235 + i * .0028)
            y = -.491 - i * .0032
            m.tube([(x + s * .024, y + .014, z + .006), (x + s * .004, y + .031, z), (x - s * .021, y + .020, z - .002), (x - s * .027, y - .006, z), (x - s * .012, y - .022, z + .002)], [.0125, .0135, .013, .012, .010], "paint", glove * (1.05 - .04 * (i % 2)), 8)
        m.tube([(s * .325, -.485, -.318), (s * .298, -.482, -.352), (s * .293, -.494, -.392)], [.016, .0145, .011], "paint", glove, 8)
        m.tube([(s * .322, -.468, -.36), (s * .336, -.466, -.318)], [.005, .005], "paint", stitch, 5)
        w, e = np.array([s * .343, -.505, -.286]), np.array([s * .392, -.70, .10])
        d = e - w
        m.tube([w - d * .02, w + d * .10], [.034, .037], "paint", cuff, 14)
        pts = [w + d * t + np.array([0, .012 * math.sin(t * 9), 0]) for t in np.linspace(.08, 1, 9)]
        m.tube(pts, [.043, .046, .045, .050, .050, .055, .057, .062, .066], "knit", sleeve, 16)
    return m


def bike_parcel(seed=0):
    m = Mesh()
    kraft = hexc("c79a63")
    with m(T(-.045, -.585, -.80) @ R("y", 6)):
        m.box((0, 0, 0), (.23, .19, .19), "paint", kraft, ch=.006)
        for ax in ((.236, .194, .012), (.012, .194, .196)):
            m.box((0, 0, 0), ax, "paint", hexc("d6503f"), ch=.002)
        for a in (25, -25, 155, -155):
            with m(T(0, .098, 0) @ R("y", a)):
                ellipsoid(m, (.030, .010, 0), (.028, .012, .012), "paint", hexc("d6503f"))
        m.box((.055, .096, .055), (.07, .002, .045), "paint", hexc("fbf2dc"))
    with m(T(.125, -.60, -.78) @ R("z", -5)):
        m.tube([(0, -.09, 0), (0, .10, 0), (.004, .165, 0)], [.036, .036, .030], "paint", hexc("efe2c4"), 9)
        for i in range(3):
            m.tube([(-.012 + i * .012, .10, 0), (-.03 + i * .03, .235 - .02 * i, .01 * i)], [.018, .013], "paint", hexc("d79a4a"), 8)
    return m


KITS = {
    "bike": {"frame": (bike_frame, {}), "bars": (bike_bars, {}), "hands": (bike_hands, {}), "parcel": (bike_parcel, {})},
    "porto": {
        **{f"house_{i}": (med_house, dict(seed=i, w=[6.6, 7.4, 8.2, 5.8, 9.0, 7.0][i], d=[8, 8.5, 9, 7.5, 9, 8][i], floors=[3, 2, 4, 3, 3, 2][i], roof=["hip", "gable", "hip", "hip", "terrace", "terrace"][i])) for i in range(6)},
        **{f"shop_{i}": (med_house, dict(seed=20 + i, w=[7.4, 8.2, 6.8][i], d=8.5, floors=[3, 2, 4][i], shop=True, roof=["hip", "terrace", "hip"][i])) for i in range(3)},
        "church": (med_church, {}), "sailboat_0": (sailboat, dict(seed=1)), "sailboat_1": (sailboat, dict(seed=4)), "sailboat_2": (sailboat, dict(seed=8)),
    },
    "tulpen": {
        **{f"house_{i}": (dutch_house, dict(seed=i, w=[5.2, 4.8, 5.8, 5.2, 6.2, 5.0][i], d=[9, 9, 10, 8, 10, 9][i], floors=[3, 3, 2, 4, 3, 2][i], gable=["step", "bell", "neck", "bell", "step", "neck"][i])) for i in range(6)},
        **{f"shop_{i}": (dutch_house, dict(seed=20 + i, w=[6.2, 6.6, 6.0][i], d=9, floors=[3, 2, 3][i], shop=True, gable=["bell", "step", "neck"][i])) for i in range(3)},
        "windmill": (windmill, {}), "windmill_sails": (windmill_sails, {}), "barn_0": (barn, dict(seed=0)), "barn_1": (barn, dict(seed=3, w=9, d=12)),
        **{f"narrowboat_{i}": (narrowboat, dict(seed=i)) for i in range(3)},
    },
    "alpen": {
        **{f"house_{i}": (chalet, dict(seed=i, w=[9.5, 8.4, 10.6, 9.0, 8.8][i], d=[10, 9, 11, 10, 9][i], floors=[2, 1, 2, 1, 2][i])) for i in range(5)},
        **{f"shop_{i}": (chalet, dict(seed=20 + i, w=[9.6, 9.0, 10][i], d=10, floors=[1, 2, 1][i], shop=True)) for i in range(3)},
        "church": (alp_church, {}), "barn_0": (barn, dict(seed=1, w=9, d=12, mat="timber", roof="shingle")),
    },
    "kasumi": {
        **{f"house_{i}": (machiya, dict(seed=i, w=[6.4, 7.2, 5.8, 8.0][i], d=[9, 8.5, 9, 9][i])) for i in range(4)},
        **{f"block_{i}": (jp_block, dict(seed=i, w=[7, 6.2, 8, 7][i], d=[9, 9, 10, 9][i], floors=[4, 5, 3, 6][i])) for i in range(4)},
        **{f"shop_{i}": (machiya, dict(seed=20 + i, w=[7.2, 7.8, 7.0][i], d=8.5, shop=True)) for i in range(3)},
        "pagoda": (pagoda, {}), "torii": (torii, {}), "stone_lantern": (stone_lantern, {}), "pole": (utility_pole, dict(seed=0)),
        **{f"vending_{i}": (vending, dict(seed=i)) for i in range(3)},
        "lantern_string": (lantern_string, {}),
    },
    "nordlys": {
        **{f"house_{i}": (rorbu, dict(seed=i, w=[6.5, 7.2, 6.0, 7.6, 6.8][i], d=[9, 8, 8.5, 9.5, 8][i], floors=[1, 2, 1, 2, 2][i])) for i in range(5)},
        **{f"shop_{i}": (rorbu, dict(seed=20 + i, w=[7.6, 7.2, 8][i], d=8.5, floors=[2, 1, 2][i], shop=True)) for i in range(3)},
        "church": (alp_church, dict(seed=2, snow=.25)), "chalet": (chalet, dict(seed=31, snow=.3)), "lighthouse": (lighthouse, {}), "rack": (drying_rack, {}), "snowman": (snowman, {}),
    },
    "tamrit": {
        **{f"house_{i}": (adobe, dict(seed=i, w=[7.5, 8.4, 6.8, 9.0, 7.8][i], d=[8.5, 9, 8, 9, 8.5][i], floors=[2, 1, 2, 2, 1][i])) for i in range(5)},
        **{f"shop_{i}": (adobe, dict(seed=20 + i, w=[8, 7.6, 8.6][i], d=8.5, floors=[2, 1, 2][i], shop=True)) for i in range(3)},
        "tower": (kasbah_tower, {}), "gate": (city_gate, {}),
    },
    "mayari": {
        "house_0": (nipa_hut, dict(seed=0, w=6.0, d=6.2)), "house_1": (nipa_hut, dict(seed=1, w=7.0, d=6.4)), "house_2": (bahay_na_bato, dict(seed=2, w=8.4, d=9)), "house_3": (bahay_na_bato, dict(seed=3, w=9.6, d=9, roof="tin")),
        "house_4": (barrio_house, dict(seed=4, w=6.6, d=8)), "house_5": (barrio_house, dict(seed=5, w=7.2, d=8, floors=2)), "house_6": (barrio_house, dict(seed=6, w=6.2, d=7.5, floors=2)),
        "shop_0": (bahay_na_bato, dict(seed=20, w=8.6, d=8.5, shop=True)), "shop_1": (barrio_house, dict(seed=21, w=7.0, d=8, floors=2, shop=True)), "shop_2": (barrio_house, dict(seed=22, w=7.4, d=8, shop=True)),
        "church": (mayari_church, {}), "court": (court, {}), "kiosk": (kiosk, {}), "parol": (parol_lamp, {}), "banderitas": (banderitas, {}),
        "cart_fishball": (cart_fishball, {}), "cart_ihaw": (cart_ihaw, {}), "cart_sorbetes": (cart_sorbetes, {}), "cart_taho": (cart_taho, {}), "cart_turon": (cart_turon, {}), "cart_buko": (cart_buko, {}),
        "pigpen": (pigpen, {}),
        "tindahan_0": (tindahan, dict(seed=0)), "tindahan_1": (tindahan, dict(seed=1, roof="tin")), "tindahan_2": (tindahan, dict(seed=2, w=3.6, roof="tin")), "tindahan_3": (tindahan, dict(seed=4, w=3.4)),
        **{f"bangka_{i}": (bangka, dict(seed=i)) for i in range(4)}, **{f"paraw_{i}": (bangka, dict(seed=i, sail=True)) for i in range(2)},
        "karst_0": (karst, dict(seed=1, rad=9, hh=26)), "karst_1": (karst, dict(seed=5, rad=13, hh=38)), "karst_2": (karst, dict(seed=9, rad=7, hh=17)),
    },
    "vernara": {
        **{f"house_{i}": (tower_house, dict(seed=40 + i, w=[5.2, 4.8, 6.0, 5.4, 4.6, 6.4][i], d=[7.5, 7, 8, 7.5, 7, 7.5][i], floors=[4, 3, 4, 5, 4, 3][i], roof=["gable", "terrace", "hip", "gable", "terrace", "hip"][i])) for i in range(6)},
        **{f"shop_{i}": (tower_house, dict(seed=60 + i, w=[6.6, 6.2, 7.0][i], d=8, floors=[3, 4, 3][i], shop=True, roof=["terrace", "gable", "hip"][i])) for i in range(3)},
        "church": (vernara_church, {}), "aqueduct": (aqueduct, {}), "arena": (arena, {}), "temple": (temple, {}), "arch": (triumph, {}), "obelisk": (obelisk, {}),
        **{f"vespa_{i}": (vespa, dict(seed=i)) for i in range(3)},
    },
    "props": {
        "lamp": (lamp_classic, {}), "lamp_hook": (lamp_hook, {}), "bench": (bench, {}), **{f"planter_{i}": (planter, dict(seed=i)) for i in range(4)},
        **{f"cafe_{i}": (cafe_table, dict(seed=i)) for i in range(3)}, **{f"stall_{i}": (stall, dict(seed=i)) for i in range(3)},
        **{f"crates_{i}": (crates, dict(seed=i)) for i in range(2)}, "fence": (fence, {}), "picket": (picket, {}), "signpost": (signpost, {}),
        "haybale": (haybale, {}), "well": (well, {}), "fountain": (fountain, {}), **{f"rock_{i}": (cairn_rock, dict(seed=i)) for i in range(4)},
        **{f"bike_{i}": (parked_bike, dict(seed=i)) for i in range(4)}, **{f"rowboat_{i}": (rowboat, dict(seed=i)) for i in range(4)},
        "buoys": (buoy_net, {}), "bunting": (bunting, {}),
    },
}


def build(name):
    meshes, info = {}, {}
    for key, (fn, kw) in KITS[name].items():
        mesh = fn(**kw)
        lo, hi = mesh.bounds()
        meshes[key] = mesh
        info[key] = {"w": kw.get("w", round(float(hi[0] - lo[0]), 2)), "d": kw.get("d", round(float(hi[2] - lo[2]), 2)), "h": round(float(hi[1]), 2), "tris": mesh.triangles()}
    write_glb(OUT / f"{name}.glb", meshes)
    return name, info


if __name__ == "__main__":
    names = sys.argv[1:] or list(KITS)
    path = OUT / "kits.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    with ProcessPoolExecutor(6) as pool:
        for name, info in pool.map(build, names):
            data[name] = info
            print(name, {k: v["tris"] for k, v in info.items()})
    path.write_text(json.dumps(data, indent=1))
