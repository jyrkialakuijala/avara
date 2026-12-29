"""The pictures "crystal" and "machine": what grows by itself until it fills the screen. Made for "place": "background" and "solo".

crystal   freezing      a melt that is too cold freezes from many seeds: the phase field model of R. Kobayashi (1993), with the heat that is set free,
                        which has to go away before more can freeze: that is why there are branches. Each seed has its own directions
          snowflake     a cellular automaton on a hexagonal lattice (C. Reiter, 2005): vapor diffuses, and freezes where there is ice already
          sublimation   a solid goes into a gas without melting, and blades grow from the gas on a cold surface. Nothing is lost: what the
                        blades win, the heap below loses
machine   68000, pdp11, vax   random memory in which programs that copy themselves arise and spread: Keimli (Apache 2.0), a lattice of processors, one for
                        each pair of neighbors, which does one instruction in a turn

  python3 crystals.py       tests; the simulations are made once, by  python3 make_data.py - crystals   and   python3 make_data.py KEIMLI_FOLDER machines
"""
import functools
import math
import os

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter

import balls
from pictures import Picture
from rng import Rng
from stage import step

HERE = os.path.dirname(os.path.abspath(__file__))
F = np.float32
TAU = 2 * math.pi


# ------------------------------------------------------------------ the simulations
def freeze(shape=(300, 534), seeds=11, steps=9000, seed=5, latent=2.2, cooling=2.0, stir=.05):
    """-> the step at which each place freezes (0: never), and which seed it belongs to"""
    r = Rng(seed)
    h, w = shape
    dx, dt, tau, eps, delta = .03, 2e-4, 3e-4, .0095, .05
    p, T = np.zeros(shape, F), np.zeros(shape, F)
    grain, when = np.zeros(shape, np.uint8), np.zeros(shape, np.uint16)
    turned = [0.0]
    places = []                                                          # (what leaves at one side comes in at the other)
    for k in range(seeds):                                               # far from each other
        some = [(r.uniform(.04, .96) * h, r.uniform(.03, .97) * w) for _ in range(30)]
        y, x = max(some, key=lambda q: min([math.hypot(q[0] - a, q[1] - b) for a, b in places] or [0]))
        places.append((y, x))
        a = np.hypot(*(np.mgrid[:h, :w] - np.array([y, x])[:, None, None])) < 3
        p[a], grain[a] = 1, k + 1
        turned.append(r.uniform(0, TAU / 6))
    turned = np.array(turned, F)
    chance = np.array([r.uniform(-.5, .5) for _ in range(20011)], F)
    d = lambda a, axis: (np.roll(a, -1, axis) - np.roll(a, 1, axis)) / (2 * dx)
    around = lambda a: (2 * (np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1))
                        + .5 * (np.roll(np.roll(a, 1, 0) + np.roll(a, -1, 0), 1, 1) + np.roll(np.roll(a, 1, 0) + np.roll(a, -1, 0), -1, 1)) - 10 * a) / (3 * dx * dx)
    for n in range(1, steps + 1):
        if n % 4 == 1:                                                   # the liquid beside a crystal belongs to it
            grain = np.where(grain == 0, maximum_filter(np.where(p > .004, grain, 0), 3), grain)
        gy, gx = d(p, 0), d(p, 1)
        w6 = 6 * (np.arctan2(gy, gx) - turned[grain])
        e, slope = eps * (1 + delta * np.cos(w6)), -eps * 6 * delta * np.sin(w6)
        m = (.9 / math.pi) * np.arctan(10 * (1 - T))
        kick = chance[(np.arange(h * w).reshape(h, w) + n * 7919) % 20011]
        change = (d(e * slope * gx, 0) - d(e * slope * gy, 1) + e * e * around(p) + 2 * e * (d(e, 1) * gx + d(e, 0) * gy) + p * (1 - p) * (p - .5 + m) + stir * p * (1 - p) * kick) * (dt / tau)
        change = np.maximum(change, -p)
        p = p + change
        T = T + dt * (around(T) - cooling * T) + latent * change          # (slowly the heat leaves, and all of it can freeze)
        when[(p > .5) & (when == 0)] = n
        if n % 1500 == 0:
            print(f"freezing: step {n}/{steps}, {100 * (when > 0).mean():.0f} % is ice", flush=True)
            if (when > 0).mean() > .95:
                break
    return when, grain


def snowflake(n=260, beta=.35, gamma=.001, alpha=1.0, most=9000):
    """-> the step at which each cell freezes, and its water at the end, on a square lattice; n: radius in cells"""
    size = 2 * n + 1
    q, r = np.mgrid[-n:n + 1, -n:n + 1]
    inside = np.maximum(np.maximum(abs(q), abs(r)), abs(q + r)) < n
    s = np.full((size, size), beta, F)
    s[n, n] = 1
    when = np.zeros((size, size), np.uint16)
    ways = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1))
    near = lambda a: [np.roll(a, k, (0, 1)) for k in ways]
    for k in range(1, most):
        ice = s >= 1
        when[ice & (when == 0)] = k
        takes = ice | functools.reduce(np.logical_or, near(ice))
        u = np.where(takes, 0, s)
        s = u + alpha * .5 * (sum(near(u)) / 6 - u) + np.where(takes, s + gamma, 0)
        s[~inside] = beta
        if ice[n, n + int(.86 * n)]:
            break
    y, x = np.mgrid[-1:1:480j, -1:1:480j] * n * .90                       # from the axes of the hexagons to a square
    b = y / (math.sqrt(3) / 2)
    a = x - b / 2
    return [map_coordinates(g.astype(F), [b + n, a + n], order=0) for g in (when, np.where(when > 0, s, 0))]


KINDS = ((.35, .001), (.30, .0035), (.40, .0002))             # of flakes: vapor at first, and what is added in each step


def simulate():
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor
    out = {}
    with ProcessPoolExecutor(4, multiprocessing.get_context("fork")) as pool:
        ice, flakes = pool.submit(freeze), [pool.submit(snowflake, 260, *k) for k in KINDS]
        for k, x in enumerate(flakes):
            when, water = x.result()
            out[f"snowflake|{k}|when"] = when.astype(np.uint16)
            out[f"snowflake|{k}|water"] = np.round(np.clip(water / 3, 0, 1) * 255).astype(np.uint8)
            print(f"snowflake {k}: {int(when.max())} steps", flush=True)
        out["freezing|when"], out["freezing|grain"] = ice.result()
    return out


@functools.lru_cache(3)
def data(name):
    return dict(np.load(os.path.join(HERE, "data", name + ".npz")))


def sample(a, xs, ys, order=1):
    """a (h, w) at the places xs, ys (0 .. 1) of its rows and columns"""
    h, w = a.shape
    y, x = np.meshgrid(ys * (h - 1), xs * (w - 1), indexing="ij")
    return map_coordinates(a, [y, x], order=order, mode="nearest")


def places(v, per, aspect):
    """The pixels of the view, as parts of a field that is so many times wider than high and fills the whole screen; and their fading at the edge"""
    rx, ry = v.room
    n, m = max(8, round(2 * rx * per)), max(8, round(2 * ry * per))
    x, y = ((np.arange(n) + .5) / n * 2 - 1).astype(F), ((np.arange(m) + .5) / m * 2 - 1).astype(F)
    high = 150.0
    f = (np.abs(x)[None] ** 4 + np.abs(y)[:, None] ** 4) ** .25
    f = np.clip((1 - f) / .12, 0, 1)
    f = f * f * (3 - 2 * f)
    return np.clip(.5 + .5 * x * rx / (high * aspect), 0, 1), np.clip(.5 + .5 * y * ry / high, 0, 1), f + (1 - f) * v.bare


class Crystal(Picture):
    """Crystals grow: freezing (a cold melt freezes from many seeds until ice covers all), snowflake (one flake grows its six arms), sublimation (a solid becomes vapor, and blades grow from it on a cold surface). freezing is good behind points ("place": "background")"""
    about = "order out of disorder, growth, patience, cold, chemistry, purity, structure that nobody planned, ideas that spread and meet. what: freezing, snowflake, sublimation"
    options = dict(what="freezing")
    WHATS = ["freezing", "snowflake", "sublimation"]
    seconds = 16.0

    @property
    def fills(self):
        return self.what == "freezing"

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "freezing") not in cls.WHATS:
            out.append(f"crystal: what is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.pick = r.below(3)
        self.chance = [r.uniform(0, 1) for _ in range(700)]
        if self.what == "sublimation":
            self.blades = blades(r)
        else:
            d = data("crystals")
            self.when = d["freezing|when" if self.what == "freezing" else f"snowflake|{self.pick}|when"].astype(F)
            last = self.when.max()
            # lights: some of the places, at the time when they freeze
            some = np.argwhere((self.when > .02 * last))
            some = [some[int(q * len(some))] for q in self.chance[:46 if self.what == "freezing" else 26]]
            h, w = self.when.shape
            self.lit = [(self.when[y, x] / last, (x / (w - 1) - .5), (y / (h - 1) - .5)) for y, x in some]
            never = self.when == 0
            self.never = never.astype(F)
            self.when = np.where(never, last * 1.02, self.when) / last
            if self.what == "freezing":                                  # fast at first and slow at the end: shown so that the ice wins evenly
                turns = np.sort(self.when[~never])
                even = lambda q: (np.searchsorted(turns, q) / len(turns)) ** .75
                self.when = np.where(never, 1.02, even(self.when)).astype(F)
                self.lit = [(float(even(q)), x, y) for q, x, y in self.lit]
            self.relief = gaussian_filter(self.when, .8)

    def draw(self, v, t, u):
        p = min(1.0, max(0.0, t / self.seconds) / .94)
        if self.what == "sublimation":
            return self.sublime(v, max(0.0, t), min(1.0, max(0.0, t) / self.seconds / .92))
        grown = p if self.what == "freezing" else p ** .8
        per = balls.fine(v)
        aspect = self.when.shape[1] / self.when.shape[0]
        size = 1.0 if self.what == "freezing" else .96
        if per:
            xs, ys, edge = places(v, per, aspect)
            when = sample(self.when, xs, ys)
            hole = sample(self.never, xs, ys)
            soft = .012 if self.what == "freezing" else .006
            ice = np.clip((grown - when) / soft, 0, 1) * (1 - np.clip(hole * 2 - .4, 0, 1))
            gy, gx = np.gradient(sample(self.relief, xs, ys))
            slope = (gx * .8 + gy * .6) * per * (190 if self.what == "freezing" else 150)
            shade = .62 + .38 * np.tanh(-1.6 * slope)                    # the light comes from the upper left
            young = np.exp(-np.maximum(0, grown - when) / .05)
            pal = v.pal
            c = lambda name: np.array(pal.color(name) if isinstance(name, str) else name, F)
            ramp = shade[..., None]
            deep, high = c(pal.mix("main", "background", .35)), c(pal.mix("light", "text", .35)) if pal.dark else c("main")
            light = deep + (high - deep) * ramp
            if self.what == "freezing":
                own = sample(data("crystals")["freezing|grain"].astype(F), xs, ys, 0).astype(int)
                tint = np.array([0, .9, .1, .5, 0, .7, .3, 0, .45, .2], F)[own % 10][..., None]
                light = light + (c("accent") - light) * tint * .28
            else:
                water = sample(data("crystals")[f"snowflake|{self.pick}|water"].astype(F) / 255, xs, ys)[..., None]
                light = light * (.55 + .9 * water) + c("text") * .12 * water
            light = light + (c("text") - light) * (.55 * young * (p < 1))[..., None]
            below = c(pal.mix("background", "main", .16))
            if self.what == "freezing":
                light = below + (light - below) * ice[..., None]
                balls.lay(v, light, edge, v.a, room=v.room)
            else:
                balls.lay(v, light, ice, v.a, room=v.room)
        for when, x, y in self.lit:
            q = (grown - when) * self.seconds
            if 0 < q < 1.6:
                x, y = x * 300 * aspect * size / .96, y * 300 * size / .96
                if abs(x) < v.room[0] - 12 and abs(y) < v.room[1] - 12:
                    v.spark(x, y, min(1, q / .08) * (1 - step(q, .2, 1.6)), .8, "text" if when * 97 % 1 < .5 else "accent")

    def sublime(self, v, t, p):
        pal, floor, cold = v.pal, 104.0, -96.0
        won = [growth(b, p) for b in self.blades]
        part = sum(won) / total(self.blades)                             # of all the matter, now in blades
        air = .06 * math.sin(math.pi * min(1, p * 1.02)) if p < .98 else 0.0
        left = max(0.0, 1 - part - air)
        glass = [(-112, cold - 2), (-112, 86), (-104, floor), (-90, floor + 7), (90, floor + 7), (104, floor), (112, 86), (112, cold - 2)]
        v.path(glass, 1.4, "silver", .8)
        v.path([(-124, cold - 2), (124, cold - 2)], 3, "silver", .9, cap=True)
        v.path([(-100, cold - 38), (-100, cold - 3), (100, cold - 3), (100, cold - 38)], 1.2, "light", .8, closed=False, fill=pal.mix("main", "background", .45), fill_a=.5)
        for k in range(16):                                              # ice above the cold surface
            x, y = -90 + 12 * k, cold - 13 - 9 * self.chance[k]
            v.path([(x + 8 * math.cos(w + self.chance[20 + k] * 6), y + 8 * math.sin(w + self.chance[20 + k] * 6)) for w in np.arange(5) * TAU / 5], .7, "text", .55, closed=True, fill="light", fill_a=.35)
        for k in range(7):                                               # warm from below
            x = -60 + 20 * k
            v.path([(x + 2.5 * math.sin(.5 * j + 3 * t + k), floor + 40 - 3 * j) for j in range(9)], 1.5, "accent", (.3 + .25 * math.sin(3 * t + 2 * k)) * (1 - step(p, .9, 1)), cap=True)
        # the vapor
        if v.z > .3:
            for k in range(90):
                f = (t * (.10 + .06 * self.chance[100 + k]) + self.chance[200 + k]) % 1
                a = math.sin(math.pi * f) * .13 * min(1, 16 * air)
                x = (-60 + 120 * self.chance[300 + k]) * (1 + .5 * f) + 9 * math.sin(3 * f * TAU / 2 + k)
                v.dot(x, floor - 8 - (floor - cold - 40) * f, 8 + 13 * f, pal.mix("main", "accent", .45), a)
        # the heap: its area is what is left
        r = 74 * math.sqrt(left)
        if left > .004:
            hill = [(q * r, floor + 3 - .42 * r * math.cos(q * math.pi / 2) ** .8 * (1 + .10 * math.sin(17 * q))) for q in np.linspace(-1, 1, 25)]
            v.path(hill, .8, pal.mix("main", "accent", .5), 1, closed=True, fill=pal.mix(pal.mix("main", "accent", .45), "background", .35))
            for k in range(int(34 * left)):
                q = self.chance[400 + k] * 2 - 1
                y = floor + 1 - .36 * r * math.cos(q * math.pi / 2) ** .8 * self.chance[440 + k]
                v.path([(q * r * .9 - 3, y), (q * r * .9, y - 3), (q * r * .9 + 3, y), (q * r * .9, y + 2)], .5, "light", .6, closed=True, fill="main", fill_a=.6)
        # the blades: the long ones in front
        for b, g in sorted(zip(self.blades, won), key=lambda q: q[1]):
            long = math.sqrt(max(0.0, g) / b["slim"])
            if long < .8:
                continue
            w, x = long * b["slim"], b["x"]
            c, s = math.cos(b["lean"]), math.sin(b["lean"])
            to = lambda a, d: (x + a * c + d * s, cold + 1 - a * s + d * c)
            tip, a, z = to(0, long), to(-w / 2, long * .30), to(w / 2, long * .30)
            low, high = to(-w * .2, 0), to(w * .2, 0)
            v.path([low, a, tip, z, high], .5, "text", .7, closed=True, fill=pal.mix("main", "accent", b["hue"]), fill_a=.92)
            v.path([low, a, tip, to(-w * .05, long * .3)], 0, "text", 1, closed=True, fill=pal.mix("light", "text", .3), fill_a=.35 + .3 * b["hue"])
            q = math.sin(b["blink"] * TAU + 1.3 * t)
            if q > .93 and long > 14:
                v.spark(*tip, (q - .93) / .07, .7, "text")
            born = (p - b["born"]) * self.seconds * .92
            if 0 < born < .9:
                v.spark(x, cold + 4, 1 - born / .9, .8, "accent")


def blades(r):
    """The crystals on the cold surface; a share of the vapor for each, more for one that stands free"""
    n = 26
    out = [dict(x=-92 + 184 * (k + .5 + r.uniform(-.35, .35)) / n, lean=r.uniform(-.42, .42), slim=r.uniform(.20, .42), born=.03 + .45 * r.uniform(0, 1) ** 1.6, hue=r.uniform(.05, .6),
                blink=r.uniform(0, 1), eager=math.exp(r.uniform(-1.1, 1.1))) for k in range(n)]
    return out


def growth(b, p):
    """The area of a blade: constant supply of vapor, so it grows evenly in time after it has begun"""
    return 1050 * b["eager"] * max(0.0, p - b["born"])


def total(some):
    return sum(growth(b, 1.0) for b in some)


class Machine(Picture):
    """A lattice of small computers of the past, whose memory is random at first: programs that copy themselves arise, spread and meet (Keimli). Which processor: 68000, pdp11 or vax. Best as a background behind points, or alone on the whole screen"""
    about = "computers, the history of computing, the origin of life, evolution, software, competition, something that spreads. which: 68000 (Motorola 68000), pdp11 (PDP-11), vax (VAX-11/780)"
    options = dict(which="68000")
    WHICH = ["68000", "pdp11", "vax"]
    fills, seconds = True, 16.0

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("which", "68000") not in cls.WHICH:
            out.append(f"machine: which is one of {', '.join(cls.WHICH)} (as a text)")
        return out

    def make(self, r):
        x = data("machines")[self.which]
        self.order, self.hue = x >> 4, x & 15
        most = np.bincount(self.hue[-1][self.order[-1] >= 9], minlength=16)
        most = int(np.argmax(most + np.roll(most, 1) + np.roll(most, -1)))
        self.hue = (self.hue + 16 - most) & 15                            # the commonest program at the end has the main color
        alive = self.order >= 9
        first = np.where(alive.any(0), alive.argmax(0), len(x))           # when a program came to each place
        some = np.argwhere((first > 0) & (first < len(x) - 1))
        self.lit = []
        for _ in range(60):
            y, q = some[r.below(len(some))]
            self.lit.append((first[y, q] / (len(x) - 1), q / (x.shape[2] - 1) - .5, y / (x.shape[1] - 1) - .5))

    def draw(self, v, t, u):
        f = min(1.0, max(0.0, t / self.seconds) / .97) * (len(self.order) - 1)
        n = min(int(f), len(self.order) - 2)
        per = balls.fine(v, 1.5)
        aspect = self.order.shape[2] / self.order.shape[1]
        if per:
            xs, ys, edge = places(v, per, aspect)
            h, w = self.order.shape[1:]
            i, j = np.round(ys * (h - 1)).astype(int), np.round(xs * (w - 1)).astype(int)
            pal, look = v.pal, []
            c = lambda a: np.array(pal.color(a) if isinstance(a, str) else a, F)
            wheel = [c("main"), c(pal.mix("main", "light", .5)), c("light"), c(pal.mix("light", "text", .4)), c("accent"), c(pal.mix("accent", "steel", .5)), c("steel"), c(pal.mix("main", "accent", .45)), c("main")]
            table = np.array([wheel[int(k / 2)] * (1 - k % 2 / 2) + wheel[int(k / 2) + 1] * (k % 2 / 2) for k in range(16)], F)
            ground = c(pal.mix("background", "steel", .10))
            for k in (n, n + 1):
                order = np.clip((self.order[k] / 15.0 - .30) / .5, 0, 1).astype(F)[..., None]
                noise = .16 + .10 * (self.hue[k][..., None] / 15.0).astype(F)
                own = table[self.hue[k]]
                look.append(ground + (own - ground) * (noise * (1 - order) + .92 * order))
            q = step(f - n, 0, 1)
            light = (look[0] * (1 - q) + look[1] * q)[i][:, j]
            balls.lay(v, light, edge, v.a, room=v.room)
        for when, x, y in self.lit:
            q = (f / (len(self.order) - 1) - when) * self.seconds
            x, y = x * 300 * aspect, y * 300
            if 0 < q < 1.4 and abs(x) < v.room[0] - 14 and abs(y) < v.room[1] - 14:
                v.spark(x, y, min(1, q / .08) * (1 - step(q, .2, 1.4)), .8, "text")


def test():
    d = data("crystals")
    when = d["freezing|when"]
    assert (when > 0).mean() > .6 and len(np.unique(d["freezing|grain"][when > 0])) >= 7
    for k in range(3):                                                   # six equal arms: turned by 60 degrees it is the same flake
        a = d[f"snowflake|{k}|when"] > 0
        n = (a.shape[0] - 1) / 2
        y, x = np.mgrid[:a.shape[0], :a.shape[1]] - n
        c, s = .5, math.sqrt(3) / 2
        b = map_coordinates(a.astype(F), [s * x + c * y + n, c * x - s * y + n], order=1) > .5
        inner = np.hypot(x, y) < n
        assert (a == b)[inner].mean() > .93, (k, (a == b)[inner].mean())
    some = blades(Rng(3))
    now = [sum(growth(b, p) for b in some) / total(some) for p in np.linspace(0, 1, 50)]
    assert now[0] == 0 and abs(now[-1] - 1) < 1e-9 and np.diff(now).min() >= 0
    m = data("machines")
    for k in Machine.WHICH:                                              # chance at first, and then programs (those of the 68000 stay ragged)
        order = (m[k] >> 4) >= 9
        assert order[0].mean() < .12 and order[-1].mean() > .22, (k, order[0].mean(), order[-1].mean())
    import cairo
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 96, 78)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 48, 39, 0, 0, .25, 1)
        for q in [Crystal(dict(what=w), Rng(5)) for w in Crystal.WHATS] + [Machine(dict(which=w), Rng(5)) for w in Machine.WHICH]:
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 12):
                    q.draw(v, float(t), .5)
    print("crystals and machines all right")


if __name__ == "__main__":
    test()
