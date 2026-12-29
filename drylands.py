"""The picture "dryland": places that something has left.

desert   somebody walks over the dunes, seen only by the footprints and a light; the wind fills them, the oldest first
lake     a lake dries out: the water draws back, the mud cracks, and the boat that floated lies on the ground
well     the water under a well sinks from bucket to bucket, until the bucket meets a stone

Desert and lake are a ground of heights in m, seen from the height of the eyes (x to the right, y away, z up), column by column from near to far.
The dunes are cusped waves: a long rise on the windward side, a slip face at the angle of repose on the other. The cracks are the edges of a Voronoi
diagram, as drying mud shrinks towards many centres; they open first where the water left first.

  python3 drylands.py       tests
"""
import functools
import math

import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
import balls
from archipelago import step_, surface, wrapped
from modern import arc, box
from performers import lit, view
from rng import Rng
from stage import step
from work import Gesture, put

F = np.float32
LENS = 300.0
REPOSE = math.tan(math.radians(33))                          # the steepest that dry sand can lie


@functools.lru_cache(2)
def noise(seed):
    r = Rng(seed + 71)
    return surface(r, 512, 1.5, 1, 40), surface(r, 512, 1.0, 3, 120), surface(r, 256, 2.4, 1, 5)       # as mountains, as a rough skin, as a slow bend


@functools.lru_cache(2)
def mud(seed, side=7.0, n=700):
    """How far it is from each place of a tile (m) to the nearest crack of the large plates, and of the small ones in them"""
    from scipy.spatial import cKDTree
    r, out = Rng(seed + 5), []
    y, x = np.mgrid[0:n, 0:n] * side / n
    for many in (70, 520):
        p = np.array([[r.uniform(0, side), r.uniform(0, side)] for _ in range(many)])
        d, k = cKDTree(p % side, boxsize=side).query(np.column_stack([x.ravel(), y.ravel()]), k=5)
        apart = p[k[:, 1:]] - p[k[:, :1]]
        apart = np.linalg.norm(apart - side * np.round(apart / side), axis=2)
        out.append(((d[:, 1:] ** 2 - d[:, :1] ** 2) / (2 * apart)).min(1).reshape(n, n).astype(F))       # (to the middle line between two centres)
    return out


class Ground:
    """What each pixel sees of a ground of heights"""

    def __init__(self, v, per, eye, pitch, height, far=600.0, near=1.2):
        w, h = max(2, round(2 * v.room[0] * per)), 2 * max(2, round(2 * v.room[1] * per))      # (twice as many rows as are shown, for smooth edges)
        self.w, self.h, self.room = w, h, v.room
        px = (((np.arange(w) + .5) / w * 2 - 1) * v.room[0] / LENS).astype(F)
        py = (-((np.arange(h) + .5) / h * 2 - 1) * v.room[1] / LENS).astype(F)
        c, s = math.cos(pitch), math.sin(pitch)
        y = near * (far / near) ** np.linspace(0, 1, int(1.3 * h))
        x = (px[None] * (y[:, None] * c + eye * s)).astype(F)
        Y = np.repeat(y[:, None], w, 1).astype(F)
        z = height(x, Y)
        b = z - eye
        row = (Y * s + b * c) / (Y * c - b * s)
        row = (v.room[1] / LENS - row) / (2 * v.room[1] / LENS) * h
        top = np.minimum.accumulate(row, axis=0)
        k = np.clip(np.ceil(top - .5), 0, h).astype(int)
        many = np.zeros((h + 1, w), np.int32)
        np.add.at(many, (k, np.broadcast_to(np.arange(w), k.shape)), 1)
        pick = len(y) - np.cumsum(many, 0)[:h]
        self.on = pick < len(y)
        pick = np.minimum(pick, len(y) - 1)
        self.x, self.y, self.z = (np.take_along_axis(q, pick, 0) for q in (x, Y, z))
        self.up = np.arctan2(py * c - s, c + py * s)[:, None]         # angle over the horizon
        self.px = px[None]
        self.pixel = self.y / (LENS * per)                              # m that a pixel covers across

    def finish(self, ground, sky):
        out = np.where(self.on[..., None], ground, np.broadcast_to(sky, ground.shape))
        out = (out[0::2] + out[1::2]) / 2
        h = self.h // 2
        X, Y = ((np.arange(self.w) + .5) / self.w * 2 - 1)[None], ((np.arange(h) + .5) / h * 2 - 1)[:, None]
        edge = (np.abs(X) ** 4 + np.abs(Y) ** 4) ** .25
        cover = np.clip((1 - edge) / .14, 0, 1).astype(F) if self.room[0] <= 185 else np.ones((h, self.w), F)
        return np.clip(out, 0, 1).astype(F), cover


def spot(x, y, z, eye, pitch):
    """Where a place is on the picture, and how many units a metre has there"""
    c, s = math.cos(pitch), math.sin(pitch)
    deep = y * c - (z - eye) * s
    return LENS * x / deep, -LENS * (y * s + (z - eye) * c) / deep, LENS / deep


class Dryland(Gesture):
    """Places that something has left: desert (a light walks over the dunes and leaves footprints, and the wind fills them), lake (a lake dries out, the mud cracks and the boat lies on the ground), well (the water sinks from bucket to bucket until the bucket meets a stone)"""
    about = ("emptiness, loss, drought, being forgotten, exhaustion. desert: solitude, a long way, traces that vanish, time, searching; lake: stranded, a means without its purpose, climate, an industry or a love that is over, "
             "too late; well: burnout, a source used up, giving more than comes back, resources, scarcity")
    options = dict(what="desert")
    WHATS = ["desert", "lake", "well"]
    seconds = 18.0

    def make(self, r):
        super().make(r)
        self.fills = self.what != "well"
        self.seed %= 5

    def draw(self, v, t, u):
        self.p = min(1.0, max(0.0, t / self.seconds))
        getattr(self, "draw_" + self.what)(v, max(0.0, t), step(t, 0, 1.0))

    # ---------------------------------------------------------------- the desert
    EYE, PITCH = 3.1, math.radians(5.5)
    WALK, LAST, GAP = (.05, .62), 46.0, .82                                 # the part of the scene in which somebody walks; m; between two steps

    def dunes(self, x, y):
        soft = noise(self.seed)[2]
        f = (.86 * x + .50 * y + 9 * wrapped(x, y, soft, 210.0)) / 58.0 + .52
        f = f - np.floor(f)
        shape = np.where(f < .78, (np.minimum(f, .78) / .78) ** 1.7, np.clip((1 - f) / .22, 0, 1))
        high = 8.5 * np.clip(1 + .35 * wrapped(x + 90, y, soft, 330.0), .3, 1.7)
        return (high * shape * step_(y, -8, 40) + .16 * wrapped(x, y, soft, 24.0)).astype(F)

    def way(self, y):
        return -1.1 + 2.6 * math.sin(.085 * y + .4) + .05 * y

    def tracks(self):
        """The footprints: x, y, when they are made (0 .. 1 of the scene)"""
        out, y, k = [], 3.4, 0
        while y < self.LAST:
            f = (y - 3.4) / (self.LAST - 3.4)
            out.append((self.way(y) + .17 * (-1) ** k, y, self.WALK[0] + (self.WALK[1] - self.WALK[0]) * f ** .75, k))
            y, k = y + self.GAP, k + 1
        return out

    def filled(self, y, made):
        """How much of a footprint is still there"""
        wind = .30 + .50 * ((y - 3.4) / (self.LAST - 3.4)) ** .6              # when the wind has reached it
        return step(self.p, made, made + .012) * (1 - step(self.p, max(wind, made + .05), max(wind, made + .05) + .16))

    def draw_desert(self, v, t, a):
        per = balls.fine(v, 1.1)
        if per:
            balls.lay(v, *self.sand(v, t, per), a, room=v.room)
        side = v.room[0] + 6
        for k in range(70):                                                  # sand that the wind carries, in long low streaks
            q = self.chance[4 * k:4 * k + 4]
            f = (t * (.16 + .16 * q[0]) + q[1]) % 1
            x, y = -side - 40 + (2 * side + 80) * f, 4 + 150 * q[2] ** 1.5 + 7 * math.sin(5 * f + 6 * q[3])
            gust = .5 + .5 * math.sin(.5 * t + 4 * q[3])
            gust *= step(1.02 - ((abs(x) / v.room[0]) ** 4 + (abs(y) / v.room[1]) ** 4) ** .25, 0, .25) if v.room[0] <= 185 else 1
            v.path([(x - n * (10 + 26 * q[0]), y - 1.5 * math.sin(5 * f - .4 * n)) for n in (1, .5, 0)], .5 + .9 * q[2], (1, .90, .72), a * .34 * gust * math.sin(math.pi * f))
        f = min(1.0, max(0.0, (self.p - self.WALK[0]) / (self.WALK[1] - self.WALK[0])))
        y = 3.4 + (self.LAST - 3.4) * f ** (1 / .75)
        x = self.way(y)
        X, Y, m = spot(x, y, float(self.dunes(np.array([[x]], F), np.array([[y]], F))[0, 0]) + .9, self.EYE, self.PITCH)
        gone = 1 - step(self.p, .60, .72)
        with lit(v):
            v.spark(X, Y - .06 * m * abs(math.sin(2.2 * math.pi * t)), a * gone, min(1.7, .35 + .028 * m))
            v.glow(X, Y + .8 * m, 26, .25 * a * gone)

    def sand(self, v, t, per):
        g = Ground(v, per, self.EYE, self.PITCH, self.dunes, 900.0)
        p, own = self.p, np.array(v.pal.color("main"))
        late = step(p, .1, 1)
        zenith = np.array([.20, .38, .66]) * (1 - .55 * late) + own * .05
        low = np.array([.97, .82, .62]) * (1 - late) + np.array([1.0, .55, .34]) * late
        e = .05 + .004 * g.y
        slope = [(self.dunes(g.x + dx * e, g.y + dy * e) - self.dunes(g.x - dx * e, g.y - dy * e)) / (2 * e) for dx, dy in ((1, 0), (0, 1))]
        low_, fine, soft = noise(self.seed)
        near = np.clip(.02 / np.maximum(g.pixel, 1e-4), 0, 1)
        ripple = np.sin(TAU * (g.x * .9 + .5 * g.y + .22 * wrapped(g.x, g.y, soft, 13.0) + .02 * t) / .19) * near * .16 * np.exp(-g.y / 30)
        gx, gy = slope[0] + ripple, slope[1] + .5 * ripple
        high = .52 - .34 * late                                             # the sun sinks: the shadows grow
        sun = np.array([-math.cos(high) * .93, math.cos(high) * .37, math.sin(high)])
        long = np.sqrt(1 + gx * gx + gy * gy)
        lit = np.clip((-gx * sun[0] - gy * sun[1] + sun[2]) / long, 0, 1)
        lit = lit * (1 - .85 * step_(-(slope[0] * -sun[0] + slope[1] * -sun[1]) * -1, sun[2] / .93, sun[2] / .93 + .25))
        warm = (np.array([.98, .72, .42]) * .88 + own * .12) * (1 - .10 * late)
        cool = np.array([.36, .25, .30]) * (1 - .35 * late) + own * .06
        c = cool + (warm * np.array([1.06, 1.0, .95]) - cool) * (np.clip(1.5 * lit, 0, 1) ** .9)[..., None]
        c = c * (1 + .05 * wrapped(g.x, g.y, fine, 3.0) * near)[..., None]
        prints, shade = np.zeros_like(g.x), np.zeros_like(g.x)
        for x, y, made, k in self.tracks():
            there = self.filled(y, made)
            if there <= 0:
                continue
            far = np.abs(g.y - y) < .6
            if far.any():
                A, B = (g.x[far] - x) / .13, (g.y[far] - y) / .30
                hole = step_(1.25 - np.hypot(A, B), 0, .45)
                rim = step_(1.7 - np.hypot(A - .35, B), 0, .4) * (1 - hole)
                prints[far] = np.maximum(prints[far], hole * there)
                shade[far] = np.maximum(shade[far], rim * there)
        c = c * (1 - .55 * prints)[..., None] + (.13 * shade)[..., None]
        haze = (1 - np.exp(-g.y / 260))[..., None]
        c = c + (low * .95 - c) * haze
        blow = np.clip(wrapped(g.x + 7 * t, g.y + 2 * t, low_, 60.0) * .5 + .2, 0, 1) * np.clip(g.y / 60, 0, 1) * .30 * (1 + .6 * step(p, .25, .5))
        c = c + (low - c) * blow[..., None]
        up = np.clip(g.up, 0, 1)
        sky = low + (zenith - low) * (1 - np.exp(-up * 5.5))[..., None]
        d = np.hypot(g.px + .33, (g.up - (.30 - .20 * late)))
        sky = sky + np.array([1, .74, .44]) * (.40 * np.exp(-d * 6) + 1.6 * np.clip((.034 - d) * 240, 0, 1))[..., None]
        return g.finish(c, sky)

    # ---------------------------------------------------------------- the lake
    LAKE_EYE, LAKE_PITCH, BOAT = 2.7, math.radians(9.0), (1.0, 11.5)
    DEEPEST = (-6.0, 34.0)

    def bed(self, x, y):
        """The ground under the lake, m; 0 is its deepest place"""
        soft = noise(self.seed)[2]
        d = np.hypot((x - self.DEEPEST[0]) * .8, y - self.DEEPEST[1])
        return 2.05 * np.tanh(.0054 * d ** 1.4) + .06 * wrapped(x, y, soft, 60.0) + .12

    def level(self, p):
        return 1.75 - 1.95 * step(p, .06, .80) ** .8

    def draw_lake(self, v, t, a):
        per = balls.fine(v, 1.1)
        if per:
            balls.lay(v, *self.floor_(v, t, per), a, room=v.room)
        x, y = self.BOAT
        ground = float(self.bed(np.array([[x]], F), np.array([[y]], F))[0, 0])
        water = self.level(self.p)
        draft = .28
        afloat = step(water - ground - draft, -.02, .12)
        z = max(ground, water - draft) + .03 * math.sin(1.1 * t) * afloat
        X, Y, m = spot(x, y, z, self.LAKE_EYE, self.LAKE_PITCH)
        lean = .025 * math.sin(.9 * t + 1) * afloat + .20 * (1 - step(water - ground - draft, -.18, .02))
        self.boat(v, X, Y, m, lean, a, afloat, step(self.p, .35, .95))
        f = 1 - step(self.p, .72, .84)                                      # the last light on the water
        if f > 0:
            dx, dy = self.DEEPEST
            X, Y, m = spot(dx, dy - 2, max(water, .1), self.LAKE_EYE, self.LAKE_PITCH)
            with lit(v):
                v.spark(X + 6 * math.sin(.4 * t), Y, a * f, 1.1, "light")

    def boat(self, v, X, Y, m, lean, a, afloat, old):
        """A rowing boat from its side and a little from above; (X, Y): under its middle, m: units for a metre"""
        L, H = 2.15, .62                                                     # half its length, its height, m
        to = lambda q: put([(x * m, y * m) for x, y in q], X, Y, lean)
        sheer = lambda x: -H * (1 + .38 * (x / L) ** 2)                       # its upper edge
        keel = lambda x: -.62 * H * abs(x / L) ** 3.2
        s = np.linspace(-L, L, 33)
        own = v.pal.mix("main", (.62, .60, .56), .25 + .6 * old)
        dark, pale = v.pal.mix(own, (0, 0, 0), .55), v.pal.mix(own, (1, 1, 1), .28)
        if afloat < .95:                                                       # its shadow on the ground
            v.path([(X + 1.12 * L * m * math.cos(w) + .5 * m, Y + .05 * m + .22 * m * math.sin(w)) for w in np.linspace(0, TAU, 33)], 0, "text", 1, closed=True, fill=(.05, .03, .02), fill_a=.42 * a * (1 - afloat))
        else:
            v.path([(X + x * m, Y - .25 * m - .55 * m * sheer(x) * -1 * .5 + .55 * m) for x in s] + [(X + x * m, Y - .20 * m) for x in s[::-1]], 0, "text", 1, closed=True, fill=dark, fill_a=.30 * a)
        back = [(x, sheer(x) - .20 * (1 - (x / L) ** 2)) for x in s]              # the far side, from inside
        v.path(to(back + [(x, sheer(x)) for x in s[::-1]]), .6, dark, a, closed=True, fill=v.pal.mix(own, (0, 0, 0), .62), fill_a=a)
        for x in (-1.05, .15, 1.2):                                              # benches
            v.path(to([(x - .13, sheer(x) - .03), (x + .13, sheer(x) - .03), (x + .10, sheer(x) - .17), (x - .16, sheer(x) - .17)]), .4, dark, a, closed=True, fill=v.pal.mix(own, (.55, .42, .30), .6), fill_a=a)
        hull = [(x, sheer(x)) for x in s] + [(x, keel(x)) for x in s[::-1]]
        v.path(to(hull), .8, dark, a, closed=True, fill=own, fill_a=a)
        for k in (1, 2, 3):                                                      # planks
            v.path(to([(x, sheer(x) + (keel(x) - sheer(x)) * k / 4) for x in s]), .7, dark, .75 * a)
        v.path(to([(x, sheer(x) + .01) for x in s]), .07 * m, pale, a, cap=True)
        for k in range(26):                                                      # the paint comes off
            q = self.chance[500 + 3 * k:503 + 3 * k]
            if old > .15 + .8 * q[2]:
                x = (2 * q[0] - 1) * .9 * L
                y = sheer(x) + (keel(x) - sheer(x)) * (.15 + .7 * q[1])
                n = .05 + .10 * q[2]
                v.path(to([(x - n, y), (x - .3 * n, y - .03), (x + n, y - .01), (x + .5 * n, y + .03)]), 0, "text", 1, closed=True, fill=(.46, .37, .28), fill_a=.9 * a)
        if afloat < .6:                                                         # an oar against it
            v.path(to([(-1.5, sheer(-1.5) - .30), (.9, .0)]), .055 * m, (.52, .42, .32), a * (1 - afloat), cap=True)
            v.path(to([(.70, -.10), (1.15, .10), (1.05, .20), (.62, -.02)]), 0, "text", 1, closed=True, fill=(.52, .42, .32), fill_a=a * (1 - afloat))

    def floor_(self, v, t, per):
        g = Ground(v, per, self.LAKE_EYE, self.LAKE_PITCH, lambda x, y: self.bed(x, y) * step_(y, 0, 1), 700.0)
        p, own = self.p, np.array(v.pal.color("main"))
        level, (low_, fine, soft) = self.level(p), noise(self.seed)
        # where the eye meets the water before it meets the ground
        dry = step(p, .25, .95)
        zenith = np.array([.30, .50, .74]) * (1 - dry) + np.array([.58, .60, .60]) * dry + own * .05
        low = np.array([.86, .90, .90]) * (1 - dry) + np.array([.96, .84, .66]) * dry
        depth = level - g.z
        x, y = g.x, g.y
        near = np.clip(.045 / np.maximum(g.pixel, 1e-4), 0, 1)
        since = np.clip(-depth / .55, 0, 1)                                     # how long it has been dry
        big, small = mud(self.seed)
        warp = .09 * wrapped(x, y, soft, 3.5)
        d1, d2 = wrapped(x + warp, y - warp, big, 7.0), wrapped(x - warp, y + warp, small, 7.0)
        wide = .055 * step_(since, .12, .9)
        crack = np.maximum(step_(wide - d1, 0, .012 + 1.2 * g.pixel), .55 * step_(.22 * wide - d2, 0, .010 + 1.2 * g.pixel)) * near
        curl = step_(.10 - d1, 0, .10) * step_(since, .3, 1) * near              # the edges of the plates rise and catch the light
        mud_ = np.array([.66, .54, .40]) * .92 + own * .08
        wet = np.array([.25, .20, .16])
        c = wet + (mud_ - wet) * step_(since, .02, .55)[..., None]
        c = c * (1 + .10 * wrapped(x, y, fine, 5.0) + .07 * wrapped(x, y, low_, 23.0))[..., None] * (1 + .22 * curl)[..., None]
        c = c * (1 - .80 * crack)[..., None]
        flat = np.clip(self.LAKE_EYE / np.hypot(y, x), .01, 1)
        wave = wrapped(x + .3 * t, y * .35 + .5 * t, fine, 11.0) * np.exp(-y / 70)
        mirror = .10 + .85 * (1 - np.clip(flat + .05 * wave, 0, 1)) ** 4
        look = low + (zenith - low) * (1 - np.exp(-(flat * 1.4 + .05 + .05 * wave) * 5))[..., None]
        body = np.array([.07, .24, .28]) * .9 + own * .10
        water = body + (look - body) * np.clip(mirror, 0, 1)[..., None]
        over = step_(depth + .006 * wave, 0, .05)[..., None]
        shine = np.exp(-(depth / .05) ** 2) * np.clip(1 - since * 6, 0, 1) * (level > .02)
        c = c + (water - c) * over + (.10 * shine)[..., None]
        c = c + (low * .94 - c) * (1 - np.exp(-np.maximum(y - 25, 0) / 240))[..., None]
        up = np.clip(g.up, 0, 1)
        far = .030 + .012 * wrapped(g.px * 9, np.zeros_like(g.px), low_, 9.0)       # hills at the other side
        sky = low + (zenith - low) * (1 - np.exp(-up * 5))[..., None]
        sky = sky + (low * .72 + own * .08 - sky) * (.75 * step_(far - g.up, 0, .004))[..., None]
        return g.finish(c, sky)

    # ---------------------------------------------------------------- the well
    TURNS = 4                                                                    # buckets
    TOP, BOTTOM, WALL = -58.0, 128.0, 30.0                                          # of the shaft

    def water(self, k):
        """How high the water stands (y) while bucket k goes down; the last one finds none"""
        return (34.0, 66.0, 98.0, self.BOTTOM + 8)[k]

    def bucket(self, p):
        """-> y of the bucket, the number of its journey, 0 .. 1 how full it is, how far it is in its journey"""
        k = min(self.TURNS - 1, int(p * self.TURNS))
        f = p * self.TURNS - k
        up, down = self.TOP - 4, min(self.water(k) + 6, self.BOTTOM - 9)
        if k == self.TURNS - 1:
            y = up + (down - up) * step(f, .06, .50)
            return y, k, 0.0, f
        y = up + (down - up) * (step(f, .06, .42) - step(f, .52, .94))
        return y, k, (1.0, .62, .25)[k] * step(f, .44, .50), f

    def draw_well(self, v, t, a):
        with view(v):
            self.shaft(v, t)

    def shaft(self, v, t):
        p, W_ = self.p, self.WALL
        y, k, full, f = self.bucket(p)
        level = self.water(k) + ((self.water(k + 1) - self.water(k)) * step(f, .46, .98) if k < self.TURNS - 1 else 0)
        dry = step(p, .1, .85)
        sky = v.pal.mix(v.pal.mix("background", "light", .22), (.80, .58, .36), .30 * dry)
        v.path([(-186, -146), (186, -146), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=sky)
        v.glow(118, -112, 120, .35, "light")
        v.dot(118, -112, 13, v.pal.mix("accent", (1.0, .82, .46), .75), .95)
        earth = v.pal.mix((.40, .29, .20), "background", .25)
        v.path([(-186, -34), (186, -34), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=earth)
        for n in range(5):                                                       # layers
            top = [(x, -34 + 12 + 34 * n + 4 * math.sin(.021 * x + 2 * n) + 2 * math.sin(.06 * x + n)) for x in np.linspace(-186, 186, 40)]
            v.path(top + [(186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix(earth, ((.30, .20, .14), (.52, .42, .30))[n % 2], .55))
        for n in range(110):
            q = self.chance[3 * n:3 * n + 3]
            x, z = -184 + 368 * q[0], -20 + 164 * q[1]
            if abs(x) > W_ + 16:
                v.path(arc(x, z, 1.5 + 4 * q[2], q=.7, n=9), 0, "main", 1, closed=True, fill=v.pal.mix(earth, (.62, .55, .46), .30 + .4 * q[2]), fill_a=.8)
        damp = v.pal.mix(earth, (.10, .20, .26), .75)                                # the ground water reaches as high as in the shaft
        line = [(x, level + (5 + 4 * math.sin(.03 * x)) * step(abs(x), W_, 90)) for x in np.linspace(-186, 186, 60)]
        v.path(line + [(186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=damp, fill_a=.62)
        v.path([(-W_, -52), (W_, -52), (W_, self.BOTTOM), (-W_, self.BOTTOM)], 0, "main", 1, closed=True, fill=(.045, .04, .05))
        if level < self.BOTTOM:
            wave = lambda x: level + .8 * math.sin(.25 * x + 3 * t)
            blue = v.pal.mix((.16, .46, .60), "main", .25)
            v.path([(x, wave(x)) for x in np.linspace(-W_, W_, 25)] + [(W_, self.BOTTOM), (-W_, self.BOTTOM)], 0, "main", 1, closed=True, fill=blue, fill_a=.9)
            v.path([(x, wave(x)) for x in np.linspace(-W_, W_, 25)], 1.2, "text", .8)
            v.glow(0, level + 4, 40, .30, "light")
        stone = v.pal.mix("steel", (.62, .58, .52), .6)
        for side in (-1, 1):                                                       # the wall of the shaft
            for n in range(16):
                z = self.TOP + 4 + n * (self.BOTTOM - self.TOP) / 16
                q = self.chance[400 + n + 20 * (side > 0)]
                h = (self.BOTTOM - self.TOP) / 16
                tone = v.pal.mix(stone, (0, 0, 0), .15 + .25 * q + .22 * (z > level))
                v.path(box(side * (W_ + 7), z + h / 2, 14, h - 1, 2.5), .5, v.pal.mix(stone, (0, 0, 0), .65), 1, closed=True, fill=tone)
        if k >= 1:                                                                  # how high it once stood
            for n in range(1, k + 1):
                v.lines([((s * W_, self.water(n - 1)), (s * (W_ - 7), self.water(n - 1) + 1)) for s in (-1, 1)], 1.6, (.75, .78, .74), .55)
        if dry > .5:                                                                # the ground opens
            for n in range(12):
                x = -176 + 32 * n + 10 * self.chance[600 + n]
                if abs(x) > W_ + 18:
                    deep = 26 * step(dry, .5 + .3 * self.chance[620 + n], 1)
                    v.path([(x, -34), (x + 3, -34 + .4 * deep), (x - 1, -34 + .7 * deep), (x + 2, -34 + deep)], 1.6, (.08, .05, .04), .8)
        for n in range(46):                                                         # the grass withers
            x = -180 + 360 * self.chance[640 + n]
            if abs(x) > W_ + 16:
                g = v.pal.mix((.36, .60, .28), (.72, .58, .34), step(dry, .1 + .4 * self.chance[700 + n], .5 + .5 * self.chance[700 + n]))
                h = (9 + 6 * self.chance[760 + n]) * (1 - .45 * dry)
                v.lines([((x + s, -33.5), (x + 2.4 * s + (1.5 + 3 * dry) * math.sin(.8 * t + n), -34 - h)) for s in (-1.5, 0, 1.5)], .9, g, .95)
        floor = self.BOTTOM
        for n in range(9):                                                            # what lies at the bottom
            x = -24 + 6 * n + 3 * self.chance[800 + n]
            v.path(arc(x, floor - 1.5, 4 + 2 * self.chance[810 + n], math.pi, TAU, .8, 11), 0, "main", 1, closed=True, fill=v.pal.mix(stone, (0, 0, 0), .35 + .2 * self.chance[820 + n]))
        wood, dark = self.wood(v), self.wood(v, .5)
        for s in (-1, 1):                                                              # the roof, its posts and the windlass
            v.path(box(s * (W_ + 5), -82, 5, 58), .6, dark, 1, closed=True, fill=wood)
        v.path([(-W_ - 22, -108), (0, -134), (W_ + 22, -108), (W_ + 18, -104), (0, -128), (-W_ - 18, -104)], .7, dark, 1, closed=True, fill=self.wood(v, .22))
        turn = (y - self.TOP) / 5.0
        v.path(box(0, -88, 2 * W_ + 8, 9, 3), .6, dark, 1, closed=True, fill=wood)
        v.lines([((x, -92.5), (x + 3, -83.5)) for x in np.arange(-9, 10, 3.2) + (turn % 1)], 1, dark, .8)
        hx, hy = W_ + 14, -88
        cx, cy = hx + 11 * math.cos(turn), hy + 11 * math.sin(turn)
        v.path([(W_ + 4, -88), (hx, hy), (cx, cy), (cx + 8, cy)], 2.6, self.metal(v), 1, cap=True)
        v.path([(0, -84), (0, y - 11)], 1.3, (.78, .68, .50), 1)
        tilt = .30 * step(f, .50, .56) if k == self.TURNS - 1 else .04 * math.sin(2.2 * t)
        to = lambda q: put(q, 0, y, tilt)
        if full > 0 and .52 < f < .97:                                                   # it drips
            for n in range(3):
                d = (2.1 * t + n / 3) % 1
                v.dot(-5 + 5 * n, y + 9 + 60 * d * d, 1.0, "light", .9 * (1 - d) * (y + 9 + 60 * d * d < level))
        v.path(to([(-9, -9), (-7, 8), (7, 8), (9, -9)]), .8, dark, 1, closed=True, fill=self.wood(v, .1))
        v.path(to([(-8.6, -5), (8.6, -5)]), 1.6, self.metal(v), 1)
        v.path(to([(-7.6, 4), (7.6, 4)]), 1.6, self.metal(v), 1)
        v.path(to([(-9, -9), (0, -15), (9, -9)]), 1.1, self.metal(v), 1)
        if full > 0:
            v.path(to([(-8.4, -9 + 9 * (1 - full)), (8.4, -9 + 9 * (1 - full)), (8.0, -5 + 9 * (1 - full)), (-8.0, -5 + 9 * (1 - full))]), 0, "main", 1, closed=True, fill=v.pal.mix((.30, .66, .82), "light", .3), fill_a=.95)
        v.spark(0, y - 9, .35 + .65 * full, .6 + .8 * full, "light" if full else "accent")
        meets = [(k_ + (.50 if k_ == self.TURNS - 1 else .40)) / self.TURNS for k_ in range(self.TURNS)]
        if k == self.TURNS - 1 and f > .5:                                               # dust instead of a splash
            d = (f - .5) * self.seconds / self.TURNS
            for n in range(14):
                w = math.pi * (1.05 + .9 * self.chance[840 + n])
                q = 18 * (1 - math.exp(-2.5 * d)) * (.5 + .6 * self.chance[860 + n])
                v.dot(q * math.cos(w), floor - 4 + .7 * q * math.sin(w), 1.6 + 1.4 * d, (.72, .62, .48), .5 * max(0, 1 - d / 1.6))
        v.tick(turn, hx, hy, "wood", .30, height=.3, name="windlass")
        v.tick(sum(p >= m for m in meets[:-1]), 0, self.water(min(k, 2)), "marimba", .9, height=.7 - .3 * k, name="splash")
        v.tick(float(p >= meets[-1]), 0, floor, "stone", 1, height=.2, name="bottom")


TAU = 2 * math.pi


def test():
    import cairo
    import colors
    import stage
    assert not Dryland.wrong({"what": "lake"}) and Dryland.wrong({"what": "sea"})
    q = Dryland({"what": "desert"}, Rng(3))
    x, y = np.meshgrid(np.linspace(-60, 60, 600), np.linspace(70, 160, 800))
    z = q.dunes(x.astype(F), y.astype(F))
    steep = np.hypot(np.gradient(z, x[0, 1] - x[0, 0], axis=1), np.gradient(z, y[1, 0] - y[0, 0], axis=0))
    assert np.quantile(steep, .99) < 1.7 * REPOSE and z.max() > 3, (np.quantile(steep, .99), z.max())
    q.p = 1.0
    assert max(q.filled(y, made) for _, y, made, _ in q.tracks()) < .05, "the wind takes all footprints"
    q.p = .3
    assert sum(q.filled(y, made) > .5 for _, y, made, _ in q.tracks()) > 5
    q = Dryland({"what": "lake"}, Rng(3))
    ground = float(q.bed(np.array([[q.BOAT[0]]], F), np.array([[q.BOAT[1]]], F))[0, 0])
    assert q.level(0) > ground + .5 and q.level(1) < q.bed(x.astype(F), (y - 70).astype(F)).min(), "all of it dries"
    q = Dryland({"what": "well"}, Rng(3))
    way = np.array([q.bucket(p)[0] for p in np.linspace(0, 1, 4000)])
    assert np.abs(np.diff(way)).max() < 1.0 and way.max() < q.BOTTOM and [q.water(k) for k in range(4)] == sorted(q.water(k) for k in range(4))
    pal = stage.Palette(colors.scheme("deep-water"))
    for what in Dryland.WHATS:
        q = Dryland({"what": what}, Rng(3))
        for t in (0, 5, 11, 30):
            s = cairo.ImageSurface(cairo.FORMAT_RGB24, 480, 270)
            q.draw(stage.View(cairo.Context(s), pal, 240, 135, 0, 0, .8, 1), t, min(1, t / q.seconds))
    print("drylands all right")


if __name__ == "__main__":
    test()
