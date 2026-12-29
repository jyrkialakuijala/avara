"""The picture "knot": closed curves in space, as the theory of knots sees them.

undone: a tangle that only looks like a knot: it repels itself until it is a ring, and at no moment does one strand go through another.
python3 knots.py      checks each by its determinant (Fox's colorings): 1 can be a plain ring, 3 is a trefoil, 5 a figure of eight, 16 the rings of Borromeo
"""
import functools
import math

import numpy as np

import balls
from pictures import Picture
from stage import step

TAU = 2 * math.pi


def torus(p, q, n=360):
    t = np.linspace(0, TAU, n, endpoint=False)
    r = 2 + np.cos(q * t)
    return [np.stack([r * np.cos(p * t), r * np.sin(p * t), -np.sin(q * t)], -1)]


def eight(n=360):
    t = np.linspace(0, TAU, n, endpoint=False)
    r = 2 + np.cos(2 * t)
    return [np.stack([r * np.cos(3 * t), r * np.sin(3 * t), np.sin(4 * t)], -1)]


def borromeo(n=200):
    t = np.linspace(0, TAU, n, endpoint=False)
    e = np.stack([2.7 * np.cos(t), 1.35 * np.sin(t), 0 * t], -1)
    return [np.roll(e, k, 1) for k in range(3)]


def links(n=160):
    """A chain of three"""
    t = np.linspace(0, TAU, n, endpoint=False)
    return [np.stack([1.25 * np.cos(t) + 1.75 * k, 1.25 * np.sin(t) * (k % 2 == 0), 1.25 * np.sin(t) * (k % 2 != 0)], -1) for k in (-1, 0, 1)]


def tangle(n=100):
    """It goes down all the way along, and comes back up where nothing else is: however wild it looks, this is always a ring"""
    t = np.linspace(0, TAU, 4000, endpoint=False)
    x = 1.5 * np.cos(2 * t) + 1.15 * np.cos(5 * t + .5) + .3 * np.sin(t)
    y = 1.5 * np.sin(2 * t) - 1.15 * np.sin(5 * t + .2) + .4 * np.cos(3 * t)
    far = np.argmax(np.hypot(x, y))
    x, y = np.roll(x, -far), np.roll(y, -far)
    f = np.linspace(0, 1, 4000, endpoint=False)
    z = np.where(f < .95, 1.5 - 3 * f / .95, -1.5 + 3 * (f - .95) / .05)
    p = np.stack([x, y, z], -1)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([p, p[:1]]), axis=0), axis=1))])
    return np.stack([np.interp(np.linspace(0, way[-1], n, endpoint=False), way, np.append(p[:, i], p[0, i])) for i in range(3)], -1)


def nearest(p, skip=4):
    """The least distance between parts of a ring that are not neighbors (between its points)"""
    n = len(p)
    d = np.linalg.norm(p[:, None] - p[None], axis=2)
    k = np.abs(np.arange(n)[:, None] - np.arange(n)[None])
    return np.where(np.minimum(k, n - k) > skip, d, 9e9).min()


@functools.lru_cache(1)
def freed(states=120):
    """The tangle pushes itself apart. A step is never longer than a small part of the least distance: so nothing passes through anything"""
    p = tangle()
    n = len(p)
    total = np.linalg.norm(p - np.roll(p, 1, 0), axis=1).sum()
    apart = np.abs(np.arange(n)[:, None] - np.arange(n)[None])
    other = np.minimum(apart, n - apart) > 2
    wave = (2 * np.sin(math.pi * np.arange(n // 2 + 1) / n))[:, None]
    all_of = [p.copy()]
    for k in range(700):
        d = p[:, None] - p[None]
        r2 = (d * d).sum(2) + 1e-9
        push = (d * (other / r2 ** 2)[..., None]).sum(1)
        near = np.sqrt(np.where(other, r2, 9e9).min())
        size = min(.30, .08 * near / np.linalg.norm(push, axis=1).max())
        # the push, and in the same step (solved for its end, so that it is stable) the pull and the stiffness of the line
        q = np.fft.irfft(np.fft.rfft(p + size * push, axis=0) / (1 + size * (.5 * wave ** 2 + 400 * wave ** 4)), n, axis=0)
        long = np.linalg.norm(q - np.roll(q, 1, 0), axis=1)
        q = (q - q.mean(0)) * total / long.sum()             # it stays as long as it is
        closed = np.vstack([q, q[:1]])                       # and its points stay evenly spread
        way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))])
        q = np.stack([np.interp(np.arange(n) / n * way[-1], way, closed[:, i]) for i in range(3)], -1)
        far = np.linalg.norm(q - p, axis=1).max()
        p = p + (q - p) * min(1.0, .15 * near / far)         # never far enough to go through something
        if k % 2 == 0:
            all_of.append(p.copy())
    way = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a, axis=1).mean() for a, b in zip(all_of, all_of[1:])])])
    pick = np.interp(np.linspace(0, way[-1], states), way, np.arange(len(all_of)))
    return np.array([all_of[int(round(i))] for i in pick])


KNOTS = dict(trefoil=lambda: torus(2, 3), eight=eight, five=lambda: torus(2, 5), many=lambda: torus(3, 4), rings=borromeo, chain=links, undone=lambda: [freed()[0]])


class Knot(Picture):
    """A knot in space that turns slowly, with a light that runs along it"""
    about = ("what: trefoil (the simplest real knot: what holds, a problem that cannot be pulled straight), eight, five, many (more and more crossings), rings (the rings of Borromeo: three hold together, and if one goes, all are free: "
             "teams, alliances, dependence), chain (links), undone (a tangle that comes undone by itself into a ring: it was no knot at all: a confusion that clears, a problem that was none)")
    options = dict(what="trefoil")
    WHATS = list(KNOTS)
    seconds, weather = 16.0, None

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "trefoil") not in cls.WHATS:
            out.append(f"knot: 'what' is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.phase = r.uniform(0, TAU)

    @functools.cached_property
    def lines(self):
        return KNOTS[self.what]()

    def at(self, t):
        """The curves in drawing units (y down), and the radius of the tube"""
        some, thick = self.lines, 12.0
        big = max(np.linalg.norm(p, axis=1).max() for p in some)
        if self.what == "undone":
            film = freed()
            f = step(t, 2.0, max(6.0, self.seconds * .72)) * (len(film) - 1.001)
            i = int(f)
            some, thick = [film[i] * (1 - (f - i)) + film[i + 1] * (f - i)], 7.0
            big = np.linalg.norm(some[0], axis=1).max() * .93
        out = []
        for p in some:
            q = balls.turned(p * 128 / big, .32 * t + self.phase, .55 + .30 * math.sin(.21 * t), .11 * t)
            out.append(q * [1, -1, 1])
        return out, thick

    def draw(self, v, t, u):
        a = step(t, 0, 1.4)
        lines, thick = self.at(t)
        per = balls.fine(v)
        if per:
            p, c = [], []
            pal = v.pal
            wheel = [pal.color("main"), pal.color("light"), pal.mix("accent", "light", .35), pal.color("accent"), pal.mix("accent", "main", .5), pal.color("main")]
            alone = [pal.color("main"), pal.color("accent"), pal.color("light")]
            for n, line in enumerate(lines):
                q, k = balls.chain(np.vstack([line, line[:1]]), thick, .16)
                p.append(q)
                f = k / len(line) * (len(wheel) - 1)
                c.append(np.stack([np.interp(f, range(len(wheel)), [w[i] for w in wheel]) for i in range(3)], -1) if len(lines) == 1 else np.tile(alone[n % 3], (len(q), 1)))
            balls.lay(v, *balls.render(per, np.vstack(p), thick, np.vstack(c), pal), a)
        for n, line in enumerate(lines):                     # the light on the tube; behind another part it cannot be seen
            f = (t * .085 + n / 3) % 1 * len(line)
            i = int(f)
            q = line[i] + (line[(i + 1) % len(line)] - line[i]) * (f - i)
            every = np.vstack(lines)
            before = every[(every[:, 2] > q[2] + 1.6 * thick)]
            near = np.hypot(before[:, 0] - q[0], before[:, 1] - q[1]).min() if len(before) else 99
            v.spark(q[0], q[1], a * step(near, thick * .7, thick * 1.5), 1.2, "light" if len(lines) == 1 else "accent")


def determinant(lines, turn=(.3, .2, .1)):
    """|Alexander polynomial at -1|: from the crossings of a picture of it. Each crossing says 2 x over = under + under"""
    lines = [balls.turned(p, *turn) for p in lines]
    a = np.vstack([p for p in lines])
    b = np.vstack([np.roll(p, -1, 0) for p in lines])
    d = (b - a)[:, :2]
    r = a[None, :, :2] - a[:, None, :2]                      # from i to j
    cross = lambda u, w: u[..., 0] * w[..., 1] - u[..., 1] * w[..., 0]
    down = cross(d[:, None], d[None])
    with np.errstate(divide="ignore", invalid="ignore"):
        s, q = cross(r, d[None]) / down, cross(r, d[:, None]) / down
    i, j = np.nonzero((s > 0) & (s < 1) & (q > 0) & (q < 1))
    zi, zj = a[i, 2] + s[i, j] * (b - a)[i, 2], a[j, 2] + q[i, j] * (b - a)[j, 2]
    under = zi < zj
    i, j, s, q = i[under], j[under], s[i, j][under], q[i, j][under]                             # i goes under j (each crossing is found twice, once from each side)
    if len(i) < 2:
        return 1
    size, start = [len(p) for p in lines], np.cumsum([0] + [len(p) for p in lines])
    part = lambda k: int(np.searchsorted(start, k, "right") - 1)
    cuts = [sorted(i[m] + s[m] for m in range(len(i)) if part(i[m]) == n) for n in range(len(size))]
    first = np.cumsum([0] + [max(1, len(c)) for c in cuts])

    def arc(place):
        n = part(int(place))
        return first[n] + (int(np.searchsorted(cuts[n], place, "right")) % len(cuts[n]) if cuts[n] else 0)
    m = np.zeros((len(i), first[-1]))
    for k in range(len(i)):
        m[k, arc(j[k] + q[k])] += 2
        m[k, arc(i[k] + s[k] - 1e-7)] -= 1
        m[k, arc(i[k] + s[k] + 1e-7)] -= 1
    return round(abs(np.linalg.det(m[1:, 1:])))


def test():
    for name, want in dict(trefoil=3, eight=5, five=5, many=3, rings=16, chain=4).items():
        for turn in ((.3, .2, .1), (1.1, .7, .4)):
            got = determinant(KNOTS[name](), turn)
            assert got == want, (name, got)
    film = freed()
    assert all(determinant([p]) == 1 for p in film[::6]), "the tangle was a knot"
    step_ = max(np.linalg.norm(b - a, axis=1).max() for a, b in zip(film, film[1:]))
    end = np.linalg.norm(film[-1], axis=1)
    assert end.std() / end.mean() < .12, ("no ring", end.std() / end.mean())
    print(f"knots all right; the tangle: least distance {nearest(film[0], 8):.2f} at first, longest move between two states {step_:.2f}, ends as a ring within {100 * end.std() / end.mean():.0f} %")


if __name__ == "__main__":
    import time
    b = time.time()
    test()
    print(f"{time.time() - b:.1f} s")
