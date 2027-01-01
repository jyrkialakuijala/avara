"""The picture "tools": the same work with a bad tool and with a good one. Somebody nails the roof on a birdhouse, and a bird waits for it.

  breaks   the nail bends at each blow, then the handle breaks and the head of the hammer flies away. The worker is upset
  better   the same; then somebody hands over a good hammer, a new nail goes home, and the bird moves in
  beside   two workers at the same time: one breaks hammer after hammer, the other makes house after house
The head flies as thrown things do; a good blow drives the nail by the law of work.py: friction in proportion to the depth.
A bad blow is a dull wood block, a good one a note of the marimba (ticks.py). The great moment of the film is the break, or in "better" the last good blow.

  python3 tools.py       tests
"""
import contextlib
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box, person
from naturalist import shades
from performers import view
from rng import Rng
from songbirds import songbird
from stage import step
from work import Gesture, depth, mid, put

TAU = 2 * math.pi
FEET, TALL, AT = 118.0, 184.0, -62.0         # the worker: where the feet are, how tall, where
ROOF, PLACE, BENCH = 19.0, 52.0, 70.0        # the upper side of the roof, where the nail is, the top of the bench
OUT, LONG = 27.0, 60.0                       # how far a new nail stands out; from the hand to the head of the hammer
FACE = 13.0                                  # from the handle to the face of the hammer
RAISED, TURNED = (-30.0, -66.0), -1.9        # the hand before a blow, and how the hammer is turned
DOWN = .17                                   # s, the way down
FALL, THROWN = 340.0, (52.0, -185.0)         # units/s^2, units/s: how the head flies
BENT = .24                                   # rad for each bad blow
STORY = dict(breaks=((.14, .25, .36, .48), (), .48), better=((.07, .14, .21, .29), (.68, .75, .82, .89), .89))      # bad blows (the last one breaks it), good ones, and what is the great moment; parts of the scene


def swing(t, times, gap):
    """0: the hammer is raised, 1: it hits. Slowly up, and faster and faster down"""
    after = [t - x for x in times if x <= t]
    before = [x - t for x in times if x > t]
    up = 1 - step(after[-1], .05, .05 + .5 * gap) if after else 0.0
    return max(up, max(0.0, 1 - before[0] / DOWN) ** 2 if before else 0.0)


def flight(s, x, y, ground):
    """Where the head is s after the break -> x, y, turn; it stays where it comes down"""
    (a, b) = THROWN
    down = (-b + math.sqrt(b * b + 2 * FALL * (ground - y))) / FALL
    f = min(s, down)
    return x + a * f, y + b * f + FALL * f * f / 2, 1.5 * TAU * f / down, down


def hits(t, times):
    """How many blows there were, growing evenly from one to the next: for View.tick"""
    return float(np.interp(t, [times[0] - .35, *times], range(len(times) + 1)))


@contextlib.contextmanager
def smaller(v, x, y, z):
    """What is drawn in here is z times as large, its middle at (x, y)"""
    (a, b), (c, d) = v.p(x, y), v.p(0, 0)
    v.c.save()
    v.c.translate(a, b)
    v.c.scale(z, z)
    v.c.translate(-c, -d)
    try:
        yield
    finally:
        v.c.restore()


def hammer(v, x, y, w, good=True, cracked=0.0, part="all", a=1.0):
    """The hand at (x, y), the handle goes to the right, turned by w. part: all, stump (what stays in the hand) or head (the piece that flies, around its middle)"""
    wood = (.80, .55, .28) if good else (.74, .68, .58)
    steel = (.80, .84, .90) if good else (.52, .42, .37)
    at = lambda points: put(points, x, y, w)
    wide = 7.5 if good else 4.6
    if part == "head":
        at = lambda points: put([(p - LONG, q) for p, q in points], x, y, w)
    if part == "all":
        v.path(at([(-9, 0), (LONG, 0)]), wide, wood, a, cap=True)
        if good:
            v.path(at([(-9, 0), (15, 0)]), wide + 1.6, "accent", a, cap=True)
        elif cracked > 0:
            v.path(at([(27 - 2, -2.4), (29, .2), (28, 1), (31, 2.6)]), .6 + 1.2 * cracked, (.16, .10, .07), a * min(1, 2 * cracked))
    elif part == "stump":
        v.path(at([(-9, 0), (24, 0)]), wide, wood, a, cap=True)
        v.path(at([(23, -2.3), (33, -1.6), (26, -.4), (30, .9), (23, 2.3)]), 0, wood, a, closed=True, fill=wood)
    else:
        v.path(at([(36, 0), (LONG, 0)]), wide, wood, a)
        v.path(at([(37, -2.3), (30, -.8), (34, .2), (28, 1.4), (37, 2.3)]), 0, wood, a, closed=True, fill=wood)
    if part != "stump":
        loose = 0 if good else .10 + .22 * cracked                          # (a bad one sits crooked on its handle)
        top = lambda points: at([(LONG + p, q) for p, q in put(points, 0, 0, loose)])
        v.path(top([(-5.5, FACE - 4), (-6.8, FACE - 3), (-6.8, FACE), (6.8, FACE), (6.8, FACE - 3), (5.5, FACE - 4), (5.5, -6), (3, -17), (-1.5, -19), (0, -9), (-5.5, -6)]), .5, v.pal.mix(steel, (0, 0, 0), .35), a, closed=True, fill=steel)
        if good:
            v.path(top([(-2.8, 7), (-2.8, -5)]), 1.3, (1, 1, 1), .8 * a)
        else:
            for p, q in ((-2, 3), (2.4, -2), (.5, 7)):                       # rust
                v.dot(*top([(p, q)])[0], 1.3, (.58, .28, .14), .9 * a)
    if not good and part != "head":                                          # tape from the last repair
        for q in (11, 15):
            v.path(at([(q, -3), (q + 1.6, 3)]), 2.4, (.86, .84, .78), a)


def face(v, x, y, h, skin, look, mood, wide=0.0):
    """Eyes, brows and a mouth on the face that person() draws. mood -1 (furious) .. 1 (happy); wide: the eyes, in surprise"""
    r = h * .085
    hx, hy = x + .022 * h * look + .22 * r * look, y - h * .78 - r * .98
    line = v.pal.mix(skin, (0, 0, 0), .72) if sum(skin) > 1.0 else v.pal.mix(skin, (1, 1, 1), .55)
    for k in (-1, 1):
        ex = hx + k * r * .36
        v.dot(ex, hy - .08 * r, r * (.17 + .07 * wide), (1, 1, 1), 1)
        v.dot(ex + .05 * r * look, hy - .06 * r, r * .10, (.06, .05, .06), 1)
        slant = .24 * r * max(0, -mood)                                      # (in anger they go down to the nose)
        up = -.36 * r - .16 * r * wide
        v.path([(ex - k * r * .20, hy + up + slant), (ex + k * r * .22, hy + up - .5 * slant)], r * .11, line, 1, cap=True)
    if wide > .5:
        v.dot(hx, hy + .50 * r, .17 * r, line, 1)
    else:
        v.path([(hx + r * .34 * q, hy + .50 * r + .20 * r * mood * (1 - q * q) - .10 * r * mood) for q in np.linspace(-1, 1, 9)], r * .10, line, 1, cap=True)


class Tools(Gesture):
    """Work with bad and good tools: breaks (somebody hammers a nail into a birdhouse; the nail bends, the hammer breaks, its head flies away, and the worker is upset), better (the same, then somebody hands over a good hammer, the nail goes in and a bird moves in), beside (two workers side by side: one breaks hammer after hammer, the other builds house after house)"""
    about = ("breaks: bad tools, cheap things, frustration, anger at work, a job that fails though one tries hard, saving at the wrong end, poor equipment or software; "
             "better: the right tool, help from a colleague, investing in equipment, a second try, craft, relief; "
             "beside: bad against good tools, productivity, the same effort and another result, unequal conditions")
    options = dict(what="breaks")
    WHATS = ["breaks", "better", "beside"]
    seconds = 16.0

    def draw(self, v, t, u):
        with view(v):
            super().draw(v, t, u)

    # ---------------------------------------------------------------- when
    def plan(self):
        """-> the times of the bad blows and of the good ones, s. The great moment of the film, if it is in this scene, is the one that counts"""
        bad, good, great = STORY[self.what]
        peak = self.peak if self.peak and .3 * self.seconds < self.peak < .95 * self.seconds else great * self.seconds
        when = lambda f: float(np.interp(f, [0, great, 1], [0, peak, self.seconds]))
        return [when(f) for f in bad], [when(f) for f in good], when

    # ---------------------------------------------------------------- the place
    def garden(self, v, t):
        sky = v.pal.mix((.47, .66, .82), "main", .22)
        shades(v, -150, 84, lambda f: v.pal.mix(sky, (.99, .92, .78), .75 * f))
        v.glow(-120, -100, 60, .5)
        for x, y, z in ((-60, -112, 1.0), (70, -100, .8), (150, -122, .9)):
            x = (x + 1.4 * t + 190) % 380 - 190
            for a, b, r in ((-11, 2, 7), (0, -2, 10), (11, 2, 7)):
                v.dot(x + a * z, y + b * z, r * z, (1, 1, 1), .75)
        far, near = v.pal.mix((.50, .66, .42), sky, .35), v.pal.mix((.42, .60, .32), "main", .08)
        v.path([(-186, 120)] + [(x, 62 + 9 * math.sin(.017 * x + 1)) for x in np.linspace(-186, 186, 40)] + [(186, 120)], 0, far, 1, closed=True, fill=far)
        shades(v, 92, 150, lambda f: v.pal.mix(near, (.14, .25, .12), .6 * f))

    def house(self, v, x, y, z=1.0, tilt=0.0, k=0):
        """A birdhouse: the middle of its roof's upper side at (x, y). tilt: how loose the roof lies"""
        at = lambda points: [(x + z * a, y + z * b) for a, b in points]
        wall = v.pal.mix((.86, .66, .42), ("accent", "main", "light")[k % 3], .18)
        v.path(at(box(0, 29, 52, 44)), .6, v.pal.mix(wall, (0, 0, 0), .4), 1, closed=True, fill=wall)
        for q in (18, 29, 40):
            v.path(at([(-26, q), (26, q)]), .5, v.pal.mix(wall, (0, 0, 0), .25), .7)
        v.dot(*at([(0, 27)])[0], 9.5 * z, (.14, .09, .07), 1)
        v.path(at([(0, 41), (0, 46)]), 2.6 * z, v.pal.mix(wall, (0, 0, 0), .45), 1, cap=True)
        roof = v.pal.mix((.62, .30, .20), "accent", .25)
        v.path(at(put(box(0, 0, 74, 7.5, 1.5), 0, 3.6, tilt)), .5, v.pal.mix(roof, (0, 0, 0), .4), 1, closed=True, fill=roof)

    def nail(self, v, out, bent=0.0, x=PLACE, y=ROOF, turn=0.0, a=1.0):
        """It stands out so far; bent: rad, in its upper half"""
        if out > .5:
            knee = (0, -.45 * out)
            tip = (knee[0] + .55 * out * math.sin(bent), knee[1] - .55 * out * math.cos(bent))
            side = (math.cos(bent) * 4.2, math.sin(bent) * 4.2)
            v.path(put([(0, 0), knee, tip], x, y, turn), 2.6, (.46, .49, .55), a)
            v.path(put([(tip[0] - side[0], tip[1] - side[1]), (tip[0] + side[0], tip[1] + side[1])], x, y, turn), 2.6, (.36, .39, .45), a, cap=True)
        elif out > -1:
            v.path([(x - 4, y), (x + 4, y)], 1.6, (.36, .39, .45), a, cap=True)

    def bench(self, v):
        wood = v.pal.mix((.55, .38, .24), "background", .08)
        for x in (4, 100):
            v.path([(x, BENCH), (x, FEET + 2)], 7, v.pal.mix(wood, (0, 0, 0), .25), 1)
        v.path(box(PLACE, BENCH + 4, 122, 8, 1.5), 0, wood, 1, closed=True, fill=wood)

    def bird(self, v, t, moves, done):
        """It waits on a post, looks at each blow, and moves in when the house is ready"""
        f = step(done, 0, 1.3)
        x, y = mid((150, 34), (PLACE + 20, ROOF), f)
        post = v.pal.mix((.45, .32, .22), "background", .1)
        v.path([(150, 34), (150, FEET + 4)], 6, post, 1)
        sings = max(0.0, math.sin(5 * t)) * step(done, 1.5, 1.9)
        songbird(v, x, y - 26 * math.sin(math.pi * f), 1.05, v.pal.mix((.24, .44, .74), "main", .3), (.98, .82, .40), -1, sings, math.sin(22 * t) if 0 < f < 1 else None, look=moves)

    # ---------------------------------------------------------------- the worker
    def worker(self, v, t, who, coat, grip, tool, mood=0.0, anger=0.0, wide=0.0, other=None, hop=0.0, look=1, x=AT, front=False):
        """grip: (x, y) of the hand with the tool; tool: draws it; front: before the body, not behind it"""
        skin, hair, style = who
        red = v.pal.mix(skin, (.86, .16, .10), .38 * anger)
        y = FEET - hop
        if not front:
            tool()
        other = other or (x - 26, y - .42 * TALL)
        person(v, x, y, TALL, coat, (red, hair, style), [(other[0] - x, other[1] - y), (grip[0] - x, grip[1] - y)], look=look)
        face(v, x, y, TALL, red, look, mood, wide)
        if front:
            tool()
        if anger > .02:                                                      # a tangle over the head, and steam
            hx, hy = x + 4, y - .78 * TALL - 47
            n = int(20 + 260 * min(1, anger))
            v.path([(hx + 17 * math.sin(.276 * k + .8 * math.sin(3 * t)) + 5 * math.sin(.11 * k + 1), hy + 9 * math.cos(.372 * k + 1.1 * t) + 3 * math.sin(.17 * k + t)) for k in range(n)], 1.9, (.16, .12, .15), .95 * min(1, 2 * anger), cap=True)
            for side in (-1, 1):
                for k in range(3):
                    f = (1.3 * t + k / 3) % 1
                    v.dot(x + 4 + side * (19 + 20 * f), y - .78 * TALL - 18 - 9 * f, 2.2 + 4 * f, (1, 1, 1), .75 * anger * (1 - f))

    def grip_at(self, s, out):
        """The hand and the turn of the hammer when the swing is at s and the nail stands out so far"""
        return mid(RAISED, (PLACE - LONG, ROOF - max(0, out) - FACE), s), TURNED * (1 - s)

    def upset(self, t, s, lasts):
        """What the worker does s after the break -> hand, turn of the stump, other hand, mood, anger, wide eyes, hop, thrown (s since then, or < 0)"""
        look_at, throw = .9, max(1.9, .55 * lasts)
        anger = step(s, look_at, look_at + .5)
        calm = step(s, throw + .5, throw + 1.6)
        up = step(s, look_at - .1, look_at + .35)
        shake = math.sin(19 * t) * 5 * anger * (1 - calm)
        seen = (AT + 42, FEET - .68 * TALL)
        fist = (AT + 46 + shake, FEET - .97 * TALL - .6 * shake)
        hand = mid(mid((PLACE - LONG, ROOF - 30), seen, step(s, .05, .5)), fist, up)
        other = mid((AT - 26, FEET - .42 * TALL), (AT - 46 + shake, FEET - .95 * TALL + .6 * shake), up)
        hand = mid(hand, (AT + 21, FEET - .86 * TALL), calm)                  # in the end both hands hold the head
        other = mid(other, (AT - 17, FEET - .86 * TALL), calm)
        hop = 9 * abs(math.sin(8.5 * t)) * anger * (1 - step(s, throw, throw + .5))
        return hand, -1.35 * step(s, .05, .5) - .25 * shake / 5, other, -anger * (1 - .35 * calm), anger * (1 - .62 * calm), 1 - step(s, look_at - .2, look_at), hop, s - throw

    def broken(self, v, s, out):
        """The head of the bad hammer after the break"""
        x, y, w, down = flight(s, PLACE, ROOF - out - FACE, FEET + 2)
        hammer(v, x, y, w, False, 1, "head")
        if s < .3:
            for k in range(7):                                               # splinters
                a = -2.9 + .4 * k
                v.path([(PLACE - 30 + 150 * s * math.cos(a), ROOF - out - 12 + 130 * s * math.sin(a) + 160 * s * s), (PLACE - 30 + (150 * s + 5) * math.cos(a), ROOF - out - 12 + (130 * s + 5) * math.sin(a) + 160 * s * s)], 1.4, (.74, .68, .58), 1 - s / .3)
        if 0 < s - down < .5:
            for k in (-1, 1):
                v.dot(x + k * (8 + 26 * (s - down)), FEET + 2, 4 + 9 * (s - down), (.86, .80, .68), .6 * (1 - 2 * (s - down)))

    def draw_breaks(self, v, t):
        self.garden(v, t)
        bad, good, when = self.plan()
        gap, gone = bad[1] - bad[0], t - bad[-1]
        struck = sum(x <= t for x in bad)
        bent, out = BENT * struck, OUT - 1.2 * struck
        helps, given = (when(.50), when(.60)) if good else (1e9, 1e9)
        fresh = step(t, when(.60), when(.64)) if good else 0.0               # the old nail goes, a new one comes
        ready = sum(x <= t for x in good)
        if ready:
            out = OUT * (1 - depth(ready, len(good)) * (1 if ready == len(good) else .97))
        rattle = sum(math.exp(-(t - x) / .12) * math.sin(60 * (t - x)) for x in bad + good if x <= t)
        loose = (-.075 + .02 * rattle) * (1 - step(t, good[0], good[0] + .1) if good else 1)
        done = t - good[-1] if good else -1.0
        self.bird(v, t, max([0.0] + [math.exp(-abs(t - x) / .3) for x in bad + good]), done)
        self.bench(v)
        self.house(v, PLACE, ROOF, tilt=loose)
        if fresh < 1:
            f = fresh * (when(.64) - when(.60)) if good else 0
            self.nail(v, OUT - 1.2 * struck, bent, PLACE + 70 * f, ROOF - 130 * f + 170 * f * f, 7 * f, 1 - step(fresh, .6, 1))
        if fresh > .7:
            self.nail(v, out if ready else OUT, a=step(fresh, .7, 1))
        who, coat = self.who(1, 0), v.pal.mix("accent", (.9, .5, .2), .2)
        if gone < 0:                                                         # the bad hammer, while it holds
            s = swing(t, bad, gap)
            hand, w = self.grip_at(s, OUT - 1.2 * max(0, struck - (s > .9 and struck > 0)))
            self.worker(v, t, who, coat, hand, lambda: hammer(v, *hand, w, False, struck / (len(bad) - 1)), mood=.25 - .22 * struck)
        else:
            self.broken(v, gone, OUT - 1.2 * len(bad))
            hand, w, other, mood, anger, wide, hop, thrown = self.upset(t, gone, (given if good else self.seconds) - bad[-1])
            relief, tool, look = 0.0, lambda: None, 1
            if thrown < 0:
                tool = lambda: hammer(v, *hand, w, False, 1, "stump")
            elif thrown < 1.5:
                hammer(v, hand[0] + 190 * thrown, hand[1] - 120 * thrown + 190 * thrown ** 2, -1.35 + 9 * thrown, False, 1, "stump", 1 - step(thrown, 1, 1.5))
            if good and t > helps - .5:
                relief = step(t, helps, given)
                come = step(t, helps - .5, given - .3)
                back = step(t, given + .2, good[0])
                hx = -235 + 106 * come - 10 * back
                take = step(t, given - .35, given + .05)
                holds = mid((hx + 22, FEET - .50 * TALL), (hx + 44, FEET - .66 * TALL), step(come, .5, 1) * (1 - back))
                person(v, hx, FEET + 3, TALL * .97, "main", self.who(6, 1), [(-16, -.42 * TALL), (holds[0] - hx, holds[1] - FEET - 3)], look=1, walk=9 * come * (come < 1))
                face(v, hx, FEET + 3, TALL * .97, self.who(6, 1)[0], 1, .8)
                look = -1 if helps < t < given + .1 else 1
                rest = (AT + 28, FEET - .52 * TALL)
                hand = mid(hand, mid((AT - 20, FEET - .62 * TALL), rest, step(t, given, given + .5)), relief)
                other = mid(other, (AT - 24, FEET - .42 * TALL), relief)
                if t < good[0] - gap:
                    at, turn = mid(holds, hand, take), -1.2
                else:
                    f = step(t, good[0] - gap, good[0] - .4 * gap)
                    s = swing(t, good, good[1] - good[0]) if done < .1 else 1 - step(done, .1, .8)
                    now = OUT * (1 - depth(max(0, ready - (s > .9 and ready > 0)), len(good))) if ready < len(good) else 0
                    strike, w = self.grip_at(s, now)
                    hand, turn = mid(hand, strike, f), -1.2 + (w + 1.2) * f
                    if done > .1:                                            # lifted in triumph
                        hand, turn = mid(strike, (AT + 42, FEET - .98 * TALL - 2 * math.sin(6 * t)), step(done, .1, .8)), w
                        other = mid(other, (AT - 42, FEET - .98 * TALL + 2 * math.sin(6 * t)), step(done, .1, .8))
                    at = hand
                tool = lambda: hammer(v, *at, turn)
                mood, anger, wide = mood + (.9 - mood) * relief, anger * (1 - step(relief, 0, .7)), 0
            self.worker(v, t, who, coat, hand, tool, mood, anger, wide, other, hop, look, front=bool(good) and helps < t < good[0] - gap)
        for x in bad[:-1] + good:
            if 0 <= t - x < .22:
                v.spark(PLACE, ROOF - out, 1 - (t - x) / .22, .7 if x in bad else 1.3)
        v.tick(hits(t, bad[:-1]), PLACE, ROOF, "wood", .9, height=.1, name="bad")
        v.tick(hits(t, bad[-1:]), PLACE, ROOF, "stone", 1.0, name="break")
        down = bad[-1] + flight(0, PLACE, ROOF - OUT + 1.2 * len(bad) - FACE, FEET + 2)[3]
        v.tick(hits(t, [down]), 130, FEET, "drum", .8, height=.1, name="lands")
        if good:
            v.tick(hits(t, good), PLACE, ROOF, "marimba", 1.0, height=.25 + .2 * ready, name="good")
            if 0 <= done < 1.2:
                v.glow(PLACE, ROOF, 60, .6 * (1 - done / 1.2))

    draw_better = draw_breaks

    # ---------------------------------------------------------------- side by side
    def rounds(self):
        """-> how long one hammer lasts at the left, s, and in how much time a house is made at the right"""
        n = max(2, round(self.seconds / 5.5))
        return self.seconds / n, self.seconds / n / 2

    def draw_beside(self, v, t):
        self.garden(v, t)
        slow, quick = self.rounds()
        for side, long in ((-1, slow), (1, quick)):
            n, f = divmod(max(0.0, min(t, self.seconds - 1e-6)), long)
            n = int(n)
            before = n
            with smaller(v, side * 92 - 8, 42, .58):
                if side < 0:
                    blow = [.13 * long, .25 * long, .37 * long]
                    struck, gone = sum(x <= f for x in blow), f - blow[-1]
                    for k in range(before):                                  # the heap of what has broken
                        hammer(v, 118 + 11 * math.sin(2.4 * k), FEET + 4 - 9 * k, .5 + 2.1 * k, False, 1, "head")
                    self.bench(v)
                    self.house(v, PLACE, ROOF, tilt=-.075)
                    self.nail(v, OUT - 1.2 * struck, BENT * struck)
                    who, coat = self.who(2, 1), v.pal.mix("accent", (.9, .5, .2), .2)
                    if gone < 0:
                        s = swing(f, blow, blow[1] - blow[0])
                        hand, w = self.grip_at(s, OUT - 1.2 * struck)
                        self.worker(v, t, who, coat, hand, lambda: hammer(v, *hand, w, False, struck / 2), mood=-.25 - .2 * min(n, 3))
                    else:
                        self.broken(v, gone, OUT - 1.2 * len(blow))
                        hand, w, other, mood, anger, wide, hop, thrown = self.upset(t, gone, long - blow[-1])
                        self.worker(v, t, who, coat, hand, (lambda: hammer(v, *hand, w, False, 1, "stump")) if thrown < 0 else lambda: None, mood, anger, wide, other, hop)
                else:
                    blow = [.22 * long, .40 * long, .58 * long]
                    ready = sum(x <= f for x in blow)
                    out = OUT * (1 - depth(ready, 3)) if ready else OUT
                    away = step(f, .70 * long, .98 * long)
                    self.bench(v)
                    for k in range(before + 1):                              # the houses that are ready stand in rows behind
                        x, y, z = self.finished(k)
                        g = away if k == before else 1
                        if k < before or away > 0:
                            v.path([(x, y + 50 * z), (x, FEET - 30)], 4, (.45, .32, .22), step(g, .8, 1))
                            p = mid((PLACE, ROOF), (x, y), g)
                            self.house(v, p[0], p[1] - 40 * math.sin(math.pi * g), 1 + (z - 1) * g, 0, k)
                    if away <= 0 or f > .98 * long:
                        self.house(v, PLACE, ROOF, tilt=-.075 * (ready == 0), k=n)
                        self.nail(v, out if ready < 3 else 0)
                    s = swing(f, blow, blow[1] - blow[0])
                    hand, w = self.grip_at(s, out if ready < 3 else 0)
                    self.worker(v, t, self.who(5, 0), "main", hand, lambda: hammer(v, *hand, w), mood=.85)
        v.path([(0, -140), (0, 140)], 1.2, "text", .35)
        ends = max(2, round(self.seconds / 5.5))
        v.tick(hits(t, [slow * (n + q) for n in range(ends) for q in (.13, .25)]), -60, 0, "wood", .8, height=.1, name="bad")
        v.tick(hits(t, [slow * (n + .37) for n in range(ends)]), -60, 0, "stone", .9, name="break")
        v.tick(hits(t, [quick * (n + q) for n in range(2 * ends) for q in (.22, .40, .58)]), 110, 0, "marimba", .8, height=.3 + .35 * ((t / quick) % 1), name="good")

    def finished(self, k):
        """Where house k stands when it is ready: x, y, size"""
        row, place = divmod(k, 4)
        return -76 + 68 * place + 24 * (row % 2), -172 - 56 * row, .62


def test():
    import colors
    import stage
    import ticks
    times = [1.0, 2.0, 3.0]
    assert all(swing(x, times, 1) == 1 for x in times) and swing(1.7, times, 1) == 0 and swing(2.99, times, 1) > swing(2.9, times, 1) > swing(2.85, times, 1)
    x, y, _, down = flight(9, 50, -10, 120)
    assert abs(y - 120) < 1e-6 and 1 < down < 2.5 and x < 175, "the head stays in the picture"
    pal = stage.Palette(colors.scheme("deep-water"))
    for what in Tools.WHATS:
        for seconds, peak in ((10.0, None), (16.0, None), (20.0, 12.0)):
            q = Tools(dict(what=what), Rng(5))
            q.seconds, q.peak = seconds, peak
            v, now, seen, last = stage.View(cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)), pal, 32, 26, 0, 0, .17, 1), {}, {}, {}
            v.tick = lambda count, x, y, kind, a=1.0, height=None, name="": now.__setitem__(name, (count, kind))
            for n in range(int(24 * (seconds + 2))):
                now.clear()
                q.draw(v, n / 24, min(1, n / 24 / seconds))
                assert (v.ox, v.oy, v.z) == (32, 26, .17)
                for name, (count, kind) in now.items():
                    assert kind in ticks.PLAYS and 0 <= count - last.get(name, 0) < ticks.JUMP
                    if math.floor(count + 1e-9) > math.floor(last.get(name, 0) + 1e-9):
                        seen.setdefault(name, []).append(n / 24)
                    last[name] = count
            if what == "beside":
                assert len(seen["good"]) == 6 * len(seen["break"]), "two houses while one hammer breaks"
            else:
                bad, good, _ = q.plan()
                assert len(seen["bad"]) == 3 and len(seen["break"]) == 1 and len(seen.get("good", ())) == len(good)
                if peak:
                    assert abs((good or bad)[-1] - peak) < 1e-6, "what counts comes at the great moment"
    print("tools all right")


if __name__ == "__main__":
    test()
