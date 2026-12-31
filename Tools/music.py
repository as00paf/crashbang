#!/usr/bin/env python3
"""Cuts the owner's songs (CB-17) into the loops of Assets/Sounds/Music. The songs themselves are not in the repo.
  uv run --with numpy,scipy,soundfile,pyloudnorm python Tools/music.py make <folder of the songs>      then skate batch . .work/music.jsonl
  uv run --with numpy,scipy,soundfile,pyloudnorm python Tools/music.py check      the loops as they are in the repo: length, loudness, peak, seam
A loop is cut where the song repeats itself: what follows `end` is the same music as what follows `start`. What comes before `start` is played once
(the sound's loopStart in its .meta); the last FADE seconds before `end` blend into those before `start`, so the jump back has no step."""
import json
import os
import sys

import numpy as np
import pyloudnorm
import soundfile as sf
from scipy.signal import resample_poly

OUT = "Assets/Sounds/Music"
LOUDNESS, PEAK, FADE = -16.0, -1.0, 0.03        # LUFS, dBTP, seconds
# loop: song, beats a minute, time of the first beat, the beat the loop starts at, its beats, keep what comes before
SONGS = {
    "menu": ("crashbang_menu", 112.0, 0.5, 0, 96, False),
    "day_1": ("crashbang1", 125.3, 0.021, 44, 96, True),
    "day_2": ("crashbang2", 116.04, 0.474, 72, 100, True),
    "night_1": ("crashbang3", 112.62, 0.103, 20, 64, True),
    "night_2": ("crashbang4", 115.56, 0.107, 1, 96, False),
}


def db(v):
    return 20 * np.log10(max(v, 1e-9))


def true_peak(x):
    return db(np.abs(resample_poly(x, 4, 1, axis=0)).max())


def onsets(m, rate, hop):
    """How much louder each hop is than the last, over three bands made by differences: enough to line two beats up."""
    out = 0
    for band in (m, np.diff(m, prepend=0)):
        e = np.sqrt(np.convolve(band ** 2, np.ones(hop * 4) / hop / 4, "same")[::hop])
        out = out + np.clip(np.diff(np.log(e + 1e-3), prepend=0), 0, None)
    return out


def align(m, rate, a, b):
    """Moves b by up to 25 ms to where its next four beats start like a's do; then by up to 1 ms to where the waves agree best."""
    hop, n, slack = 24, int(2.5 * rate), int(0.025 * rate)
    ea, eb = onsets(m[a:a + n], rate, hop), onsets(m[b - slack:b + n + slack], rate, hop)
    k = max(range(len(eb) - len(ea)), key=lambda i: np.dot(ea, eb[i:i + len(ea)]))
    b += k * hop - slack
    w, near = int(0.06 * rate), int(0.001 * rate)
    ra = m[a - min(a, w):a + w]
    def fit(d):
        rb = m[b + d - min(a, w):b + d + w]
        return np.dot(ra, rb) / np.sqrt(np.dot(ra, ra) * np.dot(rb, rb))
    d = max(range(-near, near + 1), key=fit)
    return b + d, fit(d)


def seam(x, rate, start):
    """The jump from the end back to `start`: the step, against the steps of the music around it; the level of the 50 ms on both sides."""
    y = np.concatenate([x[-rate:], x[start:start + rate]])
    steps = np.abs(np.diff(y, axis=0)).max(1)
    j = rate - 1
    level = lambda z: round(float(db(np.sqrt((z ** 2).mean()))), 1)
    w = rate // 20
    return round(float(steps[j]), 4), round(float(np.percentile(steps[j - rate // 4:j + rate // 4], 99)), 4), level(y[rate - w:rate]), level(y[rate:rate + w])


def make(folder):
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(".work", exist_ok=True)
    ops = open(".work/music.jsonl", "w", encoding="utf-8")          # the import settings: streamed, on the Music bus, where the loop starts
    for name, (song, bpm, first, beat, beats, intro) in SONGS.items():
        x, rate = sf.read(f"{folder}/{song}.mp3")
        a = round((first + beat * 60 / bpm - 0.008) * rate)            # just before the beat, not on its attack
        b, fit = align(x.mean(1), rate, a, a + round(beats * 60 / bpm * rate))
        f = round(FADE * rate)
        g = np.linspace(0, 1, f)[:, None]
        x[b - f:b] = x[b - f:b] * np.cos(g * np.pi / 2) ** (2 if fit > 0.5 else 1) + x[a - f:a] * np.sin(g * np.pi / 2) ** (2 if fit > 0.5 else 1)
        cut = x[0 if intro else a:b]
        start = a if intro else 0
        cut = cut * 10 ** ((LOUDNESS - pyloudnorm.Meter(rate).integrated_loudness(cut[start:])) / 20)
        if true_peak(cut) > PEAK:
            sys.exit(f"{name}: peak {true_peak(cut):.1f} dB: lower LOUDNESS")
        with sf.SoundFile(f"{OUT}/{name}.ogg", "w", rate, 2, format="OGG", subtype="VORBIS", compression_level=0.4) as o:
            for i in range(0, len(cut), 4096):
                o.write(cut[i:i + 4096])
        settings = {"sound.defaultBus": "MUSIC", "sound.streamMode": "ALWAYS", "sound.loopStart": round(start / rate, 6)}
        ops.write(json.dumps({"op": "asset.setSoundImport", "args": {"path": f"{OUT}/{name}.ogg", "settings": settings}}) + "\n")
        print(f"{name}: {song} {a / rate:.3f} to {b / rate:.3f} s (moved {(b - a) / rate - beats * 60 / bpm:+.4f} s, waves agree {fit:.2f}), loopStart {start / rate:.6f}")


def check():
    for name in SONGS:
        x, rate = sf.read(f"{OUT}/{name}.ogg")
        meta = f"{OUT}/{name}.ogg.meta"
        settings = json.load(open(meta))["settings"] if os.path.exists(meta) else {}
        start = float(settings.get("sound.loopStart", 0))
        step, usual, before, after = seam(x, rate, round(start * rate))
        print(f"{name}: {len(x) / rate:.3f} s, repeats {len(x) / rate - start:.3f} s, {pyloudnorm.Meter(rate).integrated_loudness(x[round(start * rate):]):.1f} LUFS, "
              f"peak {true_peak(x):.1f} dBTP; seam: step {step} (music's own {usual}), level {before} then {after} dB; {os.path.getsize(f'{OUT}/{name}.ogg') // 1024} KB")


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]:
        make(sys.argv[2])
    elif sys.argv[1:] == ["check"]:
        check()
    else:
        sys.exit(__doc__)
