"""The picture "cell": the inside of life. Everything is made of balls, as crowded as it is in reality.

cell        cut open: membrane, nucleus, mitochondria, Golgi, vesicles, threads
division    chromosomes find the middle, are pulled apart, and one becomes two (the outline: Cassini's ovals)
membrane    two layers of lipids, and a real potassium channel (1BL8) through which ions go one after another
walker      kinesin carries a load along a thread, hand over hand: steps of 8 nm, one for each pair of tubulin
"""
import math

import numpy as np

import balls
from pictures import Picture
from stage import pink, step

TAU = 2 * math.pi


class Cell(Picture):
    """A living cell: its inside, its division, its membrane, or a motor that walks in it"""
    about = ("what: cell (life, a whole of many parts, a factory, a city), division (growth, one becomes two, inheritance, a company that splits), "
             "membrane (borders that let the right ones through: security, trust, exchange), walker (a motor protein that carries a load, step by step: work, logistics, persistence)")
    options = dict(what="cell")
    WHATS = ["cell", "division", "membrane", "walker"]
    seconds, weather = 16.0, None

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "cell") not in cls.WHATS:
            out.append(f"cell: 'what' is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.r = [r.uniform() for _ in range(4000)]
        self.phase = r.uniform(0, 40)

    def own(self, k, i=0):
        return self.r[(k * 7 + i * 1931) % 4000]

    def draw(self, v, t, u):
        self.p, self.q, self.c = [], [], []
        getattr(self, "draw_" + self.what)(v, t, step(t, 0, 1.5))

    def put(self, p, r, color):
        p = np.asarray(p, float).reshape(-1, 3)
        self.p.append(p)
        self.q.append(np.broadcast_to(np.asarray(r, float), len(p)))
        color = np.asarray(color, float)
        self.c.append(color if color.ndim == 2 else np.tile(color, (len(p), 1)))

    def show(self, v, a, fog=None):
        per = balls.fine(v)
        if per:
            balls.lay(v, *balls.render(per, np.vstack(self.p), np.concatenate(self.q), np.vstack(self.c), v.pal, fog=fog), a, soft=self.what in ("membrane", "walker"))

    def tube(self, line, r, color):
        self.put(balls.chain(line, r, .4)[0], r, color)

    def wall(self, x, y, color, color2, r=2.5):
        """Two layers of lipids along a closed line"""
        dx, dy = np.gradient(x), np.gradient(y)
        way = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        for side, c in ((0, color), (6.0, color2)):
            n = int(way[-1] / (2.0 * r))
            s = np.linspace(0, way[-1], n, endpoint=False)
            nx, ny = np.interp(s, way, dy), np.interp(s, way, -dx)
            long = np.maximum(1e-9, np.hypot(nx, ny))
            self.put(np.stack([np.interp(s, way, x) - side * nx / long, np.interp(s, way, y) - side * ny / long, np.zeros(n)], -1), r, c)

    def draw_cell(self, v, t, a):
        pal, s = v.pal, .5 * t + self.phase
        g = np.linspace(0, TAU, 400)
        wob = 1 + .025 * np.sin(3 * g + .3 * s) + .02 * np.sin(5 * g - .4 * s) + .012 * np.sin(8 * g + .5 * s)
        x, y = 166 * wob * np.cos(g), 134 * wob * np.sin(g)
        v.path(list(zip(x, y)), 0, "main", 1.0, closed=True, fill=pal.mix("background", "main", .16), fill_a=a)
        self.wall(x, y, pal.color("light"), pal.mix("light", "main", .5))
        nx, ny, nr = 38, -14, 50
        # the nucleus: a shell that is open towards us, with pores, chromatin and its core
        q = np.arange(420) + .5
        h, w = 1 - 2 * q / 420, q * TAU * .6180339887
        ball = np.stack([np.sqrt(1 - h * h) * np.cos(w), h, np.sqrt(1 - h * h) * np.sin(w)], -1)
        back = ball[ball[:, 2] < .28]
        pore = np.arange(len(back)) % 23 == 0
        self.put(back * nr + [nx, ny, -14], np.where(pore, 5.2, 4.6), np.where(pore[:, None], pal.color("accent"), pal.mix("main", "accent", .22)))
        k = np.linspace(0, 1, 620)
        thread = np.stack([sum(np.sin(TAU * k * m + 6 * self.own(m, i) + .10 * s * (1 + .3 * i)) / m ** .5 for m in (3, 5, 8, 13, 19)) for i in range(3)], -1)
        self.tube(thread * [13.5, 13.5, 6] + [nx, ny, -6], 2.0, pal.mix("accent", "light", .3))
        self.put(ball[::6] * 8 + [nx - 10, ny + 11, 14], 5, pal.mix("main", "background", .35))
        # mitochondria: a skin that is cut open, folds inside
        for m in range(6):
            b = [2.4, 3.3, 4.15, .95, 5.35, 1.65][m]
            d = [.70, .66, .70, .72, .74, .72][m]
            cx, cy = 166 * d * math.cos(b) + 5 * pink(.12 * s, m), 134 * d * math.sin(b) + 5 * pink(.12 * s, m + 9)
            turn = b + 1.2 + .4 * pink(.08 * s, m + 20)
            f = np.linspace(0, TAU, 60)
            ex, ey = 23 * np.sign(np.cos(f)) * np.abs(np.cos(f)) ** .7, 11.5 * np.sign(np.sin(f)) * np.abs(np.sin(f)) ** .8
            f = np.linspace(-1, 1, 90)
            fx, fy = 19 * f, 7.2 * np.sin(f * 15 + .5 * s) * np.sqrt(np.clip(1 - f ** 4, 0, 1))
            for px, py, r, c in ((ex, ey, 2.6, pal.mix("accent", "main", .25)), (fx, fy, 1.8, pal.mix("accent", "light", .45))):
                self.tube(np.stack([cx + px * math.cos(turn) - py * math.sin(turn), cy + px * math.sin(turn) + py * math.cos(turn), 0 * px + (4 if r < 2 else 2)], -1), r, c)
            v_ = (cx, cy)
            if m < 3:
                self.lights = getattr(self, "lights", []) if m else []
                self.lights.append(v_)
        # Golgi, and the folded sheets around the nucleus
        for m in range(5):
            f = np.linspace(-1, 1, 30)
            self.tube(np.stack([-34 - 7.5 * m + 9 * f ** 2 - 4, 34 + (25 - 2.4 * m) * f + 3 * np.sin(.4 * s + m), 0 * f + 2], -1), 2.9, pal.mix("light", "main", .16 * m))
        for m in range(4):
            f = np.linspace(-1.05 + .1 * m, 1.25 - .06 * m, 60)
            r = nr + 11 + 8 * m + 2.2 * np.sin(9 * f + .4 * s + m)
            self.tube(np.stack([nx + r * np.cos(f + .25), ny + r * np.sin(f + .25) * .95, 0 * f - 4], -1), 2.4, pal.mix("main", "light", .35))
            on = np.arange(0, 60, 3)
            self.put(np.stack([nx + (r + 3.4)[on] * np.cos(f + .25)[on], ny + (r + 3.4)[on] * np.sin(f + .25)[on] * .95, 0 * f[on]], -1), 1.7, pal.color("steel"))
        # what swims between: vesicles, and very many proteins
        n = 420
        for k in range(n):
            b, d = TAU * self.own(k), .94 * math.sqrt(self.own(k, 1))
            x, y = 160 * d * math.cos(b + .02 * s) + 6 * pink(.35 * s, k), 128 * d * math.sin(b + .02 * s) + 6 * pink(.35 * s, k + 500)
            if math.hypot(x - nx, y - ny) < nr + 6 or (x / 158) ** 2 + (y / 126) ** 2 > 1:
                continue
            kind = k % 9
            self.put([x, y, -16 + 8 * self.own(k, 2)], [1.5, 1.9, 2.4, 1.6, 2.0, 1.5, 2.7, 1.8, 4.6][kind] if k < 300 or kind < 8 else 1.6,
                     pal.mix(("main", "steel", "main", "light", "steel", "main", "main", "steel", "light")[kind], "background", .45))
        self.show(v, a)
        for m, (x, y) in enumerate(self.lights):
            v.spark(x, y, a * max(0, math.sin(.8 * t + 2.1 * m)) ** 3, 1.1)

    def draw_division(self, v, t, a):
        pal = v.pal
        long = max(12.0, self.seconds * .92)
        f = min(1.0, max(0, t - 1.0) / long)
        ready, line, part, pinch = step(f, 0, .22), step(f, .20, .42), step(f, .48, .70), step(f, .60, .95)
        # Cassini: |z - c| |z + c| = b^2
        c = 1e-3 + 84 * step(f, .45, .95)
        b = c * (1.32 - .335 * pinch) if c > 40 else math.sqrt(c * c + 78 ** 2 * (1 - c / 84) + (84 * 1.05) ** 2 * (c / 84))
        size = 100 / math.sqrt(b * b) if c < 40 else 1.0
        ovals = []
        if b > c:                                            # one line around both
            g = np.linspace(0, TAU, 500)
            r = np.sqrt(c * c * np.cos(2 * g) + np.sqrt(np.maximum(0, b ** 4 - (c * c * np.sin(2 * g)) ** 2)))
            ovals.append((r * np.cos(g), r * np.sin(g)))
        else:
            top = .5 * math.asin(min(1, (b / c) ** 2)) * .9999
            g = np.concatenate([np.linspace(-top, top, 200), np.linspace(top, -top, 200)])
            sign = np.concatenate([np.ones(200), -np.ones(200)])
            r = np.sqrt(np.maximum(0, c * c * np.cos(2 * g) + sign * np.sqrt(np.maximum(0, b ** 4 - (c * c * np.sin(2 * g)) ** 2))))
            for side in (1, -1):
                ovals.append((side * r * np.cos(g), r * np.sin(g)))
        now = max(np.ptp(np.concatenate([o[0] for o in ovals])) / 2, 1)
        size = (122 + 40 * step(f, .45, .95)) / now
        for x, y in ovals:
            x, y = np.append(x, x[0]) * size, np.append(y, y[0]) * size
            v.path(list(zip(x, y)), 0, "main", 1.0, closed=True, fill=pal.mix("background", "main", .18), fill_a=a)
            self.wall(x, y, pal.color("light"), pal.mix("light", "main", .5))
        pole = 62 + 30 * part
        for side in (-1, 1):                                 # the poles, and the threads
            self.put([[side * pole, 0, 4]], 5.0 * step(f, .08, .2) * (1 - step(f, .85, 1)) + .01, pal.color("accent"))
        show = step(f, .12, .30) * (1 - step(f, .74, .90))
        tones = [pal.color("accent"), pal.mix("accent", "light", .55), pal.color("light"), pal.mix("main", "light", .45)]
        places = []
        for k in range(4):
            wild = np.array([26 * math.cos(1.7 * k + .6) + 5 * pink(.3 * t, k), 26 * math.sin(1.7 * k + .6) + 5 * pink(.3 * t, k + 5)])
            mid = np.array([0, -39 + 26 * k + 1.5 * pink(1.2 * t, k)])
            at = wild + (mid - wild) * line
            tilt = (1 - line) * (2.2 * k + .5)
            for side in (-1, 1):
                x = at[0] + side * (3.4 + (pole - 16) * part)
                y = at[1] * (1 - .35 * step(f, .62, .9))
                g = np.linspace(-1, 1, 22)
                loose = 1 - ready * (1 - step(f, .82, 1.0))  # before and after: a loose thread in the nucleus
                bend = side * (-.6 * g ** 2 * 5 * (1 - line) - 13 * np.abs(g) * part * (1 - step(f, .72, .9)))
                px, py = bend, 10.5 * g
                curl = np.stack([14 * np.sin(5 * g + k * 2 + side), 12 * np.sin(7 * g + k * 1.3 + 2 * side)], -1)
                px, py = px * (1 - loose) + curl[:, 0] * loose, py * (1 - loose) + curl[:, 1] * loose
                rx, ry = px * math.cos(tilt) - py * math.sin(tilt), px * math.sin(tilt) + py * math.cos(tilt)
                self.tube(np.stack([x + rx, y + ry, 0 * rx + 3 + k], -1), 3.4 - 1.7 * loose, tones[k])
                places.append((x + rx[11], y + ry[11], side))
        halo = max(1 - step(f, .10, .22), step(f, .80, .95))
        if halo > .01:                                       # the skin of the nucleus
            for side in ([0] if f < .4 else [-1, 1]):
                g = np.linspace(0, TAU, 60, endpoint=False)
                x = side * (3.4 + (pole - 16))
                self.put(np.stack([x + 41 * (1 - .22 * abs(side)) * np.cos(g), 41 * (1 - .12 * abs(side)) * np.sin(g), 0 * g - 3], -1), 2.4, pal.mix("background", pal.mix("main", "accent", .3), halo))
        for k in range(150):
            b_, d = TAU * self.own(k), math.sqrt(self.own(k, 1))
            o = ovals[k % len(ovals)]
            i = int(b_ / TAU * (len(o[0]) - 1))
            mx, my = (o[0].mean(), 0) if len(ovals) > 1 else (0, 0)
            x, y = mx + (o[0][i] - mx) * d * .88, my + (o[1][i] - my) * d * .88
            self.put([[x * size + 3 * pink(.4 * t, k), y * size + 3 * pink(.4 * t, k + 300), -14]], 1.6 + 1.2 * self.own(k, 2), pal.mix(("main", "steel", "light")[k % 3], "background", .5))
        if show > .01:
            for x, y, side in places:
                w = np.linspace(0, 1, 24)
                v_ = np.stack([side * pole + (x - side * pole) * w, y * w + 5 * np.sin(math.pi * w) * np.sign(y) * .8, 0 * w - 6], -1)
                self.put(v_, 1.0, pal.mix("background", "steel", .2 + .8 * show))
        self.show(v, a)
        for side in (-1, 1):
            v.spark(side * pole, 0, a * step(f, .08, .2) * (1 - step(f, .85, 1)), 1.1)

    def draw_membrane(self, v, t, a):
        from molecules import data
        pal = v.pal
        size = 2.35                                          # drawing units in 1e-10 m
        thick = 19 * size
        for k in range(46):
            for j in range(4):
                for side in (-1, 1):
                    i = k * 4 + j + (side > 0) * 200
                    x = -178 + 7.9 * k + (j % 2) * 3.9 + 1.3 * pink(.7 * t, i)
                    z = -30 + 18 * j
                    if abs(x) < 25 * size * .98 and True:
                        continue
                    wave = 5 * math.sin(.021 * x + .5 * t) + 3 * math.sin(.05 * x - .4 * t + j)
                    head = side * (thick + 1.4 * pink(.8 * t, i + 77)) + wave
                    self.put([[x, head, z]], 4.6, pal.mix("main", "background", .10 * (3 - j)))
                    for leg in (-1.6, 1.6):
                        w = np.linspace(.14, .92, 6)
                        self.put(np.stack([x + leg + 1.7 * np.sin(5 * w + 3 * self.own(i) + 1.3 * t * (leg > 0)) * w, head - side * (thick - 2) * w, z + 0 * w], -1), 1.35, pal.mix(pal.mix("steel", "light", .35), "background", .10 * (3 - j)))
        d = data()
        p, chain = d["potassium channel|at"] / 100, d["potassium channel|chain"]
        ids = sorted(set(chain.tolist()))
        p = np.stack([p[:, 1], -p[:, 0], p[:, 2]], -1)       # its axis stands upright (turned, not mirrored)
        g = .16 * t
        p = np.stack([p[:, 0] * math.cos(g) + p[:, 2] * math.sin(g), p[:, 1], p[:, 2] * math.cos(g) - p[:, 0] * math.sin(g)], -1)
        front = p[:, 2] > 4                                  # cut open, so that the way through is seen
        tone = np.array([pal.mix("accent", "steel", .15), pal.mix("accent", "light", .5), pal.mix("accent", "main", .35), pal.mix("light", "accent", .25)])
        self.put(p[~front] * size, 1.75 * size, tone[[ids.index(c) for c in chain[~front]]])
        ion = pal.mix("light", (1, 1, 1), .5) if pal.dark else pal.mix("main", (0, 0, 0), .2)
        lit = []
        pace = .55                                           # ions in a second
        for k in range(-7, 7):                               # they come from the full side, go through one by one, and spread
            f = (t * pace) % 1 + k
            q = math.floor(t * pace) - k
            y = 21 * f
            spread = max(0, abs(y) - 62)
            x, z = spread * 1.5 * math.sin(6 * self.own(q % 500)) + 1.2 * pink(2 * t, q), 6 + spread * .4
            if abs(y) < 150:
                self.put([[x, y, z]], 4.0, ion)
                lit.append((x, y))
        for k in range(26):
            x, y = 350 * (self.own(k, 5) - .5) + 14 * pink(.25 * t, k), -(88 + 58 * self.own(k, 6)) if k < 20 else 92 + 50 * self.own(k, 6)
            self.put([[x + 9 * pink(.3 * t, k + 40), y + 9 * pink(.3 * t, k + 80), -10]], 4.0, ion)
        self.show(v, a)
        for x, y in lit:
            v.spark(x, y, a * math.exp(-(y / 26) ** 2), 1.2)
        v.tick(t * pace + 7, 0, 0, "xylophone", a, height=self.own(int(t * pace) % 90), name="ions")

    def draw_walker(self, v, t, a):
        pal = v.pal
        pair = 34.0                                          # drawing units for 8 nm: one step
        pace = 1.55                                          # steps in a second
        n = math.floor(t * pace)
        f = step(t * pace - n, .30, .88)                     # it waits, then the free head swings forward
        go = (n + f) * pair
        r = 13 / 8 * pair * .97                              # the thread is 25 nm thick
        for k in range(math.floor((go - 215) / pair) * 2, math.ceil((go + 215) / pair) * 2):
            for j in range(13):
                g = TAU * j / 13 + .25
                x = (k + .5) * pair / 2 + 3 / 13 * j * pair / 2 - go
                y, z = -math.cos(g) * r, math.sin(g) * r
                if z > -8 and abs(x) < 200:
                    self.put([[x, 98 + y, z]], pair / 4 * 1.12, pal.mix("main", "background", .12) if k % 2 else pal.mix("light", "main", .35))
        top = 98 - r
        feet = []
        for foot in (0, 1):
            on = n + (0 if n % 2 == foot else -1)            # the pair where this foot stands
            swing = n % 2 != foot
            x = (on + (2 * f if swing else 0)) * pair - go
            y = top - 12 - (26 * math.sin(math.pi * f) if swing else 0)
            feet.append((x, y, 14 - 28 * foot if not swing else (14 - 28 * foot) * (1 + .5 * math.sin(math.pi * f))))
        hip = np.array([(feet[0][0] + feet[1][0]) / 2 + 3, top - 46 + 3 * math.sin(math.pi * f), 0])
        lag = 7 * math.sin(TAU * (t * pace - .2))
        load = np.array([hip[0] - 16 - lag, hip[1] - 88 + 2.5 * math.sin(TAU * t * pace + 1), 0])
        for k, (x, y, z) in enumerate(feet):
            c = (pal.color("accent"), pal.mix("accent", "light", .4))[k]
            self.put([[x, y, z], [x + 8, y - 6, z + 3], [x - 7, y - 7, z - 2], [x + 1, y + 6, z + 2]], [10.5, 7.5, 7.5, 7.5], c)
            w = np.linspace(0, 1, 16)[:, None]
            knee = (np.array([x, y, z]) + hip) / 2 + [7, 0, 0]
            line = (1 - w) ** 2 * np.array([x, y - 8, z]) + 2 * w * (1 - w) * knee + w ** 2 * hip
            self.tube(line, 2.6, c)
        for side in (-1, 1):                                 # two chains wound around each other
            w = np.linspace(0, 1, 60)
            at = hip + (load + [6, 40, 0] - hip) * w[:, None]
            at = at + np.stack([3.0 * np.cos(9 * w * 2 + (side > 0) * math.pi) + 4 * np.sin(math.pi * w), 0 * w, 3.0 * np.sin(9 * w * 2 + (side > 0) * math.pi)], -1)
            self.tube(at, 2.4, pal.mix("accent", "steel", .35))
        k = np.arange(420) + .5                              # the load: a bubble of lipids
        h, g = 1 - 2 * k / 420, k * TAU * .6180339887 + .1 * t
        ball = np.stack([np.sqrt(1 - h * h) * np.cos(g), h, np.sqrt(1 - h * h) * np.sin(g)], -1)
        self.put(ball * 38 + load, 4.6, np.where((np.arange(420) % 17 == 0)[:, None], pal.color("light"), pal.mix("steel", "light", .2)))
        for k in range(60):                                  # what swims by
            x = (self.own(k) * 420 - go * (.55 + .3 * self.own(k, 3))) % 420 - 210
            self.put([[x, -140 + 200 * self.own(k, 1) + 8 * pink(.6 * t, k), -60]], 2 + 3.4 * self.own(k, 2), pal.mix("main", "background", .72))
        self.show(v, a)
        x, y, _ = feet[(n + 1) % 2]
        v.spark(feet[n % 2][0], feet[n % 2][1] + 8, a * math.exp(-max(0, t * pace - n) / .35), 1.2)
        v.tick(t * pace + .12, x, y, "marimba", a, height=.35 + .3 * (n % 2), name="steps")


def test():
    import cairo
    import colors
    import stage
    from rng import Rng
    pal = stage.Palette(colors.scheme("alasin"))
    for what in Cell.WHATS:
        cell = Cell(dict(what=what), Rng(1))
        old = None
        for t in np.arange(2.0, 16.0, .5):
            c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 160, 90))
            c.scale(.25, .25)
            seen = []
            for s in (t, t + 1 / 30):
                c.set_source_rgb(0, 0, 0)
                c.paint()
                cell.draw(stage.View(c, pal, 320, 180, 0, 0, 1, 1), s, .5)
                c.get_target().flush()
                seen.append(np.array(np.frombuffer(c.get_target().get_data(), np.uint8), int))
            assert np.abs(seen[0] - seen[1]).mean() < 6, (what, t, "jumps", np.abs(seen[0] - seen[1]).mean())
            assert old is None or np.abs(seen[0] - old).mean() > .05, (what, t, "stands still")
            old = seen[0]
    print("cells all right")
