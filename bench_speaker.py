"""How well music keeps out of a speaker's way: python3 bench_speaker.py SPEECH.wav MUSIC.wav [MUSIC.wav ...]

Every music is first brought to the same loudness (power, over the time that is compared), 24 dB under the speech, so that only where and when it plays counts.
  covered   the part of the voice's loud places in time and frequency (quarter octaves, 0.02 s) in which the music is less than 10 dB below it, %
  3-norm    of the music's level over the voice's in those places, dB: between the mean and the worst
  before    a word that comes after 0.7 s of silence: the music in the voice's bands (200 .. 4000 Hz) in the 0.4 s before it, in steps of 0.1 s, in dB against
            its own mean 0.7 .. 0.5 s before; median over the words. Room that is made in time shows as a fall before 0. Also right for a whole mix.
  begun     new sounds a second (a rise of 9 dB or more in 0.06 s in a quarter octave, up to the music's usual level there) in the places that the voice
            uses within the next 0.8 s, and in all others: the first should be small, the second need not

Whether notes begin on p, t, k is not measured here but counted in the engine itself (engine/onsets.mjs): in the finished sound, the fluctuations
of long notes look like new ones.
"""
import sys
import wave

import numpy as np

BANDS, HOP, N = 28, .02, 2048


def read(path):
    with wave.open(path) as f:
        fs = f.getframerate()
        x = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, f.getnchannels()).mean(1) / 32768
    return x, fs


def power(x, fs, hop, secs):
    n = 2 ** round(np.log2(secs * fs))
    x = np.pad(x, (n // 2, n))
    at = np.arange(0, len(x) - 1.5 * n, hop * fs).astype(int)
    out = np.empty((len(at), n // 2 + 1), "float32")
    for i in range(0, len(at), 500):
        out[i:i + 500] = np.abs(np.fft.rfft(x[at[i:i + 500, None] + np.arange(n)] * np.hanning(n))) ** 2 / n
    return out, np.fft.rfftfreq(n, 1 / fs)


def in_bands(p, f):
    edges = 62.5 * 2 ** (np.arange(BANDS + 1) / 4)
    c = np.concatenate([np.zeros((len(p), 1)), np.cumsum(p, 1)], 1)
    line = np.arange(len(f) + 1) - .5
    at = np.array([np.interp(edges / f[1], line, row) for row in c])
    return np.diff(at, axis=1) + 1e-14


def main():
    speech, fs1 = read(sys.argv[1])
    musics = [(p, *read(p)) for p in sys.argv[2:]]
    secs = min(len(speech) / fs1, *(len(x) / fs for _, x, fs in musics))
    speech = speech[:int(secs * fs1)]
    s = in_bands(*power(speech, fs1, HOP, .05))
    level = 10 * np.log10(s)
    voice = level > np.quantile(level.max(1), .9) - 25
    print(f"{secs:.0f} s; the voice is in {100 * voice.mean():.0f} % of the places")
    for path, x, fs in musics:
        x = x[:int(secs * fs)]
        x = x * np.sqrt((speech ** 2).mean() / (x ** 2).mean()) * 10 ** (-24 / 20)
        m = in_bands(*power(x, fs, HOP, .05))
        k = min(len(m), len(s))
        over = (10 * np.log10(m[:k]) - level[:k])[voice[:k]]
        quiet = level.max(1) < np.quantile(level.max(1), .9) - 40
        n = round(.7 / HOP)
        words = [i for i in range(n, k) if not quiet[i] and quiet[i - n:i].all()]
        own = 10 * np.log10(m[:, 7:24].sum(1))
        falls = [[own[i - round(a / HOP):i - round((a - .1) / HOP)].mean() - own[i - n:i - n + round(.2 / HOP)].mean() for a in (.4, .3, .2, .1)] for i in words]
        db = 10 * np.log10(m[:k])
        new = np.zeros_like(db, bool)
        new[3:] = (db[3:] - db[:-3] > 9) & (db[3:] > np.quantile(db, .6, axis=0))
        new[1:] &= ~new[:-1]
        soon = np.lib.stride_tricks.sliding_window_view(np.pad(voice[:k], ((0, round(.8 / HOP)), (0, 0))), round(.8 / HOP) + 1, axis=0).max(-1)
        rate = [(new & w).sum() / max(1, w.sum()) * BANDS / HOP for w in (soon, ~soon)]
        print(f"{path.split('/')[-1]:28} covered {100 * (over > -10).mean():5.1f} %   3-norm {20 * np.log10((10 ** (3 * over / 20)).mean() ** (1 / 3)):6.1f} dB   before {len(words)} words {np.median(falls, 0).round(1) if words else "-"}   begun {rate[0]:.1f} / {rate[1]:.1f}")


if __name__ == "__main__":
    main()
