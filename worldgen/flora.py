"""Painted trees, shrubs and flowers.

    uv run --with numpy worldgen/flora.py     writes game/assets/kits/flora.glb

Canopies are clouds of leaf cards whose normals point away from the crown, so the
whole crown shades like one soft volume. Vertex colour: rgb = tone, a = sway weight.
Each tree also has a cheap `_far` twin with fewer, larger cards.
"""
import math
from pathlib import Path

import numpy as np

from meshkit import Mesh, R, S, T, hexc, write_glb

OUT = Path(__file__).resolve().parents[1] / "game/assets/kits"
UV = [(0, 1), (1, 1), (1, 0), (0, 0)]


def card(m, c, size, normal, r, mat, tone, sway, crown, face=None):
    """One leaf card at c; shading normal points from the crown centre."""
    f = np.asarray(face if face is not None else normal, float) + r.normal(0, .45, 3)
    f /= np.linalg.norm(f)
    ref = np.array([0, 1.0, 0]) if abs(f[1]) < .9 else np.array([1.0, 0, 0])
    u = np.cross(ref, f); u /= np.linalg.norm(u)
    v = np.cross(f, u)
    a = r.uniform(0, 6.28)
    u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
    s = size / 2
    pts = [c - u * s - v * s, c + u * s - v * s, c + u * s + v * s, c - u * s + v * s]
    nn = []
    for p in pts:
        n = (p - crown) / max(np.linalg.norm(p - crown), 1e-6) * .75 + np.asarray(normal) * .5 + np.array([0, .25, 0])
        nn.append(n / np.linalg.norm(n))
    m.poly(pts, mat, tone, uv=UV, normals=nn, alpha=sway)


def canopy(m, r, blobs, density, size, mat, squash=.85, shade=.5):
    lo = min(b[1] - b[3] for b in blobs)
    hi = max(b[1] + b[3] for b in blobs)
    centre = np.array([np.mean([b[0] for b in blobs]), lo + (hi - lo) * .35, np.mean([b[2] for b in blobs])])
    for bx, by, bz, br in blobs:
        n = max(4, int(density * br * br))
        for i in range(n):  # fibonacci sphere keeps coverage even
            y = 1 - 2 * (i + .5) / n
            a = i * 2.399963 + r.uniform(-.2, .2)
            q = math.sqrt(1 - y * y)
            d = np.array([q * math.cos(a), y, q * math.sin(a)])
            c = np.array([bx, by, bz]) + d * br * np.array([1, squash, 1]) * r.uniform(.72, 1.0)
            t = (c[1] - lo) / max(hi - lo, .1)
            tone = (shade + (1 - shade) * np.clip(t * 1.15, 0, 1)) * r.uniform(.86, 1.1)
            card(m, c, size * r.uniform(.8, 1.2), d, r, mat, (min(tone, 1),) * 3, .25 + .5 * t, centre)


def trunk(m, r, h, r0, r1, lean=.25, branches=(), col=(1, 1, 1), mat="bark"):
    pts = [np.array([lean * math.sin(t * 2.1) * h * .12, -.4 + t * (h + .4), lean * math.sin(t * 1.4 + 1) * h * .06]) for t in np.linspace(0, 1, 6)]
    m.tube(pts, np.linspace(r0 * 1.25, r1, 6), mat, col, 8)
    for x, y, z, rr in branches:
        s = pts[3 if y < h * 1.3 else 4]
        e = np.array([x, y, z])
        mid = (s + e) / 2 + np.array([0, -.12 * h * .3, 0])
        m.tube([s, mid, e], [r1 * .85, r1 * .55, r1 * .25], mat, col, 6)


def broadleaf(seed, h=3.0, spread=2.4, blobs=6, mat="leafcard", size=1.35, far=False, top=1.0, lean=.3, dens=11):
    m, r = Mesh(), np.random.default_rng(seed)
    bs = [(0, h + spread * .75 * top, 0, spread * .72)]
    for i in range(blobs):
        a = 2 * math.pi * i / blobs + r.uniform(-.3, .3)
        q = spread * r.uniform(.5, .72)
        bs.append((q * math.cos(a), h + spread * r.uniform(.15, .75) * top, q * math.sin(a), spread * r.uniform(.42, .58)))
    trunk(m, r, h, .10 * spread + .05, .055 * spread, lean, [(b[0] * .8, b[1], b[2] * .8, 0) for b in bs[1:]] if not far else ())
    canopy(m, r, bs, dens * (.26 if far else 1), size * (1.75 if far else 1), mat)
    return m


def olive(seed, far=False):
    return broadleaf(seed, 1.7, 1.9, 5, "leafsmall", 1.15, far, .8, .9, 11)


def cypress(seed, far=False):
    m, r = Mesh(), np.random.default_rng(seed)
    H = 8.5 + seed % 3
    trunk(m, r, 1.2, .16, .12, 0)
    n = 34 if far else 150
    for i in range(n):
        t = (i + .5) / n
        y = .5 + t * H
        rad = .95 * math.sin(math.pi * min(1, t * .86 + .12)) ** .8
        a = i * 2.4
        d = np.array([math.cos(a), .25, math.sin(a)])
        tone = (.55 + .45 * t) * r.uniform(.85, 1.1)
        card(m, np.array([d[0] * rad * .7, y, d[2] * rad * .7]), (1.7 if far else .95) * (1 - .35 * t), d, r, "leafsmall", (min(1, tone),) * 3, .1 + .6 * t * t, np.array([0, y - .4, 0]))
    return m


def umbrella_pine(seed, far=False):
    m, r = Mesh(), np.random.default_rng(seed)
    h = 6.2 + (seed % 3) * .7
    bs = [(0, h + .9, 0, 2.0)] + [(2.3 * math.cos(a) + r.uniform(-.3, .3), h + .45 + r.uniform(-.2, .3), 2.3 * math.sin(a), r.uniform(1.3, 1.7)) for a in np.linspace(0, 6.28, 7)[:-1]]
    trunk(m, r, h, .3, .17, .8, [(b[0] * .8, b[1] - .3, b[2] * .8, 0) for b in bs[1:]] if not far else (), (1.25, 1.0, .9))
    canopy(m, r, bs, 11 * (.26 if far else 1), 1.35 * (1.75 if far else 1), "leafsmall", .5, .42)
    return m


def conifer(seed, h=9.0, w=2.3, far=False, snow=False, drop=.55, tiers=None, loose=0.0):
    """Tiers of drooping boughs."""
    m, r = Mesh(), np.random.default_rng(seed)
    trunk(m, r, h * .95, .22, .03, .1)
    tiers = tiers or (9 if far else 15)
    for k in range(tiers):
        t = k / (tiers - 1)
        y = h * (.13 + .85 * t)
        rad = w * (1 - t) ** .85 + .28
        n = max(4, int((5 if far else 8) * (1 - t * .5)))
        for i in range(n):
            a = 2 * math.pi * (i + .5 * (k % 2)) / n + r.uniform(-.2, .2)
            o = np.array([math.cos(a), 0, math.sin(a)])
            s = np.array([-o[2], 0, o[0]])
            L, W = rad * r.uniform(.88, 1.1), rad * (.62 if far else .46) + .2
            p0 = np.array([0, y + r.uniform(-loose, loose) * h / tiers, 0])
            p1 = p0 + o * L * .55 + np.array([0, -.12 * L * drop, 0])
            p2 = p0 + o * L + np.array([0, -.55 * L * drop, 0])
            tone0, tone1 = .5 + .2 * t, (.78 + .22 * t) * r.uniform(.9, 1.1)
            up = np.array([0, .8, 0])
            for a0, a1, u0, u1, q0, q1 in ((p0, p1, 0, .55, tone0, (tone0 + tone1) / 2), (p1, p2, .55, 1, (tone0 + tone1) / 2, tone1)):
                w0 = W * (1 if u0 == 0 else 1)
                pts = [a0 - s * w0, a1 - s * w0, a1 + s * w0, a0 + s * w0]
                nn = [up + o * .6 - s * .3, up + o * .8 - s * .3, up + o * .8 + s * .3, up + o * .6 + s * .3]
                cc = [(min(q, 1),) * 3 + (sw,) for q, sw in ((q0, .1), (q1, .3 + .3 * u1), (q1, .3 + .3 * u1), (q0, .1))]
                uv = [(u0, 1), (u1, 1), (u1, 0), (u0, 0)]
                m.poly(pts[::-1], "bough", cc[::-1], uv=uv[::-1], normals=nn[::-1])
                if snow:
                    m.poly([p + np.array([0, .07, 0]) + (p - p0) * -.06 for p in pts][::-1], "boughsnow", cc[::-1], uv=uv[::-1], normals=nn[::-1])
    return m


def palm(seed, far=False):
    m, r = Mesh(), np.random.default_rng(seed)
    h = 6.0 + (seed % 4) * .9
    bend = r.uniform(.5, 1.4)
    pts = [np.array([bend * t * t, -.4 + t * (h + .4), .2 * math.sin(t * 3)]) for t in np.linspace(0, 1, 9)]
    m.tube(pts, [.3, .23, .2, .19, .18, .17, .17, .18, .2], "bark", (1.15, 1.05, .9), 8)
    top = pts[-1]
    n = 10 if far else 18
    for i in range(n):
        a = i * 2.399 + r.uniform(-.15, .15)
        up = .95 - 1.25 * (i / n)
        o = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-o[2], 0, o[0]])
        L = r.uniform(2.5, 3.1)
        prev = None
        for k in range(5):
            u = k / 4
            p = top + o * L * u * (1 - .1 * u) + np.array([0, L * (up * u - .85 * u * u), 0])
            fold = .28
            if prev is not None:
                q, u0 = prev
                tone0, tone1 = .6 + .3 * u0, .6 + .4 * u
                for sg in (-1, 1):
                    e = s * sg * .62 + np.array([0, fold, 0])
                    pp = [q, p, p + e, q + e]
                    vv = .5 if sg < 0 else .5
                    uv = [(u0, .5), (u, .5), (u, 0 if sg > 0 else 1), (u0, 0 if sg > 0 else 1)]
                    nn = [np.array([0, 1, 0]) + o * .3 - s * sg * .25] * 4
                    cc = [(tone0,) * 3 + (.2 + .5 * u0,), (tone1,) * 3 + (.2 + .5 * u,), (tone1,) * 3 + (.3 + .6 * u,), (tone0,) * 3 + (.3 + .6 * u0,)]
                    order = slice(None) if sg < 0 else slice(None, None, -1)
                    m.poly(pp[order], "frond", cc[order], uv=uv[order], normals=nn)
            prev = (p, u)
    for i in range(6):
        with m(T(*(top + np.array([.22 * math.cos(i), -.25, .22 * math.sin(i)])))):
            m.lathe([(0, -.14), (.12, -.05), (.12, .05), (0, .14)], "paint", hexc("b06a2c"), 6)
    return m


def willow(seed, far=False):
    m = broadleaf(seed, 3.2, 2.6, 6, "leafsmall", 1.3, far, .8, .5)
    r = np.random.default_rng(seed + 99)
    for i in range(14 if far else 46):
        a, q = r.uniform(0, 6.28), r.uniform(1.5, 2.9)
        L = r.uniform(1.6, 3.2)
        c = np.array([q * math.cos(a), 4.6 - q * .15, q * math.sin(a)])
        o = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-o[2], 0, o[0]]) * (.75 if far else .5)
        p = [c - s, c + s, c + s * .8 + o * .3 - (0, L, 0), c - s * .8 + o * .3 - (0, L, 0)]
        m.poly([p[3], p[2], p[1], p[0]], "leafsmall", [(.95,) * 3 + (.9,), (.95,) * 3 + (.9,), (.7,) * 3 + (.3,), (.7,) * 3 + (.3,)], uv=UV, normals=[o + (0, .5, 0)] * 4)
    return m


def birch(seed, far=False):
    m, r = Mesh(), np.random.default_rng(seed)
    h = 6.5 + seed % 3
    trunk(m, r, h, .13, .04, .5, (), (2.0, 2.0, 1.95), "birch")
    bs = [(r.uniform(-.7, .7) * (1 - t * .5), h * (.42 + .58 * t), r.uniform(-.7, .7) * (1 - t * .5), 1.35 - .65 * t) for t in np.linspace(0, 1, 6)]
    canopy(m, r, bs, 12 * (.26 if far else 1), 1.05 * (1.75 if far else 1), "leafsmall", .95, .6)
    return m


def bush(seed, size=1.0, mat="leafcard", flowers=None):
    m, r = Mesh(), np.random.default_rng(seed)
    bs = [(r.uniform(-.5, .5) * size, .35 * size, r.uniform(-.4, .4) * size, r.uniform(.45, .65) * size) for _ in range(3)]
    canopy(m, r, bs, 22 / size, .72 * size, mat, .85, .5)
    if flowers:
        for bx, by, bz, br in bs:
            for _ in range(17):
                d = r.normal(0, 1, 3); d[1] = abs(d[1]) + .2; d /= np.linalg.norm(d)
                card(m, np.array([bx, by, bz]) + d * br * 1.02, .21 * size, d, r, "bloomcard", (1, 1, 1), .4, np.array([0, 0, 0]))
    return m


def banana(seed, far=False):
    """A clump of banana plants: soft trunks and torn paddle leaves."""
    m, r = Mesh(), np.random.default_rng(seed)
    for k in range(2 if far else 4):
        a = k * 2.3 + seed
        base = np.array([math.cos(a) * .55 * min(k, 1.6), -.2, math.sin(a) * .55 * min(k, 1.6)])
        h = r.uniform(1.7, 2.9) * (1 if k else 1.15)
        tip = base + (math.cos(a) * .25, h, math.sin(a) * .25)
        m.tube([base, (base + tip) / 2, tip], [.17, .13, .08], "paint", hexc("8a9a52"), 6)
        for i in range(4 if far else 8):
            b = i * 2.4 + r.uniform(-.3, .3)
            o = np.array([math.cos(b), 0, math.sin(b)]); s = np.array([-o[2], 0, o[0]])
            L, up, W = r.uniform(1.5, 2.2), r.uniform(.55, 1.25), r.uniform(.26, .36)
            g = hexc(r.choice(["7fae3e", "6b9c3a", "93bf4c", "5a8c36"]))
            P = [tip + o * L * u + np.array([0, L * (up * u - .95 * u * u), 0]) for u in np.linspace(0, 1, 6)]
            w = [.05, W * .85, W, W * .95, W * .7, .02]
            for j in range(5):
                for sg in (-1, 1):
                    e0, e1 = s * sg * w[j] + (0, w[j] * .35, 0), s * sg * w[j + 1] + (0, w[j + 1] * .35, 0)
                    q = [P[j], P[j + 1], P[j + 1] + e1, P[j] + e0]
                    m.poly(q if sg < 0 else q[::-1], "cloth", g * r.uniform(.85, 1.1), normals=[np.array([0, 1, 0]) + o * .3 - s * sg * .2] * 4)
    if not far:
        for y in range(4):
            with m(T(.35, 1.75 - y * .13, .2)):
                m.lathe([(.05, -.07), (.15 - y * .02, 0), (.05, .07)], "paint", hexc("d9c443"), 8)
    return m


def rice():
    """One paddy hill for the camera-following fields."""
    m, r = Mesh(), np.random.default_rng(3)
    for i in range(6):
        a = i * 1.047 + r.uniform(-.2, .2)
        o = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-o[2], 0, o[0]])
        h, b = r.uniform(.42, .60), r.uniform(.10, .24)
        P = [np.array([0, h * t, 0]) + o * b * t * t for t in (0, .55, 1)]
        for k in range(2):
            w0, w1 = (.016, .013, 0)[k], (.016, .013, 0)[k + 1]
            q = [P[k] - s * w0, P[k] + s * w0, P[k + 1] + s * w1, P[k + 1] - s * w1]
            m.poly(q if k == 0 else q[:3], "petal", (.62 + .25 * k,) * 3)
        if i % 2 == 0:
            e = P[2]
            m.poly([e - s * .012, e + s * .012, e + o * .07 + (0, -.07, 0)], "petal", (1.35, 1.2, .8))
    return m


def vine_row(seed):
    """Two metres of trellised vines."""
    m, r = Mesh(), np.random.default_rng(seed)
    for x in (-1, 1):
        m.box((x, .7, 0), (.08, 1.7, .08), "bark", (1.2, 1.1, 1))
    canopy(m, r, [(x, 1.05, 0, .52) for x in (-.8, -.25, .3, .85)], 26, .62, "leafcard", .9, .5)
    return m


def tulip():
    """Used by the camera-following flower field: origin at the root, about 0.5 m tall."""
    m = Mesh()
    m.tube([(0, 0, 0), (.01, .34, 0)], [.011, .009], "stem", n=3)
    for a in (20, 170, 290):
        with m(R("y", a)):
            m.poly([(-.035, 0, .01), (.035, 0, .01), (.02, .2, .07), (0, .3, .11), (-.02, .2, .07)], "stem", (.9,) * 3)
    with m(T(.01, .33, 0)):
        m.lathe([(0, 0), (.048, .025), (.056, .075), (.036, .135)], "petal", n=6)
        m.lathe([(.036, .135), (0, .1)], "petal", (.6,) * 3, n=6)
    return m


def tuft():
    """Seven curved blades sharing a root, for the camera-following grass."""
    m, r = Mesh(), np.random.default_rng(5)
    for i in range(7):
        a = i * 2.4
        o = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-o[2], 0, o[0]])
        root = o * r.uniform(.02, .16)
        h, b, w = r.uniform(.6, 1.0), r.uniform(.12, .42), r.uniform(.024, .034)
        P = [root + o * b * t * t + np.array([0, h * t, 0]) for t in (0, .55, 1)]
        W = [w, w * .75, 0]
        n = np.array([0, 1.0, 0]) + o * .25
        for k in range(2):
            q = [P[k] - s * W[k], P[k] + s * W[k], P[k + 1] + s * W[k + 1], P[k + 1] - s * W[k + 1]]
            t0, t1 = (0, .55, 1)[k], (0, .55, 1)[k + 1]
            cc = [(t0,) * 3 + (t0,), (t0,) * 3 + (t0,), (t1,) * 3 + (t1,), (t1,) * 3 + (t1,)]
            if k == 1:
                q, cc = q[:3], cc[:3]
            m.poly(q, "blade", cc, uv=[(0, t0), (1, t0), (1, t1), (0, t1)][: len(q)], normals=[n] * len(q))
    return m


def build():
    out = {}
    pairs = {
        "oak": lambda s, f: broadleaf(s, 3.2, 3.0, 7, far=f), "round": lambda s, f: broadleaf(s, 2.3, 1.9, 5, far=f, size=1.1, dens=14),
        "blossom": lambda s, f: broadleaf(s, 2.2, 2.6, 7, "bloomcard", 1.25, f, .75, .9, 12), "olive": olive, "cypress": cypress, "stonepine": umbrella_pine,
        "spruce": lambda s, f: conifer(s, 8 + s % 3 * 1.6, 2.4, f), "larch": lambda s, f: conifer(s, 8.5 + s % 3, 1.75, f, drop=.62, tiers=11 if f else 24, loose=.8),
        "sprucesnow": lambda s, f: conifer(s, 7.5 + s % 3 * 1.6, 2.4, f, True), "palm": palm, "banana": banana, "willow": willow, "birch": birch,
    }
    for name, fn in pairs.items():
        for s in range(3):
            out[f"{name}_{s}"] = fn(s + 1, False)
            out[f"{name}_{s}_far"] = fn(s + 1, True)
    for s in range(3):
        out[f"bush_{s}"] = bush(s, .9 + .2 * s)
        out[f"flowerbush_{s}"] = bush(s + 5, .9 + .2 * s, flowers=True)
    out["vine"] = vine_row(1)
    out["tulip"] = tulip()
    out["rice"] = rice()
    out["tuft"] = tuft()
    return out


if __name__ == "__main__":
    kit = build()
    write_glb(OUT / "flora.glb", kit)
    print({k: v.triangles() for k, v in kit.items() if not k.endswith("_far")})
