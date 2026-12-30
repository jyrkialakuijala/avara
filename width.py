"""Narrowing and widening as sound: a wedge. Two outer voices step towards each other or apart, up / down and down / up, and two voices between them find the
harmonies on the way.      python3 width.py test

The outer voices keep the same distance (in octaves) from a middle that stands still, so the sound neither climbs nor sinks: only its band gets narrower or wider.
They step chromatically or by another scale (SCALES). In the end of a narrowing all four are one note.

The middle voices are chosen by the spectrum (Middle): what still lingers of the notes before, each partial with its own decay, Q / (pi f), so the low ones for
longer; the chord that sounds; and the two outer notes of the moment. Of all pairs that fit between them the one is taken that is least rough with all that
(Plomp and Levelt's curve, Sethares' numbers), shares partials with it, does not leap and does not go round in the same notes.
"""
import itertools
import math
import sys

import numpy as np

from rng import Rng

SCALES = dict(chromatic=(1,), whole=(2,), octatonic=(1, 2), hijaz=(1, 3, 1, 2), augmented=(3, 1), fifths=(7, 5), open=(2, 3, 2, 2))      # semitones from step to step, over and over
# (ratio, amplitude) of the partials: bars tuned to 1 : 4 : 10, strings and pipes
BARS, XYLO = ((1, 1), (3.98, .25), (9.9, .06)), ((1, 1), (3.0, .35), (6.1, .12))
STRING, PIPE = tuple((k, k ** -1.2) for k in range(1, 9)), tuple((k, k ** -2.0) for k in range(1, 6))
PARTIALS = dict(vibraphone=BARS, marimba=BARS, xylophone=XYLO, piano=STRING, harp=STRING, pizzicato=STRING, strings=STRING, flute=PIPE)
Q = dict(vibraphone=4200, marimba=420, xylophone=420, piano=2800, harp=2000, pizzicato=420, strings=300, flute=120)      # how long they ring: amplitude exp(-pi f t / Q)
COMPASS = dict(vibraphone=(53, 89), marimba=(36, 96), xylophone=(65, 108), piano=(21, 108), harp=(24, 103), pizzicato=(28, 100), strings=(28, 100), flute=(60, 96))      # (pajupilli folds what lies outside by octaves: the line would break)
REACH = 24                                      # semitones from the middle to an outer voice when it is widest
LEAP, STAY, SHARE, FADE = .010, .10, .55, .75     # the costs beside the roughness: a semitone of motion, a note that was there lately (leaky, FADE a step); the gain of shared partials

hertz = lambda m: 440 * 2 ** ((m - 69) / 12)


def steps(scale, reach=REACH):
    """The distances from the middle that an outer voice can have, from 0 on"""
    out, k = [0], 0
    while out[-1] + SCALES[scale][k % len(SCALES[scale])] <= reach:
        out.append(out[-1] + SCALES[scale][k % len(SCALES[scale])])
        k += 1
    return out


def rough(f, a, g, b):
    """Roughness between two groups of partials: for each of f with all of g (summed)"""
    lo = np.minimum(f[:, None], g[None])
    d = np.abs(f[:, None] - g[None]) * .24 / (.0207 * lo + 18.96)
    return (a[:, None] * b[None] * (np.exp(-3.51 * d) - np.exp(-5.75 * d))).sum()


def shared(f, a, g, b):
    """How much of the partials falls on those that sound already (within about 15 cents)"""
    c = 1200 * np.log2(f[:, None] / g[None])
    return (np.minimum(a[:, None], b[None]) * np.exp(-(c / 15) ** 2)).sum()


class Middle:
    def __init__(self, chord=(), who="strings"):
        """chord: the notes that sound all the time (MIDI numbers)"""
        self.f, self.a, self.q = (np.zeros(0) for _ in range(3))
        self.held = self.partials(chord, [who] * len(chord), .5)[:2]
        self.last, self.t, self.worn = None, 0.0, {}      # worn: how much each note has been in the middle lately

    @staticmethod
    def partials(notes, whos, much=1.0):
        rows = [(hertz(m) * r, much * a, Q[w]) for m, w in zip(notes, whos) for r, a in PARTIALS[w] if hertz(m) * r < 12000]
        return tuple(np.array(x, float) for x in (zip(*rows) if rows else ((), (), ())))

    def passes(self, t):
        self.a = self.a * np.exp(-math.pi * self.f * (t - self.t) / self.q)
        keep = self.a > .003
        self.f, self.a, self.q, self.t = self.f[keep], self.a[keep], self.q[keep], t

    def rings(self, notes, whos):
        self.f, self.a, self.q = (np.concatenate(x) for x in zip((self.f, self.a, self.q), self.partials(notes, whos)))

    def cost(self, two, whos, g, b):
        f, a, _ = self.partials(two, whos)
        own = self.partials(two[:1], whos[:1])[:2] + self.partials(two[1:], whos[1:])[:2]
        much = math.sqrt((a * a).sum() * (b * b).sum())
        c = (rough(f, a, g, b) + rough(*own) - SHARE * .3 * shared(f, a, g, b)) / much
        if self.last:
            c += sum(LEAP * abs(x - y) + STAY * self.worn.get(x, 0) for x, y in zip(two, self.last))
        return c

    def choose(self, t, low, high, whos, outer):
        """-> the two notes between low and high"""
        self.passes(t)
        now = self.partials((low, high), outer)[:2]
        g, b = (np.concatenate(x) for x in zip((self.f, self.a), self.held, now))
        if high - low < 5:                      # (no room for two more: they are the outer ones' notes)
            two = low, high
        else:
            fits = [p for p in itertools.combinations(range(low + 2, high - 1), 2) if all(COMPASS[w][0] <= m <= COMPASS[w][1] for m, w in zip(p, whos))]
            two = min(fits or [(low, high)], key=lambda p: (self.cost(p, whos, g, b) + (9 if p[1] - p[0] < 2 else 0), p))
        self.last = two
        self.worn = {m: FADE * self.worn.get(m, 0) + (m in two) for m in {*self.worn, *two}}
        self.rings((low, *two, high), (outer[0], *whos, outer[1]))
        return two


def wedge(times, narrow, middle=64, scale="chromatic", chord=(), outer=("marimba", "vibraphone"), inner=("pizzicato", "flute"), free=False, seed=1):
    """One step at each of the times -> [(s, voice 0 .. 3 from the lowest, instrument, MIDI number, loudness)]. free: the middle voices by chance (to compare)"""
    some, n = steps(scale), len(times)
    some = some[:n] if len(some) >= n else [some[round(k * (len(some) - 1) / max(1, n - 1))] for k in range(n)]
    if narrow:
        some = some[::-1]
    for w, m in zip(outer, (middle - max(some), middle + max(some))):
        if not all(COMPASS[w][0] <= x <= COMPASS[w][1] for x in (m, middle)):
            raise ValueError(f"width: {w} does not reach {m} and {middle}")
    ear, r, out = Middle(chord), Rng(seed * 101 + 11), []
    for k, (t, d) in enumerate(zip(times, some)):
        low, high = middle - d, middle + d
        if free and high - low >= 5:
            two = sorted(int(r.uniform(low + 2, high - 1)) for _ in range(2))
        else:
            two = ear.choose(t, low, high, inner, outer)
        notes = list(zip(range(4), (outer[0], *inner, outer[1]), (low, *two, high), (1, .75, .75, 1)))
        out += [(t, v, who, m, a) for v, who, m, a in notes]
    return out


# ------------------------------------------------------------------ in a film
COUNT, STILL = 8, .30                           # steps from nothing to the whole width; the longest time from the last step to the one note, or from it to the first
LEVEL, TIRED, REST = .99, 5.0, 8.0              # beside a strong light (.55 was too soft in the music, 2026-12-29); dB softer in the end when it goes on; s, to be fresh again
FAR = 12                                        # semitones, at most, from the middle to each voice
# Who plays, so that it does not become a habit: the lower voice and the upper one, how often (1: as any), and where the middle is: 100, the root between 392 and
# 784 Hz; 200, an octave lower; 300, half an octave lower. The engine's numbers and what its recorded notes reach, in Hz (half an octave beyond them); test() sees that each voice stays within.
WHO = dict(vibraphone=(12, 139, 1397), flute=(6, 208, 2950), marimba=(13, 70, 1575), harp=(17, 62, 1395), celesta=(16, 186, 1865), xylophone=(14, 276, 2790), clarinet=(3, 111, 1240),
           pizzicato=(28, 46, 1560), kalimba=(18, 186, 830), musicbox=(29, 186, 2790), altoflute=(32, 139, 879), oboe=(4, 186, 1179), cello=(30, 46, 659), bassoon=(2, 46, 393),
           horn=(1, 62, 698), bassflute=(33, 93, 586))      # (the flute's top is the piccolo's)
PAIRS = [("vibraphone", "flute", 2, 100), ("harp", "flute", 1, 100), ("clarinet", "celesta", 1, 100), ("pizzicato", "xylophone", 1, 100), ("kalimba", "musicbox", 1, 100),
         ("altoflute", "celesta", 1, 100), ("marimba", "vibraphone", 1, 200), ("cello", "clarinet", 1, 200), ("bassoon", "oboe", 2, 200), ("clarinet", "oboe", 1, 300), ("horn", "harp", 1, 200),
         ("bassflute", "vibraphone", 1, 200)]
HOLDS = {"flute", "clarinet", "altoflute", "oboe", "cello", "bassoon", "horn", "bassflute"}      # (the others are struck or plucked, and ring)
TRIM = dict(harp=4, xylophone=4, pizzicato=6, altoflute=3, cello=6, bassoon=8, oboe=9, horn=-2, bassflute=-2, kalimba=-2)      # dB: measured in a film's music, about half the way to the vibraphone's and the flute's clearness
FEW = 2                                         # so many pairs in one film, by turns: the variety is between the films
ROOTS = {100: 392, 200: 196, 300: 277, 400: 350}          # Hz, the lowest place of the middle (as in engine/patch.py)
WAYS = ("octatonic", "whole", "chromatic")      # one of them for each run


def pairs(count, r, taken=(), some=None):
    """Who plays each of the runs. taken: the engine's numbers of those that play other effects of the film: rather not them; some: out of these (PAIRS)"""
    out = []
    for _ in range(FEW):
        free = [p for p in some or PAIRS if not any(set(p[:2]) & set(q[:2]) for q in out)]      # (no instrument in both)
        weights = [p[2] * (.25 if {WHO[w][0] for w in p[:2]} & set(taken) else 1) for p in free]
        at = r.uniform(0, sum(weights))
        for p, w in zip(free, weights):
            at -= w
            if at <= 0:
                break
        out.append(p)
    return [out[k % FEW] for k in range(count)]


def score(runs, seed=1, first=1, taken=()):
    """What a picture reports with v.tick(COUNT * width, x, y, "width"), width 0 .. 1, in runs as levels.runs has them -> rows for the engine: time, instrument,
    semitones from the root of the chord that sounds, side, loudness, brilliance, 100, 200 or 300 (PAIRS) + length in s (0: it rings out), -(number of the run). Two voices only."""
    r, out = Rng(seed * 101 + 13), []
    for number, (run, (low, high, _, base)) in enumerate(zip(runs, pairs(len(runs), r, taken)), first):
        far = steps(WAYS[int(r.uniform(0, len(WAYS)))], FAR)
        some = [(x[0], x[1], x[2], x[5]) for x in run]
        gap = lambda a, b: min(STILL, abs(some[a][0] - some[b][0]))
        if some[0][1] == 1 and some[1][1] > 1:                                 # it opens: from one note
            some.insert(0, (max(0.0, some[0][0] - gap(0, 1)), 0, *some[0][2:]))
        elif some[-1][1] == 1 and some[-2][1] > 1:                             # it closes: into one note
            some.append((some[-1][0] + gap(-1, -2), 0, *some[-1][2:]))
        tired = 0.0
        for k, (t, count, side, much) in enumerate(some):
            tired *= math.exp(-(t - some[k - 1][0]) / REST) if k else 0
            loud = LEVEL * min(1, much) ** .7 * 10 ** (-TIRED * tired / (tired + 8) / 20)
            tired += 1
            wait = some[k + 1][0] - t if k + 1 < len(some) else 0
            for who, way in ((low, -1), (high, 1)):
                long = 0 if who not in HOLDS or not wait or wait > .6 else max(.10, .95 * wait)      # (held notes do not run into each other)
                out.append((t, WHO[who][0], way * far[min(count, len(far) - 1)], min(1, max(0, side + .12 * way)), loud * 10 ** (TRIM.get(who, 0) / 20), .45, base + long, -number))
    return sorted(out)


def test():
    assert steps("chromatic") == list(range(REACH + 1)) and steps("octatonic")[:5] == [0, 1, 3, 4, 6]
    one = wedge([.3 * k for k in range(20)], True, chord=(45, 52, 60, 64, 67))
    low, high = ([x[3] for x in one if x[1] == v] for v in (0, 3))
    assert low == sorted(low) and high == sorted(high)[::-1] and low[-1] == high[-1] == 64 and all(a + b == 128 for a, b in zip(low, high)), "contrary motion about a middle that stands still"
    assert {x[3] for x in one[-4:]} == {64}, "one note in the end"
    assert all(p[0][3] <= p[1][3] <= p[2][3] <= p[3][3] for p in zip(*[iter(one)] * 4)), "the middle voices stay between"
    assert one == wedge([.3 * k for k in range(20)], True, chord=(45, 52, 60, 64, 67))

    def harsh(notes):                            # with the lingering spectrum, over all steps
        ear, out = Middle((45, 52, 60, 64, 67)), []
        for p in zip(*[iter(notes)] * 4):
            ear.passes(p[0][0])
            g, b = (np.concatenate(x) for x in zip((ear.f, ear.a), ear.held, ear.partials((p[0][3], p[3][3]), (p[0][2], p[3][2]))[:2]))
            f, a, _ = ear.partials((p[1][3], p[2][3]), (p[1][2], p[2][2]))
            out.append(rough(f, a, g, b) / math.sqrt((a * a).sum() * (b * b).sum()))
            ear.rings([x[3] for x in p], [x[2] for x in p])
        return float(np.mean(out))
    chance = [harsh(wedge([.3 * k for k in range(20)], True, chord=(45, 52, 60, 64, 67), free=True, seed=s)) for s in range(1, 9)]
    assert harsh(one) < min(chance), (harsh(one), chance)
    mid = [x[3] for x in one if x[1] == 1][:-3]
    assert len(set(mid)) >= 5 and all(mid[k:k + 4] != mid[k + 2:k + 6] for k in range(len(mid) - 5)), ("they move, and not to and fro", mid)
    seen = lambda counts: [(1 + .4 * k, c, .5, .5, "width", 1.0, "") for k, c in enumerate(counts)]
    closing, opening = score([seen(range(8, 0, -1))]), score([seen(range(1, 9))])
    for rows, order in ((closing, -1), (opening, 1)):
        up = [x[2] for x in rows if x[2] > 0]
        assert len(rows) == 18 and sorted(x[2] for x in rows) == sorted([-x for x in up] + up + [0, 0]) and up == sorted(up)[::order] and max(up) <= FAR and len({x[1] for x in rows}) == 2, rows
        assert rows == sorted(rows) and all(x[6] % 100 < 1 and x[7] == -1 and 0 < x[4] <= LEVEL * 10 ** (max(TRIM.values()) / 20) for x in rows)
    assert score([]) == [] and score([seen((5, 4))])[-1][2] != 0, "it did not close wholly: no single note"
    for low, high, _, base in PAIRS:
        root = ROOTS[base]
        for who, a, b in ((low, root / 2, 2 * root), (high, root, 4 * root)):
            assert WHO[who][1] <= a and b <= WHO[who][2] * 1.01, (low, high, who, a, b)
    many = [pairs(12, Rng(s)) for s in range(300)]
    assert all(not set(a[:2]) & set(b[:2]) for q in many for a, b in zip(q, q[1:])) and all(len(set(q)) == FEW for q in many)
    opens = [q[0][:2] for q in many]
    assert set(opens) == {p[:2] for p in PAIRS} and max(opens.count(p) for p in set(opens)) < .27 * len(opens), "films begin differently"
    print(f"width all right (roughness of the middle voices {harsh(one):.3f}, by chance {np.mean(chance):.3f})")


if __name__ == "__main__":
    if sys.argv[1:] != ["test"]:
        raise SystemExit(__doc__)
    test()
