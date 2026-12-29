"""Everything cut out of paper: "look": "paper" in a story does it to all pictures; the picture "papercut" is a small paper theatre.

Each shape gets its own shadow on what lies below it, a light edge where the paper is cut, and a slightly uneven line; the whole gets the grain of paper,
and moves 12 times in a second, as if it were put there by hand.
"""
import functools
import math
import zlib

import cairo
import numpy as np

import symbols
from forms import many
from pictures import Picture
from rng import Rng
from stage import View, step
from world import Tour

RATE = 12                            # moves in a second
SHADOW = (1.5, 2.3)                  # where the light comes from: above, a little from the left; in units of the screen


def uneven(x, y, much=.35):
    """No scissors are exact: a small shift that belongs to the place"""
    return x + much * math.sin(1.7 * x + 2.9 * y), y + much * math.sin(2.3 * x - 1.3 * y + 1)


class PaperView(View):
    """A view that cuts what is drawn on it out of paper"""

    @classmethod
    def of(cls, v):
        out = cls.__new__(cls)
        out.__dict__.update(v.__dict__)
        return out

    def paper(self, color, a):
        """Paper is not transparent: what is faint has the color of something faint; only very faint things are tissue"""
        c = self.pal.color(color)
        return (self.pal.mix("background", c, min(1, .25 + .75 * a)), self.a) if a > .3 else (c, a * self.a)

    def shaded(self, path, how, color, a, width=0.0, high=1.0):
        """Draws a ready path: shadow, light edge, paper. how: "fill" or "stroke" """
        c = self.c
        color, a = self.paper(color, a)
        if a <= .01:
            return
        lift = high * max(.35, min(2.5, self.z)) * (1 if how == "fill" or width > 1.5 else .55)
        if a > .3:
            for k, dark in ((1.35, .10), (1.0, .13), (.6, .15)):
                c.new_path()
                c.save()
                c.translate(SHADOW[0] * lift * k, SHADOW[1] * lift * k)
                c.append_path(path)
                c.restore()
                c.set_source_rgba(0, 0, .02, dark * a * (1.35 if self.pal.dark else .8))
                if how == "stroke":
                    c.set_line_width(width + .9 * (1.4 - k))
                    c.stroke()
                else:
                    c.fill()
            c.new_path()
            c.save()
            c.translate(-.35 * lift, -.45 * lift)
            c.append_path(path)
            c.restore()
            c.set_source_rgba(*self.pal.mix(color, (1, 1, 1), .38), a)
            if how == "stroke":
                c.set_line_width(width)
                c.stroke()
            else:
                c.fill()
        c.new_path()
        c.append_path(path)
        c.set_source_rgba(*color, a)
        if how == "stroke":
            c.set_line_width(width)
            c.stroke()
        else:
            c.fill()

    def dots(self, points, r, color, a=1.0):
        rr = r * self.z
        if a * self.a <= .004 or rr < .02:
            return
        if rr < .8:                                          # confetti dust has no shadow of its own
            return super().dots(points, r, color, a)
        c = self.c
        c.new_path()
        n = 0
        for x, y in points:
            x, y = self.p(x, y)
            if -9 < x < 649 and -9 < y < 369:
                c.move_to(x, y)
                c.line_to(x, y)
                n += 1
        path = c.copy_path()
        c.new_path()
        if n:
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            self.shaded(path, "stroke", color, a, 2 * rr, min(1, rr / 3))
            c.set_line_cap(cairo.LINE_CAP_BUTT)

    def lines(self, pairs, width, color, a=1.0):
        if a * self.a <= .004:
            return
        c = self.c
        c.new_path()
        for p, q in pairs:
            (x0, y0), (x1, y1) = self.p(*p), self.p(*q)
            if max(x0, x1) > -5 and min(x0, x1) < 645 and max(y0, y1) > -5 and min(y0, y1) < 365:
                c.move_to(*uneven(x0, y0))
                c.line_to(*uneven(x1, y1))
        path = c.copy_path()
        c.new_path()
        self.shaded(path, "stroke", color, a, (width * 1.35 + .35) * self.thick, .6)

    def path(self, points, width, color, a=1.0, closed=False, fill=None, fill_a=1.0, dash=None, cap=False):
        if max(a, fill_a if fill is not None else 0) * self.a <= .004 or len(points) < 2:
            return
        c = self.c
        c.new_path()
        much = .35 if len(points) < 40 else .12
        c.move_to(*uneven(*self.p(*points[0]), much))
        for q in points[1:]:
            c.line_to(*uneven(*self.p(*q), much))
        if closed:
            c.close_path()
        path = c.copy_path()
        c.new_path()
        if fill is not None:
            self.shaded(path, "fill", fill, fill_a)
            return                                           # (its cut edge is its line)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_line_cap(cairo.LINE_CAP_ROUND if cap else cairo.LINE_CAP_BUTT)
        if dash:
            c.set_dash([d * self.thick for d in dash])
        self.shaded(path, "stroke", color, a, (width * 1.35 + .35) * (self.z if cap else self.thick), .7)
        c.set_dash([])
        c.set_line_cap(cairo.LINE_CAP_BUTT)

    def rects(self, some, color, a=1.0):
        for x, y, w, h in some:
            self.path([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], 0, color, 0, closed=True, fill=color, fill_a=a)


@functools.lru_cache(2)
def grain(size=512):
    """The surface of paper: fibres of several sizes; light and dark"""
    from scipy.ndimage import gaussian_filter
    x = many(Rng(1801), size, size) - .5
    z = sum(gaussian_filter(np.roll(x, 37 * k, k % 2), s, mode="wrap") * w / gaussian_filter(x, s, mode="wrap").std() for k, (s, w) in enumerate((((.5, .5), .5), ((.4, 2.2), .6), ((2.0, .5), .5), ((6, 6), .12))))
    z = np.clip(z / 3, -1, 1)
    out = np.zeros((size, size, 4), np.uint8)
    a = (np.abs(z) * 255).astype(np.uint8)
    out[..., 3] = a
    for k in range(3):
        out[..., k] = np.where(z > 0, a, 0)                  # (white or black, with its strength)
    return cairo.ImageSurface.create_for_data(out, cairo.FORMAT_ARGB32, size, size), out


def cover(c, dark):
    """Lays the grain over the whole screen"""
    s, _ = grain()
    c.save()
    c.scale(.62, .62)
    c.set_source_surface(s, 0, 0)
    c.get_source().set_extend(cairo.EXTEND_REPEAT)
    c.paint_with_alpha(.075 if dark else .085)
    c.restore()


@functools.lru_cache(64)
def silhouette(kind, what, seed, size=300):
    """A sign, a drawing or a form as a paper cut (a mask, size x size): its whole shape, with what is inside it cut out as thin lines"""
    from scipy.ndimage import binary_fill_holes, distance_transform_edt, gaussian_filter, grey_closing
    if kind == "glyph":
        whole, inner = sign(what, size)
        depth = distance_transform_edt(whole > .5) / size
        keep = whole * (1 - np.clip((gaussian_filter(inner, size / 260) - .16) * 9, 0, 1) * np.clip((depth - .016) * 90, 0, 1))
    else:
        d = symbols.far(symbols.figure((kind, what), Rng(seed), 3600).at(1.0), size=size, wide=1.12)
        lines = np.clip((.034 - d) * size / 2.24 + .5, 0, 1)
        keep = lines
        if kind == "drawn":                                  # the closed parts are paper, and the lines within are cut
            whole = np.maximum(lines, binary_fill_holes(d < .034))
            depth = distance_transform_edt(whole > .5) / size
            keep = whole * (1 - np.clip((.013 - d) * size / 2.24 + .5, 0, 1) * np.clip((depth - .03) * 90, 0, 1))
        else:                                                # small gaps between the points are none
            keep = grey_closing(lines, size=(5, 5))
    keep = np.clip((gaussian_filter(keep, .7) - .5) * 1.8 + .5, 0, 1)
    s = np.zeros((size, cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8, size)), np.uint8)
    s[:, :size] = (keep * 255).astype(np.uint8)
    return cairo.ImageSurface.create_for_data(s, cairo.FORMAT_A8, size, size), s


def sign(what, size):
    """(the shape of a sign, 0 .. 1; how strongly the color changes at each place)"""
    font, code = what
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(s)
    c.select_font_face(font)
    c.set_font_size(100)
    e = c.text_extents(chr(code))
    q = size * .9 / max(e.width, e.height, 1)
    c.scale(q, q)
    c.move_to(size / 2 / q - e.x_bearing - e.width / 2, size / 2 / q - e.y_bearing - e.height / 2)
    c.set_source_rgb(1, 1, 1)
    c.show_text(chr(code))
    s.flush()
    x = np.frombuffer(s.get_data(), np.uint8).reshape(size, size, 4) / 255.0
    return x[..., 3].copy(), sum(np.hypot(*np.gradient(x[..., k])) for k in range(3)) * size / 300


class Papercut(Tour):
    """A small theatre of cut paper: layers behind each other, and figures that rise between them on sticks when they are named"""
    about = ("fairy tales, children, history told lightly, nature, anything warm or playful. shapes: 1 to 6 things as in morph, each is raised when it is named; land: hills, waves, forest, town or clouds")
    options = dict(shapes=["owl", "tree"], land="hills")
    least = dict(shapes=(1, 6))
    said, title, weather = "shapes", "", None
    LANDS = ["hills", "waves", "forest", "town", "clouds"]

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("land", "hills") not in cls.LANDS:
            out.append(f"papercut: 'land' is one of {', '.join(cls.LANDS)}")
        return out

    def prepare(self):
        r = Rng(zlib.crc32(f"{self.title}|{self.land}|{'|'.join(self.shapes)}".encode()))
        self.some, used = [], []
        for s in self.shapes:
            plain = s.lower().strip()                        # (a color sign has the best outline to cut)
            signs = [x for x in symbols.named(plain) if "Color" in x[0]]
            signs = [x for x in signs if symbols.signs()[x[1]][1].lower() == plain] or signs
            w = ("glyph", signs[r.below(len(signs))]) if signs else symbols.find(s, r, used)
            used.append(w)
            self.some.append((*w, r.below(1 << 30)))
        self.layers = [self.layer(k, r) for k in range(4)]
        self.swing = [r.uniform(0, 6) for _ in range(8)]

    def layer(self, k, r):
        """The upper edge of a layer of land; k: 0 far .. 3 near"""
        base, a, b = 22 + 30 * k, r.uniform(0, 6), r.uniform(.8, 1.3)
        xs = np.arange(-215, 216, 4.0)
        y = base + (17 - 2 * k) * np.sin(.017 * b * xs + a) + 6 * np.sin(.043 * b * xs + 2 * a)
        out = list(zip(xs.tolist(), y.tolist()))
        if self.land == "waves":
            return [(x, base + 9 * abs(math.sin(math.pi * (x + 17 * k) / 34)) - 4) for x in np.arange(-215, 216, 2.0)]
        if self.land == "clouds":
            return [(x, base - 15 * math.sqrt(max(0, 1 - ((x + 23 * k) % 46 / 23 - 1) ** 2)) * (1 + .4 * math.sin(.05 * x + a))) for x in np.arange(-215, 216, 2.0)]
        if self.land == "town" and k < 3:
            line, x = [], -215.0
            while x < 215:
                w, h = r.uniform(15, 30), r.uniform(8, 30) * (1 - .12 * k)
                roof = r.uniform(7, 14) if r.below(3) else 0
                line += [(x, base - h), (x + w / 2, base - h - roof), (x + w, base - h)]
                x += w
            return line
        if self.land == "forest" and k < 3:
            line, x = [], -215.0
            while x < 215:
                w, h = r.uniform(12, 20), r.uniform(18, 38)
                for q in range(3):
                    line += [(x + w * .16 * q, base - h * q / 3), (x + w * (.16 * q + .13), base - h * q / 3)]
                line += [(x + w / 2, base - h)]
                for q in (2, 1, 0):
                    line += [(x + w * (1 - .16 * q - .13), base - h * q / 3), (x + w * (1 - .16 * q), base - h * q / 3)]
                x += w
            return line
        return out

    def draw(self, v, t, u):
        if not hasattr(self, "some"):
            self.prepare()
        v = PaperView.of(v)
        t = math.floor(t * RATE) / RATE
        c, n = v.c, len(self.some)
        when = [1.0] + self.stops(n)
        sway = 5 * math.sin(.35 * t)
        c.save()                                             # the window of the theatre
        x, y = v.p(-184, -146)
        c.rectangle(x, y, 368 * v.z, 292 * v.z)
        c.clip()
        v.rects([(-190, -150, 380, 300)], v.pal.mix("background", "main", .16))
        a = step(t, 0, 1.4)
        sx, sy = 118 - 20 * u, -92 + 14 * u                   # a sun or moon with a paper halo
        for r, q in ((36, .30), (28, .55), (20, 1.0)):
            v.dot(sx, sy, r * a, v.pal.mix(v.pal.mix("background", "main", .16), "accent", q))
        v.glow(sx, sy, 50, .5 * a)
        for k in range(3):                                   # clouds on threads
            cx, cy = (-150 + 125 * k + 16 * t * (.25 + .1 * k)) % 440 - 220, -112 + 22 * (k % 2)
            v.lines([((cx, -150), (cx, cy))], .3, "silver", .8 * a)
            cloud = [(cx + 24 * math.cos(w) * (1 + .16 * math.cos(5 * w)), cy + 9 * math.sin(w) * (1 + .22 * math.cos(5 * w + 1))) for w in np.linspace(0, 2 * math.pi, 41)]
            v.path(cloud, 0, "text", 0, closed=True, fill=v.pal.mix("background", "text", .62 if v.pal.dark else .10), fill_a=a)
        for k, line in enumerate(self.layers):
            for j, (kind, what, seed) in enumerate(self.some):
                if j % 3 != k:                               # figure j stands behind layer j % 3
                    continue
                g = step(t, when[j], when[j] + 1.1)
                if g <= 0:
                    continue
                spring = 1 + .12 * math.exp(-max(0, t - when[j] - .8) / .5) * math.sin(9 * (t - when[j]))
                size = (92 if n < 3 else 72 if n < 5 else 58) * (.86 + .10 * k)
                px = (j + .5 - n / 2) * 330 / n + sway * (.3 + .3 * k)
                foot = 40 + 30 * k
                py = foot - size * (.60 if self.land not in ("town", "forest") else .86) + (1 - g * spring) * 190
                w = .07 * math.sin(1.3 * t + self.swing[j]) * (1 + 2 * math.exp(-max(0, t - when[j]) / 1.2))
                v.lines([((px, py), (px, 200))], 2.2, "steel")
                self.cut(v, kind, what, seed, px, py, size, w, v.pal.mix("main", "accent", (j % 3) / 2) if n > 1 else "accent")
                hit = math.exp(-max(0, t - when[j] - .9) / .5) * step(t, when[j] + .7, when[j] + .95)
                if hit > .03:
                    v.spark(px, py - size * .5, hit, 1.2, "light" if j % 2 else "accent")
            dx = sway * (.35 + .35 * k) + (math.sin(1.1 * t + k) * 3 if self.land == "waves" else 0)
            rise = 160 * (1 - step(t, .1 * k, .9 + .15 * k))
            shape = [(x + dx, y + rise) for x, y in line] + [(230, 190), (-230, 190)]
            v.path(shape, 0, "main", 0, closed=True, fill=v.pal.mix(v.pal.mix("background", "main", .30 + .17 * k), "accent", .05 * k))
        c.restore()
        # the frame, cut from one sheet
        o, i = [(-196, -158), (196, -158), (196, 158), (-196, 158)], [(-180, -142), (-180, 142), (180, 142), (180, -142)]
        c.save()
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        c.new_path()
        for ring in (o, i):
            c.move_to(*uneven(*v.p(*ring[0])))
            for q in ring[1:]:
                c.line_to(*uneven(*v.p(*q)))
            c.close_path()
        path = c.copy_path()
        c.new_path()
        v.shaded(path, "fill", v.pal.mix("accent", "background", .35), a, high=1.6)
        c.restore()
        v.trail(lambda s: (180 * math.cos(.5 * s), -149 + 0 * s), t, .5 * a, .7, "light")

    @staticmethod
    def cut(v, kind, what, seed, x, y, size, turn, color):
        """A figure of paper: shadows, a light edge, the paper"""
        s, _ = silhouette(kind, what, seed)
        c, q = v.c, 1.12 * size / s.get_width()
        for dx, dy, col, a in ((3.4, 5.0, (0, 0, .02), .13), (2.4, 3.6, (0, 0, .02), .17), (1.3, 2.0, (0, 0, .02), .2), (-.7, -.9, v.pal.mix(color, (1, 1, 1), .45), 1), (0, 0, v.pal.color(color), 1)):
            c.save()
            c.translate(*v.p(x + dx, y + dy))
            c.rotate(turn)
            c.scale(v.z * q * 2, v.z * q * 2)
            c.set_source_rgba(*col, a * v.a)
            c.mask_surface(s, -s.get_width() / 2, -s.get_height() / 2)
            c.restore()
