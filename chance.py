"""The picture "chance": luck, and what is behind it.

  dice   two dice are thrown: rigid bodies that fall, bounce, slide and come to rest (Newton and Euler; the corners push back like springs with friction).
         Then hundreds of throws: each one is luck, all together make a triangle
  coin   a coin is flipped, once; then again and again: the share of heads wanders, and closes in on one half as 1/sqrt(n)

  python3 chance.py       tests
"""
import functools
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import window
from pictures import Picture
from rng import Rng
from stage import step
from width import COUNT
from work import mid, put

TAU = 2 * math.pi
HALF, G = .10, 9.80665                                       # m, half an edge of a large die; m/s^2
CORNERS = np.array([[a, b, c] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], float)
FACES = {1: (2, 1), 6: (2, -1), 2: (1, 1), 5: (1, -1), 3: (0, 1), 4: (0, -1)}       # number: axis, sign; two that are opposite make 7
SPOTS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)], 5: [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)],
         6: [(-1, -1), (1, 1), (-1, 1), (1, -1), (-1, 0), (1, 0)]}


def turned(R, w, dt):
    """R after the turning w (rad/s) for dt: the formula of Rodrigues"""
    n = math.sqrt(w @ w)
    if n < 1e-9:
        return R
    x, y, z = w / n
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return (np.eye(3) + math.sin(n * dt) * K + (1 - math.cos(n * dt)) * K @ K) @ R


def throw(r, x, y, seconds=3.2, dt=1 / 1500, every=25):
    """One die, 1 kg -> (its places, its turnings) for each 1/60 s, and when it hits the table"""
    p, v = np.array([x, y, .55]), np.array([r.uniform(1.5, 2.0), r.uniform(-.12, .12), r.uniform(-.6, .4)])
    w = np.array([r.uniform(-9, 9), r.uniform(7, 15), r.uniform(-9, 9)])
    R = turned(turned(np.eye(3), np.array([1.0, 0, 0]), r.uniform(0, TAU)), np.array([0, .6, .8]), r.uniform(0, TAU))
    stiff, damp, rub, turn = 9000.0, 24.0, .45, (2 * HALF) ** 2 / 6          # N/m, N s/m, 1, m^2
    where, how, hits, free = [], [], [], True
    for k in range(int(seconds / dt)):
        if k % every == 0:
            where.append(p.copy())
            how.append(R.copy())
        arm = CORNERS @ R.T * HALF
        deep = -(p[2] + arm[:, 2])
        force, moment = np.array([0, 0, -G]), np.zeros(3)
        touch = np.flatnonzero(deep > 0)
        for i in touch:
            a = arm[i]
            u = v + np.array([w[1] * a[2] - w[2] * a[1], w[2] * a[0] - w[0] * a[2], w[0] * a[1] - w[1] * a[0]])
            push = max(0.0, stiff * deep[i] - damp * u[2])
            slide = math.hypot(u[0], u[1])
            f = np.array([-rub * push * u[0] / (slide + .02), -rub * push * u[1] / (slide + .02), push])
            force = force + f
            moment = moment + np.array([a[1] * f[2] - a[2] * f[1], a[2] * f[0] - a[0] * f[2], a[0] * f[1] - a[1] * f[0]])
        if len(touch) and free and v[2] < -.25:
            hits.append((k * dt, min(1.0, -v[2] / 3)))
        free = len(touch) == 0
        v = v + dt * force
        w = w + dt * moment / turn                                      # (a cube turns equally well around every axis)
        if len(touch):
            w = w * (1 - 1.2 * dt)
        p = p + dt * v
        R = turned(R, w, dt)
    return np.array(where), np.array(how), hits


def top(R):
    """The number that lies up, and how flat the die lies (1: quite)"""
    n = max(FACES, key=lambda n: FACES[n][1] * R[2, FACES[n][0]])
    return n, FACES[n][1] * R[2, FACES[n][0]]


@functools.lru_cache(16)
def two(seed):
    """Two dice that lie flat in the end and never touch each other"""
    r = Rng(seed)
    while True:
        a, b = throw(r, -1.35, -.24), throw(r, -1.60, .26)
        rest = (a[0][-1] + b[0][-1]) / 2 * np.array([1, 1, 0]) + np.array([0, .12, 0])         # they come to rest in the middle
        a, b = (a[0] - rest, a[1], a[2]), (b[0] - rest, b[1], b[2])
        if min(top(a[1][-1])[1], top(b[1][-1])[1]) > .999 and np.linalg.norm(a[0] - b[0], axis=1).min() > .36 and np.abs(a[0][-1] - b[0][-1])[:2].max() < .8:
            return a, b


class Chance(Picture):
    """Luck and randomness: dice (two dice are thrown and come to rest; then hundreds of throws grow into a triangle), coin (a coin is flipped; then its share of heads closes in on one half)"""
    about = "luck, chance, risk, probability, decisions under uncertainty, games, statistics, many small accidents that make a law. what: dice, coin"
    options = dict(what="dice")
    WHATS = ["dice", "coin"]
    seconds = 16.0

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        return out or ([] if given.get("what", "dice") in cls.WHATS else [f"chance: what is one of {', '.join(cls.WHATS)}"])

    def make(self, r):
        self.seed = r.below(1 << 30)
        if self.what == "dice":
            self.pair = two(self.seed % 64)
            self.result = [top(q[1][-1])[0] for q in self.pair]
            self.rolls = [tuple(self.result)] + [(1 + r.below(6), 1 + r.below(6)) for _ in range(359)]
        else:
            self.flips = np.array([r.below(2) for _ in range(500)])
            self.share = np.cumsum(self.flips) / np.arange(1, 501)

    def draw(self, v, t, u):
        t = max(0.0, t)
        getattr(self, "draw_" + self.what)(v, t, min(1.0, t / self.seconds))

    def seen(self, q, height=1.45, back=2.05):
        """A point of the table (m) on the screen: from in front and above"""
        w = math.atan2(height, back)
        x, y, z = q[0], q[1] + back, q[2] - height
        deep = y * math.cos(w) - z * math.sin(w)
        up = y * math.sin(w) + z * math.cos(w)
        return 330 * x / deep, 10 - 330 * up / deep

    def die(self, v, p, R, a=1.0):
        eye = np.array([0, -2.05, 1.45])
        ivory = v.pal.mix((.96, .94, .88), "accent", .05)
        shadow = [self.seen((q[0] + .10 * p[2], q[1] + .05 * p[2], 0)) for q in p + CORNERS @ R.T * HALF * 1.02]
        c = np.mean(shadow, 0)
        shadow = sorted(shadow, key=lambda q: math.atan2(q[1] - c[1], q[0] - c[0]))
        v.path(shadow, 5, (0, 0, 0), .0, closed=True, fill=(0, 0, 0), fill_a=.38 * a / (1 + 2 * max(0, p[2] - HALF)))
        for n, (axis, sign) in FACES.items():
            out = R[:, axis] * sign
            if out @ (eye - p - out * HALF) <= 0:
                continue
            e, f = R[:, (axis + 1) % 3], R[:, (axis + 2) % 3]
            to = lambda q, up=1.0: self.seen(p + HALF * (out * up + e * q[0] + f * q[1]))
            light = .52 + .48 * max(0.0, out @ np.array([-.35, -.45, .82]))
            face = tuple(q * light for q in ivory)
            v.path([to(q) for q in box(0, 0, 1.96, 1.96, .30)], 1.6, tuple(q * light * .93 for q in ivory), a, closed=True, fill=face, fill_a=a)
            for s in SPOTS[n]:
                v.path([to((.52 * s[0] + .19 * math.cos(b), .52 * s[1] + .19 * math.sin(b))) for b in np.linspace(0, TAU, 15)], 0, "accent", 1, closed=True, fill=(.12, .10, .14) if n != 1 else "accent", fill_a=a)

    def flat(self, v, x, y, n, size, a):
        v.path(box(x, y, size, size, size * .2), .7, "silver", a, closed=True, fill=v.pal.mix((.96, .94, .88), "accent", .05), fill_a=a)
        for s in SPOTS[n]:
            v.dot(x + .27 * size * s[0], y + .27 * size * s[1], .10 * size, (.12, .10, .14) if n != 1 else "accent", a)

    def draw_dice(self, v, t, p):
        away = step(p, .34, .42)
        if away < 1:
            a = 1 - away
            v.path([self.seen(q) for q in ((-.92, -.62, 0), (.92, -.62, 0), (1.15, .95, 0), (-1.15, .95, 0))], 1.4, "accent", .5 * a, closed=True, fill=v.pal.mix("background", (.08, .30, .20), .75), fill_a=a)
            s = t * 3.2 / (.24 * self.seconds)                           # (in a long scene they fall in slow motion)
            k = min(len(self.pair[0][0]) - 1.001, 60 * s)
            i, f = int(k), k % 1
            some = []
            for where, how, _ in self.pair:
                R = how[i] * (1 - f) + how[i + 1] * f
                R, _ = np.linalg.qr(R)
                R = R * np.sign((R * how[i]).sum(0))
                some.append((where[i] * (1 - f) + where[i + 1] * f, R))
            for q, R in sorted(some, key=lambda q: -q[0][1]):
                self.die(v, q, R, a)
            n = 0
            for (where, how, hits), (q, _) in zip(self.pair, some):
                for at, hard in hits:
                    n += s > at
                    if 0 < s - at < .3:
                        v.spark(*self.seen((q[0], q[1] - .1, 0)), (1 - (s - at) / .3) * hard, 1)
            v.tick(n, 0, 60, "wood", .9 * a, height=.35 + .3 * (n % 3) / 2)
        if away <= 0:
            return
        many = len(self.rolls)
        done = many * step(p, .40, .93) ** 2.4                           # slowly first, then ever faster
        now = min(many, int(done))
        full = [0] * 13
        w, high, x0, floor = 25.0, 3.05, -150.0, 116.0
        cells = {}
        for a, b in self.rolls[:now]:
            full[a + b] += 1
        for s in range(2, 13):
            x = x0 + (s - 2) * 30
            tone = "accent" if s == 7 else "main"
            v.rects([(x - w / 2, floor - high * (k + 1), w, high * .82) for k in range(full[s])], tone, away)
            v.words(x, floor + 15, str(s), 11, "text", away, align=.5)
            want = many * (6 - abs(7 - s)) / 36
            cells[s] = (x, floor - high * want)
        law = step(p, .90, .97)
        if law > 0:
            v.path(list(cells.values())[:max(2, round(11 * law))], 1.6, "text", .9 * law, cap=True)
        v.path([(x0 - 18, floor), (-x0 + 18, floor)], 1.1, "steel", away)
        a, b = self.rolls[min(now, many - 1)]
        f = done % 1 if now < many else 1.0
        beat = 1 + .10 * math.exp(-5 * f) * (done < 40)
        self.flat(v, -138, -108, a, 34 * beat, away)
        self.flat(v, -96, -108, b, 34 * beat, away)
        v.words(-70, -103, f"{min(now + 1, many)}", 15, "text", away)
        if now < many:
            x, y = x0 + (a + b - 2) * 30, floor - high * (full[a + b] + 1)
            g = f if done < 60 else .9
            q = mid((-117, -90), (x, y), g)
            v.spark(q[0], q[1] - 40 * math.sin(math.pi * g), .9, 1)
        v.tick(done, x0 + (a + b - 2) * 30, floor, "xylophone", .55, height=(a + b - 2) / 10)

    def coin(self, v, x, y, r, turn, a=1.0):
        """turn 0: heads to us; pi: tails"""
        c = math.cos(turn)
        flat = max(.03, abs(c))
        gold = v.pal.mix((.93, .72, .28), "accent", .25)
        thick = .13 * r * abs(math.sin(turn)) * (1 if math.sin(turn) * c > 0 else -1)
        v.path(arc(x, y + thick, r, n=49, q=flat), 0, gold, 1, closed=True, fill=v.pal.mix(gold, (0, 0, 0), .45), fill_a=a)
        v.path([(x - r, y), (x - r, y + thick), (x + r, y + thick), (x + r, y)], 0, gold, 1, closed=True, fill=v.pal.mix(gold, (0, 0, 0), .45), fill_a=a)
        shine = .5 + .5 * math.sin(turn * 1.0 + .8)
        v.path(arc(x, y, r, n=49, q=flat), .05 * r, v.pal.mix(gold, (1, 1, .9), .4), a, closed=True, fill=v.pal.mix(gold, (1, 1, .9), .30 * shine), fill_a=a)
        v.path(arc(x, y, r * .84, n=49, q=flat), .02 * r, v.pal.mix(gold, (0, 0, 0), .35), a, closed=True)
        ink = v.pal.mix(gold, (0, 0, 0), .45)
        to = lambda q: [(x + i * r, y + j * r * flat) for i, j in q]
        if c > 0:                                                        # a head
            v.path(to([(-.10, .52), (-.04, .30), (-.24, .18), (-.32, -.10), (-.20, -.42), (.08, -.52), (.30, -.36), (.32, -.12), (.42, .06), (.31, .10), (.30, .28), (.12, .32), (.14, .52)]), 0, ink, 1, closed=True, fill=ink, fill_a=a)
        else:                                                            # tails: a branch with leaves
            v.path(to([(-.05, .55), (0, .1), (.03, -.5)]), .05 * r, ink, a)
            for k in range(4):
                for s in (-1, 1):
                    b = .36 - .24 * k
                    v.path(to([(0, b), (s * .20, b - .20), (s * .36, b - .20), (s * .20, b - .02)]), 0, ink, 1, closed=True, fill=ink, fill_a=a)

    def draw_coin(self, v, t, p):
        away = step(p, .34, .42)
        T = .24 * self.seconds                                           # the flight; the height follows the parabola
        f = min(1.0, max(0.0, (t - .05 * self.seconds) / T))
        first = 6 * TAU + (0 if self.flips[0] else math.pi)
        if away < 1:
            a, floor = 1 - away, 92.0
            y = floor - 190 * 4 * f * (1 - f) if f > 0 else floor
            turn = first * f
            low = step(f, .97, 1.0)
            v.path(arc(0, floor + 26, 52 * (1 - .5 * (floor - y) / 190), q=.2), 0, "main", 1, closed=True, fill=(0, 0, 0), fill_a=.35 * a)
            for k in range(8, 0, -1):
                g = max(0.0, f - .012 * k)
                if 0 < f < 1:
                    v.glow(0, floor - 760 * g * (1 - g), 30, .10 * a)
            self.coin(v, 0, y - 12, 34, turn, a)
            if f >= 1:
                s = t - .05 * self.seconds - T
                v.glow(0, floor - 12, 70, .5 * a * math.exp(-s))
                v.spark(0, floor - 12, a * math.exp(-2 * s), 2)
            v.tick(turn / math.pi if f < 1 else first / math.pi, 0, y, "card", .5 * a, height=.3 + .6 * (floor - y) / 190)
            v.tick(float(f > 0) + (f >= 1), 0, 0, "xylophone", a, height=.8, name="ring")
        if away <= 0:
            return
        many = len(self.flips)
        done = 1 + (many - 1) * step(p, .40, .94) ** 2.6
        n = int(done)
        x = lambda k: -160 + 330 * math.sqrt(k / many)
        y = lambda s: 118 - 150 * s
        lines = [[(x(k), max(y(1), min(y(0), y(.5 + s / math.sqrt(k))))) for k in np.linspace(1, many, 160)] for s in (-1, 1)]       # two standard deviations
        v.path(lines[0] + lines[1][::-1], 0, "main", 1, closed=True, fill="main", fill_a=.16 * away)
        v.path([(x(0), y(.5)), (x(many), y(.5))], 1, "silver", .7 * away, dash=(4, 4))
        v.path([(x(0), y(0)), (x(0), y(1))], 1, "steel", away)
        for s, text in ((1, "1"), (.5, "½"), (0, "0")):
            v.words(x(0) - 7, y(s) + 4, text, 11, "silver", away, align=1)
        way = [(x(k + 1), y(self.share[k])) for k in range(n)]
        if n > 1:
            v.path(way, 1.8, "accent", away, cap=True)
        v.spark(*way[-1], away, 1)
        g = done % 1 if n < many else 0
        fast = done > 60
        turn = 0 if self.flips[min(n, many) - 1] else math.pi
        self.coin(v, -118, -100 - (0 if fast else 26 * math.sin(math.pi * g)), 25, turn + (0 if fast else TAU * g), away)
        v.words(-82, -95, f"{n}", 15, "text", away)
        v.tick(COUNT * (1 - math.log(done) / math.log(many)), 0, y(.5), "width", away)      # (the funnel, 1 / sqrt(n), in octaves)
        v.tick(done, 0, way[-1][1], "xylophone", .5, height=float(self.share[n - 1]))


def test():
    count, r = np.zeros(7), Rng(11)
    for _ in range(36):
        where, how, hits = throw(r, 0, 0)
        n, flat = top(how[-1])
        assert abs(np.linalg.det(how[-1]) - 1) < 1e-6 and hits
        if flat > .999:
            assert abs(where[-1, 2] - HALF) < .003
            count[n] += 1
        v = np.diff(where[-6:], axis=0) * 60
        assert np.abs(v).max() < .25 or flat < .999, "it still moves"
    assert count.sum() >= 33 and count.max() <= 15, count                # they come to rest on a face, and not always on the same
    assert all(sum(n for n in FACES if FACES[n][0] == a) == 7 for a in range(3))
    q = Chance(dict(what="coin"), Rng(4))
    assert abs(q.share[-1] - .5) < 4 * .5 / math.sqrt(500)
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for what in Chance.WHATS:
            q = Chance(dict(what=what), Rng(5))
            for t in np.linspace(-1, 20, 40):
                q.draw(v, float(t), .5)
    print("chance all right:", *(int(x) for x in count[1:]))


if __name__ == "__main__":
    test()
