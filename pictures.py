"""The pictures a film is made of. Each is a small world that lives by itself, drawn from the time only, so that any moment can be drawn alone.

A picture has options (with their defaults, which also give their types), a line that says what it is good for, and an anchor: the place
where the picture before it has shrunk to one light. New pictures: a subclass of Picture here, or in a file films/NAME/pictures_more.py.

  draw(v, t, u)   v: stage.View;  t: s since the scene began (also a little before and after it);  u: 0 .. 1 through the scene
"""
import math

from heard import Heard
from stage import pink, step, window

TAU = 2 * math.pi


def between(p, q, f):
    return p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f


def along(path, f):
    """A place on a line of points, f from 0 to 1, each part taking the same time"""
    f = min(.999999, max(0.0, f)) * (len(path) - 1)
    n = int(f)
    return between(path[n], path[n + 1], step(f - n, 0, 1))


class Picture:
    about = ""
    options = {}
    wide = False                     # True: in the middle of the screen, without a caption at the left
    anchor = (0, 0)
    listen = None                    # [from, to], s after the scene's beginning: nobody speaks ([listen] in the story): film.py sets it
    peak = None                      # s after the scene's beginning: the great moment of the film, if it is in this scene: film.py sets it
    heard, begins = Heard(), 0.0      # what the film sounds like (heard.py), and when the scene begins, s: film.py sets them
    fills, solo = False, 1.17        # does its world go on without an end? And how much larger is it when it is alone (places.py)
    least = {}                       # option: (least, greatest) length of a list

    def __init__(self, given, r):
        self.r = r
        for k, v in {**self.options, **given}.items():
            setattr(self, k, v)
        self.make(r)

    def make(self, r):
        pass

    @classmethod
    def wrong(cls, given):
        name = cls.__name__.lower()
        if not isinstance(given, dict):
            return ["'with' must be an object"]
        out = []
        for k, v in given.items():
            if k not in cls.options:
                out.append(f"{name} has no option '{k}'; it has: {', '.join(cls.options) or 'none'}")
                continue
            d = cls.options[k]
            if isinstance(d, bool) or isinstance(d, (int, float)):
                ok = isinstance(v, bool) if isinstance(d, bool) else isinstance(v, (int, float)) and not isinstance(v, bool)
            elif isinstance(d, str):
                ok = isinstance(v, str) and len(v) <= 60
            else:
                kind = (int, float) if isinstance(d[0], (int, float)) else str
                ok = isinstance(v, list) and all(isinstance(x, kind) and not isinstance(x, bool) for x in v)
                a, b = cls.least.get(k, (1, 12))
                if ok and not a <= len(v) <= b:
                    out.append(f"{name}: '{k}' has {len(v)} items; {a} to {b} fit")
            if not ok:
                out.append(f"{name}: '{k}' must be like {d!r}")
        both = {**cls.options, **given}
        for a, b in cls.pairs:
            if not out and len(both[a]) != len(both[b]):
                out.append(f"{name}: '{a}' and '{b}' must have as many items as each other")
        return out

    pairs = ()

    part = "all"                     # or "rest" (all but the thing that the scene before was folded to, landing.py), or "thing" (only that)

    @classmethod
    def stands(cls, given):
        """The folds of origami.py for which this picture contains the real thing"""
        return set()

    def thing_at(self, fold, t):
        """Where it is, t s after the scene began: x, y, its longer side, and the height at which it stands or swims (None: it floats free)"""
        return None

    def draw(self, v, t, u):
        raise NotImplementedError


class Globe(Picture):
    """A turning ball of points with lights that travel between them"""
    about = "the whole subject at once, the world, a beginning"

    def make(self, r):
        n = 260
        self.points = []
        for i in range(n):
            y = 1 - 2 * (i + .5) / n
            a, q = i * 2.39996, math.sqrt(1 - y * y)
            self.points.append((q * math.cos(a), y, q * math.sin(a)))
        near = lambda i: sorted(range(n), key=lambda j: sum((a - b) ** 2 for a, b in zip(self.points[i], self.points[j])))[1:4]
        self.links = sorted({(min(i, j), max(i, j)) for i in range(n) for j in near(i)})
        self.trips = [(r.below(n), r.below(n), r.uniform(0, 9), r.uniform(1.8, 3.4)) for _ in range(26)]
        self.anchor = (0, 0)

    def turned(self, q, t):
        a = .16 * t
        x, z = q[0] * math.cos(a) + q[2] * math.sin(a), -q[0] * math.sin(a) + q[2] * math.cos(a)
        y, z = q[1] * .94 - z * .34, q[1] * .34 + z * .94
        return 135 * x, 135 * y, z

    def draw(self, v, t, u):
        q = [self.turned(p, t) for p in self.points]
        for front in (False, True):
            v.lines([(q[i][:2], q[j][:2]) for i, j in self.links if (q[i][2] + q[j][2] > 0) == front], .6, "main" if front else "steel", .55 if front else .22)
            v.dots([p[:2] for p in q if (p[2] > 0) == front], 1.5 if front else 1.0, "light" if front else "steel", .9 if front else .5)
        for i, j, phase, long in self.trips:
            n, f = divmod((t + phase) / long, 1)
            a, b = self.points[(i + 37 * int(n)) % 260], self.points[(j + 91 * int(n)) % 260]

            def where(s, a=a, b=b, base=n * long - phase, long=long):
                g = step((s - base) / long, .1, .9)
                m = [x + (y - x) * g for x, y in zip(a, b)]
                size = math.sqrt(sum(x * x for x in m)) or 1e-6
                lift = 1 + .22 * math.sin(math.pi * g)
                return self.turned([x / max(size, .15) * lift for x in m], s)
            x, y, z = where(t)
            v.trail(lambda s: where(s)[:2], t, math.sin(math.pi * f) * (1 if z > 0 else .3), .7, length=.4, n=8)


class Cloud(Picture):
    """A cloud of known points; a light moves easily inside it, then goes out into the dark"""
    about = "the familiar against the unknown, data, a crowd, leaving what is known"
    options = dict(inside="the familiar", outside="")

    def make(self, r):
        g = lambda: sum(r.uniform(-1, 1) for _ in range(5)) / 5 ** .5 * 1.7
        self.points = []
        while len(self.points) < 460:
            a = r.uniform() < .6
            x, y = ((-78 + 31 * g(), 26 + 34 * g()) if a else (-22 + 27 * g(), 66 + 22 * g()))
            if -180 < x < 40 and -100 < y < 140:
                self.points.append((x, y))
        self.far = [(r.uniform(20, 185), r.uniform(-145, 60)) for _ in range(26)]
        here, self.walk = self.points[0], []
        left = list(self.points)
        for _ in range(13):          # to a near point, but not the nearest
            left.sort(key=lambda p: abs(math.dist(p, here) - 34))
            here = left.pop(0)
            self.walk.append(here)
        edge = (28, 18)
        self.out = [self.walk[-1], (-20, 34), edge, (62, -14), (88, -2), (104, -46), (92, -78), (128, -92), (118, -120), (150, -112)]
        self.anchor = self.walk[0]
        self.seed = r.uniform(0, 9)
        self.edge = []
        for k in range(72):
            a = TAU * k / 72
            dx, dy = math.cos(a), math.sin(a)
            q = sorted((x + 58) * dx + (y - 42) * dy for x, y in self.points)[int(.955 * len(self.points))]
            self.edge.append((-58 + dx * q * 1.04, 42 + dy * q * 1.04))
        self.edge = [tuple(sum(self.edge[(k + d) % 72][i] for d in range(-3, 4)) / 7 for i in (0, 1)) for k in range(72)]

    def draw(self, v, t, u):
        leave = .50
        v.path(self.edge, .9, "main", .75, closed=True, fill="main", fill_a=.10)
        lit = [], []
        head = self.where(t, u)
        for i, (x, y) in enumerate(self.points):
            x, y = x + 1.6 * math.sin(.7 * t + i), y + 1.6 * math.cos(.6 * t + 2.3 * i)
            lit[math.dist((x, y), head) < 26].append((x, y))
        v.dots(lit[0], 1.5, v.pal.mix("main", "light", .45), .85)
        v.dots(lit[1], 2.1, "light")
        out = step(u, leave, leave + .12)
        for i, (x, y) in enumerate(self.far):
            v.path([(x + 3 * math.cos(k * TAU / 12), y + 3 * math.sin(k * TAU / 12)) for k in range(12)], .6, "steel", (.25 + .5 * out) * (.6 + .4 * math.sin(t + i)), closed=True)
        u0 = min(1, max(0, (u - leave) / .42))
        if u0 > 0:                   # the way it came, breaking up
            line = [self.wander(u0 * k / 40, t) for k in range(41)]
            v.lines([(line[k], line[k + 1]) for k in range(0, 40, 2)], 1, "accent", .6)
        shake = 1 if u0 <= 0 else max(.12, 1 - .75 * u0 + .5 * u0 * pink(6 * t, self.seed))
        speed = .5
        v.trail(lambda s: self.where(s, u + (s - t) * .02), t, shake, 1.2, length=speed)
        v.words(-58, 143, self.inside, 9.5, "silver", window(u, .06, .12, .9, .97), align=.5, halo=True)
        v.words(110, 40, self.outside, 9.5, "silver", window(u, leave + .05, leave + .15, .92, .98), align=.5, halo=True)

    def wander(self, f, t):
        x, y = along(self.out, f)
        return x + 5 * f * pink(1.3 * t, 1), y + 5 * f * pink(1.3 * t, 2)

    def where(self, t, u):
        if u < .5:
            return along(self.walk, u / .5)
        return self.wander(min(1, (u - .5) / .42), t)


class Tree(Picture):
    """A tree of choices that grows; a light climbs it, takes a wrong turn, and what stands on that turn withers"""
    about = "decisions, plans, search, causes and consequences, evolution, descent"
    options = dict(wrong_turn=True, root="", good="", bad="")
    anchor = (0, 140)

    def make(self, r):
        self.nodes, self.parent, level = [(0, 140)], [None], [0]
        self.levels = [[0]]
        for d in range(1, 7):
            level2 = []
            for n in level:
                x, y = self.nodes[n]
                for side in (-1, 1):
                    dx = side * 176 / 2 ** d * (.92 if d > 1 else 1) + r.uniform(-1, 1) * 14 / d
                    self.nodes.append((x + dx, 140 - 46.5 * d + r.uniform(-5, 5)))
                    self.parent.append(n)
                    level2.append(len(self.nodes) - 1)
            level = level2
            self.levels.append(level)
        self.depth = [0] * len(self.nodes)
        for d, some in enumerate(self.levels):
            for n in some:
                self.depth[n] = d
        kids = lambda n: [m for m, p in enumerate(self.parent) if p == n]

        def climb(n, sides):
            out = [n]
            for s in sides:
                n = kids(n)[s]
                out.append(n)
            return out
        self.bad_way = climb(0, [1, 0, 1, 1, 0, 1])
        self.good_way = climb(0, [0, 1, 1, 0, 1, 0])
        self.ruined = set()
        for n, p in enumerate(self.parent):
            if n == self.bad_way[1] or p in self.ruined:
                self.ruined.add(n)
        self.fall = [r.uniform(0, 1) for _ in self.nodes]

    def draw(self, v, t, u):
        grown = 6.5 * step(u, -.12, .16)
        climb = min(1, max(0, (u - .12) / .34))
        ruin = step(u, .50, .78) if self.wrong_turn else 0
        kinds = {}
        for n in range(1, len(self.nodes)):
            d = self.depth[n]
            g = min(1, max(0, grown - d + 1))
            if g <= 0:
                continue
            p, q = self.nodes[self.parent[n]], self.nodes[n]
            sway = 1.2 * d * math.sin(.5 * t + p[0] * .02)
            p, q = (p[0] + sway * .8, p[1]), (q[0] + sway, q[1])
            f = 0.0
            if n in self.ruined:     # withers from the top down, and the leaves fall
                f = min(1, max(0, 1.8 * ruin - .8 * self.fall[n] * (7 - d) / 6)) if ruin else 0
                if d >= 4:
                    q = (q[0] + 5 * f * math.sin(3 * t + n), q[1] + 60 * f * f * self.fall[n])
            kinds.setdefault((d, round(f * 4)), []).append((p, between(p, q, g)))
        for (d, f), some in sorted(kinds.items()):
            v.lines(some, 2.6 - .32 * d, v.pal.mix("main", "steel", f / 4), (.95 - .07 * d) * (1 - .6 * f / 4))
            if d == 6:
                v.dots([q for _, q in some], 1.7, v.pal.mix("light", "steel", f / 4), 1 - .6 * f / 4)
        way = [self.nodes[n] for n in (self.bad_way if self.wrong_turn else self.good_way)]
        if climb > 0:
            v.path([along(way, climb * k / 60) for k in range(61)], 1.6, "accent", .9 * (1 - .75 * ruin))
            v.trail(lambda s: along(way, climb + (s - t) * .03), t, (1 - ruin) * step(climb, 0, .05), 1.1)
        if self.wrong_turn:
            again = min(1, max(0, (u - .68) / .24))
            if again > 0:
                way = [self.nodes[n] for n in self.good_way]
                v.path([along(way, again * k / 60) for k in range(61)], 1.6, "light", .95)
                v.trail(lambda s: along(way, again + (s - t) * .03), t, 1, 1, "light")
            v.glow(*self.nodes[self.bad_way[1]], 24, .8 * window(u, .46, .52, .66, .74) * (.7 + .3 * math.sin(6 * t)))
            v.words(self.nodes[self.bad_way[1]][0] + 14, self.nodes[self.bad_way[1]][1] + 12, self.bad, 9.5, "accent", window(u, .47, .53, .92, .98), halo=True)
            v.words(self.nodes[self.good_way[1]][0] - 14, self.nodes[self.good_way[1]][1] + 12, self.good, 9.5, "light", window(u, .74, .80, .92, .98), align=1, halo=True)
        v.words(0, 152, self.root, 9.5, "silver", window(u, .06, .12, .92, .98), align=.5)


class Arm(Picture):
    """A word, the thing that it means, and a robot arm that has to touch the thing"""
    about = "words and reality, robots, craft, touching, trying with the hands"
    options = dict(word="cup")
    anchor = (68, -96)

    def draw(self, v, t, u):
        v.lines([((-185, 122), (185, 122))], 1.4, "steel")
        v.lines([((x, 122), (x - 7, 131)) for x in range(-176, 190, 12)], .7, "steel", .5)
        near = step(u, .10, .42)
        touch = step(u, .42, .46) * (1 - step(u, .94, 1))
        push = touch * (.6 * math.exp(-max(0, u - .45) * 14) * math.cos(max(0, u - .45) * 90) + .05 * pink(2 * t, 3))
        tilt = .42 * push
        # the thing: a cup, standing on (x, 122), tilting around its foot
        x0, hinge = 68, 92
        ca, sa = math.cos(tilt), math.sin(tilt)

        def cup(x, y):
            x, y = x - hinge + x0, y - 122
            return hinge + x * ca - y * sa, 122 + x * sa + y * ca
        side = [(-24, 0), (-29, -56), (29, -56), (24, 0)]
        v.path([cup(x, 122 + y) for x, y in side], 1.6, "light", .95, closed=True, fill=v.pal.mix("background", "main", .55))
        v.path([cup(29 + 13 * math.sin(k * math.pi / 14), 122 - 46 + 32 * k / 14) for k in range(15)], 3, "light", .95)
        level = [cup(-27 + 54 * k / 16, 122 - 42) for k in range(17)]
        mean = sum(y for _, y in level) / 17
        v.path([(x, mean + .9 * math.sin(x * .3 + 5 * t) * (.4 + 3 * abs(push))) for x, _ in level], 1.2, "accent", .8)
        # the arm
        shoulder, a, b = (-128, 104), 122, 108
        wait = (-62 + 14 * pink(t, 1), -28 + 14 * pink(t, 2))
        grip = cup(-28, 122 - 34)
        hand = between(wait, (grip[0] - 7, grip[1]), near)
        hand = hand[0] + 5 * (near * (1 - touch)) * pink(4 * t, 5), hand[1] + 7 * (near * (1 - touch)) * pink(4 * t, 6)
        dx, dy = hand[0] - shoulder[0], hand[1] - shoulder[1]
        d = min(a + b - .5, math.hypot(dx, dy))
        base = math.atan2(dy, dx)
        bend = math.acos((a * a + d * d - b * b) / (2 * a * d))
        elbow = shoulder[0] + a * math.cos(base - bend), shoulder[1] + a * math.sin(base - bend)
        v.path([(-150, 122), (-150, 112), (-106, 112), (-106, 122)], 1.2, "steel", closed=True, fill="field")
        for p, q, w in ((shoulder, elbow, 15), (elbow, hand, 11)):
            v.path([p, q], w + 2.4, "light", .9, cap=True)
            v.path([p, q], w, v.pal.mix("background", "main", .8), cap=True)
        for p, r in ((shoulder, 5), (elbow, 4)):
            v.dot(*p, r, "light")
        aim = math.atan2(hand[1] - elbow[1], hand[0] - elbow[0])
        for s in (-1, 1):            # two fingers
            k = hand[0] + 7 * math.cos(aim + 1.2 * s), hand[1] + 7 * math.sin(aim + 1.2 * s)
            v.path([hand, k, (k[0] + 9 * math.cos(aim * .3), k[1] + 9 * math.sin(aim * .3))], 3, "light", cap=True)
        # what the fingers feel, going up the arm
        if touch > 0:
            v.glow(*grip, 26, touch * (.55 + .35 * math.sin(7 * t)))
            for k in range(4):
                f = (t * .55 + k / 4) % 1
                q = between(hand, elbow, 2 * f) if f < .5 else between(elbow, shoulder, 2 * f - 1)
                v.spark(*q, touch * math.sin(math.pi * f), .7)
        # the word, and its thread to the thing
        w = window(u, .04, .12, .97, 1.02)
        v.words(68, -92, "“" + self.word + "”", 30, "text", w, bold=True, align=.5, most=200)
        reach = step(u, .14, .34)
        ends = [between((68, -78), cup(0, 60), reach * k / 24) for k in range(25)]
        ends = [(x + 7 * math.sin(y * .06 + t) * (1 - touch), y) for x, y in ends]
        v.lines([(ends[k], ends[k + 1]) for k in range(0, 24, 1 if touch > .5 else 2)], 1.1, "accent", .75 * w)


class Few(Picture):
    """A handful of large lights beside an ocean of small ones that has to be filled"""
    about = "little against much, a handful and an ocean, efficiency"
    options = dict(few=5, few_label="a person", many_label="a machine")
    anchor = (-134, 0)

    def make(self, r):
        self.few = int(min(9, max(1, self.few)))
        self.sea = [(-44 + 5.1 * i + r.uniform(-1, 1), -128 + 5.1 * j + r.uniform(-1, 1), r.uniform()) for i in range(45) for j in range(50)]
        self.fast = [(r.uniform(-44, 185), r.uniform(-128, 122), r.uniform()) for _ in range(40)]

    def draw(self, v, t, u):
        done = step(u, .22, .27)
        places = [(-134 + 27 * math.sin(TAU * k / self.few), -27 * math.cos(TAU * k / self.few)) for k in range(self.few)]
        for k, (x, y) in enumerate(places):
            on = step(u, .04 + .15 * k / self.few, .07 + .15 * k / self.few)
            v.dot(x, y, 5, v.pal.mix("field", "light", on))
            v.glow(x, y, 20, on * (.45 + .1 * math.sin(2 * t + k)), "light")
        turn = [(-134 + 47 * math.sin(TAU * k / 60 * done), -47 * math.cos(TAU * k / 60 * done)) for k in range(61)]
        v.path(turn, 1.8, "accent", done)
        v.tick(12 * done, *turn[-1], "wood")             # (as the hours of a dial)
        v.glow(-134, 0, 60, .35 * done)
        fill = step(u, .30, 1.15) * 1.0
        rest, wet, edge = [], [], []
        for x, y, q in self.sea:
            f = (122 - y) / 250 + .05 * math.sin(x * .045 + 1.1 * t) + .03 * math.sin(x * .11 - 1.7 * t) + .05 * (q - .5)
            (edge if abs(f - fill) < .018 else wet if f < fill else rest).append((x, y))
        v.dots(rest, .9, "steel", .55)
        v.dots(wet, 1.25, v.pal.mix("main", "light", .35))
        v.dots(edge, 1.7, "light")
        top = 122 - 250 * fill
        for x, y, q in self.fast:    # examples raining in
            f = (t * (.5 + .4 * q) + 7 * q) % 1
            yy = -140 + (top + 140) * f
            v.glow(x, yy, 5.5, .75 * step(u, .26, .34) * math.sin(math.pi * f))
        v.words(-134, 76, self.few_label, 11, "text", step(u, .05, .1), align=.5, most=100)
        v.words(70, 143, self.many_label, 11, "text", step(u, .28, .34), align=.5, most=200)


class Overwrite(Picture):
    """A wall of memory cells with a pattern; a new pattern is written over it, cell by cell"""
    about = "forgetting, replacing, change, erosion, conquest"
    options = dict(old="what it knew", new="what is new")
    anchor = (-91, -28)

    def make(self, r):
        self.cells = []
        for i in range(26):
            for j in range(20):
                x, y = -182 + 14 * i, -140 + 14 * j
                old = .5 + .5 * math.cos(math.hypot(x + 84, y + 21) * .105)
                new = .5 + .5 * math.sin((x - y) * .075)
                order = .5 + .30 * math.sin(x * .021 + 1.0) * math.cos(y * .027) + .18 * (x / 182) + .16 * r.uniform(-1, 1)
                self.cells.append((x, y, old, new, 1 - min(1, max(0, order))))

    def draw(self, v, t, u):
        go = -.05 + 1.12 * step(u, .20, .95)
        kinds = {}
        fresh = []
        for n, (x, y, old, new, order) in enumerate(self.cells):
            since = go - order
            if since < 0:
                k = ("old", round(5 * old * (.88 + .12 * math.sin(1.3 * t + n * 2.4))))
            else:
                k = ("new", round(5 * new))
                if since < .035:
                    fresh.append((x + 6, y + 6, 1 - since / .035))
            kinds.setdefault(k, []).append((x, y, 12, 12))
        for (kind, k), some in sorted(kinds.items()):
            v.rects(some, v.pal.mix("field", v.pal.mix("main", "light", .25) if kind == "old" else v.pal.mix("light", "text", .1), k / 5), 1 if kind == "old" else .8)
        for x, y, a in fresh:
            v.glow(x, y, 15, .85 * a)
            v.rects([(x - 6, y - 6, 12, 12)], "accent", a)
        v.words(0, 153, self.old, 10, "silver", window(u, .03, .08, .30, .38), align=.5)
        v.words(0, 153, self.new, 10, "accent", window(u, .42, .50, .92, .98), align=.5)


class Spiral(Picture):
    """A long past on a spiral that moves inward and fades; a bright window at its outer end; now and then something old is called back"""
    about = "memory, time, history, attention, a long record"
    options = dict(now="now", past="long ago")
    anchor = (0, 0)

    def make(self, r):
        self.items = [(r.uniform(), r.uniform(.6, 1.5)) for _ in range(520)]
        self.kept = [k for k in range(520) if k % 26 == 7]

    def place(self, f):
        """f: age, 0 now .. 1 oldest"""
        r = 146 * (1 - f) ** .62 + 5
        a = -.9 + TAU * 4.6 * f ** .9
        return r * math.cos(a), r * math.sin(a)

    def age(self, k, t):
        return (k + 5 * t) % 520 / 520

    def draw(self, v, t, u):
        some = {}
        for k, (q, size) in enumerate(self.items):
            f = self.age(k, t)
            inside = f < .16
            if not inside and k not in self.kept and q < 1.1 * f ** .5 * step(u, .15, .8):       # let go
                size *= .5
                shade = 0
            else:
                shade = 4 if inside else max(1, round(3 * (1 - f)))
            some.setdefault((shade, round(2 * size) / 2), []).append(self.place(f))
        for (shade, size), points in sorted(some.items()):
            v.dots(points, 1.7 * size, v.pal.mix("steel", "main", shade / 3) if shade < 4 else "light", (.35, .6, .8, .95, 1)[shade])
        v.path([self.place(.16 * k / 40) for k in range(41)], 13, "accent", .16, cap=True)
        ends = [self.place(f) for f in (0, .16)]
        for x, y in ends:
            r = math.hypot(x, y)
            v.lines([((x * (1 - 9 / r), y * (1 - 9 / r)), (x * (1 + 9 / r), y * (1 + 9 / r)))], 1.6, "accent")
        for n, k in enumerate(self.kept):
            f = self.age(k, t)
            x, y = self.place(f)
            v.glow(x, y, 11, .5 * step(f, .16, .2) * step(u, .2, .4), "light")
            m, g = divmod(t / 3.2 + n * .377, 1)
            if (int(m) + n) % 4 or f < .2 or u < .25:
                continue

            def where(s, p=(x, y), n=n):      # back into the window
                h = step(s / 3.2 + n * .377 - m, .1, .7)
                q = self.place(.03 + .1 * (n * .618 % 1))
                bx, by = between(p, q, h)
                return bx * (1 + .35 * math.sin(math.pi * h)), by * (1 + .2 * math.sin(math.pi * h))
            v.trail(where, t, window(g, .02, .12, .7, .9), .9, length=.45)
        v.words(ends[0][0] + 12, ends[0][1] + 2, self.now, 10, "accent", window(u, .05, .1, .92, .98), halo=True)
        v.words(0, 3, self.past, 9, "silver", window(u, .05, .1, .92, .98), align=.5, halo=True)


class Odds(Picture):
    """A sentence, the words that could come next, and how likely each is"""
    about = "guessing, probability, choices between words or answers, uncertainty"
    options = dict(start="The capital of Australia is", words=["Sydney", "Canberra", "Melbourne", "Perth"], weights=[.9, .72, .3, .1], truth=1, quiet="I do not know")
    least = dict(words=(2, 5), weights=(2, 5))
    pairs = (("words", "weights"),)
    anchor = (150, -112)

    def draw(self, v, t, u):
        a = step(u, -.02, .06)
        v.words(-182, -108, self.start + " …", 17, "text", a, bold=True, most=345)
        rows = list(zip(self.words, self.weights)) + ([(self.quiet, .035)] if self.quiet else [])
        gap = 216 / len(rows)
        calm = step(u, .12, .40)
        ask = step(u, .62, .72) if self.quiet else 0
        best = max(range(len(self.words)), key=lambda k: self.weights[k])
        for k, (word, weight) in enumerate(rows):
            y = -72 + gap * (k + .5)
            on = step(u, .04 + .03 * k, .10 + .03 * k)
            last = self.quiet and k == len(rows) - 1
            w = weight * (1 + .16 * pink(1.5 * t, k)) if last else max(.03, min(1, calm * weight * (1 + .035 * pink(1.2 * t, k)) + (1 - calm) * (.45 + .5 * pink(3 * t, k + 9))))
            hot = k == best
            shade = v.pal.mix("main", "light", .2 if not hot else .2 + .8 * calm)
            dim = 1 - .55 * ask * (not last)
            v.rects([(-72, y - 9, 254, 18)], "field", .7 * on * dim)
            v.rects([(-72, y - 9, 254 * w * on, 18)], shade if not last else "accent", on * dim)
            v.glow(-72 + 254 * w * on, y, 17, on * dim * (.35 + .5 * hot * calm + .4 * bool(last) * ask))
            v.words(-82, y + 4, word, 12, "accent" if last and ask > .5 else "text", on * (dim if not last else .55 + .45 * ask), bold=hot or bool(last and ask > .5), align=1, most=102)
            if k == int(self.truth) and not last:
                v.words(178, y + 3.5, "true", 9, "text", step(u, .44, .50) * dim, align=1, halo=True)
        if ask > 0:
            y = -72 + gap * (len(rows) - .5)
            v.path([(-188, y - 15), (186, y - 15), (186, y + 15), (-188, y + 15)], 1.4, "accent", ask, closed=True)


class Network(Picture):
    """Layers of nodes, all connected, with signals running through; on request one circuit lights up while the rest goes dark"""
    about = "artificial or living networks, a black box, hidden causes, organizations"
    options = dict(trace=True, label="one circuit")
    anchor = (-168, 0)

    def make(self, r):
        self.nodes = [[(-168 + 56 * i, -128 + 32 * j + 5 * math.sin(i * 1.7 + j)) for j in range(9)] for i in range(7)]
        self.anchor = self.nodes[0][4]
        self.runs = [([r.below(9) for _ in range(7)], r.uniform(0, 9), r.uniform(1.4, 2.8)) for _ in range(34)]
        self.circuit = [[(i, a, b) for a in s for b in e] for i, (s, e) in enumerate(zip(((1, 6), (2, 5), (4,), (3, 6), (5,), (2, 5)), ((2, 5), (4,), (3, 6), (5,), (2, 5), (4,))))]

    def draw(self, v, t, u):
        trace = window(u, .42, .56, .92, 1.02) if self.trace else 0
        v.lines([(p, q) for a, b in zip(self.nodes, self.nodes[1:]) for p in a for q in b], .5, "steel", .34 * (1 - .6 * trace))
        for way, phase, long in self.runs:
            n, f = divmod((t + phase) / long, 1)
            shift = int(n) * 5

            def where(s, way=way, base=n * long - phase, long=long, shift=shift):
                return along([self.nodes[i][(w + shift * (i + 1)) % 9] for i, w in enumerate(way)], (s - base) / long)
            v.trail(where, t, (.9 - .75 * trace) * window(f, 0, .06, .94, 1), .7, length=.28, n=6)
        for i, some in enumerate(self.nodes):
            v.dots(some, 4.6, v.pal.mix("background", "main", .9 - .55 * trace))
            v.dots(some, 2.4, v.pal.mix("main", "light", .5 + .3 * math.sin(2 * t - i)), 1 - .75 * trace)
        if trace > 0:
            go = 6.4 * step(u, .44, .74)
            for i, some in enumerate(self.circuit):
                g = min(1, max(0, go - i))
                for _, a, b in some:
                    if g > 0:
                        p, q = self.nodes[i][a], self.nodes[i + 1][b]
                        v.lines([(p, between(p, q, g))], 2, "light")
                        v.dot(*p, 5, "light")
                        v.glow(*p, 20, .45, "light")
                        h = (t * .9 + i * .3) % 1
                        if g == 1:
                            v.spark(*between(p, q, h), math.sin(math.pi * h), .8)
            v.words(0, 152, self.label, 10, "light", step(u, .60, .66) * trace, align=.5)


class Race(Picture):
    """Curves that rise quickly to a ceiling, one after another, and one that rises slowly below them"""
    about = "growth, progress, saturation, two things that develop at different speeds"
    options = dict(fast=["benchmark 1", "benchmark 2", "benchmark 3"], slow="the real world", ceiling="100 %", gap="the gap")
    least = dict(fast=(1, 4))
    anchor = (-172, 112)

    def draw(self, v, t, u):
        x0, x1, y0, y1 = -172, 118, 112, -108
        now = step(u, .02, .80)
        v.lines([((x0, y0), (185, y0)), ((x0, y0), (x0, -136))], 1.1, "steel")
        v.lines([((x, y1), (x + 5, y1)) for x in range(x0, 185, 10)], 1, "silver", .7)
        v.words(185, y1 - 7, self.ceiling, 9.5, "silver", step(u, .04, .1), align=1)
        n = len(self.fast)

        def high(k, f):
            s = 1 / (1 + math.exp(-(f - (.16 + .62 * k / n)) * 26))
            return y0 + (y1 - y0) * (.97 * s + .02) + 1.2 * pink(20 * f, k)

        def low(f):
            return y0 + (y1 - y0) * (.05 + .30 * f ** 1.2) + 2.2 * pink(14 * f, 7)
        for k in range(n):
            a, b = .62 * k / n, now
            if b <= a:
                continue
            line = [(x0 + (x1 - x0) * f, high(k, f)) for f in (a + (b - a) * i / 80 for i in range(81))]
            v.path(line, 2, v.pal.mix("main", "light", (k + 1) / n), .95)
            full = step(line[-1][1], y1 + 40, y1 + 8)
            v.spark(*line[-1], 1 - .7 * full, .9, "light")
            x = x0 + (x1 - x0) * (.16 + .62 * k / n)
            v.words(x + 6, y1 - 7, self.fast[k], 9, "light", step(b, .62 * k / n + .18, .62 * k / n + .26), align=.35, most=(x1 - x0) * .62 / n - 5)
        line = [(x0 + (x1 - x0) * now * i / 80, low(now * i / 80)) for i in range(81)]
        v.path(line, 2.6, "accent")
        v.spark(*line[-1], 1, 1.2)
        v.words(line[-1][0] - 6, line[-1][1] + 30, self.slow, 10.5, "accent", step(u, .2, .28), align=1, halo=True)
        g = step(u, .78, .88)
        if g > 0:
            x, top, foot = x1 + 16, y1 + 5, low(1) - 3
            mid = (top + foot) / 2
            v.lines([((x, mid), (x, mid + (top - mid) * g)), ((x, mid), (x, mid + (foot - mid) * g)), ((x - 5, mid + (top - mid) * g), (x + 5, mid + (top - mid) * g)),
                     ((x - 5, mid + (foot - mid) * g), (x + 5, mid + (foot - mid) * g))], 1.3, "text")
            v.words(x + 8, mid + 4, self.gap, 11, "text", g, bold=True, most=60)


class Generations(Picture):
    """Hills of a distribution, each generation narrower than the one before; the rare things at the sides go out first"""
    about = "loss of variety, inheritance, copies of copies, convergence"
    options = dict(first="people", later="copies of copies")
    anchor = (0, 118)

    def make(self, r):
        self.rare = [(side * r.uniform(62, 168), r.uniform(0, 1)) for side in (-1, 1) for _ in range(13)]

    def draw(self, v, t, u):
        count, seen = 8, -.3 + 8.6 * step(u, .0, .84)
        for g in reversed(range(count)):
            on = min(1, max(0, seen - g))
            if on <= 0:
                continue
            on = step(on, 0, 1)
            base, wide = 128 - 27 * g, 66 * .72 ** g
            side = .5 * .45 ** g

            def hill(x):
                x += 2 * pink(.4 * t, g)
                y = math.exp(-.5 * (x / wide) ** 2) * (1 + .13 * math.sin(x * .11 + 2) * .8 ** g)
                y += side * (math.exp(-.5 * ((x + 112) / 17) ** 2) + .8 * math.exp(-.5 * ((x - 122) / 15) ** 2) + .5 * math.exp(-.5 * ((x - 76) / 10) ** 2))
                return base - on * (34 + 6.5 * g) * y
            line = [(x, hill(x)) for x in range(-184, 185, 4)]
            v.path(line + [(184, base + 1), (-184, base + 1)], 0, "main", closed=True, fill=v.pal.mix("background", "main", .30 + .06 * g), fill_a=.93 * on)
            v.path(line, 1.6, v.pal.mix("light", "accent", g / (count - 1)), on)
            for x, q in self.rare:   # each of them lives for some generations
                last = .4 + 2.8 * q
                if g <= last:
                    a = on * (1 if g + 1 <= last else .25 + .75 * (1 - min(1, max(0, seen - g - 1))))
                    v.spark(x * .97 ** g, hill(x * .97 ** g) - 3, a * (.75 + .25 * math.sin(3 * t + 9 * q)), .7)
        v.tick(max(0.0, seen + .5), 0, 0, "level", height=max(0.0, seen) / count)
        v.words(0, 145, self.first, 10, "light", window(u, .03, .1, .92, .98), align=.5, most=300)
        v.words(184, 128 - 27 * (count - 1) - 9, self.later, 10, "accent", window(u, .62, .72, .92, .98), align=1, most=150)


class Square(Picture):
    """A side that doubles, and the square on it that becomes four times as large"""
    about = "costs that grow faster than the use, areas, scaling, energy"
    options = dict(side="text", area="work")
    anchor = (-138, 124)

    def make(self, r):
        self.heat = [[r.uniform() ** 2.2 for _ in range(32)] for _ in range(32)]

    def draw(self, v, t, u):
        size, x0, y0 = 8.2, -142, 128
        at = 2 + 3 * step(u, .10, .24) * 1 / 3 + step(u, .34, .48) + step(u, .58, .74)
        n = 2 ** at
        kinds, hot = {}, []
        for i in range(32):
            for j in range(32):
                a = min(1, max(0, n - max(i, j)))
                if a <= 0:
                    continue
                new = max(i, j) >= 2 ** math.floor(at + .001) and at % 1 > .01
                q = self.heat[i][j] * (.65 + .35 * math.sin(2.1 * t + 7 * self.heat[j][i] * TAU)) + (.6 if i == j else 0)
                kinds.setdefault(5 if new else min(4, int(5 * q)), []).append((x0 + size * i, y0 - size * (j + 1), size - 1.2, size - 1.2))
                if q > .93 and i != j:
                    hot.append((x0 + size * (i + .5), y0 - size * (j + .5), q))
        for k, some in sorted(kinds.items()):
            v.rects(some, "accent" if k == 5 else v.pal.mix(v.pal.mix("field", "main", .35), "light", k / 4))
        for x, y, q in hot:
            v.glow(x, y, 13, .7 * (q - .85) * 4)
        side = size * n
        v.lines([((x0, y0 + 7), (x0 + side, y0 + 7))], 2.4, "accent")
        v.tick(n, x0 + side, y0 - side, "marimba", height=at / 5)
        v.tick(at, x0 + side, y0 - side, "level", height=at / 5)
        v.words(x0 + side / 2, y0 + 21, self.side, 10.5, "accent", step(u, .04, .1), align=.5)
        done = round(2 ** round(at) / 4)
        still = 1 - 2 * abs(at - round(at))
        v.words(x0 + side + 10, y0 - side / 2 - 4, f"× {done * done}" if done > 1 else "", 24, "text", still, bold=True, halo=True)
        v.words(x0 + side + 11, y0 - side / 2 + 11, self.area, 10.5, "silver", still * step(u, .04, .1), halo=True)


class Constellation(Picture):
    """All the subjects as stars with their names; at the great moment they connect"""
    about = "the end: everything together, connections, an overview (needs [climax] in this scene)"
    options = dict(items=["one", "two", "three", "four", "five"], groups=[5])
    least = dict(items=(3, 14), groups=(1, 6))
    wide = True

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and "groups" in given and sum(given["groups"]) != len(given.get("items", cls.options["items"])):
            out.append("constellation: the numbers in 'groups' must add up to the number of items")
        return out

    def make(self, r):
        n = len(self.items)
        groups = self.groups if sum(self.groups) == n else [n]
        free = .45                   # an empty place between groups, in steps
        part = TAU / (n + free * len(groups))
        a, self.stars, self.group = -math.pi / 2 - part * (groups[0] - 1) / 2, [], []
        for g, some in enumerate(groups):
            for _ in range(some):
                self.stars.append((142 * math.cos(a), 116 * math.sin(a)))
                self.group.append(g)
                a += part
            a += free * part
        self.links = [(i, j) for i in range(n) for j in range(i + 1, n)]
        self.links = [q for q in self.links if self.group[q[0]] == self.group[q[1]] or r.uniform() < .42]
        self.when = [r.uniform(0, 1.6) for _ in self.links]
        self.runs = [(r.below(len(self.links)), r.uniform(0, 5), r.uniform(1.2, 2.4)) for _ in range(30)]
        self.dust = [(math.sqrt(r.uniform()) * 1.0, r.uniform(0, TAU), r.uniform()) for _ in range(150)]

    def draw(self, v, t, u):
        n, after = len(self.items), v.after
        shock = max(0, after)
        for q, a, s in self.dust:
            q = q * (1 + .12 * step(shock, 0, 3))
            b = a + .015 * t
            wave = math.exp(-((q * 260 - 150 * shock) / 26) ** 2) if after > 0 else 0
            v.glow(260 * q * math.cos(b), 165 * q * math.sin(b), 3 + 5 * wave, .25 + .5 * wave + .15 * math.sin(t + 9 * s), "light")
        for (i, j), w in zip(self.links, self.when):
            g = step(after, w, w + .9)
            if g > 0:
                p, q = self.stars[i], self.stars[j]
                same = self.group[i] == self.group[j]
                bright = math.exp(-max(0, after - w - .5) / 2.5)
                v.lines([(p, between(p, q, g))], 1.5 if same else .9, v.pal.mix("light" if same else "main", "accent", .7 * bright), (.8 if same else .55) + .2 * bright)
                if g < 1:
                    v.spark(*between(p, q, g), 1, .8)
        if after > 1.5:
            for k, phase, long in self.runs:
                m, f = divmod((t + phase) / long, 1)
                i, j = self.links[(k + 7 * int(m)) % len(self.links)]
                v.spark(*between(self.stars[i], self.stars[j], step(f, 0, 1)), step(after, 1.5, 3) * math.sin(math.pi * f), .75)
        v.glow(0, 0, 230, .55 * math.exp(-shock / 1.6) * step(after, -.15, .1), "accent")
        for k, (x, y) in enumerate(self.stars):
            on = step(t, .3 + 3.6 * k / n, 1.1 + 3.6 * k / n)
            flash = math.exp(-((after - .3) / .5) ** 2) if after > -1 else 0
            v.glow(x, y, 21 + 14 * flash, on * (.55 + .12 * math.sin(1.7 * t + k) + .4 * flash), "accent" if after > 0 else "light")
            v.dot(x, y, 4, v.pal.mix("field", "light" if self.group[k] % 2 else v.pal.mix("light", "text", .6), on))
            align = 0 if x > 25 else 1 if x < -25 else .5
            dy = 3.5 if align != .5 else -11 if y < 0 else 18
            v.words(x + (11 if align == 0 else -11 if align == 1 else 0), y + dy, self.items[k], 10.5, "text", on, align=align, most=150, halo=True)


class Cycle(Picture):
    """Stages in a ring, and a light that goes around"""
    about = "something that repeats, stages, feedback, seasons, a process"
    options = dict(stages=["first", "second", "third", "fourth"])
    least = dict(stages=(2, 7))
    anchor = (0, -92)

    def draw(self, v, t, u):
        n, r = len(self.stages), 92
        place = lambda a: (r * math.sin(TAU * a), -r * math.cos(TAU * a))
        v.path([place(k / 120) for k in range(121)], 1.6, "steel", .9)
        go = t * .11
        v.tick(go * n, *place(go), "marimba", height=.35 + .3 * math.sin(TAU * go))
        for k, s in enumerate(self.stages):
            x, y = place(k / n)
            on = step(u, .03 + .25 * k / n, .10 + .25 * k / n)
            near = math.exp(-(((go - k / n + .5) % 1 - .5) / .045) ** 2)
            v.dot(x, y, 8 + 3 * near, v.pal.mix("main", "light", near), on)
            v.glow(x, y, 34, on * (.2 + .6 * near), "light")
            align = 0 if x > 20 else 1 if x < -20 else .5
            v.words(x + (17 if align == 0 else -17 if align == 1 else 0), y + (4 if align != .5 else -19 if y < 0 else 26), s, 11, v.pal.mix("silver", "text", near), on, align=align, most=80 if align != .5 else 180)
            m = (k + .5) / n
            p = place(m)
            a = TAU * m
            v.path([(p[0] + 5 * math.cos(a + d) * s_, p[1] + 5 * math.sin(a + d) * s_) for d, s_ in ((2.5, 1), (0, 1), (-2.5, 1))], 1.4, "silver", on)
        for k in range(1 + int(3 * v.energy)):
            v.trail(lambda s, k=k: place(s * .11 + k / (1 + int(3 * v.energy))), t, 1, 1.2, length=.9, n=18)


class Layers(Picture):
    """Plates above each other, each with its name; lights rise through them"""
    about = "levels, a structure, foundations, strata, abstraction"
    options = dict(layers=["ground", "middle", "top"])
    least = dict(layers=(2, 7))
    anchor = (-40, 110)

    def draw(self, v, t, u):
        n = len(self.layers)
        gap = min(62, 210 / max(1, n - 1))
        flat = lambda x, z, y: (-40 + x + .55 * z, y - .32 * z)
        v.tick(sum(step(u, .02 + .35 * k / n, .12 + .35 * k / n) for k in range(n)) + .4, -40, 0, "marimba", height=min(1, max(0, u / .45)))
        for k, s in enumerate(self.layers):
            on = step(u, .02 + .35 * k / n, .12 + .35 * k / n)
            y = 112 - gap * k - 30 * (1 - on)
            c = [flat(x, z, y) for x, z in ((-85, -60), (85, -60), (85, 60), (-85, 60))]
            v.path(c, 1.2, "light", on, closed=True, fill=v.pal.mix("background", "main", .35 + .4 * k / n), fill_a=.86 * on)
            v.lines([(flat(x, -60, y), flat(x, 60, y)) for x in range(-68, 85, 17)] + [(flat(-85, z, y), flat(85, z, y)) for z in range(-45, 60, 15)], .4, "light", .22 * on)
            v.lines([(flat(85, 0, y), (88, y))], .8, "silver", on)
            v.words(92, y + 4, s, 11, "text", on, most=93)
            for i in range(5):
                f = (t * .3 + .2 * i + .37 * k) % 1
                x, z = 70 * math.sin(2.4 * i + k), 45 * math.cos(3.1 * i + 2 * k)
                q = flat(x, z, y - f * gap)
                if k < n - 1:
                    v.spark(*q, on * math.sin(math.pi * f), .75)


class Bars(Picture):
    """Quantities with their names, as bars"""
    about = "a comparison of 2 to 6 real quantities; only with numbers that are in the source"
    options = dict(names=["one", "two"], values=[1.0, 2.0], unit="", highlight=1)
    least = dict(names=(2, 6), values=(2, 6))
    pairs = (("names", "values"),)
    anchor = (-70, -120)

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and min(given.get("values", [1])) < 0:
            out.append("bars: values must be 0 or more")
        return out

    def draw(self, v, t, u):
        n, most = len(self.names), max(self.values) or 1
        gap = min(56, 270 / n)
        for k, (s, x) in enumerate(zip(self.names, self.values)):
            y = (k - (n - 1) / 2) * gap
            g = step(u, .05 + .3 * k / n, .30 + .3 * k / n)
            hot = k == int(self.highlight)
            w = 196 * x / most * g
            v.rects([(-70, y - .28 * gap, w, .56 * gap)], "accent" if hot else "main")
            v.glow(-70 + w, y, 26, .5 * g + .3 * window(g, .02, .3, .7, 1), "accent" if hot else "light")
            v.words(-80, y + 4, s, 11.5, "text", step(g, 0, .3), align=1, most=104)
            v.words(-64 + w, y + 4, f"{x:g} {self.unit}".strip(), 11, "accent" if hot else "silver", step(g, .6, 1), bold=hot, most=58, halo=True)


class Events(Picture):
    """A line of time with events on it, reached by a light one after another"""
    about = "history, a sequence of 2 to 7 dated events, steps in order"
    options = dict(events=["then", "later", "now"], dates=["", "", ""])
    least = dict(events=(2, 7), dates=(2, 7))
    pairs = (("events", "dates"),)
    anchor = (-120, 135)

    def draw(self, v, t, u):
        n = len(self.events)
        top, foot = -128, 128
        go = step(u, .04, .86)
        v.lines([((-120, foot), (-120, top))], 1.2, "steel")
        v.lines([((-120, foot), (-120, foot + (top - foot) * go))], 2.4, "light")
        for k in range(n):
            f = (k + .5) / n
            y = foot + (top - foot) * f
            on = step(go, f - .04, f + .03)
            v.dot(-120, y, 5, v.pal.mix("field", "light", on))
            v.glow(-120, y, 30, on * (.25 + .6 * math.exp(-((go - f) / .05) ** 2)), "light")
            v.words(-134, y + 4, self.dates[k], 11, "accent", on, bold=True, align=1, most=52)
            v.words(-104, y + 4, self.events[k], 13, "text", on, most=285)
        v.trail(lambda s: (-120 + 2 * pink(s, 1), foot + (top - foot) * step(u + (s - t) * .03, .04, .86)), t, 1, 1.2)


class Waves(Picture):
    """A field of points moved by waves from two places"""
    about = "influence, sound, light, sea, moods, things that spread and interfere; calm"
    anchor = (-70, 20)

    def draw(self, v, t, u):
        kinds = {}
        for i in range(47):
            for j in range(38):
                x, y = -184 + 8 * i, -148 + 8 * j
                a, b = math.hypot(x + 70, y - 20), math.hypot(x - 90, y + 40)
                h = (math.sin(a * .11 - 2.0 * t) / (1 + a * .008) + step(u, .3, .5) * math.sin(b * .13 - 2.4 * t) / (1 + b * .008))
                kinds.setdefault(max(-2, min(4, round(2.4 * h))), []).append((x, y - 4 * h))
        for k, some in sorted(kinds.items()):
            v.dots(some, 1.0 + .28 * (k + 2), v.pal.mix(v.pal.mix("field", "main", .5), "light", (k + 2) / 6), .55 + .07 * (k + 2))
        v.spark(-70, 20, .8 + .2 * math.sin(2 * t), 1.6)
        v.spark(90, -40, step(u, .3, .4) * (.8 + .2 * math.sin(2.4 * t)), 1.6)


class Flow(Picture):
    """Streams from some places to others"""
    about = "trade, energy, migration, information, what goes in and what comes out"
    options = dict(sources=["in"], targets=["out", "loss"])
    least = dict(sources=(1, 5), targets=(1, 5))
    anchor = (-120, 0)

    def make(self, r):
        self.bits = [(r.below(len(self.sources)), r.below(len(self.targets)), r.uniform(), r.uniform(.12, .22), r.uniform(-1, 1)) for _ in range(150)]
        self.ys = [[(k - (len(s) - 1) / 2) * min(70, 250 / len(s)) for k in range(len(s))] for s in (self.sources, self.targets)]

    def draw(self, v, t, u):
        def way(i, j, f, off=0):
            y0, y1 = self.ys[0][i], self.ys[1][j]
            return -115 + 230 * f, y0 + (y1 - y0) * step(f, .15, .85) + off * (9 + 5 * math.sin(math.pi * f))
        for i in range(len(self.sources)):
            for j in range(len(self.targets)):
                v.path([way(i, j, k / 30) for k in range(31)], 20, "main", .22)
        for i, j, phase, speed, off in self.bits:
            f = (phase + t * speed * (.7 + .8 * v.energy)) % 1
            v.glow(*way(i, j, f, off), 6.5, .8 * window(f, 0, .08, .92, 1), "accent" if off > .55 else "light")
        for side, (names, x) in enumerate(((self.sources, -122), (self.targets, 122))):
            for s, y in zip(names, self.ys[side]):
                v.rects([(x - 4, y - 16, 8, 32)], "light")
                v.words(x + (10 if side else -10), y + 4, s, 11, "text", step(u, .02, .1), align=1 - side, most=56)


from drawings import Blueprint, Bubbles, Scales, Year  # noqa: E402,F401
from emojis import Emoji  # noqa: E402,F401
from crystals import Crystal, Machine  # noqa: E402,F401
from cells import Cell  # noqa: E402,F401
from collapse import Collapse  # noqa: E402,F401
from comb import Comb  # noqa: E402,F401
from fields import Field  # noqa: E402,F401
from games import Game  # noqa: E402,F401
from knots import Knot  # noqa: E402,F401
from molecules import Dna, Molecule  # noqa: E402,F401
from modern import Modern  # noqa: E402,F401
from morph import Morph  # noqa: E402,F401  (these need Picture)
from paper import Papercut  # noqa: E402,F401
from performers import Gathering, Performer  # noqa: E402,F401
from archipelago import Archipelago  # noqa: E402,F401
from chance import Chance  # noqa: E402,F401
from tales import Tale  # noqa: E402,F401
from absorbed import Absorbed  # noqa: E402,F401
from aquarium import Aquarium  # noqa: E402,F401
from naturalist import Naturalist  # noqa: E402,F401
from songbirds import Songbirds  # noqa: E402,F401
from interest import Interest  # noqa: E402,F401
from windmill import Windmill  # noqa: E402,F401
from tools import Tools  # noqa: E402,F401
from harvest import Harvest  # noqa: E402,F401
from hummingbird import Hummingbird  # noqa: E402,F401
from distributions import Distribution  # noqa: E402,F401
from neural_net import NeuralNet  # noqa: E402,F401
from shore import Shore  # noqa: E402,F401
from drylands import Dryland  # noqa: E402,F401
from relics import Relic  # noqa: E402,F401
from rooms import Room  # noqa: E402,F401
from remains import Remains  # noqa: E402,F401
from passage import Passage  # noqa: E402,F401
from ways import Ways  # noqa: E402,F401
from trials import Coconut, Honor  # noqa: E402,F401
from clocks import Clock  # noqa: E402,F401
from conflict import Conflict  # noqa: E402,F401
from justice import Justice  # noqa: E402,F401
from insects import Insects  # noqa: E402,F401
from foraging import Foraging  # noqa: E402,F401
from rally import Rally  # noqa: E402,F401
from dominoes import Dominoes  # noqa: E402,F401
from puzzle import Puzzle  # noqa: E402,F401
from origami import Origami  # noqa: E402,F401
from symbolic import Symbol  # noqa: E402,F401
from photos import Photo  # noqa: E402,F401
from polarity import Polarity  # noqa: E402,F401
from seasons import Season  # noqa: E402,F401
from sounds import Sound  # noqa: E402,F401
from weather import Garden  # noqa: E402,F401
from work import Gesture, Work  # noqa: E402,F401
from world import Earth, Flags, Map, Sky  # noqa: E402,F401

PICTURES = {k.__name__.lower(): k for k in list(globals().values()) if isinstance(k, type) and issubclass(k, Picture) and k is not Picture}




def catalogue():
    """For the model that writes a story"""
    out = []
    for name, k in PICTURES.items():
        limits = "".join(f"; {o}: {a} to {b} items" for o, (a, b) in k.least.items())
        out.append(f"- {name}: {' '.join(k.__doc__.split())}. Good for: {k.about}. Options: {k.options or 'none'}{limits}")
    return "\n".join(out)
