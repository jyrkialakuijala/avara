"""What a fold of origami.py stands for, and the picture "symbol", which shows the real thing.

A page that is folded into the next scene ("exit": "origami sailboat") has to mean something there: the next picture contains the real thing (Picture.stands),
which appears on top of the paper, while the paper goes away behind it (landing.py). Folds that are only geometry have no meaning here, and cannot lead into a scene.

  python3 symbolic.py             tests
  python3 symbolic.py sheet FILE  each fold beside the real thing
"""
import functools
import math
import sys

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
import origami
import people
from emojis import show, sign
from performers import body
from rng import Rng
from stage import View, pink, step
from tales import curve, tube
from work import Work, put

TAU = 2 * math.pi
# fold: (the real thing: a sign of the font, or None if it is drawn here; where it lives; what it stands for)
MEANS = {
    "sailboat": ("⛵", "water", "setting out, a journey, trade, trust in the wind"), "boat": (None, "water", "a voyage, many in one boat"),
    "swan": ("🦢", "water", "grace, faithfulness, what became beautiful late"), "duck": ("🦆", "water", "calm above, busy below"), "goose": ("🪿", "ground", "watchfulness"),
    "fish": ("🐟", "deep", "food, life in the water, one of many"), "tropical fish": ("🐠", "deep", "variety, a reef"), "whale": ("🐳", "deep", "something very large, the ocean, protection of nature"),
    "shark": ("🦈", "deep", "danger, competition"), "seal": ("🦭", "ground", "play, the arctic"),
    "crane": (None, "sky", "peace, a wish, long life, healing"), "dove": ("🕊", "sky", "peace"), "parrot": ("🦜", "sky", "repeating, language, the tropics"),
    "owl": ("🦉", "sky", "wisdom, night"), "butterfly": ("🦋", "sky", "transformation, lightness"),
    "dart plane": ("✈", "sky", "travel, speed, a message that is sent"), "rocket": ("🚀", "sky", "a launch, ambition, growth"),
    "house": ("🏠", "ground", "home, family, safety, the cost of living"), "church": ("⛪", "ground", "faith, a village, a wedding"), "tent": ("⛺", "ground", "adventure, a night outside, shelter"),
    "mountain": ("🏔", "ground", "a great task, a view, what stays"), "tree": ("🌳", "ground", "growth, nature, generations"), "fir tree": ("🌲", "ground", "the forest, winter"),
    "tulip": ("🌷", "ground", "spring, a present, tenderness"), "lotus": ("🪷", "water", "purity, calm, beauty that comes out of mud"), "flower pot": ("🪴", "ground", "care, something small that grows"),
    "leaf": ("🍃", "sky", "nature, autumn, letting go"), "strawberry": ("🍓", "alone", "summer, sweetness"), "carrot": ("🥕", "alone", "food, a reward that draws one on"),
    "ladybug": ("🐞", "ground", "luck, summer, a small moment"), "snake": ("🐍", "ground", "danger, temptation, medicine"), "frog": ("🐸", "ground", "a leap, wet land"),
    "dog": ("🐶", "alone", "friendship, faithfulness"), "cat": ("🐱", "alone", "independence, comfort"), "fox": ("🦊", "alone", "cleverness"), "wolf": ("🐺", "alone", "the wild, the pack"),
    "rabbit": ("🐰", "alone", "speed, many children"), "bear": ("🐻", "alone", "strength, falling prices"), "panda": ("🐼", "alone", "protection of species, China"),
    "koala": ("🐨", "alone", "Australia, sleep"), "pig": ("🐷", "alone", "luck, savings, farming"), "cow": ("🐮", "alone", "farming, milk"), "mouse": ("🐭", "alone", "something small and quick"),
    "penguin": ("🐧", "ground", "standing together, the cold"), "chick": ("🐥", "ground", "a beginning, youth"),
    "heart": ("❤", "alone", "love, health, courage"), "envelope": ("✉", "alone", "a message, news"), "letter with a seal": ("💌", "alone", "a love letter, something private"),
    "parcel": ("📦", "alone", "a delivery, trade"), "cup": ("☕", "alone", "a pause, talking, hospitality"), "crown": ("👑", "alone", "power, victory, honor"), "gem": ("💎", "alone", "value, rarity"),
    "lantern": ("🏮", "alone", "a feast, light in the dark"), "shirt": ("👕", "alone", "clothing, a team"), "tie": ("👔", "alone", "office, formality"),
    "picture frame": ("🖼", "alone", "memory, art"), "notebook": ("📓", "alone", "learning, notes, a plan"), "ice cream": ("🍦", "alone", "summer, a treat"),
    "pizza slice": ("🍕", "alone", "sharing, a share of the whole"), "bucket": ("🪣", "alone", "work, cleaning, a store that fills or leaks"),
}


STROKE = 3.2                         # s, from one pull of the oars to the next


def rowing_boat(v, x, y, size, turn, t, who):
    """A wooden boat, rowed to the right: two pull in the same rhythm and look back, as rowers do, and somebody at the stern looks ahead. y: the middle of a square of this size, whose
    lower edge is the keel, which is under water; who: three people"""
    z = size / 142
    to = lambda q: put(q, x, y, turn, z)
    f = t / STROKE % 1
    pull = step(f, .08, .46) if f < .5 else 1 - step(f, .55, 1.0)        # 0: arms stretched, the blade ahead; 1: the hands at the body
    lift = 0.0 if .06 < f < .48 else min(1.0, 14 * min(abs(f - .06), abs(f - .48), abs(f - 1.06)))
    wood, dark, pale = v.pal.mix((.56, .36, .20), "main", .10), (.27, .16, .09), (.86, .68, .44)
    rail = lambda q: 33 - 11 * abs(q) ** 2.6                             # y of the upper edge, from the stern (-1) to the bow (1)
    top = [(68 * q + (5 * q ** 3 if q > 0 else 0), rail(q)) for q in np.linspace(-1, 1, 33)]
    keel = [(64 - 6 * (1 - math.cos(g)) - 116 * (g / math.pi), 40 + 30 * math.sin(g) ** .55) for g in np.linspace(0, math.pi, 49)]
    water = lambda a: 57 + 1.3 * math.sin(.11 * a + 1.9 * t) + .7 * math.sin(.23 * a - 1.3 * t)
    keel = [(a, min(b, water(a))) for a, b in keel]
    v.path(to([(a, b) for a, b in top] + [(a * .94, b + 9) for a, b in top[::-1]]), 0, "main", 1, closed=True, fill=v.pal.mix(wood, (0, 0, 0), .55))      # its inside
    coats = v.pal.mix("main", "text", .10), v.pal.mix("accent", "background", .12), v.pal.mix("light", "steel", .45)
    oars = []
    for k, hx in enumerate((-13.0, 27.0)):
        lean = -.34 + .56 * pull
        hip = to([(hx, 35)])[0]
        shoulder = (hx + 17.5 * math.sin(lean), 35 - 17.5 * math.cos(lean))
        hand = (shoulder[0] - 20 + 15 * pull, shoulder[1] + 9 - 2.5 * lift)
        hold = to([hand, (hand[0] + 1.5, hand[1] + .8)])
        body(v, hip, 66 * z, coats[k], who[k], [hold[1], hold[0]], to([(hx - 25, 46), (hx - 23, 46)]), lean=lean + turn, face=-1.0, turn=.35, knees=(1, 1), elbows=((.6, .8), (.6, .8)))
        pin = (hx - 12, rail((hx - 12) / 68) - 1)
        blade = (pin[0] - 1.9 * (hand[0] - pin[0]) - 5, 61 - 15 * lift)
        oars.append((hand, pin, blade))
    sits = to([(-49, 31)])[0]
    body(v, sits, 64 * z, coats[2], who[2], to([(-38, 24), (-36, 25)]), to([(-31, 46), (-29, 46)]), lean=.05 + turn + .03 * math.sin(TAU * f), face=1.0, turn=.4, knees=(-1, -1))
    v.path(to(top + keel), 1.0 * z, dark, 1, closed=True, fill=wood)
    for q, a in ((.30, .55), (.58, .5), (.82, .4)):                      # the planks
        v.path(to([(a_ * (1 - .10 * q), min(water(a_), b + (66 - b) * q * (1 - .55 * abs(a_ / 70) ** 3))) for a_, b in top[1:-1]]), .9 * z, dark, a)
    v.path(to([(a, b + 1) for a, b in top]), 3.2 * z, pale, 1, cap=True)
    v.path(to([(a, water(a) + .6) for a in np.linspace(-80, 74, 50)]), 1.5 * z, v.pal.mix((.62, .80, .90), "main", .2), .75, cap=True)      # where the water touches it, and its wake
    for hand, pin, blade in oars:
        v.path(to([hand, pin, blade]), 2.1 * z, v.pal.mix(pale, dark, .18), 1, cap=True)
        way = math.hypot(blade[0] - pin[0], blade[1] - pin[1])
        ux, uy = (blade[0] - pin[0]) / way, (blade[1] - pin[1]) / way
        v.path(to([(blade[0] - 3 * ux, blade[1] - 3 * uy), (blade[0] + 9 * ux, blade[1] + 9 * uy)]), 5.2 * z, pale, 1, cap=True)
        v.dot(*to([pin])[0], 1.8 * z, dark, 1)
        if lift < .3:                                                    # the water around the blade
            for r in (5, 9):
                v.path(to([(blade[0] + 2 + r * math.cos(g), 63 + .28 * r * math.sin(g)) for g in np.linspace(0, TAU, 21)]), .8 * z, "light", .55 * (1 - lift / .3) * (1 - r / 14))


# where comparing the outlines does not tell which way the paper looks: (is the sign mirrored, how far it is turned on the screen)
LOOKS = {"fish": (False, 0.0), "tropical fish": (True, 0.0), "whale": (True, 0.0), "duck": (False, 0.0), "dart plane": (True, 2.36), "rocket": (False, -0.785), "carrot": (False, -0.785)}


def filled(draw, n=64):
    """What a drawing covers, n x n, fitted into the square by its box"""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 4 * n, 4 * n)
    c = cairo.Context(s)
    draw(c)
    s.flush()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(4 * n, 4 * n, 4)[..., 3] > 100
    ys, xs = np.flatnonzero(a.any(1)), np.flatnonzero(a.any(0))
    if not len(ys):
        return np.zeros((n, n), bool)
    big = max(np.ptp(ys), np.ptp(xs)) + 1
    y = np.round((ys[0] + ys[-1]) / 2 + (np.arange(n) - (n - 1) / 2) * big / n).astype(int).clip(0, 4 * n - 1)
    x = np.round((xs[0] + xs[-1]) / 2 + (np.arange(n) - (n - 1) / 2) * big / n).astype(int).clip(0, 4 * n - 1)
    return a[np.ix_(y, x)]


def plain():
    import colors
    from stage import Palette
    return Palette(colors.scheme("deep-water"))


@functools.lru_cache(None)
def mirrored(fold):
    """Does the real thing look the other way than the paper?"""
    if MEANS[fold][0] is None:                                           # (these are drawn so that they look where the paper did)
        return False
    if fold in LOOKS:
        return LOOKS[fold][0]
    pal = plain()
    m = origami.model(fold)
    a = filled(lambda c: origami.paper(View(c, pal, 128, 128, 0, 0, 1, 1), m, len(m.states), 0, 0, 180, shadow=False))
    b = filled(lambda c: show(View(c, pal, 128, 128, 0, 0, 1, 1), MEANS[fold][0], 0, 0, 180))
    same = lambda p, q: (p & q).sum() / max(1, (p | q).sum())
    return bool(same(a, b[:, ::-1]) > same(a, b) + .03)


def crane(v, x, y, size, beat, a=1.0):
    """A red-crowned crane in flight, towards the right; beat: the turn of the wings; its longer side is size"""
    z = size / 190
    to = lambda q: put(q, x, y, -.10, z)
    white, black = (.95, .95, .93), v.pal.mix((.10, .10, .12), "silver", .42 if v.pal.dark else 0)
    edge = (.45, .47, .50)
    up = math.sin(TAU * beat)
    late = math.sin(TAU * beat - .9)

    def wing(far):
        root = (12 + 8 * far, -6)
        bend = (root[0] - 6 + 22 * far, root[1] - 30 - 20 * up)
        tip = (bend[0] - 20 + 26 * far, bend[1] - 34 - 26 * late)
        front = curve([root, bend, tip], 14)
        back = curve([tip, (bend[0] - 38, bend[1] + 8 - 6 * late), (root[0] - 48, root[1] + 7)], 14)
        tone = v.pal.mix(white, edge, .35 * far)
        n = len(back)                                                    # the long black feathers behind: a seam with teeth
        seam = [(x - (13 + 3 * (k % 2)) * min(1, 3 * (1 - k / (n - 1)) + .25), y + 5 * k / (n - 1) - 3) for k, (x, y) in enumerate(back.tolist())]
        v.path(to([(tip[0] + 2, tip[1] + 4)] + seam + [tuple(back[-1])] + back[::-1].tolist()), 0, black, a, closed=True, fill=v.pal.mix(black, edge, .35 * far), fill_a=a)
        v.path(to(front.tolist() + back.tolist()), .5, edge, a, closed=True, fill=tone, fill_a=a)
    wing(1)
    for s in (-1, 1):                                                    # the legs trail behind it
        v.path(to([(-26, 4), (-58, 8 + 1.6 * s), (-88, 9 + 2.4 * s)]), 1.7 * z, black, a, cap=True)
    tube(v, to(curve([(-38, 3), (-14, 3), (12, 0), (27, -3)], 24)), [5 * z, 19 * z, 21 * z, 10 * z], white, a, edge=edge)
    tube(v, to(curve([(20, -1), (42, -4), (62, -10), (75, -14)], 20)), [12 * z, 7 * z, 6 * z, 6.5 * z], white, a)
    tube(v, to(curve([(38, -1), (55, -6), (70, -11)], 16)), [1 * z, 4.5 * z, 5 * z], black, a)
    v.dot(*to([(77, -15)])[0], 5.2 * z, white, a)
    v.path(to([(80, -16), (99, -14.5), (80, -12.5)]), .3, (.55, .55, .42), a, closed=True, fill=(.62, .61, .46), fill_a=a)
    v.path(to([(74, -19), (80, -18.4)]), 3.0 * z, (.82, .10, .10), a, cap=True)
    v.dot(*to([(80.4, -15.6)])[0], 1.0 * z, black, a)
    wing(0)


class Symbol(Work):
    """One real thing that stands for an idea, alive where it lives: a boat on the water, a crane in the sky, a house on a hill, a heart that beats. The scene before it can be folded to it from paper"""
    about = ("a symbol for what is said, one thing alone, a calm moment. After a scene with \"exit\": \"origami NAME\" and the same name here as thing, the real one appears on top of the folded paper. thing (what it stands for): "
             + "; ".join(f"{k} ({v[2]})" for k, v in MEANS.items()) + ". word: what is written below it, or nothing")
    options = dict(thing="sailboat", word="")
    WHATS, what = ["thing"], "thing"

    @classmethod
    def wrong(cls, given):
        out = pictures.Picture.wrong.__func__(cls, given)
        if not out and given.get("thing", "sailboat") not in MEANS:
            out.append(f"symbol: thing is one of {', '.join(MEANS)}")
        if not out and len(given.get("word", "")) > 30:
            out.append("symbol: word has at most 30 characters")
        return out

    @classmethod
    def stands(cls, given):
        return {given.get("thing", "sailboat")}

    def place(self, t):
        """-> x, y, size, turn"""
        home, swing = MEANS[self.thing][1], step(t, 0, 5)
        if home == "water":
            low, rock = (4, .5) if self.thing == "boat" else (23, 1) if self.thing == "duck" else (-6, 1)     # (the boat lies in the water, and is long)
            return 7 * pink(.25 * t, 3), low + 3.2 * rock * math.sin(1.25 * t), 142, .045 * rock * math.sin(1.25 * t + .8)
        if home == "deep":
            return 20 * swing * math.sin(.33 * t), 7 * math.sin(.9 * t), 136, .05 * math.sin(.9 * t + 1)
        if home == "sky":
            return 14 * swing * math.sin(.41 * t), -14 + 9 * math.sin(.7 * t), 168 if self.thing == "crane" else 132, .04 * math.sin(.7 * t + 1)
        if home == "ground":
            return 0, 0, 136, 0
        beat = t * 1.1 % 1
        push = .06 * (math.exp(-((beat - .1) / .05) ** 2) + .6 * math.exp(-((beat - .32) / .06) ** 2)) if self.thing == "heart" else .015 * math.sin(1.3 * t)
        return 0, -6 + 2 * math.sin(.8 * t), 132 * (1 + push), 0

    def thing_at(self, fold, t):
        x, y, size, _ = self.place(max(0.0, t))
        return x, y, size, y + size * self.foot() if MEANS[self.thing][1] in ("water", "ground") else None

    def foot(self):
        """The lower edge of the thing, in parts of its longer side"""
        if self.thing == "boat":
            return .42
        if self.thing == "duck":
            return .295
        s = sign(MEANS[self.thing][0]) if MEANS[self.thing][0] else None
        return s.get_height() / max(s.get_width(), s.get_height()) / 2 if s else .3

    def draw_thing(self, v, t):
        x, y, size, turn = self.place(t)
        code, home, _ = MEANS[self.thing]
        turn += LOOKS.get(self.thing, (False, 0.0))[1]
        if self.part != "thing":
            getattr(self, home)(v, t, y + size * self.foot())
            if self.word:
                v.words(0, 134, self.word, 17, "text", step(t, 3.4, 4.4), bold=True, align=.5, most=330, halo=True)
        if self.part == "rest":
            return
        if self.thing == "boat":
            rowing_boat(v, x, y, size, turn, t, [people.families(9, self.seed, self.audience)[k].member(0, "adult") for k in (1, 4, 6)])
            return
        if code is None:
            return crane(v, x, y, size, .42 * t)
        c = v.c
        c.save()
        if self.thing == "duck":                                         # its feet are under water
            a, b = v.p(x - size, y - size), v.p(x + size, y + size * self.foot())
            c.rectangle(*a, b[0] - a[0], b[1] - a[1])
            c.clip()
        if mirrored(self.thing):
            c.save()                                                     # (it looks to the same side as the paper did)
            mid = v.p(x, y)[0]
            c.transform(cairo.Matrix(-1, 0, 0, 1, 2 * mid, 0))
            show(v, code, x, y, size, turn=-turn)
            c.restore()
        else:
            show(v, code, x, y, size, turn=turn)
        c.restore()

    # ---- where it lives
    def fade(self, x):
        return max(0.0, 1 - (abs(x) / 180) ** 4)

    def sea(self, v, t, top, rows, tone):
        for k in range(rows):
            y = top + 8 * k + .6 * k * k
            some = [(x, y + (1.5 + .35 * k) * math.sin(x / (15 + 2.5 * k) + (1.1 - .05 * k) * t * (-1) ** k + 1.7 * k)) for x in np.linspace(-178, 178, 61)]
            for a, b in zip(some[:-1:2], some[2::2]):
                v.path([a, b], 1.1 + .16 * k, tone, (.62 - .04 * k) * self.fade(a[0]))

    def light(self, v, t, x, y):
        """A small light that goes around: the music plays it"""
        v.spark(x, y, .5 + .3 * math.sin(1.9 * t), .8)

    def water(self, v, t, foot):
        blue = v.pal.mix((.30, .58, .74), "main", .3)
        v.glow(96, -92, 120, .42)
        v.dot(96, -92, 17, (1.0, .86, .58) if v.pal.dark else (1.0, .80, .32), .9)
        self.sea(v, t, 62, 7, blue)
        for k in range(5):                                               # the light on the water
            v.path([(96 - 13 + 2 * k + 4 * pink(.6 * t, k), 70 + 12 * k), (96 + 13 - 2 * k + 4 * pink(.6 * t, 9 + k), 70 + 12 * k)], 1.7, "accent", .45 - .07 * k, cap=True)
        self.light(v, t, 96 + 8 * math.sin(.6 * t), 74 + 5 * math.sin(.9 * t))

    def deep(self, v, t, foot):
        blue = v.pal.mix((.24, .55, .72), "main", .3)
        for k in range(5):
            x = -130 + 62 * k + 9 * pink(.3 * t, k)
            v.path([(x, -140), (x + 26, -140), (x - 26, 120), (x - 74, 120)], 0, blue, 1, closed=True, fill=blue, fill_a=.055)
        self.sea(v, t, -140, 2, blue)
        for k in range(16):
            q = self.chance[4 * k:][:4]
            f = (q[0] + t * (.05 + .05 * q[1])) % 1
            v.path([(-165 + 330 * q[2] + 5 * math.sin(3 * t + 9 * q[3]) + 2.2 * (1 + q[1]) * math.cos(g), 135 - 270 * f + 2.2 * (1 + q[1]) * math.sin(g)) for g in np.linspace(0, TAU, 13)], .9, blue, .75 * math.sin(math.pi * f), closed=True)
        for k in range(9):                                               # weeds
            x = -170 + 340 * (k + self.chance[90 + k]) / 9
            line = [(x + 11 * h * pink(.4 * t, k) + 5 * h * math.sin(5 * h + t + k), 146 - (34 + 34 * self.chance[110 + k]) * h) for h in np.linspace(0, 1, 9)]
            v.path(line, 2.6, v.pal.mix((.22, .52, .36), "background", .25), .9, cap=True)
        self.light(v, t, 120 * math.sin(.4 * t), -96 + 14 * math.sin(.9 * t))

    def sky(self, v, t, foot):
        v.glow(0, -10, 190, .22)
        tone = v.pal.mix("silver", "background", .45)
        for k in range(7):
            q = self.chance[4 * k:][:4]
            f = (q[0] + t * (.012 + .018 * q[1])) % 1
            x, y, big = 210 - 420 * f, -120 + 250 * (k + q[2]) / 7, .6 + .7 * q[1]
            a = .30 * self.fade(x) * math.sin(math.pi * min(1, max(0, f)))
            v.c.push_group()
            for j in range(6):
                v.dot(x + big * (-34 + 14 * j), y - big * 5 * math.sin(math.pi * j / 5) * (1 + q[3]), big * (6 + 7 * math.sin(math.pi * (j + .5) / 6)), tone)
            v.c.pop_group_to_source()
            v.c.paint_with_alpha(a)                                      # (as one body)
        self.light(v, t, 130 * math.cos(.35 * t), -90 + 20 * math.sin(.7 * t))

    def ground(self, v, t, foot):
        green = v.pal.mix((.30, .52, .27), "background", .18 if v.pal.dark else .05)
        v.glow(-104, -92, 120, .40)
        v.dot(-104, -92, 16, (1.0, .86, .58) if v.pal.dark else (1.0, .80, .32), .9)
        for k, (rise, dark) in enumerate(((16, .45), (0, .0))):
            line = [(x, foot - 7 - rise + 14 * (abs(x) / 180) ** 2 * (1 - 1.6 * k * .5) + 5 * (1 - k) * math.sin(x / 38 + 1)) for x in np.linspace(-178, 178, 40)]
            tone = v.pal.mix(green, "background", dark)
            v.path(line + [(178 * math.cos(g), line[-1][1] + (128 - foot) * math.sin(g) ** .8) for g in np.linspace(.02, math.pi - .02, 30)], 0, tone, 1, closed=True, fill=tone, fill_a=1)
        for k in range(44):
            q = self.chance[4 * k:][:4]
            x, y = -168 + 336 * q[0], foot + 4 + 38 * q[1]
            v.path([(x, y), (x + 2.4 * pink(.5 * t, k) + 2 * (q[2] - .5), y - 6 - 6 * q[3])], 1.1, v.pal.mix(green, "text", .22), .8 * self.fade(x))
        self.light(v, t, -104 + 210 * (.5 + .5 * math.sin(.3 * t)), -70 + 12 * math.sin(.9 * t))

    def alone(self, v, t, foot):
        v.glow(0, -6, 165, .50 + .06 * math.sin(1.3 * t))
        for k in range(3):
            g = .35 * t + TAU * k / 3
            v.spark(118 * math.cos(g), -6 + 92 * math.sin(g), .55, .7)


def sheet(path):
    pal, wide, w, h = plain(), 8, 230, 118
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, wide * w, h * math.ceil(len(MEANS) / wide))
    c = cairo.Context(s)
    c.set_source_rgb(*pal["background"])
    c.paint()
    for k, fold in enumerate(MEANS):
        c.save()
        c.translate(w * (k % wide), h * (k // wide))
        v = View(c, pal, w / 2, h / 2, 0, 0, 1, 1)
        m = origami.model(fold)
        origami.paper(v, m, len(m.states), -52, -6, 84, shadow=False, marks=origami.FOLDS[fold][3])
        p = Symbol({"thing": fold}, Rng(1))
        p.part, p.place = "thing", lambda t: (52, -6, 84, 0)
        p.draw_thing(v, 0.0)
        v.words(0, 54, fold, 10, "text", 1, align=.5)
        c.restore()
    s.write_to_png(path)


def test():
    for fold, (code, home, says) in MEANS.items():
        assert fold in origami.FOLDS and home in ("water", "deep", "sky", "ground", "alone") and says, fold
        assert code is None or sign(code) is not None or sign("🙏") is None, fold
    assert Symbol.wrong({"thing": "valley fold"}) and not Symbol.wrong({"thing": "crane", "word": "peace"})
    pal = plain()
    for fold in MEANS:                                                   # each can be drawn, and is seen
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 400, 320)
        p = Symbol({"thing": fold}, Rng(1))
        p.part = "thing"
        p.draw(View(cairo.Context(s), pal, 200, 160, 0, 0, 1, 1), 3.0, .2)
        s.flush()
        assert (np.frombuffer(s.get_data(), np.uint8)[3::4] > 100).sum() > 1500, fold
    seen = {}
    for part in ("all", "rest", "thing"):                                # the parts together are the whole
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 400, 320)
        p = Symbol({"thing": "sailboat"}, Rng(1))
        p.part = part
        p.draw(View(cairo.Context(s), pal, 200, 160, 0, 0, 1, 1), 3.0, .2)
        s.flush()
        seen[part] = s, np.frombuffer(s.get_data(), np.uint8).copy().astype(int)
    c = cairo.Context(seen["rest"][0])
    c.set_source_surface(seen["thing"][0])
    c.paint()
    seen["rest"][0].flush()
    assert abs(np.frombuffer(seen["rest"][0].get_data(), np.uint8).astype(int) - seen["all"][1]).max() <= 3
    print("symbolic all right,", len(MEANS), "folds with a meaning")


if __name__ == "__main__":
    sheet(sys.argv[2]) if sys.argv[1:2] == ["sheet"] else test()
