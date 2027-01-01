"""The picture "naturalist": two ways to love nature. One takes it, one looks at it.

  herbarium     from a meadow into a book, flower after flower, each with its name; the colors go, 1 - exp(-t / T), and in the end the bee finds a meadow without flowers and a book without honey
  telescope     Jupiter where it really stands on one evening, and its four moons where they really are from night to night (J. Meeus, Astronomical Algorithms, ch. 44); only dots go into the notebook
  microscope    a drop of a lake: Paramecium, Volvox, Vorticella, Daphnia, Euglena, diatoms, each with its own way to move
In the last two the round field of the glass becomes the pupil of the one who looks.

  python3 naturalist.py       checks the moons with what Galileo saw, and draws everything once
"""
import contextlib
import functools
import math

import cairo
import numpy as np

import nightsky
import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import body, joint, view
from rng import Rng
from stage import pink, step
from work import Gesture, mid, put

TAU, RAD = 2 * math.pi, math.pi / 180

# name, color, color when dried (red and blue fade or turn brown, yellow goes pale), height of the living one
FLOWERS = (("Ranunculus acris", (1.0, .82, .10), (.86, .78, .55), 82), ("Papaver rhoeas", (.90, .17, .10), (.47, .22, .25), 98), ("Centaurea cyanus", (.24, .40, .95), (.66, .66, .71), 90),
           ("Leucanthemum vulgare", (.98, .98, .95), (.83, .76, .60), 102), ("Campanula rotundifolia", (.56, .50, .96), (.68, .61, .64), 86), ("Trifolium pratense", (.88, .38, .62), (.55, .41, .35), 78))
SLOTS = (-122, -77, -32, 32, 77, 122)        # where they lie in the book
STANDS = (-128, -83, -29, 24, 76, 131)       # where they grow
FIRST, EACH, FADES = .05, .105, 2.6          # the first is taken at this part of the scene; each takes so long; s until 63 % of the color is gone


def moons(day):
    """Io, Europa, Ganymede, Callisto: how far they are seen to the west of Jupiter, in its radii, and are they behind it (day: after J2000)"""
    s, c = lambda q: math.sin(q * RAD), lambda q: math.cos(q * RAD)
    V = 172.74 + .00111588 * day
    M, N = 357.529 + .9856003 * day, 20.020 + .0830853 * day + .329 * s(V)
    J = 66.115 + .9025179 * day - .329 * s(V)
    A, B = 1.915 * s(M) + .020 * s(2 * M), 5.555 * s(N) + .168 * s(2 * N)
    K = J + A - B
    R, r = 1.00014 - .01671 * c(M) - .00014 * c(2 * M), 5.20872 - .25208 * c(N) - .00611 * c(2 * N)
    far = math.sqrt(r * r + R * R - 2 * r * R * c(K))
    phase = math.degrees(math.asin(R / far * s(K)))
    seen = day - far / 173                                               # the light needs its time
    u = [a + b * seen + phase - B for a, b in ((163.8069, 203.4058646), (358.4140, 101.2916335), (5.7176, 50.2345180), (224.8092, 21.4879800))]
    G, H = 331.18 + 50.310482 * seen, 87.45 + 21.569231 * seen
    u1 = u[0] + .473 * s(2 * (u[0] - u[1])), u[1] + 1.065 * s(2 * (u[1] - u[2])), u[2] + .165 * s(G), u[3] + .843 * s(H)
    away = 5.9057 - .0244 * c(2 * (u[0] - u[1])), 9.3966 - .0882 * c(2 * (u[1] - u[2])), 14.9883 - .0216 * c(G), 26.3627 - .1939 * c(H)
    return [(a * s(q), c(q) < 0) for a, q in zip(away, u1)]


@functools.lru_cache(32)
def jupiter_evening(seed, x, wide=100.0):
    """A night over a town (by its people) with Jupiter 33 to 48 degrees high, seen at x (stereographic, as in nightsky.view) -> the stars, Jupiter's place, the day"""
    import world
    r = Rng(seed)
    towns = world.places()["cities"]
    total = sum(q[3] for q in towns)
    while True:
        at = r.uniform(0, total)
        for _, lon, lat, many in towns:
            at -= many
            if at <= 0:
                break
        day = r.uniform(nightsky.FIRST, nightsky.LAST)
        east, north, up = nightsky.ground(day, lon, lat)
        if float(nightsky.sun(day) @ up) > -.26:
            continue
        it = nightsky.planets(day)["Jupiter"][0]
        high = math.degrees(math.asin(float(it @ up)))
        if not 33 < high < 48:
            continue
        level, side = math.cos(high * RAD), 0.0
        for _ in range(12):                                              # the angle to the side at which it is seen at x (Newton)
            d = 1 + level * math.cos(side)
            side -= (2 * level * math.sin(side) / d - x) * d * d / (2 * level * (math.cos(side) + level))
        look = math.atan2(float(it @ east), float(it @ north)) - side
        some = nightsky.view(day, lon, lat, look)
        place = next(((a, b) for a, b, _, what in some if what == "Jupiter"), None)
        if place:
            return some, place, day


def plant(v, kind, x, y, h, turn=0.0, dry=0.0, sway=0.0, a=1.0):
    """One of FLOWERS, its cut end at (x, y); dry: 0 lives, 1 is an old pressed one; sway: how far the wind bends it"""
    _, fresh, old, _ = FLOWERS[kind]
    z = h / 100
    to = lambda q: put([(p[0] + sway * (p[1] / 100) ** 2, p[1]) for p in q], x, y, turn, z)
    tone = tuple(p + (q - p) * dry for p, q in zip(fresh, old))
    dark, pale = v.pal.mix(tone, (.12, .05, .10), .38), v.pal.mix(tone, (1, 1, 1), .28 * (1 - .6 * dry))
    green = v.pal.mix((.30, .58, .25), (.47, .44, .27), dry)
    deep = v.pal.mix(green, (0, 0, 0), .32)

    def stem(points, width=2.6):
        v.path(to(points), width * z, green, a, cap=True)

    def leaf(ax, ay, w, long, broad):
        some = [(long * f, broad * math.sin(math.pi * f ** .8) * s) for s, fs in ((1, np.linspace(0, 1, 9)), (-1, np.linspace(1, 0, 9))) for f in fs]
        v.path(to(put(some, ax, ay, w)), 0, green, 1, closed=True, fill=green, fill_a=a)
        v.path(to(put([(0, 0), (long * .9, 0)], ax, ay, w)), .8 * z, deep, .7 * a)

    def petal(cx, cy, w, long, broad, color, tip=1.0, q=1.0):
        """tip: 1 round, 2 pointed"""
        some = [(long * f, broad * math.sin(math.pi * min(1, f) ** (1.5 / tip)) ** .7 * s) for s, fs in ((1, np.linspace(0, 1, 9)), (-1, np.linspace(1, 0, 9))) for f in fs]
        some = [(cx + p, cy + r * q) for p, r in put(some, 0, 0, w)]
        v.path(to(some), .6, dark, .55 * a, closed=True, fill=color, fill_a=a * (1 - .12 * dry))
        v.path(to([(cx, cy), (cx + .8 * long * math.cos(w), cy + .8 * long * math.sin(w) * q)]), .5, dark, (.15 + .4 * dry) * a)

    bow = [(5 * math.sin(math.pi * f), -86 * f) for f in np.linspace(0, 1, 9)]
    if kind == 0:                                                        # buttercup: a branched stem, five shining petals
        stem(bow)
        stem([(4.5, -48), (13, -62), (17, -74)], 1.8)
        for s in (-1, 1):
            for w in (.25, .6, .95):
                leaf(3, -26, -math.pi / 2 + s * w * 1.2, 24 - 5 * w, 2.6)
        for cx, cy, r in ((17, -78, 8), (0, -90, 13)):
            for k in range(5):
                petal(cx, cy, TAU * k / 5 - .3, r, .52 * r, tone if k % 2 else pale, q=.86)
            v.dots(to([(cx + .28 * r * math.cos(g), cy + .24 * r * math.sin(g)) for g in np.linspace(0, TAU, 9)]), .8 * z, dark, a)
    elif kind == 1:                                                      # poppy: thin hairy stem, four wide petals, a dark heart
        stem([(p * 1.4, q) for p, q in bow], 2.0)
        for k, s in enumerate((-1, 1, -1, 1)):
            leaf(4, -14 - 9 * k, -math.pi / 2 + s * .85, 21 - 2 * k, 3.6)
        for w, c, q in ((-1.57, dark, .9), (0.0, tone, .8), (3.14, tone, .8), (1.57, pale, .62)):
            some = [(0, 0)] + [((17 + 1.1 * math.sin(7 * g + w)) * math.cos(g), (17 + 1.1 * math.sin(7 * g + w)) * math.sin(g)) for g in np.linspace(-.95, .95, 15)]
            v.path(to([(p, -88 + r * q) for p, r in put(some, 0, 0, w)]), .6, dark, .6 * a, closed=True, fill=c, fill_a=a * (1 - .10 * dry))
        v.dot(*to([(0, -88)])[0], 4.4 * z, (.13, .08, .13), a)
        v.dots(to([(6.6 * math.cos(g), -88 + 5.4 * math.sin(g)) for g in np.linspace(0, TAU, 13)]), .7 * z, (.13, .08, .13), a)
    elif kind == 2:                                                      # cornflower: scaled cup, trumpets around
        stem(bow, 2.2)
        for k, s in enumerate((1, -1, 1)):
            leaf(4, -18 - 17 * k, -math.pi / 2 + s * .42, 28, 1.8)
        for k in range(9):
            w = -math.pi / 2 + (k - 4) * .40
            tip = [(0, 0), (11, -1.5), (17, -5), (15.5, -1.8), (20, 0), (15.5, 1.8), (17, 5), (11, 1.5)]
            v.path(to(put(tip, 0, -84, w)), .5, dark, .6 * a, closed=True, fill=tone if k % 2 else pale, fill_a=a)
        for k in range(7):
            v.path(to([(0, -84), ((k - 3) * 1.8, -95 + .4 * abs(k - 3))]), 1.2 * z, dark, a)
        v.path(to(arc(0, -82, 5, q=1.25)), .6, deep, a, closed=True, fill=green, fill_a=a)
    elif kind == 3:                                                      # ox-eye daisy
        stem(bow)
        for k, s in enumerate((-1, 1, -1)):
            leaf(3, -10 - 16 * k, -math.pi / 2 + s * .6, 19 - 3 * k, 2.8)
        for k in range(17):
            petal(0, -86, TAU * k / 17, 16.5, 2.6, tone, q=.88)
        v.path(to(arc(0, -86, 5.6, q=.88)), .5, (.5, .3, .1), a, closed=True, fill=v.pal.mix((.98, .74, .12), (.55, .38, .20), dry), fill_a=a)
    elif kind == 4:                                                      # harebell: bells that hang
        stem(bow, 1.6)
        for f, s in ((.62, 1), (.80, -1), (1.0, 1)):
            x0, y0 = 5 * math.sin(math.pi * f), -86 * f
            hx, hy = x0 + s * 11, y0 - 3 + 4 * (f == 1)
            stem([(x0, y0), (x0 + s * 6, y0 - 7), (hx, hy)], 1.1)
            bell = [(-2.2, 0), (-5, 3), (-6, 10), (-8.6, 15), (-4.5, 13.6), (0, 17), (4.5, 13.6), (8.6, 15), (6, 10), (5, 3), (2.2, 0)]
            v.path(to([(hx + p, hy + q) for p, q in bell]), .6, dark, .7 * a, closed=True, fill=tone, fill_a=a)
            v.path(to([(hx, hy + 1), (hx, hy + 14)]), .6, dark, .5 * a)
        for k in range(4):
            leaf(4, -10 - 12 * k, -math.pi / 2 + (-1) ** k * .5, 19, 1.0)
    else:                                                                # red clover: leaves of three, a ball of small flowers
        stem(bow)
        for ax, ay, s in ((3, -30, -1), (4.6, -52, 1)):
            stem([(ax, ay), (ax + 9 * s, ay - 10)], 1.4)
            for w in (-1.0, 0, 1.0):
                leaf(ax + 9 * s, ay - 10, -math.pi / 2 + .5 * s + w * 1.25, 14, 4.6)
        for ring, (n, r) in enumerate(((13, 11.5), (10, 8), (6, 4))):
            for k in range(n):
                g = TAU * (k + .5 * ring) / n
                p, q = r * math.cos(g), -86 + .92 * r * math.sin(g)
                v.path(to([(.55 * p, q * .45 - 86 * .55), (p, q - 1.5)]), 3.0 * z, (tone, pale, tone)[ring] if k % 2 else dark if ring == 0 else pale, a, cap=True)


def shades(v, top, low, tone, x0=-184, x1=184, n=24):
    """From top to low, one color goes over into the next; tone(0 .. 1): the color there"""
    (x, y), (x2, y2) = v.p(x0, top), v.p(x1, low)
    g = cairo.LinearGradient(0, y, 0, y2)
    for k in range(n + 1):
        g.add_color_stop_rgba(k / n, *v.pal.color(tone(k / n)), v.a)
    v.c.new_path()
    v.c.rectangle(x, y, x2 - x, y2 - y)
    v.c.set_source(g)
    v.c.fill()


def bee(v, x, y, t, face=1, z=1.0):
    for s in (-1, 1):
        w = -1.1 + .5 * math.sin(47 * t + s)
        v.path(put(arc(5.5, 0, 5.5, q=.42, n=15), x - .5 * face, y - 2.5 * z, w if face > 0 else math.pi - w, z), .5, "text", .5, closed=True, fill=(.90, .95, 1), fill_a=.5)
    v.path(put(arc(0, 0, 6, q=.62), x, y, 0, z), .5, (.2, .12, .05), 1, closed=True, fill=(.93, .66, .16), fill_a=1)
    for q in (-3.2, -.4):
        v.path([(x + face * q * z, y - 3.2 * z), (x + face * q * z, y + 3.2 * z)], 1.7 * z, (.18, .11, .06), 1)
    v.dot(x + 5.6 * face * z, y - .4 * z, 2.5 * z, (.18, .11, .06), 1)


class Naturalist(Gesture):
    """Somebody who loves nature: herbarium (a hand takes the flowers of a meadow one by one and presses them into a book with their names; they lose their colors, and the bee finds an empty meadow), telescope (somebody looks at Jupiter through a telescope and writes down where its moons are, night after night), microscope (somebody at a lake looks into a drop of water, full of small animals; what is seen becomes the pupil of an eye)"""
    about = "sad ownership, collecting, to have and to lose, love that takes, beauty that was kept and died, memory, naming (herbarium); curiosity, patience, wonder, discovery, longing for what is far, looking without taking (telescope); curiosity for the small, hidden life, a world in a drop, attention, science (microscope)"
    options = dict(what="herbarium")
    WHATS = ["herbarium", "telescope", "microscope"]

    def draw(self, v, t, u):
        with view(v):
            super().draw(v, t, u)

    # ---- the collector
    def taken(self, k):
        """The part of the scene at which flower k is cut, and at which it lies in the book"""
        return FIRST + EACH * (k + .36), FIRST + EACH * (k + .80)

    def alive(self, k, t):
        """Where its cut end is while it grows, and how the wind bends it"""
        return STANDS[k], -9 + 5 * math.sin(2.1 * k), 9 * pink(.45 * t + .013 * STANDS[k], 2)

    def flying(self, k, t):
        """-> x, y, height, turn, sway of flower k between the meadow and the book"""
        cut, laid = self.taken(k)
        f = step(self.p, cut, laid)
        x, y, sway = self.alive(k, min(t, cut * self.seconds))
        hx, hy = SLOTS[k], 117.0
        g = f * math.pi
        return x + (hx - x) * f, y + (hy - y) * f - 16 * math.sin(g), FLOWERS[k][3] * (1 - f) + 82 * f, .30 * math.sin(g) * (1 if hx > x else -1), sway * (1 - f)

    def draw_herbarium(self, v, t):
        p, T = self.p, self.seconds
        left = sum(p < self.taken(k)[0] for k in range(6)) / 6
        dusk = 1 - left                                                  # with each flower some light goes
        sky = v.pal.mix(v.pal.mix((.50, .68, .80), "main", .25), (.17, .18, .24), .30 + .62 * step(dusk, 0, 1))
        shades(v, -144, 0, lambda f: v.pal.mix(sky, (1.0, .86, .62), .50 * f * (1 - .7 * dusk)))
        v.glow(120, -96, 110, .5 * (1 - .8 * dusk))
        far = v.pal.mix((.33, .47, .30), sky, .45)
        v.path([(-184, 20)] + [(x, -34 + 8 * math.sin(.021 * x + 1) + 4 * math.sin(.05 * x)) for x in np.linspace(-184, 184, 50)] + [(184, 20)], 0, far, 1, closed=True, fill=far)
        green = v.pal.mix((.34, .52, .24), (.17, .20, .17), .75 * dusk)
        v.path([(-184, 30)] + [(x, -14 + 3 * math.sin(.04 * x + 2)) for x in np.linspace(-184, 184, 50)] + [(184, 30)], 0, green, 1, closed=True, fill=green)
        v.rects([(-184, 28, 368, 118)], v.pal.mix(green, (0, 0, 0), .12))
        for k in range(60):                                              # the grass beside the book
            q = self.chance[600 + 3 * k:][:3]
            x, y = (-1) ** k * (164 + 20 * q[0]), 32 + 116 * k / 60
            v.path([(x, y), (x + 5 * (q[2] - .5) + 2 * pink(.45 * t + .013 * x, 2), y - 12 - 8 * q[1])], 1.2, v.pal.mix(green, (.62, .74, .34) if k % 3 else (.10, .16, .10), .3), .9)
        for k in range(190):                                             # grass
            q = self.chance[3 * k:][:3]
            x, y = -184 + 368 * q[0], -12 + 26 * (k / 190)
            bend = 4 * pink(.45 * t + .013 * x, 2) + 4 * (q[2] - .5)
            v.path([(x, y), (x + .4 * bend, y - 9 - 5 * q[1]), (x + bend, y - 17 - 9 * q[1])], 1.2, v.pal.mix(green, (.62, .74, .34) if k % 3 else (.10, .16, .10), .28 + .2 * q[2]), .9)
        for k in range(6):
            x, y, sway = self.alive(k, t)
            if p < self.taken(k)[0]:
                plant(v, k, x, y, FLOWERS[k][3], sway=sway)
            else:                                                        # what is left
                v.path([(x, y + 3), (x + .3, y - 9)], 2.6, v.pal.mix((.42, .62, .30), green, .2), 1, cap=True)
                v.dot(x + .3, y - 9.6, 1.5, (.80, .86, .62), 1)
        self.book(v, t)
        hand, away = None, 0.0                                           # away: the arm has left, 0 .. 1
        for k in range(6):
            cut, laid = self.taken(k)
            if p < cut:
                continue
            x, y, h, turn, sway = self.flying(k, t)
            since = (p - laid) * T
            dry = 1 - math.exp(-max(0.0, since) / FADES)
            if since > 0:
                v.c.save()                                               # its shadow on the page
                plant(v, k, x, y, h, dry=dry)
                v.c.restore()
                for q in (-26, -52):                                     # strips of paper hold it
                    f = step(since, .15 - q * .004, .5 - q * .004)
                    v.path(put([(-8 * f, 0), (8 * f, 0)], x + 4, y + q * .82, -.22), 3.6, (.97, .94, .84), .92 * (f > 0))
                f = step(since, .5, 1.3)
                name = FLOWERS[k][0]
                some = name[:max(1, round(len(name) * f))] if f > 0 else ""
                for n, part in enumerate(some.split(" ")):                # the genus, and below it the species
                    v.words(x, 125.2 + 7.2 * n, part, 6.9, (.30, .22, .16), step(f, 0, .1), align=.5, most=50)
            else:
                plant(v, k, x, y, h, turn, sway=sway)
        for k in range(6):                                               # the hand: comes, cuts, lays down, goes
            cut, laid = self.taken(k)
            come, gone = cut - .36 * EACH, laid + .20 * EACH
            if come <= p < gone or (k == 5 and p >= gone and p < gone + .05):
                if p < cut:
                    x, y, _ = self.alive(k, t)
                    before = (30.0, 80.0) if k == 0 else (SLOTS[k - 1] + 14, 126.0)
                    away = 1 - step(p, come, cut - .12 * EACH) if k == 0 else 0
                    hand = mid(before, (x + 2, y - 10), step(p, come, cut - .05 * EACH))
                elif p < laid:
                    x, y, h, turn, _ = self.flying(k, t)
                    hand = x + 2, y - 10 * (1 - step(p, cut, laid)) - 8
                else:
                    hand = mid((SLOTS[k] + 2, 109.0), (SLOTS[k] + 14, 126.0), step(p, laid, gone))
                    away = step(p, laid + .01, gone + .05) if k == 5 else 0
                if abs(p - cut) * T < .25:
                    v.spark(x + 1, y - 9, 1 - abs(p - cut) * T / .25, .8)
        if hand:
            self.arm(v, hand, 190 * away)
        self.visit(v, t)

    def book(self, v, t):
        cover, page = v.pal.mix((.34, .17, .12), "accent", .12), (.93, .89, .78)
        v.path(box(0, 77, 324, 134, 5), 0, cover, 1, closed=True, fill=cover)
        for s in (-1, 1):
            for k in (3, 2, 1, 0):                                       # sheets under sheets
                edge = [(s * x, 13 + 3.2 * math.cos(math.pi * min(1, x / 60)) - 1.2 + 1.3 * k * 0) for x in np.linspace(0, 154 + 1.4 * k, 16)]
                low = [(x, y + 126 + 1.1 * k) for x, y in edge[::-1]]
                v.path(edge + low, .6, v.pal.mix(page, (.4, .3, .2), .45), 1, closed=True, fill=v.pal.mix(page, (.5, .4, .3), .10 * k))
            for k in range(9):                                           # the shadow in the fold
                v.path([(s * (1 + 2.2 * k), 16), (s * (1 + 2.2 * k), 140)], 2.4, (.35, .25, .15), .20 * (1 - k / 9) ** 2)
        for x in SLOTS:
            v.path([(x - 20, 134.8), (x + 20, 134.8)], .5, (.45, .35, .28), .5)

    def arm(self, v, hand, down):
        skin, _, _ = self.who(3)
        shoulder, hand = (158.0, 196.0 + down), (hand[0], hand[1] + down)
        e, end = joint(shoulder, hand, 172, 1)
        coat = v.pal.mix(v.pal.mix("main", (.45, .42, .36), .45), (0, 0, 0), .25)
        wrist = mid(end, e, .14)
        dark = v.pal.mix(skin, (0, 0, 0), .28)
        ux, uy = (end[0] - e[0]) / math.dist(end, e), (end[1] - e[1]) / math.dist(end, e)
        at = lambda a, b: (wrist[0] + a * ux - b * uy, wrist[1] + a * uy + b * ux)
        v.path([mid(end, e, .30), wrist], 11, skin, 1, cap=True)
        v.path([at(0, 0), at(9, 0)], 15, skin, 1, cap=True)
        for b, long in ((-6, 21), (-2, 24), (2, 23), (6, 19)):
            tip = at(long, b * .35 - 1.5)
            v.path([at(9, b), at(16, b * 1.15), tip], 5.4, dark, 1, cap=True)
            v.path([at(9, b), at(16, b * 1.15), tip], 4.5, skin, 1, cap=True)
        v.path([at(3, 7), at(13, 10), at(21, 2.5)], 6.2, dark, 1, cap=True)
        v.path([at(3, 7), at(13, 10), at(21, 2.5)], 5.2, skin, 1, cap=True)
        v.path([shoulder, e, mid(end, e, .26)], 25, v.pal.mix(coat, (0, 0, 0), .35), 1, cap=True)
        v.path([shoulder, e, mid(end, e, .26)], 23, coat, 1, cap=True)

    def goal(self, n):
        """The n-th place where the bee goes"""
        if n < 0:
            return -210.0, -90.0
        p = (n + 1) * 1.7 / self.seconds
        left = [k for k in range(6) if p < self.taken(k)[0] - .02]
        if left:
            k = left[(3 * n) % len(left)]
            return STANDS[k] + 5, -9 - .86 * FLOWERS[k][3] - 9
        k = sum((m + 1) * 1.7 / self.seconds >= self.taken(5)[0] - .02 for m in range(n))
        return ((STANDS[1], -26), (STANDS[3], -28), (SLOTS[1], 37), (SLOTS[2] + 6, 40), (60, -80), (215, -150))[min(5, k)]

    def bee_at(self, t):
        n, f = int(t // 1.7), t % 1.7 / 1.7
        a, b, g = self.goal(n - 1), self.goal(n), step(f, 0, .62)
        x, y = mid(a, b, g)
        return x + 5 * math.sin(3.1 * t), y - 22 * math.sin(math.pi * g) + 2.5 * math.sin(5.3 * t)

    def visit(self, v, t):
        x, y = self.bee_at(t)
        x0, _ = self.bee_at(max(0.0, t - .08))
        v.glow(x, y, 15, .35)
        bee(v, x, y, t, 1 if x >= x0 else -1, 1.15)

    # ---- the observers
    @contextlib.contextmanager
    def glass(self, v, who):
        """The round field, and at the end the eye around it; what is drawn inside has its middle at (0, 0) and a radius of 92"""
        p = self.p
        opens, eye = step(p, .10, .20), step(p, .80, .92)
        x, y, r = 74.0, -30.0, 92 * opens * (1 - .56 * eye) * (1 + .03 * eye * math.sin(1.7 * self.now))
        if r < .5:
            yield None
            return
        c = v.c
        white, iris = 100.0, 68.0
        lids = lambda s, grow=0.0: [(x + (white + .5 * grow) * math.cos(g), y + s * (62 * math.sin(g) ** 1.25 + grow * max(0, math.sin(g)) ** .5)) for g in np.linspace(math.pi, 0, 61)]
        skin, hair, _ = who
        if eye > 0:                                                      # the color of the eye goes with that of the hair
            brown = (.40, .23, .11) if sum(hair) < 1.0 else (.36, .50, .56)
            v.path(lids(-1, 13) + lids(1, 13)[::-1], 0, skin, 1, closed=True, fill=v.pal.mix(skin, (0, 0, 0), .12), fill_a=eye)
            c.save()
            for k, q in enumerate(lids(-1) + lids(1)[::-1]):
                (c.move_to if k == 0 else c.line_to)(*v.p(*q))
            c.close_path()
            c.clip()
            v.rects([(x - white, y - 64, 2 * white, 128)], (.90, .89, .86), eye)
            v.dot(x, y, iris, v.pal.mix(brown, (0, 0, 0), .55), eye)
            for k in range(150):
                g, q = TAU * k / 150, self.chance[300 + k]
                v.path([(x + r * math.cos(g), y + r * math.sin(g)), (x + (iris - 3 - 9 * q) * math.cos(g + .03 * (q - .5)), y + (iris - 3 - 9 * q) * math.sin(g + .03 * (q - .5)))], 1.4, v.pal.mix(brown, (.95, .72, .40), .5 * q), .75 * eye)
        c.save()
        c.new_path()
        c.arc(*v.p(x, y), r * v.z, 0, TAU)
        c.clip()
        ox, oy, z = *v.p(x, y), v.z
        old = v.ox, v.oy, v.cx, v.cy, v.z, v.thick
        v.ox, v.oy, v.cx, v.cy, v.z, v.thick = ox, oy, 0, 0, z * r / 92, old[5] * max(.4, r / 92)
        try:
            yield eye
        finally:
            v.ox, v.oy, v.cx, v.cy, v.z, v.thick = old
            c.restore()
            if eye > 0:
                v.dot(x + 23, y - 24, 4.6, (1, 1, 1), .85 * eye)
                shade = lids(-1)
                for k in range(5):
                    v.path([(a, b + 2 * k) for a, b in shade], 3, (0, 0, 0), .13 * eye)
                c.restore()
                v.path(lids(-1), 3.2, v.pal.mix(hair, (0, 0, 0), .5), eye, cap=True)
                v.path(lids(1), 1.2, v.pal.mix(skin, (0, 0, 0), .45), eye, cap=True)
                for k, (a, b) in enumerate(lids(-1)[5:-5:3]):
                    w = (a - x) / white
                    v.path([(a, b), (a + 7 * w, b - 6), (a + 15 * w, b - 13 + 5 * abs(w))], 1.5, v.pal.mix(hair, (0, 0, 0), .5), eye, cap=True)
            brass = 1 - eye
            v.path(arc(x, y, r + 3, n=73), 6, v.pal.mix((.30, .22, .12), "steel", .2), brass, closed=True)
            v.path(arc(x, y, r + 4, n=73), 1.6, v.pal.mix((.86, .66, .32), "text", .15), brass, closed=True)

    def night(self, t):
        """-> day after the first (moves on in steps, and stays between them), how many are written down"""
        f = (self.p - .20) / .60 * 6
        k = min(5, max(0, int(f)))
        return k + (step(f - k, .68, 1.0) if 0 <= f < 5 else 0), max(0.0, f)

    def draw_telescope(self, v, t):
        self.now, ground, p = t, 92.0, self.p
        scale = 185 / (2 * math.tan(25 * RAD))
        some, (jx, jy), day = jupiter_evening(self.seed, -46 / scale)
        jx, jy = jx * scale, ground - 6 - jy * scale
        shades(v, -144, 100, lambda f: v.pal.mix((.025, .035, .085), (.12, .17, .30), f * f))
        for k, (x, y, mag, what) in enumerate(some):
            x, y = x * scale, ground - 6 - y * scale
            if abs(x) < 184 and y > -144:
                calm = .05 if isinstance(what, str) else .16
                nightsky.star(v, x, y, mag, what, 1 - calm + calm * math.sin((1.3 + .37 * (k % 5)) * t + 2.4 * k), 5.2, 1.0)
        v.path([(-184, 146)] + [(x, ground - 5 - 9 * math.exp(-((x + 110) / 70) ** 2) + 2 * math.sin(.05 * x)) for x in np.linspace(-184, 184, 60)] + [(184, 146)], 0, "main", 1, closed=True, fill=(.035, .05, .06))
        who = self.who(5)
        pivot = (-104.0, -12.0)
        w = math.atan2(jy - pivot[1], jx - pivot[0])
        at = lambda a, b=0.0: put([(a, b)], *pivot, w)[0]
        eye = at(-32)
        for x in (-19, 1, 19):                                           # tripod
            v.path([pivot, (pivot[0] + x, 86 + (3 if x == 1 else 0))], 2.4, v.pal.mix((.40, .27, .16), "steel", .2), 1, cap=True)
        head = (eye[0] - 5, eye[1] + 1)
        h = 103.0
        lean = .16
        hip = (head[0] - .42 * h * math.sin(lean) - 1, head[1] + .42 * h * math.cos(lean) + 2)
        writes = math.sin(9 * t) if .55 < self.night(t)[1] % 1 < .9 and .2 < p < .8 else 0
        body(v, hip, h, v.pal.mix("accent", (.15, .13, .16), .45), who, [at(-20, 3), (hip[0] + 17 + 1.5 * writes, hip[1] - 12)], [(hip[0] - 7, 85), (hip[0] + 8, 87)], lean=lean, face=1.0, turn=.4, elbows=(1, 1), knees=(-1, -1), nod=-.10)
        nx, ny = hip[0] + 21, hip[1] - 11
        v.path(put(box(0, 0, 17, 11, 1), nx, ny, -.30), .6, (.4, .3, .2), 1, closed=True, fill=(.88, .84, .72))
        brass = v.pal.mix((.72, .53, .25), "text", .10)
        v.path([at(-30), at(-14)], 3.6, brass, 1)
        v.path([at(-14), at(34)], 8, v.pal.mix((.24, .27, .36), "main", .3), 1)
        v.path([at(-14, -3), at(34, -3)], 1.0, "text", .35)
        v.path([at(34), at(42)], 10.5, brass, 1)
        v.path([at(-15), at(-12)], 9, brass, 1)
        v.dot(*pivot, 3, brass, 1)
        seen = step(p, .06, .13)
        v.path([at(44), (jx, jy)], .8, nightsky.TONES["Jupiter"], .30 * seen * (1 - step(p, .3, .5)), dash=(2, 4))
        v.glow(jx, jy, 13 + 2 * math.sin(2 * t), .5 * seen)
        late, k = self.night(t)
        with self.glass(v, who) as on:
            if on is not None:
                v.rects([(-93, -93, 186, 186)], (.012, .016, .04), 1)
                unit = 3.15                                              # of the field, for a radius of Jupiter
                straw = nightsky.TONES["Jupiter"]
                nightsky.halo(v, 0, 0, 26, straw, .5)
                some = moons(day + late)
                tones = ((1, .90, .62), (.95, .95, 1), (.90, .86, .80), (.74, .72, .74))
                disc = lambda: self.jupiter(v, unit * 2.1, t)            # (drawn wider than it is, as its glare is)
                for behind in (True, False):
                    for (x, back), tone, r in zip(some, tones, (1.7, 1.55, 2.1, 1.9)):
                        if back == behind:
                            nightsky.halo(v, unit * x, .035 * unit * x * (1 if back else -1), 4 * r, tone, .55)
                            v.dot(unit * x, .035 * unit * x * (1 if back else -1), r, tone, 1)
                    if behind:
                        disc()
                x = unit * some[1][0]
                v.glow(x, 0, 11, .25)
        self.notes(v, t, day, k)

    def jupiter(self, v, r, t):
        c = v.c
        c.save()
        c.new_path()
        c.arc(*v.p(0, 0), r * v.z, 0, TAU)
        c.clip()
        v.rects([(-r, -r, 2 * r, 2 * r)], (.95, .88, .75))
        for y, h, tone in ((-.95, .30, (.70, .62, .55)), (-.42, .24, (.72, .50, .36)), (.16, .26, (.76, .55, .40)), (.62, .5, (.74, .66, .58))):
            v.rects([(-r, r * y, 2 * r, r * h)], tone, .85)
        c.restore()

    def notes(self, v, t, day, k):
        """What the observer keeps: one row for each night"""
        a = step(self.p, .20, .25)
        x0, y0 = 74.0, 78.0
        v.path(put(box(0, 0, 196, 58, 2), x0, y0 + 32, 0), .8, (.45, .36, .24), a, closed=True, fill=(.90, .86, .74), fill_a=a)
        for n in range(6):
            done = step(k - n, .30, .62)
            y = y0 + 9.5 + 9.1 * n
            if done <= 0:
                continue
            v.words(x0 - 92, y + 2.5, str(n + 1), 7.0, (.42, .32, .24), done * a)
            v.path(arc(x0, y, 2.6, 0, TAU * done), .9, (.22, .16, .12), a)
            for m, (x, _) in enumerate(sorted(moons(day + n), key=lambda q: q[0])):
                f = step(done, .2 + .2 * m, .4 + .2 * m)
                if abs(x) > 1.3:
                    v.dot(x0 + 3.05 * x, y, 1.25 * f, (.22, .16, .12), a * (f > 0))

    def draw_microscope(self, v, t):
        self.now, p = t, self.p
        shore = 40.0
        shades(v, -144, 42, lambda f: v.pal.mix((.15, .24, .36), (.90, .62, .42), f ** 1.7 * .72))
        hill = (.13, .20, .24)
        v.path([(-184, shore)] + [(x, 26 - 16 * math.exp(-((x + 40) / 60) ** 2) - 24 * math.exp(-((x - 130) / 70) ** 2) + 2 * math.sin(.09 * x)) for x in np.linspace(-184, 184, 70)] + [(184, shore)], 0, hill, 1, closed=True, fill=hill)
        shades(v, shore, 147, lambda f: v.pal.mix((.72, .54, .43), (.07, .16, .22), min(1, .22 + 1.3 * f)))
        for k in range(26):
            q = self.chance[4 * k:][:4]
            x, y = -184 + 368 * q[0], shore + 4 + 90 * q[1] ** 1.3
            w = 9 + 22 * q[1]
            v.path([(x - w + 5 * math.sin(.8 * t + k), y), (x + w + 5 * math.sin(.8 * t + k), y)], .9, (.94, .80, .64), .10 + .22 * (.5 + .5 * math.sin(1.4 * t + 2 * k)))
        bank = (.10, .13, .10)
        v.path([(-184, 146), (-184, 88), (-120, 92), (-50, 104), (10, 126), (60, 146)], 0, bank, 1, closed=True, fill=bank)
        for k in range(16):                                              # reeds
            x = -182 + 1.9 * k + (300 if k % 4 == 0 else 0) * 0
            top = 30 - 44 * self.chance[200 + k]
            bend = 5 * pink(.4 * t, .2 * k)
            v.path([(x, 100), (x + .3 * bend, (100 + top) / 2), (x + bend, top)], 1.4, (.20, .28, .16), 1)
            if k % 4 == 1:
                v.path([(x + bend, top - 2), (x + .85 * bend, top + 12)], 4, (.33, .20, .12), 1, cap=True)
        who = self.who(7)
        table = 74.0
        h = 112.0
        hip = (-138.0, 83.0)
        eye = (-101.0, 38.0)
        lean = .52
        turned = .3 * math.sin(1.1 * t) * (1 - step(p, .3, .4))
        v.path(box(-139, 91, 30, 8, 2), 0, "main", 1, closed=True, fill=v.pal.mix((.36, .24, .15), "steel", .1))
        v.path([(-148, 94), (-151, 112)], 3, (.28, .18, .11), 1)
        v.path([(-128, 94), (-125, 113)], 3, (.28, .18, .11), 1)
        body(v, hip, h, v.pal.mix("accent", (.20, .18, .16), .35), who, [(-88, 58), (-84, 60 + turned)], [(-104, 110), (-98, 112)], lean=lean, face=1.0, turn=.4, elbows=(1, 1), knees=(-1, -1), nod=.10)
        wood = v.pal.mix((.44, .29, .17), "steel", .1)
        v.path(box(-76, table + 2, 72, 5, 1), 0, wood, 1, closed=True, fill=wood)
        for x in (-106, -46):
            v.path([(x, table + 4), (x - 2 + (x > -80) * 4, 118)], 3.4, v.pal.mix(wood, (0, 0, 0), .25), 1, cap=True)
        brass, black = v.pal.mix((.78, .58, .28), "text", .1), (.11, .12, .15)
        v.path(box(-80, table - 2, 26, 5, 2), 0, black, 1, closed=True, fill=black)
        v.path([(-70, table - 3), (-66, 58), (-70, 46), (-80, 42)], 4.2, black, 1, cap=True)
        v.path(box(-82, 64, 22, 2.6), 0, black, 1, closed=True, fill=black)
        v.path([(-98, 36), (-82, 60)], 6, brass, 1)
        v.path([(-101, 32), (-96, 39.5)], 7.6, black, 1)
        v.path([(-83, 58), (-81, 62)], 3.6, black, 1)
        v.dot(-68, 56, 3.2, brass, 1)
        v.path(box(-55, 66, 10, 15, 2), .7, (.8, .9, .95), .8, closed=True, fill=(.45, .62, .58), fill_a=.65)                      # the glass with water of the lake
        v.glow(-81, 65, 11, .5 + .2 * math.sin(2 * t))
        opens = step(p, .10, .20)
        v.path([(-81, 64), (74 - 60 * opens, -30 + 70 * opens), (74 + 0 * opens, -30 + 92 * opens)], 0, "text", 1, closed=True, fill=(.85, .95, .85), fill_a=.13 * opens * (1 - step(p, .78, .86)))
        with self.glass(v, who) as on:
            if on is not None:
                self.drop(v, t)

    # ---- what lives in the drop
    def drop(self, v, t):
        c = v.c
        x, y = v.p(0, 0)
        g = cairo.RadialGradient(x, y, 0, x, y, 94 * v.z)
        g.add_color_stop_rgba(0, .86, .94, .84, v.a)
        g.add_color_stop_rgba(.7, .72, .86, .78, v.a)
        g.add_color_stop_rgba(1, .42, .60, .56, v.a)
        c.set_source(g)
        c.rectangle(x - 95 * v.z, y - 95 * v.z, 190 * v.z, 190 * v.z)
        c.fill()
        line = (.13, .26, .20)
        for k in range(40):                                              # what drifts
            q = self.chance[500 + 4 * k:][:4]
            v.dot(-95 + (190 * q[0] + 2.2 * t) % 190, -92 + 184 * q[1] + 3 * pink(.7 * t, k), .5 + .7 * q[2], line, .30)
        # threads of green algae, cell after cell
        for s, y0 in ((1, 66), (-1, -74)):
            row = [(q, y0 + 9 * math.sin(.035 * q + s) + 1.5 * math.sin(.5 * t + .05 * q)) for q in np.linspace(-95, 95, 20)]
            v.path(row, 6.4, (.36, .56, .30), .8, cap=True)
            v.path(row, 4.8, (.66, .84, .50), 1, cap=True)
            for a, b in row:
                v.path([(a, b - 3), (a, b + 3)], .8, (.30, .48, .26), 1)
            v.dots([mid(a, b, .5) for a, b in zip(row, row[1:])], 1.4, (.24, .52, .22), .9)
        for k in range(4):                                               # diatoms: boats of glass, that glide along themselves
            q = self.chance[700 + 4 * k:][:4]
            w = TAU * q[0]
            s = 14 * math.sin(.5 * t + 6 * q[1])
            x, y = 62 * math.cos(1.57 * k + .5) + s * math.cos(w), 54 * math.sin(1.57 * k + .5) + s * math.sin(w)
            hull = [(13 * f, 3.3 * (1 - f * f) * z) for z, fs in ((1, np.linspace(-1, 1, 13)), (-1, np.linspace(1, -1, 13))) for f in fs]
            v.path(put(hull, x, y, w), .8, (.42, .32, .10), 1, closed=True, fill=(.86, .74, .36), fill_a=.75)
            for f in np.linspace(-.8, .8, 11):
                v.path(put([(13 * f, -3 * (1 - f * f)), (13 * f, 3 * (1 - f * f))], x, y, w), .5, (.42, .32, .10), .7)
        self.volvox(v, t, -40 + 10 * math.sin(.21 * t), -30 + 8 * math.cos(.26 * t), 21)
        self.volvox(v, 1.2 * t + 5, 66 + 5 * math.sin(.3 * t), 22 + 6 * math.cos(.2 * t), 10)
        for k, (x, y) in enumerate(((-52, 62), (-38, 64), (-25, 66))):
            self.vorticella(v, t + 1.3 * k, x, y, -1.45 + .25 * k, 34 - 5 * k)
        self.daphnia(v, t)
        for k in range(3):
            self.paramecium(v, t, k)
        self.euglena(v, t)

    def volvox(self, v, t, x, y, r):
        """Cells on a ball that rolls, and daughters inside"""
        v.dot(x, y, r, (.70, .88, .60), .55)
        n = 130
        i = np.arange(n) + .5
        z, g = 1 - 2 * i / n, i * TAU * .618034
        p = np.stack([np.sqrt(1 - z * z) * np.cos(g + .5 * t), z, np.sqrt(1 - z * z) * np.sin(g + .5 * t)], 1)
        for front in (False, True):
            on = p[:, 2] > 0 if front else p[:, 2] <= 0
            v.dots([(x + r * a, y + r * b) for a, b, _ in p[on]], .042 * r, (.12, .42, .15), .9 if front else .3)
            if not front:
                for k in range(4):
                    a, b = .5 * t + TAU * k / 4, .32 * (-1) ** k
                    v.dot(x + .50 * r * math.cos(a), y + b * r, .23 * r, (.22, .56, .20), .55 + .25 * math.sin(a))
        v.path(arc(x, y, r), .9, (.25, .48, .28), .8, closed=True)

    def vorticella(self, v, t, x, y, w, long):
        """A bell on a stalk, which is a spring: it snaps together and slowly stretches again"""
        f = t % 5.2
        short = min(step(f, 0, .10), math.exp(-max(0.0, f - .35) / .8))
        reach = long * (1 - .72 * short)
        side = lambda q: (1.2 + 4.2 * short) * math.sin(TAU * 4.5 * q)
        stalk = put([(reach * q, side(q)) for q in np.linspace(0, 1, 46)], x, y, w)
        v.path(stalk, 1.4, (.22, .36, .30), .9, cap=True)
        top = stalk[-1]
        open_ = 1 - .5 * short
        bell = [(0, 0), (3, 4), (9, 6 * open_), (13, 5.5 * open_), (15, 8.4 * open_), (16.5, 8 * open_)]
        v.path(put(bell + [(a, -b) for a, b in bell[::-1]], *top, w), .9, (.22, .36, .30), 1, closed=True, fill=(.80, .88, .74), fill_a=.85)
        v.dot(*put([(7, 1)], *top, w)[0], 2, (.46, .60, .36), .9)
        for k in range(9):
            b = (-1 + k / 4) * 8 * open_
            v.path(put([(16.5, b), (20.5, b + 2.2 * math.sin(11 * t - 1.1 * k))], *top, w), .7, (.22, .36, .30), .8 * (1 - short))

    def daphnia(self, v, t):
        """The water flea: each beat of its arms lifts it, then it sinks; the heart beats about 4 times a second"""
        f = t % 1.25 / 1.25
        hop = 1 - (1 - min(1, f / .25)) ** 2 if f < .25 else 1 - (f - .25) / .75
        x, y, z = 26 + 5 * math.sin(.4 * t), -28 - 9 * hop, 1.0
        w = -.10 + .10 * hop
        to = lambda q: put(q, x, y, w, z)
        shell = [(0, -25), (8, -22), (13, -10), (16, 5), (12, 18), (4, 27), (1, 40), (-1, 28), (-10, 20), (-14, 6), (-11, -7), (-9, -14), (-12, -18), (-6, -24)]
        some, n = [], len(shell)
        for k in range(n):                                               # round it off (Catmull and Rom)
            a, b, c, d = (np.array(shell[(k + j) % n], float) for j in (-1, 0, 1, 2))
            some += [tuple(.5 * (2 * b + (c - a) * q + (2 * a - 5 * b + 4 * c - d) * q * q + (3 * b - a - 3 * c + d) * q ** 3)) for q in (0, .25, .5, .75)]
        ink = (.36, .26, .16)
        beat = math.sin(math.pi * min(1, f / .25)) if f < .25 else 0
        for s, a0 in ((1, -.95), (-1, -.55)):                            # the arms
            a = a0 + 1.35 * beat
            root = (-5, -13)
            e = (root[0] - 17 * math.cos(a), root[1] + 17 * math.sin(a))
            v.path(to([root, e]), 2.4, ink, .9, cap=True)
            for d in (-.45, -.1, .25):
                v.path(to([e, (e[0] - 14 * math.cos(a + d), e[1] + 14 * math.sin(a + d))]), .9, ink, .85)
        v.path(to(some), 1.1, ink, .95, closed=True, fill=(.93, .82, .62), fill_a=.72)
        v.path(to([(-5, -15), (0, -8), (5, 4), (3, 16), (-4, 21)]), 4, (.42, .56, .20), .85, cap=True)                             # what it has eaten
        for k in range(5):
            q = .7 * math.sin(13 * t - .9 * k)
            v.path(to([(-1 + k * .5, -2 + 4 * k), (-10 + q, 1 + 4 * k + q)]), .9, ink, .6)
        for a, b in ((9, 8), (10, 13), (6, 14), (7, 19)):                # its eggs
            v.dot(*to([(a, b)])[0], 2.6, (.60, .66, .40), .95)
        v.dot(*to([(9, -7)])[0], 2.5 + .7 * math.sin(TAU * 4 * t), (.86, .34, .26), .9)
        v.dot(*to([(-6 + .4 * math.sin(7 * t), -19)])[0], 3.0, (.08, .06, .08), 1)
        v.dot(*to([(-7, -20)])[0], .8, (1, 1, 1), .9)

    def paramecium(self, v, t, k):
        """The slipper: turns around its long axis as it swims, and rows with a wave of hairs"""
        a, b, w0 = ((58, 42, .33), (40, 60, -.27), (66, 26, .22))[k]
        where = lambda s: (a * math.sin(w0 * s + 2.1 * k), 8 + b * math.sin(1.31 * w0 * s + k) + 3 * math.sin(2.6 * s))
        (x, y), (x2, y2) = where(t), where(t + .08)
        w = math.atan2(y2 - y, x2 - x)
        roll = 2.6 * t + k
        z = (1.0, .8, .9)[k]
        edge = []
        for g in np.linspace(0, TAU, 41):
            q = math.cos(g)
            edge.append((17 * q, 5.6 * math.sin(g) * (1 - .22 * q) + 1.6 * math.sin(roll) * math.sin(2.4 * q)))
        ink = (.20, .34, .36)
        hairs = [(p, (p[0] * 1.02 + 2.6 * math.cos(g) - 1.3 * math.sin(9 * t - 1.5 * i), p[1] * 1.04 + 3.0 * math.sin(g))) for i, (p, g) in enumerate(zip(edge, np.linspace(0, TAU, 41)))]
        for p, q in hairs:
            v.path(put([p, q], x, y, w, z), .6, ink, .6)
        v.path(put(edge, x, y, w, z), 1.0, ink, 1, closed=True, fill=(.76, .88, .86), fill_a=.88)
        v.path(put([(9, 2 * math.sin(roll)), (3, 3 * math.sin(roll + .6)), (-2, 1.2)], x, y, w, z), 1.4, ink, .45, cap=True)
        v.path(put(arc(-1, 0, 4.2, q=.7), x, y, w, z), 0, ink, 1, closed=True, fill=(.44, .58, .62), fill_a=.8)
        for s, late in ((-10, 0), (10, .5)):                             # they fill slowly and empty at once
            f = (t / 3.4 + late + .3 * k) % 1
            v.path(put(arc(s, .5, 2.7 * f ** .6 + .1), x, y, w, z), .6, ink, .6, closed=True, fill=(.96, 1, .98), fill_a=.95)
        v.dots(put([(5, -2), (-6, 2), (4, 2.4), (-13, 0)], x, y, w, z), 1.2 * z, (.50, .60, .28), .8)

    def euglena(self, v, t):
        x, y = -8 + 34 * math.sin(.41 * t + 2), 40 + 9 * math.sin(.63 * t)
        w = math.pi * (math.cos(.41 * t + 2) < 0) + .3 * math.sin(.9 * t)
        some = [(12 * f, 3.2 * (1 - abs(f) ** 2.2) * s * (1 + .2 * math.sin(3 * f + 2 * t))) for s, fs in ((1, np.linspace(-1, 1, 13)), (-1, np.linspace(1, -1, 13))) for f in fs]
        v.path(put([(12 + 1.2 * q, 2.4 * math.sin(.8 * q - 12 * t) * q / 10) for q in range(11)], x, y, w), .7, (.16, .36, .20), .9)
        v.path(put(some, x, y, w), .9, (.14, .38, .16), 1, closed=True, fill=(.42, .70, .28), fill_a=.95)
        v.dot(*put([(8.5, -.8)], x, y, w)[0], 1.2, (.88, .20, .12), 1)


def test():
    # Galileo Galilei, Sidereus Nuncius (Padua, evenings of January 1610): how many moons he drew to the east and to the west
    day = nightsky.day_of(1610, 1, 7 + 17 / 24)
    x = [q for q, _ in moons(day)]
    assert sum(q < -1 for q in x) >= 2 and sum(q > 1 for q in x) >= 1, x                      # 7 January: two in the east (Io and Europa so near to each other that he saw one star), one in the west
    x = [q for q, _ in moons(day + 1)]
    assert sum(q > 1 for q in x) >= 3, x                                                      # 8 January: three, all in the west
    for period, k in ((1.7691, 0), (3.5512, 1), (7.1546, 2), (16.689, 3)):                    # they come back after their periods
        assert max(abs(moons(d)[k][0] - moons(d + period)[k][0]) for d in np.arange(9000, 9100, 3.3)) < 1.3
    some, (x, y), day = jupiter_evening(7, -.31)
    assert abs(x + .31) < 1e-6 and .5 < y < .95 and len(some) > 300, (x, y, len(some))
    h = Naturalist(dict(what="herbarium"), Rng(5))
    for h.seconds in (7.0, 16.0, 25.0):
        h.p = 1.0
        for k in range(6):                                               # it lies in its slot, and leaves the meadow without a jump
            assert math.dist(h.flying(k, h.seconds)[:2], (SLOTS[k], 117)) < 1e-6
            h.p = h.taken(k)[0]
            assert math.dist(h.flying(k, h.p * h.seconds)[:2], h.alive(k, h.p * h.seconds)[:2]) < 1e-6
            h.p = 1.0
        way = np.array([h.bee_at(s) for s in np.arange(0, h.seconds, .02)])
        assert np.hypot(*np.diff(way, axis=0).T).max() < 14, "the bee jumps"
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for q in [Naturalist(dict(what=w), Rng(5)) for w in Naturalist.WHATS]:
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 24):
                    q.draw(v, float(t), .5)
                    assert (v.ox, v.oy, v.cx, v.cy, v.z) == (32, 26, 0, 0, .17)
    print("naturalist all right")


if __name__ == "__main__":
    test()
