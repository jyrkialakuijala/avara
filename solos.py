"""Solos for the longer pauses of the speaker.      python3 solos.py films/NAME      -> work/solos.txt      python3 solos.py test

A pause of at least LONG s invites one player to a phrase: it begins just after the last word and has ended before the next one. The longer
the pause, the more notes. Lengths and pitches wander as pink noise (1/f), so that a phrase has both small steps and a larger line; the engine
moves each note to the chord that sounds. So that it does not become a habit: another instrument each time, now and then none, and each
solo leaves the ear a little tired (a leaky integrator), which makes the next ones softer and sparser. None at the great moment, nor after the last word,
nor in a [listen]: that belongs to the two instruments of the picture.
The rows are those of lights.py.
"""
import json
import os
import sys

import numpy as np

import elements
from rng import Rng

LONG = 2.4                           # s
AFTER, BEFORE = .20, .40             # s, free after the last word and before the next
NONE = .1                            # so many of the pauses stay without a solo
CROWDED, NEARER = .5, 2.0            # so many when very much is seen (then the ensemble has the pause); dB nearer when hardly anything is
FORGET, SOFTER = 60.0, 3.0           # s, dB for each solo that is still remembered
LEVEL = 1.5                          # against a light of full strength
# number in engine.cc, lowest and highest pitch in Hz, s between notes at rest, does it hold its notes
WHO = dict(clarinet=(3, 200, 800, .42, True), oboe=(4, 290, 800, .46, True), flute=(6, 330, 900, .36, True), horn=(1, 150, 440, .60, True),
           cello=(30, 130, 440, .52, True), vibraphone=(12, 220, 900, .34, False), harp=(17, 180, 900, .26, False), celesta=(16, 400, 1250, .30, False))


def pauses(plan):
    """[(begin, end, scene after it)], without the great moment and the silences that belong to a picture ([listen])"""
    q, own = plan["pieces"], [s["listen"] for s in plan.get("scenes", []) if "listen" in s]
    return [(a["end"], b["start"], b["scene"]) for a, b in zip(q, q[1:]) if b["start"] - a["end"] >= LONG and not a["end"] - .1 <= plan["peak"] <= b["start"]
            and not any(x < b["start"] and a["end"] < y for x, y in own)]


def pink(r, n):
    """n steps of 1/f noise (Voss: one source for each octave), about -1 .. 1"""
    held = [r.uniform(-1, 1) for _ in range(4)]
    out = []
    for i in range(n):
        for k in range(4):
            if i % 2 ** k == 0:
                held[k] = r.uniform(-1, 1)
        out.append(sum(held) / 2)
    return out


def phrase(r, who, begin, end, energy, brightness, loud, sparse):
    number, low, high, rest, holds = WHO[who]
    pace = rest * 2 ** (.5 - energy + sparse)
    count = int(np.clip(round((end - begin) / pace), 3, 16))
    lengths = np.exp2(.8 * np.array(pink(r, count)))
    lengths[-1] = 2.2 * lengths.mean()                                # it comes to rest
    at = begin + (end - begin) * np.concatenate([[0], np.cumsum(lengths) / lengths.sum()])
    way, wide = 1 if r.uniform() < .6 else -1, np.log2(high / low)
    line = [.5 + .22 * way * np.sin(np.pi * k / max(1, count - 1)) + .33 * x for k, x in enumerate(pink(r, count))]
    side, rows, was = r.uniform(.3, .7), [], None
    for k in range(count):
        y = float(np.clip(line[k], 0, 1)) * wide
        if was is not None and abs(y - was) < .2:                     # (else the engine would find the same note of the chord)
            y = was + (.27 if (y >= was) == (was < wide - .3) else -.27)
        was = y = float(np.clip(y, 0, wide))
        swell = .72 + .28 * np.sin(np.pi * (k + .5) / count)
        rows.append((at[k], number, low * 2 ** y, side, loud * swell, float(np.clip(.3 + .5 * brightness, 0, 1)), (at[k + 1] - at[k]) + .02 if holds else 0))
    return rows


def plan_solos(story, plan, taken=(), crowd=lambda t: .5):
    """taken: [(begin, end)] where the zoom of the camera is the music (zooms.py); crowd: how much is seen at a time, 0 .. 1 (elements.py)"""
    r = Rng(7000 + story.get("seed", 1))
    rows, played, use, tired, last = [], [], {k: 0.0 for k in WHO}, 0.0, 0.0
    for begin, end, n in pauses(plan):
        if any(a < end and begin < b for a, b in taken):
            continue
        s = story["scenes"][n]
        chance, best = r.uniform(), max(WHO, key=lambda k: r.uniform() - 2 * use[k])
        many = 2 * float(crowd((begin + end) / 2)) - 1
        none = NONE + (CROWDED - NONE) * many if many > 0 else NONE * (1 + many)
        if played and played[-1][2] and chance < none:                # (never two empty ones in a row, and the first pause has one)
            played.append((begin, end, None))
            continue
        tired *= np.exp(-(begin - last) / FORGET)
        rows += phrase(r, best, begin + AFTER, end - BEFORE, s.get("energy", .4), s.get("brightness", .4), LEVEL * 10 ** ((-SOFTER * tired - NEARER * many) / 20), .25 * tired)
        use = {k: .75 * v + (k == best) for k, v in use.items()}
        tired, last = tired + 1, begin
        played.append((begin, end, best))
    return rows, played


def write(folder):
    work = os.path.join(folder, "work")
    story, plan = json.load(open(os.path.join(folder, "story.json"), encoding="utf-8")), json.load(open(os.path.join(work, "timeline.json")))
    path = os.path.join(work, "zooms.json")
    taken = [(z[0], z[1]) for z in json.load(open(path)) if z[3] != "fade"] if os.path.exists(path) else ()
    kept = elements.read(folder)
    rows, played = plan_solos(story, plan, taken, *([lambda t: np.interp(t, kept[0], kept[1])] if kept else []))
    with open(os.path.join(work, "solos.txt"), "w") as f:
        f.writelines(" ".join(f"{x:.4g}" if n else f"{x:.3f}" for n, x in enumerate(row)) + "\n" for row in rows)
    print(f"solos: {len(rows)} notes; " + ", ".join(f"{a:.0f} s {w or 'none'}" for a, _, w in played))


def test():
    q, t = [], 5.0
    for n in range(24):
        q.append(dict(start=t, end=t + 6, scene=n))
        t += 6 + (3.2, .8, 7.0)[n % 3]
    story, plan = dict(seed=3, scenes=[{}] * 24), dict(pieces=q, peak=q[9]["end"] + 1.3)
    rows, played = plan_solos(story, plan)
    assert (rows, played) == plan_solos(story, plan)
    a, b = q[2]["end"], q[3]["start"]
    quiet = plan_solos(story, dict(plan, scenes=[dict(listen=[a, b])]))
    assert any(a < x[0] < b for x in rows) and quiet[0] and not any(a < x[0] < b for x in quiet[0]), "a [listen] has no soloist"
    names = [w for *_, w in played]
    assert all(a != b for a, b in zip(names, names[1:])) and len(set(names) - {None}) >= 5, names
    for x in rows:                                                    # no note while somebody speaks, none at the great moment
        assert not any(p["start"] - .3 < x[0] < p["end"] + .1 or p["start"] - .3 < x[0] + x[6] < p["end"] for p in q), x
        assert not q[9]["end"] < x[0] < q[10]["start"]
        assert next(v for v in WHO.values() if v[0] == x[1])[1] <= x[2] * 1.001
    many = {k: np.mean([sum(a < x[0] < b for x in rows) for a, b, w in played if w and (b - a > 5) == k]) for k in (False, True)}
    print(f"notes in a pause of 3.2 s: {many[False]:.1f}, of 7 s: {many[True]:.1f}; players: {names}")
    assert many[True] > 1.5 * many[False]
    empty = [sum(w is None for *_, w in plan_solos(dict(story, seed=k), plan, (), lambda t: c)[1]) for c in (0, .5, 1) for k in range(20)]
    few, usual, much = (sum(empty[i:i + 20]) for i in (0, 20, 40))
    print(f"pauses without a solo, of {20 * len(played)}: {few} when little is seen, {usual} usually, {much} when much is")
    assert few == 0 < usual < .5 * much
    print("all right")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    test() if sys.argv[1] == "test" else write(sys.argv[1])
