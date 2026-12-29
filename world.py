"""Pictures of the real world: the sky with its real stars, the Earth from space, maps of towns, flags. Where the data is from: data/README.md.

All are functions of the time alone, like every picture. A list of places, stars or flags is visited in its order, each when its name is spoken.
"""
import functools
import gzip
import io
import json
import math
import os
import re
import zipfile

import cairo
import numpy as np

import nightsky
from pictures import Picture
from stage import pink, step, window

HERE = os.path.dirname(os.path.abspath(__file__))
TAU = 2 * math.pi
RAD = math.pi / 180


def data(name):
    return os.path.join(HERE, "data", name)


def unit(lon, lat):
    lon, lat = np.asarray(lon) * RAD, np.asarray(lat) * RAD
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)


def between(a, b, f):
    """On the great circle from a to b"""
    w = math.acos(max(-1, min(1, float(a @ b))))
    if w < 1e-4 or w > math.pi - 1e-3:
        out = a + (b - a) * f + (1e-3 if w > 1 else 0)
    else:
        out = (math.sin((1 - f) * w) * a + math.sin(f * w) * b) / math.sin(w)
    return out / np.linalg.norm(out)


class Tour(Picture):
    """Something that goes from one place to the next, as they are named"""
    seconds, cues, title, folder = 16.0, None, "", ""
    ride = 2.6                       # s from one to the next

    def stops(self, k):
        """When the ride to stop 1, 2 ... begins"""
        out = []
        for j in range(1, k):
            cue = self.cues[j - 1] if self.cues and j - 1 < len(self.cues) else None
            at = self.seconds * j / k if cue is None else cue - .6 * self.ride
            out.append(max(at, out[-1] + self.ride * .8 if out else 1.5))
        return out

    def ridden(self, t, k):
        """(from, to, how far)"""
        j, f = 0, 0.0
        for n, at in enumerate(self.stops(k)):
            if t >= at:
                j, f = n, step(t, at, at + self.ride)
        return j, min(j + 1, k - 1), f


# ------------------------------------------------------------------ the sky
@functools.lru_cache(1)
def stars():
    z = np.load(data("stars.npz"))
    p = unit(z["ra"], z["dec"])
    ra, dec = z["ra"] * RAD, z["dec"] * RAD
    mas = RAD / 3.6e6
    east = np.stack([-np.sin(ra), np.cos(ra), 0 * ra], -1)
    north = np.stack([-np.sin(dec) * np.cos(ra), -np.sin(dec) * np.sin(ra), np.cos(dec)], -1)
    return dict(hip=z["hip"], place=p, moves=(z["pmra"][:, None] * east + z["pmde"][:, None] * north) * mas, mag=z["mag"] / 100, bv=z["bv"] / 100)


@functools.lru_cache(1)
def sky_names():
    j = json.load(open(data("sky.json"), encoding="utf-8"))
    row = {int(h): i for i, h in enumerate(stars()["hip"])}
    return j["constellations"], {row[int(h)]: n for h, n in j["stars"].items() if int(h) in row}


# the asterisms that people know, by Hipparcos numbers
DIPPER = [(67301, 65378), (65378, 62956), (62956, 59774), (59774, 58001), (58001, 53910), (53910, 54061), (54061, 59774)]
SPECIAL = {"north pole": (0, 90, 60), "south pole": (0, -90, 60), "milky way": (266.4, -29, 110), "pleiades": (56.8, 24.1, 5), "big dipper": (187, 56, 34), "plough": (187, 56, 34),
           "southern cross": (187, -60, 24), "everything": (90, 10, 200), "all": (90, 10, 200), "andromeda galaxy": (10.7, 41.3, 14), "centre of the galaxy": (266.4, -29, 40), "sagittarius a": (266.4, -29, 24)}


def where_in_the_sky(name):
    """(direction, field in degrees, constellation or None); None if there is no such name"""
    s = name.lower().strip()
    s = s[4:] if s.startswith("the ") else s
    if s in SPECIAL:
        a, d, f = SPECIAL[s]
        return unit(a, d), f, None
    cons, named = sky_names()
    for k, c in cons.items():
        if s in (k.lower(), c["name"].lower(), c["en"].lower()):
            q = np.concatenate([unit(*np.array(line, float).T) for line in c["lines"]])
            m = q.mean(0) / np.linalg.norm(q.mean(0))
            return m, max(16, 2.9 * math.degrees(math.acos(max(-1, float((q @ m).min()))))), k
    for i, n in named.items():
        if n.lower() == s:
            return stars()["place"][i], 30, None
    m = numbers(s, 360, 90)
    return (unit(*m), 40, None) if m else None


def star_color(bv, pal):
    """What a star of this color index looks like; on paper: ink of the film's colors"""
    if not pal.dark:
        return pal.mix("main", "text", .45) if bv < .5 else pal.mix("accent", "text", .3)
    return star_tone(bv)


def star_tone(bv):
    """The color of a star by its color index B - V: blue, white, yellow, orange"""
    x = np.interp(bv, [-.4, 0, .4, .6, .8, 1.2, 1.6, 2.2], range(8))
    table = [(.61, .71, 1), (.77, .84, 1), (.96, .97, 1), (1, .96, .90), (1, .92, .80), (1, .82, .62), (1, .73, .46), (1, .60, .30)]
    a, b = table[int(x)], table[min(7, int(x) + 1)]
    return tuple(p + (q - p) * (x - int(x)) for p, q in zip(a, b))


def draw_stars(v, look, up, field, years=0.0, t=0.0, radius=175.0, strength=1.0, hide=0.0, most=99, day=None):
    """The stars in a round window. look: where the middle is; field: its width in degrees. Smaller fields show fainter stars, down to all of them.
    day: days after J2000, for the planets of that day. Returns the function from directions to places in the picture"""
    s = stars()
    side = np.cross(look, up)
    side /= np.linalg.norm(side)
    up = np.cross(side, look)
    size = radius / (2 * math.tan(min(300, field) * RAD / 4))

    def at(q):
        d = 1 + q @ look
        return np.stack([2 * size * (q @ side) / np.maximum(d, .02), -2 * size * (q @ up) / np.maximum(d, .02)], -1), d
    # as many as the eye can hold: the limit follows the field
    limit = min(most, 6.3 + 5.2 * math.log10(max(.25, 60 / field)) - .4 * max(0, field - 90) / 90)
    n = int(np.searchsorted(s["mag"], limit))
    p = s["place"][:n]
    if years:
        p = p + s["moves"][:n] * years
        p = p / np.linalg.norm(p, axis=1, keepdims=True)
    xy, d = at(p)
    r = np.hypot(*xy.T)
    keep = (r < radius) & (r > hide) & (d > .02)
    xy, mag, bv, r = xy[keep], s["mag"][:n][keep], s["bv"][:n][keep], r[keep]
    big = np.round(np.log(.42 * 10 ** (.125 * np.maximum(0, limit - mag))) / .22).astype(int)            # in steps, to draw many at once
    tone = np.digitize(bv, [0, .25, .5, .75, 1.05, 1.4])
    edge = np.digitize(r / radius, [.82, .93])
    code = big * 100 + tone * 10 + edge
    for k in np.unique(code):
        on = code == k
        b, c, e = (int(k) // 100, int(k) // 10 % 10, int(k) % 10) if k >= 0 else (-((-int(k) + 99) // 100), int(k) % 100 // 10, int(k) % 10)
        a = strength * (1, .6, .25)[e] * min(1, .62 + .13 * b + .3)
        v.dots(xy[on].tolist(), min(5, math.exp(.22 * b)), star_color((-.15, .12, .37, .62, .9, 1.2, 1.6)[c], v.pal), a)
    for name, (q, mag) in (nightsky.planets(day) if day is not None else {}).items():
        (x, y), d = at(q)
        r = math.hypot(x, y)
        if d > .3 and hide < r < radius * .97:
            big = min(5, .42 * 10 ** (.125 * max(0, limit - mag)))
            tone = nightsky.TONES[name] if v.pal.dark else v.pal.mix("accent", "text", .3)
            nightsky.halo(v, x, y, 5 * big, tone, .7 * strength)
            v.dot(x, y, big, tone, .95 * strength)
    return at


class Sky(Tour):
    """The real sky: all the stars of the Hipparcos catalogue in their places and colors. The camera goes from constellation to constellation, and closer stars bring out fainter ones"""
    about = ("the night, astronomy, navigation, myths, orientation, being small, very long times (with 'years': the constellations dissolve, because the stars really move). look: names of constellations or stars, "
             "'big dipper', 'pleiades', 'milky way', 'north pole', 'all', or 'right ascension, declination' in degrees")
    options = dict(look=["Orion"], years=0, lines=True, names=True, closer=1.0)
    least = dict(look=(1, 6))
    said = "look"
    ride = 3.4

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        return out or [f"sky: there is no star or constellation '{n}'" for n in given.get("look", []) if where_in_the_sky(n) is None and n.strip().title() not in nightsky.TONES]

    def make(self, r):
        """A day from 2020 to 2049, for the planets; if it can be, one on which some are near the first place"""
        days = [r.uniform(nightsky.FIRST, nightsky.LAST) for _ in range(40)]
        self.day = days[0]
        if self.look[0].strip().title() not in nightsky.TONES:
            m, field, _ = where_in_the_sky(self.look[0])
            self.day = max(days, key=lambda d: sum(float(q @ m) > math.cos(.36 * min(field, 180) * RAD) for q, _ in nightsky.planets(d).values()))

    def where(self, n):
        """As where_in_the_sky, and the planets of the day too"""
        n = n.strip()
        return (nightsky.planets(self.day)[n.title()][0], 30, None) if n.title() in nightsky.TONES else where_in_the_sky(n)

    def draw(self, v, t, u):
        some = [self.where(n) for n in self.look]
        i, j, f = self.ridden(t, len(some))
        a, b = some[i], some[j]
        apart = math.degrees(math.acos(max(-1, min(1, float(a[0] @ b[0])))))
        look = between(a[0], b[0], f)
        field = math.exp(math.log(a[1]) + (math.log(b[1]) - math.log(a[1])) * f) / self.closer
        field = field + math.sin(math.pi * f) * max(0, min(150, apart * 1.15) - field) + field * .22 * (1 - step(t, 0, 5))
        field *= 1 - .08 * step(u, .1, 1)
        up = np.array([0, 0, 1.0]) if abs(look[2]) < .985 else np.array([math.cos(.02 * t), math.sin(.02 * t), 0.0])
        years = self.years * step(u, .25, .95)
        at = draw_stars(v, look, up, field, years, t, day=None if self.years else self.day)      # (where the planets were in another age is not known here)
        s, (cons, named) = stars(), sky_names()
        if self.lines:
            for c in {a[2], b[2]} - {None}:
                on = window(f, -.1, 0, .25, .5) if c == a[2] and a[2] != b[2] and j != i else step(f, .6, .95) if c == b[2] and a[2] != b[2] else 1.0
                on *= step(t, 1.0, 1.2)
                if not self.years:
                    self.figure(v, at, [[unit(*np.array(p, float)) for p in line] for line in cons[c]["lines"]], on, step(t, 1.0, 4.2) if i == 0 and f < .5 else 1.0)
                else:
                    self.figure(v, at, [[self.moved(unit(*np.array(p, float)), years) for p in line] for line in cons[c]["lines"]], on, step(t, 1.0, 4.2) if i == 0 and f < .5 else 1.0)
                if self.names and on > .02:
                    m = where_in_the_sky(c)[0]
                    x, y = at(m)[0]
                    v.words(x, min(150, y + 165 * where_in_the_sky(c)[1] / field * .42 + 12), cons[c]["en"] if cons[c]["en"] == cons[c]["name"] else f"{cons[c]['name']}, {cons[c]['en']}", 10, "silver", on * .9, align=.5, halo=True)
        for n in {i, j}:
            if self.look[n].lower() in ("big dipper", "plough", "the big dipper"):
                row = {int(h): k for k, h in enumerate(s["hip"][:3000])}
                p = s["place"] + 0
                self.figure(v, at, [[self.moved(p[row[q]], years) for q in pair] for pair in DIPPER], step(f, .5, 1) if n == j and i != j else 1 - step(f, 0, .5) if i != j else 1.0, 1.0)
        # the brightest ones here shine: these are played
        p = s["place"][:260] + s["moves"][:260] * years
        p = p / np.linalg.norm(p, axis=1, keepdims=True)
        xy, d = at(p)
        shown, wander = 0, [] if self.years else [at(q)[0] for q, _ in nightsky.planets(self.day).values()]
        for k in np.nonzero((np.hypot(*xy.T) < 150) & (d > .3))[0][:9]:
            x, y = xy[k].tolist()
            v.spark(x, y, (.5 + .35 * math.sin(.9 * t + 2.1 * k) + .12 * pink(t, k)) * step(t, .3 + .3 * shown, 1.5 + .3 * shown), 1.0 - .035 * shown, "light" if s["bv"][k] < .5 else "accent")
            if self.names and int(k) in named and shown < 4 and field < 75 and not any(-15 < q[0] - x < 60 and abs(q[1] - y) < 20 for q in wander):
                v.words(x + 7, y - 5, named[int(k)], 8, "silver", .8 * (1 - math.sin(math.pi * f)) * step(t, 1.5, 2.5), halo=True)
            shown += 1
        for name, (q, _) in ({} if self.years or not self.names else nightsky.planets(self.day)).items():
            (x, y), d = at(q)
            if d > .3 and math.hypot(x, y) < 160 and field < 110:
                v.words(x + 9, y - 6, name, 8, "silver", .9 * (1 - math.sin(math.pi * f)) * step(t, 1.5, 2.5), halo=True)
        if self.years:
            v.words(0, 164, f"in {round(years, -2):,.0f} years" if self.years > 0 else f"{-round(years, -2):,.0f} years ago", 10, "light", step(u, .22, .3), align=.5)

    def moved(self, q, years):
        """A corner of a figure goes with its star"""
        s = stars()
        n = 9000
        k = int(np.argmax(s["place"][:n] @ q - 2e-6 * s["mag"][:n]))
        if not years or s["place"][k] @ q < math.cos(.25 * RAD):
            return q
        p = s["place"][k] + s["moves"][k] * years
        return p / np.linalg.norm(p)

    def figure(self, v, at, lines, a, grown):
        if a <= .01:
            return
        pairs = [(line[k], line[k + 1]) for line in lines for k in range(len(line) - 1)]
        for k, (p, q) in enumerate(pairs):
            g = step(grown * len(pairs), k, k + 1)
            if g > 0:
                (x, y), (x2, y2) = at(p)[0], at(q)[0]
                if math.hypot(x, y) < 185 and math.hypot(x2, y2) < 185:
                    v.lines([((x, y), (x + (x2 - x) * g, y + (y2 - y) * g))], .8, "main", .6 * a)


# ------------------------------------------------------------------ the Earth
@functools.lru_cache(1)
def earth():
    from PIL import Image
    load = lambda f, mode: np.asarray(Image.open(data(f)).convert(mode)).astype(np.float32) / 255
    snow = load("earth_snow.png", "L")
    return load("earth_day.jpg", "RGB"), load("earth_lights.jpg", "L"), load("earth_clouds.jpg", "L"), snow.reshape(6, 720, 1440)


def numbers(text, most, most2):
    """'1.5, -20' -> (1.5, -20.0); None if these are not two numbers, or beyond what an angle can be"""
    m = re.fullmatch(r"(-?\d+(?:\.\d*)?)(?:\s*,\s*|\s+)(-?\d+(?:\.\d*)?)", text.strip())
    m = m and (float(m[1]), float(m[2]))
    return m if m and abs(m[0]) <= most and abs(m[1]) <= most2 else None


@functools.lru_cache(1)
def places():
    return json.load(open(data("places.json"), encoding="utf-8"))


def place(name):
    """(longitude, latitude) of a name, or of 'latitude, longitude' as people write it"""
    s = name.lower().strip()
    m = numbers(s, 90, 360)
    if m:
        return m[1], m[0]
    some = places()["names"]
    for k in (s, s[4:] if s.startswith("the ") else s):
        if k in some:
            return tuple(some[k])
    return None


def sample(image, x, y):
    """Smoothly between the pixels; x goes around"""
    h, w = image.shape[:2]
    x, y = x * w - .5, np.clip(y * h - .5, 0, h - 1.001)
    i, j = np.floor(x).astype(np.int32), y.astype(np.int32)
    f, g = (x - i).astype(np.float32), (y - j).astype(np.float32)
    if image.ndim == 3:
        f, g = f[:, None], g[:, None]
    i, i2 = i % w, (i + 1) % w
    return (image[j, i] * (1 - f) + image[j, i2] * f) * (1 - g) + (image[j + 1, i] * (1 - f) + image[j + 1, i2] * f) * g


class Earth(Tour):
    """The Earth from space, as satellites saw it: seas, forests, deserts, clouds, the snow of each month, and at night the lights of the towns; behind it the real stars"""
    about = ("nature, climate, seasons, travel, migration, the whole of mankind, distances, day and night. look: names of countries, towns, seas, deserts, mountains, or 'latitude, longitude'. "
             "months: [7] is July, [1, 7] goes from winter to summer. light: day, dusk or night")
    options = dict(look=["Atlantic"], months=[7], light="dusk", clouds=True, names=True, closer=1.0)
    least = dict(look=(1, 6), months=(1, 2))
    said = "look"
    ride = 3.6
    R = 118.0

    def make(self, r):
        self.year = 2020 + r.below(30)

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("light", "day") not in ("day", "dusk", "night"):
            out.append("earth: 'light' is day, dusk or night")
        return out or [f"earth: no place '{n}' is known; give 'latitude, longitude'" for n in given.get("look", []) if place(n) is None]

    def draw(self, v, t, u):
        some = [place(n) for n in self.look]
        i, j, f = self.ridden(t, len(some))
        e = between(unit(*some[i]), unit(*some[j]), f)
        lon, lat = math.degrees(math.atan2(e[1], e[0])) + 7 * (.5 - u) * (3 if len(some) == 1 else 1), math.degrees(math.asin(max(-1, min(1, e[2])))) * .9
        e = unit(lon, lat)
        month = self.months[0] + (self.months[-1] - self.months[0]) % 12 * step(u, .08, .92)      # always forwards: [12, 3] is one winter
        turn = {"day": -38 + 25 * u, "dusk": -30 - 75 * step(u, 0, 1), "night": -100 - 45 * u}[self.light]            # where the sun stands, seen from the middle of the picture
        sun = unit(lon + turn, -23.4 * math.cos(TAU * (month - .7) / 12))
        side = np.array([-math.sin(lon * RAD), math.cos(lon * RAD), 0.0])
        up = np.cross(e, side)
        R = self.R * self.closer * (1.10 - .10 * step(t, 0, 5)) * (1 - .06 * math.sin(math.pi * f))
        # the stars behind, for this month and hour: the sun's right ascension tells how the Earth is turned
        g = (month - 3.7) * 30 - (lon + turn)
        c, s = math.cos(g * RAD), math.sin(g * RAD)
        turned = lambda q: np.array([c * q[0] - s * q[1], s * q[0] + c * q[1], q[2]])
        draw_stars(v, turned(-e), turned(up), 95, t=t, radius=186, strength=.7, hide=R * 1.01, most=5.6, day=nightsky.day_of(self.year, 1) + 30.44 * (month - .5))
        self.globe(v, R, e, side, up, sun, month, t)

        def at(q):
            return R * (q @ side), -R * (q @ up), q @ e
        shown = 0
        for name, x, y, many in places()["cities"][:60]:                     # towns: a light when the evening comes to them; these are played
            q = unit(x, y)
            px, py, near = at(q)
            dark = step(-float(q @ sun), -.02, .16)
            if near > .25 and dark > 0 and shown < 14:
                shown += 1
                v.spark(px, py, dark * (.38 + .2 * math.sin(1.3 * t + x)) * step(near, .25, .5), .55 + .25 * min(1, many / 2e7))
        for n in {i, j}:
            a = 1.0 if i == j else (1 - step(f, 0, .3) if n == i else step(f, .7, 1))
            px, py, near = at(unit(*some[n]))
            if near > .2 and a > .01:
                a *= step(t, 1.2, 2.2)
                v.spark(px, py, .9 * a, 1.1)
                for k in range(2):
                    q = (t * .45 + k / 2) % 1
                    ring = [(px + 20 * q * math.cos(w), py + 20 * q * math.sin(w)) for w in np.linspace(0, TAU, 33)]
                    v.path(ring, .8, "accent", .6 * a * (1 - q), closed=True)
                if self.names and not re.search(r"\d", self.look[n]):
                    v.words(px + 9, py - 8, self.look[n], 10, "text" if v.pal.dark else "background", .95 * a, halo=v.pal.dark)

    def globe(self, v, R, e, side, up, sun, month, t):
        c = v.c
        scale = c.user_to_device_distance(1, 0)[0]
        ox, oy = v.p(0, 0)
        r, rim = R * v.z, 1.05
        clip = c.clip_extents()
        x0, y0, x1, y1 = max(clip[0], ox - rim * r), max(clip[1], oy - rim * r), min(clip[2], ox + rim * r), min(clip[3], oy + rim * r)
        if x1 <= x0 or y1 <= y0 or v.a < .01 or r * scale < .5:
            return
        px = max(1 / scale, (x1 - x0) / 1300)
        w, h = max(1, math.ceil((x1 - x0) / px)), max(1, math.ceil((y1 - y0) / px))
        x, y = np.meshgrid((x0 + (np.arange(w) + .5) * px - ox) / r, (oy - y0 - (np.arange(h) + .5) * px) / r)
        x, y = x.astype(np.float32), y.astype(np.float32)
        d2 = x * x + y * y
        out = np.zeros((h, w, 4), np.float32)
        on = d2 < 1
        a, b = x[on], y[on]
        z = np.sqrt(1 - a * a - b * b)
        q = a[:, None] * side.astype(np.float32) + b[:, None] * up.astype(np.float32) + z[:, None] * e.astype(np.float32)
        tx, ty = (np.arctan2(q[:, 1], q[:, 0]) / TAU + .5) % 1, .5 - np.arcsin(np.clip(q[:, 2], -1, 1)) / math.pi
        day, lights, clouds, snow = earth()
        col = sample(day, tx, ty)
        k = ((month - 1) / 2) % 6
        white = sample(snow[int(k)], tx, ty) * (1 - k % 1) + sample(snow[(int(k) + 1) % 6], tx, ty) * (k % 1)
        sea = (col.sum(1) < .20)[:, None]
        col = np.where(sea, np.array([.02, .075, .17], np.float32), col * 1.25 + .015)
        col += (np.array([.86, .90, .95], np.float32) - col) * (white * .9)[:, None]
        lit = q @ sun.astype(np.float32)
        shine = np.clip((q @ ((sun + e) / np.linalg.norm(sun + e)).astype(np.float32)), 0, 1) ** 60 * .5
        col = col + sea * shine[:, None] * np.array([1, .9, .7], np.float32)
        if self.clouds:
            cl = sample(clouds, (tx - t * 2.2e-4) % 1, ty) * .68
            col += (np.array([.93, .95, .98], np.float32) - col) * cl[:, None]
        sunny = np.clip(lit * 1.25 + .06, 0, 1) ** .75
        dusk = np.exp(-(lit / .10) ** 2)
        base = np.array(v.pal["background"], np.float32) if v.pal.dark else np.array([.03, .05, .10], np.float32)
        col = col * (sunny[:, None] + .035) + dusk[:, None] * np.array([.10, .035, .0], np.float32) + .5 * base * (1 - sunny)[:, None]
        town = sample(lights, tx, ty) * np.clip(-lit * 7 + .3, 0, 1) * (1 - .6 * (sample(clouds, tx, ty) if self.clouds else 0))
        col += town[:, None] * np.array(v.pal.mix("accent", (1, .85, .6), .5), np.float32) * 1.3
        air = np.array([.35, .60, 1.0], np.float32)
        col += air * ((1 - z) ** 3 * np.clip(lit + .25, 0, 1) * .75)[:, None]
        edge = np.clip((1 - np.sqrt(d2[on])) * r / px, 0, 1)
        out[on, :3], out[on, 3] = np.clip(col, 0, 1) * edge[:, None], edge
        off = ~on & (d2 < rim * rim)                                         # the air beyond the edge, where the sun shines
        a, b = x[off], y[off]
        n = np.sqrt(a * a + b * b)
        day_ = np.clip((a[:, None] * side + b[:, None] * up) @ sun / n + .25, 0, 1)
        g = np.exp(-(n - 1) / .014) * day_ * .8 * (1 - (n - 1) / (rim - 1))
        out[off, :3], out[off, 3] = air * g[:, None], g
        image = np.zeros((h, cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)), np.uint8)
        image[:, :4 * w] = (np.clip(out[..., [2, 1, 0, 3]], 0, 1) * 255).astype(np.uint8).reshape(h, -1)
        c.save()
        c.translate(x0, y0)
        c.scale(px, px)
        c.set_source_surface(cairo.ImageSurface.create_for_data(image, cairo.FORMAT_ARGB32, w, h), 0, 0)
        c.paint_with_alpha(v.a)
        c.restore()


# ------------------------------------------------------------------ maps
def map_file(folder, at, across):
    return os.path.join(folder, "maps", f"{at[0]:.4f}_{at[1]:.4f}_{across:.0f}.json.gz")


class Map(Picture):
    """The streets of a real town, drawn from OpenStreetMap: they grow from the middle outwards along the real roads, and lights travel on them"""
    about = ("a town, a neighbourhood, traffic, growth, networks, logistics, where something happened. place: the name of a town; at: [latitude, longitude] of the middle, if it is not the middle of the town; "
             "across: the width in metres, 800 to 12000. Never the home of a private person")
    options = dict(place="Helsinki", at=[0.0, 0.0], across=4000, name=True)
    least = dict(at=(2, 2))
    seconds, folder = 16.0, ""
    kinds = dict(motorway=2, trunk=2, primary=2, secondary=1, tertiary=1, rail=4)

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and not any(given.get("at", [0, 0])) and place(given.get("place", "Helsinki")) is None:
            out.append(f"map: the town '{given.get('place')}' is not known: give 'at': [latitude, longitude]")
        if not out and not 500 <= given.get("across", 4000) <= 12000:
            out.append("map: 'across' is 500 to 12000 m")
        return out

    def middle(self):
        return tuple(self.at) if any(self.at) else place(self.place)[::-1]

    def prepare(self):
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import dijkstra
        lat, lon = self.middle()
        path = map_file(self.folder, (lat, lon), self.across)
        if not os.path.exists(path):
            raise SystemExit(f"The map of {self.place} is not here yet: run python3 maps.py {self.folder or 'films/NAME'}")
        raw = json.load(gzip.open(path, "rt"))
        size = 2 * 165 / self.across
        k = math.cos(lat * RAD) * 111320
        flat = lambda g: [((q[1] - lon) * k * size, -(q[0] - lat) * 110950 * size) for q in g]
        self.water = [flat(g) for kind, g in raw["ways"] if kind in ("water", "park") and len(g) > 3 and g[0] == g[-1]]
        self.green = [kind == "park" for kind, g in raw["ways"] if kind in ("water", "park") and len(g) > 3 and g[0] == g[-1]]
        self.shore = [flat(g) for kind, g in raw["ways"] if kind in ("coastline", "river")]
        number, spots, edges = {}, [], []
        for kind, g in raw["ways"]:
            if kind in ("water", "park", "coastline", "river"):
                continue
            last = None
            for p, q in zip(g, flat(g)):
                key = (round(p[0], 6), round(p[1], 6))
                if key not in number:
                    number[key] = len(spots)
                    spots.append(q)
                n = number[key]
                if last is not None and last != n:
                    edges.append((last, n, self.kinds.get(kind, 0)))
                last = n
        if not edges:
            raise SystemExit(f"OpenStreetMap has no streets within {self.across} m of {lat}, {lon}")
        self.spots, e = np.array(spots), np.array(edges)
        long = np.hypot(*(self.spots[e[:, 0]] - self.spots[e[:, 1]]).T) + 1e-6
        road = e[:, 2] != 4
        cost = long * np.array([1.0, .8, .6, 1, 1.0])[e[:, 2]]
        n = len(spots)
        m = coo_matrix((cost[road], (e[road, 0], e[road, 1])), (n, n)).tocsr()
        used = np.unique(e[road, :2])
        first = used[np.argmin(np.hypot(*self.spots[used].T))]
        far, before = dijkstra(m, directed=False, indices=first, return_predecessors=True)
        air = np.hypot(*self.spots.T)
        far = np.where(np.isfinite(far), far, air * 1.3)
        near = air < 165
        self.most = float(np.quantile(far[used][near[used]], .97)) if near[used].any() else 165.0
        # the streets as ready paths, by kind and by how far they are from the middle
        self.steps = 60
        c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 4, 4))
        self.paths = {}
        bucket = np.minimum(self.steps - 1, (np.minimum(far[e[:, 0]], far[e[:, 1]]) / self.most * self.steps).astype(int))
        inside = (air[e[:, 0]] < 185) | (air[e[:, 1]] < 185)
        for key in {(int(k), int(b)) for k, b in zip(e[inside, 2], bucket[inside])}:
            c.new_path()
            for a, b in e[inside & (e[:, 2] == key[0]) & (bucket == key[1]), :2]:
                c.move_to(*self.spots[a])
                c.line_to(*self.spots[b])
            self.paths[key] = c.copy_path()
        # the ways of the lights: from far away to the middle, or from the middle outwards
        self.ways = []
        out = used[(air[used] > 95) & (air[used] < 160) & (before[used] >= 0)]
        for _ in range(60):
            if len(self.ways) >= 9 or not len(out):
                break
            way, i = [], int(out[self.r.below(len(out))])
            while i >= 0 and len(way) < 5000:
                way.append(i)
                i = int(before[i])
            p = self.spots[way]
            if len(way) > 5 and all(np.hypot(*(p[0] - q[0][0])) > 45 for q in self.ways):
                d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
                self.ways.append((p, d, self.r.below(2), self.r.uniform(0, 1), self.r.uniform(14, 26)))

    def draw(self, v, t, u):
        if not hasattr(self, "paths"):
            self.prepare()
        c = v.c
        c.save()
        c.new_path()
        ox, oy = v.p(0, 0)
        c.arc(ox, oy, 165 * v.z, 0, TAU)
        c.clip()
        seen = step(t, .2, 2.5)
        for g, green in zip(self.water, self.green):
            v.path(g, .4, "field" if green else "steel", .25 * seen, closed=True, fill=v.pal.mix("background", "accent" if green else "main", .10 if green else .30), fill_a=seen)
        for g in self.shore:
            v.path(g, 1.8, v.pal.mix("background", "main", .6), seen)
        reach = self.steps * min(1.0, step(t, .3, max(4, .5 * self.seconds)) * 1.02)
        for k, (width, color, a) in {0: (.55, "steel", .85), 1: (1.0, "main", .9), 2: (1.7, "light", .95), 4: (.7, "silver", .5)}.items():
            for part, light in ((0, a), (1, None)):
                c.save()
                c.translate(ox, oy)
                c.scale(v.z, v.z)
                some = [b for b in range(self.steps) if (k, b) in self.paths and (b < reach - 5 if part == 0 else reach - 5 <= b < reach)]
                if part == 0:
                    for b in some:
                        c.append_path(self.paths[k, b])
                    c.restore()
                    c.set_line_width(width * v.thick)
                    v.ink(color, a)
                    c.stroke()
                else:
                    for b in some:                          # what is just growing glows
                        c.append_path(self.paths[k, b])
                        c.set_line_width(width * 1.5 * v.thick / max(v.z, 1e-6))
                        v.ink(v.pal.mix("accent", color, (reach - b) / 5), a * min(1, reach - b))
                        c.stroke()
                    c.restore()
        c.restore()
        for n, (p, d, inwards, phase, speed) in enumerate(self.ways):
            def where(s, p=p, d=d):
                f = (phase + max(0, s) * speed / d[-1]) % 1
                f = f if inwards else 1 - f
                return float(np.interp(f * d[-1], d, p[:, 0])), float(np.interp(f * d[-1], d, p[:, 1]))
            f = (phase + t * speed / d[-1]) % 1
            a = step(reach / self.steps, .45, .9) * window(f, .02, .12, .88, .98)
            if a > .02:
                v.trail(where, t, .8 * a, .75, "accent" if n % 3 else "light", length=.5 if f * d[-1] / speed > .5 else .1, n=8)
        v.spark(0, 0, .8 * step(t, .1, .8), 1.2)
        if self.name:
            v.words(0, -172 + 12, self.place, 13, "text", step(t, 1, 2), align=.5, halo=True)
        v.words(0, 172, "© OpenStreetMap contributors", 7.5, "silver", 1.0, align=.5, halo=True)         # its license asks for this: it must stay


# ------------------------------------------------------------------ flags
@functools.lru_cache(1)
def flag_names():
    with zipfile.ZipFile(data("flags.zip")) as z:
        return json.loads(z.read("names.json"))


ALSO = {"usa": "US", "united states": "US", "america": "US", "uk": "GB", "britain": "GB", "great britain": "GB", "england": "GB-ENG", "scotland": "GB-SCT", "wales": "GB-WLS", "russia": "RU", "south korea": "KR",
        "north korea": "KP", "iran": "IR", "syria": "SY", "vietnam": "VN", "laos": "LA", "bolivia": "BO", "venezuela": "VE", "tanzania": "TZ", "moldova": "MD", "czechia": "CZ", "european union": "EU", "europe": "EU",
        "holland": "NL", "the netherlands": "NL", "turkey": "TR", "zürich": "CH-ZH", "geneve": "CH-GE", "genf": "CH-GE", "luzern": "CH-LU", "wallis": "CH-VS", "waadt": "CH-VD", "tessin": "CH-TI"}
# flags of places that are not member or observer states of the United Nations: in "all", not in "countries"
OTHERS = set("AI AQ AS AW AX BL BM BQ BV CC CK CW CX EH EU FK FO GF GG GI GL GP GS GU HK HM IM IO JE KY MF MO MP MQ MS NC NF NU PF PM PN PR RE SH SJ SX TC TF TK TW UM VG VI WF XK YT".split())
GROUPS = {"all": lambda k: not k.startswith("CH-") and "-" not in k, "countries": lambda k: "-" not in k and k not in OTHERS, "cantons": lambda k: k.startswith("CH-")}


def flags_of(name):
    s = name.lower().strip()
    some = flag_names()
    if s in GROUPS:
        return [k for k in some if GROUPS[s](k)]
    if s in ALSO:
        return [ALSO[s]]
    for k, n in some.items():
        if s in (k.lower(), n.lower(), k.lower().replace("ch-", "canton ")) or k.startswith("CH-") and s == "canton of " + n.lower():
            return [k]
    return []


@functools.lru_cache(400)
def flag_picture(code):
    with zipfile.ZipFile(data("flags.zip")) as z:
        from PIL import Image
        im = np.asarray(Image.open(io.BytesIO(z.read(code + ".png"))).convert("RGBA")).astype(np.uint16)
    a = im[..., 3:4]
    out = np.ascontiguousarray(np.concatenate([im[..., [2, 1, 0]] * a // 255, a], 2).astype(np.uint8))
    return cairo.ImageSurface.create_for_data(out, cairo.FORMAT_ARGB32, out.shape[1], out.shape[0])


class Flags(Tour):
    """Flags in the wind: of countries, or the shields of the Swiss cantons; one, a few, or all of them together"""
    about = ("countries, nations together, trade, sport, diplomacy, who takes part, Switzerland and its cantons. show: names of countries or cantons in English, or 'countries' (the 195 member and observer states of the United Nations), 'all' (with territories), or 'cantons'")
    options = dict(show=["countries"], names=True)
    least = dict(show=(1, 30))
    said = "show"

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        return out or [f"flags: no flag is known for '{n}'" for n in given.get("show", []) if not flags_of(n)]

    def draw(self, v, t, u):
        some = [(k, j) for j, n in enumerate(self.show) for k in flags_of(n)]
        n = len(some)
        across = max(1, math.ceil(math.sqrt(n * 1.05))) if n != 2 else 1
        rows = math.ceil(n / across)
        w, h = 340 / across, min(300 / rows, 340 / across * .86)
        room = .74 if self.names and n <= 30 else .84
        cues = [None] + list(self.cues or [])
        for m, (code, j) in enumerate(some):
            i, row = m % across, m // across
            left = across - n % across if row == rows - 1 and n % across else 0
            x, y = (i + .5 + left / 2) * w - 170, (row + .5 - rows / 2) * h
            if len(self.show) == 1 and n > 1:
                begin = .2 + (math.hypot(x, y) / 210) * min(5, .4 * self.seconds)                # from the middle outwards
            else:
                cue = cues[j] if j < len(cues) else None
                begin = (.2 + .55 * self.seconds * j / max(1, n)) if cue is None else max(.2, cue - .5)
            a = step(t, begin, begin + .9)
            if a <= 0:
                continue
            s = flag_picture(code)
            size = min(w * .88 / s.get_width(), h * room / s.get_height()) * (.6 + .4 * a)
            self.wave(v, s, x, y - (h * .06 if n <= 30 else 0), size, a, t + .37 * i - .2 * row, code.startswith("CH-"), 40 if n < 8 else 18 if n < 40 else 7)
            if self.names and n <= 30:
                v.words(x, y + h * .47, flag_names()[code], min(12, max(5.5, h * .10)), "silver", a, align=.5, most=w * .95)
            flash = math.exp(-max(0, t - begin - .3) / .5) * step(t, begin, begin + .3)
            if flash > .03 and (n <= 60 or m % 5 == 0):
                v.spark(x, y, .8 * flash, 1.0, "accent" if m % 2 else "light")
        q = (t * .11) % 1                                                                  # a light goes over them now and then
        v.trail(lambda s: (-190 + 380 * ((s * .11) % 1), 90 * math.sin(3 * (s * .11 % 1) + .5 * math.floor(s * .11))), t, .5 * window(q, .05, .15, .85, .95), .8, "light")

    def wave(self, v, s, x, y, size, a, t, shield, parts):
        c = v.c
        w, h = s.get_width(), s.get_height()
        gust = .75 + .35 * pink(.6 * t, 3)
        c.save()
        c.translate(*v.p(x, y))
        c.scale(v.z * size, v.z * size)
        if shield:                                                                        # a shield turns a little on its chain
            c.scale(.90 + .10 * math.cos(.9 * t), 1)
            c.rotate(.035 * math.sin(1.1 * t))
            c.set_source_surface(s, -w / 2, -h / 2)
            c.paint_with_alpha(a * v.a)
            c.restore()
            return
        for k in range(parts):
            f, f2 = k / parts, (k + 1) / parts
            high = lambda q: h * .075 * gust * min(1, q * 1.6 + .12) * math.sin(7.0 * q - 3.6 * t)
            y0, y1 = high(f), high(f2)
            c.save()
            c.transform(cairo.Matrix(1, (y1 - y0) / (w / parts), 0, 1, 0, y0 - (y1 - y0) / (w / parts) * (w * f - w / 2)))
            c.set_antialias(cairo.ANTIALIAS_NONE)            # (the strips meet without a seam)
            c.rectangle(w * f - w / 2, -h * .6, w / parts, h * 1.2)
            c.clip()
            c.set_source_surface(s, -w / 2, -h / 2)
            c.paint_with_alpha(a * v.a)
            slope = math.cos(7.0 * (f + f2) / 2 - 3.6 * t) * min(1, f * 1.6 + .12) * gust
            c.set_source_rgba(*((0, 0, 0) if slope > 0 else (1, 1, 1)), abs(slope) * (.26 if slope > 0 else .16) * a * v.a)
            c.mask_surface(s, -w / 2, -h / 2)
            c.restore()
        c.restore()


def test():
    assert place("47.4, 8.5") == (8.5, 47.4) and place("-33 151") == (151.0, -33.0)
    assert all(place(x) is None for x in ("1.2.3, 4.5", "95, 10", "10, 400", ". .", "10"))
    assert where_in_the_sky("1.2.3 4") is None and where_in_the_sky("400, 0") is None and where_in_the_sky("83.8, -5.4")
    s, (cons, named) = stars(), sky_names()
    apart = lambda a, b: math.degrees(math.acos(min(1, float(a @ b))))
    assert len(s["hip"]) == 118217 and len(cons) == 88
    row = {n: i for i, n in named.items()}
    for name, ra, dec, mag in (("Sirius", 101.287, -16.716, -1.46), ("Vega", 279.235, 38.784, .03), ("Polaris", 37.955, 89.264, 1.98), ("Betelgeuse", 88.793, 7.407, .5), ("Canopus", 95.988, -52.696, -.72)):
        i = row[name]
        assert apart(s["place"][i], unit(ra, dec)) < .02 and abs(s["mag"][i] - mag) < .25, name
    p = unit(217.429, -62.680)                                       # Proxima Centauri moves 3.85 arc seconds in a year
    i = int(np.argmax(s["place"] @ p))
    assert abs(np.linalg.norm(s["moves"][i]) / RAD * 3600 - 3.85) < .05, "Proxima"
    a, b = s["place"][row["Dubhe"]], s["place"][row["Merak"]]          # the line Merak - Dubhe points to the pole star
    assert apart(np.cross(b, a) / np.linalg.norm(np.cross(b, a)), s["place"][row["Polaris"]]) > 86
    q = {k: at for k, at in zip("ab", (unit(*place("Finland")), unit(*place("Amazon"))))}
    assert place("Helsinki") and place("the Sahara") and place("60.2, 24.9") == (24.9, 60.2) and place("Nowhereland") is None and q
    day, lights, clouds, snow = earth()
    there = lambda im, name: float(np.mean(im[int((.5 - place(name)[1] / 180) * im.shape[0]), int((place(name)[0] / 360 + .5) * im.shape[1])]))
    assert there(day, "Sahara") > .45 > there(day, "Amazon") and there(snow[0], "Siberia") > .8 > .2 > there(snow[3], "Siberia")
    assert len(flags_of("countries")) == 195 and len(flags_of("cantons")) == 26 and flags_of("Finland") == ["FI"] and flags_of("Geneva") == ["CH-GE"]
    for k in flag_names():
        assert flag_picture(k).get_height() == 300, k
    print("world all right")


if __name__ == "__main__":
    test()
