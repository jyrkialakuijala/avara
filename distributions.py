"""The picture "distribution": what comes out when many accidents are added, and when it is not a bell.

  binary    balls fall through rows of pins, each time to the left or to the right (a Galton board): the binomial distribution, and nearly a Gaussian one
  flat      1, 2, 3 ... 8 flat distributions are added: a box, a triangle, and soon a bell (the central limit theorem)
  linear    the same with one whose density rises like a line
  skewed    exponential ones: 1, 2, 4 ... 64. The skewness is 2/sqrt(n), so the bell comes late; the mean and the median come together
  wide      seven narrow ones have made a bell; then one that is eight times as wide is added, and the box is back. More narrow ones change nothing: one has nearly all of the variance
  heavy     Cauchy's: the mean of n is as wide as each one alone. There is never a bell
  average   four quite different distributions with the same mean and the same standard deviation

Each grain is one sum of random numbers of rng.py, and keeps its numbers when more are added. The curve is calculated (a product of the characteristic functions), the dashed
one is the Gaussian distribution with the same mean and variance (heavy: with the same quartiles).

  python3 distributions.py       tests
"""
import functools
import math

import cairo
import numpy as np

from pictures import Picture
from rng import Rng
from stage import step
from work import mid

GRAINS, BIN, SIDE_BY_SIDE = 1500, .2, 3                        # how many; the width of a bin in standard deviations; grains beside each other in it
PER, HIGH, FLOOR = 42.0, 330.0, 108.0                         # units for a standard deviation; units for a density of 1; where the ground is
ROOT3 = math.sqrt(3)
SOURCES = {                                                   # mean 0, standard deviation 1: (density, number from a uniform one)
    "flat": (lambda x: (np.abs(x) < ROOT3) / (2 * ROOT3), lambda u: ROOT3 * (2 * u - 1)),
    "linear": (lambda x: np.where((x > -2 * math.sqrt(2)) & (x < math.sqrt(2)), (x + 2 * math.sqrt(2)) / 9, 0), lambda u: math.sqrt(18) * (np.sqrt(u) - 2 / 3)),
    "skewed": (lambda x: np.where(x > -1, np.exp(-np.maximum(x, -1) - 1), 0), lambda u: -np.log(1 - u) - 1),
    "two": (lambda x: sum(np.exp(-((x - s * .95) / .3122) ** 2 / 2) for s in (-1, 1)) / (2 * .3122 * math.sqrt(2 * math.pi)), None),
    "bell": (lambda x: np.exp(-x * x / 2) / math.sqrt(2 * math.pi), None),
    "heavy": (lambda x: 1 / (math.pi * (1 + x * x)), lambda u: np.tan(math.pi * (u - .5))),
}
WIDER = 8.0
STAGES = dict(flat=(1, 2, 3, 4, 6, 8), linear=(1, 2, 3, 4, 8, 16), skewed=(1, 2, 4, 8, 16, 32, 64), wide=(1, 2, 4, 7, 8, 16), heavy=(1, 2, 4, 8, 16, 32), average=("flat", "two", "skewed", "bell"))


def sizes(what, n):
    """The standard deviations of the first n sources"""
    return [WIDER if what == "wide" and k == 7 else 1.0 for k in range(n)]


@functools.lru_cache(64)
def density(what, n):
    """Of the sum of n, in its own standard deviations (heavy: of the mean, in half-widths) -> (x, density)"""
    x = np.linspace(-5, 5, 501)
    if what == "heavy":
        return x, SOURCES["heavy"][0](x)
    source = SOURCES["flat" if what == "wide" else what][0]
    some = sizes(what, n)
    sd = math.sqrt(sum(s * s for s in some))
    long = 12 * max(sd, 2.0) + 2 * ROOT3 * max(some)
    m = 1 << 14
    grid = (np.arange(m) - m // 2) * (2 * long / m)
    out = 1.0
    for s in set(some):
        f = source(grid / s) / s
        out = out * np.fft.rfft(np.fft.ifftshift(f / f.sum())) ** some.count(s)
    f = np.fft.fftshift(np.fft.irfft(out, m)) / (2 * long / m)
    return x, np.interp(x * sd, grid, f) * sd


def bell(x):
    return np.exp(-x * x / 2) / math.sqrt(2 * math.pi)


def pile(x, tall=HIGH):
    """Grains at x are stacked in bins -> their places in units"""
    k = np.floor(x / BIN).astype(int)
    rank, seen = np.zeros(len(x), int), {}
    for i, q in enumerate(k):
        rank[i] = seen.get(q, 0)
        seen[q] = rank[i] + 1
    wide = BIN * PER / SIDE_BY_SIDE
    high = SIDE_BY_SIDE * tall / (len(x) * BIN)
    return np.stack([k * BIN * PER + (rank % SIDE_BY_SIDE + .5) * wide, FLOOR - (rank // SIDE_BY_SIDE + .5) * high], 1), high


class Distribution(Picture):
    """How distributions add up, as grains that are real random sums: binary (a Galton board makes a bell), flat or linear (1, 2, 3 ... of them become a bell), skewed (the bell comes late; mean and median), wide (one that is much wider than the others decides alone), heavy (extreme values: never a bell), average (four different distributions with the same mean and standard deviation)"""
    about = "statistics, randomness, the bell curve, central limit theorem, many small causes (binary, flat, linear); incomes, waiting times, why the mean is not the usual (skewed); one large risk or factor among small ones (wide); crises, extreme events, why models fail (heavy); why an average hides what matters (average)"
    options = dict(what="flat")
    WHATS = ["binary", "flat", "linear", "skewed", "wide", "heavy", "average"]
    seconds = 18.0
    ROWS, BALLS = 12, 420

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        return out or ([] if given.get("what", "flat") in cls.WHATS else [f"distribution: what is one of {', '.join(cls.WHATS)}"])

    def make(self, r):
        if self.what == "binary":
            self.ways = np.array([[r.below(2) for _ in range(self.ROWS)] for _ in range(self.BALLS)])
            return
        self.stages = STAGES[self.what]
        uniform = lambda n: np.array([r.uniform(0, 1) for _ in range(GRAINS * n)]).reshape(GRAINS, n)
        self.sums = []
        if self.what == "average":
            from scipy.special import ndtri
            u = np.clip((np.argsort(np.argsort(uniform(1)[:, 0])) + .5) / GRAINS, 1e-4, 1 - 1e-4)        # a grain keeps its rank
            two = np.where(u < .5, -.95 + .3122 * ndtri(np.clip(2 * u, 1e-4, 1 - 1e-4)), .95 + .3122 * ndtri(np.clip(2 * u - 1, 1e-4, 1 - 1e-4)))
            for k in self.stages:
                self.sums.append({"two": two, "bell": ndtri(u)}[k] if k in ("two", "bell") else SOURCES[k][1](u))
        else:
            n = self.stages[-1]
            x = SOURCES["flat" if self.what == "wide" else self.what][1](uniform(n)) * np.array(sizes(self.what, n))
            for k in self.stages:
                self.sums.append(x[:, :k].sum(1) / (k if self.what == "heavy" else math.sqrt(sum(s * s for s in sizes(self.what, k)))))
        self.places, self.tall = [], 172.0 if self.what == "skewed" else HIGH          # (its density begins at 1)
        for x in self.sums:
            q, self.size = pile(x, self.tall)
            self.places.append(q)

    def draw(self, v, t, u):
        t = max(0.0, t)
        p = min(1.0, t / self.seconds)
        (self.draw_binary if self.what == "binary" else self.draw_sums)(v, t, p)

    def curve(self, v, x, y, width, color, a, dash=None, x0=0.0, per=PER, high=HIGH, floor=FLOOR, fill=None):
        points = [(x0 + per * i, floor - high * j) for i, j in zip(x, y)]
        if fill:
            v.path([(points[0][0], floor)] + points + [(points[-1][0], floor)], 0, color, 1, closed=True, fill=color, fill_a=fill)
        v.path(points, width, color, a, dash=dash)

    def draw_sums(self, v, t, p):
        S = self.stages
        n = len(S)
        g = min(n - 1e-9, max(0.0, (p - .03) / .90 * n))
        k = int(g)
        f = step((g - k) / .42, 0, 1) if k else 1.0                       # first they move, then one can look
        fall = step(p, 0, .07)
        one, two = self.places[max(0, k - 1)], self.places[k]
        # the grains; each begins a little later than the last
        late = (np.arange(GRAINS) * 7 % 100 / 100) * .35
        q = np.clip(((g - k) / .42 - late) / .65, 0, 1) if k else np.ones(GRAINS)
        q = (q * q * (3 - 2 * q))[:, None]
        at = one * (1 - q) + two * q
        at[:, 1] -= 26 * np.sin(math.pi * q[:, 0]) * (np.abs(two[:, 0] - one[:, 0]) > 1)
        if fall < 1:
            drop = np.clip((p / .07 - 1.6 * late) / .45, 0, 1)
            at[:, 1] = -160 + (at[:, 1] + 160) * drop ** 2
        inside = (np.abs(at[:, 0]) < 178) & (at[:, 1] > -150)
        tones = ("main", "light", v.pal.mix("main", "accent", .35))
        for j, tone in enumerate(tones):
            own = inside & (np.arange(GRAINS) % 3 == j)
            v.dots([tuple(i) for i in at[own]], min(1.25, .46 * self.size), tone, .9)
        # what lies outside of the picture
        if self.what == "heavy":
            for i in np.flatnonzero(np.abs(two[:, 0]) >= 178)[:60]:
                side = 1 if two[i, 0] > 0 else -1
                since = (g - k) - .1 - .8 * (i * 37 % 100) / 100
                if 0 < since < .22:
                    v.spark(side * (60 + 124 * since / .22), 60 - 90 * math.sin(math.pi * .5 * since / .22), 1 - since / .25, 1.1)
        v.path([(-182, FLOOR), (182, FLOOR)], 1, "steel", 1)
        # the calculated curves
        name = lambda i: density(S[i], 1) if self.what == "average" else density(self.what, S[i])
        x, y1 = name(max(0, k - 1))
        _, y2 = name(k)
        y = y1 * (1 - f) + y2 * f
        near = np.abs(x) < 4.2
        self.curve(v, x[near], np.minimum(y, 1.1)[near], 1.8, "accent", fall, high=self.tall)
        if self.what != "average":
            scale = 1.4826 if self.what == "heavy" else 1.0                # the same quartiles
            self.curve(v, x[near], bell(x[near] / scale) / scale, 1.3, "text", .75 * fall, dash=(4, 4), high=self.tall)
        if self.what in ("skewed", "average"):
            self.marks(v, x, y)
        if self.what != "average":
            self.above(v, S, k, f, fall)
            v.words(178, 22, f"n = {S[k] if f > .5 or k == 0 else S[k - 1]}", 14, "text", fall, align=1)
        v.tick(k + (f > .5), 0, 0, "marimba", .9, height=.25 + .1 * k)

    def marks(self, v, x, y):
        """The mean, the median, and for four of the same kind also the standard deviation"""
        part = np.cumsum(y) / y.sum()
        median = float(np.interp(.5, part, x))
        if self.what == "average":
            v.path([(-PER, FLOOR + 14), (PER, FLOOR + 14)], 2.4, "text", .9, cap=True)
            for s in (-1, 1):
                v.path([(s * PER, FLOOR + 9), (s * PER, FLOOR + 19)], 1.6, "text", .9)
                v.path([(s * PER, FLOOR), (s * PER, -60)], .7, "text", .35, dash=(2, 4))
                v.words(s * PER, FLOOR + 32, "−σ" if s < 0 else "+σ", 12, "silver", 1, align=.5)
        v.path([(0, FLOOR), (0, -52)], 1.2, "text", .7, dash=(5, 3))
        v.path([(0, FLOOR + 2), (-6, FLOOR + 12), (6, FLOOR + 12)], 0, "text", 1, closed=True, fill="text")
        v.words(0, FLOOR + 32, "μ", 13, "text", 1, align=.5)
        if self.what == "skewed":                                        # half of the grains lie to its left
            v.path([(PER * median, FLOOR), (PER * median, -34)], 1.4, "accent", .9)
            v.words(PER * median - 5, -40, "½", 13, "accent", 1, align=1)

    def above(self, v, S, k, f, a):
        """The sources, small, and below them which part of the variance each one has"""
        old, new = (S[k - 1] if k else 0), S[k]
        x, y = density("heavy" if self.what == "heavy" else "flat" if self.what == "wide" else self.what, 1)
        lay = lambda n: (min(16, n), math.ceil(n / 16))
        (c1, r1), (c2, r2) = lay(max(1, old)), lay(new)
        w = min(52.0, 340 / c1) * (1 - f) + min(52.0, 340 / c2) * f
        columns = c1 * (1 - f) + c2 * f
        top, tall = -128.0, 24.0 if max(r1, r2) == 1 else 24.0 / (r1 * (1 - f) + r2 * f)
        broad = self.what == "wide" and new >= 8
        for i in range(new):
            come = 1.0 if i < old else step(f, .15 + .5 * (i - old) / max(1, new - old), .5 + .5 * (i - old + 1) / max(1, new - old))
            if come <= 0:
                continue
            cx = (i % 16 - (columns - 1) / 2) * w
            base = top + (i // 16 + 1) * tall * 1.15 - 18 * (1 - come)
            wide = self.what == "wide" and i == 7
            tone = "accent" if wide else ("main", "light")[i % 2]
            s = min(w * .86, 46) / (8.4 if self.what == "heavy" else 4.6)
            near = np.abs(x) < (4.2 if self.what == "heavy" else 2.9)
            if wide:                                                     # eight times as wide as the others, on the same scale, and so eight times as low
                base += 32
                v.path([(-WIDER * ROOT3 * s, base), (-WIDER * ROOT3 * s, base - 6), (WIDER * ROOT3 * s, base - 6), (WIDER * ROOT3 * s, base)], 1.3, tone, a * come, closed=True, fill=tone, fill_a=.45 * a * come)
                continue
            self.curve(v, x[near][::4], np.minimum(1, y[near][::4] / .5), 1.0, tone, a * come, x0=cx, per=s, high=tall * .9, floor=base, fill=.30 * a * come)
        if self.what == "heavy":
            return
        share = lambda n: np.array([s * s for s in sizes(self.what, n)]) / sum(s * s for s in sizes(self.what, n))
        both = np.zeros(new)
        both[:max(1, old)] += share(max(1, old)) * (1 - f)
        both += share(new) * f
        left, y0 = -170.0, -66.0 + 6 * broad
        for i, q in enumerate(both):
            v.rects([(left, y0, max(.2, 340 * q - .8), 6)], "accent" if self.what == "wide" and i == 7 else ("main", "light")[i % 2], .9 * a)
            left += 340 * q
        v.words(-176, y0 + 6, "σ²", 11, "silver", a, align=1)

    # ---------------------------------------------------------------- the board
    def draw_binary(self, v, t, p):
        rows, n = self.ROWS, self.BALLS
        gap, down, top = 22.0, 12.6, -112.0
        floor, per_row = 126.0, .13
        pins = [(gap * (j - i / 2), top + down * i) for i in range(rows) for j in range(i + 1)]
        v.dots(pins, 1.7, "silver", .9)
        for j in range(rows + 2):
            x = gap * (j - (rows + 1) / 2)
            v.path([(x, top + down * rows + 6), (x, floor)], .9, "steel", .8)
        v.path([(-gap * (rows + 1) / 2, floor), (gap * (rows + 1) / 2, floor)], 1.4, "silver", 1)
        v.path([(-26, -146), (-5, -126), (-5, top - 6)], 1.6, "silver", 1)
        v.path([(26, -146), (5, -126), (5, top - 6)], 1.6, "silver", 1)
        # ball i starts at begin[i]: one alone first, then ever more
        last = .92 * self.seconds - rows * per_row - .6
        begin = .3 + last * (np.arange(n) / (n - 1)) ** .42
        since = t - begin
        done = since - rows * per_row - .35
        columns, r = 5, 1.95
        count = np.zeros(rows + 1, int)
        lie, hits = [], 0
        end = self.ways.sum(1)
        for i in range(n):
            s = since[i]
            if s < 0:
                break
            j = end[i]
            c = count[j]
            count[j] += 1
            rest = (gap * (j - rows / 2) + (c % columns - (columns - 1) / 2) * 2 * r, floor - r - 1 - (c // columns) * 2 * r)
            if done[i] >= 0:
                lie.append(rest)
                continue
            k = s / per_row
            hits += 0
            if k < rows:
                m, f = int(k), k % 1
                x0 = gap * (self.ways[i, :m].sum() - m / 2)
                x1 = x0 + gap * (self.ways[i, m] - .5)
                x, y = x0 + (x1 - x0) * f, top + down * (m + f) - 5 - 7 * math.sin(math.pi * f) * (1 - .3 * f)
            else:
                f = min(1.0, (s - rows * per_row) / .35)
                x0 = gap * (j - rows / 2)
                x, y = mid((x0, top + down * rows - 5), rest, f)
                y = top + down * rows - 5 + (rest[1] - top - down * rows + 5) * f * f
            v.dot(x, y, r, "accent", 1)
            if i < 6 or i % 12 == 0:
                v.glow(x, y, 11, .5)
        v.dots(lie, r, "main", 1)
        v.dots(lie[::3], r, "light", 1)
        law = step(p, .80, .92)
        if law > 0:                                                      # the Gaussian distribution with the same variance, rows/4
            sd = math.sqrt(rows) / 2
            x = np.linspace(-rows / 2 - .5, rows / 2 + .5, 90)
            high = n * bell(x / sd) / sd / columns * 2 * r
            v.path([(gap * i, floor - 1 - h) for i, h in zip(x, high)][:max(2, int(90 * law))], 1.8, "accent", 1, cap=True)
        waiting = int((since < 0).sum())
        v.dots([(-8 + 4 * (k % 5) + (k // 5 % 2), -131 - 3.6 * (k // 5)) for k in range(min(18, waiting))], r * .9, "accent", .9)
        first = max(0.0, min(float(rows), since[0] / per_row)) if since[0] > 0 else 0.0
        v.tick(first, 0, top, "wood", .9, height=.8 - .05 * first, name="first")
        v.tick(len(lie), 0, floor, "wood", .35, height=.3 + .4 * (end[max(0, len(lie) - 1)] / rows), name="lie")


def test():
    for what, stages in STAGES.items():
        if what in ("heavy", "average"):
            continue
        for n in stages:
            x, y = density(what, n)
            h = x[1] - x[0]
            some = sizes(what, n)
            skew = {"skewed": 2, "linear": -2 * math.sqrt(2) / 5}.get(what, 0) / math.sqrt(n)
            if what == "skewed" and n < 4:
                continue                                                 # (part of it lies outside of 5 standard deviations)
            assert abs(y.sum() * h - 1) < .02 and abs((y * x).sum() * h) < .03 and abs((y * x * x).sum() * h - 1) < .05, (what, n, y.sum() * h)
            assert abs((y * x ** 3).sum() * h - skew) < .12, (what, n, (y * x ** 3).sum() * h, skew)
    far = lambda what, n: np.abs(density(what, n)[1] - bell(density(what, n)[0])).max()
    assert far("flat", 1) > .10 > .02 > far("flat", 8) and far("skewed", 8) > 3 * far("flat", 8) and far("skewed", 64) < .03
    assert far("wide", 7) < .02 and far("wide", 8) > .08 and far("wide", 16) > .06, (far("wide", 7), far("wide", 8), far("wide", 16))       # one decides
    for what in STAGES:
        q = Distribution(dict(what=what), Rng(5))
        for k, x in zip(q.stages, q.sums):                                 # the grains lie as it is calculated (Kolmogorov and Smirnov)
            gx, gy = density(k, 1) if what == "average" else density(what, k)
            if what == "heavy":
                part = .5 + np.arctan(np.sort(x)) / math.pi
            else:
                part = np.interp(np.sort(x), gx, np.cumsum(gy) * (gx[1] - gx[0]))
            assert np.abs(part - (np.arange(GRAINS) + .5) / GRAINS).max() < 1.9 / math.sqrt(GRAINS), (what, k)
            if what == "average":
                assert abs(x.mean()) < .02 and abs(x.std() - 1) < .03, (k, x.mean(), x.std())
    q = Distribution(dict(what="binary"), Rng(5))
    many = np.bincount(q.ways.sum(1), minlength=13)
    want = np.array([math.comb(12, k) for k in range(13)]) / 4096 * q.BALLS
    assert ((many - want) ** 2 / want).sum() < 30                          # chi-square with 12 degrees of freedom
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for what in Distribution.WHATS:
            q = Distribution(dict(what=what), Rng(5))
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 20):
                    q.draw(v, float(t), .5)
    print("distributions all right")


if __name__ == "__main__":
    test()
