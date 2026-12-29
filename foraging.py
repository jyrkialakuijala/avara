"""The picture "foraging": somebody walks and gathers what nobody has sown.

  berries    bush after bush. The easy ones come first, and then it gets slower; when it is slower than the whole day is on the average, one goes on to the next bush, though
             some are left (the marginal value theorem of E. Charnov). A richer bush holds one longer; the birds get the rest
  mushrooms  at first one sees nothing, then one, and then more and more: the eye has learned. Under the ground they are one being, which stays when its fruits are taken.
             The red ones with white dots stay where they are

  python3 foraging.py       tests
"""
import math

import numpy as np

import people
import pictures  # noqa: F401  (first: it and the modules below need each other)
from conflict import draw_all
from modern import arc
from performers import body, window
from rng import Rng
from stage import pink, step
from tales import curve, tube
from work import Work, mid, put

TAU = 2 * math.pi
RIPE = (11, 18, 9)                                           # berries that one sees on each bush
WALK = .55                                                   # the way to the next bush, beside the time in which a bush gives 1 - 1/e


def stays(ripe=RIPE, walk=WALK):
    """How long one stays at each bush so that the day brings most. A bush gives n (1 - exp(-s)): leave when n exp(-s) is the rate of the whole day. -> stays, rate"""
    lo, hi = 1e-6, float(max(ripe))
    for _ in range(80):
        rate = (lo + hi) / 2
        s = [max(0.0, math.log(n / rate)) for n in ripe]
        got = sum(n * (1 - math.exp(-q)) for n, q in zip(ripe, s))
        lo, hi = (rate, hi) if got > rate * (sum(s) + walk * len(ripe)) else (lo, rate)
    return s, rate


FOUND = 8
LEFT = 4                                                     # this one is not for eating


def finds():
    """When one stands before each mushroom (0 .. 1): each search takes .74 of the time of the one before"""
    gaps = np.array([.74 ** k for k in range(FOUND)]) + .28
    return .10 + .76 * np.cumsum(gaps) / gaps.sum() - .06


class Foraging(Work):
    """Somebody gathers in the wild: berries (from bush to bush into a bucket, quickly at first and then slower, until it is time to go on; a bird gets what is left), mushrooms (a walk in the forest, the eye learns to see them, and under the ground a glowing web joins them all)"""
    about = ("gathering, picking the easy ones first, diminishing returns, knowing when to move on, exploring and exploiting, leaving something for others, late summer (berries); "
             "searching, learning to see, discovery, patience, a hidden network, knowing what to leave alone, autumn, the forest (mushrooms)")
    options = dict(what="berries")
    WHATS = ["berries", "mushrooms"]
    BUSH = (-94.0, 22.0, 130.0)

    def make(self, r):
        super().make(r)
        s, _ = stays()
        whole = sum(s) + WALK * (len(s) - 1)
        unit, now, self.at, self.picks = .84 / whole, .06, [], []
        self.berries = []
        for k, n in enumerate(RIPE):
            self.at.append((now, now + unit * s[k]))
            some = []
            while len(some) < n:                                         # not one on the other
                g, d = r.uniform(0, TAU), math.sqrt(r.uniform(0, .85))
                q = (self.BUSH[k] + 40 * d * math.cos(g), 58 + 38 * d * math.sin(g))
                if all(math.dist(q, o) > 9.5 for o in some):
                    some.append(q)
            some.sort(key=lambda q: math.hypot(q[0] - self.BUSH[k] + 52, 1.2 * (q[1] - 40)))         # the easy ones first
            for j, q in enumerate(some):
                when = -math.log(1 - (j + .5) / n)
                self.berries.append((q, now + unit * when if when < s[k] else None))
            now += unit * (s[k] + WALK)
        self.picks = sorted((when, q) for q, when in self.berries if when is not None)

    def who(self, k, age="adult"):
        return people.families(9, self.seed, self.audience)[k % 9].member(k // 9, age)

    def draw(self, v, t, u):
        with window(v):
            super().draw(v, t, u)

    def greens(self, v, f=.2):
        return v.pal.mix((.27, .50, .25), "background", f)

    # ---- berries
    def draw_berries(self, v, t):
        p, T, floor = self.p, self.seconds, 112.0
        blue = v.pal.mix(v.pal.mix((.24, .30, .78), "accent", .18), "text", .18 if v.pal.dark else 0)
        v.glow(-110 + 60 * p, -96 + 30 * p, 170, .5)
        v.dot(-110 + 60 * p, -96 + 30 * p, 19, v.pal.mix("light", "accent", .5) if v.pal.dark else (1.0, .80, .30), .9)
        for layer in range(3):                                           # hills
            line = [(x, 34 + 20 * layer - (30 - 7 * layer) * (.5 + .32 * math.sin(.016 * x + 2.1 * layer + 6 * self.chance[layer]) + .18 * math.sin(.043 * x + layer))) for x in np.linspace(-186, 186, 60)]
            v.path([(-186, 140)] + line + [(186, 140)], 0, "main", 1, closed=True, fill=v.pal.mix("background", self.greens(v), .20 + .16 * layer))
        v.path([(-186, 104), (186, 104), (186, 140), (-186, 140)], 0, "main", 1, closed=True, fill=self.greens(v, .48))
        for k, bx in enumerate(self.BUSH):
            shake = 1.4 * sum(math.exp(-7 * (p - w) * T) for w, q in self.picks if w <= p and abs(q[0] - bx) < 45) * math.sin(24 * t)
            v.path([(bx - 8, 110), (bx - 3, 84), (bx + 2, 112), (bx + 4, 84), (bx + 11, 111)], 3, v.pal.mix((.40, .28, .19), "background", .2), 1)
            for j in range(64):
                q = self.chance[(97 * k + 3 * j) % 880:][:3]
                g, d = 2.399963 * j, math.sqrt((j + .5) / 64)
                x, y = bx + 50 * d * math.cos(g), 58 + 47 * d * math.sin(g)
                w = g + .5 * pink(.4 * t, j % 7)
                leaf = [(-8, 0), (-2, -4.6), (8, 0), (-2, 4.6)]
                v.path(put(curve(leaf + leaf[:1], 13).tolist(), x + shake * (1 - d * .3), y, w, 1.25), .5, self.greens(v, .55), 1, closed=True, fill=v.pal.mix(self.greens(v, .05 + .25 * q[0]), "accent", .10 * q[1]))

        def berry(x, y, r=4.3, a=1.0):
            v.dot(x, y, r, blue, a)
            v.dot(x - .3 * r, y - .35 * r, .30 * r, (.88, .92, 1), .8 * a)
        # where one stands
        stand = [b - 53 for b in self.BUSH]
        x, go = stand[0] - 70 * (1 - step(p, 0, .055)), 1 - step(p, 0, .055)
        for k in range(2):
            f = step(p, self.at[k][1], self.at[k + 1][0])
            x += (stand[k + 1] - stand[k]) * f
        away = step(p, self.at[2][1] + .012, .995)
        x += 118 * away
        h = 128.0
        walking = any(self.at[k][1] < p < self.at[k + 1][0] for k in range(2)) or p < .055 or away > 0
        moving = min(1.0, 12 * min([abs(p - q) for q in (self.at[0][1], self.at[1][0], self.at[1][1], self.at[2][0], .055, self.at[2][1] + .012)]) * T / 6) if walking else 0.0
        swing = 15 * math.sin(x / 9.0) * moving
        hip = (x, floor - .478 * h + 1.5 * abs(math.sin(x / 9.0)) * moving)
        bucket = (x - 15 - .25 * swing, floor - .355 * h)
        near = [(math.exp(-((w - p) * T / .22) ** 2), q) for w, q in self.picks]
        much = sum(q[0] for q in near)
        rest = (x + 15 + .5 * swing, floor - .44 * h)
        if much > 1e-6:                                                  # the hand is where the next berries are
            goal = tuple(sum(m * q[i] for m, q in near) / much for i in (0, 1))
            hand = mid(rest, goal, min(1.0, 1.6 * much))
        else:
            hand = rest
        # what is there, what flies, what one has
        for q, when in self.berries:
            if when is None or p < when:
                berry(*q)
        got = 0.0
        lasts = .42 / T
        coat = v.pal.mix("accent", "main", .25)
        out = body(v, hip, h, coat, self.who(2), [bucket, hand], [(x - 6 - swing, floor), (x + 6 + swing, floor + 2)], lean=.10 * (1 - moving), face=1, nod=.22 * (1 - moving), turn=.4)
        bx, by = out["hands"][0]
        for when, q in self.picks:
            f = (p - when) / lasts
            got += step(f, .8, 1)
            if 0 <= f < 1:
                x1, y1 = mid(q, (bx, by + 9), f)
                berry(x1, y1 - 46 * f * (1 - f))
        full = got / len(self.picks)
        v.path(arc(bx, by + 9, 10, math.pi, TAU, 1.0, 15), 1.1, "silver", 1)
        for j in range(int(round(16 * full))):                           # a heap over the edge
            g = 2.4 * j
            berry(bx + 8.2 * math.sqrt(j / 16) * math.cos(g), by + 10.5 - 4.6 * full * (1 - j / 16) + 1.2 * math.sin(g), 2.9)
        v.path([(bx - 11, by + 10), (bx + 11, by + 10), (bx + 8.5, by + 28), (bx - 8.5, by + 28)], .8, "silver", 1, closed=True, fill=v.pal.mix("steel", "silver", .35))
        # a bird gets the rest
        f = step(p, .70, .82)
        if f > 0:
            left = [q for q, when in self.berries[:RIPE[0]] if when is None]
            goal = min(left, key=lambda q: q[1]) if left else (self.BUSH[0], 14)
            goal = (goal[0] - 9, goal[1] - 9)
            x1, y1 = mid((-200, -120), goal, f)
            y1 += 26 * math.sin(math.pi * f)
            brown = v.pal.mix((.58, .40, .26), "text", .12)
            peck = .55 * max(0.0, math.sin(5.0 * t)) ** 4 * (f >= 1)
            to = lambda q: put(q, x1, y1, peck + .3 * (1 - f))
            tube(v, to(curve([(-19, 3), (-8, 0), (2, -2), (8, -6)], 15)), [2, 4, 11, 9, 7], brown)
            v.dot(*to([(9, -8)])[0], 5.2, brown)
            v.path(to([(13, -9.5), (19, -7), (13, -6)]), 0, "accent", 1, closed=True, fill=(.95, .70, .25))
            v.dot(*to([(10.5, -9.5)])[0], 1.1, (.05, .04, .04))
            flap = math.sin(26 * t) if f < 1 else -.12
            v.path(to([(3, -4), (-6, -4 - 17 * flap), (-13, -1 - 11 * flap), (-5, 1)]), .5, brown, 1, closed=True, fill=v.pal.mix(brown, (0, 0, 0), .25))
        v.tick(sum(step((p - w) * T, -.02, .02) for w, _ in self.picks), hand[0], hand[1], "xylophone", .65)

    # ---- mushrooms
    FAR = 74.0                                               # from one to the next, on the ground

    def walked(self, p):
        """How far one has gone, and how low one bends (0 .. 1)"""
        x, low, before = -.9, 0.0, 0.0
        for k, w in enumerate(finds()):
            half = min(.026, .30 * (w - before))
            x += (k - x) * step(p, before, w - half)
            if k != LEFT:
                low = max(low, step(p, w - half, w) * (1 - step(p, w, w + half)))
            before = w + half
        return x + 1.1 * step(p, before, 1.0), low

    def mushroom(self, v, x, y, z, kind, a=1.0, w=0.0):
        """kind: 0 a boletus, 1 a chanterelle, 2 one that stays"""
        if z <= .02:
            return
        to = lambda q: put(q, x, y, w, z)
        stem = v.pal.mix((.93, .86, .72), "background", .08)
        if kind == 1:
            gold = v.pal.mix((.97, .68, .14), "accent", .12)
            v.path(to(curve([(-3, 0), (-3.4, -9), (-12, -18), (-6, -20), (0, -17), (6, -20.5), (12, -18), (3.4, -9), (3, 0)], 33).tolist()), .5, v.pal.mix(gold, (0, 0, 0), .35), a, closed=True, fill=gold, fill_a=a)
            for j in (-1, 0, 1):
                v.path(to([(1.2 * j, -4), (5.5 * j, -15)]), .7 * z, v.pal.mix(gold, (.45, .22, 0), .4), .8 * a)
            return
        cap = v.pal.mix((.55, .32, .16), "text", .08) if kind == 0 else (.86, .13, .09)
        fat = 1.45 if kind == 0 else 1.0
        v.path(to(curve([(-4.6 * fat, 0), (-3.4 * fat, -8), (-3 * fat, -16), (3 * fat, -16), (3.4 * fat, -8), (4.6 * fat, 0)], 25).tolist()), .5, v.pal.mix(stem, (0, 0, 0), .3), a, closed=True, fill=stem, fill_a=a)
        if kind == 2:
            v.path(to([(-5, -11), (5, -11)]), 1.8 * z, v.pal.mix(stem, "text", .4), a, cap=True)
        v.path(to(arc(0, -15, 14.5, math.pi, TAU, .86, 25) + arc(0, -15, 14.5, 0, math.pi, .20, 13)), .6, v.pal.mix(cap, (0, 0, 0), .4), a, closed=True, fill=cap, fill_a=a)
        if kind == 2:
            for q, r in (((-8, -18.5), 1.5), ((-3, -23.5), 1.9), ((4, -20), 2.0), ((9.5, -17.5), 1.4), ((1, -16.5), 1.3), ((6, -25), 1.2)):
                v.dot(*to([q])[0], r * z, (1, .97, .92), a)
        else:
            v.path(to([(-8, -21), (-3, -24.5)]), 1.6 * z, (1, .90, .78), .45 * a, cap=True)

    def draw_mushrooms(self, v, t):
        p, T, ground, h = self.p, self.seconds, 62.0, 142.0
        gone, low = self.walked(p)
        cam = self.FAR * gone
        sx = -30.0                                                       # one stands here; the forest goes by
        when = finds()
        place = lambda k: sx + 40 + self.FAR * k - cam
        # the forest: three depths
        v.glow(70, -90, 210, .42)
        for layer, (part, tone) in enumerate(((.22, .74), (.45, .56), (.75, .36))):
            for k in range(12):
                q = self.chance[200 + 40 * layer + 3 * k:][:3]
                x = (k * 62 + 34 * q[0] - part * cam) % 744 - 370
                if abs(x) > 205:
                    continue
                wide = (7, 11, 17)[layer] * (.75 + .5 * q[1])
                bark = v.pal.mix(v.pal.mix((.42, .30, .22), "main", .25), "background", tone)
                tube(v, [(x + 5 * q[2], -152), (x, -40), (x - 1, ground - 8), (x - 2, ground + 4)], [.75 * wide, .9 * wide, wide, 1.6 * wide], bark)
                for j in range(3):
                    y = -130 + 52 * j + 40 * q[(j + 1) % 3]
                    s = (-1, 1)[(k + j) % 2]
                    v.path([(x, y), (x + s * 2.6 * wide, y - .9 * wide)], .16 * wide, bark, 1)
        for k in range(4):                                               # the light between them
            x = -120 + 90 * k - .1 * cam % 90
            v.path([(x + 60, -152), (x + 86, -152), (x + 10, ground), (x - 34, ground)], 0, "light", 1, closed=True, fill="light", fill_a=.035 + .02 * pink(.2 * t, k))
        # the ground, cut open
        earth = v.pal.mix((.30, .21, .15), "background", .45 if v.pal.dark else .15)
        top = [(x, ground + 2.2 * math.sin(.045 * (x + cam))) for x in np.linspace(-188, 188, 70)]
        v.path(top + [(188, 152), (-188, 152)], 0, earth, 1, closed=True, fill=earth)
        v.path(top, 7, v.pal.mix(self.greens(v), (.60, .36, .15), .35), 1)
        for k in range(90):                                              # leaves on it, stones in it
            q = self.chance[3 * k:][:3]
            x = (q[0] * 400 - cam) % 400 - 200
            if k % 2:
                v.path(put([(-4.5, 0), (0, -2), (4.5, 0), (0, 2)], x, ground - 3 + 3 * q[1], 3 * q[2] - 1.5), 0, "accent", 1, closed=True, fill=v.pal.mix(((.80, .42, .12), (.70, .55, .16), (.55, .30, .14))[k % 3], "background", .15))
            else:
                v.dot(x, ground + 14 + 70 * q[1], .8 + 1.8 * q[2], v.pal.mix(earth, "silver", .28), .8)
        # one being: a web from each to the next
        web = v.pal.mix("light", "accent", .35) if v.pal.dark else (.98, .90, .72)      # (the earth is dark in every palette)
        lit = lambda k: step(p, when[min(FOUND - 1, max(0, k))] - .03, when[min(FOUND - 1, max(0, k))] + .05) if k >= 0 else step(p, .0, .1)
        for k in range(-3, FOUND + 4):
            if abs(place(k)) > 270:
                continue
            for j in range(5):
                q = self.chance[(31 * (k + 3) + 7 * j) % 880:][:6]
                a, b = (place(k), ground + 2), (place(k + 1 + j // 3), ground + 2)
                deep = 20 + 52 * q[0]
                line = curve([a, (a[0] + 6 + 14 * q[1], ground + .55 * deep), mid((a[0], ground + deep), (b[0], ground + deep + 12 * q[2] - 6), .5), (b[0] - 6 - 14 * q[3], ground + .6 * deep), b], 30)
                much = lit(k)
                v.path(line.tolist(), .7 + .5 * q[4], web, .22 + .5 * much, cap=False)
                for i in (6, 11, 17, 23):                                # its side threads
                    g = 1.2 + 1.6 * self.chance[(i * 13 + j * 5 + 40 * (k + 3)) % 890]
                    c = (line[i][0] + 13 * math.cos(g), line[i][1] + 13 * math.sin(g))
                    v.path([tuple(line[i]), c], .5, web, .14 + .32 * much)
                if much > .3 and j < 3:
                    f = (.22 * t + q[5]) % 1
                    v.glow(*line[int(29 * f)], 9, .8 * much * math.sin(math.pi * f))
        # who goes there
        walk = cam / 9.5
        moving = min(1.0, abs(self.walked(p + .004)[0] - self.walked(p - .004)[0]) * 40) * (1 - low)
        swing = 15 * math.sin(walk) * moving
        kinds = lambda k: 2 if k == LEFT else (0, 1, 0, 1, 2, 0, 1, 0)[k % 8]
        for k in range(-2, FOUND + 4):
            x = place(k)
            taken = 0 <= k < FOUND and k != LEFT and p >= when[k]
            if abs(x) > 200:
                continue
            if taken:
                young = .42 * step(p, when[k] + .10, when[k] + .30)      # another one comes up
                self.mushroom(v, x + 5, ground, young, kinds(k))
            else:
                seen = step(p, when[k] - .10, when[k] - .03) if 0 <= k < FOUND else .0
                if k != LEFT:
                    v.glow(x, ground - 12, 34, .6 * seen)
                self.mushroom(v, x, ground, 1.0 + .10 * (k % 3), kinds(k), .45 + .55 * seen if k >= 0 else 1.0)
        foot = ground + 1
        hip = (sx - 13 * low, foot - (.478 - .135 * low) * h + 1.5 * abs(math.sin(walk)) * moving)
        basket = (sx - 13 - 12 * low, foot - .36 * h + 5 * low)
        reach = mid((sx + 16 + .5 * swing, foot - .40 * h), (sx + 40, foot - 13), low)
        coat = v.pal.mix("main", "accent", .22)
        look = step(p, when[LEFT] - .04, when[LEFT]) * (1 - step(p, when[LEFT], when[LEFT] + .04))
        out = body(v, hip, h, coat, self.who(5), [basket, reach], [(sx - 6 - swing - 8 * low, foot), (sx + 6 + swing + 6 * low, foot)], lean=.04 + .98 * low, face=1, nod=.18 - .1 * low + .30 * look, turn=.4)
        bx, by = out["hands"][0]
        picked = [k for k in range(FOUND) if k != LEFT and p >= when[k]]
        for j, k in enumerate(picked):
            f = step((p - when[k]) * T, .0, .65)
            spot = (bx - 9 + 18 * ((j * .618) % 1), by + 19 - 1.0 * j)
            q = mid((place(k), ground - 4), spot, f)
            self.mushroom(v, q[0], q[1] - 34 * f * (1 - f), 1.0 - .36 * f, kinds(k), 1, .7 * math.sin(2.1 * j) * f)
        v.path(arc(bx, by + 16, 15, math.pi, TAU, 1.05, 19), 1.8, v.pal.mix((.62, .43, .24), "text", .1), 1)
        straw = v.pal.mix((.68, .48, .27), "background", .08)
        v.path([(bx - 17, by + 15), (bx + 17, by + 15), (bx + 12.5, by + 32), (bx - 12.5, by + 32)], .8, v.pal.mix(straw, (0, 0, 0), .4), 1, closed=True, fill=straw)
        v.lines([((bx - 16 + 1.4 * j, by + 19 + 4 * j), (bx + 16 - 1.4 * j, by + 19 + 4 * j)) for j in range(3)] + [((bx - 14 + 5.6 * j, by + 15), (bx - 10.5 + 4.2 * j, by + 32)) for j in range(6)], .8, v.pal.mix(straw, (0, 0, 0), .35), .8)
        v.tick(sum(step((p - when[k]) * T, -.02, .02) for k in range(FOUND) if k != LEFT), sx + 40, ground, "marimba", .8, height=.25 + .08 * len(picked))


def test():
    s, rate = stays()
    day = lambda s: sum(n * (1 - math.exp(-q)) for n, q in zip(RIPE, s)) / (sum(s) + WALK * len(s))
    assert abs(day(s) - rate) < 1e-9
    r = Rng(3)
    for _ in range(4000):                                                # no other way to spend the day brings more
        assert day([max(0.0, q + r.uniform(-.5, .5)) for q in s]) <= rate + 1e-12
    assert s[1] > s[0] > s[2] > 0, "a richer bush holds one longer"
    for seed in range(20):
        q = Foraging(dict(what="berries"), Rng(seed))
        left = [sum(1 for (x, _), w in q.berries if w is None and abs(x - b) < 45) for b in q.BUSH]
        assert min(left) >= 2 and len(q.picks) + sum(left) == sum(RIPE), left
        assert q.at[-1][1] < .91 and all(a <= w <= b for (a, b), k in zip(q.at, range(3)) for w, (x, _) in q.picks if abs(x - q.BUSH[k]) < 45)
    w = finds()
    assert (np.diff(w) > 0).all() and (np.diff(w, 2) < 0).all() and w[-1] < .9, "the eye does not learn"
    q = Foraging(dict(what="mushrooms"), Rng(1))
    way = [q.walked(x)[0] for x in np.linspace(0, 1, 500)]
    assert min(np.diff(way)) >= -1e-12
    for k, x in enumerate(w):
        assert abs(q.walked(x)[0] - k) < 1e-9 and (q.walked(x)[1] > .999) == (k != LEFT)
    draw_all(Foraging)
    print("foraging all right")


if __name__ == "__main__":
    test()
