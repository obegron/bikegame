"""Traffic for every postcard, sculpted facing +Z and exported facing -Z.

Rig regions: 0 paint (white areas take the colour of the car), 1 wheels, 2 glass,
3 headlights, 4 tail lights, 5 fixed colour, 6 signs that glow at night.
Every builder returns (clay, rig) with rig = length, width, height, front, back, radius.
"""
import math

import numpy as np

from meshkit import R, S, T, hexc
from sculpt import *

W1 = V(1, 1, 1)
RUBBER, STEEL, CHROME, BLACK = hexc("1c1c1f"), hexc("b9bcc0"), hexc("dfe3e6"), hexc("151517")
GLASS = hexc("20303a")
FIX = (5, 0)
GH = .0135  # windows are the first thing a rider sees up close


def wheels(c, x, zs, r, w=.105, hub=None, single=False):
    hub = STEEL if hub is None else hub
    for z in zs:
        for sx in ((0,) if single else (-1, 1)):
            cx = sx * x
            tyre = cut(disc((cx, r, z), r, w, 0, .035), disc((cx + sx * w, r, z), r * .64, w * .55, 0, .01), k=.012)
            tread = lambda p, z=z: np.sin(np.arctan2(p[:, 1] - r, p[:, 2] - z) * 36) * ss(r * .9, r * .97, np.hypot(p[:, 1] - r, p[:, 2] - z))
            c.add(tyre.bumps(tread, .004), .024, RUBBER * 1.4, .9, (1, 0), True)
            face = sx if sx else 1
            dish = join(disc((cx + face * w * .55, r, z), r * .62, w * .16, 0, .012), disc((cx + face * w * .72, r, z), r * .20, w * .22, 0, .015), k=.02)
            holes = [disc((cx + face * w * .7, r + math.cos(a) * r * .42, z + math.sin(a) * r * .42), r * .095, .06, 0) for a in np.arange(6) * math.pi / 3]
            c.add(cut(dish, *holes, k=.006), .016, hub, .35, (1, 0), True)
            if single:
                c.add(disc((-w * .55, r, z), r * .62, w * .16, 0, .012), .02, hub, .35, (1, 0), True)


def panel(poly, axis, lo, hi):
    return profile(poly, axis, lo, hi, .0)


def motor(s):
    """A car from its side silhouette: s holds the lower body and cabin polygons as (y, z)."""
    c = Clay(s.get("q", 1.0))
    w, h = s["w"], s["h"]
    lower = both(profile(s["lower"], 0, -w, w, s.get("rl", .07)), profile(plan(s["lower"], w, s.get("nose", .16)), 1, -1, 4, .05), k=s.get("kl", .09))
    lean = s.get("lean", .24)
    y0 = s["belt"]
    cw = s.get("cw", w - .05)
    n = math.hypot(1, lean)
    sides = [Shape(lambda p, q=q: (q * p[:, 0] + lean * (p[:, 1] - y0) - cw) / n, [-BIG] * 3, [BIG] * 3) for q in (-1, 1)]
    cabin = both(profile(s["cabin"], 0, -w, w, s.get("rc", .06)), *sides, k=s.get("kc", .10))
    body = join(lower, cabin, k=s.get("join", .05))
    r = s["r"]
    arches = [disc((sx * w, r + .02, z), r + .055, .20, 0) for z in ((-s["back"],) if s.get("three") else (s["front"], -s["back"])) for sx in (-1, 1)]
    if s.get("three"):
        arches.append(disc((0, r - .02, s["front"]), r + .06, .14, 0))
    shell = cut(body, *arches, k=.02)
    if s.get("cuts"):
        shell = cut(shell, *s["cuts"], k=.02)
    grooves = [rbox((0, (a + b) / 2, z), (w + .1, (b - a) / 2, .007), .002) for z, a, b in s.get("doors", [])]
    skin = shell
    for g in grooves:
        c.add(both(body.grow(.0025), g), .016, BLACK * 1.5, .7, FIX)
    trim = s.get("trim")
    c.add(skin, h, trim if trim else (lambda p, n: np.broadcast_to(W1, (len(p), 3))), .32, (0, 0), True)
    c.add(both(body.grow(-.05), rbox((0, .36, 0), (w - .06, .16, s["front"] + .35), .02)), .05, BLACK, .9, FIX, True)
    out = lambda e: cut(cabin.grow(e), *[q.grow(.03) for q in s.get("cuts", [])])  # glass never fills an open cabin
    for g in s["side"]:
        c.add(both(out(.0050), panel(grow2(g, .022), 0, -BIG, BIG), Shape(lambda p: .30 * cw - np.abs(p[:, 0]), [-BIG] * 3, [BIG] * 3)), GH, BLACK, .5, FIX)
        c.add(both(out(.0130), panel(g, 0, -BIG, BIG), Shape(lambda p: .30 * cw - np.abs(p[:, 0]), [-BIG] * 3, [BIG] * 3)), GH, GLASS, .08, (2, 0))
    zm = np.mean([q[1] for q in s["cabin"]])
    for g, sg in ((s["screen"], 1), (s["rear"], -1)):
        if g is None:
            continue
        keep = Shape(lambda p, sg=sg: sg * (zm - p[:, 2]), [-BIG] * 3, [BIG] * 3)
        c.add(both(out(.0050), panel(grow2(g, .022), 2, -BIG, BIG), keep), GH, BLACK, .5, FIX)
        c.add(both(out(.0130), panel(g, 2, -BIG, BIG), keep), GH, GLASS, .08, (2, 0))
    if s.get("three"):
        wheels(c, 0, (s["front"],), r, hub=s.get("hub"), single=True)
        wheels(c, w - .085, (-s["back"],), r, hub=s.get("hub"))
    else:
        wheels(c, w - .085, (s["front"], -s["back"]), r, hub=s.get("hub"))
    zf, zr = max(q[1] for q in s["lower"]), min(q[1] for q in s["lower"])
    bump = s.get("bumper", CHROME)
    by = s.get("by", .40)
    front = lambda x, y: surf(body, x, y, 1)
    back = lambda x, y: surf(body, x, y, -1)
    for f in (front, back):
        xs = np.linspace(-w + .10, w - .10, 9)
        c.add(chain([f(x, by) for x in xs], [.045] * 9, k=.02), .022, bump, .28 if bump is CHROME else .6, FIX, True)
    lx, ly, lr = s["lamp"]
    p = front(lx, ly)
    c.add(mirror(disc(p, lr * 1.22, .030, 2, .012)), .013, CHROME, .25, FIX, True)
    c.add(mirror(ell(p + V(0, 0, .022), (lr, lr, .030))), .012, hexc("fff3d6"), .12, (3, 0))
    ix = s.get("indicator")
    if ix:
        c.add(mirror(ell(front(*ix) + V(0, 0, .004), (.040, .026, .018))), .009, hexc("f0932a"), .2, FIX)
    tx, ty, tw, th = s["tail"]
    q = back(tx, ty)
    c.add(mirror(rbox(q, (tw, th, .030), .014)), .011, hexc("c21f18"), .2, (4, 0))
    g = s.get("grille")
    if g:
        gy, gw, gh = g
        zq = front(0, gy)[2]
        c.add(rbox((0, gy, zq - .012), (gw, gh, .030), .014), .014, BLACK, .6, FIX)
        c.add(join(*[cap((-gw + .02, gy + i * gh * .5, zq + .016), (gw - .02, gy + i * gh * .5, zq + .016), .007) for i in (-1, 0, 1)]), .010, CHROME, .25, FIX)
    for f, sg in ((front, 1), (back, -1)):
        at = f(0, s.get("plate", .46)) + V(0, 0, sg * .030)
        c.add(rbox(at, (.20, .050, .014), .006), .012, hexc("f4f1e6"), .5, FIX)
    mz, my = s["mirror"]
    c.add(mirror(join(cap((cw - .02, my, mz), (cw + .10, my + .02, mz), .014), rbox((cw + .135, my + .045, mz), (.050, .062, .034), .024), k=.02)), .014, lambda p, n: np.where((p[:, 0:1] ** 2 > (cw + .08) ** 2), W1, BLACK), .35, (0, 0), True)
    for z in s.get("handles", []):
        y = s["belt"] - .09
        c.add(mirror(cap((surf_x(body, y, z) + .008, y, z - .055), (surf_x(body, y, z - .11) + .008, y, z + .055 - .0), .011)), .010, CHROME, .25, FIX)
    return c, dict(length=round(zf - zr + .08, 2), width=2 * w, height=max(q[0] for q in s["cabin"]), front=s["front"], back=s["back"], radius=r), body


def grow2(poly, e):
    v = np.asarray(poly, float); m = v.mean(0)
    d = v - m
    return m + d + np.sign(d) * e


def plan(lower, w, nose):
    """Top view with rounded front and rear corners, as (x, z)."""
    z1, z0 = max(q[1] for q in lower), min(q[1] for q in lower)
    return [(-w, z0 + nose), (-w + nose, z0), (w - nose, z0), (w, z0 + nose), (w, z1 - nose), (w - nose * 1.1, z1), (-w + nose * 1.1, z1), (-w, z1 - nose)]


def surf(shape, x, y, sg):
    z = np.linspace(3.5, -.2, 741) * sg
    d = shape(np.column_stack([np.full(741, x), np.full(741, y), z]))
    i = np.flatnonzero(d < 0)
    return V(x, y, z[i[0]] if len(i) else 0)


def surf_x(shape, y, z):
    x = np.linspace(1.2, 0, 241)
    d = shape(np.column_stack([x, np.full(241, y), np.full(241, z)]))
    i = np.flatnonzero(d < 0)
    return float(x[i[0]]) if len(i) else .8


def hatch():
    c, rig, _ = motor(dict(w=.82, h=.034, r=.295, front=1.10, back=1.12, belt=.88, lean=.26,
        lower=[(.24, -1.66), (.24, 1.70), (.52, 1.78), (.76, 1.68), (.90, .84), (.92, -1.52), (.70, -1.74), (.42, -1.74)],
        cabin=[(.78, .98), (.92, .84), (1.40, .18), (1.45, -.10), (1.42, -1.05), (.92, -1.62), (.78, -1.62)],
        side=[[(.96, .66), (1.30, .18), (1.32, -.22), (.96, -.22)], [(.96, -.32), (1.32, -.32), (1.29, -.98), (.96, -1.24)]],
        screen=[(-.62, .96), (.62, .96), (.52, 1.32), (-.52, 1.32)], rear=[(-.58, .99), (.58, .99), (.48, 1.30), (-.48, 1.30)],
        doors=[(.74, .38, .90), (-.27, .38, .90), (-1.02, .62, .90)], lamp=(.55, .64, .095), indicator=(.70, .50), tail=(.62, .72, .085, .10), grille=(.60, .30, .055), mirror=(.62, .93), handles=[-.08, -.86]))
    return c, rig


def mini():
    """The little round city car every southern lane is built for."""
    c, rig, body = motor(dict(w=.68, h=.030, r=.255, front=.92, back=.90, belt=.80, lean=.30, nose=.30, kl=.22, rl=.16, kc=.16, rc=.12, join=.09,
        lower=[(.20, -1.36), (.20, 1.38), (.46, 1.48), (.72, 1.34), (.86, .78), (.88, -.98), (.68, -1.44), (.40, -1.48)],
        cabin=[(.70, .92), (.86, .76), (1.30, .22), (1.37, -.10), (1.32, -.62), (.88, -1.14), (.70, -1.14)],
        side=[[(.92, .52), (1.21, .16), (1.24, -.22), (.92, -.22)], [(.92, -.31), (1.24, -.31), (1.20, -.60), (.92, -.80)]],
        screen=[(-.46, .92), (.46, .92), (.37, 1.22), (-.37, 1.22)], rear=[(-.40, .96), (.40, .96), (.33, 1.20), (-.33, 1.20)],
        doors=[(.62, .34, .86), (-.265, .34, .86)], lamp=(.47, .64, .092), indicator=(.50, .47), tail=(.47, .62, .035, .070), mirror=(.52, .88), handles=[-.10], by=.33, plate=.37))
    c.add(chain([surf(body, x, .60 - .03 * abs(x) * 6, 1) for x in np.linspace(-.17, .17, 7)], [.010] * 7), .009, CHROME, .25, FIX)
    c.add(disc(surf(body, 0, .625, 1), .040, .016, 2, .006), .009, hexc("c8402f"), .3, FIX)
    c.add(rbox((0, 1.352, -.18), (.36, .022, .26), .018), .018, BLACK * 2, .9, FIX)
    return c, rig


def estate():
    c, rig, _ = motor(dict(w=.86, h=.036, r=.315, front=1.28, back=1.26, belt=.92, lean=.20, nose=.12, kl=.06, rl=.05, rc=.05, kc=.07,
        lower=[(.27, -2.02), (.27, 2.02), (.56, 2.08), (.84, 2.02), (.93, .96), (.95, -1.98), (.74, -2.08), (.46, -2.08)],
        cabin=[(.80, 1.10), (.95, .92), (1.42, .30), (1.47, .02), (1.47, -1.60), (.95, -1.96), (.80, -1.96)],
        side=[[(.99, .72), (1.33, .26), (1.36, -.12), (.99, -.12)], [(.99, -.21), (1.36, -.21), (1.36, -.92), (.99, -.92)], [(.99, -1.01), (1.36, -1.01), (1.34, -1.52), (.99, -1.70)]],
        screen=[(-.66, .99), (.66, .99), (.58, 1.35), (-.58, 1.35)], rear=[(-.64, 1.02), (.64, 1.02), (.58, 1.36), (-.58, 1.36)],
        doors=[(.82, .42, .94), (-.165, .42, .94), (-.965, .42, .94)], lamp=(.62, .72, .085), indicator=(.78, .56), tail=(.74, .80, .050, .14), grille=(.70, .40, .075), mirror=(.72, .97), handles=[0.0, -.80], by=.44, plate=.53))
    for x in (-.52, .52):
        c.add(chain([V(x, 1.49, .10), V(x, 1.535, .02), V(x, 1.535, -1.45), V(x, 1.49, -1.55)], [.014] * 4), .014, STEEL, .3, FIX)
    for z, col in ((-.35, "d6503f"), (-.95, "8a5a36")):
        c.add(rbox((.0, 1.645 if z > -.5 else 1.62, z), (.40, .095, .24), .04), .022, hexc(col), .7, FIX, True)
        c.add(join(cap((-.41, 1.65, z - .1), (.41, 1.65, z - .1), .012), cap((-.41, 1.65, z + .1), (.41, 1.65, z + .1), .012)), .012, BLACK * 2, .8, FIX)
    return c, rig


def taxi():
    green, cream = hexc("e0a72c"), hexc("f4ecd8")

    def two(p, n):
        return np.where((p[:, 1:2] > .70) & (p[:, 1:2] < .80), hexc("2f6f5a"), np.where(p[:, 1:2] > 1.02, cream, green))
    c, rig, _ = motor(dict(w=.80, h=.034, r=.295, front=1.18, back=1.16, belt=.90, lean=.16, nose=.12, kl=.06, rl=.06, rc=.06, kc=.08, trim=two,
        lower=[(.25, -1.92), (.25, 1.90), (.52, 1.96), (.80, 1.90), (.90, .92), (.91, -1.88), (.70, -1.96), (.44, -1.96)],
        cabin=[(.80, 1.02), (.91, .88), (1.40, .42), (1.46, .20), (1.46, -.82), (1.40, -1.02), (.91, -1.36), (.80, -1.36)],
        side=[[(.96, .72), (1.32, .38), (1.35, -.10), (.96, -.10)], [(.96, -.19), (1.35, -.19), (1.33, -.90), (.96, -1.10)]],
        screen=[(-.63, .97), (.63, .97), (.57, 1.34), (-.57, 1.34)], rear=[(-.60, .98), (.60, .98), (.55, 1.33), (-.55, 1.33)],
        doors=[(.80, .40, .92), (-.145, .40, .92), (-1.05, .62, .92)], lamp=(.56, .68, .088), indicator=(.72, .54), tail=(.62, .74, .10, .060), grille=(.68, .32, .055), mirror=(.70, .95), handles=[0.0, -.88], by=.41))
    c.add(rbox((0, 1.545, -.10), (.19, .075, .085), .045), .014, hexc("ffd98a"), .4, (6, 0), True)
    c.add(rbox((0, 1.475, -.10), (.23, .018, .11), .012), .013, BLACK, .5, FIX)
    return c, rig


def boxy(kind):
    """Cab-forward lorries and buses share a tall slab-sided body."""
    if kind == "van":
        s = dict(w=.86, h=.036, r=.31, front=1.24, back=1.16, belt=1.02, lean=.07, nose=.20, kl=.14, rl=.10, rc=.12, kc=.14, join=.06,
                 lower=[(.28, -1.96), (.28, 1.92), (.60, 2.02), (.98, 1.92), (1.06, 1.60), (1.06, -1.98), (.60, -2.02)],
                 cabin=[(.90, 1.76), (1.06, 1.66), (1.62, 1.20), (1.86, .90), (1.92, .50), (1.92, -1.80), (1.80, -1.96), (.90, -1.98)],
                 side=[[(1.10, 1.42), (1.52, 1.10), (1.56, .52), (1.10, .52)]], screen=[(-.68, 1.10), (.68, 1.10), (.62, 1.60), (-.62, 1.60)], rear=[(-.62, 1.16), (.62, 1.16), (.60, 1.54), (-.60, 1.54)],
                 doors=[(1.50, .46, 1.04), (.45, .46, 1.84), (-.80, .46, 1.84)], lamp=(.62, .74, .098), indicator=(.62, .55), tail=(.74, .86, .045, .13), grille=(.72, .30, .07), mirror=(1.36, 1.12), handles=[.62], by=.42)
        c, rig, body = motor(s)
        for sx in (-1, 1):  # painted sign on each flank
            c.add(disc((sx * (surf_x(body, 1.45, -.75) + .001), 1.45, -.75), .26, .010, 0, .004), .016, hexc("f6ecd4"), .5, FIX)
            c.add(join(*[cap((sx * (surf_x(body, 1.4, -.75) + .012), 1.40 + i * .09, -.90 + i * .02), (sx * (surf_x(body, 1.4, -.75) + .012), 1.40 + i * .09, -.60 - i * .02), .016) for i in range(2)]), .012, hexc("c8553a"), .5, FIX)
        return c, rig
    if kind == "bus":
        cream, col = hexc("f6eedb"), hexc("c8463a")

        def dye(p, n):
            y = p[:, 1:2]
            return np.where((y < .98) | (y > 2.18), W1, np.where((y > .98) & (y < 1.04), hexc("e8b04a"), cream))
        rows = [1.62, .84, .06, -.72, -1.50]
        s = dict(w=.92, h=.044, r=.36, front=1.42, back=1.36, belt=1.16, lean=.05, nose=.26, kl=.20, rl=.12, rc=.16, kc=.20, join=.05, trim=dye,
                 lower=[(.32, -2.26), (.32, 2.24), (.70, 2.34), (1.20, 2.28), (1.24, -2.28), (.70, -2.34)],
                 cabin=[(1.0, 2.24), (1.24, 2.22), (1.90, 2.06), (2.22, 1.84), (2.30, 1.40), (2.30, -1.90), (2.18, -2.20), (1.24, -2.28), (1.0, -2.28)],
                 side=[[(1.24, z + .30), (1.86, z + (.22 if i == 0 else .30)), (1.86, z - .36), (1.24, z - .36)] for i, z in enumerate(rows)],
                 screen=[(-.76, 1.22), (.76, 1.22), (.70, 1.90), (-.70, 1.90)], rear=[(-.66, 1.30), (.66, 1.30), (.62, 1.86), (-.62, 1.86)],
                 doors=[(1.98, .46, 1.90), (1.22, .46, 1.90)], lamp=(.66, .82, .105), indicator=(.66, .60), tail=(.76, .92, .045, .15), grille=(.80, .34, .07), mirror=(2.0, 1.50), by=.46, plate=.56)
        c, rig, body = motor(s)
        c.add(rbox((0, 2.10, surf(body, 0, 2.06, 1)[2] - .02), (.46, .085, .05), .02), .018, hexc("ffcf7a"), .4, (6, 0))
        for x in (-.55, .55):
            c.add(chain([V(x, 2.31, 1.0), V(x, 2.38, .9), V(x, 2.38, -1.5), V(x, 2.31, -1.6)], [.018] * 4), .018, STEEL, .3, FIX)
        for z, q in ((.4, "8a5a36"), (-.3, "4a6da7"), (-1.0, "d0a45c")):
            c.add(rbox((.05, 2.45, z), (.34, .10, .25), .04), .026, hexc(q), .7, FIX, True)
        return c, rig
    # small open lorries
    kei = kind == "kei"
    s = dict(w=.74 if kei else .84, h=.034, r=.27 if kei else .31, front=1.06 if kei else 1.22, back=.98 if kei else 1.16, belt=.94, lean=.10, nose=.12, kl=.09, rl=.07, rc=.08, kc=.10,
             lower=[(.28, -.02), (.28, 1.62), (.60, 1.70), (.90, 1.64), (.96, 1.50), (.96, -.02)] if kei else [(.30, -2.02), (.30, 1.96), (.62, 2.02), (.88, 1.92), (.98, 1.08), (.98, -2.0), (.62, -2.04)],
             cabin=[(.80, 1.60), (.96, 1.52), (1.56, 1.16), (1.66, .92), (1.66, .24), (1.56, .10), (.80, .06)] if kei else [(.80, 1.22), (.98, 1.04), (1.50, .50), (1.60, .24), (1.60, -.32), (1.50, -.50), (.80, -.54)],
             side=[[(1.0, 1.30), (1.48, 1.00), (1.52, .30), (1.0, .30)]] if kei else [[(1.04, .82), (1.44, .42), (1.49, -.36), (1.04, -.36)]],
             screen=[(-.58, 1.02), (.58, 1.02), (.54, 1.50), (-.54, 1.50)] if kei else [(-.66, 1.05), (.66, 1.05), (.58, 1.46), (-.58, 1.46)],
             rear=[(-.50, 1.14), (.50, 1.14), (.48, 1.48), (-.48, 1.48)], doors=[(1.36, .40, .95), (.18, .40, .95)] if kei else [(.92, .46, .98), (-.42, .46, .98)],
             lamp=(.53 if kei else .62, .68 if kei else .76, .085), indicator=(.66 if kei else .76, .52 if kei else .60), tail=(.62 if kei else .72, .58 if kei else .72, .08 if kei else .045, .045 if kei else .12), grille=(.56 if kei else .72, .24 if kei else .36, .04 if kei else .075), mirror=(1.26 if kei else .84, 1.04), handles=[.40 if kei else -.22], by=.38 if kei else .44)
    if not kei:
        s["cuts"] = [rbox((0, 1.02, -1.28), (.74, .42, .68), .03)]
    c, rig, body = motor(s)
    if kei:
        frame = rbox((0, .44, -.80), (.42, .08, .95), .02)
        c.add(frame, .03, BLACK * 2, .8, FIX, True)
        bed = cut(rbox((0, .80, -.86), (.76, .20, .90), .02), rbox((0, .92, -.86), (.715, .22, .855), .02))
        c.add(bed.bumps(lambda p: np.clip(np.sin(p[:, 2] * 24) * 3, -1, 1), .003), .024, lambda p, n: np.broadcast_to(W1, (len(p), 3)), .35, (0, 0), True)
        q = V(.58, .58, -1.70)
        c.add(mirror(rbox((.58, .52, -1.70), (.10, .045, .030), .014)), .011, hexc("c21f18"), .2, (4, 0))
        rig["length"] = 3.4
        load = [("d0a45c", (-.36, 1.04, -.48), .23), ("b5733a", (.25, 1.02, -.45), .20), ("6f9a4a", (-.30, 1.02, -1.10), .20), ("d6503f", (.30, 1.06, -1.12), .25)]
    else:
        load = [("c79a5a", (-.34, .86, -.98), .24), ("d9b56c", (.32, .90, -1.02), .27), ("8f6a42", (-.02, .84, -1.56), .22)]
    rng = np.random.default_rng(7)
    for col, at, r in load:
        k = hexc(col)
        c.add(rbox(at, (r * 1.15, r * .8, r), .02).moved(T(*at) @ R("y", rng.uniform(-9, 9)) @ T(*(-V(*at)))).bumps(lambda p: np.clip(np.sin(p[:, 1] * 62) * 4, -1, 1), .005), .022, lambda p, n, k=k: k * (.8 + .3 * (np.sin(p[:, 1] * 62) > -.6))[:, None], .85, FIX, True)
    return c, rig


def sitter(c, at, s, lean=8, reach=(.20, .28, .30), scale=.9, region=(5, 0), yaw=0, coarse=1.0):
    """A seated driver or passenger, merged into the vehicle."""
    import people as P
    d = Clay(1.0)
    skin, top, leg = hexc(P.SKIN[s["skin"]]), hexc(s["top_col"]), hexc(s["bottom_col"])
    P.face(d, s, 1.13); P.hair(d, s, 1.13); P.hats(d, s, 1.13)
    trunk = join(ell((0, 1.235, -.004), (.170, .160, .110)), ell((0, 1.02, .0), (.140, .165, .105)), cap((-.135, 1.35, -.01), (.135, 1.35, -.01), .048), k=.08)
    d.add(cut(trunk, cap((0, 1.40, .055), (0, 1.62, .02), .058, .085)), .018, top, .85, (0, 0), True)
    hx, hy, hz = reach
    d.add(mirror(chain([V(.165, 1.345, -.01), V(.215, 1.14, .08), V(hx, .90 + hy, hz)], [.052, .043, .034], k=.02)), .016, top if not s.get("short_sleeves") else skin, .8, (0, 0), True)
    d.add(mirror(ell((hx, .90 + hy, hz + .035), (.036, .036, .042))), .012, skin, .55, (0, 0), True)
    d.add(mirror(chain([V(.085, .92, .0), V(.120, .93, .40), V(.110, .52, .42)], [.090, .070, .050], k=.03)), .020, leg, .88, (0, 0), True)
    d.add(mirror(ell((.110, .47, .47), (.045, .042, .105))), .014, hexc(s.get("shoe_col", "2c2c30")), .6, (0, 0), True)
    M = T(*at) @ R("y", yaw) @ S(scale) @ T(0, -.92, 0)
    inv = np.linalg.inv(M)
    for shape, h, col, rough, _, solid in d.pieces:
        fn = (lambda p, n, f=col: f(p @ inv[:3, :3].T + inv[:3, 3], n)) if callable(col) else col
        c.pieces.append((shape.moved(M), h * scale * coarse, fn, rough, region, solid))


DRIVER = dict(skin="tan", hair="short", hair_col="17120f", smile=1.0, top_col="f0e6d2", bottom_col="4a5a70", shoe_col="2c2c30", nose=1.1, short_sleeves=True)


def scooter_front(c, z, r, y=.98, paint=True):
    c.add(cap((0, r, z), (0, y, z - .30), .030), .020, STEEL, .3, FIX, True)
    c.add(chain([V(-.30, y + .05, z - .40), V(-.10, y + .02, z - .31), V(.10, y + .02, z - .31), V(.30, y + .05, z - .40)], [.016] * 4), .013, BLACK * 2, .6, FIX)
    c.add(both(disc((0, r, z), r + .075, .075, 0, .03), half((0, -1, .2), -r * .9)), .022, W1, .32, (0, 0), True)
    c.add(ell((0, y - .06, z - .20), (.085, .085, .070)), .016, W1, .32, (0, 0), True)
    c.add(ell((0, y - .06, z - .150), (.066, .066, .040)), .012, hexc("fff3d6"), .12, (3, 0))


def tricycle():
    """Motorbike with a roofed, brightly painted sidecar."""
    c = Clay()
    r = .27
    cols = [hexc(q) for q in ("f2c23a", "d8432f", "f6efe0", "2f7fb0")]
    wheels(c, 0, (.78, -.62), r, .055, STEEL, single=True)
    scooter_front(c, .78, r)
    c.add(join(rbox((0, .46, .05), (.13, .16, .26), .06), ell((0, .74, .12), (.135, .105, .23)), rbox((0, .74, -.42), (.13, .055, .34), .045), ell((0, .60, -.55), (.12, .12, .22)), k=.06), .022, lambda p, n: np.where((p[:, 1:2] > .70) & (p[:, 2:3] < -.10), BLACK * 2.4, W1), .4, (0, 0), True)
    c.add(cap((.10, .34, -.1), (.12, .36, -.85), .035, .045), .018, CHROME, .25, FIX, True)
    sitter(c, (0, .80, -.26), dict(DRIVER, hat="cap", hat_col="d8432f"), reach=(.27, .22, .50), scale=.86)
    # sidecar on the rider's right
    sx = -.82

    def art(p, n):
        y, z = p[:, 1:2], p[:, 2:3]
        wave = .74 + .05 * np.sin(z * 9)
        o = np.where(y > wave, cols[2], np.where(y > wave - .07, cols[1], np.where(y > wave - .13, cols[2], W1)))
        return np.where((np.sin(z * 26) * np.sin(y * 40) > .72) & (y < wave - .16), cols[0], o)
    tub = both(profile([(.26, -.56), (.26, .50), (.50, .74), (.92, .66), (.96, -.60), (.40, -.66)], 0, sx - .42, sx + .42, .07), rbox((sx, .6, 0), (.42, .6, .9), .10), k=.05)
    c.add(cut(tub, rbox((sx, 1.10, -.06), (.36, .56, .46), .06), k=.02), .024, art, .32, (0, 0), True)
    c.add(join(rbox((sx, .56, -.34), (.34, .06, .20), .04), rbox((sx, .80, -.50), (.34, .22, .05), .04), k=.03), .022, hexc("7a2f2a"), .5, FIX, True)
    for x in (sx - .39, sx + .39):
        for z0, z1 in ((.62, .44), (-.58, -.58)):
            c.add(cap((x, .92, z0), (x, 1.62, z1), .018), .016, CHROME, .25, FIX)
    canopy = both(ell((sx + .24, 1.20, -.08), (1.35, .56, 1.75)), rbox((sx + .24, 1.70, -.08), (.70, .11, .80), .06), k=.04)

    def awn(p, n):
        return np.where((np.floor((p[:, 0:1] + 5) / .14).astype(int) % 2) == 0, cols[0], cols[1])
    c.add(cut(canopy, ell((sx + .24, 1.165, -.08), (1.35, .56, 1.75))), .020, awn, .6, FIX, True)
    c.add(join(*[ell((sx + .24 - .66 + i * .132, 1.565, .72), (.052, .055, .016)) for i in range(11)]), .013, lambda p, n: np.where((np.floor((p[:, 0:1] + 5) / .132).astype(int) % 2) == 0, cols[3], cols[2]), .7, FIX)
    c.add(disc((sx - .30, r, -.05), r, .055, 0, .03), .022, RUBBER * 1.4, .9, (5, 0), True)
    c.add(both(disc((sx - .30, r, -.05), r + .07, .085, 0, .03), half((0, -1, 0), -r)), .022, W1, .35, (0, 0), True)
    c.add(ell((sx, .74, .73), (.075, .075, .040)), .012, hexc("fff3d6"), .12, (3, 0))
    for x in (sx - .28, sx + .28):
        c.add(rbox((x, .62, -.665), (.07, .045, .022), .012), .010, hexc("c21f18"), .2, (4, 0))
    # keep the pair centred on its lane
    for i, (shape, h, col, rough, rig, solid) in enumerate(c.pieces):
        M = T(.42, 0, 0)
        fn = (lambda p, n, f=col: f(p - (.42, 0, 0), n)) if callable(col) else col
        c.pieces[i] = (shape.moved(M), h, fn, rough, rig, solid)
    return c, dict(length=2.2, width=1.7, height=1.8, front=.78, back=.62, radius=r)


def ape():
    """Three-wheeled lane truck with a crate of lemons in the back."""
    c, rig, body = motor(dict(three=True, w=.62, h=.030, r=.225, front=.98, back=.78, belt=.90, lean=.14, nose=.24, kl=.18, rl=.12, rc=.12, kc=.14, join=.06,
        lower=[(.24, .10), (.24, 1.06), (.52, 1.30), (.84, 1.24), (.94, 1.02), (.94, .10)], cabin=[(.80, 1.16), (.94, 1.06), (1.42, .82), (1.52, .62), (1.52, .22), (.80, .10)],
        side=[[(.97, .92), (1.36, .72), (1.39, .28), (.97, .28)]], screen=[(-.42, .98), (.42, .98), (.38, 1.38), (-.38, 1.38)], rear=[(-.32, 1.08), (.32, 1.08), (.30, 1.34), (-.30, 1.34)],
        doors=[(.96, .36, .95), (.20, .36, .95)], lamp=(.40, .66, .070), tail=(.46, .54, .001, .001), mirror=(.90, 1.02), handles=[.38], by=.34, plate=.44))
    bed = cut(rbox((0, .66, -.66), (.64, .19, .74), .02), rbox((0, .78, -.66), (.60, .22, .70), .02))
    c.add(bed.bumps(lambda p: np.clip(np.sin(p[:, 2] * 30) * 3, -1, 1), .003), .022, lambda p, n: np.broadcast_to(W1, (len(p), 3)), .35, (0, 0), True)
    c.add(rbox((0, .42, -.40), (.30, .07, .80), .02), .03, BLACK * 2, .8, FIX, True)
    c.add(mirror(rbox((.50, .46, -1.41), (.075, .04, .022), .012)), .010, hexc("c21f18"), .2, (4, 0))
    rng = np.random.default_rng(3)
    for x, z, col in ((-.29, -.36, "f2c832"), (.29, -.36, "e8742c"), (-.29, -.96, "7fa83e"), (.29, -.96, "d23b2c")):
        c.add(cut(rbox((x, .76, z), (.25, .15, .26), .012), rbox((x, .86, z), (.225, .16, .235), .01)).bumps(lambda p: np.clip(np.sin(p[:, 1] * 60) * 4, -1, 1), .005), .020, hexc("c79a5e"), .85, FIX, True)
        k = hexc(col)
        balls = [ell((x + rng.uniform(-.18, .18), .87 + rng.uniform(0, .05), z + rng.uniform(-.19, .19)), .055) for _ in range(16)]
        c.add(join(*balls), .017, k, .5, FIX, True)
    rig.update(length=2.85, width=1.28)
    return c, rig


def jeepney():
    """Chrome, stripes, streamers and a very long bench."""
    y_, red, blue, gold, cream = [hexc(q) for q in ("f4c430", "d8372c", "2466a8", "f0a830", "f8f0de")]

    def art(p, n):
        y, z = p[:, 1:2], p[:, 2:3]
        o = np.broadcast_to(W1, (len(p), 3)).copy()
        o = np.where(y > 1.86, cream, o)
        o = np.where((y > 1.72) & (y < 1.86), np.where(np.sin(z * 22 + p[:, 0:1] * 22) > 0, red, gold), o)
        inside = (np.abs(p[:, 0:1]) < .752) & (y > .62) & (y < 1.945) & (z < .33) & (z > -2.15)
        return np.where(inside, W1 * .62, o)
    # The passenger cabin is hollow: no glass at the sides, no door at the back.
    rows = [.22, -.37, -.96, -1.55]
    hollow = [rbox((0, 1.285, -.92), (.745, .645, 1.22), .05), rbox((0, 1.215, -2.35), (.54, .575, .42), .06), *[rbox((0, 1.45, z - .26), (1.3, .235, .26), .05) for z in rows]]
    c, rig, body = motor(dict(w=.88, h=.038, r=.34, front=1.52, back=1.32, belt=1.10, lean=.04, nose=.10, kl=.08, rl=.06, rc=.07, kc=.09, join=.03, trim=art,
        lower=[(.36, -2.26), (.36, 1.94), (.66, 2.00), (1.02, 1.96), (1.10, 1.02), (1.12, -2.24), (.60, -2.30)],
        cabin=[(.96, 1.10), (1.12, 1.04), (1.72, .92), (1.98, .98), (2.04, .60), (2.04, -2.10), (1.94, -2.24), (.96, -2.24)],
        side=[[(1.18, .88), (1.66, .80), (1.66, .46 + .02), (1.18, .48)]], cuts=hollow,
        screen=[(-.70, 1.18), (.70, 1.18), (.69, 1.66), (-.69, 1.66)], rear=None,
        lamp=(.60, .84, .105), indicator=(.78, .66), tail=(.72, .74, .055, .10), grille=(.82, .34, .13), mirror=(.98, 1.34), by=.48, plate=.50, hub=CHROME))
    zs = np.linspace(-2.24, 1.86, 34)
    for lo, hi, col in ((-.115, -.050, red), (-.040, -.005, gold), (.005, .035, cream), (.045, .080, blue)):
        a = .84 + .085 * np.sin(zs * 2.6)
        band = profile([(y, z) for y, z in zip(a + lo, zs)] + [(y, z) for y, z in zip((a + hi)[::-1], zs[::-1])], 0, -1.0, 1.0)
        side = Shape(lambda p: .70 - np.abs(p[:, 0]), [-BIG] * 3, [BIG] * 3)
        arch = [Shape(lambda p, q=q: (.34 + .075) - np.hypot(p[:, 1] - .36, p[:, 2] - q), [-BIG] * 3, [BIG] * 3) for q in (1.52, -1.32)]
        c.add(both(body.grow(.004), band, side, *arch), .024, col, .35, FIX)
    # long chrome bonnet furniture
    c.add(join(cap((-.42, 1.06, 1.94), (.42, 1.06, 1.94), .026), mirror(cap((.30, 1.07, 1.88), (.30, 1.13, 1.20), .018)), k=.01), .016, CHROME, .22, FIX)
    c.add(mirror(both(disc((.84, .36, 1.52), .47, .15, 0, .04), half((0, -1, 0), -.42))), .026, CHROME, .25, FIX, True)
    for sx in (-1, 1):  # little chrome horses riding the bonnet
        x, y, z = sx * .30, 1.10, 1.60
        horse = join(ell((x, y + .125, z), (.028, .034, .070)), chain([V(x, y + .14, z + .05), V(x, y + .21, z + .085), V(x, y + .205, z + .125)], [.022, .018, .010]), *[cap((x, y + .10, z + d), (x, y + .0, z + d * 1.3), .010) for d in (-.05, .05)], chain([V(x, y + .14, z - .065), V(x, y + .10, z - .11)], [.012, .005]), k=.012)
        c.add(horse, .0085, CHROME, .2, FIX)
    c.add(both(rbox((0, 2.09, .98), (.80, .13, .05), .03)), .022, lambda p, n: np.where((np.abs(p[:, 0:1]) < .70) & (np.abs(p[:, 1:2] - 2.09) < .085), hexc("ffdf8a"), red), .4, (6, 0), True)
    c.add(join(*[cap((-.62 + i * .155, 2.06, 1.032), (-.62 + i * .155 + .07 * ((i * 7) % 3 - 1), 2.13, 1.032), .013) for i in range(9)]), .010, blue, .5, FIX)
    for x in (-.60, 0, .60):
        c.add(chain([V(x, 2.05, .70), V(x, 2.15, .62), V(x, 2.15, -1.90), V(x, 2.05, -2.0)], [.018] * 4), .018, CHROME, .25, FIX)
    for z in (.2, -.6, -1.4):
        c.add(cap((-.62, 2.15, z), (.62, 2.15, z), .016), .016, CHROME, .25, FIX)
    for at, half_, col in (((-.25, 2.29, -.2), (.32, .13, .26), "c79a5e"), ((.32, 2.27, -.95), (.26, .11, .30), "2f7f7a"), ((-.22, 2.31, -1.25), (.24, .15, .24), "e8dcc0")):
        c.add(rbox(at, half_, .05).bumps(lambda p: noise_(p), .008), .026, hexc(col), .85, FIX, True)
    k = [red, y_, blue, cream]
    for i in range(14):  # streamers at the mirrors
        sx = -1 if i % 2 else 1
        c.add(cap((sx * .96, 1.30, 1.00 - .016 * i), (sx * (.98 + .02 * (i % 3)), .98 - .03 * (i % 4), .94 - .03 * i), .010, .006), .009, k[i % 4], .7, FIX)
    # climb in at the back: a low step, grab bars either side of the opening, rails along the ceiling
    c.add(join(rbox((0, .33, -2.50), (.50, .022, .13), .015), mirror(cap((.44, .33, -2.50), (.44, .52, -2.30), .018)), k=.01), .016, CHROME, .3, FIX, True)
    c.add(join(*[cap((-.42 + i * .12, .358, -2.60), (-.42 + i * .12, .358, -2.41), .006) for i in range(8)]), .008, BLACK * 2, .8, FIX)
    c.add(mirror(chain([V(.60, .86, -2.27), V(.60, .90, -2.34), V(.60, 1.66, -2.32), V(.60, 1.70, -2.25)], [.017] * 4)), .014, CHROME, .25, FIX)
    c.add(mirror(chain([V(.27, 1.93, .16), V(.27, 1.84, .10), V(.27, 1.84, -2.02), V(.27, 1.93, -2.08)], [.014] * 4)), .013, CHROME, .25, FIX)
    c.add(rbox((0, 1.90, -2.262), (.60, .060, .022), .014), .016, lambda p, n: np.where(np.abs(p[:, 0:1]) < .54, hexc("ffdf8a"), red), .4, (6, 0))
    c.add(join(*[cap((-.42 + i * .12, 1.875, -2.287), (-.42 + i * .12 + .05 * ((i * 5) % 3 - 1), 1.925, -2.287), .010) for i in range(8)]), .009, blue, .5, FIX)
    vinyl = hexc("a8322c")
    for sx in (-1, 1):
        c.add(rbox((sx * .535, .985, -.93), (.205, .055, 1.12), .035).bumps(lambda p: np.cos(p[:, 2] * 24), .004), .026, vinyl, .45, FIX, True)
        c.add(rbox((sx * .720, 1.105, -.93), (.035, .085, 1.12), .025), .026, vinyl, .45, FIX)
        c.add(rbox((sx * .60, .78, -.93), (.13, .16, 1.10), .02), .040, hexc("8a8f90"), .5, FIX, True)
        c.add(cap((sx * .835, 1.715, .20), (sx * .835, 1.715, -2.06), .030).bumps(lambda p: np.sin(p[:, 2] * 40), .003), .020, cream, .8, FIX)  # rolled rain curtain
    tee = dict(skin="tan", hair="short", hair_col="17120f", smile=1.0, shoe_col="8a5a36", nose=1.1, short_sleeves=True)
    for x, z, who in ((-1, -.10, dict(tee, top_col="2f8a84", bottom_col="4a5a70")), (1, -.62, dict(tee, fem=True, hair="pony", top_col="e8b04a", bottom_col="6a4a6a")), (-1, -1.28, dict(tee, skin="brown", hat="cap", hat_col="f4ead2", top_col="d8553a", bottom_col="3f4a44")), (1, -1.72, dict(tee, hair="long", fem=True, top_col="f4ead2", bottom_col="35649a"))):
        sitter(c, (x * .56, 1.06, z), who, reach=(.13, .13, .34), scale=.80, yaw=-90 * x, coarse=1.8)
    rig.update(length=4.9)
    return c, rig


def noise_(p):
    return np.sin(p[:, 0] * 23) * np.sin(p[:, 1] * 21 + 1) * np.sin(p[:, 2] * 19 + 2)


def scooter(rider=True):
    """A parked or ridden scooter for the southern lanes."""
    c = Clay()
    r = .20
    wheels(c, 0, (.60, -.52), r, .05, STEEL, single=True)
    scooter_front(c, .60, r, .95)
    body = join(rbox((0, .60, .30), (.20, .28, .035), .03).moved(T(0, .6, .3) @ R("x", -14) @ T(0, -.6, -.3)), rbox((0, .27, .02), (.15, .035, .30), .03), k=.08)
    rear = join(ell((0, .50, -.46), (.15, .21, .36)), mirror(ell((.13, .44, -.52), (.09, .15, .24))), k=.05)
    c.add(join(body, rear, k=.05), .022, W1, .30, (0, 0), True)
    c.add(rbox((0, .735, -.40), (.135, .050, .33), .045), .018, hexc("5a3a26"), .55, FIX, True)
    c.add(ell((0, .56, -.815), (.045, .035, .020)), .010, hexc("c21f18"), .2, (4, 0))
    if not rider:
        return c, None
    sitter(c, (0, .79, -.30), dict(DRIVER, skin="olive", top_col="d8e2e8", bottom_col="b89a6a", hat="helmet"), reach=(.25, .22, .46), scale=.86)
    # a round open-face helmet
    M = T(0, .79, -.30) @ S(.86) @ T(0, -.92, 0)
    dome = cut(ell((0, 1.655, -.008), (.150, .150, .165)), half((0, 1, -.35), 1.590), ell((0, 1.60, .16), (.115, .10, .10)), k=.02)
    c.add(dome.moved(M), .016, hexc("f2efe6"), .25, FIX, True)
    return c, dict(length=1.7, width=.7, height=1.7, front=.60, back=.52, radius=r)


MOTORS = {"hatch": hatch, "mini": mini, "estate": estate, "taxi": taxi, "van": lambda: boxy("van"), "bus": lambda: boxy("bus"), "pickup": lambda: boxy("pickup"), "kei": lambda: boxy("kei"),
          "jeepney": jeepney, "tricycle": tricycle, "ape": ape, "scooter": scooter}
