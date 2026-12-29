"""The picture "origami": a sheet of paper is folded, step by step, into one of 100 common folds: FOLDS. folds.py does it as paper does it.

The same folds take a page away: "exit": "airplane" or "exit": "origami crane" in a scene (stagehands.py). If the next scene begins with {"picture": "origami", "with": {"fold": "crane",
"begin": "folded"}}, the page has become what it needs.

  python3 origami.py              tests
  python3 origami.py sheet FILE   all of them in one image
  python3 origami.py steps NAME FILE
"""
import math
import sys

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from folds import Model, area, b, e, l, model, ray, spin, turn, two
from rng import Rng
from stage import step
from work import Work

R = math.sqrt(.5)

# ---- beginnings that many have in common
KITE = two(e((0, 1), (1, 0), (0, 0)))                                    # its point is below, its shoulders at (.586, -.414)
CONE = two(e((0, -1), (1, 0), (0, 0)))                                   # the same with its point above
THIN = two(e((0, 1), (.4142, 0), (0, 0)))                                # a kite once more
SHAWL = b((0, -1), (0, 1))                                               # a triangle, its point below
ROOF = b((0, 1), (0, -1))                                                # a triangle, its point above
DOORS = two(b((1, 0), (0, 0)))
BLINTZ = two(b((1, 1), (0, 0))) + two(b((1, -1), (0, 0)))
WATER = b((0, -1), (0, 1)) + two(l((0, 0), (1, 1), (1, 0), "r"))         # the waterbomb base: closed above, its points at (1, 1)
FIRST = SHAWL + two(l((0, 0), (.5, .5), (1, 0), "r"))                    # the preliminary base: closed above, open below
LIFT = (0, 1 - R)
BIRD = (FIRST + [s for w in ("t", "u") for s in two(e((0, 1), (.5, .5), (0, 0), "r", w))] + ray(LIFT, 90, (0, 1), "v", "t") + ray(LIFT, 90, (0, 1), "m", "u"))
DART = two(b((R, -1), (0, R - 1)))
PLANE = DART + two(e((0, -1), (R, R - 1), (0, 0)))
HAT = b((0, -1), (0, 1)) + two(b((R, 0), (0, R)))
CLOSED = l((0, -1), (0, 1), (.5, .2), "m")
SHUT = l((0, -1), (0, 1), (-.5, .2), "m")                                # closed along the middle, the left half goes behind


def cap(y, how="m"):
    """What is above y goes away"""
    return l((-1, y), (1, y), (0, y - .01), how)


def foot(y, how="m"):
    return l((-1, y), (1, y), (0, y + .01), how)


def corner(x, y, dx, dy, how="m"):
    """The corners at (x, y) and at the other side: a triangle with the sides dx, dy"""
    return two(l((x - dx, y), (x, y - math.copysign(dy, y)), (x, y), how))


def fan(n):
    return [q for k in range(n - 1) for q in l((-1, 1 - 2 * (k + 1) / n), (1, 1 - 2 * (k + 1) / n), (0, 1.0 - 2 * k / n - .01), "vm"[k % 2])]


# name: (sheet, steps, what it can say, marks that are drawn on the ready one: (x, y, radius) from its middle, in parts of its size)
FOLDS = {}


def add(name, sheet, steps, says, *marks):
    assert name not in FOLDS, name
    FOLDS[name] = (sheet, steps, says, marks)


def eyes(x, y, r=.028, nose=None, size=.035):
    return ((-x, y, r), (x, y, r)) + (((0, nose, size),) if nose is not None else ())


# ---- the folds themselves
add("valley fold", "s", b((0, 1), (0, -.2)), "a first step")
add("mountain fold", "+s", b((0, 1), (0, -.2), "m"), "something is put aside, unseen")
add("book fold", "s", b((-1, 0), (1, 0)), "a book, halves, closing")
add("triangle fold", "d", ROOF, "half of it, simplicity")
add("handkerchief", "s", b((1, 0), (-1, 0)) + b((0, 1), (0, -1)), "quarters, tidiness")
add("shawl", "d", SHAWL + b((1, 0), (-1, 0)), "warmth, halving again")
add("letter fold", "p", foot(1 / 3, "v") + cap(-1 / 3, "v"), "a letter, a message")
add("zigzag fold", "p", foot(1 / 3, "v") + cap(-1 / 3), "a leaflet, a map")
add("cupboard fold", "s", DOORS, "doors, an opening")
add("double cupboard", "s", DOORS + foot(.5, "v") + cap(-.5, "v"), "a window, something closed on all sides")
add("kite fold", "d", KITE, "wind, play, the base of many animals")
add("diamond fold", "d", KITE + two(e((0, -1), (.5858, -.4142), (0, 0))), "a thin diamond, precision")
add("blintz fold", "s", BLINTZ, "all corners meet, agreement, a centre")
add("double blintz", "s", BLINTZ + b((1, 0), (0, 0)) + b((-1, 0), (0, 0)) + b((0, 1), (0, 0)) + b((0, -1), (0, 0)), "concentration, smaller and denser")
add("pleat", "s", foot(.3, "v") + b((0, -.4), (0, .2)), "a step, a stair")
add("accordion", "s", fan(8), "compression, music, a fan that is closed")
add("rolling fold", "s", foot(.6, "v") + foot(.2, "v") + foot(-.2, "v") + foot(-.6, "v"), "a scroll, thrift")
add("inside reverse fold", "d", KITE + SHUT + ray((0, .35), 125, (0, 1), "r"), "a change of direction from within")
add("waterbomb base", "s", WATER, "a tent, a base for more")
add("preliminary base", "d", FIRST, "potential: from it come the crane, the frog and the lily")
add("bird base", "d", BIRD, "nearly there, preparation")
add("balloon base", "s", WATER + two(b((1, 1), (0, 0), "v", "t")) + two(b((1, 1), (0, 0), "m", "u")), "something that will be blown up")
# ---- planes
add("dart plane", "p", PLANE + spin(90), "flight, speed, a launch, a message that is sent")
add("glider", "+p", two(b((R, -1), (0, R - 1), "m")) + cap(-.62) + turn(), "calm flight, a long way with little power")
add("arrow plane", "p", PLANE + two(e((0, -1), (.4142, 0), (0, 0))) + turn(), "speed, a target")
add("delta plane", "+s", two(e((0, -1), (1, -1), (.75, 1), "m")) + turn(), "a wing, technology")
add("stunt plane", "p", cap(-.6, "v") + two(b((R, -.6), (0, R - .6))) + turn(), "play, loops, trying something")
add("rocket", "+p", two(b((R, -1), (0, R - 1), "m")) + two(l((.34, -1), (.40, 1), (.6, 0), "m")) + two(l((.40, .5), (.18, 1.0), (.4, 1), "m")), "a launch, space, an ambitious plan", (0, -.18, .06))
# ---- things
add("house", "+s", two(l((0, -1), (1, -.25), (1, -1), "m")) + foot(.7), "home, shelter, a town", (0, .28, .07))
add("barn", "+s", corner(1, -1, .55, .65) + foot(.6), "a farm, storage", (0, .22, .09))
add("church", "+p", two(b((R, -1), (0, R - 1), "m")) + two(l((.36, -1), (.36, 1), (.6, .5), "m")), "a village, a tower", (0, -.22, .045))
add("tent", "d", ROOF + two(b((1, 0), (.45, 0), "m")), "camping, a short stay, nomads")
add("paper hat", "p", HAT + l((-1, R), (1, R), (.5, 1), "v", "t") + l((-1, R), (1, R), (.5, 1), "m", "u"), "a hat, play, a painter")
add("helmet", "d", SHAWL + two(b((1, 0), (0, 1))) + two(b((.01, .99), (.55, -.12), "v", "t")) + b((0, 1), (0, .18), "v", "t") + b((0, 1), (0, .1), "m"), "protection, courage, the samurai")
add("witch hat", "d", CONE + b((0, 1), (0, .1), "m") + foot(.42, "v"), "autumn, a spell, a mystery")
add("sailboat", "d", ROOF + l((-1, -.25), (1, -.25), (0, 0), "v", "t"), "a journey, wind, setting out")
add("boat", "d", SHAWL + foot(.42), "a boat, a crossing, trade")
add("cup", "d", ROOF + b((1, 0), (-.4142, -.5858)) + b((-1, 0), (.4142, -.5858)) + ray((0, -.5858), 90, (0, -.95), "v", "t") + ray((0, -.5858), 90, (0, -.95), "m", "u"), "drinking, sharing, a simple tool")
add("envelope", "d", two(b((1, 0), (0, 0))) + b((0, 1), (0, -.08)) + b((0, -1), (0, .14)), "a letter, news, a secret, mail")
add("letter with a seal", "p", b((0, 1), (0, -.35)) + two(b((R, -1), (0, R - 1))) + cap(-.35, "v"), "an old letter, a confidential message", (0, .10, .05))
add("wallet", "s", cap(-.5, "v") + foot(.5, "v") + two(b((1, 0), (0, 0), "m")), "money, saving")
add("picture frame", "s", BLINTZ + [q for x, y in ((1, 1), (-1, 1), (1, -1), (-1, -1)) for q in b((.02 * x, .02 * y), (.48 * x, .48 * y), "v", "t")], "a picture, a memory, attention")
add("fortune teller", "s", BLINTZ + turn() + b((1, 0), (0, 0)) + b((-1, 0), (0, 0)) + b((0, 1), (0, 0)) + b((0, -1), (0, 0)) + turn(), "the future, chance, a children's game")
add("bookmark", "d", ROOF + b((0, -1), (0, 0), "v", "t") + two(b((1, 0), (0, -1))), "reading, coming back to a place")
add("shirt", "p", two(b((R, 0), (.18, 0))) + cap(-.82) + two(b((.4445, -.82), (.03, -.52))) + foot(.25), "clothes, work, a gift for a father")
add("tie", "d", CONE + two(e((0, -1), (.4142, 0), (0, 0))) + cap(-.55) + turn(), "formality, an office")
add("skirt", "+s", cap(-.7, "v") + two(l((.30, -.7), (.80, 1), (1, 0), "m")), "clothes, a dance")
add("gem", "+d", cap(-.55) + two(l((.72, -1), (.72, 1), (1, 0), "m")), "value, something precious")
add("ice cream", "d", KITE + b((0, -1), (0, -.62), "m"), "summer, a treat")
add("pizza slice", "+d", two(e((0, 1), (1, 0), (0, 0), "m")) + cap(-.42) + cap(-.30, "v"), "sharing, a part of the whole", (-.12, -.12, .05), (.13, -.05, .05), (0, .16, .05))
add("lamp", "+s", foot(.3) + two(l((.30, -1), (1, .3), (1, -1), "m")), "light, evening, an idea at home")
add("lantern", "s", DOORS + corner(.5, 1, .25, .35) + two(l((.25, -1), (.5, -.65), (.5, -1), "m")), "light, a festival")
add("bucket", "+s", cap(-.6, "v") + two(l((1, -.6), (.55, 1), (1, 1), "m")), "water, work, bringing something")
add("flower pot", "+s", cap(-.45, "v") + two(l((1, -.45), (.5, 1), (1, 1), "m")) + foot(.55), "care, a garden")
add("parcel", "s", foot(.5, "v") + cap(-.5, "v") + two(l((.7, -1), (.7, 1), (1, 0), "v")), "something packed, a delivery, a gift")
add("fan", "s", fan(12) + l((0, -2), (0, 2), (-.5, -.9), "m"), "a breeze, summer, elegance")
add("crown", "p", HAT + ray((0, R), 90, (.5, 1), "v", "t") + ray((0, R), 90, (.5, 1), "m", "u"), "a king for a day, a birthday", (0, -.06, .04))
add("check mark", "r", ray((0, .35), 135, (0, 1)) + spin(35), "done, a yes, a success")
add("corner sign", "r", ray((0, 0), 135, (0, 1)), "a turn, a new direction")
add("arrow", "+s", two(b((1, -1), (0, 0), "m")) + two(l((.36, .0), (.36, 1), (1, .5), "m")), "a direction, this way, up")
add("star point", "d", CONE + b((0, 1), (0, -.3), "m") + turn(), "one ray of a star")
add("mountain", "d", ROOF + b((0, -1), (0, -.35), "v", "t"), "a mountain with snow, a goal, effort")
add("notebook", "p", b((-R, 0), (R, 0)) + l((.60, -1), (.60, 1), (R, 0), "v", "t"), "notes, learning, a diary")
add("menu card", "s", two(b((1, 0), (.02, 0))) + two(b((.02, -1), (.49, -.55), "v", "t")), "an invitation, a dinner, a choice")
# ---- plants
add("tulip", "d", ROOF + b((1, 0), (.42, -.84)) + b((-1, 0), (-.42, -.84)), "spring, a greeting, love")
add("leaf", "+d", two(e((0, 1), (1, 0), (0, 0), "m")) + two(e((0, -1), (.5858, -.4142), (0, 0), "m")), "growth, autumn, nature")
add("fir tree", "d", CONE + b((0, 1), (0, -.1), "m") + b((0, -.1), (0, .75), "m", "u") + turn(), "winter, a forest")
add("acorn", "d", KITE + cap(-.4142, "v") + two(l((.45, -.5), (.18, 1), (.58, -.4), "m")) + foot(.72), "a small beginning of something large")
add("strawberry", "d", KITE + cap(-.60, "m") + foot(.75), "summer, sweetness", (-.12, .02, .015), (.10, -.02, .015), (.0, .14, .015), (-.02, .30, .015), (.12, .14, .015), (-.14, .16, .015))
add("carrot", "d", KITE + THIN + b((0, -1), (0, -.75), "m"), "a garden, food, a reward")
add("lily bud", "d", FIRST + two(e((0, 1), (.5, .5), (0, 0), "v", "t")) + two(e((0, 1), (.5, .5), (0, 0), "m", "u")), "purity, something about to open")
add("lotus", "s", BLINTZ + [q for x, y in ((1, 1), (-1, 1), (1, -1), (-1, -1)) for q in b((.02 * x, .02 * y), (.66 * x, .66 * y), "v", "t")], "calm, meditation, opening")
add("tree", "+s", corner(1, -1, .75, .9) + corner(1, 1, .72, .5), "a tree, shade, age")
# ---- animals
add("dog", "d", SHAWL + two(l((.45, 0), (.70, .45), (1, 0))) + b((0, 1), (0, .72), "m"), "loyalty, a friend, a family", *eyes(.13, 0, nose=.24, size=.045))
add("cat", "d", SHAWL + cap(.10) + two(b((.90, .10), (.44, -.22))), "independence, comfort", *eyes(.13, .02, nose=.18, size=.025))
add("fox", "d", SHAWL + two(b((1, 0), (.60, -.42))), "cleverness, a forest", *eyes(.13, -.02, nose=.46))
add("wolf", "d", SHAWL + two(e((0, 1), (1, 0), (.18, 0))), "danger, the wild, a pack", *eyes(.10, .0, nose=.45))
add("rabbit", "d", SHAWL + foot(.70) + two(ray((0, .82), 32, (1, 0))), "speed, spring, shyness", *eyes(.08, .22, .022, .36, .022))
add("bear", "+s", two(b((1, -1), (.62, -.62))) + corner(1, 1, .5, .5) + foot(.8, "v"), "strength, a forest, a toy", *eyes(.16, -.08, .035, .16, .05))
add("panda", "+s", two(b((1, -1), (.45, -.45))) + corner(1, 1, .55, .55), "rarity, protection of nature", *eyes(.17, .02, .07, .20))
add("koala", "+s", two(b((1, -1), (.30, -.72))) + corner(1, 1, .6, .7), "sleep, slowness, Australia", *eyes(.20, .0, .03, .12, .07))
add("pig", "+s", two(b((1, -1), (.40, -.60))) + corner(1, 1, .4, .4) + foot(.45, "v"), "luck, saving, a farm", *eyes(.18, -.08), (-.05, .32, .03), (.05, .32, .03))
add("cow", "+s", two(b((1, -1), (.78, -.45))) + two(l((1, -.3), (.55, 1), (1, 1), "m")) + foot(.55, "v"), "milk, a farm, patience", *eyes(.20, -.08), (-.08, .32, .025), (.08, .32, .025))
add("mouse", "d", SHAWL + two(b((1, 0), (.36, -.12))) + two(l((.52, 0), (.12, .9), (.6, .45), "m")), "something small, quiet, a home", *eyes(.10, .10, nose=.46))
add("elephant", "s", two(l((.5, -1), (.62, 1), (1, 0))) + corner(.5, 1, .28, 1.0), "memory, size, slowness", *eyes(.12, -.12))
add("frog face", "+s", b((0, 1), (0, -1), "m") + two(l((1, -.35), (.6, 0), (1, 0), "m")) + two(l((.60, -1), (1, -.55), (1, -1), "m")), "a pond, rain, a leap", (-.24, -.20, .07), (.24, -.20, .07), (0, .08, .02))
add("frog", "s", WATER + two(b((1, 1), (.42, -.30), "v", "t")), "a leap, a pond, a sudden idea", *eyes(.05, -.22, .022))
add("owl", "+d", two(b((1, 0), (.08, 0))) + b((0, -1), (0, -.30)) + b((0, 1), (0, .55), "m"), "night, wisdom, learning", *eyes(.18, -.12, .07))
add("penguin", "d", two(e((0, -1), (1, 0), (.25, .4))) + b((0, 1), (0, .45), "m") + b((0, -1), (0, -.62)), "cold, the south, a comic walk", *eyes(.05, -.30, .018))
add("chick", "+d", CONE + b((0, -1), (0, -.3)) + b((0, -.3), (0, -.75), "v", "t") + b((0, 1), (0, .2), "m"), "birth, spring, something new", *eyes(.10, -.12, .025))
add("swan", "+d", CONE + SHUT + ray((0, -.05), 42, (0, -1), "r") + ray((.70, -.17), 40, (.94, -.15), "r") + spin(-90), "beauty, a lake, a change from ugly to beautiful")
add("duck", "+d", CONE + SHUT + ray((0, -.45), 38, (0, -1), "r") + spin(-90), "a pond, everyday life")
add("goose", "+d", CONE + SHUT + ray((0, -.2), 25, (0, -1), "r") + ray((.52, -.60), 20, (.60, -.70), "r") + spin(-90), "a journey to the south, autumn, a flock")
add("crow", "d", SHAWL + SHUT + ray((.62, 0), 200, (1, 0), "r"), "a bird in the city, a message")
add("dove", "d", SHAWL + b((0, 1), (0, -.35)) + SHUT + ray((.72, 0), 205, (1, 0), "r"), "peace, home, a letter")
add("parrot", "d", KITE + SHUT + ray((0, .55), 130, (0, 1), "r") + spin(180), "colors, talking, repeating")
add("fish", "s", WATER + two(l((.25, .25), (.45, 1), (1, 1), "v", "t")) + spin(-90), "water, freedom, a school", (-.22, -.06, .025))
add("tropical fish", "d", two(b((1, 0), (0, .62))) + spin(90), "a reef, colors", (.28, -.06, .025))
add("whale", "d", KITE + cap(-.4142, "v") + SHUT + ray((0, .60), 118, (0, 1), "r") + spin(90), "the sea, size, slowness", (.30, .02, .018))
add("shark", "d", KITE + SHUT + spin(-90), "danger, hunting, a law of nature", (.30, -.06, .018))
add("seal", "d", CONE + SHUT + ray((0, -.35), 30, (0, -1), "r") + ray((0, .72), 120, (0, 1), "r") + spin(-75), "the coast, play")
add("turtle", "s", BLINTZ + two(b((.98, 0), (.62, 0), "m")) + b((0, 1), (0, .72), "m"), "slowness, a long life, protection")
add("ladybug", "+s", corner(1, -1, .60, .60) + corner(1, 1, .60, .75) + cap(-.66, "v"), "luck, summer, a small beautiful moment", *eyes(.20, -.08, .055), *eyes(.16, .24, .055))
add("cicada", "d", ROOF + two(b((1, 0), (0, -1))) + two(b((.02, -.96), (.42, -.04), "v", "t")) + b((0, -1), (0, -.10), "v", "t") + cap(-.42, "v") + two(l((.18, -.42), (.36, 0), (.6, -.40), "m")), "the sound of summer, heat")
add("butterfly", "s", WATER + b((0, 0), (0, .80), "m") + two(b((1, 1), (.80, .62), "v", "t")) + spin(180), "change, lightness, a short life")
add("bat", "s", b((0, -1), (0, 1)) + two(l((.18, 0), (1, .45), (1, 0), "m")) + two(l((.30, 1), (1, .55), (1, 1), "m")), "night, an echo, a cave", *eyes(.05, -.18, .018))
add("crane", "d", BIRD + ray((0, .34), 104, (.005, .97), "r", "t") + ray((0, .34), 256, (-.005, .97), "r", "t") + ray((.245, -.12), 72, (.3098, -.2427), "r", "t"), "peace, hope, patience, a thousand wishes")
add("snake", "r", ray((0, .3), 125, (0, 1)) + ray((0, -.4), 60, (0, -1)), "a turn, danger, renewal", )
add("heart", "d", b((0, -1), (0, 0)) + b((0, 1), (0, -.5)) + two(e((0, .25), (1, .25), (0, -1))) + two(b((.25, -.75), (.25, -.60), "m", "u")) + two(b((.625, -.375), (.52, -.27), "m", "u")), "love, care, thanks")


# how the screen itself is folded away (stagehands.py)
PAGES = {
    "page to airplane": ("+w", two(b((.5625, -1), (0, -.4375))) + two(e((0, -1), (.5625, -.4375), (0, 0))) + CLOSED + l((-.11, -1), (-.11, 1), (-.5, 1), "v", "t") + l((-.11, -1), (-.11, 1), (-.5, 1), "m", "u"))}


def square(left, right):
    """A page that goes from -left to right and is 2 high: its sides are folded behind, and a square stays"""
    return Model("+", [q for s, far in ((-1, left), (1, right)) if far > 1.001 for q in l((s, -1), (s, 1), (s * far, 0), "m")], [(-left, -1), (right, -1), (right, 1), (-left, 1)])


class Origami(Work):
    """A sheet of paper is folded step by step into one of 100 common origami folds, such as crane, dart plane, sailboat, house, heart, fox or envelope"""
    about = ("patience, transformation, much from little, precision, craft, Japan, a plan that is carried out step by step, a gift, a wish, a message (dart plane, envelope), home (house), peace (crane). fold: one of: "
             + ", ".join(FOLDS) + ". begin: sheet (it is folded before our eyes) or folded (it is ready, and is unfolded again at the end: good after a scene with \"exit\": \"origami ...\")")
    options = dict(fold="crane", begin="sheet")
    WHATS, what = ["origami"], "origami"

    @classmethod
    def wrong(cls, given):
        out = pictures.Picture.wrong.__func__(cls, given)
        if not out and given.get("fold", "crane") not in FOLDS:
            out.append(f"origami: fold is one of {', '.join(FOLDS)}")
        if not out and given.get("begin", "sheet") not in ("sheet", "folded"):
            out.append("origami: begin is sheet or folded")
        return out

    @classmethod
    def stands(cls, given):
        return {given.get("fold", "crane")} if given.get("begin") == "folded" else set()

    def thing_at(self, fold, t):
        return 0, -6 + 2.5 * math.sin(.9 * t), 210.0, None

    def draw(self, v, t, u):
        if self.part == "rest":
            return
        t = max(0.0, t)
        self.p = p = min(1.0, t / self.seconds)
        m = model(self.fold)
        n = len(m.states)
        if self.begin == "folded":
            x = n * (1 - step(p, .55, .92) ** 1.0) if p > .55 else n
        else:
            x = n * min(1.0, max(0.0, (p - .06) / .70))
        paper(v, m, x, 0, -6 + 2.5 * math.sin(.9 * t), 210.0, .02 * math.sin(.6 * t), marks=FOLDS[self.fold][3])
        v.tick(x, 0, 0, "card", .8, height=.6)


def colors_of(pal):
    front = pal.mix("accent", "text", .06)
    back = pal.mix((.97, .95, .90), front, .10)
    return front, back


def size_of(m, size, x):
    """How many units of the picture one unit of the sheet has, so that what one has after x steps is at most size large"""
    n = len(m.states)
    k = min(n, int(x))
    f = x - k
    s0, s1 = m.box(k)[1], m.box(min(n, k + 1))[1]
    return size / max(math.exp((1 - f) * math.log(s0) + f * math.log(s1)), 1.05)         # (small ones are not blown up without a limit)


def printed(v, image, line, m, a):
    """Paints a facet with the picture that is on the sheet. m: 2 x 3, from the sheet to v"""
    surface, to_sheet = image
    c = v.c
    c.save()
    for k, q in enumerate(line):
        (c.line_to if k else c.move_to)(*v.p(*q))
    c.close_path()
    c.clip()
    o = v.p(0, 0)
    c.transform(cairo.Matrix(v.z, 0, 0, v.z, *o))
    for q in (m, to_sheet):
        c.transform(cairo.Matrix(q[0][0], q[1][0], q[0][1], q[1][1], q[0][2], q[1][2]))
    c.set_source_surface(surface, 0, 0)
    c.paint_with_alpha(a * v.a)
    c.restore()


def paper(v, m, x, ox, oy, size, w=0.0, marks=(), a=1.0, image=None, shadow=True, z=None, base=None, pin=False):
    """The model m after x steps, drawn at (ox, oy), at most size large, or z times as large as its sheet. image: (a cairo surface, 2 x 3 from its pixels to the sheet, how much of
    it is seen), printed on the side that is up in the beginning, on paper of the color base. pin: the origin of the sheet stays at (ox, oy), and not the middle of what one has"""
    n = len(m.states)
    k = min(n, int(x))
    f = x - k
    f = f * f * (3 - 2 * f)
    (c0, s0), (c1, s1) = m.box(k), m.box(min(n, k + 1))
    centre = np.zeros(2) if pin else c0 + (c1 - c0) * f
    wide = math.exp((1 - f) * math.log(s0) + f * math.log(s1))
    z = z or size_of(m, size, k + f)
    cs, sn = math.cos(w) * z, math.sin(w) * z
    front, back = colors_of(v.pal)
    dark = (.05, .04, .06)
    if shadow:
        v.glow(ox, oy, .85 * size, .32 * a)
    for at, mat, up, face, high in m.at(k + f):
        q = (at @ mat[:, :2].T + mat[:, 2] - centre) @ np.array([[cs, sn], [-sn, cs]]) + (ox, oy)
        line = [tuple(p) for p in q]
        lift = 1.4 + 11 * high
        v.path([(px + .5 * lift, py + lift) for px, py in line], 0, dark, a, closed=True, fill=dark, fill_a=.16 * a)
        color = front if up else back
        page = image and up == m.up
        if page:
            color = v.pal.mix(color, base, image[2])
        color = v.pal.mix(color, dark, .10 + .34 * (1 - face) if high else .10 * (not up))
        v.path(line, .7, v.pal.mix(color, dark, .38), a, closed=True, fill=color, fill_a=a)
        if page and image[2] > .01:
            r = np.array([[cs, -sn], [sn, cs]])
            printed(v, image[:2], line, np.c_[r @ mat[:, :2], r @ (mat[:, 2] - centre) + (ox, oy)], a * image[2] * (1 - .4 * (1 - face) * (high > 0)))
    if marks and x >= n:
        for mx, my, r in marks:
            px, py = mx * wide * z, my * wide * z
            v.dot(ox + px, oy + py, r * wide * z, dark, a)


def sheet(path, names=None, steps=None):
    import colors
    import stage
    names = names or list(FOLDS)
    some = [(q, None) for q in names] if steps is None else [(steps, k) for k in np.arange(0, len(model(steps).states) + .01, .5)]
    wide, W, H = 12, 125, 118
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W * wide, H * math.ceil(len(some) / wide))
    stage.W, stage.H = s.get_width(), s.get_height()
    c, pal = cairo.Context(s), stage.Palette(colors.scheme("deep-water"))
    c.set_source_rgb(*pal["background"])
    c.paint()
    for i, (name, x) in enumerate(some):
        v = stage.View(c, pal, (i % wide + .5) * W, (i // wide + .46) * H, 0, 0, 1, 1)
        try:
            paper(v, model(name), len(model(name).states) if x is None else x, 0, 0, 84, marks=FOLDS[name][3], shadow=False)
        except ValueError as err:
            print(name, err)
        c.set_source_rgb(1, 1, 1)
        c.move_to((i % wide) * W + 4, (i // wide + 1) * H - 5)
        c.set_font_size(10)
        c.show_text(name if x is None else f"{x:g}")
    s.write_to_png(path)


def test():
    bad = 0
    for name, (kind, steps, *_) in {**FOLDS, **PAGES}.items():
        try:
            m = Model(kind, steps)
        except ValueError as err:
            print(f"{name}: {err}")
            bad += 1
            continue
        if m.wrong:
            print(f"{name}: {'; '.join(m.wrong)}")
            bad += 1
    print(len(FOLDS), "folds,", bad, "impossible")
    assert not bad and len(FOLDS) >= 100
    # nothing is stretched: each facet has its size, and all together are the sheet; also while it is folded they hold together
    for name in ("crane", "swan", "page to airplane", "heart"):
        m = model(name)
        for x in np.arange(0, len(m.states) + .01, .25):
            some = m.at(float(x))
            assert abs(sum(area(q[0]) for q in some) - area(m.sheet)) < 1e-4, (name, x)
            if x % 1 == 0:
                assert all(abs(abs(np.linalg.det(q[1][:, :2])) - 1) < 1e-9 for q in some)
        assert np.allclose(np.sort([q.at.mean(0)[0] for q in m.states[0][3]]), np.sort([q[0].mean(0)[0] for q in m.at(1.0 - 1e-9)]))
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for given in (dict(fold="crane"), dict(fold="dog", begin="folded")):
            q = Origami(given, Rng(5))
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 24):
                    q.draw(v, float(t), .5)
    assert Origami.wrong({}) == [] and Origami.wrong(dict(fold="ship")) and Origami.wrong(dict(begin="x"))
    print("origami all right")


if __name__ == "__main__":
    if sys.argv[1:2] == ["sheet"]:
        sheet(sys.argv[2])
    elif sys.argv[1:2] == ["steps"]:
        sheet(sys.argv[3], steps=sys.argv[2])
    else:
        test()
