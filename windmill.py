"""The picture "windmill": what blows against you becomes bread, or light.

  flour   the wind takes somebody's hat, and it goes round on a sail from then on. The same wind turns the shaft, the wheels and the stone; grain runs in, flour runs out, and there is bread
  power   three wind turbines and a village at night. The power of the wind grows with the third power of its speed: wind 1, 2, 3 lights 1, 8, 27 houses
Sails and rotors turn as fast as the wind blows (their tips keep a fixed ratio to it), so their angle is the integral of the wind; what is ground is the integral of its third power.
The mill clacks as mills do, once for each sail that passes; the three winds are three levels in the music (ticks.py).

  python3 windmill.py       tests
"""
import math

import cairo
import numpy as np

import nightsky
import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box, person
from naturalist import shades
from performers import view
from rng import Rng
from stage import pink, step
from work import Gesture, mid, put

TAU = 2 * math.pi
HUB, SAIL = (-52.0, -58.0), 66.0                       # of the mill: where its sails turn, and how long they are
TURN = .95                                             # rad/s in a wind of 1
CAUGHT = .20                                           # the part of the scene at which the hat hangs on the sail
WINDS = ((.06, .14), (.34, .44), (.62, .72))           # when the wind of the night rises to 1, 2, 3; if the great moment of the film is in this scene, it is 3 just then
LOAVES = 5
STEP = .02                                             # s, for the integrals


class Windmill(Gesture):
    """A windmill: flour (an old mill, open to look inside: the wind steals a hat, which goes round on a sail; the sails turn the shaft, the wheels and the millstone, grain runs in, flour runs out, and in the end there is bread), power (wind turbines and a village at night: twice the wind gives eight times the power, three times the wind twenty-seven times: 1, 8, 27 houses are lit)"""
    about = ("flour: turning resistance into something good, using what one cannot stop, change, adversity, invention, food, patient work, old craft, Holland; "
             "power: wind energy, renewable energy, electricity, a small difference that makes a large one, what is free and is there for all")
    options = dict(what="flour")
    WHATS = ["flour", "power"]
    seconds = 18.0

    def draw(self, v, t, u):
        with view(v):
            super().draw(v, t, u)

    def wind(self, t):
        """How fast it blows, 1: a good wind"""
        p = np.clip(np.asarray(t, float) / self.seconds, 0, 1)
        if self.what == "power" and self.peak and .3 * self.seconds < self.peak < .95 * self.seconds:
            p = np.interp(p, [0, self.peak / self.seconds, 1], [0, WINDS[-1][1], 1])
        rise = lambda a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((p - a) / (b - a), 0, 1))
        if self.what == "power":
            return sum(rise(a, b) for a, b in WINDS)
        return .25 + .95 * rise(.05, .16) + .5 * rise(.45, .60)

    def sums(self, t):
        """-> the angle of the sails, rad, and what is ground, 0 .. 1 at the end of the scene"""
        if getattr(self, "kept", (None,))[0] != (self.seconds, self.peak):
            at = np.arange(0, self.seconds + STEP, STEP)
            w = self.wind(at)
            turned, ground = (np.concatenate([[0], np.cumsum((q[1:] + q[:-1]) / 2 * STEP)]) for q in (TURN * w, w ** 3))
            self.kept = (self.seconds, self.peak), at, turned, ground / ground[-1]
        _, at, turned, ground = self.kept
        beyond = max(0.0, t - at[-1]) * TURN * float(self.wind(at[-1]))
        return float(np.interp(t, at, turned)) + beyond, float(np.interp(t, at, ground))

    def streaks(self, v, t, a, low=-140, high=90, n=16):
        """The wind itself: thin lines that curl at their end. It blows from right to left, as it does for the hat, the grain, the clouds and the steam"""
        gone = self.sums(t)[0] / TURN
        for k in range(n):
            q = self.chance[400 + 3 * k:403 + 3 * k]
            x = (q[0] * 460 + gone * (70 + 40 * q[2])) % 460 - 230
            y = low + (high - low) * (k + q[1]) / n
            line = [(x + d, y + 3 * math.sin(.05 * (x + d) + 6 * q[2])) for d in range(0, 44, 4)]
            if k % 3 == 0:
                end = line[-1]
                line += [(end[0] + 5 * math.sin(w), end[1] - 5 + 5 * math.cos(w)) for w in np.linspace(0, 4.2, 9)]
            v.path([(-a_, b) for a_, b in line], 1.2, "text", a * step(230 - abs(x), 0, 50), cap=True)

    # ---------------------------------------------------------------- the mill
    def hat(self, v, x, y, w, z=1.0):
        for shape, tone in (([(-11, 0), (11, 0), (9, 2.6), (-9, 2.6)], (.62, .24, .18)), ([(-6, 0), (-5, -8), (5, -8), (6, 0)], (.74, .30, .22))):
            v.path(put(shape, x, y, w, z), .5, (.30, .12, .10), 1, closed=True, fill=tone)

    def wheel(self, v, x, y, wide, high, turned, teeth, wood):
        """A lying wheel, seen from its side: its pegs go by"""
        v.path(box(x, y, wide, high, 1.5), .8, v.pal.mix(wood, (0, 0, 0), .5), 1, closed=True, fill=wood)
        for k in range(teeth):
            w = (turned + TAU * k / teeth) % TAU
            if math.cos(w) > 0:
                px = x + .5 * wide * math.sin(w)
                v.path([(px, y - .5 * high - 3), (px, y + .5 * high)], 1.6, v.pal.mix(wood, (1, 1, 1), .35), .4 + .6 * math.cos(w))

    def loaf(self, v, x, y, z=1.0):
        v.path(put([(9.5 * math.cos(w), 5.2 * math.sin(w) * (1 if math.sin(w) < 0 else .55)) for w in np.linspace(0, TAU, 25)[:-1]], x, y, 0, z), .7, (.45, .25, .10), 1, closed=True, fill=(.84, .56, .27))
        v.lines([((x + z * (q - 1.6), y - 1 * z), (x + z * (q + 1.6), y - 4.2 * z)) for q in (-4, 0, 4)], 1.1 * z, (.98, .84, .60), 1)

    def draw_flour(self, v, t):
        p, base = self.p, 104.0
        turned, ground = self.sums(t)
        blow = float(self.wind(t))
        hx, hy = HUB
        shades(v, -150, base, lambda f: v.pal.mix(v.pal.mix((.42, .64, .86), "background", .14), (1.0, .90, .74), f ** 1.4))
        v.dot(120, -98, 14, (1.0, .94, .74), 1)
        v.glow(120, -98, 70, .2, "light")
        for k, (x, y, z) in enumerate(((-150, -112, 1.0), (40, -124, .7), (150, -60, .8))):                # clouds go with the wind
            x = (x + 200 - 9 * turned / TURN) % 420 - 210
            for j in range(3):
                v.path(arc(x + 14 * z * (j - 1), y - (5 if j == 1 else 0), 14 * z, q=.52, n=19), 0, "main", 1, closed=True, fill=(1, 1, 1), fill_a=.7)
        v.path([(-190, 150)] + [(x, 66 - 8 * math.sin(.018 * x + .8) - 3 * math.sin(.05 * x)) for x in range(-190, 200, 8)] + [(190, 150)], 0, "main", 1, closed=True, fill=(.56, .68, .46))
        shades(v, base - 14, 150, lambda f: mid((.50, .64, .32), (.32, .46, .20), f))
        for k in range(90):                                                                                    # the grain, bent by the wind
            q = self.chance[3 * k:3 * k + 3]
            x, y = -188 + 82 * q[0], 88 + 34 * q[1]
            lean = -5 * blow - 4 * pink(.6 * t + .008 * x, 2) * blow
            top = x + lean, y - 21 - 5 * q[2]
            v.path([(x, y), (x + .3 * lean, y - 12), top], .9, (.80, .62, .24), 1)
            v.path([(top[0] - .15 * lean, top[1] + 5), top], 2.6, (.94, .76, .34), 1, cap=True)
        # the tower, open in front
        stone, wood = (.90, .86, .78), (.58, .42, .27)
        wall = [(hx - 45, base + 4), (hx - 28, hy + 8), (hx + 28, hy + 8), (hx + 45, base + 4)]
        v.path(wall, 1.4, (.36, .32, .28), 1, closed=True, fill=stone)
        inside = [(hx - 35, base), (hx - 22, hy + 30), (hx + 22, hy + 30), (hx + 35, base)]
        v.path(inside, 1, (.36, .32, .28), 1, closed=True, fill=(.24, .19, .16))
        v.glow(hx, hy + 90, 46, .25)
        v.path([(hx - 27, 36), (hx + 27, 36)], 2.6, wood, 1)                                                    # the floor with the stones
        v.path([(hx, hy + 14), (hx, 26)], 5, (.70, .54, .36), 1)                                                # the shaft
        v.path([(hx - 1.2 + 1.6 * math.sin(3 * turned), hy + 30), (hx - 1.2 + 1.6 * math.sin(3 * turned), 26)], 1, (.90, .76, .54), .8)
        self.wheel(v, hx, hy + 42, 34, 5, 3 * turned, 18, wood)
        for y, spin, tone in ((31, 0, (.58, .58, .60)), (23, 5 * turned, (.74, .74, .76))):                      # the lower stone lies, the upper one turns
            v.path(box(hx, y, 46, 7, 2), .8, (.25, .25, .27), 1, closed=True, fill=tone)
            if spin:
                for k in range(7):
                    w = (spin + TAU * k / 7) % TAU
                    if math.cos(w) > 0:
                        v.path([(hx + 22 * math.sin(w), 20.5), (hx + 22 * math.sin(w + .16), 26)], 1.1, (.36, .36, .40), .8 * math.cos(w))
        v.path([(hx + 8, 1), (hx + 23, 1), (hx + 17, 12), (hx + 13, 12)], 1, (.30, .22, .15), 1, closed=True, fill=wood)      # the hopper
        v.path([(hx + 9, 2), (hx + 15.5, -3.5 + 3 * math.sin(3 * t) * .2), (hx + 22, 2)], 0, "main", 1, closed=True, fill=(.94, .76, .34))
        runs = step(p, .16, .20)
        for k in range(16):
            f = (k / 16 + 1.7 * turned / TURN) % 1
            v.dot(hx + 15 + 1.4 * math.sin(9 * k), 12 + 8 * f, .95, (.94, .76, .34), runs)
        v.path([(hx - 22, 33), (hx - 14, 48)], 3.4, wood, 1, cap=True)                                          # the chute, and flour falls into a sack
        full = ground
        for k in range(34):
            f = (self.chance[600 + k] + 1.5 * turned / TURN) % 1
            v.dot(hx - 13 + 2.6 * math.sin(7 * k), 49 + (38 - 16 * full) * f, .9 + .5 * self.chance[640 + k], (1, 1, .97), .9 * runs)
        v.path([(hx - 24, base - 1), (hx - 25, 84), (hx - 20, 80), (hx - 5, 80), (hx, 84), (hx - 1, base - 1)], 1, (.44, .34, .22), 1, closed=True, fill=(.80, .70, .52))
        v.path([(hx - 21, 81), (hx - 12.5, 80 - 10 * full), (hx - 4, 81)], 0, "main", 1, closed=True, fill=(1, 1, .97), fill_a=runs)
        v.path([(hx - 32, hy + 10), (hx - 24, hy - 14), (hx, hy - 26), (hx + 24, hy - 14), (hx + 32, hy + 10)], 1.4, (.24, .14, .12), 1, closed=True, fill=(.46, .24, .18))
        # the sails: a lattice, and cloth on it
        ends = []
        for k in range(4):
            w = turned + TAU * k / 4 + .3
            at = lambda q: put(q, hx, hy, w)
            v.path(at([(0, 0), (SAIL, 0)]), 3, (.36, .26, .18), 1, cap=True)
            cloth = [(13, 1), (SAIL - 2, 1), (SAIL - 2, 15), (13, 13)]
            v.path(at(cloth), .8, (.36, .26, .18), 1, closed=True, fill=(.98, .95, .88), fill_a=.90)
            v.lines([tuple(at([(a, 1), (a, 14)])) for a in np.linspace(13, SAIL - 2, 8)] + [tuple(at([(13, 7.5), (SAIL - 2, 8)]))], .7, (.48, .38, .28), .8)
            ends.append((at([(SAIL - 3, 3)])[0], w))
        v.dot(hx, hy, 6, (.30, .22, .16), 1)
        v.dot(hx, hy, 2.6, "accent", 1)
        # who was only annoyed by the wind
        x, feet, h = 78.0, base + 24, 92.0
        angry = step(p, .10, .17)
        head = x - 1, feet - .945 * h
        hold = [mid((-15, -34), (-22, -78), angry * (1 - step(p, .30, .38))), mid((13, -36), (-13, -82), angry * (1 - step(p, .24, .32)))]
        meal = step(p, .80, .88)
        hold = [mid(q, (s * 9 - 8, -52), meal) for q, s in zip(hold, (-1, 1))]
        person(v, x, feet, h, "accent", self.who(4, 0), hold, look=-1)
        f = step(p, .10, CAUGHT)
        caught = self.sums(CAUGHT * self.seconds)[0]
        sail = min(range(4), key=lambda k: abs(math.remainder(caught + TAU * k / 4 + .3 + TAU / 8, TAU)))      # the one that is up on the right then
        if f < 1:                                                                                              # the wind has it, and then the sail
            end = put([(SAIL - 3, 3)], hx, hy, caught + TAU * sail / 4 + .3)[0]
            spot = mid(head, end, f)
            self.hat(v, spot[0] + 30 * math.sin(math.pi * f), spot[1] - 34 * math.sin(math.pi * f), 7 * f * (f > 0))
        else:
            (px, py), w = ends[sail]
            self.hat(v, px, py, .5 * math.sin(w))
        # and what became of it
        v.path([(112, base + 2), (176, base + 2)], 4.5, wood, 1, cap=True)
        v.lines([((118, base + 3), (116, base + 32)), ((170, base + 3), (172, base + 32))], 3.4, wood, 1)
        for k in range(LOAVES):
            done = step(ground, (k + .75) / (LOAVES + .6), (k + 1.15) / (LOAVES + .6))
            spot = (125 + 19 * k, base - 3) if k < 3 else (134.5 + 19 * (k - 3), base - 11.5)
            if done > 0 and not (k == LOAVES - 1 and meal > 0):
                self.loaf(v, *spot, z=step(done, 0, .8))
                if done < 1:
                    v.spark(*spot, 1 - done, 1.3)
        if meal > 0:
            self.loaf(v, *mid((153.5, base - 11.5), (x - 8, feet - 54), meal), z=1.15)
        for k in range(4):                                                                                      # warm bread
            a = step(ground, .5, .7) * .35
            v.path([(128 + 13 * k + 2.4 * math.sin(.25 * d + 2 * t + k) - .3 * d * blow, base - 14 - d) for d in range(0, 24, 3)], 1.3, "text", a, cap=True)
        self.streaks(v, t, .30 + .12 * blow, -140, 70)
        v.tick(4 * turned / TAU, hx, hy, "wood", .45, height=.2)

    # ---------------------------------------------------------------- the turbines
    def houses(self):
        """27 of them, the far ones first: (x, y, size, what lights it: its number)"""
        r, out = Rng(23), []
        while len(out) < 27:
            some = [(r.uniform(-34, 172), r.uniform(48, 126)) for _ in range(30)]
            out.append(max(some, key=lambda q: min([math.hypot(q[0] - x, 1.9 * (q[1] - y)) for x, y in out] or [0])))
        return out

    def lit(self, t):
        """How many houses have light: the third power of the wind"""
        return float(self.wind(t)) ** 3

    def draw_power(self, v, t):
        blow, much = float(self.wind(t)), self.lit(t)
        turned = self.sums(t)[0]
        shades(v, -150, 60, lambda f: v.pal.mix((.035, .05, .13), (.20, .22, .38), f ** 1.6))
        nightsky.draw(v, self.chance[0], t, 0, 1, most=5.2, size=1.3)
        far = [(x, 34 - 15 * math.sin(.017 * x + 2.2) - 5 * math.sin(.047 * x)) for x in range(-190, 200, 8)]
        v.path([(-190, 150)] + far + [(190, 150)], 0, "main", 1, closed=True, fill=(.10, .13, .20))
        shades(v, 44, 150, lambda f: mid((.10, .15, .17), (.05, .08, .09), f))
        post, blade = (.82, .85, .90), (.94, .96, 1.0)
        for n, (x, y, z) in enumerate(((-52, 44, .62), (-152, 58, .74), (-100, 118, 1.25))):
            top = y - 132 * z
            v.path([(x - 3.2 * z, y), (x - 1.6 * z, top), (x + 1.6 * z, top), (x + 3.2 * z, y)], 0, "main", 1, closed=True, fill=v.pal.mix(post, (.10, .13, .20), .35 - .2 * z))
            for k in range(3):
                w = 1.35 * turned / z + TAU * k / 3 + 1.1 * n
                v.path(put([(0, -2.2), (12, -4.0), (62, -.6), (62, .4), (12, 1.6), (0, 2.0)], x, top, w, z), 0, "main", 1, closed=True, fill=blade)
            v.dot(x, top, 3.6 * z, post, 1)
            # the current runs down and over to the village
            road = [(x, top), (x, y), (x + 26, y + 6), (-34, 92)]
            v.path(road[1:], 1, (.30, .34, .42), .7)
            long = [math.dist(a, b) for a, b in zip(road, road[1:])]
            for k in range(5):
                s = ((k / 5 + .32 * turned / TURN) % 1) * sum(long)
                j = 0
                while j < len(long) - 1 and s > long[j]:
                    s, j = s - long[j], j + 1
                spot = mid(road[j], road[j + 1], s / long[j])
                v.spark(*spot, min(1, blow) * .8, .35 + .16 * blow)
        some = self.houses()
        for k in sorted(range(27), key=lambda k: some[k][1]):
            x, y = some[k]
            z, on = .62 + .5 * (y - 48) / 78, step(much, k + .35, k + .98)
            wall = mid((.17, .19, .25), (.44, .36, .30), .7 * on)
            v.path(box(x, y - 7 * z, 19 * z, 14 * z), 0, "main", 1, closed=True, fill=wall)
            v.path([(x - 12.5 * z, y - 13.5 * z), (x, y - 24 * z), (x + 12.5 * z, y - 13.5 * z)], 0, "main", 1, closed=True, fill=mid((.10, .11, .16), (.34, .17, .14), .7 * on))
            if on > 0:
                v.glow(x, y - 7 * z, 26 * z, .55 * on)
            for q in (-4.4, 4.4):
                v.path(box(x + q * z, y - 7.5 * z, 5 * z, 6 * z), 0, "main", 1, closed=True, fill=mid((.07, .08, .12), (1.0, .86, .48), on))
        self.streaks(v, t, .10 + .09 * blow, -130, 40, 14)
        for x, number, what in ((48, f"{blow:.0f}" if abs(blow - round(blow)) < .05 else f"{blow:.1f}", "wind"), (134, int(much + .03), "house lit" if int(much + .03) == 1 else "houses lit")):
            v.words(x, -100, str(number), 34, "text", 1, bold=True, align=.5, halo=True)
            v.words(x, -83, what, 12, "text", 1, align=.5, halo=True)
        v.tick(min(3.0, blow + 1e-9), 60, 60, "level", 1.0, height=.05 + .3 * blow)


def test():
    import colors
    import stage
    q = Windmill(dict(what="power"), Rng(3))
    hold = [np.mean(WINDS[k][1:] + (WINDS[k + 1][:1] if k < 2 else (1.0,))) * q.seconds for k in range(3)]
    assert [round(q.lit(t), 6) for t in hold] == [1, 8, 27], "twice the wind, eight times the power"
    q.peak = 10.0
    assert q.lit(10.0) == 27 and q.lit(9.8) < 27 and q.lit(q.seconds) == 27, "all the light at the great moment"
    q.peak = None
    spots = q.houses()
    assert len(spots) == 27 and min(math.dist(a, b) for i, a in enumerate(spots) for b in spots[:i]) > 11
    t = np.linspace(0, q.seconds, 300)
    a = np.array([q.sums(x)[0] for x in t])
    fast = np.gradient(a, t)
    assert np.all(np.diff(a) >= 0) and np.abs(fast - TURN * q.wind(t)).max() < .06, "as fast as the wind"
    pal = stage.Palette(colors.scheme("deep-water"))
    for what in Windmill.WHATS:
        for seconds in (9.0, 24.0):
            q = Windmill(dict(what=what), Rng(5))
            q.seconds, ticks = seconds, []
            v = stage.View(cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)), pal, 32, 26, 0, 0, .17, 1)
            v.tick = lambda count, x, y, kind, a=1.0, height=None, name="": ticks.append(count)
            for x in np.linspace(-1, seconds + 4, 200):
                q.draw(v, float(x), .5)
                assert (v.ox, v.oy, v.z) == (32, 26, .17)
            assert ticks == sorted(ticks) and max(np.diff(ticks)) < 1
            assert what == "flour" or int(ticks[-1]) == 3
    print("windmill all right")


if __name__ == "__main__":
    test()
