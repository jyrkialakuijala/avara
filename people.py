"""People as they are on the Earth: skin and hair colors for the figures in the pictures, sampled from the whole population.

  some = people.families(9, seed)          nine families that stand for the world; with few of them by a plan, not by luck
  people.families(9, seed, "Switzerland")  nine that stand for those who live there
  people.audience(story)                   who the people of a film are: what the story says ("audience"); else the country that it is about; else the world
  some[3].member(k, age)                   -> Look(skin, hair, style): members of a family are like each other, but not the same

Who lives in a country: United Nations, International Migrant Stock 2024 (data/residents.json): by the place of birth, so that children of migrants count to the country.
A birthplace does not tell what somebody looks like (South Africans in Europe are mostly of European descent): for a film where it matters, name the audience by regions, "Europe".
Nobody is favored: who appears is decided by the number of people alone, and the light on a face (LIT) is the same for all. test() measures both.

Where people live: United Nations, World Population Prospects 2024 (mid-2024, rounded). Skin: the lightness and yellowness of measured skin differ within a region about as much as
between many regions; East Asian and European skin overlap widely, and differ mostly in yellowness (Xiao et al., Skin Research and Technology, 2017). The means and spreads
below are rounded estimates for drawings, not measurements. A region says where somebody lives, not who they are.

  python3 people.py                        tests, and draws a sheet: films/.look/people.png
"""
import collections
import functools
import json
import math
import os
import re

from rng import Rng

#      region: (persons in 1e6, lightness L* and its spread, yellowness b* and its spread, hair: parts of black, dark brown, brown, blond, red)
WORLD = {
    "Eastern Asia": (1652, 64, 4.0, 18, 2.5, (.90, .10, 0, 0, 0)),
    "South-Eastern Asia": (699, 60, 5.0, 20, 2.5, (.90, .10, 0, 0, 0)),
    "Southern Asia": (2064, 56, 6.0, 20, 2.5, (.85, .15, 0, 0, 0)),
    "Central and Western Asia": (394, 62, 4.5, 18, 2.5, (.55, .35, .09, .01, 0)),
    "Northern Africa": (222, 61, 5.0, 18, 2.5, (.62, .33, .05, 0, 0)),          # Algeria, Egypt, Libya, Morocco, Tunisia: as around the Mediterranean
    "Sudan, Africa": (52, 46, 6.0, 18, 3.0, (.92, .08, 0, 0, 0)),               # (the UN counts it to Northern Africa)
    "Sub-Saharan Africa": (1088.5, 43, 6.0, 18, 3.0, (.96, .04, 0, 0, 0)),
    "Eritrea and Ethiopia": (135.5, 52, 5.0, 17, 3.0, (.94, .06, 0, 0, 0)),     # skin 60/40 between Sub-Saharan Africa and Europe
    "Somalia": (19, 50.7, 5.0, 17, 3.0, (.94, .06, 0, 0, 0)),                   # 65/35
    "Europe": (745, 65, 4.0, 16, 2.5, (.12, .38, .30, .17, .03)),
    "Latin America and the Caribbean": (663, 58, 7.0, 18, 3.0, (.50, .38, .10, .02, 0)),
    "Northern America": (385, 62, 8.0, 17, 3.0, (.28, .35, .22, .12, .03)),
    "Oceania": (46, 60, 9.0, 17, 3.0, (.30, .35, .20, .12, .03)),
}
LIT = 12.0                           # a face in a picture is in the light: so much is added to L*, the same for everybody
HAIR = ((.075, .065, .070), (.20, .125, .085), (.40, .25, .14), (.80, .62, .36), (.62, .27, .11))
GREY = (.80, .79, .78)
STYLES = ("short", "long", "bun", "curls", "bald")
Look = collections.namedtuple("Look", "skin hair style")


def normal(r):
    return math.sqrt(-2 * math.log(1 - r.uniform())) * math.cos(2 * math.pi * r.uniform())


def color(L, a, b):
    """CIELAB (D65) -> sRGB, 0 .. 1"""
    y = (L + 16) / 116
    x, y, z = (c * (q ** 3 if q > 6 / 29 else 3 * (6 / 29) ** 2 * (q - 4 / 29)) for c, q in ((.95047, y + a / 500), (1.0, y), (1.08883, y - b / 200)))
    rgb = 3.2406 * x - 1.5372 * y - .4986 * z, -.9689 * x + 1.8758 * y + .0415 * z, .0557 * x - .2040 * y + 1.0570 * z
    return tuple(min(1.0, max(0.0, 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055)) for v in rgb)


def skin(L, b):
    """Redness follows lightness: most in the middle"""
    L = min(88, max(24, L))
    return color(L, 8 + 5 * math.exp(-((L - 58) / 18) ** 2), b * (.62 + .38 * min(1, L / 62)))


# names that people use and the United Nations do not, and what somebody or something from there is called
ALSO = {"usa": "United States of America", "united states": "United States of America", "america": "United States of America", "uk": "United Kingdom", "britain": "United Kingdom", "great britain": "United Kingdom",
        "england": "United Kingdom", "scotland": "United Kingdom", "wales": "United Kingdom", "russia": "Russian Federation", "south korea": "Republic of Korea", "north korea": "Dem. People's Republic of Korea",
        "vietnam": "Viet Nam", "turkey": "Türkiye", "ivory coast": "Côte d'Ivoire", "czech republic": "Czechia", "holland": "Netherlands", "the netherlands": "Netherlands", "laos": "Lao People's Democratic Republic",
        "swiss": "Switzerland", "zurich": "Switzerland", "zürich": "Switzerland", "geneva": "Switzerland", "bern": "Switzerland", "finnish": "Finland", "helsinki": "Finland", "swedish": "Sweden", "stockholm": "Sweden",
        "norwegian": "Norway", "oslo": "Norway", "danish": "Denmark", "copenhagen": "Denmark", "icelandic": "Iceland", "german": "Germany", "berlin": "Germany", "austrian": "Austria", "vienna": "Austria", "french": "France",
        "paris": "France", "italian": "Italy", "rome": "Italy", "spanish": "Spain", "madrid": "Spain", "portuguese": "Portugal", "lisbon": "Portugal", "dutch": "Netherlands", "amsterdam": "Netherlands", "belgian": "Belgium",
        "british": "United Kingdom", "london": "United Kingdom", "irish": "Ireland", "dublin": "Ireland", "polish": "Poland", "greek": "Greece", "athens": "Greece", "turkish": "Türkiye", "ukrainian": "Ukraine",
        "russian": "Russian Federation", "moscow": "Russian Federation", "egyptian": "Egypt", "cairo": "Egypt", "moroccan": "Morocco", "algerian": "Algeria", "kenyan": "Kenya", "nairobi": "Kenya", "nigerian": "Nigeria",
        "lagos": "Nigeria", "ethiopian": "Ethiopia", "ghanaian": "Ghana", "indian": "India", "delhi": "India", "mumbai": "India", "pakistani": "Pakistan", "chinese": "China", "beijing": "China", "shanghai": "China",
        "japanese": "Japan", "tokyo": "Japan", "kyoto": "Japan", "korean": "Republic of Korea", "seoul": "Republic of Korea", "thai": "Thailand", "bangkok": "Thailand", "vietnamese": "Viet Nam", "indonesian": "Indonesia",
        "brazilian": "Brazil", "mexican": "Mexico", "argentine": "Argentina", "peruvian": "Peru", "canadian": "Canada", "australian": "Australia", "sydney": "Australia", "american": "United States of America",
        "new york": "United States of America", "tanzania": "United Republic of Tanzania", "congo": "Democratic Republic of the Congo", "syria": "Syrian Arab Republic", "moldova": "Republic of Moldova",
        "hong kong": "China, Hong Kong SAR", "taiwan": "China, Taiwan Province of China"}
UNSURE = {"american", "america", "georgia", "jordan", "chad", "guinea", "indian", "turkey", "world", "english", "polish", "china", "roman"}        # words that can mean something else: they do not decide alone
ABOUT = 3, .6                        # a film is about a country if it is named so often, and has this part of all namings of countries


@functools.lru_cache(1)
def residents():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "residents.json")
    return json.load(open(path, encoding="utf-8"))


@functools.lru_cache(400)
def country(name):
    """The United Nations' name of a country, or None"""
    s = " ".join(str(name).split())
    key = s.lower()
    if ALSO.get(key) in residents():
        return ALSO[key]
    whole = {k.lower(): k for k in residents()}
    near = [k for low, k in whole.items() if low.startswith(key + " (") or low.startswith(key + ",")]
    return whole.get(key) or (near[0] if len(near) == 1 else None)


@functools.lru_cache(100)
def shares(audience="world"):
    """{region: part}. audience: world, a region of WORLD, a country, or several of them with + between, each with as much weight as it has people"""
    out = collections.Counter()
    for name in str(audience).split("+"):
        name = name.strip()
        region = next((k for k in WORLD if k.lower() == name.lower()), None)
        if name.lower() in ("world", "the world", ""):
            out.update({k: float(v[0]) for k, v in WORLD.items()})
        elif region:
            out[region] += WORLD[region][0]
        elif country(name):
            r = residents()[country(name)]
            out.update({k: x * r["people"] / 1000 for k, x in r["born"].items()})
        else:
            raise ValueError(f"audience: '{name}' is neither 'world' nor a country nor one of {', '.join(WORLD)}")
    total = sum(out.values())
    return {k: x / total for k, x in out.items()}


def about(story):
    """The country that a story is about, or None: it is in the title, or it is named again and again, and others hardly are"""
    names = {k.lower(): k for k in residents() if "(" not in k and len(k) > 3} | ALSO
    find = re.compile(r"\b(" + "|".join(re.escape(k) for k in sorted(names, key=len, reverse=True)) + r")\b", re.I)

    def named(text):
        out = collections.Counter()
        for m in find.finditer(text):
            if m[0][0].isupper():
                out[country(names[m[0].lower()])] += .5 if m[0].lower() in UNSURE else 1
        return out
    title = named(story.get("title", ""))
    said = named(" ".join(s.get("say", "") for s in story.get("scenes", []) if isinstance(s, dict)))
    said.update({k: n * 2 for k, n in title.items()})
    if not said:
        return None
    (best, n), = said.most_common(1)
    return best if n >= ABOUT[0] and n >= ABOUT[1] * sum(said.values()) else None


def audience(story):
    return story.get("audience") or about(story) or "world"


def region_at(q, audience="world"):
    """The region of the person at q (0 .. 1) in the row of all people of the audience"""
    for name, part in shares(audience).items():
        if q < part:
            return name
        q -= part
    return max(shares(audience), key=shares(audience).get)


class Family:
    def __init__(self, seed, region, other=None):
        self.region, self.other, self.seed = region, other, seed             # other: a family whose parents come from two regions
        r = Rng(seed)
        self.base = [normal(r) for _ in range(4)]

    @functools.lru_cache(64)
    def member(self, k, age="adult"):
        """k: 0 and 1 are of the first generation; age: child, adult or old"""
        r = Rng(self.seed * 1009 + 31 * k + 7)
        r.next()

        def side(name, q):
            _, L, dL, b, db, hair = WORLD[name]
            return L + LIT + dL * (.85 * q[0] + .35 * normal(r)), b + db * (.8 * q[1] + .5 * normal(r)), hair
        L, b, hair = side(self.region if k % 2 == 0 or not self.other else self.other, self.base[:2] if k % 2 == 0 or not self.other else self.base[2:])
        if self.other and age == "child":                                # between the two
            L2, b2, hair2 = side(self.other, self.base[2:])
            f = r.uniform(.3, .7)
            L, b, hair = L * f + L2 * (1 - f), b * f + b2 * (1 - f), [max(p, q) for p, q in zip(hair, hair2)]
        q, n = r.uniform() * sum(hair), 0
        while n < 4 and q >= hair[n]:
            q -= hair[n]
            n += 1
        shade = 1 + .15 * r.uniform(-1, 1)
        tone = tuple(min(1, c * shade) for c in HAIR[n])
        tight = {"Sub-Saharan Africa": .7, "Eritrea and Ethiopia": .47, "Somalia": .50}.get(self.region, .12)
        style = "curls" if r.uniform() < tight else ("short", "short", "long", "long", "bun")[r.below(5)]
        if age == "old":
            f = r.uniform(.75, 1)
            tone = tuple(c + (g - c) * f for c, g in zip(tone, GREY))
            style = "bald" if r.uniform() < .06 else style
        return Look(skin(L, b), tone, style)


@functools.lru_cache(64)
def families(n, seed, audience="world"):
    """n families for a picture. Systematic sampling: they stand at equal distances in the row of all people, so that also a few of them show the world"""
    r = Rng(seed)
    start, out = r.uniform(), []
    for k in range(n):
        name = region_at((k + start) / n, audience)
        other = region_at(r.uniform(), audience) if r.uniform() < .15 else None
        out.append(Family(r.next() >> 24, name, other if other != name else None))
    for i in range(n - 1, 0, -1):
        j = r.below(i + 1)
        out[i], out[j] = out[j], out[i]
    return out


def test():
    import numpy as np
    r = Rng(11)
    assert abs(sum(v[0] for v in WORLD.values()) - 8162) < 10             # the UN's total for 2024
    n, count = 40000, collections.Counter()
    for _ in range(n):
        count[region_at(r.uniform())] += 1
    for name, v in WORLD.items():
        assert abs(count[name] / n - v[0] / 8165) < .008, name
        assert abs(sum(v[5]) - 1) < 1e-9, name
    worst = []
    for seed in range(300):                                               # each small group shows the world, whatever the seed
        some = [f.region for f in families(9, seed)]
        asia = sum("Asia" in x for x in some)
        assert 4 <= asia <= 7 and 1 <= sum("Africa" in x for x in some) <= 3, (seed, some)
        light = [sum(f.member(0).skin) / 3 for f in families(9, seed)]
        worst.append(max(light) - min(light))
    assert np.quantile(worst, .02) > .15, "too much alike"
    drawn = collections.Counter(f.region for seed in range(1000) for f in families(9, seed))
    for name, v in WORLD.items():                                         # over many pictures: as many as there are, no more and no fewer
        assert abs(drawn[name] / 9000 - v[0] / 8165) < .008, (name, drawn[name] / 9000)
    print("drawn / living, %:", ", ".join(f"{name} {drawn[name] / 90:.1f} / {v[0] / 81.65:.1f}" for name, v in WORLD.items()))
    swiss = collections.Counter(f.region for seed in range(2000) for f in families(9, seed, "Switzerland"))
    part = shares("Switzerland")
    assert part.get("Sub-Saharan Africa", 0) + part["Eritrea and Ethiopia"] < .006 and part["Europe"] > .85, part
    assert all(abs(swiss[k] / 18000 - x) < .006 for k, x in part.items())
    print("Switzerland, %:", ", ".join(f"{k} {100 * x:.1f}" for k, x in part.items()))
    assert country("switzerland") == "Switzerland" and country("Iran") and country("usa") and country("Tanzania") and not country("Atlantis")
    tell = lambda title, *say: about(dict(title=title, scenes=[dict(say=x) for x in say]))
    assert tell("How Switzerland votes", "The Swiss vote four times in a year.") == "Switzerland"
    assert tell("Night trains", "In Finland the train goes north.", "Finland is long.", "The Finnish winter is dark.") == "Finland"
    assert tell("The dance", "Karl von Frisch, in Austria, watched the bees.") is None               # named once: not about it
    assert tell("Trade", "From Japan to Kenya, from Kenya to Brazil, from Brazil to Japan.") is None   # about several
    assert tell("The world", "It is large.") is None
    assert audience(dict(title="Swiss trains in Switzerland", audience="world", scenes=[])) == "world"      # what is said counts first
    light = lambda name: np.mean([sum(Family(s, name).member(0).skin) / 3 for s in range(400)])
    dark, pale = light("Sub-Saharan Africa"), light("Europe")
    for name, want in (("Eritrea and Ethiopia", .60), ("Somalia", .65)):
        way = (pale - light(name)) / (pale - dark)
        print(f"skin of {name}: {way:.2f} of the way from Europe to Sub-Saharan Africa")
        assert abs(way - want) < .06, name
    f = Family(5, "Southern Asia")
    assert f.member(0) == Family(5, "Southern Asia").member(0) != f.member(1)
    north, middle = (np.mean([sum(Family(s, name).member(0).skin) / 3 for s in range(400)]) for name in ("Northern Africa", "Central and Western Asia"))
    assert abs(north - middle) < .03, "Algeria is not south of the Sahara"
    pairs = [(np.mean([sum(Family(s, name).member(0).skin) / 3 for s in range(400)])) for name in ("Eastern Asia", "Europe")]
    dark = [np.mean([sum(Family(s, name).member(0).hair) / 3 for s in range(400)]) for name in ("Eastern Asia", "Europe")]
    assert abs(pairs[0] - pairs[1]) < .03 and dark[0] < .5 * dark[1], (pairs, dark)       # much the same skin, darker hair
    print("people all right; mean skin", [round(p, 2) for p in pairs], "hair", [round(float(d), 2) for d in dark], "of Eastern Asia and Europe")


def sheet(path):
    import cairo
    import modern
    from stage import Palette, View
    import json
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 1600, 600)
    c = cairo.Context(s)
    c.scale(2.5, 2.5)
    pal = Palette({k: v for k, v in dict(background="E9E4DA", text="1B1C22", silver="5E5148", steel="B08D70", field="DDE6F2", main="3F7BDB", light="1F4FA8", accent="B84E08").items()})
    c.set_source_rgb(*pal["background"])
    c.paint()
    v = View(c, pal, 0, 0, 0, 0, 1, 1)
    for row in range(4):
        for k, f in enumerate(families(9, 40 + row)):
            for j, age in enumerate(("adult", "adult", "child", "old")):
                modern.person(v, 15 + 70 * k + 15 * j, 56 + 59 * row, 34 if age == "child" else 49, ("main", "accent", "light", "steel")[(k + j) % 4], f.member(j, age), ((-6, -20), (6, -20)), child=age == "child")
    s.write_to_png(path)


if __name__ == "__main__":
    import os
    import pictures  # noqa: F401
    test()
    os.makedirs("films/.look", exist_ok=True)
    sheet("films/.look/people.png")
