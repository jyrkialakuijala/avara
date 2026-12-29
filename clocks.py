"""The picture "clock": time that runs out.

  alarm      a clock with two bells ticks beside somebody who sleeps; at seven it rings, jumps about, and they sit up
  station    the clock over a platform: the minute jumps, and the train leaves; one runs, and just makes it
  countdown  the last seconds as a ring and as numbers, to zero
  hourglass  the last of the sand

Seconds are real seconds. The sand falls at a constant rate, whatever its height (Beverloo's law), so the levels follow from the volumes.

  python3 -c "import pictures, clocks; clocks.test()"
"""
import functools
import math
import zlib

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import body, window
from rng import Rng
from stage import step
from trials import Honor
from work import Gesture, mid, put

TAU = 2 * math.pi
RATE = 12.0                                                    # strokes of the hammer in a second
SEGMENTS = ("abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcfgd")


BEAT = .5                                                     # s
PHRASE = ((0, "tik"), (1, "tok"), (2, "tik"), (3, "tok"), (4, "ti"), (4 + 1 / 3, "ke"), (4 + 2 / 3, "ty"), (5, "tok"))      # tik-tok-tik-tok-tikety-tok, in six beats
PITCH = dict(tik=.62, tok=.22, ti=.62, ke=.80, ty=.62)
FORCE = dict(tik=.9, tok=1.0, ti=.85, ke=.65, ty=.75)


def strikes(name):
    """When in the phrase this syllable sounds, in s"""
    return [b * BEAT for b, q in PHRASE if q == name]


def passed(x, name):
    """How often the syllable has sounded at x s, with what is between two strikes as a part of 1: so ticks.py finds each one between two frames"""
    at, long = strikes(name), 6 * BEAT
    n, x = divmod(x, long)
    all_ = [at[-1] - long] + at + [at[0] + long]
    k = max(i for i, q in enumerate(all_[:-1]) if q <= x + 1e-9)
    return n * len(at) + k + (x - all_[k]) / (all_[k + 1] - all_[k])


def jump(x):
    """The second hand, in s: it moves only when the clock strikes, also in the tikety; quickly, and it swings a little"""
    long = 6 * BEAT
    n, x = divmod(x + 1e-9, long)
    at = [b * BEAT for b, _ in PHRASE]
    k = max(i for i, q in enumerate(at) if q <= x)
    before = at[k - 1] if k else at[-1] - long
    d = x - at[k]
    return n * long + at[k] - (at[k] - before) * math.exp(-30 * d) * math.cos(60 * d)


@functools.lru_cache(1)
def glass():
    """A bulb of the hourglass: its half width at height h (0: the neck, 1: its far end), and the volume up to there, 0 .. 1"""
    h = np.linspace(0, 1, 400)
    wide = .035 + .965 * np.sin(np.pi / 2 * np.clip(h / .62, 0, 1)) ** 1.5 * np.where(h > .80, np.sqrt(np.clip(1 - ((h - .80) / .24) ** 2, 0, 1)), 1)
    volume = np.concatenate([[0], np.cumsum((wide[1:] ** 2 + wide[:-1] ** 2) / 2)])
    return h, wide, volume / volume[-1]


class Clock(Gesture):
    """Clocks that hurry: alarm (an alarm clock ticks beside a sleeper, then rings and jumps about), station (a platform clock, the train is about to leave, and somebody runs), countdown (the last seconds to zero, in a ring), hourglass (the last of the sand). tick: wood, agogo or cowbell, on which it goes tik-tok; left out, each clock of a film gets another one"""
    about = "urgency, a deadline, now or never, time is running out (countdown, hourglass); a wake-up call, a warning, ignoring no longer (alarm); the last chance, being just in time, punctuality (station)"
    options = dict(what="alarm", tick="")
    TICKS = dict(alarm="wood", station="agogo", countdown="cowbell")             # who plays tik-tok in a clock alone; in a film: different_ticks
    WHATS = ["alarm", "station", "countdown", "hourglass"]
    seconds = 16.0

    @classmethod
    def wrong(cls, given):
        return super().wrong(given) or ([] if given.get("tick", "") in ("", *cls.TICKS.values()) else [f"clock: tick is one of {', '.join(cls.TICKS.values())}"])

    def draw(self, v, t, u):
        t = max(0.0, t)
        self.p = min(1.0, t / self.seconds)
        with window(v):
            v.path([(-186, -146), (186, -146), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", .12))
            getattr(self, "draw_" + self.what)(v, t)

    def hand(self, v, x, y, w, long, wide, color, back=.18):
        """w: 0 .. 1 of a turn, from the top"""
        s, c = math.sin(TAU * w), -math.cos(TAU * w)
        v.path([(x - back * long * s, y - back * long * c), (x + long * s, y + long * c)], wide, color, 1, cap=True)

    def ticking(self, v, x, y, until, a=1.0):
        """until: s from now to the end of the phrase; negative: it has stopped"""
        kind = {"wood": "clock"}.get(q := self.tick or self.TICKS[self.what], "clock-" + q)
        for name in PITCH:
            v.tick(passed(min(-1e-6, -until), name), x, y, kind, a * FORCE[name], height=PITCH[name], name=name)

    def face(self, v, x, y, r, paper, ink):
        v.path(arc(x, y, r, n=61), 0, ink, 1, closed=True, fill=paper)
        for k in range(60):
            s, c = math.sin(TAU * k / 60), math.cos(TAU * k / 60)
            q = .80 if k % 5 == 0 else .90
            v.path([(x + q * r * s, y - q * r * c), (x + .95 * r * s, y - .95 * r * c)], r * (.055 if k % 5 == 0 else .018), ink, 1)

    # ---------------------------------------------------------------- wake up
    def draw_alarm(self, v, t):
        ring = round(.45 * self.seconds)
        d = t - ring                                                     # it rings at d = 0
        on = d > 0
        loud = step(d, 0, .05)
        dawn = step(self.p, .1, .9)
        paper, ink = (.96, .94, .87), (.12, .12, .16)
        floor = 72.0
        # a window, in which the morning comes
        v.path([(62, -120), (158, -120), (158, -34), (62, -34)], 0, "main", 1, closed=True, fill=v.pal.mix("field", "accent", .12 + .55 * dawn))
        v.glow(110, -40, 60, .5 * dawn)
        v.path([(62, -120), (158, -120), (158, -34), (62, -34)], 4, "steel", 1, closed=True)
        v.path([(110, -120), (110, -34)], 2.5, "steel", 1)
        # the bed
        wood = v.pal.mix((.45, .29, .18), "background", .15)
        v.path([(174, 118), (174, 6)], 9, wood, 1, cap=True)
        v.path([(6, 100), (174, 100)], 11, wood, 1)
        v.path([(14, 118), (14, 84)], 8, wood, 1, cap=True)
        v.path(box(92, 84, 160, 24, 7), 0, "main", 1, closed=True, fill=v.pal.mix("silver", "background", .25))
        up = step(d, .35, .75)
        who, coat = self.who(2), v.pal.mix("accent", "background", .2)
        if up < .02:
            breath = 1.2 * math.sin(1.5 * t) * (1 - loud)
            hx, hy = 143.0, 62.0 + 2.0 * loud * math.sin(TAU * 9 * t)
            v.path(box(148, 66, 46, 15, 7), 0, "main", 1, closed=True, fill=v.pal.mix("text" if v.pal.dark else "background", "light", .25))
            skin, hair, style = who
            v.dot(hx + 3, hy - 3, 11.4, hair if style != "bald" else skin, 1)
            v.dot(hx, hy, 10.4, skin, 1)
            v.path([(hx - 7, hy + 0), (hx - 3, hy + 1)], 1.3, (.12, .08, .08), 1, cap=True)
            blanket = [(16, 86), (20, 68), (54, 60 - breath), (98, 54 - 1.6 * breath), (128, 62 - breath), (137, 78), (136, 92), (16, 94)]
        else:                                                            # upright at once
            lean = .95 * (1 - up) - .10
            hop = 7 * math.sin(math.pi * step(d, .4, .8)) if d < .8 else 0
            y = 72 - hop
            ear = [(112 + s * 13, y - 62 + 8 * (1 - up)) for s in (-1, 1)]
            body(v, (118, y), 128, coat, who, ear, [(62, 78), (58, 80)], lean=lean, face=-1, turn=.8, knees=(1, 1), elbows=((-.9, .3), (.9, .3)), mouth=.9 * up)
            blanket = [(16, 86), (20, 68), (54, 60), (86, 57), (112, 66), (134, 78), (136, 92), (16, 94)]
        v.path(blanket, 0, "main", 1, closed=True, fill=v.pal.mix("main", "background", .25))
        v.path(blanket[1:6], 2, "light", .8)
        # the table and the clock
        v.path(box(-92, 84, 128, 9, 2), 0, "main", 1, closed=True, fill=wood)
        v.path([(-140, 88), (-140, 126)], 7, wood, 1)
        v.path([(-44, 88), (-44, 126)], 7, wood, 1)
        shake = loud * math.sin(TAU * RATE * t)
        hop = loud * 7 * abs(math.sin(TAU * 1.5 * d))
        x, y, r = -92 + 2.6 * shake + loud * 9 * math.sin(1.7 * d), 24 - hop, 45.0
        tilt = .07 * shake + loud * .05 * math.sin(2.3 * d)
        q = lambda *points: put(points, x, y, tilt)
        metal, dark = v.pal.mix("accent", "silver", .25), v.pal.mix("accent", (0, 0, 0), .5)
        for s in (-1, 1):
            v.path(q((s * 24, 34), (s * 36, 56)), 6, dark, 1, cap=True)
            c = q((s * 28, -42))[0]
            w = tilt + s * .55
            dome = put([(20 * math.cos(a), 20 * math.sin(a)) for a in np.linspace(math.pi, TAU, 21)], *c, w)
            v.path(dome, 1.2, dark, 1, closed=True, fill=metal)
            if on:
                for k in range(3):                                         # the sound
                    f = (t * 2.2 + k / 3) % 1
                    v.path(arc(c[0], c[1], 24 + 34 * f, *((-1.35, -.25) if s > 0 else (math.pi + .25, math.pi + 1.35)), n=15), 2.6 * (1 - f) + .5, "text", .9 * (1 - f), cap=True)
        v.path(q((0, -44), (13 * shake, -64)), 3, dark, 1, cap=True)
        v.dot(*q((13 * shake, -65))[0], 5, dark, 1)
        v.path(arc(x, y, r + 5, n=61), 1.2, dark, 1, closed=True, fill=metal)
        self.face(v, x, y, r, paper, ink)
        minute = (d / 3600)
        self.hand(v, x, y, tilt / TAU + 7 / 12 + minute / 12, 23, 4.4, ink)
        self.hand(v, x, y, tilt / TAU + minute, 35, 3, ink)
        self.hand(v, x, y, tilt / TAU + jump(d) / 60, 38, 1.4, (.82, .16, .12))
        v.dot(x, y, 3, ink, 1)
        v.glow(x, y, 95, .30 * loud * (.75 + .25 * shake))
        if 0 < d < 1:
            v.spark(x, y - 62, 1 - d, 2.4)
        self.ticking(v, x, y, -d)
        v.tick(max(0.0, d) * RATE, x, y - 50, "bell", .75, height=.55 + .2 * (math.floor(max(0, d) * RATE) % 2), name="ring")

    # ---------------------------------------------------------------- the last train
    def draw_station(self, v, t):
        go = .62 * self.seconds                                           # when the minute jumps
        d = t - go
        floor, edge = 100.0, 78.0
        leave = max(0.0, d - .9)
        gone = .5 * 26 * leave ** 2                                        # it accelerates evenly
        v.path([(-186, 40), (186, 40), (186, edge + 8), (-186, edge + 8)], 0, "main", 1, closed=True, fill=v.pal.mix("background", (0, 0, 0), .25))
        coat = v.pal.mix("main", "background", .18)
        shut = step(d, .15, .55)
        for k in range(-5, 4):                                            # the train
            x = -186 + 128 * k + gone + 40
            if x < -330 or x > 330:
                continue
            v.path(box(x + 62, 34, 124, 88, 7), 1.4, "steel", 1, closed=True, fill=coat)
            v.path([(x + 4, 66), (x + 120, 66)], 4, "accent", .9)
            for w in (28, 96):
                v.path(box(x + w, 20, 34, 30, 4), 1, "steel", 1, closed=True, fill=v.pal.mix("accent", "text", .55), fill_a=.85)
            v.path([(x + 47, -4), (x + 77, -4), (x + 77, 76), (x + 47, 76)], 0, "main", 1, closed=True, fill=v.pal.mix("accent", "text", .4), fill_a=.9)
            for s in (-1, 1):                                              # its doors
                a = x + 62 + s * (22 - 14.5 * shut)
                v.path([(a - 7.5, -4), (a + 7.5, -4), (a + 7.5, 76), (a - 7.5, 76)], 1, "steel", 1, closed=True, fill=v.pal.mix("main", "light", .25))
        v.path([(-186, edge), (186, edge), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "steel", .45))
        v.path([(-186, edge + 6), (186, edge + 6)], 3, "accent", .8)
        # the one who runs: at the open door just before the minute
        speed, door = 62.0, -186 + 40 + 62.0
        late = t - (go - .35)
        if late < 0:
            x = door + speed * -late
            if x < 215:
                Honor.walk(self, v, x, floor - 12 * step(late, -.35, 0), 84, v.pal.mix("accent", "background", .08), self.who(4), 10.5 * t, -1, 1, 1.0)
                bag = (x + 15, floor - 32 + 3 * math.sin(10.5 * t))
                v.path(box(*bag, 17, 13, 2), 1, "steel", 1, closed=True, fill=v.pal.mix((.45, .28, .17), "background", .1))
        elif door + gone < 230:                                          # inside, behind the glass, and out of breath
            who = self.who(4)
            x = door + gone
            v.c.save()
            a, b = v.p(x - 15, -4), v.p(x + 15, 76)
            v.c.rectangle(*a, b[0] - a[0], b[1] - a[1])
            v.c.clip()
            body(v, (x, 40), 84, v.pal.mix("accent", "background", .08), who, [(x - 9, 32), (x + 9, 32)], [(x - 5, 80), (x + 5, 80)], turn=1.0, lean=.06 * math.sin(6 * t), knees=(-1, 1), mouth=.6)
            v.c.restore()
            for s in (-1, 1):
                q = x + s * (22 - 14.5 * shut)
                v.path([(q - 7.5, -4), (q + 7.5, -4), (q + 7.5, 76), (q - 7.5, 76)], 1, "steel", 1, closed=True, fill=v.pal.mix("main", "light", .25), fill_a=.62)
        if 0 < late < .7:
            v.spark(door, 20, 1 - late / .7, 1.6)
        # the clock
        x, y, r = 0.0, -82.0, 52.0
        v.path([(-3, -146), (-3, y - r)], 5, "steel", 1)
        v.glow(x, y, 100, .45)
        paper, ink = (.97, .97, .95), (.09, .09, .11)
        v.path(arc(x, y, r + 4, n=61), 0, "steel", 1, closed=True, fill="steel")
        self.face(v, x, y, r, paper, ink)
        n = 47 + (1 if d >= 0 else 0) + (-math.exp(-20 * d) * math.cos(45 * d) if 0 <= d < 1 else 0)
        self.hand(v, x, y, (8 + n / 60) / 12, 28, 6.5, ink)
        self.hand(v, x, y, n / 60, 43, 5, ink)
        v.dot(x, y, 3.4, ink, 1)                                         # (no second hand: a red one with a disc belongs to the design of a railway)
        if 0 < d < .8:
            v.spark(x, y - r + 4, 1 - d / .8, 1.6)
        self.ticking(v, x, y, -d, .8)
        v.tick(float(d >= 0), x, y, "bell", 1, height=.2, name="minute")
        if late < 0 and door + speed * -late < 200:
            v.tick(10.5 * t / math.pi, 60, floor, "stone", .45, height=.2, name="steps")
        if leave > 0:                                                    # wheels over the joints of the rails
            v.tick(gone / 64, 0, floor, "drum", .5, height=.3, name="wheels")

    # ---------------------------------------------------------------- to zero
    def digit(self, v, n, x, y, h, color, a, ghost):
        w, g = .50 * h, .035 * h
        ends = dict(a=((0, 0), (1, 0)), b=((1, 0), (1, 1)), c=((1, 1), (1, 2)), d=((0, 2), (1, 2)), e=((0, 1), (0, 2)), f=((0, 0), (0, 1)), g=((0, 1), (1, 1)))
        for k, (p, q) in ends.items():
            p, q = ((x + (i - .5) * w - .07 * (j - 1) * h / 2, y + (j - 1) * h / 2) for i, j in (p, q))
            long = math.dist(p, q)
            p, q = mid(p, q, 2.1 * g / long), mid(p, q, 1 - 2.1 * g / long)
            on = k in SEGMENTS[n]
            v.path([p, q], .085 * h, color if on else ghost, a if on else .5, cap=True)

    def draw_countdown(self, v, t):
        zero = math.floor(.84 * self.seconds)
        left = zero - t
        near = 1 - step(left, 2, 7)                                        # it gets warmer
        f = left % 1 if left > 0 else 0.0
        beat = math.exp(-7 * (1 - f)) if left > 0 else 0.0
        color = v.pal.mix("light", "accent", near)
        end = max(0.0, -left)
        x, y, r = 0.0, -2.0, 104.0 + 3 * near * beat + 60 * (1 - math.exp(-3 * end)) * (end > 0)
        a = math.exp(-1.6 * end)
        v.glow(x, y, 185, (.18 + .30 * near + .35 * near * beat) * a + .9 * math.exp(-2.5 * end) * (end > 0))
        for k in range(60):
            s, c = math.sin(TAU * k / 60), -math.cos(TAU * k / 60)
            on = k / 60 < left / zero
            v.path([(x + .90 * r * s, y + .90 * r * c), (x + (1.0 if k % 5 else 1.05) * r * s, y + (1.0 if k % 5 else 1.05) * r * c)], 3.2 if on else 1.6, color if on else "steel", (1 if on else .5) * (a if end else 1), cap=True)
        if left > 0:
            w = TAU * left / zero
            v.spark(x + .95 * r * math.sin(w), y - .95 * r * math.cos(w), .9, 1.1 + .5 * near)
        n = max(0, math.ceil(left - 1e-9))
        blink = 1.0 if end == 0 else .35 + .65 * (end * 2 % 1 < .6)
        ghost = v.pal.mix("background", "steel", .30)
        z = 78 * (1 + .06 * near * beat)
        for k, q in enumerate((n // 10 % 10, n % 10)):
            self.digit(v, q, x + (k - .5) * 60, y, z, color if left > 0 else "accent", blink, ghost)
        if end > 0:                                                      # everything flies apart
            for k in range(60):
                w, q = TAU * (k + self.chance[k]) / 60, 104 + (60 + 190 * self.chance[60 + k]) * (1 - math.exp(-1.5 * end))
                v.dot(x + q * math.sin(w), y - q * math.cos(w), 2.2, "accent", math.exp(-1.1 * end))
            v.spark(x, y, math.exp(-4 * end), 4)
        self.ticking(v, x, y, left, .7 + .3 * near)
        v.tick(float(left <= 0), x, y, "bell", 1, height=.3, name="zero")

    # ---------------------------------------------------------------- the last grains
    def levels(self, p):
        """-> the part of the sand that is above, and how high it stands there and below"""
        f = .42 * (1 - step_flat(p / .86))
        h, _, volume = glass()
        return f, float(np.interp(f, volume, h)), float(np.interp(1 - (.18 + .42 - f), volume, h))

    def draw_hourglass(self, v, t):
        p = self.p
        high, wide, y0 = 104.0, 62.0, -4.0
        f, above, below = self.levels(p)
        h, w, _ = glass()
        half = lambda q: float(np.interp(q, h, w)) * wide
        near = step(p, .5, .86)
        sand, dark = v.pal.mix((.93, .74, .42), "accent", .25 + .45 * near), v.pal.mix((.55, .38, .18), "accent", .2)
        v.glow(0, y0, 170, .22 + .28 * near * (.8 + .2 * math.sin(TAU * t)))
        v.path(arc(0, y0 + high + 17, 92, q=.12, n=41), 0, "text", 1, closed=True, fill=(0, 0, 0), fill_a=.25)
        wood = v.pal.mix((.45, .28, .17), "background", .1)
        for s in (-1, 1):
            v.path([(s * 74, y0 - high - 4), (s * 74, y0 + high + 4)], 6, wood, 1)
        # above: a funnel in its middle that gets deeper; below: a hill at the angle of repose
        if f > .0005:
            top = above * high * .94
            n = np.linspace(0, above * .94, 30)
            dip = min(top * .75, half(above * .94) * .45)
            v.path([(-half(q) + 1.5, y0 - q * high) for q in n] + [(0, y0 - top + dip)] + [(half(q) - 1.5, y0 - q * high) for q in n[::-1]], 0, "main", 1, closed=True, fill=sand)
        heap = min(half(below) * .55, .8 * below * high)
        n = np.linspace(min(.99, below + .25 * heap / high), 1, 30)
        side = half(n[0]) - 1.5
        crest = [(x, y0 + below * high - heap * (1 - abs(x) / max(1, side)) ** 1.15 + .25 * heap) for x in np.linspace(-side, side, 25)]
        v.path(crest + [(half(q) - 1.5, y0 + q * high) for q in n] + [(-half(q) + 1.5, y0 + q * high) for q in n[::-1]], 0, "main", 1, closed=True, fill=sand)
        for k in range(110):                                              # grains that one can see
            q = below + (1 - below) * (.12 + .8 * self.chance[k])
            v.dot((2 * self.chance[120 + k] - 1) * (half(q) - 5), y0 + q * high, .8, dark if k % 3 else "text", .55)
        end = y0 + below * high - .72 * heap
        if f > .0005:
            v.path([(0, y0 - 6), (0, end)], 2.4 * min(1, 14 * f) + .5, sand, 1)
            for k in range(26):
                q = (t * 1.9 + k / 26) % 1
                v.dot(1.6 * math.sin(9 * k), y0 + (end - y0) * q * q, .9, "text" if k % 4 == 0 else dark, .8)
            for k in range(9):
                q = (t * 2.6 + self.chance[300 + k]) % 1
                s = 1 if k % 2 else -1
                v.dot(s * 20 * q, end + 26 * q * q - 12 * q, .9, sand, 1 - q)
        last = (p / .86 - 1) * self.seconds * .86                           # the last grain, alone
        if 0 < last < 1.2:
            q = min(1.0, (last / .8) ** 2)
            v.spark(0, y0 + (end - y0) * q, 1 - step(last, .8, 1.2), 1.6)
        line = [(-half(q), y0 - q * high) for q in h[::-9]] + [(-half(q), y0 + q * high) for q in h[::9]]
        for s in (-1, 1):
            v.path([(-s * x, y) for x, y in line], 2.2, v.pal.mix("light", "text", .4), .95)
        v.path([(-.72 * wide, y0 - .80 * high), (-.80 * wide, y0 - .62 * high), (-.66 * wide, y0 - .42 * high)], 3.5, "text", .30, cap=True)
        v.path([(-.72 * wide, y0 + .55 * high), (-.80 * wide, y0 + .70 * high)], 3.5, "text", .30, cap=True)
        for s in (-1, 1):
            v.path(box(0, y0 + s * (high + 8), 172, 14, 5), 1.2, dark, 1, closed=True, fill=wood)


def step_flat(x):
    return min(1.0, max(0.0, x))


def different_ticks(pictures, title):
    """Every clock of a film ticks on another instrument than the one before it, and than the next if the story names that one. The title says who begins, so films differ too"""
    some, names = [p for p in pictures if isinstance(p, Clock) and p.what in Clock.TICKS], list(Clock.TICKS.values())
    turn, before = zlib.crc32(title.encode()) % len(names), ""
    for p, after in zip(some, [*some[1:], None]):
        if not p.tick:
            p.tick = next(q for q in names[turn:] + names[:turn] if q != before and q != (after.tick if after else ""))
        before, turn = p.tick, (names.index(p.tick) + 1) % len(names)


def test():
    from rng import Rng
    def ticks_of(title, *some):
        film = [Clock(dict(what=w, **({"tick": q} if q else {})), Rng(1)) for w, q in some]
        different_ticks(film, title)
        return [p.tick for p in film]
    three = ticks_of("a", *[("alarm", "")] * 4)
    assert len(set(three[:3])) == 3 and three[3] == three[0] and three == ticks_of("a", *[("alarm", "")] * 4)
    assert {ticks_of(k, ("station", ""))[0] for k in "abcdefgh"} == set(Clock.TICKS.values())
    for k in "abcdef":
        got = ticks_of(k, ("alarm", ""), ("hourglass", ""), ("alarm", "wood"), ("station", ""), ("countdown", "agogo"))
        assert got[1] == "" and got[2] == "wood" and got[4] == "agogo" and got[0] != "wood" and got[3] == "cowbell", got
    assert abs(jump(.45)) < .001 and abs(jump(.95) - .5) < .001                    # the hand stands still between two strikes
    # tik-tok-tik-tok-tikety-tok: every syllable at its time, the tok last, and the hand keeps the time over a phrase
    assert [q for _, q in PHRASE] == "tik tok tik tok ti ke ty tok".split()
    fine = np.arange(-6, 0, .001)
    heard = sorted((round(float(fine[i + 1]) % 3, 2) % 3, name) for name in PITCH for c in [[passed(x, name) for x in fine]] for i in np.flatnonzero(np.diff(np.floor(np.array(c) + 1e-9)) > 0))
    assert len({(round(a * 6) % 18, b) for a, b in heard}) == 8 and heard[-1][1] == "tok", heard
    assert abs(jump(5.99) - jump(2.99) - 3) < 1e-9
    end = [math.floor(passed(-1e-6, name) + 1e-9) - math.floor(passed(-.49, name) + 1e-9) for name in PITCH]
    assert end == [0] * 5, end                                                 # after the last tok there is nothing: what comes then is the bell
    # what leaves the upper bulb is in the lower one, at an even rate
    q = Clock(dict(what="hourglass"), Rng(5))
    h, w, volume = glass()
    some = [q.levels(p) for p in np.linspace(0, .86, 30)]
    up = np.array([np.interp(a, h, volume) for _, a, _ in some])
    down = np.array([1 - np.interp(b, h, volume) for _, _, b in some])
    assert np.abs(np.diff(up, 2)).max() < 1e-3 and up[-1] < 1e-6 and np.abs(up + down - .60).max() < 1e-6 and np.all(np.diff([b for *_, b in some]) < 0), (up, down)
    assert len(SEGMENTS) == 10 and len(set(map(frozenset, SEGMENTS))) == 10
    import colors
    import stage
    import ticks
    assert not Clock.wrong(dict(what="alarm", tick="agogo")) and Clock.wrong(dict(what="alarm", tick="gong"))
    assert 1 / RATE > ticks.APART                                             # every stroke of the bell is heard
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for what in Clock.WHATS:
            q = Clock(dict(what=what), Rng(5))
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 90):
                    q.draw(v, float(t), .5)
    print("clocks all right")


if __name__ == "__main__":
    test()
