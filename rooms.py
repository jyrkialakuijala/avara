"""The picture "room": still things, in which something changes slowly.

chair    an empty chair; the light of the window goes over it day after day, the seasons pass, and a spider makes its web
door     a dark corridor; the door at its end opens, and light falls out      shut    the same, but the door closes
candle   a candle burns down; before it goes out it gives its flame to others, and they to more
cage     a bird sees that the door is open, waits, and goes; the cage swings, empty
bowl     a bowl falls and breaks, and is mended with gold
stairs   steps that only go up, and come back to where they began (after L. and R. Penrose)

  python3 rooms.py       tests
"""
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import flicker, view
from relics import shards
from rng import Rng
from stage import step
from work import Gesture, mid, put

TAU = 2 * math.pi
WAY = (6, 5, 3, 2)                                           # steps on the four sides of the staircase; it closes since 6 - 3 = 5 - 2
TREAD = 25.0                                                 # units, the edge of a step
RISE = TREAD * (WAY[0] - WAY[2]) / sum(WAY)                   # so much must each step rise for the last to meet the first on the picture
ALONG, ACROSS = (math.cos(TAU / 12), .5), (-math.cos(TAU / 12), .5)


def staircase():
    """-> the back corner of each step on the picture, and which way it goes"""
    x, y, out = 0.0, 0.0, []
    for many, (dx, dy) in zip(WAY, (ALONG, ACROSS, (-ALONG[0], -ALONG[1]), (-ACROSS[0], -ACROSS[1]))):
        for _ in range(many):
            out.append((x, y, (dx, dy)))
            x, y = x + TREAD * dx, y + TREAD * dy - RISE
    return out, (x, y)


class Room(Gesture):
    """Still things in which something changes slowly: chair (an empty chair, days and seasons pass over it), door (at the end of a dark corridor a door opens and light falls out), shut (that door closes), candle (it burns down, and gives its flame to many others first), cage (a bird sees that the cage is open, waits, and flies), bowl (it breaks and is mended with gold), stairs (an impossible staircase that always goes up and gets nowhere)"""
    about = ("chair: absence, somebody who is missed, waiting, grief, old age; door: an opportunity, hope, a secret, a decision; shut: an end, exclusion, a chance that is over; candle: hope, teaching, passing something on, remembrance, a life that gives; "
             "cage: freedom, leaving, fear of freedom, release; bowl: healing, repair, forgiveness, scars that are worth something, resilience; stairs: futility, routine, ambition without an end, bureaucracy, addiction")
    options = dict(what="chair")
    WHATS = ["chair", "door", "shut", "candle", "cage", "bowl", "stairs"]
    seconds = 18.0

    def draw(self, v, t, u):
        self.p = min(1.0, max(0.0, t / self.seconds))
        with view(v):
            getattr(self, "draw_" + ("door" if self.what == "shut" else self.what))(v, max(0.0, t))

    def back(self, v, wall, floor, y=60.0):
        v.path([(-190, -150), (190, -150), (190, y), (-190, y)], 0, "main", 1, closed=True, fill=wall)
        v.path([(-190, y), (190, y), (190, 150), (-190, 150)], 0, "main", 1, closed=True, fill=floor)

    def fade(self, v, shape, a, b, colors):
        """A shape with a color that changes from place a to place b; colors: (where, color, light)"""
        g = cairo.LinearGradient(*v.p(*a), *v.p(*b))
        for at, col, light in colors:
            g.add_color_stop_rgba(at, *v.pal.color(col), light * v.a)
        v.c.new_path()
        for q in shape:
            v.c.line_to(*v.p(*q))
        v.c.close_path()
        v.c.set_source(g)
        v.c.fill()

    # ---------------------------------------------------------------- an empty chair
    DAYS = 8

    def draw_chair(self, v, t):
        p, day = self.p, self.p * self.DAYS + .25
        f = day % 1                                                                    # one day: morning, noon, evening, night
        sun = max(0.0, math.sin(TAU / 2 * min(1, f / .72))) ** .6
        warm = abs(f / .72 - .5) * 2
        year = min(.999, p) * 4                                                        # the seasons outside
        leaf = [(.45, .72, .34), (.80, .50, .18), (.86, .89, .93), (.72, .82, .48), (.45, .72, .34)]
        out = mid(leaf[int(year)], leaf[int(year) + 1], step(year % 1, .3, 1))
        wall = v.pal.mix(v.pal.mix("background", "field", .7), "main", .10)
        wall = v.pal.mix(wall, (.95, .80, .60), .10 * sun)
        wood = v.pal.mix((.42, .29, .19), "background", .30 - .15 * sun)
        self.back(v, wall, wood)
        for k in range(12):
            x0, x1 = -190 + 32 * k, -260 + 44 * k
            v.path([(x0, 60), (x1, 150)], .8, (.05, .03, .02), .35)
        v.path([(-190, 60), (190, 60)], 3, v.pal.mix(wall, "text", .16), 1)
        v.path(box(96, -58, 58, 70, 1), 0, "main", 1, closed=True, fill=v.pal.mix(wall, "text", .045 + .03 * p))      # where a picture hung
        X0, Y0, W_, H_ = -104.0, -62.0, 74.0, 96.0
        night = (.05, .07, .15)
        sky = mid(night, mid((.98, .70, .45), (.62, .80, .95), 1 - warm), sun)
        v.path(box(X0, Y0, W_, H_, 1), 0, "main", 1, closed=True, fill=sky)
        v.c.save()
        v.c.new_path()
        for q in box(X0, Y0, W_, H_, 1):
            v.c.line_to(*v.p(*q))
        v.c.close_path()
        v.c.clip()
        dim = lambda c: tuple(a * (.16 + .84 * sun) for a in c)
        full = 1 - .75 * step(year, 1.2, 1.8) + .75 * step(year, 2.7, 3.3)                    # the tree loses its leaves and gets new ones
        v.path([(X0 + 20, Y0 + 60), (X0 + 17, Y0 + 5), (X0 + 24, Y0 - 24)], 4, dim((.28, .20, .15)), 1, cap=True)
        for s, w in ((-1, 20), (1, 17), (-1, 12), (1, 24)):
            v.path([(X0 + 18, Y0 + 14 - w), (X0 + 18 + s * w, Y0 - 6 - w)], 1.8, dim((.28, .20, .15)), 1, cap=True)
        for k in range(70):
            q = self.chance[3 * k:3 * k + 3]
            if q[2] < full:
                a, r = TAU * q[0], 30 * math.sqrt(q[1])
                v.dot(X0 + 19 + 1.1 * r * math.cos(a) + .8 * math.sin(1.3 * t + k), Y0 - 16 + .9 * r * math.sin(a), 3.4, dim(tuple(c * (.8 + .4 * q[1]) for c in out)), .95)
        snow = step(year, 1.7, 2.1) * (1 - step(year, 2.6, 3.0))
        if snow > 0:
            v.dots([(X0 - 37 + 74 * self.chance[300 + k], Y0 - 48 + 96 * ((self.chance[330 + k] + .16 * t) % 1)) for k in range(30)], 1.0, "text", .8 * snow)
        v.c.restore()
        frame = v.pal.mix(wall, "text", .42)
        v.path(box(X0, Y0, W_, H_, 1), 4, frame, 1, closed=True)
        v.lines([((X0, Y0 - 48), (X0, Y0 + 48)), ((X0 - 37, Y0 - 6), (X0 + 37, Y0 - 6))], 2.6, frame, 1)
        v.path(box(X0, Y0 + 52, W_ + 14, 6, 1), 0, "main", 1, closed=True, fill=frame)
        lean = (f / .72 - .5) * -150                                                          # the light on the floor goes from right to left ... as the sun does
        x0 = -34 + lean
        light = v.pal.mix((1.0, .86, .62), (1.0, .60, .34), warm)
        for s in (-1, 1):
            q = [(x0 + s * 21 - 17, 76), (x0 + s * 21 + 17, 76), (x0 + s * 25 + 20 + .16 * lean, 128), (x0 + s * 25 - 20 + .16 * lean, 128)]
            v.path(q, 0, "main", 1, closed=True, fill=light, fill_a=.42 * sun)
        for s in (-1, 1):                                                                         # the beam in the air
            self.fade(v, [(X0 + s * 18 - 16, Y0 - 44), (X0 + s * 18 + 16, Y0 - 44), (x0 + s * 25 + 20, 128), (x0 + s * 25 - 20, 128)], (X0, Y0), (x0, 128), [(0, light, .20 * sun), (1, light, .03 * sun)])
        for k in range(60):                                                                       # dust in it
            q = self.chance[400 + 4 * k:404 + 4 * k]
            g = (q[0] + .02 * t) % 1
            x, y = X0 + (x0 - X0) * g + 38 * (q[1] - .5) + 4 * math.sin(.5 * t + k), Y0 + (120 - Y0) * g + 5 * math.sin(.4 * t + 2 * k)
            v.dot(x, y, .5 + .6 * q[2], light, .75 * sun * (.5 + .5 * math.sin(.9 * t + 7 * q[3])))
        X, Y = 26.0, 112.0
        hit = sun * math.exp(-((x0 + 6 - X) / 46) ** 2)
        tone = v.pal.mix(v.pal.mix((.46, .30, .18), "background", .42 - .3 * sun), (1.0, .78, .48), .38 * hit)
        dark = v.pal.mix(tone, (0, 0, 0), .5)
        v.path(arc(X + 4 - .10 * lean, Y + 1, 40, q=.16, n=25), 0, "main", 1, closed=True, fill=(0, 0, 0), fill_a=.35)
        leg = lambda a, b, w=4.6: v.path([a, b], w, dark if a[1] < Y - 8 and w < 4.5 else tone, 1, cap=True)
        leg((X - 17, Y - 40), (X - 18, Y - 9), 4.2), leg((X + 23, Y - 40), (X + 25, Y - 9), 4.2)                 # far legs
        v.path([(X - 17, Y - 46), (X - 20, Y - 104)], 4.6, tone, 1, cap=True)
        v.path([(X + 21, Y - 46), (X + 24, Y - 104)], 4.6, tone, 1, cap=True)
        for h in (62, 76, 90, 102):
            v.path([(X - 18 - .05 * (h - 46), Y - h), (X + 2, Y - h - 3), (X + 21 + .05 * (h - 46), Y - h)], 4.0 if h > 70 else 3, v.pal.mix(tone, dark, .25), 1, cap=True)
        v.path([(X - 19, Y - 48), (X + 23, Y - 48), (X + 30, Y - 36), (X - 27, Y - 36)], 1, dark, 1, closed=True, fill=tone)
        v.path([(X - 27, Y - 36), (X + 30, Y - 36), (X + 30, Y - 32), (X - 27, Y - 32)], 0, dark, 1, closed=True, fill=dark)
        leg((X - 24, Y - 33), (X - 26, Y)), leg((X + 27, Y - 33), (X + 29, Y))
        v.path([(X - 25, Y - 14), (X + 28, Y - 14)], 2.6, dark, 1, cap=True)
        shawl = v.pal.mix(v.pal.mix("accent", "main", .15), "background", .35 - .25 * sun + .22 * p)                    # it is still there
        fold = [(X + 4, Y - 107), (X + 27, Y - 107), (X + 29, Y - 82), (X + 27 + 1.2 * math.sin(.8 * t), Y - 58), (X + 14, Y - 62), (X + 5 + math.sin(.8 * t + 1), Y - 55), (X + 6, Y - 80)]
        v.path(fold, .8, v.pal.mix(shawl, (0, 0, 0), .4), 1, closed=True, fill=shawl)
        v.lines([((X + 11 + 6 * k, Y - 106), (X + 10 + 6.5 * k, Y - 62)) for k in range(3)], .8, v.pal.mix(shawl, (0, 0, 0), .35), .7)
        web = step(p, .45, .95)                                                                                                # a web between the legs
        if web > 0:
            c, ray = (X + 1, Y - 23), [(X - 24, Y - 31), (X + 2, Y - 32), (X + 27, Y - 31), (X + 28, Y - 18), (X + 26, Y - 15), (X, Y - 15), (X - 24, Y - 15), (X - 25, Y - 23)]
            v.lines([(c, mid(c, q, min(1, 3 * web))) for q in ray], .5, "text", .55)
            for k in range(1, int(7 * web) + 1):
                v.path([mid(c, q, k / 7.5) for q in ray + ray[:1]], .4, "text", .50)
            v.dot(c[0] + 2, c[1], 1.4, (.05, .04, .04), web)
        v.spark(x0, 100, .55 * sun, 1.1)
        v.tick(p * self.DAYS, X0, Y0, "wood", .28, height=.3, name="a day")

    # ---------------------------------------------------------------- the door
    def draw_door(self, v, t):
        p = self.p
        open_ = step(p, .22, .86) if self.what == "door" else 1 - step(p, .15, .80) ** 1.4
        dark = v.pal.mix("background", (0, 0, 0), .45)
        light = v.pal.mix((1.0, .90, .70), "accent", .12)
        w, h, base = 30.0, 78.0, 34.0                                                       # half the door, its height, its threshold
        turn = 1.32 * open_                                                                   # it opens towards the light
        edge = -w + 2 * w * math.cos(turn)
        gap = (w - edge) / (2 * w)
        far = [(-52, -66), (52, -66), (52, base), (-52, base)]
        near = [(-300, -230), (300, -230), (300, 190), (-300, 190)]
        lit = lambda f: v.pal.mix(dark, light, f)
        glow = .05 + .30 * gap
        for (a, b), f in (((0, 1), .4), ((1, 2), .75), ((3, 0), .75)):                            # ceiling and walls: brighter near the door
            m = mid(far[a], far[b], .5), mid(near[a], near[b], .5)
            self.fade(v, [far[a], far[b], near[b], near[a]], m[0], m[1], [(0, lit(glow * f + .05), 1), (.35, lit(.35 * glow * f + .03), 1), (1, dark, 1)])
        self.fade(v, [far[3], far[2], near[2], near[3]], (0, base), (0, 150), [(0, lit(.7 * glow + .08), 1), (1, lit(.04 + .05 * gap), 1)])
        v.path(far, 0, "main", 1, closed=True, fill=lit(.05 + .10 * gap))
        for k in range(1, 6):                                                                     # boards, and doors on both sides that stay shut
            s = 1 + .55 * k ** 1.5
            y = base + (150 - base) * (1 - 1 / s) * 1.35
            v.path([(-52 * s, y), (52 * s, y)], .8, dark, .5)
        for side in (-1, 1):
            for k in range(2):
                f0, f1 = (.10, .22) if k == 0 else (.36, .62)
                top0, top1 = mid((side * 52, -48), (side * 300, -165), f0), mid((side * 52, -48), (side * 300, -165), f1)
                low0, low1 = mid((side * 52, base), (side * 300, 190), f0), mid((side * 52, base), (side * 300, 190), f1)
                v.path([top0, top1, low1, low0], 1, lit(.10 + .15 * gap * (1 - k * .5)), 1, closed=True, fill=lit(.045 + .05 * gap))
        reach = 150 - base
        if gap > .002:                                                                               # the light on the floor
            a0, a1 = edge, w
            self.fade(v, [(a0, base), (a1, base), (a1 * 3.6 + 40 * gap, base + reach), (a0 * 3.6 - 10 * gap, base + reach)], (0, base), (0, base + reach), [(0, light, .85), (.5, light, .38), (1, light, .12)])
        v.path([(-w, base - h), (w, base - h), (w, base), (-w, base)], 0, "main", 1, closed=True, fill=light)               # what is behind it
        v.glow(0, base - h / 2, 40 + 130 * gap, .85 * gap, "light")
        tall = 1 + .10 * math.sin(turn)
        leaf = [(-w, base - h), (edge, base - h * tall), (edge, base + 3 * math.sin(turn)), (-w, base)]
        wood = v.pal.mix(v.pal.mix((.40, .26, .16), "main", .18), (0, 0, 0), .55 - .10 * gap)
        v.path(leaf, 1, v.pal.mix(wood, (0, 0, 0), .4), 1, closed=True, fill=wood)
        for y0, y1 in ((.08, .46), (.54, .92)):
            q = [mid(mid(leaf[0], leaf[3], y0), mid(leaf[1], leaf[2], y0), x) for x in (.16, .84)] + [mid(mid(leaf[0], leaf[3], y1), mid(leaf[1], leaf[2], y1), x) for x in (.84, .16)]
            v.path(q, 1.1, v.pal.mix(wood, light, .16), .9, closed=True)
        v.dot(*mid(mid(leaf[0], leaf[3], .52), mid(leaf[1], leaf[2], .52), .90), 1.8, v.pal.mix((.85, .66, .32), "text", .2), 1)
        seam = 1 - step(gap, .0, .05)                                                               # a line of light around it
        v.path([(w + .4, base - h), (w + .4, base), (-w, base + .4)], 1.4, light, .30 + .65 * seam * (.8 + .2 * math.sin(2 * t)))
        v.path([(-w - 3, base), (-w - 3, base - h - 3), (w + 3, base - h - 3), (w + 3, base)], 4, lit(.18 + .25 * gap), 1)
        for k in range(50):                                                                           # dust in the light
            q = self.chance[4 * k:4 * k + 4]
            f = (q[0] + .03 * t) % 1
            x = mid((edge, 0), (w, 0), q[1])[0] * (1 + 2.4 * f)
            v.dot(x, base - 50 * q[2] + 90 * f, .5 + 1.2 * f * q[3], light, .75 * gap * math.sin(math.pi * f))
        v.spark(0, base - .45 * h, .30 + .7 * gap, .8 + 1.6 * gap)
        v.tick(math.floor(6 * open_) + step((6 * open_) % 1, .0, .3) if self.what == "door" else 0, -w, base - h / 2, "wood", .22, height=.2, name="hinge")
        if self.what == "shut":
            v.tick(float(p >= .795), 0, base - 30, "drum", 1, height=.1, name="shut")

    # ---------------------------------------------------------------- the candle
    def lights(self):
        """The candles: x, y, how large, when each is lit and by whom (its number)"""
        if not hasattr(self, "row"):
            some = [(0.0, 96.0, 1.0, -1.0, -1)]
            places = [(-44, 90), (46, 92), (-86, 82), (88, 84), (-24, 68), (24, 70), (-124, 72), (126, 74), (-66, 60), (66, 61), (0, 52), (-104, 50), (104, 51), (-42, 42), (42, 42), (-146, 48), (148, 50), (-76, 34), (76, 34), (0, 30)]
            for k, (x, y) in enumerate(places):
                by = min(range(len(some)), key=lambda j: (some[j][0] - x) ** 2 + 3 * (some[j][1] - y) ** 2 + (900 if some[j][3] > .2 + .034 * k else 0))
                some.append((x, y, .36 + .56 * (y - 30) / 66, max(.20 + .033 * k, some[by][3] + .05), by))
            self.row = some
        return self.row

    def flame(self, v, x, y, z, t, k, a=1.0):
        lean = 2.6 * flicker(.55 * t, k)
        high = 21 * z * (1 + .10 * flicker(.8 * t, k + 9)) * max(.05, a)
        v.glow(x, y - .5 * high, 46 * z ** .6, .62 * a)
        for w, h, col, b in ((5.0, 1.0, (1.0, .56, .16), .85), (3.4, .80, (1.0, .82, .42), .95), (1.8, .50, (1.0, .97, .86), 1)):
            q = [(x + s * w * z * math.sin(math.pi * f) ** .8 * (1 - .55 * f) + lean * z * f * f, y - h * high * f) for s, fs in ((-1, np.linspace(0, 1, 13)), (1, np.linspace(1, 0, 13))) for f in fs]
            v.path(q, 0, "main", 1, closed=True, fill=col, fill_a=b * min(1, 2 * a))

    def draw_candle(self, v, t):
        p, some = self.p, self.lights()
        lit = [0.0 if p < when else step(p, when, when + .03) for _, _, _, when, _ in some]
        out = 1 - step(p, .80, .84)                                                            # the first one goes out
        lit[0] *= out
        bright = min(1.0, sum(lit) / 13)
        table = v.pal.mix(v.pal.mix("background", (.34, .20, .12), .45), (.95, .60, .30), .05 + .14 * bright)
        self.back(v, v.pal.mix("background", (.55, .30, .14), .02 + .16 * bright), table, 18)
        v.glow(0, 30, 230, .10 + .55 * bright)
        for k in sorted(range(len(some)), key=lambda k: some[k][1]):
            x, y, z, when, by = some[k]
            left = 1 - .84 * step(p, 0, .82) if k == 0 else 1 - .30 * max(0, p - when)
            tall, w = (66 if k == 0 else 44 + 16 * self.chance[k]) * z * left, 8.5 * z
            top = y - tall
            wax = v.pal.mix((.93, .87, .76), "background", .58 - .50 * max(lit[k], .55 * bright))
            shade = v.pal.mix(wax, (.35, .18, .08), .45)
            v.path(arc(x, y + 1, 2.3 * w, q=.32, n=21), 0, "main", 1, closed=True, fill="light" if lit[k] > .5 else (0, 0, 0), fill_a=.10 if lit[k] > .5 else .25)
            v.path(arc(x, y, 1.6 * w, q=.34, n=21), 0, "main", 1, closed=True, fill=v.pal.mix((.60, .45, .24), "background", .5 - .3 * bright))
            self.fade(v, [(x - w, top), (x + w, top), (x + w, y), (x - w, y)], (x - w, 0), (x + w, 0), [(0, shade, 1), (.35, wax, 1), (.65, wax, 1), (1, shade, 1)])
            v.path(arc(x, y, w, 0, math.pi, .30, 13), 0, "main", 1, closed=True, fill=shade)
            v.path(arc(x, top, w, q=.30, n=21), .5, shade, 1, closed=True, fill=v.pal.mix(wax, (1.0, .80, .46), .6 * lit[k]))
            for j in range(3 if z > .5 else 2):                                                            # what ran down
                q = self.chance[40 + 5 * k + j]
                a = x + w * (-.8 + 1.6 * q)
                long = min(tall * .8, (8 + 26 * self.chance[200 + 5 * k + j]) * z * step(p, max(0, when), 1.0))
                v.path([(a, top + 1), (a, top + 1 + long)], 2.2 * z, wax, 1, cap=True)
                v.dot(a, top + 1 + long, 1.5 * z, wax, 1)
            v.path([(x, top + .5), (x + .6, top - 5 * z)], 1.2 * z, (.12, .08, .06), 1, cap=True)
            if lit[k] > 0:
                self.flame(v, x + .3, top - 3.5 * z, z, t, k, lit[k])
            if k == 0 and p > .80:                                                                          # its smoke
                f = (p - .80) * self.seconds
                q = [(x + (2 + .16 * s) * math.sin(.09 * s - 1.5 * t), top - 5 - s) for s in np.linspace(0, min(70, 40 * f), 24)]
                v.path(q, 1.7, "silver", .50 * max(0, 1 - f / 4.5) + .06, cap=True)
            if k and 0 < p - when + .05 < .06:                                                                 # the light goes from one to the other
                b = some[by]
                f = step(p, when - .05, when)
                q = mid((b[0], b[1] - 60 * b[2]), (x, top - 6 * z), f)
                v.spark(q[0], q[1] - 16 * math.sin(math.pi * f), .95, .8, "light")
        v.tick(sum(p >= when for _, _, _, when, _ in some[1:]), 0, 0, "marimba", .55, height=.25 + .65 * min(1, sum(lit) / 18), name="lit")

    # ---------------------------------------------------------------- the cage
    def bird(self, v, x, y, z, face, wing, t, a=1.0):
        """wing: None, or how high the wings are (-1 .. 1)"""
        to = lambda q: [(x + face * z * b, y + z * c) for b, c in q]
        own, dark = v.pal.mix("accent", (1.0, .86, .45), .35), v.pal.mix("accent", (.25, .12, .05), .55)
        if wing is not None:
            v.path(to([(-1, -4), (-10, -5 - 18 * wing), (-19, -4 - 22 * wing), (-10, 0)]), .5, dark, a, closed=True, fill=dark, fill_a=.9 * a)
        v.path(to([(-7, 1), (-22, 5), (-20, 8), (-5, 5)]), .5, dark, a, closed=True, fill=dark, fill_a=a)                      # tail
        v.path(to(arc(0, 0, 9.5, q=.72, n=25)), 0, own, a, closed=True, fill=own, fill_a=a)
        v.path(to(arc(7.5, -6.5, 5.4, n=21)), 0, own, a, closed=True, fill=own, fill_a=a)
        v.path(to([(2, -4), (12, -3), (8, 3), (0, 4)]), 0, own, a, closed=True, fill=own, fill_a=a)
        v.path(to([(12.2, -7.6), (17, -5.8), (12.2, -4.6)]), 0, own, a, closed=True, fill=(.95, .62, .20), fill_a=a)
        v.dot(*to([(9.2, -7.6)])[0], 1.0 * z, (.06, .05, .05), a)
        if wing is None:
            v.path(to([(-8, -1), (3, -4), (5, 1), (-6, 4)]), .5, dark, a, closed=True, fill=dark, fill_a=.85 * a)
            v.lines([(to([(q, 6)])[0], to([(q + .5, 11)])[0]) for q in (-1, 2.5)], 1.0, dark, a)
        else:
            v.path(to([(2, -4), (-7, -6 - 22 * wing), (-17, -6 - 27 * wing), (-8, 1)]), .5, dark, a, closed=True, fill=v.pal.mix(own, dark, .35), fill_a=a)

    def draw_cage(self, v, t):
        p, away = self.p, .58
        since = (p - away) * self.seconds
        self.back(v, v.pal.mix("background", "field", .7), v.pal.mix("background", "steel", .32), 108)
        X0, Y0 = 104.0, -40.0                                                                          # the open window
        sky = v.pal.mix((.55, .76, .95), "light", .4)
        self.fade(v, box(X0, Y0, 84, 132, 2), (0, Y0 - 66), (0, Y0 + 66), [(0, v.pal.mix(sky, "main", .3), 1), (1, v.pal.mix(sky, (1, .86, .70), .6), 1)])
        for k in range(3):
            x = X0 - 60 + (22 * k + 2.0 * t + 40 * k) % 120
            if abs(x - X0) < 26:
                v.path(arc(x, Y0 - 34 + 20 * k, 13, q=.38, n=19), 0, "main", 1, closed=True, fill=(1, 1, 1), fill_a=.55)
        frame = v.pal.mix("steel", "text", .45)
        v.path(box(X0, Y0, 84, 132, 2), 5, frame, 1, closed=True)
        v.path([(X0 - 42, Y0 - 66), (X0 - 68, Y0 - 76), (X0 - 68, Y0 + 76), (X0 - 42, Y0 + 66)], 3, frame, 1, closed=True, fill=sky, fill_a=.14)
        v.glow(X0, Y0, 150, .32, "light")
        self.fade(v, [(X0 - 40, 108), (X0 + 40, 108), (X0 + 10, 150), (X0 - 110, 150)], (0, 108), (0, 150), [(0, sky, .28), (1, sky, .05)])
        X, top, w, h = -58.0, -72.0, 44.0, 104.0
        swing = .025 * math.sin(1.1 * t) + (.16 * math.exp(-since / 2.6) * math.sin(3.0 * since) if since > 0 else 0)
        hang = (X, -150.0)
        to = lambda q: put([(a - hang[0], b - hang[1]) for a, b in q], *hang, swing)
        metal, low = v.pal.mix((.80, .66, .38), "accent", .1), top + h
        far = v.pal.mix(metal, "background", .55)
        v.path(to([(X, -150), (X, top - 34)]), 1.4, metal, 1)
        v.path(to(arc(X, top - 38, 4.5, n=17)), 1.6, metal, 1, closed=True)
        dome = lambda f: [(X + w * f * math.cos(b), top - 32 * math.sin(b)) for b in np.linspace(0, TAU / 4, 9)][::-1]
        for f in (-.75, -.35, .05, .45, .82):                                                              # the bars behind
            v.path(to(dome(f) + [(X + w * f, low)]), 1.0, far, 1)
        v.path(to([(X - w * .55, low - 40), (X + w * .55, low - 40)]), 2.4, (.50, .36, .22), 1, cap=True)          # the perch
        gate = step(p, .14, .26)                                                                                # its door opens by itself
        g0, g1, gt = X + .28 * w, X + .92 * w, low - 62
        sit, sill = (X - 6, low - 52), ((g0 + g1) / 2 + 4, low - 16)
        if since <= 0:
            hop = step(p, .40, .435)
            q = mid(sit, sill, hop)
            y = q[1] - 14 * math.sin(math.pi * hop)
            look = -1 if p < .30 and math.sin(1.1 * t) > 0 or .47 < p < .52 else 1                                     # it looks around, and back once more
            b = to([(q[0], y + .6 * abs(math.sin(5 * t)) * (p < .4))])[0]
            self.bird(v, *b, 1.0, look, .5 * math.sin(20 * t) if 0 < hop < 1 else None, t)
        v.path(to(arc(X, low, w, 0, TAU, .20, 33)), 1.6, metal, 1, closed=True, fill=v.pal.mix(metal, (0, 0, 0), .55))
        if since <= 0 and p > .43:                                                                                           # (it sits before the floor)
            self.bird(v, *to([sill])[0], 1.0, -1 if .47 < p < .52 else 1, None, t)
        for f in (-1, -.62, -.24, .10, 1):
            v.path(to(dome(f) + [(X + w * f, low)]), 1.7, metal, 1)
        v.path(to(dome(.60) + [(X + .60 * w, gt)]), 1.7, metal, 1)
        v.path(to([(g0, low), (g0, gt), (g1, gt), (g1, low)]), 1.8, metal, 1)
        for y in (top, top + .33 * h):
            v.path(to(arc(X, y, w, 0, math.pi, .16, 21)), 1.5, metal, 1)
        turn = 1.0 - 1.75 * gate                                                                                                    # the door on its hinge
        q = lambda f, y: (g0 + (g1 - g0) * f * turn, y + 7 * gate * f)
        v.path(to([q(0, gt), q(1, gt), q(1, low - 1), q(0, low - 1)]), 1.6, metal, 1, closed=True)
        v.lines([tuple(to([q(f, gt), q(f, low - 1)])) for f in (.33, .66)], 1.3, metal, 1)
        if since > 0:
            f = min(1.0, since / 3.4)
            x = sill[0] + (X0 + 8 - sill[0]) * f ** 1.25
            y = sill[1] - 88 * math.sin(.5 * math.pi * f) + 10 * math.sin(3 * math.pi * f) * (1 - f)
            if f < 1:
                self.bird(v, x, y, 1 - .72 * f, 1, math.sin(17 * since), t)
            v.spark(x, y, .55 * (1 - f) + .15, 1.2)
            fx, fy = X + 8 + 12 * math.sin(1.7 * since), low - 30 + min(since * 13, 150 - low + 12)                                           # one feather stays
            v.path(put([(-6, 0), (0, -2), (7, 0), (0, 1.6)], fx, min(fy, 118), .5 * math.sin(1.7 * since)), .4, "accent", .9, closed=True, fill=v.pal.mix("accent", "text", .5))
        else:
            v.spark(g1 + 4, gt + 20, .6 * gate, 1.0)
        v.tick(gate > .5, g0, low, "bell", .4, height=.4, name="latch")
        v.tick(4.0 * t if since <= 0 and .40 < p < .435 else 0, X, low, "wood", .3, height=.7, name="hop")

    # ---------------------------------------------------------------- the bowl
    def draw_bowl(self, v, t):
        p, floor = self.p, 78.0
        drop, broken, whole = .10, .20, .72                                                           # it falls; it lies there; it is mended
        self.back(v, v.pal.mix("background", "field", .6), v.pal.mix(v.pal.mix("background", (.40, .26, .17), .55), "light", .04), floor - 14)
        v.glow(0, 0, 190, .22 + .25 * step(p, whole, .9))
        w, h = 156.0, 84.0
        curve = lambda s: (w / 2 * math.sin(s), -h / 2 + h * math.cos(s) ** .72)
        side = [curve(s) for s in np.linspace(TAU / 4, .19, 24)]
        shape = [(-a, b) for a, b in side] + [(-15, h / 2 + 5), (15, h / 2 + 5)] + side[::-1]                         # its outline, the middle at (0, 0)
        fall = min(1.0, p / drop)
        Y = floor - h / 2 - 5
        y0 = Y - 165 * (1 - fall * fall)
        glaze = v.pal.mix(v.pal.mix("main", (.62, .74, .76), .45), "background", .12)
        gold = v.pal.mix((1.0, .78, .30), "accent", .15)
        some = shards(3 + self.seed % 5, w + 4, h + 14, 18, 26)
        back = step(p, .34, whole)
        d = max(0.0, (p - drop) * self.seconds)
        v.path(arc(0, floor + 3, 88, q=.10, n=33), 0, "main", 1, closed=True, fill=(0, 0, 0), fill_a=.34 * (fall ** 3) * (.5 + .5 * back if p > drop else 1))
        c = v.c

        def paint():
            c.new_path()                                                                                    # nothing of the paint is beyond the clay
            for a in shape:
                c.line_to(*v.p(*a))
            c.close_path()
            c.new_sub_path()
            for a in arc(0, -h / 2, w / 2 + 1, q=.13, n=41)[::-1]:                                           # (the same way round: the two are one area)
                c.line_to(*v.p(*a))
            c.close_path()
            c.clip()
            self.fade(v, shape, (-w / 2, 0), (w / 2, 0), [(0, v.pal.mix(glaze, (0, 0, 0), .35), 1), (.30, v.pal.mix(glaze, "text", .28), 1), (.62, glaze, 1), (1, v.pal.mix(glaze, (0, 0, 0), .5), 1)])
            for k in range(5):                                                                             # a painted wave
                v.path([(x, -8 + 6 * k + 3.5 * math.sin(.11 * x + .8 * k)) for x in np.linspace(-w / 2, w / 2, 60)], 1.1, v.pal.mix(glaze, "text", .55), .55)
            v.path(arc(0, -h / 2, w / 2, q=.13, n=41), 1.4, v.pal.mix(glaze, "text", .5), 1, closed=True, fill=v.pal.mix(glaze, (0, 0, 0), .55))
        seams = []
        for k, (cell, m, far, q) in enumerate(some):
            turn, dx, dy = 0.0, 0.0, y0
            if p >= drop:
                order = .55 * q[3] + .45 * min(1, far / 110)                                                       # one after another they come back
                home = step(back, .85 * order, .85 * order + .15)
                fly = min(1.0, d / (.35 + .25 * q[0]))
                lx, ly = m[0] * 1.75 + 40 * (q[1] - .5), floor + 10 + 40 * q[2]
                x = m[0] + (lx - m[0]) * fly
                y = Y + m[1] + (ly - Y - m[1]) * fly * fly - 46 * q[4] * math.sin(math.pi * fly)
                turn = 3.0 * (q[5] - .5) * fly
                ex, ey = mid((x, y), (m[0], Y + m[1]), home)
                ey -= 26 * math.sin(math.pi * home)
                turn *= 1 - home
                dx, dy = ex - m[0], ey - m[1]
                if home > .98:
                    seams.append(k)
            old = v.ox, v.oy
            c.save()
            v.ox, v.oy = v.p(dx + m[0], dy + m[1])
            ox, oy = v.ox, v.oy
            c.translate(ox, oy), c.rotate(turn), c.translate(-ox, -oy)
            v.ox, v.oy = v.ox - m[0] * v.z + v.cx * v.z, v.oy - m[1] * v.z + v.cy * v.z
            c.new_path()
            for a in cell if p >= drop else [(-w, -h), (w, -h), (w, h), (-w, h)]:
                c.line_to(*v.p(*a))
            c.close_path()
            c.clip()
            paint()
            c.restore()
            v.ox, v.oy = old
            if p < drop:
                break
        if p > broken and seams:                                                                             # gold in the cracks
            shine = .75 + .25 * math.sin(1.4 * t)
            c.save()
            c.new_path()
            for a in shape:
                c.line_to(*v.p(a[0], a[1] + Y))
            c.close_path()
            c.clip()
            for k in seams:
                cell = [(a, b + Y) for a, b in some[k][0]]
                v.path(cell, 4.6, gold, .22 * shine, closed=True)
                v.path(cell, 1.9, gold, 1, closed=True)
                v.path(cell, .6, "text", .55 * shine, closed=True)
            c.restore()
            for k in seams[::3]:
                m = some[k][1]
                if abs(m[0]) < w / 2 - 12 and -h / 2 + 12 < m[1] < h / 2 - 8 and abs(m[0]) < 70 * math.sqrt(max(0, 1 - (m[1] / h + .5) ** 2)):
                    v.glow(m[0], m[1] + Y, 12, .30 * shine)
        done = step(p, whole + .02, whole + .10)
        if done > 0:
            f = (.12 * t) % 1
            v.spark(-w / 2 + 22 + (w - 44) * f, Y - 22 + 40 * math.sin(math.pi * f), done * .8, 1.3, "light")
            v.glow(0, Y, 130, .40 * done)
        if 0 < d < .5:
            v.spark(18, floor, 1 - d / .5, 2.2, "text")
        v.tick(float(p >= drop), 0, floor, "stone", 1, height=.8, name="it breaks")
        v.tick(len(seams), 0, Y, "marimba", .55, height=.2 + .75 * len(seams) / len(some), name="mended")
        v.tick(float(p >= whole + .03), 0, Y, "bell", .6, height=.6, name="whole")

    # ---------------------------------------------------------------- the stairs
    def draw_stairs(self, v, t):
        some, _ = staircase()
        v.path([(-190, -150), (190, -150), (190, 150), (-190, 150)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "field", .5))
        v.glow(0, -10, 200, .30)
        n = len(some)
        mx, my = np.mean([(x, y) for x, y, _ in some], axis=0)
        cx, cy = -mx, -my - 34
        at = lambda x, y: (x + cx, y + cy)
        A, B = (TREAD * ALONG[0], TREAD * ALONG[1]), (TREAD * ACROSS[0], TREAD * ACROSS[1])
        stone = v.pal.mix(v.pal.mix("main", (.75, .73, .70), .5), "background", .10)
        walk = 1.7 * t                                                                                            # steps
        deep = 74.0
        for k in sorted(range(n), key=lambda k: some[k][1]):
            x, y, _ = some[k]
            q = [at(x, y), at(x + A[0], y + A[1]), at(x + A[0] + B[0], y + A[1] + B[1]), at(x + B[0], y + B[1])]
            near = max(0.0, 1 - abs((walk - k + n / 2) % n - n / 2) / 2.2)
            low = lambda a: (a[0], a[1] + deep)
            v.path([q[3], q[2], low(q[2]), low(q[3])], .6, v.pal.mix(stone, (0, 0, 0), .65), 1, closed=True, fill=v.pal.mix(stone, (0, 0, 0), .38))
            v.path([q[2], q[1], low(q[1]), low(q[2])], .6, v.pal.mix(stone, (0, 0, 0), .65), 1, closed=True, fill=v.pal.mix(stone, (0, 0, 0), .58))
            v.path(q, .7, v.pal.mix(stone, (0, 0, 0), .5), 1, closed=True, fill=v.pal.mix(v.pal.mix(stone, "text", .22), "accent", .55 * near))
        k = int(walk)
        f = step(walk - k, 0, .75)
        mid_ = lambda k: at(some[k % n][0] + (A[0] + B[0]) / 2, some[k % n][1] + (A[1] + B[1]) / 2)
        a, b = mid_(k), mid_(k + 1)
        x, y = mid(a, b, f)
        hop = 9 * math.sin(math.pi * f)
        v.path(arc(x, y, 5, q=.5, n=17), 0, "main", 1, closed=True, fill=(0, 0, 0), fill_a=.35)
        for j in range(1, 7):                                                                                        # where it was
            v.glow(*mid_(k - j), 11, .30 * (1 - j / 7))
        v.dot(x, y - 6 - hop, 4.6, "accent", 1)
        v.spark(x, y - 6 - hop, 1, 1.5)
        v.tick(walk + .25, x, y, "marimba", .8, height=(k % n) / n, name="step")


def test():
    import colors
    import stage
    some, end = staircase()
    assert len(some) == sum(WAY) and math.hypot(*end) < 1e-9 and RISE > 3, "the staircase closes on the picture"
    q = Room({"what": "candle"}, Rng(3))
    row = q.lights()
    assert all(row[by][3] < when and by < k for k, (_, _, _, when, by) in enumerate(row) if k), "each is lit by one that burns"
    assert max(k[3] for k in row) < .97 and not Room.wrong({"what": "bowl"}) and Room.wrong({"what": "sofa"})
    pal = stage.Palette(colors.scheme("deep-water"))
    for what in Room.WHATS:
        q = Room({"what": what}, Rng(3))
        for t in np.linspace(0, 1.4 * q.seconds, 40):
            s = cairo.ImageSurface(cairo.FORMAT_RGB24, 240, 200)
            v = stage.View(cairo.Context(s), pal, 120, 100, 0, 0, .6, 1)
            q.draw(v, float(t), min(1, t / q.seconds))
            assert (v.ox, v.oy) == (120, 100) and np.frombuffer(s.get_data(), np.uint8).reshape(200, -1, 4)[..., :3].std() > 3, (what, t)
    from performers import indoors
    paper = stage.Palette(colors.scheme(dict(background="FBF3E4", main="B8772E", accent="2F6F8F")))
    assert indoors(pal) is pal and indoors(paper).dark and indoors(paper) is indoors(paper) and sum(indoors(paper)["text"]) > 2, "light is light in a film on paper"
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 240, 200)
    v = stage.View(cairo.Context(s), paper, 120, 100, 0, 0, .6, 1)
    q.draw(v, 3.0, .2)
    assert v.pal is paper
    print("rooms all right")


if __name__ == "__main__":
    test()
