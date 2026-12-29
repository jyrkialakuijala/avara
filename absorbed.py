"""The picture "absorbed": somebody who is quite taken up by one thing. The attention is taken away, or it is given.

  scrolling   somebody scrolls on a telephone, and does not see the day: the sun rises and sets, a bird, a mother with a child, flowers, the moon
  bonsai      a small tree grows for many years, and is cut with care
  painting    a landscape is painted, stroke by stroke
  reading     somebody reads a thick book in an armchair, in the orange light of a lamp
  gardening   somebody plants and waters, and behind the hands it begins to bloom

  python3 absorbed.py       tests
"""
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import Performer, body, flicker, window
from rng import Rng
from stage import pink, step
from tales import curve, tube
from work import Gesture, mid, put

TAU = 2 * math.pi
PETALS = ((.95, .45, .50), (.98, .80, .30), (.70, .55, .95), (.98, .97, .92), (.95, .60, .30))


def flower(v, x, y, h, grow, k, t, wilt=0.0, a=1.0):
    """grow 0 .. 1: a sprout, a stem, a bud, a blossom"""
    if grow <= 0:
        return
    green = v.pal.mix(v.pal.mix((.35, .58, .28), (.45, .35, .20), wilt), "background", .10)
    high = h * step(grow, 0, .7) * (1 - .25 * wilt)
    bend = .06 * h * pink(.6 * t, .7 * k) + .22 * h * wilt
    stem = [(x + bend * f * f, y - high * f) for f in np.linspace(0, 1, 7)]
    v.path(stem, max(.8, .035 * h), green, a, cap=True)
    for s, f in ((1, .3), (-1, .5)):
        g = step(grow, .15 + .3 * f, .4 + .3 * f)
        if g > 0:
            q = mid(stem[0], stem[-1], f)
            v.path([q, (q[0] + s * .13 * h * g, q[1] - .14 * h * g), (q[0] + s * .27 * h * g, q[1] - .13 * h * g), (q[0] + s * .15 * h * g, q[1] - .03 * h * g)], 0, green, 1, closed=True, fill=green, fill_a=a)
    b = step(grow, .6, 1) * (1 - .4 * wilt)
    if b > 0:
        tone = v.pal.mix(v.pal.mix(PETALS[k % 5], "accent", .15), (.45, .36, .28), .7 * wilt)
        cx, cy = stem[-1]
        n, r = 5 + k % 4, .15 * h * b
        for j in range(n):
            w = TAU * j / n + .3 * k
            v.dot(cx + .85 * r * math.cos(w), cy + .85 * r * math.sin(w) + .5 * r * wilt, .62 * r, tone, a)
        v.dot(cx, cy, .50 * r, v.pal.mix((.90, .65, .20), (.3, .2, .1), wilt), a)


def landscape(u, w):
    """The picture that is painted: a color (0 .. 1 each) for a place, u to the right and w down, both 0 .. 1, and the layer it belongs to"""
    ridge = .40 - .16 * math.exp(-((u - .30) / .13) ** 2) - .22 * math.exp(-((u - .62) / .17) ** 2) + .015 * math.sin(31 * u) + .02 * math.sin(13 * u)
    hill = .52 - .05 * math.sin(4.2 * u + .6) + .008 * math.sin(40 * u)
    shore = .80 + .07 * math.sin(3 * u + 2.2)
    sun = math.hypot((u - .80) * 1.3, w - .20)
    if w < ridge:
        if sun < .065:
            return (1.0, .93, .70), 1
        f = w / .4
        c = tuple(a + (b - a) * f for a, b in zip((.42, .62, .82), (.98, .82, .66)))
        return tuple(a + (b - a) * .5 * math.exp(-sun * 7) for a, b in zip(c, (1, .9, .6))), 0
    if w < hill:
        snow = w - ridge < .05 + .02 * math.sin(50 * u)
        return ((.93, .93, .97) if snow else (.45, .50, .66) if math.sin(23 * u + 9 * w) > -.2 else (.55, .57, .70)), 2
    if w < .60:
        return ((.28, .44, .32) if math.sin(47 * u) > 0 else (.36, .52, .33)), 3
    if w < shore:
        near = math.exp(-((u - .80) / .07) ** 2)
        c = (.46, .64, .78) if math.sin(70 * w + 3 * math.sin(9 * u)) > -.1 else (.62, .72, .80)
        return tuple(a + (b - a) * near for a, b in zip(c, (1, .88, .62))), 4
    return ((.62, .66, .28) if math.sin(61 * u + 30 * w) > -.3 else (.47, .57, .26)), 5


class Absorbed(Gesture):
    """Somebody who is quite taken up by one thing: scrolling (on the telephone, while the day goes by unseen: sun, bird, a mother with a child, flowers, moon), bonsai (a tree is formed over many years), painting (a landscape grows from strokes), gardening (planting and watering, until it blooms), reading (a thick book in an armchair, in the orange light of a lamp)"""
    about = "doomscrolling, modern isolation, loneliness, lost time, attention taken away (scrolling); patience, years of care (bonsai); creativity, flow, seeing (painting); care, growth, calm, working with nature (gardening); an evening alone and content, sinking into a story, learning (reading). All but the first are special states of mind: quiet, awake, forgetting oneself"
    options = dict(what="scrolling")
    WHATS = ["scrolling", "bonsai", "painting", "gardening", "reading"]

    def make(self, r):
        super().make(r)
        if self.what == "painting":
            strokes = []
            for layer, n, long in ((0, 90, .13), (1, 6, .03), (2, 90, .05), (3, 60, .035), (4, 90, .10), (5, 90, .04)):
                tries = 0
                while n and tries < 20000:
                    tries += 1
                    u, w = r.uniform(.01, .99), r.uniform(.01, .99)
                    c, own = landscape(u, w)
                    if own != layer:
                        continue
                    lean = {2: r.uniform(-1.1, 1.1), 3: math.pi / 2 + r.uniform(-.3, .3), 5: math.pi / 2 + r.uniform(-.5, .5)}.get(layer, r.uniform(-.12, .12))
                    c = tuple(min(1, max(0, q + r.uniform(-.045, .045))) for q in c)
                    strokes.append((layer, u, w, long * r.uniform(.7, 1.3), lean, c))
                    n -= 1
            strokes = [s for k in range(6) for s in sorted((q for q in strokes if q[0] == k), key=lambda q: (int(q[2] * 5) if k in (0, 4) else 0, q[1]))]
            for x, h in ((.10, .52), (.17, .40), (.93, .46)):                # and three trees in front
                strokes.append((6, x, .93 - h / 2, h, math.pi / 2, (.36, .25, .18)))
                for k in range(16):
                    f = k / 15
                    strokes.append((7, x + r.uniform(-.045, .045) * (1.1 - f), .93 - h * (.28 + .75 * f), .06 * (1.25 - f), r.uniform(-.4, .4), (.18 + .10 * r.uniform(), .36 + .12 * r.uniform(), .20)))
            self.strokes = strokes

    # ---------------------------------------------------------------- scrolling
    def draw_scrolling(self, v, t):
        with window(v):
            self.see_scrolling(v, t)

    def see_scrolling(self, v, t):
        p, ground = self.p, 92.0
        sun = (p - .02) / .62                                            # 0 rises, 1 sets
        moon = (p - .66) / .62
        high = math.sin(math.pi * min(1, max(0, sun))) if 0 < sun < 1 else -min(1.0, 4 * max(-sun, sun - 1))
        day, dusk = step(high, -.15, .35), math.exp(-((high - .05) / .22) ** 2)
        night = 1 - step(high, -.35, .10)
        low = v.pal.mix(v.pal.mix((.06, .08, .16), (.62, .78, .92), day), (.98, .62, .36), .75 * dusk)
        top = v.pal.mix((.02, .03, .08), (.30, .52, .82), day)
        for k in range(24):
            f = k / 23
            v.rects([(-186, -150 + 11 * k, 372, 11.6)], v.pal.mix(top, low, f ** 1.6), 1)
        for k in range(60):
            v.dot(-184 + 368 * self.chance[2 * k], -146 + 170 * self.chance[2 * k + 1], .5 + .6 * self.chance[k + 300], (1, 1, 1), night * (.5 + .3 * math.sin(1.3 * t + k)))
        for s, tone, r in ((sun, (1, .90, .62), 13), (moon, (.95, .94, .88), 11)):
            if -.08 < s < 1.08:
                x, y = -168 + 336 * s, 74 - 186 * math.sin(math.pi * s)
                v.glow(x, y, 80 if r == 13 else 45, .7 if r == 13 else .4, "accent" if r == 13 else "text")
                v.dot(x, y, r, tone, 1)
                if r == 11:
                    v.dot(x + 5, y - 2, r * .86, v.pal.mix(top, low, .25), .92)
        lit = lambda c, f=1.0: tuple(q * (.20 + .80 * day) * f + (.10 * dusk if i == 0 else .04 * night * (i == 2)) for i, q in enumerate(c))
        for layer, (tone, high_) in enumerate((((.45, .58, .55), 34), ((.36, .52, .34), 18))):
            line = [(x, 72 + 10 * layer - high_ * (.5 + .3 * math.sin(.017 * x + 2 * layer) + .2 * math.sin(.041 * x + layer))) for x in np.linspace(-186, 186, 60)]
            v.path([(-186, 146)] + line + [(186, 146)], 0, "main", 1, closed=True, fill=lit(tone))
        v.path([(-186, ground - 4), (186, ground - 4), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=lit((.40, .56, .28)))
        v.path([(-186, 122), (186, 122), (186, 140), (-186, 140)], 0, "steel", 1, closed=True, fill=lit((.72, .64, .52)))
        # a tree with leaves
        v.path([(142, ground), (140, 30), (144, 0)], 9, lit((.40, .28, .20)), 1, cap=True)
        for k in range(26):
            w, r = 2.4 * k, 40 * math.sqrt((k + .5) / 26)
            v.dot(143 + r * math.cos(w) + 1.6 * pink(.7 * t, k), -26 + .8 * r * math.sin(w), 13, lit((.34 + .10 * self.chance[k], .56 + .1 * self.chance[k + 30], .26)), 1)
        # flowers: they open in the morning and close in the evening
        for k in range(17):
            x = -176 + 13.5 * k + 5 * self.chance[40 + k]
            if -62 < x < 10:
                x -= 100 if k % 2 else -88
            grow = step(p, .06 + .16 * self.chance[60 + k], .30 + .16 * self.chance[60 + k])
            flower(v, x, ground + 14 + 8 * self.chance[80 + k], 24 + 14 * self.chance[100 + k], grow, k, t, .75 * step(p, .62, .74), .35 + .65 * day)
        # a mother with a child, who stops and shows it something
        go = (p - .34) / .30
        if 0 < go < 1:
            x = 214 - 420 * go
            stride = 13 * math.sin(3.2 * t)
            a = .45 + .55 * day
            mother, child = self.who(3, 1), self.who(3, 2, "child")
            hold = (x + 19, 78)
            body(v, (x, 132 - .485 * 104), 104, "accent", mother, [(x - 12, 84 + .2 * stride), hold], [(x - stride, 131), (x + stride, 131)], face=-1, turn=.6, knees=(1, 1), a=a)
            hop = 5 * abs(math.sin(3.2 * t))
            bx, by = x + 46, 74 - hop - 5 * math.sin(4 * t)              # with a balloon
            body(v, (x + 33, 132 - hop - .485 * 62), 62, "light", child, [hold, (bx, by)], [(x + 33 + .6 * stride, 131 - hop), (x + 33 - .6 * stride, 131 - hop)], face=-1, turn=.6, knees=(1, 1), child=True, a=a)
            v.path([(bx, by + 4), (bx + 5, by - 26), (bx + 8 + 2 * math.sin(2 * t), by - 48)], .6, (1, 1, 1), .8 * a)
            v.dot(bx + 8 + 2 * math.sin(2 * t), by - 60, 12, v.pal.mix((.92, .28, .26), "accent", .2), a)
        # birds: one flies by, and comes to sit on the bench
        for begin, end, y in ((.13, .27, -58), (.50, .60, -84)):
            f = (p - begin) / (end - begin)
            if 0 < f < 1:
                Performer.bird(self, v, -200 + 400 * f, y + 14 * math.sin(5 * f), .9, math.sin(8 * t), 1, color=lit((.35, .35, .42)))
        # the bench, and who sits there
        bx, seat = -28.0, 104.0
        wood = lit((.62, .42, .26))
        for q in (0, 10):
            v.path([(bx - 48, seat - 40 + q), (bx + 48, seat - 40 + q)], 5.5, wood, 1, cap=True)
        for s in (-40, 40):
            v.path([(bx + s, seat - 44), (bx + s, seat + 26)], 4, lit((.30, .30, .34)), 1)
        v.path([(bx - 50, seat + 2), (bx + 50, seat + 2)], 7, wood, 1, cap=True)
        f = (p - .285) / .20
        if 0 < f < 1:                                                    # a small bird beside, that looks and goes
            x, y = bx + 36, seat - 48
            leave = step(f, .86, 1)
            hop = 3 * abs(math.sin(7 * t)) * (math.sin(1.7 * t) > .3)
            Performer.bird(self, v, x + 170 * leave, y - hop - 120 * leave, .62, math.sin(15 * t) * (leave > 0), -1 if leave == 0 else 1, tuck=float(leave == 0), sit=.4 * (leave == 0), color=(.80, .42, .25))
        coat = v.pal.mix("main", (0, 0, 0), .55 * (1 - day))
        glow = .25 + .75 * (1 - day)
        h, hip = 116, (bx - 6, seat - 8)
        phone = (bx + 25, seat - 35)
        thumb = (t * 1.4) % 1
        skin, hair, style = self.who(0)
        shade = .42 + .58 * day
        who = tuple(q * shade for q in skin), tuple(q * shade for q in hair), style
        v.glow(phone[0] - 9, phone[1] - 14, 46, .75 * glow, "text")
        got = body(v, hip, h, coat, who, [(phone[0] - 3, phone[1] + 5), (phone[0] + 1, phone[1] + 6)], [(hip[0] + 30, seat + 27), (hip[0] + 24, seat + 28)], lean=.20, face=1, turn=.45, knees=(-1, -1), elbows=(-1, -1), nod=.55)
        hx, hy = got["head"]
        v.glow(hx + 6, hy + 4, 17, .45 * glow, "text")                       # the light of the screen on the face
        v.path(put(box(0, 0, 11, 19, 2), *phone, -.35), .8, "silver", 1, closed=True, fill=(.05, .05, .07))
        v.path(put(box(0, 0, 9, 16, 1), *phone, -.35), 0, "text", 1, closed=True, fill=(.80, .88, 1.0))
        v.dot(phone[0] + 2, phone[1] + 4 - 7 * step(thumb, 0, .35), 2.3, who[0], 1)
        # what goes by on the screen, without an end
        for k in range(9):
            f = ((t * 1.4 // 1) + step(thumb, 0, .35) + k) / 9 % 1
            n = int((t * 1.4 // 1 + k) // 9 * 9 + k)
            x, y = phone[0] + 14 + 24 * f, phone[1] - 10 - 140 * f
            z = .45 + .55 * f
            a = math.sin(math.pi * f) ** .7 * .85
            card = put(box(0, 0, 40, 19, 3), x, y, .06 * math.sin(k * 2.0), z)
            v.path(card, .6, "text", .6 * a, closed=True, fill=v.pal.mix((.12, .14, .22), "main", .2), fill_a=.85 * a)
            kind = (k * 5 + n) % 4
            v.dot(x - 13 * z, y, 4.4 * z, (v.pal.mix((.92, .25, .22), "accent", .1), "accent", (.45, .65, .95), "silver")[kind], a)
            for j, w in enumerate((20, 15, 18)):
                v.path([(x - 6 * z, y + (5 * j - 5) * z), (x + (w - 6) * z, y + (5 * j - 5) * z)], 1.5 * z, "silver", .8 * a)
        v.tick(math.floor(t * 1.4) + step(thumb, 0, .35), *phone, "card", .30, height=.5)

    # ---------------------------------------------------------------- bonsai
    PADS = ((-62, -40, 26, .30), (54, -62, 27, .40), (-40, -84, 24, .52), (30, -104, 25, .62), (-6, -128, 27, .72))      # where the foliage is, how wide, and when it begins

    def draw_bonsai(self, v, t):
        p, top = self.p, 78.0
        v.glow(34, -20, 150, .30)
        v.path(arc(40, -30, 104, n=80), 1.2, "accent", .5, closed=True, fill=v.pal.mix("background", "accent", .10))         # a round window
        seasons = 4.0
        year = p * seasons * .98
        x0, y0 = 40.0, top
        old = step(p, .02, .85)
        grow = .12 + .88 * old
        sway = lambda q: (x0 + grow * q[0] + .012 * abs(q[1]) * pink(.4 * t), y0 + grow * q[1])
        cuts = [.30, .40, .50, .60, .70, .80, .90]
        # who cares for it stands behind, and goes from cut to cut
        h = 186
        stand = float(np.interp(p, [.20] + cuts + [.98], [-104] + [x0 + grow * self.PADS[j % 5][0] - 62 for j in range(len(cuts))] + [-96]))
        hip = (stand, 150 - .485 * h)
        scissors, reach = None, 0.0
        for j, q in enumerate(cuts):
            if abs(p - q) < .05:
                px, py, r, _ = self.PADS[j % 5]
                cx, cy = sway((px, py))
                scissors, reach = (cx - .8 * r + 1.6 * r * (p - q + .05) / .10, cy - .40 * r - 7), step(1 - abs(p - q) / .05, 0, .55)
        rest = (stand + 34, 40.0)
        tip = mid((rest[0] + 16, rest[1] - 8), scissors, reach) if scissors else (rest[0] + 16, rest[1] - 8)
        shoulder = (stand + 8, hip[1] - .265 * h)
        d = math.dist(shoulder, tip)
        hand = mid(shoulder, tip, min(.33 * h, max(12, d - 19)) / d)
        grey = step(p, .3, .95)
        young, aged = self.who(2), self.who(2, 0, "old")
        who = (young[0], tuple(a + (b - a) * grey for a, b in zip(young[1], aged[1])), young[2])
        got = body(v, hip, h, "accent", who, [(stand - 2, 48), hand], [(stand - 8, 150), (stand + 8, 150)], face=1, turn=.6, lean=.05 + .06 * reach, nod=.12)
        hand = got["hands"][1]
        blades = hand, tip, abs(math.sin(9 * t)) * reach * .35
        v.path([(-176, top + 24), (176, top + 24)], 8, self.wood(v, .15), 1, cap=True)
        for x in (-160, 160):
            v.path([(x, top + 26), (x, 146)], 7, self.wood(v, .3), 1)
        pot = v.pal.mix("main", (0, 0, 0), .15)
        v.path([(x0 - 50, y0), (x0 + 50, y0), (x0 + 42, y0 + 19), (x0 - 42, y0 + 19)], 1, "light", .7, closed=True, fill=pot)
        v.path([(x0 - 54, y0), (x0 + 54, y0)], 5, pot, 1, cap=True)
        v.path(arc(x0, y0 - 1, 47, math.pi, TAU, .16), 0, "main", 1, closed=True, fill=v.pal.mix((.34, .44, .24), "background", .15))
        shape = curve([(0, 0), (-16, -24), (6, -50), (-12, -78), (4, -104), (-4, -124)], 40)
        bark = v.pal.mix((.46, .32, .22), "background", .08)
        for k, (px, py, r, late) in enumerate(self.PADS):
            g = step(p, .75 * late - .10, .75 * late + .22)
            if g > 0:
                root = shape[min(39, int(39 * (-py - 12) / 124))]
                tip = (root[0] + (px - root[0]) * g, root[1] + (py + 6 - root[1]) * g)
                tube(v, [sway(q) for q in curve([tuple(root), ((root[0] + tip[0]) / 2, (root[1] + tip[1]) / 2 + 6), tip], 12)], [7 * g * grow, 2], bark)
        tube(v, [sway(q) for q in shape], [23 * grow, 15 * grow, 11 * grow, 8 * grow, 5 * grow, 2], bark)
        for s in (-1, 1):
            tube(v, [(x0 + s * 24 * grow, y0 + 1), (x0 + s * 10 * grow, y0 - 5 * grow), (x0, y0 - 18 * grow)], [2, 7 * grow, 9 * grow], bark)
        # each cut takes what has grown too long
        n = sum(p > q for q in cuts)
        fall = math.exp(-(((year % 1) - .70) / .10) ** 2) if p < .94 else 0.0     # autumn
        for k, (px, py, r, late) in enumerate(self.PADS):
            g = step(p, .75 * late, .75 * late + .30)
            if g <= 0:
                continue
            mine = [q for j, q in enumerate(cuts) if j % 5 == k]
            last = max([q for q in mine if q <= p], default=.75 * late)
            coming = min([q for q in mine if q > p], default=None)
            wild = step(p - last, .02, .26) * (coming is not None) * .9
            cx, cy = sway((px, py))
            green = v.pal.mix(v.pal.mix((.30, .52, .26), (.86, .42, .16), fall), "background", .06)
            for j in range(46):
                w, f = 2.4 * j, math.sqrt((j + .5) / 46)
                q = (cx + r * g * f * math.cos(w) * 1.25, cy + .42 * r * g * f * math.sin(w))
                light = .72 + .30 * (1 - (q[1] - cy) / (.42 * r)) * .5 + .16 * self.chance[(j + 46 * k) % 300]
                v.dot(*q, 5.2 * g, tuple(min(1, c * light) for c in green), 1)
            for j in range(9):                                           # wild shoots
                w = -math.pi * (.08 + .105 * j)
                long = wild * (13 + 11 * self.chance[200 + j + 9 * k])
                a, b = (cx + 1.15 * r * g * math.cos(w), cy + .40 * r * g * math.sin(w)), (cx + (1.15 * r * g + .7 * long) * math.cos(w), cy + (.40 * r * g + long) * math.sin(w))
                if wild > .05:
                    v.path([a, b], 1.2, v.pal.mix(green, (.55, .75, .35), .5), 1, cap=True)
                    v.dot(*b, 2.2 * wild, v.pal.mix(green, (.6, .8, .35), .5), 1)
            for q in mine:                                               # and what falls
                since = (p - q) * self.seconds
                if 0 < since < 1.6:
                    for j in range(9):
                        z = 60 * since * since + 8 * since * self.chance[j]
                        w = -math.pi * (.08 + .105 * j)
                        x, y = cx + 1.3 * r * math.cos(w) + 5 * math.sin(5 * since + j), cy - 14 + z
                        if y < top + 18:
                            v.path(put([(-4, 0), (4, 0)], x, y, 3 * since + j), 1.6, green, 1, cap=True)
        a, b, snip = blades
        w, long = math.atan2(b[1] - a[1], b[0] - a[0]), math.dist(a, b)
        for q in (-1, 1):
            v.path([a, put([(long * .55, 0)], *a, w)[0], (b[0] - 14 * math.sin(w) * q * (snip + .08), b[1] + 14 * math.cos(w) * q * (snip + .08))], 1.8, "silver", 1, cap=True)
        v.words(x0, 128, f"{1 + int(39 * step(p, .02, .95))}", 14, "silver", 1, align=.5)
        v.tick(n, *tip, "card", .8, height=.7)
        if p > .92:
            v.glow(x0, -30, 130, .5 * step(p, .92, 1))

    # ---------------------------------------------------------------- painting
    def draw_painting(self, v, t):
        p, floor = self.p, 128.0
        x0, y0, w, h = -28.0, -112.0, 196.0, 142.0                       # the canvas
        for a, b in (((x0 + 30, floor), (x0 + w / 2 - 6, y0 - 16)), ((x0 + w - 30, floor), (x0 + w / 2 + 6, y0 - 16))):
            v.path([a, b], 5, self.wood(v, .15), 1, cap=True)
        v.path([(x0 + 8, y0 + h + 5), (x0 + w - 8, y0 + h + 5)], 6, self.wood(v, .05), 1, cap=True)
        linen = (.95, .92, .86)
        v.rects([(x0 - 3, y0 - 3, w + 6, h + 6)], self.wood(v, .3), 1)
        v.rects([(x0, y0, w, h)], linen, 1)
        many = len(self.strokes)
        done = many * step_even((p - .04) / .86)
        n = int(done)
        v.c.save()
        v.c.new_path()
        for q in ((x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)):
            v.c.line_to(*v.p(*q))
        v.c.clip()
        thick = (13, 11, 6.5, 5.5, 5.5, 4.0, 3.2, 6.0)
        first = [c for k, c in ((0, (.80, .78, .76)), (4, (.56, .68, .78)), (5, (.52, .58, .30)))]       # a thin first layer
        for (a, b), c, begin in (((0, .52), first[0], .0), ((.52, .30), first[1], .40), ((.76, .30), first[2], .60)):
            v.rects([(x0, y0 + a * h, w, b * h)], c, .85 * step(p, .04 + .86 * begin, .10 + .86 * begin))
        tip = None
        for k, (layer, u, d, long, lean, c) in enumerate(self.strokes[:min(many, n + 1)]):
            f = min(1.0, done - k)
            cx, cy = x0 + u * w, y0 + d * h
            dx, dy = .5 * long * w * math.cos(lean), .5 * long * w * math.sin(lean) * (1 if layer != 6 else h / w)
            line = [(cx - dx + 2 * dx * q * f, cy - dy + 2 * dy * q * f + (.12 * long * w * math.sin(math.pi * q) if layer != 6 else 0)) for q in (0, .33, .67, 1)]
            v.path(line, thick[layer], c, .92, cap=True)
            tip = line[-1]
        v.c.restore()
        # who paints. The hand is slower than the strokes: it follows them like a leaky integrator
        now = n + (done - n)
        some = [self.strokes[min(many - 1, max(0, int(now - k)))] for k in range(0, 24, 2)]
        weight = [math.exp(-k / 5) for k in range(len(some))]
        aim = (x0 + w * sum(a * s[1] for a, s in zip(weight, some)) / sum(weight), y0 + h * sum(a * s[2] for a, s in zip(weight, some)) / sum(weight))
        paints = step(p, .02, .05) * (1 - step(p, .90, .94))
        aim = (aim[0] + 4 * math.sin(7 * t), aim[1] + 3 * math.cos(8 * t))
        rest = (-66.0, 38.0)
        aim = mid(rest, aim, paints)
        bx = -112 + .30 * (min(60, max(-28, aim[0])) + 28) * paints
        tall = 176
        reach = (bx + 8, floor - .75 * tall)
        d = math.dist(reach, aim)
        hand = mid(reach, aim, min(1.0, .325 * tall / max(1, d), max(.1, (d - 22) / max(1, d))))
        plate = (bx + 22, floor - .52 * tall)
        got = body(v, (bx, floor - .485 * tall), tall, "main", self.who(6), [plate, hand], [(bx - 9, floor), (bx + 7, floor)], face=1, turn=.55, lean=.04 + .05 * paints, nod=.02 - .10 * (1 - paints) * (p > .5), elbows=((-.4, .9), (.2, .95)))
        hx, hy = got["hands"][1]
        end = mid((hx, hy), aim, 1.0) if math.dist((hx, hy), aim) < 90 else mid((hx, hy), aim, 90 / math.dist((hx, hy), aim))
        v.path([(hx, hy), end], 1.8, self.wood(v, -.1), 1, cap=True)
        v.path([mid((hx, hy), end, .88), end], 3.6, self.strokes[min(many - 1, n)][5], 1, cap=True)
        px, py = got["hands"][0]
        v.path(arc(px + 6, py - 2, 17, q=.42), .8, "silver", 1, closed=True, fill=self.wood(v, -.05))
        for k, c in enumerate(((.95, .85, .4), (.85, .3, .25), (.35, .55, .8), (.35, .55, .3), (.95, .95, .95))):
            v.dot(px - 5 + 6 * k, py - 4 + 2.4 * math.sin(2 * k), 2.3, c, 1)
        if tip and paints > .5:
            v.spark(*tip, .45, .6)
        ready = step(p, .90, .97)
        v.glow(x0 + w / 2, y0 + h / 2, 170, .40 * ready)
        layer = self.strokes[min(many - 1, n)][0]
        v.tick(done / 6, *aim, "card", .22, height=.2 + .1 * layer)

    # ---------------------------------------------------------------- reading
    def draw_reading(self, v, t):
        with window(v):
            self.see_reading(v, t)

    def see_reading(self, v, t):
        p, floor = self.p, 106.0
        orange = v.pal.mix((1.0, .62, .25), "accent", .25)
        wall = v.pal.mix("background", (.26, .17, .12), .55)
        v.path([(-186, -146), (186, -146), (186, floor), (-186, floor)], 0, wall, 1, closed=True, fill=wall)
        v.path([(-186, floor), (186, floor), (186, 146), (-186, 146)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", (.34, .21, .12), .55))
        v.path(arc(0, floor + 16, 150, q=.17), 2, orange, .5, closed=True, fill=v.pal.mix("background", v.pal.mix("main", (.5, .2, .12), .4), .42))
        # the window: it rains, and gets later
        v.path(box(-116, -52, 84, 112, 3), 5, self.wood(v, .35), 1, closed=True, fill=v.pal.mix((.10, .15, .26), "main", .2))
        moon = (-150 + 60 * p, -60 - 26 * math.sin(math.pi * p))
        v.glow(*moon, 26, .35, "text")
        v.dot(*moon, 7, (.93, .93, .88), .85)
        for k in range(34):
            f = (t * (.5 + .4 * self.chance[k]) + self.chance[40 + k]) % 1
            x, y = -154 + 76 * self.chance[80 + k], -104 + 92 * f
            v.path([(x, y), (x - 1.5, y + 9)], .7, (.65, .78, .95), .45)
        v.path([(-116, -108), (-116, 4)], 3.4, self.wood(v, .35), 1)
        v.path([(-158, -52), (-74, -52)], 3.4, self.wood(v, .35), 1)
        for row in range(3):                                             # books
            y = -78 + 40 * row
            x = 104.0
            for k in range(13):
                w, h = 4 + 3.5 * self.chance[(20 * row + k) % 300], 22 + 10 * self.chance[(20 * row + k + 90) % 300]
                if x + w < 176:
                    v.rects([(x, y - h, w, h)], v.pal.mix(("main", "accent", "light", "steel")[(k * 5 + row) % 4], wall, .55), 1)
                x += w + .6
            v.rects([(98, y, 84, 4)], self.wood(v, .35), 1)
        # the lamp
        lx, ly = 74.0, -66.0
        breath = 1 + .015 * flicker(.3 * t)
        v.path([(lx, floor + 6), (lx, ly)], 3, self.wood(v, .3), 1)
        v.path([(lx - 18, floor + 7), (lx + 18, floor + 7)], 5, self.wood(v, .3), 1, cap=True)
        v.path([(lx - 20, ly + 14), (lx + 20, ly + 14), (lx + 88, floor + 28), (lx - 150, floor + 28)], 0, orange, 1, closed=True, fill=orange, fill_a=.10 * breath)
        for r, a in ((190, .34), (110, .40), (54, .55)):
            v.glow(lx - 12, ly + 24, r, a * breath)
        # the armchair
        cloth = v.pal.mix(v.pal.mix("main", (.45, .16, .12), .35), (0, 0, 0), .12)
        dark = v.pal.mix(cloth, (0, 0, 0), .30)
        x0, seat = -6.0, 58.0
        for s in (-38, 42):
            v.path([(x0 + s, floor), (x0 + s, floor + 9)], 5, self.wood(v, .4), 1)
        v.path(curve([(x0 - 34, floor + 2), (x0 - 48, 20), (x0 - 56, -40), (x0 - 40, -62), (x0 - 18, -52), (x0 - 14, 0), (x0 - 6, seat)], 40).tolist() + [(x0 - 6, floor + 2)], 1.2, "light", .35, closed=True, fill=dark)
        v.path(box(x0 + 4, seat + 14, 84, 26, 9), 1, "light", .3, closed=True, fill=cloth)
        v.path(box(x0 + 2, floor - 8, 92, 24, 5), 0, dark, 1, closed=True, fill=dark)
        # who reads
        h, hip = 142, (x0 - 6, seat - 7)
        turn = t / 5.2                                                   # a page every 5.2 s
        n, f = int(turn), turn % 1
        leaf = step(f, .80, .97)
        book = (x0 + 41, seat - 42 + .8 * math.sin(1.2 * t))
        far = (book[0] + 3, book[1] + 8)
        near = mid((book[0] - 6, book[1] + 9), (book[0] + 12 - 24 * leaf, book[1] - 3 - 12 * math.sin(math.pi * leaf)), step(f, .68, .80) * (1 - step(f, .97, 1)))
        got = body(v, hip, h, "light", self.who(4), [far, near], [(x0 + 66, floor + 6), (x0 + 54, floor + 7)], lean=-.10, face=1, turn=.4, knees=(-1, -1), elbows=(-1, -1), nod=.42 + .02 * math.sin(.9 * t), back=(0, 1))
        read = min(.92, .10 + .82 * p)                                   # the read pages lie on the left
        cover = v.pal.mix((.45, .12, .12), "accent", .2)
        paper = v.pal.mix((.98, .90, .74), orange, .12)
        bx, by = book
        for s, part in ((-1, read), (1, 1 - read)):
            thick = 2 + 9 * part
            q = [(0, 4), (s * 23, -5), (s * 23, -5 - thick), (0, 4 - .7 * thick)]
            v.path([(bx + a, by + b) for a, b in [(0, 6.5), (s * 25, -3), (s * 25, -5), (0, 4)]], 0, cover, 1, closed=True, fill=cover)
            v.path([(bx + a, by + b) for a, b in q], .4, self.wood(v, .2), .8, closed=True, fill=paper)
            for k in range(3):
                y = thick * (.25 + .25 * k)
                v.path([(bx + s * 1, by + 4 - .7 * y), (bx + s * 23, by - 5 - y)], .35, self.wood(v, .3), .6)
        if 0 < leaf < 1:
            w = math.pi * leaf
            v.path([(bx, by - 2), (bx + 13 * math.cos(w), by - 14 - 9 * math.sin(w)), (bx + 23 * math.cos(w), by - 11 - 16 * math.sin(w))], 1.3, paper, 1)
        v.glow(bx, by - 12, 38, .30 * breath)
        skin = self.who(4)[0]
        v.dot(*got["hands"][1], 4.4, skin, 1)
        v.path([(x0 - 8, seat - 6), (x0 + 38, seat - 6)], 13, cloth, 1, cap=True)       # the arm of the chair
        v.path([(x0 + 38, seat - 4), (x0 + 38, floor - 4)], 12, cloth, 1, cap=True)
        for k in range(16):                                              # what is read, comes alive
            f = (t * .11 + self.chance[200 + k]) % 1
            x, y = bx + 34 * math.sin(3 * f + 6 * self.chance[220 + k]) * f, by - 20 - 104 * f
            v.spark(x, y, .55 * math.sin(math.pi * f) * step(p, .1, .3), .5)
        # a cup of tea, and a cat
        v.path([(118, 62), (156, 62)], 4, self.wood(v, .1), 1, cap=True)
        v.path([(137, 62), (137, floor + 8)], 4, self.wood(v, .3), 1)
        v.path([(130, 48), (144, 48), (142, 60), (132, 60)], .8, "light", 1, closed=True, fill="silver")
        for k in range(2):
            v.path([(135 + 4 * k + 2 * math.sin(.3 * q + 1.6 * t + k), 45 - q) for q in range(0, 22, 3)], .9, "text", .22)
        fur = v.pal.mix((.75, .45, .22), wall, .15)
        cy = floor + 17
        v.path(arc(-88, cy, 21, q=.45 + .025 * math.sin(1.3 * t)), 0, fur, 1, closed=True, fill=fur)
        v.dot(-70, cy + 1, 7.4, fur, 1)
        for s in (-1, 1):
            v.path([(-70 + 6 * s, cy - 3), (-70 + 5.5 * s, cy - 11), (-70 + 1 * s, cy - 6)], 0, fur, 1, closed=True, fill=fur)
        v.path(curve([(-108, cy + 4), (-100, cy + 11), (-82, cy + 11)], 10).tolist(), 4, v.pal.mix(fur, (0, 0, 0), .15), 1, cap=True)
        v.tick(n + leaf, bx, by, "card", .6, height=.5)

    # ---------------------------------------------------------------- gardening
    def draw_gardening(self, v, t):
        with window(v):
            self.see_gardening(v, t)

    def see_gardening(self, v, t):
        p, bed = self.p, 96.0
        for k in range(20):
            v.rects([(-186, -146 + 12.5 * k, 372, 13)], v.pal.mix(v.pal.mix("background", (.55, .74, .90), .55), v.pal.mix("background", (.98, .86, .66), .6), k / 19), 1)
        v.glow(-120, -96, 70, .6)
        v.dot(-120, -96, 14, v.pal.mix("accent", (1, 1, .9), .6), 1)
        soft = lambda c, q=.12: v.pal.mix(c, "background", q)
        v.path([(-186, 60)] + [(x, 40 + 7 * math.sin(.02 * x) + 3 * math.sin(.06 * x)) for x in np.linspace(-186, 186, 40)] + [(186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=soft((.46, .62, .32)))
        for k in range(24):                                              # a fence
            x = -184 + 16 * k
            v.path([(x, 66), (x, 34), (x + 4, 28), (x + 8, 34), (x + 8, 66)], 0, "silver", 1, closed=True, fill=soft((.93, .91, .86)))
        v.path([(-186, 44), (186, 44)], 3.4, soft((.86, .84, .78)), 1)
        v.path([(-186, bed - 12), (186, bed - 12), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=soft((.38, .26, .18)))
        for k in range(70):
            v.dot(-184 + 368 * self.chance[k], bed - 6 + 50 * self.chance[80 + k], 1 + 1.6 * self.chance[160 + k], soft((.28, .19, .13)), .8)
        many = 11
        place = lambda k: -160 + 29.0 * k
        begin, each = .04, .070
        at = min(many - 1e-6, max(0.0, (p - begin) / each))
        k, f = int(at), at % 1
        plant = 1 - step(p, begin + each * many - .01, begin + each * many + .02)
        x = place(k) + 29 * step(f, .80, 1.0) * (k < many - 1)
        since = lambda j: p - begin - each * (j + .5)
        for j in range(many):                                            # what is planted grows; those at the back first
            for row, dy in ((1, -10), (0, 16)):
                g = step(since(j) - .012 * row, 0, .36)
                high = 44 + 26 * self.chance[240 + 2 * j + row]
                flower(v, place(j) - 4 + 9 * row, bed + 6 + dy, high, g, 3 * j + row, t)
        wet = step(p, begin + each * many, begin + each * many + .03)
        h = 128
        skin, hair, style = self.who(5)
        if plant > .5:                                                   # on the knees
            dig = math.sin(math.pi * min(1, f / .78)) * (f < .78)
            hx, hy = x - 34, bed + 26 - .27 * h
            hand = (x - 2 + 3 * math.sin(16 * t) * dig, bed + 14 - 16 * (1 - dig))
            got = body(v, (hx, hy), h, "accent", self.who(5), [(hand[0] - 7, hand[1] - 2), hand], [(hx - 26, bed + 29), (hx - 20, bed + 30)], face=1, turn=.4, lean=.50 + .12 * dig, knees=(-1, -1), elbows=(-1, -1), nod=.12)
            v.path([hand, (hand[0] + 5, hand[1] + 9)], 3.4, "silver", 1, cap=True)
            for q in range(7):
                g = (t * 1.6 + q / 7) % 1
                v.dot(hand[0] + 4 + (self.chance[q] - .5) * 34 * g, hand[1] + 6 - 30 * g * (1 - g) * 2, 1.7, soft((.30, .20, .14)), dig * (1 - g))
        else:                                                            # and then the water
            go = step(p, begin + each * many + .01, .99)
            hx = 128 - 150 * go
            stride = 6 * math.sin(3.2 * t)
            can = (hx - 34, bed - 38)
            got = body(v, (hx, bed + 30 - .485 * h), h, "accent", self.who(5), [can, (can[0] + 12, can[1] - 3)], [(hx - 6 - stride, bed + 30), (hx + 6 + stride, bed + 30)], face=-1, turn=.5, knees=(1, 1), elbows=(1, 1), lean=-.10, nod=-.12)
            q = put([(-10, -10), (10, -10), (12, 10), (-12, 10)], can[0] - 2, can[1] + 12, -.30)
            v.path(q, .8, "light", 1, closed=True, fill="main")
            spout = put([(-11, 6), (-30, -10)], can[0] - 2, can[1] + 12, -.30)
            v.path(spout, 3.4, "main", 1, cap=True)
            for j in range(34):
                g = (t * 1.5 + self.chance[j]) % 1
                sx, sy = spout[1]
                v.dot(sx - (10 + 26 * self.chance[40 + j]) * g, sy + 66 * g * g - 6 * g, 1.2, (.60, .80, .98), wet * .9 * (1 - .4 * g))
        gx, gy = got["head"]                                             # a hat of straw
        r = got["r"]
        straw = soft((.92, .78, .45), .05)
        v.path(arc(gx, gy - .55 * r, 1.05 * r, math.pi, TAU, 1.0), 0, straw, 1, closed=True, fill=straw)
        v.path([(gx - 1.9 * r, gy - .45 * r), (gx + 1.9 * r, gy - .45 * r)], .34 * r, straw, 1, cap=True)
        for j in range(5):                                               # butterflies come when it blooms
            a = step(p, .35 + .1 * j, .42 + .1 * j)
            x, y = 130 * math.sin(.31 * t + 2.1 * j), 14 + 26 * math.sin(.83 * t + 1.3 * j)
            wide = .25 + .75 * abs(math.sin(9 * t + j))
            for s in (-1, 1):
                v.path([(x, y), (x + s * 7 * wide, y - 6), (x + s * 8 * wide, y), (x + s * 4 * wide, y + 5)], 0, "accent", 1, closed=True, fill=PETALS[j], fill_a=a)
            v.path([(x, y - 3), (x, y + 4)], 1.1, (.2, .15, .1), a)
        v.tick(sum(since(j) > -.02 for j in range(many)), x, bed, "wood", .7, height=.3 + .04 * k)


def step_even(x):
    return min(1.0, max(0.0, x))


def test():
    for u in np.linspace(0, 1, 21):
        layers = [landscape(u, w)[1] for w in np.linspace(0, 1, 60)]
        assert [q for q in layers if q != 1] == sorted(q for q in layers if q != 1)
    q = Absorbed(dict(what="painting"), Rng(3))
    assert 420 < len(q.strokes) < 520
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for what in Absorbed.WHATS:
            q = Absorbed(dict(what=what), Rng(5))
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 24):
                    q.draw(v, float(t), .5)
    print("absorbed all right")


if __name__ == "__main__":
    test()
