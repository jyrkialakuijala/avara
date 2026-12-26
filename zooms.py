"""The camera's zooms as music.      python3 zooms.py films/NAME      -> work/zooms.txt      python3 zooms.py test

The sound follows the camera itself: its place is the part of the zoom that is done, taken from the curve that draws the picture. Zooming out
goes up, zooming in goes down, and a whole zoom is one octave. Each line has its copies in five octaves under a window that stands still (a
Shepard-Risset glissando): the highest lines fade out and are gone while new ones come up from below, so the balance of low and high stays, and
after the octave the chord is the one from which it began. The engine holds the harmony so long.

Three kinds, so that it does not become a habit:
  glide   the chord that sounds slides, in the strings, without steps
  steps   a chromatic line in twelve steps, struck or plucked
  fade    what sounds fades and darkens (out) or brightens (in), and one player has a solo over it (solos.py)
The lights: before a zoom in their notes lose brilliance, so that they can gain it during the zoom; zooming out takes some away. Both are
forgotten afterwards (a leaky integrator).
"""
import json
import os
import sys

import numpy as np

from rng import Rng

HOP = .01                            # s between the rows
KINDS = dict(glide=.36, steps=.28, fade=.36)
NEAR_PEAK = 14.0                     # s: the great moment has its own rise; zooms so near before it, or 2 s after it, only fade
STEPPERS = dict(harp=17, marimba=13, pizzicato=28, celesta=16, vibraphone=12)
BRILLIANCE, PREPARE, FORGET = .32, 6.0, 7.0      # part of the scale of lights.py, s, s
LEVEL = dict(glide=1.0, steps=1.0)
DUCK = dict(glide=-9.0, steps=-5.0, fade=-4.0)   # dB, what sounds otherwise
SOFTER, REMEMBER = 2.0, 60.0         # dB for each one of the same kind that is still remembered; s


def ramp(x, a, b):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def plan_zooms(story, plan, leave=.9, arrive=2.7):
    """[(begin, end, 1 out or -1 in, kind, the stepper's name or None, dB)]"""
    r, out, use, who_use = Rng(9000 + story.get("seed", 1)), [], {k: 0.0 for k in KINDS}, {k: 0.0 for k in STEPPERS}
    s, last = plan["scenes"], 0.0
    for n in range(1, len(s)):
        a, b = s[n - 1]["end"] - leave, s[n]["start"] + arrive
        use = {k: v * np.exp(-(a - last) / REMEMBER) for k, v in use.items()}
        last = a
        pull = {k: np.log(v) - 1.6 * use[k] - (9 if out and out[-1][3] == k and k != "fade" else 0) - np.log(-np.log(r.uniform(1e-9, 1 - 1e-9))) * .5 for k, v in KINDS.items()}
        kind = "fade" if -2 < plan["peak"] - a < NEAR_PEAK + (b - a) else max(pull, key=pull.get)
        who = None
        if kind == "steps":
            who = max(STEPPERS, key=lambda k: r.uniform() - 2 * who_use[k])
            who_use[who] += 1
        out.append((a, b, 1 if story["scenes"][n].get("camera", "out") == "out" else -1, kind, who, -SOFTER * use[kind]))
        use[kind] += 1
    return out


def curves(zooms, camera, total):
    """-> rows: number of the zoom (0: none), place -1 .. 1 (octaves), glide's level, stepper, its level, gain of the others, their darkness -1 .. 1, brilliance of the lights"""
    t = np.arange(0, total, HOP)
    rows = np.zeros((len(t), 8), "float32")
    rows[:, 5], rows[:, 3] = 1, -1
    for n, (a, b, way, kind, who, soft) in enumerate(zooms):
        done = np.clip((np.array([camera(x) for x in t[(t >= a) & (t <= b)]]) - camera(a)) / (camera(b) - camera(a)), 0, 1)
        here = (t >= a - .02) & (t < b + 1.2)
        place = np.interp(t[here], t[(t >= a) & (t <= b)], done)
        rows[here, 0], rows[here, 1] = n + 1, way * place
        wide = ramp(t, a, a + .6) * (1 - ramp(t, b - .5, b + .9))
        if kind == "glide":
            rows[here, 2] = (LEVEL[kind] * 10 ** (soft / 20) * wide)[here]
        if kind == "steps":
            rows[here, 3], rows[here, 4] = STEPPERS[who], (LEVEL[kind] * 10 ** (soft / 20) * (1 - .5 * ramp(t, b - .6, b)))[here]
        rows[:, 5] *= 10 ** (DUCK[kind] * wide / 20)
        slow = ramp(t, a, b) * np.where(t > b, np.exp(-(t - b) / FORGET), 1)
        rows[:, 6] += way * .7 * ramp(t, a, b) * np.where(t > b, np.exp(-(t - b) / (.4 * FORGET)), 1)
        rows[:, 7] += -way * BRILLIANCE * slow
        if way < 0:                                                   # prepared before it, and that is gone when the zoom is half done
            rows[:, 7] -= BRILLIANCE * ramp(t, a - PREPARE, a) * (1 - ramp(t, a, (a + b) / 2))
    rows[:, 6], rows[:, 7] = np.clip(rows[:, 6], -1, 1), np.clip(rows[:, 7], -.45, .45)
    return t, rows


def write(folder):
    import film as films
    film = films.Film(folder)
    zooms = plan_zooms(film.story, film.plan, films.LEAVE, films.ARRIVE)
    _, rows = curves(zooms, film.camera, film.total)
    rows.astype("<f4").tofile(os.path.join(folder, "work", "zooms.f32"))
    json.dump([z[:5] for z in zooms], open(os.path.join(folder, "work", "zooms.json"), "w"))
    print("zooms: " + ", ".join(f"{a:.0f} s {'out' if w > 0 else 'in'} {who or k}" for a, _, w, k, who, _ in zooms))


def test():
    s = [dict(start=10.0 * n, end=10.0 * n + 10) for n in range(25)]
    story, plan = dict(seed=4, scenes=[dict(camera="in" if n % 3 == 0 else "out") for n in range(25)]), dict(scenes=s, peak=225.0)
    z = plan_zooms(story, plan)
    kinds = [x[3] for x in z]
    assert z == plan_zooms(story, plan) and set(kinds) == set(KINDS), kinds
    assert not any(a == b != "fade" for a, b in zip(kinds, kinds[1:])), kinds
    assert all(k == "fade" for x, k in zip(z, kinds) if 0 < 225 - x[0] < NEAR_PEAK)
    t, rows = curves(z, lambda x: np.interp(x, [0, 250], [0, 100]), 250)
    for n, (a, b, way, kind, who, _) in enumerate(z):
        me = rows[rows[:, 0] == n + 1]
        assert abs(me[0, 1]) < .02 and abs(me[-1, 1] - way) < .02 and (np.diff(me[:, 1]) * way >= 0).all()
        if way < 0:                                                   # duller before a zoom in than in the middle of it and after it
            before, after = rows[np.searchsorted(t, a), 7], rows[np.searchsorted(t, b), 7]
            assert after - before > .3, (before, after)
    assert rows[:, 5].min() > .3 and np.isfinite(rows).all()
    print({k: kinds.count(k) for k in KINDS}, "all right")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    test() if sys.argv[1] == "test" else write(sys.argv[1])
