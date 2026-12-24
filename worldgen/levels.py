"""The eight postcards. Each level is data: ground shape, roads, planting and mood.

Coordinates are Godot metres: +X east, +Z south, 512 x 512 m centred on the origin.
"""
import numpy as np


# ------------------------------------------------------------ analytic noise
def _hash(ix, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263 + seed * 982451653) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def value(x, z, s, seed=0):
    x, z = np.asarray(x, float) / s, np.asarray(z, float) / s
    ix, iz = np.floor(x), np.floor(z)
    fx, fz = x - ix, z - iz
    fx, fz = fx ** 3 * (fx * (fx * 6 - 15) + 10), fz ** 3 * (fz * (fz * 6 - 15) + 10)
    a, b, c, d = (_hash(ix + i, iz + j, seed) for j in (0, 1) for i in (0, 1))
    return (a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz


def fbm(x, z, s, seed=0, octaves=4):
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        out = out + amp * value(x, z, s / 2 ** o, seed + o * 17)
        tot += amp
        amp *= 0.5
    return out / tot


def ridged(x, z, s, seed=0, octaves=5):
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        out = out + amp * (1 - np.abs(value(x, z, s / 2 ** o, seed + o * 31) * 2 - 1)) ** 2
        tot += amp
        amp *= 0.5
    return out / tot


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def road(pts, w=5.6, walk=2.0, town=True, lots=None, lamps=None, bridge=False, arch=0.0, bunting=False, trees=None, props=0.0, wall=True):
    return dict(pts=pts, w=w, walk=walk if town else 0.0, town=town, lots=lots, lamps=town if lamps is None else lamps,
                bridge=bridge, arch=arch, bunting=bunting, trees=trees, props=props, wall=wall)


def lots(kinds, gap=(0.0, 0.5), setback=0.0, sides="LR", a=0.0, b=1.0, skip=0.0):
    return dict(kinds=kinds, gap=gap, setback=setback, sides=sides, a=a, b=b, skip=skip)


def H(n, k="house"):
    return [f"{k}_{i}" for i in range(n)]


LEVELS = {}

# ============================================================== Porto Limone

def porto_coast(x):
    return 118 + 9 * np.sin(x / 61.0) + 26 * ss(110, 240, np.abs(x)) * np.sin(x / 38.0) - 14 * ss(80, 0, np.abs(x))


def porto_ground(x, z):
    zc = porto_coast(x)
    t = zc - z
    land = 1.9 + 0.035 * np.clip(t, 0, 60) + 0.135 * np.clip(t - 62, 0, 400) + (fbm(x, z, 90, 3) - .5) * ss(60, 200, t) * 22
    land += 30 * np.exp(-(((x + 205) / 48) ** 2 + ((z - 38) / 44) ** 2))
    land += ss(200, 700, t) * ridged(x, z, 900, 5) * 210
    harbour = (np.abs(x) < 88)
    beach = np.where(harbour, ss(-1.2, 0.2, t - 1.2), ss(-26, 9, t))
    sea = -7 + 0 * x
    out = sea + (land - sea) * beach
    for cx, cz, r, hh in ((520, 620, 230, 120), (-760, 900, 300, 190), (1500, 1300, 420, 260), (-1700, 700, 500, 300)):
        d = np.hypot(x - cx, (z - cz) * 1.4)
        out = np.maximum(out, -7 + (hh + 7) * ss(r, r * .1, d) * (.55 + .6 * ridged(x, z, 260, 9)))
    return out


LEVELS["porto"] = dict(
    title="Porto Limone", tagline="Lemon groves and late sun above a harbour full of sails", kit="porto", seed=11,
    ground=porto_ground, water=0.0, start=("promenade", 0.40), hour=17.0, grade=0.105, retaining=True,
    nodes=dict(A=(-186, 82), Q1=(-84, 88), Q2=(4, 87), Q3=(86, 86), E=(188, 62), W2=(-126, 40), M1=(-38, 44), M2=(44, 42), E2=(126, 30),
               U1=(-96, -4), U2=(-8, -10), U3=(86, -18), C1=(44, -128), C2=(-62, -122)),
    roads=dict(
        promenade=road(["A", (-136, 90), "Q1", (-40, 86), "Q2", (46, 88), "Q3", (140, 80), "E"], 6.4, 2.6, lots=lots(H(6), sides="L", a=.12, b=.88), bunting=False, props=.7, trees="palm"),
        market=road(["W2", (-84, 46), "M1", (2, 40), "M2", (86, 40), "E2"], 5.6, 2.2, lots=lots(H(6)), bunting=True, props=.8),
        upper=road(["U1", (-52, -12), "U2", (38, -8), "U3"], 5.2, 1.9, lots=lots(H(6)), bunting=True, props=.6),
        steps_w=road(["Q1", (-80, 68), "M1"], 5, 1.8, lots=lots(H(6))), steps_e=road(["Q3", (76, 64), "M2"], 5, 1.8, lots=lots(H(6))),
        via_mare=road(["Q2", (2, 64), (2, 40)], 4.8, 1.8, lots=lots(H(6))),
        climb=road([(2, 40), (44, 12), "U3"], 5, 1.7, lots=lots(H(6), skip=.2)), west_rise=road(["W2", (-162, 22), (-140, -6), "U1"], 5, 1.6, lots=lots(H(6), gap=(1, 5), skip=.3)),
        cape=road(["A", (-214, 60), (-196, 30), (-162, 22)], 4.6, 0, town=False),
        corniche=road(["U3", (134, -44), (164, -96), (112, -146), "C1"], 5.4, 1.2, lots=lots(["house_1", "house_4", "house_5"], gap=(8, 22), setback=2, skip=.2), trees="cypress"),
        ridge=road(["C1", (-10, -118), "C2", (-134, -134), (-186, -84), (-150, -34), "U1"], 5, 0, town=False, lots=lots(["house_1", "house_4", "house_5"], gap=(14, 30), setback=3)),
        grove=road(["C1", (12, -84), (24, -52), "U2"], 3.8, 0, town=False), east_rise=road(["E", (170, 34), "E2"], 5, 1.6, lots=lots(H(6), gap=(1, 4))),
        belvedere=road(["E2", (124, 2), "U3"], 5, 1.6, lots=lots(H(6), gap=(0, 3))),
    ),
    quays=[dict(pts=[(-88, 0), (88, 0)], coast=porto_coast, top=2.0)],
    landmarks=[("porto/church", -208, 34, 200, 0), ("props/fountain", 26, 98, 0, 0)],
    boats=[("porto/sailboat", 3, 26, 34, 150), ("props/rowboat", 4, 22, 9, 40)],
    pickups=[("Forno Limone", "market", .30, "L", "shop_0"), ("Gelateria Sole", "promenade", .52, "L", "shop_1"), ("Trattoria Vela", "promenade", .33, "L", "shop_2"),
             ("Mercato Alto", "upper", .45, "R", "shop_0"), ("Caffè Corniche", "belvedere", .4, "R", "shop_1"), ("Bottega Olio", "market", .72, "R", "shop_2")],
    dropoffs=[("Harbour Steps", "steps_w", .5, "L"), ("Villa Cipresso", "corniche", .5, "R"), ("Church on the Cape", "cape", .62, "L"), ("Lemon Terraces", "grove", .5, "R"), ("Ridge House", "ridge", .35, "R"),
              ("East Beach", "promenade", .95, "R"), ("Upper Town", "upper", .8, "L"), ("Old Customs House", "promenade", .2, "L"), ("Belvedere", "ridge", .06, "R"), ("Market Square", "market", .5, "L")],
    loops=[["promenade", "east_rise", "belvedere", "-upper", "-west_rise", "-cape"], ["market", "belvedere", "-climb", "via_mare_x"]],
    walls=["#f3dfc0", "#f0c79a", "#e8a27a", "#f4e9d2", "#e9b8a0", "#f2d38c", "#dcae8e", "#f7efe0"],
    scatter=[dict(kind="animal:horse", n=4, e=(4, 26), where=lambda x, z, h, s, e, n: (h > 6) * (s < .3) * (z < 0) * .02, space=7, scale=(1, 1)), dict(kind="olive", n=520, e=(3, 200), where=lambda x, z, h, s, e, n: (z < 25) * (s < .5) * (n > .42) * .9, space=5.2, scale=(.8, 1.25)),
             dict(kind="cypress", n=230, e=(2.5, 90), where=lambda x, z, h, s, e, n: (h > 3) * (n > .5) * .7, space=4.5, scale=(.75, 1.2)),
             dict(kind="stonepine", n=130, e=(5, 200), where=lambda x, z, h, s, e, n: (h > 3) * (s < .6) * .6, space=9, scale=(.85, 1.25)),
             dict(kind="palm", n=60, e=(3, 60), where=lambda x, z, h, s, e, n: (h > 1.6) * (h < 6) * 1.0, space=7, scale=(.8, 1.15)),
             dict(kind="flowerbush", n=700, e=(.8, 26), where=lambda x, z, h, s, e, n: (h > 1.8) * .8, space=1.8, scale=(.7, 1.3)),
             dict(kind="bush", n=900, e=(.8, 200), where=lambda x, z, h, s, e, n: (h > 2.4) * (n > .35), space=2.2, scale=(.7, 1.5)),
             dict(kind="rock", n=260, e=(3, 200), where=lambda x, z, h, s, e, n: ((s > .3) | (h < 1.4)) * (h > -1.5), space=3, scale=(.5, 2.2))],
    theme=dict(
        grass=["#8fa548", "#c0b45c", "#5f8a3e"], road="cobble", walk="slabs", road_tint="#b9a48a", walk_tint="#dcc7a4", path_tint="#cdaa78", rock_tint="#b79c80", sand_tint="#ecd2a0",
        mats=dict(roof="#c8683f", wood="#7a5a40", trim="#f6ecd8", stone="#c9b08e", accents=["#3f7a63", "#3b6f96", "#8a4a35"]),
        leaves=dict(olive=["#a9b878", "#4d6a4e"], cypress=["#5f8a48", "#1d4030"], stonepine=["#7fa04a", "#274a34"], palm=["#8fb04c", "#2f5a34"], bush=["#93ae4e", "#33593a"], flowerbush=["#8aa84c", "#33593a"]),
        blooms=["#e0439a", "#f4e3ee"], water=["#4cc4bd", "#0f5f86"], chop=.8, wild=["#fbf0c8", "#e8503f"],
        sun_az=248, sun_max=62, warmth=.5, haze="#f2d2ac", clouds=.34, particles="", ambience="sea"),
)

# ================================================================= Tulpendam

def tulpen_ground(x, z):
    d = np.maximum(np.abs(x), np.abs(z))
    h = 1.5 + (fbm(x, z, 70, 4) - .5) * .9 * ss(30, 110, np.hypot(x, z * .8))
    lake = np.hypot((x - 60) / 74, (z - 95) / 24)
    h = np.where(lake < 1.25, h + (-2.6 - h) * ss(1.18, .8, lake), h)
    h += ss(500, 1400, np.hypot(x, z)) * fbm(x, z, 500, 8) * 26
    river = np.abs(z + 330 + 40 * np.sin(x / 260))
    return np.where(river < 60, h + (-2.5 - h) * ss(55, 35, river), h)


LEVELS["tulpen"] = dict(
    title="Tulpendam", tagline="Canal houses, bridges and a sea of tulips", kit="tulpen", seed=23,
    ground=tulpen_ground, water=0.0, start=("quay_s", 0.36), hour=7.6, grade=0.13, retaining=False,
    nodes=dict(SW=(-202, 14), S1=(-62, 14), S0=(0, 14), S2=(52, 14), SE=(202, 14), NW=(-202, -14), N1=(-62, -14), NA=(-14, -14), NB=(14, -14), N2=(52, -14), NE=(202, -14),
               A1=(-14, -86), B1=(14, -86), A2=(-14, -160), B2=(14, -160), C=(0, 160)),
    roads=dict(
        quay_s=road(["SW", (-130, 14), "S1", (-30, 14), "S0", (26, 14), "S2", (128, 14), "SE"], 4.8, 1.9, lots=lots(H(6), sides="R", a=.20, b=.76, gap=(0, .12)), trees="canal", props=.5),
        quay_nw=road(["NW", (-130, -14), "N1", (-38, -14), "NA"], 4.8, 1.9, lots=lots(H(6), sides="L", a=.42, gap=(0, .12)), trees="canal", props=.5), quay_ne=road(["NB", (34, -14), "N2", (128, -14), "NE"], 4.8, 1.9, lots=lots(H(6), sides="L", b=.55, gap=(0, .12)), trees="canal", props=.5),
        gracht_w=road(["NA", (-14, -50), "A1", (-14, -122), "A2"], 4.6, 1.9, lots=lots(H(6), sides="L", b=.72, gap=(0, .12)), trees="canal", props=.5), gracht_e=road(["NB", (14, -50), "B1", (14, -122), "B2"], 4.6, 1.9, lots=lots(H(6), sides="R", b=.72, gap=(0, .12)), trees="canal", props=.5),
        br_mid=road(["NA", "NB"], 4.8, 1.2, bridge=True, arch=1.3), br_w=road(["N1", "S1"], 4.8, 1.2, bridge=True, arch=1.5), br_e=road(["N2", "S2"], 4.8, 1.2, bridge=True, arch=1.5),
        br_a=road(["A1", "B1"], 4.6, 1.2, bridge=True, arch=1.4), br_b=road(["A2", "B2"], 4.4, 1.0, bridge=True, arch=1.3), br_ww=road(["NW", "SW"], 4.6, 1.0, bridge=True, arch=1.2), br_ee=road(["NE", "SE"], 4.6, 1.0, bridge=True, arch=1.2),
        kerkstraat=road(["S0", (6, 44), (-8, 84), (4, 124), "C"], 5, 2.0, lots=lots(H(6), b=.50, gap=(0, .3)), bunting=True, props=.7, trees="linden"),
        west_fields=road(["A2", (-60, -192), (-146, -184), (-204, -116), "NW"], 4.4, 0, town=False, trees="poplar"), east_fields=road(["B2", (78, -194), (166, -172), (212, -104), "NE"], 4.4, 0, town=False, trees="poplar"),
        polder_w=road(["SW", (-196, 80), (-120, 148), (-56, 166), "C"], 4.4, 0, town=False, trees="poplar", lots=lots(["house_2", "house_5"], gap=(26, 44), setback=5, skip=.2)),
        polder_e=road(["C", (70, 168), (146, 146), (200, 82), "SE"], 4.4, 0, town=False, trees="poplar", lots=lots(["house_2", "house_5"], gap=(26, 44), setback=5, skip=.2)),
        middle=road([(-204, -116), (-120, -96), (-62, -60), "N1"], 4.2, 0, town=False), middle_e=road([(212, -104), (128, -84), (70, -58), "N2"], 4.2, 0, town=False),
    ),
    canals=[dict(pts=[(-300, 0), (300, 0)], w=5.4, top=1.5, quay=(-120, 120)), dict(pts=[(0, -5), (0, -300)], w=5.2, top=1.5, quay=(-135, 0))],
    landmarks=[("tulpen/windmill", -112, -140, 150, 0), ("tulpen/windmill", 118, -132, 200, 0), ("tulpen/windmill", 152, 66, 250, 0), ("tulpen/windmill", -140, 78, 60, 0), ("alpen/church", -46, 52, 90, 0), ("tulpen/barn_0", -168, -150, 30, 0), ("tulpen/barn_1", 176, 130, 130, 0)],
    boats=[("tulpen/narrowboat", 3, 15, 1.9, 1.9), ("props/rowboat", 4, 18, 1.2, 1.4)],
    pickups=[("Bakkerij Zon", "quay_s", .47, "R", "shop_0"), ("Kaashuis", "quay_nw", .82, "L", "shop_1"), ("Café de Brug", "quay_ne", .2, "L", "shop_2"), ("Stroopwafel & Co", "kerkstraat", .16, "L", "shop_0"),
             ("Bloemenmarkt", "gracht_e", .36, "R", "shop_1"), ("Pannenkoekenhuis", "quay_s", .66, "R", "shop_2")],
    dropoffs=[("North Mill", "west_fields", .42, "L"), ("East Mill", "east_fields", .45, "R"), ("Tulip Fields", "middle", .5, "R"), ("Polder Farm", "polder_e", .45, "R"), ("Lakeside", "polder_e", .22, "L"), ("Gracht 12", "gracht_w", .3, "L"),
              ("Gracht 40", "gracht_e", .62, "R"), ("Church Green", "kerkstraat", .42, "R"), ("West Lock", "quay_s", .06, "R"), ("Orchard Dike", "polder_w", .5, "L")],
    loops=[["quay_s", "-br_ee", "-quay_ne", "-br_mid", "-quay_nw", "br_ww"], ["polder_w", "polder_e", "-quay_s"]],
    walls=["#94583f", "#7c4a3c", "#a86c50", "#a8876a", "#8a6252", "#cdbda4", "#6d4c40"],
    fields=[(-190, -178, -76, -104), (-70, -180, -28, -104), (30, -182, 92, -104), (92, -160, 196, -112), (-186, -92, -122, -28), (-104, -52, -78, -26), (-176, 30, -96, 66), (108, 28, 186, 58), (-100, 88, -20, 144), (20, 126, 110, 152), (80, -46, 178, -26)],
    scatter=[dict(kind="animal:cow", n=12, e=(4, 26), where=lambda x, z, h, s, e, n: (h > 1) * (np.abs(x) > 60) * (z > 40) * .02, space=7, scale=(1, 1)), dict(kind="animal:goose", n=14, e=(4, 26), where=lambda x, z, h, s, e, n: (h > .8) * (np.hypot((x - 60) / 74, (z - 95) / 24) < 1.7) * .02, space=3, scale=(1, 1)), dict(kind="animal:horse", n=4, e=(4, 26), where=lambda x, z, h, s, e, n: (h > 1) * (z < -60) * .02, space=7, scale=(1, 1)), dict(kind="willow", n=60, e=(3, 60), where=lambda x, z, h, s, e, n: (h < 1.35) * (h > .5), space=8, scale=(.8, 1.1)),
             dict(kind="round", n=130, e=(5, 80), where=lambda x, z, h, s, e, n: (h > 1.0) * (n > .52), space=6, scale=(.8, 1.2)), dict(kind="oak", n=90, e=(8, 200), where=lambda x, z, h, s, e, n: (h > 1.0) * (n > .55), space=10, scale=(.8, 1.2)),
             dict(kind="bush", n=420, e=(1.5, 60), where=lambda x, z, h, s, e, n: (h > .8) * (n > .45), space=2.4, scale=(.6, 1.2)), dict(kind="flowerbush", n=160, e=(1, 16), where=lambda x, z, h, s, e, n: (h > 1) * 1.0, space=2.4, scale=(.6, 1.0)),
             dict(kind="haybale", n=30, e=(6, 60), where=lambda x, z, h, s, e, n: (h > 1) * (n < .45), space=8, scale=(.9, 1.1))],
    theme=dict(
        grass=["#7fae48", "#a9c456", "#4c8a42"], road="brick", brick_walls=True, mist=.0045, road_tint="#9a7464", walk="slabs", walk_tint="#c4b8a6", path_tint="#b9a07c", rock_tint="#a39a8c", sand_tint="#d9c79c",
        mats=dict(roof="#a3523c", wood="#5a4638", trim="#f5f1e6", stone="#b5aa9a", thatch="#a98d5e", accents=["#24564a", "#2b4468", "#7c2b2b"]),
        leaves=dict(oak=["#93b84c", "#2f5f3a"], round=["#a2c455", "#386a3c"], willow=["#b0c464", "#4c7a44"], bush=["#8cb44c", "#2f5f3a"], flowerbush=["#8cb44c", "#2f5f3a"], birch=["#a8c858", "#40703c"]),
        blooms=["#f27fa0", "#ffffff"], field=["#e23a44", "#f9c22e", "#f07fae", "#8a4bb0"], water=["#6f9c8c", "#28525a"], chop=.22, wild=["#fff7dc", "#f4b62e"],
        sun_az=95, sun_max=48, warmth=.25, haze="#f4dccb", clouds=.52, particles="", ambience="birds"),
)

# ================================================================ Hinterberg

def alpen_ground(x, z):
    lake = np.hypot((x - 34) / 98, (z - 74) / 56) + (fbm(x, z, 60, 2) - .5) * .28
    d = np.hypot(x - 20, z - 40)
    h = 2.2 + 9 * ss(1.0, 1.9, lake) + (fbm(x, z, 110, 6) - .5) * 26 * ss(1.1, 2.4, lake) + .055 * np.clip(d - 110, 0, 200)
    h += np.clip(-z - 40, 0, 220) * .09
    far = np.hypot(x, z)
    peaks = ridged(x, z, 1150, 12, 6) ** 1.5
    h += ss(250, 1500, far) * (120 + 820 * peaks) * (1 - .55 * ss(.75, 1, z / np.maximum(far, 1)))
    h = np.where(lake < 1.06, h + (-9 - h) * ss(1.05, .55, lake), h)
    out = np.abs(x - (34 + (z - 110) * .10 + 9 * np.sin(z / 30)))
    river = (z > 90) * ss(12, 5, out)
    return h + (-2.4 - h) * river * ss(90, 115, z) if True else h


LEVELS["alpen"] = dict(
    title="Hinterberg", tagline="Golden larches and a lake full of mountains", kit="alpen", seed=37,
    ground=alpen_ground, water=0.0, start=("lakeside", 0.18), hour=9.4, grade=0.10, retaining=False,
    nodes=dict(L1=(-84, 66), T1=(-78, 4), T2=(-14, -10), T3=(56, -14), L2=(146, 14), L3=(172, 76), L4=(122, 146), R1=(56, 156), R2=(20, 158), L5=(-56, 138), K1=(-44, -64), K2=(24, -74), F1=(-152, -34)),
    roads=dict(
        lakeside=road(["L1", (-88, 34), "T1", (-46, -8), "T2", (20, -14), "T3", (104, -6), "L2"], 5.6, 2.0, lots=lots(H(5), a=.16, b=.86, gap=(.8, 3.5), setback=.6), bunting=True, props=.7),
        dorfgasse=road(["T1", (-66, -34), "K1", (-12, -78), "K2", (48, -44), "T3"], 5, 1.7, lots=lots(H(5), gap=(1, 4), setback=.6), bunting=True, props=.6), kirchweg=road(["T2", (-18, -40), "K1"], 4.6, 1.5, lots=lots(H(5), gap=(1, 4), setback=.5), props=.4),
        shore_e=road(["L2", (170, 40), "L3", (160, 118), "L4", (88, 158), "R1"], 5, 0, town=False, lots=lots(H(5), gap=(24, 46), setback=5, skip=.2)), br=road(["R1", "R2"], 4.6, .9, bridge=True, arch=.9),
        shore_w=road(["R2", (-18, 158), "L5", (-88, 104), "L1"], 5, 0, town=False, lots=lots(H(5), gap=(24, 46), setback=5, skip=.2)),
        alp=road(["K2", (36, -128), (104, -172), (178, -140), (196, -60), "L2"], 4.6, 0, town=False, lots=lots(["house_1", "house_3", "barn_0"], gap=(30, 50), setback=5)), forest=road(["T1", (-120, -8), "F1", (-204, 34), (-176, 112), "L5"], 4.6, 0, town=False),
        saddle=road(["K1", (-92, -118), (-156, -110), "F1"], 4.4, 0, town=False, lots=lots(["house_1", "barn_0"], gap=(34, 50), setback=5)), ridge=road([(36, -128), (-30, -160), (-92, -118)], 4.2, 0, town=False)),
    landmarks=[("alpen/church", -58, -92, 160, 0), ("props/well", -30, 8, 0, 0)],
    boats=[("props/rowboat", 4, 0, 0, 0)], boat_at=[(-52, 62), (-48, 70), (96, 22), (102, 26), (60, 130), (124, 96)],
    pickups=[("Bäckerei Edel", "lakeside", .42, "L", "shop_0"), ("Käserei Alm", "dorfgasse", .42, "L", "shop_1"), ("Gasthof Hirsch", "lakeside", .60, "R", "shop_2"), ("Konditorei Rosl", "kirchweg", .5, "R", "shop_0"), ("Hofladen", "dorfgasse", .78, "R", "shop_1")],
    dropoffs=[("Upper Alp", "alp", .38, "L"), ("Hay Barn", "alp", .66, "L"), ("Forest Cabin", "forest", .48, "R"), ("Boathouse", "shore_e", .3, "R"), ("South Jetty", "shore_w", .42, "R"), ("Chapel Hill", "saddle", .16, "L"), ("Saddle Hut", "saddle", .7, "R"), ("Lake Hotel", "lakeside", .78, "R"), ("Ridge View", "ridge", .5, "L"), ("River Bridge", "shore_e", .94, "R")],
    loops=[["lakeside", "shore_e", "br", "shore_w"], ["dorfgasse", "-lakeside"]],
    walls=["#f6efe0", "#f3e2c6", "#efe9de", "#ead9bd"],
    scatter=[dict(kind="animal:cow", n=16, e=(4, 26), where=lambda x, z, h, s, e, n: (h > 4) * (s < .3) * (z < -90) * .02, space=7, scale=(1, 1)), dict(kind="animal:horse", n=5, e=(4, 26), where=lambda x, z, h, s, e, n: (h > 4) * (s < .3) * .02, space=7, scale=(1, 1)), dict(kind="larch", n=950, e=(4, 300), where=lambda x, z, h, s, e, n: (h > 4) * ss(.40, .55, n) * ss(30, 70, np.hypot(x + 10, z + 30)), space=4.2, scale=(.75, 1.35)), dict(kind="spruce", n=950, e=(4, 300), where=lambda x, z, h, s, e, n: (h > 4) * ss(.58, .42, n) * ss(40, 90, np.hypot(x + 10, z + 30)), space=3.8, scale=(.75, 1.4)),
             dict(kind="birch", n=150, e=(3, 60), where=lambda x, z, h, s, e, n: (h > 1.5) * (h < 9) * .8, space=6, scale=(.8, 1.2)), dict(kind="round", n=40, e=(3, 20), where=lambda x, z, h, s, e, n: (h > 1.5) * (h < 14) * (z < 20), space=8, scale=(.8, 1.2)),
             dict(kind="bush", n=500, e=(1.5, 90), where=lambda x, z, h, s, e, n: (h > .8) * (n > .4), space=2.4, scale=(.6, 1.2)), dict(kind="rock", n=360, e=(2.5, 200), where=lambda x, z, h, s, e, n: ((h < 1.4) | (s > .22) | (n > .66)) * (h > -1), space=3, scale=(.4, 2.0)), dict(kind="haybale", n=26, e=(6, 60), where=lambda x, z, h, s, e, n: (h > 5) * (s < .15), space=9, scale=(.9, 1.1))],
    theme=dict(
        grass=["#8ea848", "#c2ae50", "#6b8a3c"], road="cobble", walk="slabs", road_tint="#a59c90", walk_tint="#c8bca6", path_tint="#b39670", rock_tint="#9a9a9e", sand_tint="#bfb59c",
        mats=dict(roof="#7d5642", wood="#6d4629", trim="#f4ecdc", stone="#a8a196", timber="#93603a", shingle="#6e5a50", accents=["#3c6b46", "#8c3a2c", "#4a6a86"]),
        leaves=dict(larch=["#f0ae3a", "#9a5a24"], spruce=["#5a8448", "#1b3a30"], birch=["#f4c848", "#b07828"], round=["#e2803a", "#8a3c24"], bush=["#b8a044", "#5a5a30"]),
        blooms=["#e23b3b", "#ffffff"], water=["#4f9a96", "#123f52"], chop=.18, wild=["#fdf4d8", "#c48ad8"], peaks=62.0,
        sun_az=120, sun_max=40, warmth=.3, haze="#d9e2ea", clouds=.36, particles="leaves", exposure=1.12, ambience="alps"),
)

# ==================================================================== Kasumi

def kasumi_ground(x, z):
    h = 2.4 + .02 * np.clip(z, 0, 200) + ss(-25, -190, z) * 40 * np.exp(-((x - 10) / 150) ** 2) + (fbm(x, z, 80, 5) - .5) * 12 * ss(-20, -90, z) + ss(170, 256, np.abs(x)) * 6 * fbm(x, z, 90, 2)
    far = np.hypot(x, z)
    return h + ss(260, 1200, far) * (30 + 330 * ridged(x, z, 800, 21) ** 1.4)


LEVELS["kasumi"] = dict(
    title="Kasumi", tagline="Lanterns, neon and cherry petals after the rain", kit="kasumi", seed=41,
    ground=kasumi_ground, water=0.0, start=("neon", 0.38), hour=20.1, grade=0.11, retaining=True,
    nodes=dict(W0=(-186, 54), X1=(-62, 50), X2=(42, 52), E0=(178, 46), RW=(-186, 16), R1=(-62, 16), R2=(42, 15), RE=(178, 12), NW=(-150, -18), P1=(-62, -18), P2=(42, -19), NE=(150, -22), BW=(-180, 108), B1=(-62, 106), B2=(42, 108), BE=(172, 100), H1=(-22, -112), H2=(92, -66)),
    roads=dict(
        neon=road(["W0", (-120, 50), "X1", (-10, 48), "X2", (110, 52), "E0"], 6.6, 2.4, lots=lots(H(4, "block") + H(4, "block") + H(2), gap=(0, .3)), props=.8),
        river_s=road(["RW", (-120, 18), "R1", (-10, 16), "R2", (110, 14), "RE"], 4.6, 1.7, lots=lots(H(4) + H(4) + ["block_2"], sides="R", gap=(0, .5)), trees="sakura", props=.5), river_n=road(["NW", (-106, -16), "P1", (-10, -18), "P2", (96, -20), "NE"], 4.6, 1.7, lots=lots(H(4), sides="L", gap=(0, .6)), trees="sakura", props=.5),
        back=road(["BW", (-120, 104), "B1", (-10, 108), "B2", (110, 106), "BE"], 5, 1.6, lots=lots(H(4) + ["block_0"], gap=(.2, 2.5)), props=.4),
        x1a=road(["B1", "X1", "R1"], 5, 1.7, lots=lots(H(4, "block") + H(4), gap=(0, .3)), props=.5), x2a=road(["B2", "X2", "R2"], 5, 1.7, lots=lots(H(4, "block") + H(4), gap=(0, .3)), props=.5),
        br1=road(["R1", "P1"], 6.4, 1.4, bridge=True, arch=1.6), br2=road(["R2", "P2"], 6.4, 1.4, bridge=True, arch=1.6),
        west_end=road(["BW", (-196, 82), "W0", (-198, 34), "RW"], 5, 1.4, lots=lots(H(4), gap=(1, 4))), east_end=road(["BE", (190, 74), "E0", (188, 28), "RE"], 5, 1.4, lots=lots(H(4), gap=(1, 4))),
        slope_w=road(["P1", (-84, -56), (-66, -98), "H1"], 4.8, 1.5, lots=lots(H(4), gap=(0, 1.5)), bunting=True, props=.4), slope_e=road(["H1", (40, -104), "H2", (72, -40), "P2"], 4.8, 1.5, lots=lots(H(4), gap=(0, 1.5)), bunting=True, props=.4),
        shrine=road(["H1", (-34, -150), (14, -186), (84, -172), (130, -118), "H2"], 4.0, 0, town=False, trees="lantern"), terrace=road(["H2", (128, -48), "NE"], 4.6, 1.4, lots=lots(H(4), gap=(.5, 3))), tea=road(["NW", (-146, -60), (-110, -108), (-66, -98)], 4.0, 0, town=False, wall=False, lots=lots(H(4), gap=(12, 26), setback=2))),
    canals=[dict(pts=[(-300, 0), (300, 0)], w=5.2, top=2.3, quay=(-240, 240))],
    landmarks=[("kasumi/pagoda", 26, -150, 10, 0), ("kasumi/torii", -25, -118, 170, 0), ("kasumi/torii", 128, -124, 215, 0)],
    pickups=[("Ramen Kaze", "neon", .47, "L", "shop_0"), ("Sushi Nami", "river_s", .40, "R", "shop_1"), ("Mochi Tsuki", "slope_w", .45, "L", "shop_2"), ("Izakaya Hoshi", "neon", .70, "R", "shop_0"), ("Tea House", "river_n", .62, "L", "shop_1"), ("Bento Ya", "back", .56, "L", "shop_2")],
    dropoffs=[("Pagoda Gate", "shrine", .36, "L"), ("East Terrace", "terrace", .5, "R"), ("Station Lofts", "neon", .10, "L"), ("Riverside 7", "river_n", .22, "L"), ("Lantern Alley", "slope_e", .3, "L"), ("Tea Fields", "tea", .5, "L"), ("Neon Heights", "neon", .88, "L"), ("Back Street", "back", .2, "R"), ("Shrine Steps", "shrine", .82, "R"), ("South Crossing", "x2a", .25, "L")],
    loops=[["neon", "east_end_u", "river_s_x"], ["back", "east_end_l", "-neon", "-west_end_l"]],
    walls=["#cfd0cc", "#b9bcc4", "#d8cbb8", "#a9b2b6", "#c4b2a4", "#dcdad2"],
    scatter=[dict(kind="blossom", n=230, e=(2.5, 40), where=lambda x, z, h, s, e, n: (h > 1.8) * (z < 0) * (n > .42), space=6, scale=(.75, 1.2)), dict(kind="spruce", n=520, e=(5, 200), where=lambda x, z, h, s, e, n: (h > 4) * (z < -40) * (n < .6), space=4.4, scale=(.7, 1.3)),
             dict(kind="round", n=160, e=(3, 100), where=lambda x, z, h, s, e, n: (h > 1.8) * (n > .45), space=6, scale=(.7, 1.1)), dict(kind="bush", n=900, e=(.9, 90), where=lambda x, z, h, s, e, n: (h > 1.8) * .9, space=1.9, scale=(.6, 1.2)), dict(kind="rock", n=120, e=(1.5, 90), where=lambda x, z, h, s, e, n: (h > 1.8) * (z < -20), space=3, scale=(.4, 1.2))],
    theme=dict(
        grass=["#6f9a4c", "#8fae58", "#46763f"], road="asphalt", walk="slabs", road_tint="#6e727a", walk_tint="#a9a59e", path_tint="#a3947e", rock_tint="#85868c", sand_tint="#b5aa94",
        mats=dict(roof="#4a5058", wood="#6a5040", trim="#d9d5cb", stone="#94948f", timber="#8f6a50", kawara="#6c7a8a", plasterw="#ece4d4", accents=["#5a3a2a", "#3a4a5a", "#6a2f2a"]),
        leaves=dict(blossom=["#ffd0de", "#c4708e"], spruce=["#5b8a58", "#1f4038"], round=["#7fa850", "#2f5a3c"], bush=["#7fa850", "#2b523a"]), blooms=["#f08ab0", "#ffffff"], water=["#3f6a6c", "#132c3a"], chop=.25, wild=["#ffe0ea", "#c8a0e0"],
        sun_az=282, sun_max=46, warmth=.1, haze="#8f9fc4", clouds=.62, wet=1.0, grade=["#22408c", "#8a78b8", .62], fill=2.1, exposure=1.3, lit_share=.74, particles="rain", ambience="rain"),
)

# =================================================================== Nordlys

def nordlys_ground(x, z):
    n = (fbm(x, z, 55, 3) - .5) * 2
    shore = 20 + 14 * np.sin(x / 41.0) + n * 7
    t = shore - z
    main = 2.6 + .05 * np.clip(t, 0, 80) + .12 * np.clip(t - 80, 0, 300) + n * 3.5 * ss(10, 80, t)
    land = -8 + (main + 8) * ss(-14, 5, t)
    for cx, cz, r, hh in ((166, 90, 66, 5), (-12, 152, 74, 6), (-168, 104, 60, 5)):
        d = np.hypot(x - cx, z - cz) + n * 6
        land = np.maximum(land, -8 + (hh + 6 * np.clip(1 - d / r, 0, 1) + n * 1.6 + 8 - 2.2 * ss(.5, 1, d / r)) * ss(r + 6, r - 10, d))
    far = np.hypot(x, z)
    pk = ridged(x, z, 620, 33, 6) ** 1.6
    ring = ss(230, 700, far) * ss(.62, .1, (z - 40) / np.maximum(far, 1)) + ss(600, 1200, far) * ss(.5, .95, np.abs(x) / np.maximum(far, 1))
    return land + np.clip(ring, 0, 1) * (40 + 700 * pk)


LEVELS["nordlys"] = dict(
    title="Nordlys", tagline="Red cabins, soft snow and northern lights over the fjord", kit="nordlys", seed=53,
    ground=nordlys_ground, water=0.0, start=("havn", 0.40), hour=21.5, grade=0.10, retaining=False,
    nodes=dict(W=(-212, -14), J1=(-134, 0), M=(-38, -2), M2=(60, -4), J2=(152, -14), BK=(0, -78), e1=(152, 2), e2=(160, 42), e3=(114, 124), s1=(50, 146), s2=(-70, 142), w1=(-124, 124), w2=(-162, 60), w3=(-142, 12)),
    roads=dict(
        havn=road(["W", (-174, -8), "J1", (-86, 2), "M", (10, 2), "M2", (108, -6), "J2", (188, -24), (222, -40)], 5.4, 1.9, lots=lots(H(5), a=.12, b=.86, gap=(.8, 4), setback=.4), bunting=False, props=.5),
        bakgata=road(["J1", (-106, -42), (-56, -70), "BK", (60, -66), (112, -48), "J2"], 5, 1.5, lots=lots(H(5), gap=(1.5, 5), setback=.6), props=.4), kirke=road(["M", (-26, -38), "BK"], 4.8, 1.5, lots=lots(H(5), gap=(1, 4), setback=.4), props=.4),
        fjell=road(["BK", (-14, -128), (-76, -168), (-150, -150), (-206, -92), "W"], 4.6, 0, town=False, lots=lots(["house_0", "house_2", "chalet"], gap=(30, 50), setback=5)), utsikt=road([(60, -66), (84, -120), (150, -146), (206, -104), (222, -40)], 4.6, 0, town=False, lots=lots(["house_0", "chalet"], gap=(34, 54), setback=5)),
        ta=road(["J2", "e1"], 4.8, 1.0, wall=False), br1=road(["e1", "e2"], 4.6, .9, bridge=True, arch=2.4), oy_e=road(["e2", (188, 74), (178, 118), (144, 134), "e3"], 4.6, 0, town=False, lots=lots(H(5), gap=(8, 18), setback=2)), br2=road(["e3", "s1"], 4.6, .9, bridge=True, arch=3.2),
        oy_s=road(["s1", (22, 118), (-22, 112), "s2"], 4.6, 0, town=False, lots=lots(H(5), gap=(8, 18), setback=2)), fyr=road(["s1", (34, 184), (-14, 202), (-52, 182), "s2"], 4.4, 0, town=False), br3=road(["s2", "w1"], 4.6, .9, bridge=True, arch=2.6),
        oy_w=road(["w1", (-166, 146), (-202, 110), "w2"], 4.6, 0, town=False, lots=lots(H(5), gap=(8, 18), setback=2)), br4=road(["w2", "w3"], 4.6, .9, bridge=True, arch=2.4), tb=road(["w3", "J1"], 4.8, 1.0, wall=False)),
    landmarks=[("nordlys/church", -6, -106, 185, 0), ("nordlys/lighthouse", -14, 218, 0, 0), ("nordlys/rack", 30, 160, 30, 0), ("nordlys/rack", -30, 150, 70, 0), ("nordlys/rack", -172, 118, 10, 0), ("nordlys/snowman", -48, -16, 200, 0), ("nordlys/snowman", 196, 92, 90, 0)],
    boats=[("props/rowboat", 4, 0, 0, 0)], boat_at=[(-60, 34), (-30, 30), (20, 38), (74, 44), (92, 50), (-96, 40), (110, 74), (30, 88), (-90, 100)], ships_at=[(0, 58), (60, 72), (-70, 66)],
    pickups=[("Bakeri Polar", "havn", .40, "L", "shop_0"), ("Fiskebua", "havn", .56, "R", "shop_1"), ("Kafé Nord", "bakgata", .44, "L", "shop_2"), ("Vaffelhuset", "kirke", .5, "R", "shop_0"), ("Suppekjøkken", "havn", .70, "L", "shop_1")],
    dropoffs=[("Lighthouse", "fyr", .5, "R"), ("East Island", "oy_e", .5, "R"), ("West Island", "oy_w", .5, "R"), ("South Jetty", "oy_s", .5, "L"), ("Mountain Hut", "fjell", .5, "L"), ("Viewpoint", "utsikt", .5, "L"), ("Church Hill", "bakgata", .52, "R"), ("Harbour West", "havn", .16, "R"), ("Upper Row", "bakgata", .2, "L"), ("Pass Cabin", "fjell", .82, "R")],
    loops=[["havn_mid", "-bakgata"], ["havn_all"]],
    walls=["#a8332b", "#a8332b", "#8f2c28", "#d8a032", "#e9e2d2", "#3f6478", "#b5452f"],
    scatter=[dict(kind="sprucesnow", n=1150, e=(4, 300), where=lambda x, z, h, s, e, n: (h > 3) * (s < .5) * ss(.38, .55, n) * (z < 10), space=4.2, scale=(.6, 1.3)), dict(kind="sprucesnow", n=120, e=(5, 80), where=lambda x, z, h, s, e, n: (h > 3) * (z > 10) * .6, space=6, scale=(.45, .8)), dict(kind="birch", n=120, e=(3, 60), where=lambda x, z, h, s, e, n: (h > 2.4) * (n > .5), space=6, scale=(.6, .9)),
             dict(kind="rock", n=700, e=(2.5, 200), where=lambda x, z, h, s, e, n: ((h < 1.8) | (s > .3)) * (h > -1.6), space=2.6, scale=(.5, 2.6))],
    theme=dict(
        grass=["#a8a06a", "#c0b47c", "#7c7c50"], road="gravel", walk="planks", road_tint="#8d8f96", walk_tint="#a58c72", path_tint="#9a948c", rock_tint="#6f7683", sand_tint="#a8a69e",
        mats=dict(roof="#5a5e66", wood="#5f4636", trim="#f2eee4", stone="#8c8f94", timber="#7a4a34", shingle="#4c5058", accents=["#2c4a5c", "#7c2b28", "#e0dccf"]),
        leaves=dict(sprucesnow=["#4a7058", "#17302e"], birch=["#c8a878", "#7a5c48"], bush=["#8a8458", "#4a4a38"]), blooms=["#d8322f", "#ffffff"], water=["#2f6478", "#0b2438"], chop=.45, wild=["#ffffff", "#ffffff"],
        sun_az=200, sun_max=7, warmth=.2, haze="#a9bcdc", clouds=.26, snow=1.0, lush=.0, aurora=1.0, particles="snow", ambience="wind", peaks=0.0),
)

# ==================================================================== Tamrit

def tamrit_ground(x, z):
    dunes = ridged(x * .9 + z * .35, z * 1.6 - x * .2, 210, 7, 2)
    d = np.hypot((x - 60) / 1.05, z + 6)
    h = 3.2 + dunes * 15 * ss(90, 210, np.hypot(x - 20, z)) + (fbm(x, z, 60, 9) - .5) * 2.2 * ss(60, 120, d)
    pond = np.hypot((x + 74) / 50, (z - 50) / 27) + (fbm(x, z, 30, 4) - .5) * .25
    h = np.where(pond < 1.7, h + (2.0 - h) * ss(1.7, 1.15, pond), h)
    h = np.where(pond < 1.12, h + (-3.0 - h) * ss(1.1, .6, pond), h)
    h += 24 * ss(52, 20, np.hypot(x - 168, (z + 88) * .9))
    far = np.hypot(x, z)
    h += ss(240, 620, far) * dunes * 34
    mesa = value(x, z, 420, 77)
    return h + ss(700, 1100, far) * ss(.55, .60, mesa) * (150 + 70 * ss(.68, .72, mesa))


LEVELS["tamrit"] = dict(
    title="Tamrit", tagline="Adobe lanes, date palms and dunes on fire at sunset", kit="tamrit", seed=67,
    ground=tamrit_ground, water=0.0, start=("souk", 0.12), hour=17.7, grade=0.11, retaining=False,
    nodes=dict(G=(6, 104), S1=(10, 44), S2=(14, -8), S3=(18, -62), T1=(82, 48), T2=(122, 2), T3=(92, -62), O1=(-22, 92), O2=(-136, 54), O3=(-126, -4), D1=(-46, -128), K1=(168, -46)),
    roads=dict(
        souk=road(["G", (2, 74), "S1", (18, 18), "S2", (8, -36), "S3"], 5.4, 2.1, lots=lots(H(5), a=.08, gap=(0, .3)), bunting=True, props=1.0), ring=road(["S1", (48, 54), "T1", (112, 32), "T2", (116, -36), "T3", (56, -70), "S3"], 5, 1.7, lots=lots(H(5), gap=(0, .6)), bunting=True, props=.6),
        cross=road(["S2", (50, -2), (86, -8), "T2"], 4.8, 1.7, lots=lots(H(5), gap=(0, .3)), bunting=True, props=.9), spice=road([(50, -2), (52, 26), "T1"], 4.4, 1.5, lots=lots(H(5), gap=(0, .3)), props=.8), potters=road([(50, -2), (54, -36), (56, -70)], 4.4, 1.5, lots=lots(H(5), gap=(0, .3)), props=.8),
        oasis_s=road(["G", "O1", (-80, 104), (-130, 88), "O2"], 4.4, 0, town=False, trees="palm"), oasis_n=road(["O2", (-144, 22), "O3", (-72, 4), (-26, 26), "S1"], 4.4, 0, town=False, trees="palm", lots=lots(["house_1", "house_4"], gap=(20, 34), setback=3)),
        dunes=road(["S3", (-6, -104), "D1", (-128, -150), (-202, -104), (-186, -36), "O3"], 4.4, 0, town=False), kasbah=road(["T3", (118, -112), (176, -132), (206, -84), "K1", (146, -14), "T2"], 4.6, 0, town=False, lots=lots(["house_1", "house_4"], gap=(22, 36), setback=3)),
        east=road(["T1", (128, 92), (190, 74), (208, 8), "K1"], 4.4, 0, town=False), south=road(["G", (54, 128), (128, 92)], 4.4, 0, town=False, trees="palm")),
    landmarks=[("tamrit/gate", 4, 88, 5, 0), ("tamrit/tower", 66, 12, 0, 0), ("tamrit/tower", 158, -92, 220, 0), ("props/well", -40, 78, 0, 0)],
    boats=[("props/rowboat", 4, 0, 0, 0)], boat_at=[(-58, 52), (-96, 46)],
    pickups=[("Spice House", "souk", .40, "L", "shop_0"), ("Mint Tea Salon", "cross", .45, "R", "shop_1"), ("Date Bakery", "ring", .22, "R", "shop_2"), ("Tagine Corner", "souk", .74, "R", "shop_0"), ("Orange Press", "potters", .5, "L", "shop_1"), ("Honey Stall", "ring", .70, "L", "shop_2")],
    dropoffs=[("Oasis Camp", "oasis_s", .45, "R"), ("Dune Lookout", "dunes", .42, "L"), ("Kasbah Gate", "kasbah", .45, "L"), ("Palm Garden", "oasis_n", .4, "L"), ("Eastern Well", "east", .5, "L"), ("Potters' Yard", "potters", .8, "R"), ("Rug Makers", "spice", .5, "L"), ("South Caravan", "south", .5, "R"), ("Salt Road", "dunes", .75, "L"), ("Rooftop Riad", "ring", .45, "L")],
    loops=[["ring", "-souk_n"], ["south", "east", "kasbah_l", "-ring_e"]],
    walls=["#d99a68", "#e0a876", "#cc8656", "#e6b98a", "#d58f6a", "#efcf9f"],
    scatter=[dict(kind="animal:horse", n=5, e=(4, 26), where=lambda x, z, h, s, e, n: (h > 2) * (np.hypot((x + 74) / 50, (z - 50) / 27) < 2.6) * .02, space=7, scale=(1, 1)), dict(kind="animal:goose", n=8, e=(4, 26), where=lambda x, z, h, s, e, n: (h > .5) * (np.hypot((x + 74) / 50, (z - 50) / 27) < 1.6) * .02, space=3, scale=(1, 1)), dict(kind="palm", n=420, e=(2.5, 60), where=lambda x, z, h, s, e, n: (np.hypot((x + 74) / 50, (z - 50) / 27) < 2.3) * (h > .8) * 1.0 + .04 * (n > .5), space=4.2, scale=(.75, 1.3)), dict(kind="olive", n=140, e=(3, 60), where=lambda x, z, h, s, e, n: (np.hypot((x + 74) / 50, (z - 50) / 27) < 3.2) * (h > 1.4) * 1.0, space=5, scale=(.7, 1.1)),
             dict(kind="bush", n=620, e=(1, 90), where=lambda x, z, h, s, e, n: (h > .8) * ((np.hypot((x + 74) / 50, (z - 50) / 27) < 2.6) + .16), space=2.2, scale=(.5, 1.1)), dict(kind="flowerbush", n=140, e=(.8, 12), where=lambda x, z, h, s, e, n: (h > 1) * 1.0, space=2.6, scale=(.6, 1.0)),
             dict(kind="rock", n=420, e=(2.5, 200), where=lambda x, z, h, s, e, n: (h > 0) * (n > .5), space=3, scale=(.4, 2.4))],
    theme=dict(
        grass=["#8f9e4c", "#b8a858", "#5f7f3e"], road="slabs", walk="slabs", road_tint="#cf9f72", walk_tint="#dcb488", path_tint="#dcab74", rock_tint="#c07a50", sand_tint="#eab87c", kerb_tint="#dcae80",
        mats=dict(roof="#c07a50", wood="#75502f", trim="#f0d9b0", stone="#c79468", mosaic="#2f8f96", accents=["#1f7f88", "#2a5f9a", "#7a4224"]),
        leaves=dict(palm=["#9ab04a", "#3a5a30"], olive=["#a8b070", "#56684a"], bush=["#a8a858", "#5c6236"], flowerbush=["#90a04c", "#4a5c34"]), blooms=["#e04a80", "#ffb347"], water=["#4fb5a5", "#17606a"], chop=.25, wild=["#ffe9b0", "#f07a3a"],
        sun_az=262, sun_max=66, warmth=.8, haze="#f0b888", clouds=.14, grassy=.0, grade=["#3a6cc0", "#ffb070", .45], fill=1.9, oasis=(-74, 50, 50, 27), particles="dust", ambience="desert"),
)

# ==================================================================== Mayari

def mayari_coast(x):
    return 113 + 9 * np.sin(x / 47.0) - 17 * np.exp(-((x + 20) / 88) ** 2) + 30 * ss(170, 256, -np.asarray(x, float))


PADDY = 2.0  # height of one rice terrace


def mayari_slope(x, z):
    """The smooth hillside that the terraces are cut from."""
    t = mayari_coast(x) - z
    land = .35 + 1.9 * ss(0, 24, t) + .018 * np.clip(t - 26, 0, 90) + .19 * np.clip(t - 122, 0, 400) + (fbm(x, z, 90, 3) - .5) * ss(95, 170, t) * 13
    return land + 13 * np.exp(-(((x - 12) / 60) ** 2 + ((z + 196) / 46) ** 2))


def mayari_paddies(x, z):
    t = mayari_coast(x) - z
    hill = (t > 136) & (z > -205) & (x > -190) & (x < 66) & (fbm(x, z, 52, 8) > .30)
    flat = (z > -46) & (z < 12) & (x > -216) & (x < -140) & (t > 60)
    step = (mayari_slope(x, z) / PADDY) % 1
    return (hill & (step < .74)) | flat


def mayari_ground(x, z):
    t = mayari_coast(x) - z
    land = mayari_slope(x, z)
    q = land / PADDY
    stepped = PADDY * (np.floor(q) + ss(.76, .98, q - np.floor(q)))
    m = ss(120, 140, t) * ss(78, 60, x) * ss(-200, -184, x) * ss(-222, -204, z)
    land = land + (stepped - land) * m
    land = land + ss(240, 760, t) * ridged(x, z, 820, 13) * 150
    cone = np.hypot(x + 330, z + 1560)  # the sleeping volcano
    land = np.maximum(land, 700 * np.exp(-cone / 420.0) - 46 * ss(70, 0, cone) - 12)
    out = -6 + (land + 6) * ss(-46, 5, t)
    isle = np.hypot((x - 200) / 1.05, z - 182) + (fbm(x, z, 26, 6) - .5) * 12
    out = np.maximum(out, -6 + 9.3 * ss(52, 26, isle) + .5 * ss(24, 6, isle))
    for cx, cz, r, hh in ((560, 640, 120, 150), (760, 420, 150, 190), (-420, 760, 130, 170), (-700, 520, 170, 140), (180, 1150, 160, 210), (-160, 1400, 220, 180), (1300, 900, 260, 260)):
        d = np.hypot(x - cx, z - cz) * (.75 + .5 * fbm(x, z, 90, 4))
        out = np.maximum(out, -6 + (hh + 6) * ss(r, r * .45, d) * (.8 + .3 * ridged(x, z, 120, 9)))
    return out


BARRIO, TOWN_M = H(2) + ["house_4", "house_5", "house_6"], ["house_2", "house_3", "house_4", "house_5", "house_6", "house_2"]

LEVELS["mayari"] = dict(
    title="Mayari", tagline="Jeepneys, fiesta flags and rice terraces above a turquoise bay", kit="mayari", seed=83,
    ground=mayari_ground, water=0.0, start=("fiesta", 0.30), hour=15.6, grade=0.115, retaining=False,
    nodes=dict(A=(-190, 82), B1=(-70, 73), B2=(20, 68), B3=(104, 76), E=(176, 84), F0=(-132, 30), F1=(-64, 28), F2=(20, 25), F3=(98, 28), F4=(162, 20),
               M1=(-64, -20), M2=(20, -22), M3=(98, -18), T1=(-150, -84), T2=(-66, -152), T3=(34, -96), T4=(152, -110), I1=(192, 154)),
    roads=dict(
        baybay=road(["A", (-130, 80), "B1", (-24, 67), "B2", (62, 70), "B3", (142, 82), "E"], 6.0, 2.2, lots=lots(BARRIO, gap=(.6, 4), a=.06, b=.95), trees="palm", props=.5),
        fiesta=road(["F0", "F1", (-22, 25), "F2", (60, 26), "F3", "F4"], 6.0, 2.3, lots=lots(TOWN_M, gap=(.1, 1.0)), bunting=True, props=.8),
        mabini=road(["M1", (-22, -22), "M2", (60, -22), "M3"], 5.2, 1.7, lots=lots(TOWN_M + ["house_0"], gap=(.4, 2.5)), props=.4),
        kalye_a=road(["B1", "F1", "M1"], 5, 1.6, lots=lots(TOWN_M, gap=(.2, 1.5))), kalye_b=road(["B2", "F2", "M2"], 5, 1.6, lots=lots(TOWN_M, gap=(.2, 1.5)), bunting=True), kalye_c=road(["B3", "F3", "M3"], 5, 1.6, lots=lots(TOWN_M, gap=(.2, 1.5))),
        west_road=road(["A", (-176, 54), "F0"], 5, 1.2, lots=lots(BARRIO, gap=(2, 7), skip=.2)), east_road=road(["E", (180, 50), "F4"], 5, 1.2, lots=lots(BARRIO, gap=(2, 7), skip=.2)),
        ridge_road=road(["M3", (140, -8), "F4"], 5, 1.4, lots=lots(BARRIO, gap=(1, 5))),
        palayan=road(["M1", (-108, -42), "T1", (-130, -128), "T2", (-6, -132), "T3", (32, -58), "M2"], 4.4, 0, town=False, lots=lots(["house_0", "house_1"], gap=(16, 34), setback=3)),
        talon=road(["M3", (130, -58), "T4", (106, -152), (58, -138), "T3"], 4.4, 0, town=False, lots=lots(["house_0", "house_1"], gap=(14, 30), setback=3)),
        bamboo=road(["E", (184, 118), "I1"], 3.6, 1.0, bridge=True, arch=1.5),
        isla=road(["I1", (216, 164), (218, 190), (194, 206), (176, 188), (178, 166), "I1"], 3.6, 0, town=False, wall=False, lots=lots(["house_0"], gap=(12, 20), setback=2, skip=.2)),
    ),
    landmarks=[("mayari/church", -22, 2, 0, 0), ("mayari/court", 60, 3, 0, 0), ("mayari/kiosk", -44, 6, 0, 0)],
    place=[(f"mayari/karst_{k}", x, z, a, s, y, ()) for k, x, z, a, s, y in ((1, -206, 196, 20, 1.0, 0), (0, -166, 224, 90, 1.0, 0), (2, -186, 160, 200, .9, 0), (0, 96, 226, 40, 1.15, 0), (2, 122, 206, 0, 1.0, 0), (1, 20, 330, 60, 1.3, 0), (0, 252, 262, 120, 1.2, 0), (2, -70, 268, 10, 1.3, 0), (1, -330, 250, 100, 1.5, 0))]
        + [(f"mayari/bangka_{k}", x, z, a, 1.0, .02, ()) for k, x, z, a in ((0, -96, 128, 20), (1, -62, 124, -30), (2, -28, 118, 10), (3, 8, 122, 40), (0, 40, 130, -15), (1, 78, 134, 25), (2, 128, 140, 60), (3, 146, 170, 110), (1, 236, 214, 30))]
        + [(f"mayari/bangka_{k}", x, z, a, 1.0, "ground", ((0, 0, 5, 7),)) for k, x, z, a in ((2, -112, 101, 8), (3, -84, 95, -10), (0, 36, 93, 14))]
        + [(f"mayari/paraw_{k}", x, z, a, 1.2, .02, ()) for k, x, z, a in ((0, -20, 176, 70), (1, 60, 196, 110), (0, -130, 190, 40), (1, 150, 250, 80), (0, -20, 262, 100), (1, 330, 180, 60))],
    pickups=[("Panaderya Luna", "fiesta", .46, "L", "shop_0"), ("Sari-Sari ni Ising", "baybay", .30, "L", "shop_1"), ("Carinderia Alon", "baybay", .60, "L", "shop_2"),
             ("Halo-Halo Haven", "fiesta", .72, "R", "shop_1"), ("Kapeng Barako", "mabini", .62, "R", "shop_0"), ("Mangga Stand", "kalye_c", .74, "L", "shop_2")],
    vendors=[("Fishball ni Mang Kanor", "Fishball", "fiesta", .16, "L", "cart_fishball", "kanor"), ("Ihaw-Ihaw ni Nena", "Barbecue", "baybay", .50, "R", "cart_ihaw", "nena"), ("Sorbetes ni Kuya Boy", "Sorbetes", "fiesta", .50, "R", "cart_sorbetes", "boy"),
             ("Taho! Taho!", "Taho", "mabini", .24, "L", "cart_taho", "ruben"), ("Turon ni Ate Fe", "Turon", "kalye_b", .70, "L", "cart_turon", "fe"), ("Buko ni Manong Jun", "Buko juice", "baybay", .80, "R", "cart_buko", "jun"),
             ("Tindahan ni Aling Puring", "Merienda", "palayan", .30, "R", "tindahan_0", "puring"), ("Isla Tindahan", "Cold drinks", "isla", .30, "R", "tindahan_3", "fe"), ("Tindahan ni Mang Ben", "Groceries", "west_road", .45, "L", "tindahan_1", "ben"), ("Tindahan sa Talon", "Merienda", "talon", .55, "L", "tindahan_2", "nena"),
             ("", "", "baybay", .20, "R", "cart_fishball", "jun"), ("", "", "baybay", .66, "R", "cart_sorbetes", "kanor"), ("", "", "fiesta", .84, "L", "cart_ihaw", "ruben"), ("", "", "kalye_a", .30, "R", "cart_turon", "nena"), ("", "", "fiesta", .30, "R", "cart_buko", "ben"), ("", "", "east_road", .55, "R", "tindahan_0", "puring"), ("", "", "ridge_road", .5, "L", "tindahan_1", "boy")]
        + [("", "", road_, t, side, "pigpen", "") for road_, t, side in (("palayan", .14, "L"), ("palayan", .62, "R"), ("palayan", .85, "L"), ("talon", .25, "L"), ("talon", .80, "R"), ("isla", .62, "L"), ("west_road", .5, "R"))],
    dropoffs=[("Puting Isla", "isla", .42, "L"), ("Upper Terraces", "palayan", .46, "L"), ("Falls Trail", "talon", .45, "R"), ("Bangka Landing", "baybay", .44, "R"), ("Church Plaza", "fiesta", .38, "L"),
              ("Barangay Court", "mabini", .5, "R"), ("Farmhouse", "palayan", .18, "L"), ("East Point", "east_road", .4, "R"), ("Palm Row", "baybay", .08, "R"), ("Hilltop Hut", "talon", .74, "L")],
    loops=[],
    walls=["#f8d468", "#f5a184", "#8fd6c4", "#fdf3da", "#f6a9b8", "#8fc8e6", "#f6bf84", "#c8e08c"],
    paddies=mayari_paddies, yards=True,
    wildlife=[("carabao", 9, 3.5, 60, lambda x, z, h: x < 60 and z < -30 and h > 3), ("carabao", 3, 3, 40, lambda x, z, h: x < -138 and -50 < z < 20), ("hen", 34, 1.3, 14, lambda x, z, h: (h > 1.6) & ~mayari_paddies(x, z)), ("hen+chick", 12, 1.6, 12, lambda x, z, h: (h > 1.6) & ~mayari_paddies(x, z)), ("rooster", 12, 1.2, 6, lambda x, z, h: (h > 1.6) & ~mayari_paddies(x, z)), ("pig", 7, 1.8, 14, lambda x, z, h: (h > 1.8) & ~mayari_paddies(x, z)), ("pig+piglet", 6, 2.4, 16, lambda x, z, h: (h > 1.8) & ~mayari_paddies(x, z)), ("dog", 7, .7, 2.0, lambda x, z, h: z > -40), ("cat", 8, .6, 1.9, lambda x, z, h: z > -40), ("goat", 6, 4, 30, lambda x, z, h: x > 60 and z < -30)],
    scatter=[dict(kind="palm", n=300, e=(2.5, 60), where=lambda x, z, h, s, e, n: (h > 1.1) * (h < 5) * (.25 + .75 * (z > 60)), space=5.2, scale=(.85, 1.35)),
             dict(kind="banana", n=420, e=(2.0, 60), where=lambda x, z, h, s, e, n: ~mayari_paddies(x, z) * (h > 2.0) * (n > .42) * .8, space=3.4, scale=(.8, 1.25)),
             dict(kind="oak", n=340, e=(5, 300), where=lambda x, z, h, s, e, n: ~mayari_paddies(x, z) * (h > 4) * (z < -20) * (n > .46), space=6.5, scale=(.8, 1.5)),
             dict(kind="round", n=260, e=(3, 200), where=lambda x, z, h, s, e, n: ~mayari_paddies(x, z) * (h > 2.2) * (n > .48), space=5, scale=(.8, 1.3)),
             dict(kind="flowerbush", n=520, e=(.9, 22), where=lambda x, z, h, s, e, n: ~mayari_paddies(x, z) * (h > 1.9) * .6, space=2.0, scale=(.7, 1.2)),
             dict(kind="bush", n=1100, e=(.9, 200), where=lambda x, z, h, s, e, n: ~mayari_paddies(x, z) * (h > 1.9) * (n > .36), space=2.1, scale=(.7, 1.6)),
             dict(kind="rock", n=170, e=(3, 200), where=lambda x, z, h, s, e, n: ((h < .8) | (s > .4)) * (h > -1.2) * (n > .5), space=4, scale=(.4, 1.6))],
    theme=dict(
        grass=["#6fae3e", "#a2c04c", "#3f8a3a"], road="asphalt", walk="slabs", road_tint="#a09a90", walk_tint="#e2d2b2", path_tint="#c89a68", rock_tint="#a89c88", sand_tint="#fbeccb",
        mats=dict(roof="#b5503a", tin="#b0603e", wood="#6b432c", trim="#fbf4e2", stone="#cdb994", timber="#c9a262", thatch="#b39255", accents=["#2f7f7a", "#c8483a", "#2f6fa0"]),
        leaves=dict(palm=["#8cc048", "#2f6a36"], banana=["#8cc048", "#2f6a36"], oak=["#6fae42", "#1f5232"], round=["#8cb848", "#2c6438"], bush=["#7cb446", "#275a34"], flowerbush=["#7cb446", "#275a34"]),
        blooms=["#ff5a7a", "#ffd24a"], water=["#5fe0cf", "#0f7fa0"], chop=.55, wild=["#fff4d0", "#ff7a5a"], field=["#a8cc4a", "#8cbc42", "#c4d45a", "#98c446"], crop="rice", field_band=1000.0,
        sun_az=252, sun_max=70, warmth=.30, haze="#cfe4ea", clouds=.40, particles="", exposure=1.06, ambience="sea"),
)

# =================================================================== Vernara

def vernara_coast(x):
    a = np.abs(np.asarray(x, float) - 2)
    return 100 + 40 * ss(13, 58, a) + 8 * np.sin(x / 33.0) * ss(20, 60, a) - 34 * ss(150, 250, a)


VINE = 2.1  # height of one dry-stone terrace


def vernara_slope(x, z):
    t = vernara_coast(x) - z
    t = t + (134 - z - t) * ss(-40, -150, z)  # inland the cove no longer matters
    lat = np.abs(x - 7 * np.sin(z / 46.0) * ss(90, 40, z))
    land = 2.1 + .108 * np.clip(t - 14, 0, 230) + 14.5 * ss(10, 66, lat) * ss(-4, 22, t) * ss(-190, -60, z) + .16 * np.clip(t - 235, 0, 400)
    return land + (fbm(x, z, 60, 5) - .5) * ss(30, 120, t) * ss(20, 60, lat) * 9


def vernara_ground(x, z):
    t = vernara_coast(x) - z
    land = vernara_slope(x, z)
    q = land / VINE
    stepped = VINE * (np.floor(q) + ss(.80, .99, q - np.floor(q)))
    m = ss(-20, -48, z) * ss(26, 46, np.abs(x)) + ss(92, 112, np.abs(x)) * ss(6, 20, t)
    land = land + (stepped - land) * np.clip(m, 0, 1) * ss(240, 212, np.maximum(np.abs(x), np.abs(z)))
    land = land + (1.95 - land) * ss(23, 17, np.abs(x - 2)) * ss(19, 13, t)  # the harbour apron
    land = land + ss(230, 760, 134 - z) * ridged(x, z, 760, 23) * 260
    rugged = ss(16, 34, np.abs(x - 2))
    edge = 1.7 * t + ((fbm(x, z, 19, 2) - .5) * 15 + (ridged(x, z, 9, 31) - .5) * 5) * rugged
    ledge = ss(-7, 7, edge) * (1 - rugged) + (.42 * ss(-6, -3.4, edge) + .30 * ss(-1.8, .4, edge) + .28 * ss(2.0, 4.2, edge)) * rugged
    cliff = -9 + (land + 9) * ledge
    for cx, cz, r, hh in ((-900, 520, 420, 300), (-1700, 300, 600, 420), (1050, 420, 460, 330), (1900, 260, 640, 460)):  # further headlands along the coast
        d = np.hypot((x - cx) / 1.3, z - cz)
        cliff = np.maximum(cliff, -9 + (hh + 9) * ss(r, r * .12, d) * (.6 + .5 * ridged(x, z, 300, 9)))
    return cliff


def vernara_cliffs(x, z):
    return ss(9, 5, vernara_coast(x) - z + (fbm(x, z, 11, 4) - .5) * 7) * ss(17, 27, np.abs(x - 2))


def vernara_vineyard(x, z):
    t = vernara_coast(x) - z
    return (((z < -52) & (np.abs(x) > 30)) | ((np.abs(x) > 112) & (t > 16))) & (fbm(x, z, 60, 12) > .36)


TOWER = H(6)
TO_SEA = lambda x, z: float(np.degrees(np.arctan2(-x * .55, 62 + abs(x) * .25)))  # house fronts look down to the harbour

LEVELS["vernara"] = dict(
    title="Vernara", tagline="Painted towers on a sea cliff, vines above and a little Rome in the hills", kit="vernara", seed=97,
    ground=vernara_ground, water=0.0, start=("via_mare", 0.10), hour=19.8, grade=0.135, retaining=True,
    cliffs=vernara_cliffs,
    nodes=dict(Q1=(-9, 92.5), Q2=(14, 92.5), H0=(2, 92.5), V1=(1, 22), V2=(2, -46), P=(0, -106), E1=(70, 50), E2=(128, 38), E3=(92, -36), W1=(-72, 60), W2=(-134, 38), W3=(-98, -40), N1=(106, -124), N2=(-114, -118)),
    roads=dict(
        via_mare=road(["H0", (6, 56), "V1", (-6, -12), "V2", (7, -76), "P"], 5.0, 1.8, lots=lots(TOWER, gap=(0, .15), a=.10, b=.96), bunting=False, props=.8),
        molo=road(["Q1", "H0", "Q2"], 4.6, 3.6, lots=(), props=.9),
        scalo=road(["Q2", (24, 78), (27, 48), "V1"], 4.0, 1.2, lots=lots(TOWER, gap=(0, .3))),
        via_alba=road(["V1", (36, 30), "E1", (102, 62), "E2", (124, 0), "E3", (48, -52), "V2"], 4.6, 1.4, lots=lots(TOWER, gap=(0, 1.6), skip=.06), props=.4),
        via_sera=road(["V1", (-34, 36), "W1", (-108, 66), "W2", (-130, -4), "W3", (-46, -56), "V2"], 4.6, 1.4, lots=lots(TOWER, gap=(0, 1.8), skip=.10), props=.4),
        vigna_e=road(["P", (48, -130), "N1", (150, -88), (142, -48), "E3"], 4.0, 0, town=False, lots=lots(["house_1", "house_5"], gap=(26, 44), setback=3), trees=None),
        vigna_w=road(["P", (-52, -134), "N2", (-154, -84), (-142, -52), "W3"], 4.0, 0, town=False, lots=lots(["house_1", "house_5"], gap=(26, 44), setback=3)),
        crinale=road(["N1", (86, -176), (20, -196), (-58, -178), "N2"], 4.0, 0, town=False, trees="cypress"),
    ),
    quays=[dict(pts=[(-11, 0), (15, 0)], coast=vernara_coast, top=2.0, drop=True)],
    level_roads=dict(molo=2.0),
    landmarks=[("vernara/church", 24, -100, 285, 0), ("vernara/temple", -112, 96, 200, 0), ("vernara/arena", 118, -158, 0, 0), ("vernara/obelisk", -17, -103, 0, 0)],
    place=[("vernara/arch", 5.9, -84.5, 15, 1.0, None, ((-6.1, 0, 3.0, 3.2), (6.1, 0, 3.0, 3.2))),
           ("vernara/aqueduct", 6.0, -64, -8, 1.0, None, tuple(((-27 + 10.8 * i), 0, 1.7, 2.4) for i in range(6)))]
        + [(f"props/rowboat_{k}", x, z, a, 1.15, 2.02, ((0, 0, 1.6, 4),)) for k, x, z, a in ((0, -14.5, 89, 8), (2, -6.5, 83, 80))]
        + [(f"props/rowboat_{k}", x, z, a, 1.15, .05, ()) for k, x, z, a in ((2, -4, 106, 30), (3, 4, 109, -40), (1, 10, 106, 80), (0, -1, 116, 10), (2, 14, 118, 50))]
        + [(f"porto/sailboat_{k}", x, z, a, 1.2, .05, ()) for k, x, z, a in ((0, 26, 178, 40), (1, -44, 196, 110), (2, 96, 214, 70), (0, -140, 224, 20), (1, 10, 262, 90), (2, 180, 300, 130))],
    clusters=[(-62, 40, -12, 128, 34, TOWER, TO_SEA), (16, 40, 64, 128, 30, TOWER, TO_SEA), (-46, -40, -10, 20, 12, TOWER, TO_SEA), (12, -40, 46, 20, 12, TOWER, TO_SEA)],
    pickups=[("Forno Vernara", "via_mare", .34, "L", "shop_0"), ("Gelateria Onda", "via_mare", .16, "R", "shop_2"), ("Trattoria Nonna Pia", "via_mare", .62, "R", "shop_1"),
             ("Enoteca Scoglio", "via_alba", .22, "L", "shop_2"), ("Bottega Aurelia", "via_sera", .24, "R", "shop_0"), ("Caffè Appia", "via_mare", .80, "L", "shop_1")],
    dropoffs=[("Harbour Slip", "scalo", .2, "R"), ("Sunset Temple", "via_sera", .36, "L"), ("The Arena", "vigna_e", .36, "L"), ("Aqueduct House", "via_mare", .70, "R"), ("East Belvedere", "via_alba", .42, "L"),
              ("Vineyard Gate", "vigna_w", .34, "L"), ("Crest Path", "crinale", .5, "L"), ("Cypress Farm", "vigna_w", .78, "R"), ("Piazza Obelisco", "vigna_w", .05, "L"), ("Lemon Steps", "via_sera", .80, "R")],
    loops=[],
    walls=["#f8c08e", "#f2a07e", "#fbd97e", "#f8cdb8", "#fdefcb", "#ec8468", "#f8d29a", "#fff7e2", "#f4aa98", "#f8e694", "#e4ecc4", "#fbe0a8"],
    vines=dict(rows=lambda x, z: (vernara_slope(x, z) / VINE % 1) / .78, where=vernara_vineyard),
    wildlife=[("cat", 14, .6, 1.9, lambda x, z, h: z > -110), ("goat", 7, 4, 40, lambda x, z, h: z < -60 and h > 14), ("horse", 2, 5, 40, lambda x, z, h: z < -80), ("hen", 6, 2, 9, lambda x, z, h: z < -40)],
    scatter=[dict(kind="stonepine", n=110, e=(4, 200), where=lambda x, z, h, s, e, n: (h > 8) * (s < .7) * (n > .44) * .8, space=9, scale=(.9, 1.4)),
             dict(kind="cypress", n=170, e=(2.5, 90), where=lambda x, z, h, s, e, n: (h > 6) * (n > .52) * .7, space=4.5, scale=(.8, 1.3)),
             dict(kind="olive", n=300, e=(3, 200), where=lambda x, z, h, s, e, n: (h > 5) * (s < .6) * (n > .38) * .7, space=5.2, scale=(.8, 1.2)),
             dict(kind="flowerbush", n=560, e=(.8, 24), where=lambda x, z, h, s, e, n: (h > 2.4) * .8, space=1.8, scale=(.7, 1.3)),
             dict(kind="bush", n=1100, e=(.8, 200), where=lambda x, z, h, s, e, n: (h > 2.6) * (n > .30), space=2.0, scale=(.7, 1.5)),
             dict(kind="rock", n=620, e=(3, 200), where=lambda x, z, h, s, e, n: ((vernara_cliffs(x, z) > .5) | (s > .8)) * (np.abs(x - 2) > 20) * (h > -2.5), space=3.4, scale=(1.4, 4.2))],
    theme=dict(
        grass=["#8aa24a", "#b4a954", "#5c8240"], road="cobble", walk="slabs", road_tint="#a08e7c", walk_tint="#cdb898", path_tint="#c39f70", rock_tint="#7f7a74", sand_tint="#d8c096",
        mats=dict(roof="#b8593a", wood="#70503a", trim="#f8ecd6", stone="#d3bb92", accents=["#2f6b4a", "#356a56", "#7a4a34"]),
        leaves=dict(olive=["#a9b878", "#4d6a4e"], cypress=["#5f8a48", "#1d4030"], stonepine=["#7fa04a", "#274a34"], bush=["#8eaa4c", "#33593a"], flowerbush=["#8aa84c", "#33593a"], vine=["#a4b848", "#4a6a30"]),
        blooms=["#e0439a", "#ffb05a"], water=["#46b4b4", "#0f4c74"], chop=.7, wild=["#fbf0c8", "#e8503f"],
        sun_az=236, sun_max=60, warmth=.35, haze="#a8b0dc", fog=.00055, mist=.0010, clouds=.30, particles="", lit_share=.80, grade=["#2350b8", "#d6bcd0", .50], fill=2.8, exposure=1.3, street_glow=.34, shadow_reach=.7, shadow_boxes=True, ambience="sea"),
)

# Small residents added after the scenery was planted.
LEVELS["porto"]["wildlife"] = [("cat", 10, .6, 2.2, lambda x, z, h: z > -30), ("goat", 6, 4, 30, lambda x, z, h: z < -40)]
LEVELS["tulpen"]["wildlife"] = [("cat", 6, .6, 1.8, lambda x, z, h: True), ("hen", 8, 3, 14, lambda x, z, h: True)]
LEVELS["alpen"]["wildlife"] = [("goat", 9, 3.5, 30, lambda x, z, h: h > 8), ("hen", 7, 2.2, 10, lambda x, z, h: True), ("cat", 4, .6, 2.0, lambda x, z, h: True)]
LEVELS["kasumi"]["wildlife"] = [("cat", 14, .6, 1.6, lambda x, z, h: True)]
LEVELS["nordlys"]["wildlife"] = [("reindeer", 13, 3.5, 40, lambda x, z, h: h > 2.5)]
LEVELS["tamrit"]["wildlife"] = [("cat", 9, .6, 1.9, lambda x, z, h: True), ("hen", 6, 2.0, 8, lambda x, z, h: True)]
