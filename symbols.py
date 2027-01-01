"""Symbols for ideas: the glyphs of all fonts here, found by their Unicode names, and drawn ones, each of which is a family with parameters.

  find("exponential change", r)     something that stands for it: ("drawn", name), ("glyph", (font, code)) or ("form", name)
  figure(what, r, n)                it as a cloud of points (forms.Form)
  ornament(f, how, r, n)            a figure repeated by a symmetry, or a figure made of itself
python3 symbols.py            how many there are for each idea;      python3 symbols.py find WORDS
"""
import functools
import math
import re
import subprocess
import unicodedata

import cairo
import numpy as np

from scipy.spatial import cKDTree

import automata  # noqa: F401  (its rules are forms, too)
import forms
from forms import Form, TAU, fit, many, solid, stipple, strokes

DRAWN = {}
FONTS = ["Noto Sans Symbols2", "Noto Sans Symbols", "DejaVu Sans", "Noto Music", "FreeSerif", "Noto Color Emoji"]     # the first that has a sign draws it
ORNATE = ["Noto Sans Egyptian Hieroglyphs", "Noto Sans Anatolian Hieroglyphs", "Noto Sans Cuneiform", "Noto Serif Tibetan", "Noto Sans Javanese", "Noto Sans Balinese",
          "Noto Serif Khmer", "Noto Sans Glagolitic", "Noto Sans Mongolian", "Noto Sans Tifinagh", "Noto Sans Cherokee", "Noto Serif Ethiopic", "Noto Sans Vai",
          "Noto Sans Yi", "Noto Sans Bamum", "Noto Nastaliq Urdu", "Noto Serif Display", "Noto Sans Linear B", "Noto Sans Mayan Numerals"]  # for ornaments


# ---------------------------------------------------------------- drawn symbols: lists of lines, y downwards, about -1 .. 1
def drawn(f):
    DRAWN[f.__name__] = f
    return f


class Turn:
    """Lines that turn about (x, y) by angle(t)"""
    def __init__(self, x, y, angle, *some):
        self.x, self.y, self.angle, self.some = x, y, angle, some


def arc(x, y, r, a=0.0, b=TAU, q=1.0, n=48):
    w = np.linspace(a, b, n)
    return np.column_stack([x + r * np.cos(w), y + q * r * np.sin(w)])


def poly(*p, closed=True):
    return np.array([*p, p[0]] if closed else p, float)


def rect(x, y, w, h):
    return poly((x, y), (x + w, y), (x + w, y + h), (x, y + h))


def ray(x, y, a, r0, r1):
    return poly((x + r0 * math.cos(a), y + r0 * math.sin(a)), (x + r1 * math.cos(a), y + r1 * math.sin(a)), closed=False)


def curve(f, a=0.0, b=1.0, n=60):
    return np.array([f(s) for s in np.linspace(a, b, n)])


def cog(x, y, r, teeth, deep=.16):
    w = np.linspace(0, TAU, teeth * 12 + 1)
    d = r * (1 + deep * np.clip(2.2 * np.sin(teeth * w), -1, 1))
    return np.column_stack([x + d * np.cos(w), y + d * np.sin(w)])


@drawn
def clock(r):
    rim, ticks, hand = r.below(5), [4, 8, 12, 24, 60][r.below(5)], r.below(4)
    out = [arc(0, 0, .95)] if rim != 3 else [cog(0, 0, .88, 12 + r.below(16), .08)]
    out += {0: [], 1: [arc(0, 0, .86)], 2: [arc(0, 0, .5)], 3: [arc(0, 0, .74)], 4: [arc(0, 0, .95 - .05 * k) for k in (1, 2)]}[rim]
    out += [ray(0, 0, TAU * k / ticks, .70 if k % max(1, ticks // 4) == 0 else .77, .82) for k in range(ticks)]
    speed = r.uniform(.2, .9)
    for size, w, v in ((.68, r.uniform(0, 6), speed), (.45, r.uniform(0, 6), speed / 12)):
        shape = [ray(0, 0, w, -.12, size)]
        if hand:
            c, s, d = math.cos(w), math.sin(w), .05 * hand
            shape = [poly((0, 0), (size * .5 * c - d * s, size * .5 * s + d * c), (size * c, size * s), (size * .5 * c + d * s, size * .5 * s - d * c))]
        out.append(Turn(0, 0, lambda t, v=v: v * t, *shape))
    return out + [arc(0, 0, .05)]


@drawn
def hourglass(r):
    w, neck, e, full = r.uniform(.45, .7), r.uniform(.03, .08), r.uniform(.6, 2.4), r.uniform(.2, .8)
    side = lambda y: neck + (w - neck) * abs(y / .82) ** e
    out = [curve(lambda s, k=k: (k * side(1.64 * s - .82), 1.64 * s - .82)) for k in (-1, 1)]
    for y in (-.82, .82):
        out += [rect(-w - .1, y - .05 + (.05 if y > 0 else -.05), 2 * w + .2, .1)]
    if r.below(2):
        out += [poly((k * (w + .05), -.82), (k * (w + .05), .82), closed=False) for k in (-1, 1)]
    for k in range(12):
        y = -.82 * full * k / 12
        out.append(poly((-side(y) * .9, y - .02), (side(y) * .9, y - .02), closed=False))
        q = k / 12 * (1 - full) * .9
        out.append(poly((-side(.8 - q) * (1 - k / 12) * .95, .8 - q), (side(.8 - q) * (1 - k / 12) * .95, .8 - q), closed=False))
    return out + [poly((0, 0), (0, .8), closed=False)]


@drawn
def pendulum(r):
    size, bob, swing, v = r.uniform(1.1, 1.5), r.uniform(.10, .2), r.uniform(.3, .6), r.uniform(1.2, 2.2)
    out = [Turn(0, -.8, lambda t: swing * math.sin(v * t), poly((0, -.8), (0, -.8 + size), closed=False), arc(0, -.8 + size, bob), arc(0, -.8 + size, bob * .6))]
    kind = r.below(3)
    if kind == 0:
        out += [rect(-.55, -.98, 1.1, 1.95), arc(0, -.8, .12)]
    elif kind == 1:
        out += [poly((-.7, .95), (-.12, -.95), (.12, -.95), (.7, .95))] + [poly((-.7 + .58 * k / 6, .95 - 1.9 * k / 6), (-.55 + .55 * k / 6, .95 - 1.9 * k / 6), closed=False) for k in range(6)]
    else:
        out += [poly((-.6, -.8), (.6, -.8), closed=False), arc(0, -.8, size, .9, math.pi - .9)]
    return out


@drawn
def sundial(r):
    q, k, w = r.uniform(.4, .9), 7 + r.below(8), r.uniform(-2.6, -.6)
    out = [arc(0, .2, .92, q=q), arc(0, .2, .78, q=q)]
    out += [np.array([(d * math.cos(a), .2 + q * d * math.sin(a)) for d in (.5, .78)]) for a in np.linspace(-math.pi, 0, k)]
    return out + [poly((0, .2), (0, -.6), (.36, .2)), Turn(0, .2, lambda t: .05 * t, *[ray(0, .2, w + .015 * j, 0, .72) for j in range(-3, 4)])]


@drawn
def tree_rings(r):
    k, seed = 7 + r.below(9), r.uniform(0, 9)
    d = np.cumsum(many(r, k) + .35)
    d = d / d[-1] * .92
    w = np.linspace(0, TAU, 90)
    out = [np.column_stack([q * (1 + .05 * np.sin(3 * w + seed) + .03 * np.sin(5 * w + 2 * seed)) * np.cos(w), q * (1 + .05 * np.sin(3 * w + seed) + .03 * np.sin(5 * w + 2 * seed)) * np.sin(w)]) for q in d]
    return out + ([ray(0, 0, seed, .3, 1.0)] if r.below(2) else [])


@drawn
def moon(r):
    k, q = 1 + r.below(8), []
    for j in range(k):
        phase = (j + .5) / k if k > 1 else r.uniform(.1, .9)
        x, s = (0, .92) if k == 1 else (.7 * math.cos(TAU * j / k - 1.57), .92 / (1.1 + .45 * k ** .5)) if k > 3 else ((j - (k - 1) / 2) * 1.9 / k, .85 / k)
        y = 0 if k <= 3 else .7 * math.sin(TAU * j / k - 1.57)
        c = math.cos(TAU * phase)
        q += [arc(x, y, s, -math.pi / 2, math.pi / 2), np.column_stack([x + c * s * np.cos(np.linspace(-1.57, 1.57, 40)), y + s * np.sin(np.linspace(-1.57, 1.57, 40))])]
        q += [poly((x + c * s * math.sqrt(1 - z * z), y + z * s), (x + s * math.sqrt(1 - z * z), y + z * s), closed=False) for z in np.linspace(-.85, .85, 9)] if c < .95 else []
    return q


@drawn
def candle(r):
    k = 1 + r.below(5)
    out = []
    for j in range(k):
        x, h, w = (j - (k - 1) / 2) * 1.7 / k, r.uniform(.3, 1.2), .52 / (k + 1)
        out += [rect(x - w, .95 - h, 2 * w, h), poly((x, .95 - h), (x, .85 - h), closed=False)]
        f = .30 / k ** .4
        out += [curve(lambda s, q=q, x=x, h=h: (x + q * f * .42 * math.sin(math.pi * s) * (1 - .55 * s), .87 - h - f * 1.6 * s)) for q in (-1, -.5, .5, 1)]
    return out


@drawn
def calendar(r):
    a, b, kind = 5 + r.below(4), 4 + r.below(4), r.below(3)
    out = [rect(-.9, -.7, 1.8, 1.6), poly((-.9, -.4), (.9, -.4), closed=False)] + [arc(x, -.72, .08) for x in np.linspace(-.6, .6, 2 + r.below(4))]
    now = r.below(a * b)
    for k in range(a * b):
        x, y, w = -.9 + 1.8 * (k % a + .5) / a, -.4 + 1.3 * (k // a + .5) / b, .55 / a
        out += [poly((x - w, y - w), (x + w, y + w), closed=False), poly((x - w, y + w), (x + w, y - w), closed=False)] if k < now and kind == 0 else [arc(x, y, w * (1.2 if k == now else .8), n=14)] if kind < 2 else [rect(x - w, y - w, 2 * w, 2 * w)] if k <= now else []
    return out


@drawn
def metronome(r):
    w, h, v = r.uniform(.45, .7), r.uniform(.3, .45), r.uniform(2, 4)
    at = r.uniform(.5, .95)
    return [poly((-w, .95), (-h * .5, -.9), (h * .5, -.9), (w, .95)), poly((-w * .86, .6), (w * .86, .6), closed=False), Turn(0, .6, lambda t: .45 * math.sin(v * t), poly((0, .6), (0, -.95), closed=False), rect(-.09, .6 - at - .1, .18, .2))] + [
        poly((-.05, y), (.05, y), closed=False) for y in np.linspace(-.7, .4, 6 + r.below(8))]


@drawn
def gears(r):
    k, x, y, d, out, sign = 1 + r.below(4), -.35, .2, r.uniform(.35, .55), [], 1
    for j in range(k):
        teeth = max(7, round(d * 30))
        out.append(Turn(x, y, lambda t, s=sign, d=d: s * .25 * t / d, cog(x, y, d, teeth, .055 / d), arc(x, y, d * .28), *[ray(x, y, TAU * i / 5, d * .28, d * .72) for i in range(3 + r.below(4))], arc(x, y, d * .72)))
        a, e = r.uniform(-1.3, .5) + .9 * j, r.uniform(.2, .42)
        x, y, d, sign = x + (d + e) * 1.04 * math.cos(a), y + (d + e) * 1.04 * math.sin(a), e, -sign
    return out


@drawn
def arrows(r):
    k, s, kind = 1 + r.below(5), r.uniform(.4, .9), r.below(3)
    out = []
    for j in range(k):
        x = (j - (k - 1) / 2) * 1.5 / k
        q = .85 if kind != 1 else .4 + .5 * j / max(1, k - 1)
        w = q * s
        out += [poly((x - w / 2, -q), (x + w / 2, 0), (x - w / 2, q), (x - w / 2 + .5 / k, q), (x + w / 2 + .5 / k, 0), (x - w / 2 + .5 / k, -q))]
    if kind == 2:
        out += [poly((-1, y), (r.uniform(-.7, -.3), y), closed=False) for y in np.linspace(-.8, .8, 9)]
    return out


@drawn
def comet(r):
    a, k = r.uniform(-.7, .7), 7 + r.below(12)
    out = [arc(.6, 0, q) for q in (.26, .17, .08)]
    out += [curve(lambda s, y=y, e=e: (.6 - .2 * abs(y) - e * s, y * .25 * (1 - s) + y * r_ * s)) for y, e, r_ in [(q, r.uniform(.7, 1.6), r.uniform(.1, .75)) for q in np.linspace(-1, 1, k)]]
    c, s = math.cos(a), math.sin(a)
    return [p @ np.array([[c, s], [-s, c]]) for p in out]


@drawn
def speedometer(r):
    a, b, k = 2.4 + r.uniform(0, .5), TAU + .7 - r.uniform(0, .5), 9 + r.below(14)
    now = r.uniform(.55, .95)
    out = [arc(0, .15, .95, a, b), arc(0, .15, .62, a, a + (b - a) * now)] + [ray(0, .15, w, .72 if j % 4 else .66, .86) for j, w in enumerate(np.linspace(a, b, k))]
    w = a + (b - a) * now
    return out + [Turn(0, .15, lambda t: .10 * math.sin(3.1 * t) + .05 * math.sin(7.3 * t), poly((.06 * math.sin(w), .15 - .06 * math.cos(w)), (.7 * math.cos(w), .15 + .7 * math.sin(w)), (-.06 * math.sin(w), .15 + .06 * math.cos(w)))), arc(0, .15, .09)]


@drawn
def wheel(r):
    spokes, rims, v = 5 + r.below(20), 1 + r.below(3), r.uniform(.8, 2.5)
    out = [Turn(.15, 0, lambda t: v * t, *[ray(.15, 0, TAU * k / spokes, .12, .78) for k in range(spokes)], *[arc(.15, 0, .82 - .06 * j) for j in range(rims)], arc(.15, 0, .12))]
    return out + [poly((-1.05, y), (-1.05 + r.uniform(.15, .45), y), closed=False) for y in np.linspace(-.7, .7, r.below(9) or 1)]


@drawn
def wing(r):
    k, bend = 7 + r.below(9), r.uniform(.3, .9)
    out = []
    for j in range(k):
        s = j / (k - 1)
        x0, y0 = -.9 + 1.0 * s, .3 - .75 * math.sin(s * 1.9)
        size, a = .45 + .85 * s, 1.5 - bend * s * 1.5
        out += [curve(lambda q, w=w: (x0 + size * q * math.cos(a) + w * math.sin(math.pi * q) * .05, y0 + size * q * math.sin(a) * .8 + .1 * q * q)) for w in (-1, 1)]
    return out + [curve(lambda s: (-.9 + 1.0 * s, .3 - .75 * math.sin(s * 1.9)))]


@drawn
def funnel(r):
    w, k, neck = r.uniform(.7, .95), 9 + r.below(12), r.uniform(.06, .16)
    out = [poly((-w, -.6), (-neck, .15), (-neck, .75), closed=False), poly((w, -.6), (neck, .15), (neck, .75), closed=False), arc(0, -.6, w, q=.16)]
    out += [curve(lambda s, q=q: ((q * w * (1 - s) ** .9 + q * neck * .6 * min(1, s * 1.5)) * (1 if s < .65 else 1), -.6 + 1.5 * s)) for q in np.linspace(-.9, .9, k)]
    return out + [arc(0, .93, .06)]


@drawn
def balance(r):
    a, w, pan = r.uniform(-.25, .25), r.uniform(.6, .85), r.uniform(.2, .32)
    out = [poly((0, -.75), (0, .85), closed=False), arc(0, -.75, .07), poly((-.4, .9), (.4, .9), (.25, .8), (-.25, .8))]
    for s in (-1, 1):
        x, y = s * w * math.cos(a), -.6 + s * w * math.sin(a)
        out += [poly((0, -.6), (x, y), closed=False), poly((x, y), (x - pan, y + .65), (x + pan, y + .65)), arc(x, y + .65, pan, 0, math.pi, .5)]
        out += [arc(x + (j - 1) * .1, y + .58, .05, n=12) for j in range(r.below(4))]
    return out


@drawn
def honeycomb(r):
    k, some = 2 + r.below(3), []
    s = .95 / (k * 1.75 + .9)
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            if abs(i + j) <= k and r.uniform() < .92:
                x, y = s * 1.732 * (i + j / 2), s * 1.5 * j
                some.append(np.column_stack([x + .93 * s * np.sin(np.arange(7) * TAU / 6), y + .93 * s * np.cos(np.arange(7) * TAU / 6)]))
                if r.uniform() < .3:
                    some.append(some[-1] * .6 + np.array([x, y]) * .4)
    return some


@drawn
def lightbulb(r):
    k, kind = 7 + r.below(8), r.below(3)
    out = [curve(lambda s: (.52 * math.cos(2.2 + s * 5.02), -.3 + .52 * math.sin(2.2 + s * 5.02))), poly((-.3, .12), (-.2, .42), (.2, .42), (.3, .12), closed=False)]
    out += [poly((-.2, y), (.2, y + .05), closed=False) for y in (.5, .6, .7)] + [arc(0, .75, .1, 0, math.pi)]
    out += [curve(lambda s: (-.2 + .4 * s, -.2 - .22 * abs(math.sin(s * math.pi * (3 + kind)))))] if kind < 2 else [arc(0, -.3, .2), ray(0, -.3, 1.57, 0, .5)]
    return out + [ray(0, -.3, math.pi + math.pi * j / (k - 1), .68, .85 + .1 * (j % 2)) for j in range(k)]


@drawn
def road(r):
    bend, k = r.uniform(-.9, .9), 9 + r.below(6)
    x = lambda s: bend * math.sin(s * math.pi) * (1 - s) * .9
    out = [curve(lambda s, q=q: (x(s) + q * (.8 * (1 - s) ** 1.6 + .015), .95 - 1.35 * s)) for q in (-1, 1)]
    for j in range(k):
        a, b = 1 - (1 - j / k) ** 1.0, 1 - (1 - (j + .5) / k) ** 1.0
        a, b = a ** .7, b ** .7
        out += [poly((x(a) - .02, .95 - 1.35 * a), (x(b), .95 - 1.35 * b), closed=False)]
    return out + [poly((-1, -.4), (1, -.4), closed=False), arc(x(1) + r.uniform(-.5, .5), -.4, r.uniform(.15, .4), math.pi, TAU)]


@drawn
def spring(r):
    k, w, a = 5 + r.below(9), r.uniform(.2, .42), r.uniform(-1, 1)
    p = curve(lambda s: (w * math.cos(TAU * k * s) , -.9 + 1.8 * s + .06 * math.sin(TAU * k * s)), n=k * 30)
    c, s = math.cos(a), math.sin(a)
    return [p @ np.array([[c, s], [-s, c]])]


@drawn
def rope(r):
    k = 2 + r.below(4)
    return [curve(lambda s, j=j: (2 * s - 1, .16 * math.sin(TAU * (4 * s + j / k)) + .25 * math.sin(3 * s + 1)), n=120) for j in range(k)] + [curve(lambda s, j=j: (2 * s - 1, .13 * math.sin(TAU * (4 * s + j / k)) + .25 * math.sin(3 * s + 1)), n=120) for j in range(k)]


@drawn
def pyramid(r):
    k, a = 5 + r.below(8), r.uniform(-.3, .3)
    out = [poly((-.95, .7), (a, -.75), (.95, .7)), poly((a, -.75), (a + .45, .7 + .0), closed=False)]
    for j in range(1, k):
        y = -.75 + 1.45 * j / k
        s = j / k
        out += [poly((a + (-.95 - a) * s, y), (a + (.95 - a) * s, y), closed=False)]
        out += [poly((x, y), (x, y + 1.45 / k), closed=False) for x in np.arange(a + (-.95 - a) * s, a + (.95 - a) * s, .24)[(j % 2):]]
    return out


@drawn
def temple(r):
    k, h = 4 + r.below(5), r.uniform(.7, .95)
    out = [poly((-.95, -.35), (0, -.35 - .5 * h), (.95, -.35)), rect(-.95, -.35, 1.9, .12), rect(-.98, .75, 1.96, .1), rect(-1.05, .85, 2.1, .1)]
    for j in range(k):
        x = -.8 + 1.6 * j / (k - 1)
        out += [poly((x + d, -.23), (x + d * 1.15, .75), closed=False) for d in (-.08, -.03, .03, .08)]
    return out


@drawn
def arch(r):
    k, rows, w = 7 + 2 * r.below(5), 1 + r.below(3), r.uniform(.2, .32)
    out = []
    for q in range(rows):
        a, b = .95 - (w + .02) * q * .7, .95 - (w + .02) * (q + 1) * .7
        out += [arc(0, .3, a, math.pi, TAU), arc(0, .3, b, math.pi, TAU)] + [ray(0, .3, math.pi + math.pi * j / k, b, a) for j in range(k + 1)]
        out += [rect(s * (a + b) / 2 - (a - b) / 2, .3 + .2 * j, a - b, .2) for s in (-1, 1) for j in range(3)]
    return out


@drawn
def diamond(r):
    k, h, w = 4 + r.below(4), r.uniform(.28, .4), r.uniform(.5, .65)
    top, mid = [(-w + 2 * w * j / (k - 1), -.62) for j in range(k)], [(-.95 + 1.9 * j / k, -.62 + h) for j in range(k + 1)]
    return [poly(*top, closed=False), poly(*mid, closed=False)] + [poly(m, (0, .9), closed=False) for m in mid] + [poly(m, t, closed=False) for j, m in enumerate(mid) for t in top[max(0, j - 1):j + 1]]


@drawn
def infinity(r):
    k, w = 1 + r.below(6), r.uniform(.03, .08)
    return [curve(lambda s, q=1 - w * j: (q * .95 * math.cos(TAU * s) / (1 + math.sin(TAU * s) ** 2), q * 1.35 * math.sin(TAU * s) * math.cos(TAU * s) / (1 + math.sin(TAU * s) ** 2)), n=120) for j in range(k)]


@drawn
def stones(r):
    k, y, out = 3 + r.below(5), .95, []
    for j in range(k):
        w, h = (.75 - .5 * j / k) * r.uniform(.8, 1.15), r.uniform(.11, .2)
        x = r.uniform(-.08, .08)
        out += [arc(x, y - h, w, q=h / w)] + [arc(x, y - h, w * q, .3, 2.6, q=h / w) for q in (.75, .5)]
        y -= 2 * h
    return out


@drawn
def anchor(r):
    w, d = r.uniform(.55, .8), r.uniform(.12, .18)
    return [arc(0, -.8, d), poly((0, -.8 + d), (0, .9), closed=False), poly((-.35, -.45), (.35, -.45), closed=False), arc(0, .2, w, .25, math.pi - .25, .7 / w), arc(0, .2, w * .85, .35, math.pi - .35, .6 / w)] + [
        poly((s * w, .25), (s * (w + .1), .5), (s * (w - .22), .42)) for s in (-1, 1)]


# creative destruction: something breaks, and of the same pieces something begins
@drawn
def sprout_of_ruins(r):
    out, k = [], 9 + r.below(9)
    for _ in range(k):                                       # broken bricks
        x, y, a, w = r.uniform(-.85, .85), r.uniform(.55, .9), r.uniform(-.9, .9), r.uniform(.12, .24)
        c, s = math.cos(a), math.sin(a)
        out.append(rect(-w, -w / 2, 2 * w, w) @ np.array([[c, s], [-s, c]]) + [x, y])
    h = r.uniform(.9, 1.3)
    stem = lambda s: (.12 * math.sin(2.4 * s), .6 - h * s)
    out.append(curve(stem))
    for j in range(2 + r.below(5)):
        s, q = .35 + .6 * j / 6, 1 if j % 2 else -1
        x, y = stem(s)
        out += [curve(lambda e, d=d: (x + q * .42 * e, y - .28 * e + d * .13 * math.sin(math.pi * e))) for d in (-1, 0, 1)]
    return out


@drawn
def hatching(r):
    gap, k = r.uniform(.12, .35), 7 + 2 * r.below(4)
    crack = [(-.62 + 1.24 * j / k, .08 * (1 if j % 2 else -1)) for j in range(k + 1)]
    egg = lambda a: (.62 * math.cos(a) * (1 + .12 * math.sin(a)), .85 * math.sin(a))
    low = [egg(a) for a in np.linspace(0, math.pi, 40)]
    top = [(x + .12, y - gap) for x, y in [egg(a) for a in np.linspace(math.pi, TAU, 40)]]
    out = [poly(*low, closed=False), poly(*crack, closed=False), poly(*top, closed=False), poly(*[(x + .12, y - gap) for x, y in crack], closed=False)]
    return out + [ray(.05, -gap / 2, a, .75, r.uniform(.9, 1.1)) for a in np.linspace(0, TAU, 11 + r.below(9))]


@drawn
def phoenix(r):
    k, up = 6 + r.below(6), r.uniform(.5, .9)
    out = [curve(lambda s: (.10 * math.sin(3 * s), .35 - .9 * s)), arc(.06, -.66, .10), poly((.15, -.68), (.30, -.62), (.15, -.60))]
    for side in (-1, 1):
        for j in range(k):
            a, size = -up - .9 * j / k + .3, .95 - .45 * j / k
            out.append(curve(lambda s: (side * size * s * math.cos(a) , -.1 + size * s * math.sin(a) + .35 * s * s * (j / k))))
    for j in range(5 + r.below(5)):                           # the fire below is its tail
        x, q = r.uniform(-.6, .6), r.uniform(.2, .55)
        out += [curve(lambda s, d=d: (x * (1 - .3 * s) + d * .10 * math.sin(math.pi * s) + .05 * math.sin(7 * s), .95 - q * s * 1.2)) for d in (-1, 1)]
    return out


@drawn
def butterfly(r):
    e, k, n = r.uniform(.3, 1), 2 + r.below(4), 200
    w = np.linspace(0, 12 * math.pi if r.below(2) else TAU, n * 3)
    d = np.exp(np.cos(w)) - 2 * np.cos(4 * w) - (np.sin(w / 12) ** 5 if len(set(w)) > 2 else 0)
    p = np.column_stack([np.sin(w) * d, -np.cos(w) * d * (.8 + .2 * e)])
    p = p / np.abs(p).max() * .95
    return [p * (1 - .16 * j) for j in range(k - 1)] + [poly((0, -.3), (0, .4), closed=False), curve(lambda s: (.25 * s, -.3 - .4 * s ** .6)), curve(lambda s: (-.25 * s, -.3 - .4 * s ** .6))]


@drawn
def pin(r):
    """A thin straight needle with a small round head, as collectors use for insects; its point is below. (The only sign with this name is a safety pin)"""
    wide = .004
    return [poly((-wide, -.86), (-wide, .80), (0, .97), (wide, .80), (wide, -.86), closed=False)] + [arc(0, -.91, .040 * k / 3) for k in (1, 2, 3)]


@drawn
def blocks_to_stairs(r):
    k, out = 4 + r.below(4), []
    s = 1.0 / k
    for j in range(k):                                       # stairs at the right, the wall they came from falls at the left
        out += [rect(.95 - s * (j + 1) * .95, .9 - s * (i + 1), s * .9, s * .9) for i in range(k - j)]
    for _ in range(5 + r.below(7)):
        x, y, a = r.uniform(-.95, -.15), r.uniform(-.9, .75), r.uniform(0, 1.5)
        c, q = math.cos(a), math.sin(a)
        out.append(rect(-s * .45, -s * .45, s * .9, s * .9) @ np.array([[c, q], [-q, c]]) + [x, y])
    return out


@drawn
def ouroboros(r):
    k, w = 24 + r.below(30), r.uniform(.08, .15)
    b = TAU - .5
    out = [curve(lambda s, q=q: ((.78 + q * w * (1 - s) ** .5) * math.cos(-1.4 + b * s), (.78 + q * w * (1 - s) ** .5) * math.sin(-1.4 + b * s)), n=100) for q in (-1, 1)]
    out += [ray(0, 0, -1.4 + b * j / k, .78 - w * (1 - j / k) ** .5, .78 + w * (1 - j / k) ** .5) for j in range(k)]
    x, y = .78 * math.cos(-1.45), .78 * math.sin(-1.45)
    return [Turn(0, 0, lambda t: .12 * t, *out, arc(x, y, w * 1.35, q=.8), arc(x, y - .02, .02))]


# AI as a smart friend
@drawn
def friendly_robot(r):
    w, h, eye = r.uniform(.5, .7), r.uniform(.42, .58), r.uniform(.09, .16)
    corner = r.uniform(.05, .3)
    p = curve(lambda s: (w * np.sign(math.cos(TAU * s)) * abs(math.cos(TAU * s)) ** (.25 + corner * 2), h * np.sign(math.sin(TAU * s)) * abs(math.sin(TAU * s)) ** (.25 + corner * 2)), n=100)
    out = [p, arc(0, .05, w * .5, .5, math.pi - .5, .6)]
    for s in (-1, 1):
        out += [arc(s * w * .45, -.1, eye), arc(s * w * .45, -.1, eye * .45, n=16), arc(s * (w + .06), 0, .10, -1.57 if s > 0 else 1.57, 1.57 if s > 0 else 4.71)]
    kind = r.below(3)
    if kind == 0:
        out += [poly((0, -h), (0, -h - .25), closed=False), arc(0, -h - .32, .07)] + [arc(0, -h - .32, .14 + .08 * j, 3.6, 5.8) for j in range(2)]
    elif kind == 1:
        out += [curve(lambda s, q=q: (q * (.15 + .25 * s), -h - .32 * s)) for q in (-1, 1)] + [arc(q * .4, -h - .37, .05) for q in (-1, 1)]
    else:
        out += [arc(0, -h, .12, math.pi, TAU)]
    return out + [poly((-w * .4, h), (-w * .7, .95), (w * .7, .95), (w * .4, h), closed=False)]


def head(x, s, size=1.0):
    p = [(-.10, .95), (-.12, .62), (-.38, .45), (-.44, .05), (-.36, -.35), (-.05, -.6), (.28, -.5), (.42, -.2), (.42, .02), (.54, .22), (.42, .28), (.42, .5), (.18, .56), (.16, .95)]
    p = np.array(p, float)
    for _ in range(3):                                       # Chaikin: round corners
        q = np.repeat(p, 2, 0)
        p = np.concatenate([p[:1], .75 * q[1:-1] + .25 * np.repeat(p, 2, 0)[[k + 1 if k % 2 else k - 1 for k in range(1, len(q) - 1)]] * 1.0, p[-1:]])
    return p * [s * size, size] + [x, 0]


@drawn
def two_minds(r):
    """A head of lines and a head of circuits face each other"""
    out = [head(-.55, 1, .85), head(.55, -1, .85)]
    k = 5 + r.below(8)
    knots = [(.55 + .22 * r.uniform(-1, 1), -.12 + .26 * r.uniform(-1, 1)) for _ in range(k)]
    out += [arc(x, y, .035, n=12) for x, y in knots] + [poly(knots[j], knots[j - 1 - r.below(min(j, 2))], closed=False) for j in range(1, k)]
    out += [curve(lambda s, j=j: (-.55 + (.05 + .05 * j) * math.cos(9 * s + j), -.12 + (.05 + .05 * j) * math.sin(9 * s + j)), 0, .7) for j in range(5)]
    return out + [arc(0, -.05, .05 + .07 * j, -.6, .6) for j in range(2)] + [arc(0, -.05, .05 + .07 * j, math.pi - .6, math.pi + .6) for j in range(2)]


@drawn
def talking(r):
    out, k = [], 2 + r.below(2)
    for j in range(k):
        s = -1 if j % 2 else 1
        x, y, w, h = -.15 * s, -.6 + 1.2 * j / (k - 1), .72, .62 / k
        p = curve(lambda q: (x + w * np.sign(math.cos(TAU * q)) * abs(math.cos(TAU * q)) ** .4, y + h * np.sign(math.sin(TAU * q)) * abs(math.sin(TAU * q)) ** .4), n=80)
        out += [p, poly((x - s * w * .6, y + h * .9), (x - s * w * .85, y + h * 1.5), (x - s * w * .3, y + h * .95), closed=False)]
        kind = r.below(4)
        out += {0: [arc(x + d, y, .05, n=14) for d in (-.25, 0, .25)], 1: [poly((x - .45, y + e), (x + r.uniform(.1, .45), y + e), closed=False) for e in (-.1, .02, .14)],
                2: [ray(x, y, TAU * i / 8, .04, .2 if i % 2 == 0 else .1) for i in range(8)], 3: [curve(lambda q: (x + .013 * 16 * math.sin(TAU * q) ** 3, y - .013 * (13 * math.cos(TAU * q) - 5 * math.cos(2 * TAU * q) - 2 * math.cos(3 * TAU * q) - math.cos(4 * TAU * q))))]}[kind]
    return out


@drawn
def guiding_star(r):
    """A small figure on a hill with a lamp or a star that goes ahead"""
    x = r.uniform(-.55, -.2)
    hill = lambda q: .75 + .12 * math.sin(2.2 * q + 1)
    out = [curve(lambda s: (2 * s - 1, hill(2 * s - 1))), arc(x, hill(x) - .58, .08), poly((x, hill(x) - .5), (x, hill(x) - .22), closed=False), poly((x - .1, hill(x)), (x, hill(x) - .22), (x + .1, hill(x)), closed=False), poly((x - .1, hill(x) - .3), (x, hill(x) - .42), (x + .2, hill(x) - .5), closed=False)]
    a, b, k = r.uniform(.3, .6), r.uniform(-.6, -.2), 4 + 2 * r.below(4)
    star = [(a + (.3 if j % 2 == 0 else .09) * math.sin(math.pi * j / k), b - (.3 if j % 2 == 0 else .09) * math.cos(math.pi * j / k)) for j in range(2 * k)]
    return out + [Turn(a, b, lambda t: .15 * t, poly(*star))] + [curve(lambda s, d=d: (x + .2 + (a - x - .35) * s, hill(x) - .5 + (b + .1 - hill(x) + .5) * s + d * math.sin(math.pi * s))) for d in (-.05, .05)]


# exponential change
@drawn
def exponential(r):
    e, k, kind = r.uniform(3, 6), 7 + r.below(8), r.below(4)
    f = lambda s: .85 - 1.7 * (math.exp(e * s) - 1) / (math.exp(e) - 1)
    out = [poly((-.95, -.95), (-.95, .9), (.98, .9), closed=False), curve(lambda s: (-.9 + 1.8 * s, f(s)))]
    if kind == 0:
        out += [rect(-.9 + 1.8 * j / k, f((j + .5) / k), 1.3 / k, .9 - f((j + .5) / k)) for j in range(k)]
    elif kind == 1:
        out += [arc(-.9 + 1.8 * j / (k - 1), f(j / (k - 1)), .02 + .07 * (j / k) ** 2, n=20) for j in range(k)]
    elif kind == 2:
        out += [poly((-.9 + 1.8 * s, f(s)), (-.9 + 1.8 * s, .9), closed=False) for s in np.linspace(0, 1, 5 * k)]
    else:
        out += [poly((.72, -.72), (.9, -.95), (.98, -.66), closed=False), curve(lambda s: (-.9 + 1.8 * s, .85 - .5 * s))]
    return out


@drawn
def doubling(r):
    """One becomes two becomes four ..."""
    kind, k, out = r.below(4), 5 + r.below(2), []
    if kind == 0:
        for j in range(k):
            for i in range(2 ** j):
                x, y = -1 + 2 * (i + .5) / 2 ** j, -.9 + 1.8 * j / (k - 1)
                out.append(arc(x, y, .11 * .72 ** j, n=16))
                if j:
                    out.append(poly((x, y), (-1 + 2 * (i // 2 + .5) / 2 ** (j - 1), -.9 + 1.8 * (j - 1) / (k - 1)), closed=False))
    elif kind == 1:
        for j in range(k):
            for i in range(2 ** j):
                a = TAU * (i + .5) / 2 ** j - 1.57
                b = TAU * (i // 2 + .5) / 2 ** max(0, j - 1) - 1.57
                d, q = .95 * j / (k - 1), .95 * max(0, j - 1) / (k - 1)
                out += [arc(d * math.cos(a), d * math.sin(a), .07 * .8 ** j, n=14), poly((d * math.cos(a), d * math.sin(a)), (q * math.cos(b), q * math.sin(b)), closed=False)]
    elif kind == 2:                                          # squares, each twice the one before
        x, y, w, h = -.95, -.95, 1.9, 1.9
        for j in range(8):
            if j % 2 == 0:
                out.append(rect(x, y, w / 2, h))
                x, w = x + w / 2, w / 2
            else:
                out.append(rect(x, y, w, h / 2))
                y, h = y + h / 2, h / 2
    else:                                                    # grains on a chessboard
        for j in range(16):
            x, y = -.95 + 1.9 * (j % 4) / 4, -.95 + 1.9 * (j // 4) / 4
            out.append(rect(x, y, .44, .44))
            m = min(60, 2 ** j // 24 + 1 if j > 7 else j)
            out += [arc(x + .22 + .18 * math.sqrt(i / 60) * math.cos(2.4 * i), y + .22 + .18 * math.sqrt(i / 60) * math.sin(2.4 * i), .012, n=5) for i in range(m)]
    return out


@drawn
def rocket(r):
    a, w, h = r.uniform(-.2, .7), r.uniform(.18, .28), r.uniform(.5, .65)
    out = [curve(lambda s, q=q: (q * w * math.sin(math.pi * (.08 + .8 * s)) ** .7, -.95 + (h + .75) * s)) for q in (-1, 1)] + [arc(0, -.35, w * .45), arc(0, -.35, w * .3)]
    out += [poly((q * w * .8, .0), (q * (w + .25), .42), (q * w * .6, .28)) for q in (-1, 1)]
    out += [curve(lambda s, q=q: (q * w * .7 * (1 - s) + .03 * math.sin(20 * s), .32 + (.6 - .25 * abs(q)) * s)) for q in np.linspace(-1, 1, 5 + r.below(6))]
    c, s = math.cos(a), math.sin(a)
    return [p @ np.array([[c, s], [-s, c]]) for p in out]


@drawn
def snail(r):
    k, w = r.uniform(2.2, 3.6), r.uniform(.42, .55)
    out = [curve(lambda s: (.05 + w * s ** .8 * math.cos(TAU * k * s + .8), -.02 + w * s ** .8 * math.sin(TAU * k * s + .8)), n=150)]
    out += [curve(lambda s: (-.9 + 1.6 * s, .62 - .10 * math.sin(3 * s)))] + [poly((-.9, .62), (-.6, .42), closed=False), curve(lambda s: (.7 + .18 * s, .55 - .75 * s ** 1.2))]
    return out + [curve(lambda s, q=q: (.86 + q * .12 * s, -.18 - .3 * s)) for q in (-.3, 1)] + [arc(.83, -.5, .035, n=10), arc(.98, -.5, .035, n=10), curve(lambda s: (.88 - .1 * s, -.18 + .8 * s))]


# ---------------------------------------------------------------- ideas: words, the signs whose names have them, drawn symbols, forms
IDEAS = {
    "time": ("time moment now when day night date hour minute second clock today future past age era",
             "clock hourglass watch sundial calendar moon zodiac sunrise sunset sunday crescent|quarter sun|planet|saturn|jupiter|pluto|new moon|full moon|aries|taurus|gemini|cancer|leo|virgo|libra|scorpius|sagittarius|capricorn|aquarius|pisces|ophiuchus|night|stars|comet|footprints",
             "clock hourglass pendulum sundial moon tree_rings candle calendar metronome gears wheel road", "planets double_pendulum pendulum_wave spiral galaxy fountain river rule_lines spirals"),
    "speed": ("speed fast quick rapid quickly velocity acceleration rush race sudden instant faster",
              "high voltage lightning rocket racing horse|cyclist arrow wind comet airplane|train|automobile|motorcycle|leopard|rabbit|eagle|speedboat|fire|runner|dash|swift|bolt|flying|tornado|zap|kick",
              "arrows comet speedometer wheel wing rocket", "lightning whirls gas field_lines roessler fountain galaxy"),
    "efficiency": ("efficiency efficient saving optimal lean economy waste optimize effort simple elegant better cheaper",
                   "gear hammer|wrench|light bulb|leaf|seedling|bee|ant|battery|plug|scales|balance|recycl|abacus|compass|wheel|key|scissors|nut and bolt|link|chart decreasing|target|direct hit|bow and arrow|feather|snowflake|triangle|hexagon|circled|bicycle",
                   "gears funnel balance honeycomb lightbulb arrows wheel wing", "cells sunflower crystal river network superformula sierpinski helix"),
    "duration": ("duration long wait waiting during while length period patience slow slowly takes",
                 "hourglass snail|turtle|tortoise|ruler|scroll|sloth|road|motorway|railway|thread|yarn|chain|sun behind|moon|clock|bed|sleep|teacup|hot beverage|baby|older|snake|worm|bridge|mantelpiece|ox|camel|elephant",
                 "hourglass road spring rope candle tree_rings calendar snail pendulum moon", "string lissajous spiral river ripples filling_curve mountains flag"),
    "lasting": ("lasting last endure forever permanent stable durable survive eternal always tradition old ancient robust reliable trust",
                "infinity mountain|gem|diamond|classical building|castle|anchor|tree|evergreen|bone|fossil|spiral shell|rock|brick|moai|statue|shield|lock|ankh|yin yang|knot|chain|sauropod|t-rex|turtle|elephant|ring|cross|star|pyramid|temple|shrine|amphora|scroll|monument|stone",
                "pyramid temple arch diamond infinity stones anchor tree_rings ouroboros", "mountains crystal torus_knot shell moebius three_bodies torus sierpinski"),
    "creative destruction": ("creative destruction destroy replace disruption disrupt obsolete break broken renew renewal rebirth reform transform transformation revolution",
                             "fire|volcano|collision|bomb|hammer|egg|hatching|seedling|butterfly|recycl|construction|axe|snake|dragon|shinto|hurricane|tornado|water wave|brick|broken heart|mushroom|firecracker|sparkle|cyclone|derelict|building construction|caterpillar|bug|falling",
                             "sprout_of_ruins hatching phoenix butterfly blocks_to_stairs ouroboros", "whirls forest life decompress sides coral dragon"),
    "ai friend": ("ai artificial intelligence assistant friend helper smart companion chatbot model machine copilot together partner agent learning",
                  "robot|handshake|speech balloon|brain|sparkles|light bulb|hugging|smiling face|dog face|owl|crystal ball|people|raised hand|thought balloon|heart|glowing star|satellite|desktop|computer|keyboard|alien|nerd|waving|telescope|direct hit",
                  "friendly_robot two_minds talking guiding_star lightbulb", "network helix cells neural smooth_life three_bodies"),
    "exponential change": ("exponential exponentially growth doubling double explosion grows scaling scale growing viral multiply compound",
                           "chart increasing|chart with upwards|rocket|seedling|rabbit|mushroom|microbe|bacteria|collision|firework|fire|deciduous tree|volcano|cherry blossom|money with wings|sparkler|upwards|increas|cell|dna|virus|explosion|north east arrow|snowflake|locomotive",
                           "exponential doubling rocket arrows", "branches coral fern plant bubbles spiral mandelbrot shell sunflower corals life neural"),
    "memory": ("memory remember forget forgotten history recall archive record store", "scroll|floppy|elephant|book|card file|brain|camera|knot|key|film|optical disc|bookmark|ribbon|amphora|filing|photo|cassette|mirror",
               "tree_rings ouroboros two_minds stones", "spiral filling_curve shell cells network thomas decompress rule_lines"),
    "knowledge": ("knowledge science know idea understand theory truth learn question reason logic research", "book|light bulb|owl|graduation|microscope|telescope|atom|compass|key|test tube|alembic|abacus|magnif|question|triangular ruler|dna|glasses|school|pen|integral|summation|element of|therefore|square root",
                  "lightbulb two_minds guiding_star balance", "orbital mandelbrot crystal sand_figure network lorenz julia_star decompress neural rule_lines"),
    "connection": ("connection connect network link internet community relation cooperation together peace society people", "link|handshake|chain|globe|spider web|satellite|bridge|people|telephone|envelope|puzzle|knot|heart|dove|couple|earth|antenna|ring",
                   "two_minds talking rope honeycomb gears", "network field_lines springs cells torus_knot three_bodies convolved"),
    "disappearance": ("disappear disappears disappeared disappearance vanish vanishes vanished ignored ignore ignores neglected neglect abandoned unanswered unnoticed swallowed swallow gone lost nothing void oblivion", "", "", "black_hole"),
    "nature": ("nature plant garden forest animal life earth green spring grow alive biology", "leaf|tree|flower|blossom|herb|seedling|bird|fish|butterfly|bee|paw|shell|mushroom|cactus|clover|frog|whale|deer|bear|fox|squirrel|spider|ladybug|sunflower|rose|tulip|maple|penguin|cat|dog|horse",
               "sprout_of_ruins butterfly tree_rings honeycomb wing", "fern leaf plant branches flower sunflower feather coral shell river mountains corals forest smooth_life"),
    "water": ("water sea ocean river rain wave tide ice fluid", "wave|droplet|fish|whale|boat|ship|umbrella|rain|dolphin|octopus|shell|snowflake|anchor|swimmer|surf|fountain|crab|sailboat|ice", "anchor moon", "ripples river fountain whirls flag snowflake drum convolved spirals"),
    "space": ("space star stars planet universe moon sun cosmos rocket astronomy sky", "star|moon|sun|comet|rocket|saturn|planet|galaxy|milky|satellite|telescope|alien|ufo|flying saucer|neptune|uranus|earth|mercury|venus|astronaut", "comet moon rocket guiding_star", "galaxy planets sphere three_bodies orbital aizawa bubbles"),
    "energy": ("energy power electricity heat fire sun fuel battery", "voltage|fire|battery|plug|sun|light bulb|fuel|lightning|radioactive|atom|volcano|candle|flashlight|factory", "lightbulb candle comet gears", "lightning field_lines orbital gas lorenz fountain"),
    "danger": ("danger risk threat warning war fear crisis attack collapse failure loss", "skull|warning|biohazard|radioactive|bomb|snake|spider|scorpion|dagger|crossed swords|sword|volcano|tornado|shark|no entry|coffin|fire|ghost|web", "blocks_to_stairs sprout_of_ruins", "lightning halvorsen whirls julia dragon mountains forest"),
    "money": ("money cost price economy market trade rich value expensive bank", "money|bank|coin|dollar|euro|yen|pound|gem|chart|scales|credit card|receipt|crown|currency|briefcase|shopping", "balance diamond gears exponential", "crystal bubbles sunflower network superformula"),
    "body": ("body health heart food medicine human blood eat taste doctor cooking", "heart|bread|grapes|cheese|fork|pill|syringe|eye|ear|lungs|tooth|bone|hand|cooking|apple|lemon|cherries|carrot|wine|tea|cup|pot|stethoscope|dna|chopsticks|bowl|rice|fish cake|sushi", "candle balance", "helix branches coral cells string rose"),
    "sound": ("sound music voice song listen speech noise silence hear", "musical|note|clef|violin|trumpet|drum|bell|speaker|microphone|headphone|guitar|saxophone|piano|ear|radio|megaphone|fermata|sharp|flat", "metronome talking pendulum", "string drum sand_figure lissajous ripples pendulum_wave spirograph"),
    "chaos": ("chaos disorder random complex complexity uncertainty turbulence noise mess", "cyclone|tornado|wave|die|dice|game die|collision|knot|spiral|puzzle|web|hurricane", "butterfly blocks_to_stairs", "lorenz roessler double_pendulum dejong clifford ikeda halvorsen thomas gas spirals sides rule_lines"),
    "order": ("order rule structure system pattern law symmetry design mathematics math measure", "chess|snowflake|triangle|square|hexagon|circle|ruler|compass|scales|abacus|grid|star of david|pentagram|florette|asterisk", "honeycomb temple arch clock balance", "crystal carpet sierpinski spirograph rose superformula springs sand_figure snowflake sides rule_lines neural convolved"),
    "journey": ("journey travel way path road distance migration explore discovery search choice decide", "compass|map|ship|boat|airplane|train|footprints|mountain|tent|camel|bridge|railway|luggage|globe|motorway|canoe|bicycle|anchor|world", "road wheel guiding_star arrows", "river mountains lorenz planets filling_curve dragon"),
    "light": ("light color dawn see vision bright beauty art picture", "sun|light bulb|candle|star|sparkle|rainbow|eye|flashlight|lamp|gem|palette|camera|sunrise|diya|sunset|frame", "candle lightbulb guiding_star diamond", "rose flower spirograph orbital galaxy superformula julia_star"),
}


NEVER = re.compile(r"SWASTI|SVASTI|GAMMADION|MIDDLE FINGER|HIEROGLYPH D05[1-3]|HIEROGLYPH D280")
CHARGED = re.compile(r"\b(HAMMER AND SICKLE|CROSS|CRUCIFORM|STAR OF DAVID|CRESCENT|ANKH|CHI RHO|ADI SHAKTI|KHANDA|DHARMA|OM|FARSI|YIN|MENORAH|MOSQUE|CHURCH|KAABA|SYNAGOGUE|TEMPLE|SHINTO|"
                     r"WORSHIP|PRAYER|CROSSES|SALTIRE|FLAG|FLAGS|COMMUNIST|PEACE|PISTOL|RAISED FIST|LIBERTY|CAUTION|COFFIN|HEADSTONE|URN)\b")     # of faiths, parties and death: only if they are named


@functools.cache
def signs():
    """{code: (font, NAME)} of all pictorial signs that a font here can draw"""
    from fontTools.ttLib import TTFont
    out = {}
    for name in FONTS:
        found = subprocess.run(["fc-match", "-f", "%{family}|%{file}|%{index}", name], capture_output=True, text=True).stdout.split("|")
        if name not in found[0].split(","):
            continue
        for code in TTFont(found[1], fontNumber=int(found[2]) & 0xffff, lazy=True).getBestCmap():
            if code > 0x2000 and code not in out and unicodedata.category(chr(code)) in ("So", "Sm", "Po"):
                label = unicodedata.name(chr(code), "")
                if label and not NEVER.search(label) and not re.search(r"SQUARED|CJK|KATAKANA|IDEOGRAPH|HANGUL|TILE|PLAYING CARD|BRAILLE|DOMINO|BOX DRAWINGS|TETRAGRAM|BLOCK|PARENTHES|MODIFIER|LATIN|LETTER|INDICATOR|NEGATIVE CIRCLED|DIGIT|SIGNWRITING|KANGXI|DIAGONAL|MATHEMATICAL|HEXAGRAM FOR|TRIGRAM|FACE WITH|APL |SANS-SERIF|HARPOON|TACK|PARALLEL|TILDE|EQUAL|LESS-THAN|GREATER-THAN|SUBSET|SUPERSET|LIGATURE|COMPATIBILITY|SOLID|CORNER|BRACKET|EXTENSION|TORTOISE SHELL|SMALL|MEDIUM|DIGRAM|MONOGRAM|TETRAGRAM|INPUT SYMBOL|BUTTON", label):
                    out[code] = name, label
    return out


@functools.cache
def ornate():
    """[(font, code)] of the scripts of the world, for ornaments"""
    from fontTools.ttLib import TTFont
    out = []
    for name in ORNATE:
        found = subprocess.run(["fc-match", "-f", "%{family}|%{file}|%{index}", name], capture_output=True, text=True).stdout.split("|")
        if name in found[0].split(","):
            out += [(name, c) for c in TTFont(found[1], fontNumber=int(found[2]) & 0xffff, lazy=True).getBestCmap() if c > 0x2ff and not NEVER.search(unicodedata.name(chr(c), "")) and unicodedata.category(chr(c)) in ("Lo", "Nl", "No", "So")]
    return out


@functools.cache
def named(pattern):
    """The signs with one of these words, a|b|c, in their names"""
    q = re.compile(r"\b(" + "|".join(re.escape(x.strip()) for x in pattern.lower().split("|")) + r")(s|es)?\b")
    return [(font, code) for code, (font, label) in sorted(signs().items()) if q.search(label.lower())]


@functools.cache
def meant(idea):
    """All that stands for one of the IDEAS"""
    _, names, some, shapes = IDEAS[idea]
    if not names:
        return [("drawn", k) for k in some.split()], [("form", k) for k in shapes.split()], []
    first, *rest = names.split("|")
    names = "|".join(first.split() + rest) if " " in first and len(first.split()) > 3 else names
    return [("drawn", k) for k in some.split()], [("form", k) for k in shapes.split()], [("glyph", g) for g in named(names) if not CHARGED.search(signs()[g[1]][1])]


def ideas_in(text):
    """The ideas that a text speaks of, the most frequent first"""
    some = re.findall(r"[a-z]+", text.lower())
    score = {k: sum(w in words.split() or (len(w) > 4 and w.rstrip("s") in words.split()) for w in some) + 3 * (k in text.lower()) for k, (words, *_) in IDEAS.items()}
    return [k for k in sorted(score, key=lambda k: -score[k]) if score[k]]


def readable(text):
    """Will people see what the text names? Not for an idea (water may come as an anchor), nor for a word without a drawing, for which find() takes any form"""
    plain = text.lower().strip()
    key = plain.replace(" ", "_")
    if key in DRAWN or key in forms.FORMS or key in forms.SKY:
        return True
    if plain in IDEAS:
        return False
    labels = [signs()[x[1]][1].lower() for x in named(plain) if set(CHARGED.findall(signs()[x[1]][1].upper())) <= set(CHARGED.findall(plain.upper()))]
    return bool(labels) and (plain in labels or all(k.endswith(plain) for k in labels))      # (a motor boat is a boat; field hockey is no field)


def find(text, r, used=()):
    """What stands for a text: a form or drawn symbol of that name, a sign of that name, or one of its idea"""
    plain = text.lower().strip()
    key = plain.replace(" ", "_")
    if key in DRAWN:
        return "drawn", key
    if key in forms.FORMS or key in forms.SKY:
        return "form", key
    new = lambda some: [x for x in some if x not in used] or some
    if plain in IDEAS or not (exact := named(plain)):
        exact = []
    if exact:
        whole = [x for x in exact if signs()[x[1]][1].lower() == plain]
        calm = whole or [x for x in exact if set(CHARGED.findall(signs()[x[1]][1].upper())) <= set(CHARGED.findall(plain.upper()))]      # a star is not a creed: that one is there for who names it
        if calm:
            some = new([("glyph", x) for x in calm])
            return some[r.below(len(some))]
    for word in plain.split() if plain not in IDEAS else ():
        if word in DRAWN or word in forms.FORMS:
            return ("drawn" if word in DRAWN else "form"), word
    near = [plain] if plain in IDEAS else ideas_in(plain)
    if near:
        some = [new(k) for k in meant(near[0]) if k]
        kind = some[min(len(some) - 1, [0, 0, 0, 1, 1, 1, 2, 2][r.below(8)])]
        return kind[r.below(len(kind))]
    for word in sorted(re.findall(r"[a-z]{4,}", plain), key=len, reverse=True):
        if named(word):
            some = [x for x in named(word) if not CHARGED.search(signs()[x[1]][1])]
            if some:
                return "glyph", some[r.below(len(some))]
    names = new([("form", k) for k in forms.FORMS])
    return names[r.below(len(names))]


@functools.lru_cache(512)
def picture_of_sign(font, code, size=128):
    """A sign as light, 0 .. 1: strong at its edges, weaker inside"""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(s)
    c.select_font_face(font)
    c.set_font_size(100)
    e = c.text_extents(chr(code))
    if e.width < 1 or e.height < 1:
        return None
    q = (size - 10) / max(e.width, e.height)
    c.scale(q, q)
    c.translate(size / 2 / q - e.x_bearing - e.width / 2, size / 2 / q - e.y_bearing - e.height / 2)
    c.move_to(0, 0)
    c.set_source_rgb(1, 1, 1)
    c.show_text(chr(code))
    s.flush()
    x = np.frombuffer(s.get_data(), np.uint8).reshape(size, size, 4) / 255.0
    a = x[..., 3]
    edge = sum(np.hypot(*np.gradient(x[..., k])) for k in range(4))
    return np.clip(edge, 0, 1.2) + .16 * a


def picture_of_words(s, font, size=230):
    """Written words as light"""
    s_ = cairo.ImageSurface(cairo.FORMAT_A8, 2 * size, size)
    c = cairo.Context(s_)
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(100)
    e = c.text_extents(s)
    q = min((2 * size - 12) / e.width, (size - 12) / e.height)
    c.scale(q, q)
    c.move_to(size / q - e.x_bearing - e.width / 2, size / 2 / q - e.y_bearing - e.height / 2)
    c.show_text(s)
    s_.flush()
    return np.frombuffer(s_.get_data(), np.uint8).reshape(size, s_.get_stride())[:, :2 * size] / 255.0


def outline(font, code):
    """The outlines of a sign as closed lines, the longest first; nothing for signs that are only pictures"""
    c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 8, 8))
    c.select_font_face(font)
    c.set_font_size(100)
    c.set_tolerance(.2)
    c.text_path(code if isinstance(code, str) else chr(code))
    out = []
    for kind, at in c.copy_path_flat():
        if kind == cairo.PATH_MOVE_TO:
            out.append([at])
        elif kind == cairo.PATH_LINE_TO:
            out[-1].append(at)
    out = [np.array(p + p[:1]) for p in out if len(p) > 2]
    if not out:
        return []
    q = np.concatenate(out)
    a, b = q.min(0), q.max(0)
    return sorted([(p - (a + b) / 2) / max((b - a).max() / 2, 1e-6) for p in out], key=lambda p: -np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


def circles(what, r, n):
    """A sign as Fourier series: each outline is a sum of turning circles; the slow ones come first, so a round line becomes the sign.
    Without outlines (forms, drawn symbols): nothing"""
    lines = outline(*what[1])[:7] if what[0] in ("glyph", "words") and "Color" not in what[1][-2 if what[0] == "glyph" else 1] else []
    if not lines:
        return None
    size = np.array([np.linalg.norm(np.diff(p, axis=0), axis=1).sum() for p in lines])
    ends = np.round(np.cumsum(size) / size.sum() * n).astype(int)
    parts = []
    for p, a, b in zip(lines, np.concatenate([[0], ends[:-1]]), ends):
        q = forms.along(p, 257)[:-1]
        parts.append((a, b, np.fft.fft(q[:, 0] + 1j * q[:, 1]) / 256))
    k = np.fft.fftfreq(256) * 256
    quick, sway = r.uniform(.35, .7), r.uniform(.15, .4)

    def at(t):
        many_ = 1.2 + 110 * min(1, max(0, t * quick / 4)) ** 2.4
        open_ = 1 / (1 + np.exp((np.abs(k) - many_) / (.12 * many_)))
        out = np.zeros((n, 3))
        for a, b, f in parts:
            if b > a:
                s = np.arange(b - a) / (b - a)
                z = np.fft.ifft(np.concatenate([(f * open_ * np.exp(1j * sway * .05 * np.sin(.7 * t + k)))]) * 256)
                s = s * 256
                i = s.astype(int)
                z = z[i] + (z[(i + 1) % 256] - z[i]) * (s - i)
                out[a:b, 0], out[a:b, 1] = z.real, z.imag
        return out
    return Form(at(60), at=at)


def far(p, size=72, wide=1.25):
    """The distance of each place of a grid to a cloud of points"""
    x, y = np.meshgrid(*[np.linspace(-wide, wide, size)] * 2)
    return cKDTree(p[:, :2]).query(np.column_stack([x.ravel(), y.ravel()]))[0].reshape(size, size)


def contours(what, r, n):
    """Lines of equal distance to a sign, as the heights on a map; they walk outwards"""
    from automata import carried
    d, gap = far(figure(what, r, 900).points), r.uniform(.12, .2)

    def film():
        for k in range(33):
            f = (d - gap * k / 32) % gap
            f = np.minimum(f, gap - f)
            yield np.exp(-(f / .022) ** 2) * np.exp(-1.3 * d) * (d < .62) + 1.6 * np.exp(-(d / .025) ** 2) + 1e-5
    one = carried(r, film(), n, every=.25, wide=1.25)
    return Form(one.points, at=lambda t: one.at(t % 16 if t % 16 < 8 else 16 - t % 16))


def lines_of(some, n):
    """Drawn lines, some of which turn, as a form"""
    flat = [(p, None) for p in some if not isinstance(p, Turn)] + [(p, g) for g in some if isinstance(g, Turn) for p in g.some]
    size = np.array([np.linalg.norm(np.diff(np.asarray(p, float), axis=0), axis=1).sum() + .02 for p, _ in flat])
    ends = np.round(np.cumsum(size) / size.sum() * n).astype(int)
    begin = np.concatenate([[0], ends[:-1]])
    points = np.concatenate([forms.along(p, b - a) for (p, _), a, b in zip(flat, begin, ends) if b > a])
    turns = [(a, b, g) for (_, g), a, b in zip(flat, begin, ends) if g is not None and b > a]
    a, b = points[:, :2].min(0), points[:, :2].max(0)
    mid, q = (a + b) / 2, .97 / max(.5, (b - a).max() / 2)
    fitted = lambda p: np.column_stack([(p[:, :2] - mid) * q, p[:, 2]])
    if not turns:
        return Form(fitted(points))

    def at(t):
        p = points.copy()
        for a, b, g in turns:
            w = g.angle(t)
            c, s, q = math.cos(w), math.sin(w), points[a:b] - [g.x, g.y, 0]
            p[a:b, 0], p[a:b, 1] = g.x + c * q[:, 0] - s * q[:, 1], g.y + s * q[:, 0] + c * q[:, 1]
        return fitted(p)
    return Form(at(0), at=at)


def figure(what, r, n):
    kind, name = what
    if kind == "form":
        return forms.make(name, r, n)
    if kind == "drawn":
        return lines_of(DRAWN[name](r), n)
    if kind == "words":
        return Form(stipple(r, picture_of_words(*name), n, 4))
    light = picture_of_sign(*name)
    return Form(stipple(r, light, n, 4)) if light is not None and light.sum() > 1 else forms.make("rose", r, n)


ORNAMENTS = "rosette", "mirror_ring", "nested", "spiral_row", "tiles", "frieze", "tree"


def ornament(what, how, r, n):
    """The same sign many times, by a symmetry, or in the way of a fractal: a figure whose points are the figure"""
    k = {"rosette": 3 + r.below(10), "mirror_ring": 2 * (3 + r.below(6)), "nested": 14 + r.below(12), "spiral_row": 12 + r.below(10), "tiles": 16 + 9 * r.below(2), "frieze": 24, "tree": 15}[how]
    m = max(12, n // k)
    p = figure(what, r, m).points[:, :2]
    out = []
    if how in ("rosette", "mirror_ring"):
        far = .62
        s = min(.42, 1.9 * far * math.sin(math.pi / k))
        a0 = r.uniform(0, 1)
        for j in range(k):
            a = TAU * j / k + (0 if how == "rosette" else a0)
            q = p * [-1 if how == "mirror_ring" and j % 2 else 1, 1] * s
            out.append(np.column_stack([far * math.sin(a) + q[:, 0] * math.cos(a) - q[:, 1] * math.sin(a), -far * math.cos(a) + q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a)]))
    elif how == "nested":
        big = figure(what, r, k).points[:, :2]
        out = [c * .86 + p * .2 for c in big]
    elif how == "spiral_row":
        for j in range(k):
            f = (j + 1) / k
            a, d = 2.3 * TAU * f ** .7, .82 * f
            c, s = math.cos(a), math.sin(a)
            out.append(np.column_stack([d * c + .25 * f * (p[:, 0] * -s - p[:, 1] * c), d * s + .25 * f * (p[:, 0] * c - p[:, 1] * s)]))
    elif how == "tiles":
        q = round(math.sqrt(k))
        for j in range(q * q):
            i, l = j % q, j // q
            w = (i + l) % 4 * math.pi / 2 if r.s[0] % 2 else 0
            c, s = math.cos(w), math.sin(w)
            out.append(p @ np.array([[c, s], [-s, c]]) * .82 / q + [(2 * i + 1) / q - 1, (2 * l + 1) / q - 1])
    elif how == "frieze":
        for j in range(k):
            a = TAU * (j % 12) / 12 + (j // 12) * math.pi / 12
            d, s = (.9, .16) if j < 12 else (.58, .11)
            out.append(np.column_stack([d * math.cos(a) + s * p[:, 0], d * math.sin(a) + s * p[:, 1]]))
    else:
        for j in range(4):
            for i in range(2 ** j):
                out.append(p * .42 * .56 ** j + [(-1 + 2 * (i + .5) / 2 ** j) * .92, -.62 + .5 * j * (1 - .07 * j)])
    q = np.concatenate(out)
    q = q[np.linspace(0, len(q) - 1, n).astype(int)]
    a, b = q.min(0), q.max(0)
    return Form(solid((q - (a + b) / 2) / ((b - a).max() / 2)))


if __name__ == "__main__":
    import sys
    from rng import Rng
    if sys.argv[1:2] == ["find"]:
        for seed in range(8):
            what = find(" ".join(sys.argv[2:]), Rng(seed))
            print(what, signs()[what[1][1]][1] if what[0] == "glyph" else "")
        sys.exit()
    for text in ("star", "cross", "wheel", "temple", "hand"):                  # nobody asked for a creed or a party
        for seed in range(60):
            what = find(text, Rng(seed))
            assert what[0] != "glyph" or not CHARGED.search(signs()[what[1][1]][1]) or CHARGED.search(text.upper()), (text, signs()[what[1][1]][1])
    assert find("star of david", Rng(1))[1][1] == 10017 and find("star and crescent", Rng(1))[1][1] == 9770
    for text in ("pin", "the pin", "insect pin"):                               # a collector pins with a straight needle, not with a safety pin
        assert find(text, Rng(1)) == ("drawn", "pin"), text
    assert signs()[find("safety pin", Rng(1))[1][1]][1] == "SAFETY PIN"
    for k in DRAWN:
        for seed in range(12):
            f = figure(("drawn", k), Rng(seed), 700)
            for t in (0, 5.5):
                p = f.at(t)
                assert p.shape == (700, 3) and np.isfinite(p).all() and np.abs(p).max() < 1.7 and np.ptp(p[:, :2], axis=0).max() > .9, (k, seed, np.abs(p).max(), p.shape)
    for k in IDEAS:
        assert not [g for kind, g in meant(k)[2] if CHARGED.search(signs()[g[1]][1])], k
    assert not [c for _, c in ornate() if NEVER.search(unicodedata.name(chr(c), ""))]
    known = {n for k in IDEAS for n in IDEAS[k][3].split()} - set(forms.FORMS) | {n for k in IDEAS for n in IDEAS[k][2].split()} - set(DRAWN)
    assert not known, known
    for how in ORNAMENTS:
        for seed in range(5):
            assert ornament(ornate_pick := ("glyph", ornate()[Rng(seed).below(len(ornate()))]), how, Rng(seed), 600).points.shape == (600, 3)
    print(f"{len(signs())} signs with names, {len(ornate())} letters for ornaments, {len(DRAWN)} drawn families, {len(forms.FORMS)} families of forms")
    for k in IDEAS:
        a, b, c = meant(k)
        print(f"  {k}: {len(c)} signs, {len(a)} drawn families, {len(b)} forms")
