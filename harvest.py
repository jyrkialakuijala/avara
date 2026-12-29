"""The picture "harvest": what is patient, and grows.

  apple    a tree grows, blooms, and carries apples; somebody comes and picks one
  cherry   a tree covered with blossoms; the wind takes them, and cherries grow. A bird takes its part
  carrots  one sees into the ground: the roots grow long before anybody sees them, and then they are pulled out

  python3 harvest.py       tests
"""
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from absorbed import step_even
from modern import arc
from performers import Performer, body, window
from rng import Rng
from stage import pink, step
from tales import curve, tube
from work import Gesture, mid, put

TAU = 2 * math.pi


def grown_tree(r, levels=6):
    """Branches: (from, to, width, birth 0 .. 1), the thick ones first; and the ends of the twigs. The areas of two branches make that of the one before (Leonardo)"""
    some, ends = [], []

    def grow(p, w, long, wide, n):
        w = w + r.uniform(-.10, .10)
        bent = w - .10 * (w + math.pi / 2)                               # it turns to the light
        q = (p[0] + long * math.cos(bent), p[1] + long * math.sin(bent))
        some.append((p, q, wide, n / (levels + 1)))
        if n == levels:
            ends.append(q)
            return
        part = r.uniform(.35, .65)
        for s, f in ((-1, part), (1, 1 - part)):
            grow(q, bent + s * r.uniform(.36, .68), long * r.uniform(.74, .88), wide * math.sqrt(f), n + 1)
    grow((0, 0), -math.pi / 2, 52, 19, 0)
    return sorted(some, key=lambda q: q[3]), np.array(ends)


class Harvest(Gesture):
    """Patient growth: apple (a tree grows, blooms and carries apples, and somebody picks one), cherry (a sea of blossoms, falling petals, then cherries), carrots (one sees them grow in the ground until they are pulled out)"""
    about = "patience, slow growth, investment that pays off late, seasons, nature, food, gratitude (apple); beauty that passes, spring, renewal (cherry); hidden progress, work that nobody sees until the end, results (carrots)"
    options = dict(what="apple")
    WHATS = ["apple", "cherry", "carrots"]

    def make(self, r):
        super().make(r)
        if self.what == "carrots":
            return
        while True:                                                      # a tree that is neither too wide nor too low
            self.branches, self.ends = grown_tree(r)
            lo, hi = self.ends.min(0), self.ends.max(0)
            if 200 < hi[0] - lo[0] < 290 and abs(hi[0] + lo[0]) < 60 and 170 < -lo[1] < 240:
                break
        self.leafs = np.array([(k, r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(), r.uniform()) for k in range(len(self.ends)) for _ in range(9)])
        self.fruits = []
        for k in range(4000):
            e = self.ends[r.below(len(self.ends))]
            q = (e[0] + r.uniform(-9, 9), e[1] + r.uniform(2, 16))
            if len(self.fruits) < (22 if self.what == "apple" else 46) and all(math.dist(q, o) > (22 if self.what == "apple" else 13) for o in self.fruits):
                self.fruits.append(q)

    def ground(self, v, t, y, sky, low, grass):
        for k in range(24):
            v.rects([(-186, -147 + 12 * k, 372, 12.6)], v.pal.mix(sky, low, k / 23), 1)
        v.glow(-118, -100, 80, .6)
        v.dot(-118, -100, 13, v.pal.mix("accent", (1, 1, .9), .65), 1)
        for layer in range(2):
            line = [(x, y - 26 + 14 * layer - (30 - 12 * layer) * (.5 + .3 * math.sin(.018 * x + 2 * layer) + .2 * math.sin(.043 * x + layer))) for x in np.linspace(-186, 186, 60)]
            v.path([(-186, 147)] + line + [(186, 147)], 0, "main", 1, closed=True, fill=v.pal.mix(grass, low, .55 - .25 * layer))
        v.path([(-186, y - 8), (186, y - 8), (186, 147), (-186, 147)], 0, "main", 1, closed=True, fill=grass)

    def tree(self, v, t, p, x0, y0, z):
        """-> a function: a place of the tree on the screen"""
        size = .16 + .84 * step(p, 0, .34)
        wind = lambda q: .014 * abs(q[1]) * pink(.5 * t + .004 * q[1], .013 * q[0]) + .01 * abs(q[1]) * math.sin(.9 * t)
        at = lambda q: (x0 + z * size * (q[0] + wind(q)), y0 + z * size * q[1])
        bark = v.pal.mix((.38, .27, .20), "background", .08)
        for a, b, wide, birth in self.branches:
            g = step_even((step(p, 0, .34) * 1.3 - birth) / .3)
            if g > 0:
                v.path([at(a), at(mid(a, b, g))], max(.7, wide * z * size * (.35 + .65 * step(p, 0, .4))), bark, 1, cap=True)
        for s in (-1, 1):
            v.path([(x0 + s * 17 * size * z, y0 + 3), (x0 + s * 6 * size * z, y0 - 9 * size * z), (x0, y0 - 16 * size * z), (x0, y0 + 3)], 0, bark, 1, closed=True, fill=bark)
        return at

    def crowns(self, v, at, size, tones, many=1.0, spread=11.0, skip=0.0):
        """Leaves or blossoms, some of each tone"""
        if size <= .02:
            return
        n = len(tones)
        for j, tone in enumerate(tones):
            some = [at((self.ends[int(k)][0] + spread * a, self.ends[int(k)][1] + spread * b)) for i, (k, a, b, c, d) in enumerate(self.leafs) if i % n == j and skip <= c < many]
            if some:
                v.dots(some, size, tone, 1)

    def petals(self, v, t, a, tone, ground, n=60):
        for k in range(n):
            f = (t * (.16 + .08 * self.chance[k]) + self.chance[100 + k]) % 1
            x = -90 + 230 * self.chance[200 + k] + 90 * f + 12 * math.sin(6 * f + k)
            y = -90 + 90 * self.chance[(37 * k) % 300] + (ground + 60) * f
            if y < ground + 20:
                v.path(put([(-2.8, 0), (0, -1.5), (2.8, 0), (0, 1.5)], x, y, 3 * t + k), 0, tone, 1, closed=True, fill=tone, fill_a=a * min(1, 6 * f))

    def draw_apple(self, v, t):
        with window(v):
            self.see_fruit(v, t, True)

    def draw_cherry(self, v, t):
        with window(v):
            self.see_fruit(v, t, False)

    def see_fruit(self, v, t, apple):
        p, y0 = self.p, 104.0
        soft = lambda c, q=.10: v.pal.mix(c, "background", q)
        late = step(p, .60, .85)
        self.ground(v, t, y0, soft((.42, .66, .90)), soft(v.pal.mix((.86, .92, .95), (1.0, .84, .62), late * apple)), soft(v.pal.mix((.44, .64, .30), (.60, .60, .28), late * apple)))
        x0, z = (-14, .98) if apple else (0, 1.0)
        at = self.tree(v, t, p, x0, y0, z)
        begin, stop = (.32, .50) if apple else (.24, .54)
        bloom = step(p, begin, begin + .09) * (1 - step(p, stop - .06, stop + .05))
        leaf = step(p, .20, .34) if apple else step(p, .50, .64)
        green = [soft(q) for q in ((.24, .44, .20), (.33, .55, .24), (.44, .64, .28))]
        if apple:
            green = [v.pal.mix(q, soft((.66, .58, .22)), .35 * step(p, .74, .95)) for q in green]
        self.crowns(v, at, 6.4 * leaf, green, 1.0 if not apple else .85)
        white = [soft(q, .04) for q in (((.99, .92, .93), (1, .98, .97), (.97, .80, .85)) if apple else ((.97, .72, .80), (.99, .84, .89), (.93, .58, .70)))]
        self.crowns(v, at, (4.0 if apple else 7.4) * bloom, white, .38 if apple else 1.0, 13)
        gone = step(p, stop - .07, stop) * (1 - step(p, stop + .07, stop + .16))
        self.petals(v, t, gone, white[0], y0)
        if not apple:                                                    # they lie on the grass
            lie = step(p, stop - .04, stop + .08) * (1 - .6 * step(p, .8, 1))
            for k in range(90):
                v.dot(-130 + 270 * self.chance[k], y0 + 30 * self.chance[100 + k], 1.6, white[k % 3], lie * (self.chance[200 + k] < lie))
        size = step(p, stop + .02, .80)
        ripe = step(p, .64, .84)
        n = 0
        pick = min(range(len(self.fruits)), key=lambda k: math.dist(self.fruits[k], (62, -92)) if apple else math.dist(self.fruits[k], (70, -150)))
        reach = step(p, .885, .925)
        for k, q in enumerate(self.fruits):
            if size <= 0:
                break
            own = step(ripe, .5 * self.chance[k], .5 * self.chance[k] + .5)
            x, y = at(q)
            if k == pick:
                continue
            fall = (p - .80 - .02 * (k % 7)) * self.seconds if apple and k % 6 == 1 else -1
            if fall > 0:                                                 # some fall by themselves
                n += 1
                y = min(y0 + 6 + 3 * (k % 4), y + 200 * fall * fall)
            self.fruit(v, x, y, size, own, k, apple, soft)
        if apple:
            come = step(p, .78, .88)
            x, y = at(self.fruits[pick])
            stand = x + 26
            px = 200 + (stand - 200) * come
            walk = 9 * math.sin(3.4 * t) * (0 < come < 1)
            bite = step(p, .95, .99)
            h = min(124, max(96, (y0 + 14 - y) / 1.02))
            home = (px - 15, y0 + 14 - .60 * h)
            hand = mid(home, (x + 3, y + 3), reach) if reach < 1 else mid((x + 3, y + 3), (px - 12, y0 + 14 - .80 * h), step(p, .93, .97))
            if come > 0:
                got = body(v, (px, y0 + 14 - .485 * h), h, "accent", self.who(3), [hand, (px + 13, y0 + 14 - .46 * h)], [(px - 5 - walk, y0 + 13), (px + 5 + walk, y0 + 13)], face=-1, turn=.6, knees=(1, 1), nod=.20 * (1 - bite) * reach)
                hand = got["hands"][0]
            taken = reach >= 1
            fx, fy = hand if taken else (x, y)
            self.fruit(v, fx - 2 * taken, fy - 5 * taken, size, step(ripe, .3, .9), pick, True, soft)
            if taken:
                v.glow(fx, fy - 4, 26, .5)
                v.spark(fx, fy - 5, math.exp(-1.5 * (p - .925) * self.seconds), 1.5)
            v.tick(n + reach, 40, 60, "wood", .8, height=.35 + .1 * (n % 4))
        else:
            x, y = at(self.fruits[pick])
            come, leave = step(p, .80, .88), step(p, .93, 1.0)
            bx, by = mid(mid((210, -150), (x + 14, y - 8), come), (-230, -120), leave)
            if come > 0:
                fly = come < 1 or leave > 0
                Performer.bird(self, v, bx, by - 10 * math.sin(math.pi * come) * (come < 1), .85, math.sin(13 * t) if fly else 0, -1, tuck=float(not fly), sit=.4 * (not fly), color=(.16, .16, .20))
            held = come >= 1 and p > .905
            self.fruit(v, bx - 17 if held else x, by + 4 if held else y, size, 1, pick, False, soft)
            v.tick(sum(ripe > .5 * self.chance[k] + .3 for k in range(24)), 0, 0, "xylophone", .5, height=.4 + .02 * n)

    def fruit(self, v, x, y, size, ripe, k, apple, soft):
        if apple:
            r = 6.8 * size * (.85 + .3 * self.chance[60 + k])
            red = v.pal.mix((.80, .14, .12), "accent", .10)
            c = soft(v.pal.mix((.55, .70, .28), red, ripe), .04)
            v.path([(x, y - r), (x + .8, y - 1.6 * r)], .9, soft((.35, .25, .18)), 1)
            v.dots([(x - .32 * r, y), (x + .32 * r, y)], .80 * r, c, 1)
            v.dot(x - .40 * r, y - .30 * r, .24 * r, (1, 1, 1), .5 * ripe)
            return
        r, red = 3.6 * size, soft(v.pal.mix((.66, .74, .36), v.pal.mix((.78, .06, .14), "accent", .05), ripe), .03)
        for s in (-1, 1):
            v.path([(x, y - 11 * size), (x + s * 3.8 * size, y)], .7, soft((.36, .50, .22)), 1)
            v.dot(x + s * 4 * size, y + 1.4 * s, r, red, 1)
            v.dot(x + s * 4 * size - .35 * r, y + 1.4 * s - .35 * r, .26 * r, (1, 1, 1), .6 * ripe)

    def draw_carrots(self, v, t):
        with window(v):
            self.see_carrots(v, t)

    def see_carrots(self, v, t):
        p, top = self.p, 8.0
        soft = lambda c, q=.10: v.pal.mix(c, "background", q)
        self.ground(v, t, top + 6, soft((.45, .68, .90)), soft((.90, .92, .90)), soft((.46, .62, .32)))
        v.path([(-186, top)] + [(x, top + 1.5 * math.sin(.3 * x)) for x in np.linspace(-186, 186, 90)] + [(186, 147), (-186, 147)], 0, "main", 1, closed=True, fill=soft((.34, .23, .16)))
        for k in range(120):                                             # stones; it is darker below
            x, y = -184 + 368 * self.chance[k], top + 8 + 130 * self.chance[(k * 7 + 40) % 700]
            v.dot(x, y, 1 + 2.6 * self.chance[(k * 3 + 90) % 700] ** 2, soft((.50, .40, .32) if k % 3 else (.24, .16, .11)), .7)
        a = [(-150 + 60 * math.sin(.12 * t) + 5 * q, 112 + 5 * math.sin(.9 * q + 2 * t)) for q in range(9)]
        v.path(a, 4.6, soft((.80, .50, .46)), 1, cap=True)                    # an earthworm
        many, first, each = 7, .60, .052
        place = lambda k: -132 + 44 * k
        at = (p - first) / each
        drops = step(p, .05, .10) * (1 - step(p, .45, .52))
        for k in range(46):                                              # rain now and then
            f = (1.3 * t + self.chance[k]) % 1
            v.path([(-184 + 368 * self.chance[50 + k], -146 + 154 * f), (-185 + 368 * self.chance[50 + k], -138 + 154 * f)], .8, soft((.55, .74, .95)), .6 * drops * (math.sin(.9 * t) > 0))
        out = 0
        k = int(min(many - 1, max(0, at)))
        f = at - k
        px = place(k) - 44 * (1 - step(f, 0, .3)) * (k > 0) + 22
        come = step(p, first - .08, first)
        px = 210 + (px - 210) * come
        hold = None
        for j in range(many):
            x = place(j)
            g = step(p, .04 + .02 * self.chance[600 + j], .56)
            long, wide = (74 + 22 * self.chance[610 + j]) * g, (17 + 5 * self.chance[620 + j]) * g ** 1.4
            pull = step(at - j, .35, .62)
            y, x1, w = top - 1, x, 0.0
            if pull > 0:
                shake = 1.6 * math.sin(40 * t) * (pull < .3)
                x1, y = x + shake, top - 1 - (long + 14) * pull
                done = step(at - j, .68, 1.05)
                if done > 0:                                             # they are laid down in the grass
                    end = (-128 + 21 * j, top - 13 - 4 * (j % 2))
                    (x1, y), w = mid((x1, y), end, done), -1.25 * done
                    y -= 14 * math.sin(math.pi * done)
                else:
                    hold = (x1, y - 7)
                out += 1
            turn = lambda q: put(q, x1, y, w)
            hole = step(at - j, .4, .7)
            if hole > 0:
                v.path([(x - 9, top + 1), (x + 9, top + 1), (x + 3, top + 40), (x - 3, top + 40)], 0, soft((.2, .13, .09)), 1, closed=True, fill=soft((.22, .15, .11)), fill_a=hole)
            leaf = step(p, .02 + .02 * self.chance[600 + j], .40)
            green = soft((.32, .58, .24))
            for q in range(7):
                b = -math.pi / 2 + (q - 3) * .21 + .05 * pink(.7 * t, q + j)
                high = (30 + 14 * self.chance[(630 + q + 7 * j) % 700]) * leaf
                stem = [(high * i / 6 * math.cos(b), -high * i / 6 * -math.sin(b) * (1 - .10 * (i / 6) ** 2 * abs(q - 3) * .5)) for i in range(7)]
                v.path(turn(stem), 1.1, green, 1)
                for i in range(2, 7):
                    e = 4.6 * leaf * (1 - .08 * i)
                    v.path(turn([(stem[i][0] - e, stem[i][1] - .8 * e), stem[i], (stem[i][0] + e, stem[i][1] - .8 * e)]), 1.3, green, 1, cap=True)
            if g > .02:
                orange = v.pal.mix((.96, .50, .14), "accent", .12)
                line = [(0, 0), (.5, .18 * long), (0, .5 * long), (-1 + 2 * self.chance[640 + j], .8 * long), (3 * math.sin(j), long)]
                tube(v, turn(line), [wide * .8, wide, wide * .72, wide * .38, .8], orange, 1, v.pal.mix(orange, (0, 0, 0), .3))
                for i in range(5):
                    yy = long * (.14 + .15 * i)
                    ww = wide * (.40 - .06 * i)
                    v.path(turn([(-ww, yy), (-ww * .3, yy + 1)]), .8, v.pal.mix(orange, (0, 0, 0), .3), .8)
                for i in range(6):
                    yy = long * (.3 + .1 * i)
                    s = (-1) ** i
                    v.path(turn([(s * wide * .3 * (1 - .1 * i), yy), (s * (wide * .3 + 8 * g), yy + 5)]), .5, soft((.85, .70, .5)), .6 * (1 - pull))
            if 0 < pull < 1 or 0 < at - j - .62 < .4:
                for i in range(9):                                       # earth falls off
                    s = max(0.0, (at - j - .40) * each * self.seconds)
                    v.dot(x1 + 16 * (self.chance[i + 9 * j] - .5) * (1 + 2 * s), min(top, y + 20 + 6 * i + 160 * s * s), 1.6, soft((.30, .20, .14)), .9)
        if come > 0:
            h = 122
            ground = top - 2
            grip = step(f, .15, .35) * (at > 0)
            low = 1 - step(f, .35, .62)
            rest = (px - 12, ground - .50 * h)
            target = hold or ((place(k), top - 10) if at < k + .62 else rest)
            hand = mid(rest, target, grip * (1 - step(f, .68, .85)))
            bend = .85 * grip * low * (1 - step(f, .68, .85))
            walk = 7 * math.sin(4 * t) * (0 < come < 1)
            if at > many:
                hand = (px - 22, ground - .98 * h)
                bend = 0
            got = body(v, (px + 8 * bend, ground - .485 * h + 16 * bend), h, "accent", self.who(6), [(hand[0] + 3, hand[1] + 2), hand], [(px - 7 - walk, ground), (px + 8 + walk, ground)], face=-1, turn=.5, lean=-bend, knees=(1, 1), nod=-.1)
        v.tick(out, 0, top, "wood", .9, height=.25 + .09 * out)


def test():
    r = Rng(2)
    some, ends = grown_tree(r)
    assert len(ends) == 64 and len(some) == 127
    assert abs(sum(w * w for _, _, w, b in some if b == some[-1][3]) - 19 ** 2) < 1e-6          # Leonardo's rule
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for what in Harvest.WHATS:
            for seed in (5, 6, 7):
                q = Harvest(dict(what=what), Rng(seed))
                for q.seconds in (7.0, 23.0):
                    for t in np.linspace(-1, q.seconds + 4, 16):
                        q.draw(v, float(t), .5)
    print("harvest all right")


if __name__ == "__main__":
    test()
