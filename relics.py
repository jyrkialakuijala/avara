"""The picture "relic": things that hold on to time, or show that it has passed.

mirror   somebody looks into a mirror; it breaks, and every shard shows another one
fossil   an ammonite sinks to the bottom of a sea, layer after layer covers it, and the wind and the rain find it again
amber    resin runs down a trunk and closes over an ant; the tree goes, the drop stays and becomes a stone with light in it

  python3 relics.py       tests
"""
import functools
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from insects import Insects
from modern import arc, box
from performers import view
from rng import Rng
from stage import step
from work import Gesture, mid, put

TAU = 2 * math.pi


def clip_to(polygon, a, b, c):
    """The part of a convex polygon with a x + b y <= c (Sutherland and Hodgman)"""
    out = []
    for p, q in zip(polygon, polygon[1:] + polygon[:1]):
        P, Q = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if P <= 0:
            out.append(p)
        if P * Q < 0:
            out.append(mid(p, q, P / (P - Q)))
    return out


@functools.lru_cache(8)
def shards(seed, w, h, x, y):
    """A pane of w times h around (0, 0) breaks at (x, y): the cells of points that lie on rings around the blow, as cracks run outwards and around"""
    r = Rng(seed)
    centres = [(x + 5 * r.uniform(-1, 1), y + 5 * r.uniform(-1, 1))]
    for ring, many in ((17, 6), (40, 8), (74, 10), (118, 11), (165, 9)):
        turn = r.uniform(0, TAU)
        for k in range(many):
            a, q = turn + TAU * (k + .55 * r.uniform(-.5, .5)) / many, ring * r.uniform(.82, 1.18)
            centres.append((x + q * math.cos(a), y + q * math.sin(a)))
    pane, out = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], []
    for i, p in enumerate(centres):
        cell = pane
        for j, q in enumerate(centres):
            if i != j and cell:
                cell = clip_to(cell, q[0] - p[0], q[1] - p[1], (q[0] ** 2 + q[1] ** 2 - p[0] ** 2 - p[1] ** 2) / 2)
        if len(cell) > 2:
            m = tuple(np.mean(cell, axis=0))
            out.append((cell, m, math.hypot(m[0] - x, m[1] - y), [r.uniform(0, 1) for _ in range(6)]))
    return sorted(out, key=lambda k: k[2])


class Relic(Gesture):
    """Things that keep time: mirror (somebody looks into it, it breaks, and every shard shows another one), fossil (an ammonite sinks to the ground of a sea, is covered layer by layer, and is found again when the rock wears away), amber (resin closes over an ant and becomes a stone full of light)"""
    about = ("mirror: identity in pieces, a broken self-image, shame, a family or a truth that falls apart, many versions of one person; fossil: deep time, what remains, old habits and institutions, memory, evidence, being found again; "
             "amber: one moment that is kept, nostalgia, memory, stuck in beauty, protection that is also a prison")
    options = dict(what="mirror")
    WHATS = ["mirror", "fossil", "amber"]
    seconds = 18.0

    def draw(self, v, t, u):
        self.p = min(1.0, max(0.0, t / self.seconds))
        with view(v):
            getattr(self, "draw_" + self.what)(v, max(0.0, t))

    # ---------------------------------------------------------------- the mirror
    PANE, BLOW, HIT = (132, 196), (14, -22), .40                                # its size, where and when it breaks

    def reflection(self, v, t, year=0.0, tone=0.0, look=0.0):
        """Who looks into it: head and shoulders, without a face, before an evening window. year: 0 young, 1 old; tone: which coat; look: which way"""
        young, old = self.who(self.seed % 9, 0, "adult"), self.who(self.seed % 9, 0, "old")
        skin = young[0]
        hair = tuple(a + (b - a) * year for a, b in zip(young[1], old[1]))
        wall = v.pal.mix(v.pal.mix("background", "field", .7), "main", .12)
        v.path([(-90, -120), (90, -120), (90, 120), (-90, 120)], 0, "main", 1, closed=True, fill=wall)
        v.path(box(-36, -52, 44, 66, 1), 0, "main", 1, closed=True, fill=v.pal.mix("light", "accent", .35), fill_a=.55)
        v.lines([((-36, -85), (-36, -19)), ((-58, -52), (-14, -52))], 2.2, wall, 1)
        v.glow(-36, -50, 74, .35)
        sway = 1.4 * math.sin(.7 * t) + 7 * look
        coat = v.pal.mix(v.pal.mix("main", "accent", tone), "background", .22)
        shade = lambda c, f: tuple(q * f for q in v.pal.color(c))
        v.path([(-15 + sway * .5, 34), (-13 + sway * .4, 58), (13 + sway * .4, 58), (15 + sway * .5, 34)], 0, "main", 1, closed=True, fill=shade(skin, .80))
        body = [(-62, 112), (-58, 78), (-46, 66), (-16, 56), (0, 63), (16, 56), (46, 66), (58, 78), (62, 112)]
        v.path([(x + sway * .3, y) for x, y in body], 0, "main", 1, closed=True, fill=coat)
        v.path([(-16 + sway * .3, 56), (0 + sway * .3, 72), (16 + sway * .3, 56)], 3, v.pal.mix(coat, "text", .35), .9, cap=True)
        x = sway
        v.path(arc(x, 2, 33, q=1.22, n=41), 0, "main", 1, closed=True, fill=hair)                          # hair behind the head
        v.path(arc(x, 8, 27, q=1.24, n=41), 0, "main", 1, closed=True, fill=skin)
        v.path(arc(x + 9, 12, 17, q=1.5, n=33), 0, "main", 1, closed=True, fill=shade(skin, .90), fill_a=.6)     # the side away from the window
        v.path(arc(x, -10, 29, math.pi, TAU, 1.0, 25) + [(x + 24, -13), (x + 8, -19), (x - 10, -17), (x - 25, -8)], 0, "main", 1, closed=True, fill=hair)

    def draw_mirror(self, v, t):
        p, (w, h) = self.p, self.PANE
        d = (p - self.HIT) * self.seconds                                         # s since it broke
        v.path([(-186, -146), (186, -146), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "field", .55))
        for k in range(-6, 7):                                                     # wall paper
            v.path([(31 * k, -146), (31 * k, 104)], 7, v.pal.mix("background", "field", .75), .5)
        v.path([(-186, 104), (186, 104), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "steel", .30))
        v.path([(-186, 104), (186, 104)], 2, "steel", .6)
        v.glow(0, -10, 210, .22 + .20 * math.exp(-max(0, d) / .5) * (d > 0))
        Y = -20.0
        gold = v.pal.mix((.80, .62, .30), "accent", .2)
        v.path(box(0, Y, w + 30, h + 30, 9), 1, v.pal.mix(gold, (0, 0, 0), .6), 1, closed=True, fill=v.pal.mix(gold, (0, 0, 0), .30))
        v.path(box(0, Y, w + 20, h + 20, 6), 1.6, v.pal.mix(gold, "text", .35), .9, closed=True)
        v.path(box(0, Y, w + 7, h + 7, 3), 1, v.pal.mix(gold, (0, 0, 0), .6), 1, closed=True, fill=v.pal.mix(gold, (0, 0, 0), .5))
        for sx in (-1, 1):
            for sy in (-1, 1):
                v.dot(sx * (w / 2 + 9), Y + sy * (h / 2 + 9), 5, v.pal.mix(gold, "text", .25), 1)
        v.path(box(0, Y, w, h), 0, "main", 1, closed=True, fill=(.05, .05, .06))         # behind the glass
        bx, by = self.BLOW
        some = shards(self.seed % 5, w, h, bx, by) if d > 0 else [([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], (0.0, 0.0), 0.0, [.5] * 6)]      # (whole, until it breaks)
        fallen = []
        for k, (cell, m, far, q) in enumerate(some):
            since = d - far / 900
            apart = 0.0 if since <= 0 else 1 - math.exp(-since / .10)
            drift = 0.0 if d <= 0 else step(d, .3, self.seconds * .55)
            drop = d - (1.0 + 9.0 * q[3])                                            # some of them fall, one after another
            if q[4] < .30 and drop > 0:
                fallen.append((cell, m, q, drop))
                continue
            turn = apart * (.05 * (q[0] - .5)) + drift * .10 * (q[1] - .5)
            out = apart * (.012 * far + .6)
            dx, dy = (m[0] - bx) / max(far, 1) * out, (m[1] - by) / max(far, 1) * out
            self.shard(v, t, cell, m, dx, Y + dy, turn, q, drift, apart)
        for cell, m, q, drop in fallen:
            floor = 112 + 22 * q[5]
            y, x = Y + m[1] + 165 * drop * drop, m[0] + 26 * (q[0] - .5) * min(drop, 1)
            lies = y >= floor
            y = min(y, floor)
            turn = 2.6 * (q[1] - .5) * min(drop, 1)
            flat = .32 if lies else 1.0
            shape = [(a, b * flat) for a, b in put([(a - m[0], b - m[1]) for a, b in cell], 0, 0, turn)]
            shape = [(x + a, y + b) for a, b in shape]
            glint = .55 + .45 * math.sin(3 * q[2] + 5 * drop) if not lies else .55
            v.path(shape, .8, "text", .8, closed=True, fill=v.pal.mix("light", "field", 1 - .5 * glint), fill_a=.92)
            v.tick(float(lies), x, y, "bell", .22 + .25 * q[2], height=.6 + .4 * q[1], name=f"shard {m[0]:.0f} {m[1]:.0f}")
        if 0 < d < .8:
            a = 1 - d / .8
            v.spark(bx, Y + by, a, 3.0, "text")
        elif d <= 0:
            v.spark(-w / 2 + 14 + 40 * p, Y - h / 2 + 12, .5, .9)
        v.spark(bx + 4 * math.sin(.6 * t), Y + by, .55 * step(d, .6, 2), 1.1)
        v.tick(float(d >= 0), bx, Y + by, "stone", 1, height=.9, name="it breaks")

    def shard(self, v, t, cell, m, dx, dy, turn, q, drift, apart):
        """One piece of the glass, and what it shows: the longer it is broken, the more it goes its own way"""
        c = v.c
        c.save()
        shape = put([(a - m[0], b - m[1]) for a, b in cell], m[0] + dx, m[1] + dy, turn)
        c.new_path()
        for a in shape:
            c.line_to(*v.p(*a))
        c.close_path()
        c.clip()
        ox, oy = v.p(dx + m[0], dy + m[1])
        c.translate(ox, oy)
        c.rotate(turn * 2 + drift * .34 * (q[2] - .5))                              # (a mirror turns what it shows by twice its own turn)
        z = 1 + drift * .35 * (q[5] - .3)
        c.scale(z, z)
        c.translate(-ox + v.z * drift * 26 * (q[0] - .5), -oy + v.z * drift * 26 * (q[1] - .5))
        old = v.ox, v.oy
        v.oy += v.z * -20.0
        self.reflection(v, t, drift * q[3], drift * q[4], drift * 2 * (q[1] - .5))
        v.ox, v.oy = old
        c.restore()
        if apart > 0:
            v.path(shape, 1.0 + .6 * q[0], v.pal.mix("text", "light", .3), .75 * apart, closed=True)
            v.path(shape, 0, "text", 1, closed=True, fill="text", fill_a=.10 * apart * q[2])

    # ---------------------------------------------------------------- the fossil
    SUNK, DUG, REST = .24, .60, (0.0, 62.0)                                         # it lies on the ground; the rock begins to go; where it lies

    def ammonite(self, v, x, y, R, w, t, alive, stone, a=1.0):
        """A shell that grows by the same factor in each turn. alive: with arms and colors; stone: 0 .. 1, how much of it is rock"""
        turns, grow = 3.4, 2.05
        at = lambda b: R * grow ** ((b - TAU * turns) / TAU)
        own = v.pal.mix(v.pal.mix("accent", (.93, .84, .70), .45), (.56, .47, .38), .75 * stone)
        dark = v.pal.mix(own, (.10, .07, .05), .62)
        to = lambda q: put(q, x, y, w)
        if alive > 0:
            for k in range(9):                                                         # its arms
                f = (k - 4) / 4
                q = [(R * .98 + 3 + s, R * .10 + 5 * f + s * (.5 * f + .10 * math.sin(2.4 * t + k + .16 * s))) for s in np.linspace(0, .62 * R * alive, 8)]
                v.path(to(q), 1.7, v.pal.mix("accent", "text", .35), .9 * a * alive, cap=True)
        n = 150
        w_ = np.linspace(TAU * .4, TAU * turns, n)
        outer = [(at(b) * math.cos(b), at(b) * math.sin(b)) for b in w_]
        inner = [(at(b - TAU) * math.cos(b), at(b - TAU) * math.sin(b)) for b in w_]
        turn0 = TAU * (turns % 1)
        spin = lambda q: to(put(q, 0, 0, -turn0))
        last = [(at(b) * math.cos(b), at(b) * math.sin(b)) for b in np.linspace(TAU * (turns - 1), TAU * turns, 70)]
        v.path(spin(last), 0, "main", 1, closed=True, fill=own, fill_a=a)
        if alive > 0:
            e = put([(R * .80, -R * .02)], x, y, w)[0]
            v.dot(*e, 2.6, "text", a * alive)
            v.dot(*e, 1.3, (.05, .05, .06), a * alive)
        for k in range(8, n, 2):                                                       # ribs, bent forward
            b = w_[k]
            r0, r1 = at(b - TAU), at(b)
            rib = [((r0 + (r1 - r0) * f) * math.cos(b + .16 * f * f), (r0 + (r1 - r0) * f) * math.sin(b + .16 * f * f)) for f in (.06, .35, .7, .985)]
            v.path(spin(rib), .5 + 1.1 * (r1 - r0) / R, dark, .62 * a)
        shine = [(lambda r: (r * math.cos(b), r * math.sin(b)))(at(b - TAU) + .62 * (at(b) - at(b - TAU))) for b in w_]
        v.path(spin(shine), 2.4, v.pal.mix(own, "text", .55), .35 * a, cap=True)
        v.path(spin(inner), 1.5, dark, .9 * a)
        v.path(spin(outer[-int(n / turns) - 4:]), 1.6, dark, a, cap=True)

    def draw_fossil(self, v, t):
        p, (X, Y) = self.p, self.REST
        fall, cover, dug = step(p, .02, self.SUNK), min(1.0, max(0.0, (p - self.SUNK) / (self.DUG - self.SUNK - .04))), step(p, self.DUG, .90)
        up = 78.0                                                                      # the ground, before anything lies on it
        near = 1 + .42 * step(p, .74, 1)
        c = v.c
        c.save()
        ox, oy = v.p(X, Y - 10)
        c.translate(ox, oy), c.scale(near, near), c.translate(-ox, -oy)
        sea = step(p, self.DUG - .16, self.DUG - .02)                                      # the sea goes, land comes
        water = v.pal.mix(v.pal.mix((.05, .20, .30), "main", .30), "background", .25)
        sky = v.pal.mix("background", "light", .30)
        v.path([(-190, -150), (190, -150), (190, 150), (-190, 150)], 0, "main", 1, closed=True, fill=v.pal.mix(water, sky, sea))
        for k in range(7):                                                               # light from above, in the water
            x = -150 + 50 * k + 12 * math.sin(.3 * t + k)
            v.path([(x, -150), (x + 16, -150), (x + 72, 150), (x + 28, 150)], 0, "main", 1, closed=True, fill="light", fill_a=.055 * (1 - sea))
        v.glow(96, -106, 90, .5 * sea, "light")
        v.dot(96, -106, 12, v.pal.mix("accent", (1.0, .82, .46), .75), sea)
        tones = ((.45, .34, .25), (.60, .48, .34), (.36, .30, .28), (.66, .56, .42), (.50, .36, .27), (.42, .38, .34), (.62, .46, .32))
        many, thick = 9, 14.5
        wave = lambda x, k: 2.6 * math.sin(.019 * x + 1.7 * k) + 1.4 * math.sin(.047 * x + .8 * k)
        xs = np.linspace(-190, 190, 77)
        v.path([(x, up + wave(x, 0)) for x in xs] + [(190, 150), (-190, 150)], 0, "main", 1, closed=True, fill=v.pal.mix(tones[0], "background", .30))
        for k in range(3):
            v.path([(x, up + 16 + 18 * k + wave(x, k + 3)) for x in xs] + [(190, 150), (-190, 150)], 0, "main", 1, closed=True, fill=v.pal.mix(tones[(k + 2) % 7], "background", .38))
        # what the wind and the rain take away again: a valley over the place
        valley = lambda x: dug * (many * thick + 30) * math.exp(-((x - X) / (44 + 34 * dug)) ** 2)
        for k in range(many):                                                                # layer after layer, from below
            have = min(1.0, max(0.0, cover * many - k))
            if have <= 0:
                break
            low = [up - thick * k + wave(x, k) for x in xs]
            top = [up - thick * (k + have) + wave(x, k + 1) * have + wave(x, k) * (1 - have) for x in xs]
            land = [up - thick * many * cover + valley(x) for x in xs]
            top = [max(a, b) for a, b in zip(top, land)]
            shape = [(x, y) for x, y, b in zip(xs, top, low)] + [(x, max(y, b)) for x, y, b in zip(xs[::-1], top[::-1], low[::-1])]
            v.path(shape, 0, "main", 1, closed=True, fill=v.pal.mix(tones[(k + 1) % 7], "background", .18))
            for j in range(16):                                                             # grains in it
                q = self.chance[(3 * (16 * k + j)) % 880:][:3]
                x = -184 + 368 * q[0]
                y = up - thick * (k + q[1])
                if q[1] < have and y > up - thick * many * cover + valley(x) + 2:
                    v.dot(x, y, .6 + 1.2 * q[2], v.pal.mix(tones[(k + 1) % 7], "text", .30), .7)
        if cover < 1 and p > self.SUNK - .05 and sea < 1:                                     # it snows in the sea
            for k in range(90):
                q = self.chance[3 * k:3 * k + 3]
                y = -150 + ((q[1] + .10 * t * (.6 + .6 * q[2])) % 1) * (up - thick * many * cover + 150)
                v.dot(-184 + 368 * q[0] + 5 * math.sin(.8 * t + k), y, .5 + .8 * q[2], (.85, .80, .70), .55 * (1 - sea) * step(p, self.SUNK - .05, self.SUNK))
        x, y = X - 150 * (1 - fall) + 14 * math.sin(3.2 * fall * math.pi) * (1 - fall), -96 + (Y + 96) * fall ** 1.6
        hidden = step(cover * many * thick, 6, 44) * (1 - step(p, .72, .82))
        if hidden < 1:
            self.ammonite(v, x, y, 31, -.5 + .5 * fall + .25 * math.sin(2 * t) * (1 - fall), t, 1 - step(fall, .55, .98), step(p, self.SUNK, self.DUG), 1 - hidden)
        if hidden > 0 and p < self.DUG:                                                         # one can still tell where it lies
            v.glow(X, Y, 30, .35 * hidden * (1 - .5 * cover))
        v.spark(X + 2 * math.sin(t), Y - 34, step(p, .84, .92), 1.3)
        v.glow(X, Y, 70, .45 * step(p, .80, .95))
        if 0 < dug < 1:                                                                          # what is carried away
            for k in range(60):
                q = self.chance[500 + 3 * k:503 + 3 * k]
                f = (.35 * t + q[0]) % 1
                x = X - 20 + 60 * (q[1] - .5) + 190 * f
                v.dot(x, up - thick * many + valley(x) - 6 - 44 * f * q[2] + 6 * math.sin(3 * t + k), .7 + q[2], (.80, .68, .50), .8 * math.sin(math.pi * f) * math.sin(math.pi * dug))
        c.restore()
        v.tick(cover * many, 0, up - thick * many * cover, "marimba", .55, height=.15 + .7 * cover, name="layer")
        v.tick(float(p >= self.SUNK - .01), X, Y, "drum", .5, height=.2, name="ground")
        v.tick(step(p, .84, .85), X, Y, "bell", .6, height=.5, name="found")

    # ---------------------------------------------------------------- amber
    def make(self, r):
        super().make(r)
        self.bugs = Insects({"what": "ants"}, Rng(self.seed + 1)) if self.what == "amber" else None

    def draw_amber(self, v, t):
        p = self.p
        meet, stone = .40, step(p, .52, .74)                                                     # the resin is there; it is a stone
        c = v.c
        dark = v.pal.mix("background", (.05, .03, .02), .4)
        v.path([(-186, -146), (186, -146), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=dark)
        trunk = 1 - step(p, .48, .66)
        if trunk > 0:
            for k in range(26):                                                                    # bark
                q = self.chance[8 * k:8 * k + 8]
                x = -190 + 15.2 * k
                left = [(x + 4 * math.sin(.03 * y + 6 * q[0]) + 2 * math.sin(.09 * y + 6 * q[1]), y) for y in np.linspace(-150, 150, 40)]
                right = [(a + 11 + 5 * q[2] + 2.5 * math.sin(.05 * y + 6 * q[3]), y) for a, y in left]
                v.path(left + right[::-1], 0, "main", 1, closed=True, fill=v.pal.mix((.36, .25, .17), (.20, .13, .09), q[4]), fill_a=trunk)
                v.path(left, 1.6, (.09, .06, .04), .8 * trunk)
                v.lines([((a + 2, y), (a + 9, y + 2)) for (a, y) in left[int(5 * q[5])::7]], 1, (.10, .07, .05), .5 * trunk)
        X, Y = 0.0, 8.0
        come = step(p, 0, .26)
        ax, ay = X - 120 * (1 - come), Y + 46 * (1 - come)                                            # the ant walks up the bark and stops
        walk = 7 * t * (1 - step(p, .22, .28)) + (.8 * math.sin(3 * t) if p > .30 and p < meet + .04 else 0)
        way = -.36 + .30 * step(p, .20, .30)
        front = -150 + (Y + 150 + 62) * step(p, .06, meet + .04) ** 1.3                                 # how far the resin has run
        amber, deep = v.pal.mix((1.0, .66, .16), "accent", .15), (.62, .28, .04)
        R = 62.0
        fat = R * step(front, -150, 30)                                                                  # a drop at the end of a thread
        def half(y):
            neck, d = 9 + 3 * math.sin(.05 * y + 1), y - (front - max(fat, 12))
            belly = math.sqrt(max(0.0, 1 - (d / max(fat, 12)) ** 2)) * max(fat, 12) if d > 0 else max(fat, 12) * math.exp(-(d / (.75 * max(fat, 12))) ** 2)
            return max(belly, neck) if d <= 0 else belly
        if stone < 1:
            top = -150.0 + 190 * stone
            ys = front - (front - top) * np.linspace(1, 0, 90) ** 2                                        # (closest where it is round)
            run = [(X - half(y), y) for y in ys] + [(X + half(y), y) for y in ys[::-1]]
            behind = p < .20 or front < Y - 40
            if behind:
                self.bug(v, ax, ay, way, walk, 1)
            self.gold(v, run, amber, deep, (X, front - R + 6), R, 1 - stone, .70)
            if not behind:
                self.bug(v, ax, ay, way, walk, 1 - stone)
                self.gold(v, run, amber, deep, (X, front - R + 6), R, .42 * (1 - stone), .5)
        if stone > 0:
            turn = .10 * math.sin(.35 * t)
            z = 1 + .22 * step(p, .60, .95)
            lump = [(R * z * (1.18 + .10 * math.sin(2 * w + .6) + .05 * math.sin(3 * w + 2)) * math.cos(w), R * z * (.98 + .07 * math.sin(3 * w)) * math.sin(w)) for w in np.linspace(0, TAU, 73)[:-1]]
            lump = put(lump, X, Y, turn)
            v.glow(X, Y, 190, .55 * stone)
            self.gold(v, lump, amber, deep, (X - 18, Y - 20), 1.2 * R * z, stone, .95)
            for k in range(22):                                                                          # bubbles and the scales of old resin
                q = self.chance[300 + 4 * k:304 + 4 * k]
                w, r = TAU * q[0], R * z * (.35 + .55 * q[1])
                b = put([(1.1 * r * math.cos(w), .9 * r * math.sin(w))], X, Y, turn)[0]
                v.path(arc(*b, 1 + 2.6 * q[2] ** 2, n=13), .6, (1, .93, .66), .65 * stone, closed=True, fill=(1, .90, .50), fill_a=.25 * stone)
            for k in range(3):
                b = put(arc(6 - 8 * k, 14 + 9 * k, 30 + 7 * k, 3.6, 5.6, .5, 15), X, Y, turn)
                v.path(b, .8, (1, .86, .45), .35 * stone)
            self.bug(v, *put([(ax - X, ay - Y)], X, Y, turn)[0], way + turn, walk, stone, 1 + .22 * step(p, .60, .95))
            sweep = -70 + 26 * ((t * .5) % 6)                                                               # a light goes along behind it
            v.spark(X + sweep, Y - 6 + .1 * sweep, .55 * stone * step(abs(sweep), 90, 60), 2.2, "text")
            v.path(put(arc(-14, -14, .74 * R * z, 3.5, 4.5, .92, 17), X, Y, turn), 4.2, (1, .97, .85), .60 * stone, cap=True)       # what shines on it
            v.path(put(arc(-14, -14, .74 * R * z, 4.62, 4.78, .92, 5), X, Y, turn), 4.2, (1, .97, .85), .55 * stone, cap=True)
        else:
            v.spark(X - .45 * half(front - 40), front - 46, .8 * step(front, -140, -90), 1.0, "text")
        v.tick(walk / 2.2 if p < .27 else 0, ax, ay, "card", .22, height=.6, name="ant")
        v.tick(step(p, meet, meet + .01), X, Y, "marimba", .9, height=.25, name="closed")
        v.tick(step(p, .74, .75), X, Y, "bell", .5, height=.7, name="stone")

    def bug(self, v, x, y, w, walk, a, z=1.0):
        self.bugs.ant(v, x, y, w, 2.1 * z, walk, (.10, .05, .03), a=a)

    def gold(self, v, shape, amber, deep, light, R, a, thick):
        """Something of resin: the light comes through it, most where it is thin"""
        c = v.c
        ox, oy = v.p(*light)
        g = cairo.RadialGradient(ox, oy, 0, ox + .15 * R * v.z, oy + .2 * R * v.z, 1.5 * R * v.z)
        lit = tuple(min(1, q * 1.12 + .10) for q in amber)
        for at, col in ((0, lit), (.45, amber), (.85, tuple(.55 * p + .45 * q for p, q in zip(amber, deep))), (1, deep)):
            g.add_color_stop_rgba(at, *col, a * v.a * thick)
        c.new_path()
        for q in shape:
            c.line_to(*v.p(*q))
        c.close_path()
        c.set_source(g)
        c.fill()
        v.path(shape, 1.4, (1, .84, .42), .75 * a, closed=True)


def test():
    import colors
    import stage
    assert not Relic.wrong({"what": "amber"}) and Relic.wrong({"what": "vase"})
    area = lambda q: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2
    for seed in range(5):
        some = shards(seed, *Relic.PANE, *Relic.BLOW)
        assert abs(sum(area(k[0]) for k in some) - Relic.PANE[0] * Relic.PANE[1]) < 1e-6 and len(some) > 20, "the shards are the whole pane"
    pal = stage.Palette(colors.scheme("deep-water"))
    for what in Relic.WHATS:
        q = Relic({"what": what}, Rng(3))
        for t in np.linspace(0, 1.4 * q.seconds, 30):
            s = cairo.ImageSurface(cairo.FORMAT_RGB24, 240, 200)
            q.draw(stage.View(cairo.Context(s), pal, 120, 100, 0, 0, .6, 1), float(t), min(1, t / q.seconds))
            assert np.frombuffer(s.get_data(), np.uint8).reshape(200, -1, 4)[..., :3].std() > 4, (what, t)
    print("relics all right")


if __name__ == "__main__":
    test()
