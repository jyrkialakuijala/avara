"""The night sky over a landscape: real stars and planets, where they really stood on one evening at one place of the Earth.

Stars: the Hipparcos catalogue (data/stars.npz), with their measured brightness and color. Planets: Mercury, Venus, Mars, Jupiter and Saturn, calculated from the elements of their orbits
(E. M. Standish, JPL, "Approximate Positions of the Planets", for 1800 to 2050: right to a few hundredths of a degree for the inner ones and about a tenth for Jupiter and Saturn), with their
brightness by distance and phase. A picture says

  nightsky.draw(v, self.chance[0], t, horizon)      in place of dots by chance; horizon: the y below which there is no sky

The number chooses the evening: a town (by its people, so the south has its own sky), a day from 2020 to 2049, and where one looks. Of a few such evenings the one with the most to see is taken.
The moon and the sun are the picture's own: they stand where it needs them.
python3 nightsky.py      checks it with events that everybody could see
"""
import functools
import math

import cairo
import numpy as np

from rng import Rng
from stage import step

RAD, TAU = math.pi / 180, 2 * math.pi
TILT = 23.43928 * RAD                # of the Earth's axis
# a (au), e, I, L, longitude of the perihelion, longitude of the node (degrees) at J2000, and their change in a century
ORBITS = dict(
    Mercury=((.38709927, .20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593), (.00000037, .00001906, -.00594749, 149472.67411175, .16047689, -.12534081)),
    Venus=((.72333566, .00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255), (.00000390, -.00004107, -.00078890, 58517.81538729, .00268329, -.27769418)),
    Earth=((1.00000261, .01671123, -.00001531, 100.46457166, 102.93768193, 0), (.00000562, -.00004392, -.01294668, 35999.37244981, .32327364, 0)),
    Mars=((1.52371034, .09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891), (.00001847, .00007882, -.00813131, 19140.30268499, .44441088, -.29257343)),
    Jupiter=((5.20288700, .04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909), (-.00011607, -.00013253, -.00183714, 3034.74612775, .21252668, .20469106)),
    Saturn=((9.53667594, .05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448), (-.00125060, -.00050991, .00193609, 1222.49362201, -.41897216, -.28867794)))
# what the eye sees: Mars orange, Saturn like straw, Venus almost white
TONES = dict(Mercury=(1, .90, .79), Venus=(1, .98, .90), Mars=(1, .60, .32), Jupiter=(1, .93, .80), Saturn=(1, .86, .62))
FIRST, LAST = 7305, 18262            # days after J2000 (1 January 2000, 12 h): 2020 to 2049


def day_of(year, month, day=1.0):
    """Days after J2000"""
    a = (14 - month) // 12
    y, m = year + 4800 - a, month + 12 * a - 3
    return (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045 + day - 2451545.5


def unit(ra, dec):
    return np.array([math.cos(dec * RAD) * math.cos(ra * RAD), math.cos(dec * RAD) * math.sin(ra * RAD), math.sin(dec * RAD)])


def around_the_sun(name, day):
    """au, in the plane of the Earth's orbit"""
    T = day / 36525
    a, e, i, L, peri, node = (x + d * T for x, d in zip(*ORBITS[name]))
    m = ((L - peri + 180) % 360 - 180) * RAD
    E = m + e * math.sin(m)
    for _ in range(8):                                                   # Kepler's equation, by Newton
        E -= (E - e * math.sin(E) - m) / (1 - e * math.cos(E))
    x, y = a * (math.cos(E) - e), a * math.sqrt(1 - e * e) * math.sin(E)
    w, o, i = (peri - node) * RAD, node * RAD, i * RAD
    x, y = x * math.cos(w) - y * math.sin(w), x * math.sin(w) + y * math.cos(w)
    return np.array([x * math.cos(o) - y * math.sin(o) * math.cos(i), x * math.sin(o) + y * math.cos(o) * math.cos(i), y * math.sin(i)])


def equatorial(p):
    p = np.array([p[0], p[1] * math.cos(TILT) - p[2] * math.sin(TILT), p[1] * math.sin(TILT) + p[2] * math.cos(TILT)])
    return p / np.linalg.norm(p)


@functools.lru_cache(4096)
def sun(day):
    return equatorial(-around_the_sun("Earth", day))


@functools.lru_cache(512)
def planets(day):
    """{name: (direction among the stars, magnitude)}, seen from the Earth"""
    here, out = around_the_sun("Earth", day), {}
    for name in TONES:
        p = around_the_sun(name, day)
        q = p - here
        r, d = np.linalg.norm(p), np.linalg.norm(q)
        i = math.degrees(math.acos(max(-1, min(1, float(p @ q) / (r * d)))))                 # the angle between sun and Earth, seen from there: its phase
        way = equatorial(q)
        ring = abs(float(way @ unit(40.589, 83.537)))                                        # how open Saturn's rings are
        m = dict(Mercury=-.42 + .0380 * i - .000273 * i ** 2 + 2e-6 * i ** 3, Venus=-4.40 + .0009 * i + .000239 * i ** 2 - 6.5e-7 * i ** 3, Mars=-1.52 + .016 * i,
                 Jupiter=-9.40 + .005 * i, Saturn=-8.88 - 2.60 * ring + 1.25 * ring ** 2)[name]                           # (The Astronomical Almanac; J. Meeus)
        out[name] = way, m + 5 * math.log10(r * d)
    return out


def ground(day, lon, lat):
    """(east, north, up) of a place at a time, among the stars"""
    a = 280.46061837 + 360.98564736629 * day + lon
    up = unit(a, lat)
    east = np.array([-math.sin(a * RAD), math.cos(a * RAD), 0])
    return east, np.cross(up, east), up


def view(day, lon, lat, look, most=5.2):
    """What is above the horizon: rows of x, y, magnitude, color index or name. x, y: stereographic around the point of the horizon at the azimuth look (radians, from the north over
    the east), so that the horizon is straight; 2 tan(angle / 2)"""
    import world
    s = world.stars()
    n = int(np.searchsorted(s["mag"], most))
    wander = planets(day)
    p = np.concatenate([[w for w, _ in wander.values()], s["place"][:n]])
    mag = np.concatenate([[m for _, m in wander.values()], s["mag"][:n]])
    what = [*wander, *s["bv"][:n].tolist()]
    east, north, up = ground(day, lon, lat)
    ahead = math.cos(look) * north + math.sin(look) * east
    side = math.cos(look) * east - math.sin(look) * north
    high, d = p @ up, 1 + p @ ahead
    h = np.degrees(np.arcsin(np.clip(high, -1, 1)))
    air = 1 / (np.maximum(high, 0) + .50572 * (np.maximum(h, 0) + 6.07995) ** -1.6364)       # the way through the air (Kasten and Young): near the horizon the stars are faint
    mag = mag + .20 * (air - 1)
    on = (h > .5) & (d > .5) & (mag < most)
    return [(2 * float(p[k] @ side) / float(d[k]), 2 * float(high[k]) / float(d[k]), float(mag[k]), what[k]) for k in np.flatnonzero(on)]


@functools.lru_cache(64)
def evening(number, wide=100.0, among=(-1.0, 1.0), dusk=False, most=5.2):
    """The evening that a number from 0 to 1 chooses -> (its stars, (day, longitude, latitude, azimuth)). among: which part of the width can be seen; dusk: the sun has just set there"""
    import world
    r, best = Rng(int(number * 2 ** 53)), None
    towns = world.places()["cities"]
    total = sum(c[3] for c in towns)
    half = 2 * math.tan(wide * RAD / 4)
    found = 0
    for _ in range(4000):
        at = r.uniform(0, total)
        for _, lon, lat, many in towns:
            at -= many
            if at <= 0:
                break
        day = r.uniform(FIRST, LAST)
        east, north, up = ground(day, lon, lat)
        s = sun(day)
        low = math.degrees(math.asin(float(s @ up)))
        if not (-13 < low < -8 if dusk else low < -15):
            continue
        look = math.atan2(float(s @ east), float(s @ north)) if dusk else r.uniform(0, TAU)
        some = view(day, lon, lat, look, 1.6)
        much = sum(min(2.5, 10 ** (-.2 * m)) for x, y, m, _ in some if among[0] < x / half < among[1] and .06 < y / half < .75)
        if best is None or much > best[0]:
            best = much, (day, lon, lat, look)
        found += 1
        if found == 10:
            break
    return view(*best[1], most), best[1]


def tone(what):
    import world
    return TONES[what] if isinstance(what, str) else world.star_tone(what)


def halo(v, x, y, r, color, a):
    """Light around a bright one, softer and softer to the outside, in any color"""
    x, y = v.p(x, y)
    r *= v.z
    if r < .1 or a * v.a <= .004:
        return
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    for k in range(9):
        g.add_color_stop_rgba(k / 8, *color, a * v.a * (math.exp(-4.5 * k / 8) - math.exp(-4.5)) / (1 - math.exp(-4.5)))
    v.c.new_path()
    v.c.arc(x, y, r, 0, TAU)
    v.c.set_source(g)
    v.c.fill()


def star(v, x, y, mag, what, a=1.0, most=5.2, size=1.0, ink=False):
    """One star or planet: brighter ones are larger and have a halo of their color. ink: on light paper, in the film's colors"""
    import world
    r, c = .40 * size * 10 ** (.092 * (most - mag)), world.star_color(1.4 if isinstance(what, str) else what, v.pal) if ink else tone(what)
    if mag < 1.8:
        halo(v, x, y, 5.5 * r, c, .75 * a)
    v.dot(x, y, r, c, a * min(1, .42 + .16 * (most - mag)))
    if mag < .8 and not ink:
        v.dot(x, y, .45 * r, tuple(q + (1 - q) * .55 for q in c), a)


def draw(v, number, t, horizon, a=1.0, wide=100.0, fade=26.0, among=(-1.0, 1.0), dusk=False, most=5.2, size=1.0, where=None, ink=False):
    """number: 0 .. 1, chooses the evening; horizon: its y; wide: degrees across 370 units; fade: so high above the horizon they are all there; where(x, y): can one see the sky there?
    ink: the sky is the film's background: on light paper the stars are ink"""
    ink = ink and not v.pal.dark
    if a * v.a <= .004:
        return
    some, _ = evening(number, wide, among, dusk, most)
    scale, room = 185 / (2 * math.tan(wide * RAD / 4)), getattr(v, "room", (185, 150))
    for k, (x, y, mag, what) in enumerate(some):
        high, x, y = y * scale, x * scale, horizon - y * scale
        if abs(x) > room[0] or y < -room[1] or (where and not where(x, y)):
            continue
        restless = .05 if isinstance(what, str) else .12 + .16 * math.exp(-high / 50)        # stars twinkle, most of all near the horizon; planets hardly
        star(v, x, y, mag, what, a * step(high, 0, fade) * (1 - restless + restless * math.sin((1.3 + .37 * (k % 5)) * t + 2.4 * k)), most, size, ink)


def test():
    apart = lambda a, b: math.degrees(math.acos(max(-1, min(1, float(a @ b)))))
    assert day_of(2000, 1, 1.5) == 0 and day_of(2020, 1, 1.5) == FIRST
    p = planets(day_of(2020, 12, 21.76))                                 # the great conjunction: Jupiter and Saturn 0.10 degrees apart
    assert apart(p["Jupiter"][0], p["Saturn"][0]) < .25, apart(p["Jupiter"][0], p["Saturn"][0])
    for date, mag in (((2018, 7, 27.2), -2.8), ((2020, 10, 13.97), -2.6)):                    # Mars opposite to the sun
        d = day_of(*date)
        assert apart(planets(d)["Mars"][0], sun(d)) > 173 and abs(planets(d)["Mars"][1] - mag) < .2, (date, planets(d)["Mars"][1])
    d = day_of(2020, 3, 24.9)                                            # Venus at its greatest distance from the sun: 46.1 degrees
    assert abs(apart(planets(d)["Venus"][0], sun(d)) - 46.1) < .2 and -4.6 < planets(d)["Venus"][1] < -4.1
    d = day_of(2019, 11, 11.64)                                          # Mercury passes before the sun
    assert apart(planets(d)["Mercury"][0], sun(d)) < .3
    assert apart(planets(day_of(2020, 4, 3.6))["Venus"][0], unit(56.87, 24.1)) < .6                       # Venus among the Pleiades
    assert apart(sun(day_of(2020, 3, 20.16)), unit(0, 0)) < .4           # equinox (the axes are those of the year 2000)
    east, north, up = ground(day_of(2020, 6, 20.9), 0, 51.48)            # the pole star stands as high as the place is north
    assert abs(90 - apart(up, unit(37.95, 89.26)) - 51.48) < .8 and abs(float(north @ np.cross(up, east)) - 1) < 1e-9
    up = ground(day_of(2020, 3, 20.5), 0, 0)[2]                          # noon in Greenwich: the sun is overhead at 0, 0
    assert apart(up, sun(day_of(2020, 3, 20.5))) < 2.6
    south = 0
    for k in range(12):
        some, (day, lon, lat, look) = evening(k / 12 + .01)
        assert float(ground(day, lon, lat)[2] @ sun(day)) < -.25 and 300 < len(some) < 1500 and evening(k / 12 + .01)[0] is some, len(some)
        south += lat < 0
    _, (day, lon, lat, look) = evening(.3, dusk=True)
    assert -.24 < float(ground(day, lon, lat)[2] @ sun(day)) < -.12
    print("nightsky all right")


if __name__ == "__main__":
    import pictures  # noqa: F401  (first: world and the pictures need each other)
    test()
