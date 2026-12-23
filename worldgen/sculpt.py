"""Sculpting with blended shapes: distance fields in, smooth coloured meshes out.

A Clay collects pieces (each a shape with a colour, finish and rig tag), meshes every
piece with surface nets, snaps the vertices onto the true surface and bakes soft
contact shadow from all the other pieces into the vertex colour.
Vertex colour alpha holds roughness. UV holds (rig region, rig weight).
"""
import numpy as np

from meshkit import Mesh

BIG = 1e3


class Shape:
    def __init__(self, f, lo, hi):
        self.f, self.lo, self.hi = f, np.asarray(lo, float), np.asarray(hi, float)

    def __call__(self, p):
        return self.f(p)

    def moved(self, m):
        """Apply a rigid 4x4 (uniform scale allowed)."""
        s = np.cbrt(abs(np.linalg.det(m[:3, :3])))
        inv = np.linalg.inv(m)
        c = np.array([[x, y, z] for x in (self.lo[0], self.hi[0]) for y in (self.lo[1], self.hi[1]) for z in (self.lo[2], self.hi[2])])
        c = c @ m[:3, :3].T + m[:3, 3]
        return Shape(lambda p: self.f(p @ inv[:3, :3].T + inv[:3, 3]) * s, c.min(0), c.max(0))

    def grow(self, r):
        return Shape(lambda p: self.f(p) - r, self.lo - r, self.hi + r)

    def bumps(self, fn, amp):
        return Shape(lambda p: self.f(p) - fn(p) * amp, self.lo - amp, self.hi + amp)


def V(*a):
    return np.array(a, float)


def ell(c, r):
    c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3).copy()

    def f(p):
        q = p - c
        a = np.linalg.norm(q / r, axis=1)
        b = np.linalg.norm(q / r ** 2, axis=1)
        return np.where(b < 1e-9, -r.min(), a * (a - 1) / np.maximum(b, 1e-9))
    return Shape(f, c - r, c + r)


def cap(a, b, ra, rb=None):
    """A tapered capsule."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    rb = ra if rb is None else rb
    ab = b - a
    L2 = max(ab @ ab, 1e-12)

    def f(p):
        t = np.clip((p - a) @ ab / L2, 0, 1)
        return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
    r = max(ra, rb)
    return Shape(f, np.minimum(a, b) - r, np.maximum(a, b) + r)


def rbox(c, half, r):
    c, half = np.asarray(c, float), np.asarray(half, float)

    def f(p):
        q = np.abs(p - c) - half + r
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return Shape(f, c - half, c + half)


def disc(c, r, half, axis=0, rnd=0.0):
    """A short cylinder along an axis."""
    c = np.asarray(c, float)
    o = [i for i in range(3) if i != axis]

    def f(p):
        q = p - c
        d = np.stack([np.hypot(q[:, o[0]], q[:, o[1]]) - r + rnd, np.abs(q[:, axis]) - half + rnd], 1)
        return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - rnd
    e = np.full(3, r); e[axis] = half
    return Shape(f, c - e, c + e)


def ring(c, R, r, axis=1, squash=(1, 1)):
    """A torus; squash scales its two in-plane axes."""
    c = np.asarray(c, float)
    o = [i for i in range(3) if i != axis]

    def f(p):
        q = p - c
        d = np.hypot(q[:, o[0]] / squash[0], q[:, o[1]] / squash[1]) - R
        return np.hypot(d * min(squash), q[:, axis]) - r
    e = np.full(3, r); e[o[0]] = R * squash[0] + r; e[o[1]] = R * squash[1] + r
    return Shape(f, c - e, c + e)


def half(n, d):
    """Keeps the side n.p < d; only useful inside cut() and both()."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    return Shape(lambda p: p @ n - d, [-BIG] * 3, [BIG] * 3)


def profile(points, axis, lo, hi, rnd=0.0):
    """A polygon in the plane across `axis`, extruded from lo to hi."""
    v = np.asarray(points, float)
    o = [i for i in range(3) if i != axis]

    def f(p):
        q = p[:, o]
        d = np.full(len(p), BIG); s = np.ones(len(p))
        for i in range(len(v)):
            a, b = v[i], v[i - 1]
            e, w = b - a, q - a
            t = np.clip(w @ e / max(e @ e, 1e-12), 0, 1)
            d = np.minimum(d, np.linalg.norm(w - t[:, None] * e, axis=1))
            c = np.stack([q[:, 1] >= a[1], q[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]])
            s = np.where(c.all(0) | (~c).all(0), -s, s)
        g = np.stack([s * d + rnd, np.maximum(lo - p[:, axis], p[:, axis] - hi) + rnd], 1)
        return np.linalg.norm(np.maximum(g, 0), axis=1) + np.minimum(g.max(1), 0) - rnd
    a, b = np.empty(3), np.empty(3)
    a[o], b[o], a[axis], b[axis] = v.min(0), v.max(0), lo, hi
    return Shape(f, a, b)


def _smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


def join(*shapes, k=0.0):
    def f(p):
        d = shapes[0](p)
        for s in shapes[1:]:
            d = _smin(d, s(p), k)
        return d
    return Shape(f, np.min([s.lo for s in shapes], 0) - k * .25, np.max([s.hi for s in shapes], 0) + k * .25)


def cut(a, *others, k=0.0):
    def f(p):
        d = a(p)
        for o in others:
            d = -_smin(-d, o(p), k)
        return d
    return Shape(f, a.lo, a.hi)


def both(a, *others, k=0.0):
    def f(p):
        d = a(p)
        for o in others:
            d = -_smin(-d, -o(p), k)
        return d
    return Shape(f, np.max([a.lo, *[o.lo for o in others]], 0), np.min([a.hi, *[o.hi for o in others]], 0))


def chain(pts, radii, k=0.0):
    pts = [np.asarray(p, float) for p in pts]
    return join(*[cap(a, b, ra, rb) for a, b, ra, rb in zip(pts, pts[1:], radii, radii[1:])], k=k)


def mirror(s):
    """Union with the X mirror image."""
    e = max(abs(s.lo[0]), abs(s.hi[0]))
    return Shape(lambda p: np.minimum(s(p), s(p * (-1, 1, 1))), [-e, s.lo[1], s.lo[2]], [e, s.hi[1], s.hi[2]])


def gradient(f, p, e):
    g = np.stack([f(p + d) - f(p - d) for d in np.eye(3) * e], 1)
    return g / (2 * e)


def surface(shape, h):
    """Surface nets, then a few Newton steps onto the exact surface."""
    lo, hi = shape.lo - 1.6 * h, shape.hi + 1.6 * h
    n = np.maximum(np.ceil((hi - lo) / h).astype(int) + 1, 3)
    ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    D = np.concatenate([shape(c) for c in np.array_split(G, max(1, len(G) // 200000))]).reshape(n)
    inside = D < 0
    c = np.zeros(n - 1, int)
    corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    sl = lambda o: tuple(slice(q, m - 1 + q) for q, m in zip(o, n))
    for o in corner:
        c += inside[sl(o)]
    cells = np.argwhere((c > 0) & (c < 8))
    if not len(cells):
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), int)
    index = np.full(n - 1, -1); index[tuple(cells.T)] = np.arange(len(cells))
    acc, cnt = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for a in corner:
        for axis in range(3):
            if a[axis]:
                continue
            b = list(a); b[axis] = 1
            pa, pb = cells + a, cells + b
            da, db = D[tuple(pa.T)], D[tuple(pb.T)]
            x = (da < 0) != (db < 0)
            t = np.where(x, da / np.where(da == db, 1, da - db), 0)
            acc += np.where(x[:, None], pa + t[:, None] * (np.asarray(b) - a), 0); cnt += x
    P = lo + h * acc / cnt[:, None]
    tris = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        s0 = [slice(None)] * 3; s1 = [slice(None)] * 3
        s0[axis], s1[axis] = slice(0, -1), slice(1, None)
        x = inside[tuple(s0)] != inside[tuple(s1)]
        e = np.argwhere(x)
        e = e[(e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < n[u] - 1) & (e[:, v] < n[v] - 1)]
        q = []
        for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)):
            k = e.copy(); k[:, u] -= du; k[:, v] -= dv
            q.append(index[tuple(k.T)])
        q = np.stack(q, 1)
        flip = ~inside[tuple(e.T)]
        q[flip] = q[flip][:, ::-1]
        tris += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    e = h * .2
    for _ in range(3):
        g = gradient(shape, P, e)
        step = shape(P)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), .05)
        L = np.linalg.norm(step, axis=1, keepdims=True)
        P = P - step * np.minimum(1, .5 * h / np.maximum(L, 1e-9))
    N = gradient(shape, P, e)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    return P, N, np.concatenate(tris)


class Clay:
    def __init__(self, quality=1.0, shade=.55):
        self.pieces, self.still, self.q, self.shade = [], (), quality, shade

    def add(self, shape, h, col, rough=.85, rig=(0, 0), solid=True):
        """col: rgb or fn(p, n) -> rgb. rig: (region, weight or fn(p) -> weight)."""
        self.pieces.append((shape, h / self.q, col, rough, rig, solid))
        return shape

    def mesh(self, flip=True, mat="cast"):
        solids = [s for s, *_, ok in self.pieces if ok]
        # A part that moves uncovers what is behind it, so it only hides pieces it travels with.
        still = lambda r: "still" if r in self.still else r
        group = {id(p[0]): still(p[4][0]) for p in self.pieces}
        out = Mesh()
        for shape, h, col, rough, (region, weight), _ in self.pieces:
            P, N, F = surface(shape, h)
            if not len(P):
                continue
            buried = np.zeros(len(P), bool)
            for other in solids:
                if other is shape or group[id(other)] != still(region):
                    continue
                box = ((P > other.lo) & (P < other.hi)).all(1)
                if box.any():
                    buried[box] |= other(P[box]) < -max(.010, h * .5)
            F = F[~buried[F].all(1)]
            used = np.unique(F)
            if not len(used):
                continue
            back = np.zeros(len(P), int); back[used] = np.arange(len(used))
            P, N, F = P[used], N[used], back[F]
            ao = np.ones(len(P))
            for d, w in ((.025, .35), (.07, .35), (.16, .30)):
                q = P + N * d
                near = np.full(len(P), d)
                for s in solids:
                    box = ((q > s.lo - d) & (q < s.hi + d)).all(1)
                    if box.any():
                        near[box] = np.minimum(near[box], s(q[box]))
                ao -= w * np.clip(1 - near / d, 0, 1)
            c = np.broadcast_to(col(P, N) if callable(col) else np.asarray(col, float), (len(P), 3))
            c = c * (1 - self.shade + self.shade * np.clip(ao, 0, 1))[:, None]
            w = weight(P) if callable(weight) else np.full(len(P), float(weight))
            if flip:  # authored facing +Z, exported facing -Z like every other actor
                P, N = P * (-1, 1, -1), N * (-1, 1, -1)
            d = out.parts.setdefault(mat, {"p": [], "n": [], "u": [], "c": [], "i": [], "k": 0})
            d["p"].append(P); d["n"].append(N); d["u"].append(np.stack([np.full(len(P), float(region)), np.clip(w, 0, 1)], 1))
            d["c"].append(np.hstack([np.clip(c, 0, 1), np.full((len(P), 1), rough)]))
            d["i"].append(F + d["k"]); d["k"] += len(P)
        return out


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
