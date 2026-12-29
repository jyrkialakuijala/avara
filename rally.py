"""The picture "rally": two sides of a net play together, and the eye goes from concept to concept with the ball.

  volley  up to three on each side, each with a name; the ball flies as a ball does, with one gravity for all. Three touches for each side, and nobody touches it twice in a row
  pong    the same on an old screen: a light goes at an even speed from word to word, sometimes over the wall, where it leaves at the angle at which it came

Nobody wins: what counts is how long they keep it in the air.

  python3 rally.py       tests
"""
import math

import numpy as np

import people
import pictures  # noqa: F401  (first: it and the modules below need each other)
from conflict import draw_all
from modern import arc, box
from performers import body
from rng import Rng
from stage import step
from work import Work, mid

TAU = 2 * math.pi
G = 470.0                                                    # gravity, in units of the picture / s^2
TOUCH, NET, FLOOR = 8.0, 30.0, 106.0                         # where the ball is touched, the top of the net, the ground
PASS, OVER = .92, 1.22                                       # s in the air
SPEED, SIDE, WALL = 205.0, 98.0, 112.0                       # of the light in pong; where the paddles are; the walls
LONG = 90.0                                                  # s that are planned
DIGITS = "1110111 0010010 1011101 1011011 0111010 1101011 1101111 1010010 1111111 1111011".split()


def sides(names):
    """Those on the left, those on the right; the left ones come first"""
    n = (len(names) + 1) // 2
    return list(range(n)), list(range(n, len(names)))


def turns(names, r, long, most=3):
    """Who has the ball, one after the other, for long s: all of one side, in an order that changes, then all of the other"""
    out, side = [], 0
    both = sides(names)
    while len(out) < long:
        some = list(both[side])
        for i in range(len(some) - 1, 0, -1):
            j = r.below(i + 1)
            some[i], some[j] = some[j], some[i]
        out += some[:most]
        side = 1 - side
    return out


def fold(y, wall=WALL):
    """A straight way that the walls reflect"""
    q = (y + wall) % (4 * wall)
    return q - wall if q < 2 * wall else 3 * wall - q


class Rally(Work):
    """Two sides of a net play a ball to each other, and each player is a concept that lights up when it has the ball: volley (up to six people, a real volleyball), pong (an old video game, where the ball goes from word to word)"""
    about = ("a polarity, two sides that need each other, a dialogue, give and take, cooperation and competition, trade, ideas that go back and forth, teamwork, to and fro between concepts (volley); "
             "the same for technology, games, computers, dry or abstract concepts, supply and demand, question and answer (pong). names: 2 to 6 short words, first those of the left side, then those of the right side")
    options = dict(what="volley", names=["question", "answer"])
    least = dict(names=(2, 6))
    WHATS = ["volley", "pong"]

    def make(self, r):
        super().make(r)
        self.left, self.right = sides(self.names)
        self.order = turns(self.names, Rng(self.seed), 160)
        self.at, now = [], .8
        for k, n in enumerate(self.order):
            self.at.append(now)
            after = self.order[k + 1] if k + 1 < len(self.order) else n
            if self.what == "volley":
                now += OVER if (n in self.left) != (after in self.left) else PASS
            else:
                now += self.way(k)[2] / SPEED

        self.at = np.array(self.at)

    def turn(self, t):
        """-> which touch was the last one, s since it, s to the next one"""
        k = int(np.clip(np.searchsorted(self.at, t, "right") - 1, 0, len(self.at) - 2))
        return k, t - self.at[k], self.at[k + 1] - t

    def lit(self, n, t):
        """How bright the name is: it stays a while"""
        some = [t - q for q, m in zip(self.at, self.order) if m == n and -.12 < t - q < 4]
        return max([step(s, -.12, .03) * math.exp(-max(0, s) / .8) for s in some] + [0.0])

    # ---- volley
    def spot(self, n):
        some = self.left if n in self.left else self.right
        far = [[0], [-1, 1], [-1, 0, 1]][len(some) - 1][some.index(n)]
        return (-1 if n in self.left else 1) * 94.0 + 56.0 * far

    def ball(self, t):
        k, since, _ = self.turn(t)
        a, b, lasts = self.spot(self.order[k]), self.spot(self.order[k + 1]), self.at[k + 1] - self.at[k]
        f = since / lasts
        if since < 0:                                                    # the first one throws it up
            return a, TOUCH + 34 * min(1.0, -since / .8)
        return a + (b - a) * f, TOUCH - .5 * G * lasts * since + .5 * G * since ** 2

    def draw_volley(self, v, t):
        v.glow(0, -60, 230, .30)
        sand = v.pal.mix(v.pal.mix((.80, .66, .44), "accent", .2), "background", .55 if v.pal.dark else .25)
        v.path([(-186, FLOOR - 8), (186, FLOOR - 8), (186, 152), (-186, 152)], 0, sand, 1, closed=True, fill=sand)
        v.path([(-168, FLOOR + 3), (168, FLOOR + 3)], 1.6, "text", .5)
        # the net
        v.path([(0, NET - 6), (0, FLOOR + 2)], 4, "silver", 1, cap=True)
        mesh = [((-3 + 0 * j, NET + 5 * j), (3, NET + 5 * j)) for j in range(8)]
        v.lines(mesh, .8, "silver", .9)
        v.path([(-3, NET - 1), (3, NET - 1)], 4.5, "text", 1)
        x, y = self.ball(t)
        k, since, left = self.turn(t)
        for n, name in enumerate(self.names):
            px = self.spot(n)
            near = max(math.exp(-(since / .20) ** 2) if self.order[k] == n and since >= 0 else 0.0, math.exp(-(left / .26) ** 2) if self.order[k + 1] == n else 0.0, 1.0 if self.order[k] == n and since < 0 else 0.0)
            inward = 1 if n in self.left else -1
            over = (self.order[k] == n and (self.order[k + 1] in self.left) != (n in self.left)) or (self.order[k + 1] == n and k + 2 < len(self.order) and (self.order[k + 2] in self.left) != (n in self.left))
            hop = 9 * near * over
            squat = 5 * math.exp(-((left - .42) / .16) ** 2) * (self.order[k + 1] == n)
            h = 88.0
            foot = FLOOR + 2 - hop
            hip = (px, foot - .478 * h + squat)
            look = max(-1.0, min(1.0, (x - px) / 40)) if abs(x - px) > 3 else 0.0
            idle = 2 * math.sin(2.1 * t + n)
            up = [(px - 6, TOUCH + 9), (px + 6, TOUCH + 9)]
            down = [(px - 13 + 5 * inward, foot - .50 * h + idle), (px + 13 + 5 * inward, foot - .50 * h - idle)]
            coat = v.pal.mix("accent", "text", .08) if n in self.left else v.pal.mix("main", "text", .12)
            body(v, hip, h, coat, self.who(n), [mid(a, b, near) for a, b in zip(down, up)], [(px - 9, foot), (px + 9, foot)], face=look, turn=.8, nod=-.10 * look * inward * near, knees=(-1, 1))
            some = self.left if n in self.left else self.right
            low = 15 * (some.index(n) % 2) if len(some) > 1 else 0
            a = self.lit(n, t)
            wide = 160 if len(some) == 1 else 100
            v.glow(px, FLOOR + 17 + low, 50, .55 * a)
            v.words(px, FLOOR + 21 + low, name, 12.5 + 2.5 * a, v.pal.mix("silver", "accent" if v.pal.dark else "text", a), .75 + .25 * a, bold=True, align=.5, most=wide)
        for j in range(9, 0, -1):
            if t - .035 * j > 0:
                v.dot(*self.ball(t - .035 * j), 6.5 * (1 - .07 * j), "light", .10 * (1 - j / 10))
        v.dot(x + 3, FLOOR + 3, 6 * (1 - .25 * min(1, (FLOOR - y) / 200)), (0, 0, 0), .25)
        ball = v.pal.mix((.98, .95, .86), "accent", .08)
        w = 5.0 * t
        v.glow(x, y, 26, .5)
        v.dot(x, y, 8.2, ball)
        for j in range(3):
            g = w + TAU * j / 3
            v.path([(x + 8 * math.cos(g), y + 8 * math.sin(g)), (x + 3 * math.cos(g + .8), y + 3 * math.sin(g + .8)), (x + 8 * math.cos(g + 1.7), y + 8 * math.sin(g + 1.7))], .9, v.pal.mix(ball, (.2, .2, .3), .55), 1)
        if t >= self.at[0]:
            v.tick(k + 1 + min(.99, max(0, since / (since + left))), x, y, "drum", .75, height=.75 if (self.order[k] in self.left) != (self.order[k + 1] in self.left) else .35)

    def who(self, k):
        return people.families(9, self.seed, self.audience)[k % 9].member(k // 9, "adult")

    # ---- pong
    def row(self, n):
        some = self.left if n in self.left else self.right
        return [[0], [-46, 46], [-70, 0, 70]][len(some) - 1][some.index(n)]

    def plan(self, k):
        """The k-th word in pong: the sides change after each"""
        some = self.left if k % 2 == 0 else self.right
        own = [n for n in self.order if n in some]
        return own[k // 2 % len(own)]

    def way(self, k):
        """From the k-th word to the next one -> y there, y in the end (beyond the wall, if it is reflected), length"""
        a, b = self.row(self.plan(k)), self.row(self.plan(k + 1))
        q = self.chance[(k * 7) % 900]
        if q < .22:
            b = 2 * WALL - b
        elif q < .44:
            b = -2 * WALL - b
        return a, b, math.hypot(2 * SIDE, b - a)

    def light(self, t):
        k, since, _ = self.turn(t)
        a, b, long = self.way(k)
        f = max(0.0, since) * SPEED / long
        s = -1 if k % 2 == 0 else 1
        return s * SIDE * (1 - 2 * f), fold(a + (b - a) * f)

    def draw_pong(self, v, t):
        k, since, left = self.turn(t)
        shine = "accent"
        v.path(box(0, 0, 366, 254, 10), 1.2, "steel", .8, closed=True, fill=v.pal.mix("background", "field", .5))
        v.lines([((0, y), (0, y + 9)) for y in range(-114, 114, 18)], 3, "silver", .35)
        v.lines([((-178, s * (WALL + 6)), (178, s * (WALL + 6))) for s in (-1, 1)], 2.5, "silver", .6)
        # how often, in the digits of that time
        n = 0 if t < self.at[0] else k + 1
        digits = str(n)
        for i, d in enumerate(digits):
            x0 = (i - len(digits) / 2) * 22 + 4
            y0 = -100
            on = DIGITS[int(d)]
            bars = ((0, 0, 14, 3), (0, 0, 3, 14), (11, 0, 3, 14), (0, 11, 14, 3), (0, 11, 3, 14), (11, 11, 3, 14), (0, 22, 14, 3))
            v.rects([(x0 + p, y0 + q, w, h) for (p, q, w, h), o in zip(bars, on) if o == "1"], "silver", .55)
        for s, some in ((-1, self.left), (1, self.right)):
            for n in some:
                y = self.row(n)
                a = max([step(t - q, -.10, .02) * math.exp(-max(0, t - q) / .8) for j, q in enumerate(self.at[max(0, k - 8):k + 2], max(0, k - 8)) if self.plan(j) == n and t - q > -.1] + [0.0])
                v.glow(s * 142, y, 56, .65 * a)
                v.path(box(s * 143, y, 70, 30, 3), 1.4, v.pal.mix("steel", shine, a), 1, closed=True, fill=v.pal.mix("background", shine, .06 + .16 * a))
                v.words(s * 143, y + 4.5, self.names[n], 13, v.pal.mix("silver", "text", a), .8 + .2 * a, bold=True, align=.5, most=62)
            # the paddle goes to where the light will come
            mine = [j for j in range(max(0, k - 2), k + 4) if (j % 2 == 0) == (s < 0)]
            before, after = max([j for j in mine if j <= k], default=mine[0]), min([j for j in mine if j > k], default=mine[-1])
            f = step(t, self.at[before] + .15, self.at[after] - .12) if after > before else 0.0
            y = self.row(self.plan(before)) * (1 - f) + self.row(self.plan(after)) * f
            hit = math.exp(-abs(t - self.at[before]) / .12) if t >= self.at[before] else 0.0
            v.rects([(s * (SIDE + 5) - 3 + s * 2 * hit, y - 17, 6, 34)], v.pal.mix("light", "text", hit))
        for j in range(7, 0, -1):
            if t - .03 * j > self.at[0]:
                x, y = self.light(t - .03 * j)
                v.rects([(x - 4, y - 4, 8, 8)], shine, .16 * (1 - j / 8))
        x, y = self.light(t)
        v.glow(x, y, 30, .7)
        v.rects([(x - 4.5, y - 4.5, 9, 9)], v.pal.mix(shine, "text", .5))
        if 0 <= since < .35:                                             # a ring of squares, where it was touched
            x0, y0 = (-1 if k % 2 == 0 else 1) * SIDE, self.row(self.plan(k))
            v.rects([(x0 + 70 * since * math.cos(TAU * j / 8) - 1.5, y0 + 70 * since * math.sin(TAU * j / 8) - 1.5, 3, 3) for j in range(8)], shine, 1 - since / .35)
        if t >= self.at[0]:
            v.tick(k + 1 + min(.99, max(0, since / (since + left))), x, y, "xylophone", .7, height=.5 - self.row(self.plan(k)) / 200)


def test():
    for n in range(2, 7):
        names = [f"w{k}" for k in range(n)]
        for seed in range(12):
            q = Rally(dict(what="volley", names=names), Rng(seed))
            assert q.at[-1] > LONG and all(a != b for a, b in zip(q.order, q.order[1:])), "somebody touches it twice"
            assert set(q.order[:n]) == set(range(n)), "somebody never gets the ball"
            for k in range(40):
                a, b = q.at[k], q.at[k + 1]
                x, y = q.ball(b - 1e-7)
                assert abs(x - q.spot(q.order[k + 1])) < 1e-3 and abs(y - TOUCH) < 1e-3
                some = [q.ball(t) for t in np.linspace(a, b - 1e-6, 60)]
                assert min(y for _, y in some) > -146, "out of the picture"
                if (q.order[k] in q.left) != (q.order[k + 1] in q.left):
                    assert min(some, key=lambda p: abs(p[0]))[1] < NET - 9, "into the net"
            g = Rally(dict(what="pong", names=names), Rng(seed))
            t = np.arange(1, 40, .01)
            way = np.array([g.light(x) for x in t])
            assert abs(way[:, 1]).max() <= WALL + 1e-9 and abs(way[:, 0]).max() <= SIDE + 1e-9
            fast = np.hypot(*np.diff(way, axis=0).T) / .01
            assert abs(np.median(fast) - SPEED) < .01 and fast.max() < SPEED + 1e-6, "its speed changes"
            for k in range(20):
                x, y = g.light(g.at[k + 1] - 1e-7)
                assert abs(y - g.row(g.plan(k + 1))) < 1e-3, "past the paddle"
            assert {g.plan(k) for k in range(8)} == set(range(n))
    draw_all(Rally)
    print("rally all right")


if __name__ == "__main__":
    test()
