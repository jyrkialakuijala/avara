"""The picture "work": tools at work, and progress that is made step by step. What is mechanical follows its mechanics.

  hammer        the wood holds the nail by friction, in proportion to its depth: each equal blow drives it less far, x ~ sqrt(blows)
  screwdriver   one turn is one pitch of the thread: seen from the wood, the thread stands still. A ratchet clicks on the way back
  saw           cuts on the push only; what is cut off falls
  bridge        cable-stayed, built out from both towers at once, so that each stays in balance
  space         a rocket of two stages, integrated in SI units; the sky darkens with the air's density, the horizon falls and curves as it does from there
  chip          fins, gates, contacts and three levels of wires, one layer on another; then signals run
  laboratory    a dilution series: each tube has half of the one before; the colors by the law of Beer and Lambert
  robot         a broken robot is mended, and greets
  care          a person mends a robot; later the robot operates on the person
  robots        every robot always builds two, until 16383 of them are about 10 pixels high

The picture "gesture": simple signs that everybody understands.

  partners      two people meet, take each other's hand, and go on together until they are old
  parent        a child holds the hand of a parent; the years go by, and the grown child holds the hand of the old parent
  grandparent   an old hand and a small one
  trophy        three on a podium, and the cup is lifted
  tea           water is heated and poured, the leaves open and give their color: quickly at first, then slower, 1 - exp(-t / T)

  python3 work.py       tests these laws
"""
import copy
import functools
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
import people
from modern import arc, box, person
from pictures import Picture
from rng import Rng
from stage import step

TAU = 2 * math.pi


def put(points, x, y, w=0.0, z=1.0):
    """Turned by w (clockwise on the screen), then moved"""
    c, s = math.cos(w) * z, math.sin(w) * z
    return [(x + c * a - s * b, y + s * a + c * b) for a, b in points]


def mid(a, b, f):
    return tuple(p + (q - p) * f for p, q in zip(a, b))


# ------------------------------------------------------------------ hammer
NAILS, NAIL, HIT = (-78, 2, 82), 60.0, .84                   # places; length; the part of a cycle at which the hammer hits


def blows(seconds):
    """How many for each nail, and how long one lasts, s"""
    n = int(np.clip(round((.93 * seconds / .92 - len(NAILS)) / len(NAILS)), 3, 7))
    return n, .93 * seconds / (len(NAILS) * (n + 1))


def depth(n, of):
    """After n of so many equal blows, 0 .. 1: friction in proportion to the depth, so the energy is in proportion to its square"""
    return math.sqrt((n + .35) / (of + .35))


# ------------------------------------------------------------------ rocket
G, EARTH, AIR = 9.80665, 6.371e6, 8.5e3                      # m/s^2, m, m (scale height)
STAGES = ((4.2e5, 2.2e4, 7.6e6, 3000.0), (9.5e4, 5.0e3, 9.0e5, 3420.0))     # propellant kg, empty kg, thrust N, exhaust speed m/s
LOAD = 1.2e4                                                 # kg


@functools.lru_cache(1)
def ascent():
    """-> times, heights, speeds, directions (from the vertical, rad), time of the separation, time of the end; a gravity turn over a round Earth"""
    dt, t, x, h, vx, vh = .1, 0.0, 0.0, 0.0, 0.0, 0.0
    fuel, rows, parted = [s[0] for s in STAGES], [], None
    while t < 900:
        k = 0 if fuel[0] > 0 else 1
        if k and parted is None:
            parted = t
        mass = LOAD + sum(f + s[1] for f, s in list(zip(fuel, STAGES))[k:])
        push, speed = STAGES[k][2], math.hypot(vx, vh)
        g = G * (EARTH / (EARTH + h)) ** 2 - vx * vx / (EARTH + h)       # (what the round Earth falls away counts)
        if t < 12:
            lean = 0.0
        else:                                                            # leans over by a plan, and holds the height at the end
            lean = 1.36 * (1 - math.exp(-(t - 12) / 95))
            if k:
                want = min(1.0, max(-1.0, (g + .004 * (2.1e5 - h) / 10 - .06 * vh) * mass / push))
                lean = max(lean, math.acos(want)) if h > 1.5e5 else lean
        a = push / mass
        drag = .5 * 1.225 * math.exp(-h / AIR) * speed * 10.8 * .3 / mass
        vx += (a * math.sin(lean) - drag * vx) * dt
        vh += (a * math.cos(lean) - g - drag * vh) * dt
        h += vh * dt
        x += vx * dt
        fuel[k] -= push / STAGES[k][3] * dt
        t += dt
        rows.append((t, h, math.hypot(vx, vh), lean))
        if vx >= math.sqrt(G * EARTH ** 2 / (EARTH + h)) or fuel[1] <= 0:
            break
    return (*np.array(rows).T, parted, t)


def horizon(h, x, f):
    """How far below the middle the horizon is seen at the side x, by a level camera of focal length f at the height h: a cone around the vertical"""
    return math.tan(math.acos(EARTH / (EARTH + h))) * math.hypot(f, x)


# ------------------------------------------------------------------ laboratory
TUBES, ABSORBS = 7, 2.6


def dilution(k, done):
    """How strong tube k is after so many steps of the series; the first has 1"""
    return .5 ** k if k <= done else 0.0


def step_line(x):
    return min(1.0, max(0.0, x))


@functools.lru_cache(2)
def crowd(generations):
    """Places for 2^(generations + 1) - 1 robots, in cells of 62 x 118: each generation around the last one, and every two beside the one who builds them.
    -> the places, and the places of the builders"""
    total = 2 ** (generations + 1) - 1
    x, y = np.meshgrid(np.arange(-160, 161), np.arange(-90, 91))
    x, y = x.ravel(), y.ravel()
    far = np.maximum(np.abs(x) * 62 / 176, np.abs(y) * 118 / 140) + 1e-4 * np.hypot(x, y)
    order = np.argsort(far, kind="stable")[:total]
    out, start = [], 0
    for k in range(generations + 1):
        one = order[start:start + 2 ** k]
        one = one[np.argsort(np.arctan2(y[one] * 118 / 140, x[one] * 62 / 176), kind="stable")]
        out.append(np.stack([x[one], y[one]], 1))
        start += 2 ** k
    out = np.concatenate(out).astype(float)
    i = np.arange(total)
    return out, out[np.maximum(0, (i - 1) // 2)]


class Work(Picture):
    """Tools at work, and progress made step by step: hammer (three nails go into wood), screwdriver (a screw pulls two boards together), saw (a plank is cut), bridge (built from both sides until it meets), space (a rocket from the ground to orbit), chip (a processor grows layer on layer), laboratory (a pipette makes a dilution series), robot (a broken robot is mended and greets), care (a person mends a robot, and later the robot operates on that person, who gets well), robots (every robot builds two, always: from one large one to more than 16000 tiny ones, while the view goes back)"""
    about = "craft, building, repair, effort that adds up, a plan carried out, technology, research, reaching a goal. what: hammer, screwdriver, saw, bridge, space, chip, laboratory, robot, care (humans and machines help each other, medicine, trust), robots (machines that make machines, automation, exponential growth, what is coming)"
    options = dict(what="hammer")
    WHATS = ["hammer", "screwdriver", "saw", "bridge", "space", "chip", "laboratory", "robot", "care", "robots"]
    seconds, audience = 16.0, "world"

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "hammer") not in cls.WHATS:
            out.append(f"{cls.__name__.lower()}: what is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.chance = [r.uniform(0, 1) for _ in range(900)]
        self.seed = r.below(1 << 30)
        if self.what == "chip":
            self.layers = chip_layers()

    def draw(self, v, t, u):
        self.p = min(1.0, max(0.0, t / self.seconds))
        getattr(self, "draw_" + self.what)(v, max(0.0, t))

    # ---- what several of them need
    def wood(self, v, dark=0.0):
        return v.pal.mix(v.pal.mix((.66, .45, .27), "accent", .22), (0, 0, 0), dark)

    def metal(self, v, f=.5):
        return v.pal.mix("steel", "text", f) if v.pal.dark else v.pal.mix("steel", (.25, .27, .3), .5)

    def board(self, v, x0, y0, x1, y1, seed=0, w=0.0, about=(0, 0), dark=0.0, a=1.0):
        """A board from its side, with the lines of its years"""
        turn = lambda q: put([(x - about[0], y - about[1]) for x, y in q], *about, w) if w else q
        v.path(turn(box((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 2)), .7, self.wood(v, .45 + dark), a, closed=True, fill=self.wood(v, dark), fill_a=a)
        n = max(2, int((y1 - y0) / 6))
        for k in range(n):
            q = self.chance[(37 * seed + 11 * k) % 800:][:4]
            y = y0 + (y1 - y0) * (k + .3 + .4 * q[0]) / n
            line = [(x, min(y1 - 1, max(y0 + 1, y + 1.5 * math.sin(.021 * x + 6 * q[1]) + .8 * math.sin(.05 * x + 6 * q[2])))) for x in np.linspace(x0 + 2, x1 - 2, 24)]
            v.path(turn(line), .5 + .5 * q[3], self.wood(v, .28 + dark), .7 * a)

    # ---- hammer
    def draw_hammer(self, v, t):
        n, long = blows(self.seconds)
        top, k = 34.0, min(int(t / long), len(NAILS) * (n + 1) - 1)
        f = min(1.0, t / long - k)
        at, done = divmod(k, n + 1)                                      # the last cycle of each nail takes the hammer to the next one
        hits = done + (f - HIT > 0) if done < n else n
        sunk = lambda m: NAIL * depth(m, n)
        self.board(v, -165, top, 165, top + 34, 1)
        self.board(v, -165, top + 35, 165, top + 72, 5, dark=.12)
        for j, x in enumerate(NAILS):
            deep = sunk(n) if j < at else sunk(0)
            if j == at:
                deep = sunk(hits)
                if done < n and hits > done:                             # (it goes in within .04 s)
                    deep = sunk(done) + (sunk(hits) - sunk(done)) * min(1, (f - HIT) * long / .04)
                here = deep
            y = top - (NAIL - deep)
            v.path([(x, y), (x, top)], 3.4, self.metal(v, .6), 1)
            v.path([(x, top), (x, y + NAIL - 5), (x, y + NAIL)], 2.4, self.metal(v, .35), .55)                # in the wood
            v.path([(x - 6, y), (x + 6, y)], 3.2, self.metal(v, .8), 1, cap=True)
        v.tick(at * n + (min(1, f / HIT) + done if done < n else n), NAILS[at], top, "wood", 1.0, height=.25 + .35 * hits / n)
        lift = .95 * step(f, 0, .5) if f < .60 else .95 * (1 - min(1, (f - .60) / (HIT - .60)) ** 2) if f < HIT else .10 * math.sin(math.pi * (f - HIT) / (1 - HIT))
        x, y = NAILS[at], top - (NAIL - here)
        if done == n:                                                    # to the next nail
            q = step(f, .1, .9)
            nx = NAILS[at + 1] if at + 1 < len(NAILS) else x + 20
            ny = top - (NAIL - sunk(0)) if at + 1 < len(NAILS) else y - 30
            x, y, lift = x + (nx - x) * q, y + (ny - y) * q - 26 * math.sin(math.pi * q), .5 * math.sin(math.pi * q) + (.3 * q if at + 1 == len(NAILS) else 0)
        hinge = x + 100, y - 21
        part = lambda q: put(q, *hinge, lift)
        v.path(part([(-98, -3.6), (-30, -3.2), (2, -5), (4, 5), (-30, 3.4), (-98, 3.6)]), .6, self.wood(v, .5), 1, closed=True, fill=self.wood(v, .12))
        v.path(part([(-34, 0), (0, 0)]), 11, "main", 1, cap=True)
        v.path(part([(-110, 21), (-110, 12), (-107, 7), (-107, -9), (-112, -19), (-104, -25), (-93, -12), (-93, 7), (-90, 12), (-90, 21)]), .7, self.metal(v, .9), 1, closed=True, fill=self.metal(v, .35))
        after = (f - HIT) * long
        if done < n and 0 <= after < .22:
            v.spark(NAILS[at], top - (NAIL - here), 1 - after / .22, 1.1 + .3 * hits / n)

    # ---- screwdriver
    def draw_screwdriver(self, v, t):
        pitch, turns, top = 7.0, 8.0, 36.0
        n = int(np.clip(round(.88 * self.seconds / 1.0), 6, 40))
        long = .88 * self.seconds / n
        k = min(int(t / long), n - 1)
        f = min(1.0, t / long - k)
        ahead = step(f, .02, .60)
        turned = (k + ahead) * turns / n                                 # turns of the screw
        wrist = (ahead - step(f, .64, .98)) * turns / n
        deep = turned * pitch
        head = top - turns * pitch + deep                                # the lower side of the head
        gap = 8 * (1 - step(deep, turns * pitch - 16, turns * pitch - 1))
        v.path([(-150, 116), (150, 116)], 1.2, "steel", .5)
        self.board(v, -140, top + 34, 140, top + 72, 3, dark=.12)
        self.board(v, -140, top - gap * .5, 140, top + 33 - gap, 8)
        end, r = head + 72, 6.5                                          # the point of the screw
        wide = lambda y: r * min(1.0, max(0.0, (end - y) / 16))
        v.path([(-wide(y) * .72, y) for y in np.linspace(head, end, 14)] + [(wide(y) * .72, y) for y in np.linspace(end, head, 14)], .5, self.metal(v, .3), 1, closed=True, fill=self.metal(v, .45))
        for j in range(-14, 24):                                         # the thread stands still in the wood
            y = top + j * pitch
            if head + 4 < y < end - 3:
                v.path([(-wide(y) - .8, y - pitch / 4), (wide(y) + .8, y + pitch / 4)], 2.0, self.metal(v, .85), 1, cap=True)
        v.path([(-r * .7, head), (-14, head - 7), (14, head - 7), (r * .7, head)], .6, self.metal(v, .9), 1, closed=True, fill=self.metal(v, .55))
        y = head - 7
        v.path([(-3.4, y + 3), (-3.4, y - 6), (-4.6, y - 50), (4.6, y - 50), (3.4, y - 6), (3.4, y + 3)], .5, self.metal(v, .8), 1, closed=True, fill=self.metal(v, .6))
        w = TAU * (wrist + .0)
        shape = [(-7, y - 48), (-15, y - 58), (-15, y - 100), (-10, y - 110), (10, y - 110), (15, y - 100), (15, y - 58), (7, y - 48)]
        v.path(shape, .7, "light", .9, closed=True, fill="main")
        for j in range(8):                                               # the grooves of the handle go around
            q = w + TAU * j / 8
            if math.cos(q) > .12:
                x = -14.5 * math.sin(q)
                v.path([(x, y - 60), (x, y - 100)], 2.4 * math.cos(q), v.pal.mix("main", (0, 0, 0), .4) if j else "accent", .9, cap=True)
        back = step(f, .64, .98)
        v.tick(k * 6 + 6 * back, 20, y - 50, "card", .6, height=.6)
        if .02 < f < .60:                                                # the way that it turns
            around = [(26 * math.cos(q), y - 78 + 7 * math.sin(q)) for q in np.linspace(.3, .3 + 2.4 * ahead, 16)]
            v.path(around, 1.2, "accent", .7)
            v.spark(*around[-1], .55, .5)
        end = self.p - .88
        if end > 0:
            v.spark(0, head - 4, step(end, 0, .015) * (1 - .6 * step(end, .02, .10)), 2.0)

    # ---- saw
    def draw_saw(self, v, t):
        x0, top, thick, deep = 26, -8.0, 30.0, 54.0
        at = lambda x, y, z: (x + .75 * z, y - .50 * z)                  # an oblique projection: z goes away from us
        until = .80 * self.seconds
        n = max(4, round(until / 1.05))
        long = until / n
        k = min(int(t / long), n - 1)
        f = min(1.0, t / long - k) if t < until else 1.0
        push, pull = step(f, .04, .52), step(f, .54, .99)
        cut = (k + push) / n                                             # 0 .. 1; only the push cuts
        low = top - 9 + (thick + 9.5) * cut                              # the edge of the blade at the front; it is a little lower behind
        floor = 112.0
        v.path([(-178, floor), (178, floor)], 1.2, "steel", .5)
        for x in (-128, -20):
            for z, dx in ((deep - 6, -10), (deep - 6, 10), (4, -10), (4, 10)):
                v.path([at(x, top + thick, z), (at(x, 0, z)[0] + dx, floor - (6 if z > 9 else 0))], 4, self.wood(v, .45 if z > 9 else .3), 1)
            v.path([at(x, top + thick + 2, 2), at(x, top + thick + 2, deep - 4)], 5, self.wood(v, .3), 1)

        def plank(a, b, drop=0.0, turn=0.0, end=True):
            c = ((a + b) / 2, top + thick / 2)
            go = lambda q: [(x, y + drop) for x, y in put([(x - c[0], y - c[1]) for x, y in q], *c, turn)]
            v.path(go([at(a, top, 0), at(b, top, 0), at(b, top, deep), at(a, top, deep)]), .6, self.wood(v, .5), 1, closed=True, fill=v.pal.mix(self.wood(v), (1, 1, 1), .14))
            for j in range(5):
                z = deep * (j + .5 + .3 * math.sin(3 * j)) / 5
                v.path(go([(p[0], p[1] + math.sin(.03 * x + j)) for x in np.linspace(a + 1, b - 1, 16) for p in [at(x, top, z)]]), .7, self.wood(v, .22), .7)
            if end:
                v.path(go([at(b, top, 0), at(b, top, deep), at(b, top + thick, deep), at(b, top + thick, 0)]), .6, self.wood(v, .5), 1, closed=True, fill=self.wood(v, .22))
                for j in range(3):
                    v.path(go([at(b, top + thick - 3 - (5 + 7 * j) * math.sin(math.pi * q), deep * (.1 + .8 * q)) for q in np.linspace(0, 1, 13)]), .6, self.wood(v, .45), .8)
            v.path(go([at(a, top, 0), at(b, top, 0), at(b, top + thick, 0), at(a, top + thick, 0)]), .6, self.wood(v, .5), 1, closed=True, fill=self.wood(v, .08))
            for j in range(4):
                v.path(go([(x, top + thick * (j + .6) / 4.2 + 1.2 * math.sin(.025 * x + 2 * j)) for x in np.linspace(a + 1, b - 1, 16)]), .7, self.wood(v, .32), .7)

        after = max(0.0, t - until)
        plank(-168, x0)
        # the saw: in the plane of the cut, behind the part at the right
        away = 88 * step(after, .1, 1.2)
        slide = -34 + 62 * (push - pull) - (30 + 26) * step(after, .1, 1.2)
        edge = lambda z: low + .10 * z - away
        blade = [(z + slide, 0) for z in np.arange(-62, 112, 5.0)]
        teeth = [q for z, _ in blade for q in (at(x0, edge(z), z), at(x0, edge(z + 4) - 4, z + 4))]
        z0, z1 = blade[0][0], blade[-1][0] + 4
        v.path(teeth + [at(x0, edge(z1) - 16, z1), at(x0, edge(z0) - 44, z0)], .7, self.metal(v, .95), 1, closed=True, fill=self.metal(v, .5))
        hx, hy = at(x0, edge(z0) - 22, z0 - 4)
        v.path(put([(6, -26), (6, 22), (-10, 27), (-22, 16), (-22, -14), (-12, -28)], hx, hy), .8, "light", .8, closed=True, fill="main")
        v.path(put(box(-8, 0, 9, 24, 4.4), hx, hy), .6, "light", .7, closed=True, fill="background")
        # what is cut off
        if after <= 0:
            plank(x0 + 2, 128)
        else:
            q = min(after, math.sqrt(2 * (floor - top - thick) / 260))
            land = min(1.0, q / math.sqrt(2 * (floor - top - thick) / 260))
            plank(x0 + 2, 128, .5 * 260 * q * q, .16 * math.sin(math.pi * land))
            if land >= 1:
                gone = after - q
                v.spark(x0 + 50, floor - 2, max(0.0, 1 - gone / .5), 1.6)
        v.tick((k + push) * 9, x0, top, "card", .75, height=.35 + .3 * cut)
        v.tick(k * 7 + 7 * pull, x0, top, "card", .35, height=.3 + .3 * cut)
        # the dust: falls while it cuts, and stays as a heap
        size = 26 * math.sqrt(cut)
        v.path([(x0 - 8 + size * q, floor - .42 * size * math.exp(-5 * q * q) + .4) for q in np.linspace(-1, 1, 25)], 0, "accent", 1, closed=True, fill=self.wood(v, -.0))
        for j in range(70):
            born = (j + self.chance[j]) / 70 * until
            q = t - born
            phase = born / long % 1
            if 0 < q < .75 and .08 < phase < .5:
                x, y = x0 - 3 - (6 + 26 * self.chance[100 + j]) * q, top + thick * min(1, cut) * .8 + 20 * q + 130 * q * q
                if y < floor:
                    v.dot(x, y, .9 + .7 * self.chance[200 + j], v.pal.mix(self.wood(v), "text", .3), .9)

    # ---- bridge
    def draw_bridge(self, v, t):
        deck, sea, far, each = 26.0, 78.0, 92.0, 8
        w = far / each
        up = step(self.p, .0, .17)                                       # the towers
        built = min(each, max(0.0, (self.p - .16) / .56 * each))
        k = min(int(built), each - 1) if built < each else each
        f = built - k
        for j in range(15):                                              # the water
            y = sea + 3 + 4.6 * j
            pts = [(x, y + 1.0 * math.sin(.05 * x * (1 + .1 * j) + .8 * t + 2.1 * j)) for x in np.linspace(-178 + 2 * j, 178 - 2 * j, 40)]
            v.path(pts, .8, "main", .62 - .035 * j)
        for s in (-1, 1):                                                # hills on both sides
            v.path([(s * 184, sea)] + [(s * (184 - 34 * q), sea - 46 * (1 - q) ** 1.5 * (1 + .1 * math.sin(9 * q))) for q in np.linspace(0, 1, 15)], .8, "steel", .8, closed=True, fill=v.pal.mix("field", "steel", .25))
        high = 104.0
        for s in (-1, 1):
            x, tip = s * far, sea - (sea - deck + high) * up
            v.path([(x - 7, sea + 5), (x - 2.6, tip), (x + 2.6, tip), (x + 7, sea + 5)], .8, "light", .9, closed=True, fill=v.pal.mix("steel", "text", .25))
            v.path(box(x, sea + 3, 30, 7, 2), .6, "light", .7, closed=True, fill="steel")
            if up > .98:
                v.glow(x, deck - high - 1, 9, .5 + .3 * math.sin(2 * t + s))
        middle = lambda s, n, side: s * far + side * (n + .5) * w
        for s in (-1, 1):
            for side in (-1, 1):
                for n in range(each):
                    here = 1.0 if n < k else f if n == k else 0.0
                    if here <= 0:
                        continue
                    x = middle(s, n, side)
                    hang = 1.0 if n < k else step(here, .0, .75)
                    y = sea - 6 + (deck - sea + 6) * hang
                    if hang < 1:                                         # it comes from a boat
                        v.path([(x - 12, sea - 1), (x - 9, sea + 5), (x + 9, sea + 5), (x + 12, sea - 1)], .6, "light", .8 * (1 - step(here, .4, .75)), closed=True, fill="field", fill_a=1 - step(here, .4, .75))
                        v.lines([((x - 3, deck - 5), (x - 3, y - 3)), ((x + 3, deck - 5), (x + 3, y - 3))], .5, "silver", .8)
                        v.path([(x - side * w, deck - 5), (x + side * 5, deck - 5)], 2, "accent", .9)
                    v.path(box(x, y, w - .8, 6), .6, "light", 1, closed=True, fill=v.pal.mix("steel", "text", .45))
                    cable = step(here, .75, 1.0)
                    if cable > 0:
                        a, b = (s * far, deck - high + 6 + 5.0 * (each - 1 - n)), (x, deck - 3)
                        v.path([a, mid(a, b, cable)], .8, "light", .85)
                        if cable < 1:
                            v.spark(*mid(a, b, cable), .8, .6)
        v.tick(built + .25, 0, deck, "stone", .9, height=.25 + .06 * k)
        meet = self.p - .72
        if meet > 0:
            v.spark(0, deck, step(meet, 0, .012) * (1 - step(meet, .03, .12)), 2.4)
            for j in range(9):                                           # who waited for it goes over
                for way in (-1, 1):
                    go = (t - .75 * self.seconds) * 52 - 26 * j - 11 * (way > 0)
                    if 0 < go < 368:
                        x, a = way * (go - 184), step(go, 0, 15) * (1 - step(go, 350, 368))
                        v.glow(x, deck - 5 - (way > 0), 6, .7 * a, "accent" if way > 0 else "light")
                        v.dot(x, deck - 5 - (way > 0), 1.4, "text", a)

    # ---- space
    def draw_space(self, v, t):
        T, H, S, L, parted, over = ascent()
        now = over * min(1.0, self.p / .86) ** 2.5
        h, lean = float(np.interp(now, T, H, left=0)), float(np.interp(now, T, L, left=0))
        c, air = v.c, math.exp(-h / (1.6 * AIR))
        c.save()
        cx, cy = v.p(0, 0)
        R = 146
        c.arc(cx, cy, R * v.z, 0, TAU)
        c.clip()
        night = v.pal.mix((.008, .012, .035), "background", .35) if v.pal.dark else (.02, .03, .08)
        above, below = v.pal.mix(night, (.20, .42, .78), air), v.pal.mix(night, (.66, .80, .93), min(1, air * 1.3))
        g = cairo.LinearGradient(0, cy - R * v.z, 0, cy + 60 * v.z)
        g.add_color_stop_rgba(0, *above, v.a)
        g.add_color_stop_rgba(1, *below, v.a)
        c.set_source(g)
        c.paint()
        for j in range(170):                                             # the stars come out
            x, y = -R + 2 * R * self.chance[2 * j], -R + 2 * R * self.chance[2 * j + 1]
            v.dot(x, y, .4 + .7 * self.chance[400 + j] ** 3, (1, 1, 1), (1 - air) ** 3 * (.3 + .7 * self.chance[600 + j]))
        # the Earth
        focal = 165.0
        line = [(x, 62 + horizon(h, x, focal)) for x in np.linspace(-R - 4, R + 4, 41)]
        land = v.pal.mix((.20, .36, .22), (.10, .26, .55), step(h, 2e3, 6e4))
        for j in range(7, 0, -1):                                        # the thin blue air above it
            q = step(h, 1.5e4, 9e4)
            v.path([(x, y - 1.7 * j * q) for x, y in line], 2.2, (.45, .70, 1.0), .26 * q * (1 - j / 8), cap=True)
        v.path(line + [(R + 4, R + 4), (-R - 4, R + 4)], 0, land, 1, closed=True, fill=land)
        for j in range(26):                                              # clouds on it, which go by
            q = self.chance[700 + j]
            x = (q * 2.6 * R + (now * .05 + t * 3) * (1 + self.chance[730 + j])) % (2.6 * R) - 1.3 * R
            y = 62 + horizon(h, x, focal) + 7 + 74 * self.chance[760 + j] ** 1.6
            v.path([(x - 9 - 12 * q, y), (x + 9 + 12 * q, y)], 1.2 + 3 * self.chance[790 + j], (.95, .97, 1), .55 * step(h, 8e3, 6e4), cap=True)
        # the ground and its tower, 1 unit is 1 m
        if h < 260:
            y = 62 + h
            v.path([(-R, y), (R, y), (R, R + 90), (-R, R + 90)], 0, land, 1, closed=True, fill=land)
            v.path([(-34, y), (34, y), (28, y - 5), (-28, y - 5)], .6, "silver", 1, closed=True, fill=(.45, .46, .48))
            for j in range(9):
                v.lines([((-31, y - 5 - 11 * j), (-23, y - 16 - 11 * j)), ((-23, y - 5 - 11 * j), (-31, y - 16 - 11 * j))], .8, (.72, .30, .22), 1)
            v.lines([((-31, y - 5), (-31, y - 104)), ((-23, y - 5), (-23, y - 104))], 1.4, (.72, .30, .22), 1)
            v.path([(-23, y - 78), (-23 + 15 * (1 - step(now, .1, 1.2)), y - 78)], 2, (.72, .30, .22), 1)
        if now < 40:                                                     # smoke, which stays near the ground
            for j in range(80):
                q = now * 1.4 - 4 * self.chance[300 + j]
                if q > 0:
                    side = 1 if j % 2 else -1
                    x = side * (6 + (44 + 60 * self.chance[j]) * (1 - math.exp(-.45 * q)))
                    y = 60 + h - (4 + 26 * self.chance[50 + j]) * (1 - math.exp(-.3 * q)) * (1 - math.exp(-abs(x) / 40))
                    v.dot(x, y, 5 + 11 * (1 - math.exp(-.5 * q)), v.pal.mix((.93, .92, .90), "accent", .35 * math.exp(-q)), .5 * (1 - step(now, 18, 40)))
        # the rocket: its middle stays in the middle
        shake = .5 * math.sin(31 * t) * math.exp(-now / 60) * (now > .02)
        base, white = (shake, 14.0), (.93, .94, .96)
        to = lambda q: put(q, *base, lean * .92)
        loose = now - parted
        burn = 0 < now < over - .5
        shadow = (.62, .65, .71)

        def flame(y, wide, size):
            grow = 1 + 2.6 * (1 - math.exp(-h / 3e4))                    # where there is no air, it spreads
            for z, color, a in ((1.0, "accent", .55), (.66, (1, .80, .42), .8), (.34, (1, .97, .88), 1)):
                q = size * z * (1 + .10 * math.sin(43 * t) + .06 * math.sin(71 * t))
                half = lambda s: wide * z * (.7 * (1 - s) ** .5 + 1.5 * grow * s ** .7 * (1 - s) ** .8)
                side = [(half(s), y + q * s) for s in np.linspace(0, 1, 17)]
                v.path(to(side + [(-x, b) for x, b in side[::-1]]), 0, color, a, closed=True, fill=color, fill_a=a * (1 - .55 * step(h, 3e4, 1e5)))
            v.glow(*to([(0, y + size * .2)])[0], 34, .8)
        if loose < 45:                                                   # the first stage; it stays behind
            q = max(0.0, loose)
            off, turn = 1.0 * q + .03 * q * q, .012 * q
            low = lambda pts: to([(x + 3 * turn * off, y + off) for x, y in put([(x, y - 25) for x, y in pts], 0, 25, turn)])
            fade = 1 - step(q, 20, 45)
            v.path(low([(-6, 2), (6, 2), (6, 47), (-6, 47)]), .5, shadow, fade, closed=True, fill=white, fill_a=fade)
            v.path(low([(2, 2), (6, 2), (6, 47), (2, 47)]), 0, shadow, fade, closed=True, fill=shadow, fill_a=fade)
            for s in (-1, 1):
                v.path(low([(s * 6, 34), (s * 12, 47), (s * 6, 46)]), .5, shadow, fade, closed=True, fill="main", fill_a=fade)
            v.path(low([(-6, 12), (6, 12)]), 3, "main", fade)
            if burn and loose <= 0:
                flame(47, 6, 34 + 12 * (now > 1))
        if burn and loose > 2:
            flame(4, 3.6, 24)
        free = step(self.p, .88, .93)                                    # the load goes its own way
        v.path(to([(-6, 2 + 16 * free), (6, 2 + 16 * free), (6, -22 + 16 * free), (-6, -22 + 16 * free)]), .5, shadow, 1, closed=True, fill=white)
        v.path(to([(2, 2 + 16 * free), (6, 2 + 16 * free), (6, -22 + 16 * free), (2, -22 + 16 * free)]), 0, shadow, 1, closed=True, fill=shadow)
        nose = [(-6, -22), (-5.4, -31), (-3, -39), (0, -44), (3, -39), (5.4, -31), (6, -22)]
        up = -8 * free
        v.path(to([(x, y + up) for x, y in nose]), .5, shadow, 1, closed=True, fill="main")
        v.dots(to([(0, -29 + up)]), 1.8, "light", 1)
        if free > 0:                                                     # its wings open to the sun
            q = step(self.p, .92, .98)
            for s in (-1, 1):
                v.path(to([(s * 6, -31 + up), (s * (6 + 30 * q), -31 + up), (s * (6 + 30 * q), -23 + up), (s * 6, -23 + up)]), .6, "light", q, closed=True, fill="accent", fill_a=.8 * q)
            v.spark(*to([(0, -44 + up)])[0], q * (.7 + .3 * math.sin(3 * t)), 1.1)
        c.restore()
        v.path(arc(0, 0, R, n=90), 1.2, "steel", .8, closed=True)
        near = 10 ** max(0, len(str(int(h))) - 2)
        v.words(0, 128, f"{int(h // near * near):,} m".replace(",", " "), 13, (1, 1, 1), .9, align=.5, halo=False)
        if 0 < loose < 25:
            v.spark(*to([(0, 3)])[0], 1 - step(loose, 0, 25), 1.4)

    # ---- chip
    def draw_chip(self, v, t):
        turn = .5 + .10 * math.sin(.16 * t)
        cs, sn = math.cos(turn), math.sin(turn)
        at = lambda x, y, z: (1.03 * (cs * x - sn * y), 42 + .50 * (sn * x + cs * y) - z)
        behind = lambda q: sn * (q[0] + q[2] / 2) + cs * (q[1] + q[3] / 2)
        colors = {"silicon": v.pal.mix("steel", "background", .35), "fin": v.pal.mix("steel", "text", .45), "gate": "main", "wire": "light", "via": v.pal.mix("accent", "text", .25), "power": v.pal.mix("accent", "steel", .25)}

        def block(x, y, z, a, b, h, color, light):
            q = v.pal.color(color)
            sides = ([(x, y + b), (x + a, y + b)], .72), ([(x + a, y), (x + a, y + b)], .52)
            for (p, r), f in sides:
                v.path([at(*p, z), at(*r, z), at(*r, z + h), at(*p, z + h)], 0, q, light, closed=True, fill=v.pal.mix(q, (0, 0, 0), 1 - f), fill_a=light)
            v.path([at(x, y, z + h), at(x + a, y, z + h), at(x + a, y + b, z + h), at(x, y + b, z + h)], .35, v.pal.mix(q, "text", .4), light, closed=True, fill=q, fill_a=light)
        block(-92, -92, -16, 184, 184, 14, colors["silicon"], 1)
        n = len(self.layers)
        grown = self.p / .78 * n
        laid = 0.0
        for k, (kind, z, h, blocks) in enumerate(self.layers):
            f = min(1.0, grown - k)
            if f <= 0:
                break
            if f < .32:                                                  # light through a mask writes the pattern
                q = math.sin(math.pi * f / .32)
                v.path([at(-92, -92, z), at(92, -92, z), at(92, 92, z), at(-92, 92, z)], .8, "accent", .7 * q, closed=True, fill="accent", fill_a=.16 * q)
                v.lines([(at(x, y, z), at(.25 * x, .25 * y, z + 105)) for x, y in ((-92, -92), (92, -92), (92, 92), (-92, 92))], .5, "accent", .45 * q)
                v.glow(*at(0, 0, z + 105), 16, .7 * q)
            g = step(f, .18, 1.0) * len(blocks)
            order = sorted(range(len(blocks)), key=lambda i: behind(blocks[i]))
            for i in order:
                q = min(1.0, max(0.0, g - i)) if f < 1 else 1.0
                if q > 0:
                    x, y, a, b = blocks[i]
                    block(x, y, z, a, b, h * q, colors[kind], min(1, 2 * q))
            laid += g
        many = sum(len(x[3]) for x in self.layers)
        v.tick(laid / max(1, many) * 64, 0, 42, "xylophone", .7, height=.2 + .6 * min(1, grown / n))
        v.tick(min(grown, n), 0, 42, "level", height=min(1, grown / n))
        if self.p > .78:                                                 # it calculates: signals along the wires, from one level to another
            a = step(self.p, .78, .84)
            wires = [(z + h, q) for kind, z, h, b in self.layers if kind in ("wire", "power") for q in b]
            for j in range(9):
                lap, f = divmod(t * .9 + j * .37, 1)
                z, (x, y, wx, wy) = wires[int(self.chance[(j * 31 + int(lap) * 7) % 800] * len(wires))]
                f = step(f, 0, 1) if j % 2 else 1 - step(f, 0, 1)
                go = (x + wx * f, y + wy / 2) if wx > wy else (x + wx / 2, y + wy * f)
                v.spark(*at(*go, z), a * math.sin(math.pi * (t * .9 + j * .37) % math.pi) ** .5 if False else a * (4 * f * (1 - f)) ** .3, .8, "accent" if j % 3 else "text")

    # ---- laboratory
    def draw_laboratory(self, v, t):
        x_of = lambda k: -132 + 44 * k
        top, low, half = -4.0, 84.0, 12.0
        until, first = .84, .05
        g = (self.p - first) / (until - first) * (TUBES - 1)
        k = int(np.clip(math.floor(g), 0, TUBES - 2))
        f = float(np.clip(g - k, 0, 1))
        water = v.pal.mix("light", "background", .72)
        color = lambda s: v.pal.mix(water, "accent", 1 - math.exp(-ABSORBS * s))
        draws, gives = step(f, .16, .32), step(f, .66, .80)
        moved = [0 if f < .66 else 1][0]
        level = [1.0] * TUBES                                            # in units of one portion; the first begins with two
        level[0] = 2.0
        for j in range(k):
            level[j] -= 1
            level[j + 1] += 1
        level[k] -= draws
        level[k + 1] += gives
        strong = [dilution(j, k) for j in range(TUBES)]
        strong[k + 1] = strong[k] * gives / (1 + gives)                  # (mixed at once)
        # the rack
        v.path(box(0, 58, 330, 9, 3), .7, "light", .7, closed=True, fill=v.pal.mix("field", "steel", .4))
        v.path(box(0, 95, 330, 13, 3), .7, "light", .7, closed=True, fill=v.pal.mix("field", "steel", .4))
        for s in (-1, 1):
            v.path([(s * 162, 58), (s * 162, 95)], 5, "steel", 1)
        shine = [step(self.p, until + .012 * j, until + .012 * j + .02) for j in range(TUBES)]
        for j in range(TUBES):
            x = x_of(j)
            tube = [(x - half, top), (x - half, low - half)] + [(x + half * math.cos(w), low - half + half * math.sin(w)) for w in np.linspace(math.pi, 0, 13)] + [(x + half, top)]
            y = low - 6 - 24 * level[j]
            fill = [(x - half + 1, y), (x - half + 1, low - half)] + [(x + (half - 1) * math.cos(w), low - half + (half - 1) * math.sin(w)) for w in np.linspace(math.pi, 0, 13)] + [(x + half - 1, y)]
            tone = color(strong[j])
            v.path(fill, 0, tone, 1, closed=True, fill=tone, fill_a=.92)
            v.path([(x - half + 1, y), (x + half - 1, y)], 1.2, v.pal.mix(tone, "text", .45), .9)
            v.path(tube, 1.1, "text", .75)
            v.path([(x - half - 2.5, top), (x + half + 2.5, top)], 2, "text", .75, cap=True)
            v.path([(x - half + 4, top + 8), (x - half + 4, low - 18)], 1.6, "text", .25, cap=True)
            v.words(x, 116, "1" if j == 0 else f"1/{2 ** j}", 11, "silver", 1 if j <= k + (f > .8) else .3, align=.5)
            if shine[j] > 0:                                             # the measurement: how much each one shines
                v.glow(x, low - 22, 32 * (.35 + .65 * strong[j] ** .5), shine[j] * (.15 + .85 * strong[j] ** .5))
        v.tick(max(0.0, sum(shine)), 0, 0, "marimba", .9, height=.75 - .08 * sum(shine))
        v.tick(k + gives, x_of(k), 0, "level", height=1 - (k + gives) / TUBES)      # weaker and weaker: it sinks
        # the pipette
        over = step(f, .40, .60)
        x = x_of(k) + 44 * over
        inside = step(f, .0, .12) * (1 - step(f, .33, .42)) + step(f, .56, .64) * (1 - step(f, .93, 1.0))
        tip = -22 + 70 * inside
        out = step(self.p, until, until + .07)
        tip -= 70 * out
        has = draws * (1 - gives)
        a = 1 - out
        if self.p < first:
            x, tip = x_of(0) , -22 - 40 * (1 - step(self.p, 0, first))
        tone = color(strong[k] if f < .66 else strong[k])
        v.path([(x - 1.2, tip), (x - 5, tip - 34), (x + 5, tip - 34), (x + 1.2, tip)], .8, "text", .85 * a, closed=True, fill="field", fill_a=.35 * a)
        if has > .02:
            q = 30 * has
            r = 1.2 + 3.8 * q / 34
            v.path([(x - .9, tip - 1), (x - r + .5, tip - q), (x + r - .5, tip - q), (x + .9, tip - 1)], 0, tone, a, closed=True, fill=tone, fill_a=a)
        v.path([(x - 5, tip - 34), (x - 7, tip - 62), (x - 9, tip - 78), (x - 9, tip - 112), (x + 9, tip - 112), (x + 9, tip - 78), (x + 7, tip - 62), (x + 5, tip - 34)], .8, "light", a, closed=True, fill="main", fill_a=a)
        v.path(box(x, tip - 94, 9, 12, 1.5), .5, "light", a, closed=True, fill="background", fill_a=a)
        press = 9 * (step(f, .10, .16) - draws + gives - step(f, .94, 1))
        v.path([(x, tip - 112), (x, tip - 124 + press)], 4, "silver", a)
        v.path([(x - 6, tip - 125 + press), (x + 6, tip - 125 + press)], 4, "accent", a, cap=True)
        if .66 < f < .80 and g < TUBES - 1:
            v.spark(x, low - 6 - 24 * level[k + 1], math.sin(math.pi * (f - .66) / .14) * (.3 + .7 * strong[k]), .9)

    # ---- robot
    def draw_robot(self, v, t):
        p = self.p
        carried, bolted, wired, shut, alive, hello = (step(p, a, b) for a, b in ((.10, .28), (.31, .47), (.52, .62), (.66, .72), (.73, .79), (.80, .84)))
        floor = 112.0
        v.path([(-150, floor), (150, floor)], 1.2, "steel", .6)
        shell, dark = v.pal.mix("main", "text", .12), v.pal.mix("main", (0, 0, 0), .45)
        sag = 1 - alive
        breathe = 1.2 * math.sin(2.2 * t) * alive
        X, Y = -4.0, 30 + 7 * sag + breathe                              # the middle of the body
        for s in (-1, 1):                                                # the legs
            knee = (X + s * 20 + 6 * s * sag, 86 + 2 * sag)
            v.path([(X + s * 15, Y + 34), knee, (X + s * 19, floor - 6)], 9, self.metal(v, .3), 1, cap=True)
            v.path(box(X + s * 22, floor - 5, 26, 10, 4), .7, "light", .9, closed=True, fill=shell)
        # the arm that was never broken
        a = (X - 36, Y - 20)
        elbow, hand = mid((X - 54, Y + 8), (X - 60, Y + 2), alive), mid((X - 50, Y + 36), (X - 46, Y + 28), alive)
        self.limb(v, a, elbow, hand, shell)
        v.path(box(X, Y, 66, 70, 9), .9, "light", .95, closed=True, fill=shell)
        # the chest: open, with a wire that is torn
        cx, cy = X, Y + 2
        v.path(box(cx, cy, 40, 32, 3), .8, "light", .8, closed=True, fill=v.pal.mix("background", (0, 0, 0), .3))
        reach = 4 + 13 * (1 - wired)
        left, right = (cx - reach + 4, cy + 6 * (1 - wired)), (cx + reach - 4, cy - 7 * (1 - wired))
        for s, end in ((-1, left), (1, right)):
            from_ = (cx + s * 19, cy + s * 5)
            v.path([tuple((1 - q) ** 2 * from_[i] + 2 * q * (1 - q) * ((from_[i] + end[i]) / 2 + (0, 9 * s * (1 - wired) + 3)[i]) + q * q * end[i] for i in (0, 1)) for q in np.linspace(0, 1, 12)], 2.6, "accent", 1, cap=True)
        crackle = sag * (1 - wired) * (self.chance[int(t * 9) % 800] > .80)
        if crackle:
            v.spark(*mid(left, right, self.chance[int(t * 9) % 700 + 50]), .55, .7, "light")
        joined = p - .62
        if 0 < joined < .05:
            v.spark(cx, cy, 1 - joined / .05, 2.2)
        # the little door
        w = 40 * (.12 + .88 * shut)
        v.path([(cx - 20, cy - 16), (cx - 20 + w, cy - 16 - 6 * (1 - shut)), (cx - 20 + w, cy + 16 + 6 * (1 - shut)), (cx - 20, cy + 16)], .8, "light", .9, closed=True, fill=v.pal.mix(shell, "text", .12), fill_a=1)
        if shut > .9:                                                    # its heart
            beat = max(0.0, math.sin(4.2 * t)) ** 4
            v.glow(cx, cy, 16, alive * (.45 + .5 * beat))
            v.dot(cx, cy, 5, v.pal.mix("steel", "accent", alive), 1)
        # the head hangs, and rises
        nod = .34 * sag + .10 * math.sin(3.0 * t) * hello
        neck = (X, Y - 35)
        to = lambda q: put(q, *neck, nod)
        v.path([neck, to([(0, -10)])[0]], 10, self.metal(v, .3), 1)
        v.path(to(box(0, -30, 58, 42, 11)), .9, "light", .95, closed=True, fill=shell)
        v.path(to(box(0, -31, 44, 24, 8)), .7, "light", .6, closed=True, fill=v.pal.mix("background", (0, 0, 0), .4))
        flick = .55 * (self.chance[int(t * 7) % 800] > .7) * (p < .7)
        blink = 1 - (alive > .9) * (math.sin(1.7 * t) > .985)
        for s in (-1, 1):
            ex = s * 11
            if alive > .05:
                v.path(to([(ex, -31 - 4.5 * blink * alive), (ex, -31 + 4.5 * blink * alive + .1)]), 6.4, "accent", alive, cap=True)
                v.glow(*to([(ex, -31)])[0], 13, .6 * alive)
            else:
                v.lines([tuple(to([(ex - 4, -35), (ex + 4, -27)])), tuple(to([(ex + 4, -35), (ex - 4, -27)]))], 1.6, v.pal.mix("steel", "accent", flick if s > 0 else 0), 1)
        curve = -3 * sag + 4.0 * alive
        v.path(to([(q, -15.5 + curve * (1 - (q / 9) ** 2)) for q in np.linspace(-9, 9, 11)]), 1.8, v.pal.mix("steel", "accent", alive), 1, cap=True)
        v.path(to([(0, -51), (5 * sag, -64)]), 2, "silver", 1)
        if alive > 0:
            v.spark(*to([(5 * sag, -66)])[0], alive * (.6 + .4 * math.sin(4.2 * t)), 1.0)
        else:
            v.dot(*to([(5 * sag, -66)])[0], 3, "steel", 1)
        # the arm that lay on the ground
        shoulder = (X + 36, Y - 20)
        wave = .42 * math.sin(6.5 * t) * hello
        rest = 1 - hello
        lifted = 26 * math.sin(math.pi * carried)
        s0 = mid((92, floor - 12), shoulder, carried)
        s0 = s0[0], s0[1] - lifted
        turn = 1.45 * (1 - carried)                                      # it lies along the ground, and hangs at the end
        if hello > 0:
            up = -2.35 * hello
            e = put([(0, 30)], *s0, up * .72 + .0)[0]
            h = put([(0, 30)], *e, up * 1.12 + wave)[0]
        else:
            e = put([(0, 30)], *s0, -turn - .35 * carried)[0]
            h = put([(0, 28)], *e, -turn + .10 * carried)[0]
        self.limb(v, s0, e, h, shell)
        v.path(put([(6 * math.cos(q), 6 * math.sin(q)) for q in np.arange(6) * TAU / 6], *s0, 3 * TAU / 6 * bolted * 3), .8, "light", 1, closed=True, fill=self.metal(v, .6))
        # who mends it: a glove, and a wrench
        glove = lambda q, a: (v.path([(196, q[1] + 34), mid((196, q[1] + 34), (q[0] + 8, q[1] + 4), 1)], 15, v.pal.mix("steel", "background", .2), a, cap=True), v.path([(q[0] + 14, q[1] + 6), q], 13, "accent", a, cap=True))
        if p < .30:
            come = step(p, .02, .09)
            hold = mid((196, floor - 30), mid(s0, e, .55), come)
            a = (1 - step(p, .27, .30)) * step(come, 0, .2)
            glove((hold[0] + 5, hold[1]), a)
        if .27 < p < .52:
            come = step(p, .27, .31) * (1 - step(p, .48, .52))
            k, f = divmod(bolted * 6, 1)
            swing = -.55 + .95 * (step(f, 0, .6) - step(f, .62, 1)) if 0 < bolted < 1 else -.55
            q = mid((210, s0[1] + 20), s0, come)
            tool = lambda pts: put(pts, *q, swing)
            v.path(tool([(12, 0), (58, 0)]), 7, self.metal(v, .75), step(come, 0, .2), cap=True)
            v.path(tool([(11 * math.cos(b), 11 * math.sin(b)) for b in np.linspace(TAU * .58, TAU * 1.42, 17)]), 6, self.metal(v, .75), step(come, 0, .2))
            glove(tool([(58, 0)])[0], step(come, 0, .2))
            v.tick(k + min(1, f / .6), s0[0], s0[1], "stone", .8, height=.4 + .08 * k)
        if .49 < p < .72:
            come = step(p, .49, .53) * (1 - step(p, .68, .72))
            q = mid((210, cy + 20), (mid(right, (cx + 22, cy + 6), step(p, .63, .66))), come)
            glove((q[0] + 6, q[1] + 3), step(come, 0, .2))

    # ---- a small robot, of parts that can be there or not; its feet stand at (0, 0), and it is 100 high
    def figure(self, v, have=5.0, alive=1.0, hands=((-24, -34), (24, -34)), nod=0.0, sad=0.0, coat="main", look=0.0, t=0.0):
        """have: 1 legs, 2 body, 3 head, 4 and 5 the arms; a part that is coming fades in"""
        shell, there = v.pal.mix(coat, "text", .12), lambda k: step(have, k - 1, k)
        a = there(1)
        for s in (-1, 1):
            v.path([(s * 8, -32), (s * 10, -5)], 6, self.metal(v, .3), a, cap=True)
            v.path(box(s * 12, -3, 16, 6, 2.5), .6, "light", a, closed=True, fill=shell, fill_a=a)
        for s, (x, y), k in ((-1, hands[0], 4), (1, hands[1], 5)):
            a = there(k)
            x0, y0 = s * 22, -62
            ex, ey = (x0 + x) / 2 + s * 5, (y0 + y) / 2 + 5
            v.path([(x0, y0), (ex, ey), (x, y)], 5, self.metal(v, .4), a, cap=True)
            v.path([(x0, y0), (ex, ey)], 7.5, shell, a, cap=True)
            v.dot(x, y, 4, self.metal(v, .7), a)
        a = there(2)
        v.path(box(0, -50, 40, 38, 6), .8, "light", a, closed=True, fill=shell, fill_a=a)
        v.dot(0, -51, 4.5, v.pal.mix("steel", "accent", alive), a)
        if alive > 0:
            v.glow(0, -51, 9, .5 * alive * a)
        a = there(3)
        to = lambda q: put(q, 0, -69, nod)
        v.path([(0, -69), to([(0, -6)])[0]], 7, self.metal(v, .3), a)
        v.path(to(box(0, -17, 34, 25, 7)), .8, "light", a, closed=True, fill=shell, fill_a=a)
        v.path(to(box(0, -18, 26, 14, 5)), 0, "light", a, closed=True, fill=v.pal.mix("background", (0, 0, 0), .4), fill_a=a)
        for s in (-1, 1):
            x = s * 6.5 + 3 * look
            if alive > .05:
                blink = 1 - (math.sin(1.7 * t + 2) > .985)
                v.path(to([(x, -18 - 2.6 * blink), (x, -18 + 2.6 * blink + .1)]), 3.8, "accent", alive * a, cap=True)
                v.glow(*to([(x, -18)])[0], 7, .5 * alive * a)
            else:
                v.lines([tuple(to([(x - 2.4, -20.4), (x + 2.4, -15.6)])), tuple(to([(x + 2.4, -20.4), (x - 2.4, -15.6)]))], 1.2, "steel", a)
        curve = 2.2 * alive - 1.8 * sad
        v.path(to([(q, -8.6 + curve * (1 - (q / 5) ** 2)) for q in np.linspace(-5, 5, 7)]), 1.2, v.pal.mix("steel", "accent", alive), a, cap=True)
        v.path(to([(0, -29), (2 * sad, -36)]), 1.4, "silver", a)
        v.dot(*to([(2 * sad, -37)])[0], 2, v.pal.mix("steel", "accent", alive), a)

    def smaller(self, v, x, y, z, a=1.0):
        """The view of something that stands at (x, y), z times as large"""
        w = copy.copy(v)
        w.ox, w.oy = v.p(x, y)
        w.cx = w.cy = 0
        w.z, w.a = v.z * z, v.a * a
        w.thick = min(3.0, max(.25, w.z))
        return w

    def draw_care(self, v, t):
        p, floor = self.p, 112.0
        who = people.families(9, self.seed, self.audience)[0].member(0, "adult")
        coat = "light"
        v.path([(-170, floor), (170, floor)], 1.2, "steel", .6)
        first, later = 1 - step(p, .41, .47), step(p, .47, .54)
        if first > 0:                                                    # ---- the person mends the robot
            well = step(p, .29, .33)
            z = 1.62
            hold = (-58 + 24 * z, floor - 60 * z)                        # its shoulder
            work = step(p, .05, .09) * (1 - step(p, .27, .31))
            k, f = divmod(step(p, .09, .26) * 6, 1)
            swing = .6 * (step(f, 0, .6) - step(f, .62, 1)) if .09 < p < .26 else 0
            joy = step(p, .33, .36)
            arm = mid((30, -14 - 6 * (1 - well)), (36, -88 + 7 * math.sin(6 * t)), joy)
            self.figure(self.smaller(v, -58, floor, z, first), 5, well, ((-26, -34 + 6 * (1 - well)), arm), .30 * (1 - well), 1 - well, look=well, t=t)
            hand = mid((-34, -52), (hold[0] + 46 - 62, hold[1] + 14 - 20 * swing - floor + 2), work)
            person(v, 62, floor - 2, 150, coat, who, (hand, mid((20, -66), (30, -128 + 6 * math.sin(6 * t)), joy)), look=-1, a=first, night=True)
            if work > .05:
                x, y = 62 + hand[0], floor - 2 + hand[1]
                a = math.atan2(hold[1] - y, hold[0] - x)
                q = (x + 34 * math.cos(a), y + 34 * math.sin(a))
                v.path([(x, y), q], 5, self.metal(v, .8), work * first, cap=True)
                v.path(put([(6 + 7 * math.cos(b), 7 * math.sin(b)) for b in np.linspace(.9, TAU - .9, 13)], *q, a), 4, self.metal(v, .8), work * first)
            v.tick(k + min(1, f / .6) if .09 < p < .26 else 6 * (p >= .26), *hold, "stone", .7, height=.5)
            if p < .26 and self.chance[int(t * 9) % 800] > .86:
                v.spark(hold[0] + 6 * self.chance[int(t * 9) % 700], hold[1] + 5, .6 * first, .7, "light")
            if well > 0:
                v.spark(-58, floor - 51 * z, well * (1 - step(p, .33, .38)), 1.8)
        if later > 0:                                                    # ---- the robot operates on the person
            top, hx = 42.0, -96.0
            healed = step(p, .86, .90)
            a = later
            # the lamp
            v.path([(20, -150), (20, -124)], 3, "silver", a)
            v.path([(-6, -108), (4, -124), (36, -124), (46, -108)], .9, "light", a, closed=True, fill=self.metal(v, .4), fill_a=a)
            beam = .13 * a * (1 - .7 * healed)
            v.path([(-4, -108), (44, -108), (76, top - 14), (-36, top - 14)], 0, "text", 1, closed=True, fill=v.pal.mix("accent", "text", .7), fill_a=beam)
            # the robot stands behind the table
            step_ = .5 - .5 * math.cos(TAU * p * 34)
            busy = step(p, .56, .60) * (1 - step(p, .82, .87))
            place = (20 + 5 * math.sin(2.1 * t), top - 25 - 4 * step_)
            z, x0 = 1.42, 20.0
            to_robot = lambda q: ((q[0] - x0) / z, (q[1] - (floor - 6)) / z)
            left, right = mid((-26, -36), to_robot((place[0] - 15, place[1] - 7)), busy), mid((26, -36), to_robot((place[0] + 13, place[1] - 9)), busy)
            self.figure(self.smaller(v, x0, floor - 6, z, a), 5, 1, (left, right), .05 * math.sin(1.1 * t), look=-.6 * (1 - busy), t=t)
            head = put([(0, 0)], 0, 0)[0]
            mask = 1 - healed
            v.path([(x0 - 14, floor - 6 - 81 * z), (x0 + 14, floor - 6 - 81 * z), (x0 + 12, floor - 6 - 74 * z), (x0 - 12, floor - 6 - 74 * z)], .5, "light", a * mask, closed=True, fill="light", fill_a=.9 * a * mask)
            # the table, and the person on it
            for x in (-104, 106):
                v.path([(x, top + 14), (x, floor)], 4, self.metal(v, .4), a)
            v.path(box(0, top + 11, 248, 8, 3), .7, "light", a, closed=True, fill=self.metal(v, .3), fill_a=a)
            skin, hair, style = who
            v.path(box(hx - 2, top + 3, 44, 9, 4), 0, "text", a, closed=True, fill="silver", fill_a=a)
            rim = v.pal.mix(hair, "silver", .40) if v.pal.dark and sum(hair) < .8 else hair
            r = 13.0
            hy = top - 12
            if style != "bald":
                v.dot(hx - 3, hy - .5, r * 1.12, rim, a)
                if style == "long":
                    v.path([(hx - 9, hy + 4), (hx - 20, hy + 11)], 9, rim, a, cap=True)
                if style == "curls":
                    for k in range(6):
                        w = math.pi * (.62 + .85 * k / 5)
                        v.dot(hx - 2 + 13 * math.cos(w), hy + 13 * math.sin(w) * -1 + 0, 5, rim, a)
            v.dot(hx + 1, hy, r, skin, a)
            v.path([(hx + 12, hy + 6), (hx + 26, top - 1)], 9, skin, a, cap=True)
            for s in (0, 1):                                             # the face looks up: the eyes are closed, then open
                ex, ey = hx + 1 + 6 * s, hy - 6 + 1.0 * s
                if healed < .5:
                    v.path([(ex - 2, ey), (ex, ey + 1), (ex + 2, ey)], 1.1, v.pal.mix(skin, (0, 0, 0), .65), a, cap=True)
                else:
                    v.dot(ex, ey, 1.4, v.pal.mix(skin, (0, 0, 0), .8), a)
            v.path([(hx + 9 + q, hy - 1 + (.8 + 2.4 * healed) * (1 - (q / 3) ** 2) - 1) for q in np.linspace(-3, 3, 7)], 1.1, v.pal.mix(skin, (0, 0, 0), .6), a, cap=True)
            breath = 1.6 * math.sin(1.5 * t)
            cover = [(hx + 20, top + 7), (hx + 22, top - 8), (-40, top - 18 - breath), (20, top - 19 - breath), (70, top - 13), (104, top - 17), (114, top - 14), (116, top + 7)]
            v.path(cover, .8, "text", a, closed=True, fill=v.pal.mix(coat, "background", .25), fill_a=a)
            v.path([(-6, top - 19 - breath), (46, top - 18 - breath), (46, top - 10), (-6, top - 10)], .6, "text", .9 * a, closed=True, fill="main", fill_a=a)
            greet = step(p, .91, .95)
            if greet > 0:                                                # a hand that greets
                v.path([(-52, top - 12), mid((-48, top - 14), (-46, top - 40), greet)], 8, coat, a, cap=True)
                v.dot(*mid((-48, top - 16), (-46 + 5 * math.sin(6 * t), top - 48), greet), 4.6, skin, a)
            v.glow(20, top - 20, 20, a * (.35 * busy + .8 * healed * (.6 + .4 * math.sin(4.4 * t))))
            if busy > .1:                                                # thin tools, and a small light where they meet
                for s, q in ((-1, (place[0] - 15, place[1] - 7)), (1, (place[0] + 13, place[1] - 9))):
                    v.path([q, (20 + s * 2.5 + 1.2 * math.sin(5 * t + s), top - 19)], 1.6, "text", busy * a, cap=True)
                v.spark(20, top - 19, busy * a * step_ ** 3, .8)
            # the heart, on a screen: uneven before, even after
            sx, sy, wide = 118.0, -58.0, 80.0
            v.path(box(sx, sy, wide + 8, 50, 5), 1, "light", a, closed=True, fill=v.pal.mix("background", (0, 0, 0), .4), fill_a=a)
            v.path([(sx, sy + 25), (sx, floor)], 2.5, "steel", .7 * a)

            def beat(when):
                n = math.floor(when / .9)
                late = (self.chance[int(n) % 800] - .5) * .5 * (1 - step(when, .72 * self.seconds, .86 * self.seconds))
                q = when / .9 - n - .4 - late
                size = 1 - .5 * self.chance[int(n * 3) % 800] * (1 - step(when, .72 * self.seconds, .86 * self.seconds))
                return size * (18 * math.exp(-(q / .025) ** 2) - 6 * math.exp(-((q - .055) / .03) ** 2) - 4 * math.exp(-((q + .05) / .025) ** 2) + 3.5 * math.exp(-((q - .26) / .06) ** 2))
            now = t % 2.7
            line = [(sx - wide / 2 + wide * q / 2.7, sy + 6 - beat(t - now + q if q <= now else t - now + q - 2.7)) for q in np.linspace(0, 2.7, 150)]
            n = int(now / 2.7 * 149)
            v.path(line[n + 8:], 1.3, "accent", .35 * a)
            v.path(line[:n + 1], 1.6, "accent", a)
            v.spark(*line[n], .8 * a, .6)
        for q in (.45,):
            v.words(0, -128, "later", 14, "silver", step(p, .43, .46) * (1 - step(p, .50, .54)), align=.5)

    GENERATIONS = 13                                                     # after them 2^14 - 1 = 16383 robots, each about 10 pixels high in a film of 1080 lines

    def draw_robots(self, v, t):
        """Each robot always builds two. The view goes back, so that all have a place"""
        N, short = self.GENERATIONS, .93                                 # each generation takes a little less time than the last
        spots, before = crowd(N)
        g = step_line((self.p - .05) / .87) * (1 - short ** N)
        n = min(N - 1, int(math.log(max(1e-12, 1 - g)) / math.log(short) + 1e-9))
        f = min(1.0, (1 - short ** n - g) / (short ** (n + 1) - short ** n)) if self.p > .05 else 0.0
        old = 2 ** (n + 1) - 1
        size = lambda k: min(1.55, 2 * 140 / (118 * (2 * spots[2 ** (k + 1) - 2::-1, 1].max() + 1)), 2 * 176 / (62 * (2 * spots[:2 ** (k + 1) - 1, 0].max() + 1)))
        z = size(n) * (size(n + 1) / size(n)) ** step(f, .02, .62)
        q = np.zeros(2 * old + 1)                                        # how far along each new one is
        q[:old] = 1
        late = (np.arange(old, 2 * old + 1) - old) % 2
        q[old:] = np.clip((f - .04 - .22 * late) / .70, 0, 1)
        grow = np.clip(q / .45, 0, 1)
        grow = grow * grow * (3 - 2 * grow)
        go = np.clip((q - .25) / .75, 0, 1)
        go = (go * go * (3 - 2 * go))[:, None]
        at = (before[:len(q)] + np.array([.5, .12]) * (1 - go)) * (1 - go) + spots[:len(q)] * go
        x, y = at[:, 0] * 62 * z, at[:, 1] * 118 * z + 50 * z
        tones = ("main", v.pal.mix("main", "light", .45), v.pal.mix("main", "accent", .45), v.pal.mix("main", "text", .3))
        order = np.argsort(at[:, 1], kind="stable")
        if z > .25:
            for i in order:
                if grow[i] <= .02:
                    continue
                w = self.smaller(v, x[i], y[i], z * (.25 + .75 * grow[i]))
                wake = step(q[i], .7, .95)
                hands = [(-24, -34), (24, -34)]
                if 2 ** n - 1 <= i < old and 0 < f < .9:                 # who builds now
                    hands = [(-20 + 5 * math.sin(17 * t + i), -52 + 8 * math.cos(13 * t + i)), (28 + 5 * math.sin(15 * t + i), -50 + 8 * math.sin(14 * t))]
                    v.spark(x[i] + 30 * z, y[i] - 48 * z, (.5 + .5 * math.sin(23 * t + i)) * .8, max(.4, z))
                self.figure(w, max(1, min(5, int(5 * grow[i] + .01))), wake, hands, .05 * math.sin(1.3 * t + i), coat=tones[i % 4], look=.6 if 2 ** n - 1 <= i < old else 0, t=t + i)
        else:                                                            # so many that they are simple
            parts = [(-13, -20, 9, 20, .55), (4, -20, 9, 20, .55), (-19, -66, 38, 44, 1), (-15, -99, 30, 28, 1.15)]
            if z > .07:
                parts += [(-28, -62, 7, 30, .8), (21, -62, 7, 30, .8)]
            zz = z * grow
            hop = y - 5 * z * np.abs(np.sin(4 * t + np.arange(len(q)) * 1.7)) * (q >= 1)
            for k, tone in enumerate(tones):
                own = np.flatnonzero((np.arange(len(q)) % 4 == k) & (grow > .02))
                for a, b, c, d, dark in parts:
                    color = v.pal.mix(tone, (0, 0, 0), 1 - dark) if dark < 1 else tone
                    v.rects(np.stack([x[own] + a * zz[own], hop[own] + b * zz[own], c * zz[own], d * zz[own]], 1).tolist(), color, 1)
            lit = np.flatnonzero(q > .8)
            v.rects([(a - 11 * z, b - 90 * z, 22 * z, 8 * z) for a, b in zip(x[lit].tolist(), hop[lit].tolist())], "accent", 1)
            for i in range(old, 2 * old + 1, max(1, old // 40)):
                if 0 < q[i] < .6:
                    v.spark(x[i], y[i] - 50 * z, 1 - q[i] / .6, .5)
        if n == N - 1 and f > .6:
            v.glow(0, 0, 200, .10 * step(f, .6, 1))
        v.tick(2 * n + (f > .04) + (f > .26), 0, 0, "marimba", .9, height=.12 + .062 * n)
        v.tick(n + f, 0, 0, "level", height=(n + f) / N)
        many = old + int((q[old:] > .7).sum())
        v.path(box(0, 143, 62, 17, 5), 0, "background", 1, closed=True, fill="background", fill_a=.8)
        v.words(0, 148, str(many), 14, "text", 1, align=.5)

    def limb(self, v, a, b, c, shell):
        v.path([a, b, c], 8, self.metal(v, .3), 1, cap=True)
        v.path([mid(a, b, .25), mid(a, b, .8)], 12, shell, 1, cap=True)
        v.path([mid(b, c, .25), mid(b, c, .7)], 12, shell, 1, cap=True)
        w = math.atan2(c[1] - b[1], c[0] - b[0])
        for s in (-1, 1):
            v.path([c, put([(6, s * 5)], *c, w)[0], put([(12, s * 3)], *c, w)[0]], 3.4, self.metal(v, .6), 1, cap=True)
        v.dot(*c, 4.4, self.metal(v, .6), 1)
        v.dot(*a, 8, self.metal(v, .4), 1)


class Gesture(Work):
    """Simple human signs: partners (two people take hands and grow old together), parent (a parent and a child hand in hand, while the child grows up and the parent grows old), grandparent (hand in hand with a grandchild), trophy (the winner lifts the cup), tea (water boils and is poured, the leaves open, steam rises)"""
    about = "being together, love, family, trust, generations (partners, parent, grandparent); success, an award, a goal that is reached (trophy); healing, comfort, care, patience, a pause, also for grave and personal topics (tea)"
    options = dict(what="partners")
    WHATS = ["partners", "parent", "grandparent", "trophy", "tea"]

    def who(self, family, k=0, age="adult"):
        return people.families(9, self.seed, self.audience)[family % 9].member(k, age)

    def older(self, v, x, y, h, coat, family, k, year, hands, **more):
        """Somebody who grows old while year goes from 0 to 1: the hair turns grey"""
        young, old = self.who(family, k, "adult"), self.who(family, k, "old")
        hair = tuple(a + (b - a) * year for a, b in zip(young[1], old[1]))
        person(v, x, y, h * (1 - .035 * year), coat, (young[0], hair, young[2]), hands, night=True, **more)

    def way(self, v, t, speed):
        """A path in the evening, which goes by"""
        ground, gone = 98.0, t * speed
        sun = 60 + 14 * self.p
        for k in range(4):
            v.glow(20, -4 + .4 * sun, 150 - 28 * k, .30)
        v.dot(20, -4 + .4 * sun, 25, v.pal.mix("accent", "text", .35), .95)
        for layer, (far, tone, high) in enumerate(((.10, .16, 34), (.25, .28, 20))):
            line = [(x, 58 + 16 * layer - high * (.5 + .3 * math.sin(.017 * (x + far * gone) + 2 * layer) + .2 * math.sin(.041 * (x + far * gone) + layer))) for x in np.linspace(-184, 184, 60)]
            v.path([(-184, ground)] + line + [(184, ground)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", tone))
        v.path([(-184, ground), (184, ground), (184, ground + 26), (-184, ground + 26)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "steel", .55))
        for k in range(60):                                              # stones and grass on the way
            x = (self.chance[k] * 400 - gone) % 400 - 200
            y = ground + 3 + 21 * self.chance[60 + k]
            a = step(184 - abs(x), 0, 24)
            if k % 3:
                v.dot(x, y, .7 + .8 * self.chance[120 + k], "silver", .45 * a)
            else:
                v.lines([((x + q, ground + 1), (x + 2.2 * q + math.sin(t + k), ground - 4 - 5 * self.chance[180 + k])) for q in (-1.5, 0, 1.5)], .9, v.pal.mix("main", "accent", .3), .8 * a)
        return ground + 13

    def leaves(self, v, t, a):
        """The years: leaves that the wind takes along"""
        for k in range(26):
            f = (t * (.10 + .05 * self.chance[300 + k]) + self.chance[330 + k]) % 1
            x, y = 200 - 400 * f, -110 + 190 * self.chance[360 + k] + 24 * math.sin(5 * f + 6 * self.chance[390 + k])
            v.path(put([(-3.4, 0), (0, -1.6), (3.4, 0), (0, 1.6)], x, y, 3 * t + k), 0, "accent", 1, closed=True, fill="accent" if k % 2 else "light", fill_a=.75 * a * math.sin(math.pi * f))

    def held(self, v, x, y, t, since):
        """Two hands that meet"""
        if since > 0:
            v.glow(x, y, 17, .55 * min(1, since * 3) * (.8 + .2 * math.sin(2 * t)))
            if since < 1.2:
                v.spark(x, y, 1 - since / 1.2, 1.5)

    def draw_partners(self, v, t):
        p = self.p
        near, year = step(p, .03, .20), step(p, .56, .84)
        meet = p - .20
        floor = self.way(v, max(0.0, t - .22 * self.seconds) * 1.0, 26 - 9 * year)
        self.leaves(v, t, math.sin(math.pi * year))
        d = 118 - 88 * near
        phase = (5.4 - 1.6 * year) * t
        reach = step(p, .13, .20)
        y = floor - 2
        bob = 1.0 * abs(math.sin(phase))
        a, b = (-d, y - bob), (d, y - bob)
        hand = (0.0, y - 58 - bob)
        for s, (x, y0), coat, k in ((-1, a, "light", 0), (1, b, "accent", 1)):
            inner = mid((-s * 16, -58), (hand[0] - x, hand[1] - y0), reach)
            outer = (s * (17 + 3 * math.sin(phase + s)), -58 + 2 * math.cos(phase))
            self.older(v, x, y0, (136, 130)[k], v.pal.mix(coat, "background", .12), 0, k, year, (outer, inner) if s < 0 else (inner, outer), look=-s if p < .5 or p > .86 else 1, walk=phase + (k and 1.1))
        self.held(v, *hand, t, meet * self.seconds)

    def draw_parent(self, v, t):
        p = self.p
        year = step(p, .30, .82)
        floor = self.way(v, t, 24)
        self.leaves(v, t, math.sin(math.pi * year))
        phase, y = 5.2 * t, floor - 2
        x0, x1 = -27.0, 22.0 + 7 * year
        high = 76 + 62 * year                                            # the child grows
        bob = 1.0 * abs(math.sin(phase))
        hand = (x1 - 17 - 5 * year, y - bob - (47 + 11 * year))
        out = lambda s, h: (s * (17 + 3 * math.sin(phase + s)), -.42 * h + 2 * math.cos(phase))
        self.older(v, x0, y - bob, 138, v.pal.mix("light", "background", .12), 1, 0, year, (out(-1, 138), (hand[0] - x0, hand[1] - y + bob)), look=1, walk=phase)
        child = self.who(1, 2, "child")
        grown = step(year, .45, .55)
        for a, small in ((1 - grown, True), (grown, False)):
            if a > 0:
                person(v, x1, y - bob, high, "accent", child, ((hand[0] - x1, hand[1] - y + bob), out(1, high) if not small else (.18 * high, -.40 * high)), look=-1, child=small, walk=phase * (1.4 - .4 * year), a=a, night=True)
        self.held(v, *hand, t, t - .3)

    def draw_grandparent(self, v, t):
        floor = self.way(v, t, 13)
        phase, y = 3.0 * t, floor - 2
        x0, x1, bob = -20.0, 30.0, .8 * abs(math.sin(3.0 * t))
        hop = 5 * max(0.0, math.sin(2 * phase)) ** 2 * step(math.sin(.7 * t), .2, .5)
        hand = (9.0, y - 47 - .5 * hop)
        stick = (-34 + 5 * math.sin(phase), -52)
        v.path([(x0 + stick[0], y + stick[1]), (x0 + stick[0] - 3 + 7 * math.sin(phase), y)], 2.6, self.wood(v, .2), 1, cap=True)
        v.path(arc(x0 + stick[0] + 4, y + stick[1], 4, math.pi, TAU, n=9), 2.6, self.wood(v, .2), 1, cap=True)
        person(v, x0, y - bob, 128, v.pal.mix("main", "text", .15), self.who(2, 0, "old"), (stick, (hand[0] - x0, hand[1] - y + bob)), look=1, walk=phase, night=True)
        person(v, x1, y - hop, 76, "accent", self.who(2, 2, "child"), ((hand[0] - x1, hand[1] - y + hop), (15, -34 - 1.6 * hop)), look=-1, child=True, walk=2 * phase, night=True)
        self.held(v, *hand, t, t - .3)

    def cup(self, v, x, y, z, t, a=1.0):
        """The award: its foot stands at (x, y)"""
        gold, deep = v.pal.mix("accent", (1, .82, .35), .45), v.pal.mix("accent", (.45, .25, .05), .55)
        to = lambda q: [(x + z * p[0], y + z * p[1]) for p in q]
        for s in (-1, 1):
            v.path(to([(s * (17 + 13 * math.sin(math.pi * q) ** .8), -55 + 27 * q) for q in np.linspace(0, 1, 15)]), 3.2 * z, deep, a, cap=True)
        bowl = [(20 * (1 - q ** 3.2 * .80), -60 + 36 * q) for q in np.linspace(0, 1, 15)]
        body = bowl + [(3.4, -22), (3.0, -13), (10, -9), (11, -7), (-11, -7), (-10, -9), (-3.0, -13), (-3.4, -22)] + [(-p, q) for p, q in bowl[::-1]]
        v.path(to(body), .8, v.pal.mix(gold, "text", .5), a, closed=True, fill=gold, fill_a=a)
        v.path(to([(p * .96, q) for p, q in bowl] + [(p * .45, q) for p, q in bowl[::-1]]), 0, deep, 1, closed=True, fill=deep, fill_a=.45 * a)
        v.path(to([(-p * .72, q + 2) for p, q in bowl[:12]]), 2.4 * z, v.pal.mix(gold, "text", .75), .8 * a, cap=True)
        v.path(to(arc(0, -60, 20, q=.16)), .9, v.pal.mix(gold, "text", .5), a, closed=True, fill=deep, fill_a=a)
        v.path(to(box(0, -3.5, 28, 7, 1)), .7, "silver", a, closed=True, fill=v.pal.mix("steel", (0, 0, 0), .5), fill_a=a)
        star = [((7 if k % 2 == 0 else 3) * math.sin(k * math.pi / 5), -43 - (7 if k % 2 == 0 else 3) * math.cos(k * math.pi / 5)) for k in range(10)]
        v.path(to(star), 0, "text", 1, closed=True, fill=v.pal.mix(gold, "text", .75), fill_a=.9 * a)

    def draw_trophy(self, v, t):
        p, floor = self.p, 126.0
        up, joy = step(p, .26, .42), step(p, .40, .46)
        after = (p - .42) * self.seconds
        v.path([(-172, floor), (172, floor)], 1.2, "steel", .6)
        for s in (-1, 1):                                                # the light on them
            sway = .05 * math.sin(.5 * t + s)
            q = [(s * 150, -150), (s * 158, -150), (60 * sway + s * 34 - s * 70, floor), (60 * sway + s * 34 + s * 20, floor)]
            v.path(q, 0, "text", 1, closed=True, fill=v.pal.mix("accent", "text", .6), fill_a=.05 + .06 * joy)
        spots = ((-74, 34, "2", "main", 3), (74, 24, "3", "light", 4), (0, 56, "1", "accent", 5))
        hop = 6 * abs(math.sin(5.2 * t)) * joy * math.exp(-max(0.0, after) / 5)
        for n, (x, h, name, coat, k) in enumerate(spots):
            come = step(p, .02 + .05 * n, .09 + .05 * n)
            v.path(box(x, floor - h / 2, 70, h, 1.5), .9, "light", .8, closed=True, fill=v.pal.mix("field", "steel", .35 + .15 * (n == 2)))
            v.path([(x - 35, floor - h), (x + 35, floor - h)], 2.2, "light", .9)
            v.words(x, floor - h / 2 + 7, name, 20, "text", .85, bold=True, align=.5)
            if come <= 0:
                continue
            high, top = 104, floor - h
            who, coat = self.who(k), v.pal.mix(coat, "background", .10)
            if n < 2:                                                    # they clap, and are glad too
                c = joy * abs(math.sin(7.5 * t + n))
                hands = ((-4 - 9 * c, -66 + 12 * (1 - joy) + 4 * joy), (4 + 9 * c, -66 + 12 * (1 - joy) + 4 * joy))
                person(v, x, top, high, coat, who, hands, look=1 if n == 0 else -1, a=come, night=True)
            else:
                y = -52 - 72 * up
                person(v, x, top - hop, high, coat, who, ((-15, y), (15, y)), look=0, a=come, night=True)
                self.cup(v, x, top - hop + y + 10 - 0 * up, .92, t, come)
                shine = (x + 6, top - hop + y - 34)
                v.glow(*shine, 60, .45 * joy)
        if after > 0:
            v.spark(0, floor - 56 - 124 - 24, math.exp(-after / 1.2) * min(1, after / .05), 2.8)
            for k in range(16):                                          # cameras
                q = (t * .8 + self.chance[k] * 7) % 7 - 6.2
                if 0 < q < .8:
                    x = -165 + 330 * self.chance[20 + k]
                    if abs(x) > 105 or self.chance[40 + k] > .5:
                        v.spark(x, -40 + 130 * self.chance[60 + k] if abs(x) > 105 else -128 + 24 * self.chance[60 + k], 1 - q / .8, .9, "text")
            for k in range(90):                                          # paper, which falls with the drag of the air
                late = after - 2.2 * self.chance[100 + k]
                if late > 0:
                    speed = 24 + 20 * self.chance[200 + k]
                    y = -156 + speed * late
                    x = -170 + 340 * self.chance[300 + k] + 9 * math.sin(2.2 * late + k)
                    if y > floor - 1:
                        y = floor - 1
                    w = 5 * late * (self.chance[400 + k] - .5) + k
                    flat = abs(math.cos(3.4 * late + k)) if y < floor - 1 else .4
                    v.path(put([(-2.6, -1.7 * flat), (2.6, -1.7 * flat), (2.6, 1.7 * flat), (-2.6, 1.7 * flat)], x, y, w), 0, "accent", 1, closed=True, fill=("accent", "light", "main", "text")[k % 4], fill_a=.9)

    def draw_tea(self, v, t):
        v = self.smaller(v, 0, -34, 1.06)
        p, table = self.p, 92.0
        hot, lift, pour, back = step(p, .02, .20), step(p, .21, .28), step(p, .28, .31) * (1 - step(p, .42, .45)), step(p, .45, .53)
        level = step((p - .295) / .14, 0, 1)
        drawn = 1 - math.exp(-max(0.0, p - .33) / .16)                    # the color that the leaves have given
        clay, iron = v.pal.mix("steel", "accent", .25), v.pal.mix("steel", "background", .35)
        self.board(v, -170, table, 170, table + 16, 4)
        cx, wide, low, high = 74.0, 44.0, table - 4, table - 74           # the glass
        bend = lambda y: wide * (.80 + .20 * ((low - y) / (low - high)) ** .7)
        # the warmth at the end
        calm = step(p, .72, .95)
        v.glow(cx, low - 36, 120, .42 * calm * (.85 + .15 * math.sin(.8 * t)))
        # the burner, and the kettle on it
        kx, ky = -74.0, table - 40
        v.path(box(kx, table - 5, 62, 10, 3), .7, "light", .7, closed=True, fill=iron)
        fire = 1 - step(p, .20, .24)
        for k in range(5):
            x, h = kx - 20 + 10 * k, 8 + 2.5 * math.sin(9 * t + 2 * k)
            v.path([(x - 3, table - 11), (x - 1.5, table - 11 - h * .6), (x, table - 11 - h), (x + 1.5, table - 11 - h * .6), (x + 3, table - 11)], 0, "light", 1, closed=True, fill="accent", fill_a=.85 * fire)
        v.glow(kx, table - 14, 34, .5 * fire)
        up = lift * (1 - back)
        x, y = kx + 72 * up, ky - 74 * up
        turn = .62 * pour
        shake = .5 * math.sin(38 * t) * hot * (1 - lift)
        to = lambda q: put(q, x, y + shake * .4, turn)
        v.path(to([(30, -2), (42, -8), (50, -24), (58, -27)]), 8, iron, 1, cap=True)
        v.path(to([(-34 * math.cos(w) * (1 if math.sin(w) > 0 else 1.0), -24 * math.sin(w)) for w in np.linspace(0, math.pi, 21)] + [(33, 12), (24, 20), (-24, 20), (-33, 12)]), .9, "light", .85, closed=True, fill=iron)
        v.path(to(arc(0, -14, 30, math.pi * 1.12, math.pi * 1.88, 1.25)), 4.5, clay, 1, cap=True)
        lid = -1.8 * max(0.0, math.sin(23 * t)) * step(hot, .75, 1) * (1 - lift)
        v.path(to([(-15, -22 + lid), (-9, -27 + lid), (9, -27 + lid), (15, -22 + lid)]), .7, "light", .9, closed=True, fill=clay)
        v.dots(to([(0, -30 + lid)]), 3, "accent", 1)
        v.tick(step(p, .15, .20) * 9 if p < .21 else 9, kx, ky, "card", .35, height=.7)
        spout = to([(59, -27)])[0]
        for k in range(16):                                              # it boils
            f = (t * .55 + self.chance[k]) % 1
            a = .20 * math.sin(math.pi * f) * step(hot, .5, 1) * (1 - lift * .6) * (1 - back)
            v.dot(spout[0] + 4 + 10 * f + 5 * math.sin(4 * f + k), spout[1] - 6 - 44 * f, 3 + 7 * f, "text", a * .6)
        # the water that falls
        top = low - 58 * level
        if pour > .02:
            end = min(1.0, max(0.0, (p - .285) / .012))
            goal = (cx - 6, top)
            line = [(spout[0] + (goal[0] - spout[0]) * q ** .6, spout[1] + (goal[1] - spout[1]) * q * q) for q in np.linspace(0, end, 18)]
            v.path(line, 3.6 * pour, v.pal.mix("light", "text", .4), .8, cap=True)
            if end >= 1:
                v.spark(goal[0], goal[1], .55 * pour, .8, "text")
        # the tea
        if level > .01:
            tone = v.pal.mix(v.pal.mix("light", "background", .55), v.pal.mix("accent", (.62, .28, .10), .35), 1 - math.exp(-2.2 * drawn * .9))
            sides = [(-bend(q) + 2, q) for q in np.linspace(top, low - 2, 9)]
            v.path([(cx + a, b) for a, b in sides] + [(cx - a, b) for a, b in sides[::-1]], 0, tone, 1, closed=True, fill=tone, fill_a=.78)
            v.path([(cx + bend(top) * .95 * math.cos(w), top + 3.2 * math.sin(w)) for w in np.linspace(0, TAU, 41)], 1, v.pal.mix(tone, "text", .5), .9, closed=True, fill=v.pal.mix(tone, "text", .18), fill_a=.9)
        # the leaves: rolled at first; they whirl, open, and sink
        for k in range(15):
            q, s = self.chance[40 + 4 * k:][:4], self.chance[140 + 3 * k:][:3]
            opened = step(p, .34 + .22 * q[0], .56 + .24 * q[0])
            wet = step(level, .1, .8)
            sink = step(p, .44 + .30 * q[1], .72 + .24 * q[1])
            whirl = wet * (1 - .92 * step(p, .42, .72))
            lx = (-26 + 52 * q[2]) * (.7 + .3 * wet) + 9 * whirl * math.sin(5.0 * t + 6 * q[3]) + 1.5 * math.sin(.7 * t + k)
            ly = low - 5 - 3 * q[3] - wet * (1 - sink) * (52 * level * (.35 + .6 * q[1])) + 5 * whirl * math.cos(4.1 * t + 5 * q[2])
            lx = max(-bend(ly) + 8, min(bend(ly) - 8, lx))
            long, w = 4 + 9 * opened, TAU * s[0] * (1 - .6 * sink) + .5 * math.sin(.6 * t + k) * wet + 1.2 * whirl * t * (.5 - s[1])
            half = [(long * a, (1.9 + 1.7 * opened) * math.sin(math.pi * (a + 1) / 2) ** .8 * b + (1 - opened) * 1.5 * math.sin(3 * a)) for a, b in [(a, 1) for a in np.linspace(-1, 1, 9)] + [(a, -1) for a in np.linspace(1, -1, 9)]]
            green = v.pal.mix((.33, .44, .20), "accent", .15 + .2 * s[2])
            give = opened * (1 - step(p, .62, .9))
            for j in range(3):                                           # its color goes into the water
                f = (t * .22 + j / 3 + s[1]) % 1
                v.dot(cx + lx + 5 * math.sin(3 * f + k), min(low - 5, ly + 14 * f - 4), 3 + 8 * f, "accent", .17 * give * math.sin(math.pi * f))
            v.path(put(half, cx + lx, ly, w), .4, v.pal.mix(green, (0, 0, 0), .4), 1, closed=True, fill=green)
            v.path(put([(-long, 0), (long, 0)], cx + lx, ly, w), .5, v.pal.mix(green, "text", .4), .7 * opened)
            fresh = (p - .56 - .24 * q[0]) * self.seconds
            if 0 < fresh < 1:
                v.spark(cx + lx, ly, .6 * (1 - fresh), .7)
        glass = [(cx - bend(q), q) for q in np.linspace(high, low, 11)] + [(cx + bend(q), q) for q in np.linspace(low, high, 11)]
        v.path(glass, 1.5, "text", .75, cap=True)
        v.path([(cx + bend(high) * math.cos(w), high + 3.6 * math.sin(w)) for w in np.linspace(0, TAU, 41)], 1.0, "text", .7, closed=True)
        v.path([(cx + bend(high + 14) - 1, high + 14), (cx + 64, high + 18), (cx + 64, high + 42), (cx + bend(high + 48) - 1, high + 48)], 3.4, "text", .45, cap=True)
        v.path([(cx - bend(q) + 6, q) for q in np.linspace(high + 10, low - 14, 9)], 1.8, "text", .28, cap=True)
        # steam: a few threads, slow
        a = step(p, .34, .46)
        for k in range(4):
            line = []
            for q in np.linspace(0, 1, 26):
                line.append((cx - 22 + 14 * k + (3 + 15 * q) * math.sin(3.4 * q - .55 * t + 1.7 * k), high - 6 - 92 * q))
            for i in range(0, 24, 2):
                f = i / 24
                v.path(line[i:i + 3], 3.2 + 5 * f, "text", a * .15 * math.sin(math.pi * (f * .92 + .06)) * (.6 + .4 * math.sin(.9 * t + 2 * k - 3 * f)), cap=True)


def chip_layers():
    """[(kind, height of its floor, its own height, [(x, y, width, depth)])], from the silicon up"""
    fins = [(-84, -80 + 17 * k, 168, 4) for k in range(10)]
    gates = [(-72 + 30 * k, -86, 8, 172) for k in range(6)]
    pins = [(-72 + 30 * k + 15, -80 + 34 * j, 5, 5) for k in range(5) for j in range(5)]
    first = [(-86, -80 + 34 * j - 2, 172, 8) for j in range(5)]
    more = [(-66 + 44 * k, -80 + 34 * j, 6, 5) for k in range(4) for j in range(5) if (k + j) % 2 == 0]
    second = [(-68 + 44 * k, -86, 10, 172) for k in range(4)]
    last = [(-68 + 88 * k + 2, -44 + 68 * j, 6, 6) for k in range(2) for j in range(2)]
    power = [(-86, -50 + 68 * j, 172, 18) for j in range(2)]
    return [("fin", -2, 5, fins), ("gate", -2, 10, gates), ("via", 3, 13, pins), ("wire", 16, 5, first), ("via", 21, 9, more), ("wire", 30, 5, second), ("via", 35, 9, last), ("power", 44, 7, power)]


def test():
    way = [depth(n, 5) for n in range(6)]
    steps = np.diff(way)
    assert way[-1] == 1 and all(a > b for a, b in zip(steps, steps[1:]))
    assert np.allclose(np.diff(np.square(way)), np.diff(np.square(way))[0])                 # the same energy each time
    for s in (6.0, 12, 16, 24, 40):
        n, long = blows(s)
        assert 3 <= n <= 7 and abs(long * (n + 1) * len(NAILS) - .93 * s) < 1e-9
    T, H, S, L, parted, over = ascent()
    assert np.diff(H[:1000]).min() > 0 and 1.2e5 < H[-1] < 4e5, H[-1]
    assert abs(S[-1] / math.sqrt(G * EARTH ** 2 / (EARTH + H[-1])) - 1) < .01, S[-1]          # it goes around the Earth
    assert 100 < parted < 250 and 300 < over < 800, (parted, over)
    assert abs(horizon(4e5, 0, 1) - math.sqrt((1 + 4e5 / EARTH) ** 2 - 1)) < 1e-9 and horizon(0, 50, 1) == 0
    assert [dilution(k, 3) for k in range(5)] == [1, .5, .25, .125, 0]
    # a layer of the chip stands on what is below it: each contact is over and under a wire
    a = {n: x[3] for n, x in enumerate(chip_layers())}
    meets = lambda p, q: p[0] < q[0] + q[2] and q[0] < p[0] + p[2] and p[1] < q[1] + q[3] and q[1] < p[1] + p[3]
    for pins, under, above in ((2, 0, 3), (4, 3, 5), (6, 5, 7)):
        for p in a[pins]:
            assert any(meets(p, q) for q in a[under]) and any(meets(p, q) for q in a[above]), (pins, p)
    # all of them can be drawn at any time and with any length
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for q in [k(dict(what=w), Rng(5)) for k in (Work, Gesture) for w in k.WHATS]:
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 30):
                    q.draw(v, float(t), .5)
    print(f"work all right: orbit at {H[-1]:.3g} m after {over:.0f} s, stages part after {parted:.0f} s")


if __name__ == "__main__":
    test()
