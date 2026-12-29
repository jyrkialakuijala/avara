"""The picture "dominoes": three or four dry concepts are shot with a sling at the "tower of xyzzy", where xyzzy is what one wants to get rid of. Each shot brings down more than the one before.

What falls has a reason: a stone stays only if its middle lies over what carries it. So a hit high up costs a few stones, and one below all those that stood on them. What falls, falls freely.

  python3 dominoes.py       tests
"""
import functools
import math

import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import box
from rng import Rng
from stage import step, width_of
from tales import curve
from work import Work, mid, put

TAU = 2 * math.pi
WIDE, HIGH, ROWS, COLUMNS = 26.0, 13.0, 12, 5
MIDDLE, FLOOR, G = 66.0, 108.0, 520.0                        # of the tower; the ground; gravity in units of the picture / s^2
SLING, FLIGHT = (-128.0, 44.0), .55
DOTS = {0: (), 1: ((0, 0),), 2: ((-1, -1), (1, 1)), 3: ((-1, -1), (0, 0), (1, 1)), 4: ((-1, -1), (1, 1), (-1, 1), (1, -1)), 5: ((-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)),
        6: ((-1, -1), (1, 1), (-1, 1), (1, -1), (-1, 0), (1, 0))}


def tower():
    """{(row from below, column): (x, y)}; each row lies a third of a stone aside, by turns"""
    return {(r, c): (MIDDLE + WIDE * (c - (COLUMNS - 1) / 2) + (-1) ** r * WIDE / 6, FLOOR - HIGH * (r + .5)) for r in range(ROWS) for c in range(COLUMNS)}


def standing(some, places):
    """Those of some that stay: the middle of a stone is over what carries it"""
    stay = set()
    for r, c in sorted(some):
        x = places[r, c][0]
        under = [places[q][0] for q in stay if q[0] == r - 1 and abs(places[q][0] - x) < WIDE - 1e-6]
        if r == 0 or (under and min(max(x - WIDE / 2, u - WIDE / 2) for u in under) <= x <= max(min(x + WIDE / 2, u + WIDE / 2) for u in under)):
            stay.add((r, c))
    return stay


@functools.lru_cache(8)
def shots(n):
    """Where each one hits, and what falls: -> [(the place, {stone: s after the hit}, those that were hit)]. Each goes lower than the one before. Of all such plans in which more fall
    each time, the one that comes nearest to "twice as many as before" """
    places, best = tower(), [1e9, None]
    share = [ROWS * COLUMNS * 2.0 ** k / (2 ** n - 1) for k in range(n)]

    def plan(k, left, row, before, off, done):
        if off >= best[0]:
            return
        if k == n:
            best[:] = off, done
            return
        for low in range(n - 1 - k, row):
            side = [places[q][0] for q in left if q[0] == low]
            if side:
                at = (min(side) - WIDE / 2, places[low, 0][1])
                hit = {q for q in left if math.dist(places[q], at) < 24 + 8 * k}
                gone = left if k == n - 1 else left - standing(left - hit, places)      # (the last one shakes them all)
                if len(gone) > before:
                    plan(k + 1, left - gone, low, len(gone), off + abs(math.log(len(gone) / share[k])), done + [(at, {q: 0.0 if q in hit else .05 + .0045 * math.dist(places[q], at) for q in gone}, hit)])
    plan(0, set(places), ROWS, 0, 0.0, [])
    return best[1]


class Dominoes(Work):
    """A tower of dominoes with a name, such as "tower of waste", and three or four concepts that are shot at it with a sling: each one lights up, and brings down more stones than the one before, until nothing stands"""
    about = ("getting rid of something bad step by step, measures against a problem, fighting waste, bureaucracy, debt, noise, errors or prejudice, playful destruction, special fun for 3 or 4 dry concepts; increasing effect. "
             "names: what is shot, 3 or 4 short words; tower: what is written on it, 'tower of' and the thing that shall go. Never for people, nor where real buildings fell")
    options = dict(names=["measure", "simplify", "share"], tower="tower of xyzzy")
    least = dict(names=(2, 5))
    WHATS, what = ["dominoes"], "dominoes"

    @classmethod
    def wrong(cls, given):
        return pictures.Picture.wrong.__func__(cls, given)

    def make(self, r):
        super().make(r)
        self.places, self.shots = tower(), shots(len(self.names))
        self.falls = {}                                                  # stone: (shot, s after it, velocity, spin, where it comes to rest, how it lies)
        heap = {}
        for k, (at, some, hit) in enumerate(self.shots):
            for q in sorted(some, key=lambda q: (some[q], q)):
                a = [r.uniform() for _ in range(5)]
                push = (70 + 95 * a[0]) if q in hit else (a[0] - .25) * 60
                up = -(30 + 70 * a[1]) if q in hit else 0.0
                x0, y0 = self.places[q]
                ground = FLOOR + 4 + 25 * a[3]
                lasts = (-up + math.sqrt(up * up + 2 * G * (ground - y0))) / G
                x = min(168.0, max(-62.0, x0 + push * lasts))
                push = (x - x0) / lasts
                b = round(x / WIDE)
                ground -= min(34, 5.5 * heap.get(b, 0))                  # on those that lie there
                heap[b] = heap.get(b, 0) + 1
                lasts = (-up + math.sqrt(up * up + 2 * G * max(1.0, ground - y0))) / G
                turn = math.pi * round((1 if push > 0 else -1) * (.4 + 2.2 * a[2]) * lasts) + .35 * (a[4] - .5)
                self.falls[q] = k, some[q], ((x - x0) / lasts, up), turn, (x, ground), lasts
        self.pips = {q: (r.below(7), r.below(7)) for q in self.places}

    def times(self):
        """When each shot hits, s"""
        n, T = len(self.names), self.seconds
        return [T * (.20 + .56 * k / (n - 1)) for k in range(n)]

    def stone(self, v, q, x, y, w, hot=0.0):
        ivory = v.pal.mix(v.pal.mix((.95, .92, .84), "background", .10 if v.pal.dark else 0), "accent", .10 + .5 * hot)
        ink = (.12, .11, .13)
        to = lambda some: put(some, x, y, w)
        v.path(to(box(0, 0, WIDE - .8, HIGH - .8, 2.2)), .7, v.pal.mix(ivory, ink, .45), 1, closed=True, fill=ivory)
        v.path(to([(0, -HIGH / 2 + 2.4), (0, HIGH / 2 - 2.4)]), .8, ink, .6)
        v.dots([to([(s * WIDE / 4 + 3.3 * a, 3.0 * b)])[0] for s, n in zip((-1, 1), self.pips[q]) for a, b in DOTS[n]], 1.05, ink)

    def capsule(self, v, x, y, name, a, bright, w=0.0, z=1.0):
        size = 13.0 * z
        wide = min(104.0, width_of(v.c, name, size, True)) + 18 * z
        v.glow(x, y, 46, .6 * bright * a)
        v.path(put(box(0, 0, wide, 22 * z, 10 * z), x, y, w), 1.1, v.pal.mix("steel", "accent", bright), a, closed=True, fill=v.pal.mix("background", "accent", .10 + .30 * bright), fill_a=a)
        v.words(x, y + 4.6 * z, name, size, v.pal.mix("silver", "text", bright), a, bold=True, align=.5, most=104)

    def draw(self, v, t, u):
        t = max(0.0, t)
        self.p = p = min(1.0, t / self.seconds)
        times = self.times()
        v.glow(MIDDLE, 20, 190, .30)
        v.path([(-186, FLOOR), (186, FLOOR), (186, 152), (-186, 152)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", "steel", .38))
        shake = sum(math.exp(-5 * (t - q)) * math.sin(50 * (t - q)) * (1 + k) for k, q in enumerate(times) if t >= q)
        # what stands, then its name, then what falls
        falling, count = [], 0.0
        top = 0
        for q in sorted(self.places):
            k, late, *_ = self.falls[q]
            if t < times[k] + late:
                x, y = self.places[q]
                top = max(top, q[0] + 1)
                near = math.exp(-math.dist((x, y), self.shots[k][0]) / 26) * step(t, times[k] - .25, times[k])
                self.stone(v, q, x + .30 * shake * (q[0] + 1) / 6, y, 0, near)
            else:
                falling.append(q)
        gone = times[-1] + .12                                           # the name goes with the last stones
        drop = .5 * G * max(0.0, t - gone) ** 2
        y = FLOOR - HIGH * top - 15 if top else FLOOR - HIGH * 6 - 15
        if t < gone:                                                     # it sinks with the top of the tower, softly
            tops = [max((q[0] + 1 for q, f in self.falls.items() if times[f[0]] + f[1] > s), default=0) for s in np.linspace(t - .5, t, 9)]
            y = FLOOR - HIGH * float(np.mean(tops)) - 15
        else:
            tops = max(q[0] + 1 for q, f in self.falls.items() if f[0] == len(times) - 1)
            y = min(FLOOR + 14, FLOOR - HIGH * tops - 15 + drop)
        tilt = 0.0 if t < gone else min(.22, .5 * (t - gone))
        a = 1 - .75 * step(t, gone + .8, gone + 2.2)
        v.path(put(box(0, 0, 122, 22, 3), MIDDLE + .5 * shake, y, tilt), 1, "silver", a, closed=True, fill=v.pal.mix("background", "main", .45), fill_a=a)
        c, at = v.c, v.p(MIDDLE + .5 * shake, y)
        c.save()
        c.translate(*at)
        c.rotate(tilt)
        c.translate(-at[0], -at[1])
        v.words(MIDDLE + .5 * shake, y + 4.8, self.tower, 14, "text", a, bold=True, align=.5, most=112)
        c.restore()
        for q in sorted(falling, key=lambda q: self.falls[q][4][1]):
            k, late, (vx, vy), turn, rest, lasts = self.falls[q]
            s = t - times[k] - late
            x0, y0 = self.places[q]
            if s < lasts:
                self.stone(v, q, x0 + vx * s, y0 + vy * s + .5 * G * s * s, turn * s / lasts, 1 - step(s, 0, .3))
            else:
                hop = 7 * math.exp(-7 * (s - lasts)) * abs(math.sin(11 * (s - lasts)))
                self.stone(v, q, rest[0], rest[1] - hop, turn)
            count += min(1.0, max(0.0, (s - lasts) * FPS + 1))
        # the sling
        wood = v.pal.mix((.55, .37, .22), "accent", .12)
        ends = ((SLING[0] - 9, SLING[1] - 2), (SLING[0] + 11, SLING[1] - 2))
        v.path(curve([(SLING[0], FLOOR + 6), (SLING[0], SLING[1] + 32), ends[0]], 14).tolist(), 7, wood, 1, cap=True)
        v.path(curve([(SLING[0], SLING[1] + 32), (SLING[0] + 6, SLING[1] + 20), ends[1]], 10).tolist(), 6, wood, 1, cap=True)
        strap = v.pal.mix("accent", "text", .15)
        before = [k for k, q in enumerate(times) if t < q]
        k = before[0] if before else None
        pull = 0.0
        if k is not None:
            fly = times[k] - FLIGHT
            begin = times[k - 1] + .75 if k else .03 * self.seconds
            pull = step(t, fly - .55 * (fly - begin), fly - .08) if t < fly else 0.0
        bag = (SLING[0] - 34 * pull, SLING[1] + 10 * pull)
        if k is None or t >= fly:
            s = t - (fly if k is not None else times[-1] - FLIGHT)
            bag = (SLING[0] + 9 * math.exp(-5 * s) * math.cos(34 * s), SLING[1])
        for q in ends:
            v.path([q, bag], 1.8, strap, .9, cap=True)
        # the concepts
        for j, name in enumerate(self.names):
            home = (-112.0, -124.0 + 27.0 * j)
            hit, fly = times[j], times[j] - FLIGHT
            begin = times[j - 1] + .75 if j else .03 * self.seconds
            at = self.shots[j][0]
            aim = (at[0] - 14, at[1])
            if t < begin:
                self.capsule(v, *home, name, .55, 0.0)
            elif t < fly:
                f = step(t, begin, begin + .45 * (fly - begin))
                x, y = mid(home, SLING, f)
                pulled = step(t, fly - .55 * (fly - begin), fly - .08)
                self.capsule(v, x - 34 * pulled, y + 10 * pulled, name, .55 + .45 * f, .5 * f)
            elif t < hit:
                f = (t - fly) / FLIGHT
                from_ = (SLING[0] - 34, SLING[1] + 10)
                x, y = mid(from_, aim, f)
                self.capsule(v, x, y - .5 * G * FLIGHT ** 2 * f * (1 - f), name, 1, .5 + .5 * f)
            else:                                                        # it goes back to its place, and stays lit
                f = step(t - hit, 0, 1.0)
                x, y = mid(aim, home, f)
                self.capsule(v, x, y - 60 * math.sin(math.pi * f), name, 1, .55 + .45 * math.exp(-(t - hit) / 1.2))
                if t - hit < .4:
                    v.spark(*at, 1 - (t - hit) / .4, 2.4 + j)
        v.tick(sum(min(1.0, max(0.0, (t - q) * FPS + 1)) for q in times), MIDDLE - 60, 0, "drum", 1.0, height=.2, name="hit")
        v.tick(.999 * count, MIDDLE, FLOOR, "wood", .55, height=.75, name="fall")


FPS = 24.0


def test():
    places = tower()
    assert standing(set(places), places) == set(places), "it does not stand by itself"
    for n in range(2, 6):
        some = shots(n)
        fell = [len(q[1]) for q in some]
        assert sum(fell) == ROWS * COLUMNS and all(a < b for a, b in zip(fell, fell[1:])), (n, fell)
        left = set(places)
        for _, gone, _ in some[:-1]:
            left -= set(gone)
            assert standing(left, places) == left, "a stone hangs in the air"
        print(f"{n} shots: {fell}")
    import cairo
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for names in (["a", "b"], ["a", "b", "c", "d", "e"]):
            q = Dominoes(dict(names=names, tower="tower of noise"), Rng(5))
            for (x, y) in [f[4] for f in q.falls.values()]:
                assert abs(x) < 185 and 60 < y < 140
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 24):
                    q.draw(v, float(t), .5)
    assert Dominoes.wrong({}) == [] and Dominoes.wrong(dict(names=["a"]))
    print("dominoes all right")


if __name__ == "__main__":
    test()
