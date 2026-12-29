"""The picture "sound": what is heard at this moment, made visible. The voice, and in the finished film also the music (heard.py)"""
import math

import numpy as np

import balls
from heard import BANDS
from pictures import Picture
from stage import step

F = np.float32
MODES = [(1, 2), (1, 4), (2, 3), (2, 5), (3, 4), (1, 6), (3, 6), (4, 5), (3, 8), (5, 6)]          # of a square plate, from low to high


class Sound(Picture):
    """The voice and the music of the film themselves, as a landscape, a mandala or sand on a plate"""
    about = ("what: ridges (each line is the spectrum of one moment, the last ones behind it: a voice, speech, a signal), flight (over a land made of the sound: music, a journey), "
             "mandala (rings run outwards with every word and note: resonance, community, meditation), plate (Chladni: sand on a plate that sounds: order that comes from vibration, physics of music). It moves with the real sound of the film")
    options = dict(what="ridges")
    WHATS = ["ridges", "flight", "mandala", "plate"]
    weather = None

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "ridges") not in cls.WHATS:
            out.append(f"sound: 'what' is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.own = [r.uniform(-1, 1) for _ in range(64)]

    def draw(self, v, t, u):
        getattr(self, "draw_" + self.what)(v, t, step(t, 0, 1.4), t + self.begins)

    def rows(self, s, n, apart):
        """The last n moments, `apart` s from each other, at fixed times, so that a line keeps its form while it moves away -> how far the first one is on its way, bands"""
        k = math.floor(s / apart)
        z = self.heard.bands((k - np.arange(n)) * apart)
        z = np.apply_along_axis(lambda x: np.convolve(np.pad(x, 2, mode="edge"), (.1, .23, .34, .23, .1), "valid"), 1, z)
        return s / apart - k, z

    def draw_ridges(self, v, t, a, s):
        n = 30
        go, z = self.rows(s, n, .16)
        x = np.linspace(-150, 150, 2 * BANDS - 1)
        hill = np.exp(-(np.linspace(-1, 1, len(x)) / .62) ** 4)
        for k in range(n - 1, -1, -1):
            q = k + go
            y = 118 - 7.4 * q
            line = np.interp(np.linspace(0, BANDS - 1, len(x)), np.arange(BANDS), z[k])
            up = 64 * line ** 1.5 * hill * step(q, -.2, 1.2)
            old = q / n
            light = a * step(q, 0, .8) * (1 - step(old, .72, 1))
            p = list(zip(x, y - up))
            v.path([(-150, y + 6)] + p + [(150, y + 6)], 0, "main", 1.0, fill="background", fill_a=light)
            v.path(p, 1.25, v.pal.mix(v.pal.mix("accent", "light", step(old, 0, .22)), "main", step(old, .15, .8)), light)

    def draw_flight(self, v, t, a, s):
        n = 44
        go, z = self.rows(s, n, .13)
        both = np.concatenate([z[:, ::-1], z], 1)            # the low tones run along the middle, like a valley with a river of light
        x = np.linspace(-1, 1, both.shape[1])
        away = .46 + .062 * (np.arange(n) + go)
        lines = []
        for k in range(n):
            p = 1 / away[k]
            height = both[k] ** 1.4 * (.25 + .75 * np.abs(x) ** .6)
            lines.append(np.stack([x * 185 * p, -78 + 100 * p - 88 * p * height], -1))
        for k in range(n - 1, 0, -1):                        # from far to near, so that a hill covers what is behind it
            on = np.abs(lines[k - 1][:, 0]) < 182           # (what is wider than the picture is not drawn)
            if on.sum() < 4:
                continue
            p, q = lines[k][on], lines[k - 1][on]
            light = a * (1 - step(k + go, n * .5, n - 1)) * step(k + go, 1.0, 5.0)
            v.path(list(map(tuple, p)) + list(map(tuple, q[::-1])), 0, "main", 1.0, closed=True, fill="background", fill_a=light)
            loud = both[k][on]
            v.path(list(map(tuple, p)), .9, "main", .85 * light)
            on = loud > .45
            for part in np.split(np.arange(len(loud)), np.flatnonzero(np.diff(on.astype(int))) + 1):
                if on[part[0]] and len(part) > 1:
                    v.path(list(map(tuple, p[part])), 1.5, v.pal.mix("light", "accent", step(float(loud[part].max()), .55, .95)), light)

    def raster(self, v, light, a):
        per = balls.fine(v)
        if not per:
            return
        w, h = round(2 * balls.WIDE * per), round(2 * balls.HIGH * per)
        x, y = np.meshgrid(((np.arange(w) + .5) / w * 2 - 1).astype(F) * balls.WIDE, ((np.arange(h) + .5) / h * 2 - 1).astype(F) * balls.HIGH)
        balls.lay(v, *light(x, y, per), a)

    def draw_mandala(self, v, t, a, s):
        pal = v.pal

        def light(x, y, per):
            r, g = np.hypot(x, y) / 146, np.arctan2(y, x)
            back = np.linspace(0, 1.5, 46)                   # the edge is what was heard 1.5 s ago
            z = self.heard.bands(s - back)
            parts = 8
            f = np.abs(((g / (2 * math.pi) * parts + .03 * s + .35 * r) % 1) * 2 - 1)            # mirrored in each of the parts
            i, j = np.clip(r, 0, .9999) * (len(back) - 1.001), f * (BANDS - 1.001)
            i0, j0 = i.astype(int), j.astype(int)
            p, q = i - i0, j - j0
            e = (z[i0, j0] * (1 - q) + z[i0, j0 + 1] * q) * (1 - p) + (z[i0 + 1, j0] * (1 - q) + z[i0 + 1, j0 + 1] * q) * p
            ring = .5 + .5 * np.cos(2 * math.pi * (r * 15 - s * 10 / 1.0 * 1.0))                 # a wave that goes out as fast as the sound's past
            whole = self.heard.loud(s - back)
            b = np.clip(e ** 1.1 * (.70 + .30 * ring) + .26 * (whole[i0] * (1 - p) + whole[i0 + 1] * p) * ring, 0, 1)
            colors = np.array([pal.color(c) if isinstance(c, str) else c for c in (pal.mix("main", "background", .5), "main", "light", "accent", pal.mix("accent", "text", .5))], F)
            k = np.clip(b * .98, 0, .9999) * 4
            k0 = k.astype(int)
            c = colors[k0] * (1 - (k - k0))[..., None] + colors[k0 + 1] * (k - k0)[..., None]
            line = np.exp(-(np.minimum(f, 1 - f) * r * 46 / parts * 3) ** 2) * .10
            c = c * (1 - line)[..., None] + np.array(pal.color("light"), F) * line[..., None]
            edge = np.clip((1 - r) / .05, 0, 1) * np.clip((r - .045) / .02, 0, 1)
            return c, np.clip(b * 2.1 + line, 0, 1) * edge
        self.raster(v, light, a)
        loud = float(self.heard.loud(s))
        v.dot(0, 0, 4 + 5 * loud, v.pal.mix("light", "accent", loud), a)

    def draw_plate(self, v, t, a, s):
        pal = v.pal
        past = s - np.linspace(0, 1.8, 28)
        z = (self.heard.bands(past) * np.exp(-np.linspace(0, 1.8, 28) / .6)[:, None]).mean(0)      # the sand is slow
        parts = np.array_split(np.arange(BANDS), len(MODES))
        w = np.array([(z[p] ** 3).mean() ** (1 / 3) for p in parts])
        w = (w + 1e-3) ** 6 / ((w + 1e-3) ** 6).sum()               # the strongest mode wins
        shake = float(self.heard.loud(s))

        def light(x, y, per):
            size = 132.0
            p, q = x / size, y / size
            f = 0
            for (m, n), k in zip(MODES, w):
                b = math.pi / 2
                f = f + k * (np.cos(m * b * (p + 1)) * np.cos(n * b * (q + 1)) - np.cos(n * b * (p + 1)) * np.cos(m * b * (q + 1)))
            i, j = np.floor(x * per).astype(int), np.floor(y * per).astype(int)
            grain = (((i * 73856093) ^ (j * 19349663)) % 1009) / 1009                            # each grain of sand has its place
            sand = np.exp(-(f / (.10 + .10 * shake)) ** 2) * (.55 + .75 * grain)
            inside = np.clip((1 - np.maximum(np.abs(p), np.abs(q))) * size * per, 0, 1)
            metal = np.array(pal.mix("background", "main", .30), F) * (1 + .5 * np.clip(np.abs(f), 0, 1))[..., None]
            k = np.clip(sand, 0, 1)[..., None]
            c = metal * (1 - k) + np.array(pal.mix("light", "accent", .25 + .5 * shake), F) * k
            return c, inside
        self.raster(v, light, a)


def test():
    import colors
    import stage
    import cairo
    from rng import Rng
    pal = stage.Palette(colors.scheme("alasin"))
    for what in Sound.WHATS:
        seen = []
        for t in (4.0, 4.0, 4.2):
            c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 320, 180))
            c.scale(.5, .5)
            Sound(dict(what=what), Rng(1)).draw(stage.View(c, pal, 320, 180, 0, 0, 1, 1), t, .4)
            seen.append(np.frombuffer(c.get_target().get_data(), np.uint8).astype(int))
        assert (seen[0] == seen[1]).all() and np.abs(seen[0] - seen[2]).mean() > .15, what
    print("sounds all right")
