"""The lights of a film as notes: each color its own instrument.      python3 lights.py films/NAME      -> work/lights.txt
                                                                     python3 lights.py test

What a light sounds like comes from its color as it is drawn (any color scheme), not from its name:
  red            pizzicato strings                  orange, yellow   marimba, harp: warm, mellow, lower
  green          staccato flutes                    blue             celesta with a shimmer: a soft echo an octave higher
  violet         music box                          white            glockenspiel: the most brilliance
The whiter or bluer, the more brilliant (harder mallets, no low-pass filter); the warmer, the softer.
Its height on the screen is its pitch (a note of the chord that sounds), its side is where it is heard, its light is its loudness.

Not chaos: in one row of lights (no gap over GAP) there are at most two instruments. With three or more, the one with the most light plays
the whole row, and the colors remain only as brilliance. And what goes on and on gets softer (a leaky integrator), up to TIRED dB.

A light that moves is a held note that follows its turns (paths.py), on a held relative of the instrument: cello for red, clarinet for orange, horn
for yellow, flute for green, choir for blue, oboe for violet, strings for white.

How a light comes is how its note begins. One that is there at once (within SUDDEN s) gets a small flash in the picture, work/flashes.json, which film.py
draws, and is struck hard: louder and more brilliant. One that fades in (over SLOW s or more) has no stroke at all: it is a grain, some sines and the
held relative of its instrument in a window like a Gabor function's, whose top is where the light is at its brightest. Between them: a soft stroke.
Not more than one flash each CALM_FLASH s.

A light counts when it is new: more light in a place than there was a moment ago there or beside it, so a moving light is one note,
not many (as SuperFlux does for the onsets in a spectrogram, with a maximum over the neighbours).
"""
import colorsys
import json
import os
import sys

import numpy as np

FPS, COLS, ROWS = 30, 32, 18
KEEP = 1.0                           # s, leaky memory of how much light a place had
LEAST = .10                          # the least new light, as a part of the film's strong lights
APART = .09                          # s between two notes
DENSE, CROWD = 2.0, .12              # s, part: among many lights only the stronger ones sound (each one in that time asks so much more light of the next)
SUDDEN, SLOW = .10, .30              # s, how long a light takes from 0.15 to 0.85 of its brightness
HARD = 1.8                           # a strike in amplitude: up to 6 dB over the music in its best third octave, median 2.5 (tides); 1: a light as it was before
CALM_FLASH = .40                     # s
WINDOW = .33                         # s, the longest rise of a grain
GAP, LONGEST = .7, 6.0               # s: a row ends with a gap, or after so long
REST, TIRED = 8.0, 9.0               # s, dB: how soon the ear forgets, how much softer what goes on and on gets
# who: (number in pajupilli/ambient's engine.cc, lowest and highest pitch in Hz, length of the note in s, 0: rings out)
WHO = dict(pizzicato=(28, 130, 780, 0), marimba=(13, 130, 700, 0), harp=(17, 150, 900, 0), flute=(6, 390, 1150, .11), celesta=(16, 520, 1600, 0),
           musicbox=(29, 520, 1800, 0), glockenspiel=(15, 1000, 2200, 0))


def voice(c):
    """(r, g, b) -> instrument, brilliance 0 .. 1"""
    h, s, v = colorsys.rgb_to_hsv(*c)
    r, _, b = (x / max(v, 1e-6) for x in c)
    brilliance = float(np.clip(.45 + .55 * (b - r) + .5 * (1 - s) ** 2, 0, 1))
    if s < .22:
        return "glockenspiel", brilliance
    h *= 360
    for end, who in ((18, "pizzicato"), (45, "marimba"), (72, "harp"), (182, "flute"), (255, "celesta"), (322, "musicbox"), (361, "pizzicato")):
        if h < end:
            return who, brilliance


def record(film):
    """How much light of each color is in each place: {color: array (times, ROWS, COLS)}"""
    import film as films
    import stage
    got, count = {}, int(film.total * FPS)
    film.flashes = []                                                # (those of the last time are not lights)
    places = {}
    real, dust = stage.glow, films.Film.specks

    def note(c, pal, x, y, r, a, color="accent"):
        x, y = c.user_to_device(x, y)                                # the surface has one pixel for each place
        i, j = int(np.floor(y)), int(np.floor(x))
        a *= 1 - film.fades(n / FPS)[0]                              # (what is covered is not heard)
        if a > .004 and 0 <= i < ROWS and 0 <= j < COLS:
            if color not in got:
                got[color] = np.zeros((count, ROWS, COLS), "float32")
            got[color][n, i, j] += a * min(r, 40)
            places.setdefault((color, n), []).append((x / COLS, y / ROWS, a * min(r, 40)))
    stage.glow, films.Film.specks = note, lambda *_: None
    try:
        for n in range(count):
            films.surface(film, n / FPS, ROWS, still=n / FPS, named=False)
    finally:
        stage.glow, films.Film.specks = real, dust
    film.where_lit = places
    return got


def rise(field, t, side, height):
    """How the light that is new at t comes up: s from 0.15 to 0.85 of its brightness, and when it is there"""
    k, i, j = round(t * FPS), int((1 - height) * ROWS), int(side * COLS)
    first = max(0, k - 20)
    y = field[first:k + 30, max(0, i - 1):i + 2, max(0, j - 1):j + 2].sum((1, 2))
    top = int(y.argmax())
    low, high = np.flatnonzero(y[:top + 1] < .15 * y[top]), np.flatnonzero(y[:top + 1] > .85 * y[top])
    there = max(int(high[0]), 0)
    return (there - (int(low[-1]) if len(low) else 0)) / FPS, (first + there) / FPS


def manner(some, fields, names):
    """-> for each light (rise, when it is there, does it flash)"""
    out, last = [], -9.0
    for t, color, side, height, much in some:
        secs, there = rise(fields[names[color]], t, side, height)
        flash = secs <= SUDDEN and much > .35 and t - last >= CALM_FLASH
        last = t if flash else last
        out.append((secs, there, flash))
    return out


def once(some, how):
    """A light that fades in is new for many frames: only the first time counts"""
    kept = []
    for x, h in zip(some, how):
        if not any(k[1] == x[1] and abs(m[1] - h[1]) < .1 and abs(k[2] - x[2]) < 3 / COLS and abs(k[3] - x[3]) < 3 / ROWS and x[0] <= m[1] + .25 for k, m in kept[-12:]):
            kept.append((x, h))
        else:                                                        # (its brightness is that of the strongest)
            n = next(i for i in range(len(kept) - 1, -1, -1) if kept[i][0][1] == x[1] and abs(kept[i][1][1] - h[1]) < .1 and abs(kept[i][0][2] - x[2]) < 3 / COLS and abs(kept[i][0][3] - x[3]) < 3 / ROWS)
            kept[n] = ((*kept[n][0][:4], max(kept[n][0][4], x[4])), kept[n][1])
    return [k for k, _ in kept], [h for _, h in kept]


def flashes(film, some, how, names):
    """The place of each flash for some frames, so that it stays on a light that moves: [[time, color, strength, [[x, y], ...]], ...] in parts of the screen"""
    out = []
    for (t, color, side, height, much), (_, _, flash) in zip(some, how):
        if not flash:
            continue
        x, y, way = side, 1 - height, []
        for n in range(round(t * FPS), round(t * FPS) + 14):
            near = [(np.hypot((px - x) * 16, (py - y) * 9) - .02 * w, px, py) for px, py, w in film.where_lit.get((names[color], n), []) if np.hypot((px - x) * 16, (py - y) * 9) < 1.2]
            if near:
                _, x, y = min(near)
            way.append([round(x, 4), round(y, 4)])
        out.append([round(t, 3), names[color], round(min(1.0, .45 + .5 * much), 2), way])
    return out


def around(x):
    y = np.pad(x, 1)
    return np.max([y[1 + i:1 + i + x.shape[0], 1 + j:1 + j + x.shape[1]] for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)


def onsets(fields, colors):
    """-> [(time, color, side 0 .. 1, height 0 .. 1, light)]"""
    strong = np.quantile(np.concatenate([f[f > 0] for f in fields.values()] or [np.ones(1)]), .9)
    out, keep = [], np.exp(-1 / FPS / KEEP)
    for name, f in fields.items():
        memory, rise = np.zeros(f.shape[1:]), np.zeros(f.shape[1:])
        for n, now in enumerate(f):
            old = around(memory)
            rise = rise * np.exp(-1 / FPS / .1) + np.maximum(0, now - old)      # a light needs some frames to come up
            memory = np.maximum(memory * keep, now)
            for _ in range(3):                                                   # at most three new ones of a color in a frame
                i, j = np.unravel_index(np.argmax(rise), rise.shape)
                if rise[i, j] < LEAST * strong:
                    break
                out.append((n / FPS, colors[name], (j + .5) / COLS, 1 - (i + .5) / ROWS, min(1.5, float(rise[i, j] / strong))))
                rise[max(0, i - 2):i + 3, max(0, j - 2):j + 3] = 0
                memory[max(0, i - 1):i + 2, max(0, j - 1):j + 2] = np.maximum(memory[max(0, i - 1):i + 2, max(0, j - 1):j + 2], now[i, j])
    return sorted(out)


def thin(some):
    """Not closer than APART: the stronger one stays; and where there are many, only the stronger ones"""
    out, crowd, last = [], 0.0, 0.0
    for x in some:
        crowd *= np.exp(-(x[0] - last) / DENSE)
        last = x[0]
        if x[4] < CROWD * crowd:
            continue
        if out and x[0] - out[-1][0] < APART:
            if x[4] > out[-1][4]:
                out[-1] = (out[-1][0], *x[1:])
        else:
            out.append(x)
            crowd += 1
    return out


def orchestrate(some, how=None):
    """-> rows for the engine: time, instrument, pitch, side, loudness (amplitude), brilliance, length, rise of a grain (s; 0: a note)"""
    import paths
    rows = []
    for n, x in enumerate(some):
        x = (*x, how[n] if how else (.2, x[0], False))
        if not rows or x[0] - rows[-1][-1][0] > GAP or x[0] - rows[-1][0][0] > LONGEST:
            rows.append([])
        rows[-1].append(x)
    out, tired, last, struck, hit = [], 0.0, 0.0, 0.0, 0.0
    for row in rows:
        light = {}
        for x in row:
            who = voice(x[1])[0]
            light[who] = light.get(who, 0) + x[4]
        alone = max(light, key=light.get) if len(light) > 2 else None
        for t, color, side, height, much, (secs, there, flash) in row:
            who, brilliance = voice(color)
            who = alone or who
            number, low, high, length = WHO[who]
            tired *= np.exp(-(t - last) / REST)
            last = t
            loud = 10 ** (-TIRED * tired / (tired + 12) / 20) * min(1.0, .35 + .65 * much)
            tired += 1
            hz = low * (high / low) ** float(np.clip(height * 1.2 - .1, 0, 1))
            if secs >= SLOW and not flash:                           # it fades in: a grain
                up = min(WINDOW, there - t if there - t > .1 else secs)
                number, low, high = paths.HELD[who]
                hz /= 2 ** max(0, np.ceil(np.log2(hz / (1.2 * high))))
                out.append((there - up, number, hz, side, loud, brilliance, 0, up))
                continue
            if flash:                                                # struck hard
                struck *= np.exp(-(t - hit) / REST)                  # (only other strikes tire a strike, and less)
                hit = t
                loud = HARD * float(np.clip((hz / 400) ** .35, .9, 1.5)) * 10 ** (-3 * struck / (struck + 12) / 20) * min(1.0, .35 + .65 * much)
                brilliance = min(1.0, brilliance + .3)
                struck += 1
            elif how:
                loud, brilliance = .8 * loud, max(0.0, brilliance - .1)
            out.append((t, number, hz, side, loud, brilliance, length, 0))
            if who == "celesta":
                out += [(t + .07 * k, number, 2 * hz if 2 * hz < 1650 else hz, side, loud * .4 ** k, brilliance, 0, 0) for k in (1, 2)]
    return sorted(out)


def write(folder):
    import film as films
    import paths
    import solos
    film = films.Film(folder)
    fields = record(film)
    taken = [(p["start"], p["end"]) for p in film.plan["pieces"]] + [(a, b) for a, b, _ in solos.pauses(film.plan)]
    lines = [k for k in paths.record(film) if k[1][0] > 2 and k[1][-1] < film.scenes[-1]["end"]]
    long, heard = paths.held(lines, {k[0]: film.pal.color(k[0]) for k in lines}, voice, lambda a, b: any(p < b and a < q for p, q in taken))

    def moves(x):                                                                # is it one of the lights that are held notes?
        return any(k[1][0] - .2 < x[0] < k[1][-1] + .1 and abs(np.interp(x[0], k[1], k[5]) - x[2]) < .06 and abs(np.interp(x[0], k[1], k[6]) - x[3]) < .1 for k in heard)
    some = [x for x in thin(onsets(fields, {k: film.pal.color(k) for k in fields})) if 2 < x[0] < film.scenes[-1]["end"] and not moves(x)]
    names = {tuple(film.pal.color(k)): k for k in fields}
    some = [(x[0], tuple(x[1]), *x[2:]) for x in some]
    some, how = once(some, manner(some, fields, names))
    json.dump(dict(total=film.total, flashes=flashes(film, some, how, names)), open(os.path.join(folder, "work", "flashes.json"), "w"))
    struck = orchestrate(some, how)
    notes = sorted(struck + [(*x, 0) for x in long])
    with open(os.path.join(folder, "work", "lights.txt"), "w") as f:
        f.writelines(" ".join(f"{x:.4g}" if n else f"{x:.3f}" for n, x in enumerate(row)) + "\n" for row in notes)
    names = {v[0]: k for k, v in WHO.items()}
    count = {}
    for x in (y for y in struck if not y[7]):
        count[names[x[1]]] = count.get(names[x[1]], 0) + 1
    print(f"lights: {len(some)} new lights in {film.total:.0f} s; notes: " + ", ".join(f"{k} {v}" for k, v in sorted(count.items(), key=lambda x: -x[1]))
          + f"; {sum(h[2] for h in how)} flash, {sum(x[7] > 0 for x in struck)} grains; {len(heard)} of {len(lines)} moving lights as {len(long)} held notes, {np.mean([x[6] for x in long] or [0]):.1f} s each")


def test():
    hues = dict(red="E03030", orange="FFB25A", yellow="F5DC40", green="40C060", mint="86E3D6", blue="4060F0", violet="A050E0", white="F4FAF8")
    rgb = {k: tuple(int(v[i:i + 2], 16) / 255 for i in (0, 2, 4)) for k, v in hues.items()}
    want = dict(red="pizzicato", orange="marimba", yellow="harp", green="flute", mint="flute", blue="celesta", violet="musicbox", white="glockenspiel")
    for k, c in rgb.items():
        print(f"{k:7} {voice(c)[0]:13} brilliance {voice(c)[1]:.2f}")
        assert voice(c)[0] == want[k], k
    shine = {k: voice(c)[1] for k, c in rgb.items()}
    assert min(shine["white"], shine["blue"]) > shine["green"] > max(shine["orange"], shine["yellow"])
    row = [(.3 * n, rgb[k], .5, .5, 1 + (k == "red")) for n, k in enumerate(["red", "green", "blue", "white", "red", "orange"])]
    assert {x[1] for x in orchestrate(row)} == {28}                              # many colors in a row: one instrument
    assert {x[1] for x in orchestrate(row[:2])} == {28, 6}                       # two: each its own
    assert {x[1] for x in orchestrate([row[0], (3, *row[1][1:]), (6, *row[3][1:])])} == {28, 6, 15}      # in rows of their own
    f = np.zeros((90, ROWS, COLS), "float32")
    for n in range(10, 80):
        f[n, 9, 2 + (n - 10) // 3] = 10                                          # one light that moves
    assert len(onsets({"a": f}, {"a": rgb["red"]})) == 1
    f[50:, 3, 28] = 10                                                           # and another that comes
    got = onsets({"a": f}, {"a": rgb["red"]})
    assert len(got) == 2 and abs(got[1][0] - 50 / FPS) < .04 and got[1][2] > .8 and got[1][3] > .7
    f = np.zeros((120, ROWS, COLS), "float32")
    f[30:, 4, 5], f[60:, 12, 25] = 10, np.clip(np.arange(60) / 18, 0, 1) * 10      # one at once, one within 0.6 s
    some = onsets({"a": f}, {"a": rgb["orange"]})
    some, how = once(some, manner(some, {"a": f}, {rgb["orange"]: "a"}))
    rows = orchestrate(some, how)
    print("at once and slowly:", [(round(a, 2), round(b, 2), c) for a, b, c in how], [(round(x[0], 2), x[1], round(x[4], 2), round(x[5], 2), round(x[7], 2)) for x in rows])
    assert len(rows) == 2 and [h[2] for h in how] == [True, False] and rows[0][7] == 0 and rows[1][7] > .2 and rows[1][1] == 3 and rows[0][4] > rows[1][4] and abs(rows[1][0] + rows[1][7] - 2.55) < .1
    loud = [x[4] for x in orchestrate([(.2 * n, rgb["red"], .5, .5, 1) for n in range(100)])]
    print(f"100 equal lights: the last {20 * np.log10(loud[-1] / loud[0]):.1f} dB")
    assert -TIRED < 20 * np.log10(loud[-1] / loud[0]) < -4
    print("all right")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    test() if sys.argv[1] == "test" else write(sys.argv[1])
