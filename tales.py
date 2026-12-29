"""The picture "tale": figures of fairy tales, for stories, imagination, courage and wonder.

  book       a book opens, and out of it rise a castle, a dragon, a pegasus, a knight, a dwarf, an orc, a prince and a princess
  dragon     it breathes fire at a small knight, who holds the shield; the fire ends, the sword is laid down, and the dragon lowers its head to be stroked
  pegasus    flies over the clouds, with somebody on its back
  knights    two knights ride at each other with their lances; one shield breaks, and they greet each other
  royal      a prince and a princess dance in a hall
  dwarf      cuts gems out of a mountain, blow by blow
  orc        an orc and a dwarf fight on a bridge, until they are tired and give each other the hand

  python3 tales.py       tests
"""
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import body, fire, flicker, joint, window
from rng import Rng
from stage import pink, step
from work import Gesture, mid, put

TAU = 2 * math.pi


def curve(points, n=40):
    """A smooth line through the points (Catmull and Rom)"""
    p = np.array([points[0], *points, points[-1]], float)
    out = []
    for s in np.linspace(0, len(points) - 1 - 1e-9, n):
        i, f = int(s), s % 1
        a, b, c, d = p[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(out)


def tube(v, line, wide, color, a=1.0, edge=None):
    """A body along a line; wide: its width at some places of it"""
    line = np.asarray(line, float)
    along = np.gradient(line, axis=0)
    along /= np.maximum(1e-9, np.hypot(*along.T))[:, None]
    half = np.interp(np.linspace(0, 1, len(line)), np.linspace(0, 1, len(wide)), wide)[:, None] / 2
    out = np.stack([-along[:, 1], along[:, 0]], 1) * half
    v.path([tuple(q) for q in np.concatenate([line + out, (line - out)[::-1]])], .6, edge or color, a, closed=True, fill=color, fill_a=a)
    return along


def gallop(k, phase):
    """Where a hoof is, relative to its shoulder or hip: on the ground it goes back evenly, in the air forward -> (x, how high)"""
    f = (phase + (.0, .12, .52, .64)[k]) % 1
    if f < .42:
        return 15 - 30 * f / .42, 0.0
    q = (f - .42) / .58
    return -15 + 30 * step(q, 0, 1), 11 * math.sin(math.pi * q)


def horse(v, x, y, z, phase, color, face=1, wings=None, fly=0.0, a=1.0, mane="silver", cloth=None):
    """y: the ground; its shoulder is about 48 z high. wings: -1 .. 1. -> the saddle"""
    lift = 3.0 * math.sin(TAU * phase + 1) * (1 - .6 * fly)
    tilt = .05 * math.sin(TAU * phase) - .12 * fly
    to = lambda q: [(x + face * z * p, y + z * (h - lift)) for p, h in put(q, 0, -42, tilt)]
    dark = v.pal.mix(color, (0, 0, 0), .28)
    tail = [(-27, -6), (-38 - 4 * fly, -6 + 2 * math.sin(TAU * phase)), (-48 - 6 * fly, 6 + 5 * math.sin(TAU * phase + 1) - 8 * fly), (-52 - 8 * fly, 18 - 12 * fly)]
    tube(v, to(curve(tail, 14)), [5 * z, 9 * z, 6 * z, 1 * z], v.pal.mix(mane, color, .15), a)

    def leg(k):
        front = k >= 2
        root = (20, 2) if front else (-20, 0)
        root = (root[0] + (2 if k % 2 else -2), root[1])
        dx, up = gallop(k, phase)
        if fly > 0:
            dx, up = dx * (1 - fly) + fly * ((14 if front else -20) + 6 * math.sin(TAU * phase + k)), up * (1 - fly) + fly * (17 if front else 8)
        ground = 42 + lift
        knee, hoof = joint(root, (root[0] + dx, ground - up - 2), 21.5, 1 if not front else -1)
        tone = dark if k % 2 == 0 else color
        v.path(to([root, knee]), 8.5 * z, tone, a, cap=True)
        v.path(to([knee, hoof]), 5 * z, tone, a, cap=True)
        v.path(to([hoof, (hoof[0] + 2.5, hoof[1] + 1)]), 5.4 * z, v.pal.mix(dark, (0, 0, 0), .5), a, cap=True)
    leg(0), leg(2)
    if wings is not None:
        wing(v, to, wings, v.pal.mix(color, "steel", .35), 1, a)
    tube(v, to(curve([(-30, -2), (-20, -4), (0, 0), (18, -3), (28, -2)], 24)), [10 * z, 25 * z, 24 * z, 25 * z, 12 * z], color, a)
    nod = 2 * math.sin(TAU * phase + .5)
    neck = curve([(18, -2), (29, -18), (37, -32 + nod)], 14)
    tube(v, to(neck), [24 * z, 15 * z, 11 * z], color, a)
    head = curve([(33, -35 + nod), (41, -33 + nod), (54, -21 + nod)], 10)
    tube(v, to(head), [9 * z, 13 * z, 7 * z], color, a)
    v.path(to([(34, -39 + nod), (35, -47 + nod), (39, -39 + nod)]), 0, color, 1, closed=True, fill=color, fill_a=a)
    v.dot(*to([(43, -33 + nod)])[0], 1.4 * z, (.06, .05, .05), a)
    hair = [(35, -41 + nod)] + [(29 - 12 * q - 5 * math.sin(TAU * phase - 3 * q) * q, -38 + nod + 32 * q) for q in np.linspace(.1, 1, 9)] + [(20, -7), (32, -26)]
    v.path(to(hair), 0, mane, 1, closed=True, fill=mane, fill_a=a)
    if cloth is not None:
        v.path(to([(-16, -11), (14, -11), (16, 13), (-20, 13)]), .8 * z, "accent", a, closed=True, fill=cloth, fill_a=a)
    leg(1), leg(3)
    if wings is not None:
        wing(v, to, wings, color, 0, a)
    return to([(-3, -13)])[0], to


def wing(v, to, flap, color, far, a):
    """Feathers"""
    root = (10 + 5 * far, -8)
    beat = 1.15 * flap + .30
    for k in range(9, -1, -1):
        w = beat * (.62 + .38 * k / 9) + .10 * k - .32
        long = (34 + 40 * (k / 9) ** .8) * (1 - .10 * far)
        end = (root[0] - long * math.cos(w), root[1] - long * math.sin(w))
        side = (root[0] - .55 * long * math.cos(w - .22), root[1] - .55 * long * math.sin(w - .22))
        tone = v.pal.mix(color, "background", .05 + .022 * (9 - k))
        v.path(to([root, side, end, (root[0] - .6 * long * math.cos(w + .10), root[1] - .6 * long * math.sin(w + .10))]), .35, "steel", .7 * a, closed=True, fill=tone, fill_a=a)


def dragon(v, t, x, y, z, color, belly, flap, head, face=-1, a=1.0, jaw=0.0, calm=0.0):
    """It sits at (x, y); head: where the head is, in its own units (x forward). -> the mouth"""
    to = lambda q: [(x + face * z * p, y + z * h) for p, h in q]
    dark = v.pal.mix(color, (0, 0, 0), .35)
    sway = 6 * math.sin(.9 * t)

    def fold(far):
        root = (-2 - 6 * far, -62)
        w = .55 * flap
        elbow = (root[0] - 22 + 8 * far, root[1] - 44 - 22 * w)
        tips = [(elbow[0] + 34 - 10 * far, elbow[1] - 22 - 14 * w), (elbow[0] - 34, elbow[1] - 22 - 18 * w), (elbow[0] - 62, elbow[1] + 16 - 12 * w), (elbow[0] - 50, elbow[1] + 56 - 6 * w)]
        skin = [root, elbow]
        for p, q in zip(tips, tips[1:]):
            skin += [p] + [tuple((1 - f) ** 2 * np.array(p) + 2 * f * (1 - f) * (np.array(mid(p, q, .5)) * .62 + np.array(elbow) * .38) + f * f * np.array(q)) for f in (.25, .5, .75)]
        skin += [tips[-1], (-14, -40)]
        tone = v.pal.mix(belly, color, .35 + .3 * far)
        v.path(to(skin), .8 * z, dark, a, closed=True, fill=tone, fill_a=a)
        for q in tips:
            v.path(to([elbow, q]), 2.4 * z, dark, a, cap=True)
        v.path(to([root, elbow]), 6 * z, dark if far else color, a, cap=True)
    fold(1)
    tail = curve([(-16, -14), (-44, -4), (-74, -8 + .5 * sway), (-92, -26 + sway), (-84, -44 + sway)], 30)
    tube(v, to(tail), [30 * z, 20 * z, 12 * z, 7 * z, 2 * z], color, a)
    q = tail[-1]
    v.path(to([(q[0] - 7, q[1] + 2), (q[0] + 3, q[1] - 14), (q[0] + 9, q[1] + 4)]), 0, dark, 1, closed=True, fill=dark, fill_a=a)
    breath = 1.5 * math.sin(1.6 * t)
    v.path(to([(p, h) for p, h in arc(-4, -34, 28 + breath, n=33, q=1.15)]), 0, color, 1, closed=True, fill=color, fill_a=a)
    neck = curve([(4, -52), (24, -70), (mid((24, -70), head, .55)[0] - 7, mid((24, -70), head, .55)[1] - 8 * (1 - calm)), head], 26)
    along = tube(v, to(neck), [36 * z, 24 * z, 17 * z, 14 * z], color, a)
    tube(v, to(curve([(10, -12), (16, -34), (20, -54), (neck[12][0] + 4, neck[12][1] + 3)], 18)), [14 * z, 20 * z, 14 * z, 4 * z], belly, a)
    for k in range(2, 25, 3):                                            # the crest
        p, d = neck[k], (neck[k + 1] - neck[k - 1])
        d = d / max(1e-6, math.hypot(*d))
        out = np.array([d[1], -d[0]])
        w = 17 - 9 * k / 25
        v.path(to([tuple(p + out * w * .8 - d * 4), tuple(p + out * (w * .8 + 8) - d * 5), tuple(p + out * w * .8 + d * 4)]), 0, dark, 1, closed=True, fill=dark, fill_a=a)
    for far, px in ((1, 14), (0, -10)):                                  # legs
        v.path(to([(px, -22), (px + 12, -8), (px + 4, 0)]), 15 * z, dark if far else v.pal.mix(color, (0, 0, 0), .12), a, cap=True)
        for k in range(3):
            v.path(to([(px + 6 + 4 * k, 2), (px + 12 + 4 * k, 5)]), 3.4 * z, "silver", a, cap=True)
    hx, hy = head
    low = .5 * calm
    h = lambda q: to([(hx + i, hy + j) for i, j in put(q, 0, 0, low)])
    v.path(h([(-4, 3), (12, 5 + 6 * jaw), (31, 4 + 12 * jaw), (28, 8 + 12 * jaw), (6, 11 + 5 * jaw), (-8, 8)]), 0, dark, 1, closed=True, fill=dark, fill_a=a)
    v.path(h([(-10, -7), (2, -13), (14, -10), (24, -7), (33, -7), (36, -1), (30, 4), (10, 5), (-8, 8)]), .6 * z, dark, a, closed=True, fill=color, fill_a=a)
    for k in range(4):
        v.path(h([(14 + 5 * k, 4), (16.5 + 5 * k, 8.5), (18 + 5 * k, 4)]), 0, "text", 1, closed=True, fill=(.96, .95, .9), fill_a=a)
    for s in (0, 6):
        v.path(h([(-6 + s, -9), (-20 + s, -21), (-1 + s, -13)]), 0, "silver", 1, closed=True, fill="silver", fill_a=a)
    if calm > .6 or math.sin(.7 * t) > .985:
        v.path(h([(6, -6), (10, -4.6), (14, -6)]), 1.4 * z, (.05, .04, .04), a)
    else:
        v.path(h([(5, -5), (10, -9), (15, -5), (10, -3)]), 0, "accent", 1, closed=True, fill=v.pal.mix("accent", "text", .3), fill_a=a)
        v.path(h([(10, -8.4), (10, -3.6)]), 1.7 * z, (.05, .04, .04), a)
    v.dot(*h([(32, -4)])[0], 1.1 * z, (.05, .04, .04), a)
    fold(0)
    return h([(34, 5)])[0]


class Tale(Gesture):
    """Figures of fairy tales: book (a book opens and all of them rise from it), dragon (a small knight stands the fire, and they become friends), pegasus (a rider on a winged horse above the clouds), knights (a joust), royal (a prince and a princess dance), dwarf (digs for gems), orc (an orc and a dwarf fight, then shake hands)"""
    about = "stories, fairy tales, fantasy, imagination, childhood, telling (book); a great danger, courage, making peace (dragon); freedom, inspiration, dreams (pegasus); competition, honor (knights); a happy end, romance (royal); patient work, treasures (dwarf); conflict and reconciliation (orc)"
    options = dict(what="book")
    WHATS = ["book", "dragon", "pegasus", "knights", "royal", "dwarf", "orc"]

    def night(self, v, t, ground, tone=.16, moon=(-120, -92)):
        for k in range(70):
            v.dot(-184 + 368 * self.chance[2 * k], -146 + 200 * self.chance[2 * k + 1], .4 + .6 * self.chance[k + 300], "text", .35 + .3 * math.sin(1.3 * t + k))
        if moon:
            v.glow(*moon, 62, .35, "text")
            v.dot(*moon, 15, v.pal.mix("accent", "text", .7), .95)
        for k in range(2):
            line = [(x, ground - 14 + 12 * k - (46 - 18 * k) * abs(math.sin(.021 * x + 1.9 * k) * .6 + .4 * math.sin(.05 * x + k))) for x in np.linspace(-184, 184, 70)]
            v.path([(-184, 146)] + line + [(184, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", tone + .08 * k))
        v.path([(-184, ground), (184, ground), (184, 146), (-184, 146)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", "steel", .35))

    def castle(self, v, x, y, z, t, a=1.0, grow=1.0):
        stone = v.pal.mix("steel", "main", .35)
        for px, w, h in ((-40, 22, 74), (40, 22, 74), (-18, 18, 100), (20, 20, 116), (0, 64, 46)):
            h = h * grow
            v.rects([(x + (px - w / 2) * z, y - h * z, w * z, h * z)], v.pal.mix(stone, (0, 0, 0), .10 if px else .22), a)
            if px == 0:
                v.rects([(x + (q - 3) * z, y - (h + 5) * z, 6 * z, 5 * z) for q in range(-28, 32, 11)], v.pal.mix(stone, (0, 0, 0), .22), a)
                continue
            top = y - h * z
            v.path([(x + (px - w * .66) * z, top), (x + px * z, top - 30 * z * grow), (x + (px + w * .66) * z, top)], 0, "accent", 1, closed=True, fill=v.pal.mix("accent", (0, 0, 0), .2), fill_a=a)
            v.path([(x + px * z, top - 30 * z * grow), (x + px * z, top - 40 * z * grow)], .8 * z, "silver", a)
            v.path([(x + px * z, top - 40 * z * grow), (x + (px + 10) * z, top - (37 + 1.5 * math.sin(3 * t + px)) * z * grow), (x + px * z, top - 34 * z * grow)], 0, "light", 1, closed=True, fill="light", fill_a=a)
            v.rects([(x + (px - 2) * z, top + 12 * z, 4 * z, 7 * z)], "accent", a * grow)
        v.path([(x - 8 * z, y), (x - 8 * z, y - 16 * z)] + arc(x, y - 16 * z, 8 * z, math.pi, TAU, 1) + [(x + 8 * z, y)], 0, "accent", 1, closed=True, fill=(.12, .08, .06), fill_a=a)

    def rider(self, v, x, y, z, phase, face, who, coat, lance=None, plume="accent", a=1.0, horse_="silver", cloth=None):
        """A knight on a horse. lance: its angle, or None -> the point of it"""
        seat, _ = horse(v, x, y, z, phase, horse_, face, mane=v.pal.mix(horse_, (0, 0, 0), .5), cloth=cloth or coat, a=a)
        h = 66 * z
        steel = v.pal.mix("silver", "steel", .25)
        hip = (seat[0], seat[1] - 2 * z)
        hand = (hip[0] + face * .17 * h, hip[1] - .14 * h)
        got = body(v, hip, h, steel, who, [(hip[0] + face * .22 * h, hip[1] - .06 * h), hand], [(hip[0] + face * .10 * h, hip[1] + .36 * h)] * 2, lean=.10 * face, face=face, turn=.4, knees=(-face, -face), a=a, legs=v.pal.mix(steel, (0, 0, 0), .25))
        self.helmet(v, got, face, steel, plume, a)
        if lance is None:
            return got
        c, s = math.cos(lance), math.sin(lance)
        end = (hand[0] + face * 78 * z * c, hand[1] - 78 * z * s)
        back = (hand[0] - face * 24 * z * c, hand[1] + 24 * z * s)
        v.path([back, hand, end], 2.6 * z, coat, a, cap=True)
        v.path([mid(hand, end, .06), mid(hand, end, .13)], 7 * z, "silver", a)
        return end

    def helmet(self, v, got, face, steel, plume, a=1.0):
        (hx, hy), r = got["head"], got["r"]
        v.path(arc(hx, hy, 1.22 * r, math.pi * .95, TAU + .15, 1.05, n=21) + [(hx + 1.1 * r, hy + 1.0 * r), (hx - 1.1 * r, hy + 1.0 * r)], .5, "text", .8 * a, closed=True, fill=steel, fill_a=a)
        v.path([(hx + face * .2 * r, hy - .1 * r), (hx + face * 1.2 * r, hy - .1 * r)], .34 * r, (.05, .05, .07), a)
        v.path(curve([(hx, hy - 1.2 * r), (hx - face * .8 * r, hy - 2.1 * r), (hx - face * 2.2 * r, hy - 1.5 * r)], 10).tolist(), .75 * r, plume, a, cap=True)

    def crown(self, v, got, a=1.0):
        (hx, hy), r = got["head"], got["r"]
        gold = v.pal.mix((.96, .78, .28), "accent", .2)
        y = hy - .85 * r
        v.path([(hx - .8 * r, y), (hx - .9 * r, y - .8 * r), (hx - .4 * r, y - .35 * r), (hx, y - .95 * r), (hx + .4 * r, y - .35 * r), (hx + .9 * r, y - .8 * r), (hx + .8 * r, y)], .4, gold, a, closed=True, fill=gold, fill_a=a)

    def small(self, v, x, y, h, t, hands, face=1, a=1.0, step_=0.0, coat="accent"):
        """A dwarf: short, broad, with a beard and a pointed hat"""
        who = self.who(6, 0, "old")
        hip = (x, y - .34 * h)
        big = 1.45 * h
        feet = [(x - .13 * h - .06 * h * step_, y - 1), (x + .13 * h + .06 * h * step_, y - 1)]
        s, c = who[0], v.pal.mix(coat, (0, 0, 0), .12)
        for q in feet:
            v.path([(hip[0] + .4 * (q[0] - x), hip[1]), q], .17 * h, v.pal.mix(c, (0, 0, 0), .45), a, cap=True)
            v.path([q, (q[0] + face * .09 * h, q[1])], .10 * h, (.16, .11, .08), a, cap=True)
        arms = []
        for k, q in enumerate(hands):
            root = (x + (-1, 1)[k] * .16 * h, hip[1] - .28 * h)
            arms.append((root, *joint(root, q, .24 * h, ((-.45, .9), (.45, .9))[k])))
        v.path([(x, hip[1] - .26 * h), (x, hip[1])], .44 * h, c, a, cap=True)
        v.path([(x - .22 * h, hip[1] - .01 * h), (x + .22 * h, hip[1] - .01 * h)], .07 * h, (.18, .12, .08), a)
        v.dot(x + face * .02 * h, hip[1] - .01 * h, .05 * h, "silver", a)
        hx, hy, r = x + face * .03 * h, hip[1] - .50 * h, .155 * h
        beard = v.pal.mix(who[1], "silver", .5) if sum(who[1]) < 1.4 else who[1]
        v.dot(hx, hy, r, s, a)
        v.path([(hx - 1.05 * r, hy), (hx + 1.05 * r, hy), (hx + .9 * r, hy + 1.5 * r), (hx + .2 * r * math.sin(2 * t), hy + 2.5 * r), (hx - .9 * r, hy + 1.5 * r)], 0, beard, 1, closed=True, fill=beard, fill_a=a)
        v.path(arc(hx + face * .3 * r, hy + .38 * r, .42 * r, 0, math.pi, .5, n=9), .16 * r, s, a)
        v.dot(hx + face * .42 * r, hy + .05 * r, .30 * r, v.pal.mix(s, (.8, .3, .2), .25), a)
        for q in (-.05, .75):
            v.dot(hx + face * q * r, hy - .25 * r, .11 * r, (.05, .04, .04), a)
        v.path([(hx - 1.15 * r, hy - .45 * r), (hx + 1.15 * r, hy - .45 * r), (hx - face * (.5 + .1 * math.sin(1.7 * t)) * r, hy - 2.7 * r)], 0, "main", 1, closed=True, fill=v.pal.mix("main", (0, 0, 0), .1), fill_a=a)
        for root, e, q in arms:
            v.path([root, e, q], .13 * h, v.pal.mix(c, (0, 0, 0), .15), a, cap=True)
            v.dot(*q, .070 * h, s, a)
        return [q[2] for q in arms]

    def tool(self, v, a, b, kind, z, alpha=1.0):
        """From the hand a towards b: an axe, a pick or a club"""
        w = math.atan2(b[1] - a[1], b[0] - a[0])
        at = lambda q: put(q, *a, w, z)
        steel = v.pal.mix("silver", "text", .3)
        if kind == "club":
            v.path(at([(-8, -2), (18, -3), (42, -8), (50, 0), (42, 8), (18, 3), (-8, 2)]), .6, "steel", alpha, closed=True, fill=self.wood(v, .25), fill_a=alpha)
            for k in range(5):
                v.dot(*at([(28 + 5 * k, (-5, 4, -1, 6, -4)[k])])[0], 1.5 * z, "silver", alpha)
            return
        v.path(at([(-10, 0), (38, 0)]), 3 * z, self.wood(v, .1), alpha, cap=True)
        if kind == "axe":
            v.path(at([(28, 0), (25, 15), (33, 18), (42, 14), (37, 0)]), .6, "text", alpha, closed=True, fill=steel, fill_a=alpha)
        else:
            v.path(at([(37 - 6 * (q / 20) ** 2, q) for q in range(-20, 21, 4)]), 3.6 * z, steel, alpha, cap=True)

    def ogre(self, v, x, y, h, t, hands, face, a=1.0, calm=0.0):
        """An orc: green, broad, with tusks"""
        green = v.pal.mix((.42, .55, .28), "background", .08)
        leather = v.pal.mix((.40, .26, .16), "background", .1)
        hip = (x, y - .44 * h)
        for s in (-1, 1):
            v.path([(x + s * .07 * h, hip[1]), (x + s * .13 * h, y - .22 * h), (x + s * .13 * h, y - 2)], .13 * h, v.pal.mix(leather, (0, 0, 0), .3), a, cap=True)
            v.path([(x + s * .13 * h, y - 2), (x + s * .13 * h + face * .06 * h, y - 2)], .08 * h, (.12, .09, .07), a, cap=True)
        arms = []
        for k, q in enumerate(hands):
            root = (x + (-1, 1)[k] * .15 * h, hip[1] - .30 * h)
            arms.append((root, *joint(root, q, .21 * h, ((-.45, .9), (.45, .9))[k])))
        v.path([(x - .20 * h, hip[1] - .34 * h), (x + .20 * h, hip[1] - .34 * h), (x + .12 * h, hip[1]), (x - .12 * h, hip[1])], .06 * h, leather, a, closed=True, fill=leather, fill_a=a)
        v.path([(x - .20 * h, hip[1] - .34 * h), (x + .11 * h, hip[1])], .035 * h, "silver", .8 * a)
        hx, hy, r = x + face * .05 * h, hip[1] - .47 * h, .095 * h
        for s in (-1, 1):
            v.path([(hx + s * .7 * r, hy - .5 * r), (hx + s * 1.9 * r, hy - 1.0 * r), (hx + s * .8 * r, hy + .3 * r)], 0, green, 1, closed=True, fill=green, fill_a=a)
        v.dot(hx, hy, 1.05 * r, green, a)
        v.path([(hx - .5 * r + face * .3 * r, hy + .65 * r), (hx + .5 * r + face * .3 * r, hy + .65 * r)], 1.0 * r, green, a, cap=True)
        m = hx + face * .35 * r
        v.path([(m - .6 * r, hy + (.62 - .1 * calm) * r), (m, hy + (.55 + .3 * calm) * r), (m + .6 * r, hy + (.62 - .1 * calm) * r)], .13 * r, (.12, .08, .05), a)
        for s in (-1, 1):
            v.path([(m + s * .42 * r, hy + .7 * r), (m + s * .50 * r, hy + .12 * r), (m + s * .24 * r, hy + .7 * r)], 0, "text", 1, closed=True, fill=(.96, .93, .82), fill_a=a)
            v.dot(m + s * .38 * r, hy - .15 * r, .13 * r, "accent", a)
            v.path([(m + s * .65 * r, hy - (.55 + .0 * calm) * r), (m + s * .1 * r, hy - (.28 + .25 * calm) * r)], .15 * r, v.pal.mix(green, (0, 0, 0), .5), a)
        for root, e, q in arms:
            v.path([root, e, q], .10 * h, green, a, cap=True)
            v.dot(*q, .060 * h, green, a)
        return [q[2] for q in arms]

    def draw_dragon(self, v, t):
        with window(v):
            self.see_dragon(v, t)

    def see_dragon(self, v, t):
        p, ground = self.p, 108.0
        self.night(v, t, ground)
        self.castle(v, -118, ground - 12, .52, t, .8)
        breath = step(p, .20, .25) * (1 - step(p, .50, .56))
        calm = step(p, .62, .78)
        color = v.pal.mix((.62, .20, .18), "main", .25)
        x0, z = 96.0, 1.12
        kx = -78 + 62 * step(p, .60, .74)
        rear = step(p, .12, .19) * (1 - step(p, .22, .26))
        high = (48 - 20 * rear + 4 * math.sin(.8 * t), -106 - 14 * rear + 3 * math.sin(1.1 * t))
        head = mid(mid(high, (56, -72), breath), (62, -28 + 1.5 * math.sin(1.6 * t)), calm)
        flap = (.5 * math.sin(1.7 * t) + .5 * breath) * (1 - calm) - .5 * calm
        mouth = dragon(v, t, x0, ground + 2, z, color, v.pal.mix("accent", "background", .25), flap, head, jaw=max(breath, .5 * rear), calm=calm)
        shield = (kx + 19, ground - 36)
        if breath > 0:                                                   # the fire, which parts at the shield
            v.glow(*mouth, 70, .6 * breath)
            v.glow(*shield, 80, .8 * breath)
            for k in range(90):
                f = (t * 1.5 + k / 90 + .3 * self.chance[k]) % 1
                q = mid(mouth, shield, min(1, f / .72))
                wide = 2 + 15 * f
                side = (self.chance[90 + k] - .5) * 2
                y = q[1] + side * wide + 5 * flicker(t, k) * f
                x = q[0]
                if f > .72:
                    g = (f - .72) / .28
                    x, y = shield[0] + 4 - 58 * g, shield[1] + (1 if side > 0 else -1) * (17 + 24 * g * (1 if side < 0 else .55)) + 4 * flicker(t, k)
                tone = v.pal.mix(v.pal.mix((1, .95, .65), "accent", .2 + .6 * f), (.75, .15, .05), max(0, 1.6 * f - .8))
                v.dot(x, y, 3 + 7 * math.sin(math.pi * min(1, f + .12)), tone, .50 * breath * (1 - max(0, f - .8) * 4))
        steel = v.pal.mix("silver", "steel", .25)
        h = 74
        hip = (kx, ground - .47 * h + 5 * breath)
        stroke = step(p, .78, .84)
        sword = 1 - step(p, .56, .62)
        nose = (mouth[0] - 2, mouth[1] - 9)
        left = mid(mid((kx + 14, ground - 36), (kx - 12, ground - 28), step(p, .56, .64)), (kx - 10, ground - 30), stroke)
        right = mid(mid((kx - 15, ground - 48), (kx + 8, ground - 26), 1 - sword), (nose[0] - 2 + 3 * math.sin(2.4 * t), nose[1] - 1 + 2 * math.cos(2.4 * t)), stroke)
        walk = math.sin(TAU * 2.5 * step(p, .60, .74)) * 9 * (0 < step(p, .60, .74) < 1)
        got = body(v, hip, h, steel, self.who(0), [right, left], [(kx - 9 - walk, ground), (kx + 8 + walk, ground)], face=1, turn=.6, lean=.14 * breath, knees=(-1, -1), legs=v.pal.mix(steel, (0, 0, 0), .25))
        helmet = 1 - step(p, .60, .62)
        if helmet > 0:
            self.helmet(v, got, 1, steel, "accent", helmet)
        rx, ry = got["hands"][0]
        if sword > 0:
            tip = put([(0, -36)], rx, ry, -.35 + .1 * math.sin(2 * t))[0]
            v.path([(rx, ry), tip], 2.8, "text", sword, cap=True)
            v.path(put([(-6, -5), (6, -5)], rx, ry, -.35), 2.2, "accent", sword)
        else:
            v.path([(-92, ground + 5), (-56, ground + 7)], 2.8, "text", .9, cap=True)
        sx, sy = got["hands"][1]
        up = 1 - step(p, .56, .64)
        if up > 0:
            q = [(5, -15), (7, 0), (5, 15), (0, 19), (-3, 14), (-4, 0), (-3, -15)]
            v.path(put(q, sx + 5, sy, 0), 1.4, "accent", up, closed=True, fill="main", fill_a=up)
        if stroke > 0:
            for k in range(5):
                f = (.22 * t + k / 5) % 1
                x, y = nose[0] + 8 * math.sin(5 * f + k), nose[1] - 8 - 56 * f
                v.path(put([(3.5 * math.sin(w) ** 3, -3.2 * math.cos(w) + 1.3 * math.cos(2 * w)) for w in np.linspace(0, TAU, 21)], x, y), 0, "accent", 1, closed=True, fill="accent", fill_a=stroke * math.sin(math.pi * f))

    def draw_pegasus(self, v, t):
        with window(v):
            self.see_pegasus(v, t)

    def see_pegasus(self, v, t):
        self.night(v, t, 168, .10, (112, -84))
        for layer in range(3):                                           # clouds go by
            for k in range(6):
                x = (self.chance[10 * layer + k] * 80 + 84 * k - t * (9 + 16 * layer)) % 500 - 250
                y = 62 + 26 * layer + 12 * self.chance[40 + 10 * layer + k]
                for j in range(5):
                    v.dot(x + 17 * (j - 2), y - 9 * math.sin(math.pi * (j + .7) / 5.4), 15 + 5 * self.chance[(7 * k + j) % 90], v.pal.mix("background", v.pal.mix("main", "text", .35), .22 + .13 * layer), .9)
            if layer == 1:
                beat = TAU * t / 1.5
                x, y = -8 + 26 * pink(.25 * t), 26 - 6 * math.sin(beat - .8) + 18 * pink(.2 * t, 3)
                white = (.95, .94, .97) if v.pal.dark else (.99, .98, .96)
                v.glow(x, y - 40, 120, .30)
                seat, to = horse(v, x, y, 1.5, t / 2.4, white, 1, wings=math.sin(beat), fly=1.0, mane=v.pal.mix("accent", "text", .25))
                h = 88
                hold = to([(24, -20)])[0]
                got = body(v, (seat[0] + 5, seat[1] - 2), h, "accent", self.who(1), [hold, (hold[0] - 3, hold[1] + 3)], [(seat[0] + 12, seat[1] + 34), (seat[0] + 10, seat[1] + 34)], lean=.22, face=1, turn=.4, knees=(-1, -1))
                cape = [(-12 - 40 * q, 0 - 6 * math.sin(2.5 * q + 4 * t) * q + 26 * q) for q in np.linspace(0, 1, 8)]
                nx, ny = got["neck"]
                v.path([(nx - 2, ny + 4)] + [(nx + a + 8, ny + b + 2) for a, b in cape] + [(nx + a + 12, ny + b + 20 - 6 * k / 8) for k, (a, b) in enumerate(cape[::-1])], 0, "main", 1, closed=True, fill="main", fill_a=.95)
                for k in range(14):                                      # stars that it leaves
                    f = (t * .35 + self.chance[100 + k]) % 1
                    v.spark(x - 60 - 130 * f, y - 30 + 50 * (self.chance[120 + k] - .5) + 20 * f, math.sin(math.pi * f) * .8, .7)

    def draw_knights(self, v, t):
        with window(v):
            self.see_knights(v, t)

    def see_knights(self, v, t):
        p, ground = self.p, 104.0
        self.night(v, t, ground - 34, .16, None)
        for k in range(23):                                              # those who watch
            x = -178 + 16.2 * k
            hop = 4 * abs(math.sin(5 * t + k)) * step(p, .44, .48) * (1 - .6 * step(p, .7, .9))
            skin, hair, _ = self.who(k)
            v.path([(x, 62 - hop), (x, 74 - hop)], 13, v.pal.mix(("main", "accent", "light")[k % 3], "background", .5), 1, cap=True)
            v.dot(x, 48 - hop, 5.6, v.pal.mix(hair, "silver", .2), 1)
            v.dot(x + .6, 49.5 - hop, 4.7, skin, 1)
        for k in range(12):                                              # flags
            x = -176 + 32 * k
            v.path([(x, 60), (x, 14)], 1.4, "silver", .8)
            v.path([(x, 14), (x + 15, 19 + 2 * math.sin(4 * t + k)), (x, 25)], 0, "accent", 1, closed=True, fill=("accent", "main")[k % 2])
        v.path([(-184, 82), (184, 82)], 5, self.wood(v, .1), 1)
        v.path([(-184, ground - 22), (184, ground - 22), (184, 146), (-184, 146)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", (.42, .33, .20), .5))
        hit = .46
        if p < hit:
            far = 150 * (1 - (p / hit) ** 1.35) + 45
        else:
            far = 45 - 215 * step_even((p - hit) / .20)
        turn = p > hit + .23                                             # they come back at a walk, and greet
        phase = 1.6 * t if not turn else .75 * t
        down = step(p, .12, .26) * (1 - step(p, hit + .01, hit + .06))
        w = 1.35 - 1.33 * down
        back = 175 - 105 * step(p, hit + .24, .93)
        still = step(p, .90, .94)
        tips = []
        for s, coat, who, tone, dy in ((-1, "main", self.who(2), v.pal.mix((.92, .90, .88), "background", .1), 0), (1, "accent", self.who(3), v.pal.mix((.40, .26, .18), "silver", .15), 24)):
            x = s * far if not turn else s * back
            face = -s
            shown = ground + 8 + dy if not turn else ground + 14
            tips.append(self.rider(v, x, shown, 1.12, phase + .3 * s if still < 1 else .2, face, who, coat, w, plume=coat, horse_=tone))
            if not turn and p < hit or s < 0:                            # the shield
                q = [(-6, -10), (6, -10), (6, 2), (0, 11), (-6, 2)]
                v.path(put(q, x + face * 9, shown - 82, 0, 1.25), 1, "text", 1, closed=True, fill=coat)
            for k in range(6):                                           # dust
                f = (1.4 * t + k / 6) % 1
                if still < 1:
                    v.dot(x - face * (30 + 40 * f), shown - 3 - 12 * f, 3 + 7 * f, v.pal.mix((.5, .4, .3), "background", .3), .25 * (1 - f) * (1 - .7 * turn))
        since = (p - hit) * self.seconds
        if 0 < since < 2.5:                                              # it breaks
            v.glow(20, 14, 90, .9 * math.exp(-4 * since))
            v.spark(20, 14, math.exp(-3 * since), 3)
            for k in range(26):
                w0, s0 = TAU * self.chance[k], 60 + 130 * self.chance[30 + k]
                x, y = 20 + s0 * math.cos(w0) * since, 14 + s0 * math.sin(w0) * since * .8 - 40 * since + 150 * since ** 2
                if y < 128:
                    v.path(put([(-4, -1.5), (5, -.6), (3, 2)], x, y, 9 * since + k), 0, "accent", 1, closed=True, fill=("accent", self.wood(v, 0))[k % 2])
        v.tick((phase * 4) if still < 1 else 0, 0, 100, "wood", .7 * (1 - still), height=.25 + .25 * (int(phase * 4) % 2))

    def draw_royal(self, v, t):
        with window(v):
            self.see_royal(v, t)

    def see_royal(self, v, t):
        p, floor = self.p, 100.0
        v.path([(-184, -146), (184, -146), (184, floor - 30), (-184, floor - 30)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", .16))
        for x in (-132, -44, 44, 132):                                   # windows to the night
            q = [(x - 22, 40), (x - 22, -60)] + arc(x, -60, 22, math.pi, TAU, 1.1) + [(x + 22, -60), (x + 22, 40)]
            v.path(q, 2.4, "accent", .8, closed=True, fill=v.pal.mix("background", (0, 0, 0), .35))
            for k in range(7):
                v.dot(x - 17 + 34 * self.chance[int(x) % 50 + k], -74 + 106 * self.chance[60 + int(x) % 50 + k], .8, "text", .5 + .3 * math.sin(2 * t + k))
            v.path([(x, -84), (x, 40)], 1.2, "accent", .6)
            v.path([(x - 22, -20), (x + 22, -20)], 1.2, "accent", .6)
        for x in (-88, 0, 88):
            v.path([(x, -146), (x, floor - 30)], 9, v.pal.mix("background", "silver", .28), 1)
        v.path([(-184, floor - 30), (184, floor - 30), (184, 146), (-184, 146)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", (.45, .30, .16), .45))
        for k in range(-7, 8):
            v.path([(16 * k, floor - 30), (46 * k, 146)], .7, "background", .5)
        v.glow(0, floor + 10, 150, .45)
        swing = 5 * math.sin(.8 * t)
        v.path([(0, -146), (swing * .5, -112)], 1.4, "accent", 1)        # the chandelier
        for r_, y, n in ((46, -96, 10), (28, -108, 7)):
            v.path([(swing * .6 + q, w + y) for q, w in arc(0, 0, r_, q=.22)], 2, "accent", 1, closed=True)
            for k in range(n):
                b = TAU * k / n
                x, yy = swing * .6 + r_ * math.cos(b), y + .22 * r_ * math.sin(b)
                v.path([(x, yy), (x, yy - 6)], 2, "text", .9)
                v.spark(x, yy - 9, .55 + .12 * flicker(t, k), .55)
        beat = t / .62                                                   # a waltz: one turn in two bars
        turn = TAU * beat / 6
        cx, cy = 74 * math.sin(.33 * t), floor + 12 + 9 * math.sin(.66 * t)
        rise = 2.5 * abs(math.sin(math.pi * beat / 3))
        couple = []
        for k, (coat, h) in enumerate((("light", 118), ("accent", 112))):
            b = turn + math.pi * k
            couple.append((math.sin(b), k, coat, h, cx + 17 * math.cos(b), cy + 5 * math.sin(b)))
        bow = step(p, .92, .97)
        for deep, k, coat, h, x, y in sorted(couple):
            other = couple[1 - k]
            face = max(-1, min(1, (other[4] - x) / 14))
            hand = (cx + 30 * math.cos(turn + 1.3), y - .70 * h - rise)
            waist = (other[4] - .3 * (other[4] - x), y - .55 * h - rise)
            hip = (x, y - .485 * h - rise)
            stride = 7 * math.sin(math.pi * beat / 1.5 + k)
            order = [waist, hand] if hand[0] > waist[0] else [hand, waist]
            who = self.who(4 + k)
            if k:                                                        # the wide gown
                swirl = 6 * math.sin(turn)
                wide = 30 + 3 * math.sin(turn * 2)
                hem = [(x + wide * q - swirl * (1 - abs(q)) * .6, y - 1 + 3.5 * math.sqrt(max(0, 1 - q * q)) + 1.6 * math.sin(9 * q + 2 * turn)) for q in np.linspace(1, -1, 17)]
                got = body(v, hip, h, coat, who, order, [(x - 3, y - 2), (x + 3, y - 2)], face=face, turn=.35 + .4 * abs(math.sin(turn)))
                v.path([(x - .07 * h, hip[1] - .12 * h), (x + .07 * h, hip[1] - .12 * h), (x + .11 * h, hip[1] + .02 * h)] + hem + [(x - .11 * h, hip[1] + .02 * h)], .8, "text", .4, closed=True, fill=v.pal.mix(coat, (0, 0, 0), .08))
                for q in (-.6, -.2, .25, .65):
                    v.path([(x + .5 * q * .1 * h, hip[1]), (x + wide * q - swirl * .4, y)], .9, v.pal.mix(coat, (0, 0, 0), .3), .7)
            else:
                got = body(v, hip, h, coat, who, order, [(x - 5 - stride, y), (x + 5 + stride, y)], face=face, turn=.35 + .4 * abs(math.sin(turn)), legs=v.pal.mix("main", (0, 0, 0), .4))
                v.path([got["up"](.27, -.07), got["up"](.05, .06)], 3, "accent", 1)
            self.crown(v, got)
        for k in range(24):
            f = (t * .10 + self.chance[k + 200]) % 1
            v.spark(-170 + 340 * self.chance[k + 230], 130 - 220 * f, .5 * math.sin(math.pi * f), .5)
        v.tick(beat, cx, cy, "marimba", .55 if int(beat) % 3 else .9, height=.2 if int(beat) % 3 == 0 else .6)

    BLOW = 1.25                                                          # s

    def draw_dwarf(self, v, t):
        p, floor = self.p, 108.0
        rock = v.pal.mix("background", "steel", .42)
        cave = [(-180, 140), (-184, 20), (-170, -70), (-120, -118), (-40, -136), (50, -128), (120, -112), (172, -60), (184, 30), (178, 140)]
        v.path(curve(cave + [cave[0]], 90).tolist(), 3, rock, 1, closed=True, fill=v.pal.mix("background", "steel", .16))
        v.path([(-178, floor), (178, floor), (176, 138), (-178, 138)], 0, rock, 1, closed=True, fill=rock)
        v.path(curve([(64, floor), (54, 60), (70, 10), (58, -44), (92, -92), (150, -100), (182, -20), (182, floor)], 60).tolist(), 1, "steel", 1, closed=True, fill=v.pal.mix("background", "steel", .50))
        v.glow(-96, -52, 120, .45 * (1 + .08 * flicker(t)))
        v.path([(-96, -118), (-96, -66)], 1.2, "silver", .8)                # the lamp
        v.path(box(-96, -56, 14, 20, 3), 1.6, "silver", 1, closed=True, fill=v.pal.mix("accent", "text", .4))
        blow = max(0.0, t - .4) / self.BLOW
        n, f = int(blow), blow % 1
        up = step(f, .05, .62) * (1 - step(f, .74, .82))                    # it is lifted slowly, and falls fast
        w = mid((.30, 0), (-2.35, 0), up)[0]
        x, h = 14.0, 92.0
        hands = [(x + 4 + 10 * math.cos(w), 50 + 15 * math.sin(w)), (x + 12 + 14 * math.cos(w), 48 + 18 * math.sin(w))]
        shake = math.exp(-14 * max(0.0, f - .82)) * (f > .82)
        gems = []
        for k in range(9):                                               # in the rock; each second blow frees one
            gx, gy = 72 + 66 * self.chance[k], -58 + 128 * self.chance[20 + k]
            gx += 12 * (gy < -30)
            out = max(0.0, (blow - (2 * k + 1.82)) * self.BLOW)
            gems.append((k, gx, gy, out))
        cart = (-104, floor - 6)
        v.path([(cart[0] - 38, cart[1] - 34), (cart[0] + 38, cart[1] - 34), (cart[0] + 30, cart[1] - 8), (cart[0] - 30, cart[1] - 8)], 2, "silver", 1, closed=True, fill=self.wood(v, .2))
        full = 0
        for k, gx, gy, out in gems:
            tone = (v.pal.mix("accent", "text", .15), (.35, .75, .95), (.55, .85, .45), (.85, .40, .70))[k % 4]
            if out > 0:
                g = min(1.0, out / .9)
                end = (cart[0] - 24 + 12 * (full % 5) + 6 * (full // 5), cart[1] - 38 - 9 * (full // 5))
                full += 1
                gx, gy = mid((gx, gy), end, g)
                gy -= 70 * math.sin(math.pi * g)
                if g < 1:
                    v.spark(gx, gy, 1, 1.3)
            else:
                g = 0
            z = 6.5 + 2.5 * self.chance[40 + k]
            v.glow(gx, gy, 20, .4 + .2 * math.sin(2 * t + k))
            q = put([(-1, -.3), (-.5, -.9), (.5, -.9), (1, -.3), (0, 1)], gx, gy, .5 * math.sin(k) * (1 - g), z)
            v.path(q, .8, "text", .9, closed=True, fill=tone)
            v.path([q[0], q[3]], .7, "text", .7)
            v.path([q[1], q[4], q[2]], .7, "text", .6)
        for s in (-18, 18):
            v.path(arc(cart[0] + s, cart[1], 8), 2.4, "silver", 1, closed=True, fill=rock)
            v.path([(cart[0] + s, cart[1] - 6), (cart[0] + s, cart[1] + 6)], 1.4, "silver", 1)
        got = self.small(v, x, floor, h, t, hands, 1)
        a = mid(*got, .5)
        self.tool(v, a, (a[0] + math.cos(w), a[1] + math.sin(w)), "pick", 1.35)
        tip = (a[0] + 50 * math.cos(w), a[1] + 50 * math.sin(w))
        if shake > 0:
            v.spark(tip[0] + 4, tip[1], shake, 2)
            for k in range(8):
                s = (f - .82) * self.BLOW
                b = -2.4 + 1.6 * self.chance[(n * 8 + k) % 300]
                v.dot(tip[0] + 90 * s * math.cos(b), tip[1] + 90 * s * math.sin(b) + 160 * s * s, 1.8, "silver", 1 - s * 4)
        v.tick(n + (f > .82), 70, 40, "stone", 1, height=.3 + .4 * self.chance[n % 50])

    def draw_orc(self, v, t):
        with window(v):
            self.see_orc(v, t)

    def see_orc(self, v, t):
        p, floor = self.p, 66.0
        self.night(v, t, 122, .16, (0, -96))
        v.path([(-184, 122), (184, 122), (184, 146), (-184, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", .45))
        for k in range(7):
            x = (k * 60 + 9 * t) % 420 - 210
            v.path([(x, 128 + 2 * (k % 3)), (x + 26, 128 + 2 * (k % 3))], 1.2, "light", .5, cap=True)
        stone = v.pal.mix("background", "steel", .62)
        v.path([(-184, floor), (184, floor), (184, 146), (120, 146)] + [(116 * math.cos(w), 138 - 58 * math.sin(w)) for w in np.linspace(0, math.pi, 31)] + [(-120, 146), (-184, 146)], 1.2, "silver", .7, closed=True, fill=stone)
        for k in range(24):
            x = -180 + 15.6 * k
            v.path([(x, floor + 1), (x, floor + 11)], .8, "background", .6)
        v.path([(-184, floor + 12), (184, floor + 12)], .8, "background", .6)
        for x in (-150, 150):
            v.path([(x, floor), (x, floor - 60)], 4, self.wood(v, .2), 1)
            fire(v, x, floor - 58, 11, 24, t + x, self.chance, 4)
        end = .60
        tired, peace = step(p, .52, .62), step(p, .72, .82)
        blow = min(t, end * self.seconds) / self.BLOW
        n, f = int(blow), blow % 1
        up = step(f, .10, .60) * (1 - step(f, .74, .84)) * (1 - tired)
        odd = n % 2
        lunge = step(f, .66, .84) * (1 - step(f, .86, 1.0)) * (1 - tired)
        ox, dx = -56 + 9 * lunge * (1 - odd) + 12 * peace, 50 - 9 * lunge * odd - 12 * peace
        clash = (4.0, floor - 58.0)
        ready = lambda x, s, h: (x + s * 22, floor - h)
        a = mid(ready(ox, 1, 66), (ox - 6, floor - 112), up * (1 - odd))
        a = mid(a, (ox + 25, floor - 74), lunge)
        b = mid(ready(dx, -1, 46), (dx + 8, floor - 76), up * odd)
        b = mid(b, (dx - 22, floor - 56), lunge)
        meet = (mid((ox, 0), (dx, 0), .56)[0], floor - 50)
        down = step(p, .62, .70)
        pump = 3 * math.sin(9 * t) * (p > .83) * (1 - step(p, .93, .97))
        a = mid(mid(a, (ox + 24, floor - 34), tired), (meet[0], meet[1] + pump), peace)
        b = mid(mid(b, (dx - 20, floor - 28), tired), (meet[0], meet[1] + pump), peace)
        pant = 2.0 * math.sin(6 * t) * tired * (1 - peace)
        others = ((ox - 24, floor - 44 + pant), (dx + 18, floor - 28 + pant))
        for (x, y), side, kind, z in ((a, 1, "club", 1.25), (b, -1, "axe", 1.1)):
            mine = (side > 0) == (odd == 0)
            w = -1.15 * (1 if side > 0 else 1) if side > 0 else -math.pi + 1.15
            back = up * mine
            w = w + side * (-1.0 * back + .95 * lunge)
            if down < 1:
                w = w + side * 1.9 * tired
                self.tool(v, (x, y), (x + math.cos(w), y + math.sin(w)), kind, z, 1 - down)
        if down > 0:
            self.tool(v, (-118, floor - 4), (-117, floor - 4), "club", 1.25, down)
            self.tool(v, (118, floor - 3), (117, floor - 3), "axe", 1.1, down)
        self.ogre(v, ox, floor, 128 + .3 * pant, t, [others[0], a], 1, calm=peace)
        self.small(v, dx, floor, 82 + .3 * pant, t, [b, others[1]], -1)
        hit = math.exp(-9 * max(0.0, f - .84)) * (f > .84) * (1 - tired)
        if hit > .02:
            v.spark(*clash, hit, 2.2)
            for k in range(10):
                s, w = (f - .84) * self.BLOW, TAU * self.chance[(n * 10 + k) % 300]
                v.spark(clash[0] + 150 * s * math.cos(w), clash[1] + 150 * s * math.sin(w) + 120 * s * s, hit * .8, .5)
        if peace >= 1:
            v.glow(meet[0], meet[1] + pump, 40, .7)
        v.tick(n + (f > .84), 0, 0, "stone", 1 - tired, height=.35 + .3 * odd)

    def draw_book(self, v, t):
        p, y0 = self.p, 104.0
        open_ = step(p, .02, .13)
        v.glow(0, y0 - 60, 190, .55 * open_)
        cover = v.pal.mix("main", (0, 0, 0), .35)
        wide = 150 * open_
        page = v.pal.mix((.96, .92, .82), "accent", .06)
        for s in (-1, 1):
            q = s * max(wide, 6)
            v.path([(0, y0 + 10), (q * 1.04, y0 + 2), (q * 1.14, y0 + 38), (0, y0 + 42)], 1.5, "accent", 1, closed=True, fill=cover)
            curved = [(q * f, y0 - 9 * math.sin(math.pi * f) + 2) for f in np.linspace(0, 1, 13)]
            front = [(q * 1.09 * f, y0 + 34 - 9 * math.sin(math.pi * f)) for f in np.linspace(1, 0, 13)]
            v.path(curved + front, .8, "silver", .8, closed=True, fill=page)
            for k in range(5):
                if open_ > .9:
                    v.path([(q * (.10 + .84 * f) * (1 + .017 * k), y0 + 6 + 5 * k - 9 * math.sin(math.pi * (.1 + .84 * f))) for f in np.linspace(0, 1 if k < 4 else .6, 11)], .9, (.35, .28, .22), .4)
        if open_ < 1:
            w = math.pi * (1 - open_)
            v.path([(0, y0 + 2), (150 * math.cos(w), y0 - 60 * math.sin(w)), (163 * math.cos(w), y0 + 32 - 60 * math.sin(w)), (0, y0 + 36)], 1, "accent", 1 - step(open_, .93, 1), closed=True, fill=page)
        floor = y0 + 6

        def grown(k):
            return step(p, .13 + .085 * k, .13 + .085 * k + .07)
        for k in range(40):                                              # what a story is made of
            f = (t * .16 + self.chance[k]) % 1
            v.spark((self.chance[50 + k] - .5) * 180 * (1 + .6 * f), floor - 190 * f, open_ * .6 * math.sin(math.pi * f), .5)
        a = grown(0)
        if a > 0:
            self.castle(v, 0, floor - 4, .98, t, a, .15 + .85 * a)
        a = grown(1)
        if a > 0:                                                        # the dragon circles
            b = .55 * t
            x, y = 116 * math.sin(b), -78 + 20 * math.sin(2 * b)
            w = self.smaller(v, x, y, .42 * a)
            dragon(w, t, 0, 60, 1, v.pal.mix((.62, .20, .18), "main", .25), v.pal.mix("accent", "background", .25), 1.2 * math.sin(5 * t), (54, -92 + 4 * math.sin(2 * t)), face=1 if math.cos(b) > 0 else -1)
        a = grown(2)
        if a > 0:
            b = .42 * t + 2.0
            x, y = 128 * math.sin(b), -26 + 13 * math.cos(2 * b)
            horse(v, x, y + 22, .52 * a, t / 1.6, (.95, .94, .97), 1 if math.cos(b) > 0 else -1, wings=math.sin(TAU * t / 1.1), fly=1, mane=v.pal.mix("accent", "text", .25), a=a)
        a = grown(3)
        if a > 0:
            self.rider(v, -96 + 7 * math.sin(.5 * t), floor + 6, .60 * a, .9 * t, 1, self.who(2), "main", 1.25, a=a)
        a = grown(4)
        if a > 0:
            for s, coat, h in ((-1, "light", 56), (1, "accent", 53)):
                x = 57 + 8 * s
                got = body(v, (x, floor + 10 - .485 * h), h * (.3 + .7 * a), coat, self.who(4 + (s > 0)), sorted([(57, floor - 14 + math.sin(2 * t)), (x + s * 9, floor - 14)]), [(x - 3, floor + 10), (x + 3, floor + 10)], face=-.6 * s, dress="skirt" if s > 0 else None, a=a)
                self.crown(v, got, a)
        a = grown(5)
        if a > 0:
            got = self.small(v, 98, floor + 17, 46 * (.3 + .7 * a), t, [(88, floor - 2), (110, floor - 5 + 2 * math.sin(3 * t))], -1, a)
            self.tool(v, got[1], (got[1][0] + .4, got[1][1] - 1), "axe", .62, a)
        a = grown(6)
        if a > 0:
            got = self.ogre(v, -36, floor + 20, 72 * (.3 + .7 * a), t, [(-54, floor - 8), (-19, floor - 10 + 2 * math.sin(2 * t))], 1, a, .6)
            self.tool(v, got[0], (got[0][0] - .3, got[0][1] - 1), "club", .66, a)
        v.tick(sum(p > .13 + .085 * k for k in range(7)), 0, 0, "xylophone", .9, height=.25 + .1 * sum(p > .13 + .085 * k for k in range(7)))


def step_even(x):
    return min(1.0, max(0.0, x))


def test():
    line = curve([(0, 0), (10, 5), (20, 0)], 21)
    assert np.allclose(line[[0, 10]], [(0, 0), (10, 5)], atol=1e-6) and math.dist(line[-1], (20, 0)) < 1e-3
    for k in range(4):                                                   # hoofs do not jump
        x = np.array([gallop(k, f) for f in np.linspace(0, 1, 401)])
        assert np.abs(np.diff(x, axis=0)).max() < .5
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for what in Tale.WHATS:
            q = Tale(dict(what=what), Rng(5))
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 24):
                    q.draw(v, float(t), .5)
    print("tales all right")


if __name__ == "__main__":
    test()
