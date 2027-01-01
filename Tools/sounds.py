#!/usr/bin/env python3
"""Makes every sound effect of the game (CB-17) from noise, sines and square waves: ours, no recording, no licence to follow. The same file every time.
  uv run --with numpy,scipy,soundfile python Tools/sounds.py make [name...]     writes Assets/Sounds/Effects and Assets/Sounds/Voices
  uv run --with numpy,scipy,soundfile python Tools/sounds.py check              what the repo has: length, loudness, peak, seam of the loops
Every one-shot is as loud as every other (its loudest 0.1 s at -14 dBFS), every loop too (-20 dBFS), so Sounds.kts alone says how loud each is in the game.
A shout is replaced by a recording by putting the file in its place, then taking its name out of VOICES: `make` would write over it. List it in docs/sounds.md."""
import os
import sys
import zlib

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

R = 44100
SHOT, LOOP, PEAK = -14.0, -20.0, -1.0           # dBFS


def noise(n, rng): return rng.standard_normal(n)
def t_of(s): return np.arange(int(s * R)) / R
def band(x, lo, hi, order=2): return sosfilt(butter(order, [lo, min(hi, R * 0.49)], "band", fs=R, output="sos"), x)
def fall(t, s): return np.exp(-t / s)
def soft(t, s): return np.clip(t / s, 0, 1)


def mix(*parts):
    """(at second, wave) pairs."""
    out = np.zeros(max(int(a * R) + len(x) for a, x in parts))
    for a, x in parts:
        out[int(a * R):int(a * R) + len(x)] += x
    return out


def unit(x): return x / max(np.abs(x).max(), 1e-9)


# ---- the mountain

def thump(s, hi, lo, decay):
    t = t_of(s)
    f = lo + (hi - lo) * np.exp(-t / (decay * 0.4))
    return np.sin(2 * np.pi * np.cumsum(f) / R) * fall(t, decay) * soft(t, 0.002)


def crunch(s, rng, lo=500, hi=5000, decay=0.08, grain=0.5):
    """Snow giving way: noise that comes in grains, thinning out."""
    t = t_of(s)
    x = band(noise(len(t), rng), lo, hi)
    g = np.repeat(rng.random(len(t) // 180 + 1) ** 3, 180)[:len(t)]
    g = np.convolve(g, np.ones(90) / 90, "same")
    return unit(x * ((1 - grain) + grain * 3 * g) * fall(t, decay) * soft(t, 0.003))


def rattle(s, rng, tones, decay):
    """Plastic and steel: a few damped tones that do not fit together."""
    t = t_of(s)
    return unit(sum(np.sin(2 * np.pi * f * t + rng.random() * 6) * fall(t, decay * (tones[0] / f) ** 0.6) * a
                    for f, a in zip(tones, (1, 0.7, 0.5, 0.4, 0.3))) * soft(t, 0.001))


def land(rng): return mix((0, 0.9 * thump(0.3, 120, 55, 0.06)), (0.005, 0.7 * crunch(0.35, rng, 400, 4500, 0.07)))
def land_big(rng):
    return mix((0, 1.1 * thump(0.5, 130, 42, 0.11)), (0.005, 0.8 * crunch(0.6, rng, 300, 5000, 0.13)),
               (0.01, 0.3 * rattle(0.35, rng, (310, 497, 823, 1290), 0.07)), (0.11, 0.3 * crunch(0.4, rng, 900, 6000, 0.1)))


def throw(rng):
    t = t_of(0.24)
    x, out = noise(len(t), rng), 0
    for i, f in enumerate((700, 1100, 1700, 2600)):         # the whoosh climbs
        out = out + band(x, f * 0.8, f * 1.25) * np.exp(-((t - 0.06 - 0.028 * i) / 0.035) ** 2)
    return out


def burst(rng): return mix((0, 0.35 * thump(0.12, 200, 110, 0.025)), (0, crunch(0.28, rng, 800, 7000, 0.045, 0.7)))
def hit(rng): return mix((0, 0.9 * thump(0.2, 260, 100, 0.045)), (0, 0.9 * crunch(0.35, rng, 600, 7500, 0.06, 0.5)), (0.07, 0.3 * crunch(0.3, rng, 1800, 9000, 0.07, 0.9)))
def kick(rng): return mix((0, thump(0.25, 210, 70, 0.05)), (0, 0.35 * band(noise(int(0.03 * R), rng), 1200, 6000) * fall(t_of(0.03), 0.006)), (0.012, 0.4 * rattle(0.25, rng, (390, 611, 980, 1480), 0.045)))
def tackle(rng):
    return mix((0, thump(0.4, 180, 55, 0.08)), (0.004, 0.5 * rattle(0.45, rng, (270, 433, 702, 1130, 1760), 0.09)),
               (0.05, 0.5 * thump(0.25, 140, 60, 0.05)), (0.05, 0.45 * crunch(0.4, rng, 500, 5000, 0.1)))


def crash(rng):
    crack = sum((mixed(0.9, at, a * band(noise(int(0.05 * R), rng), 700, 5000) * fall(t_of(0.05), 0.009)) for at, a in ((0, 1.2), (0.021, 0.8), (0.055, 0.6), (0.09, 0.35))), np.zeros(int(0.9 * R)))
    return mix((0, thump(0.5, 170, 48, 0.1)), (0, crack), (0.004, 0.55 * rattle(0.7, rng, (232, 377, 561, 1013, 1610), 0.13)),
               (0.12, 0.35 * crunch(0.75, rng, 700, 6000, 0.2, 0.8)))


def mixed(s, at, x):
    out = np.zeros(int(s * R))
    out[int(at * R):int(at * R) + len(x)] = x
    return out


def round_noise(s, rng, shape):
    """Noise whose end runs into its start: made of whole waves only. `shape`: how loud at each frequency."""
    n = int(s * R)
    f = np.fft.rfftfreq(n, 1 / R)
    spec = shape(np.maximum(f, 1.0)) * np.exp(2j * np.pi * rng.random(len(f)))
    spec[0] = 0
    return unit(np.fft.irfft(spec, n))


def hump(f, lo, hi, steep=2.0): return 1 / (1 + (lo / f) ** (2 * steep)) / (1 + (f / hi) ** (2 * steep)) / np.sqrt(f)


def swell(s, rng, lo, hi, depth):
    """A slow wandering between 1 - depth and 1 that goes round too."""
    x = round_noise(s, rng, lambda f: ((f >= lo) & (f <= hi)) * 1.0)
    return 1 - depth * (0.5 + 0.5 * x)


def glide(rng): return round_noise(6, rng, lambda f: hump(f, 260, 1300)) * swell(6, rng, 1, 14, 0.45)
def rush(rng): return round_noise(6, rng, lambda f: hump(f, 1700, 7500)) * swell(6, rng, 2, 22, 0.5)
def ride(rng): return glide(rng) + 0.5 * rush(rng)           # a rival's runners, all in one
def carve(rng): return round_noise(4, rng, lambda f: hump(f, 900, 4200)) * swell(4, rng, 18, 70, 0.9)
def ice(rng):
    x = round_noise(5, rng, lambda f: hump(f, 2400, 9000, 3) + 0.05 * sum(np.exp(-((f - c) / 25) ** 2) for c in (1310, 1985, 2890)) / np.sqrt(f) * 6)
    return x * swell(5, rng, 5, 45, 0.6)
def wind(rng):
    return sum(round_noise(10, rng, lambda f, c=c: np.exp(-((f - c) / (c * 0.22)) ** 2)) * swell(10, rng, 0.1, 0.7, 0.95) * a
               for c, a in ((210, 1), (330, 0.8), (520, 0.5), (800, 0.25)))
def avalanche(rng):
    low = round_noise(9, rng, lambda f: hump(f, 38, 170)) * swell(9, rng, 0.3, 5, 0.6)
    mid = round_noise(9, rng, lambda f: hump(f, 250, 1500)) * swell(9, rng, 3, 30, 0.95) ** 3
    return low + 0.5 * mid


# ---- the console: square, triangle and noise channels

HZ = {n: 440 * 2 ** ((i - 9) / 12) for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}
def hz(note): return HZ[note[:-1]] * 2 ** (int(note[-1]) - 4)


def square(f, s, duty=0.25, decay=None, to=None):
    t = t_of(s)
    n = f if to is None else f * (to / f) ** (t / s)
    x = np.where(np.cumsum(np.full(len(t), 1.0) * n / R) % 1 < duty, 1.0, -1.0) - (2 * duty - 1)
    e = np.round(15 * (np.ones(len(t)) if decay is None else fall(t, decay))) / 15          # 16 steps of volume, as the chip has
    return sosfilt(butter(1, 9000, fs=R, output="sos"), x * e * np.clip((s - t) / 0.004, 0, 1))


def triangle(f, s): return (2 * np.abs(2 * ((t_of(s) * f) % 1) - 1) - 1) * np.clip((s - t_of(s)) / 0.01, 0, 1)


def tune(notes, step, duty=0.25, last=3, bass=None):
    parts, at = [], 0.0
    for i, n in enumerate(notes):
        long = last if i == len(notes) - 1 else 1
        if n: parts.append((at, square(hz(n), step * long, duty, 0.07 if long == 1 else 0.16)))
        at += step * long
    return mix(*parts, *([(0, 0.8 * triangle(hz(bass), step * len(notes)))] if bass else []))


# The songs are in D, D minor, G minor and A minor: D, G, A and E fit all of them, so these tunes have no third.
CONSOLE = {
    "count": lambda: square(hz("A4"), 0.16, 0.5, 0.1),
    "go": lambda: mix((0, square(hz("A5"), 0.5, 0.5, 0.2)), (0, 0.5 * square(hz("D5"), 0.5, 0.25, 0.2))),
    "gate": lambda: tune(["A5", "D6"], 0.055, 0.25, 2),
    "gate_missed": lambda: mix((0, square(hz("D4"), 0.14, 0.5)), (0.16, square(hz("G3"), 0.24, 0.5, 0.2))),
    "place_up": lambda: tune(["D5", "G5", "A5"], 0.05, 0.125, 2),
    "place_down": lambda: tune(["A4", "G4", "D4"], 0.06, 0.125, 2),
    "refill": lambda: tune(["D5", "A5", "D6", "A6"], 0.04, 0.5, 2),
    "warning": lambda: mix(*[(i * 0.2, square(hz("A4"), 0.18, 0.5, None, hz("D5"))) for i in range(3)]),
    "finish": lambda: tune(["D5", "D5", "D5", "G5", "A5", "D6"], 0.085, 0.25, 5, "D3"),
    "medal_gold": lambda: tune(["D5", "G5", "A5", "D6", "A5", "D6", "G6", "A6"], 0.085, 0.25, 6, "D3"),
    "medal_silver": lambda: tune(["D5", "G5", "A5", "D6", "A5", "D6"], 0.095, 0.25, 5, "D3"),
    "medal_bronze": lambda: tune(["D5", "G5", "A5", "D6"], 0.105, 0.25, 4, "D3"),
    "medal_none": lambda: tune(["A4", "G4", "E4", "D4"], 0.13, 0.5, 3, "D3"),
    "menu_move": lambda: square(hz("E5"), 0.045, 0.25, 0.03),
    "menu_choose": lambda: tune(["A5", "E6"], 0.05, 0.25, 2),
    "menu_back": lambda: tune(["E5", "A4"], 0.05, 0.25, 2),
    "menu_locked": lambda: mix((0, square(hz("A3"), 0.07, 0.5)), (0.09, square(hz("A3"), 0.11, 0.5))),
}

# ---- the kids: a buzzing throat and four resonances that move from sound to sound

MOUTH = {"a": (730, 1090, 2440), "o": (570, 840, 2410), "u": (320, 870, 2240), "i": (290, 2250, 3010), "n": (260, 1250, 2300), "b": (250, 800, 2200)}


def voice(points, pitch, size, rng):
    """points: (second, mouth, throat, breath, hiss, pitch): each goes over into the next. size: 1 is a man's mouth, a kid's is about 1.35."""
    T = np.array([p[0] for p in points])
    t = t_of(T[-1])
    def line(v): return np.interp(t, T, v)
    forms = np.array([line([MOUTH[p[1]][k] * size for p in points]) for k in range(3)] + [np.full(len(t), 3900 * size)])
    f0 = line([p[5] for p in points]) * pitch * (1 + 0.012 * np.sin(2 * np.pi * 6.1 * t) + 0.006 * np.cumsum(noise(len(t), rng)) / np.sqrt(np.arange(1, len(t) + 1)))
    ph = np.cumsum(f0 / R) % 1
    glottis = np.where(ph < 0.6, 0.5 - 0.5 * np.cos(np.pi * ph / 0.6), 0.5 + 0.5 * np.cos(np.pi * (ph - 0.6) / 0.16) * (ph < 0.76) - 0.5 * (ph >= 0.76))
    src = np.diff(glottis, prepend=0)
    x = unit(src) * line([p[2] for p in points]) + 0.35 * noise(len(t), rng) * line([p[3] for p in points])
    out = np.zeros(len(t))
    for k, (wide, loud) in enumerate(((90, 1.0), (120, 0.75), (190, 0.45), (280, 0.25))):
        r = np.exp(-np.pi * wide * size / R)
        c = 2 * r * np.cos(2 * np.pi * np.minimum(forms[k], R * 0.45) / R)
        y1 = y2 = 0.0
        y = np.empty(len(t))
        gain = (1 - r) * np.sqrt(1 - c / (r * 2) * c / (r * 2) + 0.01) * 2
        for i in range(len(t)):
            v = x[i] * gain[i] + c[i] * y1 - r * r * y2
            y2, y1, y[i] = y1, v, v
        out += unit(y) * loud * (1 if k % 2 == 0 else -1)
    hiss = band(noise(len(t), rng), 3500, 11000) * line([p[4] for p in points]) * 0.25
    return (unit(out) * np.clip(np.convolve(line([max(p[2], p[3]) for p in points]), np.ones(200) / 200, "same") * 1.5, 0, 1) + hiss) * np.clip((t[-1] - t) / 0.03, 0, 1) * soft(t, 0.005)


WORDS = {       # second, mouth, throat, breath, hiss, pitch (Hz)
    "banzai": [(0, "b", .1, 0, 0, 300), (.03, "b", .3, 0, 0, 310), (.06, "a", 1, .05, 0, 330), (.2, "a", 1, .05, 0, 350), (.25, "n", .5, 0, 0, 350), (.3, "n", .5, 0, .2, 350),
               (.33, "i", .4, .1, .9, 360), (.4, "i", .4, .1, .9, 380), (.45, "a", 1, .05, 0, 430), (.68, "a", 1, .08, 0, 470), (.82, "i", 1, .08, 0, 450), (1.1, "i", .6, .1, 0, 400), (1.2, "i", 0, 0, 0, 380)],
    "yahoo": [(0, "i", .3, 0, 0, 340), (.06, "i", .9, 0, 0, 360), (.13, "a", 1, .05, 0, 400), (.3, "a", 1, .05, 0, 430), (.34, "a", .1, .8, 0, 450), (.4, "u", .2, .8, 0, 520),
              (.46, "u", 1, .1, 0, 570), (.8, "u", 1, .1, 0, 540), (1.0, "u", 0, .1, 0, 440)],
    "whoa": [(0, "u", .4, .1, 0, 400), (.08, "u", 1, .1, 0, 460), (.2, "o", 1, .1, 0, 510), (.45, "a", 1, .15, 0, 440), (.7, "o", 1, .15, 0, 340), (.9, "o", 0, .1, 0, 290)],
    "laugh": [p for i, (f, a) in enumerate(((430, .8), (450, 1), (410, 1), (380, .9), (340, .7)))
              for p in ((i * .15, "a", 0, .5, 0, f), (i * .15 + .045, "a", .9 * a, .25, 0, f * 1.05), (i * .15 + .1, "a", .8 * a, .2, 0, f), (i * .15 + .135, "a", 0, .25, 0, f * .9))] + [(.8, "a", 0, 0, 0, 300)],
    "ouch": [(0, "a", .5, .1, 0, 470), (.04, "a", 1, .1, 0, 520), (.16, "a", 1, .05, 0, 450), (.27, "u", .7, 0, 0, 360), (.3, "u", 0, 0, 0, 340), (.33, "i", 0, 0, 1.2, 340), (.42, "i", 0, 0, .7, 340), (.5, "i", 0, 0, 0, 340)],
}
KIDS = {"1": (1.0, 1.34), "2": (0.84, 1.26)}           # pitch, size of the mouth

SHOTS = {"land_1": land, "land_2": land, "land_big_1": land_big, "land_big_2": land_big, "throw_1": throw, "throw_2": throw, "burst_1": burst, "burst_2": burst, "burst_3": burst,
         "hit_1": hit, "hit_2": hit, "kick_1": kick, "kick_2": kick, "tackle_1": tackle, "tackle_2": tackle, "crash_1": crash, "crash_2": crash}
LOOPS = {"glide": glide, "rush": rush, "ride": ride, "carve": carve, "ice": ice, "wind": wind, "avalanche": avalanche}
VOICES = [f"{w}_{k}" for w in WORDS for k in KIDS]


def loudest(x, s=0.1):
    n = min(int(s * R), len(x))
    return 10 * np.log10(np.convolve(x ** 2, np.ones(n) / n, "valid").max() + 1e-12)


def level(x, target):
    """Up to `target`; what sticks out above PEAK is rounded off, and that again until both hold."""
    top = 10 ** (PEAK / 20)
    for _ in range(30):
        x = x * 10 ** ((target - loudest(x)) / 20)
        if np.abs(x).max() <= top: return x
        x = np.where(np.abs(x) > 0.6, np.sign(x) * (0.6 + (top - 0.62) * np.tanh((np.abs(x) - 0.6) / (top - 0.62))), x)
    return x


def make(names):
    todo = {**{n: "Effects" for n in [*SHOTS, *LOOPS, *CONSOLE]}, **{n: "Voices" for n in VOICES}}
    for name, folder in todo.items():
        if names and name not in names: continue
        rng = np.random.default_rng(zlib.crc32(name.encode()))
        if name in LOOPS:
            x = LOOPS[name](rng)
            x = x * 10 ** (LOOP / 20) / np.sqrt((x ** 2).mean())
        elif name in SHOTS: x = level(SHOTS[name](rng), SHOT)
        elif name in CONSOLE: x = level(CONSOLE[name]() * 0.5, SHOT)
        else:
            word, kid = name.rsplit("_", 1)
            x = level(voice(WORDS[word], *KIDS[kid], rng), SHOT)
        if name not in LOOPS:
            n = int(0.004 * R)
            x[-n:] *= np.linspace(1, 0, n)
        os.makedirs(f"Assets/Sounds/{folder}", exist_ok=True)
        # Loops and short ones alike as WAV: no padding at the ends, nothing to decode.
        sf.write(f"Assets/Sounds/{folder}/{name}.wav", x, R, subtype="PCM_16")
    check()


def check():
    for folder in ("Effects", "Voices"):
        for f in sorted(os.listdir(f"Assets/Sounds/{folder}")):
            if f.endswith(".meta"): continue
            x, r = sf.read(f"Assets/Sounds/{folder}/{f}")
            m = x if x.ndim == 1 else x.mean(1)
            usual = np.percentile(np.abs(np.diff(m)), 99)
            print(f"{folder}/{f:18s} {len(m) / r:6.2f} s  loudest 0.1 s {loudest(m):6.1f} dB  peak {20 * np.log10(np.abs(m).max() + 1e-9):5.1f} dB"
                  + (f"  seam {abs(m[0] - m[-1]):.3f} (usual up to {usual:.3f})" if f.split(".")[0] in LOOPS else ""))


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]: make(sys.argv[2:])
    elif sys.argv[1:] == ["check"]: check()
    else: sys.exit(__doc__)
