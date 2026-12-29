"""The picture "season": the sun rises or sets, and a tree goes through the year.

The sky is calculated: sunlight is scattered once in the air (Rayleigh, and Mie for haze) and loses its blue on a long way (Nishita 1993); ozone keeps the zenith blue at dusk. So a sunrise
has its colors from the height of the sun alone. They are natural, with a little of the film's own.
python3 seasons.py      checks the sky and the tree
"""
import functools
import math

import numpy as np

import balls
import nightsky
from pictures import Picture
from stage import pink, step, window

F = np.float32
TAU = 2 * math.pi
EARTH, AIR = 6.36e6, 6.42e6          # m, the ground and the top of the air
RAYLEIGH, MIE, OZONE = np.array([5.8e-6, 13.5e-6, 33.1e-6]), 5e-6, np.array([.65e-6, 1.88e-6, .085e-6])          # 1/m at the ground, for red, green, blue
WIDE = math.radians(38)              # the view: so much to each side, and above and below the middle in the same measure
FLOOR = -.30                         # where the horizon is, -1 .. 1
ROOM = 1.6                           # the sky is calculated for so much more to the sides: for the whole screen
OWN = .16                            # so much of the film's color is in all


def reach(p, d, r):
    """The way from p along d to the sphere r (the far side), and whether it is met at all"""
    b = (p * d).sum(-1)
    q = b * b - (p * p).sum(-1) + r * r
    return -b + np.sqrt(np.maximum(q, 0)), (q > 0) & (-b - np.sqrt(np.maximum(q, 0)) > 0)


def thick(h):
    """How dense the air, the haze and the ozone are at the height h"""
    return np.exp(-h / 8000), np.exp(-h / 1200), np.maximum(0, 1 - np.abs(h - 25000) / 15000)


def through(p, sun, n=8):
    """What is left of the sunlight at p: red, green, blue. In the shadow of the earth: nothing"""
    long, _ = reach(p, sun, AIR)
    _, ground = reach(p, sun, EARTH)
    a = b = c = 0
    for k in range(n):
        f = ((k + .5) / n) ** 2                              # (short steps where the air is dense)
        q = p + sun * (long * f)[..., None]
        x, y, z = thick(np.maximum(0, np.sqrt((q * q).sum(-1)) - EARTH))
        w = long * ((k + 1) ** 2 - k ** 2) / n ** 2
        a, b, c = a + x * w, b + y * w, c + z * w
    return np.exp(-(RAYLEIGH * a[..., None] + 1.1 * MIE * b[..., None] + OZONE * c[..., None])) * (~ground)[..., None]


@functools.lru_cache(64)
def sky(height, side, w=54, h=30, n=14):
    """(h, w, 3): the light of the sky above the horizon, the first row at the horizon, for a sun at this height (degrees) and side (degrees)"""
    e = math.radians(height)
    s = math.radians(side)
    sun = np.array([math.sin(s) * math.cos(e), math.sin(e), math.cos(s) * math.cos(e)])
    up = (np.linspace(0, 1, h) ** 1.6 * (1 - FLOOR) * WIDE)[:, None] + math.radians(.15)
    aside = np.linspace(-ROOM, ROOM, w)[None] * WIDE * 1.234
    d = np.stack([np.sin(aside) * np.cos(up), np.sin(up) * np.ones_like(aside), np.cos(aside) * np.cos(up)], -1)
    p = np.array([0, EARTH + 60.0, 0])
    long, _ = reach(np.broadcast_to(p, d.shape), d, AIR)
    m = (d * sun).sum(-1)
    g = .76
    ray, mie = 3 / (16 * math.pi) * (1 + m * m), 3 / (8 * math.pi) * (1 - g * g) * (1 + m * m) / ((2 + g * g) * (1 + g * g - 2 * g * m) ** 1.5)
    out, a, b, c = 0, 0, 0, 0
    for k in range(n):
        f = ((k + .5) / n) ** 2
        q = p + d * (long * f)[..., None]
        x, y, z = thick(np.maximum(0, np.sqrt((q * q).sum(-1)) - EARTH))
        w_ = long * ((k + 1) ** 2 - k ** 2) / n ** 2
        a, b, c = a + x * w_ / 2, b + y * w_ / 2, c + z * w_ / 2
        left = np.exp(-(RAYLEIGH * a[..., None] + 1.1 * MIE * b[..., None] + OZONE * c[..., None]))
        a, b, c = a + x * w_ / 2, b + y * w_ / 2, c + z * w_ / 2
        out = out + left * through(q, sun) * ((x * w_ * ray)[..., None] * RAYLEIGH + (y * w_ * mie)[..., None] * MIE)
    return (20 * out).astype(F)


def seen(x, height):
    """From light to color; the eye gets used to the dusk, but not wholly"""
    gain = 1.25 * math.exp(2.6 * (1 - step(height, -8, 9)))
    return (1 - np.exp(-gain * np.maximum(x, 0))) ** (1 / 2.0)


YEAR = dict(spring=(.225, .37), summer=(.44, .57), autumn=(.70, .87), winter=(.93, 1.05), year=(-.03, 1.0))          # parts of the year: 0 is the middle of the winter


class Season(Picture):
    """Sunrise, sunset, spring, summer, autumn, winter, or a whole year of one tree"""
    about = ("what: sunrise (beginnings, hope, a new era), sunset (an end in peace, a farewell, the day's work is done), spring (awakening, a fresh start), summer (fullness, success, ease), "
             "autumn (harvest, letting go, a decline that is beautiful), winter (rest, hard times, silence, waiting), year (all four pass by: time, cycles, patience)")
    options = dict(what="year")
    WHATS = ["sunrise", "sunset", *YEAR]
    seconds, weather = 16.0, None
    anchor, fills = (60, -30), True

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "year") not in cls.WHATS:
            out.append(f"season: 'what' is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.ridge = [[(r.uniform(0, TAU), r.uniform(-1, 1)) for _ in range(9)] for _ in range(4)]
        self.r = [r.uniform() for _ in range(6000)]
        lines, tips = [], []

        def grow(x, y, a, long, wide, deep):
            n, p = 5, [(x, y)]
            bend = r.uniform(-.10, .10)
            for _ in range(n):
                a += bend + r.uniform(-.05, .05)
                x, y = x + math.cos(a) * long / n, y - math.sin(a) * long / n
                p.append((x, y))
            lines.append((p, wide, deep))
            if deep == 0:
                tips.append((x, y))
                return
            for k in range(3 if deep > 2 or r.uniform() < .35 else 2):
                turn = (k - (.5 if deep <= 2 else 1)) * r.uniform(.55, .85) + r.uniform(-.16, .16)
                grow(x, y, a * .92 + math.pi / 2 * .08 + turn, long * r.uniform(.70, .84), wide * .64, deep - 1)
        grow(0, 0, math.pi / 2, 42, 11, 5)
        self.lines, leaves = lines, []
        for x, y in tips:
            for _ in range(max(2, 900 // len(tips))):
                q, g = 13 * math.sqrt(r.uniform()), r.uniform(0, TAU)
                leaves.append((x + q * math.cos(g), y + .8 * q * math.sin(g), r.uniform(), r.uniform()))
        self.leaves = leaves

    def now(self, t):
        """-> part of the year, height and side of the sun in degrees"""
        f = min(1.1, max(-.05, t / max(6.0, self.seconds)))
        if self.what in ("sunrise", "sunset"):
            g = f if self.what == "sunrise" else 1 - f
            return .5, -7.5 + 21 * step(g, -.1, 1.1), -14 + 20 * g if self.what == "sunrise" else 14 - 20 * g
        a, b = YEAR[self.what]
        y = a + (b - a) * min(1, max(0, f))
        return y, 27 - 19 * math.cos(TAU * y), -20.0

    def draw(self, v, t, u):
        a, (y, height, side) = step(t, 0, 1.6), self.now(t)
        water = self.what in ("sunrise", "sunset")
        per = balls.fine(v, 1.5)
        if per:
            balls.lay(v, *self.land(v.pal, t, y, height, side, water, per, v.room, v.bare), a, room=v.room)
        sx, sy = 185 * side / math.degrees(WIDE) / 1.234, -150 * (FLOOR + height / math.degrees(WIDE))
        up = step(height, -1.2, .6)
        dark = step(-height, 1.0, 8.0)                       # stars at the ends of the night; above the mountains, and not where the picture fades out
        inside = lambda x, y: y < -150 * (FLOOR + .26) and (abs(x / v.room[0]) ** 4 + abs(y / v.room[1]) ** 4) ** .25 < (.88 if v.bare < .5 else 1)
        nightsky.draw(v, self.r[0], t, -150 * FLOOR, .9 * a * dark, 2 * math.degrees(WIDE), dusk=True, where=inside)
        if sy > -135:
            v.glow(sx, sy, 60, .40 * a * up, "accent")
        if water:
            self.birds(v, t, a)
        else:
            self.tree(v, t, y, a, height)

    def hills(self, x, k, s=0.0):
        """Mountains with a 1/f outline"""
        return sum(math.exp(-.62 * m) * np.sin((1.5 + .4 * k) * 2 ** m * .8 * x + p + s) * (1 + .3 * q) for m, (p, q) in enumerate(self.ridge[k][:7]))

    def land(self, pal, t, year, height, side, water, per, room=(185, 150), bare=0.0):
        from scipy.ndimage import map_coordinates
        w, h = round(2 * room[0] * per), round(2 * room[1] * per)
        x, y = np.meshgrid(((np.arange(w) + .5) / w * 2 - 1).astype(F) * (room[0] / 185), -((np.arange(h) + .5) / h * 2 - 1).astype(F) * (room[1] / 150))
        low = math.floor(height * 2) / 2                     # the sky is calculated for each half degree, and mixed between
        one, two = sky(low, side), sky(low + .5, side)
        f = (height - low) * 2
        air = one * (1 - f) + two * f

        def look(x, y):                                      # y: above the horizon, 0 .. 1 - FLOOR
            i = np.clip(y / (1 - FLOOR), 0, 1) ** (1 / 1.6) * (air.shape[0] - 1)
            j = (np.clip(x / ROOM, -1, 1) + 1) / 2 * (air.shape[1] - 1)
            return np.stack([map_coordinates(air[..., c], [i, j], order=1, mode="nearest") for c in range(3)], -1)
        e = math.radians(height)
        sun = through(np.array([[0, EARTH + 60.0, 0]]), np.array([0, math.sin(e), math.cos(e)]))[0] * step(height, -1.0, 1.5)
        c = look(x, y - FLOOR)
        sx, sy = side / math.degrees(WIDE) / 1.234, FLOOR + height / math.degrees(WIDE)
        away = np.hypot((x - sx) * 185, (y - sy) * 150)
        disk = np.clip((7.0 - away) * per + .5, 0, 1) * (y > FLOOR)
        c = c * (1 - disk)[..., None] + (sun / max(1e-6, sun.max()) * 6 * step(height, -1.2, .8) + c * step(-height, .8, 1.2)) * disk[..., None]
        dark = step(-height, 1.0, 8.0)
        if dark > 0:
            c = c + np.array([.010, .016, .034]) * dark
        around = air[8:].mean((0, 1))
        day = 14 * sun * max(.05, math.sin(max(0, e)) * .8 + .15) / math.pi * .22 + around * 1.0                        # the light on the ground
        haze = air[2].mean(0)
        winter = window(year % 1 if year % 1 > .5 else year % 1 + 1, .885, .925, 1.13, 1.20) if not water else 0.0
        green = np.array([.13, .25, .06]) * (1 - .0 * winter)
        y0 = year % 1
        tone = np.array([.16, .17, .08]) + (np.array([.10, .27, .05]) - np.array([.16, .17, .08])) * window(y0, .20, .33, .60, .76) + (np.array([.34, .19, .05]) - np.array([.16, .17, .08])) * window(y0, .68, .78, .84, .92)
        for k in range(3):                                   # mountains, farther ones bluer
            top = FLOOR + (.20 - .055 * k) + (.085 - .012 * k) * self.hills(x[0] * 2.2, k) - (.0 if not water else .05)
            on = (y < top[None]) & (y > (FLOOR - .004 if water else -1))
            deep = top[None] - y
            rock = np.array([.13, .13, .14]) * .8 + tone * (.25 + .30 * k)
            snow = np.clip(1 - deep / (.035 + .5 * winter), 0, 1) * (.85 if k < 2 else 0) + winter
            rock = rock + (np.array([.80, .84, .90]) - rock) * np.clip(snow, 0, 1)[..., None]
            far = (.62, .42, .22)[k]
            here = rock * day * (1 - far) + haze * far
            c = np.where(on[..., None], here, c)
        if water:
            down = np.clip(FLOOR - y, 1e-3, 1)
            wave = np.sin(26 / (down + .06) + 1.1 * t + 3 * np.sin(5 * x + .3 * t)) * .5 + np.sin(47 / (down + .05) - 1.7 * t + 4 * np.sin(9 * x - .2 * t)) * .5
            mirror = look(x + .02 * wave, down * (1.0 + .8 * down) + .035 * wave * (1 + 2 * down))
            sx = side / math.degrees(WIDE) / 1.234
            way = np.exp(-((x - sx) / (.022 + .16 * down + .01 * height / 10)) ** 2) * np.clip(.25 + 1.3 * wave, 0, 1.4)
            sea = mirror * (.72 - .34 * down)[..., None] + sun * (1.4 * way)[..., None]
            c = np.where((y < FLOOR)[..., None], sea, c)
        else:                                                # a meadow; the wind goes over it, snow lies on it
            top = FLOOR - .02 + .030 * np.sin(1.7 * x[0] + .7) + .012 * np.sin(5.1 * x[0])
            on = y < top[None]
            down = top[None] - y
            near = np.maximum(down, 0)
            i, j = np.floor(x * 277 / (1 + 2.2 * near)).astype(int), np.floor(y * 225 / (.4 + 2.2 * near)).astype(int)
            blade = np.array(self.r[:997])[(i * 131 + j * 317) % 997]
            wind = np.sin(5 * x + 9 * down - 1.1 * t + 2 * np.sin(3 * down))
            grass = tone * (.75 + .5 * blade + .14 * wind * (1 - winter))[..., None]
            grass = grass + (np.array([.80, .85, .92]) * (.95 + .05 * blade)[..., None] - grass) * np.clip(winter * 1.05 - .25 * (blade > .985), 0, 1)[..., None]
            c = np.where(on[..., None], grass * day * 1.05, c)
        c = seen(c, height)
        own = np.array(pal.color("main"), F)
        bright = c.mean(-1, keepdims=True)
        c = c * (1 - OWN) + OWN * bright * own / max(.15, own.mean())
        edge = (np.abs(x * 185 / room[0]) ** 4 + np.abs(y * 150 / room[1]) ** 4) ** .25
        fade = np.clip((1 - edge) / .14, 0, 1)
        self.day = seen(day * np.array([1.0, 1, 1]), height)
        return np.clip(c, 0, 1).astype(F), (lambda f: f + (1 - f) * bare)(fade * fade * (3 - 2 * fade)).astype(F)

    def birds(self, v, t, a):
        for k in range(7):
            x = -150 + 15 * t - 13 * abs(k - 3)
            y = -92 + 7 * (k - 3) + 4 * pink(.3 * t, k)
            if abs(x) < 165:
                f = 4.2 * math.sin(6.0 * t + k) * (.4 + .6 * step(pink(.4 * t, k + 9), -.3, .3))
                v.path([(x - 6.5, y - f), (x - 2.5, y - .45 * f - 1), (x, y), (x + 2.5, y - .45 * f - 1), (x + 6.5, y - f)], 1.1, "text" if v.pal.dark else "steel", .75 * a * step(165 - abs(x), 0, 30))

    def tree(self, v, t, year, a, height):
        y0 = year % 1
        X, Y = 38.0, 92.0
        full = step(y0, .23, .40) * (1 - step(y0, .95, .97))
        blossom = window(y0, .235, .285, .325, .385)
        winter = window(y0 if y0 > .5 else y0 + 1, .885, .925, 1.13, 1.20)
        bark = v.pal.mix((.30, .22, .17), "background", .12)
        sway = lambda x, y: (X + x + (.018 * -y) ** 2 * 1.9 * (pink(.5 * t, 1) + .35 * pink(1.6 * t, x * .02)), Y + y)
        for p, wide, deep in self.lines:
            q = [sway(*z) for z in p]
            v.path(q, max(.7, wide), bark, a, cap=True)
            if winter > .02 and deep < 5:                    # snow lies on the upper side
                v.path([(x, y - .42 * wide - .3) for x, y in q], max(.8, .55 * wide), (.93, .95, 1.0), a * winter, cap=True)
        kinds = {}
        greens = [(.35, .60, .16), (.25, .50, .14), (.45, .66, .20)]
        reds = [(.90, .62, .12), (.84, .36, .10), (.72, .18, .10)]
        lit = []
        for k, (x, y, own, own2) in enumerate(self.leaves):
            size = full * (.6 + .5 * own2) * 3.1
            turned = step(y0, .655 + .07 * own, .725 + .07 * own)
            falls = .735 + .135 * own2
            c = k % 3
            if y0 > falls and y0 < .97 and year > .5:        # it falls, sways, and lies in the grass
                f = (y0 - falls) / (YEAR["autumn"][1] - YEAR["autumn"][0]) * (max(6.0, self.seconds) if self.what == "autumn" else 6.0)       # s since it let go (about)
                ground = Y + 6 + 34 * own
                q = Y + y + 17 * f
                x, y = X + x + 9 * math.sin(1.9 * min(f, (ground - Y - y) / 17) + 6 * own) + 1.5 * min(f, 6), min(q, ground)
                key = "red", c
                hide = 1 - winter
                if hide > .05:
                    kinds.setdefault((key, round(size * 2) / 2), []).append((x, y))
                if k % 97 == 0 and q < ground and hide > .5:
                    lit.append((x, y))
                continue
            if size < .1 and blossom < .05:
                continue
            z = sway(x, y)
            if size >= .1 and y0 < .97:
                kinds.setdefault(((round(turned * 4), c), round(size * 2) / 2), []).append(z)
            if blossom > .05 and own < .55:
                kinds.setdefault((("bloom", k % 2), round(4.6 * blossom * (.7 + .5 * own2)) / 2 + .4), []).append((z[0] + 1.5, z[1] - 1))
        light = np.clip(getattr(self, "day", np.ones(3)) * 1.15, .25, 1.15)
        for ((kind, c), size), p in sorted(kinds.items(), key=lambda q: str(q[0][0][0]) == "bloom"):
            if kind == "bloom":
                tone = ((1.0, .80, .87), (1.0, .93, .95))[c]
            elif kind == "red":
                tone = reds[c]
            else:
                tone = tuple(g + (r - g) * kind / 4 for g, r in zip(greens[c], reds[c]))
            tone = tuple(min(1.0, float(q * m)) for q, m in zip(tone, light))
            v.dots(p, size, v.pal.mix(tone, "main", .08), a * (1 - winter if kind == "red" else 1))
        for x, y in lit:
            v.spark(x, y, .8 * a, .9)
        if y0 > .30 and y0 < .70 and not winter:             # flowers, and what flies around them
            for k in range(72):
                x, d = -270 + 540 * self.r[k * 3], self.r[k * 3 + 1]
                y = 52 + 78 * d
                grow = window(y0, .27 + .05 * self.r[k * 3 + 2], .33 + .05 * self.r[k * 3 + 2], .58, .68)
                v.dot(x + 1.5 * pink(.7 * t, k), y, (.8 + 1.6 * d) * grow, ((1, .86, .25), (1, 1, .96), (.86, .32, .42))[k % 3], a * step(v.room[0] - 13 - abs(x), 0, 25))
            for k in range(2):
                x, y = -70 + 60 * k + 50 * pink(.35 * t, k), 40 + 26 * pink(.5 * t, k + 5)
                v.spark(x, y, .75 * a * window(y0, .30, .36, .62, .68), .9, "light" if k else "accent")
        if winter > .02:                                     # snow falls
            near, far = [], []
            for k in range(300):
                q = self.r[1000 + k]
                pace = 14 + 15 * q
                y = -150 + (self.r[2000 + k] * 300 + pace * t) % 290
                x = -283 + (self.r[3000 + k] * 566 + 5 * t + 9 * math.sin(.8 * t + 6 * q)) % 566
                if abs(x) < v.room[0] - 13 and abs(y) < 136:
                    (near if q > .6 else far).append((x, y))
            v.dots(far, .9, (.93, .96, 1.0), .7 * a * winter)
            v.dots(near, 1.6, (.96, .98, 1.0), .9 * a * winter)
            for k in range(3):
                f = (t * .11 + k / 3) % 1
                v.spark(-120 + 95 * k + 14 * math.sin(3 * f + k), -120 + 235 * f, .8 * a * winter * math.sin(math.pi * f), .8, "light")


def test():
    noon, low, dusk = sky(50.0, 0.0), sky(2.0, 0.0), sky(-5.0, 0.0)
    assert noon[-1].mean(0)[2] > 1.6 * noon[-1].mean(0)[0], "at noon the sky is blue"
    middle = low.shape[1] // 2
    assert low[1, middle, 0] > 1.5 * low[1, middle, 2], "a low sun is red"
    assert dusk[-1].mean(0)[2] > dusk[-1].mean(0)[0] and dusk.mean() < .2 * low.mean(), "dusk: dark, and blue above"
    sun = lambda e: through(np.array([[0, EARTH + 60.0, 0]]), np.array([0, math.sin(math.radians(e)), math.cos(math.radians(e))]))[0]
    assert sun(1)[0] > 3 * sun(1)[2] and sun(60)[2] > .7 * sun(60)[0] and sun(-2).max() == 0
    import cairo
    import colors
    import stage
    from rng import Rng
    pal = stage.Palette(colors.scheme("alasin"))
    for what in Season.WHATS:
        p, old = Season(dict(what=what), Rng(1)), None
        for t in np.arange(1.0, 16.0, .75):
            c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 160, 90))
            c.scale(.25, .25)
            some = []
            for s in (t, t + 1 / 30):
                c.set_source_rgb(0, 0, 0)
                c.paint()
                p.draw(stage.View(c, pal, 320, 180, 0, 0, 1, 1), s, .5)
                c.get_target().flush()
                some.append(np.array(np.frombuffer(c.get_target().get_data(), np.uint8), int))
            assert np.abs(some[0] - some[1]).mean() < 5, (what, t, "jumps", np.abs(some[0] - some[1]).mean())
            old = some[0]
    print("seasons all right")


if __name__ == "__main__":
    import pictures  # noqa: F401
    import seasons
    seasons.test()
