"""The picture "shore": waves come in, break, run up the sand and go back, as they always have. The sun sets, the stars come, it becomes day again, and the waves do not care.
Footprints are there at first; one wave takes them.

The waves are 7 s apart, about as in the sea, and slow down over the rising ground (C. Eckart's formula for the speed over any depth). They grow while they slow down
(Green's law), break where they are .78 as high as the water is deep, and run up the sand as a stone would that is thrown up a slope (Shen and Meyer). Sand that was wet dries
like a leaky integrator. Lengths in m: x along the shore, y out to the sea, z up.

  python3 shore.py       tests
"""
import functools
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
import balls
from archipelago import step_, surface, wrapped
from pictures import Picture
from rng import Rng
from stage import step

F = np.float32
G, PERIOD, SLOPE = 9.80665, 7.0, .055                          # m/s^2, s, rise of the ground for each m
SWELL = .62                                                   # m, the height of a wave far out
EYE, LENS, PITCH = np.array([0.0, -10.5, 2.6]), 300.0, math.radians(11.5)
DRY = 16.0                                                    # s
KEYS = (                                                      # part of the scene, zenith, horizon, light on things, height of the sun
    (.00, (.36, .55, .80), (.98, .80, .58), (1.0, .88, .72), .16), (.22, (.26, .34, .62), (1.0, .56, .30), (.92, .62, .46), .015), (.36, (.08, .11, .27), (.45, .28, .36), (.36, .32, .44), -.12),
    (.52, (.02, .03, .09), (.07, .10, .20), (.15, .18, .29), -.3), (.68, (.03, .05, .13), (.12, .16, .28), (.18, .21, .32), -.3), (.82, (.22, .30, .55), (.96, .62, .52), (.66, .56, .58), -.05),
    (1.0, (.40, .62, .88), (.95, .88, .78), (1.0, .95, .86), .22))


@functools.lru_cache(1)
def travel():
    """How long a wave needs from y to the edge of the water, and how high it is there -> y, s, m"""
    y = np.concatenate([np.geomspace(.05, 4000, 1200)])
    far = G * PERIOD / (2 * math.pi)                                     # m/s over deep water
    speed = far * np.sqrt(np.tanh((2 * math.pi / PERIOD) ** 2 * SLOPE * y / G))
    time = np.concatenate([[0], np.cumsum(np.diff(y) * 2 / (speed[1:] + speed[:-1]))]) + y[0] / speed[0]
    high = SWELL * np.maximum(1, (far / (2 * speed)) ** .5)
    return y, time, np.minimum(high, .78 * SLOPE * y), high > .78 * SLOPE * y


@functools.lru_cache(2)
def noise(seed):
    r = Rng(seed)
    return surface(r, 512, 1.15, 2, 120), surface(r, 256, .55, 6, 110)


BLURS = (0.0, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0)                  # texels


@functools.lru_cache(4)
def levels(seed, which):
    """The texture, ever more blurred away from the eye, and a fourth of that along the shore: a pixel far out covers much sea in one direction only"""
    from scipy.ndimage import gaussian_filter
    f = noise(seed)[which]
    return [f if b == 0 else gaussian_filter(f, (b, b / 4), mode="wrap").astype(F) for b in BLURS]


def filtered(x, y, seed, which, side, wide):
    """The texture at (x, y), averaged over a pixel; wide: how much of y the pixels of each row cover, in m. Without it the foam would glitter from picture to picture"""
    some = levels(seed, which)
    want = np.interp(.5 * wide / side * some[0].shape[0], BLURS, np.arange(len(BLURS)))
    out = np.zeros(x.shape, F)
    for k, field in enumerate(some):
        part = np.clip(1 - np.abs(want - k), 0, 1)
        on = part > 0
        if on.any():
            out[on] += wrapped(x[on], y[on], field, side) * part[on][:, None].astype(F)
    return out


class Shore(Picture):
    """Waves roll in, break and run up the sand while the sun sets, the stars come and it dawns again; footprints are washed away"""
    about = "eternity, the lasting nature, time, patience, breath, calm, coming and going, how small our traces are, consolation; also for grave and personal topics. Good with place solo or as a background, few words, and a [beat]"
    options = dict()
    fills, seconds = True, 24.0

    def make(self, r):
        self.seed = r.below(4)
        self.power = [r.uniform(.75, 1.05) for _ in range(400)]
        self.phase = [(r.uniform(0, 6.28), r.uniform(0, 6.28)) for _ in range(400)]
        self.stars = [(r.uniform(-1, 1), r.uniform(0, 1), r.uniform(0, 1)) for _ in range(260)]

    def run(self, n):
        """How far wave n runs up the sand, in m; the third one of the scene goes far enough to take the footprints"""
        return 6.4 if n == 3 else 1.25 + 2.2 * self.power[n % 400] if n > 3 else .9 + .9 * self.power[n % 400]

    def edge(self, n, x, t):
        """Where the edge of wave n is on the sand at t (y; positive: not there), and how far up it is in its way (0 .. 1)"""
        a, b = self.phase[n % 400]
        come = PERIOD * (n - .55) + .35 * np.sin(.21 * x + a) + .15 * np.sin(.67 * x + b)
        f = (t - come) / (1.35 * PERIOD)
        far = self.run(n) * (1 + .16 * np.sin(.33 * x + b) + .08 * np.sin(1.1 * x + a) + .04 * np.sin(2.9 * x + b))
        return np.where((f > 0) & (f < 1), -4 * far * f * (1 - f), 9.0), f, come, far

    def light(self, p):
        at = [k[0] for k in KEYS]
        mix = lambda j: np.array([np.interp(p, at, [k[j][c] for k in KEYS]) for c in range(3)])
        return mix(1), mix(2), mix(3), float(np.interp(p, at, [k[4] for k in KEYS]))

    def raster(self, v, t, p, per):
        w, h = round(2 * v.room[0] * per), round(2 * v.room[1] * per)
        w, h = max(2, w), 2 * max(2, h)                                  # twice as many rows as are shown, for smooth edges
        px = (((np.arange(w) + .5) / w * 2 - 1) * v.room[0] / LENS).astype(F)
        py = (-((np.arange(h) + .5) / h * 2 - 1) * v.room[1] / LENS).astype(F)
        zenith, low, lit, sun = self.light(p)
        own = np.array(v.pal.color("main"))
        zenith, low = zenith * .9 + own * zenith.mean() * .2, low
        c, s = math.cos(PITCH), math.sin(PITCH)
        # the sky
        up = np.arctan2(py * c - s, c + py * s)[:, None]
        high = np.clip(up, 0, 1)
        sky = low + (zenith - low) * (1 - np.exp(-high * 5.0))[..., None]
        if sun > -.2:
            d = np.hypot(px[None] + .20, py[:, None] - math.tan(sun + PITCH))
            sky = sky + np.array([1, .72, .42]) * (.42 * np.exp(-d * 7) * step(sun, -.2, .0) + 2.0 * np.clip((.030 - d) * 260, 0, 1) * (up > 0))[..., None]
        # places of the ground, one for each row and a half below the horizon
        rows = int(1.1 * h)
        q = np.linspace(-1.5 * v.room[1] / LENS, math.tan(PITCH) - .0022, rows)
        down = (c + q * s, q * c - s)                                    # forth and up
        y = (EYE[1] + down[0] * EYE[2] / -down[1])
        y = np.minimum(y, 900.0)
        deep = (y - EYE[1]) * c                                            # nearly the distance along the view
        x = (px[None] * (deep[:, None] + (EYE[2] * s))).astype(F)
        Y = np.repeat(y[:, None], w, 1).astype(F)
        cover_y = np.maximum(np.gradient(y) * 2 * rows / (1.25 * h), 0)
        tex = lambda x, y, which, side: filtered(x, y, self.seed, which, side, cover_y)      # 0: fine, 1: lace
        Ty, Tt, Th, Tb = travel()
        off = np.interp(np.maximum(Y, .05), Ty, Tt).astype(F)
        amp = np.interp(np.maximum(Y, 0), Ty, Th).astype(F)
        broken = np.interp(np.maximum(Y, 0), Ty, Tb.astype(float)).astype(F)
        along = .35 * np.sin(.05 * x + .02 * Y) + .22 * np.sin(.13 * x - .04 * Y + 1)
        phase = (t + off) / PERIOD + along * .30 + .55
        n = np.floor(phase)
        since = (phase - n).astype(F)                                    # since the last crest, in periods; the next one comes at 1
        size = np.array(self.power, F)[(n.astype(int)) % 400]
        near = np.clip(1 - Y / 45, 0, 1)                                 # the shallower, the steeper its front
        shape = np.exp(-since / (.16 - .05 * near)) + np.exp(-(1 - since) / (.13 - .10 * near)) * (since > .5)
        z = amp * size * (shape - .28) * (Y > 0)
        ripple = tex(x + .7 * t, Y + 1.1 * t, 0, 17.0) * np.exp(-Y / 60)
        z = z + .012 * ripple * (Y > 1) + .10 * step_(Y, 60, 160) * np.sin(.16 * Y + .06 * x + .9 * t)
        ground = -SLOPE * Y
        sand = Y < 0
        z = np.where(sand, ground, z)
        # from the ground to the screen: near things hide far ones
        a, b = (Y - EYE[1]), z - EYE[2]
        row = (a * s + b * c) / (a * c - b * s)
        row = (v.room[1] / LENS - row) / (2 * v.room[1] / LENS) * h          # 0 is above
        top = np.minimum.accumulate(row, axis=0)
        k = np.clip(np.ceil(top - .5), 0, h).astype(int)                      # sample j covers all rows from k[j] down that nobody nearer has
        many = np.zeros((h + 1, w), np.int32)
        np.add.at(many, (k, np.broadcast_to(np.arange(w), k.shape)), 1)
        pick = len(y) - np.cumsum(many, 0)[:h]                                # the first sample that reaches this row
        shown = pick < len(y)
        pick = np.minimum(pick, len(y) - 1)
        # the colors of the water
        rise = np.gradient(z, axis=0) / np.maximum(1e-3, np.gradient(y)[:, None])
        rise = np.where(Y > .3, rise, 0)
        flat = np.clip(EYE[2] / np.hypot(Y - EYE[1], x) - .8 * rise + .05 * ripple, .015, 1)
        mirror = (.05 + .95 * (1 - flat) ** 5) * .9
        look = low + (zenith - low) * (1 - np.exp(-(flat * 1.5 + .06) * 5))[..., None]
        base = (np.array([.05, .22, .27]) * .8 + own * .10) * lit
        thin = np.clip(amp * size * shape * 1.3, 0, 1) * np.clip(-rise * 2.4, 0, 1) + .55 * np.exp(-np.maximum(Y, 0) / 6)
        body = base + (np.array([.22, .56, .50]) * lit - base) * np.clip(thin, 0, 1)[..., None]
        sea = body * (1 - mirror)[..., None] + look * mirror[..., None]
        if sun > -.06:
            way = np.exp(-((x / np.maximum(Y + 10.5, 1) + .20) / (.05 + .10 * flat)) ** 2)
            sea = sea + np.array([1, .66, .36]) * (way * np.clip(.25 + .9 * ripple - 2 * rise, 0, 1.6) * .8 * step(sun, -.06, .02))[..., None]
        # foam: on the front that breaks, and behind it, in rags that dissolve
        rag = tex(x + .15 * t, Y + .8 * off, 1, 6.0) + .6 * tex(x, Y + .8 * off, 0, 3.1)
        fresh = broken * (np.exp(-since / .10) + np.exp(-(1 - since) / .022) * (since > .5)) * np.clip(size * 1.2, 0, 1) * (Y > 0)
        old = broken * np.exp(-since / .34) * (Y > 0) * np.exp(-Y / 40)
        foam = np.clip(1.3 * fresh + .25 * rag * fresh, 0, 1) + (1 - np.clip(1.3 * fresh, 0, 1)) * step_(rag, 1.3 - 1.5 * old, 1.8 - 1.5 * old) * .8 * step_(old, .05, .45)
        white = np.array([.97, .98, .97]) * (.12 + .88 * lit)
        # the sand, and the water on it
        grain = tex(x, Y, 1, 1.7) * np.exp(-np.hypot(x, Y - EYE[1]) / 9)
        dry = (np.array([.80, .68, .50]) * (1 + .035 * grain + .05 * tex(x, Y, 0, 14.0))[..., None]) * lit
        now = int(t / PERIOD + .55)
        wet, cover, sheet, line = np.exp(-np.clip(-Y, 0, 9) / .8), np.zeros_like(Y), np.zeros_like(Y), np.zeros_like(Y)
        prints = self.prints(x, Y)
        for i in range(max(0, now - 5), now + 2):
            e, f, come, far = self.edge(i, x, t)
            here = (Y > e) & (Y < 3.0) & (e < 5)
            here = here * step_(-e, .02, .5)                               # (at first it is only the still water)
            thick = np.clip((Y - e) / 1.2, 0, 1)
            cover = np.maximum(cover, here * step_(Y - e, 0, .05))
            sheet = np.maximum(sheet, here * thick)
            fringe = np.exp(-np.maximum(Y - e, 0) / (.10 + .20 * np.clip(f, 0, 1))) * here
            net = step_(rag, .35 + .9 * np.clip(f, 0, 1) + .3 * thick, 1.7 + .9 * np.clip(f, 0, 1) + .3 * thick) * here * (Y < 3)
            line = np.maximum(line, np.maximum(fringe, .8 * net) * (1 - .5 * step_(f, .6, 1)))
            reach = np.clip(1 + Y / far, 0, 1)                             # this wave left this place at f2
            left = come + 1.35 * PERIOD * (.5 + .5 * np.sqrt(reach))
            was = (-Y < far) & (t > left)
            wet = np.maximum(wet, np.where(was, np.exp(-(t - left) / DRY), 0))
        gone = np.zeros_like(Y)
        for i in range(0, now + 1):
            _, f, come, far = self.edge(i, x, t)
            if i <= 4:
                gone = np.maximum(gone, (-Y < far) & (t > come + 1.35 * PERIOD * (.5 - .5 * np.sqrt(np.clip(1 + Y / far, 0, 1)))))
        dry = dry * (1 - .42 * prints * (1 - gone))[..., None]
        sky_ = low + (zenith - low) * .55
        damp = dry * np.array([.56, .54, .55]) * .9 + sky_ * .20
        beach = dry + (damp - dry) * np.clip(wet, 0, 1)[..., None]
        film = beach * .62 + sky_ * .30 + np.array([.03, .07, .07]) * lit
        beach = beach + (film - beach) * (cover * (.45 + .55 * sheet))[..., None]
        beach = beach + (white - beach) * np.clip(line, 0, 1)[..., None]
        near_ = step_(Y, -.2, 2.2)[..., None]
        c_ = np.where(sand[..., None], beach, sea * near_ + film * (1 - near_))
        c_ = c_ + (white - c_) * np.where(sand, 0, np.clip(np.maximum(foam * step_(Y, .3, 2.5), line), 0, 1))[..., None]
        far = 1 - np.exp(-np.maximum(Y - 40, 0) / 260)
        c_ = c_ + (low * .92 - c_) * (far * .88)[..., None]
        seen = np.take_along_axis(c_, pick[..., None], 0)
        out = np.where(shown[..., None], seen, np.broadcast_to(sky, seen.shape))
        out = (out[0::2] + out[1::2]) / 2
        py, h = (py[0::2] + py[1::2]) / 2, h // 2
        X_, Y_ = px[None] * LENS, py[:, None] * LENS
        edge = (np.abs(X_ / v.room[0]) ** 4 + np.abs(Y_ / v.room[1]) ** 4) ** .25
        cover_ = np.clip((1 - edge) / .14, 0, 1).astype(F) if v.room[0] <= 185 else np.ones((h, w), F)
        return np.clip(out, 0, 1).astype(F), cover_

    def prints(self, x, y):
        """Footprints along the shore"""
        out = np.zeros_like(x)
        for k in range(-9, 10):
            cx, cy = .62 * k + .2, -4.0 + .13 * (-1) ** k + .10 * math.sin(.7 * k)
            a, b = (x - cx) / .15, (y - cy) / .075
            out = np.maximum(out, np.maximum(step_(1.3 - np.hypot(a + .35, b * .95), 0, .5), step_(1.2 - np.hypot((a - .75) * 1.5, b), 0, .5)))
        return out

    def draw(self, v, t, u):
        a = step(t, 0, 1.2)
        t = max(0.0, t)
        p = min(1.0, t / self.seconds)
        now = t + 9.6                                                    # (the sand is already wet when it begins)
        per = balls.fine(v, 1.2)
        if per:
            balls.lay(v, *self.raster(v, now, p, per), a, room=v.room)
        night = step(p, .34, .48) * (1 - step(p, .68, .80))
        horizon = -LENS * math.tan(PITCH)
        for k, (x, y, q) in enumerate(self.stars):
            y = -150 + (horizon + 146) * y
            if night > 0 and y < horizon - 4 and abs(x * v.room[0]) < v.room[0]:
                v.dot(x * v.room[0], y, .35 + .8 * q * q, (1, 1, 1), a * night * (.6 + .3 * math.sin(1.3 * t + k)))
        n = now / PERIOD + .55
        k = int(n)                                                       # the front runs up: a light goes along with its edge
        f = n - k
        if f < .8:
            for j in range(-2, 3):
                x = 1.9 * j
                e = float(self.edge(k, np.array(x), now)[0])
                if e < 0:
                    d = e - EYE[1]
                    h = -SLOPE * e - EYE[2]
                    s, c = math.sin(PITCH), math.cos(PITCH)
                    deep = d * c - h * s
                    v.spark(LENS * x / deep, -LENS * (d * s + h * c) / deep, .22 * a * math.sin(math.pi * f / .8), .7, "text")


def test():
    y, time, high, broken = travel()
    assert np.all(np.diff(time) > 0) and abs((time[-1] - time[-2]) / (y[-1] - y[-2]) - 2 * math.pi / (G * PERIOD)) < .002        # far out: g T / 2 pi
    shallow = (y > .1) & (y < .4)
    assert np.abs(np.gradient(y, time)[shallow] / np.sqrt(G * SLOPE * y[shallow]) - 1).max() < .06                                  # near: sqrt(g h)
    where = y[~broken][0]
    assert 6 < where < 30 and high.max() > SWELL, where
    q = Shore({}, Rng(5))
    x = np.linspace(-4, 4, 9)
    way = np.array([q.edge(6, x, t)[0] for t in np.linspace(35, 55, 2001)])
    on = way < 5
    assert (np.abs(np.diff(way, axis=0))[on[1:] & on[:-1]]).max() < .05 and way.min() > -6
    assert q.run(3) * .72 > 4.2 and max(q.run(k) for k in (0, 1, 2)) * 1.28 < 3.8                                                      # the third takes the footprints, none before
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 96, 78)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        for z in (.05, .26):
            v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 48, 39, 0, 0, z, 1)
            for t in np.linspace(-1, 28, 7):
                q.draw(v, float(t), .5)
    print(f"shore all right: the waves break {where:.0f} m from the shore")


if __name__ == "__main__":
    test()
