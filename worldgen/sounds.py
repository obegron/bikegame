"""Synthesises looping ambience and a small tune for every postcard.

    uv run --with numpy worldgen/sounds.py     needs ffmpeg; writes game/assets/audio/*.ogg
"""
import subprocess
import sys
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "game/assets/audio"
SR = 32000


def noise(n, seed, lo, hi, tilt=1.0):
    """Loopable band noise, shaped in the frequency domain."""
    f = np.fft.rfftfreq(n, 1 / SR)
    r = np.random.default_rng(seed)
    a = np.where((f > lo) & (f < hi), 1 / np.maximum(f, 20) ** tilt, 0)
    x = np.fft.irfft(a * np.exp(2j * np.pi * r.random(len(f))), n)
    return x / np.abs(x).max()


def swell(n, seed, cycles, lo=0.2):
    t = np.arange(n) / n * 2 * np.pi
    r = np.random.default_rng(seed)
    x = sum(np.sin(t * (c + k) + r.random() * 6.28) / (k + 1) for k, c in enumerate([cycles] * 3))
    x = (x - x.min()) / (x.max() - x.min())
    return lo + (1 - lo) * x


def add(out, at, x, gain, pan=0.0):
    i = (int(at * SR) + np.arange(len(x))) % len(out)
    out[i, 0] += x * gain * (1 - max(pan, 0)); out[i, 1] += x * gain * (1 + min(pan, 0))


def chirps(out, seed, count, f0, f1, seconds, gain):
    r = np.random.default_rng(seed)
    for _ in range(count):
        at, base, pan = r.uniform(0, seconds), r.uniform(f0, f1), r.uniform(-.8, .8)
        for k in range(r.integers(2, 7)):
            d = r.uniform(.05, .13); t = np.arange(int(d * SR)) / SR
            f = base * (1 + r.uniform(-.25, .3) * t / d + .04 * np.sin(2 * np.pi * r.uniform(18, 40) * t))
            add(out, at + k * r.uniform(.1, .17), np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 2, gain * r.uniform(.4, 1), pan)


def ambience(kind):
    s = 24
    n = s * SR
    o = np.zeros((n, 2))
    st = lambda a, b, g, env=1.0: o.__setitem__((slice(None), slice(None)), o + np.stack([a * env, b * env], 1) * g)
    wind = lambda g, c, hi=700: st(noise(n, 1, 60, hi), noise(n, 2, 60, hi), g, swell(n, 3, c, .35))
    if kind == "sea":
        st(noise(n, 4, 80, 5000, .7), noise(n, 5, 80, 5000, .7), .34, swell(n, 6, 4, .12) ** 1.6); wind(.12, 3); chirps(o, 7, 5, 1300, 1900, s, .05); chirps(o, 8, 12, 3200, 4600, s, .035)
    elif kind == "birds":
        wind(.12, 3); chirps(o, 9, 34, 2600, 5200, s, .07); chirps(o, 10, 8, 900, 1300, s, .05)
    elif kind == "alps":
        wind(.2, 3); chirps(o, 11, 12, 2800, 4800, s, .05)
        r = np.random.default_rng(12)
        for _ in range(26):  # cowbells
            t = np.arange(int(.9 * SR)) / SR; f = r.choice([523, 587, 659, 494]) * r.uniform(.99, 1.01)
            add(o, r.uniform(0, s), sum(np.sin(2 * np.pi * f * q * t) * np.exp(-t * d) for q, d in ((1, 6), (2.32, 9), (3.7, 14))), .028 * r.uniform(.3, 1), r.uniform(-.9, .9))
    elif kind == "rain":
        st(noise(n, 13, 500, 9000, .35), noise(n, 14, 500, 9000, .35), .20, swell(n, 15, 3, .7)); wind(.08, 2, 300)
        r = np.random.default_rng(16)
        for _ in range(420):
            t = np.arange(int(.05 * SR)) / SR; f = r.uniform(700, 2600)
            add(o, r.uniform(0, s), np.sin(2 * np.pi * f * (1 + 2 * t) * t) * np.exp(-t * 90), .05 * r.uniform(.2, 1), r.uniform(-1, 1))
    elif kind == "wind":
        wind(.5, 3, 900); st(noise(n, 17, 300, 1100, .2), noise(n, 18, 300, 1100, .2), .06, swell(n, 19, 5, .0) ** 2); st(noise(n, 20, 80, 1800, .8), noise(n, 21, 80, 1800, .8), .12, swell(n, 22, 4, .1) ** 2)
    else:
        wind(.26, 2, 500); chirps(o, 23, 10, 3000, 4200, s, .03); st(noise(n, 24, 4200, 5200, 0), noise(n, 25, 4200, 5200, 0), .02, swell(n, 26, 60, 0) ** 3)
    return o


def pluck(f, d, kind):
    t = np.arange(int(d * SR)) / SR
    if kind == "bell":
        return sum(a * np.sin(2 * np.pi * f * q * t) * np.exp(-t * k) for q, a, k in ((1, 1, 2.2), (2, .4, 3.5), (3.01, .22, 6), (5.4, .08, 9)))
    if kind == "pad":
        e = np.minimum(np.minimum(t / .9, 1), (d - t) / 1.1).clip(0, 1)
        return e * sum(np.sin(2 * np.pi * f * q * t + 1.2 * np.sin(2 * np.pi * .21 * t)) / (k + 1) ** 1.5 for k, q in enumerate((1, 1.004, 2, 3)))
    # soft plucked string
    return sum(np.sin(2 * np.pi * f * k * t * (1 + .0004 * k * k)) * np.exp(-t * (1.6 + .9 * k)) / k ** 1.25 for k in range(1, 9)) * np.minimum(t / .004, 1)


TUNES = {  # bpm, scale in semitones, chord roots, lead voice, base midi note
    "porto": (92, (0, 2, 4, 5, 7, 9, 11), (0, 5, 3, 4), "string", 57), "tulpen": (100, (0, 2, 4, 7, 9), (0, 3, 4, 0), "bell", 60),
    "alpen": (84, (0, 2, 4, 5, 7, 9, 11), (0, 4, 5, 3), "string", 55), "kasumi": (72, (0, 2, 3, 7, 8), (0, 3, 1, 4), "bell", 57),
    "nordlys": (62, (0, 2, 3, 5, 7, 10), (0, 5, 2, 4), "bell", 52), "tamrit": (88, (0, 1, 4, 5, 7, 8, 11), (0, 1, 0, 4), "string", 50),
    "mayari": (104, (0, 2, 4, 5, 7, 9, 11), (0, 3, 4, 0), "string", 60), "vernara": (96, (0, 2, 3, 5, 7, 8, 11), (0, 3, 4, 0), "string", 55),
}


def tune(name):
    bpm, scale, roots, voice, base = TUNES[name]
    beat, bars = 60 / bpm, 16
    n = int(bars * 4 * beat * SR)
    o = np.zeros((n, 2))
    r = np.random.default_rng(sum(map(ord, name)))
    hz = lambda deg: 440 * 2 ** ((base + 12 * (deg // len(scale)) + scale[deg % len(scale)] - 69) / 12)
    motif = [(int(r.integers(0, 6)), p) for p in sorted(r.choice(np.arange(0, 8), 5, replace=False))]
    for b in range(bars):
        root, at = roots[(b // 2) % 4], b * 4 * beat
        if b % 2 == 0:
            for k in (0, 2, 4):
                add(o, at, pluck(hz(root + k) / (1 if k else 2), 8 * beat + 1, "pad"), .05, (k - 2) * .25)
        for k, st in enumerate((0, 2, 4, 2, 5, 4, 2, 4)):
            if r.random() < .85:
                add(o, at + k * beat / 2 + r.normal(0, .006), pluck(hz(root + st), 1.6, "string"), .055 * r.uniform(.6, 1), -.35)
        if b % 4 != 3:
            for deg, pos in motif:
                add(o, at + pos * beat / 2 + r.normal(0, .008), pluck(hz(root + deg + len(scale) + (1 if b % 8 > 4 and pos > 4 else 0)), 2.4, voice), .10 * r.uniform(.7, 1), .3)
    wet = o.copy()  # a simple looped echo cloud
    for d, g in ((.23, .32), (.41, .24), (.67, .17), (.97, .11), (1.4, .07)):
        wet += np.roll(o[:, ::-1], int(d * SR), 0) * g
    return wet


def effects():
    t = lambda d: np.arange(int(d * SR)) / SR
    bell = lambda f, d=1.1: pluck(f, d, "bell")
    r = np.random.default_rng(5)
    mix = lambda *q: sum(np.pad(x, (int(a * SR), max(0, int(2.2 * SR) - len(x) - int(a * SR))))[: int(2.2 * SR)] for a, x in q)
    tick = r.normal(0, 1, len(t(.02))) * np.exp(-t(.02) * 420)
    free = np.zeros(int(.5 * SR))
    for k in range(6):
        i = int(k * SR / 12); free[i:i + len(tick)] += tick[: len(free) - i]
    thud = np.sin(2 * np.pi * 90 * t(.35) * np.exp(-t(.35) * 3)) * np.exp(-t(.35) * 11) + noise(len(t(.35)), 6, 100, 2500, .6) * np.exp(-t(.35) * 24) * .7
    return {"offer": mix((0, bell(1318)), (.13, bell(1568))) * .22, "accept": mix((0, bell(988)), (.09, bell(1318)), (.18, bell(1976))) * .2, "pickup": mix((0, thud * .5), (.05, bell(784)), (.17, bell(1175))) * .25,
            "deliver": mix((0, bell(784)), (.12, bell(988)), (.24, bell(1175)), (.38, bell(1568)), (.38, bell(784))) * .2, "bump": thud * .6, "freewheel": free * .12, "bell": mix((0, bell(2093, 1.6)), (.14, bell(2093, 1.6))) * .28,
            "tyres": noise(4 * SR, 8, 120, 2600, .55) * .5, "badge": mix(*[(i * .09, bell(523 * q)) for i, q in enumerate((1, 1.26, 1.5, 2, 2.52))]) * .16}


def write(name, x, quality=4):
    x = np.asarray(x)
    if x.ndim == 1:
        x = x[:, None]
    peak = np.abs(x).max()
    x = x * min(1, .92 / peak)
    wav = OUT / f"{name}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-c:a", "libvorbis", "-q:a", str(quality), str(OUT / f"{name}.ogg")], check=True)
    wav.unlink()


def job(j):
    kind, name = j
    if kind == "amb":
        a = ambience(name); write("amb_" + name, a / np.abs(a).max() * .8, 3)
    elif kind == "tune":
        a = tune(name); write("tune_" + name, a / np.abs(a).max() * .75, 4)
    else:
        for k, v in effects().items():
            write("fx_" + k, v)
    return name


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [("tune", k) for k in sys.argv[1:]] or [("amb", k) for k in ("sea", "birds", "alps", "rain", "wind", "desert")] + [("tune", k) for k in TUNES] + [("fx", "effects")]
    with ProcessPoolExecutor(6) as pool:
        print(list(pool.map(job, jobs)))
