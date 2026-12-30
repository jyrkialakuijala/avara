"""An exchange as sound: two instruments change places. One starts low and ends high, the other starts high and ends low; in the middle they meet in one note.
      python3 swap.py test

A picture says so while it draws: v.tick(COUNT * w, x, y, "swap"), w from 0 (nothing has moved) to 1 (each is where the other one was). If w goes back to 0, the
same two instruments go back the same way.

The two must be unlike, or the ear does not hear a crossing: like voices seem to bounce off each other, each one staying on its own side. So one of them is short and
struck or plucked and the other long and relaxed, or one has a simple spectrum and the other a rich one (DUALS).

The middle is the root of the chord that sounds, and the harmony stands still meanwhile, as for a wedge (width.py, whose rows these are). ticks.py calls score().
"""
import sys

from rng import Rng
from width import FEW, HOLDS, LEVEL, ROOTS, TRIM, WHO, pairs, steps

COUNT, FAR = 8, 9                               # steps from place to place; semitones from the middle, at most
WAYS = ("open", "whole", "hijaz")               # one of them for each exchange
SIDE = .22                                      # they change sides too: so far from where the picture says it is
STILL = 1.5                                     # s, at most, from the first places to the first step that the picture reports
# (the short or simple one, the long or rich one, how often, where the middle is: width.ROOTS)
DUALS = [("pizzicato", "flute", 2, 400), ("marimba", "oboe", 2, 400), ("marimba", "clarinet", 1, 300), ("musicbox", "clarinet", 1, 400), ("pizzicato", "horn", 1, 200),
         ("marimba", "cello", 1, 200), ("vibraphone", "oboe", 1, 400), ("flute", "oboe", 1, 400)]


def score(runs, seed=1, first=1, taken=()):
    """Runs as levels.runs has them -> rows for the engine, as width.score has them"""
    r, out, before = Rng(seed * 101 + 19), [], None
    for number, (run, two) in enumerate(zip(runs, pairs(len(runs), r, taken, DUALS)), first):
        some = [(x[0], x[1], x[2], x[5]) for x in run]
        there = some[-1][1] > some[0][1]
        new = two, WAYS[int(r.uniform(0, len(WAYS)))], 1 if r.uniform(0, 1) < .5 else -1
        before = new if there or not before else before                        # (back again: as they went)
        (one, other, _, base), way, up = before
        far = steps(way, FAR)
        gap = min(STILL, abs(some[1][0] - some[0][0]), abs(some[-1][0] - some[-2][0]))
        if there and some[0][1] == 1:                                          # (the ticks begin at 1, and end at 1 when it goes back)
            some.insert(0, (max(0.0, some[0][0] - gap), 0, *some[0][2:]))
        elif not there and some[-1][1] == 1:
            some.append((some[-1][0] + gap, 0, *some[-1][2:]))
        for k, (t, count, side, much) in enumerate(some):
            at = min(COUNT, count) - COUNT // 2
            wait = some[k + 1][0] - t if k + 1 < len(some) else 0
            for who, turn in ((one, up), (other, -up)):
                place = turn * (far[abs(at)] if at > 0 else -far[abs(at)])
                long = min(9.0, max(.10, .98 * wait)) if who in HOLDS and wait else 0      # (from note to note without a gap; the last one rings out)
                out.append((t, WHO[who][0], place, min(1, max(0, side + SIDE * turn * at / (COUNT // 2))), LEVEL * min(1, much) ** .7 * 10 ** (TRIM.get(who, 0) / 20), .45, base + long, -number))
    return sorted(out)


def test():
    seen = lambda counts, t=1.0: [(t + .4 * k, c, .5, .5, "swap", 1.0, "") for k, c in enumerate(counts)]
    lines = lambda rows: {w: [x[2] for x in rows if x[1] == w] for w in {x[1] for x in rows}}
    for seed in range(1, 40):
        rows = score([seen(range(1, 9)), seen(range(8, 0, -1), 9.0)], seed)
        there, back = (lines([x for x in rows if x[7] == -n]) for n in (1, 2))
        (a, b), (c, d) = there.values(), back.values()
        assert len(a) == len(b) == COUNT + 1 and a[0] == b[-1] and a[-1] == b[0] and abs(a[0] - b[0]) >= 14, "each ends where the other began"
        assert all(x == -y for x, y in zip(a, b)) and a[COUNT // 2] == 0 and sorted(a) in (a, a[::-1]) and len(set(a)) == COUNT + 1, "contrary motion, through one note, never back"
        assert all(back[w] == there[w][::-1] for w in there), "and back again as they went"
        assert all(0 <= x[3] <= 1 and x[6] % 100 < 10 for x in rows) and rows == sorted(rows)
    for one, other, _, base in DUALS:
        assert (one in HOLDS) != (other in HOLDS) or {one, other} == {"flute", "oboe"}, "they are unlike"
        for who in (one, other):
            low, high = ROOTS[base] * 2 ** (-FAR / 12), 2 * ROOTS[base] * 2 ** (FAR / 12)
            assert WHO[who][1] <= low * 1.01 and high <= WHO[who][2] * 1.01, (one, other, who, low, high)
    many = [pairs(6, Rng(s), (), DUALS) for s in range(300)]
    assert {q[0][:2] for q in many} == {p[:2] for p in DUALS} and all(len(set(q)) == FEW and not set(q[0][:2]) & set(q[1][:2]) for q in many)
    assert {score([seen(range(1, 9))], s)[0][2] < 0 for s in range(9)} and score([]) == []
    print("swap all right")


if __name__ == "__main__":
    if sys.argv[1:] != ["test"]:
        raise SystemExit(__doc__)
    test()
