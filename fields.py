"""The picture "field": what a formula says at every place, calculated pixel by pixel from the time alone.

Solids are signed distance functions, and a ray walks along them (sphere tracing, Hart 1996): melting, endless, tower, and the fractals mandelbulb, mandelbox, sponge, julia.
A small lamp flies around each solid; it is the light that falls on it, and it is heard as every light of avara is.
Gas and ink: clouds (absorption by Beer and Lambert, phase function by Henyey and Greenstein), marble and smoke (noise that is moved by noise; the noise is 1/f).
Plane geometry: hyperbolic (the tiling {7, 3} in the disk of Poincare), droste (a picture in itself, through the complex logarithm, as in Escher's "Print Gallery"), rose (stained glass:
the cells of Voronoi in rings). lensing: light rays that a black hole bends (Schwarzschild), with the disk of gas around it.
slime: agents that follow and leave a trail (Physarum, after Jones 2010); its states are calculated once.

python3 fields.py            checks each, and says how long an image takes
"""
import functools
import math

import cairo
import numpy as np

from forms import many
from pictures import Picture
from stage import cloud, picture_of, step

F = np.float32
WIDE, HIGH = 185, 150                # drawing units from the middle
SHARP = 1.5                          # pixels in a drawing unit, at most: 555 x 450
COARSE = .08                         # below it nobody looks: only the lamps are drawn (lights.py, paths.py, ticks.py)
LEAVE = 1.3                          # where the picture has faded into the space around it


def dot(a, b):
    return (a * b).sum(-1)


def unit(a):
    return a / np.sqrt(np.maximum(1e-12, dot(a, a)))[..., None]


def turn(x, y, a):
    """(x, y) turned by a"""
    c, s = np.cos(a), np.sin(a)
    return c * x - s * y, s * x + c * y


def smin(a, b, k):
    """The smaller of two distances, with a seam that flows (polynomial, Quilez)"""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def length(*x):
    return np.sqrt(sum(q * q for q in x))


@functools.lru_cache(4)
def paper(seed):
    """1/f noise, 256 x 256, that fits to itself; from 10 on without the fine parts: for flows"""
    return cloud(256, 96 if seed < 10 else 22, seed).astype(F)


def noise(x, y, seed=0):
    """1/f noise at any place; it repeats after 1. Standard deviation 1"""
    a = paper(seed)
    x, y = x * 256, y * 256
    i, j = np.floor(y).astype(int), np.floor(x).astype(int)
    f, g = (y - i).astype(F), (x - j).astype(F)
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    i0, i1, j0, j1 = i & 255, (i + 1) & 255, j & 255, (j + 1) & 255
    return (a[i0, j0] * (1 - g) + a[i0, j1] * g) * (1 - f) + (a[i1, j0] * (1 - g) + a[i1, j1] * g) * f


@functools.lru_cache(1)
def steam():
    """1/f noise in space, 48 x 48 x 48, that fits to itself; standard deviation 1"""
    from rng import Rng
    n, few = 48, 20
    f = np.fft.fftfreq(few) * few
    a, b, c = np.meshgrid(f, f, f, indexing="ij")
    far = length(a, b, c)
    i = f.astype(int) % n
    whole = np.zeros((n, n, n), complex)
    whole[np.ix_(i, i, i)] = np.exp(2j * math.pi * many(Rng(91), few, few, few)) / np.maximum(1, far) ** 1.5 * (far > 0)
    x = np.fft.ifftn(whole).real
    return (x / x.std()).astype(F)


def gas(p):
    a, q = steam(), p * 48
    i = np.floor(q).astype(int)
    f = (q - i).astype(F)
    f = f * f * (3 - 2 * f)
    lo, hi = i % 48, (i + 1) % 48
    out = 0
    for u in (0, 1):
        for v in (0, 1):
            w = (f[..., 0] if u else 1 - f[..., 0]) * (f[..., 1] if v else 1 - f[..., 1])
            x, y = (hi if u else lo)[..., 0], (hi if v else lo)[..., 1]
            out = out + w * (a[x, y, lo[..., 2]] * (1 - f[..., 2]) + a[x, y, hi[..., 2]] * f[..., 2])
    return out


# ---- solids: at(p, t) -> distance, and a number 0 .. 1 that chooses the color

def melting(p, t):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    near = .5 - .5 * math.cos(2 * math.pi * t / 17)          # they come together, and part
    far = 1.02 - .62 * near
    out, tone = None, None
    for k in range(4):
        a = .37 * t + k * math.pi / 2
        q = x - far * math.cos(a), y - far * .75 * math.sin(a), z - .35 * far * math.sin(2 * a + k)
        b, c = turn(q[0], q[1], .5 * t + k)
        c, d = turn(c, q[2], .4 * t)
        if k == 0:
            s = length(*(np.maximum(np.abs(e) - .24, 0) for e in (b, c, d))) - .05
        elif k == 1:
            s = length(b, c, d) - .37
        elif k == 2:
            s = length(length(b, c) - .31, d) - .115
        else:
            s = (np.abs(b) + np.abs(c) + np.abs(d) - .47) * .577 - .03
        w = np.exp(-6 * s)
        out = s if out is None else smin(out, s, .08 + .42 * near)
        tone = (w * k / 3, w) if tone is None else (tone[0] + w * k / 3, tone[1] + w)
    return out, tone[0] / tone[1]


def endless(p, t):
    q = np.mod(p + 1, 2) - 1
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    ball = length(x, y, z) - .36
    rods = np.minimum(np.minimum(length(x, y), length(y, z)), length(x, z)) - .055
    return smin(ball, rods, .22), np.clip((ball + .05) * 4, 0, 1)


def tower(p, t):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    x, z = turn(x, z, .85 * y + .22 * t)
    w = .43 - .11 * y
    a, b = np.abs(x) - w, np.abs(z) - w
    d = np.minimum(np.maximum(a, b), 0) + length(np.maximum(a, 0), np.maximum(b, 0)) - .05
    floors = .5 + .5 * np.cos(y * 2 * math.pi * 7)
    d = np.maximum(d - .022 * floors ** 4, np.abs(y) - 1.22)
    return d * .72, np.where(floors > .5, .75, .15).astype(F)


def bulb(p, t):
    """The set of Mandelbrot with powers of triplets: White and Nylander's way"""
    n = 8 - 2.6 * math.cos(2 * math.pi * t / 60)
    z, r = p, length(p[..., 0], p[..., 1], p[..., 2])
    dr, trap, live = np.ones_like(r), np.full_like(r, 9), np.ones(r.shape, bool)
    for _ in range(6):
        live &= r < 2
        s = np.maximum(r, 1e-6)
        a, b = np.arccos(np.clip(z[..., 1] / s, -1, 1)) * n, np.arctan2(z[..., 2], z[..., 0]) * n
        m = np.minimum(s, 2.0) ** (n - 1)
        dr = np.where(live, m * n * dr + 1, dr)
        m = m * np.minimum(s, 2.0)
        q = np.stack([m * np.sin(a) * np.cos(b), m * np.cos(a), m * np.sin(a) * np.sin(b)], -1) + p
        z = np.where(live[..., None], q, z)
        r = length(z[..., 0], z[..., 1], z[..., 2])
        trap = np.minimum(trap, r)
    return np.where(r > 1, .5 * np.log(np.maximum(r, 1.0001)) * r / dr, 0).astype(F), np.clip(trap * 1.25 - .1, 0, 1)


def box(p, t):
    """The Mandelbox (Lowe): fold the box, fold the ball, enlarge, again and again"""
    s = 2.35 + .35 * math.cos(2 * math.pi * t / 50)
    big = 2 * (s + 1) / (s - 1) * .86
    p = p * big
    z, dr, trap = p, np.ones(p.shape[:-1], F), np.full(p.shape[:-1], 9, F)
    for _ in range(9):
        z = np.clip(z, -1, 1) * 2 - z
        r = dot(z, z)
        k = np.where(r < .25, 4.0, np.where(r < 1, 1 / np.maximum(r, .25), 1)).astype(F)
        trap = np.minimum(trap, r)
        z = z * (k * s)[..., None] + p
        dr = dr * k * abs(s) + 1
    return length(z[..., 0], z[..., 1], z[..., 2]) / dr / big - .0015, np.clip(np.sqrt(trap) * .9, 0, 1)


def sponge(p, t):
    """The sponge of Menger, by folding; the folds turn a little, and it becomes a cathedral"""
    a = .20 * math.sin(2 * math.pi * t / 23)
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    s, trap = 1.0, np.full(x.shape, 9, F)
    for k in range(5):
        x, y, z = np.abs(x), np.abs(y), np.abs(z)
        x, y = np.maximum(x, y), np.minimum(x, y)
        x, z = np.maximum(x, z), np.minimum(x, z)
        y, z = np.maximum(y, z), np.minimum(y, z)
        if k:
            y, z = turn(y, z, a)
        x, y, z = 3 * x - 1.7, 3 * y - 1.7, 3 * z
        z = np.where(z > .85, z - 1.7, z)
        s *= 3
        trap = np.minimum(trap, length(x, y, z) / 1.6)
    d = [np.abs(q) - .85 for q in (x, y, z)]
    return (length(*(np.maximum(q, 0) for q in d)) + np.minimum(np.maximum(np.maximum(d[0], d[1]), d[2]), 0)) / s * .9, np.clip(trap, 0, 1)


def julia(p, t):
    """A set of Julia in the quaternions, cut by our space"""
    a = 2 * math.pi * t / 41
    c = -.20 + .10 * math.cos(a), .68 + .08 * math.sin(a), .16 * math.cos(1.7 * a), .30 * math.sin(.7 * a + 1)
    q = [p[..., 0] * 1.15, p[..., 1] * 1.15, p[..., 2] * 1.15, np.zeros(p.shape[:-1], F)]
    d2, r2, trap = np.ones(p.shape[:-1], F), sum(e * e for e in q), np.full(p.shape[:-1], 9, F)
    live = np.ones(r2.shape, bool)
    for _ in range(10):
        live &= r2 < 16
        d2 = np.where(live, 4 * r2 * d2, d2)
        w = q[0] * q[0] - q[1] * q[1] - q[2] * q[2] - q[3] * q[3] + c[0], 2 * q[0] * q[1] + c[1], 2 * q[0] * q[2] + c[2], 2 * q[0] * q[3] + c[3]
        q = [np.where(live, a_, b_) for a_, b_ in zip(w, q)]
        r2 = sum(e * e for e in q)
        trap = np.minimum(trap, np.abs(q[1]) + .3 * np.abs(q[2]))
    r = np.sqrt(r2)
    return np.where(r2 > 1, .5 * r * np.log(np.maximum(r, 1.0001)) / np.sqrt(np.maximum(d2, 1e-9)) / 1.15, 0).astype(F) * .8, np.clip(trap * 3, 0, 1)


SOLIDS = dict(melting=(melting, 3.1, 0), endless=(endless, 0, 11), tower=(tower, 4.0, 0), mandelbulb=(bulb, 3.0, 0), mandelbox=(box, 3.3, 0), sponge=(sponge, 3.3, 0), julia=(julia, 3.1, 0))
FINE = dict(mandelbulb=1.2, mandelbox=1.2, sponge=1.3, clouds=.7)            # their pixels in a drawing unit, at most (they take long)
LENS = 2.1                           # how far the image plane is from the eye
FLAT = ("glass", "clouds", "marble", "smoke", "hyperbolic", "droste", "rose", "lensing", "slime")


def walk(solid, t, eye, ray, far, steps=70, eps=.0022):
    """Along each ray to the surface -> way, hit, how many steps it took (0 .. 1: narrow places take many)"""
    n = len(ray)
    s, used, hit = np.zeros(n, F), np.zeros(n, F), np.zeros(n, bool)
    on = np.arange(n)
    if far < 9:                                              # nothing is outside a ball of 1.75
        b = ray @ eye
        inside = b * b - eye @ eye + 1.75 ** 2
        on = on[inside > 0]
        s[on] = np.maximum(0, -b[on] - np.sqrt(inside[on]))
    for k in range(steps):
        if not len(on):
            break
        d, _ = solid(eye + ray[on] * s[on, None], t)
        near = d < eps * (.6 + s[on])
        hit[on[near]] = True
        used[on] = k / steps
        s[on] += np.where(near, 0, d)
        on = on[~near & (s[on] < far)]
    return s, hit, used


def slopes(solid, t, p, e=.0025):
    out = 0
    for k in ((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)):
        k = np.array(k, F)
        out = out + solid(p + k * e, t)[0][..., None] * k
    return unit(out)


CELLS = 130


@functools.lru_cache(1)
def real_sky():
    """The real stars down to magnitude 5.6 on a map of the sky with equal areas, as CELLS x CELLS cells: (place, brightness, color) of the brightest one in each"""
    import world
    s = world.stars()
    n = int(np.searchsorted(s["mag"], 5.6))
    p = s["place"][:n]
    at = np.stack([np.arctan2(p[:, 1], p[:, 0]) / (2 * math.pi) + .5, p[:, 2] * .5 + .5], -1) * CELLS
    cell = np.clip(np.floor(at).astype(int), 0, CELLS - 1)
    where, bright, tones = np.zeros((CELLS ** 2, 2)), np.zeros(CELLS ** 2), np.ones((CELLS ** 2, 3), F)
    for k in range(n - 1, -1, -1):                           # (the brightest ones last: they stay)
        i = cell[k, 1] * CELLS + cell[k, 0]
        where[i], bright[i], tones[i] = np.clip(at[k], cell[k] + .25, cell[k] + .75), min(2.6, .42 * 10 ** (.13 * (5.6 - s["mag"][k]))), world.star_tone(s["bv"][k])
    return where, bright, tones


class Field(Picture):
    """A world made of one formula: solids that melt together, fractals in space, clouds, ink, curved space, stained glass"""
    about = ("what: melting (rigid shapes flow into one: merging, cooperation, compromise), endless (a lattice without end: scale, repetition, data centers), tower (a twisted building: ambition, architecture), "
             "mandelbulb, mandelbox, sponge, julia (fractals in space: complexity out of a small rule, the inside of a thought, the unknown), clouds (weather, vagueness, dreams, the cloud), "
             "marble (ink in water: moods, mixing, art), smoke (fire, breath, what passes), hyperbolic (more and more room towards the edge: possibilities, infinity), "
             "droste (a picture in itself: self-reference, recursion, consciousness), rose (stained glass: light through many pieces, faith, craft, variety), "
             "glass (glass balls float over a sea at dusk: calm, clarity, transparency, fragile things), lensing (a black hole bends the light: gravity, what cannot be seen), slime (a slime mold finds its ways: networks, search, intelligence without a brain)")
    options = dict(what="melting")
    WHATS = list(SOLIDS) + list(FLAT)
    seconds, weather = 16.0, None

    @property
    def fills(self):
        return self.what in ("endless", "mandelbox", "glass", "clouds", "marble", "smoke", "droste", "lensing")

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "melting") not in cls.WHATS:
            out.append(f"field: 'what' is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.phase, self.seed = r.uniform(0, 40), 1 + r.below(1000)
        self.own = np.array([r.uniform() for _ in range(400)], F)

    def draw(self, v, t, u):
        a = step(t, 0, 1.6)
        per = abs(v.c.user_to_device_distance(1, 0)[0]) * v.z
        if a * v.a > .004 and per >= COARSE:
            self.lay(v, t, a, min(per, FINE.get(self.what, SHARP) * max(1.0, min(1.5, v.z))))
        for x, y, b, size, color in self.lamps(t):
            v.spark(x, y, a * b, size, color)

    # ---- the image

    def lay(self, v, t, a, per):
        light, cover = self.image(v.pal, t, per, v.room, v.bare)
        h, w = cover.shape
        n = grain()
        data = np.empty((h, w, 4), np.uint8)
        full = np.clip(cover, 0, 1)
        dither = np.tile(n, (h // 64 + 1, w // 64 + 1))[:h, :w]
        data[..., 3] = np.round(full * 255)
        for i in range(3):
            data[..., i] = np.minimum(np.clip(np.round(np.clip(light[..., 2 - i], 0, 1) * full * 255 + dither * (full > 0)), 0, 255), data[..., 3])
        s = cairo.ImageSurface.create_for_data(memoryview(data), cairo.FORMAT_ARGB32, w, h)
        c = v.c
        c.save()
        c.translate(*v.p(-v.room[0], -v.room[1]))
        c.scale(2 * v.room[0] * v.z / w, 2 * v.room[1] * v.z / h)
        c.set_source_surface(s, 0, 0)
        c.get_source().set_filter(cairo.FILTER_BILINEAR)
        c.paint_with_alpha(min(1, a * v.a))
        c.restore()
        s.finish()

    def image(self, pal, t, per, room=(WIDE, HIGH), bare=0.0):
        """-> color (rows, columns, 3), cover (rows, columns)"""
        w, h = max(8, round(2 * room[0] * per)), max(8, round(2 * room[1] * per))
        x = ((np.arange(w) + .5) / w * 2 - 1).astype(F) * (room[0] / HIGH)
        y = -((np.arange(h) + .5) / h * 2 - 1).astype(F) * (room[1] / HIGH)
        x, y = np.meshgrid(x, y)
        s = t + self.phase
        if self.what in SOLIDS:
            light, cover = self.solid(pal, s, x, y)
        else:
            light, cover = getattr(self, self.what)(pal, s, x, y)
        edge = (np.abs(x * HIGH / room[0]) ** 4 + np.abs(y * HIGH / room[1]) ** 4) ** .25                      # it has no frame: it fades into the space around it
        fade = np.clip((1 - edge) / .16, 0, 1)
        fade = fade * fade * (3 - 2 * fade)
        return light, cover * (fade + (1 - fade) * bare)

    def tones(self, pal, *names):
        return [np.array(pal.color(n) if isinstance(n, str) else n, F) for n in names]

    def ramp(self, pal, x, *names):
        """x 0 .. 1 through colors"""
        c = np.array(self.tones(pal, *names))
        x = np.clip(x, 0, 1) * (len(c) - 1)
        i = np.minimum(x.astype(int), len(c) - 2)
        f = (x - i)[..., None].astype(F)
        return c[i] * (1 - f) + c[i + 1] * f

    # ---- solids

    def eye(self, s):
        """-> place, and the axes to the right, up and forward"""
        _, far, deep = SOLIDS[self.what]
        if deep:                                             # through the middle of the free lanes
            p, look = np.array([1.0, 1.0, .55 * s], F), np.array([.22 * math.sin(.11 * s), .18 * math.sin(.083 * s), 1.0], F)
        else:
            a, b = .21 * s, .42 + .22 * math.sin(.13 * s)
            if self.what == "tower":
                a, b = .05 * s, .16
            p = far * np.array([math.cos(b) * math.sin(a), math.sin(b), -math.cos(b) * math.cos(a)], F)
            look = -p
        look = unit(look)
        right = unit(np.cross(np.array([0, 1, 0], F), look))
        return p, right, np.cross(look, right), look

    def lamp(self, s):
        """A small lamp flies around"""
        if self.what == "endless":
            p = self.eye(s)[0]
            return p + np.array([.62 * math.sin(.9 * s), .5 * math.sin(.67 * s + 1), 2.6 + .7 * math.sin(.4 * s)], F)
        r = 1.55 if self.what == "tower" else 1.45
        return r * np.array([math.cos(.8 * s), .55 * math.sin(.53 * s), math.sin(.8 * s)], F)

    def lamps(self, t):
        if self.what not in SOLIDS:
            return []
        s = t + self.phase
        eye, *axes = self.eye(s)
        q = self.lamp(s) - eye
        x, y, z = (float(q @ a) for a in axes)
        if z < .2:
            return []
        way = float(np.sqrt(q @ q))
        far, clear = .05, 1.0                                # is something between it and the eye?
        for _ in range(40):
            d = float(SOLIDS[self.what][0]((eye + q / way * far)[None].astype(F), s)[0][0])
            clear = min(clear, d / .03)
            far += max(d, .02)
            if far >= way or clear <= 0:
                break
        return [(HIGH * LENS * x / z, -HIGH * LENS * y / z, min(1, max(0, clear)), min(1.4, 2.6 / z), "accent")]

    def solid(self, pal, s, x, y):
        at, _, deep = SOLIDS[self.what]
        eye, right, up, look = self.eye(s)
        ray = unit(x[..., None] * right + y[..., None] * up + LENS * look).reshape(-1, 3).astype(F)
        way, hit, used = walk(at, s, eye, ray, deep or 7.0)
        light, cover = np.zeros((len(ray), 3), F), np.zeros(len(ray), F)
        if hit.any():
            r = ray[hit]
            p = eye + r * way[hit, None]
            n = slopes(at, s, p)
            tone = at(p, s)[1]
            sun = unit(right * -.5 + up * .75 - look * .55)
            lamp = self.lamp(s) - p
            near = dot(lamp, lamp)
            hollow = np.clip(1 - 1.35 * used[hit], .12, 1) ** 1.6                                # narrow places are dark
            out = np.clip(1 + dot(n, r), 0, 1) ** 3                                              # the rim
            base = self.ramp(pal, tone, "main", "light", pal.mix("accent", "light", .25)) if self.what == "melting" else self.ramp(pal, tone, pal.mix("main", "background", .25), "main", "light")
            day = np.clip(dot(n, sun), 0, 1)
            half = np.clip(dot(n, unit(sun - r)), 0, 1) ** 40
            glow = np.clip(dot(n, unit(lamp)), 0, 1) / (.35 + 1.6 * near)
            accent, white, deepc = self.tones(pal, "accent", "text" if pal.dark else (1, 1, 1), "background" if pal.dark else pal.mix("main", (0, 0, 0), .45))
            shade = ((.20 if pal.dark else .42) + .85 * day) * hollow
            c = base * np.minimum(shade, 1.15)[:, None] + deepc * np.clip(1 - shade, 0, 1)[:, None] * .55
            c = c + accent * (glow * hollow * 1.1)[:, None] + white * (.35 * half * hollow + .16 * out * hollow)[:, None]
            if self.what == "tower":                         # windows, some of them lit; they go on and off
                a, b = turn(p[:, 0], p[:, 2], .85 * p[:, 1] + .22 * s)
                along = np.where(np.abs(a) > np.abs(b), b, a) / (.43 - .11 * p[:, 1])
                i, j, side = np.floor(p[:, 1] * 7 + .5 + 20).astype(int), np.floor(along * 3.5 + 20).astype(int), (np.abs(a) > np.abs(b)) * 2 + (np.where(np.abs(a) > np.abs(b), a, b) > 0)
                own = self.own[(i * 37 + j * 101 + side * 57) % 400]
                pane = (np.abs(p[:, 1] * 7 + .5 - np.floor(p[:, 1] * 7 + .5) - .5) < .27) & (np.abs(along * 3.5 - np.floor(along * 3.5) - .5) < .30) & (np.abs(n[:, 1]) < .7)
                on = np.clip(3 * np.sin(own * 6.28 + s * (.12 + .3 * own)) - .6, 0, 1) * pane
                c = c * (1 - .9 * on)[:, None] + accent * (.95 * on)[:, None]
            light[hit] = c
            cover[hit] = np.clip(1.25 - way[hit] / deep, 0, 1) ** 1.5 if deep else 1
        return light.reshape(*x.shape, 3), cover.reshape(x.shape)

    # ---- gas and ink

    def clouds(self, pal, s, x, y):
        """A sea of clouds, with the sun behind it"""
        ray = unit(np.stack([x, y - .1, np.full_like(x, 1.5)], -1)).reshape(-1, 3)
        sun = unit(np.array([.5 * math.sin(.05 * s), .23, 1.0], F))
        g = .62
        c = ray @ sun
        phase = .30 + .24 * (1 - g * g) / (1 + g * g - 2 * g * c) ** 1.5
        drift = np.array([.004 * s, 0, .011 * s], F)

        def dense(p):
            high = np.clip(1 - np.abs(p[..., 1] + .80) / 1.0, 0, 1)                              # they lie in a layer
            return np.clip(gas(p * [.16, .20, .16] + drift) * .50 + 1.35 * high - .88, 0, 1) * (high > 0)
        through, glow = np.ones(len(ray), F), np.zeros(len(ray), F)
        start = 1.0 + .10 * np.tile(grain(), (x.shape[0] // 64 + 1, x.shape[1] // 64 + 1))[:x.shape[0], :x.shape[1]].ravel()
        for k in range(26):
            d = start + .17 * k * (1 + .035 * k)
            on = np.flatnonzero(through > .02)
            p = ray[on] * d[on, None]
            rho = dense(p)
            some = rho > .01
            on, p, rho = on[some], p[some], rho[some]
            if not len(on):
                continue
            deep = dense(p + sun * .16) * .16 + dense(p + sun * .42) * .3                        # what the light of the sun has gone through
            part = 1 - np.exp(-4.2 * rho * .17 * (1 + .07 * k))
            glow[on] += through[on] * part * (np.exp(-4.0 * deep) * phase[on] * 1.5 + .13)
            through[on] *= 1 - part
        a = 1 - through
        lit = glow / np.maximum(a, 1e-3)
        if pal.dark:
            color = self.ramp(pal, lit * .8, pal.mix("main", "background", .55), pal.mix("main", "silver", .45), pal.mix("light", "accent", .35), pal.mix("accent", "text", .55))
        else:                                                # by day: white, with colored shadows
            color = self.ramp(pal, lit * 1.1, pal.mix("main", "background", .30), pal.mix("main", "background", .65), pal.mix((1, 1, 1), "background", .3), (1, 1, 1))
        halo = np.exp(-(1 - c) * 260) * .95 + .25 * np.exp(-(1 - c) * 12)
        accent = self.tones(pal, pal.mix("accent", (1, 1, 1), .3))[0]
        halo = np.minimum(halo, 1)
        whole = a + (1 - a) * halo
        color = (color * a[:, None] + accent * ((1 - a) * halo)[:, None]) / np.maximum(whole, 1e-4)[:, None]
        return color.reshape(*x.shape, 3), whole.reshape(x.shape)

    def marble(self, pal, s, x, y):
        """Noise, moved by noise, that is moved by noise (Quilez)"""
        u, w = x * .042, y * .042
        k = .0016 * s
        a, b = noise(u + k, w, 1), noise(u, w - k, 2)
        c, d = noise(u + .017 * a + k, w + .017 * b, 2), noise(u + .017 * a, w + .017 * b + 1.4 * k, 1)
        z = noise(u + .022 * c, w + .022 * d - .6 * k, 3)
        color = self.ramp(pal, .5 + .23 * z + .10 * c, pal.mix("background", "main", .30), "main", "light", pal.mix("light", "text", .5))
        vein = np.exp(-(z - .35 * d) ** 2 / .018) * np.clip(.4 + .5 * a, 0, 1)
        accent, = self.tones(pal, "accent")
        return color * (1 - .8 * vein)[..., None] + accent * (.8 * vein)[..., None], np.ones_like(x)

    def smoke(self, pal, s, x, y):
        """A plume: each place is followed back along a flow without sources (the curl of a noise), to where its smoke came from"""
        px, py, h = x.copy(), y.copy(), .008
        for k in range(16):
            q = s - .18 * k
            u, w = px * .12, py * .12 - .020 * q
            e = noise(u, w, 11)
            grow = .10 * np.clip(py + 1.05, 0, 2)
            px = px - .18 * np.clip((noise(u, w + h, 11) - e) / h * .055, -1.6, 1.6) * grow * 1.6
            py = py - .18 * (.34 - np.clip((noise(u + h, w, 11) - e) / h * .055, -1.6, 1.6) * grow * 1.2)
        wide = .10 + .17 * np.clip(y + 1, 0, 2)
        rho = np.exp(-(px / wide) ** 2) * np.clip(.62 + .42 * noise(px * .25, py * .10 - .04 * s, 2), 0, 1.5) * np.clip(1.25 - .55 * (y + 1), 0, 1) * step_(y, -1.0, -.8)
        hot = np.exp(-np.clip(y + .95, 0, 3) * 2.4)
        color = self.ramp(pal, .25 + .55 * rho, "steel", "main", "light")
        accent, = self.tones(pal, "accent")
        return color * (1 - hot)[..., None] + accent * hot[..., None], 1 - np.exp(-2.6 * rho)

    # ---- glass

    def glass(self, pal, s, x, y):
        """Balls of glass over a sea: Snell bends each ray going in and coming out, Fresnel says how much is reflected. Exact, since a ray meets a ball where a square root says"""
        n = 1.45
        eye = np.array([.25 * math.sin(.07 * s), .50, -4.3], F)
        ray = unit(np.stack([x, y - .04, np.full_like(x, 1.9)], -1)).reshape(-1, 3).astype(F)
        k = np.arange(6)
        own = self.own[k * 7]
        balls = np.stack([-1.75 + .70 * k + .25 * np.sin(.19 * s + 5 * own), .52 + .30 * np.sin(1.9 * k + .5) + .10 * np.sin(.45 * s + 6 * own), .9 * np.cos(2.3 * k) + .5 * np.sin(.15 * s + 3 * k)], -1).astype(F)
        size = (.34 + .26 * own).astype(F)
        sun = unit(np.array([.30, .17, 1.0], F))
        horizon, low, high, deep, accent, white = self.tones(pal, pal.mix("accent", "light", .45), "main", pal.mix("main", "background", .72 if pal.dark else .35), pal.mix("main", "background" if pal.dark else (0, 0, 0), .55 if pal.dark else .3), "accent", (1, 1, 1))

        def sky(d):
            h = np.clip(d[:, 1], 0, 1)
            c = horizon * np.exp(-h * 7)[:, None] + low * (np.exp(-h * 2.2) - np.exp(-h * 7))[:, None] + high * (1 - np.exp(-h * 2.2))[:, None]
            q = np.clip(d @ sun, 0, 1)
            return c * .85 + accent * (.45 * q ** 24)[:, None] + white * (2.6 * q ** 5000)[:, None]

        def world(p, d):                                     # the sky, or the sea that reflects it
            c = sky(d)
            down = np.flatnonzero(d[:, 1] < -.002)
            if len(down):
                q, e = p[down], d[down]
                far = np.minimum((q[:, 1] + .45) / -e[:, 1], 60)
                u, w = q[:, 0] + far * e[:, 0], q[:, 2] + far * e[:, 2]
                calm = .10 / (1 + .10 * far)
                a, b = noise(u * .035 + .006 * s, w * .035, 11), noise(u * .05, w * .05 - .008 * s, 12)
                m = unit(np.stack([calm * a, np.ones_like(a), calm * b], -1))
                e2 = e - 2 * dot(e, m)[:, None] * m
                e2[:, 1] = np.abs(e2[:, 1])
                part = .04 + .96 * np.clip(1 - np.abs(dot(e, m)), 0, 1) ** 5
                c[down] = sky(e2) * part[:, None] + (deep * .55 + .10 * sky(e2)) * (1 - part)[:, None]
            return c

        def meet(p, d):                                      # -> way, which ball
            best, who = np.full(len(d), 1e9, F), np.full(len(d), -1)
            for i in k:
                o = p - balls[i]
                b = dot(o, d)
                q = b * b - dot(o, o) + size[i] ** 2
                t = -b - np.sqrt(np.maximum(q, 0))
                on = (q > 0) & (t > 1e-3) & (t < best)
                best[on], who[on] = t[on], i
            return best, who

        def fresnel(c, m):
            r0 = ((1 - m) / (1 + m)) ** 2
            return r0 + (1 - r0) * np.clip(1 - c, 0, 1) ** 5

        def light(p, d, left):
            c = world(p, d)
            way, who = meet(p, d)
            on = np.flatnonzero(who >= 0)
            if not len(on):
                return c
            e = d[on]
            at = p[on] + way[on, None] * e
            m = (at - balls[who[on]]) / size[who[on]][:, None]
            cos = -dot(e, m)
            back = fresnel(cos, n)
            mirror = e + 2 * cos[:, None] * m
            f = 1 / n
            into = f * e + (f * cos - np.sqrt(1 - f * f * (1 - cos * cos)))[:, None] * m
            long = -2 * dot(into, m) * size[who[on]]         # through the ball to its other side
            out = at + long[:, None] * into
            m2 = -(out - balls[who[on]]) / size[who[on]][:, None]
            cos2 = -dot(into, m2)
            free = into * n + (n * cos2 - np.sqrt(np.maximum(0, 1 - n * n * (1 - cos2 * cos2))))[:, None] * m2
            look = light if left else (lambda p, d, _: world(p, d))
            tint = np.exp(-long[:, None] * (1 - low * .75 - .2) * .55)                            # the glass has a color, and more of it where it is thick
            c[on] = look(at + 1e-3 * m, unit(mirror), left - 1) * back[:, None] + look(out - 1e-3 * m2, unit(free), left - 1) * tint * (1 - back)[:, None]
            return c
        c = light(np.broadcast_to(eye, ray.shape), ray, 1).reshape(*x.shape, 3)
        from scipy.ndimage import gaussian_filter, gaussian_filter1d
        shine = np.clip(c.max(2) - 1.0, 0, 3)                # what is brighter than white goes out to the sides, as in the lens of a wide film camera
        px = x.shape[0] / 300
        streak = gaussian_filter1d(shine, 26 * px, axis=1, truncate=3) * 2.2 + gaussian_filter(shine, 4 * px) * .7
        return np.clip(c, 0, 1) + (self.tones(pal, pal.mix("light", (1, 1, 1), .4))[0] * np.clip(streak, 0, .8)[..., None]), np.ones_like(x)

    # ---- plane geometry

    def hyperbolic(self, pal, s, x, y):
        """Seven-sided tiles, three at each corner, all of the same size: fold every place into the first tile"""
        p, q = 7, 3
        z = (x + 1j * y) / .985
        r = np.abs(z)
        inside = r < 1
        z = np.where(inside, z, 0)
        go = .62 * np.exp(1j * .16 * s) * math.sin(.07 * s + .8)                                 # a walk through the plane
        z = (z + go) / (1 + np.conj(go) * z)
        k = math.sqrt(math.cos(math.pi / q) ** 2 - math.sin(math.pi / p) ** 2)
        d, rad = math.cos(math.pi / q) / k, math.sin(math.pi / p) / k                            # the mirror: a circle that stands on the rim
        way = []
        for _ in range(26):
            sector = np.round(np.angle(z) / (2 * math.pi / p)).astype(int)
            turned = z * np.exp(-2j * math.pi / p * sector)
            over = np.abs(turned - d) < rad
            if not over.any():
                break
            w = turned - d
            w = d + rad * rad / np.conj(np.where(np.abs(w) < 1e-9, 1e-9, w))
            z = np.where(over, w * np.exp(2j * math.pi / p * sector), z)
            way.append((over, sector))
        middle = np.zeros(z.shape, complex)                                                      # the same mirrors backwards: where the middle of the tile lies
        for over, sector in reversed(way):
            w = middle * np.exp(-2j * math.pi / p * sector) - d
            middle = np.where(over, (d + rad * rad / np.conj(w)) * np.exp(2j * math.pi / p * sector), middle)
        code = np.abs(np.round(middle.real * 4000) * 7919 + np.round(middle.imag * 4000) * 104729).astype(int)
        a = np.angle(z * np.exp(-2j * math.pi / p * np.round(np.angle(z) / (2 * math.pi / p))))
        edge = np.abs(np.abs(z) * np.exp(1j * a) - d) - rad                                      # to the side of the tile
        own = self.own[code % 400]
        beat = np.clip(3 * np.sin(own * 6.283 + .5 * s) - 1.9, 0, 1)                             # now and then a tile lights up
        color = self.ramp(pal, .15 + .8 * own * (1 - .4 * np.abs(z)), pal.mix("main", "background", .45), "main", "light")
        accent, line, white = self.tones(pal, "accent", "background", "light")
        color = color * (1 - .9 * beat)[..., None] + accent * (.9 * beat)[..., None]
        color = color * (1 - .35 * np.clip(np.abs(z) / .3, 0, 1) ** 2)[..., None]
        fine = np.maximum(.012, 1.8 / x.shape[0] / np.maximum(1 - r * r, .02))                   # a line in a small tile is thin, but not thinner than a pixel
        seam = np.clip(1 - np.abs(edge) / np.minimum(fine, .09), 0, 1)
        color = color * (1 - seam)[..., None] + line * seam[..., None]
        ring = np.exp(-((r - 1) / .008) ** 2)
        color = color * (1 - ring)[..., None] + white * ring[..., None]
        return color, np.where(inside, 1.0, ring)

    def droste(self, pal, s, x, y):
        """A framed picture in which it hangs itself. The logarithm turns "smaller" into "along": then a slant makes the endless row into one spiral"""
        z = (x + .02) + 1j * (y + .01)
        z = np.where(np.abs(z) < 1e-6, 1e-6, z)
        small = 3.2
        q = math.log(small)
        w = np.log(z)
        w = w * (1 + 1j * q / (2 * math.pi))                                                     # Escher's slant: once around is one picture deeper
        w = w - .20 * s
        x, y = np.exp(w.real % q) * np.cos(w.imag), np.exp(w.real % q) * np.sin(w.imag)
        m = np.maximum(np.abs(x), np.abs(y))                                                     # into the ring between a square and the next smaller one
        for _ in range(2):
            big = m > small / math.sqrt(2) * 1.0
            x, y = np.where(big, x / small, x), np.where(big, y / small, y)
            m = np.maximum(np.abs(x), np.abs(y))
        x, y = x * math.sqrt(2) / small, y * math.sqrt(2) / small                                # now 1 / small .. 1
        m = np.maximum(np.abs(x), np.abs(y))
        a, b = x / .80, y / .80                                                                  # the picture: hills, a moon, a path
        color = self.ramp(pal, .5 + .5 * b, pal.mix("accent", "main", .35), "main", pal.mix("main", "background", .6))
        moon = np.hypot(a - .66, b - .66)
        accent, light, back, steel, main = self.tones(pal, "accent", "light", "background", "steel", "main")
        put = lambda c, new, f: c * (1 - f)[..., None] + new * f[..., None]
        color = put(color, accent, np.exp(-np.maximum(moon - .16, 0) * 9) * .7)
        color = put(color, light, (moon < .16) * 1.0)
        for k in range(3):
            hill = -.42 - .2 * k + .13 * np.sin(a * (2.4 + 1.3 * k) + 2 * k + 1) + .04 * np.sin(a * 9 + k)
            color = put(color, main * (.62 - .2 * k) + back * (.38 + .2 * k), np.clip((hill - b) * 60, 0, 1))
        frame = np.clip((m - .80) * 90, 0, 1)
        side = np.where(np.abs(x) > np.abs(y), x, y) * np.where(np.abs(x) > np.abs(y), -1, 1)
        wood = .55 + .35 * np.cos((m - .80) / .20 * 2 * math.pi) + .15 * np.sign(side)
        color = put(color, np.clip((accent * .8 + steel * .2) * wood[..., None], 0, 1), frame)
        return color, np.ones_like(m)

    @functools.cached_property
    def panes(self):
        """The middles of the pieces: rings, as in a rose window"""
        out, tone = [(0, 0)], [0]
        for ring, (r, n) in enumerate(((.17, 8), (.33, 16), (.50, 16), (.66, 32), (.82, 32), (.95, 48))):
            for k in range(n):
                a = 2 * math.pi * (k + .5 * (ring % 2)) / n
                out.append((r * math.cos(a), r * math.sin(a)))
                tone.append(1 + ring * 3 + k * 2 // (n // 8) % 2 + (ring == 3) * (k % 2))
        return np.array(out), np.array(tone)

    def rose(self, pal, s, x, y):
        from scipy.spatial import cKDTree
        middles, tone = self.panes
        p = np.column_stack([x.ravel(), y.ravel()]).astype(float)
        r = np.hypot(x, y).ravel()
        d, k = cKDTree(middles).query(p, k=2)
        apart = np.linalg.norm(middles[k[:, 0]] - middles[k[:, 1]], axis=1)
        lead = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * apart)                                       # to the line between two pieces
        lead = np.minimum(lead, .985 - r)
        k = k[:, 0]
        colors = np.array(self.tones(pal, "accent", "main", "light", pal.mix("main", "accent", .5), pal.mix("main", "light", .5), "accent", pal.mix("main", "background", .3)))
        base = colors[tone[k] * 3 % len(colors)]
        sun = np.array([1.1 * math.sin(.23 * s), .7 * math.sin(.31 * s + 1)])
        behind = np.exp(-((p - sun) ** 2).sum(1) / .55)                                          # the sun goes by behind the window
        flow = 1 + .13 * noise(p[:, 0] * .35 + .37 * self.own[k], p[:, 1] * .35, 1)              # glass is never even
        flash = np.clip(3 * np.sin(6.283 * self.own[k] + .7 * s) - 2.1, 0, 1)
        lit = (.34 + .62 * self.own[k + 7] * .5 + .85 * behind + .35 * flash) * flow
        color = base * np.minimum(lit, 1)[:, None] + np.clip(lit - 1, 0, 1)[:, None] * .7
        bevel = np.clip(1 - lead / .035, 0, 1)
        color = color * (1 - .45 * bevel)[:, None]
        px = 2 / x.shape[0]
        line = np.clip((.0085 + px * .5 - lead) / px, 0, 1)
        lead_color, = self.tones(pal, pal.mix("background", (0, 0, 0), .35) if pal.dark else pal.mix("text", "steel", .25))
        color = color * (1 - line)[:, None] + lead_color * line[:, None]
        return color.reshape(*x.shape, 3), np.clip((1.0 - r) / px + .5, 0, 1).reshape(x.shape)

    # ---- curved space

    def lensing(self, pal, s, x, y):
        """Each ray is bent by the hole: a = -3/2 h^2 r / |r|^5, in units of the radius of Schwarzschild; the disk of gas is thin and turns as Kepler says"""
        tilt = .17 + .05 * math.sin(.07 * s)
        eye = np.array([0, 15 * math.sin(tilt), -15 * math.cos(tilt)], F)
        look = unit(-eye)
        right = np.array([1, 0, 0], F)
        up = np.cross(look, right)
        v = unit(x[..., None] * right + y[..., None] * up + 1.75 * look).reshape(-1, 3).astype(F)
        p = np.broadcast_to(eye, v.shape).copy()
        h = np.cross(p, v)
        h2 = dot(h, h)
        n = len(v)
        color, through, fate = np.zeros((n, 3), F), np.ones(n, F), np.zeros(n, int)
        near = 15 - 9.5
        p += v * near
        on = np.arange(n)
        accent, warm, blue = self.tones(pal, "accent", pal.mix("accent", (1, 1, 1), .65), "light")
        for _ in range(130):
            q, w = p[on], v[on]
            r = length(q[:, 0], q[:, 1], q[:, 2])
            dt = np.clip(.11 * r, .05, .55)[:, None]
            half = w - .75 * dt * (h2[on] / r ** 5)[:, None] * q                                 # (leapfrog: half a kick, a step, half a kick)
            new = q + dt * half
            r1 = length(new[:, 0], new[:, 1], new[:, 2])
            w = half - .75 * dt * (h2[on] / np.maximum(r1, .3) ** 5)[:, None] * new
            cross = np.flatnonzero(q[:, 1] * new[:, 1] < 0)
            if len(cross):                                                                       # through the plane of the disk
                f = q[cross, 1] / (q[cross, 1] - new[cross, 1])
                at = q[cross] + (new[cross] - q[cross]) * f[:, None]
                d = length(at[:, 0], at[:, 2])
                some = (d > 2.6) & (d < 8)
                i, at, d = on[cross[some]], at[some], d[some]
                speed = np.sqrt(.5 / d)
                a = np.arctan2(at[:, 2], at[:, 0])
                rows = 0                                     # the gas is wound up by its own speed: two patterns take turns, so that it never winds too far
                for part in (0, .5):
                    f = (s / 24 + part) % 1
                    rows = rows + (1 - abs(2 * f - 1)) * noise((a - 24 * (f - .5) * speed / d * 2.2) / (2 * math.pi), d * .055 + part, 3)
                toward = speed * -np.sin(a) * -1
                boost = ((1 + toward * 1.0) / np.sqrt(1 - speed ** 2)) ** 3                      # brighter where it comes towards us
                heat = (2.6 / d) ** 1.3 * boost * np.clip(1 + .42 * rows, .1, 2.5) * np.clip((d - 2.6) * 2.5, 0, 1) * np.clip((8 - d) / 2.5, 0, 1)
                cover = np.clip(1.3 * heat, 0, .92)
                shine = np.clip(heat, 0, 1.6)[:, None]
                c = accent * np.clip(shine * 1.3, 0, 1) + (warm - accent) * np.clip(shine - .55, 0, 1)
                color[i] += (through[i] * cover)[:, None] * c
                through[i] *= 1 - cover
            p[on], v[on] = new, w
            gone = r1 < 1.02
            fate[on[gone]] = 1
            away = (r1 > 10.5) & (dot(new, w) > 0)
            on = on[~gone & ~away]
        ways = unit(v)                                       # the sky behind: stars and a veil, bent
        sky = np.stack([np.arctan2(ways[:, 0], ways[:, 2]) / (2 * math.pi), ways[:, 1] * .5], -1)
        cell = np.clip(np.floor((sky + .5) * CELLS).astype(int), 0, CELLS - 1)
        where, bright, tones = real_sky()
        cell = cell[:, 1] * CELLS + cell[:, 0]
        at = (sky + .5) * CELLS - where[cell]
        star = np.exp(-(at ** 2).sum(1) * 45 / np.maximum(1, bright[cell])) * bright[cell]
        starry = tones[cell] if pal.dark else blue
        veil = np.clip(.10 * noise(sky[:, 0], sky[:, 1], 2) + .05, 0, .3)
        free = (fate == 0) * through
        black = (fate == 1) * through
        star = np.clip(star, 0, 1)
        veil = np.minimum(veil, 1 - star)
        cover = np.clip(1 - through + free * (star + veil) + black, 0, 1)
        dark, = self.tones(pal, (0, 0, 0) if pal.dark else pal.mix("text", (0, 0, 0), .5))
        whole = color + starry * (free * star)[:, None] + blue * (free * veil)[:, None] + dark * black[:, None]
        return (whole / np.maximum(cover, 1e-4)[:, None]).reshape(*x.shape, 3), cover.reshape(x.shape)

    # ---- life

    @functools.cached_property
    def ways(self):
        return trails(self.seed)

    def slime(self, pal, s, x, y):
        from scipy.ndimage import map_coordinates
        film, food = self.ways
        f = min(max(0.0, (s - self.phase) / GROW), len(film) - 1.001)
        i = int(f)
        a = film[i] * (1 - (f - i)) + film[i + 1] * (f - i)
        h, w = a.shape
        at = [(1 - y) / 2 * h - .5, (x / (WIDE / HIGH) + 1) / 2 * w - .5]
        z = np.clip(map_coordinates(a, at, order=1, mode="nearest"), 0, 1)
        color = self.ramp(pal, z, "main", "main", "light", pal.mix("light", "text", .6))
        accent, = self.tones(pal, "accent")
        cover = np.clip(z * 1.9 - .10, 0, 1)
        for u, q in food:
            d = np.hypot(x - u, y - q)
            g = np.clip((.045 - d) * 60, 0, 1) + .5 * np.exp(-d * d / .008)
            g = np.clip(g, 0, 1)
            color, cover = color * (1 - g)[..., None] + accent * g[..., None], np.maximum(cover, g)
        return color, cover


def step_(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


@functools.lru_cache(1)
def grain():
    """Against bands in dark colors: 64 x 64, -.5 .. .5"""
    from rng import Rng
    return (many(Rng(78), 64, 64) - .5).astype(F)


FULL = 7.0                           # of the trail, where it smells best
GROW = .20                           # s between two states of the slime mold


@functools.lru_cache(4)
def trails(seed, count=9000, moments=170):
    """Physarum: each agent smells the trail ahead, to the left and to the right, turns to the strongest, goes on and leaves a trail, which spreads and fades (a leaky integrator)"""
    from scipy.ndimage import uniform_filter
    from rng import Rng
    r = Rng(seed)
    h, w = 180, 222
    food = [(1.0 * math.cos(2 * math.pi * (k + .3 * r.uniform()) / 7) * r.uniform(.6, 1), .8 * math.sin(2 * math.pi * (k + .3 * r.uniform()) / 7) * r.uniform(.6, 1)) for k in range(7)]
    bait = np.zeros((h, w), F)
    i, j = np.mgrid[0:h, 0:w]
    for x, y in food:
        bait += 2.2 * np.exp(-((j - (x / (WIDE / HIGH) + 1) / 2 * w) ** 2 + (i - (1 - y) / 2 * h) ** 2) / 90).astype(F)
    a, d = many(r, count) * 2 * math.pi, np.sqrt(many(r, count)) * 62
    x, y, a = w / 2 + d * np.cos(a), h / 2 + d * np.sin(a), a
    pool, trail, out = many(r, 1 << 16), np.zeros((h, w), F), []
    for m in range(moments):
        for _ in range(3):
            smell = []
            for side in (-.45, 0, .45):
                u, v = (x + 7 * np.cos(a + side)).astype(int) % w, (y + 7 * np.sin(a + side)).astype(int) % h
                q = trail[v, u]
                smell.append(q * np.exp(-q / FULL) + bait[v, u])          # (too much of it drives away: otherwise all end in one thick ring)
            left, ahead, right = smell
            coin = pool[(r.below(1 << 16) + (2 * r.below(9000) + 1) * np.arange(count)) & 65535]
            a = a + np.where((ahead >= left) & (ahead >= right), 0, np.where((ahead < left) & (ahead < right), np.where(coin < .5, .4, -.4), np.where(left > right, -.4, .4))) + .12 * (coin - .5)
            x, y = x + np.cos(a), y + np.sin(a)
            wall = (x < 6) | (x > w - 7) | (y < 6) | (y > h - 7)
            a = np.where(wall, np.arctan2(h / 2 - y, w / 2 - x) + coin - .5, a)
            x, y = np.clip(x, 5, w - 6), np.clip(y, 5, h - 6)
            trail += np.bincount(y.astype(int) * w + x.astype(int), minlength=h * w).reshape(h, w)
            trail = uniform_filter(trail, 3, mode="constant") * .88
        out.append(1 - np.exp(-trail / 4.5))
    return np.array(out, F), food


def test():
    import time
    from rng import Rng
    import colors
    import stage
    r = Rng(5)
    p = (many(r, 4000, 3) * 3 - 1.5).astype(F)
    q = p + ((many(r, 4000, 3) - .5) * .02).astype(F)
    for name, (at, _, _) in SOLIDS.items():                  # a ray must not go through a wall: from one place to another the distance changes by no more than the way between them
        a, b = at(p, 7.0)[0], at(q, 7.0)[0]
        way = np.linalg.norm(p - q, axis=1)
        steep = np.abs(a - b) / way
        out = (a > .02) & (b > .02)
        assert np.quantile(steep[out], .99) < 1.12, (name, np.quantile(steep[out], .99))
    from pictures import PICTURES
    for scheme in ("alasin", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        pal = stage.Palette(colors.scheme(scheme))
        for what in Field.WHATS:
            f = PICTURES["field"](dict(what=what), Rng(3))
            old = None
            begun = time.process_time()
            for t in (3.0, 3.033, 9.0):
                light, cover = f.image(pal, t, .3)
                assert np.isfinite(light).all() and np.isfinite(cover).all(), what
                assert cover.min() >= -1e-5 and cover.max() <= 1 + 1e-5 and .03 < cover.mean(), (what, cover.mean())
                assert max(cover[0].max(), cover[-1].max(), cover[:, 0].max(), cover[:, -1].max()) < .02, what + " has an edge"
                shown = light.clip(0, 1) * cover[..., None]
                if t == 3.033:
                    assert np.abs(shown - old).mean() < .06, (what, "jumps", np.abs(shown - old).mean())
                if t == 9.0:
                    assert np.abs(shown - old).mean() > .004, what + " stands still"
                old = shown
            assert (f.image(pal, 3.0, .3)[0] == f.image(pal, 3.0, .3)[0]).all()
            print(f"{what} {(time.process_time() - begun) / 3:.2f} s", end="; ", flush=True)
    print("\nfields all right")


if __name__ == "__main__":
    import pictures  # noqa: F401
    import fields
    fields.test()
