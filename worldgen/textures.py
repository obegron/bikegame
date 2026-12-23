"""Paints every tileable surface used by the postcard worlds.

    uv run --with numpy --with scipy --with pillow worldgen/textures.py

Each surface becomes two files in game/assets/paint:
    <name>_a.png  RGB = tone centred on mid grey (multiplied by a tint), A = height
    <name>_n.png  tangent-space normal (OpenGL convention)
Everything is original and generated from a fixed seed.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parents[1] / "game/assets/paint"
N = 1024
Y, X = np.mgrid[0:N, 0:N] / N


def norm(a, lo=0.0, hi=1.0):
    a = a - a.min()
    return lo + (hi - lo) * a / max(a.max(), 1e-9)


def fbm(seed, freq=4, falloff=1.9, stretch=(1, 1)):
    """Tileable noise: a power-law spectrum above `freq` cycles per tile."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((N, N)))
    ky, kx = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing="ij")
    k = np.hypot(kx * stretch[0], ky * stretch[1])
    amp = np.where(k < freq * 0.5, 0, 1 / np.maximum(k, freq) ** falloff)
    a = np.fft.ifft2(f * amp).real
    return np.clip(a / a.std() * 0.18 + 0.5, 0, 1)


def voronoi(points):
    """Periodic voronoi: nearest id, F1, F2 (in tile units)."""
    tiled = np.concatenate([points + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    d, i = cKDTree(tiled).query(np.stack([X, Y], -1).reshape(-1, 2), k=2, workers=2)
    return (i[:, 0] % len(points)).reshape(N, N), d[:, 0].reshape(N, N), d[:, 1].reshape(N, N)


def brush_mask(length, width, rng):
    """One bristly stroke."""
    y, x = np.mgrid[-1:1:width * 1j, -1:1:length * 1j]
    body = np.clip((1 - x**2) * 3, 0, 1) * np.clip((1 - y**2) * 2.4, 0, 1)
    bristle = nd.gaussian_filter1d(rng.random(width), 0.9)
    bristle = norm(bristle, 0.45, 1)[:, None]
    return body * bristle


def paint(img, seed, strokes=5200, length=70, width=20, angle=None, jitter=0.05, strength=0.85):
    """Repaint an RGB image out of brush strokes, wrapping at the borders."""
    rng = np.random.default_rng(seed)
    out = img.copy()
    masks = []
    for a in np.linspace(0, 180, 24, endpoint=False):
        m = Image.fromarray((brush_mask(length, width, rng) * 255).astype(np.uint8))
        masks.append(np.asarray(m.rotate(a, expand=True, resample=Image.BILINEAR)) / 255.0)
    for _ in range(strokes):
        cy, cx = rng.integers(0, N, 2)
        a = rng.integers(24) if angle is None else int(((angle + rng.normal(0, 16)) % 180) / 7.5) % 24
        m = masks[a]
        h, w = m.shape
        ys, xs = (np.arange(h) + cy - h // 2) % N, (np.arange(w) + cx - w // 2) % N
        color = img[cy, cx] + rng.normal(0, jitter)
        ix = np.ix_(ys, xs)
        out[ix] += (color - out[ix]) * (m * strength)[..., None]
    return out


def save(name, tone, height, normal_strength=3.0):
    if tone.ndim == 2:
        tone = np.repeat(tone[..., None], 3, -1)
    tone = tone * (0.5 / tone.mean())
    rgba = np.dstack([np.clip(tone, 0, 1), np.clip(height, 0, 1)])
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").save(OUT / f"{name}_a.png")
    h = nd.gaussian_filter(height, 0.8, mode="wrap") * normal_strength * 12
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    n = np.dstack([-dx, dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8), "RGB").save(OUT / f"{name}_n.png")


def tint(gray, warm=0.0):
    """Grey to a slightly temperature-shifted RGB, so shadows are never dead."""
    g = gray[..., None]
    return g * np.array([1 + warm, 1.0, 1 - warm]) + (0.5 - g) * np.array([-0.05, 0.0, 0.10])


# --------------------------------------------------------------- the surfaces

def cobble():
    rng = np.random.default_rng(1)
    rows, cols = 14, 11
    pts = np.array([((c + 0.5 * (r % 2) + rng.normal(0, 0.10)) / cols, (r + 0.5 + rng.normal(0, 0.08)) / rows)
                    for r in range(rows + rows % 2) for c in range(cols)]) % 1.0
    i, f1, f2 = voronoi(pts)
    edge = f2 - f1
    stone = np.clip(edge * 38, 0, 1) ** 0.5
    dome = np.clip(1 - (f1 * 15) ** 2, 0, 1)
    height = stone * (0.62 + 0.3 * dome) + fbm(11, 20) * 0.08
    tone = rng.uniform(0.40, 0.66, len(pts))[i]
    hue = rng.normal(0, 0.022, len(pts))[i]
    img = tint(tone * (0.5 + 0.5 * stone))
    img[..., 0] += hue
    img[..., 2] -= hue
    save("cobble", paint(img, 1, 5200, 34, 12, jitter=0.03), height, 3.2)


def slabs():
    rng = np.random.default_rng(2)
    rows = 6
    tone = np.zeros((N, N)); gap = np.ones((N, N))
    warp = (fbm(22, 6) - 0.5) * 0.010
    for r in range(rows):
        cuts = np.sort((np.arange(4) + rng.uniform(-0.22, 0.22, 4)) / 4 + rng.random() * 0.25) % 1
        cuts = np.sort(cuts)
        m = (((Y + warp) % 1) * rows).astype(int) % rows == r
        k = np.searchsorted(cuts, (X + warp) % 1) % 4
        tone[m] = rng.uniform(0.43, 0.6, 4)[k][m]
        d = np.min([np.abs(((X + warp - c + 0.5) % 1) - 0.5) for c in cuts], 0)
        gap[m] = np.clip(d * 140, 0, 1)[m]
    fy = ((Y + warp) % (1 / rows)) * rows
    gap = np.minimum(gap, np.clip(np.minimum(fy, 1 - fy) * 24, 0, 1))
    save("slabs", paint(tint(tone * (0.6 + 0.4 * gap), 0.02), 2, 4200, 60, 20, jitter=0.03),
         gap * 0.8 + fbm(23, 12) * 0.15, 2.0)


def courses(name, seed, rows, per_row, mortar, depth, lo, hi, hue, wobble, strokes=(40, 13)):
    """Bricks and coursed stone share one generator."""
    rng = np.random.default_rng(seed)
    warp_y = (fbm(seed * 7, 5) - 0.5) * wobble / rows * 2
    warp_x = (fbm(seed * 7 + 1, 5) - 0.5) * wobble / rows * 2
    y = ((Y + warp_y) % 1) * rows
    r = y.astype(int) % rows
    fy = y % 1
    offset = np.where(r % 2, 0.5, 0.0) + rng.uniform(-wobble, wobble, rows)[r] * 0.4
    x = ((X + warp_x) % 1) * per_row + offset
    c = np.floor(x).astype(int) % per_row
    fx = x % 1
    aspect = rows / per_row
    d = np.minimum(np.minimum(fy, 1 - fy), np.minimum(fx, 1 - fx) * aspect)
    body = np.clip((d - mortar) * 9, 0, 1) ** 0.6
    ids = r * per_row + c
    tone = rng.uniform(lo, hi, rows * per_row)[ids]
    shift = rng.normal(0, hue, rows * per_row)[ids]
    img = tint(tone * body + 0.66 * (1 - body))
    img[..., 0] += shift * body
    img[..., 2] -= shift * body
    save(name, paint(img, seed, 6000, *strokes, angle=0, jitter=0.03, strength=0.7),
         body * depth + fbm(seed * 7 + 2, 16) * 0.2 + rng.uniform(0, 0.15, rows * per_row)[ids], 2.4)


def brick():
    courses("brick", 3, 16, 6, 0.07, 0.6, 0.34, 0.60, 0.035, 0.05, (30, 9))


def stone():
    courses("stone", 4, 7, 4, 0.05, 0.75, 0.40, 0.62, 0.03, 0.34, (56, 20))


def tiles():
    """Barrel roof tiles: UV.y runs down the slope."""
    rng = np.random.default_rng(5)
    cols, rows = 12, 8
    x, y = X * cols, Y * rows
    c, r = x.astype(int), y.astype(int)
    fx, fy = x % 1 - 0.5, y % 1
    barrel = np.sqrt(np.clip(1 - (fx * 2.1) ** 2, 0, 1))
    height = barrel * 0.7 + fy * 0.28
    lip = np.clip((1 - fy) * 9, 0, 1)
    tone = rng.uniform(0.38, 0.64, cols * rows)[r * cols + c] * (0.55 + 0.45 * barrel) * (0.72 + 0.28 * lip)
    img = tint(tone, 0.02)
    hue = rng.normal(0, 0.045, cols * rows)[r * cols + c]
    img[..., 1] += hue * 0.25
    img[..., 2] -= hue * 0.35
    img += ((fbm(52, 5) - 0.5) * 0.22)[..., None]
    save("tiles", paint(img, 5, 6000, 36, 13, angle=90, jitter=0.035, strength=0.7), height, 3.4)


def shingle():
    """Slate and timber shingles."""
    rng = np.random.default_rng(6)
    rows, cols = 12, 9
    y = Y * rows
    r = y.astype(int)
    x = X * cols + np.where(r % 2, 0.5, 0) + rng.uniform(-0.2, 0.2, rows)[r]
    c = np.floor(x).astype(int) % cols
    fx, fy = x % 1, y % 1
    gap = np.clip(np.minimum(fx, 1 - fx) * 22, 0, 1)
    ids = r * cols + c
    tone = rng.uniform(0.38, 0.62, rows * cols)[ids] * (0.7 + 0.3 * gap) * (0.6 + 0.4 * np.clip((1 - fy) * 7, 0, 1))
    save("shingle", paint(tint(tone), 6, 6000, 44, 13, angle=90, jitter=0.03, strength=0.7),
         (fy * 0.6 + 0.2 + rng.uniform(0, 0.12, rows * cols)[ids]) * gap, 2.6)


def planks():
    """Boards run along UV.y."""
    rng = np.random.default_rng(7)
    cols = 7
    x = X * cols
    c = x.astype(int)
    fx = x % 1
    gap = np.clip(np.minimum(fx, 1 - fx) * 20, 0, 1)
    grain = fbm(71, 10, 1.3, (1, 9))
    tone = (rng.uniform(0.42, 0.6, cols)[c] + (grain - 0.5) * 0.35) * (0.5 + 0.5 * gap)
    save("planks", paint(tint(tone, 0.03), 7, 5200, 96, 9, angle=90, jitter=0.02, strength=0.75),
         gap * 0.7 + grain * 0.3, 2.2)


def plaster():
    broad, mid = fbm(81, 3, 2.2), fbm(82, 9, 1.7)
    tone = 0.5 + (broad - 0.5) * 0.24 + (mid - 0.5) * 0.12
    img = tint(tone, 0.012)
    save("plaster", paint(img, 8, 4600, 110, 34, jitter=0.022, strength=0.65),
         0.5 + (fbm(83, 14, 1.4) - 0.5) * 0.8, 0.8)


def asphalt():
    tone = 0.5 + (fbm(91, 4) - 0.5) * 0.22 + (np.random.default_rng(9).random((N, N)) - 0.5) * 0.10
    save("asphalt", paint(tint(tone), 9, 2600, 90, 26, jitter=0.03, strength=0.45),
         fbm(92, 60, 1.0), 0.8)


def gravel():
    rng = np.random.default_rng(10)
    i, f1, f2 = voronoi(rng.random((1500, 2)))
    peb = np.clip((f2 - f1) * 90, 0, 1)
    tone = rng.uniform(0.40, 0.62, 1500)[i] * (0.72 + 0.28 * peb) + (fbm(101, 4) - 0.5) * 0.25
    save("gravel", paint(tint(tone, 0.03), 10, 3600, 60, 22, jitter=0.03, strength=0.45), peb, 1.4)


def rock():
    a = np.abs(fbm(111, 4, 1.8, (0.7, 1.6)) - 0.5) * 2
    b = np.abs(fbm(112, 9, 1.8, (0.6, 1.8)) - 0.5) * 2
    h = 1 - np.clip(a * 1.5, 0, 1) * 0.6 - np.clip(b * 1.4, 0, 1) * 0.35
    tone = 0.36 + 0.26 * (1 - h) + (fbm(113, 3) - 0.5) * 0.22
    save("rock", paint(tint(tone), 11, 4600, 90, 26, angle=12, jitter=0.05), 1 - h, 3.4)


def noise():
    """Channel-packed utility noise: broad, brushed, cellular, fine."""
    base = np.repeat(fbm(121, 5, 1.6)[..., None], 3, -1)
    brushed = norm(paint(base, 12, 5200, 80, 24, jitter=0.09)[..., 0])
    _, f1, _ = voronoi(np.random.default_rng(122).random((260, 2)))
    packed = np.dstack([norm(fbm(123, 2, 2.0)), brushed, norm(f1), norm(fbm(124, 32, 0.9))])
    Image.fromarray((packed * 255).astype(np.uint8), "RGBA").save(OUT / "noise.png")


# ------------------------------------------------------------- foliage cards

def leaf_shape(draw, cx, cy, ang, length, width, fill):
    t = np.linspace(0, 1, 12)
    w = np.sin(np.pi * t ** 0.8) * width
    ca, sa = np.cos(ang), np.sin(ang)
    side = [(cx + ca * length * a - sa * b, cy + sa * length * a + ca * b) for a, b in zip(t, w)]
    back = [(cx + ca * length * a + sa * b, cy + sa * length * a - ca * b) for a, b in zip(t, w)]
    draw.polygon(side + back[::-1], fill=fill)


def card(name, seed, count, length, width, spread, kind="leaf", size=512):
    """Alpha card: RGB = tone per leaf, A = coverage."""
    rng = np.random.default_rng(seed)
    S = size * 2
    img = Image.new("RGBA", (S, S), (118, 118, 118, 0))
    d = ImageDraw.Draw(img)
    for k in range(count):
        p = k / count
        r = spread * S * 0.5 * np.sqrt(rng.random()) * (1.0 - 0.15 * p)
        a = rng.random() * 2 * np.pi
        cx, cy = S / 2 + np.cos(a) * r, S / 2 + np.sin(a) * r
        # Later strokes sit on top and are lighter: painted depth.
        v = int(np.clip(70 + 105 * p + rng.normal(0, 14), 30, 215))
        fill = (v, v, v, 255)
        if kind == "leaf":
            leaf_shape(d, cx, cy, a + rng.normal(0, 0.9), length * S * rng.uniform(0.7, 1.2), width * S * rng.uniform(0.7, 1.1), fill)
        elif kind == "blossom":
            q = width * S * rng.uniform(0.7, 1.2)
            for j in range(5):
                b = j * 2 * np.pi / 5 + a
                d.ellipse([cx + np.cos(b) * q * .7 - q * .62, cy + np.sin(b) * q * .7 - q * .62,
                           cx + np.cos(b) * q * .7 + q * .62, cy + np.sin(b) * q * .7 + q * .62], fill=fill)
            c = max(v - 50, 0)
            d.ellipse([cx - q * .3, cy - q * .3, cx + q * .3, cy + q * .3], fill=(c, c, c, 255))
    save_card(img, name, size)


def save_card(img, name, size):
    img = img.resize((size, size), Image.LANCZOS)
    a = np.asarray(img).astype(float)
    # Bleed colour under the transparent area so mipmaps never fringe.
    mask = a[..., 3] > 100
    idx = nd.distance_transform_edt(~mask, return_distances=False, return_indices=True)
    a[..., :3] = a[idx[0], idx[1], :3]
    Image.fromarray(a.astype(np.uint8), "RGBA").save(OUT / f"{name}.png")


def bough():
    """A drooping conifer bough: stem at the left edge, tip at the right."""
    rng = np.random.default_rng(141)
    S = 1024
    img = Image.new("RGBA", (S, S), (110, 110, 110, 0))
    d = ImageDraw.Draw(img)
    for layer in range(3):
        for t in np.linspace(0.0, 0.97, 60):
            reach = (0.46 * (1 - t) ** 0.7 + 0.05) * S * (1 - 0.18 * layer)
            for s in (-1, 1):
                v = int(np.clip(66 + 42 * layer + rng.normal(0, 14), 30, 210))
                leaf_shape(d, t * S, S / 2 + rng.normal(0, 8), s * rng.uniform(0.75, 1.25), reach * rng.uniform(0.7, 1.0), 9, (v, v, v, 255))
    d.line([(0, S / 2), (S * 0.96, S / 2)], fill=(84, 80, 76, 255), width=11)
    save_card(img, "leaf_bough", 512)


def frond():
    """Palm frond: stem at the left edge."""
    rng = np.random.default_rng(142)
    S = 1024
    img = Image.new("RGBA", (S, S), (110, 110, 110, 0))
    d = ImageDraw.Draw(img)
    for t in np.linspace(0.06, 0.98, 74):
        reach = np.sin(np.pi * min(1, t * 0.8 + 0.2)) ** 0.6 * 0.47 * S
        for s in (-1, 1):
            v = int(np.clip(rng.normal(125, 24), 40, 215))
            leaf_shape(d, t * S, S / 2, s * rng.uniform(0.85, 1.1), reach * rng.uniform(0.85, 1.0), 10, (v, v, v, 255))
    d.line([(0, S / 2), (S * 0.98, S / 2)], fill=(170, 165, 140, 255), width=13)
    save_card(img, "leaf_frond", 512)


def cards():
    card("leaf_round", 131, 420, 0.12, 0.030, 0.80)
    card("leaf_small", 132, 900, 0.075, 0.016, 0.84)
    card("leaf_blossom", 133, 420, 0.05, 0.026, 0.84, "blossom")
    bough()
    frond()


JOBS = [cobble, slabs, brick, stone, tiles, shingle, planks, plaster, asphalt, gravel, rock, noise, cards]


def run(i):
    JOBS[i]()
    return JOBS[i].__name__


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        for done in pool.map(run, range(len(JOBS))):
            print("painted", done)
