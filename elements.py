"""How many things are seen, and how long they are: what the music makes of it (music.py, solos.py).      python3 elements.py test
                                                                                                     python3 elements.py films/NAME
  very few elements       one player comes forward (solo)
  many                    more of the ensemble plays
  short or small ones     the sound is grainy; long ones are held notes

An element is a connected piece of the picture that differs from its neighborhood. Counted by contrast and length, so that one large thing among
faint dust is nearly alone: (sum w)^2 / sum w^2, the participation number.
The ends of the two scales are from the distribution over the scenes of library/, in logarithms.
"""
import os
import sys

import numpy as np
from scipy import ndimage

AROUND = 7.0                         # pixels of a picture 180 high: the neighborhood (standard deviation of a Gaussian)
SEEN = .05                           # the least contrast (luminance, 0 .. 1)
MANY = 4.0, 100.0                    # elements: solo, ensemble (one scene of ten is below, one of ten above; the median is 16)
LENGTH = 5.5, 45.0                   # pixels of 180: grains, held notes (the same; the median is 17)
HOLD = 1.5                           # s, leaky integrator: players do not come and go with each frame


def count(light):
    """light (height, width) 0 .. 1 -> (how many, their typical length in 1/180 of the height)"""
    k = light.shape[0] / 180
    x = light - ndimage.gaussian_filter(light, AROUND * k)
    marks, n = ndimage.label(x > SEEN, np.ones((3, 3)))
    if not n:
        return 0.0, 0.0
    some = ndimage.find_objects(marks)
    long = np.array([np.hypot(a.stop - a.start, b.stop - b.start) for a, b in some]) / k
    strong = ndimage.maximum(x, marks, np.arange(1, n + 1))
    w = strong * np.sqrt(long)
    return float(w.sum() ** 2 / (w * w).sum()), float(np.exp((w * np.log(long)).sum() / w.sum()))


def scale(x, ends):
    """0 .. 1 between the ends, by ratios"""
    u = np.clip(np.log(np.maximum(x, 1e-3) / ends[0]) / np.log(ends[1] / ends[0]), 0, 1)
    return u * u * (3 - 2 * u)


def lean(times, found):
    """found (2, n): count() at these times -> crowd, small, each 0 .. 1; one half says nothing"""
    n, long = np.asarray(found, float)
    long = np.where(n > 0, long, np.sqrt(LENGTH[0] * LENGTH[1]))            # (nothing is seen: neither short nor long)
    keep = np.exp(-(times[1] - times[0]) / HOLD)
    rows = np.log(np.maximum([n, long], 1.0))
    for _ in range(2):                                                    # in both directions, so that it is not late
        y = rows[:, 0].copy()
        for k in range(rows.shape[1]):
            rows[:, k] = y = keep * y + (1 - keep) * rows[:, k]
        rows = rows[:, ::-1].copy()
    return scale(np.exp(rows[0]), MANY), 1 - scale(np.exp(rows[1]), LENGTH)


def read(folder):
    """(times, crowd, small) of a film that is measured, or None"""
    path = os.path.join(folder, "work", "moves.npz")
    if not os.path.exists(path):
        return None
    kept = np.load(path)
    if "elements" not in kept:
        print("WARNING: work/moves.npz is older than elements.py: the number of things that are seen does not guide the music (run the step 'measure' again)")
        return None
    return (kept["times"], *lean(kept["times"], kept["elements"]))


def table(folder):
    import json
    kept = read(folder)
    if not kept:
        raise SystemExit("nothing is measured yet: python3 music.py " + folder + " measure")
    times, crowd, small = kept
    raw = np.load(os.path.join(folder, "work", "moves.npz"))["elements"]
    plan = json.load(open(os.path.join(folder, "work", "timeline.json")))["scenes"]
    some = json.load(open(os.path.join(folder, "story.json"), encoding="utf-8"))["scenes"]
    print("scene                    elements  length   ensemble  grains   (0 .. 1)")
    for n, (s, p) in enumerate(zip(some, plan)):
        on = (times > p["start"]) & (times < p["end"])
        print(f"{n + 1:3d} {s['picture']:20s} {np.median(raw[0][on]):8.0f} {np.median(raw[1][on]):7.0f} {crowd[on].mean():10.2f} {small[on].mean():7.2f}")


def test():
    y, x = np.mgrid[:180, :320]
    ring = np.exp(-(np.hypot(x - 160, y - 90) - 50) ** 2 / 8)
    n, long = count(ring)
    assert n < 1.05 and long > 100, (n, long)
    dust = np.zeros((180, 320))
    dust[5::12, 5::12] = 1
    many, short = count(dust)
    assert many > 300 and short < 3, (many, short)
    assert count(ring + .12 * dust)[0] < .3 * many                     # one large thing among faint dust
    assert count(np.zeros((180, 320))) == (0.0, 0.0)
    assert scale(1, MANY) == 0 and scale(1000, MANY) == 1
    t = np.arange(0, 60, .25)
    crowd, small = lean(t, np.where(t < 30, [[2.0], [90.0]], [[200.0], [3.0]]))
    assert crowd[20] < .05 and small[20] < .05 and crowd[-20] > .95 and small[-20] > .95
    assert np.abs(np.diff(crowd)).max() < .25 and .2 < crowd[120] < .8                          # a change, not a jump, and in the middle of it
    crowd, small = lean(t, np.zeros((2, len(t))))
    assert crowd.max() == 0 and abs(small - .5).max() < .01
    print("elements all right")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    test() if sys.argv[1] == "test" else table(sys.argv[1])
