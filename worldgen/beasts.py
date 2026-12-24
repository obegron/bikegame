"""Animals for every postcard, sculpted facing +Z and exported facing -Z.

Rig regions: 0 body, 1 front legs, 2 hind legs, 3 neck and head, 4 tail, 5 wings.
Each builder returns (clay, rig) where rig gives the joints the shader needs.
"""
import math

import numpy as np

from meshkit import R, S, T, hexc
from sculpt import *

DARK = V(.012, .010, .010)


def noise(p, f, seed=0.0):
    a = np.sin(p[:, 0] * f + 1.3 * np.sin(p[:, 1] * f * .7 + seed)) * np.sin(p[:, 1] * f * .9 + seed * 2 + 1.1 * np.sin(p[:, 2] * f * .6))
    return a * np.sin(p[:, 2] * f * .8 + seed * 3 + np.sin(p[:, 0] * f * .5))


def eye(c, x, y, z, r, iris="1c120c"):
    c.add(mirror(ell((x, y, z), r)), r * .36, hexc(iris), .08, (3, 1))
    c.add(mirror(ell((x + r * .62, y + r * .45, z + r * .55), r * .22)), r * .13, V(1, 1, 1), .1, (3, 1))
    lid = lambda n: cut(ell((x, y, z), r * 1.13), half((0, 1, -.15), y + r * .42 - .15 * z))
    return mirror(lid(0))


def quad(s):
    """A four-legged animal. H is the elbow height, zf/zb the leg planes."""
    c = Clay(s.get("q", 1.0))
    H, zf, zb, x = s["H"], s["zf"], s["zb"], s["x"]
    h = s["h"]
    coat, fur = s["coat"], s.get("fur", 0)
    rough = s.get("rough", .82)
    tex = (lambda p: noise(p, s.get("furf", 60)) + .6 * np.sin(p[:, 1] * 40 + p[:, 2] * 60)) if fur else (lambda p: np.zeros(len(p)))
    trunk = join(*[ell(a, b) for a, b in s["trunk"]], k=s.get("k", .20))
    neck = chain(*s["neck"], k=.06)
    n0, n1 = V(*s["neck"][0][0]), V(*s["neck"][0][-1])
    nd_ = n1 - n0
    along = lambda p: ss(.05, .75, (p - n0) @ nd_ / (nd_ @ nd_))
    body = join(trunk, neck, k=s.get("k", .20) * .9)
    f, b = s["front"], s["hind"]
    leg_f = chain([V(x * .70, H * s.get('top', 1.34), zf - .03 * H), V(x * .96, H * .98, zf - .01 * H), V(x, H * .53, zf + .03 * H), V(x, H * .16, zf - .01), V(x, H * .06, zf + .01)], [f[0] * 1.15, f[0] * .92, *f[1:]], k=.03)
    leg_b = chain([V(x * .70, H * s.get('top', 1.34), -zb + .10 * H), V(x * .95, H * 1.02, -zb + .10 * H), V(x, H * .80, -zb + .10 * H), V(x, H * .47, -zb - .13 * H), V(x, H * .16, -zb - .04 * H), V(x, H * .06, -zb - .01)], [b[0] * 1.12, b[0] * .98, *b[1:]], k=.03)
    if fur:
        leg_f, leg_b = leg_f.bumps(tex, fur * .5), leg_b.bumps(tex, fur * .5)
    lw = lambda p: ss(H * 1.25, H * .80, p[:, 1])
    c.add(body.bumps(tex, fur) if fur else body, h, coat, rough, (3, along), True)
    c.add(mirror(leg_f), h * .72, coat, rough, (1, lw), True)
    c.add(mirror(leg_b), h * .72, coat, rough, (2, lw), True)
    if s.get("hoof"):
        r = f[-1] * 1.28
        for z, reg in ((zf + .015, 1), (-zb + .005, 2)):
            foot = cut(join(cap((x, .025, z), (x, H * .085, z - .008), r * 1.12, r * .9)), half((0, 1, 0), 0.0))
            if s.get("cloven"):
                foot = cut(foot, rbox((x, 0, z + r), (.004 + r * .06, .2, r), .002))
            c.add(mirror(foot), h * .45, hexc(s["hoof"]), .45, (reg, 1), True)
    else:
        r = f[-1]
        for z, reg in ((zf + r * .45, 1), (-zb + r * .45, 2)):
            paw = cut(join(ell((x, r * .72, z), (r * 1.15, r * .85, r * 1.55)), *[ell((x + i * r * .55, r * .5, z + r * 1.1), (r * .42, r * .5, r * .55)) for i in (-1, 0, 1)], k=.012), half((0, 1, 0), 0.0))
            c.add(mirror(paw), h * .5, coat, rough, (reg, 1), True)
    return c, dict(hip=H, front=zf, back=zb, neck=[float(n0[1]), float(n0[2])])


def patches(a, b, f, level, seed):
    a, b = hexc(a), hexc(b)

    def fn(p, n):
        q = p * V(1, 1, 1)
        w = ss(level - .05, level + .05, noise(q + (0, 0, seed), f, seed) + .45 * noise(q, f * .5, seed + 2))[:, None]
        return a * (1 - w) + b * w
    return fn


def horse(coat="8a4f2c", mane="2a1a14", sock=True):
    k, m = hexc(coat), hexc(mane)

    def dye(p, n):
        c = np.broadcast_to(k, (len(p), 3)) * (.92 + .16 * ss(.6, 1.6, p[:, 1]))[:, None]
        lo = ss(.55, .28, p[:, 1])[:, None]
        c = c * (1 - lo * .75) + m * lo * .75
        if sock:
            s = (ss(.30, .24, p[:, 1]) * (p[:, 2] < 0))[:, None]
            c = c * (1 - s) + hexc("f0e8da") * s
        muz = ss(1.18, 1.32, p[:, 2])[:, None] * .55
        blaze = (np.exp(-(p[:, 0] / .022) ** 2) * (p[:, 2] > .98) * (n[:, 1] > .1))[:, None]
        c = c * (1 - muz) + m * muz
        return c * (1 - blaze) + hexc("f4ece0") * blaze
    c, rig = quad(dict(H=.86, zf=.46, zb=.55, x=.165, h=.032, coat=dye, rough=.62, hoof="2c2420", k=.25,
                       trunk=[((0, 1.12, .34), (.235, .315, .33)), ((0, 1.10, -.05), (.265, .295, .46)), ((0, 1.17, -.47), (.255, .285, .34)), ((0, 1.36, .20), (.09, .10, .28))],
                       neck=([(0, 1.25, .48), (0, 1.52, .74), (0, 1.75, .90)], [.205, .145, .108]),
                       front=[.115, .064, .046, .052], hind=[.165, .125, .070, .046, .052]))
    head = join(cap((0, 1.80, .93), (0, 1.52, 1.25), .100, .066), ell((0, 1.735, .985), (.080, .100, .105)), ell((0, 1.505, 1.265), (.062, .062, .070)), mirror(ell((.040, 1.70, .98), (.055, .085, .085))), k=.05)
    head = cut(head, mirror(ell((.050, 1.515, 1.315), (.016, .013, .018))), k=.01)
    c.add(head, .016, dye, .6, (3, 1), True)
    c.add(mirror(cut(cap((.055, 1.87, .885), (.075, 2.02, .905), .036, .010), ell((.068, 1.94, .94), (.020, .062, .025)), k=.01)), .010, dye, .7, (3, 1), True)
    c.add(eye(c, .080, 1.735, 1.035, .027), .008, k * .7, .6, (3, 1))
    strand = lambda p: np.sin(p[:, 2] * 90 + p[:, 1] * 60) * .6 + np.sin(p[:, 1] * 150) * .4
    c.add(chain([V(0, 1.90, .96), V(.02, 1.93, .86), V(.05, 1.74, .68), V(.065, 1.52, .50), V(.03, 1.44, .34)], [.030, .055, .075, .070, .03], k=.05).bumps(strand, .009), .018, m, .85, (3, lambda p: ss(.35, .85, p[:, 2])), True)
    c.add(chain([V(0, 1.90, .93), V(0, 1.86, 1.03), V(.01, 1.76, 1.09)], [.032, .030, .008], k=.02).bumps(strand, .005), .011, m, .85, (3, 1))
    c.add(chain([V(0, 1.27, -.78), V(0, 1.16, -.92), V(0, .78, -.95), V(0, .48, -.90)], [.045, .062, .075, .018], k=.05).bumps(strand, .010), .018, m, .85, (4, lambda p: ss(1.25, 1.0, p[:, 1])), True)
    rig.update(tail=[1.25, -.78], graze=1.15, length=2.3)
    return c, rig


def cow(base="f3ece0", spot="4a2c1c", bell=False, buffalo=False):
    if buffalo:
        g = hexc("565254")

        def dye(p, n):
            chev = np.exp(-((p[:, 1] - 1.02 + .5 * np.abs(p[:, 0])) / .035) ** 2) * (p[:, 2] > .45) * .5
            c = g * (.85 + .3 * ss(.5, 1.5, p[:, 1]))[:, None]
            c = c * (1 - chev[:, None]) + hexc("b0a69a") * chev[:, None]
            s = ss(.40, .22, p[:, 1])[:, None] * .5
            return c * (1 - s) + hexc("9a9086") * s
    else:
        pat = patches(base, spot, 6.2, .10, 2.6)

        def dye(p, n):
            c = pat(p, n)
            lo = ss(.45, .30, p[:, 1])[:, None]
            face = (np.exp(-(p[:, 0] / .045) ** 2) * (p[:, 2] > .93))[:, None]
            c = c * (1 - lo) + hexc(base) * lo
            return c * (1 - face) + hexc(base) * face
    fat = 1.10 if buffalo else 1.0
    c, rig = quad(dict(H=.72, zf=.52, zb=.60, x=.185, h=.034, coat=dye, rough=.75 if not buffalo else .62, hoof="2c2622", cloven=True, k=.24,
                       trunk=[((0, .98, .42), (.27 * fat, .36, .32)), ((0, .93, -.08), (.345 * fat, .375, .56)), ((0, 1.03, -.52), (.285 * fat, .315, .32)), ((0, 1.29, -.08), (.09, .075, .66)), ((0, .66, .52), (.09, .14, .16))],
                       neck=([(0, 1.08, .55), (0, 1.16, .80), (0, 1.22, .96)], [.235, .185, .140]),
                       front=[.125, .078, .056, .062], hind=[.185, .140, .078, .056, .062]))
    head = join(cap((0, 1.24, 1.00), (0, 1.03, 1.29), .118, .082), ell((0, 1.02, 1.30), (.092, .076, .072)), ell((0, 1.29, 1.02), (.105, .075, .085)), k=.05)
    head = cut(head, mirror(ell((.046, 1.045, 1.365), (.018, .016, .016))), k=.01)
    muzzle = hexc("caa093") if not buffalo else hexc("3a3436")

    def hd(p, n):
        w = ss(1.24, 1.30, p[:, 2])[:, None] * ss(1.12, 1.06, p[:, 1])[:, None]
        return dye(p, n) * (1 - w) + muzzle * w
    c.add(head, .017, hd, .6, (3, 1), True)
    c.add(mirror(cut(chain([V(.10, 1.27, .99), V(.21, 1.25, .97), V(.285, 1.21, .97)], [.030, .058, .014], k=.03), ell((.21, 1.25, 1.035), (.08, .035, .045)), k=.01)), .012, lambda p, n: dye(p, n) * .8 if buffalo else np.broadcast_to(hexc(spot), (len(p), 3)), .8, (3, 1), True)
    c.add(eye(c, .098, 1.205, 1.105, .027), .008, dye if buffalo else np.asarray(hexc(spot)), .6, (3, 1))
    horn = hexc("4a4442") if buffalo else hexc("e6d8bc")
    if buffalo:
        arc = [V(.08 + .30 * math.sin(a), 1.32 + .05 * math.sin(a * 2), 1.00 - .34 * (1 - math.cos(a))) for a in np.linspace(0, 2.2, 9)]
        c.add(mirror(chain(arc, [.046, .044, .041, .037, .033, .028, .022, .015, .007], k=.01).bumps(lambda p: np.sin(np.hypot(p[:, 0], p[:, 2] - 1) * 140), .0018)), .013, horn, .5, (3, 1), True)
    else:
        c.add(mirror(chain([V(.07, 1.345, 1.00), V(.135, 1.39, 1.00), V(.165, 1.47, 1.02), V(.155, 1.52, 1.04)], [.026, .023, .016, .005], k=.01)), .010, lambda p, n: horn * (1 - .75 * ss(1.44, 1.52, p[:, 1]))[:, None], .45, (3, 1), True)
        c.add(ell((0, .60, -.42), (.155, .115, .165)), .024, hexc("dba89a"), .6, (0, 0), True)
        c.add(mirror(join(*[cap((.055, .53, z), (.06, .455, z), .020, .014) for z in (-.35, -.49)])), .012, hexc("d09a8c"), .6, (0, 0))
    if bell:
        c.add(ring((0, 1.04, .72), .205, .017, 2, (1, 1.12)).moved(T(0, 1.04, .72) @ R("x", -38) @ T(0, -1.04, -.72)), .012, hexc("8c3a2a"), .7, (3, .35), True)
        c.add(join(cap((0, .80, .885), (0, .72, .90), .040, .060), k=.01), .012, hexc("d6a548"), .28, (3, .35), True)
    tuft = hexc(spot) if not buffalo else hexc("2c2828")
    c.add(chain([V(0, 1.27, -.86), V(0, 1.18, -.95), V(0, .70, -.96)], [.030, .024, .015], k=.01), .013, dye, .75, (4, lambda p: ss(1.25, 1.0, p[:, 1])), True)
    c.add(chain([V(0, .72, -.96), V(0, .60, -.965), V(0, .46, -.95)], [.016, .044, .008], k=.02).bumps(lambda p: np.sin(np.arctan2(p[:, 0], p[:, 2] + .96) * 7), .005), .012, tuft, .9, (4, 1), True)
    rig.update(tail=[1.25, -.86], graze=1.05, length=2.4)
    return c, rig


def camel():
    k = hexc("c99a62")
    dye = lambda p, n: k * (.80 + .32 * ss(.5, 2.2, p[:, 1]) - .16 * (noise(p, 16) > .3))[:, None]
    c, rig = quad(dict(H=1.12, zf=.52, zb=.58, x=.175, h=.036, coat=dye, rough=.92, fur=.004, k=.24,
                       trunk=[((0, 1.42, .38), (.235, .34, .32)), ((0, 1.45, -.06), (.285, .335, .50)), ((0, 1.42, -.48), (.215, .27, .30)), ((0, 1.86, -.06), (.150, .235, .265))],
                       neck=([(0, 1.42, .58), (0, 1.36, .92), (0, 1.60, 1.16), (0, 1.94, 1.26)], [.195, .135, .105, .088]),
                       front=[.115, .080, .050, .062], hind=[.150, .115, .070, .050, .062]))
    head = join(cap((0, 2.02, 1.26), (0, 1.95, 1.50), .088, .060), ell((0, 1.935, 1.53), (.062, .058, .058)), ell((0, 2.05, 1.30), (.075, .068, .08)), k=.04)
    head = cut(head, mirror(ell((.036, 1.965, 1.585), (.018, .006, .015))), rbox((0, 1.925, 1.58), (.05, .003, .05), .002), k=.006)
    c.add(head, .015, dye, .85, (3, 1), True)
    c.add(mirror(cap((.066, 2.08, 1.235), (.100, 2.14, 1.215), .026, .010)), .010, dye, .85, (3, 1), True)
    c.add(eye(c, .072, 2.045, 1.36, .019), .008, k * .75, .7, (3, 1))
    c.add(ell((0, 2.10, 1.235), (.060, .045, .070)).bumps(lambda p: noise(p, 130), .010), .012, k * .6, .95, (3, 1))
    # saddle rug and tassels
    cols = [hexc(q) for q in ("b03a34", "e0a93a", "2f6f80", "f0e2c4")]

    def rug(p, n):
        i = np.floor((p[:, 2] + 2) / .070).astype(int) % 6
        o = np.array([cols[0], cols[1], cols[0], cols[2], cols[3], cols[2]])[i]
        d = (np.sin(p[:, 1] * 75) > .4)[:, None] & (i % 2 == 1)[:, None]
        return np.where(d, cols[0], o)
    shell = join(*[ell(a, b) for a, b in [((0, 1.45, -.06), (.285, .335, .50)), ((0, 1.86, -.06), (.150, .235, .265)), ((0, 1.42, .38), (.235, .34, .32))]], k=.24)
    c.add(both(shell.grow(.030), rbox((0, 1.75, -.05), (.5, .42, .30), .02)), .020, rug, .95, (0, 0), True)
    c.add(mirror(join(*[cap((.325, 1.345, -.30 + i * .125), (.332, 1.25, -.30 + i * .125), .016, .022) for i in range(5)])), .012, cols[1], .9, (0, 0))
    c.add(chain([V(0, 1.55, -.72), V(0, 1.40, -.84), V(0, 1.05, -.86)], [.035, .026, .030], k=.02), .015, k * .7, .9, (4, lambda p: ss(1.55, 1.25, p[:, 1])), True)
    rig.update(tail=[1.55, -.72], graze=.35, length=2.6)
    return c, rig


def goat(coat="efe6d6", dark="6b4a34"):
    pat = patches(coat, dark, 7.5, .25, 4.1)
    c, rig = quad(dict(H=.40, zf=.23, zb=.26, x=.085, h=.019, coat=pat, rough=.95, fur=.0035, furf=95, hoof="2f2824", cloven=True, k=.11,
                       trunk=[((0, .54, .18), (.115, .155, .15)), ((0, .53, -.03), (.145, .160, .25)), ((0, .56, -.23), (.125, .145, .15))],
                       neck=([(0, .60, .26), (0, .74, .37), (0, .84, .42)], [.095, .068, .052]),
                       front=[.055, .032, .023, .025], hind=[.080, .058, .032, .023, .025]))
    head = join(cap((0, .87, .43), (0, .80, .575), .056, .036), ell((0, .80, .585), (.036, .032, .032)), k=.02)
    c.add(head, .010, pat, .85, (3, 1), True)
    c.add(mirror(chain([V(.045, .885, .42), V(.10, .865, .42), V(.135, .825, .425)], [.016, .025, .007], k=.01)), .0075, hexc(dark), .9, (3, 1), True)
    c.add(mirror(chain([V(.026, .915, .425), V(.040, .985, .385), V(.055, 1.020, .315), V(.066, 1.005, .250)], [.018, .016, .012, .004], k=.005).bumps(lambda p: np.sin(p[:, 2] * 260 + p[:, 1] * 200), .0014)), .0075, hexc("8c7a62"), .5, (3, 1), True)
    c.add(eye(c, .046, .872, .485, .0135, "c99a3a"), .005, hexc(dark), .7, (3, 1))
    c.add(chain([V(0, .775, .575), V(0, .70, .575), V(0, .65, .56)], [.016, .020, .004], k=.01).bumps(lambda p: noise(p, 160), .003), .0075, hexc(coat) * .9, .95, (3, 1))
    c.add(chain([V(0, .66, -.36), V(0, .73, -.42), V(0, .73, -.46)], [.025, .024, .006], k=.01), .009, hexc(dark), .95, (4, 1), True)
    rig.update(tail=[.66, -.36], graze=1.1, length=1.1)
    return c, rig


def pig(coat="eab0a2", spot=None, level=.12, seed=1.7):
    """Backyard pig: barrel on short legs, floppy ears, busy snout."""
    pat = patches(coat, spot or coat, 7.0, level, seed)

    def dye(p, n):
        lo = ss(.26, .06, p[:, 1])[:, None] * .35
        return pat(p, n) * (1 - lo) + hexc("8a6a52") * lo
    c, rig = quad(dict(H=.30, zf=.25, zb=.31, x=.118, h=.020, coat=dye, rough=.62, hoof="4a3a34", cloven=True, k=.14,
                       trunk=[((0, .455, .21), (.180, .200, .235)), ((0, .430, -.06), (.212, .222, .350)), ((0, .465, -.30), (.190, .200, .210))],
                       neck=([(0, .49, .28), (0, .51, .40), (0, .52, .48)], [.175, .150, .125]),
                       front=[.080, .056, .040, .043], hind=[.115, .084, .054, .040, .043]))
    pink = hexc("e79a90") if spot != "2e2a2c" or coat != "3a3638" else hexc("6a5654")
    head = join(cap((0, .535, .49), (0, .470, .665), .126, .068), mirror(ell((.062, .475, .53), (.066, .072, .085))), k=.05)
    c.add(head, .0125, dye, .62, (3, 1), True)
    snout = cut(ell((0, .458, .728), (.060, .052, .030)), mirror(ell((.021, .462, .760), (.0105, .015, .014))), k=.006)
    c.add(join(snout, cap((0, .468, .66), (0, .460, .715), .062, .052), k=.012), .0085, lambda p, n: pat(p, n) * (1 - ss(.700, .716, p[:, 2])[:, None]) + pink * ss(.700, .716, p[:, 2])[:, None], .45, (3, 1), True)
    c.add(mirror(chain([V(.066, .640, .500), V(.112, .668, .545), V(.128, .625, .610), V(.122, .570, .640)], [.026, .046, .036, .008], k=.02)), .0095, lambda p, n: dye(p, n) * .88, .7, (3, 1), True)
    c.add(eye(c, .080, .565, .612, .0125), .005, dye, .6, (3, 1))
    c.add(cap((-.030, .416, .690), (.030, .416, .690), .008), .006, hexc("6a3f3a"), .7, (3, 1))
    t = np.linspace(0, 1, 13)
    c.add(chain([V(.030 * math.sin(a * 9.4) * min(1, a * 4), .575 + .030 * math.cos(a * 9.4) * min(1, a * 4), -.49 - .085 * a) for a in t], [.013 - .008 * a for a in t], k=.004), .0065, dye, .7, (4, lambda p: ss(-.49, -.53, p[:, 2])), True)
    rig.update(tail=[.575, -.49], graze=.62, length=1.25)
    return c, rig


def small(built, k, coarse=1.5):
    """The young of any animal: the same sculpture, scaled down."""
    c, rig = built
    for i, (shape, h, col, rough, (reg, w), solid) in enumerate(c.pieces):
        c.pieces[i] = (shape.moved(S(k)), h * k * coarse, (lambda p, n, f=col: f(p / k, n)) if callable(col) else col, rough, (reg, (lambda p, f=w: f(p / k)) if callable(w) else w), solid)
    return c, {a: ([q * k for q in b] if isinstance(b, (list, tuple)) else (b if a == "graze" else b * k)) for a, b in rig.items()}


def reindeer():
    k = hexc("8c7058")

    def dye(p, n):
        c = np.broadcast_to(k, (len(p), 3)).copy()
        w = (ss(.45, .75, p[:, 2]) * ss(.75, .95, p[:, 1]))[:, None] * .85
        c = c * (1 - w) + hexc("efe6da") * w
        b = ss(.78, .66, p[:, 1])[:, None] * ss(.60, .68, p[:, 1])[:, None] * .5
        c = c * (1 - b) + hexc("d9ccba") * b
        d = ss(.50, .30, p[:, 1])[:, None] * .5
        return c * (1 - d) + hexc("3a2c24") * d
    c, rig = quad(dict(H=.64, zf=.36, zb=.42, x=.125, h=.027, coat=dye, rough=.95, fur=.004, hoof="2a2420", cloven=True, k=.17,
                       trunk=[((0, .86, .29), (.180, .235, .23)), ((0, .85, -.05), (.215, .235, .38)), ((0, .90, -.38), (.185, .205, .22))],
                       neck=([(0, .94, .42), (0, 1.06, .62), (0, 1.17, .72)], [.155, .120, .090]),
                       front=[.080, .046, .033, .040], hind=[.115, .085, .048, .033, .040]))
    c.add(ell((0, .86, .60), (.075, .17, .10)).bumps(lambda p: np.sin(p[:, 0] * 90 + p[:, 2] * 50), .010), .018, hexc("f3ece2"), .95, (3, .5), True)
    head = join(cap((0, 1.21, .75), (0, 1.10, .97), .078, .050), ell((0, 1.10, .985), (.050, .046, .046)), k=.03)
    c.add(head, .013, lambda p, n: np.where((p[:, 2] > .985)[:, None], hexc("3a2a24"), hexc("8c7058")), .85, (3, 1), True)
    c.add(mirror(cap((.066, 1.255, .72), (.135, 1.285, .69), .026, .009)), .009, k * .8, .9, (3, 1), True)
    c.add(eye(c, .062, 1.215, .835, .020), .0065, k * .6, .7, (3, 1))
    main = [V(.035, 1.28, .73), V(.12, 1.42, .60), V(.24, 1.60, .56), V(.29, 1.80, .66), V(.26, 1.93, .80)]
    ant = join(chain(main, [.022, .020, .018, .015, .008], k=.01), cap(main[1], (.10, 1.44, .82), .014, .007), cap((.10, 1.44, .82), (.05, 1.50, .90), .010, .005), cap(main[3], (.38, 1.92, .60), .013, .005), cap(main[2], (.33, 1.66, .44), .013, .005), k=.015)
    c.add(mirror(ant), .0105, hexc("b59c7c"), .75, (3, 1), True)
    c.add(ring((0, .985, .56), .130, .018, 2, (1, 1.15)).moved(T(0, .985, .56) @ R("x", -45) @ T(0, -.985, -.56)), .012, hexc("c8402f"), .7, (3, .4))
    c.add(ell((0, .95, -.62), (.038, .065, .040)), .012, hexc("f3ece2"), .95, (4, 1), True)
    rig.update(tail=[1.0, -.60], graze=1.0, length=1.7)
    return c, rig


def dog(coat="d9a05a", light="f6ead6", ears="flop"):
    k, l = hexc(coat), hexc(light)

    def dye(p, n):
        w = np.clip(ss(.10, -.55, n[:, 1]) * .9 + ss(.17, .10, p[:, 1]) + (np.exp(-(p[:, 0] / .022) ** 2) * (p[:, 2] > .33)), 0, 1)[:, None]
        return k * (1 - w) + l * w
    c, rig = quad(dict(H=.31, zf=.19, zb=.22, x=.072, h=.0155, coat=dye, rough=.92, fur=.0025, furf=110, k=.09,
                       trunk=[((0, .415, .155), (.098, .130, .125)), ((0, .42, -.02), (.092, .110, .20)), ((0, .425, -.20), (.088, .110, .115))],
                       neck=([(0, .47, .22), (0, .56, .29), (0, .61, .32)], [.082, .068, .062]),
                       front=[.046, .030, .025, .028], hind=[.068, .050, .029, .024, .028]))
    head = join(ell((0, .650, .335), (.078, .075, .083)), cap((0, .630, .39), (0, .618, .475), .044, .030), mirror(ell((.034, .628, .385), (.034, .034, .038))), k=.025)
    c.add(head, .0095, dye, .9, (3, 1), True)
    c.add(ell((0, .637, .500), (.018, .013, .013)), .005, DARK * 2, .2, (3, 1))
    c.add(mirror(chain([V(.001, .603, .497), V(.016, .597, .478), V(.030, .603, .440)], [.0018, .0028, .0012])), .003, DARK * 2, .5, (3, 1))
    if ears == "flop":
        c.add(mirror(chain([V(.055, .705, .325), V(.092, .690, .335), V(.102, .630, .345)], [.020, .026, .017], k=.015)), .0085, k * .7, .92, (3, 1), True)
    else:
        c.add(mirror(cut(cap((.045, .700, .320), (.062, .770, .318), .027, .007), ell((.056, .73, .345), (.014, .032, .012)), k=.005)), .0075, k * .9, .92, (3, 1), True)
    c.add(eye(c, .036, .664, .400, .0165), .0048, k * .6, .8, (3, 1))
    c.add(ring((0, .535, .262), .074, .010, 1, (1, 1.08)).moved(T(0, .535, .262) @ R("x", 38) @ T(0, -.535, -.262)), .0065, hexc("c8402f"), .6, (3, .4))
    curl = [V(0, .49, -.29), V(0, .60, -.35), V(0, .67, -.29), V(0, .64, -.22)] if ears != "flop" else [V(0, .48, -.30), V(0, .56, -.40), V(0, .66, -.44)]
    c.add(chain(curl, [.030, .032, .028, .014][:len(curl)], k=.02).bumps(lambda p: noise(p, 120), .004), .010, dye, .95, (4, lambda p: ss(.47, .56, p[:, 1])), True)
    rig.update(tail=[.49, -.29], graze=.75, length=.9)
    return c, rig


def cat(coat="d98a3e", stripe="a85a24", sit=False):
    k, d = hexc(coat), hexc(stripe)

    def dye(p, n):
        w = (np.sin(p[:, 2] * 95 + np.sin(p[:, 1] * 30) * 1.2) > .45)[:, None] & (n[:, 1] > -.3)[:, None]
        c = np.where(w, d, k)
        l = np.clip(ss(-.1, -.6, n[:, 1]) + ss(.055, .035, p[:, 1]) + (np.hypot(p[:, 0], p[:, 1] - .275) < .026) * (p[:, 2] > .2), 0, 1)[:, None]
        return c * (1 - l) + hexc("f8f0e2") * l
    c, rig = quad(dict(H=.165, zf=.115, zb=.125, x=.040, h=.0092, coat=dye, rough=.9, k=.05,
                       trunk=[((0, .215, .085), (.050, .062, .070)), ((0, .215, -.01), (.054, .060, .115)), ((0, .220, -.12), (.050, .062, .065))],
                       neck=([(0, .240, .125), (0, .275, .165), (0, .295, .180)], [.040, .036, .034]),
                       front=[.024, .0165, .0145, .016], hind=[.038, .027, .0165, .0145, .016]))
    head = join(ell((0, .310, .195), (.050, .045, .046)), mirror(ell((.014, .292, .236), (.017, .013, .014))), mirror(ell((.028, .297, .212), (.023, .021, .024))), k=.015)
    c.add(head, .0062, dye, .88, (3, 1), True)
    c.add(mirror(cut(cap((.029, .340, .190), (.038, .378, .186), .0165, .0035), ell((.034, .355, .204), (.0085, .019, .008)), k=.003)), .0048, k, .88, (3, 1), True)
    c.add(mirror(ell((.021, .314, .2325), (.0098, .0092, .0070))), .0036, hexc("a8b84a"), .1, (3, 1))
    c.add(mirror(ell((.0215, .314, .2380), (.0028, .0075, .0032))), .0022, DARK, .08, (3, 1))
    c.add(ell((0, .3015, .2505), (.0055, .0038, .0035)), .0022, hexc("d98a88"), .4, (3, 1))
    c.add(chain([V(0, .245, -.175), V(0, .29, -.225), V(0, .37, -.235), V(0, .42, -.205)], [.0165, .0155, .0145, .011], k=.01), .0065, dye, .9, (4, lambda p: ss(.24, .30, p[:, 1])), True)
    rig.update(tail=[.245, -.175], graze=.5, length=.5)
    return c, rig


def bird(s):
    c = Clay(1.0)
    dye, k = s["dye"], s.get("k", .06)
    body = join(*[ell(a, b) for a, b in s["body"]], k=k)
    neck = chain(*s["neck"], k=.02)
    n0, n1 = V(*s["neck"][0][0]), V(*s["neck"][0][-1])
    nd_ = n1 - n0
    feather = lambda p: np.abs(np.sin(p[:, 2] * s["ff"])) * np.abs(np.sin(p[:, 1] * s["ff"] * .8 + p[:, 2] * s["ff"] * .4))
    c.add(join(body, neck, k=k), s["h"], dye, .85, (3, lambda p: ss(.02, .7, (p - n0) @ nd_ / (nd_ @ nd_))), True)
    c.add(mirror(both(ell(*s["wing"]), half((-1, 0, 0), -.01))).bumps(feather, s["h"] * .45), s["h"] * .72, s["wingc"], .85, (5, 0), True)
    x, z, H = s["leg"]
    leg = join(cap((x, H, z), (x, .02, z + .01), s["lr"] * 1.4, s["lr"]), *[cap((x, .010, z + .01), (x + math.sin(a) * s["toe"], .006, z + .01 + math.cos(a) * s["toe"]), s["lr"], s["lr"] * .7) for a in (-.6, 0, .6, math.pi)], k=.004)
    if s.get("web"):
        leg = join(leg, both(ell((x, .004, z + .035), (.045, .006, .045)), half((0, 0, -1), -(z + .005))), k=.004)
    c.add(mirror(leg), s["lr"] * .8, hexc(s["legc"]), .6, (1, lambda p: ss(H, H * .7, p[:, 1])), True)
    return c, dict(hip=H, front=z, back=z, neck=[float(n0[1]), float(n0[2])])


def goose():
    def dye(p, n):
        c = np.broadcast_to(hexc("f7f3ea"), (len(p), 3)).copy()
        return c * (.9 + .1 * ss(-.5, .3, n[:, 1]))[:, None]
    c, rig = bird(dict(dye=dye, h=.013, ff=48, body=[((0, .285, .02), (.112, .108, .185)), ((0, .315, -.17), (.068, .060, .11)), ((0, .270, .12), (.092, .092, .10))],
                       neck=([(0, .33, .15), (0, .47, .225), (0, .62, .215), (0, .665, .245)], [.062, .036, .029, .034]), wing=((.085, .310, -.035), (.042, .080, .185)),
                       wingc=lambda p, n: hexc("dcd8d0") * (1 - .35 * ss(-.08, -.2, p[:, 2]))[:, None], leg=(.050, .015, .20), lr=.0095, toe=.055, web=True, legc="e08a2c"))
    c.add(join(ell((0, .675, .262), (.036, .037, .046)), k=.01), .0070, dye, .85, (3, 1), True)
    c.add(join(cap((0, .668, .295), (0, .652, .362), .0195, .0105), ell((0, .684, .298), (.013, .012, .014)), k=.012), .0055, hexc("e8912c"), .4, (3, 1), True)
    c.add(mirror(ell((.031, .686, .276), .0068)), .003, DARK, .08, (3, 1))
    rig.update(tail=[.33, -.22], graze=1.35, length=.6)
    return c, rig


def rooster(hen=False, chick=False, coat=None):
    body, neckc, tailc = (hexc("b5642e"), hexc("d9943e"), hexc("2f5a4c")) if not hen else (hexc("f0e6d2"), hexc("e0c48e"), hexc("c9a878"))
    if coat:
        body, neckc, tailc = (hexc(q) for q in coat)

    def dye(p, n):
        w = ss(.25, .34, p[:, 1])[:, None] * ss(.0, .06, p[:, 2])[:, None]
        w2 = ss(.20, .16, p[:, 1])[:, None] * (0 if hen else .7)
        return (body * (1 - w) + neckc * w) * (1 - w2) + hexc("2a2224") * w2
    c, rig = bird(dict(dye=dye, h=.0090, ff=75, k=.05, body=[((0, .205, .015), (.068, .070, .100)), ((0, .190, .055), (.058, .062, .060))],
                       neck=([(0, .245, .075), (0, .315, .105), (0, .365, .112)], [.046, .030, .023]), wing=((.052, .215, -.015), (.026, .048, .085)),
                       wingc=lambda p, n: body * .75, leg=(.032, .012, .13), lr=.0055, toe=.032, legc="dba43c"))
    c.add(ell((0, .378, .120), (.0235, .0245, .0270)), .0048, neckc, .85, (3, 1), True)
    c.add(cap((0, .374, .143), (0, .368, .170), .0085, .0025), .0034, hexc("e2b04a"), .4, (3, 1))
    red = hexc("cf3328")
    s = .6 if hen else 1.0
    if not chick:
        c.add(join(*[ell((0, .402 + .008 * s * (1 - abs(i - 1.5) / 1.5), .146 - i * .015), (.0045, .0145 * s, .0100)) for i in range(4)], k=.006), .0038, red, .55, (3, 1))
    if not chick:
        c.add(mirror(ell((.007, .347, .142), (.0060, .0145 * s, .0080))), .0036, red, .55, (3, 1))
    c.add(mirror(ell((.0205, .383, .130), .0046)), .002, DARK, .08, (3, 1))
    if hen:
        c.add(ell((0, .245, -.095), (.022, .045, .045)), .008, tailc, .9, (4, 1), True)
    else:
        plume = [chain([V(0, .225, -.07), V(o * .6, .325 + .02 * i, -.115 - .012 * i), V(o, .345 + .015 * i, -.180 - .012 * i), V(o * 1.1, .255 + .015 * i, -.235 - .010 * i)], [.013, .015, .013, .004], k=.01) for i, o in enumerate((-.022, .020, -.008, .010, 0))]
        c.add(join(*plume, k=.006), .0070, lambda p, n: tailc * (.7 + .6 * (np.sin(p[:, 1] * 60) * .5 + .5))[:, None], .35, (4, 1), True)
    rig.update(tail=[.23, -.07], graze=1.5, length=.35)
    return c, rig


BEASTS = {
    "horse": (horse, {}), "horse_grey": (horse, dict(coat="b9b4ac", mane="55504e", sock=False)), "cow": (cow, {}), "cow_alp": (cow, dict(base="cda77e", spot="9a6b44", bell=True)),
    "cow_black": (cow, dict(base="f3efe8", spot="1f1c1c")), "carabao": (cow, dict(buffalo=True)), "camel": (camel, {}), "goat": (goat, {}), "goat_brown": (goat, dict(coat="7a563a", dark="2f221a")),
    "reindeer": (reindeer, {}), "dog": (dog, {}), "dog_shiba": (dog, dict(coat="c87a3a", ears="up")), "dog_grey": (dog, dict(coat="5a5c62", light="f0ece4", ears="up")),
    "cat": (cat, {}), "cat_grey": (cat, dict(coat="8a8a8e", stripe="56565c")), "goose": (goose, {}), "rooster": (rooster, {}), "hen": (rooster, dict(hen=True)),
    "hen_red": (rooster, dict(hen=True, coat=("a8562c", "c87a3a", "5a3020"))), "hen_black": (rooster, dict(hen=True, coat=("3a3438", "6a4a34", "242024"))), "rooster_white": (rooster, dict(coat=("ece2cc", "e8b85a", "2a3a44"))),
    "chick": (lambda: small(rooster(hen=True, chick=True, coat=("f6d668", "f8de7c", "ecc452")), .46, 1.7), {}),
    "pig": (pig, {}), "pig_spot": (pig, dict(spot="3c3432")), "pig_black": (pig, dict(coat="3a3638", spot="2e2a2c")),
    "piglet": (lambda: small(pig(), .42), {}), "piglet_spot": (lambda: small(pig(spot="3c3432", seed=3.1), .42), {}),
}
