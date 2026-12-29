"""The picture "modern": things of life today. Where there are rules they are kept: the satellites have their true orbits and periods, the cars brake by a driver model.

  python3 modern.py       tests the orbits, and that no car touches another one or a person
"""
import colorsys
import functools
import math
from types import SimpleNamespace

import cairo
import numpy as np

import people
from pictures import Picture
from rng import Rng
from stage import step, window

TAU = 2 * math.pi

def arc(x, y, r, a=0.0, b=TAU, q=1.0, n=33):
    return [(x + r * math.cos(w), y + r * q * math.sin(w)) for w in np.linspace(a, b, n)]


def box(x, y, w, h, r=0.0):
    """A rectangle around (x, y) with round corners"""
    if r <= 0:
        return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
    return [p for sx, sy, a in ((1, -1, -TAU / 4), (1, 1, 0), (-1, 1, TAU / 4), (-1, -1, TAU / 2)) for p in arc(x + sx * (w / 2 - r), y + sy * (h / 2 - r), r, a, a + TAU / 4, n=7)]


def person(v, x, y, h, coat, who, hands=(), sit=False, look=0, child=False, a=1.0, walk=0.0, night=False):
    """y: the feet (or the seat, if sitting); who: skin, hair and its style (people.py); hands: where they are, seen from (x, y)"""
    skin, hair, style = who
    if night and v.pal.dark and sum(hair) < 1:                          # dark hair before the dark: the light behind it shows it
        hair = v.pal.mix(hair, "silver", .30)
    head, neck, hip = h * (.115 if child else .085), h * .78, h * .46
    if sit:
        neck, hip = h * .36, h * .04
    dark = v.pal.mix(coat, (0, 0, 0), .45)
    hx, hy = x + .022 * h * look, y - neck - head * .98                 # the middle of the face
    rim = v.pal.mix(hair, "silver", .45) if v.pal.dark and sum(hair) < .6 else hair       # (dark hair before a dark sky)
    if style == "long":
        for q in (-1, 1):
            v.path([(hx - .035 * h * look + q * head * .72, hy - head * .2), (hx - .045 * h * look + q * head * .80, hy + head * 1.35)], head * .62, hair, a, cap=True)
    if not sit:
        for k in (-1, 1):
            s = math.sin(walk + (k > 0) * math.pi) * .14 * h * (walk != 0)
            v.path([(x + k * .045 * h, y - hip), (x + k * .045 * h + s, y - .02 * h)], .085 * h, dark, a, cap=True)
    v.path([(x, hy), (x, y - neck + .05 * h)], .055 * h, v.pal.mix(skin, (0, 0, 0), .10), a, cap=True)
    v.path([(x, y - neck + .06 * h), (x, y - hip - .03 * h)], .19 * h, coat, a, cap=True)
    for k, (px, py) in zip((-1, 1), hands):
        sx, sy = x + k * .085 * h, y - neck + .05 * h
        ex, ey = (sx + x + px) / 2 + k * .05 * h, max((sy + y + py) / 2, sy) + .05 * h
        v.path([(sx, sy), (ex, ey), (x + px, y + py)], .06 * h, v.pal.mix(coat, (0, 0, 0), .15), a, cap=True)
        v.dot(x + px, y + py, .035 * h, skin, a)
    bx, by = hx - .034 * h * look, hy - head * .20                       # the hair: behind the face, and above it
    if style != "bald":
        if style == "bun":
            v.dot(bx - head * .55 * look, by - head * .95, head * .52, hair, a)
        if style == "curls":
            for k in range(9):
                w = math.pi * (.92 + 1.16 * k / 8)
                v.dot(bx + head * 1.02 * math.cos(w), by + head * .92 * math.sin(w), head * .46, hair if k % 2 else rim, a)
        v.dot(bx, by, head * 1.14, rim, a)
        v.dot(bx, by, head * 1.08, hair, a)
    v.dot(hx, hy, head, skin, a)


# ------------------------------------------------------------------ satellites
MU, EARTH, DAY = 3.986004418e14, 6.378137e6, 86164.1         # m^3/s^2, m, s (one turn of the Earth)
KINDS = dict(low=(EARTH + 5.5e5, 53.0), middle=(EARTH + 2.02e7, 55.0), still=((MU * (DAY / TAU) ** 2) ** (1 / 3), 0.0))        # radius in m, inclination in degrees


def period(radius):
    return TAU * math.sqrt(radius ** 3 / MU)


def orbit(radius, incline, node, phase, t):
    """The place in m, t in s; the axis of the Earth is z"""
    w, i = phase + TAU * t / period(radius), math.radians(incline)
    x, y, z = math.cos(w), math.sin(w) * math.cos(i), math.sin(w) * math.sin(i)
    c, s = math.cos(node), math.sin(node)
    return np.array([c * x - s * y, s * x + c * y, z]) * radius


# ------------------------------------------------------------------ cars
RING, CARS, LONG, WISH, TICK = 104.0, 5, 4.5, 9.0, .05       # m, cars in a lane, m, m/s, s
CROSS = 4.0                                                  # m: where people cross


@functools.lru_cache(4)
def traffic(seconds):
    """Both lanes, by the intelligent driver model (Treiber, 2000); -> (places, speeds, accelerations), each (times, 2 lanes, cars); m and s"""
    begin = .36 * seconds
    x = np.array([[RING * k / CARS + 6 * lane + 3 * math.sin(2.1 * k + lane) for k in range(CARS)] for lane in range(2)])
    s = np.full((2, CARS), .85 * WISH)
    out = []
    for n in range(int((seconds + 9) / TICK) + 1):
        t = n * TICK - 3
        gap = (np.roll(x, -1, 1) - x) % RING - LONG
        near = s - np.roll(s, -1, 1)
        if begin - 2.5 < t < begin + 8.2:                    # somebody wants to cross: the free place ends 3 m before
            left = (CROSS_AT - x) % RING - LONG / 2 - 3.0
            stops = (left > s * s / (2 * 3.5)) & (left < gap)
            gap, near = np.where(stops, left, gap), np.where(stops, s, near)
        want = 2.0 + np.maximum(0, s * 1.2 + s * near / (2 * math.sqrt(1.6 * 2.2)))
        a = np.clip(1.6 * (1 - (s / WISH) ** 4 - (want / np.maximum(.3, gap)) ** 2), -6, 1.6)
        out.append((x % RING, s, a))
        s = np.maximum(0, s + a * TICK)
        x = x + s * TICK
    return tuple(np.array(q) for q in zip(*out))


CROSS_AT = np.array([[RING / 2 + CROSS], [RING / 2 - CROSS]])           # (each lane measures along its own way)


def walker(seconds, t):
    """Across the street, in m from its middle: from -5 (waits) to 5"""
    return -5.2 + 10.4 * min(1, max(0, (t - .36 * seconds) / 7.6))


class Modern(Picture):
    """Things of life today: computer fans, an espresso machine, a doorbell, a phone call, cars that drive themselves, satellites, families at home"""
    about = ("everyday life, technology, comfort, being connected. what: rgb_fans (three fans blow air: computing, cooling, energy), espresso (morning, a pause, pressure, craft), doorbell (a visit, a delivery, news, opportunity), "
             "phone_call (reaching somebody far away), self_driving (cars that see and stop for people: trust, autonomy, safety), satellites (true orbits and periods: navigation, the view from above), "
             "homes (families behind lit windows in the evening: society, care, belonging)")
    options = dict(what="homes", names=True)
    seconds, weather, audience = 16.0, None, "world"
    WHATS = ["rgb_fans", "espresso", "doorbell", "phone_call", "self_driving", "satellites", "homes"]

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "homes") not in cls.WHATS:
            out.append(f"modern: 'what' is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.seed = r.below(1 << 30)

    def who(self, family, k=0, age="adult"):
        """Nine families stand for all people, or for those of the place that the film is about"""
        return people.families(9, self.seed, self.audience)[family % 9].member(k, age)

    def draw(self, v, t, u):
        self.v, self.t, self.a = v, t, step(t, 0, 1.2)
        getattr(self, self.what)()

    # -------------------------------- fans
    def rgb_fans(self):
        v, t = self.v, self.t
        r = Rng(self.seed)
        metal = v.pal.mix("background", "steel", .38)
        for k in range(3):
            on = .4 + .7 * k
            power = step(t, on, on + 2.5)
            turn = .85 * TAU * (max(0, t - on) - 1.25 * step(t, on, on + 2.5)) * (1 if t > on else 0)       # 0.85 turns in a second
            x, y, R = -118 + 118 * k, -22, 50
            hue = lambda w: colorsys.hsv_to_rgb((.10 * t - .13 * k + w / TAU) % 1, .85, 1.0)
            v.path(box(x, y, 112, 112, 9), 1.2, "steel", self.a, closed=True, fill=metal, fill_a=self.a)
            v.path(arc(x, y, R + 2.5), 1, "background", self.a, closed=True, fill="background", fill_a=self.a)
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v.dot(x + 48 * sx, y + 48 * sy, 2.6, "background", self.a)
            for n in range(48):                              # the ring of light
                w = TAU * n / 48
                v.path([(x + (R + .5) * math.cos(w), y + (R + .5) * math.sin(w)), (x + (R + .5) * math.cos(w + .135), y + (R + .5) * math.sin(w + .135))], 2.6, hue(w), power * (.75 + .25 * math.sin(2.2 * t - w)))
            for smear in range(4, -1, -1):                   # what a camera sees of blades that turn
                for n in range(7):
                    w = turn - .045 * smear * power + TAU * n / 7
                    front = [(x + q * math.cos(w + .016 * (q - 12)), y + q * math.sin(w + .016 * (q - 12))) for q in range(12, R - 1, 6)]
                    back = [(x + q * math.cos(w + .48 + .010 * (q - 12)), y + q * math.sin(w + .48 + .010 * (q - 12))) for q in range(R - 4, 11, -6)]
                    c = hue(w + 1)
                    v.path(front + back, 0, "main", 1, closed=True, fill=v.pal.mix("steel", c, .25 + .60 * power), fill_a=self.a * (.85 if smear == 0 else .13 * power))
            v.dot(x, y, 13, metal, self.a)
            v.path(arc(x, y, 9), .8, hue(0), power, closed=True)
            v.glow(x, y, 58, .28 * power, ("main", "accent", "light")[k])
            w = -.9 * t + 2 * k                              # one light on each ring runs around: it is played
            v.spark(x + (R + .5) * math.cos(w), y + (R + .5) * math.sin(w), .8 * power, .9, ("main", "accent", "light")[k])
        for n in range(90):                                  # the air: from the blades towards us, turning a little, wider and wider
            k, w, q0, speed, late = r.below(3), r.uniform(0, TAU), r.uniform(.35, .95), r.uniform(.45, .85), r.uniform(0, 1)
            s = (t * speed + late) % 1
            on = step(t, 1.4 + .7 * k, 3.6 + .7 * k)
            if t * speed + late < 1.2 or on <= 0:
                continue
            place = lambda s: (-118 + 118 * k + 50 * q0 * (1 + 2.3 * s * s) * math.cos(w + .9 * s), -22 + 50 * q0 * (1 + 2.3 * s * s) * math.sin(w + .9 * s))
            v.path([place(max(0, s - .09 * j / 5)) for j in range(6)], .5 + 1.3 * s, v.pal.mix("text", ("main", "accent", "light")[k], .4), .55 * on * math.sin(math.pi * s) ** .8, cap=True)
        for k in range(3):                                   # ribbons in the wind show that it is one
            for j in range(3):
                x0, y0 = -118 + 118 * k + 26 * (j - 1), 35
                on = step(t, 1.0 + .7 * k, 3.2 + .7 * k)
                line = [(x0 + 2 * j * on * m + (1.5 + m) * 1.1 * on * math.sin(7.5 * t - .8 * m + j + 2 * k) * .55, y0 + m * (6.2 - 1.1 * on * abs(math.sin(3.1 * t + j)))) for m in range(11)]
                v.path(line, 2.4, ("accent", "light", "main")[(j + k) % 3], .9 * self.a, cap=True)

    # -------------------------------- espresso
    def espresso(self):
        v, t, T = self.v, self.t, self.seconds
        start, stop = .20 * T, .72 * T
        flow = window(t, start, start + .8, stop, stop + 1)
        full = step(t, start + .3, stop + .5) * .92
        v.tick(max(0, min(t, stop) - start) * 25 / (stop - start), -70, -78, "wood", .6, height=.8)      # the seconds
        body, bright, dark = v.pal.mix("background", "main", .55), v.pal.mix("main", "text", .55), v.pal.mix("background", "steel", .30)
        coffee, crema = (.20, .10, .05), (.80, .55, .28)
        v.path(box(0, 122, 300, 7, 2), 1, "steel", self.a, closed=True, fill=dark, fill_a=self.a)
        for some, col in ((box(0, -78, 224, 82, 12), body), (box(-86, 34, 50, 160, 6), body), (box(0, 111, 224, 16, 5), body), (box(0, -114, 208, 5, 2), bright), (box(30, 101, 128, 4, 1), "steel")):
            v.path(some, 1, "light", .9 * self.a, closed=True, fill=col, fill_a=self.a)
        for k in range(3):                                   # cups on the top, to be warm
            x = -62 + 44 * k
            v.path([(x - 14, -136), (x + 14, -136), (x + 10, -118), (x - 10, -118)], .8, "steel", self.a, closed=True, fill="text" if v.pal.dark else "field", fill_a=self.a)
        # the pressure, in Pa: up to 9 x 10^5
        p = 9.0 * window(t, start - .8, start + 1.6, stop, stop + 1.2) + .12 * math.sin(11 * t) * flow
        gx, gy = -70, -78
        v.path(arc(gx, gy, 27), 1.6, "steel", self.a, closed=True, fill="background", fill_a=self.a)
        for k in range(13):
            w = math.radians(135 + 270 * k / 12)
            v.path([(gx + q * math.cos(w), gy + q * math.sin(w)) for q in (19, 24)], 1.0, "accent" if k in (8, 9, 10) else "silver", self.a)
        w = math.radians(135 + 270 * max(0, p) / 12)
        v.path([(gx - 5 * math.cos(w), gy - 5 * math.sin(w)), (gx + 20 * math.cos(w), gy + 20 * math.sin(w))], 1.8, "accent", self.a, cap=True)
        v.dot(gx, gy, 3, "text", self.a)
        press = window(t, start - 1.0, start - .7, start - .5, start - .2)
        for k in range(3):
            v.dot(28 + 28 * k, -86 + (1.5 * press if k == 0 else 0), 8, dark, self.a)
            v.path(arc(28 + 28 * k, -86, 8), .9, "accent" if k == 0 and flow > 0 else "silver", self.a, closed=True)
        v.spark(28, -86, max(press, .55 * flow), .9)
        if self.names:
            v.words(gx + 32, gy + 28, f"{max(0, p):.0f} × 10⁵ Pa", 7.5, "text", self.a)
            v.words(56, -58, f"{max(0, min(t, stop) - start) * 25 / (stop - start):.0f} s", 11, "accent", self.a * step(t, start, start + .5), bold=True, align=.5)
        # the group, the holder of the ground coffee with its handle, and two spouts
        for some, col in ((box(30, -28, 62, 20, 3), bright), (box(30, -12, 70, 13, 4), dark)):
            v.path(some, 1, "steel", self.a, closed=True, fill=col, fill_a=self.a)
        v.path([(64, -11), (92, -8), (132, -3)], 9, v.pal.mix("accent", (0, 0, 0), .45), self.a, cap=True)
        v.path([(18, 6), (22, -3), (38, -3), (42, 6)], 5, "steel", self.a)
        top, rim, low = 100 - 40 * full, 58.0, 98.0
        for side in (-1, 1):                                 # the streams: thin, honey-like, a little alive
            x0 = 30 + 12 * side
            fall = step(t, start, start + .5)
            end = 9 + (top - 9) * fall
            drip = 1 - step(t, stop, stop + .8)
            line = [(x0 + .7 * math.sin(.25 * y - 7 * t + side) * (y - 9) / 60 - side * .05 * (y - 9), y) for y in np.linspace(9 + (top - 9) * (1 - drip), end, 14)]
            if flow > 0 and drip > 0:
                v.path(line, 2.6, v.pal.mix(coffee, crema, .45), step(flow, 0, .25), cap=True)
                v.path(line, .9, crema, step(flow, 0, .25), cap=True)
                v.spark(*line[-1], .55 * flow, .7, "accent" if side > 0 else "light")
            for k in range(3):                               # the last drops
                q = t - stop - .5 - .7 * k - .2 * (side > 0)
                if 0 < q < .42:
                    v.dot(x0, 9 + 490 * q * q, 1.7, coffee, 1)
        # the glass, and what is in it
        wide = lambda y: 25 + 7 * (low - y) / (low - rim)
        if full > .01:
            v.path([(30 - wide(top) + 2, top), (30 + wide(top) - 2, top), (30 + 23, low - 2), (30 - 23, low - 2)], 0, "main", 1, closed=True, fill=v.pal.mix(coffee, (.45, .22, .08), .35), fill_a=self.a)
            thick = 3 + 5 * full
            v.path([(30 - wide(top) + 2, top + .8 * math.sin(3 * t) * flow), (30 + wide(top) - 2, top - .8 * math.sin(3 * t) * flow), (30 + wide(top + thick) - 2, top + thick), (30 - wide(top + thick) + 2, top + thick)], 0, "main", 1, closed=True, fill=crema, fill_a=self.a)
        v.path([(30 - 32, rim), (30 - 25, low), (30 + 25, low), (30 + 32, rim)], 1.8, "light", .9 * self.a)
        v.path(arc(65, 77, 12, -1.5, 1.6, 1.1), 2.6, "light", .8 * self.a)
        for k in range(5):                                   # steam
            q = (t * .22 + k / 5) % 1
            a = step(full, .1, .5) * math.sin(math.pi * q) * .5
            y0 = rim - 4 - 26 * q
            v.path([(30 - 18 + 9 * k + 7 * q * math.sin(.13 * y + 1.7 * t + 2 * k), y) for y in np.linspace(y0, y0 - 13, 9)], 1.5 + 2 * q, "silver", a, cap=True)

    # -------------------------------- a doorbell
    def doorbell(self):
        v, t, T = self.v, self.t, self.seconds
        ring = .24 * T
        again = ring + 1.9
        open_ = step(t, .50 * T, .50 * T + 1.8)
        wall, wood = v.pal.mix("background", "main", .22), v.pal.mix("accent", "background", .30)
        warm = v.pal.mix("accent", (1, .92, .74), .62)
        v.path(box(0, 0, 340, 262), 1, "steel", self.a, closed=True, fill=wall, fill_a=self.a)
        for y in range(-122, 131, 18):                       # bricks
            v.lines([((-170, y), (170, y))], .4, "steel", .35 * self.a)
            v.lines([((x + 15 * ((y // 18) % 2), y), (x + 15 * ((y // 18) % 2), y + 18)) for x in range(-165, 151, 30) if y < 128], .4, "steel", .35 * self.a)
        x, w, top, low = -46, 92, -78, 128
        v.path(box(x, 24, w + 14, 212), 1, "light", self.a, closed=True, fill=v.pal.mix("background", "silver", .5), fill_a=self.a)
        v.path(box(x, 25, w, low - top), 0, "main", 1, closed=True, fill=v.pal.mix("background", warm, .10 + .80 * open_), fill_a=self.a)
        if open_ > .02:                                      # who opens
            wave = 5 * math.sin(7 * t) * step(t, .62 * T, .66 * T)
            come = 14 * (1 - open_)
            person(v, x + 3 + come, low - 2, 132, "main", self.who(0), ((-13, -58), (27, -118 + wave)), look=1, a=open_)
            person(v, x + 30 + come, low - 2, 78, "accent", self.who(0, 2, "child"), ((-12, -30), (12, -60 - wave)), look=1, child=True, a=open_)
        far = math.cos(1.25 * open_)                         # the leaf turns on its left hinges, towards the inside
        x0, x1 = x - w / 2, x - w / 2 + w * far
        d = 16 * math.sin(1.25 * open_)
        v.path([(x0, top), (x1, top + d), (x1, low - d * .35), (x0, low)], 1, "accent", self.a, closed=True, fill=wood, fill_a=self.a)
        for a0, a1 in ((.10, .44), (.52, .92)):
            for b0, b1 in ((.12, .45), (.55, .88)):
                P = lambda b, a: (x0 + (x1 - x0) * b, top + d * b + (low - top - 1.35 * d * b) * a)
                v.path([P(b0, a0), P(b1, a0), P(b1, a1), P(b0, a1)], .8, v.pal.mix("accent", "text", .3), .8 * self.a, closed=True)
        v.dot(x0 + (x1 - x0) * .92, 34, 3.4, "light", self.a)
        lamp = .4 + .6 * step(t, ring + .4, ring + 1)
        v.path(box(22, -104, 11, 17, 3), 1, "steel", self.a, closed=True, fill=warm, fill_a=lamp * self.a)
        v.glow(22, -104, 44, .5 * lamp * self.a)
        # the button, and the finger of the visitor
        bx, by = 34, 12
        push = window(t, ring - .15, ring, ring + .45, ring + .6) + window(t, again - .15, again, again + .45, again + .6)
        v.path(box(bx, by, 15, 30, 4), 1, "steel", self.a, closed=True, fill="background", fill_a=self.a)
        v.dot(bx, by + 5, 5.0 - .8 * push, v.pal.mix("light", "accent", push), self.a)
        v.path(arc(bx, by + 5, 6.4), 1, "accent", self.a * (.5 + .5 * push), closed=True)
        come = step(t, .06 * T, ring - .9)
        px = 230 - 122 * come
        reach = window(t, ring - .8, ring - .2, again + .7, again + 1.5)
        hand = (-22 + (bx + 4 - px + 22) * reach + 3 * (1 - push) * reach, -56 + (by + 5 - 128 + 56) * reach)
        person(v, px, 128, 140, "light", self.who(1), (hand, (20, -66)), look=-1, night=True, walk=6.5 * t if 0 < come < 1 else 0, a=self.a)
        v.path(box(px + 18, 128 - 66, 34, 26, 1), 1, "accent", self.a, closed=True, fill=v.pal.mix("accent", (.75, .55, .35), .6), fill_a=self.a)
        v.lines([((px + 18, 49), (px + 18, 75))], 2, "text", .5 * self.a)
        # ding, dong: two sounding tubes above the door, each with its own waves
        for k, when in enumerate((ring, ring + .55, again, again + .55)):
            j, s = k % 2, t - when
            if s > 0:
                e = math.exp(-s / .7)
                cx, cy = -66 + 40 * j, -104
                if e > .02:
                    v.spark(cx, cy, e, 1.7, "accent" if j == 0 else "light")
                for q in range(3):
                    rr = 12 + 95 * (s - .13 * q)
                    if s > .13 * q and rr < 170:
                        v.path(arc(cx, cy, rr), 1.3, "accent" if j == 0 else "light", .75 * (1 - rr / 170) ** 1.5, closed=True)
        for j in range(2):
            last = max((t - w for w in (ring + .55 * j, again + .55 * j) if t > w), default=9)
            sway = 2.5 * math.exp(-last / .8) * math.sin(24 * last)
            v.path([(-66 + 40 * j + sway * .3, -120), (-66 + 40 * j + sway, -92 + 4 * j)], 6, "silver", self.a, cap=True)
        if open_ > .1:                                       # the light of the home falls out
            v.glow(x + 12, 96, 60, .2 * open_)
            v.spark(x + 8, -60 + 30 * open_, .7 * open_, 1.2)

    # -------------------------------- a phone call
    def phone_call(self):
        v, t, T = self.v, self.t, self.seconds
        dial, calls, answer = .10 * T, .20 * T, .46 * T
        way = [(-128, 2), (-84, -74), (0, -124), (84, -74), (128, 2)]            # phone, mast, high above, mast, phone
        ground = 124
        v.path([(x, ground - 9 * math.sin(math.pi * (x + 185) / 370)) for x in range(-185, 186, 10)], 1.2, "steel", self.a)
        for x in (-84, 84):                                  # the masts
            v.lines([((x - 12, 118), (x, -70)), ((x + 12, 118), (x, -70))], 1.3, "silver", self.a)
            v.lines([((x + (-1) ** k * 12 * (1 - k / 9), 118 - 21 * k), (x - (-1) ** k * 12 * (1 - (k + 1) / 9), 118 - 21 * (k + 1))) for k in range(9)], .7, "silver", .8 * self.a)
            v.dot(x, -74, 2.6, "accent", self.a)
        curve = [tuple(np.array(way[1]) * (1 - q) ** 2 + 2 * q * (1 - q) * np.array((0, -168)) + q * q * np.array(way[3])) for q in np.linspace(0, 1, 40)]
        v.path(curve, .6, "steel", .8 * self.a, dash=(3, 4))

        def along(q):
            """0 .. 1 from one phone to the other"""
            q = min(1, max(0, q))
            if q < .2 or q > .8:
                a, b, f = (way[0], way[1], q / .2) if q < .2 else (way[3], way[4], (q - .8) / .2)
                return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            return curve[round((q - .2) / .6 * 39)]
        talking = step(t, answer, answer + .6)
        ringing = window(t, calls + 1.0, calls + 1.2, answer - .1, answer)
        pulse = ringing * (math.sin(TAU * .5 * (t - calls - 1.0)) > 0)           # 1 s it rings, 1 s it is silent
        if t > calls:                                        # signals: first one way, then both, as one or the other speaks
            for k in range(5):
                q = ((t - calls) * .5 + k / 5) % 1
                if (t - calls) * .5 + k / 5 > q or k == 0:
                    v.spark(*along(q), (.9 if t < answer else .8 * (math.sin(.9 * (t - answer)) > -.3)) * math.sin(math.pi * q) ** .3, .8, "accent")
                if t > answer + 1:
                    v.spark(*along(1 - q), .8 * (math.sin(.9 * (t - answer)) < .3) * math.sin(math.pi * q) ** .3, .8, "light")
        for side in (-1, 1):
            speaks = step(math.sin(.9 * (t - answer)) * -side, -.2, .3) * talking
            up = 1.0 if side < 0 else step(t, answer - .5, answer + .3)          # the phone goes to the ear when it is answered
            if side < 0:
                up = step(t, dial + 1.0, calls + .8)
            x, y = side * 146, 118 + (1.2 * math.sin(6 * t) * speaks)
            shake = 1.6 * math.sin(55 * t) * pulse * (side > 0)
            low, ear = (-side * 24, -78), (-side * 15.5, -124)
            hand = tuple(a + (b - a) * up for a, b in zip(low, ear))
            hands = (hand, (13, -62)) if side > 0 else ((-13, -62), hand)
            person(v, x, y, 138, "light" if side > 0 else "accent", self.who(2 if side > 0 else 3), hands, look=-side, a=self.a, night=True)
            hx, hy = x + hand[0] + shake, y + hand[1] - 4
            tilt = .15 * side * up
            c, s = math.cos(tilt), math.sin(tilt)
            v.path([(hx + c * p - s * q, hy + s * p + c * q) for p, q in box(0, 0, 9, 18, 1.5)], .8, "steel", self.a, closed=True, fill="background", fill_a=self.a)
            v.path([(hx + c * p - s * q, hy + s * p + c * q) for p, q in box(0, 0, 6.5, 14)], 0, "main", 1, closed=True, fill="light" if side < 0 or t > calls + 1 else "steel", fill_a=self.a)
            if side > 0 and pulse:
                v.spark(hx, hy, .9, 1.4)
                for k in range(3):
                    v.path(arc(hx, hy, 14 + 7 * k + 3 * math.sin(20 * t), -.7, .7), 1.3, "accent", .8 - .2 * k)
                    v.path(arc(hx, hy, 14 + 7 * k + 3 * math.sin(20 * t), math.pi - .7, math.pi + .7), 1.3, "accent", .8 - .2 * k)
            if speaks > .02:                                 # the voice as a wave, at the mouth
                mx = x - side * 26
                line = [(mx - side * (3 + 1.1 * k), y - 112 + (3 + 5 * abs(math.sin(2.3 * t))) * math.sin(math.pi * k / 26) * math.sin(.9 * k - 14 * t)) for k in range(27)]
                v.path(line, 1.4, "light" if side > 0 else "accent", speaks)
            v.path(arc(x, 121, 24, 0, TAU, .16), .6, "steel", .7 * self.a, closed=True)

    # -------------------------------- cars that drive themselves
    def self_driving(self):
        v, t, T = self.v, self.t, self.seconds
        places, speeds, acc = traffic(round(T, 1))
        n = min(len(places) - 1, max(0, int((t + 3) / TICK)))
        M = 6.0                                              # units for one metre
        road = v.pal.mix("background", "steel", .30)
        v.rects([(-188, -30, 376, 60)], road, self.a)
        v.lines([((-188, y), (188, y)) for y in (-30, 30)], 1.2, "silver", self.a)
        v.lines([((x, 0), (x + 11, 0)) for x in range(-188, 188, 22) if abs(x + 5 - CROSS * M) > 24], 1.1, "text", .55 * self.a)
        v.rects([(CROSS * M - 12, y, 24, 5) for y in range(-28, 28, 9)], "text", .6 * self.a)
        r = Rng(self.seed)
        for side in (-1, 1):                                 # roofs and trees, seen from above
            x = -186.0
            while x < 180:
                w, h = r.uniform(34, 60), r.uniform(34, 62)
                if abs(x + w / 2 - CROSS * M) > 40:
                    y = side * (62 + h / 2)
                    v.path(box(x + w / 2, y, w - 5, h), 1, "steel", self.a, closed=True, fill=v.pal.mix("background", "main", .28 + .12 * r.uniform(-1, 1)), fill_a=self.a)
                    v.lines([((x + 2.5, y), (x + w - 2.5, y))], .8, "light", .5 * self.a)
                else:
                    for k in range(3):
                        v.dot(x + 14 + 13 * k, side * (74 + 15 * (k % 2)), 9 + 2 * math.sin(1.1 * t + k), v.pal.mix("light", "background", .4), .9 * self.a)
                x += w
        py = walker(T, t)
        people = [(CROSS + .5 * k, max(-5.2 - .5 * k, py - 1.0 * k)) for k in range(2)]         # an adult and a child
        cars = []
        for lane, way in ((0, 1), (1, -1)):
            for k in range(CARS):
                cars.append(((places[n, lane, k] - RING / 2) * way, 2.5 * way, way, speeds[n, lane, k], acc[n, lane, k]))
        scene = [(x + d, y, 1.0) for x, y, *_ in cars for d in (-1.4, 0, 1.4)] + [(x, y, .45) for x, y in people]
        for j, (x, y, way, s, a) in enumerate(cars):         # what each car sees around it: rays, and where they meet something
            here = self.a * (1 - step(abs(x), 26.5, 29))     # they come and go at the ends of the road
            if here <= 0:
                continue
            fan, hits, seen = [], [], 0.0
            for w in np.linspace(-1.15, 1.15, 30):
                dx, dy, far = way * math.cos(w), math.sin(w), 15.0
                x0, y0, what = x + 2.2 * way, y, -1
                if abs(dy) > .05:                            # the houses at both sides
                    far = min(far, (10.2 - y * math.copysign(1, dy)) / abs(dy))
                for m, (qx, qy, rad) in enumerate(scene):
                    if m // 3 == j and m < 3 * len(cars):
                        continue
                    along = (qx - x0) * dx + (qy - y0) * dy
                    off = (qx - x0) ** 2 + (qy - y0) ** 2 - along * along
                    if along > 0 and off < rad * rad and along - math.sqrt(rad * rad - off) < far:
                        far, what = along - math.sqrt(rad * rad - off), m
                fan.append((M * (x0 + dx * far), M * (y0 + dy * far)))
                if what >= 0:
                    hits.append(fan[-1])
                    seen = max(seen, what >= 3 * len(cars))
            v.path([(M * (x + 2.2 * way), M * y)] + fan, 0, "main", 1, closed=True, fill="accent" if seen else "light", fill_a=.10 * here)
            sweep = int((t * 2.2 + .3 * j) % 1 * 30)
            v.path([(M * (x + 2.2 * way), M * y), fan[sweep]], .6, "accent" if seen else "light", .6 * here)
            v.dots(hits, 1.3, "accent", .95 * here)
            left = s * s / (2 * 2.2) + 2                     # as far as it needs to stop
            v.path([(M * (x + way * 2.4), M * y), (M * (x + way * (2.4 + left)), M * y)], 1.4, "accent" if seen else "light", .5 * here, dash=(4, 3))
        for j, (x, y, way, s, a) in enumerate(cars):
            here = self.a * (1 - step(abs(x), 26.5, 29))
            if here <= 0:
                continue
            X, Y = M * x, M * y
            v.path(box(X, Y, LONG * M, 1.85 * M, 3.4), .8, "text", here, closed=True, fill=("main", "accent", "light", "silver", "main")[j % 5], fill_a=here)
            v.path(box(X - way * 1.5, Y, 14, 8.6, 2), 0, "main", 1, closed=True, fill=v.pal.mix("background", "steel", .2), fill_a=.9 * here)
            v.dot(X - way * 1.5, Y, 2.0, "light", here)    # the eye on the roof
            brake = step(-a, .4, 1.6) if s > .15 else .5
            for q in (-3.6, 3.6):
                v.dot(X - way * 13, Y + q, 1.5, (1, .15, .1), here * brake)
                v.dot(X + way * 13, Y + q, 1.2, (1, 1, .85), here)
            if brake > .5 and s > .15:
                v.glow(X - way * 14, Y, 12, brake * .8 * here, "accent")
        for k, (x, y) in enumerate(people):                  # from above: shoulders and head
            X, Y, s = M * x + 6 * k, M * y, math.sin(9 * t + k) * (-5.1 < py < 5.1)
            q = 1 - .3 * k
            for d in (-1, 1):
                v.dot(X + d * 2.2 * q, Y + d * s * 2.6, 1.6 * q, "text", self.a)
            v.path(arc(X, Y, 5.6 * q, 0, TAU, .55), 0, "main", 1, closed=True, fill="accent" if k == 0 else "light", fill_a=self.a)
            v.dot(X, Y, 2.7 * q, v.pal.mix(self.who(4, 2 * k, ("adult", "child")[k]).hair, "steel", .25), self.a)
        safe = window(t, .36 * T - 1, .36 * T, .36 * T + 7.6, .36 * T + 8.6)
        v.spark(M * people[0][0], M * py - 9, .8 * safe, 1.0)
        v.path(arc(M * people[0][0] + 3, M * py - 1, 13 + math.sin(4 * t)), 1.0, "accent", .8 * safe, closed=True)

    # -------------------------------- satellites
    def satellites(self):
        from world import Earth, unit
        v, t, T = self.v, self.t, self.seconds
        now = 900.0 * t                                      # one second is a quarter of an hour
        out = step(t, .22 * T, .78 * T)
        far = KINDS["still"][0]
        scale = math.exp(math.log(92 / EARTH) * (1 - out) + math.log(166 / far) * out)           # units for one metre: first near, then all of it
        lat = math.radians(24)
        eye, side = np.array([math.cos(lat), 0, math.sin(lat)]), np.array([0.0, 1.0, 0.0])
        up = np.cross(eye, side)
        lon = 20 - 360 * now / DAY                           # the Earth turns under it
        e = unit(lon, 24)
        s2 = np.array([-math.sin(math.radians(lon)), math.cos(math.radians(lon)), 0.0])
        R = EARTH * scale
        some = []
        for k in range(66):                                  # low: a net close to the Earth
            some.append(("low", orbit(*KINDS["low"], TAU * (k % 11) / 11, TAU * (k // 11) / 6 + .29 * (k % 11), now), k))
        for k in range(24):                                  # for navigation: six planes, four in each
            some.append(("middle", orbit(*KINDS["middle"], TAU * (k % 6) / 6, TAU * (k // 6) / 4 + .5 * (k % 6), now), k))
        for k in range(4):                                   # they turn with the Earth
            some.append(("still", orbit(*KINDS["still"], 0, TAU * k / 4 + .5, now), k))
        at = lambda q: (scale * float(q @ side), -scale * float(q @ up), float(q @ eye))
        show = dict(low=step(t, .8, 2.4) * (1 - .55 * out), middle=step(t, .30 * T, .46 * T), still=step(t, .52 * T, .66 * T))

        def ways(front):
            for kind, col, planes in (("low", "steel", 11), ("middle", "main", 6), ("still", "accent", 1)):
                radius, tilt = KINDS[kind]
                for p in range(planes):
                    line, run = [orbit(radius, tilt, TAU * p / planes, w, 0) for w in np.linspace(0, TAU, 97)], []
                    for q in line + [None]:
                        if q is not None and (q @ eye > 0) == front:
                            run.append(at(q)[:2])
                        elif run:
                            v.path(run, .5 if kind != "still" else 1.0, col, (.55 if front else .3) * show[kind] * self.a)
                            run = []

        def bodies(front):
            for kind, q, k in some:
                x, y, z = at(q)
                if (z > 0) != front or not front and math.hypot(x, y) < R or abs(x) > 184 or abs(y) > 150:
                    continue
                a = show[kind] * self.a * (1 if front else .6)
                if kind == "low":
                    v.dot(x, y, 1.5 - .5 * out, "text", a)
                    if k % 11 == 0:
                        v.spark(x, y, .8 * a, .7, "light")
                else:
                    v.lines([((x - 5, y), (x + 5, y))], 2.4 if kind == "still" else 1.6, "light", a)           # its wings
                    v.dot(x, y, 1.9 if kind == "still" else 1.4, "text", a)
                    if kind == "still" or k % 6 == 0:
                        v.spark(x, y, .85 * a, 1.0 if kind == "still" else .8, "accent" if kind == "still" else "main")
        ways(False)
        bodies(False)
        c, clear = v.c, None
        Earth.globe(SimpleNamespace(clouds=True), v, R, e, s2, np.cross(e, s2), unit(lon - 48, 8), 6, now / 60)
        for kind, q, k in some:                              # one that stands still over its place, and speaks with it
            if kind == "still" and q @ eye > 0 and show[kind] > 0:
                x, y, _ = at(q)
                gx, gy, _ = at(q / np.linalg.norm(q) * EARTH)
                v.path([(gx, gy), (x, y)], .7, "accent", .5 * show[kind], dash=(3, 3))
                f = (.7 * t + k / 4) % 1
                v.dot(gx + (x - gx) * f, gy + (y - gy) * f, 1.4, "accent", show[kind])
        ways(True)
        bodies(True)
        if self.names:
            for k, (kind, name) in enumerate((("low", "550 km: around in {:.1f} h"), ("middle", "20 200 km, navigation: {:.0f} h"), ("still", "35 786 km: {:.0f} h, as the Earth turns"))):
                v.words(-176, 116 + 13 * k, name.format(period(KINDS[kind][0]) / 3600), 8.5, ("silver", "light", "accent")[k], (step(t, 1, 2.4) if k == 0 else show[kind]), halo=True)

    # -------------------------------- homes
    def homes(self):
        v, t, T = self.v, self.t, self.seconds
        wall, warm = v.pal.mix("background", "main", .30), v.pal.mix("accent", (1, .93, .78), .72)
        v.path([(-172, -92), (0, -146), (172, -92)], 1, "steel", self.a, closed=True, fill=v.pal.mix("background", "accent", .35), fill_a=self.a)
        v.path(box(0, 24, 332, 232), 1, "steel", self.a, closed=True, fill=wall, fill_a=self.a)
        v.path([(-186, 141), (186, 141)], 2, "steel", self.a)
        order = [4, 0, 8, 2, 6, 5, 3, 1, 7]
        v.tick(max(0.0, (t - 1.0) / (.055 * T) + 1) if t < 1 + 9 * .055 * T else 9.5, 0, 0, "marimba", height=.2 + .6 * ((t * .37) % 1))
        rooms = [self.dinner, self.bedtime, self.cooking, self.far_call, self.piano, self.dancing, self.homework, self.sofa, self.plants]
        for k, room in enumerate(rooms):
            on = 1.0 + order.index(k) * .055 * T
            lit = step(t, on, on + .5)
            x, y = -108 + 108 * (k % 3), -52 + 74 * (k // 3)
            w, h = 98, 64
            tone = v.pal.mix(warm, ("accent", "light", "main")[k % 3], .12 + .05 * (k % 2))
            v.path(box(x, y, w + 5, h + 5), 0, "main", 1, closed=True, fill=v.pal.mix("background", "silver", .55), fill_a=self.a)
            v.path(box(x, y, w, h), 0, "main", 1, closed=True, fill=v.pal.mix(v.pal.mix("background", (.05, .07, .15), .5), tone, .92 * lit), fill_a=self.a)
            if lit > .3:
                c = v.c
                c.save()
                c.rectangle(*v.p(x - w / 2, y - h / 2), w * v.z, h * v.z)
                c.clip()
                self.b = (lit - .3) / .7
                v.rects([(x - w / 2, y + h / 2 - 6, w, 6)], v.pal.mix(tone, (.35, .2, .1), .5), self.b)
                room(x, y + h / 2 - 5)
                c.restore()
            v.spark(x + 30 * math.sin(k * 2.4), y - h / 2 + 7, lit * (.35 + .65 * math.exp(-max(0, t - on - .3) / .8)), .9, ("accent", "light", "main")[k % 3])

    WOOD, INK = (.42, .26, .15), (.13, .12, .16)

    def dinner(self, x, y):
        v, t, a = self.v, self.t, self.b
        for k, (d, h, coat) in enumerate(((-33, 50, "main"), (-13, 38, "light"), (12, 40, "accent"), (33, 52, "main"))):
            eat = max(0, math.sin(1.3 * t + 1.9 * k)) ** 2
            person(v, x + d, y - 13, h * 1.15, v.pal.mix(coat, (0, 0, 0), .15), self.who(0, k, "child" if k in (1, 2) else "adult"), ((-8, -10), (6, -10 - 11 * eat)), sit=True, look=1 if d < 0 else -1, child=k in (1, 2), a=a)
        v.rects([(x - 42, y - 16, 84, 4)], self.WOOD, a)
        v.lines([((x + d, y - 12), (x + d, y)) for d in (-36, 36)], 2, self.WOOD, a)
        v.path(arc(x, y - 18, 8, math.pi, TAU, .6), 0, "main", 1, closed=True, fill="text" if v.pal.dark else "steel", fill_a=a)
        for k in range(3):
            v.path([(x - 4 + 4 * k + 1.5 * math.sin(.5 * q + 2.5 * t + k), y - 25 - q) for q in range(0, 12, 2)], .8, self.INK, .35 * a)

    def bedtime(self, x, y):
        v, t, a = self.v, self.t, self.b
        person(v, x + 24, y - 10, 58, v.pal.mix("accent", (0, 0, 0), .2), self.who(1), ((-17, -13), (-6, -12)), sit=True, look=-1, a=a)
        v.path(box(x - 14, y - 7, 62, 12, 3), 0, "main", 1, closed=True, fill=self.WOOD, fill_a=a)
        child = self.who(1, 2, "child")
        v.dot(x - 34, y - 18, 5.4, child.hair, a)
        v.dot(x - 33, y - 17.4, 4.6, child.skin, a)
        breath = .8 * math.sin(1.6 * t)
        v.path([(x - 28, y - 9), (x - 25, y - 17 - breath), (x - 5, y - 18 - breath), (x + 15, y - 13), (x + 16, y - 6), (x - 28, y - 6)], 0, "main", 1, closed=True, fill="main", fill_a=a)
        v.path([(x + 1, y - 25), (x + 8, y - 22), (x + 15, y - 25), (x + 15, y - 34), (x + 8, y - 31), (x + 1, y - 34)], .8, self.INK, a, closed=True, fill="text" if v.pal.dark else "background", fill_a=a)

    def cooking(self, x, y):
        v, t, a = self.v, self.t, self.b
        stir = 4 * math.sin(4 * t)
        person(v, x - 22, y, 56, v.pal.mix("light", (0, 0, 0), .2), self.who(2, 0, "old"), ((-8, -28), (22 + stir, -30)), look=1, a=a)
        person(v, x + 34, y, 38, "accent", self.who(2, 2, "child"), ((-14, -24), (9, -16)), look=-1, child=True, a=a)
        v.rects([(x - 12, y - 20, 34, 20)], v.pal.mix("steel", (0, 0, 0), .2), a)
        v.rects([(x - 5, y - 29, 18, 9)], self.INK, a)
        v.path([(x + stir, y - 32), (x + 4, y - 24)], 1.4, self.WOOD, a)
        for k in range(4):
            q = (t * .5 + k / 4) % 1
            v.dot(x + 4 + 5 * math.sin(3 * q + 2 * k), y - 30 - 22 * q, 2 + 3.5 * q, (1, 1, 1), .4 * (1 - q) * a)

    def far_call(self, x, y):
        v, t, a = self.v, self.t, self.b
        v.path(box(x + 14, y - 36, 38, 27, 2), 0, "main", 1, closed=True, fill=self.INK, fill_a=a)
        v.path(box(x + 14, y - 36, 34, 23), 0, "main", 1, closed=True, fill=v.pal.mix("light", (1, 1, 1), .3), fill_a=a)
        person(v, x + 14, y - 24.6, 40, "accent", self.who(3, 4, "old"), (), sit=True, look=-1, a=a)               # the grandmother, far away
        v.rects([(x - 2, y - 17, 34, 3), (x + 13, y - 22, 2, 5)], self.WOOD, a)
        wave = 5 * math.sin(8 * t)
        person(v, x - 30, y, 36, "main", self.who(3, 2, "child"), ((-9, -14), (9 + wave * .3, -36 - .3 * wave)), look=1, child=True, a=a)
        person(v, x - 14, y, 46, v.pal.mix("accent", (0, 0, 0), .3), self.who(3), ((-6, -20), (8, -22)), look=1, a=a)

    def piano(self, x, y):
        v, t, a = self.v, self.t, self.b
        v.path(box(x + 22, y - 20, 34, 40, 2), 0, "main", 1, closed=True, fill=self.INK, fill_a=a)
        v.rects([(x - 3, y - 21, 10, 4)], (1, 1, 1), a)
        v.rects([(x - 26, y - 10, 16, 3), (x - 25, y - 8, 2, 8), (x - 13, y - 8, 2, 8)], self.WOOD, a)
        person(v, x - 18, y - 11, 58, "accent", self.who(4), ((14, -11 - 2 * max(0, math.sin(9 * t))), (17, -11 - 2 * max(0, math.sin(9 * t + 2)))), sit=True, look=1, a=a)
        for k in range(3):
            q = (t * .3 + k / 3) % 1
            nx, ny = x + 6 + 26 * q + 5 * math.sin(4 * q + k), y - 38 - 18 * q
            v.dot(nx, ny, 1.9, "main", (1 - q) * a)
            v.lines([((nx + 1.7, ny), (nx + 1.7, ny - 7))], .9, "main", (1 - q) * a)

    def dancing(self, x, y):
        v, t, a = self.v, self.t, self.b
        s, jump = math.sin(2.6 * t), 3 * abs(math.sin(5.2 * t))
        person(v, x - 13 + 3 * s, y, 58, v.pal.mix("main", (0, 0, 0), .1), self.who(5), ((-14, -44 + 6 * s), (14, -34)), look=1, a=a, walk=5.2 * t)
        person(v, x + 13 + 3 * s, y - jump, 36, "accent", self.who(5, 2, "child"), ((-12, -34 + jump), (13, -34 - 5 * s)), look=-1, child=True, a=a, walk=5.2 * t + 1)

    def homework(self, x, y):
        v, t, a = self.v, self.t, self.b
        person(v, x - 6, y - 12, 48, "light", self.who(6, 2, "child"), ((-6, -9), (9 + 2 * math.sin(6 * t), -9)), sit=True, look=1, child=True, a=a)
        person(v, x + 24, y, 57, v.pal.mix("main", (0, 0, 0), .2), self.who(6), ((-16, -24), (8, -26)), look=-1, a=a)
        v.rects([(x - 30, y - 16, 46, 3), (x - 28, y - 14, 2, 14), (x + 12, y - 14, 2, 14)], self.WOOD, a)
        v.path([(x - 22, y - 17), (x - 24, y - 29), (x - 16, y - 33)], 1.4, self.INK, a)
        v.glow(x - 14, y - 30, 14, .8 * a)

    def sofa(self, x, y):
        v, t, a = self.v, self.t, self.b
        c = v.pal.mix("main", (0, 0, 0), .25)
        v.path(box(x, y - 20, 68, 24, 6), 0, "main", 1, closed=True, fill=c, fill_a=a)
        person(v, x - 13, y - 10, 58, "accent", self.who(7, 0, "old"), ((-9, -6), (12, -8)), sit=True, look=1, a=a)
        person(v, x + 11, y - 10, 55, "light", self.who(7, 1, "old"), ((-11, -8), (9, -6)), sit=True, look=-1, a=a)
        v.path(box(x, y - 6, 72, 11, 4), 0, "main", 1, closed=True, fill=v.pal.mix(c, (1, 1, 1), .12), fill_a=a)
        tail = 2.5 * math.sin(1.7 * t)                       # the cat
        v.path([(x + 36, y - 3), (x + 42, y - 7 + tail), (x + 45, y - 14 + tail)], 1.8, self.INK, a, cap=True)
        v.path(arc(x + 34, y - 6, 6), 0, "main", 1, closed=True, fill=self.INK, fill_a=a)
        v.path([(x + 25, y - 10), (x + 25, y - 18), (x + 28, y - 15), (x + 31, y - 18), (x + 31, y - 10)], 0, "main", 1, closed=True, fill=self.INK, fill_a=a)

    def plants(self, x, y):
        v, t, a = self.v, self.t, self.b
        for k in range(3):
            px = x + 6 + 15 * k
            v.path([(px - 5, y - 10), (px + 5, y - 10), (px + 4, y), (px - 4, y)], 0, "main", 1, closed=True, fill="accent", fill_a=a)
            for q in range(5):
                w = -math.pi / 2 + (q - 2) * .42 + .05 * math.sin(1.4 * t + q + k)
                v.path([(px, y - 10), (px + 9 * math.cos(w), y - 10 + 9 * math.sin(w)), (px + (17 + 3 * k) * math.cos(w), y - 8 + (17 + 3 * k) * math.sin(w))], 2.2, (.20, .45, .25), a, cap=True)
        person(v, x - 24, y, 58, v.pal.mix("light", (0, 0, 0), .15), self.who(8), ((-8, -26), (18, -32)), look=1, a=a)
        v.path(box(x - 4, y - 33, 9, 7, 2), 0, "main", 1, closed=True, fill="main", fill_a=a)
        for k in range(5):
            q = (t * 1.6 + k / 5) % 1
            v.dot(x + 2 + 7 * q, y - 34 + 20 * q * q, .9, (.35, .55, .9), a)


def test():
    assert abs(period(KINDS["low"][0]) / 60 - 95.6) < .5 and abs(period(KINDS["middle"][0]) / 3600 - 11.97) < .1       # minutes; hours
    assert abs(KINDS["still"][0] - EARTH - 3.5786e7) < 5e3 and abs(period(KINDS["still"][0]) - DAY) < 1
    q = orbit(*KINDS["still"], 0, .5, 0.0), orbit(*KINDS["still"], 0, .5, DAY / 4)
    assert abs(math.degrees(math.acos(q[0] @ q[1] / np.linalg.norm(q[0]) ** 2)) - 90) < 1e-6
    for T in (8.0, 12.0, 16.0, 21.3, 30.0):
        x, s, a = traffic(T)
        gap = (np.roll(x, -1, 2) - x) % RING - LONG
        assert gap.min() > .8, (T, gap.min())
        stood = 0
        for n in range(len(x)):
            y = walker(T, n * TICK - 3)
            for lane in range(2):                            # nobody is hit: while they are in a lane, no car is on the crossing
                if abs(y - (2.5 if lane == 0 else -2.5)) < 1.9:
                    d = abs((x[n, lane] - CROSS_AT[lane, 0] + RING / 2) % RING - RING / 2)
                    assert d.min() > LONG / 2 + 1, (T, n * TICK - 3, lane, d.min())
            stood = max(stood, (s[n] < .3).sum())
        assert stood >= 2, "nobody had to stop"
    print("modern all right")


if __name__ == "__main__":
    test()
