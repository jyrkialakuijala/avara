"""Forms as clouds of points: fractals, strange attractors, knots, nature, geometry, and small physical models that move by themselves.

  forms.make(name, r, n)  ->  Form: points (n, 3) within -1 .. 1; line: they follow each other on a curve; at(t): where they are at t s
Every form has parameters of its own, drawn from r, so one name is a whole family. Everything is a function of the time only: what has no closed
solution is integrated once, in the beginning.      python3 forms.py      lists them and checks each
"""
import math

import numpy as np
from scipy.spatial import cKDTree

TAU = 2 * math.pi
FORMS, GROUPS = {}, {}


def form(group):
    def keep(f):
        FORMS[f.__name__] = f
        GROUPS.setdefault(group, []).append(f.__name__)
        return f
    return keep


class Form:
    def __init__(self, points, line=False, at=None, light=None):
        self.points, self.line, self.move, self.light = points, line, at, light      # light(t): how bright each point is, 0 .. 1

    def at(self, t):
        return self.points if self.move is None else self.move(t)


def many(r, *shape):
    return np.array([r.uniform() for _ in range(math.prod(shape))]).reshape(shape)


def normal(r, *shape):
    return np.sqrt(-2 * np.log(1 - many(r, *shape))) * np.cos(TAU * many(r, *shape))


def solid(p):
    p = np.asarray(p, float)
    return p if p.shape[1] == 3 else np.column_stack([p, np.zeros(len(p))])


def fit(p, by=None):
    """Into -1 .. 1, the middle in the middle; single points far outside do not decide"""
    q = solid(p if by is None else by)
    a, b = np.quantile(q, .004, 0), np.quantile(q, .996, 0)
    return np.clip((solid(p) - (a + b) / 2) / max(1e-9, (b - a)[:2].max() / 2), -1.25, 1.25)


def along(p, n):
    """n points at equal distances on a curve"""
    p = solid(p)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    s = np.linspace(0, d[-1], n)
    return np.column_stack([np.interp(s, d, p[:, k]) for k in range(3)])


def strokes(some, n):
    """n points on several curves, each by its length"""
    some = [solid(s) for s in some if len(s) > 1]
    size = np.array([np.linalg.norm(np.diff(s, axis=0), axis=1).sum() + 1e-9 for s in some])
    ends = np.round(np.cumsum(size) / size.sum() * n).astype(int)
    return np.concatenate([along(s, b - a) for s, a, b in zip(some, np.concatenate([[0], ends[:-1]]), ends) if b > a])


def stipple(r, weight, n, rounds=5):
    """n points in a picture, close together where it is bright: weighted Voronoi stippling (Secord). weight[row, column], the first row on top"""
    h, w = weight.shape
    y, x = np.nonzero(weight > 1e-6)
    m = weight[y, x]
    c = np.cumsum(m)
    k = np.searchsorted(c, (np.arange(n) + many(r, n)) / n * c[-1]).clip(0, len(m) - 1)
    cells = np.column_stack([x, y]).astype(float)
    p = cells[k] + many(r, n, 2) - .5
    for _ in range(rounds):
        near = cKDTree(p).query(cells)[1]
        mass = np.bincount(near, m, n)
        q = np.column_stack([np.bincount(near, m * cells[:, j], n) for j in (0, 1)])
        p = np.where(mass[:, None] > 0, q / np.maximum(mass, 1e-12)[:, None], p)
    size = max(h, w) / 2
    return solid((p - [w / 2, h / 2]) / size)


def plane(n=170, wide=1.0):
    return np.meshgrid(np.linspace(-wide, wide, n), np.linspace(-wide, wide, n))


# ---------------------------------------------------------------- fractals
def maps(r, n, some, rounds=34):
    """Iterated affine maps (a, b, c, d, e, f, weight), the chaos game played by n points at once"""
    some = np.array(some, float)
    p, edge = np.zeros((n, 2)), np.cumsum(some[:, 6]) / some[:, 6].sum()
    for _ in range(rounds):
        k = some[np.searchsorted(edge, many(r, n)).clip(0, len(some) - 1)]
        p = np.column_stack([k[:, 0] * p[:, 0] + k[:, 1] * p[:, 1] + k[:, 4], k[:, 2] * p[:, 0] + k[:, 3] * p[:, 1] + k[:, 5]])
    return p


@form("fractal")
def sierpinski(r, n):
    k = 3 + r.below(5)
    q = {3: .5, 4: .42, 5: .382, 6: 1 / 3, 7: .308}[k]
    return Form(fit(maps(r, n, [(q, 0, 0, q, math.sin(TAU * i / k), -math.cos(TAU * i / k), 1) for i in range(k)])))


@form("fractal")
def carpet(r, n):
    skip = {4} | ({(r.below(4)) * 2 + 1} if r.below(2) else set())
    return Form(fit(maps(r, n, [(1 / 3, 0, 0, 1 / 3, i % 3 - 1, i // 3 - 1, 1) for i in range(9) if i not in skip])))


@form("fractal")
def fern(r, n):
    b, c = r.uniform(-.06, .06), r.uniform(.20, .30)
    p = maps(r, n, [(0, 0, 0, .16, 0, 0, .02), (.85, .04 + b, -.04 - b, .85, 0, 1.6, .80), (.2, -c, .23, .22, 0, 1.6, .09), (-.15, c, .26, .24, 0, .44, .09)], 60)
    return Form(fit(p * [1, -1]))


@form("fractal")
def leaf(r, n):
    a, s = r.uniform(.5, .95), r.uniform(.42, .55)
    turn = lambda q, w, x, y, m: (q * math.cos(w), -q * math.sin(w), q * math.sin(w), q * math.cos(w), x, y, m)
    return Form(fit(maps(r, n, [turn(.78, r.uniform(-.08, .08), 0, -.32, 5), turn(s, a, 0, .0, 2), turn(s, -a, 0, .0, 2), (.02, 0, 0, .35, 0, .2, .5)], 44)))


@form("fractal")
def dragon(r, n):
    a = math.pi / 4 + r.uniform(-.06, .06)
    s = 1 / (2 * math.cos(a)) if a < 1 else .7
    c, d = s * math.cos(a), s * math.sin(a)
    return Form(fit(maps(r, n, [(c, -d, d, c, 0, 0, 1), (-c, -d, d, -c, 1, 0, 1)] if r.below(3) else [(c, -d, d, c, 0, 0, 1), (c, d, -d, c, .5, .5, 1)])))


def turtle(rules, word, times, angle, most=26000):
    for _ in range(times):
        new = "".join(rules.get(k, k) for k in word)
        if len(new) > most:
            break
        word = new
    x = y = 0.0
    a, kept, out = -math.pi / 2, [], [[(0.0, 0.0)]]
    for k in word:
        if k in "FGAB":
            x, y = x + math.cos(a), y + math.sin(a)
            out[-1].append((x, y))
        elif k in "+-":
            a += angle if k == "+" else -angle
        elif k == "[":
            kept.append((x, y, a))
        elif k == "]":
            x, y, a = kept.pop()
            out.append([(x, y)])
    return out


@form("fractal")
def snowflake(r, n):
    k = 3 + r.below(4)
    rule = ("F+F--F+F", math.pi / 3) if r.below(2) else ("F-F+F+F-F", math.pi / 2)
    side = math.pi * 2 / k
    out, a, x, y = [], 0.0, 0.0, 0.0
    word = "F"
    for _ in range(3 + (k < 5)):
        word = word.replace("F", rule[0])
    for _ in range(k):
        for c in word:
            if c == "F":
                x, y = x + math.cos(a), y + math.sin(a)
                out.append((x, y))
            else:
                a += rule[1] if c == "+" else -rule[1]
        a += side
    return Form(fit(along(out, n)), True)


@form("fractal")
def filling_curve(r, n):
    rules, word, times, angle = [({"X": "-YF+XFX+FY-", "Y": "+XF-YFY-FX+"}, "X", 5, math.pi / 2), ({"A": "A-B--B+A++AA+B-", "B": "+A-BB--B-A++A+B"}, "A", 3, math.pi / 3),
                                 ({"X": "XF-F+F-XF+F+XF-F+F-X"}, "F+XF+F+XF", 3, math.pi / 2), ({"X": "XFYFX+F+YFXFY-F-XFYFX", "Y": "YFXFY-F-XFYFX+F+YFXFY"}, "X", 3, math.pi / 2)][r.below(4)]
    return Form(fit(along(turtle(rules, word, times, angle)[0], n)), True)


@form("fractal")
def plant(r, n):
    rules, times, a = [({"X": "F+[[X]-X]-F[-FX]+X", "F": "FF"}, 5, .44), ({"F": "FF+[+F-F-F]-[-F+F+F]"}, 3, .39), ({"F": "F[+F]F[-F]F"}, 4, .45), ({"X": "F[+X][-X]FX", "F": "FF"}, 6, .45), ({"X": "F[+X]F[-X]+X", "F": "FF"}, 6, .35)][r.below(5)]
    return Form(fit(strokes(turtle(rules, "X" if "X" in rules else "F", times, a * r.uniform(.75, 1.3)), n)))


@form("fractal")
def branches(r, n):
    out, spread, small, bend = [], r.uniform(.28, .75), r.uniform(.68, .80), r.uniform(-.15, .15)

    def grow(x, y, a, size, left):
        e = x + size * math.cos(a), y + size * math.sin(a)
        out.append([(x, y), e])
        if left:
            for s in (-1, 1):
                grow(*e, a + s * spread * r.uniform(.8, 1.2) + bend, size * small * r.uniform(.9, 1.1), left - 1)
    grow(0, 0, -math.pi / 2, 1, 8)
    return Form(fit(strokes(out, n)))


def escape(r, n, c, z0=None, power=2, wide=1.6, ship=False):
    x, y = plane(190, wide)
    grid = x + 1j * y
    z, c = (grid, c) if z0 is None else (np.zeros_like(grid) + z0, grid * .85 + c)
    count, live = np.zeros(grid.shape), np.ones(grid.shape, bool)
    for _ in range(60):
        q = z[live]
        if ship:
            q = np.abs(q.real) + 1j * np.abs(q.imag)
        z[live] = q ** power + (c if z0 is None else c[live])
        live &= np.abs(z) < 4
        count += live
    e = count / 60
    edge = np.hypot(*np.gradient(e)) + .02 * (e > .12) + .16 * e * (e < .99)
    return Form(fit(stipple(r, edge ** 1.2, n)))


@form("fractal")
def julia(r, n):
    a = r.uniform(0, TAU)                                # just outside the great cardioid: there it is neither dust nor a plain disk
    c = (.5 * np.exp(1j * a) - .25 * np.exp(2j * a)) * r.uniform(1.03, 1.08)
    return escape(r, n, c)


@form("fractal")
def julia_star(r, n):
    k = 3 + r.below(4)
    return escape(r, n, r.uniform(.52, .68) * np.exp(1j * r.uniform(0, TAU)), power=k, wide=1.3)


@form("fractal")
def mandelbrot(r, n):
    return escape(r, n, -.6, 0, 2, 1.7) if r.below(2) else escape(r, n, 0, 0, 3 + r.below(3), 1.6)


@form("fractal")
def bubbles(r, n):
    """Circles that fill a circle, each as large as it can be: Apollonian by trying"""
    q = many(r, 5000, 2) * 2 - 1
    q = q[np.hypot(*q.T) < .97]
    room, out = 1 - np.hypot(*q.T), [(0, 0, 1)]
    limit = r.uniform(.28, .5)
    for _ in range(90):
        k = int(np.argmax(np.minimum(room, limit)))
        s = min(limit, room[k]) * .98
        if s < .018:
            break
        out.append((*q[k], s))
        room = np.minimum(room, np.hypot(*(q - q[k]).T) - s)
    w = np.linspace(0, TAU, 60)
    return Form(strokes([np.column_stack([x + s * np.cos(w), y + s * np.sin(w)]) for x, y, s in out], n))


@form("fractal")
def coral(r, n):
    """Growth by touching: each grain sticks to the nearest part of what is there already (a quick kin of diffusion-limited aggregation)"""
    p, step = [(0.0, 0.0)], 1.0
    far = 6.0
    while len(p) < n:
        tree = cKDTree(p)
        a = TAU * many(r, 40)
        rad = far * np.sqrt(many(r, 40)) * 1.35
        q = np.column_stack([rad * np.cos(a), rad * np.sin(a)])
        d, k = tree.query(q)
        for i in range(40):
            if d[i] > 1e-6 and len(p) < n:
                s = np.array(p[k[i]])
                e = s + (q[i] - s) / d[i] * step
                p.append(tuple(e))
        far = max(far, math.hypot(*p[-1]) + 3)
    return Form(fit(p))


@form("fractal")
def mountains(r, n):
    out = []
    for k in range(5):
        y = np.zeros(2)
        for j in range(8):
            mid = (y[1:] + y[:-1]) / 2 + normal(r, len(y) - 1) * .55 ** j * .28
            y = np.insert(y, np.arange(1, len(y)), mid)
        out.append(np.column_stack([np.linspace(-1, 1, len(y)), .30 * k - .5 - (.62 - .08 * k) * np.abs(y)]))
    return Form(np.clip(strokes(out, n), -1.1, 1.1))


@form("fractal")
def lightning(r, n):
    out = []

    def bolt(a, b, rough, left):
        p = np.array([a, b], float)
        for _ in range(7):
            m = (p[1:] + p[:-1]) / 2
            d = p[1:] - p[:-1]
            m += np.column_stack([-d[:, 1], d[:, 0]]) * (normal(r, len(d))[:, None] * rough)
            p = np.insert(p, np.arange(1, len(p)), m, axis=0)
        out.append(p)
        if left:
            for _ in range(3):
                k = 10 + r.below(90)
                d = b[0] - a[0], b[1] - a[1]
                w = r.uniform(.35, .9) * (1 if r.below(2) else -1)
                s = r.uniform(.25, .5)
                bolt(tuple(p[k]), (p[k][0] + s * (d[0] * math.cos(w) - d[1] * math.sin(w)), p[k][1] + s * (d[0] * math.sin(w) + d[1] * math.cos(w))), rough, left - 1)
    bolt((r.uniform(-.4, .4), -1), (r.uniform(-.4, .4), 1), .17, 2)
    return Form(np.clip(strokes(out, n), -1.2, 1.2))


# ---------------------------------------------------------------- strange attractors
def flow(r, n, f, start, dt, skip=600):
    p, out = np.array(start, float) + .01 * many(r, 3), []
    for k in range(skip + n * 3):
        a = f(p)
        b = f(p + dt / 2 * a)
        c = f(p + dt / 2 * b)
        p = p + dt / 6 * (a + 2 * b + 2 * c + f(p + dt * c))
        if k >= skip:
            out.append(p)
    p = np.array(out)
    s = np.quantile(p, .99, 0) - np.quantile(p, .01, 0)
    p = (p - (np.quantile(p, .99, 0) + np.quantile(p, .01, 0)) / 2) / s.max() * 2
    return Form(np.clip(along(p, n), -1.2, 1.2), True)


@form("attractor")
def lorenz(r, n):
    q = r.uniform(26, 34)
    return flow(r, n, lambda p: np.array([10 * (p[1] - p[0]), p[0] * (q - p[2]) - p[1], p[0] * p[1] - 8 / 3 * p[2]])[[0, 1, 2]], (1, 1, 20), .007)


@form("attractor")
def roessler(r, n):
    c = r.uniform(5, 9)
    return flow(r, n, lambda p: np.array([-p[1] - p[2], p[0] + .2 * p[1], .2 + p[2] * (p[0] - c)]), (1, 1, 0), .03)


@form("attractor")
def aizawa(r, n):
    d = r.uniform(3.2, 3.7)
    return flow(r, n, lambda p: np.array([(p[2] - .7) * p[0] - d * p[1], d * p[0] + (p[2] - .7) * p[1], .6 + .95 * p[2] - p[2] ** 3 / 3 - (p[0] ** 2 + p[1] ** 2) * (1 + .25 * p[2]) + .1 * p[2] * p[0] ** 3])[[0, 2, 1]][[0, 2, 1]], (.1, 0, 0), .015)


@form("attractor")
def thomas(r, n):
    b = r.uniform(.17, .2)
    return flow(r, n, lambda p: np.sin(p[[1, 2, 0]]) - b * p, (1, 0, 0), .07)


@form("attractor")
def halvorsen(r, n):
    a = r.uniform(1.4, 1.85)
    return flow(r, n, lambda p: -a * p - 4 * p[[1, 2, 0]] - 4 * p[[2, 0, 1]] - p[[1, 2, 0]] ** 2, (-1, 0, 0), .006)


def hopping(r, n, f, tries=30):
    """A map played by n points at once; parameters without a rich picture are drawn again"""
    for _ in range(tries):
        g, p = f(), many(r, n, 2) * .2
        for _ in range(60):
            p = g(p)
        if not np.isfinite(p).all():
            continue
        p = fit(p)
        cells = len(set(map(tuple, np.floor((p[:, :2] + 1) * 16).astype(int))))
        if cells > 230:
            break
    return Form(p)


@form("attractor")
def clifford(r, n):
    def f():
        a, b, c, d = (r.uniform(1.2, 2) * (1 if r.below(2) else -1), r.uniform(1.2, 2) * (1 if r.below(2) else -1), r.uniform(-1.4, 1.4), r.uniform(-1.4, 1.4))
        return lambda p: np.column_stack([np.sin(a * p[:, 1]) + c * np.cos(a * p[:, 0]), np.sin(b * p[:, 0]) + d * np.cos(b * p[:, 1])])
    return hopping(r, n, f)


@form("attractor")
def dejong(r, n):
    def f():
        a, b, c, d = (r.uniform(-2.7, 2.7) for _ in range(4))
        return lambda p: np.column_stack([np.sin(a * p[:, 1]) - np.cos(b * p[:, 0]), np.sin(c * p[:, 0]) - np.cos(d * p[:, 1])])
    return hopping(r, n, f)


@form("attractor")
def ikeda(r, n):
    def f():
        u = r.uniform(.82, .92)

        def g(p):
            t = .4 - 6 / (1 + (p ** 2).sum(1))
            return np.column_stack([1 + u * (p[:, 0] * np.cos(t) - p[:, 1] * np.sin(t)), u * (p[:, 0] * np.sin(t) + p[:, 1] * np.cos(t))])
        return g
    return hopping(r, n, f)


# ---------------------------------------------------------------- curves and bodies
@form("curve")
def torus_knot(r, n):
    p, q = [(2, 3), (3, 2), (2, 5), (3, 4), (3, 5), (5, 2), (4, 3), (5, 3), (2, 7), (7, 3), (5, 8), (8, 3)][r.below(12)]
    s, a = r.uniform(.28, .5), np.linspace(0, TAU, n)
    d = 1 + s * np.cos(q * a)
    return Form(fit(np.column_stack([d * np.cos(p * a), d * np.sin(p * a), s * np.sin(q * a)])), True)


@form("curve")
def lissajous(r, n):
    a = np.linspace(0, TAU, n)
    k = [(1, 2, 3), (2, 3, 5), (3, 4, 7), (3, 5, 7), (4, 5, 7), (5, 6, 9), (1, 3, 5), (2, 5, 7)][r.below(8)]
    return Form(np.column_stack([np.sin(k[j] * a + r.uniform(0, 3)) for j in range(3)]) * .95, True)


@form("curve")
def spirograph(r, n):
    big, small = 5 + r.below(16), 2 + r.below(9)
    small += math.gcd(big, small) > 1
    pen, a = r.uniform(.4, 1.6) * small, np.linspace(0, TAU * small, n)
    s = 1 if r.below(2) else -1
    k = (big + s * small) / small
    return Form(fit(np.column_stack([(big + s * small) * np.cos(a) - s * pen * np.cos(k * a), (big + s * small) * np.sin(a) - pen * np.sin(k * a)])), True)


@form("curve")
def rose(r, n):
    p, q = 2 + r.below(7), 1 + r.below(6)
    a = np.linspace(0, TAU * q, n)
    d = np.cos(p / q * a) * (1 - r.uniform(0, .3)) + r.uniform(0, .2)
    return Form(fit(np.column_stack([d * np.cos(a), d * np.sin(a)])), True)


@form("curve")
def superformula(r, n):
    out, m, e = [], 3 + r.below(12), [r.uniform(.3, 3) for _ in range(3)]
    a = np.linspace(0, TAU, 400)
    d = (np.abs(np.cos(m * a / 4)) ** (3 * e[1]) + np.abs(np.sin(m * a / 4)) ** (3 * e[2])) ** (-1 / (2 * e[0] + .6))
    d = np.minimum(d / np.median(d), 2.2)
    for k in range(9):
        s, w = (k + 1) / 9, r.uniform(-.02, .02) + .09 * k
        out.append(np.column_stack([s * d * np.cos(a + w), s * d * np.sin(a + w)]))
    return Form(fit(strokes(out, n)))


@form("curve")
def spiral(r, n):
    turns, e, arms = r.uniform(3, 8), r.uniform(.5, 1.6), 1 + r.below(4)
    s = np.linspace(.01, 1, 500)
    return Form(strokes([np.column_stack([s ** e * np.cos(TAU * (turns * s / arms + k / arms)), s ** e * np.sin(TAU * (turns * s / arms + k / arms))]) for k in range(arms)], n), arms == 1)


@form("curve")
def helix(r, n):
    k, turns, a = 2 + r.below(3), r.uniform(2, 4.5), np.linspace(0, 1, 300)
    out = [np.column_stack([.34 * np.cos(TAU * (turns * a + j / k)), 2 * a - 1, .34 * np.sin(TAU * (turns * a + j / k))]) for j in range(k)]
    out += [np.array([out[0][i], out[1][i]]) for i in range(4, 300, 13)]
    p = strokes(out, n)
    w = r.uniform(-.7, .7)
    return Form(np.column_stack([p[:, 0] * math.cos(w) - p[:, 1] * math.sin(w), p[:, 0] * math.sin(w) + p[:, 1] * math.cos(w), p[:, 2]]))


def surface(r, n, f):
    k = np.arange(n) + .5
    return f(k / n, k * .6180339887 % 1)


@form("body")
def sphere(r, n):
    w = 1 + r.below(7)
    s = r.uniform(0, .25)

    def f(a, b):
        z = 1 - 2 * a
        q = np.sqrt(1 - z * z) * (1 + s * np.cos(w * TAU * b) * np.sin(math.pi * a * 2))
        return np.column_stack([q * np.cos(TAU * b), z, q * np.sin(TAU * b)])
    return Form(fit(surface(r, n, f)))


@form("body")
def torus(r, n):
    s, k = r.uniform(.25, .48), r.below(5)
    return Form(fit(surface(r, n, lambda a, b: np.column_stack([(1 + s * np.cos(TAU * b + k * TAU * a)) * np.cos(TAU * a), (1 + s * np.cos(TAU * b + k * TAU * a)) * np.sin(TAU * a), s * np.sin(TAU * b + k * TAU * a)]))))


@form("body")
def moebius(r, n):
    k = 1 + 2 * r.below(3)

    def f(a, b):
        w, a = (b - .5) * .8, TAU * a
        return np.column_stack([(1 + w * np.cos(k * a / 2)) * np.cos(a), (1 + w * np.cos(k * a / 2)) * np.sin(a), w * np.sin(k * a / 2)])
    return Form(fit(surface(r, n, f)))


@form("body")
def shell(r, n):
    k, wide = r.uniform(.12, .2), r.uniform(.38, .55)

    def f(a, b):
        w = TAU * 3.2 * np.sqrt(a)
        s = np.exp(k * w)
        return np.column_stack([s * np.cos(w) * (1 + wide * np.cos(TAU * b)), s * np.sin(w) * (1 + wide * np.cos(TAU * b)), s * wide * np.sin(TAU * b)])
    return Form(fit(surface(r, n, f)))


@form("body")
def crystal(r, n):
    g = (1 + math.sqrt(5)) / 2
    some = [[(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], [(0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0)],
            [q for a in (-1, 1) for b in (-g, g) for q in ((0, a, b), (a, b, 0), (b, 0, a))],
            [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)] + [q for a in (-1 / g, 1 / g) for b in (-g, g) for q in ((0, a, b), (a, b, 0), (b, 0, a))]]
    p = np.array(some[r.below(4)], float)
    p /= np.linalg.norm(p[0])
    d = np.linalg.norm(p[:, None] - p[None], axis=2)
    near = np.sort(d[d > .01])[0] * 1.05
    out = [np.array([p[i], p[j]]) * s for s in ((1, .5) if r.below(2) else (1, .72, .44)) for i in range(len(p)) for j in range(i) if d[i, j] < near]
    if r.below(2):
        s = np.linalg.norm(out[0][0])
        inner = min(np.linalg.norm(e[0]) for e in out)
        out += [np.array([q * s, q * inner]) for q in p]
    a, b = r.uniform(.2, .8), r.uniform(.2, .8)
    p = strokes(out, n) @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]) @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    return Form(p * .98)


@form("body")
def orbital(r, n):
    """Where an electron may be: a spherical harmonic with radial shells"""
    m, extra, shells = r.below(4), r.below(3), 1 + r.below(3)
    x, y = plane(150)
    d, a = np.hypot(x, y), np.arctan2(x, y)
    w = np.cos(m * a) ** 2 if extra == 0 else np.cos(m * a) ** 2 * (np.cos(a) ** 2 if extra == 1 else np.sin(a * 2) ** 2 + .15)
    return Form(stipple(r, (w * np.sin(math.pi * shells * d) ** 2 * np.exp(-1.2 * d) * (d < 1)) ** 1.1, n))


# ---------------------------------------------------------------- nature
@form("nature")
def sunflower(r, n):
    a = TAU * (.6180339887 + (0 if r.below(3) else r.uniform(-.002, .002)))
    k, e = np.arange(n), r.uniform(.45, .65)
    d = ((k + .5) / n) ** e
    return Form(np.column_stack([d * np.cos(a * k), d * np.sin(a * k), .25 * (1 - d * d)]))


@form("nature")
def galaxy(r, n):
    arms, wind = 2 + r.below(4), r.uniform(1.6, 4)
    d = many(r, n) ** .75
    k = np.arange(n) % arms
    a = TAU * k / arms + wind * np.log(d + .12) + normal(r, n) * (.20 + .25 * (many(r, n) < .25))
    bulge = many(r, n) < .16
    d = np.where(bulge, .18 * np.abs(normal(r, n)), d)
    tilt = r.uniform(.4, .9)
    y = d * np.sin(a)
    base = np.column_stack([d, a, normal(r, n) * .03])

    def at(t):
        w = base[:, 1] + .22 * t / (base[:, 0] + .35)
        return np.column_stack([base[:, 0] * np.cos(w), base[:, 0] * np.sin(w) * tilt + base[:, 2], base[:, 0] * np.sin(w) * .5])
    return Form(at(0), at=at)


@form("nature")
def flower(r, n):
    out, layers, m = [], 2 + r.below(4), 4 + r.below(9)
    point = r.uniform(.6, 2.2)
    a = np.linspace(-1, 1, 40)
    for k in range(layers):
        size, wide = 1 - k / (layers + .7), .9 * math.pi / m
        for j in range(m):
            w = TAU * (j + .5 * (k % 2)) / m
            d = size * (1 - np.abs(a) ** point) * .75 + size * .25
            ang = w + wide * a * (1 - .5 * (d / size) ** 3)
            out.append(np.column_stack([d * np.cos(ang), d * np.sin(ang)]))
    s = np.linspace(0, TAU, 40)
    out += [np.column_stack([q * np.cos(s), q * np.sin(s)]) for q in (.06, .12)]
    return Form(fit(strokes(out, n)))


@form("nature")
def river(r, n):
    out = []

    def go(x, y, a, size, left):
        p, bend = [(x, y)], r.uniform(0, 9)
        for k in range(int(28 * size) + 6):
            a += .22 * math.sin(k * .55 + bend) + .1 * r.uniform(-1, 1)
            x, y = x + .05 * math.cos(a), y + .05 * math.sin(a)
            p.append((x, y))
            if left and r.uniform() < .11:
                go(x, y, a + (.7 if r.below(2) else -.7) * r.uniform(.6, 1.3), size * .62, left - 1)
        out.append(p)
    go(0, 1, -math.pi / 2, 1.3, 4)
    return Form(fit(strokes(out, n)))


@form("nature")
def cells(r, n):
    from scipy.spatial import Voronoi
    p = many(r, 18 + r.below(60), 2) * 2 - 1
    for _ in range(2):
        q = np.concatenate([p, p * [-1, 1] + [2, 0], p * [-1, 1] - [2, 0], p * [1, -1] + [0, 2], p * [1, -1] - [0, 2]])
        v = Voronoi(q)
        p = np.array([v.vertices[v.regions[v.point_region[k]]].mean(0) for k in range(len(p))])
    lines = {tuple(sorted(e)) for k in range(len(p)) for g in [v.regions[v.point_region[k]]] for e in zip(g, g[1:] + g[:1])}
    return Form(np.clip(strokes([v.vertices[list(e)] for e in sorted(lines)], n), -1.05, 1.05))


@form("nature")
def feather(r, n):
    out, a, bend = [], r.uniform(.5, .9), r.uniform(-.5, .5)
    mid = lambda s: np.array([bend * s * s - bend / 2, 1 - 2 * s])
    out.append([mid(s) for s in np.linspace(0, 1, 30)])
    for s in np.linspace(.16, .98, 42):
        size = .52 * math.sin(math.pi * min(1, (s - .1) * 1.1)) ** .6 + .02
        for side in (-1, 1):
            e = np.linspace(0, 1, 9)
            out.append(np.column_stack([mid(s)[0] + side * size * e * math.sin(a), mid(s)[1] - size * (e * math.cos(a) + .25 * e * e)]))
    return Form(fit(strokes(out, n)))


@form("nature")
def network(r, n):
    k = 26 + r.below(40)
    p = normal(r, k, 3) * .45
    near = cKDTree(p).query(p, 4)[1]
    pairs = sorted({tuple(sorted((i, int(j)))) for i in range(k) for j in near[i, 1:]})
    m = n * 2 // 3
    line = strokes([p[list(e)] for e in pairs], m)
    knots = np.repeat(p, -(-(n - m) // k), 0)[:n - m] + normal(r, n - m, 3) * .022
    return Form(fit(np.concatenate([line, knots])))


# ---------------------------------------------------------------- physics: these move by themselves
@form("physics")
def planets(r, n):
    k = 4 + r.below(5)
    size = np.linspace(.2, 1, k) * (1 + .04 * normal(r, k))
    ecc, tilt = many(r, k) * .22, r.uniform(.3, .75)
    phase, which = many(r, k) * TAU, np.arange(n) % k
    u, near = many(r, n), np.arange(n) % 5 == 0
    puff = normal(r, n, 2) * .028

    def at(t):
        m = np.where(near, phase[which] + .9 * t / (size[which] + .15) ** 1.5, TAU * u)                    # Kepler's third law
        e = m + ecc[which] * np.sin(m) * (1 + ecc[which] * np.cos(m))                                      # his equation, to the second order
        x, y = size[which] * (np.cos(e) - ecc[which]), size[which] * np.sqrt(1 - ecc[which] ** 2) * np.sin(e)
        return np.column_stack([x + near * puff[:, 0], y * tilt + near * puff[:, 1], y * .6])
    return Form(at(0), at=at)


@form("physics")
def black_hole(r, n):
    """A black hole with its disc of glowing gas, as it would be seen: the light from behind it is bent over its top and under it.
    Bending: Beloborodov (2002), 1 - cos a = (1 - cos psi)(1 - 1 / d); d in Schwarzschild radii. The gas orbits by Kepler's law and sinks slowly;
    the side that comes towards us is brighter; around the shadow is the thin ring of light that went around the hole"""
    tilt, size = math.radians(r.uniform(76, 83)), 1 / 9.2
    lean = r.uniform(-.35, .35)
    ring = np.arange(n) % 6 == 0
    q, phase, thick = many(r, n), many(r, n) * TAU, normal(r, n) * .05
    sink, inner, outer = 1 / 60, 2.7, 9.5                    # a grain needs 60 s from the edge to the hole
    way = np.linspace(0, 1, 400)
    d_of = inner + (outer - inner) * (1 - way) ** 1.5
    turned = np.concatenate([[0], np.cumsum(9.0 * d_of[:-1] ** -1.5 * np.diff(way) / sink)])

    def disc(t):
        f = (q + sink * t) % 1
        d, a = np.interp(f, way, d_of), phase + np.interp(f, way, turned)
        return f, d, a

    def at(t):
        f, d, a = disc(t)
        toward = math.sin(tilt) * np.cos(a)                  # cos psi: towards us 1, behind the hole -1
        bent = np.clip(1 - (1 - toward) * (1 - 1 / d), -1, 1)
        b = d * np.sqrt(1 - bent ** 2) / np.sqrt(1 - 1 / d)
        x, y = np.sin(a), np.cos(a) * math.cos(tilt)
        far = np.hypot(x, y) + 1e-9
        x, y = b * x / far, b * y / far + thick * d * .5
        w = phase + .5 * t                                   # the ring at the edge of the shadow, 3 sqrt(3) / 2 radii
        x, y = np.where(ring, 2.62 * np.cos(w), x), np.where(ring, 2.62 * np.sin(w), y)
        c, s = math.cos(lean), math.sin(lean)
        return solid(np.column_stack([c * x - s * y, s * x + c * y]) * size)

    def light(t):
        f, d, a = disc(t)
        fast = np.sin(a) * math.sin(tilt) * np.sqrt(.5 / (d - 1))
        glow = (np.sqrt(1 - 1.5 / d) / (1 - fast)) ** 3 * (inner / d) ** .6 * 1.25
        return np.where(ring, .95, np.clip(glow, .12, 1) * np.minimum(1, np.minimum(f, 1 - f) * 25))
    return Form(at(0), at=at, light=light)


@form("physics")
def pendulum_wave(r, n):
    k = 15 + r.below(10)
    m = n // k
    which, s = np.minimum(np.arange(n) // m, k - 1), (np.arange(n) % m) / m
    beats, wide, swing = 14 + r.below(12), .95, r.uniform(.5, .8)

    def at(t):
        a = swing * np.cos(TAU * (beats + which) * (t + 1) / 46)
        size, ball = 1.0 + .7 * (1 - which / k), s > .55
        d = np.where(ball, size, size * s / .55)
        turn = TAU * s * 17
        x = -wide + 2 * wide * which / (k - 1)
        return np.column_stack([x + ball * .035 * np.cos(turn), -.95 + d * np.cos(a) + ball * .035 * np.sin(turn) , d * np.sin(a)]) @ np.array([[1, 0, 0], [0, 1, 0], [.35, 0, 1]])
    return Form(at(0), at=at)


@form("physics")
def string(r, n):
    lines, modes = 5 + r.below(8), 5
    amp = normal(r, lines, modes) / np.arange(1, modes + 1)
    x, k = (np.arange(n) // lines) / (n / lines) * 2 - 1, np.arange(n) % lines
    w = 1.3 * np.arange(1, modes + 1)

    def at(t):
        y = (amp[k] * np.sin(math.pi * np.arange(1, modes + 1) * (x[:, None] + 1) / 2) * np.cos(w * t + k[:, None])).sum(1)
        return np.column_stack([x, (k - (lines - 1) / 2) * 1.6 / lines + .16 * y, .3 * y])
    return Form(at(0), at=at)


@form("physics")
def drum(r, n):
    from scipy.special import jn_zeros, jv
    m, k = r.below(5), 1 + r.below(3)
    zero = jn_zeros(m, k)[-1]
    q = np.arange(n) + .5
    d, a = np.sqrt(q / n), TAU * .6180339887 * q
    z = jv(m, zero * d) * np.cos(m * a)
    z = z / np.abs(z).max() * .5

    def at(t):
        h = z * math.cos(1.9 * t)
        return np.column_stack([d * np.cos(a), d * np.sin(a) * .5 - h * .8, h])
    return Form(at(0), at=at)


@form("physics")
def sand_figure(r, n):
    """Chladni: the sand gathers where the plate does not move"""
    a, b, s = 1 + r.below(7), 2 + r.below(8), 1 if r.below(2) else -1
    b += a == b
    x, y = plane(170)
    f = np.cos(a * math.pi * (x + 1) / 2) * np.cos(b * math.pi * (y + 1) / 2) + s * np.cos(b * math.pi * (x + 1) / 2) * np.cos(a * math.pi * (y + 1) / 2)
    p = stipple(r, np.exp(-(f / .10) ** 2), n, 3)
    shake = normal(r, n, 2)
    return Form(p, at=lambda t: p + solid(shake * .006 * math.sin(23 * t)))


@form("physics")
def fountain(r, n):
    jets, g = 1 + r.below(5), 2.2
    life = 1.9
    phase, a, s = many(r, n), normal(r, n) * r.uniform(.08, .2), 1 + .06 * normal(r, n)
    x0 = (np.arange(n) % jets - (jets - 1) / 2) * (1.3 / max(1, jets - 1) if jets > 1 else 0)

    def at(t):
        q = (phase + t / life / 1.5) % 1 * life
        return np.column_stack([x0 * .8 + 1.1 * s * np.sin(np.clip(a, -.5, .5)) * q, .95 - np.maximum(0, 2.05 * s * np.cos(a) * q - g / 2 * q * q), .4 * np.sin(phase * 90) * q])
    return Form(at(0), at=at)


@form("physics")
def gas(r, n):
    p, v = many(r, n, 3) * 2 - 1, normal(r, n, 3) * .16
    hot = np.arange(n) % 9 == 0
    v[hot] *= 3

    def at(t):                       # elastic walls: a folded straight line
        return np.abs((p + v * t + 1) % 4 - 2) - 1
    return Form(p, at=at)


@form("physics")
def whirls(r, n):
    k = 1 + r.below(4)
    c = np.column_stack([np.cos(TAU * np.arange(k) / k), np.sin(TAU * np.arange(k) / k)]) * (.5 if k > 1 else 0)
    sign = np.where(np.arange(k) % 2, -1, 1) if r.below(2) else np.ones(k)
    which = np.arange(n) % k
    d, arm = np.sqrt(many(r, n)) * (.52 if k > 1 else 1), np.arange(n) // k % (2 + r.below(4))
    a = arm * 2.1 + .22 * normal(r, n)

    def at(t):                       # Lamb and Oseen: a stiff heart, slower outside
        w = a + sign[which] * (2 + .55 * t) * .5 * (1 - np.exp(-(d / .22) ** 2)) / (d + .08)
        return solid(np.column_stack([c[which, 0] + d * np.cos(w), c[which, 1] + d * np.sin(w)]))
    return Form(at(0), at=at)


@form("physics")
def flag(r, n):
    q = int(math.sqrt(n / 1.6))
    x, y = (np.arange(n) // q) / (n / q) * 2 - 1, (np.arange(n) % q) / q * 1.25 - .62
    k1, k2 = r.uniform(3, 6), r.uniform(1, 4)

    def at(t):
        z = .20 * (x + 1.1) * np.sin(k1 * x + k2 * y - 2.6 * t) + .06 * np.sin(2.3 * k1 * x - k2 * y - 4.3 * t)
        return np.column_stack([x * .95 + .12 * z, y + .55 * z, z])
    return Form(at(0), at=at)


@form("physics")
def ripples(r, n):
    q = int(math.sqrt(n))
    x, y = (np.arange(n) // q) / (n / q) * 2 - 1, (np.arange(n) % q) / q * 2 - 1
    s, k = many(r, 1 + r.below(3), 2) * 1.4 - .7, r.uniform(9, 17)

    def at(t):
        z = sum(np.sin(k * (d := np.hypot(x - a, y - b)) - 3 * t) / (1 + 2.4 * d) for a, b in s) * .20
        return np.column_stack([x, y * .55 - z, z])
    return Form(at(0), at=at)


@form("physics")
def field_lines(r, n):
    """The field of two or three charges or poles, followed from line to line"""
    k = 2 + r.below(2)
    c = np.column_stack([np.linspace(-.5, .5, k), many(r, k) * .4 - .2])
    q = np.where(np.arange(k) % 2, -1.0, 1.0)
    if r.below(3) == 0:
        q = np.abs(q)
    lines = 14
    p = np.array([c[j] + .06 * np.array([math.cos(TAU * (i + .5) / lines), math.sin(TAU * (i + .5) / lines)]) for j in range(k) if q[j] > 0 for i in range(lines)])
    way = [p]
    for _ in range(130):
        e = sum(s * (p - z) / (((p - z) ** 2).sum(1, keepdims=True) ** 1.5 + 1e-4) for s, z in zip(q, c))
        p = p + .022 * e / np.linalg.norm(e, axis=1, keepdims=True) * (np.abs(p).max(1, keepdims=True) < 1.02) * (np.min([np.hypot(*(p - z).T) for z in c], 0) > .03)[:, None]
        way.append(p)
    way = np.array(way)
    m = np.arange(n) % way.shape[1]
    s = many(r, n)

    def at(t):
        f = (s + .035 * t) % 1 * (len(way) - 1.001)
        i = f.astype(int)
        return solid(way[i, m] + (way[i + 1, m] - way[i, m]) * (f - i)[:, None])
    return Form(at(0), at=at)


@form("physics")
def double_pendulum(r, n):
    """The way of its end, integrated once; the picture shows its last seconds"""
    dt, g = 1 / 120, 5.0
    s = np.array([r.uniform(1.7, 3), r.uniform(1.5, 3.1), 0, 0])

    def f(s):
        a, b, u, v = s
        d = a - b
        m = 3 - math.cos(2 * d)
        return np.array([u, v, (-3 * g * math.sin(a) - g * math.sin(a - 2 * b) - 2 * math.sin(d) * (v * v + u * u * math.cos(d))) / m,
                         2 * math.sin(d) * (2 * u * u + 2 * g * math.cos(a) + v * v * math.cos(d)) / m])
    way = []
    for _ in range(int(70 / dt)):
        k1 = f(s)
        k2 = f(s + dt / 2 * k1)
        k3 = f(s + dt / 2 * k2)
        s = s + dt / 6 * (k1 + 2 * k2 + 2 * k3 + f(s + dt * k3))
        way.append((s[0], s[1]))
    way = np.array(way)
    m = n * 3 // 4

    def at(t):
        i = min(len(way) - 1, int((max(0, t) + 9) / dt))
        q = way[np.linspace(i - 8.5 / dt, i, m).astype(int)]
        tail = .5 * np.column_stack([np.sin(q[:, 0]) + np.sin(q[:, 1]), np.cos(q[:, 0]) + np.cos(q[:, 1])])
        a = .5 * np.array([math.sin(way[i, 0]), math.cos(way[i, 0])])
        arms = np.concatenate([np.linspace(0, 1, (n - m) // 2)[:, None] * a, a + np.linspace(0, 1, n - m - (n - m) // 2)[:, None] * (tail[-1] - a)])
        return solid(np.concatenate([tail, arms]))
    return Form(at(0), at=at)


@form("physics")
def three_bodies(r, n):
    """The figure eight of Chenciner and Montgomery: three equal masses that follow each other"""
    x = np.array([[.97000436, -.24308753], [-.97000436, .24308753], [0, 0]])
    v = np.array([[.466203685, .43236573], [.466203685, .43236573], [-.93240737, -.86473146]])

    def pull(x):
        d = x[None] - x[:, None]
        return (d / (np.sum(d * d, 2) + np.eye(3))[..., None] ** 1.5).sum(1)
    way, dt = [], 6.32591398 / 1500
    for _ in range(1500):
        v = v + dt / 2 * pull(x)
        x = x + dt * v
        v = v + dt / 2 * pull(x)
        way.append(x[0].copy())
    way = np.array(way) * .9
    s, puff = many(r, n), normal(r, n, 2) * .035
    body, which = np.arange(n) % 3 == 0, np.arange(n) // 3 % 3
    w = r.uniform(-.6, .6)

    def at(t):
        i = np.where(body, (t / 7 + which / 3 - .16 * s ** 2) % 1, s) * 1499
        p = way[i.astype(int)] + body[:, None] * puff * (1 - s[:, None])
        return solid(p @ np.array([[math.cos(w), math.sin(w)], [-math.sin(w), math.cos(w)]]))
    return Form(at(0), at=at)


@form("physics")
def springs(r, n):
    """A lattice in its normal modes"""
    q = 9 + r.below(8)
    i, j = np.arange(n) % (q * q) // q, np.arange(n) % (q * q) % q
    s = (np.arange(n) // (q * q)) / max(1, n // (q * q))
    side = np.arange(n) % 2
    x, y = (i + s * side) / (q - 1) * 1.8 - .9, (j + s * (1 - side)) / (q - 1) * 1.8 - .9
    modes = [(1 + r.below(4), 1 + r.below(4), r.uniform(0, 6), r.uniform(-1, 1), r.uniform(-1, 1)) for _ in range(4)]

    def at(t):
        dx = sum(a * np.sin(k * 1.7 * x + l * 1.7 * y + p) * math.cos(.9 * math.hypot(k, l) * t + p) for k, l, p, a, _ in modes) * .05
        dy = sum(b * np.sin(k * 1.7 * x - l * 1.7 * y + p) * math.cos(.9 * math.hypot(k, l) * t - p) for k, l, p, _, b in modes) * .05
        return np.column_stack([np.minimum(x, .9) + dx, np.minimum(y, .9) + dy, 3 * dx])
    return Form(at(0), at=at)


def constellations():
    """Each constellation as a form: its real stars, brighter ones as thicker knots, and thin lines between them"""
    import json
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sky.json")
    if not os.path.exists(path):
        return
    english = "lynx phoenix crater norma vela ara lyra mensa pyxis".split()         # (also words or other shapes: only as "constellation_...")

    def one(key):
        def made(r, n):
            import world
            m, field, _ = world.where_in_the_sky(key)
            side = np.cross(m, [0, 0, 1.0])
            side /= np.linalg.norm(side)
            up = np.cross(side, m)
            flat = lambda q: np.stack([2 * (q @ side) / (1 + q @ m), -2 * (q @ up) / (1 + q @ m)], -1)
            lines = [flat(world.unit(*np.array(line, float).T)) for line in world.sky_names()[0][key]["lines"]]
            all_ = np.concatenate(lines)
            mid, size = (all_.min(0) + all_.max(0)) / 2, max(np.ptp(all_, 0).max() / 2, 1e-6)
            lines = [(q - mid) / size for q in lines]
            s = world.stars()
            q = s["place"][:9000]
            near = q @ m > math.cos(math.radians(min(80, field)))
            xy, mag = (flat(q[near]) - mid) / size, s["mag"][:9000][near]
            inside = np.abs(xy).max(1) < 1.12
            xy, mag = xy[inside], mag[inside]
            corner = np.min(np.linalg.norm(xy[:, None] - np.concatenate(lines)[None], axis=2), 1) < .03
            weight = 10 ** (-.16 * mag) * np.where(corner, 2.2, .6)
            some = n - n // 3
            count = np.floor(np.cumsum(weight) / weight.sum() * some + .5).astype(int)
            of = np.repeat(np.arange(len(xy)), np.diff(np.concatenate([[0], count])))[:some]
            a, d = many(r, len(of)) * TAU, np.sqrt(many(r, len(of))) * .055 * np.minimum(1, 10 ** (-.11 * mag[of]))
            stars = xy[of] + np.column_stack([d * np.cos(a), d * np.sin(a)])
            return Form(solid(np.concatenate([stars, strokes(lines, n - len(stars))[:, :2]])))
        return made
    for key, c in json.load(open(path, encoding="utf-8"))["constellations"].items():
        name = c["name"].lower().replace(" ", "_")
        f = one(key)
        SKY["constellation_" + name] = f
        if name not in english:
            SKY[name] = f


SKY = {}                             # apart from the others: they are taken only by name
constellations()


def make(name, r, n):
    f = (FORMS.get(name) or SKY[name])(r, n)
    if f.points.shape != (n, 3) or not np.isfinite(f.points).all():
        raise ValueError(f"{name}: {f.points.shape}")
    return f


if __name__ == "__main__":
    import time
    from rng import Rng
    for g, names in GROUPS.items():
        told = []
        for k in names:
            b = time.time()
            for seed in range(6):
                f = make(k, Rng(seed), 900)
                for t in (0, 7.3, 40):
                    q = f.at(t)
                    assert q.shape == (900, 3) and np.isfinite(q).all() and np.abs(q[:, :2]).max() < 1.6, (k, seed, t, np.abs(q).max())
                assert np.ptp(f.points[:, :2], axis=0).max() > .9, (k, seed, "small")
            told.append(f"{k} {(time.time() - b) / 6:.2f} s")
        print(f"{g}: {', '.join(told)}", flush=True)
    print(len(FORMS), "forms, all right")
