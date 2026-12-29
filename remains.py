"""The picture "remains": what is left, and what it still holds. Chosen from what a hundred imaginary films kept asking for (examples/hundred-topics).

stump       a felled tree: rain, a winter, and then a shoot from the old wood becomes a young tree
house       the last window goes dark; ivy climbs the house, the roof falls in, and a tree grows out of it
bottle      a ship in a bottle, on its own small sea: a storm comes up, and it never gets farther than the cork
lighthouse  a beam goes round over a dark sea, and a boat that was lost turns towards it
rope        a rope carries a stone; its strands break one after another, and the last one holds
suitcase    an old suitcase opens, and the town that somebody left stands up in it with lit windows; then it closes

  python3 remains.py       tests
"""
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import view
from rng import Rng
from rooms import Room
from stage import step
from work import mid, put

TAU = 2 * math.pi
BREAKS = (.24, .50, .76)                                     # when strands of the rope give way; one more is there, and holds


class Remains(Room):
    """What is left, and what it still holds: stump (a young tree grows from a felled one), house (abandoned: ivy climbs it, the roof falls in, a tree grows out), bottle (a ship in a bottle, in a storm of its own, never past the cork), lighthouse (its beam goes round, and a lost boat turns towards it), rope (it carries a stone, strand after strand breaks, the last one holds), suitcase (it opens, and the town that somebody left stands in it with lit windows)"""
    about = ("stump: starting again, resilience, what was cut and lives; house: abandonment, forgetting, nature takes back, a family that is gone; bottle: a dream kept small, longing, safety that is a prison; "
             "lighthouse: guidance, somebody who stays awake for others, a warning, lonely duty; rope: strain, trust, a risk that is ignored, the last reserve; suitcase: homesickness, migration, exile, memory that is carried along")
    options = dict(what="stump")
    WHATS = ["stump", "house", "bottle", "lighthouse", "rope", "suitcase"]
    seconds = 18.0

    def draw(self, v, t, u):
        self.p = min(1.0, max(0.0, t / self.seconds))
        with view(v):
            getattr(self, "draw_" + self.what)(v, max(0.0, t))

    def clip(self, v, shape):
        v.c.new_path()
        for q in shape:
            v.c.line_to(*v.p(*q))
        v.c.close_path()
        v.c.clip()

    def tree(self, v, x, y, size, g, t, bark, leaf, seed=0, a=1.0):
        """A tree that has grown to g (0 .. 1): each branch begins when the one before it is long enough"""
        todo, leaves = [(x, y, -TAU / 4, size * .34, 0, 0.0, 1)], []
        while todo:
            x0, y0, turn, long, deep, begin, k = todo.pop()
            grown = step(g, begin, begin + .42)
            if grown <= 0:
                continue
            q = self.chance[(seed + 7 * k) % 800:][:4]
            turn += .025 * math.sin(.9 * t + k) * deep
            x1, y1 = x0 + long * grown * math.cos(turn), y0 + long * grown * math.sin(turn)
            v.path([(x0, y0), (x1, y1)], max(.6, size * .040 * .66 ** deep * (.35 + .65 * g)), bark, a, cap=True)
            if deep >= 2 or grown < 1:
                leaves.append((x1, y1, grown * step(g, begin + .10, begin + .5), q))
            if deep < 5:
                for n, s in enumerate((-1, 1)):
                    todo.append((x1, y1, turn + s * (.30 + .34 * q[n]), long * (.68 + .16 * q[2 + n]), deep + 1, begin + .11, 2 * k + n))
        for x1, y1, f, q in leaves:
            if f > 0:
                v.dot(x1, y1, size * (.022 + .022 * q[0]) * f, v.pal.mix(leaf, "light" if q[1] > .5 else (.05, .15, .08), .22 * q[2]), .85 * a)

    # ---------------------------------------------------------------- the stump
    def draw_stump(self, v, t):
        p, base = self.p, 62.0
        rain = step(p, .03, .08) * (1 - step(p, .22, .28))
        snow = step(p, .24, .30) * (1 - step(p, .40, .46))
        life = step(p, .40, .80)
        grow = step(p, .42, 1.0) ** .8 if p > .42 else 0.0
        sky = mid(v.pal.mix((.34, .38, .44), "background", .35), v.pal.mix((.62, .80, .92), (1.0, .84, .62), .30), life)
        self.fade(v, [(-190, -150), (190, -150), (190, base), (-190, base)], (0, -150), (0, base), [(0, v.pal.mix(sky, "background", .35), 1), (1, sky, 1)])
        v.glow(-96, -84, 120, .12 + .50 * life, "light")
        for k in range(3):                                                                     # hills, the far ones lighter
            hill = v.pal.mix(sky, mid((.20, .22, .22), (.20, .38, .24), life), .30 + .22 * k)
            v.path([(-190, base)] + [(x, 22 + 13 * k - 9 * math.sin(.017 * x + 1.7 * k + self.seed % 7) - 4 * math.sin(.041 * x + k)) for x in range(-190, 200, 10)] + [(190, base)], 0, "main", 1, closed=True, fill=hill)
        ground = mid(mid((.25, .23, .20), (.27, .42, .22), life), (.84, .88, .94), .85 * snow)
        self.fade(v, [(-190, base), (190, base), (190, 150), (-190, 150)], (0, base), (0, 150), [(0, ground, 1), (1, v.pal.mix(ground, (0, 0, 0), .45), 1)])
        for k, (x, y, z) in enumerate([(-138, 74, .42), (128, 70, .36), (-70, 66, .26), (84, 104, .60), (156, 92, .5)]):      # it was a wood
            self.stub(v, x, y, 40 * z, 26 * z, snow, .75)
        self.stub(v, 0, 104, 47, 46, snow, 1)
        if grow > 0:
            self.tree(v, 13, 57, 150, grow, t, (.36, .26, .17), v.pal.mix((.48, .76, .30), "accent", .10))
            v.glow(13, 57 - 70 * grow, 30 + 55 * grow, .30 * (1 - .5 * grow), "light")
        if rain > 0:
            v.lines([((x, y), (x - 2.5, y + 11)) for x, y in ((-190 + 380 * self.chance[k], -150 + 300 * ((self.chance[k + 90] + (1.5 + .5 * self.chance[k + 180]) * t) % 1)) for k in range(80))], .8, "text", .35 * rain)
        if snow > 0:
            v.dots([(-190 + 380 * ((self.chance[k] + .012 * math.sin(t + k)) % 1), -150 + 300 * ((self.chance[k + 90] + .11 * t) % 1)) for k in range(90)], 1.4, "text", .85 * snow)
        v.spark(13, 55 - 96 * grow, .25 + .6 * step(p, .40, .46), 1.1)
        v.tick(math.floor(10 * grow), 13, 57, "marimba", .5, height=.2 + .7 * grow, name="a branch")

    def stub(self, v, x, y, w, h, snow, a):
        """What is left of a tree: the bark, its roots, and the rings of its years"""
        bark, wood = (.30, .22, .16), (.72, .56, .38)
        v.path(arc(x, y + 2, 1.7 * w, q=.24, n=29), 0, "main", 1, closed=True, fill=(0, 0, 0), fill_a=.28)
        side = [(-1.42 * w, 0), (-1.12 * w, -.20 * h), (-1.0 * w, -.60 * h), (-w, -h), (w, -h), (1.02 * w, -.55 * h), (1.16 * w, -.18 * h), (1.5 * w, 2), (.8 * w, .16 * w), (.25 * w, .08 * w), (-.3 * w, .20 * w), (-.8 * w, .10 * w)]
        self.fade(v, [(x + b, y + c) for b, c in side], (x - w, 0), (x + w, 0), [(0, v.pal.mix(bark, (0, 0, 0), .45), a), (.35, bark, a), (1, v.pal.mix(bark, (0, 0, 0), .60), a)])
        for k in range(11):
            f = -.94 + .188 * k
            v.path([(x + w * f, y - h + .36 * w * math.sqrt(max(0, 1 - f * f))), (x + w * (f + .03 * math.sin(5 * k)), y - .5 * h), (x + 1.15 * w * f, y + .02 * h)], .02 * w, (.12, .08, .06), .7 * a)
        v.path(arc(x, y - h, w, q=.36, n=41), .04 * w, bark, a, closed=True, fill=v.pal.mix(wood, (.90, .93, .97), .75 * snow))
        for k in range(1, 9):
            v.path([(x + .05 * w + w * k / 9.4 * (1 + .03 * math.sin(3 * b + k)) * math.cos(b), y - h + .36 * w * k / 9.4 * math.sin(b)) for b in np.linspace(0, TAU, 37)], .014 * w, (.42, .28, .16), .75 * a * (1 - .8 * snow))
        v.path([(x + .05 * w, y - h), (x + .72 * w, y - h + .22 * w)], .03 * w, (.30, .20, .12), .8 * a * (1 - .8 * snow))

    # ---------------------------------------------------------------- the house
    def vines(self):
        """The ivy: paths up the wall that wander, and where their leaves are"""
        if not hasattr(self, "ivy"):
            r, self.ivy = Rng(self.seed + 5), []
            for k in range(17):
                x, y, turn, way = -66 + 132 * (k + .5) / 17 + 5 * (r.uniform() - .5), 84.0, 0.0, []
                for _ in range(int(20 + 24 * r.uniform())):
                    turn = .82 * turn + .42 * (r.uniform() - .5)                                      # it leans on where it was going
                    x, y = min(70, max(-70, x + 4.4 * math.sin(turn))), y - 4.4 * math.cos(turn)
                    if y < -28 - (70 - abs(x)) * .80:
                        break
                    way.append((x, y, r.uniform(), r.uniform()))
                self.ivy.append((way, .30 * r.uniform()))
        return self.ivy

    def draw_house(self, v, t):
        p, base = self.p, 84.0
        dusk = .5 + .5 * math.cos(TAU * (2.5 * p + .5))
        sky = mid(v.pal.mix((.58, .68, .74), "background", .25), v.pal.mix((.16, .19, .30), "background", .35), dusk)
        self.fade(v, [(-190, -150), (190, -150), (190, base), (-190, base)], (0, -150), (0, base), [(0, v.pal.mix(sky, "background", .45), 1), (1, v.pal.mix(sky, (1.0, .72, .48), .30), 1)])
        wild = step(p, .10, 1)
        for k in range(26):                                                                     # the wood comes nearer
            q = self.chance[5 * k:5 * k + 5]
            x = -185 + 370 * (k + q[0]) / 26
            if abs(x) > 78 - 6 * wild:
                h = (26 + 50 * q[1]) * (.45 + .75 * wild)
                v.path([(x - .27 * h, base + 4), (x, base - h), (x + .27 * h, base + 4)], 0, "main", 1, closed=True, fill=v.pal.mix(sky, (.10, .20, .15), .55 + .25 * q[2]))
        lit = lambda c: tuple(b * (1 - .45 * dusk) for b in c)
        wall, dark = lit(v.pal.mix((.78, .72, .62), (.46, .47, .42), .65 * p)), (.05, .05, .07)
        fall = step(p, .44, .56)                                                                       # the roof gives way
        v.path([(36, -94), (52, -94), (52, -50), (36, -50)], 0, "main", 1, closed=True, fill=lit((.50, .32, .26)))
        smoke = 1 - step(p, .08, .18)
        if smoke > 0:
            for k in range(9):
                f = (k / 9 + .16 * t) % 1
                v.dot(44 + 14 * f + 4 * math.sin(3 * f + t), -96 - 44 * f, 3 + 9 * f, "silver", .20 * smoke * (1 - f))
        gable = [(-72, -30), (72, -30), (72, base), (-72, base)]
        v.path(gable, 0, "main", 1, closed=True, fill=wall)
        v.path([(-72, -30), (0, -88), (72, -30)], 0, "main", 1, closed=True, fill=wall)
        for k in range(12):
            q = self.chance[200 + 3 * k:203 + 3 * k]                                                    # the plaster comes off, there are bricks
            if p > .2 + .6 * q[2]:
                v.path(box(-62 + 124 * q[0], -20 + 96 * q[1], 15, 7, 1), .6, lit((.36, .24, .20)), .8, closed=True, fill=lit((.56, .36, .29)))
        warm = 1 - step(p, .14, .17)
        for k, (x, y) in enumerate(((-38, 4), (38, 4), (38, 54), (0, -44))):
            on = warm if k == 0 else 0
            v.path(box(x, y, 26, 30, 1), 2.4, lit((.88, .86, .80)), 1, closed=True, fill=v.pal.mix(dark, (1.0, .80, .45), on))
            v.lines([((x, y - 15), (x, y + 15)), ((x - 13, y), (x + 13, y))], 1.6, lit((.88, .86, .80)), 1)
            if on > 0:
                v.glow(x, y, 46, .75 * on, "light")
            if k and p > .25 + .15 * k:                                                                  # a pane is broken
                v.path([(x + 2, y + 2), (x + 11, y + 4), (x + 7, y + 8), (x + 10, y + 13), (x + 3, y + 9)], 0, "main", 1, closed=True, fill=(0, 0, 0))
        swing = .12 * step(p, .30, .40)
        v.path(put([(-13, -46), (13, -46), (13, 0), (-13, 0)], -36, base, swing), 1.4, lit((.20, .14, .10)), 1, closed=True, fill=lit((.34, .22, .15)))
        tile = lit(v.pal.mix((.52, .26, .20), (.28, .30, .26), .7 * p))
        for s in (-1, 1):
            for k in range(8):                                                                             # rows of the roof
                f0, f1 = k / 8, (k + 1) / 8
                gone = fall if s > 0 and 2 <= k <= 5 else 0
                a0, a1 = (s * 84 * f0, -98 + 72 * f0), (s * 84 * f1, -98 + 72 * f1)
                drop = 120 * gone ** 2
                if gone < 1:
                    v.path([(a0[0], a0[1] + drop), (a1[0], a1[1] + drop), (a1[0], a1[1] + 11 + drop), (a0[0], a0[1] + 11 + drop)], .8, v.pal.mix(tile, (0, 0, 0), .5), 1 - gone, closed=True, fill=v.pal.mix(tile, (0, 0, 0), .10 * (k % 2)), fill_a=1 - gone)
        if fall > 0:
            v.lines([((s * 84 * f, -92 + 72 * f), (s * 84 * f - 8, -58 + 40 * f)) for s in (1,) for f in (.3, .45, .6, .7)], 2, lit((.22, .15, .10)), fall)
        through = step(p, .54, 1.0)
        if through > 0:
            self.tree(v, 34, -34, 84, through, t, lit((.30, .22, .15)), lit((.42, .66, .30)), 90)
        green = lit((.22, .44, .22))
        for n, (way, late) in enumerate(self.vines()):
            many = int(len(way) * step(p, .12 + late, .62 + late))
            if many > 1:
                v.path([(x, y) for x, y, *_ in way[:many]], 1.2, lit((.24, .20, .14)), 1)
                for size, part in ((4.6, 0), (3.6, 1)):
                    v.dots([(x + 9 * (a - .5), y + 7 * (b - .5)) for j, (x, y, a, b) in enumerate(way[:many]) if j % 2 == part], size * .5, v.pal.mix(green, (.60, .78, .34), .32 * part + .10 * (n % 3)), .95)
        grass = lit(mid((.36, .44, .26), (.22, .38, .20), wild))
        v.path([(-190, base), (190, base), (190, 150), (-190, 150)], 0, "main", 1, closed=True, fill=grass)
        v.path([(-46, base), (-26, base), (10, 150), (-70, 150)], 0, "main", 1, closed=True, fill=lit((.62, .55, .42)), fill_a=1 - wild)
        blades = []
        for k in range(150):
            q = self.chance[(4 * k) % 800:][:4]
            x, y = -188 + 376 * ((q[0] + .618 * k) % 1), base + 2 + 64 * q[1]
            blades.append(((x, y), (x + 4 * math.sin(1.2 * t + .05 * x), y - (3 + 15 * wild * q[2]) * (.6 + (y - base) / 60))))
        v.lines(blades, 1.1, v.pal.mix(grass, (.70, .80, .42), .35), .85)
        v.spark(-38, 4, .10 + .8 * warm, 1.0)
        v.tick(float(p >= .155), -38, 4, "wood", .5, height=.3, name="the light goes out")
        v.tick(float(p >= .47), 40, -40, "drum", .8, height=.2, name="the roof")

    # ---------------------------------------------------------------- the ship in the bottle
    def draw_bottle(self, v, t):
        p = self.p
        storm = step(p, .22, .48) * (1 - step(p, .66, .86))
        self.back(v, v.pal.mix("background", "field", .6), v.pal.mix("background", (.40, .25, .15), .65), 66)
        v.glow(-20, -10, 210, .30 - .12 * storm, "light")
        Y, R, X0, X1, N = 14.0, 60.0, -150.0, 62.0, 17.0                                              # the middle, the belly, its ends, the neck
        up = [(X0 + R * .55 * (1 - math.cos(b)), -R * math.sin(b) ** .7) for b in np.linspace(0, TAU / 4, 12)] + [(X1 - 26, -R)] + \
             [(X1 - 26 + 52 * f, -N - (R - N) * (.5 + .5 * math.cos(math.pi * f))) for f in np.linspace(.08, 1, 14)] + [(146, -N)]
        glass = [(x, Y + y) for x, y in up] + [(x, Y - y) for x, y in up[::-1]]
        v.path(arc(-30, 80, 128, q=.10, n=41), 0, "main", 1, closed=True, fill=(0, 0, 0), fill_a=.35)
        for x in (-104, 24):                                                                                   # it lies in a stand
            v.path([(x - 17, 82), (x + 17, 82), (x + 10, 62), (x, 68), (x - 10, 62)], 1, (.14, .08, .05), 1, closed=True, fill=(.36, .22, .13))
        v.c.save()
        self.clip(v, glass)
        air = mid((.50, .72, .86), (.16, .20, .28), storm)
        self.fade(v, [(-160, Y - 64), (160, Y - 64), (160, Y + 64), (-160, Y + 64)], (0, Y - 60), (0, Y + 30), [(0, air, .80), (1, mid((.98, .82, .62), (.30, .34, .40), storm), .75)])
        for k in range(7):                                                                                        # clouds of its own
            x = -150 + 40 * k + 9 * math.sin(.3 * t + k)
            v.path(arc(x, Y - 47 + 5 * math.sin(2.1 * k), 27, q=.42, n=19), 0, "main", 1, closed=True, fill=mid((.95, .95, .96), (.12, .14, .19), storm), fill_a=.35 + .45 * storm)
        flash = storm * max(0, math.sin(2.3 * t) * math.sin(3.7 * t + 1)) ** 9
        if flash > .02:
            v.path([(-96, Y - 44), (-88, Y - 26), (-96, Y - 24), (-84, Y + 2)], 1.8, "text", min(1, 2 * flash))
        high = 1.8 + 9.5 * storm
        wave = lambda x, k=0: Y + 20 + 6 * k + high * (.62 * math.sin(.052 * x - 1.7 * t + 1.3 * k) + .30 * math.sin(.11 * x + 1.1 * t + k)) * (1 - .15 * k)
        sail = -92 + 128 * (step(p, .04, .46) - .62 * step(p, .74, 1))                                           # as far as the neck, and back
        slope = math.atan2(wave(sail + 9) - wave(sail - 9), 18)
        sea = mid((.16, .46, .60), (.08, .17, .25), storm)
        v.path([(-170, Y + 70)] + [(x, wave(x)) for x in range(-170, 172, 6)] + [(170, Y + 70)], 0, "main", 1, closed=True, fill=v.pal.mix(sea, "text", .12))
        self.ship(v, sail, wave(sail) + 3, .95, slope, t, 1 - .55 * storm)
        for k in (1, 2, 3):
            v.path([(-170, Y + 70)] + [(x, wave(x, k)) for x in range(-170, 172, 6)] + [(170, Y + 70)], .9, "text", .20 + .25 * storm, closed=True, fill=v.pal.mix(sea, (0, 0, 0), .16 * k), fill_a=.80)
        v.c.restore()
        v.path(glass, 1.8, v.pal.mix("silver", "text", .5), .75, closed=True, fill="text", fill_a=.05)
        v.path([(-128, Y - 42), (-60, Y - 50), (24, Y - 50)], 5, "text", .26, cap=True)                                # light on the glass
        v.path([(-134, Y + 26), (-120, Y + 42), (-100, Y + 50)], 3, "text", .16, cap=True)
        v.path([(68, Y - 31), (88, Y - 13), (128, Y - 11)], 2.6, "text", .24, cap=True)
        v.path(box(140, Y, 9, 2 * N + 6, 2), 1.4, "silver", .8, closed=True, fill="text", fill_a=.14)
        v.path([(126, Y - N + 2), (160, Y - N - 2), (160, Y + N + 2), (126, Y + N - 2)], 1, (.40, .27, .15), 1, closed=True, fill=(.72, .53, .33))      # the cork
        for k in range(12):
            v.dot(130 + 28 * self.chance[60 + k], Y - 12 + 24 * self.chance[80 + k], .9, (.42, .28, .16), .9)
        v.spark(sail, wave(sail) - 30, .30 + .5 * (1 - storm), 1.1)
        v.tick(1.7 * t / TAU * 2, sail, Y, "wood", .16 + .5 * storm, height=.3 + .3 * storm, name="a wave")

    def ship(self, v, x, y, z, turn, t, sun):
        to = lambda q: put([(z * a, z * b) for a, b in q], x, y, turn)
        tint = lambda c: tuple(b * (.45 + .55 * sun) for b in c)
        masts = ((-13, 40), (3, 48), (18, 36))
        for a, h in masts:
            v.path(to([(a, -5), (a, -5 - h)]), 1.3 * z, tint((.30, .20, .12)), 1)
        v.lines([tuple(to([(-26, -9), (-13, -45)])), tuple(to([(-13, -45), (3, -53)])), tuple(to([(3, -53), (18, -41)])), tuple(to([(18, -41), (38, -12)]))], .5, tint((.20, .15, .10)), .9)
        for a, h in masts:
            for k, (low, w) in enumerate(((.18, 15), (.50, 12), (.78, 8))):
                full = 3.5 + 1.2 * math.sin(1.3 * t + a)
                y0, y1 = -5 - h * low, -5 - h * min(.99, low + .28)
                v.path(to([(a - .5 * w, y0), (a - .43 * w + .5 * full, .5 * (y0 + y1)), (a - .42 * w, y1), (a + .42 * w, y1), (a + .5 * w + full, .5 * (y0 + y1)), (a + .5 * w, y0)]), .5, tint((.55, .48, .38)), 1, closed=True, fill=tint((.96, .92, .82)))
        v.path(to([(18, -38), (38, -11), (22, -12)]), .5, tint((.55, .48, .38)), 1, closed=True, fill=tint((.92, .87, .76)))
        v.path(to([(-29, -13), (-18, -10), (22, -9), (40, -13), (28, 5), (-22, 5)]), .8, tint((.14, .08, .05)), 1, closed=True, fill=tint((.44, .26, .15)))
        v.path(to([(-27, -6), (34, -6)]), 1.4 * z, tint((.88, .72, .40)), .9)
        flag = [(3, -53), (3 - 9, -55 + math.sin(5 * t)), (3 - 10, -51 + math.sin(5 * t + .5)), (3, -49)]
        v.path(to(flag), 0, "accent", 1, closed=True, fill="accent")

    # ---------------------------------------------------------------- the lighthouse
    def draw_lighthouse(self, v, t):
        p, sea = self.p, 34.0
        night = v.pal.mix((.05, .08, .16), "background", .45)
        dawn = step(p, .80, 1.0)
        self.fade(v, [(-190, -150), (190, -150), (190, sea), (-190, sea)], (0, -150), (0, sea), [(0, night, 1), (1, v.pal.mix(v.pal.mix(night, (.24, .32, .46), .5), (1.0, .62, .42), .45 * dawn), 1)])
        v.dots([(-188 + 376 * self.chance[k], -148 + 140 * self.chance[k + 200]) for k in range(80)], .7, "text", .55 * (1 - .7 * dawn))
        self.fade(v, [(-190, sea), (190, sea), (190, 150), (-190, 150)], (0, sea), (0, 150), [(0, v.pal.mix(night, (.22, .32, .44), .45), 1), (1, v.pal.mix(night, (0, 0, 0), .35), 1)])
        X, top, turn = -104.0, -84.0, TAU * t / 5.2 + .6
        side, front = math.cos(turn), math.sin(turn)                                                         # where the beam points: to the side, and to us
        found = step(p, .42, .60)                                                                                  # the boat sees it, and turns
        bx = mid((40, 0), (150, 0), step(p, 0, .46))[0] - 176 * step(p, .50, 1.0)
        by, bz = sea + 16 + 46 * step(p, .45, 1.0), .42 + .52 * step(p, .45, 1.0)
        light = v.pal.mix((1.0, .93, .74), "light", .3)
        for s, a in ((1, 1.0), (-1, .8)):                                                                             # two beams, opposite each other
            c, f = s * side, s * front
            long = 330 * abs(c) + 20
            wide = 16 + 34 * abs(c) + 60 * max(0, f)
            end = (X + math.copysign(long, c), top + 26 * f + 10)
            for w, b in ((1.0, .13), (.62, .15), (.30, .20)):
                self.fade(v, [(X, top - 3), (end[0], end[1] - w * wide), (end[0], end[1] + w * wide), (X, top + 3)], (X, top), end, [(0, light, a * b * 2.4), (.4, light, a * b * .9), (1, light, 0)])
            if f > .80:
                v.glow(X, top, 60 + 330 * (f - .80), min(1, 3.4 * (f - .80) + .2), "light")
        for k in range(10):                                                                                                 # the swell, near waves larger
            y = sea + 3 + 1.35 * k * k + 2 * k
            v.path([(x, y + (.4 + .30 * k) * math.sin(.05 * x / (1 + .16 * k) + (.8 + .05 * k) * t + 2.4 * k)) for x in range(-190, 196, 8)], .7 + .10 * k, v.pal.mix(night, light, .30 + .18 * dawn), .55)
        glint = max(0.0, side) ** 2
        v.dots([(X + 30 + 270 * self.chance[300 + k], sea + 4 + 34 * self.chance[360 + k] ** 1.5) for k in range(46)], .9, light, .55 * glint)
        rock = v.pal.mix((.13, .14, .17), night, .30)
        v.path([(-190, 74), (-190, 26), (-166, 16), (-142, 6), (-122, 2), (-86, 2), (-70, 12), (-58, 30), (-44, 44), (-36, 62), (-70, 78), (-130, 86)], 1, (0, 0, 0), .4, closed=True, fill=rock)
        v.path([(-142, 6), (-122, 2), (-86, 2), (-96, 18), (-118, 30), (-146, 24)], 0, "main", 1, closed=True, fill=v.pal.mix(rock, light, .10))
        w0, w1, low = 15.0, 9.5, 6.0
        for k in range(5):                                                                                                       # the tower, red and white
            f0, f1 = k / 5, (k + 1) / 5
            a, b = w0 + (w1 - w0) * f0, w0 + (w1 - w0) * f1
            y0, y1 = low + (top + 14 - low) * f0, low + (top + 14 - low) * f1
            col = (.70, .22, .18) if k % 2 else (.86, .85, .82)
            self.fade(v, [(X - a, y0), (X + a, y0), (X + b, y1), (X - b, y1)], (X - a, 0), (X + a, 0), [(0, v.pal.mix(col, night, .80), 1), (.55, v.pal.mix(col, night, .40), 1), (1, v.pal.mix(col, night, .70), 1)])
        v.path(box(X, top + 12, 29, 4, 1), 0, "main", 1, closed=True, fill=(.10, .11, .14))
        v.path(box(X, top, 15, 20, 1), 1.2, (.10, .11, .14), 1, closed=True, fill=light, fill_a=.92)
        v.path([(X - 11, top - 10), (X, top - 22), (X + 11, top - 10)], 0, "main", 1, closed=True, fill=(.50, .17, .15))
        v.glow(X, top, 34 + 10 * abs(front), .85, "light")
        for k, y in enumerate((-46, -16)):
            v.path(box(X + 1, y, 4, 6, 1), 0, "main", 1, closed=True, fill=(1.0, .80, .46), fill_a=.9)
        rough = .13 * (1 - .6 * found) * math.sin(1.5 * t)
        hit = math.exp(-((math.atan2(26, max(1, bx - X)) - math.atan2(1 - side, .6)) / .5) ** 2) * found
        face = 1 - 2 * step(p, .47, .53)
        to = lambda q: put([(bz * face * a, bz * b) for a, b in q], bx, by + 1.6 * math.sin(1.2 * t), rough)
        tone = v.pal.mix((.62, .40, .26), night, .45 - .35 * hit)
        v.path(to([(1, -6), (1, -46)]), 1.6 * bz, tone, 1)
        v.path(to([(4, -44), (24, -10), (4, -9)]), .5, tone, 1, closed=True, fill=v.pal.mix((.94, .90, .82), night, .45 - .40 * hit))
        v.path(to([(-2, -40), (-17, -10), (-2, -9)]), .5, tone, 1, closed=True, fill=v.pal.mix((.94, .90, .82), night, .55 - .40 * hit))
        v.path(to([(-22, -6), (27, -8), (18, 5), (-17, 5)]), .6, (.08, .06, .06), 1, closed=True, fill=tone)
        lamp = to([(1, -48)])[0]
        v.dot(*lamp, 1.6 * bz + .4, (1.0, .74, .40), 1)
        v.spark(*lamp, .45 + .4 * found, .8)
        v.tick(math.floor((turn - TAU / 4) / TAU), X, top, "bell", .35, height=.5, name="the beam")

    # ---------------------------------------------------------------- the rope
    def draw_rope(self, v, t):
        p, worn = self.p, -34.0
        gone = [step(p, b, b + .012) for b in BREAKS]
        left = 1 - .235 * sum(gone)                                                                               # of its strength
        v.path([(-190, -150), (190, -150), (190, 150), (-190, 150)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "field", .55))
        v.glow(0, -20, 200, .32, "light")
        since = [max(0.0, (p - b) * self.seconds) for b in BREAKS]
        jolt = sum(5 * math.exp(-1.7 * s) * math.sin(11 * s) for s, b in zip(since, BREAKS) if p >= b)
        sink = 6 * sum(gone)
        swing = .035 * math.sin(1.25 * t) + .004 * jolt
        long = 176 + sink + jolt
        at = lambda f, off=0.0: (long * f * math.sin(swing) + off * math.cos(swing), -150 + long * f * math.cos(swing) - off * math.sin(swing))
        cut = (worn + 150) / 176                                                                                       # the place where it wears
        hemp = v.pal.mix((.80, .64, .42), "main", .08)
        opened = .30 + .70 * step(p, 0, .8)
        rows = []
        for k in range(4):                                                                                               # four strands, turned round each other
            ph, broken = TAU * k / 4, gone[k] if k < 3 else 0
            for i in range(120):
                f0, f1 = i / 120, (i + 1.35) / 120
                near = math.exp(-((f0 - cut) / .055) ** 2)
                r = 7.2 * (1 + .22 * near * opened) * (1 - .25 * sum(gone) * math.exp(-((f0 - cut) / .085) ** 4))     # those that hold draw together
                b0, b1 = ph + 27 * f0, ph + 27 * f1
                if broken and abs(f0 - cut) < .070 + .012 * k:
                    continue
                rows.append((math.sin(b0), at(f0, r * math.cos(b0)), at(min(f1, 1), r * math.cos(b1)), near, k))
        strain = step(p, .74, .84)
        for deep, a, b, near, k in sorted(rows, key=lambda q: q[0]):
            col = v.pal.mix(hemp, (.12, .07, .04), .42 - .34 * deep)
            col = v.pal.mix(col, "accent", .55 * near * strain) if k == 3 else col
            v.path([a, b], 6.4, v.pal.mix(col, (0, 0, 0), .45), 1, cap=True)
            v.path([a, b], 5.0, col, 1, cap=True)
        for k, b in enumerate(BREAKS):                                                                                      # the ends that sprang apart
            if p >= b:
                s = since[k]
                out = (1 - math.exp(-5 * s)) * (1 + .25 * math.exp(-2 * s) * math.sin(14 * s))
                face = (-1, 1, -1)[k]
                for up in (-1, 1):
                    f = cut + up * (.070 + .012 * k)
                    x, y = at(f, 5 * face)
                    for j in range(7):
                        q = self.chance[40 * k + 5 * j + (up > 0) * 20:][:3]
                        w = np.linspace(0, 1, 9)
                        reach, curl = 11 + 14 * q[0], (1.0 + 1.6 * q[1]) * out
                        v.path([(x + face * reach * u * math.sin(curl * u + .3), y - up * reach * u * math.cos(curl * u + .2) * (1 - .3 * out)) for u in w], 1.3, v.pal.mix(hemp, (.10, .06, .04), .30 * q[2]), .95, cap=True)
                if s < .9:                                                                                                     # dust of the hemp
                    v.dots([(at(cut)[0] + (60 * self.chance[300 + 9 * k + j] - 30) * s ** .6, worn + (30 * self.chance[340 + 9 * k + j] - 15) * s + 30 * s * s) for j in range(22)], .9, hemp, .8 * (1 - s / .9))
        for j in range(int(26 * opened)):                                                                                       # single fibres
            q = self.chance[500 + 4 * j:504 + 4 * j]
            x, y = at(cut + .13 * (q[0] - .5), 14 * (q[1] - .5))
            v.path([(x, y), (x + 13 * (q[2] - .5), y - 5 + 3 * math.sin(t + j)), (x + 21 * (q[2] - .5), y - 9 * q[3])], .55, hemp, .75)
        x, y = at(1)
        v.path([(x - 6, y - 4), (x, y - 11), (x + 6, y - 4), (x, y + 6)], 4, v.pal.mix(hemp, (0, 0, 0), .2), 1, closed=True)
        shape = [(-46, 24), (-38, 4), (-16, -4), (14, -5), (37, 5), (48, 28), (43, 58), (22, 76), (-14, 78), (-40, 62)]
        stone = v.pal.mix((.46, .47, .50), "background", .25)
        to = lambda q: put(q, x, y + 4, -swing)
        self.fade(v, to(shape), (x - 46, y), (x + 48, y + 60), [(0, v.pal.mix(stone, "text", .22), 1), (.5, stone, 1), (1, v.pal.mix(stone, (0, 0, 0), .55), 1)])
        v.path(to([(-38, 4), (-10, 22), (37, 5)]), 1.2, v.pal.mix(stone, (0, 0, 0), .4), .8)
        v.path(to([(-10, 22), (-14, 78)]), 1.2, v.pal.mix(stone, (0, 0, 0), .4), .8)
        v.path(to([(-46, 26), (0, 34), (48, 28)]), 4.5, v.pal.mix(hemp, (0, 0, 0), .30), 1)                                      # tied round it
        v.path(to([(-16, -4), (-4, 32), (4, 78)]), 4.5, v.pal.mix(hemp, (0, 0, 0), .30), 1)
        v.path(to([(-16, -4), (0, -10), (14, -5)]), 4.5, v.pal.mix(hemp, (0, 0, 0), .18), 1)
        v.glow(*at(cut), 30 + 16 * strain, .20 + .55 * strain)
        v.spark(*at(cut), .25 + .30 * sum(gone), 1 + .3 * strain)
        v.tick(sum(p >= b for b in BREAKS), 0, worn, "card", 1, height=.3 + .2 * (1 - left), name="a strand")

    # ---------------------------------------------------------------- the suitcase
    def town(self):
        """The town: x, how wide, how high, how far back, the kind of roof; the far houses first"""
        if not hasattr(self, "homes"):
            r, some = Rng(self.seed + 11), []
            for row, (many, size, back) in enumerate(((7, .86, 15), (6, 1.0, 7), (5, .82, 0))):
                for k in range(many):
                    x = -74 + 148 * (k + .5) / many + 5 * (r.uniform() - .5)
                    some.append((x, 150 / many * (.80 + .15 * r.uniform()), (52 - 13 * row) * size * (.72 + .5 * r.uniform()), back, int(3 * r.uniform()), r.uniform(), row))
            some[3] = (some[3][0], 16, 92, 15, 3, .3, 0)                                                                # the tower of the church
            self.homes = some
        return self.homes

    def draw_suitcase(self, v, t):
        p, Y = self.p, 92.0
        wide = step(p, .10, .28) * (1 - step(p, .84, .96))                                                               # how far it is open
        self.back(v, v.pal.mix("background", "field", .55), v.pal.mix("background", (.30, .24, .22), .60), 58)
        v.path([(-190, 58), (190, 58)], 2, v.pal.mix("background", "text", .14), 1)
        v.glow(0, 0, 230, .12 + .55 * wide, "light")
        W, H, D = 92.0, 34.0, 17.0                                                                                         # half its width, its height, how deep it looks
        hide, dark = (.46, .27, .16), (.20, .11, .07)
        v.path(arc(0, Y + 3, 118, q=.13, n=41), 0, "main", 1, closed=True, fill=(0, 0, 0), fill_a=.40)
        back, front = Y - H - D, Y - H                                                                                      # the edges of the open box
        lift = math.sin(TAU / 4 * min(1, 1.35 * wide)) if wide < .74 else 1.0
        lid = 92 * wide
        if wide > .02:                                                                                                         # the lid behind it, lined with cloth
            top = back - lid * lift
            v.path([(-W + 5, back), (W - 5, back), (W - 1, top), (-W + 1, top)], 2, dark, 1, closed=True, fill=hide)
            v.path([(-W + 11, back - 2), (W - 11, back - 2), (W - 8, top + 7), (-W + 8, top + 7)], 1, dark, 1, closed=True, fill=v.pal.mix((.20, .25, .42), "main", .25))
            v.c.save()
            self.clip(v, [(-W + 11, back - 2), (W - 11, back - 2), (W - 8, top + 7), (-W + 8, top + 7)])
            v.dots([(-W + 14 + (2 * W - 28) * self.chance[k], back - lid * (.25 + .72 * self.chance[k + 60])) for k in range(44)], .8, "text", .85 * wide)
            v.dot(50, back - .78 * lid, 7, "light", wide)                                                                      # its evening sky
            v.c.restore()
            v.path([(-W + 5, back), (W - 5, back), (W, front), (-W, front)], 0, "main", 1, closed=True, fill=(.13, .10, .12))
            v.glow(0, back + 4, 96, .60 * wide, "light")
        for k, (x, w, h, far, roof, q, row) in enumerate(self.town()):                                                            # the houses stand up one after another
            up = step(p, .24 + .22 * q + .03 * row, .34 + .22 * q + .03 * row) * (1 - step(p, .76 + .06 * q, .84 + .06 * q))
            if up <= 0:
                continue
            over = up * (1 + .10 * math.sin(math.pi * min(1, up)) * (up < 1))
            y, high = front - far * D / 17, h * over
            wall = v.pal.mix(((.86, .62, .42), (.72, .42, .34), (.82, .76, .62), (.60, .64, .70))[(k + roof) % 4], (.10, .10, .20), .46 - .13 * row)
            tile = v.pal.mix((.56, .24, .18) if roof != 1 else (.30, .32, .40), (.08, .08, .16), .35 - .10 * row)
            v.path([(x - w / 2, y), (x - w / 2, y - high), (x + w / 2, y - high), (x + w / 2, y)], .6, v.pal.mix(wall, (0, 0, 0), .5), 1, closed=True, fill=wall)
            peak = (1.9 if roof == 3 else .52) * w * over
            v.path([(x - .57 * w, y - high), (x, y - high - peak), (x + .57 * w, y - high)], .6, v.pal.mix(tile, (0, 0, 0), .5), 1, closed=True, fill=tile)
            for a in range(2 if w > 14 else 1):
                for b in range(max(1, int(h / 15))):
                    lit = step(p, .42 + .16 * self.chance[(7 * k + 3 * a + b) % 700], .44 + .16 * self.chance[(7 * k + 3 * a + b) % 700]) * (self.chance[(11 * k + 5 * a + b + 90) % 700] < .72)
                    wx, wy = x + (a - .5) * w * .44 * (w > 14), y - high * (.30 + .60 * b / max(1, int(h / 15)))
                    v.path(box(wx, wy, 4.4, 6 * over, .6), 0, "main", 1, closed=True, fill=v.pal.mix((.10, .11, .18), (1.0, .80, .42), lit))
                    if lit > .5 and (a + b + k) % 3 == 0:
                        v.glow(wx, wy, 11, .45 * lit * up, "light")
            if roof == 1 and up > .95:                                                                                               # smoke from some
                v.path([(x + .2 * w + 2.4 * math.sin(.16 * s - 1.2 * t + k), y - high - .3 * w - s) for s in range(0, 24, 3)], 1.4, "silver", .30, cap=True)
        low = [(-W, front), (W, front), (W + 3, Y), (-W - 3, Y)]
        self.fade(v, low, (0, front), (0, Y), [(0, v.pal.mix(hide, "text", .10), 1), (1, v.pal.mix(hide, (0, 0, 0), .40), 1)])
        v.path(low, 1.6, dark, 1, closed=True)
        shut = 1 - step(wide, .0, .10)
        if shut > 0:                                                                                                                       # closed: the lid lies on it
            v.path([(-W, front), (-W + 6, back + 3), (W - 6, back + 3), (W, front)], 1.6, dark, shut, closed=True, fill=v.pal.mix(hide, "text", .16), fill_a=shut)
            v.path([(-W, front + 2), (W, front + 2)], 1.4, "accent", shut * (.25 + .65 * step(p, .92, 1.0)))                                  # a line of light stays
        for s in (-1, 1):
            v.path([(s * 54 - 5, front), (s * 54 + 5, front), (s * 55 + 5, Y), (s * 55 - 5, Y)], .8, dark, 1, closed=True, fill=(.30, .17, .10))
            v.path(box(s * 54, front + 8, 13, 9, 1), .8, (.40, .30, .14), 1, closed=True, fill=(.84, .68, .36))
            v.path([(s * (W - 14), front), (s * W, front), (s * W, front + 13)], 0, "main", 1, closed=True, fill=(.30, .17, .10))
            v.path([(s * (W - 10), Y), (s * (W + 3), Y), (s * (W + 1.6), Y - 13)], 0, "main", 1, closed=True, fill=(.30, .17, .10))
        v.path([(-13, front + 9), (-10, front + 17), (10, front + 17), (13, front + 9)], 3.6, (.24, .13, .08), 1, cap=True)
        for x, y, turn, col in ((-28, front + 21, .16, (.34, .50, .56)), (30, front + 23, -.12, (.74, .60, .32))):                              # labels of the journey, without words
            v.path(put([(-9, -5), (9, -5), (9, 5), (-9, 5)], x, y, turn), .6, dark, 1, closed=True, fill=v.pal.mix(col, hide, .25))
            v.path(put([(-6, 1.5), (-2, -2), (1, .5), (3, -1.5), (6, 1.5)], x, y, turn), .8, "text", .55)
        stand = sum(p > .24 + .22 * q + .03 * row for *_, q, row in self.town())
        v.spark(0, front - 40 * wide, .30 + .55 * wide, 1.3)
        v.tick(float(wide > .03 and p < .5), 54, front, "wood", .6, height=.5, name="the lock")
        v.tick(stand, 0, front, "xylophone", .5, height=.25 + .65 * stand / len(self.town()), name="a house")
        v.tick(float(p >= .955), 0, front, "drum", .7, height=.2, name="it closes")


def test():
    import colors
    import stage
    assert not Remains.wrong({"what": "rope"}) and Remains.wrong({"what": "chair"}) and all(a + .1 < b for a, b in zip(BREAKS, BREAKS[1:]))
    q = Remains({"what": "house"}, Rng(3))
    assert all(-71 < x < 71 and y < 85 for way, _ in q.vines() for x, y, *_ in way) and sum(len(w) for w, _ in q.vines()) > 250
    pal = stage.Palette(colors.scheme("deep-water"))
    for what in Remains.WHATS:
        q = Remains({"what": what}, Rng(3))
        for t in np.linspace(0, 1.4 * q.seconds, 40):
            s = cairo.ImageSurface(cairo.FORMAT_RGB24, 240, 200)
            v = stage.View(cairo.Context(s), pal, 120, 100, 0, 0, .6, 1)
            q.draw(v, float(t), min(1, t / q.seconds))
            assert (v.ox, v.oy) == (120, 100) and np.frombuffer(s.get_data(), np.uint8).reshape(200, -1, 4)[..., :3].std() > 3, (what, t)
    print("remains all right")


if __name__ == "__main__":
    test()
