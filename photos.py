"""Photographs in a film: the camera moves slowly over them, and a little into them, because near things pass in front of far ones.

  python3 photos.py films/NAME --find "leaf veins" [--count 3]      brings free pictures (public domain or CC0 only) into films/NAME/photos, for their structure;
                                      where they are from is written to SOURCES.json there. The words are sent to openverse.org
  python3 photos.py films/NAME        prepares the photographs of a film (once): their depth goes to films/NAME/photos/NAME.depth.png

The photographs are files in films/NAME/photos. They never leave this computer, and nothing in them is invented or changed: only the point of view moves, by a few percent.
Depth: Depth Anything V2 Small (Apache 2.0) with onnxruntime; its file is downloaded once to ~/.cache/avara. Without either, the camera moves only over the surface.
"""
import functools
import math
import os
import re
import sys
import zlib

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it brings the others in their order)
from forms import many
from rng import Rng
from stage import pink, step, window
from world import Tour

MODEL = os.path.expanduser("~/.cache/avara/depth-anything-v2-small.onnx")
WHERE = "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx"
STYLES = ["photo", "areas", "contours", "engraving", "grains"]
MOVES = ["in", "out", "left", "right", "up", "down"]
LARGEST = 2400                       # pixels of the longer side: enough for a close look in a film of 1080 lines


@functools.lru_cache(6)
def picture(path):
    """(the photograph, its nearness 0 .. 1), upright"""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.thumbnail((LARGEST, LARGEST), Image.LANCZOS)
    x = np.asarray(im).astype(np.float32) / 255
    deep = path + ".depth.png"
    if not os.path.exists(deep):
        return x, None
    return x, np.asarray(Image.open(deep).convert("L")).astype(np.float32) / 255


def look(image, x, y):
    """The image at places in pixels, smoothly between them; its edge goes on outside"""
    h, w = image.shape[:2]
    x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001)
    i, j = x.astype(np.int32), y.astype(np.int32)
    f, g = (x - i).astype(np.float32), (y - j).astype(np.float32)
    if image.ndim == 3:
        f, g = f[..., None], g[..., None]
    k = j * w + i
    flat = image.reshape(h * w, *image.shape[2:])
    return (flat[k] * (1 - f) + flat[k + 1] * f) * (1 - g) + (flat[k + w] * (1 - f) + flat[k + w + 1] * f) * g


@functools.lru_cache(6)
def structure(path):
    """What an abstraction needs of a photograph: (its light, evened out, 0 .. 1; how much warmer a place is than the whole, 0 .. 1; its light in large forms)"""
    from scipy.ndimage import gaussian_filter
    x, _ = picture(path)
    size = max(x.shape[:2])
    y = x @ np.array([.30, .59, .11], np.float32)
    y = gaussian_filter(y, size / 520)
    q = np.quantile(y[::4, ::4], np.linspace(0, 1, 33))              # halfway to equal parts of all tones: structure also in the dark
    even = np.interp(y, q + np.arange(33) * 1e-6, np.linspace(0, 1, 33)).astype(np.float32)
    lo, hi = np.quantile(y[::4, ::4], (.01, .99))
    y = .5 * even + .5 * np.clip((y - lo) / max(1e-6, hi - lo), 0, 1)
    warm = gaussian_filter(x[..., 0] - x[..., 2], size / 200)
    m, s = float(np.median(warm)), float(warm.std())
    return np.stack([y, np.clip((warm - m - s) / max(.10, 2 * s), 0, 1), gaussian_filter(y, size / 170)], -1).astype(np.float32)


@functools.lru_cache(12)
def on_paper(path):
    """Is it a drawing on light paper? Then on a dark film its lines shine, not the paper"""
    x, _ = picture(path)
    y = x.mean(2)
    b = max(2, min(y.shape) // 30)
    edge = np.concatenate([y[:b].ravel(), y[-b:].ravel(), y[:, :b].ravel(), y[:, -b:].ravel()])
    return bool(np.median(edge) > .70 and np.median(y) > .55)


def ramp(pal):
    """The film's own colors from dark to light, 5 of them"""
    some = [np.array(pal.color(c), np.float32) for c in ("background", pal.mix("background", "main", .48), "main", "light", "text")]
    return np.array(sorted(some, key=lambda c: float(c @ [.30, .59, .11])), np.float32)


class Photo(Tour):
    """Photographs as places: the camera moves slowly over each one and a little into its depth; it gathers out of grains of its own colors, and the far parts give way to the next one first"""
    about = ("real people, places and moments of which there are photographs; history, memory. ONLY with files that the user has given, by their exact names. files: 1 to 6; names: what is said when each appears (or empty); "
             "moves: in, out, left, right, up or down for each (or empty); at: the point that matters in each, x and y from 0 to 1 (or empty); credit: whose photographs they are; "
             "style: photo, or an abstraction in the colors of the film that takes only the structure: areas, contours (height lines of its light), engraving, grains (a cloud with depth)")
    options = dict(files=["photo.jpg"], names=[], moves=[], at=[], credit="", depth=1.0, style="photo")
    seconds, title, said, weather = 16.0, "", "names", None
    ride = 2.4
    W, H = 178.0, 126.0              # half of its width and height

    @classmethod
    def wrong(cls, given):
        given = dict(given)
        out, n = [], len(given.get("files", cls.options["files"])) if isinstance(given.get("files", []), list) else 0
        for k, kind, m in (("files", str, n), ("names", str, n), ("moves", str, n), ("at", (int, float), 2 * n)):
            x = given.pop(k, cls.options[k])
            if not isinstance(x, list) or any(not isinstance(q, kind) or isinstance(q, bool) for q in x) or (x and len(x) != m) or k == "files" and not 1 <= len(x) <= 6:
                out.append(f"photo: '{k}' is " + ("a list of 1 to 6 names of files" if k == "files" else f"empty or a list of {'two numbers' if k == 'at' else 'one text'} for each photograph"))
            elif k == "files" and any(not re.fullmatch(r"[^/\\]+\.(jpe?g|png|webp|tiff?)", q, re.I) for q in x):
                out.append("photo: 'files' are names of pictures in the folder photos of the film, without a path")
            elif k == "moves" and any(q not in MOVES for q in x):
                out.append(f"photo: 'moves' are {', '.join(MOVES)}")
            elif k == "at" and any(not 0 <= q <= 1 for q in x):
                out.append("photo: 'at' has numbers from 0 to 1")
        if given.get("style", "photo") not in STYLES:
            out.append(f"photo: 'style' is one of {', '.join(STYLES)}")
        return out + super().wrong(given)

    def path(self, k):
        path = os.path.join(self.folder, "photos", self.files[k])
        if not os.path.exists(path):
            raise SystemExit(f"The photograph is not there: {path}")
        return path

    def prepare(self):
        self.ready = True
        r = Rng(zlib.crc32(f"{self.title}|{'|'.join(self.files)}".encode()))
        self.plan = []
        for k in range(len(self.files)):
            move = self.moves[k] if self.moves else MOVES[r.below(4)]
            at = self.at[2 * k:2 * k + 2] if self.at else [.5, .5]
            self.plan.append((move, at, 1 if r.below(2) else -1))
        self.grain = many(r, 1500, 4)
        self.seed = r.uniform(0, 9)

    def frame(self, k, u, t):
        """(middle x, y, half width) in the photograph, in pixels; what is seen always lies inside it"""
        x, _ = picture(self.path(k))
        h, w = x.shape[:2]
        move, at, _ = self.plan[k]
        whole = min(w / 2, h / 2 * self.W / self.H)               # the largest view of this shape
        tight = whole / 1.42
        f = u * u * (3 - 2 * u) * .5 + u * .5                    # slow at both ends, never quite still
        ax, ay = at[0] * w, at[1] * h
        if move in ("in", "out"):
            q = f if move == "in" else 1 - f
            half = math.exp(math.log(whole * .985) + (math.log(tight) - math.log(whole * .985)) * q)
            cx, cy = w / 2 + (ax - w / 2) * q, h / 2 + (ay - h / 2) * q
        else:
            half = whole / 1.2
            cx, cy = ax, ay
            room = max(.10 * half, (w / 2 - half) if move in ("left", "right") else (h / 2 - half * self.H / self.W))
            d = (2 * f - 1) * room
            if move in ("left", "right"):
                cx = w / 2 + (d if move == "right" else -d)
            else:
                cy = h / 2 + (d if move == "down" else -d)
        spare = .985
        return min(max(cx, half / spare), w - half / spare), min(max(cy, half * self.H / self.W / spare), h - half * self.H / self.W / spare), half

    def view(self, k, u, t, px, py, pal=None):
        """The photograph from the moving point of view, at places px, py (-1 .. 1), and how near each is"""
        x, near = picture(self.path(k))
        cx, cy, half = self.frame(k, u, t)
        sx, sy = cx + px * half, cy + py * half * self.H / self.W
        if near is None or not self.depth:
            n = np.full(px.shape, .5, np.float32)
            return self.color(k, x, sx, sy, n, t, px, py, half, pal), n
        way = self.plan[k][2]
        a = .030 * self.depth * half * 2
        dx, dy = a * way * (u - .5) * 1.3 + .10 * a * math.sin(.5 * t), .30 * a * math.sin(.37 * t + self.seed)
        push = .035 * self.depth * (u - .5)                      # into it: near things grow faster
        n = self.nearness(near, x, sx, sy)
        for _ in range(3):                                       # which point of the photograph is seen here
            m = n - .45
            qx, qy = sx + m * (dx - push * (sx - cx) * 2), sy + m * (dy - push * (sy - cy) * 2)
            n = self.nearness(near, x, qx, qy)
        return self.color(k, x, qx, qy, n, t, px, py, half, pal), n

    def color(self, k, x, qx, qy, near, t, px, py, half, pal):
        """The photograph itself, or what the style makes of its structure in the colors of the film"""
        if self.style in ("photo", "grains") or pal is None or px.ndim < 2 or min(px.shape) < 3:
            return look(x, qx, qy)
        q = look(structure(self.path(k)), qx, qy)
        y, warm = q[..., 0], q[..., 1:2]
        if self.style == "contours":
            y = q[..., 2]
        if pal.dark and on_paper(self.path(k)):
            y = 1 - y
        tones, accent = ramp(pal), np.array(pal.color("accent"), np.float32)
        paper, ink = np.array(pal.color("background"), np.float32), y if pal.dark else 1 - y           # on paper the dark is drawn, on the night the light
        def tone(z):
            z = np.clip(z, 0, 1) * 3.999
            i = z.astype(np.int32)
            return tones[i] + (tones[i + 1] - tones[i]) * (z - i)[..., None]
        if self.style == "areas":                                # five flat areas with a soft shore, that breathe a little
            z = (y + .02 * math.sin(.6 * t)) * 5
            i, f = np.floor(z), z % 1
            col = tone((i + np.clip((f - .5) * 9 + .5, 0, 1)) / 5)
            return col + (accent - col) * warm * .75
        gy, gx = np.gradient(y)
        if self.style == "contours":                             # lines of equal light, as on a map; they climb slowly
            n = 11.0
            z = y * n - .22 * t
            d = np.abs(z - np.round(z)) / (np.hypot(gx, gy) * n + 1e-3)
            strong = np.round(z) % 4 == np.round(-.22 * t) % 4
            line = np.clip((1.15 if px.shape[1] < 500 else 1.7) * np.where(strong, 1.5, .8) - d, 0, 1) * np.clip(np.hypot(gx, gy) * px.shape[1] * .9 - .25, 0, 1)
            col = tone(.35 + .65 * ink if pal.dark else .75 * y)
            col = col + (accent - col) * np.maximum(warm, .8 * strong[..., None] * (near[..., None] > .62))
            back = paper + (tone(y) - paper) * .13
            return back + (col - back) * line[..., None]
        # engraving: the lines follow the depth, and are thicker where there is more ink
        lines = 74.0
        z = (py * self.H / self.W + .30 * (near - .5) + .06 * (y - .5)) * lines * .5 + .10 * t
        z = z + .10 * np.sin(px * 9 + .4 * t)
        per = lines * .5 * 2 / px.shape[1] * (1 + .3 * np.abs(np.gradient(near, axis=0)) * px.shape[0])          # how much of a line one pixel is
        d = np.abs(z - np.round(z))
        line = np.clip((.06 + .40 * ink ** 1.15 - d) / np.maximum(per, .02) + .5, 0, 1) * np.clip(ink * 9 - .25, 0, 1)
        col = tone(.45 + .5 * ink if pal.dark else .55 * y)
        col = col + (accent - col) * warm * .85
        return paper + (col - paper) * line[..., None]

    def grains(self, v, t, i, j, f, part, come):
        """The structure as a cloud of grains in space; it turns a little, and the grains of one photograph become those of the next"""
        def cloud(k):
            x, near = picture(self.path(k))
            q = structure(self.path(k))
            h, w = q.shape[:2]
            q = np.concatenate([1 - q[..., :1], q[..., 1:]], 2) if v.pal.dark and on_paper(self.path(k)) else q
            light = q[::max(1, h // 260), ::max(1, w // 260), 0]
            ink = (light if v.pal.dark else 1 - light) ** 1.7 + .015
            half = min(w / 2, h / 2 * self.W / self.H)
            c = np.cumsum(ink.ravel())
            r = Rng(4321 + k)
            n = 9500
            at = np.searchsorted(c, (np.arange(n) + many(r, n)) / n * c[-1]).clip(0, len(c) - 1)          # evenly by the amount of ink
            a, b = at // light.shape[1], at % light.shape[1]
            jitter = many(r, n, 2)
            sx, sy = (b + jitter[:, 0]) * w / light.shape[1], (a + jitter[:, 1]) * h / light.shape[0]
            z = self.nearness(near, x, sx, sy) if near is not None else np.full(n, .5)
            p = np.column_stack([(sx - w / 2) / half, (sy - h / 2) / half, z - .5])
            order = np.lexsort((p[:, 1], np.round(p[:, 0] * 9)))          # neighbours stay neighbours on the way to the next one
            s = look(q, sx, sy)
            return p[order], s[order, 0], s[order, 1]
        if not hasattr(self, "clouds"):
            self.clouds = [cloud(k) for k in range(len(self.files))]
        p, y, warm = self.clouds[i]
        if f > 0 and i != j:
            p2, y2, w2 = self.clouds[j]
            g = np.clip(f * 1.5 - .5 * ((np.arange(len(p)) * .618) % 1), 0, 1)
            g = g * g * (3 - 2 * g)
            wave = np.sin(math.pi * g)[:, None]
            p = p + (p2 - p) * g[:, None] + wave * np.column_stack([np.sin(7 * p[:, 1] + 3), np.cos(6 * p[:, 0]), 0 * g]) * .12
            y, warm = y + (y2 - y) * g, warm + (w2 - warm) * g
        g = (1 - (1 - np.clip(t / 2.6 * 1.4 - .4 * ((np.arange(len(p)) * .618) % 1), 0, 1)) ** 3)[:, None]
        a = np.arange(len(p)) * 2.39996
        p = p * g + (1 - g) * np.column_stack([np.cos(a), np.sin(a), 0 * a]) * (.4 + .9 * ((np.arange(len(p)) * .618) % 1))[:, None]
        b, e = .42 * math.sin(.27 * t + self.seed) * self.depth, .16 * math.sin(.19 * t) * self.depth
        x = p[:, 0] * math.cos(b) + p[:, 2] * math.sin(b) * 1.1
        z = p[:, 2] * math.cos(b) - p[:, 0] * math.sin(b)
        h = p[:, 1] + z * math.sin(e)
        k = 1 / (1 - .24 * z)
        xy = np.column_stack([x * k, h * k]) * self.W * .97
        keep = (np.abs(xy[:, 0]) < self.W + 6) & (np.abs(xy[:, 1]) < self.H + 6)
        tones = ramp(v.pal)
        level = np.clip((np.clip(y, 0, 1) * 3 + (1.6 if v.pal.dark else 0)), 0, 4).round().astype(int)
        size = np.digitize((y if v.pal.dark else 1 - y) * (.75 + .5 * (z + .5)), [.35, .7])
        for m in range(5):
            for s in range(3):
                for hot in (False, True):
                    on = keep & (level == m) & (size == s) & ((warm > .45) == hot)
                    if on.any():
                        v.dots(xy[on].tolist(), (.50, .74, 1.05)[s], "accent" if hot else tuple(tones[m]), .92)

    @staticmethod
    def nearness(near, x, sx, sy):
        return look(near, sx * near.shape[1] / x.shape[1], sy * near.shape[0] / x.shape[0])

    def draw(self, v, t, u):
        if not hasattr(self, "ready"):
            self.prepare()
        n = len(self.files)
        stops = [0.0] + self.stops(n) + [self.seconds + 2]
        i, j, f = self.ridden(t, n)
        part = lambda k: min(1.0, max(0.0, (t - stops[k]) / max(1, stops[k + 1] + self.ride - stops[k])))
        if f >= 1:
            i, f = j, 0.0
        c = v.c
        scale = c.user_to_device_distance(1, 0)[0]
        ox, oy = v.p(0, 0)
        w2, h2 = self.W * v.z, self.H * v.z
        clip = c.clip_extents()
        x0, y0, x1, y1 = max(clip[0], ox - w2), max(clip[1], oy - h2), min(clip[2], ox + w2), min(clip[3], oy + h2)
        come = step(t, .9, 2.8)
        if self.style == "grains":
            self.grains(v, t, i, j, f, part, come)
        elif x1 > x0 and y1 > y0 and v.a > .01 and w2 * scale > 1:
            pixel = max(1 / scale, (x1 - x0) / 1200)
            w, h = max(1, math.ceil((x1 - x0) / pixel)), max(1, math.ceil((y1 - y0) / pixel))
            px, py = np.meshgrid(((x0 + (np.arange(w) + .5) * pixel - ox) / w2).astype(np.float32), ((y0 + (np.arange(h) + .5) * pixel - oy) / h2).astype(np.float32))
            col, near = self.view(i, part(i), t, px, py, v.pal)
            if f > 0 and j != i:                                 # what is far gives way first
                other, near2 = self.view(j, part(j), t, px, py, v.pal)
                a = np.clip((f * 1.6 - .6 * near) / 1.0, 0, 1)
                a = (a * a * (3 - 2 * a))[..., None]
                col = col * (1 - a) + other * a
            edge = np.clip((1 - np.abs(px)) / .035, 0, 1) * np.clip((1 - np.abs(py)) / .05, 0, 1)
            if come < 1:                                         # it comes out of the grains, the near things first
                edge = edge * np.clip(come * 1.8 - .8 * (1 - near), 0, 1)
            out = np.zeros((h, cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)), np.uint8)
            some = np.concatenate([col[..., ::-1] * edge[..., None], edge[..., None]], 2)
            out[:, :4 * w] = (np.clip(some, 0, 1) * 255).astype(np.uint8).reshape(h, -1)
            c.save()
            c.translate(x0, y0)
            c.scale(pixel, pixel)
            c.set_source_surface(cairo.ImageSurface.create_for_data(out, cairo.FORMAT_ARGB32, w, h), 0, 0)
            c.paint_with_alpha(v.a)
            c.restore()
        if t < 3.2 and self.style != "grains":                                              # the grains, in the colors of the photograph
            g = np.clip((t + .6) / 2.0 - .35 * self.grain[:, 2], 0, 1)
            g = (1 - (1 - g) ** 3)[:, None]
            goal = (self.grain[:, :2] * 2 - 1).astype(np.float32)
            col, _ = self.view(0, part(0), t, goal[:, 0], goal[:, 1])
            if self.style != "photo":
                col = ramp(v.pal)[np.clip((col @ np.array([.30, .59, .11]) * 3 + (1.5 if v.pal.dark else 0)), 0, 4).round().astype(int)]
            a = 6.283 * self.grain[:, 3]
            from_ = np.column_stack([np.cos(a), np.sin(a)]) * (.25 + .9 * self.grain[:, 2:3])
            p = (from_ + (goal - from_) * g) * [self.W * .97, self.H * .96]
            left = 1 - step(t, 1.9, 3.2)
            key = (col * 3.99).astype(int) @ [16, 4, 1]
            for q in np.unique(key):
                on = key == q
                v.dots(p[on].tolist(), 1.7, tuple(np.clip(col[on].mean(0) * 1.25 + .05, 0, 1)), .9 * left)
        # lights for the music: glints on the brightest places of what is near the middle, and one that goes around the edge
        glints = self.glints(i)
        cx, cy, half = self.frame(i, part(i), t)
        for k, (gx, gy) in enumerate(glints):
            x, y = (gx - cx) / half * self.W, (gy - cy) / half * self.W
            if abs(x) < self.W * .9 and abs(y) < self.H * .9:
                v.glow(x, y, 9, max(0, math.sin(.8 * t + 2.1 * k)) ** 3 * .5 * come * (1 - f), "light")
        around = lambda s: self.edge(.035 * s + self.seed)
        v.trail(around, t, .6 * come, .7, "accent", length=.9)
        for k in range(1, n):                                    # a light when the next one comes
            q = t - stops[k]
            if 0 < q < 2:
                v.spark(*self.edge(.035 * t + self.seed + .5), math.exp(-q / .5) * step(q, 0, .1), 1.3, "light")
        for k in {i, j}:
            if self.names and self.names[k]:
                a = step(t, 1.5, 2.5) * (1 if i == j else 1 - step(f, 0, .4) if k == i else step(f, .6, 1))
                v.words(-self.W + 6, self.H + 13, self.names[k], 10, "text", a * window(t, 0, 1, self.seconds - 1.5, self.seconds), most=230)
        if self.credit:
            v.words(self.W - 4, self.H + 13, self.credit, 7, "silver", step(t, 1, 2), align=1, most=120)

    def edge(self, f):
        a, b = self.W + 3, self.H + 3
        s = (f % 1) * 4 * (a + b)
        for x, y, dx, dy, long in ((-a, -b, 1, 0, 2 * a), (a, -b, 0, 1, 2 * b), (a, b, -1, 0, 2 * a), (-a, b, 0, -1, 2 * b)):
            if s <= long:
                return x + dx * s, y + dy * s
            s -= long
        return -a, -b

    @functools.lru_cache(8)
    def glints(self, k):
        x, _ = picture(self.path(k))
        h, w = x.shape[:2]
        n = 24
        light = x[:h // n * n, :w // n * n].sum(2).reshape(n, h // n, n, w // n).mean((1, 3))
        light = light - np.quantile(light, .6)
        y_, x_ = np.mgrid[0:n, 0:n]
        light *= np.exp(-((x_ - n / 2 + .5) ** 2 + (y_ - n / 2 + .5) ** 2) / (.18 * n * n))
        out = []
        for _ in range(4):
            a, b = np.unravel_index(int(light.argmax()), light.shape)
            out.append(((b + .5) * w / n, (a + .5) * h / n))
            light = np.where((y_ - a) ** 2 + (x_ - b) ** 2 < 26, -9, light)
        return out


def nearness_of(path):
    """Estimates how near each point is, 0 far .. 1 near, and lets the near things keep their edges"""
    import onnxruntime
    from scipy.ndimage import gaussian_filter, grey_dilation
    x, _ = picture(path)
    h, w = x.shape[:2]
    k = 518 / min(h, w)
    a, b = [max(14, round(q * k / 14) * 14) for q in (h, w)]
    from PIL import Image
    small = np.asarray(Image.fromarray((x * 255).astype(np.uint8)).resize((b, a), Image.BICUBIC)).astype(np.float32) / 255
    small = (small - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)
    o = onnxruntime.SessionOptions()
    o.intra_op_num_threads = 2
    d = onnxruntime.InferenceSession(MODEL, o, providers=["CPUExecutionProvider"]).run(None, {"pixel_values": small.transpose(2, 0, 1)[None]})[0][0]
    lo, hi = np.quantile(d, (.02, .98))
    d = np.clip((d - lo) / max(1e-6, hi - lo), 0, 1)
    d = gaussian_filter(grey_dilation(d, size=(7, 7)), 2.2)        # (the stretching falls on the background, not on faces)
    return Image.fromarray((d * 255).astype(np.uint8))


def bring(folder, words, count):
    """Free pictures for their structure: only those marked as public domain or CC0"""
    import json
    import time
    import urllib.parse
    import urllib.request
    from PIL import Image
    here = os.path.join(folder, "photos")
    os.makedirs(here, exist_ok=True)
    ask = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "narrated-film-maker"}), timeout=40).read()
    q = urllib.parse.urlencode(dict(q=words, license="cc0,pdm", page_size=20, mature="false"))
    found = json.loads(ask("https://api.openverse.org/v1/images/?" + q))["results"]
    listed = os.path.join(here, "SOURCES.json")
    told = json.load(open(listed)) if os.path.exists(listed) else {}
    done = 0
    for x in found:
        if done >= count:
            break
        if x["license"] not in ("cc0", "pdm") or min(x.get("width") or 0, x.get("height") or 0) < 700:
            continue
        name = re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-") + "-" + x["id"][:6] + ".jpg"
        path = os.path.join(here, name)
        try:
            open(path + ".part", "wb").write(ask(x["url"]))
            im = Image.open(path + ".part").convert("RGB")
        except Exception as e:                                   # (this one is not to be had: the next)
            print(f"{x['title']}: {e}")
            continue
        finally:
            if os.path.exists(path + ".part") and os.path.getsize(path + ".part") == 0:
                os.remove(path + ".part")
        im.thumbnail((LARGEST, LARGEST), Image.LANCZOS)
        im.save(path, quality=92)
        os.remove(path + ".part")
        told[name] = dict(title=x["title"], by=x.get("creator"), license=x["license"], page=x["foreign_landing_url"], source=x["source"])
        print(f"{name}: {x['title']} ({x['license']}), {x['foreign_landing_url']}", flush=True)
        done += 1
        time.sleep(1)
    json.dump(told, open(listed, "w"), ensure_ascii=False, indent=1)
    if not done:
        print(f"nothing free was found for '{words}'")


def main():
    import argparse
    import film  # noqa: F401
    import story as stories
    a = argparse.ArgumentParser()
    a.add_argument("folder")
    a.add_argument("--find")
    a.add_argument("--count", type=int, default=2)
    o = a.parse_args()
    folder = o.folder
    if o.find:
        return bring(folder, o.find, o.count)
    if not os.path.exists(os.path.join(folder, "story.json")):
        raise SystemExit(__doc__)
    film.load_more(folder)                                   # (the film's own pictures, or the story would be refused)
    for s in stories.read(os.path.join(folder, "story.json"))["scenes"]:
        if s["picture"] != "photo":
            continue
        p = pictures.PICTURES["photo"](s.get("with") or {}, Rng(1))
        p.folder = folder
        for k in range(len(p.files)):
            path = p.path(k)
            if os.path.exists(path + ".depth.png"):
                continue
            try:
                import onnxruntime  # noqa: F401
            except ImportError:
                print("onnxruntime is not installed: the photographs stay flat (pip install onnxruntime)")
                return
            if not os.path.exists(MODEL):
                import urllib.request
                print(f"the depth model is downloaded once, 99 MB, from {WHERE}", flush=True)
                os.makedirs(os.path.dirname(MODEL), exist_ok=True)
                urllib.request.urlretrieve(WHERE, MODEL + ".part")
                os.replace(MODEL + ".part", MODEL)
            nearness_of(path).save(path + ".depth.png")
            print(f"{p.files[k]}: depth is ready", flush=True)


def test():
    """With pictures made here: what is seen stays inside the photograph, near things move more than far ones, abstractions use only the colors of the film"""
    import tempfile
    from PIL import Image
    import stage
    assert Photo.wrong(dict(files=["../a.jpg"])) and Photo.wrong(dict(files=["a.jpg"], moves=["up", "in"])) and Photo.wrong(dict(files=["a.jpg"], at=[.5])) and not Photo.wrong(dict(files=["a.jpg"], at=[.5, 1]))
    with tempfile.TemporaryDirectory() as folder:
        os.mkdir(os.path.join(folder, "photos"))
        for name, (w, h) in dict(wide=(900, 300), tall=(300, 900)).items():
            y, x = np.mgrid[0:h, 0:w]
            im = np.stack([x * 255 / w, y * 255 / h, 128 + 0 * x], -1).astype(np.uint8)
            path = os.path.join(folder, "photos", name + ".png")
            Image.fromarray(im).save(path)
            Image.fromarray((255 * (np.hypot(x - w / 2, y - h / 2) < 90)).astype(np.uint8)).save(path + ".depth.png")
            for move in MOVES:
                p = Photo(dict(files=[name + ".png"], moves=[move], at=[.95, .02]), Rng(3))
                p.folder = folder
                p.prepare()
                for u in np.linspace(0, 1, 11):
                    cx, cy, half = p.frame(0, u, 0)
                    high = half * p.H / p.W
                    assert half <= cx <= w - half and high <= cy <= h - high, (name, move, u)
        col = [p.view(0, u, 0.0, np.zeros((1, 1), np.float32), np.full((1, 1), z, np.float32))[1][0, 0] for u in (0, 1) for z in (0, .97)]
        assert min(col) >= 0 and max(col) <= 1
        pal = stage.Palette(__import__("colors").scheme("0B0E15,3A63D2,FF9D3D"))
        px, py = np.meshgrid(np.linspace(-1, 1, 40, dtype=np.float32), np.linspace(-1, 1, 30, dtype=np.float32))
        for style in ("areas", "contours", "engraving"):
            p.style = style
            c = p.view(0, .4, 1.0, px, py, pal)[0]
            assert np.isfinite(c).all() and c[..., 1].max() < 1.02, style
    print("photos all right")


if __name__ == "__main__":
    test() if sys.argv[1:] == ["test"] else main()
