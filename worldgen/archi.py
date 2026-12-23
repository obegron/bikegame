"""Shared architecture: walls with real openings, windows, doors, roofs, balconies."""
import math

import numpy as np

from meshkit import Mesh, R, S, T, hexc

CREAM = (1.0, 1.0, 1.0)
IRON = hexc("2b2f33")


class House:
    """A mesh plus the random stream that decorates it."""

    def __init__(self, seed, w, d):
        self.m = Mesh()
        self.r = np.random.default_rng(seed)
        self.w, self.d = w, d

    def face(self, side, w=None, d=None):
        w, d = w or self.w, d or self.d
        return {"front": T(0, 0, d / 2), "back": R("y", 180) @ T(0, 0, d / 2),
                "right": R("y", 90) @ T(0, 0, w / 2), "left": R("y", -90) @ T(0, 0, w / 2)}[side]

    def crooked(self, amount=0.05):
        """Low-frequency warp: nothing in a storybook town is quite plumb."""
        ph = self.r.uniform(0, 6.28, 4)
        a = amount

        def fn(p):
            q = p.copy()
            h = np.clip(p[:, 1], 0, None)
            q[:, 0] += a * np.sin(h * 0.42 + ph[0]) * np.minimum(h * 0.4, 1) + a * 0.35 * np.sin(p[:, 2] * 0.8 + ph[1]) * np.minimum(h * 0.3, 1)
            q[:, 2] += a * 0.7 * np.sin(h * 0.36 + ph[2]) * np.minimum(h * 0.4, 1)
            q[:, 1] += a * 0.6 * np.sin(p[:, 0] * 0.55 + ph[3]) * np.minimum(h * 0.25, 1)
            return q
        self.m.warp(fn)


def wall(m, w, v0, v1, holes, mat="wall", depth=0.17, col=CREAM, reveal=None):
    """Wall in the XY plane facing +Z, centred on X, pierced by holes
    (u, v, width, height, arched)."""
    rects = [(u - a / 2, v, u + a / 2, v + b) for u, v, a, b, *_ in holes]
    xs = sorted({-w / 2, w / 2, *[r[0] for r in rects], *[r[2] for r in rects]})
    ys = sorted({v0, v1, *[r[1] for r in rects], *[r[3] for r in rects]})
    ys = [y for y in ys if v0 <= y <= v1]
    for y0, y1 in zip(ys, ys[1:]):
        run = None
        for x0, x1 in zip(xs, xs[1:]):
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            solid = not any(r[0] < cx < r[2] and r[1] < cy < r[3] for r in rects)
            if solid:
                run = (run[0], x1) if run else (x0, x1)
            if run and (not solid or x1 == xs[-1]):
                m.poly([(run[0], y0, 0), (run[1], y0, 0), (run[1], y1, 0), (run[0], y1, 0)], mat, col)
                run = None
    rm = reveal or mat
    dark = np.asarray(col) * 0.86
    for h, (x0, y0, x1, y1) in zip(holes, rects):
        arched = len(h) > 4 and h[4]
        spring = y1 - (x1 - x0) / 2 * 0.9 if arched else y1
        m.poly([(x0, y0, -depth), (x0, y0, 0), (x0, spring, 0), (x0, spring, -depth)][::-1], rm, dark)
        m.poly([(x1, y0, 0), (x1, y0, -depth), (x1, spring, -depth), (x1, spring, 0)][::-1], rm, dark)
        m.poly([(x0, y0, 0), (x1, y0, 0), (x1, y0, -depth), (x0, y0, -depth)], rm, col)
        if not arched:
            m.poly([(x0, y1, -depth), (x1, y1, -depth), (x1, y1, 0), (x0, y1, 0)], rm, dark * 0.8)
            continue
        c, rx, ry = (x0 + x1) / 2, (x1 - x0) / 2, y1 - spring
        a = np.linspace(math.pi, 0, 11)
        arc = [(c + math.cos(t) * rx, spring + math.sin(t) * ry) for t in a]
        for (ax, ay), (bx, by) in zip(arc, arc[1:]):
            m.poly([(ax, ay, 0), (bx, by, 0), (bx, y1, 0), (ax, y1, 0)], mat, col)
            m.poly([(ax, ay, -depth), (bx, by, -depth), (bx, by, 0), (ax, ay, 0)], rm, dark * 0.85)


def leaf_tuft(m, r, c, size, n, col, mat="leaf"):
    """A few crossed leaf cards."""
    for _ in range(n):
        with m(T(*c) @ R("y", r.uniform(0, 360)) @ R("x", r.uniform(-50, 20)) @ R("z", r.uniform(-25, 25))):
            s = size * r.uniform(0.75, 1.15) / 2
            k = np.asarray(col) * r.uniform(0.75, 1.2)
            m.poly([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], mat, k, uv=[(0, 1), (1, 1), (1, 0), (0, 0)],
                   normals=[(-.5, .5, .7), (.5, .5, .7), (.4, 1, .4), (-.4, 1, .4)], alpha=0.15)


BLOOMS = ["e8486b", "f27fa0", "f7d14c", "ffffff", "d9443c", "b86bd1", "ff8a4a"]


def flower_box(m, r, u, v, w, z, col=None, box="paint", box_col=hexc("7a4b30")):
    m.box((u, v - 0.09, z + 0.10), (w, 0.17, 0.2), box, box_col, ch=0.015)
    bloom = col if col is not None else hexc(r.choice(BLOOMS))
    n = max(3, int(w / 0.2))
    for i in range(n):
        x = u - w / 2 + w * (i + 0.5) / n
        leaf_tuft(m, r, (x, v + 0.05, z + 0.12), 0.32, 2, hexc("5f9440"))
        leaf_tuft(m, r, (x, v + 0.13, z + 0.15), 0.27, 2, bloom, "bloom")


def window(h, u, v, w, hh, frame="trim", mull=(1, 2), shutters=None, sill=True, lintel=False, arched=False,
           box=0.0, depth=0.17, bar=0.05, sill_mat="trim", fcol=CREAM, awn=None):
    """Dress an opening already cut with wall()."""
    m, r = h.m, h.r
    z = -depth + 0.02
    seed = r.random()
    m.poly([(u - w / 2, v, z), (u + w / 2, v, z), (u + w / 2, v + hh, z), (u - w / 2, v + hh, z)], "glass",
           (seed, r.random(), w / 4), uv=[(0, 1), (1, 1), (1, 0), (0, 0)])
    f = bar * 1.35
    zf = z + 0.035
    m.box((u, v + f / 2, zf), (w, f, 0.07), frame, fcol, skip="z")
    m.box((u, v + hh - f / 2, zf), (w, f, 0.07), frame, fcol, skip="z")
    for s in (-1, 1):
        m.box((u + s * (w - f) / 2, v + hh / 2, zf), (f, hh, 0.07), frame, fcol, skip="z")
    for i in range(1, mull[0] + 1):
        m.box((u - w / 2 + w * i / (mull[0] + 1), v + hh / 2, zf - 0.01), (bar, hh, 0.05), frame, fcol, skip="zyY")
    for i in range(1, mull[1] + 1):
        m.box((u, v + hh * i / (mull[1] + 1), zf - 0.015), (w, bar * 0.8, 0.04), frame, fcol, skip="zxX")
    if sill:
        m.box((u, v - 0.05, 0.05), (w + 0.22, 0.1, 0.22), sill_mat, CREAM, ch=0.015, skip="")
    if lintel:
        m.box((u, v + hh + 0.09, 0.025), (w + 0.26, 0.18, 0.09), sill_mat, CREAM, ch=0.015)
    if shutters:
        sw = w / 2
        for s in (-1, 1):
            ang = r.uniform(4, 16) if r.random() < 0.8 else r.uniform(30, 60)
            with m(T(u + s * w / 2, v, 0.03) @ R("y", -s * ang)):
                m.box((s * sw / 2, hh / 2, 0.02), (sw, hh, 0.045), shutters, CREAM, ch=0.01)
                k = max(4, int(hh / 0.17))
                for i in range(k):
                    m.box((s * sw / 2, hh * (i + 0.7) / (k + 0.4), 0.05), (sw * 0.76, 0.035, 0.03), shutters, np.array(CREAM) * 0.8, skip="zxX")
    if r.random() < box:
        flower_box(m, r, u, v - 0.02, w * 0.95, 0.06)
    if awn is not None:
        awning(m, u, v + hh + 0.12, w + 0.4, 0.75, awn)


def door(h, u, v, w, hh, mat="shutter", arched=False, depth=0.17, step=True, glass_top=True):
    m, r = h.m, h.r
    z = -depth + 0.02
    m.box((u, v + hh / 2, z - 0.02), (w, hh, 0.06), mat, CREAM, skip="z")
    for s in (-1, 1):
        for p, q in ((0.08, 0.40), (0.46, 0.66 if glass_top else 0.92)):
            m.box((u + s * w * 0.235, v + hh * (p + q) / 2, z + 0.02), (w * 0.33, hh * (q - p), 0.035), mat, np.array(CREAM) * 0.82, ch=0.012)
    if glass_top:
        m.poly([(u - w * .4, v + hh * .72, z + .02), (u + w * .4, v + hh * .72, z + .02), (u + w * .4, v + hh * .94, z + .02), (u - w * .4, v + hh * .94, z + .02)],
               "glass", (r.random(), 0.9, 0.2), uv=[(0, 1), (1, 1), (1, .5), (0, .5)])
    m.box((u + w * 0.36, v + hh * 0.46, z + 0.06), (0.05, 0.12, 0.06), "metal", hexc("d6a94a"))
    if step:
        m.box((u, v - 0.06, 0.18), (w + 0.5, 0.16, 0.42), "stone", CREAM, ch=0.025)


def awning(m, u, v, w, out, colors, drop=0.5, stripes=None):
    """Striped cloth awning with a scalloped valance."""
    n = stripes or max(5, int(w / 0.34) | 1)
    a, b = colors
    for i in range(n):
        x0, x1 = u - w / 2 + w * i / n, u - w / 2 + w * (i + 1) / n
        c = a if i % 2 == 0 else b
        m.poly([(x0, v - drop, out), (x1, v - drop, out), (x1, v, 0.02), (x0, v, 0.02)], "cloth", c)
        xm = (x0 + x1) / 2
        m.poly([(x0, v - drop - .13, out + .01), (xm, v - drop - .2, out + .01), (x1, v - drop - .13, out + .01), (x1, v - drop, out), (x0, v - drop, out)], "cloth", c * 0.92)
    for s in (-1, 1):
        x = u + s * w / 2
        m.poly([(x, v - drop, out), (x, v, 0.02), (x, v - drop, 0.02)] if s < 0 else [(x, v - drop, out), (x, v - drop, 0.02), (x, v, 0.02)], "cloth", a * 0.9)


def railing(m, w, d, y, hh=0.95, mat="metal", col=IRON, gap=0.13, thick=0.022):
    """Balcony railing around three sides, projecting d from the wall."""
    runs = [((-w / 2, d), (w / 2, d)), ((-w / 2, 0), (-w / 2, d)), ((w / 2, 0), (w / 2, d))]
    for (x0, z0), (x1, z1) in runs:
        ln = math.hypot(x1 - x0, z1 - z0)
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        along = (ln, 0.045, 0.05) if z0 == z1 else (0.05, 0.045, ln)
        m.box((cx, y + hh, cz), along, mat, col)
        m.box((cx, y + 0.1, cz), (along[0], 0.025, along[2]), mat, col)
        k = max(1, int(ln / gap))
        for i in range(k + 1):
            t = i / k
            m.box((x0 + (x1 - x0) * t, y + hh / 2, z0 + (z1 - z0) * t), (thick, hh, thick), mat, col, skip="yY")


def balcony(h, u, v, w, d=0.95, mat="stone", rail="metal", col=IRON, flowers=0.6):
    m, r = h.m, h.r
    with m(T(u, v, 0)):
        m.box((0, -0.09, d / 2), (w + 0.1, 0.16, d + 0.08), mat, CREAM, ch=0.03)
        for s in (-1, 1):
            m.prism([(0, -0.55), (0.12, -0.55), (d * 0.75, -0.17), (0, -0.17)][::1], -0.07, 0.07, mat) if False else None
            m.box((s * w * 0.36, -0.27, 0.2), (0.13, 0.24, 0.4), mat, CREAM, ch=0.03)
        railing(m, w, d, 0, mat=rail, col=col)
        if r.random() < flowers:
            bloom = hexc(r.choice(BLOOMS))
            for i in range(int(w / 0.3)):
                x = -w / 2 + 0.15 + i * 0.3
                if r.random() < 0.8:
                    leaf_tuft(m, r, (x, 0.72, d + 0.05), 0.42, 2, hexc("5f9440"))
                    leaf_tuft(m, r, (x, 0.78, d + 0.12), 0.36, 2, bloom, "bloom")


# ------------------------------------------------------------------- roofs

def slope(m, a, b, c, d, mat="roof", nu=5, nv=3, sag=0.06, thick=0.14, col=CREAM, curve=0.0, edge=None):
    """Roof plane. a-b is the eave (left to right seen from outside), d-c the ridge."""
    a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
    down = np.array([0, -1.0, 0])

    def pt(u, v):
        p = (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v
        return p + down * (sag * math.sin(math.pi * u) * v + curve * math.sin(math.pi * v))
    lift = np.array([0, thick, 0])
    for i in range(nu):
        for j in range(nv):
            u0, u1, v0, v1 = i / nu, (i + 1) / nu, j / nv, (j + 1) / nv
            q = [pt(u0, v0) + lift, pt(u1, v0) + lift, pt(u1, v1) + lift, pt(u0, v1) + lift]
            if np.linalg.norm(q[2] - q[3]) < 1e-3:
                q = q[:3]
            m.poly(q, mat, col)
            m.poly([pt(u1, v0), pt(u0, v0), pt(u0, v1), pt(u1, v1)], "wood", (0.62, 0.6, 0.6))
    em = edge or mat
    for i in range(nu):
        u0, u1 = i / nu, (i + 1) / nu
        m.poly([pt(u0, 0), pt(u1, 0), pt(u1, 0) + lift, pt(u0, 0) + lift], em, np.asarray(col) * 0.85)
    for u, flip in ((0, True), (1, False)):
        for j in range(nv):
            q = [pt(u, j / nv), pt(u, (j + 1) / nv), pt(u, (j + 1) / nv) + lift, pt(u, j / nv) + lift]
            m.poly(q[::-1] if flip else q, em, np.asarray(col) * 0.85)


def ridge(m, a, b, mat="roof", r=0.12, step=0.42, col=CREAM):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ln = np.linalg.norm(b - a)
    k = max(2, int(ln / step))
    pts = [a + (b - a) * i / k for i in range(k + 1)]
    m.tube(pts, [r * (1.12 if i % 2 else 0.95) for i in range(k + 1)], mat, np.asarray(col) * 0.92, n=6)


def gable_roof(h, y, rise, over=0.45, side_over=0.3, along="x", mat="roof", wallmat="wall", w=None, d=None,
               sag=0.07, curve=0.0, rafters=True, board="trim", thick=0.14, wcol=CREAM, snow=0.0, end_walls=True):
    """along: direction of the ridge."""
    m = h.m
    w, d = w or h.w, d or h.d
    with m(np.eye(4) if along == "x" else R("y", 90)):
        L, D = (w, d) if along == "x" else (d, w)
        half, ex = D / 2, L / 2 + side_over
        k = rise / half
        lo = y - over * k
        for s in (0, 180):
            with m(R("y", s)):
                slope(m, (-ex, lo, half + over), (ex, lo, half + over), (ex, y + rise, 0), (-ex, y + rise, 0), mat, sag=sag, curve=curve, thick=thick)
                if rafters:
                    n = int(L / 0.75)
                    for i in range(n + 1):
                        with m(T(-L / 2 + L * i / n, y - 0.06, half) @ R("x", math.degrees(math.atan(k)))):
                            m.box((0, 0, over * 0.45), (0.09, 0.12, over * 0.95), "wood", (0.7, 0.7, 0.7), skip="z")
                if snow:
                    slope(m, (-ex - .05, lo + .06, half + over + .06), (ex + .05, lo + .06, half + over + .06), (ex + .05, y + rise + .1, 0), (-ex - .05, y + rise + .1, 0),
                          "snow", nu=8, nv=4, sag=sag, curve=curve - snow * 0.5, thick=thick + snow)
        if not snow:
            ridge(m, (-ex, y + rise + thick, 0), (ex, y + rise + thick, 0), mat)
        for s in (-1, 1):
            if end_walls:
                q = [(s * L / 2, y, half), (s * L / 2, y, -half), (s * L / 2, y + rise, 0)]
                m.poly(q if s > 0 else q[::-1], wallmat, wcol)
            if board:
                for t in (-1, 1):
                    p0, p1 = np.array([s * ex, lo, t * (half + over)]), np.array([s * ex, y + rise, 0.0])
                    n = np.array([0, -0.24, 0])
                    q = [p0 + n + (s * .03, 0, 0), p1 + n + (s * .03, 0, 0), p1 + (s * .03, .1, 0), p0 + (s * .03, .1, 0)]
                    m.poly(q if s * t > 0 else q[::-1], board, CREAM)


def hip_roof(h, y, rise, over=0.45, mat="roof", w=None, d=None, sag=0.05, thick=0.14, curve=0.0, ridge_mat=None, col=CREAM):
    m = h.m
    w, d = w or h.w, d or h.d
    x, z = w / 2 + over, d / 2 + over
    k = rise / (min(x, z))
    lo = y - over * k * 0.6
    if w >= d:
        r0, r1 = np.array([-(x - z), lo + rise, 0.0]), np.array([x - z, lo + rise, 0.0])
        slope(m, (-x, lo, z), (x, lo, z), r1, r0, mat, sag=sag, thick=thick, curve=curve, col=col)
        slope(m, (x, lo, -z), (-x, lo, -z), r0, r1, mat, sag=sag, thick=thick, curve=curve, col=col)
        slope(m, (x, lo, z), (x, lo, -z), r1, r1, mat, sag=0, thick=thick, curve=curve, col=col)
        slope(m, (-x, lo, -z), (-x, lo, z), r0, r0, mat, sag=0, thick=thick, curve=curve, col=col)
    else:
        r0, r1 = np.array([0.0, lo + rise, z - x]), np.array([0.0, lo + rise, x - z])
        slope(m, (x, lo, z), (x, lo, -z), r1, r0, mat, sag=sag, thick=thick, curve=curve, col=col)
        slope(m, (-x, lo, -z), (-x, lo, z), r0, r1, mat, sag=sag, thick=thick, curve=curve, col=col)
        slope(m, (-x, lo, z), (x, lo, z), r0, r0, mat, sag=0, thick=thick, curve=curve, col=col)
        slope(m, (x, lo, -z), (-x, lo, -z), r1, r1, mat, sag=0, thick=thick, curve=curve, col=col)
    t = np.array([0, thick, 0])
    rm = ridge_mat or mat
    if np.linalg.norm(r1 - r0) > 0.4:
        ridge(m, r0 + t, r1 + t, rm, col=col)
    for sx in (-1, 1):
        for sz in (-1, 1):
            top = (r1 if sx > 0 else r0) if w >= d else (r0 if sz > 0 else r1)
            corner = np.array([sx * x, lo, sz * z])
            mid = (corner + top) / 2 - np.array([0, curve, 0])
            ridge(m, corner + t, mid + t, rm, 0.1, col=col)
            ridge(m, mid + t, top + t, rm, 0.1, col=col)


def chimney(m, x, y, z, hh=1.5, s=0.6, mat="stone", pots=2, col=CREAM):
    m.box((x, y + hh / 2, z), (s, hh, s * 0.8), mat, col)
    m.box((x, y + hh, z), (s + 0.16, 0.14, s * 0.8 + 0.16), mat, np.asarray(col) * 0.9, ch=0.03)
    for i in range(pots):
        with m(T(x + (i - (pots - 1) / 2) * 0.26, y + hh + 0.06, z)):
            m.lathe([(0.1, 0), (0.085, 0.3), (0.11, 0.34), (0.0, 0.34)], "paint", hexc("b5623f"), 8)


def lantern(m, x, y, z, out=0.4, col=IRON):
    """Wall lantern on a bracket."""
    m.box((x, y + 0.24, z + out / 2), (0.03, 0.03, out), "metal", col)
    with m(T(x, y - 0.12, z + out)):
        m.lathe([(0.05, 0), (0.09, 0.03), (0.12, 0.26), (0.0, 0.26)], "glow", hexc("ffc873"), 6, smooth=False)
        m.lathe([(0.15, 0.26), (0.03, 0.38), (0.0, 0.38)], "metal", col, 6, smooth=False)


def signboard(m, u, v, w, hh, z=0.06, mat="sign"):
    """Blank shop fascia; the game projects painted lettering in front of it."""
    m.box((u, v, z), (w, hh, 0.09), "shutter", CREAM, ch=0.02)
    m.box((u, v, z + 0.03), (w - 0.14, hh - 0.12, 0.06), "paint", hexc("f3e6c8"), skip="z")


def bays(w, n, margin=0.9):
    if n == 1:
        return [0.0]
    return list(np.linspace(-w / 2 + margin, w / 2 - margin, n))
