"""Two pictures about worth.

"coconut": a problem that does not give in. A knife, a hammer, a car, a steam roller and a hydraulic press try to break a coconut; each of them breaks, and stands steaming in the
background from then on. The coconut blinks. Every tool is drawn in its own coordinates, with the coconut at (0, FLOOR - R), as a function of the time since it met it; the broken
ones are the same drawings later, farther away.

"honor": pedestal (a worn thing that everybody walks past is raised, and they look up to it), medals (a race that is decided at the line; bronze, silver and gold)

  python3 -c "import pictures, trials; trials.test()"
"""
import copy
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import body, window
from rng import Rng
from stage import step
from work import Gesture, mid, put

FLOOR, R, FALL = 104.0, 21.0, 330.0                          # where the ground is; of the coconut; units/s^2
TAU = 2 * math.pi


def flung(d, x, y, vx, vy, turn, floor=FLOOR - 3, rest=0.0):
    """Something thrown at d = 0 that comes to lie on the ground -> x, y, angle"""
    if d <= 0:
        return x, y, 0.0
    land = (-vy + math.sqrt(vy * vy + 2 * FALL * max(0.0, floor - y))) / FALL
    if d < land:
        return x + vx * d, y + vy * d + FALL * d * d / 2, turn * d
    more = min(1.0, (d - land) / .35)                                    # it slides a little and falls flat
    end = turn * land
    flat = math.pi * round((end - rest) / math.pi) + rest
    return x + vx * land + .10 * vx * more * (2 - more), floor - 9 * math.sin(math.pi * more) * (1 - more), end + (flat - end) * more


class Coconut(Gesture):
    """A coconut that nothing can break: knife, hammer, car, steam roller and hydraulic press all break on it and stand there steaming, and it only blinks (everything, or one of the tools: knife, hammer, car, roller, press)"""
    about = "a stubborn problem, brute force does not help, resilience, a hard nut, robustness, trying everything; comic and light. Not where somebody is hurt"
    options = dict(what="everything")
    TOOLS = ["knife", "hammer", "car", "roller", "press"]
    WHATS = ["everything"] + TOOLS
    PLACES = ((128, 68, .36), (-112, 70, .36), (56, 42, .40), (-176, 46, .36), (0, 60, .62))      # where a broken one stands: x, y, how large
    HIT = .46                                                            # the part of its turn when it meets the coconut
    seconds = 26.0

    def turns(self):
        """-> the tools and the seconds that each one has"""
        tools = self.TOOLS if self.what == "everything" else [self.what]
        return tools, self.seconds / (len(tools) + (.75 if len(tools) > 1 else .0))

    def draw(self, v, t, u):
        t = max(0.0, t)
        self.p = min(1.0, t / self.seconds)
        with window(v):
            self.see(v, t)

    def see(self, v, t):
        tools, lap = self.turns()
        v.path([(-186, -146), (186, -146), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", .13))
        v.glow(0, 20, 200, .22)
        v.path([(-186, 38), (186, 38), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "steel", .32))
        v.path([(-186, 38), (186, 38)], 1, "steel", .7)
        now = min(len(tools) - 1, int(t / lap))
        hit = [lap * (k + self.HIT) for k in range(len(tools))]
        single = len(tools) == 1
        front = None
        for k in sorted(range(now + 1), key=lambda k: self.PLACES[self.TOOLS.index(tools[k])][1]):
            d = t - hit[k]
            back = 0.0 if single else step((t - lap * k) / lap, .80, .99)
            if back < 1 and k == now:
                front = (k, d, back)
                continue
            self.tool(v, tools[k], d, t, back)
        since = min([abs(t - h) for h in hit])
        last = max([t - h for h in hit if t >= h], default=9.0)
        behind = front and front[2] > .5
        if behind:
            self.tool(v, tools[front[0]], front[1], t, front[2])
        if not single:
            v.glow(0, FLOOR - R, 95, .8 * step(t - lap * len(tools), .2, 1.2))
        self.coconut(v, t, since, last)
        if front and not behind:
            self.tool(v, tools[front[0]], front[1], t, front[2])
        if last < .5:                                                    # the blow
            a = 1 - last / .5
            for k in range(11):
                w = math.pi * (1.02 + .96 * k / 10)
                q = R + 7 + 34 * (1 - a * a)
                v.path([(q * math.cos(w), FLOOR - R + q * math.sin(w)), ((q + 13 * a) * math.cos(w), FLOOR - R + (q + 13 * a) * math.sin(w))], 2, "text", a, cap=True)
            v.spark(0, FLOOR - 2 * R, a, 2.2)
        v.tick(sum(t >= h for h in hit), 0, FLOOR - 2 * R, "stone", 1, height=.8 - .1 * now, name="hit")
        if not single and t > lap * len(tools):                           # still all right
            f = t - lap * len(tools)
            v.spark(-R * .45, FLOOR - 1.55 * R, max(0.0, math.sin(math.pi * min(1, max(0, f - .5) / .9))), 1.5, "text")
            v.tick(step(f, .7, .8), 0, 0, "xylophone", 1, height=.95, name="well")

    def tool(self, v, name, d, t, back):
        """The tool in its own coordinates; while back goes from 0 to 1 it goes to its place in the background"""
        x, y, z = self.PLACES[self.TOOLS.index(name)]
        z = 1 + (z - 1) * back
        w = copy.copy(v)
        w.ox, w.oy = v.p(x * back, FLOOR + (y - FLOOR) * back)
        w.cx, w.cy, w.z = 0, FLOOR, v.z * z
        w.thick = v.thick
        getattr(self, "tool_" + name)(w, d, t)

    def coconut(self, v, t, since, last):
        x, y = 0.0, FLOOR - R
        v.path(arc(x, FLOOR + 1, 1.25 * R, q=.2, n=25), 0, "text", 1, closed=True, fill=(0, 0, 0), fill_a=.35)
        brown = np.array((.46, .29, .16))
        tone = lambda f: tuple(np.clip(brown * f, 0, 1))
        for k in range(70):                                              # its hair
            w = TAU * k / 70 + .3 * self.chance[k]
            r = R * (1.0 + .13 * self.chance[70 + k])
            v.path([(x + .9 * R * math.cos(w), y + .9 * R * math.sin(w)), (x + r * math.cos(w + .12), y + r * math.sin(w + .12))], .8, tone(.75 + .8 * self.chance[140 + k]), 1, cap=True)
        v.path(arc(x, y, R, n=49), 0, "main", 1, closed=True, fill=tone(1.0))
        v.path(arc(x - .18 * R, y - .22 * R, .72 * R, n=33), 0, "main", 1, closed=True, fill=tone(1.35), fill_a=.55)
        for k in range(46):
            w, q = TAU * self.chance[210 + k], .92 * math.sqrt(self.chance[260 + k]) * R
            a, b = x + q * math.cos(w), y + q * math.sin(w)
            n = 2.5 + 4 * self.chance[310 + k]
            v.path([(a, b), (a + n * .35, b + n)], .6, tone(.6 if k % 2 else 1.75), .55, cap=True)
        # three pores, as every coconut has: a face
        shut = max(step(.26 - since, 0, .14), max(0, 1 - abs(last - 1.05) / .10), max(0, 1 - abs(last - 1.42) / .10))
        for s in (-1, 1):
            ex, ey = x + .34 * s * R, y - .10 * R
            v.path(arc(ex, ey, .15 * R, q=max(.14, 1.15 * (1 - shut)), n=17), 0, "text", 1, closed=True, fill=(.10, .05, .03))
            if shut < .4:
                v.dot(ex - .04 * R, ey - .06 * R, .045 * R, (1, 1, 1), .9)
        v.path(arc(x, y + .34 * R, .10 * R, n=17), 0, "text", 1, closed=True, fill=(.10, .05, .03))

    # ---------------------------------------------------------------- what breaks
    def steam(self, v, x, y, d, t, k=0, much=1.0, way=0.0):
        """From (x, y) up, or to the side at first; it begins at d = 0"""
        if d <= 0:
            return
        n, life = 13, 1.9
        for i in range(n):
            f = (d / life + self.chance[(400 + 17 * k + i) % 900] * .5 + i / n) % 1
            if d < f * life:
                continue
            side = way * 46 * (1 - math.exp(-3 * f)) + 9 * f * math.sin(1.7 * t + 2.1 * i + k) + 12 * f * (self.chance[(500 + 13 * k + i) % 900] - .5)
            v.dot(x + side * much, y - (12 + 74 * f) * f ** .8 * much, (3 + 13 * f) * much, v.pal.mix("text", "background", .25), .30 * (1 - f) * min(1, 9 * f))

    def metal(self, v, f):
        return v.pal.mix("silver", (.16, .19, .25), f)

    def shake(self, d):
        return 2.4 * math.sin(70 * d) * math.exp(-6 * d) if d > 0 else 0.0

    def bits(self, v, d, x, y, n, k, tones, fast=150, size=3.0):
        """Splinters, screws and other small parts"""
        for i in range(n):
            c = [self.chance[(37 * k + 5 * i + j) % 900] for j in range(4)]
            w = -math.pi * (.08 + .84 * c[0])
            q = flung(d, x, y, fast * (.4 + .8 * c[1]) * math.cos(w), fast * (.4 + .8 * c[1]) * math.sin(w), 14 * (c[2] - .5), FLOOR + 14 * c[3])
            if d > 0:
                s = size * (.6 + .8 * c[2])
                v.path(put([(-s, -.4 * s), (s, -.5 * s), (.8 * s, .5 * s), (-.7 * s, .4 * s)], *q), 0, "text", 1, closed=True, fill=v.pal.color(tones[i % len(tones)]))

    def tool_knife(self, v, d, t):
        top = FLOOR - 2 * R
        lift = 128 * step(-d, 0, .30) + 8 * math.sin(9 * t) * step(-d, .3, .5)
        blade, dark, wood = self.metal(v, .10), self.metal(v, .5), (.35, .20, .12)
        left = [(-74, -2), (-66, -14), (-40, -22), (-3, -24), (2, -16), (-4, -9), (1, 0), (-40, 0)]
        right = [(-3, -24), (52, -25), (52, 0), (1, 0), (-4, -9), (2, -16)]
        handle = [(50, -26), (98, -24), (104, -18), (100, -10), (52, -11)]
        one = flung(d, 0, top - lift, -92, -190, -9.0, rest=.0)
        two = flung(d, 0, top - lift, 66, -120, 5.0, rest=.0)
        v.path(put(left, *one), 1, dark, 1, closed=True, fill=blade)
        v.path(put([(-66, -4), (-40, -3), (-1, -3)], *one), 1, "text", .7)
        v.path(put(right, *two), 1, dark, 1, closed=True, fill=blade)
        v.path(put(handle, *two), 1, dark, 1, closed=True, fill=wood)
        for x in (62, 76, 90):
            v.dot(*put([(x, -18)], *two)[0], 1.6, blade, 1)
        self.bits(v, d, 0, top, 9, 1, [blade, dark], 170, 2.4)
        self.steam(v, one[0] - 12, one[1] - 5, d - .8, t, 1, .75)
        self.steam(v, two[0] + 20, two[1] - 14, d - .7, t, 2, .75)

    def tool_hammer(self, v, d, t):
        top = FLOOR - 2 * R
        wood, iron, dark = (.62, .42, .24), self.metal(v, .42), self.metal(v, .75)
        w = 1.55 * step(-d, .02, .24) + .10 * math.sin(5 * t) * step(-d, .24, .5)      # it swings around the hand at the right
        hand = (112.0, top - 11)
        place = lambda x, y: (hand[0] + (x - hand[0]) * math.cos(w) - (y - hand[1]) * math.sin(w), hand[1] + (x - hand[0]) * math.sin(w) + (y - hand[1]) * math.cos(w))
        head = [(-13, -30), (13, -30), (15, -26), (13, -8), (16, -4), (16, 0), (-16, 0), (-16, -4), (-13, -8)]
        if d <= 0:
            q = place(0, top)
            v.path([place(4, top - 15), hand], 8, wood, 1, cap=True)
            v.path(put(head, *q, w), 1, dark, 1, closed=True, fill=iron)
        else:
            one = flung(d, 0, top, -70, -290, -7.0, FLOOR - 2)
            crack = 5 * step(d, 0, .1)
            v.path(put([(x - crack, y) for x, y in ((-13, -30), (-1, -30), (3, -20), (-3, -12), (2, 0), (-16, 0), (-16, -4), (-13, -8))], *one), 1, dark, 1, closed=True, fill=iron)
            v.path(put([(x + crack, y) for x, y in ((-1, -30), (13, -30), (15, -26), (13, -8), (16, -4), (16, 0), (2, 0), (-3, -12), (3, -20))], *one), 1, dark, 1, closed=True, fill=iron)
            two = flung(d, 70, top - 14, 45, -90, 3.0, FLOOR - 4)
            v.path(put([(-46, -4), (44, -4), (47, 0), (44, 4), (-40, 4), (-52, 2), (-41, 0), (-55, -2)], *two), 0, wood, 1, closed=True, fill=wood)
            self.steam(v, one[0], one[1] - 14, d - .5, t, 3, .9)
        self.bits(v, d, 0, top, 14, 2, [wood, iron], 190)

    def lift(self, x, r):
        """How high a wheel is that rolls over the coconut"""
        far = 1.15 * math.sqrt((r + R) ** 2 - (r - R) ** 2)
        return 2 * R * math.cos(math.pi / 2 * min(1.0, abs(x) / far)) ** 1.3

    def tool_car(self, v, d, t):
        r, base, speed = 17.0, 92.0, 190.0
        stop = 152.0                                                     # where its front wheel ends
        x = speed * d if d < .5 else stop - (stop - speed * .5) * math.exp(-(d - .5) * speed / (stop - speed * .5))
        broken = step(d, .52, .75)
        a, b = self.lift(x, r), self.lift(x - base, r)
        slope = math.atan2(b - a, base) + self.shake(d) * .012
        mx, my = x - base / 2, FLOOR - r - (a + b) / 2 + 9 * broken
        z = lambda *q: put(q, mx, my, slope)
        paint, dark, glass = v.pal.mix("accent", "background", .10), v.pal.mix("accent", (0, 0, 0), .5), v.pal.mix("light", "background", .35)
        for s, up in ((-1, b), (1, a)):                                    # the wheels; flat in the end, and one runs away
            wx, wy = mx + s * base / 2, FLOOR - r - up
            burst = step(d - (0 if s > 0 else base / speed), 0, .12)
            q = 1 - .32 * burst
            v.path(arc(wx + 5 * s * broken, wy + (1 - q) * r, r * (1 + .10 * burst), q=q, n=33), 1, "steel", 1, closed=True, fill=(.09, .09, .11))
            for k in range(5):
                w = x / r + TAU * k / 5
                v.dot(wx + 5 * s * broken + 6 * math.cos(w), wy + (1 - q) * r + 6 * q * math.sin(w), 1.8, "silver", 1)
        v.path(z((-86, 0), (-86, -20), (-78, -27), (-52, -30), (-34, -52), (14, -52), (34, -29), (74, -25), (86 - 10 * broken, -16), (88 - 14 * broken, 0)), 1.2, dark, 1, closed=True, fill=paint)
        v.path(z((-46, -30), (-31, -48), (-11, -48), (-11, -30)), 0, dark, 1, closed=True, fill=glass)
        v.path(z((-6, -30), (-6, -48), (12, -48), (27, -30)), 0, dark, 1, closed=True, fill=glass)
        if broken > 0:
            v.path(z((2, -47), (9, -40), (4, -36), (14, -31)), .9, "text", broken)
        v.path(z((-9, -29), (-9, -4)), .9, dark, 1)
        v.path(z((-2, -22), (5, -22)), 1.6, dark, 1, cap=True)
        w = -1.05 * broken                                               # the bonnet
        hinge = z((36, -29))[0]
        v.path([hinge, (hinge[0] + 40 * math.cos(slope + w + .1), hinge[1] + 40 * math.sin(slope + w + .1))], 4, paint, 1, cap=True)
        lamp = z((80 - 10 * broken, -13))[0]
        v.dot(*lamp, 4, "text", 1 - .7 * broken)
        v.glow(lamp[0] + 6, lamp[1], 26, .5 * (1 - broken))
        self.bits(v, d, 0, FLOOR - 2 * R, 12, 3, ["silver", paint, (.1, .1, .12)], 170)
        q = flung(d - .5, mx + base / 2, FLOOR - r, 40, -190, 9, FLOOR - 7)
        if d > .5:
            v.path(arc(q[0] - 26 * step(d, 1.2, 2), q[1], 7, n=21), 2, "silver", 1, closed=True)
        self.steam(v, mx + 56, my - 26, d - .6, t, 4, 1.15)
        self.steam(v, mx + 46, my - 28, d - .75, t, 5, 1.0)

    def tool_roller(self, v, d, t):
        """It comes from the right, slowly; the drum climbs onto the coconut and falls apart"""
        r = 34.0
        x = 62 * -d + 0 if d < 0 else 66 * (1 - math.exp(-3.4 * d))          # of the drum; the machine jumps back
        up = self.lift(x, r) if d < 0 else 2 * R * max(0.0, 1 - (d / .28) ** 2) - 0
        iron, dark, paint, brass = self.metal(v, .45), self.metal(v, .8), v.pal.mix("main", "background", .15), v.pal.mix("accent", "silver", .35)
        puff = 1.2 * math.sin(16 * t) if d < 0 else self.shake(d)
        sink = 13 * step(d, .10, .35)
        nose = lambda *q: put(q, x + 96, FLOOR - 32 + puff * .4, math.atan2(up - 1.0 * sink, 96))      # its middle is the rear axle
        if d < 0:
            c = (x, FLOOR - r - up)
            v.path(arc(*c, r, n=49), 2.5, dark, 1, closed=True, fill=iron)
            for k in range(6):
                w = -x / r + TAU * k / 6
                v.path([c, (c[0] + .82 * r * math.cos(w), c[1] + .82 * r * math.sin(w))], 3, dark, 1)
            v.path(arc(*c, .82 * r, n=41), 1.4, dark, 1, closed=True)
        # the engine: a boiler, a chimney, a flywheel and a roof
        v.path(nose((-96, 0 + 0), (-78, -34), (-60, -34)), 6, dark, 1, cap=True)
        v.path(nose((-70, -52), (6, -52), (6, -14), (-70, -14)), 1.4, dark, 1, closed=True, fill=paint)
        for k in (-62, -36, -8):
            v.path(nose((k, -53), (k, -13)), 2.2, brass, 1)
        fall = -1.15 * step(d, .15, .6)                                    # the chimney tips over
        a = nose((-58, -52))[0]
        ch = lambda *q: put(q, *a, fall + math.atan2(up - sink, 96))
        v.path(ch((-6, 2), (-5, -36), (-9, -42), (9, -42), (5, -36), (6, 2)), 1, dark, 1, closed=True, fill=dark)
        v.path(nose((6, -50), (48, -50), (48, 4), (6, 4)), 1.4, dark, 1, closed=True, fill=v.pal.mix(paint, (0, 0, 0), .25))
        v.path(nose((10, -50), (10, -92)), 2.4, dark, 1)
        v.path(nose((46, -50), (46, -92)), 2.4, dark, 1)
        v.path(nose((-2, -92), (56, -92 + 10 * step(d, .2, .5))), 5, paint, 1, cap=True)
        fly = nose((-22, -44))[0]
        v.path(arc(*fly, 14, n=33), 3, brass, 1, closed=True)
        w = 7 * min(t, t - max(0, d))
        for k in range(4):
            v.path([fly, (fly[0] + 14 * math.cos(w + TAU * k / 4), fly[1] + 14 * math.sin(w + TAU * k / 4))], 1.6, brass, 1)
        c = (x + 96 + 14, FLOOR - 30)
        v.path(arc(*c, 30, n=45), 3, dark, 1, closed=True, fill=iron)
        for k in range(8):
            w = -x / 30 + TAU * k / 8
            v.path([c, (c[0] + 28 * math.cos(w), c[1] + 28 * math.sin(w))], 2, dark, 1)
        if d >= 0:                                                       # the two halves of the drum
            for s in (-1, 1):
                q = flung(d, 0, FLOOR - r - 2 * R, 88 * s - 8, -110, 2.6 * s, FLOOR - 2 + 9 * (s < 0), rest=math.pi / 2)
                half = [(s * r * math.cos(w), r * math.sin(w)) for w in np.linspace(-math.pi / 2, math.pi / 2, 21)] + [(4 * s, 14), (-3 * s, 4), (5 * s, -8)]
                v.path(put(half, *q), 2.5, dark, 1, closed=True, fill=iron)
        top = ch((0, -44))[0]
        self.steam(v, *top, d + 2.6, t, 6, .8, .5)
        self.steam(v, *nose((-68, -30))[0], d - .15, t, 7, 1.3, -1.0)
        self.steam(v, *nose((-30, -52))[0], d - .3, t, 8, 1.3)
        self.bits(v, d, 0, FLOOR - 2 * R, 16, 4, [iron, brass, dark], 190, 3.4)

    def tool_press(self, v, d, t):
        iron, dark, paint = self.metal(v, .35), self.metal(v, .72), v.pal.mix("accent", "background", .25)
        top = FLOOR - 2 * R
        force = step(d, -1.15, -.02) if d < 0 else 0.0                       # it touches at -1.15 and presses ever harder
        y = top - 62 * step(-d, 1.15, 1.8)
        q = force * (1.2 * math.sin(83 * t) + .8 * math.sin(57 * t))
        after = step(d, 0, .4)
        for s in (-1, 1):                                                # the columns bend outwards
            bow = s * (15 * force ** 2 + 24 * after)
            line = [(s * 72 + bow * math.sin(math.pi * f) + q * .5 + s * 10 * after * f, FLOOR + 6 - 196 * f) for f in np.linspace(0, 1, 15)]
            v.path(line, 11, dark, 1)
            v.path([(x - 2, y_) for x, y_ in line], 3, iron, 1)
        v.path(box(0, FLOOR + 9, 178, 14, 3), 1.2, dark, 1, closed=True, fill=iron)
        tilt = .10 * after
        head = lambda *p: put(p, q * .5, FLOOR - 190 + 8 * after, tilt)
        v.path(head((-92, -17), (92, -17), (92, 13), (-92, 13)), 1.4, dark, 1, closed=True, fill=paint)
        for k in range(-4, 5):                                            # stripes, as on what is dangerous
            v.path(head((k * 20 - 5, 13), (k * 20 + 5, 13), (k * 20 + 11, 5), (k * 20 + 1, 5)), 0, dark, 1, closed=True, fill=dark)
        v.path(head((-25, 13), (25, 13), (25, 46), (-25, 46)), 1.4, dark, 1, closed=True, fill=iron)
        end = put([(0, 46)], q * .5, FLOOR - 190 + 8 * after, tilt)[0]
        if d < 0:
            v.path([end, (q, y - 12)], 20, v.pal.mix("silver", "text", .3), 1)
            v.path(box(q, y - 7, 92, 14, 2), 1.3, dark, 1, closed=True, fill=iron)
        else:
            v.path([end, (end[0] + 5, end[1] + 22), (end[0] - 4, end[1] + 30), (end[0] + 9, end[1] + 38)], 12, v.pal.mix("silver", "text", .3), 1)
            for s in (-1, 1):
                w = flung(d, 0, top - 7, 118 * s, -150, 5 * s, FLOOR + 4)
                v.path(put([(-24, -7), (22, -7), (26 - 6 * s, -1), (22, 7), (-24, 7)], *w), 1.3, dark, 1, closed=True, fill=iron)
        # the gauge
        gx, gy = head((56, 34))[0]
        v.path([head((56, 10))[0], (gx, gy)], 3, dark, 1)
        v.path(arc(gx, gy, 15, n=33), 2, dark, 1, closed=True, fill="text" if v.pal.dark else "background")
        v.path(arc(gx, gy, 11, .1, .9, n=11), 3, (.85, .15, .12), 1)
        w = -math.pi * 1.2 + (math.pi * 1.45) * force + .06 * q
        if d < 0:
            v.path([(gx, gy), (gx + 11 * math.cos(w), gy + 11 * math.sin(w))], 1.7, (.1, .1, .12), 1, cap=True)
        else:
            z = flung(d, gx, gy, 40, -150, 12, FLOOR + 8)
            v.path(put([(-6, 0), (6, 0)], *z), 1.7, (.85, .15, .12), 1, cap=True)
            v.path([(gx - 9, gy - 5), (gx - 1, gy + 1), (gx + 2, gy - 6), (gx + 8, gy + 7)], 1, (.1, .1, .12), 1)
        self.steam(v, -72 - 15 * after, FLOOR - 120, d + .55, t, 9, .9, -1.0)
        self.steam(v, 72 + 15 * after, FLOOR - 96, d + .35, t, 10, .9, 1.0)
        self.steam(v, *end, d, t, 11, 1.3)
        self.steam(v, *head((-60, -17))[0], d - .2, t, 12, 1.2)
        self.bits(v, d, 0, top, 20, 5, [iron, paint, dark], 230, 3.4)


GOLD, SILVER, BRONZE = (.96, .76, .26), (.80, .83, .87), (.74, .46, .24)
FIRST = (0.0, -9.0, -19.0, -52.0, -71.0)                               # how far each runner is behind the first one at the line


class Honor(Gesture):
    """Signs of worth: pedestal (a worn thing that everybody walks past is raised on a pedestal into the light, and they stop and look up to it; thing: shoe, cup, book, seedling, coconut), medals (a race decided at the line, then bronze, silver and gold are hung around three necks)"""
    about = "appreciation, admiration, thanks, seeing the worth of what is ordinary, also putting somebody too high (pedestal); competition, the three best, rank, sport, effort that is rewarded (medals)"
    options = dict(what="pedestal", thing="shoe")
    WHATS = ["pedestal", "medals"]
    THINGS = ["shoe", "cup", "book", "seedling", "coconut"]
    seconds = 18.0

    @classmethod
    def wrong(cls, given):
        return super().wrong(given) or ([] if given.get("thing", "shoe") in cls.THINGS else [f"honor: thing is one of {', '.join(cls.THINGS)}"])

    def walk(self, v, x, floor, h, coat, who, phase, face, go=1.0, run=0.0, **more):
        """Somebody who walks (run: 1 runs), with the feet where they belong"""
        long, high = (.13 + .13 * run) * h, (.05 + .15 * run) * h
        hip = (x, floor - (.478 - .02 * run) * h - (1 - go) * (2 + .007 * h) - 2.5 * run * abs(math.sin(phase)))
        feet = []
        for k in (0, 1):
            w = phase + math.pi * k
            feet.append((x + face * go * long * math.cos(w) + (1 - go) * (-4, 4)[k], floor - 2 - go * high * max(0.0, -math.sin(w)) * (1 + run * .6)))
        hands = []
        for k in (0, 1):
            w = phase + math.pi * (1 - k)
            swing = go * math.cos(w)
            hands.append((x + face * h * ((.10 + .07 * run) * swing + .06 * run) + (1 - go) * (-6, 6)[k], hip[1] - h * (.02 + run * (.13 + .09 * swing))))
        side = -1 if face > 0 else 1
        return body(v, hip, h, coat, who, more.pop("hands", None) or hands, feet, lean=more.pop("lean", face * (.03 + .13 * run)), face=face, knees=(side, side),
                    elbows=((-face, .5), (-face, .5)), **more)

    # ---------------------------------------------------------------- appreciation
    def draw_pedestal(self, v, t):
        with window(v):
            self.see_pedestal(v, t)

    def see_pedestal(self, v, t):
        p, floor = self.p, 108.0
        up, light = step(p, .30, .52), step(p, .40, .60)
        wall = v.pal.mix("background", "main", .12)
        v.path([(-186, -146), (186, -146), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=wall)
        v.path([(-186, floor - 10), (186, floor - 10), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "steel", .35))
        for k in range(5):                                               # the light from above
            w = 20 + 9 * k
            v.path([(-6 - k, -146), (6 + k, -146), (w + 34, floor + 6), (-w - 34, floor + 6)], 0, "accent", 1, closed=True, fill=v.pal.mix("accent", "text", .6), fill_a=.040 * light)
        high = 104 * up
        top = floor - high
        v.glow(0, top - 24, 90, .75 * light)
        for k in range(16):
            w = TAU * k / 16 + .05 * t
            v.path([(46 * math.cos(w), top - 24 + 46 * math.sin(w)), ((56 + 8 * (k % 2)) * math.cos(w), top - 24 + (56 + 8 * (k % 2)) * math.sin(w))], 1.6, "accent", .7 * step(p, .52, .62), cap=True)
        if up > 0:
            self.pedestal(v, floor, high)
        tone = .55 * (1 - light)
        self.thing_(v, 0, top, tone, t)
        # first they walk past, and then they stop and look
        for k in range(7):
            s = 1 if k % 2 else -1
            h, y = 82 + 6 * (k % 3), floor + 12 + 7 * (k % 3)
            stay = s * (72 + 26 * (k // 2)) if k < 6 else None
            speed = 40 + 6 * (k % 3)
            coat = v.pal.mix(("main", "light", "silver", "accent", "steel")[k % 5], "background", .22)
            if k < 3:                                                    # these go by before, in their own thoughts; two of them come back
                x = -s * -230 + -s * speed * 1.0 * (t - .8 * k - .3)
                if p < .36 and abs(x) < 215:
                    self.walk(v, x, y, h, coat, self.who(k), .075 * speed * t + k, -s, nod=-s * -.18)
            if stay is None:
                continue
            begin = .40 + .045 * k                                        # when this one arrives
            come = (p - begin) * self.seconds
            left = max(0.0, -come) * speed
            x = stay + s * left
            if abs(x) < 215 and p > .34:
                go = 1 - step(come, -.25, .15)
                joy = step(p, .80, .84)
                clap = abs(math.sin(8.5 * t + 1.7 * k))
                hands = [(x - s * (13 + 3 * q * clap), y - .72 * h + 2 * q) for q in (-1, 1)] if joy > .5 else None
                if joy > .5 and clap < .25 and k < 4:
                    v.spark(x - s * 13, y - .72 * h, .35, .7)
                self.walk(v, x, y, h, coat, self.who(k), .075 * speed * t + k, -s, go, nod=s * .30 * step(come, 0, .6), hands=hands)
        since = (p - .56) * self.seconds
        v.spark(6, top - 34, max(0.0, math.sin(math.pi * min(1, max(0, since) / 1.4))), 2.0, "text")
        v.tick(4 * up, 0, top, "stone", .7, height=.2 + .5 * up)

    def pedestal(self, v, floor, high):
        """A block of marble with a foot, a fluted shaft and a capital, that comes out of the ground"""
        stone = v.pal.mix("silver", (1, 1, 1), .35 if v.pal.dark else .1)
        shade, dark = v.pal.mix(stone, (.15, .18, .28), .30), v.pal.mix(stone, (.10, .12, .20), .55)
        full, bottom = 104.0, floor + 104 - high
        clip = lambda y: min(floor + 4, y)
        slab = lambda w, a, b, f: a < floor + 4 and v.path([(-w, a), (w, a), (w, clip(b)), (-w, clip(b))], .8, dark, 1, closed=True, fill=f)
        top = bottom - full
        slab(22, top + 14, bottom - 16, shade)
        for k in range(-3, 4):
            x = 21 * math.sin(k * .42)
            a, b = top + 18, clip(bottom - 18)
            if b > a:
                v.path([(x, a), (x, b)], 2.6 * math.cos(k * .42), stone if k < 1 else dark, .8)
        slab(34, top, top + 7, stone)
        slab(28, top + 7, top + 14, shade)
        slab(29, bottom - 16, bottom - 8, stone)
        slab(36, bottom - 8, bottom, shade)

    def thing_(self, v, x, y, grey, t):
        """What is honored, standing at (x, y); grey: as long as nobody sees it"""
        c = lambda color: v.pal.mix(color, v.pal.mix("steel", "background", .3), grey)
        q = lambda *points: [(x + a, y + b) for a, b in points]
        if self.thing == "shoe":                                          # an old working boot
            leather = (.55, .33, .18)
            v.path(q((-20, -4), (-21, -44), (-3, -46), (0, -26), (10, -20), (24, -15), (27, -4)), 1.2, c((.25, .14, .08)), 1, closed=True, fill=c(leather))
            v.path(q((-22, 0), (-22, -5), (28, -5), (28, 0), (-6, 0), (-7, -2), (-11, -2), (-12, 0)), 0, "text", 1, closed=True, fill=c((.17, .11, .08)))
            v.path(q((-20, -44), (-12, -50), (-3, -46)), 3, c((.42, .24, .13)), 1, cap=True)
            for k in range(4):
                v.path(q((-9 + 3 * k, -40 + 6 * k), (0 + 3 * k, -39 + 6.2 * k)), 1.5, c((.93, .86, .70)), 1, cap=True)
            v.path(q((1, -40), (9, -44), (12, -37), (4, -36)), 1.2, c((.93, .86, .70)), 1)
            v.path(q((-17, -14), (-9, -13), (-9, -6)), .9, c((.30, .17, .10)), 1)
            v.path(q((16, -16), (18, -10), (17, -6)), .9, c((.30, .17, .10)), 1)
        elif self.thing == "cup":
            v.path(q((-17, -34), (17, -34), (13, -3), (-13, -3)), 1.2, c("steel"), 1, closed=True, fill=c("light"))
            v.path([(x + 16 + 9 * math.sin(w), y - 20 - 9 * math.cos(w)) for w in np.linspace(.2, math.pi - .2, 13)], 3.4, c("light"), 1)
            v.path(q((-6, -34), (-3, -26), (-8, -20)), 1, c((.3, .3, .35)), .9)
            v.path(q((-20, 0), (20, 0)), 3, c("light"), 1, cap=True)
            for k in range(2):
                v.path([(x - 5 + 10 * k + 3 * math.sin(2 * f * math.pi + 2 * t), y - 38 - 18 * f) for f in np.linspace(0, 1, 13)], 1.4, "text", .5 * (1 - grey), cap=True)
        elif self.thing == "book":
            for k, (w, h, tone) in enumerate(((28, 9, "main"), (25, 8, "accent"))):
                b = -17 + 9 * (1 - k) + (0 if k else 0)
                v.path(q((-w, b), (w, b), (w, b + h), (-w, b + h)), 1, c("steel"), 1, closed=True, fill=c(tone))
                v.path(q((-w + 4, b + h - 2), (w, b + h - 2)), 2, c((.95, .90, .80)), 1)
            v.path(q((0, -20), (-9, -26), (-27, -24), (-27, -42), (-9, -44), (0, -38), (9, -44), (27, -42), (27, -24), (9, -26)), 1.1, c("steel"), 1, closed=True, fill=c((.95, .91, .82)))
            v.path(q((0, -20), (0, -38)), 1, c("steel"), 1)
            for k in range(4):
                for s in (-1, 1):
                    v.path(q((s * 6, -36 + 3.6 * k + 1), (s * 23, -38 + 3.6 * k)), .8, c((.35, .33, .35)), .8)
        elif self.thing == "seedling":
            v.path(q((-14, -20), (14, -20), (10, 0), (-10, 0)), 1, c((.45, .22, .13)), 1, closed=True, fill=c((.75, .40, .25)))
            sway = 1.5 * math.sin(1.3 * t)
            v.path(q((0, -20), (1, -32), (sway, -42)), 2.2, c((.35, .62, .28)), 1, cap=True)
            for s in (-1, 1):
                v.path(q((sway, -41), (sway + s * 8, -52), (sway + s * 20, -51), (sway + s * 12, -42)), 1, c((.25, .48, .20)), 1, closed=True, fill=c((.47, .75, .33)))
        else:
            z = copy.copy(v)
            z.ox, z.oy = v.p(x, y)
            z.cx, z.cy = 0, FLOOR
            Coconut.coconut(self, z, t, 9.0, (t % 5.0) if grey < .3 else 9.0)

    # ---------------------------------------------------------------- competition
    def draw_medals(self, v, t):
        with window(v):
            self.see_medals(v, t)

    def medal(self, v, x, y, r, metal, name, turn=1.0, a=1.0, shine=0.0):
        """turn: 1 is seen from the front, 0 from the edge"""
        dark = tuple(.62 * c for c in metal)
        q = max(.06, abs(turn))
        oval = lambda r, dx=0.0: [(x + dx + q * r * math.cos(w), y + r * math.sin(w)) for w in np.linspace(0, TAU, 41)]
        v.path(oval(r, .10 * r * math.sqrt(1 - min(1, q * q))), 0, dark, 1, closed=True, fill=dark, fill_a=a)
        v.path(oval(r), 0, dark, 1, closed=True, fill=metal, fill_a=a)
        v.path(oval(.84 * r), max(.4, .05 * r), dark, a, closed=True)
        if r > 14:
            for k in range(26):                                          # two twigs of laurel
                s = 1 if k % 2 else -1
                w = math.pi / 2 - s * (.35 + 2.0 * (k // 2) / 12)
                c = (x + q * .68 * r * math.cos(w), y + .68 * r * math.sin(w))
                v.path([c, (c[0] + q * .15 * r * math.cos(w - s * 1.1), c[1] + .15 * r * math.sin(w - s * 1.1))], .055 * r, dark, a, cap=True)
            if q > .3:
                v.c.save()
                X, Y = v.p(x, y)
                v.c.translate(X, Y)
                v.c.scale(q, 1)
                v.c.translate(-X, -Y)
                v.words(x, y + .30 * r, name, .85 * r, dark, a, bold=True, align=.5)
                v.c.restore()
        if shine > 0:
            v.spark(x - .4 * q * r, y - .45 * r, shine, .5 + r / 22, "text")

    def see_medals(self, v, t):
        p, floor = self.p, 118.0
        coats = ("accent", "light", "main", "silver", "steel")
        coat = lambda k: v.pal.mix(coats[k], "background", .10)
        race, stage_ = 1 - step(p, .40, .46), step(p, .42, .48)
        v.path([(-186, -146), (186, -146), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", .12))
        if race > 0:
            s = (p - .27) * self.seconds                                    # after the first one is at the line
            speed = 150.0
            line = 92.0 - speed * min(s, 0) - 62 * (1 - math.exp(-max(s, 0) * speed / 62))
            v.path([(-186, 20), (186, 20), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", (.72, .30, .20), .55 * race))
            for k in range(60):                                          # those who look on
                x = (k * 13.0 + (line - 92) * .35) % 390 - 195
                y = -6 - 17 * (k % 3) - 3 * abs(math.sin(5 * t + k))
                v.dot(x, y, 5.2, v.pal.mix(coats[k % 5], "background", .55), race)
            v.path([(-186, 8), (186, 8), (186, 20), (-186, 20)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", .4), fill_a=race)
            for k in range(6):
                v.path([(-186, 32 + 20 * k), (186, 32 + 20 * k)], 1.2, "text", .55 * race)
            v.path([(line - 5, 32), (line, 32), (line, 132), (line - 5, 132)], 0, "text", 1, closed=True, fill="text", fill_a=.95 * race)
            v.path([(line - 2, 32), (line - 2, -64)], 3, "silver", race)
            for i in range(8):
                for j in range(2):
                    v.rects([(line - 2 + 6 * i, -64 + 6 * j, 6, 6)], "text" if (i + j) % 2 else (.08, .08, .10), race)
            lanes = (2, 0, 4, 1, 3)                                         # in which lane the 1st, 2nd ... run
            for k in sorted(range(5), key=lambda k: lanes[k]):
                early = (-34, 6, -8, 0, -30)[k]                             # the one who wins was not ahead at first
                f = step(p, .05, .27)
                x = 92 - 8 + FIRST[k] + (early - FIRST[k]) * (1 - f) - 40 * (1 - f)
                late = max(0.0, s - (-FIRST[k]) / speed)
                x += 26 * (1 - math.exp(-late)) if s > 0 else 0
                y = 46 + 20 * lanes[k]
                got = self.walk(v, x, y, 78, coat(k), self.who(k), (9.6 + .35 * k) * t + 1.7 * k, 1, 1, 1.0 - .4 * step(late, 0, 1.5), a=race, lean=.17 + .12 * math.exp(-((s + FIRST[k] / speed) / .12) ** 2))
                if k < 3 and 0 < s + FIRST[k] / speed < .4:
                    v.spark(line - 2, got["neck"][1], 1 - (s + FIRST[k] / speed) / .4, 1.5 - .3 * k)
            v.tick(sum(s > -FIRST[k] / speed for k in range(3)), line, 60, "card", .9, height=.7, name="line")
        if stage_ <= 0:
            return
        for s in (-1, 1):                                                # two beams of light
            w = .05 * math.sin(.6 * t + s)
            v.path([(s * 130 - 5, -146), (s * 130 + 5, -146), (60 * w * 4 + 60, floor), (60 * w * 4 - 60, floor)], 0, "accent", 1, closed=True, fill=v.pal.mix("accent", "text", .6), fill_a=.09 * stage_)
        v.path([(-186, floor), (186, floor), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "steel", .4), fill_a=stage_)
        spots = ((2, 100, 26, BRONZE, "3", .52), (1, -100, 40, SILVER, "2", .62), (0, 0, 62, GOLD, "1", .72))
        for k, x, h, metal, name, at in spots:
            h *= stage_
            v.path(box(x, floor - h / 2, 96, max(1, h), 1), 1, "light", .8, closed=True, fill=v.pal.mix("field", metal, .22))
            v.path([(x - 48, floor - h), (x + 48, floor - h)], 3, metal, 1)
            v.words(x, floor - h / 2 + 8, name, 22, v.pal.mix(metal, "text", .1 if v.pal.dark else .5), stage_, bold=True, align=.5)
            who, top, high = self.who(k), floor - h, 116.0
            on = step(p, at + .055, at + .07)                               # the medal hangs
            d = (p - at - .07) * self.seconds
            joy = step(d, .3, .8)
            wave = 6 * math.sin(6 * t + k)
            hop = 5 * abs(math.sin(6 * t + k)) * joy * math.exp(-max(0, d - .3) / 2.0)
            low = [(x - 11, top - .46 * high), (x + 11, top - .46 * high)]
            up = [(x - 27, top - 1.02 * high + wave - hop), (x + 27, top - 1.02 * high - wave - hop)]
            hands = [mid(a, b, joy) for a, b in zip(low, up)]
            if k:                                                        # one arm; the first one raises both
                hands[0 if x > 0 else 1] = low[0 if x > 0 else 1]
            got = body(v, (x, top - 2 - .485 * high - hop), high, coat(k), who, hands, [(x - 6, top - 2 - hop), (x + 6, top - 2 - hop)], face=.25 * math.sin(.7 * t + k), turn=1.0, knees=(-1, 1), a=stage_, mouth=.4 * joy)
            neck = got["neck"]
            chest = (x + 5 * math.sin(4.4 * max(0, d)) * math.exp(-1.1 * max(0, d)), neck[1] + 31)
            f = step(p, at, at + .06)
            if on > 0:
                for s in (-1, 1):
                    v.path([(neck[0] + 6 * s, neck[1] + 2), chest], 2.6, v.pal.mix("main", "text", .25), 1)
                self.medal(v, *chest, 7.5, metal, name, 1, 1, max(0.0, 1 - d / 1.0) if d > 0 else 0)
                v.glow(*chest, 26, .14 + .4 * math.exp(-max(0, d)), "accent" if k == 0 else "text")
            elif f > 0:                                                  # it was large before, and turned
                g = step(f, .45, 1)
                c = mid((0, -103), chest, g)
                r = (31 * step(f, 0, .2)) * (1 - g) + 7.5 * g
                v.glow(*c, 2.6 * r, .6, "accent" if k == 0 else "text")
                self.medal(v, *c, r, metal, name, math.cos(3 * math.pi * (1 - step(f, 0, .5))), 1, .6 * step(f, .3, .5) * (1 - g))
            v.tick(1.0 * (d > 0), x, top, "xylophone", 1, height={BRONZE: .35, SILVER: .6, GOLD: .9}[metal], name=name)
        late = (p - .80) * self.seconds
        if late > 0:
            for k in range(80):                                          # paper falls
                f = late - 2.4 * self.chance[k]
                if f > 0:
                    x, y = 370 * self.chance[100 + k] - 185 + 9 * math.sin(2.4 * f + k), -150 + 46 * f + 22 * self.chance[200 + k]
                    v.path(put([(-2.6, -1.5 * math.cos(5 * f + k)), (2.6, -1.5 * math.cos(5 * f + k)), (2.6, 1.5 * math.cos(5 * f + k)), (-2.6, 1.5 * math.cos(5 * f + k))], x, y, k + f), 0, "text", 1, closed=True, fill=(GOLD, SILVER, BRONZE)[k % 3])


def test():
    # what is thrown lands on the ground and stays there, without a jump
    way = np.array([flung(d, 0, 40, 60, -200, 5) for d in np.linspace(-.5, 6, 1301)])
    assert np.abs(np.diff(way[:, :2], axis=0)).max() < 2.2 and way[:, 1].max() <= FLOOR - 2.9 and np.ptp(way[-400:], axis=0).max() < 1e-9
    q = Coconut({}, Rng(5))
    tools, lap = q.turns()
    assert tools == q.TOOLS and abs(lap * 5.75 - q.seconds) < 1e-9
    assert abs(q.lift(0, 17) - 2 * R) < 1e-9 and q.lift(60, 17) < 1e-9          # a wheel passes over it and does not go through
    assert not Honor.wrong(dict(what="pedestal", thing="cup")) and Honor.wrong(dict(thing="cow"))
    assert all(a > b for a, b in zip(FIRST, FIRST[1:]))
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for small in (0, 1e-12, 1e-6, 1e-3):                               # a light that only begins
            v.glow(0, 0, small)
        v.c.save()
        v.c.restore()                                                      # (cairo tells here if something was wrong before)
        for cls, given in [(Coconut, dict(what=w)) for w in Coconut.WHATS] + [(Honor, dict(what="medals"))] + [(Honor, dict(thing=w)) for w in Honor.THINGS]:
            q = cls(given, Rng(5))
            for q.seconds in (7.0, 26.0):
                for t in np.linspace(-1, q.seconds + 4, 30):
                    q.draw(v, float(t), .5)
    print("trials all right")


if __name__ == "__main__":
    test()
