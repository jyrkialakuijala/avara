"""The picture "passage": what lies between here and there.

wall    a wall, cut through: night on one side and day on the other. Two people knock, find a chink, and take it down stone by stone
key     a lock, cut open: two keys do not lift its pins to the line, the third one does, and the door opens
bell    a bell that was silent for years begins to swing, and a window lights up wherever its sound arrives
rails   the last train leaves; the rails rust, a wood grows between them, and one morning a deer stands there

  python3 passage.py       tests
"""
import math

import cairo
import numpy as np

import nightsky
import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import body
from remains import Remains
from rng import Rng
from stage import step
from work import mid, put

TAU = 2 * math.pi

# the lock: where its pins are, how long they are, and what each key does to them
PINS = [-76.0 + 24 * k for k in range(6)]
SHEAR, BOTTOM = -14.0, 14.0                                  # the line where the cylinder can turn; where a pin rests without a key
LONG = (15.0, 23.0, 11.0, 20.0, 13.0, 22.0)                   # of the lower pins
KEYS = [(4, -6, 5, 0, 6, -7), (0, -5, 0, 6, -4, 0), (0, 0, 0, 0, 0, 0)]      # what each key is wrong by, at each pin
TRIES = [(.02, .11, .21, .28), (.29, .38, .46, .53), (.54, .67, 9.0, 9.1)]      # each comes, is in, goes, is away


def blade(key, u):
    """The upper edge of a key at u, its place along the key when it is in: a flat cut under each pin, and hills between them"""
    cuts = [SHEAR + a + d for a, d in zip(LONG, KEYS[key])]
    points = [(-400.0, -4.0), (PINS[0] - 14, -4.0)]
    for k, (x, y) in enumerate(zip(PINS, cuts)):
        points += [(x - 4, y), (x + 4, y)]
        if k < 5:
            points.append((x + 12, min(y, cuts[k + 1]) - 4))
    points.append((PINS[-1] + 15, 21.0))
    return float(np.interp(u, *zip(*points))) if u <= points[-1][0] else 99.0


def pin(key, away, k):
    """How high the lower end of pin k is, when a key is still so far away from its place"""
    return min(BOTTOM, blade(key, PINS[k] + away))


class Passage(Remains):
    """What lies between here and there: wall (night on one side, day on the other: two people knock, and take it down stone by stone), key (a lock cut open: two keys do not fit, the third lifts every pin to the line and the door opens), bell (silent for years, it swings, and windows light up where its sound arrives), rails (the last train leaves, a wood grows over the rails, a deer comes)"""
    about = ("wall: separation, prejudice, a border, a silence between two, reconciliation in small steps; key: understanding, access, the answer after several failures, trust, a code; "
             "bell: a call, a warning, the end of a silence, news that spreads, a community; rails: a connection that ended, a region that is left behind, an old industry, time after us, calm")
    options = dict(what="wall")
    WHATS = ["wall", "key", "bell", "rails"]
    seconds = 18.0

    # ---------------------------------------------------------------- the wall
    HIGH, STAY, STONE = 11, 4, 13.0                                  # courses at first, at the end; the height of one
    FLOOR = 104.0

    def heap(self, n):
        """Where the n-th stone is put down: on the left, on the right, on the left ..."""
        side, k = (-1, 1)[n % 2], n // 2
        return side * (112 + (15.5 if k % 2 else -15.5)), self.FLOOR - self.STONE * (.5 + k // 2)

    def when(self, n):
        return .37 + .064 * n                                          # a stone is taken; it needs .105 to its new place

    def rock(self, v, x, y, k, turn=0.0, tone=None):
        q = self.chance[(9 * k) % 800:][:9]
        w, h = 14.6 + .8 * q[0], 6.1 + .4 * q[1]
        shape = [(-w, -h + 2 + 2 * q[2]), (-w + 3, -h), (w - 3 - 2 * q[3], -h), (w, -h + 2), (w - .6 * q[4], h - 2), (w - 3, h), (-w + 2 + 2 * q[5], h), (-w, h - 2)]
        own = v.pal.mix(v.pal.mix((.50, .48, .46), (.62, .56, .48), q[6]), "background", .16 + .12 * q[7])
        own = own if tone is None else v.pal.mix(own, *tone)
        v.path(put(shape, x, y, turn), 1.1, v.pal.mix(own, (0, 0, 0), .60), 1, closed=True, fill=own)
        v.path(put([(-w + 3, -h + 1.3), (w - 5, -h + 1.3)], x, y, turn), 1.1, v.pal.mix(own, "text", .30), .7)
        v.dots(put([(-w + 5 + 20 * self.chance[(9 * k + 11 * j) % 800], -h + 3 + 7 * self.chance[(9 * k + 13 * j) % 800]) for j in range(5)], x, y, turn), .6, v.pal.mix(own, (0, 0, 0), .4), .7)

    def draw_wall(self, v, t):
        p, floor, many = self.p, self.FLOOR, self.HIGH - self.STAY
        gone = sum(step(p, self.when(n), self.when(n) + .05) for n in range(many)) / many
        chink = step(p, .27, .33)
        night, day = v.pal.mix((.07, .10, .21), "background", .30), (.55, .76, .92)
        one = step(gone, .15, 1)                                                      # how much both skies have become one
        rose = (.80, .50, .62)
        a = v.pal.mix(v.pal.mix(night, rose, min(1, 1.3 * one)), (.93, .60, .56), max(0, 2 * one - 1))
        b = v.pal.mix(v.pal.mix(day, (.98, .78, .74), min(1, 1.6 * one)), (1.0, .82, .58), max(0, 2 * one - 1))
        soft = 14 + 176 * gone
        self.fade(v, [(-190, -150), (190, -150), (190, floor), (-190, floor)], (-soft, 0), (soft, 0), [(0, a, 1), (.5, mid(a, b, .5), 1), (1, b, 1)])
        nightsky.draw(v, self.chance[0], t, floor - 24, 1 - .9 * one, among=(-1.0, -.1), where=lambda x, y: x < -14)
        v.dot(-128, -100, 11, (.93, .93, .88), 1 - .6 * one)
        v.dot(-123, -103, 9.5, v.pal.mix(a, "text", .04), 1 - .6 * one)
        v.glow(126, -98, 88, .85, "light")
        v.dot(126, -98, 13, (1.0, .93, .70), 1)
        for x, y, z in ((60, -112, 1), (92, -60, .7), (160, -40, .8)):
            for k in range(3):
                v.path(arc(x + 13 * z * (k - 1) + 3 * math.sin(.15 * t + x), y - (4 if k == 1 else 0), 13 * z, q=.52, n=19), 0, "main", 1, closed=True, fill=(1, 1, 1), fill_a=.55)
        land = [v.pal.mix((.10, .17, .20), night, .30), (.36, .58, .30)]
        land = [v.pal.mix(c, (.42, .50, .30), .55 * one) for c in land]
        hill = lambda x: floor - 24 - 9 * math.sin(.020 * x + 1) - 4 * math.sin(.047 * x)
        self.fade(v, [(-190, floor)] + [(x, hill(x)) for x in range(-190, 200, 10)] + [(190, floor)], (-soft, 0), (soft, 0), [(0, v.pal.mix(land[0], a, .35), 1), (1, v.pal.mix(land[1], b, .35), 1)])
        self.fade(v, [(-190, floor), (190, floor), (190, 150), (-190, 150)], (-soft, 0), (soft, 0), [(0, land[0], 1), (1, land[1], 1)])
        self.tree(v, -158, floor + 2, 104, 1, t, (.20, .16, .16), v.pal.mix((.16, .28, .28), (.46, .60, .34), .5 * one), 30)
        self.tree(v, 160, floor + 2, 112, 1, t, (.38, .27, .18), (.48, .72, .32), 200)
        for k in range(54):                                                                      # flowers; some come over to the other side
            q = self.chance[300 + 4 * k:304 + 4 * k]
            left = k % 3 == 0
            x, y = (-184 + 160 * q[0]) if left else (26 + 158 * q[0]), floor + 6 + 38 * q[1]
            g = step(gone, .3 + .5 * q[2], .5 + .5 * q[2]) if left else 1
            if g > 0:
                z = (.7 + .5 * q[1]) * g
                v.path([(x, y), (x + .8 * math.sin(t + k), y - 7 * z)], .8, (.24, .42, .20), .9)
                v.dot(x + .8 * math.sin(t + k), y - 7 * z, 2.0 * z, ("accent", (.95, .93, .88), (.90, .55, .62))[k % 3], 1)
        if chink > 0 and p < .47:                                                                        # light comes through the first hole, both ways
            y, f = floor - self.STONE * 9.5, chink * (1 - step(p, .42, .47))
            for s, c in ((-1, (1.0, .90, .66)), (1, (.55, .66, 1.0))):
                self.fade(v, [(s * 14, y - 2.5), (s * 118, y - 20), (s * 118, y + 26), (s * 14, y + 2.5)], (s * 14, y), (s * 118, y), [(0, c, .80 * f), (1, c, 0)])
        # the wall: a course is there until it is taken
        for k in range(self.HIGH):
            n = self.HIGH - 1 - k
            if n >= many or p < self.when(n) + .02:
                y = floor - self.STONE * (k + .5)
                self.rock(v, 0, y, k)
                if k == 9 and chink > 0:
                    z = chink * (1 + .15 * math.sin(1.7 * t))
                    v.path([(-16, y - 2.6 * z), (-4, y - 1.6 * z), (16, y - 2.9 * z), (16, y + 2.4 * z), (3, y + 1.5 * z), (-16, y + 2.8 * z)], 0, "main", 1, closed=True, fill=(1.0, .93, .76))
                    v.glow(0, y, 24, .55 * chink)
        moss = 1 - .35 * gone
        v.dots([((-1) ** k * (15 + 1.6 * self.chance[k + 500]), floor - 50 * self.chance[k + 540]) for k in range(34)], 1.7, v.pal.mix((.28, .46, .22), "background", .2), .85 * moss)
        # who takes the stones: each every second one
        meet = step(p, .88, .97)
        for s in (-1, 1):
            who, h = self.who(1 if s < 0 else 5, 0 if s < 0 else 1), 136.0 if s < 0 else 131.0
            coat = v.pal.mix("main", "text", .08) if s < 0 else v.pal.mix("accent", "background", .16)
            away, load, reach = 0.0, None, None
            for n in range(many):
                if (-1, 1)[n % 2] != s:
                    continue
                f = (p - self.when(n)) / .105
                y0 = floor - self.STONE * (self.HIGH - n - .5)
                if -.35 < f < 0:
                    reach = (s * 15, y0), step(f, -.35, -.05)
                elif 0 <= f < 1:
                    g = step(f, .10, .92)
                    x1, y1 = self.heap(n)
                    x, y = mid((0, y0), (x1, y1), g)
                    load = x, y - 24 * math.sin(math.pi * g) * (.4 + .6 * (y0 > -10)), n, g
                    away = max(away, math.sin(math.pi * min(1, f)) ** .7)
            x = s * (43 + 40 * away - 10 * meet)
            hip = (x, floor - .485 * h + 2.5 * away)
            face = -s if away < .45 or load is None else s
            stride = 9 * math.sin(math.pi * 3 * away) if 0 < away < 1 else 0
            feet = [(x - 6 - stride, floor), (x + 6 + stride, floor)]
            rest = [(x - 9 - 3 * s, floor - .40 * h), (x + 9 - 3 * s, floor - .40 * h)]
            knock = (.05 < p < .17) if s < 0 else (.17 < p < .27)
            hands = rest
            look = (s * 17, floor - self.STONE * 9.0)
            if load:
                hands = [(load[0] - 9, load[1] + 5), (load[0] + 9, load[1] + 5)]
            elif reach:
                hands = [mid(rest[0], (reach[0][0] + 3 * s, reach[0][1] - 3), reach[1]), mid(rest[1], (reach[0][0] + 3 * s, reach[0][1] + 5), reach[1])]
            elif knock:
                b = abs(math.sin(math.pi * 2.2 * t)) ** 3
                near = (s * (17 + 9 * (1 - b)), look[1] + 16)
                hands = [near if s > 0 else rest[0], near if s < 0 else rest[1]]
            elif p < .37:
                hands = [rest[0], (s * 17, look[1] + 22)] if s < 0 else [(s * 17, look[1] + 22), rest[1]]
            hold = (0.0, floor - self.STONE * self.STAY - 16)
            hands = [mid(q, (hold[0] + s * 2, hold[1]), meet) if (s < 0) == bool(j) else q for j, q in enumerate(hands)]
            bow = -.10 * s * step(p, .28, .33) * (1 - step(p, .35, .38))                                       # they look through the hole
            body(v, hip, h, coat, who, hands, feet, lean=bow - .05 * s * meet, face=face, turn=.45, nod=.12 * -s * (p < .35), elbows=((-.4, .9), (.4, .9)))
        for n in range(many):
            f = (p - self.when(n)) / .105
            if f >= 1:
                self.rock(v, *self.heap(n), self.HIGH - 1 - n)
            elif f >= .19:
                g = step(f, .10, .92)
                y0 = floor - self.STONE * (self.HIGH - n - .5)
                x, y = mid((0, y0), self.heap(n), g)
                self.rock(v, x, y - 24 * math.sin(math.pi * g) * (.4 + .6 * (y0 > -10)), self.HIGH - 1 - n, .12 * math.sin(math.pi * g) * (-1, 1)[n % 2])
        if meet > 0:
            v.glow(0, floor - self.STONE * self.STAY - 16, 62, .75 * meet)
            v.spark(0, floor - self.STONE * self.STAY - 17, .55 * meet, 1.0)
        if .05 < p < .27:                                                   # (a count that falls back would be heard: without knocking there is none)
            v.tick(2.2 * t + .5, -17 if p < .17 else 17, 0, "wood", .75, height=.25 if p < .17 else .75, name="knock")
        v.tick(sum(p >= self.when(n) + .105 for n in range(many)), 0, floor, "stone", .75, height=.5, name="a stone")
        v.tick(float(p >= .955), 0, 30, "marimba", .7, height=.4, name="hands")

    # ---------------------------------------------------------------- the key
    def draw_key(self, v, t):
        p = self.p
        key = next(k for k, (*_, end) in enumerate(TRIES) if p < end)
        come, there, go, end = TRIES[key]
        away = 172 * (1 - step(p, come, there) + step(p, go, end))                              # how far this key is from its place
        opens = step(p, .72, .84)
        turn = 1.36 * opens
        if key < 2 and there < p < go:
            turn = .085 * abs(math.sin(TAU * 1.5 * (p - there) * self.seconds))                            # it does not go further than this
        slide = step(p, .75, .85)                                                                            # the bolt
        gap = 66 * step(p, .86, 1.0)
        light = v.pal.mix((1.0, .92, .72), "light", .15)
        door = v.pal.mix((.33, .21, .14), "background", .12)
        self.fade(v, [(-190, -150), (84, -150), (84, 150), (-190, 150)], (-190, 0), (84, 0), [(0, v.pal.mix(door, (0, 0, 0), .35), 1), (1, door, 1)])
        for k in range(8):                                                                                       # the grain of the wood
            y = -140 + 40 * k + 10 * self.chance[k]
            v.path([(x, y + 4 * math.sin(.02 * x + 7 * self.chance[k + 9])) for x in range(-190, 86, 12)], 1.0, v.pal.mix(door, (0, 0, 0), .42), .7)
        v.path([(84, -150), (190, -150), (190, 150), (84, 150)], 0, "main", 1, closed=True, fill=light)                  # what is behind the door
        if gap > 0:
            v.glow(84 + gap / 2, 0, 90 + gap, .9 * step(gap, 0, 30), "light")
        frame = v.pal.mix("steel", "background", .45)
        fx = 86 + gap
        self.fade(v, [(fx, -150), (fx + 130, -150), (fx + 130, 150), (fx, 150)], (fx, 0), (fx + 60, 0), [(0, v.pal.mix(frame, light, .12 + .35 * step(gap, 0, 40)), 1), (1, v.pal.mix(frame, (0, 0, 0), .4), 1)])
        v.path(box(fx + 13, 4, 27, 40, 2), 1, (0, 0, 0), .5, closed=True, fill=(.05, .05, .06))                              # the hole for the bolt
        iron = v.pal.mix((.60, .62, .66), "background", .12)
        bx = 100 - 40 * slide
        self.fade(v, box(bx - 12, 4, 60, 27, 2), (0, -10), (0, 18), [(0, v.pal.mix(iron, "text", .45), 1), (.4, iron, 1), (1, v.pal.mix(iron, (0, 0, 0), .55), 1)])
        house = v.pal.mix((.34, .37, .43), "main", .18)                                                                      # the lock, cut open
        v.path(box(-14, -10, 176, 150, 10), 2.4, v.pal.mix(house, "text", .35), 1, closed=True, fill=v.pal.mix(house, "background", .28))
        v.path(box(-14, -10, 164, 138, 6), 1, v.pal.mix(house, (0, 0, 0), .5), .8, closed=True)
        brass, dark = v.pal.mix((.86, .68, .34), "accent", .10), (.09, .08, .09)
        axis, half = 6.0, 20.0
        for k, x in enumerate(PINS):                                                                                             # the shafts
            v.path(box(x, (SHEAR - 66) / 2, 13, 52, 1), .8, (0, 0, 0), .5, closed=True, fill=dark)
        self.fade(v, box(-14, axis, 170, 2 * half, 3), (0, axis - half), (0, axis + half), [(0, v.pal.mix(brass, (0, 0, 0), .30), 1), (.32, v.pal.mix(brass, "text", .20), 1), (1, v.pal.mix(brass, (0, 0, 0), .55), 1)])      # the cylinder
        c = math.cos(turn)
        squeeze = lambda y: axis + (y - axis) * c                                                                                    # seen from the side while it turns
        v.path([(-99, squeeze(-6)), (68, squeeze(-6)), (68, squeeze(23)), (-99, squeeze(23))], .8, (0, 0, 0), .5, closed=True, fill=dark)
        for x in PINS:
            v.path([(x - 6, squeeze(SHEAR)), (x + 6, squeeze(SHEAR)), (x + 6, squeeze(16)), (x - 6, squeeze(16))], 0, "main", 1, closed=True, fill=dark)
        # the key: its bow, and a blade with cuts
        own = [v.pal.mix((.66, .67, .70), "background", .05), v.pal.mix((.72, .48, .34), "background", .05), v.pal.mix((.98, .78, .34), "accent", .15)][key]
        us = np.linspace(-400, PINS[-1] + 15, 330)
        us = us[us >= -112]
        edge = [(u - away, squeeze(blade(key, float(u)))) for u in us]
        v.path(edge + [(PINS[-1] + 15 - away, squeeze(22)), (-112 - away, squeeze(22))], 1.1, v.pal.mix(own, (0, 0, 0), .5), 1, closed=True, fill=own)
        v.path([(-112 - away, squeeze(15)), (PINS[-1] + 6 - away, squeeze(15))], 1.6, v.pal.mix(own, (0, 0, 0), .35), .9)
        kx = -146 - away
        ring = lambda r, n=33: [(kx + r * math.cos(b), axis + r * math.sin(b) * max(.12, c)) for b in np.linspace(0, TAU, n)[:-1]]
        v.path([(-124 - away, axis - 13 * max(.2, c)), (-104 - away, axis - 13 * max(.2, c)), (-104 - away, axis + 17 * max(.2, c)), (-124 - away, axis + 17 * max(.2, c))], 1.1, v.pal.mix(own, (0, 0, 0), .5), 1, closed=True, fill=own)
        kind = (ring(31), [(kx + a * 29, axis + b * 26 * max(.12, c)) for a, b in ((-1, -.6), (-.6, -1), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6))], ring(31))[key]
        v.path(kind, 1.2, v.pal.mix(own, (0, 0, 0), .5), 1, closed=True, fill=own)
        for q in ([ring(15)] if key != 2 else [[(kx + 12 * math.cos(b) + 9.5 * math.cos(w), axis + (12 * math.sin(b) + 9.5 * math.sin(w)) * max(.12, c)) for w in np.linspace(0, TAU, 19)[:-1]] for b in (math.pi, math.pi / 3, -math.pi / 3)]):
            v.path(q, 1, v.pal.mix(own, (0, 0, 0), .5), 1, closed=True, fill=door)
        v.path([(kx + 25 * math.cos(b), axis + 25 * math.sin(b) * max(.12, c)) for b in np.linspace(3.5, 4.9, 12)], 2.2, v.pal.mix(own, "text", .5), .7, cap=True)
        # the pins: a lower one that the key lifts, an upper one, a spring
        right = 0
        for k, x in enumerate(PINS):
            low = pin(key, away, k)
            top = low - LONG[k]                                                                                                        # where the two pins meet
            fits = abs(top - SHEAR) < .7
            right += fits
            up = SHEAR if turn > .1 else top
            a, b = v.pal.mix((.92, .66, .30), "accent", .2), v.pal.mix((.70, .73, .78), "main", .10)
            q = [(x - 5, squeeze(top)), (x + 5, squeeze(top)), (x + 5, squeeze(low - 4)), (x, squeeze(low)), (x - 5, squeeze(low - 4))]
            v.path(q, .9, v.pal.mix(a, (0, 0, 0), .55), 1, closed=True, fill=a)
            v.path(box(x, up - 8, 10, 16, 1.4), .9, v.pal.mix(b, (0, 0, 0), .55), 1, closed=True, fill=b)
            v.path([(x - 2.4, up - 13), (x - 2.4, up - 3)], 1.4, "text", .5)
            coil = [(x + 4.4 * (1 if j % 2 else -1), -65 + (up - 16 + 65) * j / 11) for j in range(12)]
            v.path(coil, 1.2, "silver", .95)
            if away < 1 and turn < .5:                                                                                                       # does it meet the line?
                v.glow(x, top, 15 if fits else 10, (.75 if key == 2 else .35) if fits else .55, "light" if fits else "accent")
        all_ = key == 2 and away < .5
        v.path([(-100, SHEAR), (72, SHEAR)], 1.0 + 1.2 * all_, "light", .28 + .62 * all_ * (1 - .5 * opens), dash=None if all_ else (4, 4))
        if all_:
            v.glow(-14, SHEAR, 120, .40 * step(p, .67, .70) * (1 - .6 * opens), "light")
        v.spark(PINS[-1] + 13 - away, 14, .45 + .3 * all_, .9)
        past = sum(1 for k, (a, b, g, e) in enumerate(TRIES) for x in PINS if p >= a and x + 172 * (1 - step(p, a, b)) < PINS[-1] + 10)             # pins that a key has lifted so far
        v.tick(past, PINS[past % 6], SHEAR, "card", .55, height=.6, name="a pin")
        if key < 2 and there < p < go:
            v.tick(1.5 * 2 * (p - there) * self.seconds + 1, 0, axis, "wood", .55, height=.2, name="it does not turn")
        v.tick(float(p >= .84), bx, 4, "drum", .9, height=.6, name="the bolt")
        v.tick(float(p >= .875), 110, -40, "bell", .55, height=.6, name="open")

    # ---------------------------------------------------------------- the bell
    LAP, FIRST = 2.3, .30                                                # s, one swing there and back; from when on it sounds
    PIVOT = (0.0, -100.0)

    def swing(self, t):
        """-> (how far the bell hangs to the side, the same for its clapper, how loud it is)"""
        p = min(1.0, t / self.seconds)
        grown = step(p, .16, .34) if self.peak is None else step(t, self.peak - 3.2, self.peak + .1)
        much = .60 * grown * (1 - .80 * step(p, .88, 1.0))
        a = TAU * (t if self.peak is None else t - self.peak + .33 * self.LAP) / self.LAP
        return much * math.sin(a), much * math.sin(a) + min(1, much / .35) * .30 * math.tanh(2.6 * math.sin(a - .55)), much

    def strokes(self, t):
        """How often the clapper has struck, and when it did for the first time and each time since"""
        first = math.ceil(self.FIRST * self.seconds / (self.LAP / 2)) * self.LAP / 2 + .33 * self.LAP       # (just after the bell has passed the middle)
        if self.peak is not None:                                        # the great moment of the film is its first stroke
            first = self.peak
        n = max(0, int((min(t, .97 * self.seconds) - first) / (self.LAP / 2)) + 1) if t >= first else 0
        return n, first, [first + k * self.LAP / 2 for k in range(n)]

    def draw_bell(self, v, t):
        p, (X, Y) = self.p, self.PIVOT
        tilt, clap, much = self.swing(t)
        n, first, some = self.strokes(t)
        sky = v.pal.mix((.13, .17, .30), "background", .30)
        glow = v.pal.mix((.86, .50, .36), "accent", .15)
        self.fade(v, [(-190, -150), (190, -150), (190, 70), (-190, 70)], (0, -150), (0, 52), [(0, sky, 1), (.7, v.pal.mix(sky, glow, .35), 1), (1, v.pal.mix(sky, glow, .70), 1)])
        nightsky.draw(v, self.chance[0], t, 52, .9, dusk=True, fade=110, most=4.6)
        lands = []
        for k in range(4):                                                             # hills, one behind the other
            lands.append(lambda x, k=k: 48 + 21 * k - (11 - 1.5 * k) * math.sin(.016 * x + 1.9 * k + .7) - 4 * math.sin(.043 * x + 2.2 * k))
        reached = lambda x, y, wait=0.0: n > 0 and t > first + wait + math.hypot(x - X, 1.6 * (y + 40)) / 62     # the sound takes its time
        for k, land in enumerate(lands):
            tone = v.pal.mix(v.pal.mix(sky, glow, .30), (.05, .07, .10), .42 + .15 * k)
            v.path([(-190, 150)] + [(x, land(x)) for x in range(-190, 200, 8)] + [(190, 150)], 0, "main", 1, closed=True, fill=tone)
            for j in range(9 - k):
                q = self.chance[(150 + 40 * k + 4 * j) % 800:][:4]
                x, z = -128 + 256 * (j + .2 + .6 * q[0]) / (9 - k), .42 + .21 * k
                y = land(x) + 3 + 5 * q[1]
                w, h = 20 * z * (.8 + .4 * q[2]), 15 * z * (.8 + .5 * q[3])
                wall = v.pal.mix(tone, (.62, .55, .50), .20 + .05 * k)
                v.path([(x - w / 2, y), (x - w / 2, y - h), (x, y - h - .55 * w), (x + w / 2, y - h), (x + w / 2, y)], .6, v.pal.mix(wall, (0, 0, 0), .5), 1, closed=True, fill=wall)
                v.path([(x - .58 * w, y - h + 1), (x, y - h - .60 * w), (x + .58 * w, y - h + 1)], 1.8 * z, v.pal.mix(tone, (0, 0, 0), .4), 1)
                on = 1.0 if reached(x, y, .4 * q[1]) else 0.0
                since = (t - first - .4 * q[1] - math.hypot(x - X, 1.6 * (y + 40)) / 62) if on else 0
                on *= min(1, 3 * since)
                for s in (-1, 1):
                    v.path(box(x + s * w * .22, y - .52 * h, 3.6 * z, 5.2 * z, .4), 0, "main", 1, closed=True, fill=v.pal.mix((.06, .07, .10), (1.0, .82, .46), on))
                if on > 0:
                    v.glow(x, y - .5 * h, 19 * z + 6, .60 * on)
        for k, at in enumerate(some):                                                                     # its sound, over the land and the sky
            s = t - at
            if 0 < s < 4.2:
                v.path(arc(X, -40, 52 + 62 * s, q=.62, n=61), 1.7, "light", .42 * (1 - s / 4.2) ** 1.4, closed=True)
        beam = v.pal.mix((.34, .23, .16), "background", .15)
        v.path(box(0, Y - 9, 260, 15, 1), 1, (.08, .05, .04), 1, closed=True, fill=beam)
        for k in range(3):
            v.path([(-130, Y - 13 + 4 * k), (130, Y - 13.5 + 4 * k)], .7, v.pal.mix(beam, (0, 0, 0), .45), .8)
        # the wheel and the rope, the clapper, and the bell before it
        to = lambda q, w: put(q, X, Y, -w)
        green, bronze = (.36, .55, .48), v.pal.mix((.72, .50, .26), "accent", .12)
        shine = step(p, .22, .75)
        metal = v.pal.mix(mid(green, bronze, .30 + .70 * shine), "background", .10)
        wx = 82.0
        v.path([(wx + 27 * math.cos(b), Y - 2 + 27 * math.sin(b)) for b in np.linspace(0, TAU, 41)], 4, beam, 1, closed=True)
        v.lines([((wx, Y - 2), (wx + 26 * math.cos(tilt + b), Y - 2 + 26 * math.sin(tilt + b))) for b in np.arange(6) * TAU / 6], 2.2, beam, 1)
        pull = 26 * tilt
        rope = [(wx + 27, Y - 2)] + [(wx + 27 + 2.0 * math.sin(.06 * y + 1.5 * t) * min(1, much * 3), y) for y in range(-90, 160, 10)]
        v.path(rope, 2.8, v.pal.mix((.80, .66, .46), "background", .1), 1, cap=True)
        v.lines([((wx + 25.4, y + pull % 9), (wx + 28.6, y + 3 + pull % 9)) for y in range(-90, 150, 9)], .9, (.35, .25, .16), .8)
        R, H = 47.0, 86.0
        side = [(.14, 0), (.34, .02), (.46, .09), (.50, .22), (.54, .42), (.62, .62), (.74, .80), (.90, .93), (1.0, 1.0)]
        shape = [(-R * a, 12 + H * b) for a, b in side[::-1]] + [(R * a, 12 + H * b) for a, b in side]
        ball = put([(0, 12 + .97 * H)], X, Y, -clap)[0]
        inside = [(R * math.cos(b), 12 + H + 7.5 * math.sin(b)) for b in np.linspace(0, TAU, 41)[:-1]]
        v.path(to([(-7, 0), (7, 0), (5, 14), (-5, 14)], tilt), 1, (.08, .06, .05), 1, closed=True, fill=v.pal.mix(metal, (0, 0, 0), .45))
        v.path(to(inside, tilt), 1, (.05, .04, .04), 1, closed=True, fill=v.pal.mix(metal, (0, 0, 0), .78))
        a, b = to([(-R, 60)], tilt)[0], to([(R, 60)], tilt)[0]
        v.path(put([(0, 30), (0, 12 + .97 * H)], X, Y, -clap), 4.2, (.22, .20, .20), 1, cap=True)
        self.fade(v, to(shape + [(R * math.cos(w), 12 + H + 7.5 * math.sin(w) * -1) for w in np.linspace(0, math.pi, 15)[1:-1]], tilt), a, b,
                  [(0, v.pal.mix(metal, (0, 0, 0), .62), 1), (.28, v.pal.mix(metal, "text", .12 + .30 * shine), 1), (.55, metal, 1), (1, v.pal.mix(metal, (0, 0, 0), .66), 1)])
        for f, w in ((.10, 1.2), (.14, .8), (.74, 1.4), (.79, .9), (.93, 1.6)):                                                 # its rings
            r = R * float(np.interp(f, [q[1] for q in side], [q[0] for q in side]))
            v.path(to([(r * math.cos(b), 12 + H * f + .11 * r * math.sin(b)) for b in np.linspace(0, math.pi, 21)], tilt), w, v.pal.mix(metal, (0, 0, 0), .45), .85)
        for k in range(16):                                                                                                               # verdigris that comes off
            q = self.chance[600 + 4 * k:604 + 4 * k]
            f = .12 + .80 * q[0]
            r = R * float(np.interp(f, [q_[1] for q_ in side], [q_[0] for q_ in side]))
            v.dot(*to([((2 * q[1] - 1) * .86 * r, 12 + H * f)], tilt)[0], 1.5 + 2.6 * q[2], green, .55 * (1 - step(shine, .6 * q[3], .6 * q[3] + .4)))
        v.dot(*ball, 7.6, (.20, .18, .18), 1)
        v.dot(ball[0] - 2, ball[1] - 2.4, 2.4, "silver", .6)
        web = 1 - (step(p, .17, .24) if self.peak is None else step(t, first - 3.0, first - 1.8))                                                                                                             # a cobweb between bell and beam
        if web > 0:
            c0, corners = (-34.0, -74.0), [(-60, Y), (-12, Y), (-22, -82), (-29, -52), (-52, -70)]
            v.lines([(c0, q) for q in corners], .5, "text", .55 * web)
            for k in range(1, 6):
                v.path([mid(c0, q, k / 5.5) for q in corners + corners[:1]], .4, "text", .50 * web)
        dust = p - .17
        if 0 < dust < .2:
            v.dots([(-46 + 92 * self.chance[700 + k], -94 + 34 * self.chance[660 + k] + 260 * (dust * (1.2 + self.chance[740 + k])) ** 1.2) for k in range(36)], 1.0, "silver", .7 * (1 - dust / .2))
        for k in range(3):                                                                                                                        # pigeons on the beam
            x0, s = (-58, -36, 34)[k], t - first - .12 * k
            if n == 0 or s <= 0:
                peck = .16 * max(0, math.sin(1.3 * t + 2 * k)) ** 6
                self.pigeon(v, x0, Y - 21, .62, 1 if k % 2 else -1, None, peck)
            elif s < 4:
                self.pigeon(v, x0 - (34 + 9 * k) * s, Y - 21 - 26 * s + 6 * math.sin(3 * s + k), .62 * (1 - .13 * s), -1, math.sin(21 * s + k), 0)
        stone = v.pal.mix((.42, .38, .36), "background", .34)                                                                                      # the arch of the tower
        arch = lambda s: [(s * 132, 150), (s * 132, -60)] + [(s * 132 * math.cos(b), -60 - 85 * math.sin(b)) for b in np.linspace(0, TAU / 4, 22)]
        for s in (-1, 1):
            v.path(arch(s) + [(0, -152), (s * 192, -152), (s * 192, 150)], 0, "main", 1, closed=True, fill=stone)
            v.path(arch(s), 3.0, v.pal.mix(stone, "text", .22), .9)
            for k in range(8):
                y = -60 + 27 * k
                v.path([(s * 132, y), (s * 190, y)], 1, v.pal.mix(stone, (0, 0, 0), .45), .8)
                v.path([(s * (152 + 20 * (k % 2)), y), (s * (152 + 20 * (k % 2)), y + 27)], 1, v.pal.mix(stone, (0, 0, 0), .45), .8)
            for b in np.linspace(.12, TAU / 4, 7):
                v.path([(s * 132 * math.cos(b), -60 - 85 * math.sin(b)), (s * 158 * math.cos(b), -60 - 104 * math.sin(b))], 1, v.pal.mix(stone, (0, 0, 0), .45), .8)
        hit = math.exp(-(t - some[-1]) / .5) if n else 0
        v.glow(*to([(0, 12 + .8 * H)], tilt)[0], 110, .12 + .40 * hit)
        v.spark(*to([(R * .82, 12 + .9 * H)], tilt)[0], .30 + .65 * hit, 1.2)
        v.tick(n, *ball, "bell", .95, height=.4, name="stroke")

    def pigeon(self, v, x, y, z, face, wing, peck):
        """wing: None when it sits, or how high its wings are, -1 .. 1"""
        to = lambda q: [(x + face * z * a, y + z * b) for a, b in put(q, 0, 0, peck if wing is None else 0)]
        own = v.pal.mix((.62, .65, .72), "background", .30)
        dark = v.pal.mix(own, (0, 0, 0), .40)
        v.path(to([(-7, 0), (-20, 5), (-19, 9), (-4, 6)]), 0, dark, 1, closed=True, fill=dark)
        v.path(to(arc(0, 1, 10.5, q=.66, n=23)), 0, own, 1, closed=True, fill=own)
        v.path(to([(3, 2), (6, -9), (12, -7), (10, 5)]), 0, own, 1, closed=True, fill=own)
        v.path(to(arc(9.5, -9, 4.3, n=17)), 0, own, 1, closed=True, fill=own)
        v.path(to([(13, -9.8), (18, -8), (13, -7)]), 0, own, 1, closed=True, fill=(.80, .62, .40))
        if wing is None:
            v.path(to([(-12, 1), (3, -3), (5, 3), (-6, 6)]), 0, dark, 1, closed=True, fill=dark)
            v.lines([(to([(a, 7)])[0], to([(a, 12)])[0]) for a in (-1, 3)], 1, (.75, .42, .34), 1)
        else:
            v.path(to([(4, -2), (-6, -5 - 20 * wing), (-20, -4 - 27 * wing), (-9, 3)]), 0, dark, 1, closed=True, fill=dark)

    # ---------------------------------------------------------------- the rails
    HORIZON = -34.0

    def flat(self, x, z, up=0.0):
        """A place on the ground: x to the side, z away from us (1 is where we stand), up above it"""
        return x / z, self.HORIZON + (186 - up) / z

    def draw_rails(self, v, t):
        p = self.p
        wild = step(p, .16, .90)
        year = .02 + 1.93 * min(1, max(0, p - .15) / .65)                                                                           # summer, autumn, winter, spring, summer ...
        f = year % 1
        colors = [(.36, .50, .24), (.62, .46, .22), (.52, .50, .46), (.42, .60, .28), (.36, .50, .24)]
        k = min(3, int(4 * f))
        grass = mid(colors[k], colors[k + 1], step(4 * f - k, .2, .9))
        snow = step(f, .46, .54) * (1 - step(f, .68, .76))
        warm = step(p, .74, 1.0)
        sky = mid(mid((.56, .70, .82), (.70, .74, .80), snow), (.98, .80, .62), .50 * warm)
        sky = v.pal.mix(sky, "background", .22)
        H = self.HORIZON
        self.fade(v, [(-190, -150), (190, -150), (190, H + 2), (-190, H + 2)], (0, -150), (0, H), [(0, v.pal.mix(sky, (.30, .42, .62), .45), 1), (1, v.pal.mix(sky, (1.0, .92, .78), .45), 1)])
        v.glow(0, H, 90 + 90 * warm, .35 + .55 * warm, "light")
        for k in range(2):                                                                                  # far hills
            v.path([(-190, H + 4)] + [(x, H - 13 + 8 * k - (9 - 3 * k) * math.sin(.021 * x + 2 * k + 1)) for x in range(-190, 200, 10)] + [(190, H + 4)], 0, "main", 1, closed=True, fill=v.pal.mix(sky, mid((.30, .42, .44), (.80, .84, .90), .7 * snow), .40 + .22 * k))
        v.spark(0, H, .35 + .5 * warm, 1.1)
        ground = mid(grass, (.90, .92, .96), .88 * snow)
        self.fade(v, [(-190, H + 2), (190, H + 2), (190, 150), (-190, 150)], (0, H), (0, 150), [(0, v.pal.mix(ground, sky, .35), 1), (.3, ground, 1), (1, v.pal.mix(ground, (0, 0, 0), .38), 1)])
        bed = v.pal.mix(mid((.50, .47, .44), grass, .72 * wild), (.90, .92, .96), .80 * snow)
        far = 60.0
        self.fade(v, [self.flat(-136, 1), self.flat(-136, far), self.flat(136, far), self.flat(136, 1)], (0, H), (0, 150), [(0, v.pal.mix(bed, sky, .3), 1), (1, v.pal.mix(bed, (0, 0, 0), .30), 1)])
        stones = [self.flat(-130 + 260 * self.chance[k], 1.02 + 7 * self.chance[k + 150] ** 2) for k in range(150)]
        v.dots(stones, 1.2, v.pal.mix(bed, (0, 0, 0), .45), .55 * (1 - .75 * wild))
        for k in range(44, -1, -1):                                                                                 # sleepers
            z = 1.0 + .34 * k + .012 * k * k
            q = self.chance[(3 * k) % 800:][:3]
            if q[0] < .30 * wild:                                                                                             # rotten, gone
                continue
            tilt = 5 * wild * (q[1] - .5)
            wood = v.pal.mix(v.pal.mix((.34, .25, .19), (.40, .42, .34), .75 * wild), (.90, .92, .96), .65 * snow)
            a, b, c, d = self.flat(-112 + 9 * q[2] * wild, z, tilt), self.flat(112, z, -tilt), self.flat(112, z + .13 + .010 * k, -tilt), self.flat(-112 + 9 * q[2] * wild, z + .13 + .010 * k, tilt)
            v.path([a, b, c, d], .6, v.pal.mix(wood, (0, 0, 0), .5), 1, closed=True, fill=wood)
            v.path([a, b, (b[0], b[1] + 6 / z), (a[0], a[1] + 6 / z)], 0, "main", 1, closed=True, fill=v.pal.mix(wood, (0, 0, 0), .55))
        zs = [1 + (far - 1) * (k / 30) ** 2.6 for k in range(31)]
        rust, steel = (.50, .27, .16), v.pal.mix("silver", "text", .35)
        rail = v.pal.mix(steel, rust, step(p, .16, .55))
        for s in (-1, 1):
            foot = [self.flat(s * 74 - 6, z) for z in zs] + [self.flat(s * 74 + 6, z) for z in zs[::-1]]
            v.path(foot, 0, "main", 1, closed=True, fill=v.pal.mix(rail, (0, 0, 0), .55))
            head = [self.flat(s * 74 - 3.4, z, 9) for z in zs] + [self.flat(s * 74 + 3.4, z, 9) for z in zs[::-1]]
            v.path([self.flat(s * 74 - s * 3.2, z, 9) for z in zs] + [self.flat(s * 74 - s * 3.2, z) for z in zs[::-1]], 0, "main", 1, closed=True, fill=v.pal.mix(rail, (0, 0, 0), .40))
            v.path(head, 0, "main", 1, closed=True, fill=v.pal.mix(rail, (.92, .94, .98), .7 * snow))
        # everything that stands on the ground, the farthest first
        some = []
        for k in range(46):                                                                                                     # the wood on both sides comes nearer
            q = self.chance[(200 + 5 * k) % 780:][:5]
            z = 2.0 + 17 * ((k + q[0]) / 46) ** 1.5
            s = -1 if k % 2 else 1
            some.append((z, "fir", s * (430 - 200 * wild * q[1] + 520 * q[2]), q[3], k))
        for k, (x, z, born) in enumerate(((70, 9.0, .30), (-250, 5.0, .38), (270, 4.4, .46), (-262, 2.45, .30), (268, 2.3, .36), (-66, 13.0, .24), (10, 24.0, .34))):
            some.append((z, "birch", x, born, k))
        for k in range(210):
            q = self.chance[(330 + 7 * k) % 800:][:5]
            some.append((1.04 + 6.5 * q[0] ** 2.1, "blade", -300 + 600 * ((q[1] + .618 * k) % 1), q[2], k))
        depart = 3.1 + 34 * step(p, .03, .22) ** 1.7
        if p < .215:
            some.append((depart, "train", 0, 0, 0))
        some.append((3.4, "signal", -262, 0, 0))
        come = step(p, .78, .89)
        if come > 0:
            some.append((2.9, "deer", 330 - 296 * come, come, 0))
        for z, what, x, q, k in sorted(some, key=lambda a: -a[0]):
            gx, gy = self.flat(x, z)
            if what == "fir":
                h = (240 + 190 * q) * (.55 + .55 * wild) / z
                tone = v.pal.mix(mid((.13, .25, .19), (.70, .77, .82), .55 * snow), sky, min(.62, .035 * z))
                for j in range(3):
                    v.path([(gx - (.27 - .055 * j) * h, gy - (.10 + .25 * j) * h), (gx, gy - (.52 + .24 * j) * h), (gx + (.27 - .055 * j) * h, gy - (.10 + .25 * j) * h)], 0, "main", 1, closed=True, fill=v.pal.mix(tone, (0, 0, 0), .06 * (2 - j)))
                v.path([(gx, gy), (gx, gy - .12 * h)], .05 * h, v.pal.mix((.20, .15, .12), sky, .03 * z), 1)
            elif what == "birch":
                g = step(p, q, q + .46)
                if g > 0:
                    leaf = mid(mid((.52, .72, .30), (.90, .68, .22), step(f, .20, .34) * (1 - step(f, .5, .6))), (.93, .95, .98), .9 * snow)
                    self.tree(v, gx, gy, 330 * (.8 + .3 * self.chance[k]) / z, g, t, v.pal.mix((.86, .85, .80), sky, .025 * z), leaf, 60 * k + 11)
            elif what == "blade":
                h = (10 + 44 * wild * (.4 + .6 * q)) * (1 - .55 * snow) * (.25 if abs(x) < 130 and wild < .15 else 1) / z
                bend = 4 * math.sin(1.1 * t + .02 * x + k) / z
                tone = v.pal.mix(ground, (.72, .80, .40) if k % 2 else (.12, .22, .10), .34)
                for j in (-1, 0, 1):
                    v.path([(gx + 3 * j / z, gy), (gx + (3 * j + 6 * j) / z + bend, gy - h * (1 - .18 * abs(j)))], max(.5, 2.2 / z), tone, .95, cap=True)
                if k % 4 == 0 and wild > .35 and snow < .2:
                    v.dot(gx + bend, gy - h, 5.5 / z * step(wild, .35, .6), ("accent", (.95, .95, .92), (.62, .52, .86))[k // 4 % 3], 1 - snow)
            elif what == "train":
                w, h = 236 / z, 280 / z
                a = 1 - step(p, .195, .214)
                box_ = [(gx - w / 2, gy - 22 / z), (gx - w / 2, gy - .92 * h), (gx - .38 * w, gy - h - 8 / z), (gx + .38 * w, gy - h - 8 / z), (gx + w / 2, gy - .92 * h), (gx + w / 2, gy - 22 / z)]
                v.path(box_, 3 / z, (.06, .07, .09), a, closed=True, fill=v.pal.mix(v.pal.mix("main", "background", .22), sky, .012 * z), fill_a=a)
                v.path([(gx - w / 2, gy - .42 * h), (gx + w / 2, gy - .42 * h)], 14 / z, v.pal.mix("text", "background", .15), .85 * a)
                for wx, ww in ((-.27, .27), (.27, .27)):
                    v.path(box(gx + wx * w, gy - .68 * h, ww * w, .27 * h, 3 / z), 2 / z, (.06, .07, .09), a, closed=True, fill=(1.0, .86, .58), fill_a=a)
                v.path(box(gx, gy - .52 * h, .19 * w, .66 * h, 2 / z), 2.4 / z, (.06, .07, .09), a, closed=True, fill=v.pal.mix("main", (0, 0, 0), .35), fill_a=a)
                v.path(box(gx, gy - .68 * h, .12 * w, .22 * h, 2 / z), 0, "main", 1, closed=True, fill=(1.0, .86, .58), fill_a=a)
                v.path(box(gx, gy - 17 / z, .86 * w, 20 / z, 1), 0, "main", 1, closed=True, fill=(.07, .07, .08), fill_a=a)
                for s in (-1, 1):
                    v.dot(gx + s * .39 * w, gy - .30 * h, 10 / z, (1.0, .22, .16), a)
                    v.glow(gx + s * .39 * w, gy - .30 * h, 16 + 60 / z, .75 * a)
            elif what == "signal":
                top = 300 / z
                post = v.pal.mix((.80, .80, .78), rust, .70 * step(p, .2, .7))
                v.path([(gx, gy), (gx + 5 * wild, gy - top)], 9 / z, post, 1)
                w = .72 - .72 * step(p, .19, .23) - 1.0 * step(p, .56, .60)                                                              # free, closed, and at last it hangs down
                hx, hy = gx + 5 * wild, gy - .93 * top
                arm = put([(0, -8 / z), (92 / z, -8 / z), (92 / z, 8 / z), (0, 8 / z)], hx, hy, -w)
                v.path(arm, 1, (.12, .08, .07), 1, closed=True, fill=v.pal.mix((.80, .20, .15), rust, .55 * step(p, .3, .8)))
                v.path(put([(66 / z, -8 / z), (76 / z, -8 / z), (76 / z, 8 / z), (66 / z, 8 / z)], hx, hy, -w), 0, "main", 1, closed=True, fill=(.92, .90, .86))
                v.dot(hx - 9 / z, hy, 9 / z, v.pal.mix((.40, 1.0, .60), (.10, .12, .12), step(p, .20, .24)), 1)
                v.glow(hx - 9 / z, hy, 22, .6 * (1 - step(p, .20, .24)), "light")
            else:
                self.deer(v, gx, gy, 172 / z, t, come, step(p, .90, .94))
        if snow > 0:
            v.dots([(-190 + 380 * ((self.chance[k] + .015 * math.sin(.8 * t + k)) % 1), -150 + 300 * ((self.chance[k + 90] + .10 * t) % 1)) for k in range(90)], 1.3, "text", .85 * snow)
        run = (depart - 3.1) * .5
        if p < .21:
            v.tick(run, 0, H, "wood", .75 / (1 + .13 * (depart - 3.1)), height=.3, name="wheels")
        v.tick(float(p >= .20) + float(p >= .575), -50, -80, "card", .6, height=.5, name="signal")
        v.tick(sum(p >= b for b in (.30, .38, .46, .26, .34, .24, .60)), 0, 40, "marimba", .55, height=.3 + .5 * wild, name="a birch")
        v.tick(float(p >= .92), 10, 0, "bell", .4, height=.5, name="it looks up")

    def deer(self, v, x, y, h, t, come, up):
        """A deer that walks to the left, lowers its head, and looks up. h: from the ground to its back"""
        z = h / 66
        to = lambda q: [(x - z * a, y + z * b) for a, b in q]
        own, dark = (.50, .32, .19), (.32, .20, .13)
        walk = come < 1
        for k, (a, far) in enumerate(((-21, 1), (19, 1), (-25, 0), (23, 0))):
            s = 8 * math.sin(5.2 * t + (0, math.pi, math.pi, 0)[k]) if walk else (-1, 1, 1, -1)[k]
            knee = (a + .5 * s + (2.5 if a < 0 else -1), -24)
            v.path(to([(a, -46), knee, (a + s, 0)]), 4.4 * z, dark if far else own, 1, cap=True)
            v.path(to([(a + s, -2), (a + s + 1.5, 0)]), 4.0 * z, (.12, .09, .08), 1, cap=True)
        v.path(to([(-32, -58), (-38, -50)]), 6 * z, (.94, .90, .84), 1, cap=True)                                 # tail
        v.path(to([(-24, -55), (-6, -53), (20, -55)]), 24 * z, own, 1, cap=True)
        v.path(to([(-20, -45.5), (2, -43.5), (18, -46)]), 5 * z, v.pal.mix(own, (.94, .88, .78), .55), 1, cap=True)
        neck = mid((43, -52), (37, -86), up)
        nose = mid((52, -34), (53, -87), up)
        v.path(to([(21, -58), mid((21, -58), neck, .55), neck]), 13 * z, own, 1, cap=True)
        v.path(to([neck, mid(neck, nose, .5)]), 10.5 * z, own, 1, cap=True)
        v.path(to([mid(neck, nose, .5), nose]), 6.6 * z, own, 1, cap=True)
        v.dot(*to([nose])[0], 2.2 * z, (.10, .08, .08), 1)
        w = math.atan2(nose[1] - neck[1], nose[0] - neck[0])
        side = lambda a, b: (neck[0] + a * math.cos(w) - b * math.sin(w), neck[1] + a * math.sin(w) + b * math.cos(w))
        flick = 2 * max(0, math.sin(2.3 * t)) ** 8
        for a, b in ((-9, -10 - flick), (-3, -13)):
            v.path(to([side(-1, -3), side(a, b)]), 4.2 * z, dark if a < -5 else own, 1, cap=True)
        for s in (0, 1):                                                                                                      # antlers
            v.path(to([side(1 + 2 * s, -5), side(-4 + 4 * s, -17), side(1 + 5 * s, -29)]), 1.7 * z, (.60, .46, .32), 1, cap=True)
            v.lines([tuple(to([side(-4 + 4 * s, -17), side(5 + 4 * s, -21)])), tuple(to([side(-2 + 4.5 * s, -22), side(-9 + 5 * s, -28)]))], 1.5 * z, (.60, .46, .32), 1)
        v.dot(*to([side(4, -1.8)])[0], 1.25 * z, (.06, .05, .05), 1)
        for k in range(9):
            v.dot(*to([(-22 + 5 * k, -60 + 4 * math.sin(2.4 * k))])[0], 1.0 * z, (.86, .76, .62), .8)


def test():
    import colors
    import stage
    for k in range(6):                                                          # the third key lifts every pin to the line, and only it
        assert abs(pin(2, 0, k) - LONG[k] - SHEAR) < 1e-9 and pin(2, 400, k) == BOTTOM
    assert all(sum(abs(pin(key, 0, k) - LONG[k] - SHEAR) > 2 for k in range(6)) >= 2 for key in (0, 1)), "the others do not"
    assert all(b[0] >= a[3] for a, b in zip(TRIES, TRIES[1:]))
    q = Passage({"what": "wall"}, Rng(3))
    places = [q.heap(n) for n in range(q.HIGH - q.STAY)]
    assert len(set(places)) == len(places) and all((x < 0) == (n % 2 == 0) for n, (x, _) in enumerate(places)) and q.when(q.HIGH - q.STAY - 1) + .105 < .88
    q = Passage({"what": "bell"}, Rng(3))
    count = [q.strokes(t)[0] for t in np.linspace(0, 40, 4000)]
    assert count == sorted(count) and count[0] == 0 and 8 < count[-1] < 16
    for t in q.strokes(17)[2]:                                                    # the clapper is at the wall of the bell when it sounds
        tilt, clap, much = q.swing(t)
        assert abs(clap - tilt) > .24 and much > .3, (t, tilt, clap)
    q.seconds, q.peak = 25.0, 16.2                                                # with the great moment of the film in its scene
    assert q.strokes(16.1)[0] == 0 and q.strokes(16.21)[0] == 1 and q.swing(12.9)[2] == 0
    for t in q.strokes(24)[2]:
        tilt, clap, much = q.swing(t)
        assert abs(clap - tilt) > .24 and much > .3, (t, tilt, clap)
    pal = stage.Palette(colors.scheme("deep-water"))
    for what in Passage.WHATS:
        q = Passage({"what": what}, Rng(3))
        for t in np.linspace(0, 1.4 * q.seconds, 40):
            s = cairo.ImageSurface(cairo.FORMAT_RGB24, 240, 200)
            v = stage.View(cairo.Context(s), pal, 120, 100, 0, 0, .6, 1)
            q.draw(v, float(t), min(1, t / q.seconds))
            assert (v.ox, v.oy) == (120, 100) and np.frombuffer(s.get_data(), np.uint8).reshape(200, -1, 4)[..., :3].std() > 3, (what, t)
    print("passage all right")


if __name__ == "__main__":
    test()
