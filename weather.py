"""Weather in a scene, as the narration brings it: "weather": ["wind", "rain", "winter", "spring"]; each begins when its word is spoken, or in even steps.

Wind bends what stands in it. Rain makes things grow. Winter covers them with snow and puts them to sleep, and spring wakes them, and they grow on.
All states are leaky integrators, computed once in steps of 1/20 s, so that every moment can be drawn alone.
"""
import math

import numpy as np

from forms import many
from pictures import Picture
from stage import pink, step

KINDS = ["wind", "rain", "storm", "winter", "spring", "sun", "autumn", "calm"]
STEP = 1 / 20
SPOKEN = dict(wind="wind|winds|windy|breeze|blow|blows|blew", rain="rain|rains|rained|raining|rainy|water|shower", storm="storm|storms|stormy|thunder|hurricane", winter="winter|snow|snows|cold|frost|freezes|frozen|sleep|sleeps|hibernate|hibernates|hibernation",
              spring="spring|wake|wakes|awake|awakens|thaw|thaws|again", sun="sun|sunny|sunshine|summer|warm|warmth", autumn="autumn|fall|falls|leaves", calm="calm|still|quiet|silence")


class Weather:
    def __init__(self, kinds, cues, seconds, r):
        n = int((seconds + 12) / STEP)
        begin = []
        for j, k in enumerate(kinds):
            cue = cues[j] if cues and j < len(cues) else None
            at = (seconds * j / len(kinds) if j else -4) if cue is None else cue - .3
            begin.append(max(at, begin[-1] + 1.0 if begin else -4))
        goal = {k: np.zeros(n) for k in ("wind", "rain", "snow", "cold", "warm", "fade")}
        for j, k in enumerate(kinds):
            a, b = int(max(0, begin[j]) / STEP), int(max(0, begin[j + 1]) / STEP) if j + 1 < len(kinds) else n
            for q, x in dict(wind=dict(wind=1, warm=.4), rain=dict(rain=1, warm=.6, wind=.25), storm=dict(wind=1.5, rain=1.2, warm=.3), winter=dict(snow=1, cold=1, wind=.2), spring=dict(warm=1, wind=.15),
                             sun=dict(warm=1, wind=.1), autumn=dict(wind=.6, fade=1, warm=.1), calm=dict(warm=.4))[k].items():
                goal[q][a:b] = x
        self.wind, self.rain, self.snow, self.cold, self.fade = [self.leaky(goal[k], tau) for k, tau in (("wind", .9), ("rain", .6), ("snow", .9), ("cold", 1.3), ("fade", 1.5))]
        self.awake = 1 - np.clip(self.cold, 0, 1) ** .7
        rate = (.02 + .16 * goal["rain"] + .10 * goal["warm"]) * self.awake * min(1.6, max(.6, 24 / seconds))
        grown, leaf, g, f = np.zeros(n), np.zeros(n), .10, .10
        for i in range(n):                                   # growth goes on where it was; the leaves come and go
            g += STEP * rate[i] * (1.05 - g)
            f += STEP * (.55 * self.awake[i] * (1 - f) * (1 - goal["fade"][i]) - .9 * (self.cold[i] + .35 * goal["fade"][i]) * f)
            grown[i], leaf[i] = g, f
        self.grown, self.leaf = grown, leaf
        self.lying = self.leaky(np.minimum(1, goal["snow"]), 3.0)        # snow on the ground
        self.clock = np.cumsum(.15 + .85 * self.awake) * STEP            # time as sleepers feel it
        self.grains = many(r, 260, 5)

    @staticmethod
    def leaky(x, tau):
        out, y, k = np.zeros(len(x)), 0.0, STEP / tau
        for i, q in enumerate(x):
            y += k * (q - y)
            out[i] = y
        return out

    def at(self, what, t):
        x = getattr(self, what)
        q = min(len(x) - 1.001, max(0, t / STEP))
        i = int(q)
        return float(x[i] + (x[i + 1] - x[i]) * (q - i))

    def gust(self, t, x):
        """The wind at a place, 1/f in time; it comes from the left"""
        s = t - np.asarray(x) / 150
        return self.at("wind", t) * (.62 + .30 * np.sin(1.9 * s) + .22 * np.sin(4.3 * s + 1) + .16 * np.sin(8.1 * s + 2) + .3 * pink(.7 * t, 4))

    def draw(self, v, t, floor=130):
        wind, rain, snow = self.at("wind", t), self.at("rain", t), self.at("snow", t)
        q = self.grains
        if rain > .02:
            k = q[:int(170 * min(1.4, rain))]
            f = (k[:, 1] + t * (.95 + .35 * k[:, 2])) % 1
            slant = .10 + .45 * wind
            y = -200 + f * (floor + 200)
            x = (k[:, 0] - .5) * 760 + slant * (y - floor)
            long = 8 + 9 * k[:, 2]
            for a, on in ((.30, k[:, 3] < .6), (.55, k[:, 3] >= .6)):
                v.lines([((p, s), (p + slant * d, s + d)) for p, s, d in zip(x[on].tolist(), y[on].tolist(), long[on].tolist())], .6, "light", a * min(1, rain))
            for n in range(5):                               # drops that are heard: a light where they meet the ground
                s = t * 1.25 + n / 5
                a, b = math.floor(s), s % 1
                p = (math.sin(12.9898 * (a * 5 + n + 1)) * 43758.5453) % 1
                x0, e = (p - .5) * 330, math.exp(-b / .22) * min(1, rain)
                ring = [(x0 + (3 + 20 * b) * math.cos(w), floor + 2 + (1 + 5 * b) * math.sin(w)) for w in np.linspace(0, 2 * math.pi, 21)]
                v.path(ring, .6, "light", .7 * (1 - b) * min(1, rain), closed=True)
                v.spark(x0, floor, .75 * e, .6, "light")
        if snow > .02:
            k = q[:int(230 * min(1, snow))]
            f = (k[:, 1] + t * (.075 + .05 * k[:, 2])) % 1
            y = -200 + f * (floor + 200)
            x = (k[:, 0] - .5) * 700 + 9 * np.sin(1.1 * t + 6.28 * k[:, 3]) + 60 * wind * f
            for a, b, r in ((0, .5, .8), (.5, .85, 1.3), (.85, 1, 2.0)):
                on = (k[:, 4] >= a) & (k[:, 4] < b)
                v.dots(np.column_stack([x, y])[on].tolist(), r, "text", .75 * min(1, snow))
        if wind > .15:                                       # the air itself: long thin lines, and a few leaves
            for n in range(7):
                f = (q[n, 0] + t * (.16 + .10 * q[n, 1])) % 1
                x, y0 = -330 + 760 * f, -140 + 230 * q[n, 2]
                line = [(x - s, y0 + 7 * math.sin(.022 * (x - s) + 6 * q[n, 3]) + 4 * math.sin(.05 * (x - s) + t)) for s in range(0, 90, 10)]
                v.path(line, .7, "silver", .38 * min(1, wind - .1) * math.sin(math.pi * f))
            for n in range(8, 8 + int(9 * min(1.5, wind) * (.4 + self.at("fade", t)))):
                f = (q[n, 0] + t * (.11 + .09 * q[n, 1])) % 1
                x, y = -330 + 720 * f, -60 + 170 * q[n, 2] + 26 * math.sin(3 * t * q[n, 3] + 9 * f)
                a = 5 * t * (q[n, 4] - .5) + 7 * f
                v.path([(x + 4 * math.cos(a), y + 4 * math.sin(a)), (x - 1.4 * math.sin(a), y + 1.4 * math.cos(a)), (x - 4 * math.cos(a), y - 4 * math.sin(a)), (x + 1.4 * math.sin(a), y - 1.4 * math.cos(a))],
                       .4, "accent", .8 * math.sin(math.pi * f), closed=True, fill="accent", fill_a=.7 * math.sin(math.pi * f))


def cued(kinds, pieces, start):
    """When each kind of weather is spoken of"""
    import re
    out, after = [], -1.0
    for k in kinds:
        found = [x["start"] + (x["end"] - x["start"]) * m.start() / max(1, len(x["text"])) - start for x in pieces for m in re.finditer(r"\b(" + SPOKEN[k] + r")\b", x["text"].lower())]
        found = [t for t in found if t > after]
        out.append(found[0] if found else None)
        after = found[0] if found else after
    return out


class Garden(Picture):
    """Plants that grow branch by branch. With "weather" in the scene they sway in the wind, grow in the rain, sleep in winter and wake in spring"""
    about = ("growth, patience, seasons, care, a start-up, learning, rest and return, anything that sleeps for a time and goes on; give the scene a 'weather': some of wind, rain, storm, winter, spring, sun, autumn, calm, "
             "in the order in which the narration names them")
    options = dict(plants=["tree", "flower", "grass", "fern"])
    least = dict(plants=(1, 7))
    seconds, weather = 16.0, None
    SORTS = ["tree", "flower", "grass", "fern", "sprout", "bush", "willow"]

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        return out or [f"garden: '{p}' is not one of {', '.join(cls.SORTS)}" for p in given.get("plants", []) if p not in cls.SORTS]

    def make(self, r):
        n = len(self.plants)
        self.some = []
        for k, sort in enumerate(self.plants):
            x = (k + .5 - n / 2) * 290 / n + r.uniform(-8, 8)
            self.some.append((sort, x, self.build(sort, r, 1.0 if n < 4 else .86)))
        self.blades = [(r.uniform(-175, 175), r.uniform(6, 19), r.uniform(-.3, .3), r.uniform(0, 6)) for _ in range(90)]

    def build(self, sort, r, size):
        """Pieces (mother, angle to it, length, born 0..1, takes, thickness, leaf: 0 none, 1 leaf, 2 blossom)"""
        out = []

        def add(mother, angle, long, born, takes, thick, leaf=0):
            out.append((mother, angle, long * size, born, takes, thick, leaf))
            return len(out) - 1

        def tree(mother, level, most, long, born, spread, droop):
            for side in range(2 if level > 1 or r.below(3) else 3):
                a = (side * 2 - 1 if side < 2 else 0) * spread * r.uniform(.6, 1.25) + droop
                i, last = mother, level == most
                for part in range(2):
                    i = add(i, a if part == 0 else r.uniform(-.14, .14) + droop * .5, long * .5 * r.uniform(.8, 1.15), born + .05 * part, .14, 3.4 * .62 ** level, 1 if level >= most - 3 else 0)
                if not last:
                    tree(i, level + 1, most, long * .76, born + .15, spread, droop)
        if sort in ("tree", "willow", "bush"):
            i = -1
            trunk = 1 if sort == "bush" else 4
            for k in range(trunk):
                i = add(i, r.uniform(-.07, .07), 15 if sort != "bush" else 6, .04 * k, .12, 4.2 - .4 * k)
            tree(i, 1, *dict(tree=(6, 34, .16, .54, 0), willow=(5, 40, .14, .60, .10), bush=(5, 24, .10, .55, 0))[sort])
        elif sort == "flower":
            i = -1
            for k in range(9):
                i = add(i, r.uniform(-.06, .08), 10.5, .07 * k, .10, 1.7 - .1 * k)
                if k in (2, 4, 6):
                    s = 1 if k == 4 else -1
                    j = add(i, s * .9, 10, .07 * k + .1, .16, .9, 1)
                    add(j, -s * .3, 9, .07 * k + .17, .16, .8, 1)
            add(i, 0, 2, .70, .2, 1, 2)
        elif sort == "fern":
            for side in (-1, 0, 1):
                i = -1
                for k in range(13):
                    i = add(i, side * (.42 if k == 0 else .075) + r.uniform(-.02, .02), 8.2 * (1 - .035 * k), .055 * k, .1, 1.5 - .08 * k)
                    for s in (-1, 1):
                        add(i, s * 1.05, (13 - k) * 1.25 + 1, .055 * k + .10, .2, .8, 1)
        else:                                                # grass, sprout
            for k in range(9 if sort == "grass" else 1):
                i = -1
                for m in range(7):
                    i = add(i, r.uniform(-.35, .35) * (m == 0) + r.uniform(-.09, .09), r.uniform(8, 12) if sort == "grass" else 8, .1 * m, .15, 1.3 - .1 * m)
                if sort == "sprout":
                    for s in (-1, 1):
                        j = add(i, s * .8, 13, .6, .2, 1, 1)
                        add(j, s * .3, 10, .7, .2, .8, 1)
                elif k % 3 == 0:
                    add(i, 0, 2, .8, .15, .8, 2)
        return out

    def draw(self, v, t, u):
        w, floor = self.weather, 128
        grown = w.at("grown", t) if w else .08 + .95 * step(u, -.02, .85)
        leaf = w.at("leaf", t) if w else step(u, .1, .5)
        cold, fade, lying = (w.at("cold", t), w.at("fade", t), w.at("lying", t)) if w else (0, 0, 0)
        clock = w.at("clock", t) if w else t
        green = v.pal.mix(v.pal.mix("main", "accent", .75 * min(1, fade)), "steel", .6 * min(1, cold))
        wood = v.pal.mix(v.pal.mix("steel", "silver", .45), "text", .5 * lying)
        blossoms = []
        for n, (sort, x0, parts) in enumerate(self.some):
            gust = float(w.gust(t, x0)) if w else 0.0
            at, turn, lines, leaves = [], [], {}, []
            for k, (mother, angle, long, born, takes, thick, kind) in enumerate(parts):
                g = min(1, max(0, (grown - born) / takes)) if grown > born else 0
                mx, my = at[mother] if mother >= 0 else (x0, floor)
                b = turn[mother] if mother >= 0 else 0.0
                soft = .055 / max(.5, thick) * (1.0 if sort in ("tree", "bush") else 1.5)
                b += angle * (.35 + .65 * g) + soft * (gust * 1.7 + .30 * math.sin(.9 * clock + .4 * k + n)) + .035 * min(1, cold) * (1 if angle > 0 else -1) * (kind > 0 or sort in ("flower", "fern"))
                if sort == "willow" and thick < 1.4:         # its twigs hang down
                    b += (.55 if b > 0 else -.55) * g
                b = max(-2.9, min(2.9, b))
                q = long * g
                p = mx + q * math.sin(b), my - q * math.cos(b)
                at.append(p)
                turn.append(b)
                if g <= 0:
                    continue
                if kind < 2:
                    lines.setdefault(round(thick * (.35 + .65 * min(1, grown * 1.1)), 1), []).append(((mx, my), p))
                if kind == 1 and leaf > .03:
                    leaves.append((p, b, g * leaf))
                if kind == 2:
                    blossoms.append((p, g * max(.12, leaf), n + k))
            for thick, some in lines.items():
                v.lines(some, max(.5, thick), wood if thick > 1.1 else v.pal.mix(wood, green, .6), .95)
            big = 3.3 if sort in ("tree", "bush", "willow") else 3.6
            for m in range(3):                               # the leaves in three greens
                some = leaves[m::3]
                color = (green, v.pal.mix(green, "light", .45), v.pal.mix(green, "accent", .22))[m]
                for lo, hi in ((0, .5), (.5, 9)):
                    these = [q for q in some if lo <= q[2] < hi]
                    s = .3 if hi < 1 else leaf
                    v.dots([(p[0] + .3 * big * s * math.sin(b + .5), p[1] - .3 * big * s * math.cos(b + .5)) for p, b, _ in these], big * .40 * s, color, .9)
                    v.lines([((p[0], p[1]), (p[0] + big * s * math.sin(b + .5), p[1] - big * s * math.cos(b + .5))) for p, b, _ in these], big * .38 * s, color, .9)
            if lying > .1:                                   # snow on the branches
                some = [((a[0], a[1] - 1.2), (b[0], b[1] - 1.2)) for thick, q in lines.items() if thick > .7 for a, b in q if abs(b[0] - a[0]) > .5 * abs(b[1] - a[1])]
                v.lines(some, 1.5, "text", .85 * lying)
        for (x, y), s, n in blossoms:
            sway = .3 * math.sin(clock + n)
            for k in range(8):
                a = k * math.pi / 4 + sway
                v.lines([((x, y), (x + 8.5 * s * math.cos(a), y + 8.5 * s * math.sin(a)))], 3.6 * s, v.pal.mix("accent", "light", .25 * (k % 2)), .9)
            v.spark(x, y, (.55 + .25 * math.sin(1.1 * t + n)) * s, .8 * s)
        ground = [(x, floor + 1.6 * math.sin(.03 * x) + 1.2 * math.sin(.071 * x + 2)) for x in range(-190, 191, 10)]
        some = []
        for x, h, a, phase in self.blades:
            b = a + (.045 * float(w.gust(t, x)) * 6 if w else 0) + .05 * math.sin(clock + phase)
            h *= .3 + .7 * min(1, grown * 1.3) * (1 - .55 * min(1, cold))
            some.append(((x, floor + 1), (x + h * math.sin(b), floor + 1 - h * math.cos(b))))
        v.lines(some, .9, v.pal.mix(green, "steel", .4), .85)
        v.path(ground, 1.0, "steel", 1)
        if lying > .02:
            v.path([(x, y - 6 * lying - 2 * lying * math.sin(.05 * x)) for x, y in ground] + [(x, y + 1) for x, y in reversed(ground)], .5, "text", .9 * lying, closed=True, fill=v.pal.mix("background", "text", .8), fill_a=.95)
        if cold > .5:                                        # they are not dead: a small light in each root
            for n, (_, x, _) in enumerate(self.some):
                v.glow(x, floor - 3, 16, .5 * (cold - .5) * (1 + .5 * math.sin(.8 * t + n)))
