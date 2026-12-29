"""The picture "insects": small animals, each for a feeling of its own.

  ladybug  summer, a small beautiful moment: it climbs a blade of grass from dewdrop to dewdrop. The blade bends under it as a beam does (Euler and Bernoulli), and swings back when it flies away
  ants     work: they find the shorter one of two ways, though none of them knows it. Each one leaves a scent, which evaporates, and follows the stronger one
           (the double bridge of J.-L. Deneubourg and S. Goss); a leaf is carried home piece by piece
  bees     many gather one thing: each brings a little, and a comb fills from its middle
  wasps    urgency, danger: one is alarmed and alarms others, who alarm others (logistic growth); in the end one of them looks at us

They walk as insects do: three legs stand, three swing.

  python3 insects.py       tests
"""
import math

import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from conflict import draw_all
from modern import arc
from rng import Rng
from stage import pink, step
from tales import curve, tube
from work import Work, mid, put

TAU = 2 * math.pi
DROPS = (.20, .33, .46, .58, .69, .80, .90)                  # where the dew is, in parts of the blade: seven, as its spots
ANTS, SHORT, LONG = 34, .115, .205                           # how many; how long the ways take, in parts of the scene
LOADS, BEES = 74, 16
WASPS, FASTER = 44, 11.0                                     # how many; the rate at which the alarm grows, in one scene


def bent(u, a, load):
    """How far a beam that is held at one end goes aside at u, with a load at a (0 .. 1)"""
    return load * (u * u * (3 * a - u) if u < a else a * a * (3 * u - a)) / 2


def trails(r, end=1.35, n=2700):
    """The double bridge. -> walks [(begin, end, way 0 short 1 long, home)], scent (n + 1, end 0 nest 1 leaf, way)"""
    scent, history, walks = np.zeros((2, 2)), np.zeros((n + 1, 2, 2)), []
    ready = sorted((.01 + .16 * r.uniform(), k, False) for k in range(ANTS))
    drops, dt = [], end / n
    for i in range(n):
        t = i * dt
        scent *= math.exp(-dt / .30)                                     # it evaporates: a leaky integrator
        while drops and drops[0][0] <= t:
            scent[drops.pop(0)[1:]] += 1
        while ready and ready[0][0] <= t:
            _, k, home = ready.pop(0)
            q = (14.0 + scent[int(home)]) ** 3              # (it smells only the end where it is: the short way is the first that smells at the far end)
            way = int(r.uniform() * q.sum() > q[0])
            lasts = (SHORT, LONG)[way] * r.uniform(.92, 1.08)
            walks.append((t, t + lasts, way, home, k))
            drops = sorted(drops + [(t, int(home), way), (t + lasts, int(not home), way)])
            ready = sorted(ready + [(t + lasts + .012, k, not home)])
        history[i + 1] = scent
    return walks, history


def alarm(k):
    """When wasp k comes: the k-th one of a logistic growth, .08 for the first"""
    logit = lambda n: math.log((n + .5) / (WASPS - n + .5))
    return .08 + (logit(k) - logit(0)) / FASTER


def comb(rings=3):
    """The places of the cells, from the middle outwards, in parts of a cell's side"""
    some = [(math.sqrt(3) * (q + s / 2), 1.5 * s) for q in range(-rings, rings + 1) for s in range(-rings, rings + 1) if abs(q + s) <= rings]
    return sorted(some, key=lambda q: (round(math.hypot(*q), 6), math.atan2(q[1], q[0])))


class Insects(Work):
    """Small animals: ladybug (climbs a bending blade of grass from dewdrop to dewdrop, opens its wings and flies into the summer), ants (they carry a leaf home piece by piece, and find the shorter way together), bees (many bring a little each, and a honeycomb fills), wasps (an alarm spreads from one to all, and one comes close)"""
    about = ("summer, a small beautiful moment, luck, childhood, lightness, taking off (ladybug); work, diligence, logistics, cooperation without a boss, a shorter way that is found together, swarm intelligence (ants); "
             "gathering a resource together, saving, community, contributions, crowdfunding, open knowledge, abundance (bees); urgency, danger, anger, an alarm that spreads, an attack, a warning not to disturb something (wasps)")
    options = dict(what="ladybug")
    WHATS = ["ladybug", "ants", "bees", "wasps"]

    def make(self, r):
        super().make(r)
        if self.what == "ants":
            while True:                                                  # (as in the experiment, now and then they settle on the long way: not told here)
                self.walks, self.scent = trails(r)
                late = [w[2] for w in self.walks if .7 < w[0] < 1]
                if sum(late) < .2 * len(late):
                    break
            self.cuts = sorted(w[0] for w in self.walks if w[3])
            self.homes = sorted(w[1] for w in self.walks if w[3])
        if self.what == "bees":
            self.cells = [(15.5 * x, 15.5 * y) for x, y in comb()]
            self.come = [.14 + .72 * (k + .5 * self.chance[k]) / LOADS for k in range(LOADS)]

    # ---- what they have in common
    def legs(self, v, to, turn, long, wide, color, a, at=(5, 0, -5), base=6.0):
        """Six legs seen from above. turn: grows by 1 with each step; three stand while three swing"""
        some = []
        for k in range(6):
            s, row = (-1, 1)[k % 2], k // 2
            phase = (turn + .5 * ((row + k) % 2)) % 1
            swing = 1 - 2 * phase / .6 if phase < .6 else -1 + 2 * (phase - .6) / .4      # on the ground it goes back, evenly
            x = at[row]
            fan = (.75, -.05, -.85)[row] * long
            knee, foot = (x + .45 * fan, s * (base + .52 * long)), (x + fan + .22 * long * swing, s * (base + long))
            some += [((x, s * base * .5), knee), (knee, foot)]
        for p, q in some:
            v.path(to([p, q]), wide, color, a, cap=True)

    def flyer(self, v, x, y, z, w, face, t, kind, k=0, a=1.0):
        """A bee or a wasp from its side; w: how far it looks up"""
        to = lambda q: [(x + face * p, y + h) for p, h in put(q, 0, 0, -w, z)]
        wasp = kind == "wasp"
        dark = v.pal.mix((.13, .09, .07), "silver", .10 if v.pal.dark else 0)
        gold = (.99, .82, .12) if wasp else v.pal.mix((.93, .62, .16), "accent", .15)
        pale = v.pal.mix("text" if v.pal.dark else "silver", "background", .25)
        # legs that hang down
        for j in range(3):
            swing = .8 * math.sin(3 * t + j + k)
            q = [(5 - 4 * j, 4), (4 - 5 * j + swing, 10), (1 - 6 * j + swing, (18 if wasp else 13))]
            v.path(to(q), (1.0 if wasp else 1.3) * z, gold if wasp else dark, a, cap=True)
        # the body behind: rings
        spine = curve([(-3, 1), (-8, 1.5), (-17, 5), (-27, 11)] if wasp else [(-2, 0), (-8, 1), (-15, 4), (-20, 8)], 25)
        wide = np.interp(np.linspace(0, 1, 25), [0, .16, .30, .55, .85, 1], [2.4, 2.0, 9, 11, 5.5, .6] if wasp else [11, 13, 14.5, 13.5, 8, 2])
        for j in range(6):
            i = slice(4 * j, 4 * j + 5)
            tube(v, to(spine[i]), wide[i] * z, dark if j % 2 == (0 if wasp else 1) else gold, a)
        if wasp:
            v.path(to([spine[-1], spine[-1] + (-5, 3.2)]), .9 * z, v.pal.mix(dark, gold, .45), a, cap=True)
            v.path(to(arc(3, -1, 7.2, q=.86, n=19)), .4, dark, a, closed=True, fill=dark, fill_a=a)
            v.path(to([(0, -6), (5, -5.4)]), 1.5 * z, gold, a, cap=True)
        else:
            v.dot(*to([(2, -1)])[0], 7.6 * z, v.pal.mix(gold, (.55, .32, .10), .45), a)
            if z > .5:                                                   # the fur
                v.lines([tuple(to([(2 + 6 * math.cos(g), -1 + 6 * math.sin(g)), (2 + 9.6 * math.cos(g + .1), -1 + 9.6 * math.sin(g + .1))])) for g in np.linspace(0, TAU, 27)[:-1]], .9, gold, .8 * a)
        # the head
        head = (12.5, 0)
        v.path(to(arc(*head, 5.4, q=1.1, n=17)), .4, dark, a, closed=True, fill=gold if wasp else dark, fill_a=a)
        v.path(to(arc(14.2, -1.2, 2.5, q=1.45, n=13)), .3, dark, a, closed=True, fill=(.05, .03, .03) if wasp else v.pal.mix(dark, "silver", .35), fill_a=a)
        v.dot(*to([(14.9, -2.6)])[0], .8 * z, (1, 1, 1), .9 * a)
        for s in (0, 2.4):
            v.path(to([(14.5, -4.5), (18 + s, -11 + .6 * s), (23 + s, -10 + s + .7 * math.sin(4 * t + k + s))]), .85 * z, gold if wasp else dark, a, cap=True)
        # 200 beats a second are a haze
        long = 25 if wasp else 21
        for j in range(5):
            g = -1.95 + .24 * j + .05 * math.sin(40 * t + k)
            tip, up = (1 + long * math.cos(g), -6 + long * math.sin(g)), (.30 if wasp else .38) * long
            q = curve([(1, -6), (mid((1, -6), tip, .6)[0] - up * .55, mid((1, -6), tip, .6)[1]), tip, (mid((1, -6), tip, .6)[0] + up * .45, mid((1, -6), tip, .6)[1]), (1, -6)], 17)
            v.path(to(q.tolist()), .3, pale, .28 * a, closed=True, fill=pale, fill_a=.17 * a)

    def meadow(self, v, t):
        """Summer, out of focus"""
        for k in range(22):
            q = self.chance[600 + 5 * k:][:5]
            x, y = -185 + 370 * q[0], -30 + 170 * q[1] ** .7
            color = (v.pal.mix((.35, .60, .28), "background", .35), v.pal.mix("light", "background", .3), v.pal.mix("accent", "background", .3))[k % 3 if q[1] > .3 else 0]
            v.dot(x + 3 * pink(.3 * t, k), y, 9 + 20 * q[2], color, .10 + .13 * q[3])

    # ---- ladybug
    def climb(self, p):
        """How far up it is: it halts at every drop"""
        a = .07
        for k, q in enumerate(DROPS + (.985,)):
            a += (q - a) * step(p, .03 + .075 * k, .09 + .075 * k)
        return a

    def ladybug(self, v, x, y, w, z, turn, open_, fly, t, a=1.0):
        """From above, its head at +x; open_: the hard wings; fly: the soft ones beat"""
        to = lambda q: put(q, x, y, w, z)
        black = v.pal.mix((.07, .06, .07), "silver", .16 if v.pal.dark else 0)
        red = v.pal.mix((.86, .13, .09), "accent", .10)
        self.legs(v, to, turn, 7.0 - 2 * fly, 1.5 * z, black, a, (7, 0, -7), 9.0)
        for s in (-1, 1):
            v.path(to([(16, 2.4 * s), (20, 4.6 * s), (22.5, 7.5 * s + .8 * math.sin(3 * t + s))]), .9 * z, black, a, cap=True)
        v.path(to(arc(-1, 0, 14, q=.80, n=25)), .3, black, a, closed=True, fill=black, fill_a=a)
        if open_ > 0:
            pale = v.pal.mix((.93, .90, .82), "background", .15)
            for s in (-1, 1):                                            # the soft wings are longer than the hard ones: they come out of folds
                for j in range(5 if fly > 0 else 1):
                    g = s * (math.pi - open_ * (1.25 + fly * (.30 * (j - 2) + .1 * math.sin(37 * t))))
                    long = 15 + 17 * open_
                    q = put(curve([(0, 0), (.45 * long, -5.5 * s), (long, -1 * s), (.6 * long, 5 * s), (0, 0)], 21).tolist(), 5, 2.5 * s, g)
                    v.path(to(q), .5 * z, v.pal.mix(pale, black, .4), .5 * a, closed=True, fill=pale, fill_a=(.55 if fly <= 0 else .22) * a)
        for s in (-1, 1):
            g = s * 1.12 * open_
            hinge = (9.5, 1.2 * s)
            wing = [(hinge[0] + q[0], hinge[1] + q[1]) for q in put([(px - hinge[0], py - hinge[1]) for px, py in [(12, .1 * s)] + [(-1 + 15.5 * math.cos(b), 13.2 * s * math.sin(b)) for b in np.linspace(.42, math.pi, 17)]], 0, 0, -g)]
            v.path(to(wing), .6 * z, v.pal.mix(red, black, .6), a, closed=True, fill=red, fill_a=a)
            spots = [(4.5, 7.0, 2.5), (-3.5, 4.4, 2.5), (-9.5, 7.0, 2.1)]
            for px, py, big in spots:
                q = put([(px - hinge[0], py * s - hinge[1])], *hinge, -g)
                v.dot(*to(q)[0], big * z, black, a)
            q = put([(3 - hinge[0], 9.0 * s - hinge[1]), (-4 - hinge[0], 9.8 * s - hinge[1])], *hinge, -g)
            if s < 0:
                v.path(to(q), 1.3 * z, (1, .85, .8), .55 * a, cap=True)   # its shine
        v.dot(*to([(9.4, 0)])[0], 2.6 * z, black, a * (1 - open_))        # the seventh, on both
        v.path(to(arc(12.6, 0, 6.2, q=1.35, n=21)), .3, black, a, closed=True, fill=black, fill_a=a)
        v.dot(*to([(17.6, 0)])[0], 3.7 * z, black, a)
        for s in (-1, 1):
            v.path(to([(13.8, 5.2 * s), (11.5, 6.6 * s)]), 2.5 * z, (.97, .95, .88), a, cap=True)
            v.dot(*to([(19, 2 * s)])[0], .8 * z, (.97, .95, .88), a)

    @classmethod
    def stands(cls, given):
        return {"ladybug"} if given.get("what", cls.options["what"]) == "ladybug" else set()

    BLADE, LONG, OFF = (-62.0, 158.0), 252.0, .765

    def blade(self, u, a, since, t):
        """A place on the blade of grass (u: 0 at the ground, 1 at the tip), when the ladybug sits at a, or has been gone since s"""
        u = max(0.0, u)
        push = 62.0 * (1.0 if since < 0 else math.exp(-1.1 * since) * math.cos(5.2 * since))      # it lets go, and swings
        aside = bent(u, a if since < 0 else .985, push) + 5 * u * u * pink(.35 * t, 3)
        return self.BLADE[0] + 34 * u + aside, self.BLADE[1] - self.LONG * u + .0030 * aside * aside * 1.2

    def thing_at(self, fold, t):
        """(before it flies)"""
        p = min(1.0, max(0.0, t / self.seconds))
        a = self.climb(p)
        return *self.blade(a, a, (p - self.OFF) * self.seconds, t), 42.0, None

    def draw_ladybug(self, v, t):
        p, T = self.p, self.seconds
        full, v.a = v.a, 0.0 if self.part == "thing" else v.a            # (then the meadow is not seen)
        v.glow(118, -104, 190, .55)
        v.dot(118, -104, 23, v.pal.mix("light", "accent", .45) if v.pal.dark else (1.0, .80, .30), .9)
        self.meadow(v, t)
        green = v.pal.mix((.36, .62, .24), "background", .12)
        off = self.OFF
        a, since = self.climb(p), (p - off) * T
        base, long = self.BLADE, self.LONG
        blade = lambda u: self.blade(u, a, since, t)
        for k in range(17):                                              # the others
            q = self.chance[400 + 4 * k:][:4]
            x = -180 + 360 * (k + q[0]) / 17
            high, sway = 60 + 105 * q[1], 9 * pink(.35 * t, 20 + k) + 40 * (q[2] - .5)
            line = curve([(x, 158), (x + .25 * sway, 158 - .5 * high), (x + sway, 158 - high)], 16)
            tube(v, line, [6, 5, .5], v.pal.mix(green, "background", .38 + .34 * q[3]))
        for k, (x, y) in enumerate(((-128, 62), (70, 74), (142, 48))):   # flowers
            x += 4 * pink(.35 * t, 50 + k)
            v.path(curve([(x + 6, 158), (x + 4, y + 40), (x, y)], 12).tolist(), 1.7, v.pal.mix(green, "background", .35), 1)
            for j in range(13):
                g = TAU * j / 13 + .1 * k
                v.path([(x + 5 * math.cos(g), y + 3.5 * math.sin(g)), (x + 15 * math.cos(g), y + 10.5 * math.sin(g))], 4.2, v.pal.mix((.97, .96, .92), "background", .12 if v.pal.dark else .0) if v.pal.dark else (1, 1, 1), 1, cap=True)
            v.dot(x, y, 5.4, v.pal.mix((.98, .78, .16), "accent", .3))
        line = np.array([blade(u) for u in np.linspace(0, 1, 40)])
        tube(v, line, [13, 12, 10, 7, .8], green, edge=v.pal.mix(green, "text", .25))
        v.path(line[:-2].tolist(), .8, v.pal.mix(green, "text", .4), .6)
        for k, u in enumerate(DROPS):
            x, y = blade(u)
            x += (-1, 1)[k % 2] * (9 - 5 * u)
            close = math.exp(-((a - u) / .05) ** 2) * (since < 0)
            v.glow(x, y, 15, .35 + .5 * close, "light")
            v.dot(x, y + 1, 3.5, v.pal.mix("light", (.75, .88, 1), .5) if v.pal.dark else (.55, .76, .94), .85)
            v.dot(x - 1, y, 1.1, (1, 1, 1), 1)
        # the one we look at
        v.a = 0.0 if self.part == "rest" else full
        here, ahead = blade(a), blade(min(1.0, a + .03))
        w = math.atan2(ahead[1] - here[1], ahead[0] - here[0]) if a < .97 else math.atan2(here[1] - blade(a - .03)[1], here[0] - blade(a - .03)[0])
        turn = a * long / 11.0
        open_ = step(p, .685, .75)
        if since < 0:
            self.ladybug(v, *here, w, 1.25, turn, open_, step(p, .74, .765), t)
        else:
            f = min(1.0, since / (.20 * T))
            x0, y0 = blade_top = (base[0] + 34 + 60, base[1] - long + 13)
            g = f * f * (1.6 - .6 * f)
            way = lambda g: (x0 + 215 * g - 46 * math.sin(TAU * g), y0 + 70 * math.sin(math.pi * g) * (1 - g) - 110 * g * g)
            x, y = way(g)
            x1, y1 = way(g + .02)
            fw = math.atan2(y1 - y, x1 - x)
            fw = w + (fw - w) * step(f, 0, .25)
            self.ladybug(v, x + 1.5 * math.sin(9 * t), y, fw, 1.25 + .45 * math.sin(math.pi * f), 0.0, 1.0, 1.0, t, 1 - step(f, .85, 1))
        v.a = full
        if since < 0:
            v.tick(sum(step(a, u - .012, u + .001) for u in DROPS), *here, "marimba", .7)

    # ---- ants
    def ant(self, v, x, y, w, z, turn, color, cargo=0.0, a=1.0, k=0):
        to = lambda q: put(q, x, y, w, z)
        self.legs(v, to, turn, 4.8, .75 * z, color, a, (2.4, 0, -2.0), 1.6)
        for s in (-1, 1):
            v.path(to([(8.5, 1.2 * s), (11, 3.4 * s), (14, 2.6 * s)]), .7 * z, color, a, cap=True)
        for px, r, q in ((-6.6, 4.4, .74), (0, 2.6, .72), (6.6, 3.0, .92)):
            v.path(to(arc(px, 0, r, q=q, n=13)), 0, color, a, closed=True, fill=color, fill_a=a)
        v.path(to([(-3, 0), (4, 0)]), 1.5 * z, color, a)
        if cargo:
            leaf = v.pal.mix((.40, .68, .26), "accent", .08)
            v.path(to([(5, -1), (13, -7 - k % 3), (18, 0), (12, 6 + k % 2)]), .4, v.pal.mix(leaf, "text", .3), a, closed=True, fill=leaf, fill_a=a)

    WAYS = ([(-112, 34), (-60, 50), (0, 62), (60, 50), (112, 34)], [(-112, 34), (-104, -34), (-66, -92), (0, -108), (66, -92), (104, -34), (112, 34)])

    def draw_ants(self, v, t):
        p = self.p if t <= self.seconds else t / self.seconds
        p = min(p, 1.3)
        lines = [curve(q, 90) for q in self.WAYS]
        far = [np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))] for q in lines]
        sand = v.pal.mix((.72, .56, .38), "background", .45 if v.pal.dark else .30)
        for k in range(150):                                             # the ground
            q = self.chance[3 * k:][:3]
            v.dot(-184 + 368 * q[0], -146 + 292 * q[1], .6 + 1.2 * q[2], sand, .45)
        # the scent
        now = self.scent.mean(1)[min(len(self.scent) - 1, int(p / 1.35 * (len(self.scent) - 1)))]
        for q, s in zip(lines, now):
            much = s / (s + 9)
            v.path(q.tolist(), 44, "accent", .10 * much, cap=True)
            v.path(q.tolist(), 24, "accent", .26 * much, cap=True)
        # what lies between: a stone
        stone = [(q[0] * 1.0, -24 + q[1]) for q in curve([(74 * math.cos(g) * (1 + .10 * math.sin(3 * g + 1)), 54 * math.sin(g) * (1 + .08 * math.cos(2 * g))) for g in np.linspace(0, TAU, 13)], 60)]
        rock = v.pal.mix("steel", "background", .35)
        v.path([(x + 5, y + 7) for x, y in stone], 0, "background", 1, closed=True, fill=(0, 0, 0), fill_a=.22)
        v.path(stone, 1, v.pal.mix(rock, "silver", .4), 1, closed=True, fill=rock)
        v.path([(.72 * x - 8, .70 * (y + 24) - 33) for x, y in stone], 0, rock, 1, closed=True, fill=v.pal.mix(rock, "text", .10))
        # the leaf: its pieces go one after the other, those at the edge first
        middle, total = (146.0, 34.0), 1 + sum(1 for q in self.cuts if q < 1.02)
        cut = np.searchsorted(self.cuts, p)
        leaf = v.pal.mix((.33, .60, .24), "accent", .06)
        front = -36 + 66 * cut / total
        half = lambda y: 33 * math.sin(math.pi * (y + 74) / 148) ** .8
        ys = np.linspace(-74, 74, 149)
        bite = [max(-half(y), front + 7 * math.cos(.045 * y) - 3.2 * abs(math.sin(.30 * y))) for y in ys]        # half-moons, as jaws cut them
        some = [(y, b, half(y)) for y, b in zip(ys, bite) if b < half(y)]
        if len(some) > 2:
            v.path([(middle[0] + b, middle[1] + y) for y, b, _ in some] + [(middle[0] + e, middle[1] + y) for y, _, e in some[::-1]], .8, v.pal.mix(leaf, "text", .3), 1, closed=True, fill=leaf)
            left = lambda y: float(np.interp(y, [q[0] for q in some], [q[1] for q in some]))
            veins = [((max(0, left(y)), y), (max(0, left(y + 2)), y + 2)) for y in np.arange(some[0][0], some[-1][0] - 2, 2.0) if left(y) <= 0]
            for y in np.arange(-56, 57, 14.0):
                for side in (-1, 1):
                    q = [(side * d, y - .55 * d) for d in np.linspace(0, 24, 9)]
                    veins += [(e, f) for e, f in zip(q, q[1:]) if some[0][0] < f[1] < some[-1][0] and left(f[1]) < min(e[0], f[0]) and abs(f[0]) < half(f[1]) - 1]
            v.lines([((middle[0] + e[0], middle[1] + e[1]), (middle[0] + f[0], middle[1] + f[1])) for e, f in veins], 1, v.pal.mix(leaf, "text", .35), .8)
        # home
        home = len([1 for q in self.homes if q <= p])
        for k in range(130):
            q = self.chance[300 + 2 * k:][:2]
            g, d = TAU * k * .381966, 15 + 24 * q[0]
            v.dot(-146 + d * math.cos(g), 34 + d * math.sin(g), 1.4 + 2.0 * q[1], v.pal.mix(sand, "text", .22 * q[0]), 1)
        v.glow(-146, 34, 60, .15 + .55 * min(1, home / total))
        v.dot(-146, 34, 12, v.pal.mix("background", (0, 0, 0), .5))
        # they
        color = v.pal.mix((.62, .27, .14), "text", .22) if v.pal.dark else (.30, .12, .07)
        for begin, end, way, back, k in self.walks:
            if not begin <= p < end:
                continue
            f = (p - begin) / (end - begin)
            line, d = lines[way], far[way]
            s = (1 - f if back else f) * d[-1]
            x, y = np.interp(s, d, line[:, 0]), np.interp(s, d, line[:, 1])
            sign = -1 if back else 1
            x1, y1 = np.interp(s + 3, d, line[:, 0]) - np.interp(s - 3, d, line[:, 0]), np.interp(s + 3, d, line[:, 1]) - np.interp(s - 3, d, line[:, 1])
            w = math.atan2(sign * y1, sign * x1) + .22 * math.sin(.11 * s + k)
            side = (4.0 + 13 * self.chance[700 + k] + 2 * math.sin(.05 * s + 2 * k)) * min(1, 6 * f, 6 * (1 - f))        # they keep to one side
            self.ant(v, x - side * math.sin(w), y + side * math.cos(w), w, .80 + .2 * self.chance[k], sign * s / 8.0, color, back, min(1, 9 * f, 9 * (1 - f)), k)
        v.tick(home / 2, -146, 34, "wood", .5, height=.3 + .4 * min(1, home / total))

    # ---- bees
    FLOWERS = ((-150, -84), (-160, 22), (-122, 112), (150, -90), (160, 16), (126, 110))

    def cell_of(self, k):
        return self.cells[min(len(self.cells) - 1, k // 2)]

    def draw_bees(self, v, t):
        p = min(1.4, t / self.seconds)
        flower = lambda k: self.FLOWERS[int(self.chance[200 + k] * 6) % 6]
        petals = [v.pal.mix(q, "accent", .12) for q in ((.90, .36, .52), (.62, .46, .92), (.98, .74, .30))]
        green = v.pal.mix((.32, .56, .28), "background", .25)
        for k, (x, y) in enumerate(self.FLOWERS):
            x += 3 * pink(.3 * t, k)
            v.path(curve([(x, y), (x * 1.06, y + 30), (x * 1.17, y + 64)], 12).tolist(), 2.2, green, 1)
            for j in range(8):
                g = TAU * j / 8 + .3 * k + .05 * math.sin(t + k)
                v.path(put(arc(14, 0, 9.5, q=.62, n=15), x, y, g), .6, v.pal.mix(petals[k % 3], "text", .3), 1, closed=True, fill=petals[k % 3])
            v.dot(x, y, 8, v.pal.mix((.96, .72, .18), "accent", .2))
            v.dots([(x + 5 * math.cos(2.4 * j) * math.sqrt(j / 9), y + 5 * math.sin(2.4 * j) * math.sqrt(j / 9)) for j in range(9)], 1.0, (.55, .30, .08))
        # the comb
        honey, wax = v.pal.mix((.97, .62, .08), "accent", .25), v.pal.mix((.86, .66, .32), "steel", .25)
        ready = step(p, .88, .96)
        v.glow(0, 0, 175, .10 + .30 * min(1, max(0, p - .14) / .74) + .25 * ready)
        whole = 0.0
        for k, (x, y) in enumerate(self.cells):
            six = lambda r: [(x + r * math.sin(TAU * j / 6), y + r * math.cos(TAU * j / 6)) for j in range(6)]
            level = sum(.5 * step(p, b, b + .025) for b in self.come[2 * k:2 * k + 2])
            whole += level
            v.path(six(15.0), 2.6, wax, 1, closed=True, fill=v.pal.mix("background", wax, .22))
            if level > 0:
                v.path(six(13.2 * math.sqrt(level)), 0, honey, 1, closed=True, fill=v.pal.mix(honey, (.75, .36, .03), .25 * self.chance[500 + k]))
                v.path([(x - 6 * level, y - 6.5 * level), (x - 1 * level, y - 8.5 * level)], 1.7, (1, .93, .70), .8 * level, cap=True)
        # they: from a cell to a flower and back
        for b in range(BEES):
            mine = list(range(b, LOADS, BEES))
            stops = [(-1.0, self.come[b] - .16, None)] + [(self.come[k], self.come[k] + .018, k) for k in mine]
            last = stops[-1][2]
            nest = lambda k: (self.cell_of(k)[0], self.cell_of(k)[1] - 5) if k is not None else (flower(b)[0] * 1.5, flower(b)[1] * 1.5 - 20)
            n = max(i for i, q in enumerate(stops) if p >= q[0])
            begin, leave, k = stops[n]
            if n + 1 < len(stops):
                to_, arrive = stops[n + 1][2], stops[n + 1][0]
                f = (p - leave) / (arrive - leave)
                a, m, z = nest(k), (flower(to_)[0], flower(to_)[1] - 12), nest(to_)
                go = lambda f: mid(a, m, step(f, 0, .38)) if f < .5 else mid(m, z, step(f, .60, 1))
            else:                                                        # the work is done: they circle around it
                f = (p - leave) / .22
                g0 = TAU * b / BEES
                go = lambda f, a=nest(last): mid(a, (132 * math.cos(g0 + 1.5 * f), 104 * math.sin(g0 + 1.5 * f)), step(f, 0, .55))
            f = max(0.0, f)
            x, y = go(f)
            ahead = go(f + .02)[0] - go(max(0, f - .02))[0]
            fast = min(1.0, abs(ahead) / 6)
            wander = 9 * math.sin(math.pi * min(1, (f % .5) / .5)) if n + 1 < len(stops) else 4
            x, y = x + .5 * wander * pink(.8 * t, b), y + wander * pink(.8 * t, 30 + b)
            face = (1 if ahead > 0 else -1) if fast > .05 else (1 if (z[0] if n + 1 < len(stops) else -x) > x else -1)
            self.flyer(v, x, y, .72, .10 - .22 * fast, face, t, "bee", b)
            if n + 1 < len(stops) and f > .5:                            # what it brings
                v.glow(x, y + 8, 9, .6)
                v.dot(x - face * 2, y + 8, 2.3, honey)
        v.tick(whole, 0, 0, "marimba", .7, height=.15 + .7 * whole / len(self.cells))

    # ---- wasps
    def draw_wasps(self, v, t):
        p = min(1.3, t / self.seconds)
        out = [alarm(k) for k in range(WASPS)]
        much = 1 / (1 + (WASPS - .5) / 1.5 * math.exp(-FASTER * (p - .08))) if p > .08 else 0.0
        angry = v.pal.mix((.95, .25, .10), "accent", .35)
        beat = .5 + .5 * math.sin(TAU * (.8 * t + 1.6 * self.seconds * max(0, p - .3) ** 2))
        nx, ny = 0.0, -62.0
        # a branch, and the nest of paper
        bark = v.pal.mix((.40, .28, .19), "background", .20)
        shake = 2.2 * much * math.sin(31 * t)
        tube(v, curve([(-190, -128), (-90, -118), (10, -124), (110, -136), (190, -132)], 40), [15, 13, 11, 8, 6], bark)
        for k, x in enumerate((-140, -96, 70, 128)):
            q = [(x, -121), (x + 16, -104 - 4 * k), (x + 34, -98 + 2 * pink(.3 * t, k))]
            v.path(curve(q, 9).tolist(), 1.6, bark, 1)
            leaf = curve([(0, 0), (12, -7), (27, 0), (12, 7), (0, 0)], 15).tolist()
            v.path(put(leaf, *q[-1], .5), .5, "background", .5, closed=True, fill=v.pal.mix((.30, .48, .24), "background", .3))
        v.glow(nx, ny + 10, 150, much * (.25 + .35 * beat), "accent")
        paper = v.pal.mix((.70, .64, .55), "background", .12)
        for k in range(11):                                              # layer over layer
            f = k / 10
            wide = 46 * math.sin(math.pi * (.13 + .80 * f)) ** .7
            y = ny - 50 + 94 * f
            q = arc(nx + shake, y, wide, q=.36, n=31)
            v.path(q, .9, v.pal.mix(paper, (0, 0, 0), .45), 1, closed=True, fill=v.pal.mix(paper, (.45, .38, .30), .20 + .45 * (k % 2) * self.chance[k + 3] + .15 * (k % 3 == 0)))
        hole = (nx + shake + 4, ny + 38)
        v.path(arc(*hole, 10, q=.62, n=21), 1, (.2, .15, .1), 1, closed=True, fill=v.pal.mix((.06, .04, .03), angry, .5 * much * beat))
        # they, the far ones first
        some = []
        for k in range(WASPS):
            age = (p - out[k]) * self.seconds
            if age <= 0:
                continue
            q = self.chance[100 + 6 * k:][:6]
            near = .34 + .75 * q[0] ** 1.5 + .25 * much
            wide = step(age, 0, 1.3)
            speed = (.9 + .9 * q[1]) * (1, -1)[k % 2]
            place = lambda s: ((30 + 150 * q[2]) * math.cos(speed * s + TAU * q[3]) + 26 * pink(1.0 * s, 7 * k), 22 + (24 + 72 * q[4]) * math.sin(1.37 * speed * s + TAU * q[5]) + 20 * pink(1.0 * s, 7 * k + 3))
            here, soon = mid(hole, place(t), wide), mid(hole, place(t + .04), step(age + .04, 0, 1.3))
            some.append((near * (.45 + .55 * wide), here, 1 if soon[0] > here[0] else -1, max(-.5, min(.5, -(soon[1] - here[1]) * .10)), k))
        big = step(p, .74, .90)
        for z, (x, y), face, w, k in sorted(some):
            self.flyer(v, x, y, z, w - .12, face, t, "wasp", k, 1 - .55 * big)
        if big > 0:                                                      # and one comes to us
            g = 1 - (1 - big) ** 2
            self.flyer(v, 8 + 40 * (1 - g) + 6 * pink(1.3 * t, 1), 18 - 20 * (1 - g) + 6 * pink(1.3 * t, 2), .6 + 4.6 * g, .02 + .05 * math.sin(2.2 * t), -1, t, "wasp", 99, min(1, 5 * big))
        born = sum(1 for q in out if q <= p)
        nxt = (p - out[born - 1]) / (out[born] - out[born - 1]) if 0 < born < WASPS else 0.0
        v.tick(born + min(.99, nxt), 0, 0, "stone", .4 + .5 * much, height=.3 + .5 * much)


def test():
    # the beam: no slope and no way at its foot, a straight end beyond the load
    assert bent(0, .7, 1) == 0 and abs(bent(1, 1, 1) - 1) < 1e-12 and abs(bent(.8, .5, 1) * 2 - bent(.7, .5, 1) - bent(.9, .5, 1)) < 1e-12
    ways = [np.hypot(*np.diff(curve(q, 90), axis=0).T).sum() for q in Insects.WAYS]
    assert abs(ways[1] / ways[0] / (LONG / SHORT) - 1) < .15, ways       # they go equally fast on both
    share = []
    for seed in range(24):
        walks, scent = trails(Rng(seed))
        some = [w[2] for w in walks if w[0] < .12 and not w[3]]
        late = [w[2] for w in walks if .7 < w[0] < 1]
        share.append((sum(some) / len(some), sum(late) / len(late)))
        assert np.isfinite(scent).all()
    early, late = np.mean(share, 0)
    print(f"on the long way: {early:.2f} of the first ants, {late:.2f} of the late ones; it was found by {sum(q[1] < .2 for q in share)} of {len(share)} nests")
    assert late < .3 < early
    out = [alarm(k) for k in range(WASPS)]
    gaps = np.diff(out)
    assert abs(out[0] - .08) < 1e-12 and out[-1] < .85 and gaps[0] > 5 * gaps[WASPS // 2 - 1], out
    cells = comb()
    assert len(cells) == 37 == LOADS // 2 and cells[0] == (0, 0)
    assert abs(min(math.dist(a, b) for i, a in enumerate(cells) for b in cells[:i]) - math.sqrt(3)) < 1e-9
    q = Insects(dict(what="ladybug"), Rng(1))
    up = [q.climb(x) for x in np.linspace(0, 1, 200)]
    assert min(np.diff(up)) >= 0 and abs(up[-1] - .985) < 1e-9
    draw_all(Insects)
    print("insects all right")


if __name__ == "__main__":
    test()
