"""What a film sounds like, for the pictures: how loud each part of the spectrum is, 30 times in a second.

  python3 heard.py films/NAME      -> work/heard.npz, from work/narration.wav and, when it is there, from work/music.wav

A film is looked at twice. After the narration a small, quick pass measures the pictures, and the music is made to fit them: then only the voice is heard (the music does not
exist yet, and one of an earlier try must not get in). After the music each image is drawn at its full size: then voice and music are both heard.
"""
import functools
import math
import os
import sys

import numpy as np

FPS, BANDS, LOW, TOP = 30, 48, 70.0, 9000.0                     # images in a second; bands from LOW to TOP Hz, equal steps for the ear
WINDOW = .085                        # s
RANGE = 42.0                         # dB from silent to full
FALL = .16                           # s, the leaky integrator: up at once, down slowly


def bands(path):
    """(times, BANDS), 0 .. 1"""
    from scipy.io import wavfile
    rate, x = wavfile.read(path)
    x = x.astype(np.float32) / (32768.0 if x.dtype == np.int16 else 2.0 ** 31 if x.dtype == np.int32 else 1.0)
    x = x.mean(1) if x.ndim > 1 else x
    n, long = int(len(x) / rate * FPS) + 1, int(WINDOW * rate) // 2 * 2
    x = np.concatenate([np.zeros(long // 2, np.float32), x, np.zeros(long, np.float32)])
    edges = np.geomspace(LOW, TOP, BANDS + 1)
    f = np.fft.rfftfreq(long, 1 / rate)
    weight = np.array([np.clip(np.minimum((f - a / 1.12) / (a - a / 1.12 + rate / long), (b * 1.12 - f) / (b * 1.12 - b + rate / long)), 0, 1) for a, b in zip(edges, edges[1:])], np.float32)
    out = np.zeros((n, BANDS), np.float32)
    window = np.hanning(long).astype(np.float32)
    for a in range(0, n, 512):
        at = np.round(np.arange(a, min(n, a + 512)) * rate / FPS).astype(int)
        out[a:a + 512] = (np.abs(np.fft.rfft(x[at[:, None] + np.arange(long)] * window, axis=1)) ** 2).astype(np.float32) @ weight.T
    db = 10 * np.log10(out * np.geomspace(LOW, TOP, BANDS) / LOW + 1e-12)          # (a 1/f spectrum is level)
    z = np.clip((db - np.quantile(db, .995)) / RANGE + 1, 0, 1)
    k = math.exp(-1 / FPS / FALL)
    for i in range(1, n):
        z[i] = np.maximum(z[i], z[i - 1] * k)
    return z


def write(folder, music=True):
    work = os.path.join(folder, "work")
    out = {"voice": bands(os.path.join(work, "narration.wav"))}
    path = os.path.join(work, "music.wav")
    if music and os.path.exists(path):
        out["music"] = bands(path)
    np.savez_compressed(os.path.join(work, "heard.part.npz"), **{k: np.round(x * 255).astype(np.uint8) for k, x in out.items()})
    os.replace(os.path.join(work, "heard.part.npz"), os.path.join(work, "heard.npz"))
    print("heard:", " and ".join(out), flush=True)


@functools.lru_cache(1)
def pretended():
    """For a picture alone, without a film: syllables, words and pauses, with a 1/f way of the pitch, and a chord below them"""
    from stage import pink, step
    t = np.arange(120 * FPS) / FPS
    x = np.arange(BANDS) / BANDS
    voice, music = np.zeros((len(t), BANDS)), np.zeros((len(t), BANDS))
    for i, s in enumerate(t):
        talk = step(math.sin(2 * math.pi * s / 7.3) + .5, 0, .3)
        a = talk * (.35 + .65 * abs(math.sin(math.pi * 2.3 * s + 2 * pink(s, 1)))) ** 1.3
        for k, (c, w) in enumerate(((.18 + .04 * pink(s, 3), .035), (.45 + .12 * pink(1.6 * s, 5), .07), (.62 + .12 * pink(1.6 * s, 7), .06), (.86, .10 * max(0, pink(2 * s, 9))))):
            voice[i] += a * (.95, .85, .65, .7)[k] * np.exp(-((x - c) / max(.01, w)) ** 2)
        for k in range(5):
            music[i] += .8 * math.exp(-((s + .7 * k) % 2.8) / .9) * np.exp(-((x - .12 - .13 * k - .02 * ((s + .7 * k) // 2.8 % 4)) / .018) ** 2)
    return {"voice": np.clip(voice, 0, 1).astype(np.float32), "music": np.clip(music, 0, 1).astype(np.float32)}


class Heard:
    """film.py gives one to each picture as self.heard. t is the time of the film, in s"""

    def __init__(self, folder=None):
        self.path = os.path.join(folder, "work", "heard.npz") if folder else None
        self.early = False           # True: the pass before the music, that measures the pictures

    @functools.cached_property
    def all(self):
        if self.path and os.path.exists(self.path):
            with np.load(self.path) as z:
                return {k: z[k].astype(np.float32) / 255 for k in z.files}
        return pretended()

    def bands(self, t, what="both"):
        """what: voice, music or both -> (BANDS,) for one t, (n, BANDS) for many"""
        out = 0
        for k, x in self.all.items():
            if what in (k, "both") and not (self.early and k == "music"):
                f = np.clip(np.asarray(t, float) * FPS, 0, len(x) - 1.001)
                i = f.astype(int)
                g = (f - i)[..., None]
                one = x[i] * (1 - g) + x[i + 1] * g
                one = one * ((np.asarray(t) >= 0) & (np.asarray(t) * FPS < len(x)))[..., None]
                out = np.maximum(out, one)
        return out if not isinstance(out, int) else np.zeros(np.shape(t) + (BANDS,), np.float32)

    def loud(self, t, what="both", low=0.0, high=1.0):
        """0 .. 1: the 3-norm over a part of the bands"""
        x = self.bands(t, what)[..., int(low * BANDS):max(int(low * BANDS) + 1, int(high * BANDS))]
        return (x ** 3).mean(-1) ** (1 / 3)


def test():
    import tempfile
    import wave
    rate = 48000
    t = np.arange(4 * rate) / rate
    x = np.where((t > 1) & (t < 2), np.sin(2 * np.pi * 440 * t), 0) + np.where((t > 2.5) & (t < 3), np.sin(2 * np.pi * 3000 * t), 0) + 1e-4 * np.sin(2 * np.pi * 100 * t)
    with tempfile.TemporaryDirectory() as folder:
        os.mkdir(folder + "/work")
        with wave.open(folder + "/work/narration.wav", "wb") as f:
            f.setnchannels(1), f.setsampwidth(2), f.setframerate(rate)
            f.writeframes((x * 20000).astype("<i2").tobytes())
        write(folder)
        h = Heard(folder)
        band = lambda f: math.log(f / LOW) / math.log(TOP / LOW) * BANDS
        assert abs(h.bands(1.5).argmax() + .5 - band(440)) < 1.2 and abs(h.bands(2.8).argmax() + .5 - band(3000)) < 1.2
        assert h.loud(.5) < .1 < .3 < h.loud(1.5) and h.loud(1.5, "music") == 0 and h.loud(99.0) == 0
        up = np.array([h.loud(1 + k / 100) for k in range(-10, 11)])
        assert abs((np.argmax(up > up.max() / 2) - 10) / 100) < .05, "sound and picture are not together"
    print("heard all right")


if __name__ == "__main__":
    write(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "test" else test()
