"""The cast: townspeople for every postcard and the regular customers.

Everybody shares one skeleton (metres, before their own height scale) so one shader can
walk them all: hip .90, knee .49, ankle .085, shoulder 1.37, elbow 1.11, neck 1.43.
Rig regions: 0 body, 1 leg, 2 arm, 3 head, 4 skirt or robe.
"""
import math

import numpy as np

from meshkit import R, S, T, hexc
from sculpt import *

HC = V(0, 1.602, .008)  # centre of the skull
SKIN = dict(pale="e9b797", fair="dda37c", olive="cf9468", tan="b97a4e", brown="8f5836", deep="5f3823")


def at_head(shape, hs):
    return shape.moved(T(*HC) @ S(hs))


def face(c, s, hs):
    skin = hexc(SKIN.get(s["skin"], s["skin"]))
    fem, age = s.get("fem", False), s.get("age", 0)
    jaw = .060 if fem else .068
    H = lambda shape, h, col, rough=.55, solid=False: c.add(at_head(shape, hs), h * hs, col, rough, (3, 1), solid)
    skull = join(ell((0, .028, -.012), (.089, .098, .104)), ell((0, -.048, .020), (jaw, .066, .070)), cap((0, -.095, .058), (0, -.090, .050), .021 if fem else .026, .03), k=.05)
    skull = join(skull, mirror(ell((.043, -.024, .058), (.031, .026, .031))), k=.035)
    skull = cut(skull, mirror(ell((.036, .010, .119), (.027, .019, .026))), k=.022)
    skull = join(skull, mirror(cap((.020, .041, .091), (.052, .040, .074), .009, .009)), k=.022)
    w = s.get("nose", 1.0)
    nose = join(cap((0, .016, .092), (0, -.020, .112 + .006 * w), .008, .0125 * w), mirror(ell((.012 * w, -.027, .103), (.0085, .0075, .011))), k=.010)
    skull = join(skull, nose, k=.012)
    ears = mirror(cut(ell((.091, -.002, -.008), (.013, .030, .020)), ell((.103, .001, .000), (.008, .018, .010)), k=.006))
    neck = cap((0, -.27, -.040), (0, -.07, -.022), .056 if fem else .064, .050 if fem else .058)
    warm = np.array([1.06, .80, .74])

    def tone(p, n):
        q = (p - HC) / hs
        blush = np.exp(-(((np.abs(q[:, 0]) - .050) / .024) ** 2 + ((q[:, 1] + .028) / .020) ** 2)) * (q[:, 2] > .02) * (.55 if fem else .4)
        blush += np.exp(-((q[:, 0] / .017) ** 2 + ((q[:, 1] + .022) / .014) ** 2)) * (q[:, 2] > .09) * .4
        blush += (np.abs(q[:, 0]) > .088) * .35
        k = np.clip(blush, 0, 1)[:, None]
        base = skin * (1 - k) + skin * warm * k
        if s.get("stubble"):
            b = ss(-.022, -.045, q[:, 1]) * ss(-.02, .02, q[:, 2]) * .30
            base = base * (1 - b[:, None]) + hexc(s["hair_col"]) * b[:, None]
        return base
    H(join(skull, ears, neck, k=.018), .0085, tone, .52, True)
    on = lambda x, y, off=0.0: V(x, y, surf_z(skull, x, y) + off)
    # eyes: whites, iris, pupil, glint, and lids that make them look alive
    ex, ey, ez = .0355, .010, .0745
    H(mirror(ell((ex, ey, ez), .0205)), .0062, hexc("f6f1ea"), .18)
    iris = hexc(s.get("eyes", "4a2f1e"))
    look = .0014
    H(mirror(ell((ex - look, ey - .0005, ez + .0168), (.0104, .0104, .0052))), .0034, iris * .85, .12)
    H(mirror(ell((ex - look, ey - .0005, ez + .0190), (.0058, .0058, .0040))), .0026, V(.012, .010, .010), .08)
    for sx in (-1, 1):
        H(ell((sx * ex - look + .0040, ey + .0044, ez + .0214), .0019), .0013, V(1, 1, 1), .1)
    lid = skin * V(.92, .82, .78)
    squint = .0112 - .002 * s.get("smile", .6)
    H(mirror(cut(ell((ex, ey, ez), (.0226, .0222, .0224)), half((0, 1, -.10), (ey + squint) - .10 * ez), k=.002)), .0050, lid, .5)
    H(mirror(cut(ell((ex, ey, ez), (.0222, .0218, .0220)), half((0, -1, -.05), -(ey - .0105) - .05 * ez), k=.002)), .0050, lid, .5)
    lash = hexc("1d1512") if fem else hexc(s["hair_col"]) * .35
    arc = [V(ex + .0215 * math.sin(a), ey + squint + .0042 * math.cos(a) - .001, ez + .0212 * math.cos(a) + .001) for a in np.linspace(-1.05, 1.15, 7)]
    H(mirror(chain(arc, [.0007, .0014, .0018, .0019, .0019, .0018, .0013 if fem else .0008])), .0026, lash, .6)
    brow = hexc(s.get("brows", s["hair_col"])) * .7
    lift = s.get("brow", 0) * .004
    bw = .0034 if fem else .0050
    H(mirror(chain([on(.016, .0462 + lift, .001), on(.026, .0494 + lift, .001), on(.040, .0490 + lift, .001), on(.056, .0415 + lift * .5, .001)], [bw * .8, bw, bw * .9, bw * .4], k=.004)), .0036, brow, .8)
    # mouth
    sm = s.get("smile", .6)
    lips = skin * (V(.78, .42, .40) if fem else V(.80, .52, .47))
    if s.get("lips"):
        lips = hexc(s["lips"])
    mw = .026 + .008 * sm
    curve = [on(x * mw, -.0590 + .0155 * sm * abs(x) ** 2.2, -.0016) for x in np.linspace(-1, 1, 11)]
    th = np.sin(np.linspace(.12, math.pi - .12, 11))
    if sm > .8:  # an open, toothy smile
        H(chain([p + V(0, -.003, .0005) for p in curve], .0062 * th), .0030, hexc("fbf6ee"), .25)
        H(chain([p + V(0, .0036, .0010) for p in curve], .0028 * th), .0026, lips, .4)
        H(chain([p + V(0, -.0100, .0004) for p in curve], .0034 * th), .0026, lips, .4)
    else:
        H(chain([p + V(0, .0022, .0010) for p in curve], .0030 * th), .0028, lips * .92, .42)
        H(chain([p + V(0, -.0034, .0010) for p in curve], .0040 * th), .0028, lips, .42)
        H(chain([p + V(0, -.0002, .0032) for p in curve], .0011 * th + .0005), .0020, lips * .3, .6)
    if age:
        for sx in (-1, 1):
            H(chain([on(sx * .024, -.026), on(sx * .036, -.040), on(sx * .042, -.056)], [.0005, .0012, .0005]), .0024, skin * V(.72, .60, .55), .6)
    if s.get("glasses"):
        g = hexc(s["glasses"])
        H(mirror(ring((.036, .008, .1035), .0235, .0021, 2)), .0040, g, .3)
        H(join(cap((-.013, .012, .107), (.013, .012, .107), .0019), mirror(chain([V(.058, .012, .101), V(.090, .010, .070), V(.096, .006, -.005)], [.0019, .0019, .0019]))), .0040, g, .3)
    if s.get("beard"):
        b = hexc(s["beard"])
        full = cut(join(skull.grow(.010), ell((0, -.105, .045), (.050, .040, .045)), k=.03), half((0, -1, -.35), .012), ell((0, -.052, .112), (.030, .015, .040)), ell((0, .0, .13), (.055, .026, .06)), k=.010)
        full = both(full, half((0, .25, -1), .028), k=.02)
        tash = mirror(chain([V(.003, -.040, .1045), V(.020, -.043, .099), V(.036, -.056, .084)], [.0065, .0068, .003]))
        H(join(full, tash, k=.006).bumps(curls(260), .0022), .0072, b, .9)
    elif s.get("tash"):
        H(mirror(chain([V(.003, -.040, .1045), V(.020, -.042, .099), V(.034, -.049, .087)], [.0060, .0058, .0025])).bumps(curls(300), .001), .0040, hexc(s["tash"]), .9)
    return skull


def curls(f, seed=0.0):
    return lambda p: np.sin(p[:, 0] * f + seed) * np.sin(p[:, 1] * f * 1.1 + 1 + seed) * np.sin(p[:, 2] * f * .9 + 2)


def strands(f):
    """Fine grooves running down the head."""
    def g(p):
        a = np.arctan2(p[:, 0], p[:, 2] + .02)
        return (np.sin(a * f + np.sin(p[:, 1] * 38) * 1.6) * .6 + np.sin(a * f * 2.3 + p[:, 1] * 22) * .4) * ss(.015, .07, np.hypot(p[:, 0], p[:, 2] + .02))
    return g


def hair(c, s, hs):
    style, col = s.get("hair", "short"), hexc(s["hair_col"])
    if style == "none":
        return
    rng = np.random.default_rng(s.get("seed", 1))
    grey = s.get("grey")

    def tone(p, n):
        k = .80 + .28 * strands(17)((p - HC) / hs)[:, None] * .5 + .12 * n[:, 1:2]
        out = col * k
        if grey:
            q = (p - HC) / hs
            t = (np.exp(-((q[:, 0] - .052 - .25 * np.clip(.09 - q[:, 1], 0, .15)) / .015) ** 2) * (q[:, 2] > -.02))[:, None]
            out = out * (1 - t) + hexc(grey) * t * k
        return out
    hat = s.get("hat")
    lid = {"beanie": half((0, -1, .12), -.050), "cap": half((0, -1, .10), -.050), "straw": half((0, -1, .10), -.050), "salakot": half((0, -1, 0), -.062), "turban": half((0, -1, .16), -.035)}.get(hat)
    if lid:
        lid = both(Shape(lid.f, [-.3, -.3, -.3], [.3, .4, .3]), Shape(lambda p: .5 - np.ones(len(p)), [-.3] * 3, [.4] * 3))
    under = ell((0, .034, -.014), (.100, .106, .114))
    A = lambda shape, h, rough=.62, w=1: c.add(at_head(shape if not lid else join(cut(shape, lid), both(shape, under)), hs), h * hs, tone, rough, (3, w), True)
    cap_ = ell((0, .034, -.016), (.104, .110, .118))
    hairline = ell((0, -.040, .112), (.083, .102, .098))
    ears = mirror(ell((.10, -.012, .010), (.020, .034, .026)))
    down = lambda y: half((0, -1, 0), y)
    if style == "short":
        top = join(cut(cap_, hairline, k=.012), ell((.012, .108, .050), (.070, .032, .058)), k=.04)
        A(cut(top, ears, both(half((0, 1, .55), -.052), ell((0, -.1, 0), .16)), k=.012).bumps(strands(15), .0032), .0085)
    elif style == "crop":
        A(cut(ell((0, .030, -.014), (.0945, .101, .110)), hairline, ears, half((0, 1, .55), -.045), k=.012).bumps(curls(330), .0014), .0075, .85)
    elif style == "tousled":
        n = 90
        balls = []
        for i in range(n):
            y = 1 - 1.55 * (i + .5) / n
            a = i * 2.39996
            q = math.sqrt(max(0, 1 - y * y))
            d = V(q * math.cos(a), y, q * math.sin(a))
            p = V(0, .034, -.014) + d * V(.098, .104, .110)
            if p[2] > .048 and p[1] < .072:
                continue
            if abs(p[0]) > .07 and -.05 < p[1] < .02 and p[2] > -.02:
                continue
            balls.append(ell(p + d * rng.uniform(0, .012), rng.uniform(.020, .029) * V(1, 1, 1)))
        A(join(cut(cap_, hairline, ears, k=.012), *balls, k=.010).bumps(curls(170), .0022), .0085, .75)
    elif style in ("bob", "long", "wavy"):
        L = {"bob": -.115, "long": -.26, "wavy": -.21}[style]
        back = join(cap_, *[chain([V(x, .02, -.052 - .02 * math.cos(x * 14)), V(x * 1.13, -.07, -.050), V(x * 1.1, L, -.060)], [.044, .040, .026], k=.02) for x in (-.066, -.022, .022, .066)], k=.035)
        locks = mirror(chain([V(.058, .098, .050), V(.092, .030, .044), V(.094, -.050, .030), V(.086, max(L, -.17), .012)], [.022, .021, .020, .014], k=.015))
        amp, fn = (.006, curls(62)) if style == "wavy" else (.0030, strands(17))
        part = s.get("part", .03)
        fringe = chain([V(part, .112, .062), V(-.030, .090, .086), V(-.072, .045, .070)], [.016, .017, .010], k=.012)
        A(cut(join(cut(back, hairline, k=.012), locks, fringe, k=.018), ell((0, -.03, .125), (.070, .080, .055)), k=.008).bumps(fn, amp), .0088, .62, lambda p: ss(1.36, 1.50, p[:, 1]))
    elif style == "curly":
        balls = []
        n = 130
        for i in range(n):
            y = 1 - 1.72 * (i + .5) / n
            a = i * 2.39996
            q = math.sqrt(max(0, 1 - y * y))
            d = V(q * math.cos(a), y, q * math.sin(a))
            p = V(0, .020, -.026) + d * V(.128, .118, .116)
            if p[2] > .040 and p[1] < .080 and abs(p[0]) < .098:
                continue
            balls.append(ell(p + d * rng.uniform(-.004, .012), rng.uniform(.021, .031)))
        A(cut(join(cut(cap_, hairline, k=.01), *balls, k=.012), ell((0, -.035, .130), (.074, .088, .060)), k=.006).bumps(curls(150), .0032), .0092, .72)
    elif style == "bun":
        A(join(cut(cap_, hairline, ears, half((0, 1, .5), -.050), k=.012), ell((0, .118, -.060), (.044, .038, .044)), k=.012).bumps(strands(16), .0026), .0085, .5)
    elif style == "pony":
        A(join(cut(cap_, hairline, ears, half((0, 1, .5), -.050), k=.012), chain([V(0, .070, -.115), V(0, .040, -.165), V(0, -.060, -.170), V(0, -.150, -.140)], [.020, .030, .028, .010], k=.01), k=.012).bumps(strands(16), .0028), .0088, .5)
    elif style == "braid":
        pl = [V(.070 + .010 * math.sin(i * .5), -.04 - i * .030, .030 + .016 * min(i, 3)) for i in range(8)]
        A(join(cut(cap_, hairline, k=.012), mirror(chain([V(.050, .100, .056), V(.093, .030, .040), V(.082, -.04, .030)], [.018, .021, .018], k=.012)), k=.02).bumps(strands(16), .003), .0088, .55)
        A(join(*[ell(p, (.021, .021, .019)) for p in pl], k=.007).bumps(strands(26), .0012), .0072, .55, lambda p: ss(1.30, 1.46, p[:, 1]))
        c.add(at_head(ring(pl[-1] - V(0, .012, 0), .010, .006), hs), .005, hexc("c94c3b"), .8, (3, 0))
    elif style == "locs":
        ropes = []
        for a in np.linspace(.62, 2 * math.pi - .62, 21):
            d = V(math.sin(a), 0, math.cos(a))
            ropes.append(chain([V(0, .118, -.02) + d * .03, V(0, .07, -.012) + d * V(.098, 0, .106), V(0, -.03, -.014) + d * V(.112, 0, .112), V(0, -.15 - .03 * rng.random(), -.018) + d * V(.106, 0, .102)], [.014, .0125, .012, .0085]))
        A(join(cut(cap_, hairline, k=.012), join(*ropes, k=.002), join(ell((0, .135, -.03), (.046, .034, .046))), k=.004).bumps(curls(240), .0014), .0080, .85, lambda p: ss(1.36, 1.50, p[:, 1]))


def hats(c, s, hs):
    kind = s.get("hat")
    if not kind:
        return
    col = hexc(s.get("hat_col", "3a4a5a"))
    A = lambda shape, h, k=col, rough=.9: c.add(at_head(shape, hs), h * hs, k, rough, (3, 1), True)
    dome = ell((0, .040, -.012), (.110, .112, .121))
    if kind == "beanie":
        rib = lambda p: np.sin(np.arctan2(p[:, 0], p[:, 2] + .012) * 26) * ss(.02, .07, np.hypot(p[:, 0], p[:, 2] + .012))
        A(cut(join(dome, ell((0, .11, -.04), (.075, .055, .075)), k=.04), half((0, 1, -.12), .052)).bumps(rib, .0025), .0085)
        A(both(ell((0, .040, -.012), (.120, .122, .131)), half((0, -1, .12), -.040), half((0, 1, -.12), .088), k=.010).bumps(rib, .0035), .0085, col * .82)
    elif kind == "cap":
        A(cut(dome, half((0, 1, -.10), .050)), .0085)
        A(cut(ell((0, .055, .105), (.088, .022, .092)), ell((0, .037, .100), (.12, .026, .13)), half((0, 0, 1), .02)), .0065, col * .8)
    elif kind == "straw":
        straw = hexc("d9b56c")
        weave = lambda p: np.sin(np.hypot(p[:, 0], p[:, 2]) * 420)
        A(join(cut(dome, half((0, 1, -.10), .050)), disc((0, .062, -.012), .205, .007, 1, .005), k=.02).bumps(weave, .0012), .0095, straw)
        A(ring((0, .078, -.012), .109, .012, 1, (1, 1.09)), .008, col, .8)
    elif kind == "salakot":
        straw = hexc("d2a65a")
        A(cut(Shape(lambda p: (p[:, 1] - .185 + np.hypot(p[:, 0], p[:, 2] + .01) * .62) * .84 - .004 * np.sin(np.hypot(p[:, 0], p[:, 2] + .01) * 300) * .35, [-.215, .04, -.225], [.215, .19, .205]),
              Shape(lambda p: (p[:, 1] - .172 + np.hypot(p[:, 0], p[:, 2] + .01) * .62) * .84, [-BIG] * 3, [BIG] * 3), Shape(lambda p: .20 - np.hypot(p[:, 0], p[:, 2] + .01) if False else np.hypot(p[:, 0], p[:, 2] + .01) * -1 + .205, [-BIG] * 3, [BIG] * 3)), .0095, straw)
        A(ell((0, .186, -.01), (.018, .016, .018)), .006, straw * .7)
    elif kind == "scarf":  # wrapped headscarf
        drape = lambda p: np.sin(p[:, 1] * 95 + np.arctan2(p[:, 0], p[:, 2]) * 2.5)
        wrap = join(ell((0, .030, -.014), (.108, .116, .122)), ell((0, -.085, .008), (.092, .070, .092)), k=.05)
        A(cut(wrap, ell((0, -.018, .120), (.066, .090, .080)), k=.012).bumps(drape, .0028), .0090)
    elif kind == "turban":
        folds = lambda p: np.sin((p[:, 1] + .5 * np.abs(p[:, 0])) * 170)
        A(cut(join(ell((0, .078, -.012), (.130, .078, .138)), ell((0, .118, -.012), (.085, .06, .09)), k=.03), half((0, 1, -.16), .030), k=.01).bumps(folds, .0045), .0095)
    elif kind == "fur":  # hood pushed back with a fur rim
        fur = lambda p: curls(230)(p) + .6 * curls(120, 1)(p)
        c.add(join(ell((0, 1.40, -.13), (.16, .10, .09)), k=.0), .016, col, .9, (0, 0), True)
        c.add(chain([V(-.115, 1.455, .02), V(-.15, 1.44, -.09), V(0, 1.475, -.20), V(.15, 1.44, -.09), V(.115, 1.455, .02)], [.034] * 5, k=.03).bumps(fur, .010), .0115, hexc(s.get("fur", "d8c7a8")), 1.0, (0, 0), True)


def hands(c, s, pose):
    skin = hexc(SKIN.get(s["skin"], s["skin"]))
    col, rough = (hexc(s["gloves"]), .9) if s.get("gloves") else (skin, .55)
    w = V(.232, .850, .018)
    palm = join(cap(w + V(0, .075, 0), w, .025, .021), ell(w + V(-.002, -.032, .004), (.017, .036, .030)), *[chain([w + V(0, -.055, .026 - i * .0165), w + V(-.004, -.084 + .004 * abs(i - 1.2), .030 - i * .0165), w + V(-.013, -.106 + .006 * abs(i - 1.2), .028 - i * .0165)], [.0092, .0084, .0070]) for i in range(4)],
                chain([w + V(-.004, -.014, .026), w + V(-.010, -.040, .046), w + V(-.016, -.060, .048)], [.0105, .0095, .0080]), k=.011)
    if pose == "umbrella":  # only the left hand hangs
        c.add(palm.moved(np.diag([-1, 1, 1, 1.0])), .0100, col, rough, (2, 1), True)
        fist = join(ell((.150, 1.175, .235), (.033, .036, .034)), *[cap((.128, 1.150 + i * .017, .262), (.172, 1.150 + i * .017, .262), .0095) for i in range(4)], k=.010)
        c.add(fist, .0100, col, rough, (0, 0), True)
    else:
        c.add(mirror(palm), .0100, col, rough, (2, 1), True)


def person(s, q=1.0):
    """Builds one person from a dictionary of choices."""
    c = Clay(q)
    fem, hs = s.get("fem", False), s.get("head", 1.13)
    wide, belly = s.get("wide", 1.0), s.get("belly", 0.0)
    pose = "umbrella" if s.get("umbrella") else ""
    skin = hexc(SKIN.get(s["skin"], s["skin"]))
    top, col = s.get("top", "shirt"), hexc(s.get("top_col", "7a93a8"))
    col2 = hexc(s.get("top_col2", "f2ead8"))
    bottom, bcol = s.get("bottom", "trousers"), hexc(s.get("bottom_col", "3c4654"))
    sh = .148 * wide if fem else .168 * wide
    bulk = {"tee": .000, "shirt": .003, "blouse": .003, "knit": .010, "jacket": .014, "coat": .018, "parka": .032, "robe": .012, "apron": .004}[top]
    fold = lambda p: np.sin(p[:, 1] * 46 + np.sin(p[:, 0] * 21) * 2.2 + p[:, 2] * 17) * .5 + np.sin(p[:, 1] * 23 - p[:, 0] * 34) * .5

    # -- body volume shared by all tops
    chest = ell((0, 1.235, -.004), (sh * .92 + .004, .160, .096 + .012 * (not fem)))
    waist = ell((0, 1.040, .004 + belly * .35), (.126 * wide + belly * .5 + .010 * (not fem), .165, .092 + belly))
    hipv = ell((0, .925, -.006), (.150 * wide if fem else .140 * wide, .120, .106 + belly * .3))
    trunk = join(chest, waist, hipv, k=.09)
    if fem:
        trunk = join(trunk, mirror(ell((.062, 1.225, .070), (.052, .050, .044))), k=.05)
    yoke = join(cap((-sh * .82, 1.358, -.010), (sh * .82, 1.358, -.010), .046), cap((0, 1.38, -.018), (0, 1.45, -.016), .056), k=.07)
    trunk = join(trunk, yoke, k=.05)
    ax = sh + .010
    r0 = .043 if fem else .050
    elbow, wrist = V(ax + .030, 1.115, -.012), V(ax + .046, .872, .012)
    arm = chain([V(ax - .016, 1.348, -.010), elbow, wrist], [r0, r0 * .82, r0 * .60], k=.02)
    offs = ax - .188  # hands follow the shoulder width
    upper = chain([V(ax - .016, 1.348, -.010), V(ax + .012, 1.235, -.012)], [r0 + .010, r0 + .006], k=.02)
    if pose:
        bent = chain([V(ax - .016, 1.348, -.010), V(ax + .026, 1.13, .045), V(.150, 1.165, .225)], [r0, r0 * .84, r0 * .62], k=.02)

    armrig = lambda a: (2, lambda p: ss(-.035, .035, trunk.grow(bulk)(p) - a(p)) * ss(1.44, 1.33, p[:, 1]))
    short = top in ("tee",) or s.get("short_sleeves")
    sleeves = (upper if short else arm)
    # -- skin under short sleeves
    if short:
        c.add(cut(arm.moved(np.diag([-1, 1, 1, 1.0])) if pose else mirror(arm), half((0, -1, 0), -1.27)), .0150, skin, .55, (2, 1), True)
        if pose:
            c.add(bent, .0150, skin, .55, (0, 0), True)
    hem = {"tee": .865, "shirt": .850, "blouse": .880, "knit": .860, "jacket": .845, "coat": .560, "parka": .700, "robe": .10, "apron": .860}[top]
    left = sleeves.moved(np.diag([-1, 1, 1, 1.0]))
    both_arms = join(sleeves, left)
    g = trunk.grow(bulk + .006)
    if top == "coat" or top == "parka":
        skirt = cap((0, .93, -.004), (0, hem - .30, -.004), .150 * wide + bulk, .186 * wide + bulk * 1.3)
        flat = Shape(lambda p, k=skirt: k(p * (1, 1, 1.32)) * .8, skirt.lo, skirt.hi)
        g = join(g, flat, k=.05)
    elif top == "robe":
        skirt = cap((0, .95, 0), (0, .02, .0), .150 * wide, .225)
        g = join(g, Shape(lambda p, k=skirt: k(p * (1, 1, 1.18)) * .85, skirt.lo, skirt.hi), k=.06)
    else:
        drop = cap((0, 1.0, -.002 + belly * .3), (0, hem - .30, -.002), (.128 if fem else .134) * wide + bulk + belly * .3, (.166 if fem else .158) * wide + bulk)
        g = join(g, Shape(lambda p, k=drop: k(p * (1, 1, 1.30)) * .82, drop.lo, drop.hi), k=.05)
    body = g
    seam = half((0, 1, 0), 1.215) if short else half((0, 1, 0), .868)
    limb = left if pose else both_arms
    if pose:
        c.add((upper if short else bent).grow(bulk).bumps(None or (lambda p: 0 * p[:, 0]), 0), .0150, lambda p, n: dye(p, n), .85, (0, 0), True)
    cutters = [half((0, 1, 0), hem), cap((0, 1.40, .055), (0, 1.62, .02), .058, .085) if top not in ("tee", "knit", "apron", "robe") else cap((0, 1.462, .030), (0, 1.62, .02), .072, .085)]
    body = cut(body, *cutters, k=.012)
    amp = {"knit": .0016, "parka": .0065, "robe": .0060, "coat": .0040}.get(top, .0034)
    tex = (lambda p: np.sin(p[:, 1] * 330) * .5 + np.sin(np.arctan2(p[:, 0], p[:, 2]) * 60) * .5) if top == "knit" else ((lambda p: np.abs(np.sin(p[:, 1] * 33)) * 1.6 - .8) if top == "parka" else fold)
    pat = s.get("pattern")

    def dye(p, n):
        k = np.ones((len(p), 1)) * col
        m = np.zeros(len(p), bool)
        if pat == "stripes":
            m = np.sin(p[:, 1] * 95) > .15
        elif pat == "bands":
            m = np.abs(p[:, 1] - 1.24) < .055
        elif pat == "check":
            m = (np.sin(p[:, 1] * 80) > .55) | (np.sin(p[:, 0] * 80 + p[:, 2] * 80) > .55)
        elif pat == "floral":
            m = curls(75)(p) > .28
        elif pat == "nordic":
            m = (np.abs(p[:, 1] - 1.32) < .075) & (np.sin(np.arctan2(p[:, 0], p[:, 2]) * 26) * np.sin(p[:, 1] * 120) > .05)
        elif pat == "yoke":
            m = p[:, 1] > 1.29
        k[m] = col2
        return k
    skirtrig = top in ("coat", "parka", "robe")
    body = body.bumps(tex, amp)
    matte = .92 if top in ("knit", "robe", "coat") else .8
    c.add(body, .0150 if top != "robe" else .019, dye, matte, (2, 0), True)
    c.add(cut(limb.grow(bulk + .003), seam, k=.010).bumps(tex, amp * .8), .0150, dye, matte, (2, 1), True)
    # -- open fronts, collars, buttons
    front = lambda x, y, off=.0: surf_z(body, x, y) + off
    if top in ("jacket", "coat", "parka", "shirt"):
        y1, y0 = 1.355, hem + .03
        ys = np.linspace(y1 - .02, y0, 24)
        c.add(chain([V(.0, y, front(0, y, -.001)) for y in ys], [.0042] * 24), .0060, col * .55, .8, (0, 0))
        for y in np.linspace(y1 - .05, y0 + .06, 5 if top != "coat" else 4):
            c.add(ell((.017, y, front(.017, y, .001)), (.0075, .0075, .004)), .0045, col2 if top == "shirt" else hexc("d9b25a"), .35, (0, 0))
    if top in ("jacket", "coat", "shirt", "blouse"):
        cr = .068 if fem else .076
        t = .010 if top == "shirt" else .015
        coll = mirror(chain([V(.012, 1.352, .088), V(.058, 1.405, .068), V(.080, 1.440, .010), V(.050, 1.458, -.062), V(0, 1.462, -.078)], [t * .7, t * 1.25, t * 1.3, t * 1.2, t * 1.2], k=.01))
        c.add(coll, .0085, (col2 if s.get("collar2") else col) * .92, .85, (0, 0), True)
    elif top in ("tee", "knit", "apron", "robe"):
        c.add(ring((0, 1.412, .004), .074, .0095 if top != "knit" else .017, 1, (1, .98)).moved(tilt(1.412, 14)), .0085, col * .86, .9, (0, 0), True)
    if top in ("jacket", "coat", "parka"):
        inner = hexc(s.get("inner", "e9e2d0"))
        c.add(both(trunk.grow(.004), cap((0, 1.30, .05), (0, 1.46, .02), .058, .078)), .012, inner, .85, (0, 0), True)
        for sx in (-1, 1):  # pockets
            y = 1.0
            c.add(rbox((sx * .088, y, front(sx * .088, y, -.002)), (.042, .040, .010), .007), .0085, col * .88, .8, (0, 0))
    if top == "apron" or s.get("apron"):
        ap = hexc(s.get("apron", "e8dcc0"))
        c.add(both(body.grow(.008), rbox((0, 1.02, .14), (.118, .235, .12), .02)), .0120, ap, .9, (0, 0), True)
        c.add(mirror(chain([V(.070, 1.25, front(.07, 1.25, .006)), V(.080, 1.36, front(.08, 1.34, .010)), V(.072, 1.43, -.02)], [.008] * 3)), .0085, ap * .9, .9, (0, 0))
    # -- legs
    lrad = [.083, .058, .040] if fem else [.086, .063, .044]
    leg = chain([V(.082, .905, -.004), V(.088, .49, .002), V(.090, .10, -.010)], lrad, k=.03)
    legw = (1, lambda p: ss(.99, .84, p[:, 1]))
    if bottom in ("trousers", "jeans", "wide"):
        gr = {"trousers": .006, "jeans": .003, "wide": .008}[bottom]
        pants = join(mirror(join(leg.grow(gr), cap((.092, .30, 0), (.096, .085, .0), .050 + gr, .058 + gr * 1.2), k=.04)), cut(hipv.grow(-.004), half((0, -1, 0), -.93)), k=.035)
        cuff = hexc(s["cuff"]) if s.get("cuff") else bcol
        c.add(cut(pants, half((0, 1, 0), .055)).bumps(fold, .0042), .0165, lambda p, n: np.where(p[:, 1:2] < .105, cuff, bcol), .88, legw, True)
    elif bottom == "shorts":
        c.add(cut(mirror(leg), half((0, -1, 0), -.60)), .0150, skin, .55, legw, True)
        c.add(cut(join(mirror(cap((.086, .88, 0), (.096, .50, 0), .098, .088)), cut(hipv.grow(-.002), half((0, -1, 0), -.93)), k=.03), half((0, 1, 0), .515)).bumps(fold, .004), .0165, bcol, .88, legw, True)
    elif bottom == "skirt":
        L = s.get("skirt_len", .42)
        c.add(cut(mirror(leg.grow(-.004)), half((0, -1, 0), -(L + .16))), .0150, hexc(s["tights"]) if s.get("tights") else skin, .6, legw, True)
        cone = cap((0, .95, 0), (0, L - .20, 0), .128 * wide, .235 if top != "coat" else .165)
        pleat = lambda p: np.sin(np.arctan2(p[:, 0], p[:, 2]) * 17)
        sk = cut(join(Shape(lambda p: cone(p * (1, 1, 1.18)) * .86, cone.lo, cone.hi), hipv.grow(.003), k=.03), half((0, 1, 0), L), half((0, -1, 0), -1.0))
        c.add(sk.bumps(pleat, .008), .0175, dye if s.get("dress") else bcol, .88, (4, lambda p: ss(.95, .55, p[:, 1])), True)
    if top == "robe":
        c.pieces[-1] if False else None
    # -- shoes
    sc = hexc(s.get("shoe_col", "3a3029")); sole = hexc(s.get("sole_col", "e8e2d6"))
    kind = s.get("shoes", "sneaker")
    foot = join(ell((.092, .062, -.018), (.041, .048, .050)), ell((.094, .044, .062), (.042, .034, .068)), k=.05)
    if kind == "sandal":
        c.add(mirror(cut(foot.grow(-.006), half((0, 1, 0), .018))), .0125, skin, .6, (1, 1), True)
        c.add(mirror(chain([V(.056, .040, .070), V(.094, .078, .052), V(.132, .040, .070)], [.009] * 3)), .008, sc, .7, (1, 1))
        c.add(mirror(both(foot.grow(.006), rbox((.093, .012, .03), (.08, .010, .16), .004))), .0095, sc * .8, .8, (1, 1), True)
    else:
        if kind == "boot":
            foot = join(foot.grow(.006), cap((.091, .07, -.014), (.090, .25, -.010), .055, .060), k=.03)
        c.add(mirror(cut(foot, half((0, 1, 0), .022))), .0125, sc, .6, (1, 1), True)
        c.add(mirror(both(foot.grow(.005), rbox((.093, .014, .03), (.08, .014, .16), .004))), .0095, sole, .8, (1, 1), True)
        if kind == "sneaker":
            c.add(mirror(join(*[cap((.074, .082 - i * .010, .030 + i * .022), (.112, .082 - i * .010, .030 + i * .022), .0045) for i in range(3)])), .0065, sole, .8, (1, 1))
    # hands sit at the end of the sleeves
    hc = Clay(q); hands(hc, s, pose)
    for shape, h, cc, ro, rig, solid in hc.pieces:
        if rig[0] == 2 and abs(offs) > 1e-4:
            shape = shape.moved(np.eye(4)); shape = Shape(lambda p, f=shape: f(np.column_stack([p[:, 0] - np.sign(p[:, 0]) * offs, p[:, 1], p[:, 2]])), shape.lo - abs(offs), shape.hi + abs(offs))
        c.pieces.append((shape, h, cc, ro, rig, solid))
    # -- head
    face(c, s, hs); hair(c, s, hs); hats(c, s, hs)
    if s.get("earrings"):
        c.add(at_head(mirror(ell((.093, -.044, -.004), (.0065, .011, .0065))), hs), .0045, hexc(s["earrings"]), .25, (3, 1))
    # -- extras
    if s.get("scarf"):
        k = hexc(s["scarf"]); k2 = hexc(s.get("scarf2", s["scarf"]))
        loop = join(ring((0, 1.425, .004), .086, .034, 1, (1.05, .98)), ring((0, 1.395, .022), .092, .030, 1, (1.05, .95)), k=.012)
        tail = chain([V(.045, 1.39, .105), V(.055, 1.28, .118), V(.060, 1.13, .118)], [.026, .030, .032], k=.01)
        tail = Shape(lambda p, f=tail: f(p * (1, 1, 1) + (0, 0, 0)), tail.lo, tail.hi)
        c.add(join(loop, tail, k=.012).bumps(lambda p: np.sin(p[:, 1] * 120 + np.arctan2(p[:, 0], p[:, 2]) * 5), .0038), .0105, lambda p, n: np.where((np.sin(p[:, 1] * 70 + p[:, 0] * 25) > .55)[:, None], k2, k), .95, (0, 0), True)
    if s.get("bag") == "tote":
        k = hexc(s.get("bag_col", "d9c39a"))
        c.add(rbox((-ax - .085, .84, .0), (.030, .150, .130), .022).bumps(fold, .003), .0140, k, .9, (0, 0), True)
        c.add(chain([V(-ax - .080, .98, .07), V(-sh * .86, 1.39, .055), V(-sh * .80, 1.44, -.01), V(-sh * .86, 1.39, -.07), V(-ax - .080, .98, -.07)], [.008] * 5, k=.01), .0085, k * .8, .9, (0, 0))
    elif s.get("bag") == "pack":
        k = hexc(s.get("bag_col", "b5643c"))
        c.add(join(rbox((0, 1.18, -.180), (.125, .175, .068), .045), rbox((0, 1.10, -.245), (.090, .080, .030), .022), k=.012), .0150, k, .85, (0, 0), True)
        c.add(mirror(chain([V(.085, 1.40, -.07), V(.092, 1.375, .062), V(.098, 1.20, .100), V(.115, 1.06, .02)], [.013] * 4, k=.01)), .0095, k * .7, .85, (0, 0))
    if pose:
        k = hexc(s["umbrella"])
        c.add(cap((.150, 1.02, .235), (.150, 2.12, .235), .0065), .0080, hexc("2a2420"), .5, (0, 0))
        can = Shape(lambda p: np.hypot(np.linalg.norm((p - (.13, 1.52, .16)) * (1, 1, 1), axis=1), 0) - .64 - .010 * np.abs(np.sin(np.arctan2(p[:, 0] - .13, p[:, 2] - .16) * 4)), [-.42, 1.80, -.39], [.68, 2.18, .71])
        hollow = ell((.13, 1.500, .16), .606)
        c.add(cut(can, hollow, half((0, 1, 0), 1.86)), .0155, lambda p, n: k * (.8 + .2 * (np.abs(np.sin(np.arctan2(p[:, 0] - .13, p[:, 2] - .16) * 4)) > .12)[:, None]), .7, (0, 0))
    return c


def tilt(y, deg):
    return T(0, y, 0) @ R("x", -deg) @ T(0, -y, 0)


def surf_z(shape, x, y):
    """Front-most z of a shape at x, y."""
    z = np.linspace(.30, -.05, 141)
    d = shape(np.column_stack([np.full(141, x), np.full(141, y), z]))
    i = np.flatnonzero(d < 0)
    return float(z[i[0]]) if len(i) else .08


CUSTOMERS = {
    "marta": dict(skin="olive", fem=True, age=1, hair="wavy", hair_col="3b2a24", grey="b9aea6", eyes="5a3a22", top="jacket", top_col="5f7044", inner="e8c9a0", scarf="d8a06a", scarf2="b5533a", bottom_col="5a4636", shoes="boot", shoe_col="6b4630", smile=.7, earrings="d0662f", scale=.96),
    "leon": dict(skin="pale", hair="tousled", hair_col="a84a1e", eyes="4d6a45", glasses="2a211d", top="jacket", top_col="a04527", inner="2f3a40", scarf="3f7c80", bottom="jeans", bottom_col="3d5068", shoe_col="e8e2d6", smile=1.0, brow=.8, scale=1.04, wide=.95),
    "amina": dict(skin="deep", fem=True, hair="locs", hair_col="1d1614", eyes="2c1a10", top="coat", top_col="2f3f63", inner="7b3f6a", bottom_col="26303f", shoe_col="7b3f6a", smile=.7, earrings="e0b04a", scale=1.0),
    "erik": dict(skin="fair", age=1, hair="crop", hair_col="8f8a84", hat="beanie", hat_col="3c4650", beard="a7a29b", eyes="4f7387", top="parka", top_col="c98a2c", inner="2c3a4a", bottom_col="39434d", shoes="boot", shoe_col="4a372a", smile=.5, wide=1.12, belly=.022, nose=1.2, scale=1.05),
    "mei": dict(skin="fair", fem=True, hair="bob", hair_col="17141a", eyes="2a1a14", top="coat", top_col="e0ad2e", inner="2f4a40", bottom="skirt", bottom_col="2f4a40", skirt_len=.40, tights="26262c", shoes="boot", shoe_col="2a2422", smile=.6, scale=.95),
    "samira": dict(skin="olive", fem=True, hair="curly", hair_col="20160f", eyes="3a2415", top="coat", top_col="8c2f45", inner="20304a", scarf="35549a", scarf2="d9a441", bottom_col="2a2f3c", shoe_col="2a2422", smile=1.0, earrings="d9a441", lips="b03a3a", scale=.98),
    "elin": dict(skin="pale", fem=True, age=1, hair="braid", hair_col="d0964e", hat="beanie", hat_col="66703c", eyes="4f7d92", top="jacket", top_col="2f3f52", inner="b0442e", bottom_col="6d5a40", shoes="boot", shoe_col="3e5a3a", smile=.7, scale=1.02),
    "ising": dict(skin="tan", fem=True, age=1, hair="bun", hair_col="b9b2aa", brows="8b837b", eyes="2a1a10", top="blouse", top_col="f0c75a", top_col2="d8553a", pattern="floral", short_sleeves=True, bottom="skirt", bottom_col="7a3f3a", skirt_len=.24, shoes="sandal", shoe_col="6b4630", smile=1.0, earrings="f3ead8", wide=1.08, belly=.030, nose=1.15, scale=.88, head=1.18),
    "joaquin": dict(skin="tan", hair="short", hair_col="17120f", eyes="24150c", stubble=True, top="tee", top_col="2f8f9a", top_col2="f3ead8", pattern="bands", bottom="shorts", bottom_col="c2a36a", shoes="sandal", shoe_col="2c2c30", smile=1.0, brow=.5, nose=1.15, scale=.99),
}


# ---------------------------------------------------------------- townspeople

W = dict  # shorthand
TOWN = {
    "porto": [
        W(skin="olive", fem=True, hair="long", hair_col="4a2d1d", top="blouse", top_col="f6efe2", bottom="skirt", bottom_col="d6503f", skirt_len=.36, shoes="sandal", shoe_col="8a5a36", hat="straw", hat_col="d6503f", scale=.97),
        W(skin="olive", hair="short", hair_col="2a1c14", stubble=True, top="shirt", top_col="8fb3cc", short_sleeves=True, bottom_col="d8c7a0", shoe_col="6b4630", scale=1.02),
        W(skin="tan", age=1, hair="crop", hair_col="d8d3ca", tash="d8d3ca", hat="cap", hat_col="54606a", top="knit", top_col="2f4f6d", top_col2="f3ead8", pattern="stripes", bottom_col="4a4a48", belly=.03, wide=1.08, scale=.98),
        W(skin="fair", fem=True, hair="bun", hair_col="8a5a2c", top="blouse", top_col="e8b04a", top_col2="fbf2dc", pattern="floral", short_sleeves=True, bottom="skirt", bottom_col="2f7f7a", skirt_len=.30, shoes="sandal", bag="tote", scale=.95),
        W(skin="deep", hair="crop", hair_col="14100e", top="tee", top_col="f3ead8", top_col2="2f5f86", pattern="stripes", bottom="shorts", bottom_col="37506b", smile=1.0, scale=1.05),
        W(skin="fair", fem=True, age=1, hair="bob", hair_col="b9b2aa", glasses="7a3b30", top="shirt", top_col="b9d2c0", bottom="wide", bottom_col="f0e8d8", shoes="sandal", bag="tote", bag_col="b5643c", scale=.94),
        W(skin="olive", hair="tousled", hair_col="3a2416", top="tee", top_col="d9694f", bottom="shorts", bottom_col="e6d9b8", bag="pack", bag_col="3f7c80", smile=1.0, scale=.98),
    ],
    "tulpen": [
        W(skin="pale", fem=True, hair="pony", hair_col="d9a85c", eyes="4f7d92", top="jacket", top_col="e8b04a", bottom="jeans", bottom_col="4a6480", scale=1.02),
        W(skin="fair", hair="short", hair_col="c28a48", eyes="4f7d92", top="knit", top_col="d9693f", bottom_col="37475a", scale=1.08),
        W(skin="fair", age=1, hair="crop", hair_col="cfc9bf", hat="cap", hat_col="2f3f52", beard="cfc9bf", top="jacket", top_col="2f5f86", bottom_col="6b5a44", belly=.02, scale=1.04),
        W(skin="deep", fem=True, hair="curly", hair_col="1c1410", top="coat", top_col="4d8a72", inner="f3e0c0", bottom_col="33384a", scarf="f0a9b8", smile=1.0, scale=.99),
        W(skin="pale", fem=True, age=1, hair="bun", hair_col="d8d2c8", top="knit", top_col="b04a6a", bottom="skirt", bottom_col="4b4a66", skirt_len=.34, tights="6a6478", glasses="3a4a6a", scale=.95),
        W(skin="olive", hair="tousled", hair_col="2a1c14", top="parka", top_col="5f8a4a", bottom="jeans", bottom_col="2f3d52", bag="pack", bag_col="e0ad2e", scale=1.0),
        W(skin="fair", fem=True, hair="wavy", hair_col="a5562a", eyes="4d6a45", top="jacket", top_col="f0e4cc", scarf="d6503f", bottom="skirt", bottom_col="37506b", skirt_len=.42, tights="d9b48c", scale=1.0),
    ],
    "alpen": [
        W(skin="fair", fem=True, hair="braid", hair_col="b9803e", eyes="4f7d92", top="blouse", top_col="fbf4e6", apron="b03a3a", bottom="skirt", bottom_col="3f5d3a", skirt_len=.34, tights="f0e8da", scale=.99),
        W(skin="fair", age=1, hair="crop", hair_col="a59c90", tash="a59c90", hat="straw", hat_col="3f5d3a", top="shirt", top_col="d6503f", top_col2="f6ecd8", pattern="check", bottom_col="6b5238", shoes="boot", belly=.03, wide=1.06, scale=1.02),
        W(skin="olive", hair="short", hair_col="3a2618", top="jacket", top_col="c9553a", bottom_col="4a4e44", shoes="boot", shoe_col="7a5434", bag="pack", bag_col="4d6a8a", scale=1.05),
        W(skin="pale", fem=True, hair="pony", hair_col="6a4226", top="parka", top_col="3f8a92", bottom_col="5a4a5e", shoes="boot", bag="pack", bag_col="e0a03a", smile=1.0, scale=.98),
        W(skin="fair", fem=True, age=1, hair="bob", hair_col="c9c2b8", top="knit", top_col="f0e6d2", top_col2="b03a3a", pattern="nordic", bottom_col="4a5568", scale=.94),
        W(skin="brown", hair="crop", hair_col="17110d", beard="17110d", top="knit", top_col="4d6a45", bottom_col="6a5a48", shoes="boot", scale=1.03),
        W(skin="pale", hair="tousled", hair_col="d0a45c", top="shirt", top_col="7fa0bc", bottom="shorts", bottom_col="7a5a3a", shoes="boot", smile=1.0, scale=.96),
    ],
    "kasumi": [
        W(skin="fair", fem=True, hair="bun", hair_col="17141a", top="robe", top_col="5a4f8a", top_col2="f0b6c4", pattern="floral", collar2=True, shoes="sandal", shoe_col="b8392b", umbrella="d8432f", scale=.93),
        W(skin="fair", hair="short", hair_col="15131a", top="jacket", top_col="2f3440", inner="f4f1ea", bottom_col="2f3440", shoe_col="1f1c1c", umbrella="33506e", scale=1.0),
        W(skin="tan", age=1, hair="crop", hair_col="b9b4ac", top="shirt", top_col="33506e", apron="24344c", bottom_col="4a4540", shoes="sandal", scale=.94),
        W(skin="fair", fem=True, hair="bob", hair_col="241a1c", top="parka", top_col="e4c23e", bottom="skirt", bottom_col="37475a", skirt_len=.44, tights="2a2a32", shoes="boot", shoe_col="d8432f", scale=.92),
        W(skin="fair", fem=True, hair="long", hair_col="17141a", top="coat", top_col="d9cbb2", bottom_col="3a3540", umbrella="7fa8a0", scale=.95),
        W(skin="fair", hair="tousled", hair_col="2a1f1c", glasses="1f1f24", top="knit", top_col="7a9c8a", bottom="wide", bottom_col="3a3f4a", bag="pack", bag_col="2f3440", scale=.98),
        W(skin="tan", age=1, fem=True, hair="bun", hair_col="d2ccc4", top="jacket", top_col="8a5a78", bottom="wide", bottom_col="5a4f5a", umbrella="4a6da7", scale=.88),
        W(skin="fair", hair="crop", hair_col="17141a", hat="cap", hat_col="b8392b", top="parka", top_col="b8433a", bottom_col="2f3440", bag="pack", bag_col="37475a", smile=1.0, scale=.97),
    ],
    "nordlys": [
        W(skin="pale", fem=True, hair="braid", hair_col="d9b06a", eyes="4f7d92", hat="beanie", hat_col="d6503f", top="parka", top_col="35549a", gloves="d6503f", bottom_col="2f3440", shoes="boot", scarf="f0e6d2", scale=1.0),
        W(skin="fair", hair="crop", hair_col="a5562a", beard="a5562a", hat="beanie", hat_col="37506b", top="knit", top_col="f0e6d2", top_col2="2f4f7d", pattern="nordic", gloves="4a3a30", bottom_col="3d4654", shoes="boot", wide=1.06, scale=1.06),
        W(skin="pale", age=1, fem=True, hair="bob", hair_col="d8d2c8", hat="fur", hat_col="8a3a44", top="parka", top_col="8a3a44", gloves="f0e6d2", bottom_col="3a3a48", shoes="boot", scale=.94),
        W(skin="tan", hair="short", hair_col="15120f", hat="fur", hat_col="4d7a86", top="parka", top_col="4d7a86", gloves="6a4a32", bottom_col="5a4a3a", shoes="boot", scale=.98),
        W(skin="deep", fem=True, hair="none", hair_col="17110d", hat="scarf", hat_col="e0a03a", top="coat", top_col="c9553a", gloves="2f3440", bottom_col="2f3440", shoes="boot", scale=1.0),
        W(skin="fair", age=1, hair="crop", hair_col="b9b2a8", beard="d0cac0", hat="beanie", hat_col="5f7044", top="parka", top_col="d99a2c", gloves="3a4a5a", bottom_col="37475a", shoes="boot", belly=.03, wide=1.1, scale=1.02),
    ],
    "tamrit": [
        W(skin="brown", hair="crop", hair_col="17110d", beard="1f1814", hat="turban", hat_col="35549a", top="robe", top_col="e9ddc4", shoes="sandal", scale=1.03),
        W(skin="tan", fem=True, hair="none", hair_col="2a1c14", hat="scarf", hat_col="d9793a", top="robe", top_col="8c2f45", top_col2="e0b04a", pattern="yoke", shoes="sandal", scale=.97),
        W(skin="deep", hair="crop", hair_col="14100e", hat="turban", hat_col="f3ead8", top="robe", top_col="4a86a8", shoes="sandal", scale=1.06),
        W(skin="olive", fem=True, hair="none", hair_col="2a1c14", hat="scarf", hat_col="2f8a84", top="robe", top_col="e0ad4a", top_col2="8c2f45", pattern="yoke", shoes="sandal", bag="tote", bag_col="b5643c", scale=.95),
        W(skin="brown", age=1, hair="crop", hair_col="d8d2c8", beard="d8d2c8", hat="turban", hat_col="c9553a", top="robe", top_col="a98d6a", shoes="sandal", scale=.98),
        W(skin="olive", hair="short", hair_col="1d1512", top="shirt", top_col="f0e6d2", bottom="wide", bottom_col="6a7a5a", shoes="sandal", hat="straw", hat_col="c9553a", smile=1.0, scale=1.0),
        W(skin="deep", fem=True, hair="none", hair_col="17110d", hat="scarf", hat_col="6a4f8a", top="robe", top_col="35649a", top_col2="f0d9a0", pattern="floral", shoes="sandal", scale=.98),
    ],
    "mayari": [
        W(skin="tan", fem=True, hair="pony", hair_col="17120f", top="tee", top_col="f3ead8", top_col2="d8553a", pattern="bands", bottom="shorts", bottom_col="4a6da7", shoes="sandal", smile=1.0, scale=.92),
        W(skin="brown", age=1, hair="crop", hair_col="cfc9bf", hat="salakot", top="shirt", top_col="c9553a", short_sleeves=True, bottom="shorts", bottom_col="6b5a44", shoes="sandal", scale=.95),
        W(skin="tan", hair="short", hair_col="15110f", top="shirt", top_col="f4ead2", top_col2="d9c08a", bottom_col="3a3f4a", shoe_col="3a2a20", scale=.98),
        W(skin="tan", fem=True, hair="long", hair_col="1d1512", top="blouse", top_col="e8596a", top_col2="fbe6c8", pattern="floral", short_sleeves=True, bottom="skirt", bottom_col="f0d080", skirt_len=.36, shoes="sandal", bag="tote", bag_col="c9a05a", smile=1.0, scale=.92),
        W(skin="brown", hair="tousled", hair_col="17120f", top="tee", top_col="e8b04a", bottom="shorts", bottom_col="2f5f6a", shoes="sandal", smile=1.0, scale=.95),
        W(skin="tan", fem=True, age=1, hair="bun", hair_col="8f8a84", hat="straw", hat_col="2f8a84", top="blouse", top_col="8fc4b0", top_col2="f3ead8", pattern="floral", short_sleeves=True, bottom="skirt", bottom_col="5a4a7a", skirt_len=.28, shoes="sandal", scale=.88),
        W(skin="brown", hair="crop", hair_col="15110f", hat="cap", hat_col="35549a", top="tee", top_col="d8432f", top_col2="f3ead8", pattern="yoke", bottom="jeans", bottom_col="4a6080", bag="pack", bag_col="2f8a84", scale=.97),
    ],
    "vernara": [
        W(skin="olive", fem=True, hair="wavy", hair_col="3a2318", glasses="1f1a18", top="blouse", top_col="fbf4e6", top_col2="2f5f86", pattern="floral", short_sleeves=True, bottom="skirt", bottom_col="2f5f86", skirt_len=.36, shoes="sandal", smile=1.0, scale=.98),
        W(skin="olive", age=1, hair="crop", hair_col="c9c3b8", tash="c9c3b8", hat="cap", hat_col="6a5a44", top="shirt", top_col="f3ead8", apron=None, bottom_col="4a4238", belly=.035, wide=1.06, scale=.96),
        W(skin="fair", hair="short", hair_col="241812", stubble=True, top="shirt", top_col="dfe8ee", bottom_col="33435c", shoe_col="7a4a2c", scale=1.03),
        W(skin="olive", fem=True, age=1, hair="bun", hair_col="b0a89e", top="blouse", top_col="5a4a6a", apron="f0e4cc", bottom="skirt", bottom_col="3a3a44", skirt_len=.30, shoe_col="2f2a28", wide=1.08, belly=.02, scale=.91),
        W(skin="tan", hair="tousled", hair_col="2a1a12", top="tee", top_col="2f4f7d", top_col2="f6efe2", pattern="stripes", bottom="shorts", bottom_col="d8c7a0", shoes="sandal", smile=1.0, scale=1.0),
        W(skin="deep", fem=True, hair="curly", hair_col="1c1410", top="tee", top_col="e8b04a", bottom="wide", bottom_col="f0e6d2", shoes="sandal", hat="straw", hat_col="b03a3a", bag="tote", scale=1.0),
        W(skin="fair", hair="crop", hair_col="b5733a", top="shirt", top_col="a8c4a0", short_sleeves=True, bottom="shorts", bottom_col="7a6a50", bag="pack", bag_col="c9553a", hat="straw", hat_col="4a6da7", scale=1.04),
    ],
}
# Street-food sellers and storekeepers, who stay beside their stalls
VENDORS = {
    "kanor": W(skin="brown", hair="crop", hair_col="2a2420", tash="2a2420", hat="cap", hat_col="f2b93a", top="shirt", top_col="8fc4d8", short_sleeves=True, apron="c8483a", bottom="shorts", bottom_col="4a4a48", shoes="sandal", belly=.03, wide=1.05, scale=.95),
    "nena": W(skin="tan", fem=True, age=1, hair="bun", hair_col="3a302c", top="blouse", top_col="f0a04a", top_col2="fbe6c8", pattern="floral", short_sleeves=True, apron="2f7f7a", bottom="skirt", bottom_col="5a4a6a", skirt_len=.32, shoes="sandal", wide=1.08, belly=.02, smile=1.0, scale=.89),
    "boy": W(skin="brown", hair="tousled", hair_col="17120f", hat="straw", hat_col="8a5ab0", top="tee", top_col="f6f0e0", top_col2="8a5ab0", pattern="stripes", bottom="shorts", bottom_col="35549a", shoes="sandal", smile=1.0, scale=.95),
    "ruben": W(skin="brown", age=1, hair="crop", hair_col="cfc9bf", hat="salakot", top="shirt", top_col="f3ead8", short_sleeves=True, bottom="shorts", bottom_col="7a6a50", shoes="sandal", smile=1.0, scale=.93),
    "fe": W(skin="tan", fem=True, hair="pony", hair_col="1a1412", hat="cap", hat_col="e88bb0", top="tee", top_col="5aa05a", apron="f6e8c8", bottom="shorts", bottom_col="4a6080", shoes="sandal", smile=1.0, scale=.91),
    "jun": W(skin="brown", hair="crop", hair_col="17120f", stubble=True, top="tee", top_col="e0523a", bottom="shorts", bottom_col="6b7a4a", shoes="sandal", scale=.97),
    "puring": W(skin="tan", fem=True, age=1, hair="bob", hair_col="b9b2aa", glasses="7a3b30", top="blouse", top_col="b86a9a", top_col2="fbe6c8", pattern="floral", short_sleeves=True, bottom="skirt", bottom_col="37506b", skirt_len=.30, shoes="sandal", smile=1.0, scale=.88),
    "ben": W(skin="tan", age=1, hair="crop", hair_col="a59c90", glasses="2a2a2e", top="shirt", top_col="6fa8a0", top_col2="f6ecd8", pattern="check", short_sleeves=True, bottom_col="5a5248", shoes="sandal", belly=.035, wide=1.06, scale=.94),
}
# Two neighbours known by name in Mayari
TOWN["mayari"] += [CUSTOMERS.pop("ising"), CUSTOMERS.pop("joaquin")]
