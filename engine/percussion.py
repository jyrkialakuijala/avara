"""The small percussion for the ambient engine: pajupilli's own models play single strokes, dry, and this packs them for strikes.mjs.

  python3 percussion.py OUT_FOLDER      -> strikes.bin (16 bits, mono, 48 kHz), strikes.json: {instrument: {key: {hz, takes: [[from, length, strength], ...]}}}

Several takes of each stroke, softer and harder: a hand never strikes twice the same way. hz: its pitch, 0 if it has none that one would tune.
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from scipy.io import wavfile

PROGRAM, FS, APART = os.path.expanduser("~/pajupilli/pajupilli"), 48000, 2.0
TAKES = (84, 92, 78, 100, 88, 96)                                      # velocities
# instrument of pajupilli: {key: (name of the stroke, pitch in Hz, s that are kept)}
STROKES = {"wood-blocks": {76: ("high", 746, .7), 77: ("low", 502, .8)}, "agogo": {90: ("high", 1480, 1.1), 83: ("low", 988, 1.2)},
           "cowbell": {73: ("high", 0, .7), 60: ("low", 0, .9)}, "claves": {75: ("high", 0, .4)}, "triangle": {81: ("high", 0, 1.9)},
           "conga": {62: ("high", 0, .5), 63: ("mid", 0, .9), 64: ("low", 0, 1.0)}, "hand-clap": {39: ("high", 0, .4)}, "shaker": {82: ("high", 0, .3)}}


def strength(x):
    """How loud a stroke is: the RMS of its first 0.05 s (a wood block is gone after that, and by 0.12 s, as patch.py has it for the longer tones, it would be played far too hard)"""
    return float(np.sqrt((x[:int(.05 * FS)] ** 2).mean()))


def strokes(name, key, long):
    seq = ", ".join(f"on {key} {v}, wait {APART / 2}, off {key}, wait {APART / 2}" for v in TAKES)
    with tempfile.TemporaryDirectory() as f:
        out = os.path.join(f, "x.wav")
        done = subprocess.run([PROGRAM, "-inst", name, "-seq", seq, "-room", "dry", "-o", out], capture_output=True, text=True)
        if done.returncode or not os.path.exists(out):
            raise SystemExit(f"pajupilli does not play {name}: {(done.stderr + done.stdout)[-400:]}")
        fs, x = wavfile.read(out)
    assert fs == FS and x.dtype == np.float32, (fs, x.dtype)
    x = x.reshape(len(x), -1).mean(1).astype(float)
    takes, e = [], np.abs(x)
    top = e.max()
    for k in range(len(TAKES)):
        a, b = int(k * APART * FS), min(len(x), int((k + 1) * APART * FS))
        loud = np.flatnonzero(e[a:b] > .02 * e[a:b].max()) if e[a:b].max() > .02 * top else []
        if not len(loud):
            raise SystemExit(f"{name} {key}: stroke {k} is not there")
        i = a + max(0, loud[0] - 24)
        y = x[i:i + int(long * FS)].copy()
        n = int(.25 * len(y))
        y[-n:] *= .5 + .5 * np.cos(np.pi * np.arange(n) / n)
        takes.append(y)
    return takes


def main(folder):
    data, table, at = [], {}, 0
    for name, keys in STROKES.items():
        for key, (stroke, hz, long) in keys.items():
            rows = []
            for y in strokes(name, key, long):
                y = y * (.9 / np.abs(y).max())
                rows.append([at, len(y), round(strength(y), 6)])
                data.append(np.round(y * 32767).astype("<i2"))
                at += len(y)
            table.setdefault(name, {})[stroke] = dict(hz=hz, takes=rows)
    open(os.path.join(folder, "strikes.bin"), "wb").write(b"".join(y.tobytes() for y in data))
    json.dump(table, open(os.path.join(folder, "strikes.json"), "w"))
    print(f"percussion: {sum(len(k) for k in table.values())} strokes, {len(TAKES)} takes of each, {2 * at / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1])
