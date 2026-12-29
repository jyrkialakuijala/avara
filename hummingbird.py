"""The picture "hummingbird": light, swift, small and agile.

  flowers   it stands in the air before a flower, drinks, flies backwards (no other bird can) and is gone to the next one. Once the time slows down, and one sees the
            wings: their tips draw a lying eight, so that they carry the bird on the way forth and on the way back
  gestalt   some strokes that mean nothing come together, and at once they are a bird: the whole is something else than its parts

The throat has no pigment. Thin layers reflect the wave length 2 n d cos(angle in the layer): red from in front, green and
blue from the side; so it is calculated here. Snell's law keeps that angle below 42 degrees, so that it never leaves what we can see.

  python3 hummingbird.py       tests
"""
import math

import cairo
import numpy as np

from rng import Rng
import pictures  # noqa: F401  (first: it and the modules below need each other)
from stage import pink, step
from tales import curve, tube
from work import Gesture, mid, put

TAU = 2 * math.pi
BILL = np.array([61.0, -21.0])                                # the tip of the bill, from the middle of the body
SHOULDER = (9.0, -11.0)
WING, REACH = 47.0, math.radians(62)                          # its length; how far it goes forth and back


def layered(angle, thick=645e-9, n=1.5):
    """The color that thin layers reflect; thick: 2 n d in m; angle: in the air, in rad"""
    w = thick * math.sqrt(1 - (math.sin(angle) / n) ** 2) * 1e9
    peak = lambda at, wide: math.exp(-((w - at) / wide) ** 2)
    return min(1, 1.0 * peak(645, 62) + .30 * peak(425, 30)), min(1, .95 * peak(540, 48)), min(1, 1.0 * peak(465, 42))


def tip(beat):
    """The tip of a wing at this beat (in turns), as part of its length: x forth, y down, z towards us"""
    a = REACH * math.cos(TAU * beat)
    return math.sin(a), -.16 - .13 * math.sin(2 * TAU * beat), math.cos(a)


def smooth(x):
    """The softest way from 0 to 1: the least jerk"""
    x = min(1.0, max(0.0, x))
    return x ** 3 * (10 - 15 * x + 6 * x * x)


class Hummingbird(Gesture):
    """A hummingbird: flowers (hovers, drinks, flies backwards, darts from flower to flower; once in slow motion), gestalt (scattered strokes come together and are a bird, then it is gone)"""
    about = "lightness, swiftness, agility, small and quick teams, precision, energy, exotic places, joy, a short precious moment (flowers); gestalt, the whole and its parts, seeing a pattern, an idea that takes shape, emergence (gestalt)"
    options = dict(what="flowers")
    WHATS = ["flowers", "gestalt"]
    # mouth of each flower (the bird comes from the left), and the part of the scene when the bird drinks there
    FLOWERS = ((26, -58), (112, 6), (-22, 62), (70, -84), (128, 70))
    VISITS = ((0, .07, .17), (1, .20, .29), (2, .32, .40), (3, .70, .78), (4, .81, .88))
    SLOW = (.44, .66)

    def wing(self, v, to, beat, far, color, a):
        """far 1: the other one"""
        x, y, z = tip(beat)
        side = -.42 if far else .50                                      # we look a little from above and from in front
        end = (SHOULDER[0] + WING * x, SHOULDER[1] + WING * (y + side * z * .62))
        back = math.sin(TAU * beat)                                      # it is turned, so that the front edge always leads
        chord = 19 * (.35 + .65 * abs(back)) * (1 if back > 0 else -1)
        root = SHOULDER
        m = mid(root, end, .55)
        v.path(to(curve([(root[0], root[1] - 1), (m[0] + .28 * chord, m[1] - 2), end], 9).tolist() + curve([end, (m[0] - 1.0 * chord, m[1] + 6), (root[0] - 6, root[1] + 5)], 9).tolist()), .4, "text", .35 * a, closed=True, fill=color, fill_a=a)
        return end

    def bird(self, v, x, y, z, t, beats, tilt=0.0, face=1, view=0.0, a=1.0, slow=0.0):
        """beats: the turn of the wings (slow 1) or nothing one can see (slow 0). view: the angle at which one sees the throat"""
        to = lambda q: [(x + face * z * p, y + z * h) for p, h in put(q, 0, 0, tilt)]
        green = v.pal.mix(layered(.55 + .30 * math.sin(view), 560e-9), (.12, .46, .34), .40)
        pale, dark = v.pal.mix((.86, .86, .80), green, .12), v.pal.mix(green, (0, 0, 0), .45)
        blur = v.pal.mix(v.pal.mix(green, "text", .55), "silver", .3)

        def wings(far):
            if slow < 1:
                for k in range(15):                                      # all of the stroke at once: the eye does not follow 40 beats a second
                    self.wing(v, to, k / 30 + .5 * (k % 2), far, blur, .115 * a * (1 - slow))
            if slow > 0:
                self.wing(v, to, beats, far, v.pal.mix(blur, dark, .12 + .25 * far), .88 * a * slow)
        wings(1)
        spread = .5 + .5 * math.sin(1.7 * t)
        for k in range(-2, 3):                                           # the tail
            w = 2.42 + .10 * k * (1 + spread)
            q = (-17 + 30 * math.cos(w), 14 + 26 * math.sin(w))
            v.path(to([(-14, 9), (-17, 14), q]), 4.2 * z, v.pal.mix(dark, "background", .08 * abs(k)), a, cap=True)
        line = curve([(-19, 15), (-9, 4), (6, -9), (17, -18), (24, -23)], 26)
        tube(v, to(line), [5 * z, 17 * z, 21 * z, 15 * z, 13 * z], green, a)
        tube(v, to(curve([(-14, 14), (-2, 6), (11, -5), (18, -13)], 18)), [3 * z, 10 * z, 12 * z, 8 * z], pale, a)
        v.dot(*to([(26, -24)])[0], 8.6 * z, green, a)
        for row in range(6):                                             # the throat, scale by scale
            for k in range(6 - row % 2):
                q = (31 - 3.0 * row + .2 * k, -21.5 + 2.7 * (k - 2.5 + .5 * (row % 2)) * (1 - .06 * row) + 2.3 * row)
                own = view + .16 * (k - 2.5) + .09 * row + .10 * math.sin(1.3 * t + k)
                if math.hypot(q[0] - 24, q[1] + 16) < 11.5:
                    v.dot(*to([q])[0], 1.75 * z, v.pal.mix(layered(own), (.55, .05, .16), .15), a)
        tube(v, to(curve([(33, -24.5), (47, -24.5), tuple(BILL)], 10)), [3.0 * z, 1.7 * z, .8 * z], (.10, .09, .10) if not v.pal.dark else (.42, .40, .42), a)
        v.dot(*to([(28.5, -26.5)])[0], 2.0 * z, (.04, .03, .04), a)
        v.dot(*to([(29.1, -27.2)])[0], .65 * z, (1, 1, 1), a)
        wings(0)
        return to

    def blossom(self, v, t, k, mouth, drunk):
        """A trumpet that opens to the left, on a long bent stem"""
        x, y = mouth
        sway = 1.2 * pink(.5 * t, k)
        red = v.pal.mix(((.92, .20, .22), (.96, .42, .16), (.86, .18, .46))[k % 3], "accent", .22)
        green = v.pal.mix((.24, .46, .26), "background", .22)
        end = (x + 34, y - 5 + sway)
        top = (x + 74, y - 34)
        v.path(curve([end, (x + 52, y - 16 + .6 * sway), top, (x + 128, y - 20), (x + 190, y - 48)], 26).tolist(), 1.6, green, 1)
        for s, q in ((1, top), (-1, (x + 110, y - 24))):
            leaf = curve([(0, 0), (12, -9 * s), (34, -5 * s), (46, 3 * s)], 12).tolist() + curve([(46, 3 * s), (26, 7 * s), (0, 0)], 10).tolist()
            v.path(put(leaf, *q, .5 * s + .04 * sway), .5, v.pal.mix(green, "text", .2), 1, closed=True, fill=green)
        if drunk > 0:
            v.glow(x, y, 34, .7 * drunk)
        tube(v, curve([(x + 1, y + .2 * sway), (x + 12, y - 1), end], 14), [13, 6.5, 4], red)
        for j in range(5):                                               # its lips
            w = math.pi * (.55 + .225 * j)
            q = (x + 1 + 10 * math.cos(w), y + 12 * math.sin(w))
            v.path([(x + 5, y - 3), ((x + q[0]) / 2 + 2, (y + q[1]) / 2 - 3), q, ((x + q[0]) / 2 + 2, (y + q[1]) / 2 + 3), (x + 5, y + 3)], 0, red, 1, closed=True, fill=v.pal.mix(red, "text", .10 + .05 * (j % 2)))
        for j in (-1, 0, 1):
            v.path([(x + 3, y), (x - 9, y + 3.5 * j - 2)], .7, (.98, .88, .55), 1)
            v.dot(x - 9, y + 3.5 * j - 2, 1.1, (.98, .85, .4), 1)

    def bill(self, p):
        """Where the tip of the bill is, how far it leans into the flight, and whether it drinks. Between two flowers there are .03 of the scene"""
        stops = [(-1, (-260.0, -30.0), 0.0, .035)]
        for k, begin, end in self.VISITS:
            if k == 3:
                stops.append((-1, (32.0, -18.0), .435, .67))             # the slow time, in the middle
            stops.append((k, (self.FLOWERS[k][0] + 5.0, self.FLOWERS[k][1] + 0.0), begin, end))
        stops.append((-1, (260.0, -150.0), .915, 9.0))
        for n, (k, q, begin, end) in enumerate(stops):
            if p <= end or n == len(stops) - 1:
                if p >= begin:
                    f = (p - begin) / (end - begin)
                    out = (1 - smooth(f / .22)) + smooth((f - .80) / .20) if k >= 0 else 0.0           # it comes and leaves backwards
                    return (q[0] - 20 * out, q[1]), 0.0, (1 - out if k >= 0 else 0.0), k
                last = stops[n - 1]
                a = (last[1][0] - (20 if last[0] >= 0 else 0), last[1][1])
                b = (q[0] - (20 if k >= 0 else 0), q[1])
                f = (p - last[3]) / (begin - last[3])
                g = smooth(f)
                way = mid(a, b, g)
                bend = 22 * math.sin(math.pi * g) * (1 if n % 2 else -1)
                return (way[0], way[1] - bend), math.sin(math.pi * f) * (1 if b[0] > a[0] else -1), 0.0, -1

    def draw_flowers(self, v, t):
        p = self.p
        for k in range(26):                                              # light between leaves
            v.glow(-180 + 360 * self.chance[k], -140 + 280 * self.chance[30 + k], 14 + 30 * self.chance[60 + k], .10 + .08 * math.sin(.6 * t + k), "accent" if k % 3 else "light")
        near = smooth((p - self.SLOW[0]) / .05) * (1 - smooth((p - self.SLOW[1] + .05) / .05))
        q, lean, drinks, at = self.bill(p)
        for k, m in enumerate(self.FLOWERS):
            since = [(p - b) for j, b, e in self.VISITS if j == k][0] * self.seconds
            glow = math.exp(-max(0, since - 1.0) / 2) * step(since, .2, .6) if since > 0 else 0
            v.c.push_group() if near > 0 else None
            self.blossom(v, t, k, m, glow)
            if near > 0:
                v.c.pop_group_to_source()
                v.c.paint_with_alpha(1 - .82 * near)
        z = .78 + 1.05 * near
        tilt = .50 * lean - .06 * math.sin(1.1 * t) - .10 * drinks
        jitter = (.9 * pink(2.2 * t, 1), .9 * pink(2.2 * t, 2))
        tipped = put([tuple(BILL)], 0, 0, tilt)[0]
        x, y = q[0] - z * tipped[0] + jitter[0], q[1] - z * tipped[1] + jitter[1]
        fast = abs(lean)
        if fast > .05:                                                   # where it was
            for k in range(1, 9):
                o, l, *_ = self.bill(p - .0022 * k)
                w = put([tuple(BILL)], 0, 0, .5 * l)[0]
                v.glow(o[0] - z * w[0], o[1] - z * w[1], 20, .30 * fast * (1 - k / 9))
        slow = step(near, .75, 1.0)
        beats = .55 * (t - self.SLOW[0] * self.seconds)                    # in the slow time: about one beat in 2 s
        to = self.bird(v, x, y, z, t, beats, tilt, 1, .35 + .55 * math.sin(.8 * t) + .5 * lean, slow=slow)
        if slow > 0:                                                     # the lying eight
            path = []
            for b in np.linspace(0, 1, 61):
                a, h, d = tip(b)
                path.append((SHOULDER[0] + WING * a, SHOULDER[1] + WING * (h + .50 * d * .62)))
            v.path(to(path), 1.1, "accent", .55 * slow, dash=(3, 3))
            for k in range(14, -1, -1):
                a, h, d = tip(beats - .012 * k)
                c = to([(SHOULDER[0] + WING * a, SHOULDER[1] + WING * (h + .50 * d * .62))])[0]
                v.spark(*c, slow * (1 - k / 15) ** 2, .8) if k == 0 else v.glow(*c, 9, .4 * slow * (1 - k / 15))
        if drinks > .5:
            v.spark(*q, .5 + .3 * math.sin(20 * t), .6)
        v.tick(sum(p > b + .02 for _, b, _ in self.VISITS), *q, "xylophone", .9, height=.45 + .1 * (max(at, 0)))

    # ---------------------------------------------------------------- gestalt
    def strokes(self, beat):
        """The bird, said with few lines: (points, width, tone)"""
        out = [(curve([(18, -31), (27, -34), (35, -26)], 12), 4.2, "light"),                         # the head
               (curve([(34, -24), (48, -24.5), tuple(BILL)], 12), 2.0, "text"),                      # the bill
               (curve([(16, -29), (2, -17), (-12, 0), (-20, 14)], 16), 5.0, "main"),                   # the back
               (curve([(31, -17), (22, -4), (8, 8), (-10, 16)], 16), 3.6, "light"),                   # the belly
               (curve([(33, -20), (26, -12), (17, -11)], 10), 6.0, "accent"),                          # the throat
               (curve([(-19, 14), (-30, 27), (-42, 36)], 10), 4.0, "main"), (curve([(-17, 15), (-24, 30), (-31, 43)], 10), 3.4, "main")]
        for k, (w, long) in enumerate(((-2.95, 44), (-2.68, 54), (-2.42, 61), (-2.16, 64), (-1.62, 56), (-1.40, 52), (-1.18, 44))):       # two wings, raised
            far = k > 3
            w = w + .13 * math.sin(TAU * beat + .5 * k)
            root = (SHOULDER[0] + 4 * far, SHOULDER[1] - 2)
            c, s = math.cos(w), math.sin(w)
            at = lambda a, b: (root[0] + a * long * c + b * s, root[1] + a * long * s - b * c)
            out.append((curve([at(.20, 0), at(.62, 5), at(1, 0)], 10), 3.6 if not far else 2.8, "silver" if far else "light"))
        return out

    def draw_gestalt(self, v, t):
        p = self.p
        z = 1.9
        whole = 0.0
        for k, (line, wide, tone) in enumerate(self.strokes(3 * t)):
            c = self.chance[10 * k:10 * k + 10]
            join = smooth((p - .26 - .10 * c[0]) / .16)
            leave = smooth((p - .84 - .035 * c[1]) / .075)                # what trails behind shows how quick it is
            whole += join / 14
            own = line.mean(0)
            far = (-150 + 300 * ((k * .618 + .3) % 1), -112 + 224 * ((k * .755 + .1) % 1))
            far = (far[0] + 26 * pink(.25 * t, k), far[1] + 22 * pink(.25 * t, k + 30))
            hover = (4 * pink(.9 * t, 50) - 14, 10 + 4 * pink(.9 * t, 51))
            here = (hover[0] + z * own[0] + 330 * leave, hover[1] + z * own[1] - 190 * leave)
            x, y = mid(far, here, join)
            y -= 30 * math.sin(math.pi * join) * (c[2] - .5) * 2
            w = (1 - join) * (TAU * c[3] + .5 * pink(.3 * t, k + 60)) * (1 if c[4] > .5 else -1) - .35 * math.sin(math.pi * leave)
            points = put([tuple(q) for q in line - own], x, y, w, z * (.8 + .2 * join))
            if tone == "accent":
                tone = v.pal.mix(layered(.35 + .55 * math.sin(.8 * t)), "accent", .25) if join > 0 else "accent"
                tone = v.pal.mix("accent", tone, join)
            tube(v, points, [.5, wide * z, .6], tone, .55 + .45 * join)
            if 0 < join < 1:
                v.spark(x, y, math.sin(math.pi * join) * .7, .7)
        done = step(p, .44, .48) * (1 - step(p, .83, .86))
        v.glow(10, 0, 120, .40 * done)
        eye = put([(28.5, -26.5)], 4 * pink(.9 * t, 50) - 14, 10 + 4 * pink(.9 * t, 51), 0, z)[0]
        v.dot(*eye, 3.6, "text", done)                                      # with the eye it looks back
        v.spark(*eye, math.exp(-max(0, (p - .46) * self.seconds) * 1.2) * done, 1.2)
        v.tick(sum(p > .34 + .10 * self.chance[10 * k] for k in range(14)), 0, 0, "marimba", .7, height=.2 + .6 * whole)


def test():
    a, b = layered(0), layered(1.0)
    assert a[0] > .8 > .3 > a[1] and max(b[1], b[2]) > b[0] + .2, (a, b)      # red from in front, not from the side
    way = np.array([tip(q) for q in np.linspace(0, 1, 401)])
    assert np.allclose(way[0], way[-1], atol=1e-9) and abs(way[100, 0]) < 1e-6 and abs(way[100, 1] - way[300, 1]) < 1e-6       # an eight: it crosses itself in the middle
    assert (way[50, 1] - way[350, 1]) * (way[150, 1] - way[250, 1]) < 0
    q = Hummingbird(dict(what="flowers"), Rng(5))
    where = np.array([q.bill(p)[0] for p in np.linspace(0, 1, 6001)])
    assert np.hypot(*np.diff(where, axis=0).T).max() < 5, "it jumps"
    for k, begin, end in q.VISITS:
        o, _, drinks, at = q.bill((begin + end) / 2)
        assert at == k and drinks == 1 and math.dist(o, q.FLOWERS[k]) < 6
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for what in Hummingbird.WHATS:
            q = Hummingbird(dict(what=what), Rng(5))
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 40):
                    q.draw(v, float(t), .5)
    print("hummingbird all right")


if __name__ == "__main__":
    test()
