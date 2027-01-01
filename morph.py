"""The picture "morph": a cloud of points that becomes one shape after another, as the narrator speaks of them.

Millions of looks come from the parts: a shape (forms.py, automata.py, symbols.py), how it is made of points, how one becomes the next, how it
moves, its material, how the colors lie on it, and an ornament behind it. The parts are drawn from the film's title and the scene, so every
film has its own, and the same film always the same.
"""
import math
import zlib

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree

import automata
import symbols
from forms import TAU, Form, many, normal, solid
from pictures import Picture
from rng import Rng
from stage import pink, step, window

COUNT, HALO, SCALE = 1000, 420, 128          # points of the shape, of the ornament; units of the picture for 1
CHANGE, GATHER, FALL = 3.0, 2.6, 7.0                    # s from one shape to the next; until the first has gathered; into a black hole
WAYS = ["wind", "pile", "flow", "whirl", "contour", "burst", "rain", "swallow"]
MOTIONS = ["breathe", "turn", "sway", "twist", "wave", "pulse", "swim", "tilt", "stretch", "still"]
MATTERS = ["dust", "stars", "threads", "bricks", "rings", "needles", "streaks", "shards", "crosses", "pearls"]
SHADES = ["height", "far", "around", "along", "cloudy", "near"]
MADE = ["plain", "plain", "plain", "circles", "contours", "ornament"]


def cloudy(p, seed):
    """Smooth 1/f noise at places, about -1 .. 1"""
    out = 0
    for k in range(4):
        w = 1.7 * 2 ** k
        out = out + np.sin(w * p[:, 0] + seed * (k + 1) + 1.3 * np.sin(w * p[:, 1] + 2 * seed)) * np.cos(w * p[:, 1] - seed * k + .7) / 2 ** (k / 2)
    return out / 1.7


class Morph(Picture):
    """A cloud of points that turns from one shape into the next: symbols, fractals, attractors, bodies, nature, physics, automata, any sign"""
    about = ("nearly everything that has no diagram: moods, ideas, change, time, speed, growth; best with 2 to 4 shapes, each named by words that are spoken in this scene, in that order. "
             "A shape is an idea (time, speed, efficiency, duration, lasting, creative destruction, ai friend, exponential change, memory, knowledge, connection, nature, water, space, energy, danger, money, body, sound, chaos, order, journey, light, disappearance), "
             "a thing (hourglass, snail, rocket, owl, volcano, handshake ...) or a form (galaxy, julia, fern, lorenz, whirls, double_pendulum, forest, corals, decompress ...)")
    options = dict(shapes=["time"], way="", motion="", matter="")
    least = dict(shapes=(1, 6))
    anchor = (0, 0)
    said, weather = "shapes", None
    seconds, cues, title = 16.0, None, ""

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        for k, some in (("way", WAYS), ("motion", MOTIONS), ("matter", MATTERS)):
            if not out and given.get(k) and given[k] not in some:
                out.append(f"morph: '{k}' is empty or one of {', '.join(some)}")
        return out

    def make(self, r):
        self.ready = None

    def prepare(self):
        """Made when it is first drawn: a piece of a film needs only its own scenes"""
        self.ready = True
        r = self.r = Rng(zlib.crc32(f"{self.title}|{self.r.s[0]}|{'|'.join(self.shapes)}".encode()))
        one = lambda some: some[r.below(len(some))]
        self.way_, self.motion_, self.matter_ = self.way, self.motion or one(MOTIONS), self.matter or one(MATTERS)
        self.shade, self.seed, self.sign = one(SHADES), r.uniform(0, 9), 1 if r.below(2) else -1
        self.amount, self.beat, self.size = r.uniform(.6, 1.3), r.uniform(.7, 1.3), r.uniform(.8, 1.25)
        self.what, self.shape, self.how = [], [], []
        for s in self.shapes:
            w = symbols.find(s, r, self.what)
            idea = s.lower().strip() in symbols.IDEAS        # an idea may be an ornament; a thing that is named stays large and plain to see
            made, f = one(MADE if idea else ["plain", "plain", "plain", "circles", "contours"]) if w[0] != "form" else "plain", None
            if made == "circles":
                f = symbols.circles(w, r, COUNT)
            elif made == "contours":
                f = symbols.contours(w, r, COUNT)
            elif made == "ornament":
                made = one([k for k in symbols.ORNAMENTS if k != "frieze"])
                f = symbols.ornament(w, made, r, COUNT)
            if f is None:
                made, f = "plain", symbols.figure(w, r, COUNT)
            self.what.append(w)
            self.shape.append(f)
            self.how.append(made)
        k = len(self.shape)
        self.hole = [w == ("form", "black_hole") for w in self.what]
        self.stiff = [w == ("drawn", "pin") for w in self.what]
        some = [w for w in WAYS if w != "swallow"]           # what comes to a black hole falls into it
        self.ways = ["swallow" if j + 1 < k and self.hole[j + 1] and not self.hole[j] and self.way_ in ("", "swallow") else self.way_ if self.way_ not in ("", "swallow") else one(some) for j in range(k)]
        self.long = [FALL if w == "swallow" else CHANGE for w in self.ways]
        room = (self.seconds - GATHER - .8 * k) / max(1e-6, sum(self.long[:k - 1]))
        self.long = [x * min(1, max(.45, room)) for x in self.long]
        at = self.cues or [None] * (k - 1)
        even = [GATHER + (self.seconds - GATHER) * j / k for j in range(1, k)]
        self.change = []
        for j in range(k - 1):                               # in order, each shape stays for a while
            first = self.change[-1] + self.long[j - 1] + .8 if j else GATHER
            last = self.seconds - sum(self.long[j:k - 1]) - .8 * (k - 1 - j)
            self.change.append(min(max(first, (at[j] - self.long[j] * .7) if at[j] is not None else even[j] - self.long[j] / 2), max(first, last)))
        self.q = many(r, COUNT)
        self.puff = normal(r, COUNT, 3)
        self.wind = r.uniform(-.5, .5)
        self.lines, self.last, self.maps = [], [], []
        for j, f in enumerate(self.shape):
            if j:                                            # each point goes to a place near it
                a, b = self.moved(self.shape[j - 1].at(self.age(j - 1, self.change[j - 1] + self.long[j - 1] / 2)), 0), f.at(1.5)
                d = ((a[:, None, :2] - b[None, :, :2]) ** 2).sum(2)
                order = linear_sum_assignment(d)[1]
                f = self.shape[j] = Form(f.points[order], False, (lambda t, g=f, o=order: g.at(t)[o]), f.light and (lambda t, g=f, o=order: g.light(t)[o]))
            p = f.at(1.5)
            near = cKDTree(p).query(p, 4)[1][:, 1:]
            pairs = np.unique(np.sort(np.column_stack([np.repeat(np.arange(COUNT), 3), near.ravel()]), 1), axis=0)
            self.lines.append(pairs)
        self.maps = [self.contour(j) if w == "contour" and j < k - 1 else None for j, w in enumerate(self.ways)]
        n = 7 + r.below(4)
        self.chosen = np.array([r.below(COUNT) for _ in range(n)])
        self.flares = [(r.below(COUNT), GATHER + s) for s in np.cumsum(.35 + 1.5 * many(r, 200) ** 2) if s < self.seconds]
        self.halo = None
        if r.below(5) < 2 and symbols.ornate():
            g = symbols.ornate()
            self.halo = symbols.ornament(("glyph", g[r.below(len(g))]), "frieze", r, HALO).points
            self.spin = r.uniform(.03, .08) * (1 if r.below(2) else -1)

    def age(self, j, t):
        """How long shape j has been there: its own movement begins when it does"""
        return max(0, t - (self.change[j - 1] + self.long[j - 1] * .5 if j else 0))

    def contour(self, j):
        """The way by lines of equal distance: the distance fields of both shapes are mixed, the points keep to the zero lines of the mixture"""
        a, b = self.shape[j].at(self.age(j, self.change[j] + self.long[j] * .2)), self.shape[j + 1].at(self.long[j] * .3)
        da, db = symbols.far(a), symbols.far(b)

        def film():
            for f in np.linspace(0, 1, 13):
                d = (1 - f) * da + f * db - .10 * math.sin(math.pi * f)
                yield np.exp(-(d / .035) ** 2) + .5 * np.exp(-((np.abs(d - .13)) / .02) ** 2) * math.sin(math.pi * f) + 1e-6
        return automata.carried(self.r, film(), COUNT, start=a, every=1 / 12, wide=1.25)

    def between(self, j, f, a, b, t):
        """From shape j to the next: f 0 .. 1; places and how bright"""
        way, q = self.ways[j], self.q
        s = self.sign
        if way == "contour":
            m = self.maps[j].at(f)
            x, y = step(f, 0, .22), step(f, .72, 1)
            p = a + (m - a) * x
            return p + (b - p) * y, np.ones(COUNT)
        if way == "swallow":
            return self.swallow(f, a, b)
        if way in ("flow", "whirl"):
            g = np.clip(1.5 * f - .5 * q, 0, 1)
            g = (g * g * (3 - 2 * g))[:, None]
            p = a + (b - a) * g
            swell = np.sin(math.pi * g)
            if way == "flow":
                return p + swell * self.puff * .10, np.ones(COUNT)
            w = s * 2.4 * swell[:, 0] * (1.2 - np.minimum(1, np.hypot(p[:, 0], p[:, 1])))
            return np.column_stack([p[:, 0] * np.cos(w) - p[:, 1] * np.sin(w), p[:, 0] * np.sin(w) + p[:, 1] * np.cos(w), p[:, 2]]) * (1 - .25 * swell), np.ones(COUNT)
        # by way of dust: gone in the first half, there again in the second
        lead = .5 + .32 * s * a[:, 0] + .25 * (q - .5) if way == "wind" else .5 + .35 * (a[:, 1]) * -1 + .3 * (q - .5) if way == "pile" else q
        out = np.clip((f * 2.0 - .55 * np.clip(lead, 0, 1)) / .95, 0, 1)[:, None]
        come = np.clip((f - .42 - .22 * q) / .36, 0, 1)[:, None]
        come = 1 - (1 - come) ** 3
        rough = np.column_stack([cloudy(a * 1.3 + [f * 2, 0, 0], self.seed), cloudy(a * 1.3 + [0, f * 2, 0], self.seed + 4), self.puff[:, 2] * .3])
        if way == "wind":
            gone = a + out ** 1.7 * ([s * 2.3, self.wind - .25, .3] + .55 * self.puff) + out * (1 - .3 * out) * rough * .38
            new = b - (1 - come) ** 1.5 * ([s * 2.1, .2, 0] + .5 * self.puff) + (1 - come) * rough * .3
        elif way == "pile":
            x = np.clip(a[:, 0] * .55 + .22 * self.puff[:, 0], -1.05, 1.05)
            heap = np.column_stack([x, 1.02 - np.maximum(0, .34 * (1 - np.abs(x))) * q, a[:, 2] * .3])
            gone = a + (heap - a) * np.column_stack([out, out ** 2.2, out])
            new = heap + (b - heap) * come + (1 - come) * come * rough
        elif way == "burst":
            away = a / (np.linalg.norm(a, axis=1, keepdims=True) + .15)
            gone = a + away * (1 - (1 - out) ** 2.5) * (.8 + 1.1 * q[:, None]) + out * rough * .2
            new = gone + (b - gone) * come
        else:                        # rain
            gone = a + [0, 1, 0] * out ** 2 * 2.6 + out * self.puff * [.05, 0, 0]
            new = b - [0, 1, 0] * (1 - come) ** 1.2 * 2.6 + (1 - come) * self.puff * [.06, 0, 0]
        k = (come > 0) if way != "pile" else come > 0
        p = np.where(k, new, gone)
        light = np.where(k[:, 0], .25 + .75 * come[:, 0], 1 - (.75 if way != "pile" else .1) * out[:, 0])
        return p, light

    def swallow(self, f, a, b):
        """The thing becomes small and goes into orbit, while the black hole gathers from half of its grains; then it falls: what is nearer to the
        hole goes first, so it is drawn out to a thread. Behind the edge it is dark; later its grains glow in the disc"""
        s = self.sign
        hole = np.arange(COUNT) % 2 == 0
        g = np.clip((f - .02 - .10 * self.q) / .26, 0, 1)[:, None]
        g = g * g * (3 - 2 * g)
        first = a + (b - a) * g + np.sin(math.pi * g) * self.puff * .12
        away = step(f, .02, .30)                             # 0: large in the middle, 1: small, on its orbit
        small = 1 - .70 * away
        begin = -.75 if s > 0 else math.pi + .75
        u = np.clip((f - .24) / .62 + .16 * away * (a[:, 0] * math.cos(begin) + a[:, 1] * math.sin(begin)) * -1, 0, 1.2)
        d = .98 * (1 - np.clip(u, 0, 1) ** 2.2)             # the distance to the hole
        w = begin + s * 5.2 * np.clip(u, 0, 1.2) ** 1.6
        thin = small * (.25 + .75 * np.clip(d / 1.0, 0, 1))
        c, e = np.cos(w - begin), np.sin(w - begin)
        x, y = a[:, 0] * thin, a[:, 1] * thin
        thing = np.column_stack([away * d * np.cos(w) + c * x - e * y, away * d * np.sin(w) * .62 + e * x + c * y, a[:, 2] * small])
        back = step(f, .90, 1.0)
        dark = np.clip((np.hypot(thing[:, 0], thing[:, 1]) - .20) / .22, 0, 1) if f > .3 else np.ones(COUNT)       # redder and dimmer at the edge
        dark = np.where(u > .97, 0, dark)
        p = np.where(hole[:, None], first, thing if back == 0 else b)
        return p, np.where(hole, 1, dark if back == 0 else back)

    def moved(self, p, t):
        """The movement of the whole"""
        m, a, w = self.motion_, self.amount, self.beat
        x, y, z = p.T
        if m == "breathe":
            return p * (1 + .05 * a * math.sin(.9 * w * t) + .02 * pink(t, self.seed))
        if m in ("turn", "tilt"):
            b = (.7 * a * math.sin(.35 * w * t) if m == "tilt" else .55 * a * math.sin(.30 * w * t) + .25 * math.sin(.71 * w * t))
            c, s = math.cos(b), math.sin(b)
            if m == "turn":
                return np.column_stack([c * x + s * z, y, c * z - s * x])
            return np.column_stack([x, c * y + s * z, c * z - s * y])
        if m == "sway":
            b = .12 * a * np.sin(.8 * w * t + self.seed) * (1 - y) * .7
            return np.column_stack([x + b, y, z])
        if m == "twist":
            b = .35 * a * math.sin(.45 * w * t) * (np.hypot(x, y) - .3)
            return np.column_stack([x * np.cos(b) - y * np.sin(b), x * np.sin(b) + y * np.cos(b), z])
        if m == "wave":
            return np.column_stack([x + .025 * a * np.sin(5 * y + 1.7 * w * t), y + .045 * a * np.sin(4 * x - 2 * w * t), z + .1 * np.sin(4 * x - 2 * w * t)])
        if m == "pulse":
            d = np.hypot(x, y)
            return p * (1 + .07 * a * np.exp(-((d - (.7 * w * t) % 1.8) / .16) ** 2))[:, None]
        if m == "swim":
            return p + .045 * a * np.column_stack([cloudy(p + [.13 * w * t, 0, 0], self.seed), cloudy(p + [0, .15 * w * t, 0], self.seed + 3), 0 * x])
        if m == "stretch":
            b = .07 * a * math.sin(.7 * w * t)
            return p * [1 + b, 1 - b, 1]
        return p

    def place(self, t):
        """All points at t: places in the picture, brightness, which shape, how far to the next"""
        j = sum(t >= c for c in self.change)
        if j and t < self.change[j - 1] + self.long[j - 1]:
            f = (t - self.change[j - 1]) / self.long[j - 1]
            p, light = self.between(j - 1, f, self.shape[j - 1].at(self.age(j - 1, t)), self.shape[j].at(self.age(j, t)), t)
            still = (self.hole[j - 1] or self.stiff[j - 1]) * (1 - f) + (self.hole[j] or self.stiff[j]) * min(1, 3 * f)
            for k, part in ((j - 1, 1 - f), (j, f)):
                if self.shape[k].light:
                    light = light * (1 - part + part * self.shape[k].light(self.age(k, t)))
            j -= f < .5
            busy = math.sin(math.pi * f)
        else:
            p, light, busy = self.shape[j].at(self.age(j, t)), np.ones(COUNT), 0.0
            still = float(self.hole[j] or self.stiff[j])
            if self.shape[j].light:
                light = self.shape[j].light(self.age(j, t))
        if t < GATHER:                                       # out of the dust
            g = np.clip((t + .6) / GATHER * 1.4 - .4 * self.q, 0, 1)
            g = (1 - (1 - g) ** 3)[:, None]
            p = p * g + (1 - g) * (self.puff * [1.0, .7, .5] * .8)
            light = light * (.15 + .85 * g[:, 0])
            busy = max(busy, 1 - float(g.min()))
        w = self.weather
        p = p + (self.moved(p, w.at("clock", t) if w else t) - p) * (1 - still)         # a black hole does not sway, and a pin does not bend
        if w:                                                # what stands in the wind bends, the more the higher it is
            high = np.clip((1 - p[:, 1]) / 2, 0, 1.1)
            bend = .30 * w.gust(t, p[:, 0] * SCALE) * high ** 1.6 * (1 - still)
            p = np.column_stack([p[:, 0] + bend, p[:, 1] + .22 * bend ** 2, p[:, 2]])
            light = light * (1 - .5 * w.at("cold", t))
        k = SCALE / (1.35 - .35 * np.clip(p[:, 2], -1.3, 1.3)) * 1.35
        k = np.minimum(k, SCALE * 1.3)
        return np.column_stack([p[:, 0] * k * 1.06, p[:, 1] * k + self.lowered(t)]), light, j, busy, p[:, 2]

    def lowered(self, t):
        """A pin comes down slowly: how far it is from its place, in units of the picture (up is negative)"""
        out = 0.0
        for j, stiff in enumerate(self.stiff):
            if stiff and j:
                begin, end = self.change[j - 1], self.change[j] if j < len(self.change) else self.seconds
                out -= 30 * step(t, begin, begin + .6 * self.long[j - 1]) * (1 - step(t, begin + .6 * self.long[j - 1], end))
        return out

    def firm(self, t):
        """0 .. 1: how much of a pin has become metal. Dots alone would make it thick and rough"""
        out = 0.0
        for j, stiff in enumerate(self.stiff):
            if stiff:
                come = step(t, self.change[j - 1] + .74 * self.long[j - 1], self.change[j - 1] + self.long[j - 1]) if j else step(t, .8 * GATHER, 1.1 * GATHER)
                out = max(out, come * (1 - step(t, self.change[j], self.change[j] + .12 * self.long[j]) if j < len(self.change) else come))
        return out

    def needle(self, v, t, a):
        """A collector's pin: a thin straight shaft, a sharp point, a small round head"""
        y = self.lowered(t)
        steel = v.pal.mix("text", "steel", .25)
        v.path([(-.8, y - 116), (.8, y - 116), (.8, y + 96), (0, y + 124), (-.8, y + 96)], 0, steel, a, closed=True, fill=steel, fill_a=a)
        v.dot(0, y - 118, 5.2, "accent", a)
        v.dot(-1.6, y - 119.8, 1.4, "text", .85 * a)

    def draw(self, v, t, u):
        if self.ready is None:
            self.prepare()
        p, light, j, busy, z = self.place(t)
        if self.halo is not None:
            a = self.spin * t
            c, s = math.cos(a), math.sin(a)
            q = (self.halo[:, :2] @ np.array([[c, s], [-s, c]])) * SCALE * 1.16
            v.dots(q, .7, "steel", .55 * window(u, -.02, .1, .95, 1.05))
        x, y = p.T / SCALE
        shade = {"height": lambda: .5 - .5 * y, "far": lambda: np.hypot(x, y), "around": lambda: .5 + .5 * np.sin(np.arctan2(y, x) * 2 + self.seed + .2 * t),
                 "along": lambda: np.arange(COUNT) / COUNT, "cloudy": lambda: .5 + .5 * cloudy(np.column_stack([x, y]) + .05 * t, self.seed), "near": lambda: .5 + .5 * z}[self.shade]()
        shade = np.clip(shade, 0, .999)
        colors = [v.pal.mix("steel", "main", .75), "main", v.pal.mix("main", "light", .5), "light", v.pal.mix("light", "accent", .75)]
        firm = self.firm(t)
        if firm > 0:
            self.needle(v, t, firm)
        level = np.minimum(2, (light * 2.99).astype(int))
        kind = (shade * 5).astype(int)
        m = self.matter_
        r = 1.25 * self.size
        if m == "threads":
            pairs = self.lines[j]
            a, b = p[pairs[:, 0]], p[pairs[:, 1]]
            keep = np.hypot(*(a - b).T) < 24
            for k in range(5):
                on = keep & (kind[pairs[:, 0]] == k)
                v.lines(list(zip(a[on].tolist(), b[on].tolist())), .8 * self.size, colors[k], .75 * (1 - .75 * busy) * (1 - firm))
            r *= .8
        if m in ("needles", "streaks", "shards"):
            if m == "streaks":
                d = (p - self.place(t - .12)[0]) * 1.6
                far = np.hypot(*d.T)
                d *= (np.minimum(far, 15) / np.maximum(far, 1e-6))[:, None]
                d[far < 1.5] = [1.5, 0]
            else:
                a = 2.2 * cloudy(np.column_stack([x, y]) * .8, self.seed) + .25 * t * self.beat + (np.arange(COUNT) % 3 if m == "shards" else 0)
                d = np.column_stack([np.cos(a), np.sin(a)]) * 3.4 * self.size
        for k in range(5):
            for l in range(3):
                on = np.nonzero((kind == k) & (level == l))[0]
                if not len(on):
                    continue
                q, alpha = p[on], (.28, .62, .95)[l] * (1 - firm)
                if m in ("dust", "threads"):
                    v.dots(q.tolist(), r, colors[k], alpha)
                elif m in ("stars", "pearls"):
                    big = self.q[on]
                    for a, b, s in ((0, .7, .75), (.7, .93, 1.35), (.93, 1, 2.3)):
                        v.dots(q[(big >= a) & (big < b)].tolist(), r * s, colors[k], alpha)
                    if m == "pearls":
                        v.dots((q[big >= .7] - [.5, .5]).tolist(), r * .5, "text", alpha * .8)
                elif m == "bricks":
                    s = 2.5 * self.size
                    v.rects([(a - s / 2, b - s / 2, s, s) for a, b in q.tolist()], colors[k], alpha)
                elif m == "rings":
                    s = 2.1 * self.size
                    v.dots(q.tolist(), s, colors[k], alpha)
                    v.dots(q.tolist(), s * .58, "background", 1 - firm)
                elif m == "crosses":
                    s = 1.9 * self.size
                    v.lines([((a - s, b), (a + s, b)) for a, b in q.tolist()] + [((a, b - s), (a, b + s)) for a, b in q.tolist()], .7, colors[k], alpha)
                elif m == "shards":
                    e = d[on]
                    v.lines([((a - g, b - h), (a + g, b + h)) for (a, b), (g, h) in zip(q.tolist(), e.tolist())], 1.7 * self.size, colors[k], alpha * .75)
                else:
                    e = d[on]
                    v.lines([((a - g, b - h), (a, b)) for (a, b), (g, h) in zip(q.tolist(), e.tolist())], 1.0 * self.size, colors[k], alpha)
        # lights that travel with the points, and others that flash up: these are played
        ghosts = [self.place(t - .07 * k)[0][self.chosen] for k in range(5, 0, -1)]
        for k, g in enumerate(ghosts):
            for a, b in g.tolist():
                v.glow(a, b, 4 + k, .06 * (k + 1) * (1 - .8 * firm))
        for n, i in enumerate(self.chosen):
            v.spark(*p[i].tolist(), (.55 + .3 * math.sin(1.1 * t + 2.4 * n)) * light[i] * (1 - .6 * firm), .8 * (1 - .5 * firm))
        for i, begin in self.flares:
            if 0 <= t - begin < 1.6 and light[i] > .6:
                v.spark(*p[i].tolist(), math.exp(-(t - begin) / .45), 1.25 * (1 - .5 * firm), "light" if i % 3 else "accent")
