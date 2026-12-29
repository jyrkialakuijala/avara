"""Folding a sheet of paper, for origami.py. A sheet is a set of flat facets in layers. A fold takes a line, cuts what lies across it, and turns what hangs together on one side
over to the other. So it is always a real fold: nothing is stretched, and test() finds whatever would be torn or would have to go through other paper.

  b(p, q)        brings the point p to the point q (the line is between them)
  e(v, p, a)     a line through v, so that the direction to p comes to lie on the direction to a: an edge to a line
  l(u, w, p)     along the line u w; the side of p moves
  two(step)      and the same on the other side, left and right exchanged

  how: "v" to the front, "m" to the back, "r" in between (an inside reverse fold)
  which: "" all layers, "t" only the flap that is on top at p (and what lies on it), "u" only the lowest one
  turn()         the paper is turned over (left and right exchange)
  spin(degrees)  it is turned in its plane, clockwise

x goes to the right, y down. Sheets: "s" a square, +-1; "d" a square on its corner, its corners at 1; "p" a page, .707 x 1; "w" a page of 9:16, "n" a strip .25 x 1, "r" a ribbon .12 x 1.
The white side is up in the beginning, so that the ready one is colored; with "+" before the letter the color is up.
"""
import functools
import math

import numpy as np

EPS = 1e-7
R = math.sqrt(.5)
SHEETS = {"s": [(-1, -1), (1, -1), (1, 1), (-1, 1)], "d": [(0, -1), (1, 0), (0, 1), (-1, 0)], "p": [(-R, -1), (R, -1), (R, 1), (-R, 1)],
          "w": [(-.5625, -1), (.5625, -1), (.5625, 1), (-.5625, 1)], "n": [(-.25, -1), (.25, -1), (.25, 1), (-.25, 1)], "r": [(-.12, -1), (.12, -1), (.12, 1), (-.12, 1)]}


# ------------------------------------------------------------------ steps
def b(p, q, how="v", which=""):
    p, q = np.array(p, float), np.array(q, float)
    m, d = (p + q) / 2, q - p
    return [("fold", tuple(m), tuple(m + (-d[1], d[0])), tuple(p), how, which)]


def e(v, p, a, how="v", which=""):
    v, p, a = (np.array(q, float) for q in (v, p, a))
    x, y = (p - v) / np.hypot(*(p - v)), (a - v) / np.hypot(*(a - v))
    return [("fold", tuple(v), tuple(v + x + y), tuple(p), how, which)]


def l(u, w, p, how="v", which=""):
    return [("fold", tuple(map(float, u)), tuple(map(float, w)), tuple(map(float, p)), how, which)]


def ray(at, degrees, p, how="v", which=""):
    """The line through "at", so many degrees clockwise from straight up; the side of p moves"""
    g = math.radians(degrees)
    return l(at, (at[0] + math.sin(g), at[1] - math.cos(g)), p, how, which)


def two(some):
    flip = lambda q: (-q[0], q[1])
    return some + [("fold", flip(s[1]), flip(s[2]), flip(s[3]), *s[4:]) for s in some]


def turn():
    return [("turn",)]


def spin(degrees):
    return [("spin", float(degrees))]


# ------------------------------------------------------------------ the paper
class Facet:
    """at: its corners in the sheet; m: 2 x 3, from the sheet to where it lies; up: its front is seen"""
    __slots__ = ("at", "m", "up")

    def __init__(self, at, m, up):
        self.at, self.m, self.up = at, m, up

    def here(self):
        return self.at @ self.m[:, :2].T + self.m[:, 2]


def mirror(u, w):
    """The reflection in the line u w, 2 x 3"""
    d = np.subtract(w, u)
    d = d / np.hypot(*d)
    r = np.array([[2 * d[0] ** 2 - 1, 2 * d[0] * d[1]], [2 * d[0] * d[1], 2 * d[1] ** 2 - 1]])
    return np.c_[r, np.array(u) - r @ np.array(u)]


def after(second, first):
    return np.c_[second[:, :2] @ first[:, :2], second[:, :2] @ first[:, 2] + second[:, 2]]


def area(q):
    x, y = q.T
    return abs((x * np.roll(y, -1) - y * np.roll(x, -1)).sum()) / 2


def halves(at, side):
    """A convex polygon, cut where side is 0 -> the part with side > 0, the part with side < 0 (None if there is none)"""
    out = []
    for s in (side, -side):
        some = []
        for k in range(len(at)):
            j = (k + 1) % len(at)
            if s[k] >= -EPS:
                some.append(at[k])
            if (s[k] > EPS and s[j] < -EPS) or (s[k] < -EPS and s[j] > EPS):
                some.append(at[k] + (at[j] - at[k]) * s[k] / (s[k] - s[j]))
        out.append(np.array(some) if len(some) > 2 and area(np.array(some)) > 1e-6 else None)
    return out


def common(p, q):
    """The edge that two facets have in common in the sheet -> its two ends, or None"""
    for i in range(len(p)):
        u, w = p[i], p[(i + 1) % len(p)]
        d = w - u
        long = math.hypot(*d)
        if long < 1e-6:
            continue
        d = d / long
        for j in range(len(q)):
            x, y = q[j], q[(j + 1) % len(q)]
            if abs(d[0] * (x - u)[1] - d[1] * (x - u)[0]) < 1e-6 and abs(d[0] * (y - u)[1] - d[1] * (y - u)[0]) < 1e-6:
                lo, hi = sorted(((x - u) @ d, (y - u) @ d))
                lo, hi = max(0.0, lo), min(long, hi)
                if hi - lo > 1e-5:
                    return u + d * lo, u + d * hi
    return None


def inside(p, poly, near=2e-3):
    """Is the point in the convex polygon, or as near to it as a finger would find it?"""
    side = [((b_[0] - a[0]) * (p[1] - a[1]) - (b_[1] - a[1]) * (p[0] - a[0])) / max(1e-9, math.hypot(*(b_ - a))) for a, b_ in zip(poly, np.roll(poly, -1, 0))]
    return min(side) > -near or max(side) < near


def overlap(p, q):
    """The area that two convex polygons have in common"""
    centre = q.mean(0)
    for a, c in zip(q, np.roll(q, -1, 0)):
        d = c - a
        side = lambda x: d[0] * (x[:, 1] - a[1]) - d[1] * (x[:, 0] - a[0])
        s = side(p) * (1 if side(centre[None])[0] > 0 else -1)
        p = halves(p, s)[0]
        if p is None:
            return 0.0
    return area(p)


def fold(facets, step):
    """-> the facets before (cut along the line), which of them move, the facets after. The first one is the lowest"""
    _, u, w, p, how, which = step
    u, w = np.array(u), np.array(w)
    d = (w - u) / np.hypot(*(w - u))
    off = lambda q: d[0] * (q[..., 1] - u[1]) - d[1] * (q[..., 0] - u[0])
    sign = 1 if off(np.array(p)) > 0 else -1
    cut, moves = [], []
    for f in facets:
        for part, m in zip(halves(f.at, sign * off(f.here())), (True, False)):
            if part is not None:
                cut.append(Facet(part, f.m, f.up))
                moves.append(m)
    if which:
        over = [k for k, f in enumerate(cut) if moves[k] and inside(p, f.here())]
        if not over:
            raise ValueError(f"no paper at {p}")
        todo, some = [over[-1 if which == "t" else 0]], set()
        here = [f.here() for f in cut]

        def holds(k, j):                                                 # an edge on the line itself is a hinge: it lets go
            q = common(cut[k].at, cut[j].at)
            return q is not None and max(abs(off(x @ cut[k].m[:, :2].T + cut[k].m[:, 2])) for x in q) > 1e-6
        while todo:                                                      # what hangs together moves together, and with what lies on it
            k = todo.pop()
            some.add(k)
            todo += [j for j in range(len(cut)) if moves[j] and j not in some and j not in todo and
                     (holds(k, j) or (how != "r" and (j > k if how == "v" else j < k) and overlap(here[k], here[j]) > 1e-4))]
        moves = [k in some for k in range(len(cut))]
    if not any(moves) or all(moves):
        raise ValueError(f"nothing is folded: {step}")
    r = mirror(u, w)
    stay = [k for k, m in enumerate(moves) if not m]
    gone = [Facet(cut[k].at, after(r, cut[k].m), not cut[k].up) for k, m in enumerate(moves) if m][::-1]
    still = [cut[k] for k in stay]
    if how == "v":
        new = still + gone
    elif how == "m":
        new = gone + still
    else:                                                                # between the layers from which it comes
        own = [i for i, k in enumerate(stay) if any(moves[j] and common(cut[k].at, cut[j].at) is not None for j in range(len(cut)))]
        at = own[0] + 1 + sum(1 for i in own if i < (own[0] + own[-1]) / 2 and i > own[0])
        new = still[:at] + gone[::-1] + still[at:]                       # (each stays beside the layer from which it comes)
    return cut, moves, new


def wrong(cut, moves, new, how):
    """What paper cannot do: torn edges; a flap that would have to go through what lies on it"""
    out = []
    for i in range(len(new)):
        for j in range(i):
            q = common(new[i].at, new[j].at)
            if q is not None:
                gap = max(np.hypot(*((new[i].m[:, :2] @ x + new[i].m[:, 2]) - (new[j].m[:, :2] @ x + new[j].m[:, 2]))) for x in q)
                if gap > 1e-4:
                    out.append(f"torn by {gap:.3f}")
    if how in "vm":
        for k in range(len(cut)):
            for j in range(len(cut)):
                if moves[k] and not moves[j] and (j > k if how == "v" else j < k) and overlap(cut[k].here(), cut[j].here()) > 1e-3:
                    out.append("goes through paper that lies on it")
    return sorted(set(out))


class Model:
    """states[k]: (the facets before step k as they are cut, which move, the step, the facets after)"""

    def __init__(self, sheet, steps, corners=None):
        start = np.array(SHEETS[sheet[-1]] if corners is None else corners, float)
        self.up = sheet[0] == "+"
        self.sheet, facets, self.states, self.wrong = start, [Facet(start, np.eye(3)[:2], self.up)], [], []
        for k, s in enumerate(steps):
            if s[0] == "fold":
                cut, moves, new = fold(facets, s)
                self.wrong += [f"step {k + 1}: {x}" for x in wrong(cut, moves, new, s[4])]
            else:
                cut, moves = facets, [True] * len(facets)
                if s[0] == "turn":
                    m = np.array([[-1.0, 0, 0], [0, 1, 0]])
                    new = [Facet(f.at, after(m, f.m), not f.up) for f in facets[::-1]]
                else:
                    g = math.radians(s[1])
                    m = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0]])
                    new = [Facet(f.at, after(m, f.m), f.up) for f in facets]
            self.states.append((cut, moves, s, new))
            facets = new
        self.last = facets

    def box(self, k):
        """The middle and the size of what one has after k steps"""
        some = np.concatenate([f.here() for f in (self.states[k][0] if k < len(self.states) else self.last)])
        lo, hi = some.min(0), some.max(0)
        return (lo + hi) / 2, float((hi - lo).max())

    def at(self, x):
        """At x steps (a whole number: between two of them) -> [(corners in the sheet, 2 x 3, front?, how much it faces us, how high)], the lowest first"""
        k = min(len(self.states) - 1, int(x)) if self.states else 0
        f = x - k
        if not self.states or f <= 0:
            return [(q.at, q.m, q.up, 1.0, 0.0) for q in (self.states[k][0] if self.states else self.last)]
        cut, moves, s, new = self.states[k]
        if f >= 1:
            return [(q.at, q.m, q.up, 1.0, 0.0) for q in new]
        if s[0] == "spin":
            g = math.radians(s[1]) * f
            m = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0]])
            return [(q.at, after(m, q.m), q.up, 1.0, 0.0) for q in cut]
        c, high = math.cos(math.pi * f), math.sin(math.pi * f)
        c = math.copysign(max(.012, abs(c)), c)
        u, w = ((0.0, 0.0), (0.0, 1.0)) if s[0] == "turn" else (s[1], s[2])
        d = np.subtract(w, u) / np.hypot(*np.subtract(w, u))
        # across the line it gets narrower by the cosine, and then comes out on the other side
        r = np.outer(d, d) + c * (np.eye(2) - np.outer(d, d))
        m = np.c_[r, np.array(u) - r @ np.array(u)]
        over = c < 0
        go = [(q.at, after(m, q.m), q.up != over, abs(c), high) for q, o in zip(cut, moves) if o]
        go = go[::-1] if over else go
        if s[0] == "turn":
            return go
        still = [(q.at, q.m, q.up, 1.0, 0.0) for q, o in zip(cut, moves) if not o]
        if s[4] == "v":
            return still + go
        if s[4] == "m":
            return go + still
        if f < .5:                                                       # in between: where they lie before, then where they lie after
            some = iter([(q.at, after(m, q.m), q.up, abs(c), high) for q, o in zip(cut, moves) if o])
            return [next(some) if o else (q.at, q.m, q.up, 1.0, 0.0) for q, o in zip(cut, moves)]
        kept = {id(q) for q, o in zip(cut, moves) if not o}
        some = iter(go[::-1])
        return [(q.at, q.m, q.up, 1.0, 0.0) if id(q) in kept else next(some) for q in new]


@functools.lru_cache(256)
def model(name):
    from origami import FOLDS, PAGES
    sheet, steps = (FOLDS.get(name) or PAGES[name])[:2]
    return Model(sheet, steps)
