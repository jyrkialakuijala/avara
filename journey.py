"""A question and a journey as sound: two instruments leave one note, go far apart and come together again; the place where they arrive says what it was.
      python3 journey.py test

A picture says so while it draws: v.tick(COUNT * w, x, y, kind), w from 0 (setting out) over about a half (farthest apart) to 1 (arrived). The kinds, by their ends
in semitones from the first note, the lower voice and the upper one (ENDS):
  question         higher than the beginning, near each other but not together: it stays open
  journey          lower, and together in one note
  journey-happy    lower, a major third or a fifth apart
  journey-sad      lower, a minor third apart
  revelation       lower, an octave apart
In the last three the upper voice comes back to the very note where both set out, and the other one arrives under it: so the interval is both the way from the
beginning to the end and what sounds in the end.

The harmony stands still meanwhile. For a journey the engine chooses the note of the chord to set out from so that the end belongs to the chord as well as it can
(500 more in the row's seventh number); a question sets out from the root. ticks.py calls score().
"""
import sys

from rng import Rng
from width import FAR, HOLDS, LEVEL, ROOTS, TRIM, WHO, pairs, steps

COUNT = 8                                       # steps; the voices are farthest apart after half of them
ENDS = {"question": [(2, 7), (2, 5)], "journey": [(-5, -5)], "journey-happy": [(-4, 0), (-7, 0)], "journey-sad": [(-3, 0)], "revelation": [(-12, 0)]}
KINDS = tuple(ENDS)
WAYS = ("open", "hijaz", "whole")               # one of them for the way out
WIDE = {"revelation": 7}                        # semitones to the farthest place of the lower voice (else FAR): it must still fall to the octave
FITS = 500                                      # (engine/patch.py)
SIDE, STILL = .20, 1.5                          # how far apart they go to the sides; s, at most, from the first note to the first step that the picture reports
LAST = 1.12                                     # the arrival is a little stronger
OCTAVE = 1.5                                    # and more so in a revelation: the music around it already rises to its great moment


def ways(kind, end, way):
    """-> (the lower voice, the upper one): semitones from the first note, for each step 0 .. COUNT"""
    half, out = COUNT // 2, []
    for turn, last, wide in ((-1, end[0], WIDE.get(kind, FAR)), (1, end[1], FAR)):
        some = [x for x in steps(way, wide)]
        there = [turn * some[round(k * (len(some) - 1) / half)] for k in range(half + 1)]
        out.append(there + [round(there[-1] + (last - there[-1]) * k / half) for k in range(1, half + 1)])
    return out


def score(runs, seed=1, first=1, taken=()):
    """Runs as levels.runs has them, their kind in the fifth place -> rows for the engine, as width.score has them"""
    r, out = Rng(seed * 101 + 23), []
    for number, (run, (low, high, _, base)) in enumerate(zip(runs, pairs(len(runs), r, taken)), first):
        kind = run[0][4]
        end = ENDS[kind][int(r.uniform(0, len(ENDS[kind])))]
        two = ways(kind, end, WAYS[int(r.uniform(0, len(WAYS)))])
        back = run[-1][1] < run[0][1]                                          # (time goes on, also if the picture counts down)
        some = [(x[0], min(COUNT, COUNT + 1 - x[1] if back else x[1]), x[2], x[5]) for x in run]
        if some[0][1] == 1:
            some.insert(0, (max(0.0, some[0][0] - min(STILL, some[1][0] - some[0][0])), 0, *some[0][2:]))
        for k, (t, count, side, much) in enumerate(some):
            wait = some[k + 1][0] - t if k + 1 < len(some) else 0
            apart = 1 - abs(count - COUNT // 2) / (COUNT // 2)
            for who, turn, line in ((low, -1, two[0]), (high, 1, two[1])):
                long = min(9.0, max(.10, .98 * wait)) if who in HOLDS and wait else 0      # (the last one rings out)
                loud = LEVEL * min(1, much) ** .7 * 10 ** (TRIM.get(who, 0) / 20) * ((OCTAVE if kind == "revelation" else LAST) if count == COUNT else 1)
                out.append((t, WHO[who][0], line[count], min(1, max(0, side + SIDE * turn * (.3 + .7 * apart))), loud, .45, base + (0 if kind == "question" else FITS) + long, -number))
    return sorted(out)


def test():
    seen = lambda kind, t=1.0, counts=range(1, 9): [(t + .4 * k, c, .5, .5, kind, 1.0, "") for k, c in enumerate(counts)]
    for kind, ends in ENDS.items():
        for end in ends:
            for way in WAYS:
                low, high = ways(kind, end, way)
                assert len(low) == len(high) == COUNT + 1 and low[0] == high[0] == 0 and (low[-1], high[-1]) == end, "one note, and the place to arrive"
                gaps = [b - a for a, b in zip(low, high)]
                assert min(gaps) >= 0 and max(gaps) == gaps[COUNT // 2] >= 14 and gaps[-1] < max(gaps), ("far apart in the middle, nearer in the end", kind, way, gaps)
                assert gaps[:5] == sorted(gaps[:5]) and gaps[4:] == sorted(gaps[4:])[::-1], gaps
                assert min(low) >= -12 and max(high) <= 24 and max(low) <= 12 and min(high) >= -12
            assert (sum(end) > 0) == (kind == "question"), "a question ends higher, a journey lower"
        for seed in range(1, 60):
            rows = score([seen(kind), seen(kind, 9.0, range(8, 0, -1))], seed)
            assert len(rows) == 4 * (COUNT + 1) and rows == sorted(rows) and len({x[1] for x in rows if x[7] == -1}) == 2
            assert all((x[6] >= FITS + 100) == (kind != "question") and x[6] % 100 < 10 and 0 <= x[3] <= 1 for x in rows)
            for n in (1, 2):
                mine = [x for x in rows if x[7] == -n]
                assert [x[2] for x in mine[:2]] == [0, 0] and tuple(sorted(x[2] for x in mine[-2:])) in ends, "it always goes forwards in time"
    end = {k: max(x[4] for x in score([seen(k)], 5) if x[0] > 3.5) for k in KINDS}
    assert all(end["revelation"] > 1.1 * end[k] for k in KINDS if k != "revelation"), end
    assert score([]) == [] and set(ROOTS) == {100, 200, 300, 400}
    print("journey all right")


if __name__ == "__main__":
    if sys.argv[1:] != ["test"]:
        raise SystemExit(__doc__)
    test()
