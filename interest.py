"""The picture "interest": interest earns interest too. All numbers are calculated: with the rate q, one coin is (1 + q)^n coins after n years, of which
  1                      is your own money
  q n                    is the interest that your own money has earned
  (1 + q)^n - 1 - q n    is the interest on the interest: nothing at first, and one day more than all the rest

  coins     7 % a year for 42 years. Each year is a step of a staircase made of these three parts, and somebody climbs it and grows old
  orchard   an apple a decade from each tree. On the left it is eaten: one tree remains. On the right it is planted: 1, 2, 4, 8, 16, 32 trees
  debt      the same law against you: 20 % a year for 16 years, and the stairs lead down
Each doubling is heard (ticks.py, level): up, and in a debt down.

  python3 interest.py       tests
"""
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import person
from naturalist import shades
from performers import view
from rng import Rng
from stage import step
from work import Gesture, mid

TAU = 2 * math.pi
LAWS = dict(coins=(.07, 42), debt=(.20, 16))                  # rate for a year, years
BEGIN, END = .07, .84                                         # the part of the scene in which the years go by
DECADES = 5


def parts(rate, n):
    """-> your own, the interest on it, the interest on the interest"""
    return 1.0, rate * n, (1 + rate) ** n - 1 - rate * n


def turning(rate):
    """The first year in which the interest on the interest is more than all the rest"""
    return next(n for n in range(1, 1000) if parts(rate, n)[2] > sum(parts(rate, n)[:2]))


def planted():
    """The trees of an orchard where every apple is planted: [(decade when it was planted, its mother, 0: the first tree, 1: its child, 2: later)]"""
    out = [(0, None, 0)]
    for decade in range(1, DECADES + 1):
        out += [(decade, k, min(2, out[k][2] + 1)) for k in range(len(out))]
    return out


class Interest(Gesture):
    """Interest on interest, with exact numbers: coins (a staircase of coins, 7 % a year for 42 years: your own money, its interest, and the interest on the interest, which is nothing at first and in the end more than all the rest; somebody climbs it and grows old), orchard (an apple is eaten, and one tree remains; or it is planted, and there are 2, 4, 8, 16, 32 trees), debt (the same law against you, 20 % a year: the stairs lead down)"""
    about = ("coins: compound interest, saving, starting early, patience, small habits that add up, why the last years give the most; orchard: consuming or investing, giving on, teaching teachers, growth from growth, generations; "
             "debt: debt that grows by itself, neglect, a small problem that is left alone")
    options = dict(what="coins")
    WHATS = ["coins", "orchard", "debt"]
    seconds = 18.0

    def draw(self, v, t, u):
        with view(v):
            super().draw(v, t, u)

    def year(self, p, years):
        return years * min(1.0, max(0.0, (p - BEGIN) / (END - BEGIN)))

    def climbed(self, t, years, turn):
        """The year at a time. If the great moment of the film is in this scene, the interest on the interest overtakes the rest just then"""
        a, b = BEGIN * self.seconds, END * self.seconds
        if self.peak and self.peak > a + 2:
            return float(np.interp(t, [a, self.peak, max(b, self.peak + 3)], [0, turn, years]))
        return self.year(self.p, years)

    def tones(self, v):
        return v.pal.mix("main", "text", .12), v.pal.mix("light", "main", .25), "accent"

    # ---------------------------------------------------------------- the staircase
    def draw_coins(self, v, t, way=1):
        rate, years = LAWS[self.what]
        tones, turn = self.tones(v), turning(rate)
        now = self.climbed(t, years, turn)
        top = sum(parts(rate, years))
        unit, wide = (206 if way > 0 else 178) / top, 318 / (years + 1)
        base = 124.0 if way > 0 else -98.0
        after = step(now, turn - .5, turn + 1.5)
        if way > 0:
            shades(v, -150, 150, lambda f: v.pal.mix("background", "field", .25 + .75 * f))
            v.glow(150, -90, 170, .30 * after)
        else:
            shades(v, -150, 150, lambda f: v.pal.mix("field", (0, 0, 0), .15 + .75 * f))
        place = lambda n: -166 + wide * (n + .5)
        gap = .8 if unit * .25 > 2.4 else .5
        for n in range(min(years, int(now) + 1) + 1):                         # the next step is laid, and then it is climbed
            x, y, grown = place(n), base, step(now - n + 1, 0, .4) if n else 1.0
            for much, tone in zip(parts(rate, n), tones):
                high = much * unit * grown
                if high < .3:
                    continue
                y2 = y - way * high
                v.path([(x - .43 * wide, y), (x + .43 * wide, y), (x + .43 * wide, y2), (x - .43 * wide, y2)], 0, tone, 1, closed=True, fill=tone)
                coin = unit * .25                                             # each coin is a quarter
                v.lines([((x - .43 * wide, y - way * coin * k), (x + .43 * wide, y - way * coin * k)) for k in range(1, int(high / coin) + 1)], gap, v.pal.mix(tone, (0, 0, 0), .35), .55)
                y = y2
        n = int(now)
        f = step(now - n, .4, 1) if n < years else 0
        height = lambda k: base - way * unit * sum(parts(rate, min(k, years)))
        x, y = place(n) + wide * f, height(n) + (height(n + 1) - height(n)) * f if n < years else height(n)
        foot = y if way > 0 else y + 34                                        # in a debt one hangs below the last step
        if way > 0:
            self.older(v, x, foot, 36, "text", 4, 0, now / years, [(-6, -14), (8, -17)], look=1, walk=5 * now if 0 < now < years else 0)
        else:
            self.older(v, x, foot + 3, 34, "text", 4, 0, now / years, [(-4, -33), (4, -33)], look=1)
        flash = max(0.0, 1 - abs(now - turn) / (.06 * years))
        if flash > 0:
            v.glow(place(turn), (base + height(turn)) / 2, 90, .45 * flash)
        # what the colors mean, and the year
        left, row = -160, -118 if way > 0 else 62
        names = ("your own money", "interest", "interest on the interest" + ": now more than all the rest" * (now >= turn)) if way > 0 else ("what was borrowed", "interest", "interest on the interest" + ": now more than all the rest" * (now >= turn))
        shown = (1, step(now, 1, 3), step(now, .25 * turn, .25 * turn + 3))
        for k, (name, tone, a) in enumerate(zip(names, tones, shown)):
            v.dot(left, row + 17 * k, 4, tone, a)
            v.words(left + 10, row + 17 * k + 3.6, name, 11.5, "text", a)
        v.words(left - 4, row + 17 * 3 + 9, f"year {n}: {sum(parts(rate, n)):.1f} times", 12.5, "accent", 1, bold=True)
        # each doubling
        v.tick(math.log2(sum(parts(rate, now))), x, y, "level", 1.0, height=.5 + way * .45 * now / years)

    def draw_debt(self, v, t):
        self.draw_coins(v, t, -1)

    # ---------------------------------------------------------------- the orchard
    def spots(self):
        """Where the 32 trees stand on the right: far from each other, the first in front (best of many, Mitchell)"""
        r, out = Rng(11), [(26.0, 118.0)]
        while len(out) < 2 ** DECADES:
            some = [(r.uniform(-6, 172), r.uniform(-6, 126)) for _ in range(40)]
            out.append(max(some, key=lambda q: min(math.hypot(q[0] - x, 1.7 * (q[1] - y)) for x, y in out)))
        return out

    def apple(self, v, x, y, r, a=1.0):
        v.dot(x, y, r, (.84, .16, .13), a)
        v.dot(x - .3 * r, y - .3 * r, .3 * r, (1, .8, .75), .7 * a)
        v.path([(x, y - .8 * r), (x + .4 * r, y - 1.7 * r)], .25 * r, (.35, .25, .16), a)

    def grown(self, v, x, y, size, t, crown, k):
        v.path([(x, y), (x + .02 * size, y - .5 * size)], .10 * size, (.36, .26, .18), 1, cap=True)
        for j in range(8):
            w = TAU * j / 8 + k
            v.dot(x + .20 * size * math.cos(w) + .012 * size * math.sin(t + j + k), y - .66 * size + .17 * size * math.sin(w), .155 * size, v.pal.mix(crown, (0, 0, 0) if math.sin(w) > .2 else (1, 1, 1), .10), 1)
        v.dot(x, y - .67 * size, .2 * size, crown, 1)
        if size > 16:
            v.dots([(x + .23 * size * math.cos(2.4 * j + k), y - .66 * size + .18 * size * math.sin(3.7 * j + k)) for j in range(5)], .030 * size + .4, (.84, .16, .13), 1)

    def draw_orchard(self, v, t):
        now, tones = self.year(self.p, DECADES + .6), ((.20, .45, .20), (.56, .72, .28), v.pal.mix("accent", (1, 1, 1), .08))
        shades(v, -150, -8, lambda f: v.pal.mix(v.pal.mix((.40, .62, .84), "background", .18), (1.0, .88, .70), f))
        v.glow(-10, -40, 130, .25, "light")
        v.path([(-190, 150)] + [(x, -30 - 9 * math.sin(.02 * x + 1) - 4 * math.sin(.05 * x)) for x in range(-190, 200, 8)] + [(190, 150)], 0, "main", 1, closed=True, fill=(.46, .60, .48))
        shades(v, -14, 150, lambda f: mid((.52, .66, .38), (.32, .48, .22), f))
        v.path([(-38, -16), (-42, 40), (-50, 150)], 9, (.80, .72, .54), 1)
        full = lambda y: 34 + 34 * (y + 6) / 132                                  # nearer is larger
        # on the left each apple is eaten
        x, y = -138.0, 112.0
        self.grown(v, x, y, 74, t, tones[0], 0)
        n, f = int(now), now - int(now)
        eats = n < DECADES
        hand = mid((-15, -74), (5, -62), step(f, .10, .45)) if eats and f < .8 else (-10, -26)
        person(v, -86, y + 14, 80, "steel", self.who(2, 0), [hand, (10, -36)], look=-1)
        if eats and f < .72:
            self.apple(v, -86 + hand[0] - 1, y + 14 + hand[1] - 3, 4.6 * (1 - .75 * step(f, .45, .72)), 1)
        for k in range(min(n, DECADES)):                                          # the cores
            v.path([(-128 + 8 * k, y + 25), (-127 + 8 * k, y + 18)], 2, (.74, .62, .42), 1, cap=True)
        # on the right each apple is planted
        orchard, spots = planted(), self.spots()
        for k in sorted(range(len(orchard)), key=lambda k: spots[k][1]):
            decade, mother, kind = orchard[k]
            x, y = spots[k]
            age = now - decade
            if mother is not None and -.55 < age < 0:                             # it comes from its mother
                f = 1 + age / .55
                a = spots[mother]
                b = a[0], a[1] - .6 * full(a[1])
                self.apple(v, b[0] + (x - b[0]) * f, b[1] + (y - b[1]) * f - 34 * math.sin(math.pi * f), 3.0)
            if age >= 0:
                self.grown(v, x, y, full(y) * (1 if mother is None else step(age, -.25, .62)), t, tones[kind], k)
        px, py = 2.0, 134.0
        person(v, px, py, 80, "accent", self.who(5, 1), [(-9, -36), mid((10, -36), (17, -58), step(f, .45, .7) * (1 - step(f, .85, 1)) if eats else 0)], look=1)
        for x, much in ((-138, 1), (100, 2 ** min(n, DECADES))):
            v.words(x, -100, str(much), 34, "text", 1, bold=True, align=.5, halo=True)
            v.words(x, -83, "tree" if much == 1 else "trees", 12, "text", 1, align=.5, halo=True)
        v.tick(min(now, DECADES), 100, 60, "level", 1.0, height=.05 + .9 * min(1, now / DECADES))


def test():
    import colors
    import stage
    for rate, years in LAWS.values():
        money, own = 1.0, 0.0                                                      # year by year, as a bank does it
        for n in range(years + 1):
            assert abs(sum(parts(rate, n)) - money) < 1e-9 * money and abs(parts(rate, n)[1] - own) < 1e-9
            money, own = money * (1 + rate), own + rate
        assert turning(rate) < .8 * years, "it is seen in time"
    assert turning(.07) == 26 and turning(.20) == 10 and sum(parts(.07, 42)) > 17
    q = planted()
    assert len(q) == 32 and [sum(d <= k for d, *_ in q) for k in range(6)] == [1, 2, 4, 8, 16, 32] and [sum(x[2] == k for x in q) for k in range(3)] == [1, 5, 26]
    pal = stage.Palette(colors.scheme("deep-water"))
    for what, last in (("coins", math.log2(1.07 ** 42)), ("orchard", 5), ("debt", math.log2(1.2 ** 16))):
        q = Interest(dict(what=what), Rng(3))
        ticks, v = [], stage.View(cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)), pal, 32, 26, 0, 0, .17, 1)
        v.tick = lambda count, x, y, kind, a=1.0, height=None, name="": ticks.append((count, height))
        for t in np.linspace(-1, q.seconds + 3, 90):
            q.draw(v, float(t), .5)
        counts, heights = zip(*ticks)
        assert counts == tuple(sorted(counts)) and counts[0] == 0 and abs(counts[-1] - last) < 1e-9 and max(np.diff(counts)) < 1
        assert (heights[-1] < heights[0]) == (what == "debt"), "a debt sinks"
    q = Interest({}, Rng(3))
    q.peak = 11.0
    assert q.climbed(11.0, 42, 26) == 26 and q.climbed(0, 42, 26) == 0 and q.climbed(q.seconds, 42, 26) == 42
    print("interest all right")


if __name__ == "__main__":
    test()
