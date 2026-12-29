"""Pictures of things that are measured: a blueprint that draws itself and then moves, sizes from atoms to galaxies, all of time as one year, quantities that move.

The mechanisms are exact: their gears mesh, and turn in the ratio of their teeth.
"""
import math
import zlib

import numpy as np

import symbols
from pictures import Picture
from rng import Rng
from stage import step, window
from world import Tour

TAU = 2 * math.pi


def circle(x, y, r, n=49, a=0.0, b=TAU):
    return [(x + r * math.cos(a + (b - a) * k / (n - 1)), y + r * math.sin(a + (b - a) * k / (n - 1))) for k in range(n)]


def gear(x, y, teeth, module, turn):
    """The outline of a gear: one tooth stands at the angle turn; pitch radius = teeth * module / 2"""
    r, out = teeth * module / 2, []
    for k in range(teeth):
        a = turn + TAU * k / teeth
        for q, d in ((-.27, -1.15), (-.20, 0), (-.10, .95), (.10, .95), (.20, 0), (.27, -1.15)):
            b = a + q * TAU / teeth
            out.append((x + (r + d * module) * math.cos(b), y + (r + d * module) * math.sin(b)))
    return out


def ring_gear(x, y, teeth, module, turn):
    """The inner outline of a gear whose teeth point inwards: one groove, a little wider and deeper than a tooth, stands at the angle turn"""
    r, out = teeth * module / 2, []
    for k in range(teeth):
        for q, d in ((-.40, -.80), (-.29, 0), (-.18, 1.15), (.18, 1.15), (.29, 0), (.40, -.80)):
            b = turn + (k + q) * TAU / teeth
            out.append((x + (r + d * module) * math.cos(b), y + (r + d * module) * math.sin(b)))
    return out


def meshed(turn, n, m, way):
    """The angle of a gear of m teeth that is driven by one of n teeth at the angle turn; way: the direction from the first to the second"""
    a = (way - turn) * n / TAU
    return way + math.pi - (.5 - a) * TAU / m


def part_of(points, f):
    """The first part of a line, by its length"""
    if f >= 1:
        return points
    p = np.array(points, float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    end = f * d[-1]
    k = int(np.searchsorted(d, end))
    if k == 0:
        return []
    g = (end - d[k - 1]) / max(1e-9, d[k] - d[k - 1])
    return [tuple(q) for q in p[:k]] + [tuple(p[k - 1] + (p[k] - p[k - 1]) * g)]


class Blueprint(Picture):
    """A technical drawing that draws itself line by line, with its measures; then it begins to move, as the real mechanism does"""
    about = ("engineering, architecture, clocks, how something works, precision, planning, invention. what: clock (pendulum, anchor escapement and wheels: one turn in a minute, one in an hour), planetary_gears, "
             "engine (piston, rod and crank), cathedral (the forces go down through the flying buttresses), arch (a hanging chain turned over: the shape that stands)")
    options = dict(what="clock", name="", note="")
    NOTES = dict(clock="lengths in metres", planetary_gears="numbers of teeth", engine="four strokes", cathedral="cross section", arch="a chain, turned over")
    seconds, weather = 16.0, None
    WHATS = ["clock", "planetary_gears", "engine", "cathedral", "arch"]

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "clock") not in cls.WHATS:
            out.append(f"blueprint: 'what' is one of {', '.join(cls.WHATS)}")
        return out

    def draw(self, v, t, u):
        self.v, self.t = v, t
        T = min(9.0, .42 * self.seconds)                      # s: the drawing is ready, and starts to move
        self.f, self.s = (t - .4) / T, max(0.0, t - T - .3)
        self.live = step(self.s, 0, 1.2)
        sheet = [(-176, -146), (176, -146), (176, 146), (-176, 146)]
        a = step(t, 0, 1)
        v.path(sheet, .9, "main", .8 * a, closed=True, fill=v.pal.mix("background", "main", .13), fill_a=a)
        v.lines([((x, -146), (x, 146)) for x in range(-165, 176, 11)] + [((-176, y), (176, y)) for y in range(-135, 146, 11)], .3, "main", .20 * a)
        v.path([(70, 146), (70, 122), (176, 122)], .7, "main", .7 * a)
        v.words(76, 133, self.name or self.what.replace("_", " "), 9, "text", a, bold=True, most=96)
        v.words(76, 142, self.note or self.NOTES[self.what], 6, "silver", a, most=96)
        self.pen = None
        getattr(self, self.what)()
        if self.pen and self.f < 1:
            v.spark(*self.pen, .9, .9)

    def line(self, points, a, b, width=1.0, color="light", closed=False, alpha=1.0, dash=None, moves=None):
        """A line that is drawn between the parts a and b of the time of drawing. moves: where it is once the thing lives"""
        g = (self.f - a) / (b - a)
        if g <= 0:
            return
        if closed:
            points = list(points) + [points[0]]
        some = part_of(points, g)
        if len(some) > 1:
            self.v.path(some, width, color, alpha, dash=dash)
            if g < 1:
                self.pen = some[-1]

    def measure(self, p, q, text, a, off=0.0):
        """A line with two arrows and its measure"""
        g = step(self.f, a, a + .12)
        if g <= 0:
            return
        (x, y), (x2, y2) = p, q
        w = math.atan2(y2 - y, x2 - x)
        n = -math.sin(w) * off, math.cos(w) * off
        x, y, x2, y2 = x + n[0], y + n[1], x2 + n[0], y2 + n[1]
        v, some = self.v, [((x, y), (x2, y2))]
        for px, py, s in ((x, y, 1), (x2, y2, -1)):
            some += [((px, py), (px + 5 * s * math.cos(w + e), py + 5 * s * math.sin(w + e))) for e in (.35, -.35)]
        if off:
            some += [((p[0], p[1]), (x, y)), ((q[0], q[1]), (x2, y2))]
        v.lines(some, .5, "accent", .8 * g)
        v.words((x + x2) / 2 + (5 if abs(math.sin(w)) > .7 else 0), (y + y2) / 2 + (2 if abs(math.sin(w)) > .7 else -3), text, 7, "accent", g, align=0 if abs(math.sin(w)) > .7 else .5, halo=True)

    def axis(self, x, y, r, a):
        self.line([(x - r, y), (x + r, y)], a, a + .06, .5, "silver", alpha=.7, dash=[7, 2, 1.5, 2])
        self.line([(x, y - r), (x, y + r)], a, a + .06, .5, "silver", alpha=.7, dash=[7, 2, 1.5, 2])

    def clock(self):
        """A pendulum of 0.994 m swings in 2 s; the escape wheel has 30 teeth: one turn in 60 s. 8 * 7.5 more: one turn in an hour"""
        v, s, m = self.v, self.s, 1.5
        beat = math.floor(s) + step(s % 1, 0, .11)
        escape = beat * math.pi / 30 * (1 if s else 0) - math.pi / 2
        ex, ey = 62.0, -62.0
        w1, w2 = math.radians(200), math.radians(128)
        d = (60 + 8) / 2 * m
        tx, ty = ex + d * math.cos(w1), ey + d * math.sin(w1)
        third = meshed(escape, 8, 60, w1)
        d2 = (64 + 8) / 2 * m
        cx, cy = tx + d2 * math.cos(w2), ty + d2 * math.sin(w2)
        centre = meshed(third, 8, 64, w2)
        for x, y, r, a in ((cx, cy, 56, .0), (tx, ty, 52, .03), (ex, ey, 40, .06)):
            self.axis(x, y, r, a)
        for x, y, n, turn, a, color in ((cx, cy, 64, centre, .10, "main"), (tx, ty, 60, third, .24, "main")):
            self.line(gear(x, y, n, m, turn), a, a + .16, .8, color, closed=True)
            self.line(circle(x, y, n * m / 2 - 6), a + .08, a + .16, .6, color)
            for k in range(5):
                b = turn + TAU * k / 5
                self.line([(x + 7 * math.cos(b), y + 7 * math.sin(b)), (x + (n * m / 2 - 6) * math.cos(b), y + (n * m / 2 - 6) * math.sin(b))], a + .1, a + .17, .9, color)
        self.line(gear(tx, ty, 8, m, third), .34, .38, .8, "light", closed=True)
        self.line(gear(ex, ey, 8, m, escape), .40, .44, .8, "light", closed=True)
        points = []
        for k in range(30):                                  # pointed teeth, leaning forward
            a = escape + TAU * k / 30
            points += [(ex + 27 * math.cos(a), ey + 27 * math.sin(a)), (ex + 34 * math.cos(a + .10), ey + 34 * math.sin(a + .10)), (ex + 27 * math.cos(a + .08), ey + 27 * math.sin(a + .08))]
        self.line(points, .42, .56, 1.0, "light", closed=True)
        swing = math.radians(5.5) * math.sin(math.pi * s) * self.live
        px, py = ex, ey - 47                                 # the anchor turns with the pendulum
        c, z = math.cos(swing), math.sin(swing)
        at = lambda x, y: (px + c * x - z * y, py + z * x + c * y)
        self.line([at(*q) for q in ((-25, 24), (-21, 10), (0, -4), (21, 10), (25, 24), (20, 19), (16, 12), (0, 4), (-16, 12), (-20, 19))], .56, .66, 1.1, "accent", closed=True)
        self.line([at(0, 0), at(0, 212)], .64, .74, 1.4, "light")
        self.line([at(*q) for q in circle(0, 214, 13)], .72, .80, 1.2, "light")
        self.measure((px, py), (px, py + 214), "0.994 m", .82, -34)
        self.measure((tx, ty), (cx, cy), "64 : 8", .86)
        g = step(self.f, .9, 1)
        for x, y, s_ in ((ex + 40, ey - 6, "60 s"), (cx - 14, cy + 62, "3600 s")):
            v.words(x, y, s_, 8, "text", g, halo=True)
        if s > 0:                                            # each beat is a light, and a note
            left = math.exp(-(s % 1) / .16) * self.live
            v.tick(s, ex, ey, "wood", .8 * self.live, height=.75)     # tick, tock
            side = -1 if math.floor(s) % 2 else 1
            v.spark(*at(22 * side, 20), left, 1.0, "accent" if side > 0 else "light")
            v.trail(lambda q: ((lambda w: (px - math.sin(w) * 214, py + math.cos(w) * 214))(math.radians(5.5) * math.sin(math.pi * max(0, q)))), s, .6 * self.live, .8)

    def planetary_gears(self):
        """Sun 24, planets 18, ring 60 teeth; the ring stands still: the planets' carrier turns 3.5 times slower than the sun"""
        v, m, y0 = self.v, 3.5, -10
        sun = .9 * (self.s - .6 * (1 - math.exp(-self.s / .6)))
        carrier = sun * 24 / 84
        self.axis(0, y0, 132, 0)
        inner = ring_gear(0, y0, 60, m, math.pi / 60)
        self.line(circle(0, y0, 30 * m + 14, 97), .05, .20, 1.3, "main")
        self.line(inner, .15, .36, .9, "main", closed=True)
        # the sun's tooth is taken so that all three planets mesh with it and with the ring
        self.line(gear(0, y0, 24, m, sun), .36, .48, 1.0, "accent", closed=True)
        self.line(circle(0, y0, 9), .46, .5, 1.0, "accent")
        d, places = 21 * m, []
        v.tick(sun * 24 / TAU, 0, y0, "wood", .7 * self.live, height=.3)         # each tooth of the sun
        for k in range(3):
            w = carrier + TAU * k / 3 - math.pi / 2
            x, y = d * math.cos(w), y0 + d * math.sin(w)
            places.append((x, y))
            self.line(gear(x, y, 18, m, meshed(sun, 24, 18, w)), .50 + .08 * k, .60 + .08 * k, 1.0, "light", closed=True)
            self.line(circle(x, y, 6), .58 + .08 * k, .62 + .08 * k, .8, "light")
        self.line(places, .78, .86, 2.0, "steel", closed=True)
        g = step(self.f, .86, .98)
        for x, y, s_, c in ((0, y0 + 3, "24", "accent"), (118, -110, "60", "main"), (-168, 138, "(24 + 60) : 24 = 3.5", "text")):
            v.words(x, y, s_, 9, c, g, align=.5 if x == 0 else 0, halo=True)
        for k, (x, y) in enumerate(places):
            v.spark(x, y, .7 * self.live * (.7 + .3 * math.sin(1.3 * self.t + 2 * k)), .9, "light" if k else "accent")

    def engine(self):
        """Four strokes: in, together, fire, out. The piston's place is exact: r cos a + sqrt(l^2 - r^2 sin^2 a)"""
        v, r, l, cy = self.v, 38.0, 122.0, 92.0
        a = 3.4 * (self.s - .8 * (1 - math.exp(-self.s / .8)))
        x, y = r * math.sin(a), cy - r * math.cos(a)
        top = cy - r * math.cos(a) - math.sqrt(l * l - (r * math.sin(a)) ** 2)
        self.axis(0, cy, 52, 0)
        self.line([(0, -140), (0, 60)], .02, .08, .5, "silver", alpha=.7, dash=[7, 2, 1.5, 2])
        self.line([(-37, 20), (-37, -108), (37, -108), (37, 20)], .08, .26, 2.0, "main")
        self.line([(-46, 20), (-46, -117), (46, -117), (46, 20), (37, 20)], .14, .32, .8, "main")
        self.line(circle(0, cy, r), .30, .42, .8, "main", dash=[4, 3])
        self.line([(0, cy), (x, y)], .42, .48, 6.0, "steel")
        self.line(circle(x, y, 7), .46, .52, 1.2, "light")
        self.line([(x, y), (0, top)], .50, .60, 3.0, "light")
        self.line([(-35, top + 18), (-35, top - 14), (35, top - 14), (35, top + 18)], .60, .74, 1.6, "light", closed=True)
        for k in (0, 1):
            self.line([(-35, top - 9 + 6 * k), (35, top - 9 + 6 * k)], .72 + .03 * k, .77 + .03 * k, .8, "light")
        self.measure((62, cy - r - l), (62, cy + r - l), "2 r", .80)
        self.measure((-62, cy), (-62, cy - r), "r", .84)
        phase = (a / TAU) % 2                                 # two turns: in, together, fire, out
        stroke, f = int(phase * 2), phase * 2 % 1
        opened = [math.sin(math.pi * f) * 9 if stroke == q else 0 for q in (0, 3)]
        for x0, d in zip((-19, 19), opened):
            self.line([(x0, -138), (x0, -105 + d)], .74, .82, 1.4, "accent")
            self.line([(x0 - 11, -105 + d), (x0 + 11, -105 + d)], .80, .84, 2.2, "accent")
        fire = math.exp(-f / .22) * (stroke == 2) * self.live
        if fire > .02:
            v.spark(0, -100, fire, 2.0)
            v.glow(0, (-108 + top) / 2, 60, .8 * fire)
        r_ = Rng(9)
        full = [1, 1, 1, 1 - f][stroke]
        for _ in range(60):                                  # the gas, with the room it has
            q = r_.uniform(-33, 33), r_.uniform(0, 1), r_.uniform(0, 6)
            h = top - 16 + 106
            v.dot(q[0] + 1.5 * math.sin(9 * self.t + q[2]), -106 + h * ((q[1] + .05 * math.sin(5 * self.t + 3 * q[2])) % 1), 1.1, "accent" if stroke >= 2 else "light", .8 * self.live * full)
        names = ["in", "together", "fire", "out"]
        for k, n in enumerate(names):
            v.words(-165, -120 + 15 * k, n, 9, "accent" if k == stroke and self.live else "silver", step(self.f, .86, .96) * (1 if k == stroke else .55), bold=k == stroke)
        v.trail(lambda q: ((lambda b: (r * math.sin(b), cy - r * math.cos(b)))(3.4 * (max(0, q) - .8 * (1 - math.exp(-max(0, q) / .8))))), self.s, .6 * self.live, .8, length=.4)

    def arch(self):
        """Hooke: as hangs the chain, so but inverted stands the arch. y = c cosh(x / c)"""
        v, c, wide, floor = self.v, 52.0, 88.0, 86.0
        high = c * math.cosh(wide / c) - c
        over = step(self.s, .8, 4.2)                           # turned around the line between its ends
        flat = math.cos(math.pi * over)
        base = -26 + (floor + 26) * step(self.s, 2.2, 4.8)
        xs = np.linspace(-wide, wide, 25)
        sway = .03 * math.sin(2.2 * self.t) * (1 - over)
        ys = [(high - (c * math.cosh(x / c) - c)) for x in xs]    # how far it hangs below its ends
        chain = [(x + sway * h, base + h * flat * .98) for x, h in zip(xs, ys)]
        self.line([(-140, -26), (140, -26)], 0, .10, .6, "silver", alpha=.7 * (1 - over), dash=[7, 2, 1.5, 2])
        self.line(chain, .10, .46, 1.0, "light")
        g = step(self.f, .3, .6)
        for k, (x, y) in enumerate(chain):
            v.path(circle(x, y, 3.4, 13), .8, "light", g * (1 - over), closed=True)
        stone = step(self.s, 3.2, 5.0)
        if stone > 0:
            outer = [(x * 1.17, base + (y - base) * 1.17) for x, y in chain]
            inner = [(x * .88, base + (y - base) * .88) for x, y in chain]
            for k in range(0, 24, 2):
                q = step(stone * 13, abs(k - 11) / 2 * -1 + 6, abs(k - 11) / 2 * -1 + 7.5)       # from the feet to the keystone
                v.path([outer[k], outer[k + 1], outer[k + 2], inner[k + 2], inner[k + 1], inner[k]], .9, "main", q, closed=True, fill=v.pal.mix("background", "accent" if k == 12 else "main", .35), fill_a=.9 * q)
            v.lines([((-150, floor + 2), (150, floor + 2))], 1.4, "main", stone)
        self.measure((-wide, -26), (wide, -26), "", .5, -30)
        v.words(0, -122, "y = c cosh(x / c)", 10, "accent", step(self.f, .7, .9), align=.5)
        for side in (-1, 1):                                  # the weight runs down both sides
            def where(s, side=side):
                f = (max(0, s) * .22) % 1
                x = side * wide * f
                h = high - (c * math.cosh(x / c) - c)
                return x, base + h * flat * .98
            f = (self.s * .22) % 1
            v.trail(where, self.s, .9 * step(self.s, 5.0, 6.0) * window(f, .02, .12, .88, .98), .9, "accent" if side > 0 else "light", length=.5 if f > .12 else .05)

    def cathedral(self):
        """A cross section: high nave, aisles, flying buttresses. Lights show how the push of the vault goes out and down"""
        v, floor = self.v, 116
        self.line([(-168, floor), (168, floor)], 0, .06, 1.4, "main")
        self.line([(0, -140), (0, floor)], .04, .10, .5, "silver", alpha=.7, dash=[7, 2, 1.5, 2])

        def pointed(half, spring, n=17):                       # two arcs, each around the foot of the other
            r = 2 * half
            left = [(half - r * math.cos(a), spring - r * math.sin(a)) for a in np.linspace(0, math.pi / 3, n)]
            return left + [(-x, y) for x, y in reversed(left)][1:]
        self.line([(-34, floor)] + pointed(34, -42) + [(34, floor)], .10, .30, 1.6, "light")
        self.line([(-42, floor), (-42, -56), (0, -132), (42, -56), (42, floor)], .20, .40, 1.2, "main")
        for s in (-1, 1):
            a = .36 + .06 * (s > 0)
            self.line([(s * (62 + x), y) for x, y in [(-20, floor)] + pointed(20, 44) + [(20, floor)]], a, a + .16, 1.2, "light")
            self.line([(s * 42, 0), (s * 90, 24)], a + .10, a + .16, 1.0, "main")
            self.line([(s * x, y) for x, y in ((112, floor), (112, -40), (118, -66), (124, -40), (138, 0), (138, floor))], a + .14, a + .28, 1.4, "main")
            for up, end in ((-46, -22), (-8, 14)):
                bow = [(s * (42 + 70 * f), up + (end - up) * f - 13 * math.sin(math.pi * f * .75) * (1 - f)) for f in np.linspace(0, 1, 15)]
                self.line(bow, a + .24, a + .32, 1.5, "light")
        rose = step(self.f, .72, .9)
        for k in range(8):
            b = TAU * k / 8 + .05 * self.t * self.live
            v.path(circle(9 * math.cos(b), -60 + 9 * math.sin(b), 5, 17), .7, "accent", rose, closed=True)
        self.measure((-34, floor), (34, floor), "", .84, 12)
        self.measure((154, floor), (154, -42), "", .86)
        for n in range(4):                                    # from the keystone along the vault, over the flyer, down the pier
            s = 1 if n % 2 else -1
            way = [(0, -101)] + [(s * 24, -72), (s * 38, -46), (s * 62, -46 + 10), (s * 90, -30), (s * 114, -20), (s * 128, 30), (s * 130, floor)]
            p = np.array(way, float)
            d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])

            def where(q, n=n, p=p, d=d):
                f = max(0, q * .17 + n // 2 * .5) % 1
                return float(np.interp(f * d[-1], d, p[:, 0])), float(np.interp(f * d[-1], d, p[:, 1]))
            f = (self.s * .17 + n // 2 * .5) % 1
            v.trail(where, self.s, .9 * self.live * window(f, .02, .10, .90, .98), .9, "accent" if s > 0 else "light", length=.5 if f > .1 else .02)


UP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


class Scales(Tour):
    """One long zoom through sizes: each square is ten times as wide as the one inside it"""
    about = ("very small and very large things in relation: atoms, cells, people, planets, galaxies; how far apart two sizes are. names: what is seen, from the smallest to the largest or the other way; "
             "sizes: their real widths in metres, in the same order; shapes: what stands for each as in morph, or an empty list")
    options = dict(names=["atom", "cell", "human", "Earth"], sizes=[1e-10, 1e-5, 1.7, 1.27e7], shapes=[])
    least = dict(names=(2, 7), sizes=(2, 7), shapes=(0, 7))
    pairs = (("names", "sizes"),)
    said, title, weather = "names", "", None
    ALSO = dict(human="standing person", person="standing person", people="standing person", man="standing person", earth="earth globe europe-africa", cell="cells", virus="microbe", molecule="orbital", **{"solar system": "planets", "milky way": "galaxy"})

    @classmethod
    def wrong(cls, given):
        given = dict(given)
        shapes = given.pop("shapes", [])
        out = super().wrong(given)
        sizes = given.get("sizes", cls.options["sizes"])
        if not isinstance(shapes, list) or any(not isinstance(s, str) for s in shapes) or shapes and len(shapes) != len(given.get("names", cls.options["names"])):
            out.append("scales: 'shapes' is an empty list, or one text for each name")
        if not out and any(not 1e-36 < s < 1e28 for s in sizes):
            out.append("scales: 'sizes' are in metres, above 0")
        if not out and sizes not in (sorted(sizes), sorted(sizes, reverse=True)):
            out.append("scales: the sizes go from the smallest to the largest, or the other way")
        return out

    def draw(self, v, t, u):
        n, logs = len(self.names), [math.log10(s) for s in self.sizes]
        if not hasattr(self, "some"):
            r = Rng(zlib.crc32(f"{self.title}|{self.names}".encode()))
            self.some, used = [], []
            for name in self.shapes or self.names:
                w = symbols.find(name if self.shapes else self.ALSO.get(name.lower(), name), r, used)
                used.append(w)
                self.some.append(symbols.figure(w, r, 520))
        stops = self.stops(n)
        e = logs[0]
        for j, at in enumerate(stops):
            end = min(stops[j + 1] if j + 1 < len(stops) else self.seconds - .8, at + 1.6 + .32 * abs(logs[j + 1] - logs[j]))
            e += (logs[j + 1] - logs[j]) * step(t, at, max(at + 1.2, end))
        v.tick(5 * (e - logs[0]), 60, 0, "wood", height=(e - min(logs)) / max(1e-9, max(logs) - min(logs)))
        half = 78 * 1.08 ** math.sin(.3 * t)                   # units for half of the current size
        for k in range(math.floor(e) - 3, math.ceil(e) + 2):
            s = half * 10 ** (k - e)
            if not 1.5 < s < 900:
                continue
            a = window(math.log(s), math.log(2), math.log(9), math.log(170), math.log(420)) * step(t, 0, 1.2)
            v.path([(-s, -s), (s, -s), (s, s), (-s, s)], .8, "main", .75 * a, closed=True)
            v.lines([((-s + 2 * s * q / 10, s), (-s + 2 * s * q / 10, s - .05 * s)) for q in range(1, 10)], .6, "main", .6 * a)
            if 14 < s < 160:
                v.words(s - 3, -s + max(6, .07 * s), "1 m" if k == 0 else "10" + str(k).translate(UP) + " m", min(11, max(5, .11 * s)), "silver", a * window(s, 14, 26, 125, 158), align=1)
            for x, y in ((-s, -s), (s, s)):
                if s < 170:
                    v.spark(x, y, .55 * a * window(s, 20, 50, 110, 165), .7, "light")
        for j, (name, log, f) in enumerate(zip(self.names, logs, self.some)):
            s = half * 10 ** (log - e)
            a = window(math.log(s), math.log(1.2), math.log(10), math.log(125), math.log(330)) * step(t, 0, 1.4)
            if a < .01:
                continue
            p = f.at(t)[:, :2] * s
            near = window(math.log(s), math.log(25), math.log(60), math.log(95), math.log(190))
            v.dots(p.tolist(), max(.35, min(1.5, .020 * s)), v.pal.mix("light", "accent", .7 * near), .9 * a)
            v.words(0, 132, name, 15, "accent", near, bold=True, align=.5, halo=True)
            v.spark(0, 0, .5 * near, .8)
        for k in range(9):                                    # what streams past, so that the zoom is felt
            f = (k / 9 - .55 * (e - logs[0])) % 1
            b, d = 2.4 * k, 8 * math.exp(3.2 * f)
            v.glow(d * math.cos(b), d * math.sin(b), 2 + 6 * f, .5 * math.sin(math.pi * f), "light")


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def date_in_the_year(ago, span):
    """Where a moment falls if the whole span is one year"""
    s = (1 - ago / span) * 365 * 86400
    s = min(365 * 86400 - 1, max(0, s))
    d, m = int(s // 86400), 0
    while d >= DAYS[m]:
        d, m = d - DAYS[m], m + 1
    h = s % 86400
    late = ago / span * 365 < 1
    return f"{d + 1} {MONTHS[m]}" + (f", {int(h // 3600):02d}:{int(h % 3600 // 60):02d}" + (f":{int(h % 60):02d}" if ago / span * 365 * 86400 < 3600 else "") if late else "")


class Year(Tour):
    """A long time as one year: a light goes around the twelve months, and what happened stands at its day; the last things crowd into the last evening"""
    about = ("the age of the universe, the Earth, life, mankind or a company: how late the late things came. span: how many years the whole circle is; names and ago: what happened, and how many years ago, "
             "the oldest first; only with numbers from the source")
    options = dict(span=13.8e9, names=["the first stars", "the Sun", "life", "animals", "people"], ago=[13.6e9, 4.6e9, 3.8e9, 6e8, 3e5])
    least = dict(names=(2, 8), ago=(2, 8))
    pairs = (("names", "ago"),)
    said = "names"

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        span, ago = given.get("span", cls.options["span"]), given.get("ago", cls.options["ago"])
        if not out and (span <= 0 or any(not 0 <= a <= span for a in ago) or ago != sorted(ago, reverse=True)):
            out.append("year: 'ago' are years before now, at most 'span', the oldest first")
        return out

    def draw(self, v, t, u):
        R = 104
        at = lambda f, r=R: (r * math.sin(TAU * f), -r * math.cos(TAU * f))
        where = [1 - a / self.span for a in self.ago]
        when = [1.0] + self.stops(len(where))
        now = 0.0
        for j, f in enumerate(where):
            before = where[j - 1] if j else 0.0
            now += (f - before) * step(t, when[j], when[j] + (2.2 if j else 1.6))
        now += (1 - where[-1]) * step(t, when[-1] + 2.6, when[-1] + 4)
        a, d = step(t, 0, 1.2), 0
        v.tick(52 * now, *at(now), "wood", a)                # the weeks
        for m in range(12):
            f, f2 = d / 365, (d + DAYS[m]) / 365
            d += DAYS[m]
            lit = step(now, f, f2)
            v.path([at(f + (f2 - f) * (.04 + .92 * k / 12)) for k in range(13)], 7, "steel", .55 * a)
            if lit > 0:
                v.path([at(f + (f2 - f) * (.04 + .92 * lit * k / 12)) for k in range(13)], 7, "main", a)
            v.words(*at((f + f2) / 2, R - 17), MONTHS[m][:3], 7, "silver", a * (.5 + .5 * (lit > 0)), align=.5)
        for j, (f, name) in enumerate(zip(where, self.names)):
            g = step(t, when[j] + (1.5 if j else 1.0), when[j] + 2.4)
            if g <= 0:
                continue
            x, y = at(f)
            crowd = sum(1 for q in where[:j] if abs(q - f) < .05)
            side = 1 if f < .5 else -1
            out = R + 14
            tx, ty = at(f, out)
            ty -= 17 * crowd + (4 if f > .9 else 0)
            v.lines([((x, y), (tx, ty))], .7, "accent", .8 * g)
            v.words(tx + 3 * side, ty, name, 9, "text", g, bold=True, align=0 if side > 0 else 1, most=78, halo=True)
            v.spark(x, y, g * (.55 + .8 * math.exp(-max(0, t - when[j] - 1.6) / .6)), .9, "accent" if j % 2 else "light")
        v.trail(lambda s: at(now - max(0, t - s) * .012), t, a, 1.1)
        last = max((j for j in range(len(where)) if t > when[j] + 1.2), default=-1)
        if last >= 0:
            g = step(t, when[last] + 1.2, when[last] + 1.9)
            v.words(0, -4, date_in_the_year(self.ago[last], self.span), 12, "accent", g, bold=True, align=.5, most=140)
            ago = self.ago[last]
            v.words(0, 14, (f"{ago / 1e9:,.4g} billion" if ago >= 1e9 else f"{ago / 1e6:,.4g} million" if ago >= 1e6 else f"{ago:,.0f}") + " years ago", 8, "silver", g, align=.5, most=140)


class Bubbles(Picture):
    """Quantities as bubbles that travel from then to now, on two axes"""
    about = ("how several countries, firms, species or things changed in two respects at once, and who caught up; only with numbers from the source. names; x and y: their values at the beginning; x2 and y2: at the end; "
             "size: how large each is; x_name and y_name: what is measured, with its unit; begin and end: the two times")
    options = dict(names=["one", "two", "three"], x=[1.0, 2.0, 6.0], y=[40.0, 50.0, 65.0], x2=[8.0, 14.0, 30.0], y2=[70.0, 75.0, 80.0], size=[5.0, 2.0, 1.0], x_name="", y_name="", begin="then", end="now", log=False)
    least = {k: (2, 9) for k in ("names", "x", "y", "x2", "y2", "size")}
    pairs = tuple(("names", k) for k in ("x", "y", "x2", "y2", "size"))

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and any(s <= 0 for s in given.get("size", [1])):
            out.append("bubbles: 'size' is above 0")
        if not out and given.get("log") and any(q <= 0 for q in given.get("x", [1]) + given.get("x2", [1])):
            out.append("bubbles: with 'log' all x are above 0")
        return out

    def draw(self, v, t, u):
        f = step(u, .28, .85)
        tx = np.log10 if self.log else np.asarray
        x, x2, y, y2 = (np.array(q, float) for q in (tx(self.x), tx(self.x2), self.y, self.y2))

        def scale(a, b, lo, hi):
            q = np.concatenate([a, b])
            m, w = (q.min() + q.max()) / 2, max(np.ptp(q) / 2 * 1.22, 1e-9)
            return lambda z: (lo + hi) / 2 + (z - m) / w * (hi - lo) / 2
        sx, sy = scale(x, x2, -150, 165), scale(y, y2, 118, -128)
        a = step(t, 0, 1)
        v.path([(-158, -136), (-158, 124), (172, 124)], 1.1, "steel", a)
        v.lines([((-158, 124 - 43 * k), (172, 124 - 43 * k)) for k in range(1, 7)] + [((-158 + 47 * k, 124), (-158 + 47 * k, -136)) for k in range(1, 8)], .4, "steel", .45 * a)
        v.words(172, 137, self.x_name + (" (each step a multiple)" if self.log and self.x_name else ""), 8, "silver", a, align=1, most=300)
        v.words(-154, -140, self.y_name, 8, "silver", a, most=200)
        v.words(7, 20, self.begin if f < .5 else self.end, 54, "steel", .55 * a * abs(2 * f - 1), bold=True, align=.5, most=300)
        big = np.sqrt(np.array(self.size, float) / max(self.size)) * 25
        for k in np.argsort(-big):
            g = min(1, max(0, f * 1.25 - .25 * k / len(big)))
            at = lambda q: (float(sx(x[k] + (x2[k] - x[k]) * q)), float(sy(y[k] + (y2[k] - y[k]) * q)))
            px, py = at(g)
            shown = step(t, .3 + .22 * k, 1.1 + .22 * k)
            r = max(3.5, big[k]) * shown * (1 + .03 * math.sin(1.4 * t + k))
            color = v.pal.mix("main", "accent", k / max(1, len(big) - 1))
            v.path([at(g * q / 16) for q in range(17)], 1.0, color, .55 * shown)
            v.path(circle(px, py, r, 41), 1.0, v.pal.mix(color, "text", .5), .9 * shown, closed=True, fill=color, fill_a=.72)
            v.words(px, py - r - 4, self.names[k], 8, "text", shown, align=.5, halo=True)
            v.spark(px, py, (.35 + .5 * math.sin(math.pi * g)) * shown, .8, "accent" if k % 2 else "light")


def test():
    for n, m, way, turn in ((8, 60, 3.4, .3), (64, 8, 1.0, 2.0), (24, 18, -1.2, .77)):
        a = meshed(turn, n, m, way)                          # where one has a tooth, the other has a gap
        first, second = (way - turn) * n / TAU % 1, (way + math.pi - a) * m / TAU % 1
        assert abs((first + second) % 1 - .5) < 1e-9
        assert abs((meshed(turn + .1, n, m, way) - a) + .1 * n / m) < 1e-9
    assert abs(TAU * math.sqrt(.994 / 9.81) - 2) < .001      # the pendulum of the clock
    for sun in (0.0, .4, 1.234, 7.0):                        # each planet's outer tooth stands in a groove of the ring, wherever the sun is
        for k in range(3):
            w = sun * 24 / 84 + TAU * k / 3 - math.pi / 2
            tooth, groove = (w - meshed(sun, 24, 18, w)) * 18 / TAU, (w - math.pi / 60) * 60 / TAU
            assert abs((tooth - groove + .5) % 1 - .5) < 1e-9, (sun, k)
    # and no outline cuts into another: the clock's pairs, the sun and a planet, a planet and the ring
    from matplotlib.path import Path
    def cuts(a, b):
        return int(Path(a).contains_points(b).sum() + Path(b).contains_points(a).sum())
    for n, q, way in ((8, 60, 3.49), (8, 64, 2.23), (24, 18, -1.57)):
        for turn in np.linspace(0, 1, 9):
            d = (n + q) / 2
            assert cuts(gear(0, 0, n, 1, turn), gear(d * math.cos(way), d * math.sin(way), q, 1, meshed(turn, n, q, way))) <= 1, (n, q, turn)
    for sun in np.linspace(0, 2, 9):
        w = sun * 24 / 84 - math.pi / 2
        ring = Path(ring_gear(0, 0, 60, 1, math.pi / 60))
        planet = gear(21 * math.cos(w), 21 * math.sin(w), 18, 1, meshed(sun, 24, 18, w))
        assert (~ring.contains_points(planet)).sum() == 0, sun
    assert date_in_the_year(13.8e9, 13.8e9) == "1 January" and date_in_the_year(4.6e9, 13.8e9).endswith("September") and date_in_the_year(0, 13.8e9) == "31 December, 23:59:59"
    assert Scales.wrong({"names": ["a", "b", "c"], "sizes": [1.0, 3.0, 2.0]}) and not Scales.wrong({}) and Year.wrong({"ago": [1.0, 2.0], "names": ["a", "b"]}) and not Year.wrong({}) and not Bubbles.wrong({})
    print("drawings all right")


if __name__ == "__main__":
    test()
