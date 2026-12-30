"""The picture "ways": two that go different ways, and where it leads them. Each is heard as it is seen.

funicular  two cars hang on one rope: one rises exactly as the other sinks, they meet in the loop halfway, and each ends where the other one was (the sound: swap.py)
journey    two people leave one house, one over the ridge and one along the water, and meet again. end: how it ends, seen and heard (journey.py):
           question (higher up, not quite together, before a signpost), journey (at a lamp), happy (under a tree in bloom), sad (in the rain), revelation (the sky opens)

  python3 ways.py       tests
"""
import math

import cairo
import numpy as np

import journey
import nightsky
import pictures  # noqa: F401  (first: it and the modules below need each other)
import swap
from modern import arc, box, person
from remains import Remains
from rng import Rng
from stage import step
from tales import curve
from work import mid, put

TAU = 2 * math.pi
LOW, HIGH = (-128.0, 96.0), (94.0, -54.0)                       # the places of the two cars
SLOPE = math.atan2(HIGH[1] - LOW[1], HIGH[0] - LOW[0])
LONG = math.hypot(HIGH[0] - LOW[0], HIGH[1] - LOW[1])
LOOP, ASIDE, WHEEL = .16, 16.0, 13.0                             # half the length of the loop in parts of the way; how far a car gives way in it; the wheel's radius
BEGIN, ARRIVED = .3, 1.8                                       # s: from the last word to setting out; from the arrival, which rings out, to the next word
ENDS = {"question": "question", "journey": "journey", "happy": "journey-happy", "sad": "journey-sad", "revelation": "revelation"}


def ride(p, a=.10, b=.80):
    """0 .. 1: it starts softly, goes evenly and stops softly"""
    x, soft = min(1.0, max(0.0, (p - a) / (b - a))), .18
    area = lambda x: x * x / (2 * soft) if x < soft else x - soft / 2 if x < 1 - soft else 1 - soft - (1 - x) ** 2 / (2 * soft)
    return area(x) / (1 - soft)


def aside(s):
    """How far a car is beside the middle line at s (0 below, 1 above)"""
    x = min(1.0, abs(s - .5) / LOOP)
    return ASIDE * (1 - step(x, .45, 1.0))


def on(s, side=0.0):
    """A place on the track; side: across it, to the lower right"""
    x, y = mid(LOW, HIGH, s)
    return x - side * math.sin(SLOPE), y + side * math.cos(SLOPE)


def along(line, f):
    """The point at the part f of a line's length, and which way it goes there"""
    line = np.asarray(line)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    q = f * d[-1]
    return float(np.interp(q, d, line[:, 0])), float(np.interp(q, d, line[:, 1])), float(q)


class Ways(Remains):
    """Two that go different ways: funicular (two cars on one rope: one rises as the other sinks, they meet halfway, and each ends where the other was), journey (two people leave one house on two ways, over the ridge and along the water, and meet again; end: question, journey, happy, sad, revelation)"""
    about = ("funicular: an exchange, trading places, roles reversed, a swap, give and take, a balance, one rises because another sinks; "
             "journey: a journey, parting and meeting again, two ways to one place, an open question, a search. end, for journey: question (it stays open), journey, happy, sad, revelation (something great is understood). "
             "The way is heard only while nobody speaks: a sentence, [listen], a sentence")
    options = dict(what="funicular", end="journey")
    WHATS = ["funicular", "journey"]
    seconds = 18.0

    def draw(self, v, t, u):
        """If the story has a [listen] here, all of the way is made while nobody speaks: its notes would drown in the voice"""
        if self.listen:
            a, b = self.listen
            t = self.seconds * float(np.interp(t, [0, a + BEGIN, b - ARRIVED, self.seconds], [0, .10, .80, 1])) if t < self.seconds else t
        super().draw(v, t, u)

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        return out or ([] if given.get("end", "journey") in ENDS else [f"ways: end is one of {', '.join(ENDS)}"])

    def sky(self, v, top, low, floor=150):
        self.fade(v, [(-190, -150), (190, -150), (190, floor), (-190, floor)], (0, -150), (0, floor), [(0, top, 1), (1, low, 1)])

    def shine(self, v, x, y, r, color, a):
        """Light of its own color around the sun, the moon"""
        px, py = v.p(x, y)
        g = cairo.RadialGradient(px, py, 0, px, py, r * v.z)
        for k in range(9):
            g.add_color_stop_rgba(k / 8, *color, a * v.a * (1 - k / 8) ** 2.2)
        v.c.new_path()
        v.c.arc(px, py, r * v.z, 0, TAU)
        v.c.set_source(g)
        v.c.fill()

    def clouds(self, v, t, color, a, some=((-110, -108, 1), (10, -122, .7), (70, -92, .9))):
        for x, y, z in some:
            for k in range(3):
                v.path(arc(x + 13 * z * (k - 1) + 5 * math.sin(.12 * t + x), y - (4 if k == 1 else 0), 13 * z, q=.52, n=19), 0, "main", 1, closed=True, fill=color, fill_a=a)

    # ---------------------------------------------------------------- the funicular
    def car(self, v, s, side, color, who, t, wave):
        """It stands upright on the slope: its floor goes up in three steps"""
        x, y = on(s, side * aside(s))
        rise = math.tan(SLOPE)
        dark = v.pal.mix(color, (0, 0, 0), .45)
        at = lambda a, b: (x + a, y + a * rise + b)                    # b: upwards from the floor is negative
        for k in (-13, 13):
            v.dot(*at(k, -2.5), 3.4, (.10, .10, .12), 1)
        v.path([at(-22, -5), at(22, -5), at(22, -31), at(-22, -31)], 1.2, dark, 1, closed=True, fill=color)
        v.path([at(-24, -31), at(24, -31)], 3.2, dark, 1, cap=True)
        v.path([at(-22, -10), at(22, -10)], 2.0, v.pal.mix(color, (1, 1, 1), .55), .9)
        for k in (-1, 0, 1):
            a = 14 * k
            pane = [at(a - 5.4, -13), at(a + 5.4, -13), at(a + 5.4, -28), at(a - 5.4, -28)]
            v.path(pane, .8, dark, 1, closed=True, fill=(1.0, .92, .70))
            if k == 0:                                                   # who rides in it
                skin, hair, _ = who
                cx, cy = at(a, -19.5)
                v.path([(cx, cy + 3), (cx, cy + 5.6)], 7.4, v.pal.mix(color, "text", .35), 1)
                v.dot(cx, cy - 1.0, 3.5, hair, 1)
                v.dot(cx, cy, 3.0, skin, 1)
        if wave > 0:
            cx, cy = at(0, -19.5)
            w = -TAU / 4 + .5 * math.sin(9 * t) * wave
            v.path([(cx + 4, cy + 4), (cx + 4 + 9 * wave * math.cos(w + .5), cy + 4 + 11 * wave * math.sin(w))], 2.0, who[0], wave, cap=True)

    def draw_funicular(self, v, t):
        p, f = self.p, ride(self.p)
        sky = v.pal.mix((.40, .62, .84), "background", .22)
        self.sky(v, sky, (.98, .86, .70))
        self.shine(v, -96, -92, 95, (1.0, .93, .74), .85)
        v.dot(-96, -92, 13, (1.0, .95, .78), 1)
        self.clouds(v, t, (1, 1, 1), .55, ((-30, -112, 1), (-150, -50, .8), (28, -84, .7)))
        for n, (y, tone, wild) in enumerate(((20, .62, 46), (50, .42, 34))):    # mountains far away
            line = [(x, y - wild * abs(math.sin(.021 * x + 1.3 * n + .6)) - 9 * abs(math.sin(.067 * x + n))) for x in range(-190, 200, 6)]
            v.path([(-190, 150)] + line + [(190, 150)], 0, "main", 1, closed=True, fill=v.pal.mix((.36, .46, .62), sky, tone))
        rock, grass = (.42, .42, .44), (.36, .52, .28)
        edge = lambda s: on(s, -aside(s) - 4 + 1.5 * math.sin(31 * s))                 # the tracks lie on the slope
        wall = [(-190, 104), (-150, 102)] + [edge(s) for s in np.linspace(.0, 1.0, 50)] + [(116, -58), (190, -60)]
        self.fade(v, [(-190, 150)] + wall + [(190, 150)], (120, -60), (-120, 130), [(0, rock, 1), (.45, v.pal.mix(rock, grass, .7), 1), (1, grass, 1)])
        snow = [edge(s) for s in np.linspace(.80, 1.0, 8)] + [(116, -58), (190, -60), (190, -28), (168, -36), (146, -20), (124, -30), (100, -12), (84, -24), (60, -8)]
        v.path(snow, 0, "main", 1, closed=True, fill=(.95, .97, 1.0), fill_a=.92)
        for k in range(26):                                                      # firs, fewer and smaller higher up
            q = self.chance[4 * k:4 * k + 4]
            s = .04 + .74 * q[0] ** 1.3
            x, y = on(s, 44 + 92 * q[1])
            if y < 146 and x < 184:
                z = (1.1 - .6 * s) * (.8 + .5 * q[2])
                for j in range(3):
                    w = (8 - 2 * j) * z
                    top = (x + .5 * math.sin(.8 * t + k), y - (12 + 7 * j) * z)
                    v.path([(x - w, y - 7 * j * z), (x + w, y - 7 * j * z), top], 0, "main", 1, closed=True, fill=v.pal.mix((.13, .30, .22), "accent", .05 + .05 * q[3]))
        # both stations
        for (x, y), up in (((-168, 106), 0), ((160, -55), 1)):
            tone = (.62, .44, .30) if up else (.78, .70, .58)
            v.path(box(x, y - 15, 32, 30), 1, v.pal.mix(tone, (0, 0, 0), .5), 1, closed=True, fill=tone)
            v.path([(x - 21, y - 28), (x, y - 47), (x + 21, y - 28)], 1, (.30, .16, .14), 1, closed=True, fill=(.95, .96, 1.0) if up else (.62, .28, .22))
            on_ = .35 + .65 * step(p, .80, .85)
            for k in (-7, 7):
                v.path(box(x + k, y - 17, 7, 9), .8, (.25, .18, .14), 1, closed=True, fill=(1.0, .88, .55), fill_a=on_)
            v.glow(x, y - 17, 34, .5 * step(p, .80, .85))
        # the track: one, and in the middle two
        for side in (-1, 1):
            line = [(s, side * aside(s)) for s in np.linspace(-.02, 1.02, 90)]
            for rail in (-1.8, 1.8):
                v.path([on(s, q + rail) for s, q in line], 1.1, (.24, .24, .28), 1)
        v.lines([(on(s, side * aside(s) - 3.2), on(s, side * aside(s) + 3.2)) for side in (-1, 1) for s in np.linspace(0, 1, 64)], 1.0, (.34, .27, .22), .8)
        # one rope over the wheel: what it gives to one car it takes from the other
        hub = on(1.0, 0)
        hub = hub[0] + 38, hub[1] - 24
        for s, side in ((f, 1), (1 - f, -1)):
            x, y = on(s, side * aside(s))
            v.path([(x + 22, y + 22 * math.tan(SLOPE) - 7)] + [on(q, side * aside(q) - 4) for q in np.linspace(min(1, s + .12), 1.0, 20) if q > s + .1] + [(hub[0] - 3, hub[1] - side * WHEEL * .9)], 1.0, (.12, .12, .14), .9)
        v.dot(*hub, WHEEL, (.22, .22, .26), 1)
        v.dot(*hub, WHEEL - 3, v.pal.mix("main", "silver", .4), 1)
        turn = f * LONG / WHEEL
        v.path([(hub[0] - 9, -56), hub, (hub[0] + 9, -56)], 3, (.30, .26, .26), 1)
        v.lines([(hub, (hub[0] + (WHEEL - 2) * math.cos(turn + TAU * k / 5), hub[1] + (WHEEL - 2) * math.sin(turn + TAU * k / 5))) for k in range(5)], 2.0, (.22, .22, .26), 1)
        v.dot(*hub, 2.6, "accent", 1)
        near = math.exp(-((f - .5) / .10) ** 2)
        two = ((1 - f, -1, v.pal.mix("main", (1, 1, 1), .10), self.who(5, 1)), (f, 1, v.pal.mix("accent", (1, 1, 1), .06), self.who(1, 0)))
        for s, side, color, who in two:
            self.car(v, s, side, color, who, t, step(near, .2, .7))
        if p > .80:                                                               # both have arrived
            g = math.exp(-(p - .80) * self.seconds / 1.2)
            for s in (0, 1):
                v.spark(on(s)[0], on(s)[1] - 40, g, 1.4)
        v.tick(swap.COUNT * f, 0, 0, "swap", 1.0)

    # ---------------------------------------------------------------- the journey
    def lines(self):
        """-> the way over the ridge, the way along the water"""
        y = 22.0 if self.end == "question" else 92.0
        start, end = (-128.0, 56.0), (128.0, y)
        ridge = curve([start, (-92, 14), (-52, -46), (-4, -66), (44, -40), (92, y - 26), end], 30)
        shore = curve([start, (-104, 84), (-58, 108), (0, 114), (56, 110), (100, (y + 104) / 2 + 6), end], 30)
        return ridge, shore

    def draw_journey(self, v, t):
        p, end = self.p, self.end
        f, m = ride(p, .09, .80), step(p, .72, .93)
        ridge, shore = self.lines()
        x1, y1 = ridge[-1]
        day = v.pal.mix((.44, .66, .86), "background", .20), (.98, .88, .74)
        then = dict(question=((.60, .64, .72), (.86, .86, .88)), journey=((.24, .28, .50), (.96, .62, .42)), happy=((.42, .70, .92), (1.0, .84, .62)), sad=((.26, .30, .37), (.48, .52, .58)),
                    revelation=((.03, .04, .14), (.34, .28, .50)))[end]
        top, low = (v.pal.mix(a, b, m) for a, b in zip(day, then))
        dim = dict(question=.12, journey=.42, happy=0, sad=.45, revelation=.55)[end] * m      # how much darker the land gets
        shade = lambda c: v.pal.mix(c, (.05, .07, .16), dim)
        self.sky(v, top, low)
        if end == "revelation" and m > 0:
            nightsky.draw(v, self.chance[0], t, 0, m, most=5.6, size=1.5)
        sun = 1 - m if end in ("sad", "question") else 1
        sx, sy = -40 + 120 * f, -104 + (74 * step(p, .3, .95) if end == "journey" else 0)
        if end == "revelation":                                                  # it sets on the left: a full moon rises opposite to the sun
            sx, sy = 30 - 160 * step(p, 0, .84), -104 + 140 * step(p, .15, .84) ** 1.5
        self.shine(v, sx, sy, 100, (1.0, .92, .72), .85 * sun * (1 - m if end == "revelation" else 1))
        v.dot(sx, sy, 12, (1.0, .94, .74), sun)
        grey = v.pal.mix((1, 1, 1), (.36, .39, .45), m if end == "sad" else 0)
        self.clouds(v, t, grey, .55 * (1 - m if end == "revelation" else 1) + (.35 * m if end == "sad" else 0), ((-120, -104, 1), (-20, -120, .7), (90, -100, .9)))
        if end == "sad":
            self.clouds(v, t, grey, .9 * m, ((30, -112, 1.6), (130, -118, 1.5), (-70, -118, 1.5)))
        if end == "revelation" and m > 0:                                        # a great moon comes up behind the far hills
            mx, my = 128.0, 34 - 92 * step(p, .74, .99)
            self.shine(v, mx, my, 150, (1.0, .90, .70), .75 * m)
            v.dot(mx, my, 31, (1.0, .95, .82), m)
            for a, b, c in ((-9, -8, 8), (7, 4, 10), (-6, 13, 5), (13, -13, 4.5)):
                v.dot(mx + a, my + b, c, (.90, .84, .72), .55 * m)
        far = [(x, 6 - 30 * abs(math.sin(.019 * x + .4)) - 8 * math.sin(.05 * x)) for x in range(-190, 200, 8)]
        v.path([(-190, 150)] + far + [(190, 150)], 0, "main", 1, closed=True, fill=v.pal.mix(shade((.42, .54, .66)), top, .35))
        land = [(-190, 60), (-150, 57)] + list(ridge) + [(150, y1 + 1), (190, y1 - 2)]
        self.fade(v, [(-190, 150)] + land + [(190, 150)], (0, -66), (0, 130), [(0, shade((.56, .58, .44)), 1), (.55, shade((.40, .56, .30)), 1), (1, shade((.50, .60, .34)), 1)])
        for k in range(13):                                                      # trees between the two ways
            q = self.chance[40 + 4 * k:44 + 4 * k]
            x = -84 + 13 * k + 5 * q[0]
            up, down = (float(np.interp(x, np.asarray(w)[:, 0], np.asarray(w)[:, 1])) for w in (ridge, shore))
            y = up + (down - up) * (.34 + .42 * q[1])
            z = (6 + 5 * q[2]) * (.6 + .4 * (y + 60) / 160)
            if down - up > 46:
                v.path([(x, y), (x, y - 1.6 * z)], .28 * z, shade((.34, .24, .17)), 1)
                for a, b in ((-.5, -1.8), (.5, -1.9), (0, -2.6)):
                    v.dot(x + a * z + .4 * math.sin(.9 * t + k), y + b * z, .74 * z, shade(v.pal.mix((.24, .44, .22), "accent", .10 * q[3])), 1)
        # the water below the lower way
        edge = list(curve([(-190, 131), (-120, 125), (-58, 119), (0, 124), (56, 121), (120, 126), (190, 131)], 40))
        self.fade(v, [(-190, 150)] + edge + [(190, 150)], (0, 116), (0, 150), [(0, v.pal.mix(low, shade((.30, .50, .66)), .45), 1), (1, shade((.18, .36, .54)), 1)])
        for k in range(18):
            q = self.chance[200 + 3 * k:203 + 3 * k]
            x, y = (-180 + 360 * q[0] + 3 * t) % 370 - 185, 130 + 13 * q[1]
            v.path([(x - 6, y), (x + 6, y)], .8, (1, 1, 1), .35 * (.5 + .5 * math.sin(1.6 * t + 7 * q[2])))
        for way in (ridge, shore):
            v.path(way, 4.4, shade((.80, .70, .52)), 1, cap=True)
        if end == "question":                                                    # and beyond it, two ways again, into the mist
            for bend in (-15, 13):
                v.path(curve([(x1, y1), (x1 + 24, y1 + .4 * bend), (x1 + 60, y1 + 1.1 * bend)], 12), 4.4, shade((.80, .70, .52)), 1, cap=True)
        # the house where they set out
        x, y = -152.0, 57.0
        v.path(box(x, y - 13, 34, 26), 1, shade((.42, .32, .26)), 1, closed=True, fill=shade((.88, .82, .72)))
        v.path([(x - 22, y - 25), (x, y - 44), (x + 22, y - 25)], 1, shade((.36, .16, .14)), 1, closed=True, fill=shade((.66, .30, .22)))
        v.path(box(x + 9, y - 9, 9, 18), .8, shade((.28, .18, .12)), 1, closed=True, fill=shade((.44, .28, .18)))
        v.path(box(x - 7, y - 14, 10, 9), .8, shade((.28, .18, .12)), 1, closed=True, fill=(1.0, .88, .55), fill_a=.4 + .6 * dim)
        self.arrival(v, t, x1, y1, m, shade)
        # those two
        apart = dict(question=15, journey=7, happy=7, sad=14, revelation=7)[end]
        meet = step(f, .93, 1.0)
        for k, (way, who, coat) in enumerate(((ridge, self.who(2, 0), v.pal.mix("accent", (0, 0, 0), .08)), (shore, self.who(6, 1), v.pal.mix("main", (1, 1, 1), .12)))):
            x, y, gone = along(way, f)
            side = -1 if k == 0 else 1
            x += side * (5 * (1 - step(f, 0, .06)) + apart * meet)
            h = 33.0 - k
            walk = gone * .32 if 0 < f < 1 else 0
            swing = 3.6 * math.sin(walk)
            hands = [(-3.6 - swing, -.43 * h), (3.6 + swing, -.43 * h)]
            joy = step(p, .84, .90) if end == "happy" else 0
            if joy:
                up = -.95 * h - 1.5 * math.sin(5 * t + k)
                hands = [mid(hands[0], (-8, up), joy), mid(hands[1], (8, up), joy)]
            if end in ("journey", "revelation") and meet >= 1:                       # hand in hand
                hands[1 - k] = mid(hands[1 - k], (-side * apart, -.42 * h), step(p, .82, .87))
            look = 1 if f < 1 else dict(question=-side * -.6, sad=side * .8).get(end, -side * .8)
            person(v, x, y + 1 - (2.5 * abs(math.sin(5 * t + k)) if joy > .9 else 0), h, coat, who, hands, look=look, walk=walk)
        if end == "sad" and m > 0:
            v.lines([((x, y), (x - 2.2, y + 10)) for k in range(150) for q in [self.chance[k:k + 2]] for x, y in [(-190 + 384 * ((q[0] + .37 * k) % 1), -150 + 300 * ((q[1] + t * (1.2 + .3 * q[0])) % 1))]], .7, (.80, .86, .94), .45 * m)
        if end == "question" and m > 0:
            mist = (.90, .91, .94)
            self.fade(v, [(x1 + 22, -150), (190, -150), (190, 150), (x1 + 22, 150)], (x1 + 22 + 3 * math.sin(.3 * t), 0), (182, 0), [(0, mist, 0), (1, mist, .92 * m)])
        v.tick(journey.COUNT * f, 0, 0, ENDS[end], 1.0)

    def arrival(self, v, t, x, y, m, shade):
        """What stands where they meet"""
        end, wood = self.end, shade((.36, .25, .18))
        if end == "journey":
            v.path([(x + 26, y), (x + 26, y - 50), (x + 18, y - 54)], 2.2, shade((.20, .20, .24)), 1, cap=True)
            v.dot(x + 17, y - 51, 3.4, v.pal.mix((.55, .55, .55), (1.0, .90, .60), m), 1)
            v.glow(x + 17, y - 50, 62, .8 * m)
            v.path([(x + 32, y - 9), (x + 54, y - 9)], 3, wood, 1, cap=True)
            v.lines([((x + 35, y - 8), (x + 35, y + 1)), ((x + 51, y - 8), (x + 51, y + 1))], 2, wood, 1)
        elif end == "question":
            v.path([(x + 1, y + 1), (x + 1, y - 48)], 2.6, wood, 1, cap=True)
            for s, up, tone in ((-1, -44, "accent"), (1, -33, "main")):
                v.path([(x + 1 - 3 * s, y + up - 4), (x + 1 + 20 * s, y + up - 4), (x + 1 + 26 * s, y + up), (x + 1 + 20 * s, y + up + 4), (x + 1 - 3 * s, y + up + 4)], .8, wood, 1, closed=True, fill=shade(v.pal.mix(tone, "silver", .35)))
        elif end in ("happy", "sad"):
            leaf = v.pal.mix((.42, .60, .32), (1.0, .80, .86), m)
            tx = x + 34
            if end == "happy":
                self.tree(v, tx, y + 2, 78, 1, t, wood, leaf, 60)
                for k in range(22):                                                  # petals
                    q = self.chance[500 + 3 * k:503 + 3 * k]
                    g = (q[0] + t * (.10 + .06 * q[1])) % 1
                    v.path(put([(-2, 0), (0, -1.1), (2, 0), (0, 1.1)], tx - 60 * g + 60 * (q[2] - .4) + 5 * math.sin(3 * g + k), y - 66 + 74 * g, 2 * t + k), 0, "main", 1, closed=True, fill=(1.0, .84, .89), fill_a=m * min(1, 5 * (1 - g)))
                self.shine(v, x, y - 20, 90, (1.0, .93, .74), .6 * m)
            else:
                todo = [(tx, y + 2, -TAU / 4, 30.0, 0, 1)]                            # bare
                while todo:
                    a, b, w, long, deep, k = todo.pop()
                    c, d = a + long * math.cos(w), b + long * math.sin(w)
                    v.path([(a, b), (c, d)], 4.2 * .66 ** deep, wood, 1, cap=True)
                    if deep < 5:
                        todo += [(c, d, w + s * (.32 + .3 * self.chance[(5 * k + s) % 800]) + .02 * math.sin(t + k), long * .72, deep + 1, 2 * k + (s > 0)) for s in (-1, 1)]


def test():
    import colors
    import stage
    f = [ride(p) for p in np.linspace(0, 1, 500)]
    assert f == sorted(f) and f[0] == 0 and abs(f[-1] - 1) < 1e-9 and abs(ride(.45) - .5) < 1e-9, "they pass each other halfway"
    apart = min(math.dist(on(s, aside(s)), on(1 - s, -aside(1 - s))) for s in np.linspace(0, 1, 400))
    assert apart >= 2 * ASIDE - 1e-6 and aside(0) == aside(1) == aside(.3) == 0, ("two cars never touch, and there is one track beside the loop", apart)
    pal, heard = stage.Palette(colors.scheme("deep-water")), {}
    for what, end in [("funicular", "journey")] + [("journey", e) for e in ENDS]:
        q = Ways(dict(what=what, end=end), Rng(3))
        if what == "journey":
            over, under = q.lines()
            assert np.allclose(over[0], under[0]) and np.allclose(over[-1], under[-1], atol=1e-6), "from one place to one place"
            assert (over[-1][1] < over[0][1]) == (end == "question"), "as in the sound: a question ends higher, a journey lower"
            gap = [along(under, s)[1] - along(over, s)[1] for s in np.linspace(0, 1, 41)]
            assert .3 < np.argmax(gap) / 40 < .7 and max(gap) > 120, "farthest apart about halfway"
        ticks = []
        for t in np.linspace(0, 1.4 * q.seconds, 60):
            s = cairo.ImageSurface(cairo.FORMAT_RGB24, 240, 200)
            v = stage.View(cairo.Context(s), pal, 120, 100, 0, 0, .6, 1)
            v.tick = lambda count, x, y, kind, a=1.0, **more: ticks.append((count, kind))
            q.draw(v, float(t), min(1, t / q.seconds))
            assert (v.ox, v.oy) == (120, 100) and np.frombuffer(s.get_data(), np.uint8).reshape(200, -1, 4)[..., :3].std() > 3, (what, t)
        assert ticks[0][0] == 0 and abs(ticks[-1][0] - 8) < 1e-9 and ticks == sorted(ticks)
        heard[what, end] = ticks[0][1]
    for what in ("funicular", "journey"):
        q, ticks = Ways(dict(what=what), Rng(3)), []
        q.listen = 4.0, 13.0
        for t in np.linspace(0, q.seconds, 400):
            v = stage.View(cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 24, 20)), pal, 12, 10, 0, 0, .06, 1)
            v.tick = lambda count, x, y, kind, a=1.0, **more: ticks.append((float(t), count))
            q.draw(v, float(t), t / q.seconds)
        assert all((c < .02 or t > 4) and (c > 7.98 or t < 11.4) for t, c in ticks) and ticks[-1][1] > 7.999, "all of it while nobody speaks"
    assert set(heard.values()) == {"swap", *journey.KINDS} and Ways.wrong(dict(what="journey", end="x")) and not Ways.wrong(dict(what="journey", end="sad"))
    print("ways all right")


if __name__ == "__main__":
    test()
