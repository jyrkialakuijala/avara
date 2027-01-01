"""Drawing tools: a view of one picture (its place and size on the screen, its light), smooth steps, glows, words.

Drawing units: the screen is 640 x 360 of them, whatever the size of the video. A picture has its own coordinates of the same size, with (0, 0) in its
middle, and stays within 185 to the sides and 150 up and down.
"""
import math

import cairo
import numpy as np

from colors import luminance, mix, rgb

W, H = 640, 360
FONT = "Inter"                       # of the film; film.py sets it
SMALL = {"Lobster Two": "Comic Neue"}                # fonts that only suit big words, and what the small ones have instead
QUIET = {"EB Garamond", "Linux Libertine O"}         # their big words are not bold


def step(x, a, b):
    """0 at a, 1 at b, smooth between"""
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def window(x, a, b, c, d):
    return step(x, a, b) * (1 - step(x, c, d))


def pink(t, seed=0.0):
    """A smooth line with equal power in every octave from 0.05 to 1.6 Hz (1/f); standard deviation about 0.4"""
    return sum(math.sin(2 * math.pi * .05 * 2 ** k * t + seed * (12.9898 + 3.7 * k) + k * k) for k in range(6)) / 6 ** .5 * .57


class Palette(dict):
    """The colors as (r, g, b), and one round glow for each"""

    def __init__(self, scheme):
        super().__init__({k: rgb(v) for k, v in scheme.items()})
        self.dark = luminance(self["background"]) < .18
        self.sprites = {}

    def color(self, c):
        return self[c] if isinstance(c, str) else c

    def mix(self, a, b, t):
        return mix(self.color(a), self.color(b), t)

    def sprite(self, name):
        if name not in self.sprites:
            n = 128
            y, x = np.mgrid[0:n, 0:n]
            a = np.clip(1 - np.hypot(x - (n - 1) / 2, y - (n - 1) / 2) / (n / 2), 0, 1) ** 2.4
            data = np.zeros((n, n, 4), np.uint8)
            for i in range(3):
                data[..., i] = np.round(a * self[name][2 - i] * 255)
            data[..., 3] = np.round(a * 255)
            self.sprites[name] = cairo.ImageSurface.create_for_data(memoryview(data), cairo.FORMAT_ARGB32, n, n), data
        return self.sprites[name][0]


def cloud(n, few, seed):
    """n x n, 1/f noise that fits to itself at its edges, up to few / 2 waves across; standard deviation 1"""
    from rng import Rng
    r = Rng(seed)
    turn = np.array([[r.uniform(0, 2 * math.pi) for _ in range(few)] for _ in range(few)])
    f = np.fft.fftfreq(few) * few
    far = np.hypot(*np.meshgrid(f, f))
    whole = np.zeros((n, n), complex)
    whole[np.ix_(f.astype(int) % n, f.astype(int) % n)] = np.exp(1j * turn) / np.maximum(1, far) * (far > 0)      # (in two dimensions: equal power in each octave)
    x = np.fft.ifft2(whole).real
    return x / x.std()


def picture_of(pal, key, alpha, color):
    """alpha (0 .. 1) in one color, with a dither against bands of 8 bits"""
    from rng import Rng
    r, n = Rng(78), alpha.shape[0]
    grain = np.array([[r.uniform(-.5, .5) for _ in range(64)] for _ in range(64)])
    full = np.where(alpha > 0, np.clip(np.round(alpha * 255 + np.tile(grain, (n // 64, n // 64))), 0, 255), 0)
    data = np.zeros((n, n, 4), np.uint8)
    for i in range(3):
        data[..., i] = np.floor(full * color[2 - i])
    data[..., 3] = full
    pal.sprites[key] = cairo.ImageSurface.create_for_data(memoryview(data), cairo.FORMAT_ARGB32, n, n), data


HIGH = .38                           # the light's distance from the surface behind it, in parts of the radius that is drawn


def reflect(c, pal, x, y, r, a, color="accent"):
    """The light that a matt surface behind a light gives back: h^3 / (h^2 + d^2)^(3/2). The surface has a texture of its own, which stays where it is."""
    if a <= .004:
        return
    if "pool" not in pal.sprites:
        v, u = np.mgrid[0:256, 0:256]
        d = np.hypot(u - 127.5, v - 127.5) / 128
        e = (1 + (d / HIGH) ** 2) ** -1.5
        rim = (1 + HIGH ** -2) ** -1.5
        picture_of(pal, "pool", np.clip((e - rim) / (1 - rim), 0, 1), (1, 1, 1))
    if "wall " + color not in pal.sprites:
        picture_of(pal, "wall " + color, np.clip(.78 * (1 + .13 * cloud(256, 128, 79)), 0, 1), pal[color])
    c.save()
    c.rectangle(x - r, y - r, 2 * r, 2 * r)
    c.clip()
    c.push_group()
    c.set_source_surface(pal.sprites["wall " + color][0], 0, 0)
    c.get_source().set_extend(cairo.EXTEND_REPEAT)
    c.translate(x, y)
    c.scale(r / 128, r / 128)
    c.mask_surface(pal.sprites["pool"][0], -128, -128)
    c.pop_group_to_source()
    if pal.dark:
        c.set_operator(cairo.OPERATOR_ADD)
    c.paint_with_alpha(min(1, a))
    c.restore()


def scatter(c, pal, x, y, r, a, color="accent", turn=0.0):
    """The light of a point in haze: scattered once, exp(-d) / d, and a little uneven"""
    if a <= .004:
        return
    key = "haze " + color
    if key not in pal.sprites:
        v, u = np.mgrid[0:256, 0:256]
        d = np.hypot(u - 127.5, v - 127.5) / 128
        e, rim = np.exp(-2.2 * d) / (d + .16), np.exp(-2.2) / 1.16
        e = np.clip((e - rim) * .16 / (1 - .16 * rim), 0, 1) * np.clip(1 + .14 * cloud(256, 32, 77) * np.clip(d * 4, 0, 1), .4, 1.6)
        picture_of(pal, key, np.clip(e, 0, 1) * np.clip((1 - d) * 5, 0, 1), pal[color])
    c.save()
    c.translate(x, y)
    c.rotate(turn)
    c.scale(r / 128, r / 128)
    if pal.dark:
        c.set_operator(cairo.OPERATOR_ADD)
    c.set_source_surface(pal.sprites[key][0], -128, -128)
    c.paint_with_alpha(min(1, a))
    c.restore()


def glow(c, pal, x, y, r, a, color="accent"):
    if a <= .004 or r < .1 or not (-r < x < W + r and -r < y < H + r):      # (cairo cannot invert a scale of almost 0, and draws nothing from then on)
        return
    s = pal.sprite(color)
    c.save()
    c.translate(x - r, y - r)
    c.scale(2 * r / 128, 2 * r / 128)
    if pal.dark:
        c.set_operator(cairo.OPERATOR_ADD)
    c.set_source_surface(s, 0, 0)
    c.paint_with_alpha(min(1, a))
    c.restore()


def width_of(c, s, size, bold=False):
    big = bold and not s.isupper()   # (by its kind, not by its size: that changes while the camera zooms)
    font = FONT if big else SMALL.get(FONT, FONT)
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold and FONT not in QUIET else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    return c.text_extents(s).x_advance


def words(c, pal, x, y, s, size, color="silver", a=1.0, bold=False, align=0.0, most=None, halo=False):
    """most: the widest it may be; a longer text gets smaller letters"""
    if a <= .004 or not s:
        return
    w = width_of(c, s, size, bold)
    if most and w > most:
        size *= most / w
        w = width_of(c, s, size, bold)
    c.move_to(x - align * w, y)
    if halo:
        at = c.get_current_point()
        c.text_path(s)
        c.set_line_width(4)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgba(*pal["background"], .8 * a)
        c.stroke()
        c.move_to(*at)
    c.set_source_rgba(*pal.color(color), a)
    c.show_text(s)
    c.new_path()


class View:
    """One picture on the screen: its middle at (ox, oy) sees the place (cx, cy), z times enlarged, with light a (0 .. 1)."""

    room, bare = (185, 150), 0.0     # how much of its world is seen to the sides and up and down; 1: it fills the screen and has no faded edge (places.py)

    def __init__(self, c, pal, ox, oy, cx, cy, z, a, after=0.0, energy=.4, tension=.3, named=True):
        self.c, self.pal, self.ox, self.oy, self.cx, self.cy, self.z, self.a = c, pal, ox, oy, cx, cy, z, a
        self.after = after           # s since the great moment (negative before it)
        self.energy, self.tension = energy, tension
        self.named = named           # False: without words, for the measurement of the lights
        self.thick = min(3.0, max(.25, z))

    def p(self, x, y):
        return self.ox + (x - self.cx) * self.z, self.oy + (y - self.cy) * self.z

    def ink(self, color, a=1.0):
        self.c.set_source_rgba(*self.pal.color(color), a * self.a)

    def dots(self, points, r, color, a=1.0):
        """Many equal dots in one stroke"""
        rr = r * self.z
        if a * self.a <= .004 or rr < .02:
            return
        c, n = self.c, 0
        for x, y in points:
            x, y = self.p(x, y)
            if -rr < x < W + rr and -rr < y < H + rr:
                c.move_to(x, y)
                c.line_to(x, y)
                n += 1
        if n:
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_line_width(2 * rr)
            self.ink(color, a)
            c.stroke()
            c.set_line_cap(cairo.LINE_CAP_BUTT)
        else:
            c.new_path()

    def dot(self, x, y, r, color, a=1.0):
        self.dots([(x, y)], r, color, a)

    def lines(self, pairs, width, color, a=1.0):
        """Many separate lines ((x0, y0), (x1, y1)) in one stroke"""
        if a * self.a <= .004:
            return
        for p, q in pairs:
            (x0, y0), (x1, y1) = self.p(*p), self.p(*q)
            if max(x0, x1) > -5 and min(x0, x1) < W + 5 and max(y0, y1) > -5 and min(y0, y1) < H + 5:
                self.c.move_to(x0, y0)
                self.c.line_to(x1, y1)
        self.c.set_line_width(width * self.thick)
        self.ink(color, a)
        self.c.stroke()

    def path(self, points, width, color, a=1.0, closed=False, fill=None, fill_a=1.0, dash=None, cap=False):
        if a * self.a <= .004 or len(points) < 2:
            return
        c = self.c
        c.move_to(*self.p(*points[0]))
        for q in points[1:]:
            c.line_to(*self.p(*q))
        if closed:
            c.close_path()
        if fill is not None:
            self.ink(fill, fill_a)
            c.fill_preserve() if width else c.fill()
        if width:
            c.set_line_width(width * (self.z if cap else self.thick))
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.set_line_cap(cairo.LINE_CAP_ROUND if cap else cairo.LINE_CAP_BUTT)
            if dash:
                c.set_dash([d * self.thick for d in dash])
            self.ink(color, a)
            c.stroke()
            c.set_dash([])
            c.set_line_cap(cairo.LINE_CAP_BUTT)

    def rects(self, some, color, a=1.0):
        """Many filled rectangles (x, y, w, h)"""
        if a * self.a <= .004:
            return
        n = 0
        for x, y, w, h in some:
            x, y = self.p(x, y)
            w, h = w * self.z, h * self.z
            if x < W and y < H and x + w > 0 and y + h > 0:
                self.c.rectangle(x, y, w, h)
                n += 1
        if n:
            self.ink(color, a)
            self.c.fill()

    def glow(self, x, y, r, a=1.0, color="accent"):
        glow(self.c, self.pal, *self.p(x, y), r * self.z ** .7, a * self.a, color)

    def spark(self, x, y, a=1.0, size=1.0, color="accent"):
        """A light with a bright heart"""
        self.glow(x, y, 15 * size, .75 * a, color)
        self.dot(x, y, 1.7 * size, self.pal.mix(color, "text", .5), a)

    def trail(self, where, t, a=1.0, size=1.0, color="accent", length=.5, n=12):
        """A light that moves along where(time), with its past behind it"""
        for k in range(n, 0, -1):
            self.glow(*where(t - length * k / n), (4 + 7 * (1 - k / n)) * size, .34 * a * (1 - k / (n + 1)), color)
        self.spark(*where(t), a, size, color)

    def tick(self, count, x, y, kind="wood", a=1.0, height=None, name=""):
        """Something passes over elements in a row: count grows by 1 from one to the next. Not seen, but heard: see ticks.py"""

    def words(self, x, y, s, size, color="silver", a=1.0, bold=False, align=0.0, most=None, halo=False):
        a *= self.a * step(self.z, .45, .8) * (1 - step(self.z, 1.5, 2.6))        # words belong to the picture at its own size
        if self.named and s and a > .004:
            px, py = self.p(x, y)
            wide = width_of(self.c, s, size * self.z, bold)
            less = min(1, most * self.z / max(1e-9, wide)) if most else 1            # (as words() makes it smaller)
            wide, high = wide * less, size * self.z * less
            (x0, y0), (x1, y1) = self.c.user_to_device(px - align * wide, py - .74 * high), self.c.user_to_device(px + (1 - align) * wide, py + .20 * high)
            scale = max(1e-9, (x1 - x0) / max(1e-9, wide))                        # (of the finished picture)
            out = max(-x0, -y0, x1 - self.c.get_target().get_width(), y1 - self.c.get_target().get_height()) / scale if hasattr(self.c.get_target(), "get_width") else 0
            words(self.c, self.pal, px, py, s, size * self.z, color, a * (1 - step(out, -3, 6)), bold, align, most and most * self.z, halo)      # (it dissolves where the camera would cut it at the edge)
