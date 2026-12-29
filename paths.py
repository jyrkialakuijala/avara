"""The moving lights of a film as held notes.      python3 paths.py test      (used by lights.py)

A light is followed frame by frame in the coordinates of its picture, so that the camera is not taken for movement. While it goes in one direction
its note is held. When it turns, the note changes, by one semitone for each 10 degrees, up to an octave: up when it turns to the left, down to the
right (and the other way at the end of the instrument's range). When it goes straight back, it is by turns the octave and the same note again.
A light that turns all the time gives a new note at most every SHORTEST s, by all that it has turned since the last one.
At most VOICES lights are heard so at a time, and only one while somebody speaks or a player has a solo; the others stay plucked notes.
"""
import sys

import numpy as np

FPS = 30
TURN, DEGREES = 8.0, 10.0            # the least turn that changes the note, and how many are a semitone
BACK = 160.0                         # degrees: from here on it goes back
SHORTEST, OVER = .40, .10            # s: the shortest note; the direction is taken over so long
SLOWEST, LEAST = 15.0, .8            # units/s, s: slower or shorter lines are not held notes
VOICES, REST = 2, .6                 # at a time; s of rest before another light takes a voice
# the held relative of each plucked instrument of lights.py: (number in engine.cc, lowest and highest pitch in Hz)
HELD = dict(pizzicato=(30, 110, 440), marimba=(3, 165, 660), harp=(1, 130, 440), flute=(6, 300, 930), celesta=(8, 260, 700), musicbox=(4, 290, 800),
            glockenspiel=(0, 440, 1080))
NEAR = 14.0                          # units of the picture (640 wide): so far from where it was expected a light may be in the next frame


def record(film):
    """-> [(color, times, x, y, light, side, height 0 .. 1)]; y is down. Every View.spark is followed (a trail has one at its head)."""
    import film as films
    import stage
    real, dust, glow = stage.View.spark, films.Film.specks, stage.glow
    now, live, done = [], [], []

    def note(v, x, y, a=1.0, size=1.0, color="accent"):
        a *= 1 - film.fades(n / FPS)[0]                                              # (what is covered is not heard)
        if a * v.a > .05 and .5 < v.z < 2:                                       # only of the picture that we are in
            px, py = v.p(x, y)
            now.append((color, x, y, a * v.a * size, px / stage.W, 1 - py / stage.H))
    stage.View.spark, films.Film.specks, stage.glow = note, lambda *_: None, lambda *_, **__: None
    try:
        for n in range(int(film.total * FPS)):
            now.clear()
            films.surface(film, n / FPS, 18, still=n / FPS, named=False)
            pairs = []
            for i, p in enumerate(live):
                k = p["at"]
                vx, vy = (k[-1][1] - k[-2][1], k[-1][2] - k[-2][2]) if len(k) > 1 else (0, 0)
                for j, q in enumerate(now):
                    if q[0] == p["color"]:
                        d = min(np.hypot(q[1] - k[-1][1] - vx, q[2] - k[-1][2] - vy), np.hypot(q[1] - k[-1][1], q[2] - k[-1][2]) + 1)
                        if d < NEAR:
                            pairs.append((d, i, j))
            used, taken = set(), set()
            for d, i, j in sorted(pairs):
                if i not in used and j not in taken:
                    used.add(i), taken.add(j)
                    live[i]["at"].append((n / FPS, *now[j][1:]))
            done += [p for i, p in enumerate(live) if i not in used]
            live = [p for i, p in enumerate(live) if i in used] + [dict(color=q[0], at=[(n / FPS, *q[1:])]) for j, q in enumerate(now) if j not in taken]
    finally:
        stage.View.spark, films.Film.specks, stage.glow = real, dust, glow
    return [(p["color"], *np.array(p["at"]).T) for p in done + live if len(p["at"]) > 1]


def notes_of(t, x, y):
    """-> [(begin, end, semitones from the first note)] of one line, before the range is known: the turn in degrees, left is positive"""
    w = max(1, round(OVER * FPS))
    if len(t) < 2 * w + 2:
        return [(t[0], t[-1], 0.0)]
    dx, dy = x[w:] - x[:-w], y[w:] - y[:-w]                                      # the direction over the last OVER s, at t[w:]
    moves = np.hypot(dx, dy) > .5 * SLOWEST * OVER
    out, begun, facing = [], t[0], None
    turned, turning = 0.0, 0
    for k in range(len(dx)):
        if not moves[k]:                                                         # (it rests: its direction is not known)
            continue
        now = np.degrees(np.arctan2(-dy[k], dx[k]))
        if facing is None:
            facing = now
        turned = (now - facing + 180) % 360 - 180
        steady = k + 1 >= len(dx) or not moves[k + 1] or abs((np.degrees(np.arctan2(-dy[k + 1], dx[k + 1])) - now + 180) % 360 - 180) < TURN / 2
        turning = 0 if steady else turning + 1
        at = t[k + w]
        if abs(turned) >= TURN and at - begun >= SHORTEST and (steady or turning > 2 * w):      # (a corner is one turn, not several)
            out.append((begun, at, turned))
            begun, facing = at, now
    return [(a, b, 0.0 if n == 0 else out[n - 1][2]) for n, (a, b, _) in enumerate(out + [(begun, t[-1], 0.0)])]


def pitches(turns, start, wide):
    """Turns in degrees -> semitones over the lowest pitch, within 0 .. wide"""
    out, now, backs = [], start, 0
    for n, turn in enumerate(turns):
        if n and abs(turn) >= BACK:
            move, backs = (12.0 if backs % 2 == 0 else 0.0), backs + 1
        else:
            move = min(12.0, abs(turn) / DEGREES) if n else 0.0
        if turn < 0:
            move = -move
        if not 0 <= now + move <= wide:
            move = -move
        now = min(wide, max(0.0, now + move))
        out.append(now)
    return out


def held(lines, colors, voice, busy):
    """-> rows for the engine (as in lights.py; a pitch below 0: this very step of the scale, not the nearest note of the chord), and the lines that
    are heard so. busy(a, b): is there speech or a solo in this time"""
    some = []
    for line in lines:
        color, t, x, y, light, side, height = line
        length = t[-1] - t[0]
        if length >= LEAST and np.hypot(np.diff(x), np.diff(y)).sum() / length >= SLOWEST:
            turns = len(notes_of(t, x, y)) / length                              # (rather those that go straight)
            some.append((light.mean() * min(length, 4.0) / (.5 + turns), line))
    some.sort(key=lambda q: (-q[0], q[1][1][0]))
    kept = []
    for _, line in some:
        a, b = line[1][0], line[1][-1]
        most = 1 if busy(a, b) else VOICES
        near = [k[1] for k in kept if k[1][0] < b + REST and a < k[1][-1] + REST]
        if len(near) < most and all(abs(k[0] - a) > .25 for k in near):
            kept.append(line)
    rows, tired, last = [], 0.0, 0.0
    for color, t, x, y, light, side, height in sorted(kept, key=lambda k: k[1][0]):
        who, brilliance = voice(colors[color])
        number, low, high = HELD[who]
        wide = 12 * np.log2(high / low)
        tired, last = tired * np.exp(-(t[0] - last) / 12), t[0]
        loud = .55 * 10 ** (-6 * tired / (tired + 4) / 20) * min(1.0, .5 + .5 * light.mean())
        tired += 1
        parts = notes_of(t, x, y)
        for (a, b, _), up in zip(parts, pitches([p[2] for p in parts], wide * float(np.clip(height[0], .1, .9)), wide)):
            rows.append((a, number, -low * 2 ** (up / 12), float(np.interp(a, t, side)), loud, brilliance, b - a + .03))
    return rows, kept


def test():
    def go(*legs):                                                               # (degrees, s) at 100 units/s
        x, y, xs, ys = 0.0, 0.0, [], []
        for angle, secs in legs:
            for _ in range(round(secs * FPS)):
                xs.append(x), ys.append(-y)
                x, y = x + 100 / FPS * np.cos(np.radians(angle)), y + 100 / FPS * np.sin(np.radians(angle))
        return np.arange(len(xs)) / FPS, np.array(xs), np.array(ys)
    assert len(notes_of(*go((30, 3)))) == 1                                      # straight on: one held note
    for turn, want in ((10, 1), (30, 3), (-30, -3), (90, 9), (120, 12), (150, 12), (180, 12)):
        n = notes_of(*go((20, 1), (20 + turn, 1)))
        p = pitches([k[2] for k in n], 24, 48)
        print(f"a turn of {turn:4} degrees: {len(n)} notes, {p[-1] - p[0]:+.1f} semitones, {n[1][0] - 1:+.2f} s after it")
        assert len(n) == 2 and (abs(p[1] - p[0] - want) < .3 or abs(turn) == 180 and abs(p[1] - p[0]) == 12) and 0 <= n[1][0] - 1 < .15
    p = pitches([k[2] for k in notes_of(*go((0, 1), (180, 1), (0, 1)))], 24, 48)
    assert abs(p[1] - p[0]) == 12 and p[2] == p[1]                               # back: the octave, then the same note again
    n = notes_of(*go(*[(a * 6, 1 / FPS) for a in range(120)]))                    # a circle, 180 degrees/s
    assert min(b - a for a, b, _ in n[:-1]) >= SHORTEST - 1e-6 and len(n) <= 11
    assert all(0 <= v <= 24 for v in pitches([k[2] for k in n], 12, 24))
    print("all right")


if __name__ == "__main__":
    if sys.argv[1:] != ["test"]:
        raise SystemExit(__doc__)
    test()
