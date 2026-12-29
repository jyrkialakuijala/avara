"""The picture "comb": a stick goes over a row of things, and each springs back and sounds (ticks.py)"""
import math

import numpy as np

from pictures import Picture
from stage import step


def inverse(y):
    """Where step(x, 0, 1) is y"""
    return .5 - math.sin(math.asin(max(-1, min(1, 1 - 2 * y))) / 3)


class Comb(Picture):
    """Rods, points or bars in a row; something goes over them, there and back, and each springs, lights up and sounds a little different"""
    about = "one after another, counting, checking each one, data in an array, rows and columns, routine, texture, rhythm, craft. what: rods (a stick over a fence), points (an array that is read row by row), bars (two mallets on a xylophone)"
    options = dict(what="rods", count=34)
    seconds, weather = 16.0, None
    WHATS = ["rods", "points", "bars"]

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "rods") not in cls.WHATS:
            out.append(f"comb: 'what' is one of {', '.join(cls.WHATS)}")
        if not out and not 8 <= given.get("count", 34) <= 60:
            out.append("comb: count is from 8 to 60")
        return out

    def make(self, r):
        self.n = 13 if self.what == "bars" else int(self.count)
        self.own = [r.uniform(-1, 1) for _ in range(120)]
        a, b = r.uniform(0, 6), r.uniform(0, 6)
        self.line = [.5 + .28 * math.sin(.21 * k + a) + .14 * math.sin(.47 * k + b) + .05 * self.own[k] for k in range(self.n)]
        # there, back, and there again; a breath between them; each at its own pace
        self.sweeps, t = [], 1.8
        while t < 200:
            k = len(self.sweeps)
            long = self.n / (11.5 + 2.5 * r.uniform(-1, 1)) if self.what != "bars" else self.n / (7 + 1.5 * r.uniform(-1, 1))
            self.sweeps.append((t, long, k % 2))
            t += long + (.35 if k % 2 == 0 else 1.5) + .3 * r.uniform()

    def swept(self, t):
        """-> (place 0 .. n, how many in all, is it moving)"""
        done, place = 0.0, 0.0
        for k, (a, long, back) in enumerate(self.sweeps):
            f = step(t, a, a + long)
            if t < a:
                break
            done, place = (k + f) * self.n, (1 - f if back else f) * self.n
        return place, done, any(a < t < a + long for a, long, _ in self.sweeps)

    def since(self, k, t):
        """s since element k was touched, and the way of the touch"""
        last = 99.0, 1
        for a, long, back in self.sweeps:
            at = a + long * inverse((self.n - k - .5 if back else k + .5) / self.n)
            if at > t:
                break
            last = t - at, -1 if back else 1
        return last

    def draw(self, v, t, u):
        getattr(self, "draw_" + self.what)(v, t, step(t, 0, 1.4))

    def draw_rods(self, v, t, a):
        n, foot = self.n, 104
        gap = 330 / n
        place, done, on = self.swept(t)
        v.path([(-178, foot + 5), (178, foot + 5)], 9, v.pal.mix("background", "accent", .45), a)
        for k in range(n):
            x, high = -165 + gap * (k + .5), 70 + 120 * self.line[k]
            s, way = self.since(k, t)
            slow = 24 - 11 * self.line[k]                    # a long rod swings slower, and longer
            bend = way * 13 * math.exp(-s * slow / 13) * math.sin(slow * s + .3) if s < 5 else 0
            touch = max(0, 1 - abs(place - k - .5) / .8) * on
            lit = math.exp(-s / .35)
            v.path([(x + bend * q ** 2 + 4 * touch * way * q ** 3, foot - high * q) for q in np.linspace(0, 1, 8)], min(4, .42 * gap), v.pal.mix(v.pal.mix("main", "light", .5 + .5 * self.own[k]), "accent", lit), a, cap=True)
            if lit > .05:
                v.glow(x + bend, foot - high, 13, .55 * lit)
        x = -165 + gap * place
        k = min(n - 1, max(0, place - .5))
        y = foot - (70 + 120 * float(np.interp(k, range(n), self.line))) + 12
        v.path([(x + 26, y - 46), (x, y + 3)], 3.4, "text", a, cap=True)
        v.spark(x, y, .8 * a, .9)
        v.tick(done + .5, x, y, "wood", a, height=1 - self.line[int(k)])

    def draw_points(self, v, t, a):
        n, rows = min(24, self.n), 9
        gap = 330 / n
        long = n / 12.0
        s = max(0, t - 1.8)
        row, f = int(s / (long + .22)), min(1.0, s % (long + .22) / long)
        for j in range(rows):
            for i in range(n):
                x, y = -165 + gap * (i + .5), -104 + 26 * j
                late = s - ((row - (row - j) % rows) * (long + .22) + long * (i + .5) / n)        # since this point was read
                if late < 0:
                    late += rows * (long + .22)
                lit = math.exp(-late / .5) if s > 0 and late < s else 0
                value = .5 + .5 * self.own[(i * 7 + j * 31) % 120]
                hop = -5 * lit * math.sin(16 * late) * math.exp(-late / .3)
                v.dot(x, y + hop, 1.6 + 3.0 * value + 1.6 * lit, v.pal.mix(v.pal.mix("steel", "main", value), "accent", lit), a)
        x, y = -165 + 330 * f, -104 + 26 * (row % rows)
        v.path([(x, y - 12), (x, y + 12)], 1.6, "accent", a * (s > 0), cap=True)
        v.path([(-170, y + 13), (170, y + 13)], .5, "accent", .5 * a * (s > 0))
        v.spark(x, y, .7 * a * (s > 0), .9, "light")
        now = .5 + .5 * self.own[(min(n - 1, int(f * n)) * 7 + row % rows * 31) % 120]
        v.tick(row * n + f * n + .5 if s > 0 else 0, x, y, "xylophone" if row % 3 == 2 else "wood", a, height=.2 + .6 * now, name="points")

    def draw_bars(self, v, t, a):
        n = self.n
        gap = 336 / n
        place, done, on = self.swept(t)
        for y, q in ((-38, 1), (46, 1)):
            v.path([(-172, y - 12), (172, y + (6 if y < 0 else -6))], 3, "steel", a, cap=True)
        for k in range(n):
            x, high = -168 + gap * (k + .5), 176 - 92 * k / (n - 1)
            s, _ = self.since(k, t)
            lit = math.exp(-s / .5)
            dip = 4 * math.exp(-s / .12) * math.cos(30 * s) if s < 2 else 0
            c = v.pal.mix(v.pal.mix("accent", "background", .35), v.pal.mix("main", "background", .15), k / (n - 1))
            v.path([(x + p * gap * .41, dip + q * high / 2) for p, q in ((-1, -.97), (-.8, -1), (.8, -1), (1, -.97), (1, .97), (.8, 1), (-.8, 1), (-1, .97))], .9, "light", a, closed=True, fill=v.pal.mix(c, "light", .55 * lit), fill_a=a)
            for q in (-.42, .42):
                v.dot(x, dip + q * high / 2 * .95, 1.5, "background", a)
            if lit > .05:
                v.glow(x, dip, 26, .6 * lit, "light" if k % 2 else "accent")
        back = next((b for s, long, b in reversed(self.sweeps) if t > s), 0)
        for hand in (0, 1):                                  # two mallets take turns: ta with one, ga with the other
            goal = place - .5
            k = 2 * round((goal - hand) / 2) + hand
            k = min(n - 1, max(0, k))
            up = min(1, abs(goal - k)) if on else .6
            f = goal - k if on else 0
            x = -168 + gap * (k + .5 + (f if abs(f) < 1 else math.copysign(1, f)) * .9)
            y = -6 - 34 * math.sin(math.pi / 2 * up) ** 1.2 + 20 * hand
            v.path([(x, y), (x + (34 if hand else -34), y + 96)], 2.2, "text", a, cap=True)
            v.dot(x, y, 6.5, ("accent", "light")[hand], a)
        v.tick(done + .5, -168 + gap * place, 0, "marimba" if (int(done / n) // 2) % 2 == 0 else "xylophone", a, height=(place - .5) / n, name="bars")
