"""The picture "puzzle": wooden pieces come together, and only the last one shows what they are. It keeps up a question while somebody talks.

There are 12 shapes and 9 ways to cut them, 108 kinds, and each one is cut anew by chance: nobody knows it already.
The pieces really fill the shape, without a gap and without an overlap. The inner ones come first, so that the outline is seen late; now and then one is tried the wrong way round.
Each piece that joins is a strike on pajupilli's wood blocks, the large ones on the low block.

  python3 puzzle.py             tests
  python3 puzzle.py sheet FILE  all 108 kinds in one image
"""
import math
import sys

import numpy as np
from shapely import affinity, make_valid, union_all
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import polygonize, unary_union, voronoi_diagram

import pictures  # noqa: F401  (first: it and the modules below need each other)
from rng import Rng
from stage import step
from tales import curve
from work import Work, mid

TAU = 2 * math.pi
AREA, FEW, MANY = 23000.0, 9, 14                             # of the whole; how many pieces
WOODS = ((.80, .60, .37), (.55, .35, .21), (.90, .76, .54), (.68, .36, .22), (.74, .53, .30), (.43, .28, .19), (.85, .66, .45))      # oak, walnut, maple, cherry, ash, wenge, beech


def around(n, turn=0.0, r=1.0, inner=None):
    k = 2 * n if inner else n
    return [((inner if inner and i % 2 else r) * math.sin(TAU * i / k + turn), -(inner if inner and i % 2 else r) * math.cos(TAU * i / k + turn)) for i in range(k)]


SHAPES = {
    "triangle": around(3), "square": around(4, TAU / 8), "pentagon": around(5), "hexagon": around(6), "octagon": around(8, TAU / 16), "circle": around(72), "star": around(5, inner=.50),
    "heart": [(16 * math.sin(a) ** 3 / 16, -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16) for a in np.linspace(0, TAU, 73)[:-1]],
    "cross": [(-1, -3), (1, -3), (1, -1), (3, -1), (3, 1), (1, 1), (1, 3), (-1, 3), (-1, 1), (-3, 1), (-3, -1), (-1, -1)],
    "arrow": [(0, -3), (2.6, -.2), (1.2, -.2), (1.2, 3), (-1.2, 3), (-1.2, -.2), (-2.6, -.2)],
    "house": [(0, -2.6), (2.2, -.7), (2.2, 2.2), (-2.2, 2.2), (-2.2, -.7)],
    "kite": [(0, -2.2), (1.7, -.6), (0, 3), (-1.7, -.6)]}
CUTS = ("straight", "cells", "jigsaw", "bricks", "waves", "fan", "triangles", "squares", "hexagons")


def whole(shape):
    q = Polygon(SHAPES[shape])
    z = math.sqrt(AREA / q.area)
    q = affinity.scale(q, z, z, origin=(0, 0))
    x0, y0, x1, y1 = q.bounds
    return affinity.translate(q, -(x0 + x1) / 2, -(y0 + y1) / 2)


def split(shape, lines):
    """The parts of the shape between the lines"""
    return [q for q in polygonize(union_all([shape.exterior, *lines], grid_size=1e-5)) if shape.contains(q.representative_point())]


def joined(parts, few, r, least=0.0):
    """Small ones are glued to a neighbour (the one with the longest border in common) until only few are left, and none is too small. least: in parts of the mean"""
    parts = list(parts)
    while len(parts) > 2:
        mean = sum(q.area for q in parts) / len(parts)
        k = min(range(len(parts)), key=lambda i: parts[i].area * r.uniform(.8, 1.2))
        if len(parts) <= few and parts[k].area >= least * mean:
            break
        one = parts.pop(k)
        border = [one.intersection(q).length for q in parts]
        some = sorted(range(len(parts)), key=lambda i: -border[i])
        done = False
        for i in some:
            both = unary_union([one, parts[i]])
            if border[i] > 1e-6 and isinstance(both, Polygon) and not both.interiors:
                parts[i], done = both, True
                break
        if not done:
            parts.append(one)
            break
    return parts


def knob(a, b, side):
    """An edge of a jigsaw piece from a to b, with a knob"""
    along = np.array(b, float) - a
    out = np.array([-along[1], along[0]]) * side
    line = curve([np.array(a) + along * f + out * g for f, g in ((0, 0), (.36, .03), (.42, .07), (.35, .16), (.42, .25), (.5, .27), (.58, .25), (.65, .16), (.58, .07), (.64, .03), (1, 0))], 50)
    return LineString([tuple(a), *map(tuple, line[1:-1]), tuple(b)])     # (it has to meet the others exactly)


def cut(shape, way, r):
    """The pieces of a shape. way: one of CUTS"""
    x0, y0, x1, y1 = shape.bounds
    n = FEW + r.below(MANY - FEW + 1)
    far, many = 400.0, n
    if way == "straight":
        parts = [shape]
        while len(parts) < n:
            q = parts.pop(max(range(len(parts)), key=lambda i: parts[i].area))
            for _ in range(20):
                g = math.pi / 8 * r.below(8)
                c = q.centroid
                x, y = c.x + r.uniform(-6, 6), c.y + r.uniform(-6, 6)
                two = split(q, [LineString([(x - far * math.cos(g), y - far * math.sin(g)), (x + far * math.cos(g), y + far * math.sin(g))])])
                if len(two) > 1 and min(p.area for p in two) > .25 * q.area:
                    break
            parts += two
    elif way == "cells":
        some = []
        while len(some) < n:
            p = (r.uniform(x0, x1), r.uniform(y0, y1))
            if shape.contains(Point(p)):
                some.append(p)
        for _ in range(3):                                               # each point goes to the middle of its cell
            cells = [make_valid(c.intersection(shape)) for c in voronoi_diagram(MultiPoint(some), envelope=shape.buffer(60)).geoms]
            some = [(c.centroid.x, c.centroid.y) for c in cells if c.area > 0]
        parts = split(shape, [c.exterior for c in voronoi_diagram(MultiPoint(some), envelope=shape.buffer(60)).geoms])
    elif way == "jigsaw":
        m = 4
        xs, ys = np.linspace(x0, x1, m + 1), np.linspace(y0, y1, m + 1)
        lines = [knob((xs[i], ys[j]), (xs[i + 1], ys[j]), (-1, 1)[r.below(2)]) for i in range(m) for j in range(1, m)] + [knob((xs[i], ys[j]), (xs[i], ys[j + 1]), (-1, 1)[r.below(2)]) for i in range(1, m) for j in range(m)]
        parts = split(shape, lines)
    elif way == "bricks":
        ys = np.linspace(y0, y1, 5 + r.below(2))
        lines = [LineString([(-far, y), (far, y)]) for y in ys[1:-1]]
        for j, (a, b) in enumerate(zip(ys, ys[1:])):
            wide = r.uniform(48, 66)
            lines += [LineString([(x, a), (x, b)]) for x in np.arange(-3 * wide + wide / 2 * (j % 2) + r.uniform(-6, 6), 3 * wide, wide)]
        parts = split(shape, lines)
    elif way == "waves":
        lines = []
        for f in (.25, .5, .75):
            g, h, high = r.uniform(0, TAU), r.uniform(0, TAU), r.uniform(6, 11)
            s = np.linspace(-150, 150, 60)
            lines += [LineString([(x, y0 + (y1 - y0) * f + high * math.sin(.052 * x + g)) for x in s]), LineString([(x0 + (x1 - x0) * f + high * math.sin(.052 * y + h), y) for y in s])]
        parts = split(shape, lines)
    elif way == "fan":
        m, c, turn = 5 + r.below(3), shape.centroid, r.uniform(0, TAU)
        ring = Point(c.x, c.y).buffer(r.uniform(30, 42), 32)
        lines = [ring.exterior] + [LineString([(c.x, c.y), (c.x + far * math.cos(turn + TAU * i / m), c.y + far * math.sin(turn + TAU * i / m))]) for i in range(m)]
        parts, many = split(shape, lines), 2 * m
    else:
        z = 24.0
        if way == "triangles":
            lines = [LineString([(k * z * math.sin(g) - far * math.cos(g), -k * z * math.cos(g) - far * math.sin(g)), (k * z * math.sin(g) + far * math.cos(g), -k * z * math.cos(g) + far * math.sin(g))])
                     for g in (0, math.pi / 3, 2 * math.pi / 3) for k in range(-7, 8)]
        elif way == "squares":
            lines = [LineString(q) for k in range(-7, 8) for q in ([(k * z, -far), (k * z, far)], [(-far, k * z), (far, k * z)])]
        else:
            s = 16.0
            lines = [Polygon([(math.sqrt(3) * s * (i + j / 2) + s * math.sin(TAU * e / 6), 1.5 * s * j + s * math.cos(TAU * e / 6)) for e in range(6)]).exterior for i in range(-12, 13) for j in range(-7, 8)]
            lines = [LineString(np.round(np.array(q.coords), 6)) for q in lines]
        parts = split(shape, lines)
    return joined(parts, many, r, .42)


def order(parts, shape):
    """The inner ones first, and each touches one that lies there already; what tells most about the outline comes last"""
    deep = [shape.exterior.distance(q.centroid) - .04 * q.intersection(shape.exterior.buffer(.01)).length for q in parts]
    out = [max(range(len(parts)), key=lambda i: deep[i])]
    while len(out) < len(parts):
        rest = [i for i in range(len(parts)) if i not in out]
        near = [i for i in rest if any(parts[i].intersection(parts[j]).length > 1 for j in out)] or rest
        out.append(max(near, key=lambda i: deep[i]))
    return [parts[i] for i in out]


class Puzzle(Work):
    """Wooden pieces of a puzzle come together one by one, with the sound of wood blocks, and form a geometric shape that nobody can guess before the last pieces: 108 kinds, each cut anew"""
    about = ("suspense, a question that is answered at the end, solving a problem step by step, parts that become a whole, pieces of evidence, collaboration, a plan or product that comes together, research, logic. Good under a longer explanation, since one wants to see "
             "what it will be. shape: any, or " + ", ".join(SHAPES) + "; cut: any, or " + ", ".join(CUTS) + "; word: what is written below when it is complete, or nothing. Leave shape and cut out, and it is a new one each time")
    options = dict(shape="any", cut="any", word="")
    WHATS, what = ["puzzle"], "puzzle"

    @classmethod
    def wrong(cls, given):
        out = pictures.Picture.wrong.__func__(cls, given)
        for key, some in (("shape", SHAPES), ("cut", CUTS)):
            if not out and given.get(key, "any") not in ("any", *some):
                out.append(f"puzzle: {key} is any or one of {', '.join(some)}")
        return out

    def make(self, r):
        super().make(r)
        own = Rng(self.seed)
        self.form = self.shape if self.shape != "any" else list(SHAPES)[own.below(len(SHAPES))]
        self.way = self.cut if self.cut != "any" else CUTS[own.below(len(CUTS))]
        self.solid = whole(self.form)
        parts = order(cut(self.solid, self.way, own), self.solid)
        self.pieces = []
        n = len(parts)
        mean = AREA / n
        begin = own.uniform(0, TAU)
        for k, q in enumerate(parts):
            c = q.centroid
            g = begin + TAU * k * .381966
            line = [(x - c.x, y - c.y) for x, y in q.exterior.coords[:-1]]
            turn = (-1, 1)[own.below(2)] * own.uniform(.8, 2.6)
            self.pieces.append(dict(line=line, at=(c.x, c.y - 10), home=(146 * math.cos(g), 116 * math.sin(g) - 4), turn=turn, wood=own.below(len(WOODS)), grain=own.uniform(-.5, .5) + (math.pi / 2) * own.below(2),
                                    knot=(own.uniform(-60, 60), own.uniform(20, 70)), low=q.area > mean, big=max(math.hypot(*p) for p in line), wrong=False))
        for k in (n // 3, 2 * n // 3, n - 1):                            # they are tried the wrong way first
            self.pieces[k]["wrong"] = True
        gaps = np.array([1.0 + .5 * q["wrong"] for q in self.pieces])
        gaps[-1] = 2.4                                                   # all wait for the last one
        self.lands = (.10 + .80 * np.cumsum(gaps) / gaps.sum()).tolist()
        self.lifts = [.10 - .02] + self.lands[:-1]

    def place(self, k, p, t):
        """-> x, y, how it is turned, how high above the table (0 .. 1)"""
        q = self.pieces[k]
        x, y = q["home"]
        x, y = x + 1.5 * math.sin(.7 * t + k), y + 1.5 * math.cos(.6 * t + 2 * k)
        a, b = self.lifts[k], self.lands[k]
        f = min(1.0, max(0.0, (p - a) / (b - a)))
        if q["wrong"]:
            go = .90 * step(f, .02, .34) + .10 * step(f, .84, 1)
            back = .16 * step(f, .44, .56) * (1 - step(f, .80, .97))     # it does not fit: it goes back a little, turns, and comes again
            w = q["turn"] * (1 - .55 * step(f, 0, .34)) if f < .56 else .45 * q["turn"] * (1 - step(f, .56, .84))
            w += .10 * math.sin(60 * f) * (1 if .34 < f < .44 else 0) * (1 - abs(f - .39) / .05)
            go -= back
        else:
            go, w = step(f, 0, 1), q["turn"] * (1 - step(f, 0, .8))
        x, y = mid((x, y), q["at"], go)
        return x, y, w, math.sin(math.pi * min(1, f * .98)) ** .5 if 0 < f < 1 else 0.0

    def piece(self, v, k, x, y, w, high, glow=0.0):
        q, c = self.pieces[k], v.c
        z = 1 + .07 * high
        cs, sn = math.cos(w) * z, math.sin(w) * z
        to = lambda some: [(x + cs * a - sn * b, y + sn * a + cs * b) for a, b in some]
        wood = v.pal.mix(WOODS[q["wood"]], "accent", .10)
        dark = v.pal.mix(wood, (.12, .06, .02), .55)
        line = to(q["line"])
        d = 1.6 + 9 * high
        v.path([(a + .6 * d, b + d) for a, b in line], 0, (0, 0, 0), 1, closed=True, fill=(0, 0, 0), fill_a=.34 - .14 * high)
        v.path(line, 0, wood, 1, closed=True, fill=wood)
        c.save()
        for i, p in enumerate(line):
            (c.line_to if i else c.move_to)(*v.p(*p))
        c.close_path()
        c.clip()
        r = q["big"] + 3
        g, (kx, ky) = q["grain"], q["knot"]
        for j in range(-int(r / 3.4), int(r / 3.4) + 1):                 # its years: they go around a knot
            off = 3.4 * j + 1.2 * self.chance[(j + 40 + 11 * k) % 900]
            some = []
            for s in np.linspace(-r, r, 11):
                o = off + 260.0 / (18 + .04 * (s - kx) ** 2) * (1 if off > ky - 45 else -1) * math.exp(-((off - ky) / 40) ** 2)
                some.append((s * math.cos(g) - o * math.sin(g), s * math.sin(g) + o * math.cos(g)))
            v.path(to(some), .55 + .7 * self.chance[(3 * j + 200 + 7 * k) % 900], dark, .30 + .25 * self.chance[(5 * j + 300 + k) % 900])
        # light from above on the left: a round edge
        v.path([(a + 1.1, b + 1.3) for a, b in line], 2.0, (1, .95, .82), .42, closed=True)
        v.path([(a - .9, b - 1.0) for a, b in line], 1.6, dark, .55, closed=True)
        if glow > 0:
            v.path(line, 0, "light", 1, closed=True, fill=v.pal.mix("accent", (1, 1, 1), .5), fill_a=.35 * glow)
        c.restore()
        v.path(line, .8, dark, 1, closed=True)

    def draw(self, v, t, u):
        t = max(0.0, t)
        self.p = p = min(1.0, t / self.seconds)
        T, n = self.seconds, len(self.pieces)
        done = step(p, self.lands[-1], self.lands[-1] + .035)
        wait = step(p, self.lifts[-1], self.lifts[-1] + .03) * (1 - done)
        v.glow(0, -10, 200, .16 + .10 * wait + .55 * done)
        if p >= self.lands[-1]:                                          # a line of light runs around it
            line = [(x, y - 10) for x, y in self.solid.exterior.coords]
            far = p - self.lands[-1]
            v.path(line, 7, "accent", .55 * done * math.exp(-10 * far) + .20 * done, closed=True)
        lying = [k for k in range(n) if p >= self.lands[k]]
        for k in range(n):
            if k not in lying:
                x, y, w, high = self.place(k, p, t)
                if high <= 0:
                    self.piece(v, k, x, y, w, 0)
        for k in lying:
            q, since = self.pieces[k], (p - self.lands[k]) * T
            shake = 1.0 * math.exp(-14 * since) * math.sin(70 * since)
            self.piece(v, k, q["at"][0] + shake, q["at"][1], 0, 0, max(math.exp(-since / .22) * .8, .45 * math.exp(-((far - .03) / .03) ** 2) if done else 0))
        for k in range(n):
            if k not in lying:
                x, y, w, high = self.place(k, p, t)
                if high > 0:
                    self.piece(v, k, x, y, w, high)
        if self.word:
            v.words(0, 136, self.word, 20, "text", done, bold=True, align=.5, most=300)
        on = lambda q: min(1.0, max(0.0, (p - q) * T * 24 + 1))
        last = max(lying) if lying else 0
        v.tick(sum(on(q) for q in self.lands), *self.pieces[last]["at"], "wood", 1.0, height=.2 if self.pieces[last]["low"] or last == n - 1 else .8, name="join")
        tries = [self.lifts[k] + f * (self.lands[k] - self.lifts[k]) for k in range(n) if self.pieces[k]["wrong"] for f in (.35, .40)]
        v.tick(sum(on(q) for q in tries), 0, 0, "wood", .35, height=.8, name="try")


def sheet(path):
    """Every kind once, complete"""
    import cairo
    import colors
    import stage
    z, W, H = .5, 118, 118
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W * len(SHAPES), H * len(CUTS))
    stage.W, stage.H = s.get_width(), s.get_height()
    c, pal = cairo.Context(s), stage.Palette(colors.scheme("deep-water"))
    c.set_source_rgb(*pal["background"])
    c.paint()
    for j, way in enumerate(CUTS):
        for i, form in enumerate(SHAPES):
            q = Puzzle(dict(shape=form, cut=way), Rng(100 * j + i))
            v = stage.View(c, pal, (i + .5) * W, (j + .5) * H, 0, -10, z, 1)
            for k, one in enumerate(q.pieces):
                q.piece(v, k, *one["at"], 0, 0)
    s.write_to_png(path)


def test():
    assert len(SHAPES) * len(CUTS) >= 100
    seen, counts = set(), []
    for form in SHAPES:
        for way in CUTS:
            for seed in range(3):
                q = Puzzle(dict(shape=form, cut=way), Rng(seed))
                some = [affinity.translate(Polygon(o["line"]), o["at"][0], o["at"][1] + 10) for o in q.pieces]
                assert abs(sum(o.area for o in some) - q.solid.area) < 1e-3 * AREA and unary_union([o.buffer(1e-4) for o in some]).symmetric_difference(q.solid).area < 1e-3 * AREA, (form, way, seed, "gaps or overlaps")
                assert 5 <= len(some) <= 18 and all(o.is_valid for o in some), (form, way, len(some))
                counts.append(len(some))
                seen.add((form, *sorted((round(o.area, 2), round(o.centroid.x, 1), round(o.centroid.y, 1)) for o in some)))
                for k in range(len(some)):                               # each one ends where it belongs, not turned
                    x, y, w, _ = q.place(k, q.lands[k], 3.0)
                    assert math.dist((x, y), q.pieces[k]["at"]) < 1e-6 and abs(w) < 1e-9
                assert q.lands[-1] < .905 and min(np.diff(q.lands)) > 0
    print(f"{len(SHAPES) * len(CUTS)} kinds, {len(seen)} different ones of {len(counts)}, {min(counts)} to {max(counts)} pieces")
    assert len(seen) == len(counts)
    import cairo
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for seed in range(2):
            q = Puzzle(dict(word="whole"), Rng(seed))
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 16):
                    q.draw(v, float(t), .5)
    assert Puzzle.wrong({}) == [] and Puzzle.wrong(dict(shape="blob"))
    print("puzzle all right")


if __name__ == "__main__":
    sheet(sys.argv[2]) if sys.argv[1:2] == ["sheet"] else test()
