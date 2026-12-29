"""Levels as harmony: generations, iterations, doublings, layers. With each one a chord or an arpeggio moves by a semitone.      python3 levels.py test

A picture says so while it draws: v.tick(count, x, y, "level", height=...). count grows by one from level to level, and each whole number that it passes is
a level (ticks.py finds the very time). If height is larger at the end than at the beginning, the chord climbs, else it sinks.

The chord is the one that sounds in the ambient music when the first level comes. The semitones are counted from the end: the last level is that chord itself, so
the way is chromatic and the arrival is home. The engine holds the harmony so long, and the lights' notes go with the chord (engine/patch.py). A semitone is
1/12 octave, whatever scale the music has just then.
Slow and quicker levels are chords, and a slow run arrives in an arpeggio, each time of another shape (SHAPES): an ornament is remembered, so it comes seldom; very quick ones single notes that go through the chord. With more than MOST semitones the way is circular (a
Shepard scale): two copies an octave apart under a window that stands still.

ticks.py writes the score, work/levels.txt, in rows as lights.py has them; there the pitch is the shift in semitones, the length is the number of the note in the
chord, and the last number is -(number of the run).
"""
import math
import sys

from rng import Rng

SLOW, QUICK = .80, .25               # s from level to level: from here on an arpeggio; below: single notes
NOTES, STROKE = 4, .10               # of an arpeggio; s between them, at most
ROLL = .012                          # s between the notes of a chord
MOST = 14                            # semitones that are climbed as they are
APART = 12.0                         # s: after such a gap it is another run
LEVEL, TIRED, REST = .85, 5.0, 8.0   # beside a strong light; dB softer in the end when it goes on and on; s, to be fresh again
SHAPES = (0, 1, 2, 3), (0, 2, 1, 3), (1, 0, 2, 3), (0, 3, 1, 2)      # the order of the notes in the arpeggio of an arrival, upwards; what sinks has it backwards
STEPPERS = dict(harp=17, marimba=13, pizzicato=28, celesta=16, vibraphone=12)


def runs(some):
    """[(time, level, side, height, kind, strength, name)] of ticks.py -> those that belong together, in the order of time"""
    out, last = [], {}
    for x in sorted(some):
        name = x[6]
        if name not in last or x[0] - last[name][-1][0] > APART or abs(x[1] - last[name][-1][1]) != 1:      # (the count began anew)
            last[name] = []
            out.append(last[name])
        last[name].append(x)
    kept = []
    for run in sorted((r for r in out if len(r) > 1), key=len, reverse=True):      # one level alone is no progression; and one run at a time, the longer: there is one harmony
        if all(run[-1][0] + 1 < q[0][0] or q[-1][0] + 1 < run[0][0] for q in kept):
            kept.append(run)
    return sorted(kept)


def shifts(count, way):
    """-> for each level [(semitones from the chord that sounds, amplitude)]; the last is the chord itself"""
    out = []
    for k in range(count):
        left = count - 1 - k
        if count - 1 <= MOST:
            out.append([(-way * left, 1.0)])
        else:                                                        # two copies, 12 semitones apart, under one window from -12 to 12
            at = -way * (left % 12)
            out.append([(s, math.cos(math.pi * s / 24)) for s in (at, at + 12 * way) if abs(s) < 12])
    return out


def score(some, seed=1):
    """-> rows for the engine: time, instrument, semitones, side, loudness, brilliance, note of the chord, -(number of the run)"""
    r, out, before, shape = Rng(seed * 101 + 7), [], None, None
    ornament = Rng(seed * 101 + 17)
    for number, run in enumerate(runs(some), 1):
        who = max((k for k in STEPPERS if k != before), key=lambda _: r.uniform())
        before = who
        shape = max((k for k in SHAPES if k != shape), key=lambda _: ornament.uniform())
        way = 1 if run[-1][3] >= run[0][3] else -1
        tired = last = 0.0
        for k, (x, places) in enumerate(zip(run, shifts(len(run), way))):
            t, side, much, end = x[0], min(1, max(0, x[2])), min(1, x[5]), k == len(run) - 1
            gap = min(abs(run[j][0] - t) for j in (k - 1, k + 1) if 0 <= j < len(run))
            tired *= math.exp(-(t - last) / REST) if k else 0
            last = t
            loud = LEVEL * much ** .7 * 10 ** (-TIRED * tired / (tired + 8) / 20) * (1.15 if end else 1)
            tired += 1
            if gap < QUICK and not end:
                notes = [(0.0, k % 3, 1.0)]
            else:
                broken = end and gap >= SLOW
                apart = min(STROKE, gap / 8) if broken else ROLL
                order = (shape if broken else range(NOTES))[::way]    # (what climbs is broken upwards)
                notes = [(apart * n, m, .75) for n, m in enumerate(order)]
            for semitones, part in places:
                for late, m, a in notes:
                    out.append((t + late, STEPPERS[who], semitones, side, loud * a * part, .45 + .3 * k / len(run) * way, m, -number))
    return sorted(out)


def test():
    level = lambda t, k, height, name="": (t, k, .5, height, "level", 1.0, name)
    up = score([level(1 + 1.5 * k, k, k / 8) for k in range(8)])
    first = {}
    for x in up:
        first.setdefault(x[2], []).append(x)
    assert sorted(first) == list(range(-7, 1)) and all(len(v) == NOTES for v in first.values()), "a semitone for each level, and home at the end"
    apart = lambda k: first[k][1][0] - first[k][0][0]
    assert tuple(x[6] for x in first[0]) in SHAPES and apart(0) > .05 and all(apart(k) < .05 for k in range(-7, 0)), "an arpeggio, only where it arrives"
    slow = [x for k in range(6) for x in [level(20 * k + 1.5 * j, j, j) for j in range(4)]]
    ends = [tuple(x[6] for x in score(slow) if x[7] == -k and x[2] == 0) for k in range(1, 7)]
    assert all(a != b for a, b in zip(ends, ends[1:])), "each time another"
    down = score([level(1 + 1.5 * k, k, 1 - k / 8) for k in range(8)])
    assert [x[2] for x in down[::NOTES]] == list(range(7, -1, -1)) and [x[6] for x in down[:NOTES]] == [3, 2, 1, 0]
    chords = score([level(1 + .4 * k, k, k) for k in range(5)])
    assert len(chords) == 5 * NOTES and chords[NOTES - 1][0] - chords[0][0] < .05
    quick = score([level(1 + .1 * k, k, k) for k in range(10)])
    assert len(quick) == 9 + NOTES
    for way in (1, -1):
        round_ = shifts(40, way)
        assert round_[-1][0] == (0, 1.0) and all(.9 < sum(a * a for _, a in x) < 1.1 for x in round_), "equally loud all the way"
        for a, b in zip(round_, round_[1:]):                         # each copy goes on by a semitone, or it begins and ends where it is hardly heard
            assert all(any(abs(q - p - way) < 1e-9 for q, _ in b) or w < .27 for p, w in a), (a, b)
    two = score([level(1 + k, k, k, n) for n, m in (("a", 4), ("b", 3)) for k in range(m)] + [level(40 + k, k, k, "a") for k in range(3)] + [level(80, 1, 1, "c")])
    assert {x[7] for x in two} == {-1, -2} and two == sorted(two) and len(two) == 7 * NOTES, "one run at a time, and one level alone is silent"
    anew = score([level(1 + k, k, k / 9) for k in range(5)] + [level(8 + k, k, k / 9) for k in range(4)])
    assert {x[7] for x in anew} == {-1, -2} and [x[2] for x in anew if x[7] == -2][0] == -3, "a count that begins anew is another run"
    assert score([]) == [] and all(math.isfinite(y) for x in up + down + quick for y in x)
    print("levels all right")


if __name__ == "__main__":
    if sys.argv[1:] != ["test"]:
        raise SystemExit(__doc__)
    test()
