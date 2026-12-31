"""Small, light strikes when something passes over elements in a row: teeth, rods, days, cards. Ta-ga-ta-ga, as a stick that is drawn over a fence.

A picture says so while it draws: v.tick(count, x, y, kind). count grows by one from element to element; each whole number that it passes is a strike, at the
very time when it is passed, also between two frames. kind: wood, marimba, xylophone, card, stone, drum, clap, bell,
song-flute, song-clarinet, song-vibraphone: a melody, note by note, with height = song.height(semitones) (song.py);
or for a clock: clock (wood blocks), clock-agogo, clock-cowbell; or level: a generation, an iteration, played as a chord that moves by semitones (levels.py);
or width: something narrows or widens, with count = width.COUNT * its width, 0 .. 1 (width.py); or swap: two things change places, with count = swap.COUNT * how far, 0 .. 1 (swap.py); or question, journey, journey-happy, journey-sad,
revelation: two set out from one place, go far and meet again, with count = journey.COUNT * how far on the way, 0 .. 1 (journey.py). height (0 .. 1), if given, is the pitch; else y is.

The picture only says what happens when. Pajupilli plays it, all of it, in the ambient music: this writes the score (work/strikes.txt), and engine/strikes.mjs gives it to
the engine, where its own models of wood blocks, agogo, cowbell, claves, triangle, congas, claps and a shaker are struck in the same room and in the chord that sounds.
Marimba and xylophone are the orchestra's own: their strikes join the notes of the lights.

What makes them alive:
  every second one is another stroke (ga after ta): weaker, softer, a little late
  time and force wander with a 1/f spectrum, and there are several takes of each stroke
  what goes on and on gets softer (a leaky integrator)
A clock is the exception: its tik is always the same tik, and in time.

  python3 ticks.py films/NAME      writes work/strikes.txt, work/strike-notes.txt and work/levels.txt
  python3 ticks.py test
"""
import math
import os
import sys
import zlib

import numpy as np

import journey
import levels
import song
import swap
import width
from rng import Rng

FPS, FS = 24, 48000
APART = .052                         # s between two strikes; what comes closer is left out
JUMP = 4                             # more elements than this in one frame: no hand does that
TIRED, REST = 7.0, 5.0               # dB lower in the end when they go on and on; s, to be fresh again
LEVEL = -3.0                         # dB, beside a strong light
# who plays it: an instrument of pajupilli and its strokes from low to high (engine/percussion.py), or a pitch range in Hz for those of the orchestra (their number in engine.cc)
STEPS = "level", "width", "swap", *journey.KINDS, *song.KINDS      # not struck: they have a score of their own
PLAYS = {"wood": ("wood-blocks", ("low", "high")), "stone": ("claves", ("high",)), "card": ("shaker", ("high",)), "drum": ("conga", ("low", "mid", "high")), "clap": ("hand-clap", ("high",)),
         "bell": ("triangle", ("high",)), "clock": ("wood-blocks", ("low", "high")), "clock-agogo": ("agogo", ("low", "high")), "clock-cowbell": ("cowbell", ("low", "high")),
         "marimba": (13, (240, 760)), "xylophone": (14, (620, 1900))}
KINDS = tuple(PLAYS)
TRIM = {"stone": -5.0, "card": -5.0, "bell": -2.0, "clock": 4.7, "clock-agogo": 5.4, "clock-cowbell": 7.5}      # dB: what is bright and hard is heard more; the clocks measured to be 6 dB over a full ambient music in their best third octave, 400 .. 5000 Hz

class Pink:
    """A sequence with equal power in each octave (Voss and McCartney); standard deviation 1"""

    def __init__(self, r, octaves=6):
        self.r, self.n, self.rows = r, 0, [r.uniform(-1, 1) for _ in range(octaves)]

    def __call__(self):
        self.n += 1
        k = min(len(self.rows) - 1, (self.n & -self.n).bit_length() - 1)
        self.rows[k] = self.r.uniform(-1, 1)
        return sum(self.rows) * math.sqrt(3 / len(self.rows))


# ------------------------------------------------------------------ what the picture passes over
def record(film):
    """-> [(time, element, side 0 .. 1, height 0 .. 1, kind, strength, name)]"""
    import film as films
    import paper
    import stage
    now, out = {}, []

    def note(v, count, x, y, kind="wood", a=1.0, height=None, name=""):
        a *= v.a
        if a > .05 and .4 < v.z < 2.4:
            px, py = v.p(x, y)
            now[kind + name] = count, px / stage.W, 1 - py / stage.H if height is None else height, kind, a
    real, rate = stage.View.tick, paper.RATE
    stage.View.tick, paper.RATE = note, 1e6                          # (paper moves 12 times in a second: too coarse to hear)
    draw = lambda t: (now.clear(), films.surface(film, t, 18, still=t, named=False))
    try:
        for s in film.scenes:
            a, b = s["start"], s["end"]
            some = False
            for k in range(12):                                      # is there anything to hear in this scene?
                draw(a + (b - a) * (k + .5) / 12)
                some = some or bool(now)
            last = {}
            for n in range(math.floor(a * FPS), math.ceil(b * FPS)) if some else ():
                t = n / FPS
                draw(t)
                for name, (count, side, height, kind, much) in now.items():
                    if name in last and last[name][0] == n - 1:
                        old = last[name][1]
                        lo, hi = sorted((old, count))
                        first, end = math.floor(lo + 1e-9) + 1, math.floor(hi + 1e-9)
                        if end - first < JUMP:
                            for k in range(first, end + 1):
                                f = (k - old) / (count - old)
                                was = last[name][2]
                                out.append(((n - 1 + f) / FPS, k, was[0] + (side - was[0]) * f, was[1] + (height - was[1]) * f, kind, much * (1 - film.fades(t)[0]), name))
                    last[name] = n, count, (side, height)
    finally:
        stage.View.tick, paper.RATE = real, rate
    return sorted(apart([x for x in out if x[4] not in STEPS]) + [x for x in out if x[4] in STEPS and x[5] > .05])      # (a level is never left out for a strike)


def apart(some):
    """Without those that come too soon after another one; but a clock goes on, whatever happens beside it"""
    kept = []
    for x in sorted(some):
        if x[5] <= .05:
            continue
        while x[4].startswith("clock") and kept and x[0] - kept[-1][0] < APART and not kept[-1][4].startswith("clock"):
            kept.pop()
        if not kept or x[0] - kept[-1][0] >= APART:
            kept.append(x)
    return kept


# ------------------------------------------------------------------ the score
def score(some, seed=1):
    """-> lines for the percussion [(s, instrument, stroke, loudness, side, take)], lines for the orchestra as lights.py has them"""
    late, force = (Pink(Rng(seed * 101 + k)) for k in range(2))
    small, orchestra = [], []
    tired, before = 0.0, 0.0
    for n, (t, k, side, height, kind, much, name) in enumerate(some):
        who, how = PLAYS[kind]
        even = kind.startswith("clock")
        gap = min([.4] + [abs(some[j][0] - t) for j in (n - 1, n + 1) if 0 <= j < len(some)])
        ga = 0 if even else k % 2                                    # ta, ga
        tired *= math.exp(-max(0, t - before) / REST)
        before = t
        db = LEVEL + TRIM.get(kind, 0) - TIRED * (.4 if even else 1) * tired / (tired + 25) - 3.8 * ga + (0 if even else 1.6 * force())
        tired += 1
        at = max(0.0, t + (0 if even else gap * (.07 * ga + .022 * late())))
        loud, height = min(1, much) ** .7 * 10 ** (db / 20), min(1, max(0, height))
        if isinstance(who, int):
            orchestra.append((at, who, how[0] * (how[1] / how[0]) ** height, min(1, max(0, side)), loud, .35 + .3 * (not ga), 0, 0))
        else:
            take = zlib.crc32(f"{kind}|{name}|{0 if even else n}".encode()) % 997
            small.append((at, who, how[min(len(how) - 1, int(height * len(how)))], loud, min(1, max(0, side)), take))
    return sorted(small), sorted(orchestra)


def write(folder):
    """work/strikes.txt, work/strike-notes.txt and work/levels.txt -> how many strikes; without any there are no files"""
    import film as films
    import zooms
    work, film = os.path.join(folder, "work"), films.Film(folder)
    some, seed = record(film), film.story.get("seed", 1)
    moving = [z[:2] for z in zooms.plan_zooms(film.story, film.plan, films.LEAVE, films.ARRIVE) if z[3] != "fade"]      # (a zoom that moves the harmony itself: no second one beside it)
    some = [x for x in some if x[4] not in STEPS or not any(a <= x[0] <= b for a, b in moving)]
    those = lambda *kinds: [(*x[:6], f"{x[4]} {x[6]} {sum(s['start'] <= x[0] for s in film.scenes)}") for x in some if x[4] in kinds]      # (each scene has its own run)
    climbs = levels.runs(those("level"))
    beside = lambda runs, others: [q for q in runs if all(q[-1][0] + 1.5 < c[0][0] or c[-1][0] + 1.5 < q[0][0] for c in others)]      # (there is one harmony, and one of them holds it)
    up, before = levels.score(those("level"), seed), climbs
    for score_of, kinds in ((journey.score, journey.KINDS), (swap.score, ("swap",)), (width.score, ("width",))):
        mine = beside(levels.runs(those(*kinds)), before)
        up, before = up + score_of(mine, seed, len(before) + 1, {x[1] for x in up}), before + mine
    songs = beside(song.runs(those(*song.KINDS)), before)
    up, before = up + song.score(songs, len(before) + 1), before + songs
    rows = *score([x for x in some if x[4] not in STEPS], seed), sorted(up)
    for name, lines in zip(("strikes.txt", "strike-notes.txt", "levels.txt"), rows):
        path = os.path.join(work, name)
        if lines:
            with open(path, "w") as f:
                f.writelines(" ".join(x if isinstance(x, str) else f"{x:.6g}" for x in line) + "\n" for line in lines)
        elif os.path.exists(path):
            os.remove(path)
    count = {}
    for k in some:
        count[k[4]] = count.get(k[4], 0) + 1
    print(f"ticks: {len(some)} strikes" + "".join(f", {k} {n}" for k, n in count.items()))
    return len(some)


def test():
    a, b = (1.00, 1, .5, .5, "stone", 1, "step"), (1.03, 1, .5, .5, "clock", 1, "tik")
    c = (1.05, 2, .5, .5, "stone", 1, "step")
    assert apart([a, b, c]) == [b] and apart([a, c]) == [a]
    db = lambda x: 20 * math.log10(x)
    some = [(1 + .09 * k, k, .5, .5, "wood", 1.0, "") for k in range(40)]
    small, orchestra = score(some)
    assert len(small) == 40 and not orchestra and score(some)[0] == small, "not the same twice"
    level = np.array([db(x[3]) for x in small])
    assert 2 < level[0::2].mean() - level[1::2].mean() < 6, "ta and ga"
    assert .5 < level[0::2].std() < 3.5 and len({x[5] for x in small}) > 20, "each a little different"
    tik = score([(k * .5, k, .5, .8 if k % 2 else .2, "clock", 1.0, "tik" if k % 2 else "tok") for k in range(20)])[0]
    assert {(x[2], x[5]) for x in tik} == {(tik[0][2], tik[0][5]), (tik[1][2], tik[1][5])} and tik[0][2] == "low" and tik[1][2] == "high"
    assert all(abs(x[0] - .5 * k) < 1e-9 for k, x in enumerate(tik)), "a clock is in time"
    small, orchestra = score([(1, 0, .2, .0, "marimba", 1, ""), (2, 0, .2, 1, "xylophone", 1, "")])
    assert not small and orchestra[0][1:3] == (13, 240) and abs(orchestra[1][2] - 1900) < 1e-6
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine"))
    import percussion                                                 # every stroke that a picture can ask for is recorded
    for who, how in PLAYS.values():
        assert isinstance(who, int) or set(how) <= {q[0] for q in percussion.STROKES[who].values()}, who
    p = Pink(Rng(1))
    y = np.array([p() for _ in range(4096)])
    f = np.abs(np.fft.rfft(y - y.mean())) ** 2
    slope = np.polyfit(np.log([2 ** k for k in range(3, 10)]), np.log([f[2 ** k:2 ** (k + 1)].mean() for k in range(3, 10)]), 1)[0]
    assert -1.5 < slope < -.5 and .6 < y.std() < 1.4, (slope, y.std())
    print("ticks all right")


if __name__ == "__main__":
    test() if sys.argv[1:] == ["test"] else write(sys.argv[1])
