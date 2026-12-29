"""Two pictures of people who do something with all of their body.

gathering   fireplace     people sit around it, and somebody tells
            fire_dance    people dance around a fire, others drum: the dance has their beat, and the drums are heard (ticks.py)
            library       a book is taken from the shelf; when it opens, others begin to shine
            university    a lecture; one after another understands, and in the end the caps fly
            soup          two on a log cook in a kettle over an open fire; each thing that goes in changes it, and in the end they eat, close together
            round_table   eight come from both sides and sit down; no place is the first, the heads are level, each has the same time, and what each gives is joined to all
performer   ballerina     turns faster when she or he pulls the arms in: the angular momentum stays
            conductor     beats four to the bar; the orchestra shines with what really sounds in the film (heard.py)
            singer, violinist   the sound of the film goes out from them. Under the violin its string: a corner runs around, as H. Helmholtz saw it
            songwriter    a song is written: notes come, some are moved to a better place
            juggler       three balls, then five: free fall, and the timing obeys Shannon's theorem of juggling
            magician      cards, a rabbit, a dove, and nobody there
            cyclist       power against gravity and air: slow up the hill, fast down
            applause      each one claps for themselves, until all fall into one beat: coupled oscillators (Kuramoto; found in real applause by Z. Neda and others, 2000)
            falconer      a hawk circles, stoops and lands on the glove, and is let go again

  python3 performers.py       tests
"""
import contextlib
import functools
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box, person
from rng import Rng
from stage import step
from work import Gesture, mid, put

TAU = 2 * math.pi


def joint(a, c, long, side):
    """Two bones of the same length from a towards c: -> (the joint between them, where the end is)"""
    dx, dy = c[0] - a[0], c[1] - a[1]
    d = max(1e-6, math.hypot(dx, dy))
    most = 1.999 * long
    if d > most:
        dx, dy, d = dx * most / d, dy * most / d, most
        c = a[0] + dx, a[1] + dy
    if isinstance(side, tuple):                                          # it hangs towards this direction; between the two it comes towards us, and looks shorter
        side = max(-1.0, min(1.0, 2.5 * (dx * side[1] - dy * side[0]) / d))
    out = math.sqrt(max(0.0, long * long - d * d / 4)) * side
    return ((a[0] + c[0]) / 2 - dy / d * out, (a[1] + c[1]) / 2 + dx / d * out), c


def body(v, hip, h, coat, who, hands, feet, lean=0.0, face=1.0, turn=.3, knees=(-1, -1), elbows=((-.45, .9), (.45, .9)), nod=0.0, away=0.0, child=False, dress=None, legs=None, a=1.0, back=(), mouth=0.0):
    """Somebody with joints, h high. hands and feet: where they are (the far one first); lean: of the back, to the right; face: where they look, -1 .. 1;
    turn: how much of the shoulders is seen; back: hands that are behind the body; away: 1 is seen from behind. -> the places of head, neck and hands"""
    skin, hair, style = who
    if v.pal.dark and sum(hair) < 1:
        hair = v.pal.mix(hair, "silver", .30)
    dark, sleeve = legs or v.pal.mix(coat, (0, 0, 0), .45), v.pal.mix(coat, (0, 0, 0), .16)
    r = h * (.105 if child else .080)
    s, c = math.sin(lean), math.cos(lean)
    up = lambda d, x=0.0: (hip[0] + d * s * h + x * c * h, hip[1] - d * c * h + x * s * h)
    neck = up(.30)
    head = (neck[0] + (r + .035 * h) * math.sin(lean + nod) + .015 * h * face, neck[1] - (r + .035 * h) * math.cos(lean + nod))
    out, elbow = [], []
    for k, q in enumerate(hands):
        shoulder = up(.265, (-1, 1)[k] * .085 * turn)
        e, end = joint(shoulder, q, .172 * h, elbows[k])
        out.append(end)
        elbow.append((shoulder, e, end))

    def arm(k):
        v.path(elbow[k], .058 * h, sleeve, a, cap=True)
        v.dot(*elbow[k][2], .032 * h, skin, a)
    for k, q in enumerate(feet):
        top = up(0, (-1, 1)[k] * .04 * max(.3, turn))
        e, end = joint(top, q, .2435 * h, knees[k])
        v.path([top, e, end], .078 * h, dark, a, cap=True)
        way = face if abs(face) > .3 else (-1, 1)[k] * .5
        if dress is None or dress != "tutu":
            v.path([end, (end[0] + .05 * h * way, end[1])], .045 * h, v.pal.mix(dark, (0, 0, 0), .4), a, cap=True)
    for k in back:
        arm(k)
    wide = .105 * h * (.72 + .5 * turn)
    v.path([up(.24), up(.02)], 1.55 * wide, coat, a, cap=True)
    if dress == "skirt":
        v.path([up(.06, -.05), up(.06, .05), (hip[0] + .13 * h, hip[1] + .30 * h), (hip[0] - .13 * h, hip[1] + .30 * h)], 0, coat, 1, closed=True, fill=sleeve, fill_a=a)
    v.path([neck, mid(neck, head, .6)], .05 * h, v.pal.mix(skin, (0, 0, 0), .10), a, cap=True)
    hx, hy = head
    bx, by = hx - .30 * r * face, hy - .18 * r
    if style != "bald":
        if style == "long":
            v.path([(bx - .3 * r * face, by + .2 * r), (bx - .7 * r * face - .3 * r * s, by + 1.5 * r)], 1.25 * r, hair, a, cap=True)
        if style == "bun":
            v.dot(bx - .55 * r * face, by - .85 * r, .5 * r, hair, a)
        if style == "curls":
            for k in range(9):
                w = math.pi * (.92 + 1.16 * k / 8)
                v.dot(bx + r * 1.02 * math.cos(w), by + .92 * r * math.sin(w), .46 * r, hair, a)
        v.dot(bx, by, 1.10 * r, hair, a)
    v.dot(hx, hy, r, skin, a)
    if away > 0 and style != "bald":
        v.dot(hx, hy - .1 * r, 1.04 * r, hair, a * away)
    if mouth > .05 and away < .5:
        v.dot(hx + .35 * r * face, hy + .42 * r, r * (.10 + .24 * min(1, mouth)), (.35, .08, .08), a)
    for k in range(len(hands)):
        if k not in back:
            arm(k)
    return dict(head=head, neck=neck, hands=out, elbows=[q[1] for q in elbow], r=r, up=up)


@contextlib.contextmanager
def window(v, w=366, h=286, r=26):
    """What is drawn inside is seen through a window with round corners"""
    v.c.save()
    v.c.new_path()
    for q in box(0, 0, w, h, r):
        v.c.line_to(*v.p(*q))
    v.c.close_path()
    v.c.clip()
    try:
        yield
    finally:
        v.c.restore()


def indoors(pal):
    """The palette for a view that has a light of its own: in a film on light paper the same hues before a dark background, else a glow would be ink and snow black. A dark film keeps its palette"""
    if pal.dark:
        return pal
    if not hasattr(pal, "indoors"):
        import colors
        import stage
        code = lambda c: "".join(f"{round(255 * min(1, max(0, q))):02X}" for q in c)
        pal.indoors = stage.Palette(colors.scheme(dict(background=code(pal.mix(pal.mix("text", "main", .20), (0, 0, 0), .45)), main=code(pal.mix("main", (1, 1, 1), .22)), accent=code(pal.mix("accent", (1, 1, 1), .22)))))
    return pal.indoors


@contextlib.contextmanager
def lit(v):
    """What is drawn inside has the palette of a place with its own light"""
    old, v.pal = v.pal, indoors(v.pal)
    try:
        yield
    finally:
        v.pal = old


@contextlib.contextmanager
def view(v):
    """A window, and behind it a place with its own light"""
    with window(v), lit(v):
        yield


def flicker(t, k=0.0):
    """1/f, about -1 .. 1"""
    return sum(math.sin(TAU * f * t + 2.4 * k * i + i * i) / i for i, f in enumerate((.7, 1.5, 3.1, 6.3), 1)) / 1.5


def fire(v, x, y, wide, high, t, chance, sparks=18):
    """A fire whose foot is at (x, y)"""
    glow = 1 + .16 * flicker(t)
    v.glow(x, y - .3 * high, 2.3 * high, .42 * glow)
    v.glow(x, y - .25 * high, 1.2 * high, .55 * glow)
    for w in (-.5, .45, -.15, .2):
        v.path([(x - .62 * wide * math.cos(w), y + 2 - .5 * wide * math.sin(w)), (x + .62 * wide * math.cos(w), y + 2 + .5 * wide * math.sin(w) * .3)], .13 * wide, v.pal.mix((.30, .18, .10), "accent", .10), 1, cap=True)
    for size, color, alpha in ((1.0, v.pal.mix("accent", (.85, .20, .05), .45), .75), (.72, "accent", .85), (.45, v.pal.mix("accent", (1, .90, .45), .75), .95)):
        for k in range(5):
            place = (k - 2) / 2
            tall = size * high * (1 - .42 * place * place) * (.80 + .28 * flicker(t * 1.15, 3 * k + 7 * size))
            foot, broad = x + place * .36 * wide * size ** .5, .30 * wide * size
            sway = lambda q: q * q * (.20 * wide * flicker(.8 * t - .5 * q, k + 5) - .20 * wide * place)
            left = [(foot + sway(q) - broad * (1 - q) ** .75 * (.35 + 1.7 * q * (1 - q)) , y - tall * q) for q in np.linspace(0, 1, 9)]
            right = [(foot + sway(q) + broad * (1 - q) ** .75 * (.35 + 1.7 * q * (1 - q)), y - tall * q) for q in np.linspace(1, 0, 9)]
            v.path(left + right, 0, color, 1, closed=True, fill=color, fill_a=alpha)
    for k in range(sparks):
        f = (t * (.22 + .2 * chance[k]) + chance[k + 40]) % 1
        v.dot(x + (chance[k + 80] - .5) * wide + 12 * f * flicker(.5 * t, k), y - .5 * high - 1.9 * high * f, 1.1 * (1 - .6 * f), v.pal.mix("accent", "text", .4), math.sin(math.pi * f))


def struck(t, times, lap):
    """How many strokes until t, when they come at these times of each lap; between two it grows evenly, so that each falls on its whole number"""
    n, f = divmod(t, lap)
    at = [times[-1] - lap, *times, times[0] + lap]
    return n * len(times) + float(np.interp(f, at, range(len(at))))


def tapped(t, times, lap):
    """0 .. 1: the hand is up between two strokes, and falls fast"""
    f = struck(t, times, lap) % 1
    return math.sin(math.pi * f ** 1.8)


# ------------------------------------------------------------------ laws
def cascade(ball, t, balls, beat, dwell, hands, drop, g):
    """Where a ball is, in a cascade of an odd number: each beat one hand throws, by turns. -> (x, y above the hands, caught 0/1). hands: half the distance
    between them; drop: how far the hands sink while they hold a ball; g in units/s^2"""
    lap = balls * beat                                                   # from one throw of this ball to its next
    n, s = divmod(t - ball * beat, lap)
    fly = lap - dwell
    side = -1 if (ball + n * balls) % 2 == 0 else 1
    inner, outer = .45 * hands, hands
    if s < fly:
        f = s / fly
        return side * inner + (-side * outer - side * inner) * f, .5 * g * s * (fly - s), 0
    f = (s - fly) / dwell
    return -side * (outer + (inner - outer) * f), -drop * math.sin(math.pi * f), 1


def holding(side, t, balls, beat, dwell, hands, drop):
    """Where a hand is: with its ball, or on its way to the next"""
    inner, outer = .45 * hands, hands
    first = 0 if side < 0 else beat                                      # its throws are at first + 2 k beat
    s = (t - first) % (2 * beat)
    free = 2 * beat - dwell
    if s < free:
        return side * (inner + (outer - inner) * step(s / free, 0, 1)), 0.0
    f = (s - free) / dwell
    return side * (outer + (inner - outer) * f), -drop * math.sin(math.pi * f)


@functools.lru_cache(8)
def spin(seconds):
    """The turns of a dancer: angular momentum comes with each push of the foot and gets lost by friction; arms that open slow it. -> times, angles, openness"""
    dt, a, b = .01, .14 * seconds, .60 * seconds
    n = max(3, round((b - a) / 1.35))
    lap, L, w, rows = (b - a) / n, 0.0, 0.0, []
    for k in range(int((b - a) / dt) + 1):
        t = k * dt
        f = (t / lap) % 1
        open_ = max(0.0, math.cos(TAU * f)) ** 2
        L += dt * (26.0 * open_ - 1.15 * L)
        w += dt * L / (.55 + 1.35 * open_)
        rows.append((a + t, w, open_, L))
    t, w, open_, L = np.array(rows).T
    whole = TAU * round(w[-1] / TAU)                                      # it ends as it began: to the front
    return t, w * whole / w[-1], open_, L


@functools.lru_cache(8)
def ride(seconds, mass=80.0, power=220.0, drag=.22, roll=.004, stretch=1.0):
    """-> times, way in m, speed in m/s. Newton: m dv/dt = P/v - m g (sin + roll cos) - drag v^2; the hill is HILL"""
    dt, x, s, rows = .02, 0.0, 5.0, []
    for k in range(int((seconds + 6) / dt)):
        w = math.atan(slope(x))
        push = min(power / max(.6, s), 260.0) * (1.15 if w > .02 else .55 if w < -.02 else 1.0)
        s = max(.8, s + dt * (push - mass * 9.80665 * (math.sin(w) + roll * math.cos(w)) - drag * s * s) / mass)
        x += s * dt
        rows.append((k * dt, x, s))
    return tuple(np.array(rows).T)


def height(x):
    """The hill, m, at the way x, m"""
    return 4.6 * step(x, 8, 58) - 5.6 * step(x, 66, 116) + .12 * math.sin(.21 * x)


def slope(x):
    return (height(x + .05) - height(x - .05)) / .1


@functools.lru_cache(8)
def clapping(n, seconds, seed):
    """The claps of n people, as phases in turns, for each 0.01 s: d phase/dt = own rate + pull * mean of sin(others - own). First they clap fast, and each at another rate;
    then they clap half as fast, so that the rates differ less, and the pull wins"""
    r, dt = Rng(seed), .01
    rate, own = np.array([r.uniform(-1, 1) for _ in range(n)]), np.array([r.uniform(0, 1) for _ in range(n)])
    begin = np.array([.04 + .13 * r.uniform() for _ in range(n)]) * seconds
    begin[r.below(n)] = .02 * seconds
    out = np.empty((int((seconds + 6) / dt), n))
    for k in range(len(out)):
        t = k * dt
        calm = step(t / seconds, .40, .58)
        speed = (4.1 - 2.0 * calm) + rate * (.75 - .55 * calm)
        z = np.exp(1j * TAU * own).mean()
        own = own + dt * (t > begin) * (speed + 2.2 * calm * abs(z) * np.sin(np.angle(z) - TAU * own) / TAU * 4)
        out[k] = own
    return out, begin


class Gathering(Gesture):
    """People together: fireplace (they sit around it, and one tells), fire_dance (dancers around a fire at night, with drummers), library (somebody takes a book, and others begin to shine), university (a lecture, ideas come, the caps fly), soup (a kettle over an open fire at night: what is put in becomes one soup, and two people share it), round_table (eight people come and sit down as equals; each speaks for the same time and gives a light, and in the end all are joined)"""
    about = "community, warmth, stories, home (fireplace); ritual, celebration, rhythm, belonging, ancient times (fire_dance); knowledge, memory, research (library); learning, teaching, graduation (university); a meeting of equals, dialogue, negotiation, cooperation, democracy, consensus, everybody is heard (round_table); romance, sharing, patience, a recipe, ingredients that become something new, a mixture (soup)"
    options = dict(what="fireplace")
    WHATS = ["fireplace", "fire_dance", "library", "university", "round_table", "soup"]

    def make(self, r):
        super().make(r)
        self.books = []
        if self.what == "library":
            for row in range(5):
                x = -178.0
                while x < 176:
                    w = r.uniform(4.2, 9.5)
                    if r.uniform() < .06:
                        x += w * 1.6
                        continue
                    self.books.append((x, row, w, r.uniform(25, 36), r.below(6), r.uniform(0, 1)))
                    x += w + .6

    def seated(self, v, x, seat, floor, h, coat, who, face, hands, **more):
        """On a chair"""
        return body(v, (x, seat), h, coat, who, hands, [(x + face * .27 * h, floor - 2), (x + face * .22 * h, floor - 1)], face=face, knees=(-face, -face), elbows=(-face, -face), **more)

    def draw_fireplace(self, v, t):
        floor, warm = 108.0, 1 + .14 * flicker(t)
        v.path(box(0, -8, 356, 236, 6), .8, "steel", .5, closed=True, fill=v.pal.mix("background", "accent", .07))
        v.path([(-178, floor), (178, floor), (178, floor + 26), (-178, floor + 26)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", (.40, .25, .14), .55))
        v.glow(0, 50, 190, .42 * warm)
        # the hearth
        brick = v.pal.mix((.50, .28, .20), "background", .35)
        v.path([(-66, floor), (-66, -40), (66, -40), (66, floor)], .8, "steel", .8, closed=True, fill=brick)
        for j in range(18):
            y = floor - 8 * j - 4
            v.path([(-66, y - 4), (66, y - 4)], .5, "background", .5)
            for k in range(-5, 6):
                x = 13 * k + 6.5 * (j % 2)
                if abs(x) < 64:
                    v.path([(x, y - 4), (x, y + 4)], .5, "background", .5)
        v.path([(-40, floor), (-40, 34)] + arc(0, 34, 40, math.pi, TAU, .62) + [(40, 34), (40, floor)], 1.2, brick, 1, closed=True, fill=(.05, .03, .03))
        fire(v, 0, floor - 5, 54, 64, t, self.chance)
        v.path(box(0, -44, 152, 9, 1.5), .7, self.wood(v, .4), 1, closed=True, fill=self.wood(v, .15))
        for x, h in ((-58, 16), (-48, 11), (56, 14)):                    # candles
            v.path([(x, -49), (x, -49 - h)], 4, "silver", .9)
            v.glow(x, -53 - h, 9, .5 + .12 * flicker(t, x))
            v.dot(x, -52 - h, 1.7, "text", 1)
        v.path(arc(0, -66, 15, n=33), 1.5, self.wood(v, .1), 1, closed=True, fill="background")
        for w, q, z in ((t * TAU / 60, 11, .8), (t * TAU / 3600 + 5.2, 9, 1.3), (1.1, 6, 1.6)):
            v.path([(0, -66), (q * math.sin(w), -66 - q * math.cos(w))], z, "accent", .9)
        # those who sit there
        tell = [(-104 + 30 + 6 * math.sin(1.7 * t), floor - 62 - 10 * abs(math.sin(1.1 * t))), (-104 + 25 + 5 * math.sin(1.3 * t + 1), floor - 50 - 8 * abs(math.sin(.9 * t + 1)))]
        for x, face, tone in ((-112, 1, "main"), (114, -1, "main")):      # the chairs
            cloth = v.pal.mix(tone, "background", .35)
            v.path([(x - face * 24, floor - 72), (x - face * 9, floor - 74), (x - face * 6, floor - 26), (x + face * 25, floor - 25), (x + face * 26, floor - 7), (x - face * 25, floor - 7)], 1, "light", .5, closed=True, fill=cloth)
            for s in (-20, 20):
                v.path([(x + s, floor - 7), (x + s, floor - 1)], 3.4, self.wood(v, .4), 1)
        self.seated(v, -108, floor - 31, floor, 118, v.pal.mix("light", "background", .1), self.who(0, 0, "old"), 1, tell, nod=.05 * math.sin(1.1 * t), mouth=.5 + .5 * math.sin(7 * t) * math.sin(1.3 * t))
        self.seated(v, 110, floor - 31, floor, 122, "accent", self.who(1, 0), -1, [(84, floor - 50), (87, floor - 47)], nod=-.10 - .04 * math.sin(.8 * t))
        v.path(box(82, floor - 52, 8, 8, 1.5), .6, "light", .9, closed=True, fill="silver")
        for k in range(3):
            v.path([(80 + 2 * k + 1.5 * math.sin(.4 * q + 2 * t + k), floor - 58 - q) for q in range(0, 15, 2)], .8, "text", .25)
        for x, face, h, coat, who, small in ((-62, 1, 84, "accent", self.who(0, 2, "child"), True), (66, -1, 78, "light", self.who(1, 2, "child"), True)):       # on the carpet
            v.path(arc(x + 4 * face, floor + 6, 26, q=.18), 0, "main", 1, closed=True, fill=v.pal.mix("main", "background", .5))
            chin = 2 * math.sin(.9 * t + x)
            body(v, (x, floor - 5), h, coat, who, [(x + face * 17, floor - 17 + .3 * chin), (x + face * 20, floor - 15)], [(x + face * 15, floor + 4), (x + face * 9, floor + 5)], face=face, knees=(-face, -face), elbows=(face, face), child=small, lean=.10 * face, nod=.03 * chin * face)
        breath = 1.2 * math.sin(1.3 * t)                                 # a dog that sleeps
        fur = v.pal.mix((.62, .45, .30), "background", .15)
        v.path(arc(8, floor + 9, 24, q=.42 + .02 * breath), 0, fur, 1, closed=True, fill=fur)
        v.dot(-17, floor + 12, 7.6, fur, 1)
        v.path([(-22, floor + 14), (-27, floor + 15.5)], 5.5, fur, 1, cap=True)
        v.path([(-13, floor + 7), (-9, floor + 15)], 4.4, v.pal.mix(fur, (0, 0, 0), .35), 1, cap=True)
        v.path([(30, floor + 12), (38, floor + 8 + 2 * math.sin(.7 * t)), (34, floor + 17)], 3.6, fur, 1, cap=True)

    BEAT = .50                                                           # s
    DRUMS = (((0, 1.0, 1.5, 2.0, 3.0, 3.5), 4), ((0, .75, 1.5, 2.0, 2.75, 3.5), 4), ((.5, 1.0, 2.5, 3.0, 3.25, 3.5), 4), ((0, 1.5, 3.0), 4))      # beats, of a bar

    def draw_fire_dance(self, v, t):
        with window(v):
            self.see_fire_dance(v, t)

    def see_fire_dance(self, v, t):
        ground, beat = 66.0, t / self.BEAT
        for k in range(110):
            x, y = -186 + 372 * self.chance[2 * k], -148 + 150 * self.chance[2 * k + 1]
            v.dot(x, y, .4 + .7 * self.chance[k + 300] ** 2, "text", (.35 + .3 * math.sin(1.4 * t + k)) * step(-y, -10, 60))
        trees = [(-186, 24)] + [(x, 24 - (16 + 22 * self.chance[600 + i // 2]) * (i % 2)) for i, x in enumerate(np.linspace(-186, 186, 45))] + [(186, 24)]
        v.path(trees + [(186, 60), (-186, 60)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", .16))
        v.path(arc(0, ground + 8, 184, q=.36, n=60), 0, "steel", 1, closed=True, fill=v.pal.mix("background", (.36, .23, .14), .55))
        v.glow(0, ground, 185, .5 * (1 + .14 * flicker(t)))
        jobs = []
        n = 11
        for k in range(n):
            w = TAU * k / n + .42 * t * step(t, 0, 2)
            jobs.append((math.sin(w), "dancer", k, w))
        for k, (x, y) in enumerate(((-150, 84), (-116, 104), (118, 104), (152, 84))):
            jobs.append((1.1 + k * .001, "drummer", k, (x, y)))
        jobs.append((0.0, "fire", 0, 0))
        for deep, kind, k, w in sorted(jobs, key=lambda q: q[0]):
            if kind == "fire":
                fire(v, 0, ground + 10, 46, 84, t, self.chance, 26)
            elif kind == "dancer":
                size = 1 + .24 * deep
                x, y = 104 * math.cos(w), ground + 8 + 34 * deep
                h, face = 72 * size, -1 if deep > 0 else 1
                f = (beat + .5 * (k % 2)) % 1
                hop, side = 6 * size * math.sin(math.pi * f) ** 1.5, 1 if int(beat + .5 * (k % 2)) % 2 else -1
                hip = (x, y - .47 * h - hop)
                swing = math.sin(math.pi * beat + 1.3 * k)
                hands = [(x - .22 * h, y - (.98 + .13 * swing) * h - hop), (x + .22 * h, y - (.98 - .13 * swing) * h - hop)]
                if k % 3 == 2:                                           # some clap
                    c = .05 + .12 * abs(math.sin(math.pi * beat))
                    hands = [(x - c * h + .08 * h * face, y - .92 * h - hop), (x + c * h + .08 * h * face, y - .92 * h - hop)]
                feet = [(x - .10 * h, y - (hop + .16 * h * math.sin(math.pi * f) if side < 0 else .3 * hop)), (x + .10 * h, y - (hop + .16 * h * math.sin(math.pi * f) if side > 0 else .3 * hop))]
                coat = v.pal.mix(("main", "accent", "light")[k % 3], (.9, .35, .1), .18 if deep < 0 else .05)
                body(v, hip, h, v.pal.mix(coat, "background", .10 + .16 * max(0, deep)), self.who(k), hands, feet, lean=.10 * face + .06 * swing, face=face, turn=.7, knees=(1, -1), dress="skirt" if k % 2 else None)
            else:
                (x, y), (times, lap) = w, self.DRUMS[k]
                face, h = -1 if x > 0 else 1, 82
                times = [q * self.BEAT for q in times]
                lap = lap * self.BEAT
                up = tapped(t, times, lap)
                odd = int(struck(t, times, lap)) % 2
                dx = x + face * 17
                rise = [4 + 20 * up * (odd == s) for s in (0, 1)]
                v.path([(x - 13, y - 3), (x + 13, y - 3)], 9, self.wood(v, .4), 1, cap=True)
                skin = v.pal.mix((.93, .85, .72), "accent", .15)
                body(v, (x, y - 10), h, ("accent", "light", "main", "accent")[k], self.who(k + 3, 0, "old" if k == 1 else "adult"), [(dx - 5, y - 27 - rise[0]), (dx + 5, y - 27 - rise[1])], [(x + face * 24, y + 2), (x + face * 30, y + 1)], face=face, turn=.6, knees=(-face, -face), elbows=(-face, -face), lean=.08 * face, nod=.10 * face * math.sin(math.pi * beat))
                v.path([(dx - 11, y - 25), (dx + 11, y - 25), (dx + 7, y + 1), (dx - 7, y + 1)], .8, "light", .6, closed=True, fill=self.wood(v, .05))
                v.path([(dx - 11 + 5.5 * q, y - 24 if q % 2 == 0 else y - 6) for q in range(5)], .9, "silver", .8)
                v.path(arc(dx, y - 25, 11, q=.30), .9, "silver", .9, closed=True, fill=skin)
                if up < .25:
                    v.glow(dx, y - 26, 12, .5 * (1 - up / .25))
                v.tick(struck(t, times, lap), dx, y, "drum", 1.0 if k in (0, 3) else .7, height=(.35, .62, .85, .05)[k], name=f"drum{k}")

    def draw_library(self, v, t):
        p, floor = self.p, 118.0
        shelf = lambda row: -96 + 46 * row
        v.path(box(0, -18, 366, 262, 3), 0, "steel", 1, closed=True, fill=v.pal.mix("background", (.30, .19, .11), .55))
        want = min(range(len(self.books)), key=lambda i: abs(self.books[i][0] - 62) + 200 * (self.books[i][1] != 1))
        colors = [v.pal.mix(c, "background", q) for c, q in (("main", .25), ("steel", .1), ("accent", .5), ("light", .55), ("main", .55), ("silver", .6))]
        opened, out = step(p, .50, .58), step(p, .40, .48)
        groups = {}
        for i, (x, row, w, h, c, q) in enumerate(self.books):
            if i != want:
                groups.setdefault(c, []).append((x, shelf(row) - h, w, h))
        for c, some in groups.items():
            v.rects(some, colors[c], 1)
            v.rects([(x + .8, y + 5, w - 1.6, 1.3) for x, y, w, h in some] + [(x + .8, y + h - 8, w - 1.6, 1.3) for x, y, w, h in some], "silver", .35)
        for row in range(5):
            v.rects([(-181, shelf(row), 362, 4)], self.wood(v, .30), 1)
        v.rects([(x, -148, 5, 238) for x in (-183, -62, 60 + 118, )], self.wood(v, .38), 1)
        # the ladder, and who climbs it
        roll = -120 + 150 * step(p, .02, .20)
        for s in (-9, 9):
            v.path([(roll + s, -112), (roll + s - 8, floor)], 3, self.wood(v, -.0), 1)
        for k in range(12):
            y = -100 + 18.5 * k
            v.path([(roll - 9 - 8 * (y + 112) / 230, y), (roll + 9 - 8 * (y + 112) / 230, y)], 2.4, self.wood(v, .12), 1)
        v.path([(-180, -112), (180, -112)], 1.6, "silver", .7)
        up = step(p, .20, .36)
        climb = math.sin(TAU * 3 * up)
        hx, hy = roll - 6 + 3 * up, floor - 50 - 62 * up
        bx, by, bw, bh = self.books[want][0], shelf(1), self.books[want][2], self.books[want][3]
        spot = (bx + bw / 2, by - bh / 2)
        hold = (hx + 34, hy - 36)
        take = step(p, .33, .40)
        at = mid(spot, hold, out)
        hand = mid(mid((hx + 6, hy - 52 - 6 * climb), spot, take), hold, out)
        body(v, (hx, hy), 104, "accent", self.who(0), [(hx + 5, hy - 40 + 6 * climb), hand], [(hx - 4, hy + 46 + 5 * climb * (0 < up < 1)), (hx + 5, hy + 44 - 5 * climb * (0 < up < 1))], face=1, turn=.4, knees=(-1, -1), elbows=(1, 1), lean=.05 + .10 * take * (1 - out), nod=.25 * opened)
        # the book, and what it wakes
        shine = step(p, .10, .30)
        if opened < .05:
            v.glow(*at, 22, .55 * shine * (.8 + .2 * math.sin(3 * t)))
            v.path(put(box(0, 0, bw, bh, .8), *at, .35 * out), .7, "text", .9, closed=True, fill="accent")
        else:
            for s in (-1, 1):
                v.path([(at[0], at[1] + 5), (at[0] + s * 16 * opened, at[1] + 1 - 3 * opened), (at[0] + s * 16 * opened, at[1] - 17), (at[0], at[1] - 12)], .7, "accent", 1, closed=True, fill="text" if v.pal.dark else "silver", fill_a=.95)
            v.glow(at[0], at[1] - 8, 70, .75 * opened)
            v.spark(at[0], at[1] - 10, opened, 1.5)
        some = [i for i in range(len(self.books)) if self.books[i][5] < .11 and i != want]
        some.sort(key=lambda i: math.hypot(self.books[i][0] - at[0], shelf(self.books[i][1]) - at[1]))
        lit = step(p, .54, .97) * len(some)
        for k, i in enumerate(some):
            f = min(1.0, max(0.0, lit - k))
            if f > 0:
                x, row, w, h, *_ = self.books[i]
                end = (x + w / 2, shelf(row) - h / 2)
                top = ((at[0] + end[0]) / 2, min(at[1], end[1]) - 26)
                line = [tuple((1 - q) ** 2 * (at[0], at[1] - 10)[j] + 2 * q * (1 - q) * top[j] + q * q * end[j] for j in (0, 1)) for q in np.linspace(0, f, 14)]
                v.path(line, .9, "accent", .55)
                if f >= 1:
                    v.rects([(x, shelf(row) - h, w, h)], "accent", .9)
                    v.glow(*end, 13, .4 + .15 * math.sin(2 * t + k))
                else:
                    v.spark(*line[-1], .9, .8)
        v.tick(lit, at[0], at[1], "xylophone", .5, height=.3 + .5 * (lit * .37 % 1))
        v.path([(-183, floor), (183, floor)], 1.2, "steel", .7)
        for x, face, k, tone in ((128, 1, 4, "light"), (172, -1, 5, "main")):        # two who read
            self.seated(v, x - 8 * face, floor - 26, floor, 88, tone, self.who(k), face, [(x + 9 * face, floor - 35), (x + 11 * face, floor - 33)], nod=.22 * face, lean=.10 * face)
        v.path([(134, floor - 31), (166, floor - 31)], 3, self.wood(v, .1), 1)
        v.path([(150, floor - 31), (150, floor)], 3, self.wood(v, .25), 1)
        v.path([(150, floor - 32), (150, floor - 48), (144, floor - 50), (156, floor - 50)], 1.4, "silver", 1)
        v.glow(150, floor - 44, 26, .5)

    def draw_university(self, v, t):
        p = self.p
        v.path(box(0, -30, 366, 240, 3), 0, "steel", 1, closed=True, fill=v.pal.mix("background", "steel", .13))
        green = v.pal.mix((.10, .20, .16), "background", .25)
        v.path(box(24, -74, 268, 104, 2), 3, self.wood(v, .2), 1, closed=True, fill=green)
        chalk = (.93, .94, .90)
        f = step(p, .04, .16)
        cx, cy, r = -58, -74, 32
        v.path(arc(cx, cy, r, 0, TAU * f + 1e-3, n=49), 1.2, chalk, .9)      # a circle turns, and becomes a wave
        x0, long = -8, 150
        v.path([(cx - r - 6, cy), (cx - r - 6 + (x0 + long + 6 - cx + r) * f, cy)], .7, chalk, .5)
        w = 1.7 * t
        if p > .12:
            far = min(long, 26 * (t - .12 * self.seconds))
            line = [(x0 + q, cy - r * math.sin(w - q * .085)) for q in np.linspace(0, far, 80)]
            end = (cx + r * math.cos(w), cy - r * math.sin(w))
            v.path([(cx, cy), end], 1.2, chalk, .9)
            v.path([end, line[0]], .7, "accent", .7, dash=(3, 3))
            v.path(line, 1.6, "accent", 1)
            v.spark(*end, .9, .7)
            v.dot(*line[0], 1.8, "accent", 1)
        v.words(96, -116, "e^(it) = cos t + i sin t", 11, chalk, .85 * step(p, .24, .34), align=.5)
        # who teaches
        point = mid((-104, -60), (-92, -74 + 14 * math.sin(.9 * t)), step(p, .05, .12))
        got = body(v, (-140, -2), 110, "main", self.who(6, 0, "old" if self.seed % 3 == 0 else "adult"), [(-150 + 5 * math.sin(1.5 * t), -24 + 5 * math.cos(1.2 * t)), point], [(-145, 51), (-134, 51)], face=1, turn=.7, elbows=(1, 1), mouth=.5 + .5 * math.sin(8 * t) * math.sin(1.1 * t))
        point = got["hands"][1]
        v.path([point, (point[0] + 26, point[1] - 5)], 1.6, self.wood(v, -.1), 1)
        # who learns: three rows, seen from behind
        n = 0
        rows = ((8, 52, 15.5), (9, 80, 18), (9, 112, 21))
        total = sum(q[0] for q in rows)
        order = sorted(range(total), key=lambda i: self.chance[i])
        party = max(0.0, (p - .85) * self.seconds)
        for row, (many, y0, size) in enumerate(rows):
            wide = 312 + 26 * row
            v.path([(q * wide / 2 * 1.08, y0 + size * 1.6 - 9 * (1 - q * q)) for q in np.linspace(-1, 1, 21)], 4, self.wood(v, .22), 1)
            for k in range(many):
                q = (k + .5) / many * 2 - 1
                x, y = q * wide / 2, y0 - 9 * (1 - q * q) + 1.0 * math.sin(.9 * t + 2 * n)
                skin, hair, style = self.who(n)
                hair = v.pal.mix(hair, "silver", .30) if v.pal.dark and sum(hair) < 1 else hair
                coat = v.pal.mix(("main", "accent", "light", "steel")[n * 7 % 4], "background", .22)
                r = .46 * size
                late = (p - .20 - .55 * order.index(n) / total) * self.seconds
                known = step(late, 0, .4)
                cheer = step(party, 0, .3)
                if cheer > 0:
                    for s in (-1, 1):
                        v.path([(x + s * .5 * size, y + 1.1 * size), (x + s * .75 * size, y - .7 * size * cheer)], .24 * size, coat, cheer, cap=True)
                        v.dot(x + s * .75 * size, y - .75 * size * cheer, .13 * size, skin, cheer)
                v.path([(x - .36 * size, y + 1.15 * size), (x + .36 * size, y + 1.15 * size)], .74 * size, coat, 1, cap=True)
                v.path([(x, y + .3 * size), (x, y + .75 * size)], .28 * size, skin, 1)
                v.dot(x, y, r, skin, 1)
                if style != "bald":
                    v.dot(x, y - .10 * r, r * 1.10, hair, 1)
                    if style == "long":
                        v.path([(x, y), (x, y + .62 * size)], .80 * size, hair, 1, cap=True)
                    if style == "bun":
                        v.dot(x, y - 1.1 * r, .5 * r, hair, 1)
                    if style == "curls":
                        for j in range(8):
                            v.dot(x + r * math.cos(j * TAU / 8), y + r * math.sin(j * TAU / 8), .5 * r, hair, 1)
                if known > 0:
                    v.glow(x, y - 1.15 * size, .9 * size, .45 * known * (1 - cheer))
                    v.spark(x, y - 1.15 * size, known * math.exp(-max(0, late - .3) / 1.2), .9)
                if party > 0:                                            # the caps, thrown: up by v0, and back by the weight
                    s = max(0.0, party - .25 * self.chance[100 + n])
                    up = (110 + 45 * self.chance[130 + n]) * s - .5 * 105 * s * s
                    cap = (x + (self.chance[160 + n] - .5) * 34 * s, max(-140, y - 1.0 * size - max(0.0, up)))
                    turn = (self.chance[190 + n] - .5) * 7 * s if up > 0 else 0
                    v.path(put([(-.62 * size, 0), (0, -.24 * size), (.62 * size, 0), (0, .24 * size)], *cap, turn), .6, "light", .9, closed=True, fill=v.pal.mix("field", (0, 0, 0), .5))
                    v.path(put([(0, 0), (.5 * size, .1 * size), (.52 * size, .42 * size)], *cap, turn), 1, "accent", 1)
                n += 1

    BASKET = ("carrot", "onion", "leek", "mushroom", "potato", "carrot", "herbs")

    def draw_soup(self, v, t):
        with window(v):
            self.see_soup(v, t)

    def morsel(self, v, kind, x, y, w, size=1.0, a=1.0):
        """Something for the soup, turned by w"""
        orange, green, pale = (.93, .49, .16), (.36, .62, .27), (.93, .88, .74)
        at = lambda *q: put([(size * i, size * j) for i, j in q], x, y, w)
        if kind == "carrot":
            v.path(at((-6, -2.6), (8, 0), (-6, 2.6)), .6, orange, a, closed=True, fill=orange, fill_a=a)
            v.lines([tuple(at((-6, 0), (-11, q))) for q in (-3, 0, 3)], 1.2, green, a)
        elif kind == "leek":
            v.path(at((-9, 0), (2, 0)), 4 * size, pale, a, cap=True)
            v.path(at((2, 0), (10, -2.5)), 3.6 * size, green, a, cap=True)
        elif kind == "mushroom":
            v.path(at((0, 0), (0, 5)), 3.4 * size, pale, a, cap=True)
            v.path(at(*[(5.5 * math.cos(q), 5.5 * math.sin(q)) for q in np.linspace(math.pi, TAU, 11)]), .5, pale, a, closed=True, fill=(.66, .48, .34), fill_a=a)
        elif kind == "herbs":
            v.lines([tuple(at((-6, 0), (6, q))) for q in (-4, -1.5, 1.5, 4)], 1.1, green, a)
            for q in (-4, -1.5, 1.5, 4):
                v.dot(*at((6, q))[0], 1.7 * size, green, a)
        else:
            tone = (.80, .42, .30) if kind == "onion" else (.78, .62, .38)
            v.path(at(*[(5.6 * math.cos(q), 4.6 * math.sin(q)) for q in np.linspace(0, TAU, 17)]), .6, v.pal.mix(tone, "text", .3), a, closed=True, fill=tone, fill_a=a)

    def see_soup(self, v, t):
        """Two on a log and a kettle over the fire: one gives, one stirs, and then they eat what has become of it"""
        p, T, floor, kx = self.p, self.seconds, 104.0, 78.0
        for k in range(120):
            x, y = -186 + 372 * self.chance[2 * k], -146 + 170 * self.chance[2 * k + 1]
            v.dot(x, y, .4 + .7 * self.chance[k + 300] ** 2, "text", (.35 + .3 * math.sin(1.4 * t + k)) * step(-y, -30, 50))
        v.glow(-118, -98, 44, .35)
        v.dot(-118, -98, 13, v.pal.mix("text", "accent", .15), .95)
        for far, base, high, tone in ((0, 34, 16, .14), (7, 58, 30, .08)):    # woods
            line = [(-186, base)] + [(x, base - (high * (.45 + .55 * self.chance[600 + far * 20 + i // 2])) * (i % 2)) for i, x in enumerate(np.linspace(-186, 186, 49))] + [(186, base)]
            v.path(line + [(186, 100), (-186, 100)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", tone))
        v.path([(-186, 78), (186, 72), (186, 146), (-186, 146)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", (.30, .24, .14), .42))
        warm = 1 + .14 * flicker(t)
        v.glow(kx, floor - 10, 175, .50 * warm)
        # the three poles, the chain, the kettle
        apex, wood = (kx, -74.0), self.wood(v, .3)
        v.path([(kx + 8, floor - 14), (apex[0] - 2, apex[1] - 8)], 3.6, v.pal.mix(wood, (0, 0, 0), .35), 1, cap=True)
        for s in (-1, 1):
            v.path([(kx + s * 62, floor + 10), (apex[0] - s * 5, apex[1] - 9)], 4.2, wood, 1, cap=True)
        swing = .025 * math.sin(1.1 * t)
        cx, rim, rx, ry = kx + 90 * swing, 12.0, 35.0, 9.5
        for j in range(9):
            q = j / 9
            v.path(arc(apex[0] + (cx - apex[0]) * q, apex[1] + 5 + 5.1 * j, 2.6 if j % 2 else 1.5, q=1.2), .9, "silver", .8, closed=True)
        v.path([(cx + rx * math.cos(q), rim - 38 * math.sin(q)) for q in np.linspace(.08, math.pi - .08, 25)], 1.6, "steel", 1)
        fire(v, kx, floor + 4, 58, 44, t, self.chance, 22)
        iron = v.pal.mix((.13, .13, .15), "steel", .22)
        belly = [(cx + (rx + 5 * math.sin(math.pi * min(1, q / .8))) * s * math.sqrt(max(0.0, 1 - max(0.0, q - .35) ** 2 / .4225)), rim + 46 * q) for s, order in ((-1, np.linspace(0, 1, 15)), (1, np.linspace(1, 0, 15))) for q in order]
        v.path(belly, 1, v.pal.mix(iron, "accent", .5), 1, closed=True, fill=iron)
        v.glow(cx, rim + 47, 30, .55 * warm)
        # what goes in, one after another; each changes the colour of the soup
        n = len(self.BASKET)
        fly = min(1.0, .06 * T)
        when = lambda k: (.11 + .58 * k / n) * T                         # s: it leaves the hand
        inside = [step(t - when(k) - fly, 0, 1.2) for k in range(n)]
        rich = sum(inside) / n
        water = v.pal.mix((.42, .56, .62), (.90, .56, .20), step(rich, 0, 1))
        v.path(arc(cx, rim, rx, q=ry / rx, n=50), 2.4, v.pal.mix(iron, "silver", .45), 1, closed=True, fill=(.07, .06, .06))
        v.path(arc(cx, rim + 2, rx - 3.5, q=(ry - 1.8) / (rx - 3.5), n=50), 0, water, 1, closed=True, fill=water, fill_a=.95)
        served = step(p, .77, .83)
        going = 1 - step(p, .74, .77)                                    # is it stirred?
        turn = 1.5 * min(t, .76 * T)
        for k, kind in enumerate(self.BASKET):
            if inside[k] > 0:                                            # it swims, and goes round with the stirring
                w, r = turn * (.75 + .25 * self.chance[640 + k]) + TAU * self.chance[650 + k], .35 + .5 * self.chance[660 + k]
                self.morsel(v, kind, cx + (rx - 8) * r * math.cos(w), rim + 2 + (ry - 4) * r * math.sin(w), .5 * w, .62, (1 - .35 * step(t - when(k), 2, 12)) * min(1, 3 * inside[k]))
        boil = step(p, .10, .35)
        for k in range(9):                                               # it simmers
            f = (t * (.8 + .5 * self.chance[670 + k]) + self.chance[680 + k]) % 1
            w = TAU * self.chance[690 + (k + 9 * int(t * (.8 + .5 * self.chance[670 + k]) + self.chance[680 + k])) % 97]
            v.path(arc(cx + 22 * math.cos(w), rim + 2 + 4.5 * math.sin(w), 1 + 2.6 * f, q=.6, n=12), .6, "text", .6 * boil * math.sin(math.pi * f), closed=True)
        for k in range(5):
            v.path([(cx - 20 + 10 * k + (2 + .10 * q) * math.sin(.07 * q + 1.3 * t + 1.7 * k), rim - 4 - q * (1 + .1 * k)) for q in range(0, 62, 4)], 2.6, "text", .10 * boil * (1 + rich), cap=True)
        # the log, and the two
        seat = floor - 22
        v.path([(-142, seat + 13), (-8, seat + 13)], 17, wood, 1, cap=True)
        v.path(arc(-3, seat + 13, 8.5, q=1), .8, "light", .5, closed=True, fill=self.wood(v, -.1))
        near = step(p, .72, .86)                                         # they come closer
        bx, ax = -106 + 22 * near, -44 + 4 * near
        w = 2.4 * min(t, .76 * T)
        dip = (cx + (rx - 12) * math.cos(w) * .8, rim + 1 + 4 * math.sin(w))
        rest = (ax + 34, seat - 24)
        grip = mid(rest, (ax + 36 + .16 * (dip[0] - cx), seat - 45 + 2 * math.sin(w)), going)
        bowl_a, bowl_b = (ax + 25, seat - 26 - 7 * abs(math.sin(.8 * t)) * step(p, .86, .90)), (bx + 17, seat - 18 - 5 * abs(math.sin(.8 * t + 1.3)) * step(p, .86, .90))
        last = max((k for k in range(n) if t > when(k) - .5), default=None)
        reach = (bx + 18, seat - 22)                                     # the basket is between them
        if last is not None:
            s = t - when(last)
            reach = mid(reach, (bx + 30, seat - 72), step(s, -.45, 0) * (1 - step(s, .1, .6)))
        hands_b = [mid((bx + 14, seat - 14), (bowl_b[0] - 5, bowl_b[1]), served), mid(reach, (bowl_b[0] + 4, bowl_b[1]), served)]
        hands_a = [mid((ax + 22, seat - 16), (bowl_a[0] - 5, bowl_a[1]), served), mid(grip, (bowl_a[0] + 4, bowl_a[1]), served)]
        first, second = self.who(int(9 * self.chance[5]), 0), self.who(int(9 * self.chance[6]), int(2 * self.chance[7]))
        got_b = self.seated(v, bx, seat, floor + 6, 116, v.pal.mix("main", "background", .10), second, 1, hands_b, lean=.03 + .06 * near, nod=.04 * math.sin(.9 * t) + .22 * near)
        if served < 1:                                                   # the basket
            v.path([(bx + 10, seat - 9), (bx + 36, seat - 9), (bx + 32, seat + 5), (bx + 14, seat + 5)], .8, "light", .7 * (1 - served), closed=True, fill=self.wood(v, .05), fill_a=1 - served)
            for k in range(n - 1, -1, -1):
                if t < when(k):
                    self.morsel(v, self.BASKET[k], bx + 14 + 3.2 * k, seat - 11, -1.2 + .3 * (k % 3), .8, 1 - served)
        got_a = self.seated(v, ax, seat, floor + 6, 120, v.pal.mix("accent", "background", .12), first, 1, hands_a, lean=.05 * going - .05 * near, nod=.05 * math.sin(.8 * t + 1) - .16 * near)
        if going > 0:                                                    # the ladle, with its bowl in the soup
            v.path([(grip[0] - 7, grip[1] - 5), grip, dip], 2.2, self.wood(v, -.15), going, cap=True)
        for (x, y), a, k in ((bowl_b, served, 0), (bowl_a, served, 1)):
            if a > 0:
                v.path([(x - 9, y - 4)] + [(x + 9 * math.cos(q), y - 4 + 9 * math.sin(q)) for q in np.linspace(math.pi, 0, 11)], .8, "light", a, closed=True, fill="silver", fill_a=a)
                v.path(arc(x, y - 4, 9, q=.3), .6, "light", a, closed=True, fill=water, fill_a=a)
        if served > 0:                                                   # the steam of the two bowls becomes one
            for s, (x, y) in ((-1, bowl_b), (1, bowl_a)):
                mx, top = (bowl_a[0] + bowl_b[0]) / 2, y - 100
                line = [mid((x, y - 8), (mx, top), step(q, 0, .8)) for q in np.linspace(0, 1, 26)]
                v.path([(i + s * 5 * math.sin(9 * q - 1.6 * t) * step(q, .25, .7), y - 8 - 104 * q) for q, (i, _) in zip(np.linspace(0, 1, 26), line)], 1.8, "text", .30 * served, cap=True)
            v.glow((got_a["head"][0] + got_b["head"][0]) / 2, got_a["head"][1] + 6, 62, .28 * step(p, .86, .95) * warm)
        for k, kind in enumerate(self.BASKET):                           # on the way
            f = (t - when(k)) / fly
            if 0 <= f < 1:
                x, y = mid((-106 + 32, seat - 74), (cx - 6 + 12 * self.chance[660 + k], rim), f)
                self.morsel(v, kind, x, y - 4 * 46 * f * (1 - f), 5 * f + k, 1.1)
            splash = t - when(k) - fly
            if 0 <= splash < .5:
                for j in range(6):
                    q = -math.pi * (j + .5) / 6
                    v.dot(cx + 26 * splash * 1.6 * math.cos(q), rim - 60 * splash * (.7 - splash) * -math.sin(q) * 2, 1.3, water, 1 - 2 * splash)
                v.spark(cx, rim, .8 * (1 - 2 * splash), .8)
        v.tick(float(np.clip((t - np.array([when(k) for k in range(n)]) - fly) / .05 + 1, 0, 1).sum()), cx, rim, "drum", .55, height=.25 + .5 * (int(5 * rich) % 2), name="plop")

    SEATS = 8
    TURNS = [3 * k % 8 for k in range(8)]                                # who speaks when: not from neighbour to neighbour, and nobody twice

    def turn(self, n):
        """When the n-th of them speaks (parts of the scene): each has the same time"""
        return .34 + .50 * n / self.SEATS, .34 + .50 * (n + 1) / self.SEATS

    def seat(self, k):
        """-> its angle, where it stands on the floor, its size by the distance. Nobody sits at the top or at the bottom of the picture: no place is the first"""
        w = TAU * (k + .5) / self.SEATS
        return w, 132 * math.cos(w), 70 + 62 * math.sin(w), 1 + .13 * math.sin(w)

    def draw_round_table(self, v, t):
        with window(v):
            self.see_round_table(v, t)

    def see_round_table(self, v, t):
        from trials import Honor
        p, T, top = self.p, self.seconds, 38.0
        v.path([(-186, -146), (186, -146), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", .10))
        v.path([(-186, -34), (186, -34), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "steel", .30))
        v.path(arc(0, 76, 172, q=.41, n=70), 1.2, "main", .5, closed=True, fill=v.pal.mix("background", "main", .24))
        v.path([(0, -146), (0, -124)], 1.2, "silver", .8)                # the lamp hangs over the middle
        v.path([(-9, -124), (9, -124), (26, -110), (-26, -110)], .8, "light", .8, closed=True, fill=v.pal.mix("main", "background", .35))
        v.path([(-24, -110), (24, -110), (112, top + 6), (-112, top + 6)], 0, "accent", 1, closed=True, fill=v.pal.mix("accent", "text", .5), fill_a=.05 + .04 * step(p, .84, .94))
        n = min(self.SEATS - 1, max(0, int((p - .34) / .50 * self.SEATS)))
        speaker = self.TURNS[n] if .34 <= p < .84 else None
        one = step(p, .85, .93)                                          # what they have in the end belongs to all
        spot = lambda k: (30 * math.cos(self.seat(k)[0]), top - 7 + 15 * math.sin(self.seat(k)[0]))      # (between the heads in front)
        walk = min(3.4, .17 * T)
        jobs = [(math.sin(self.seat(k)[0]), k) for k in range(self.SEATS)] + [(0.0, None)]
        for _, k in sorted(jobs, key=lambda q: q[0]):
            if k is None:
                self.round_table(v, t, top, spot, one)
                continue
            w, sx, floor, size = self.seat(k)
            side, front, across = (1 if sx > 0 else -1), math.sin(w) > .5, abs(math.cos(w)) < .5
            h = (92 + 26 * self.chance[700 + k]) * size                  # they are not equally tall
            who = self.who(k, k % 2, "old" if k in (2, 5) else "adult")
            coat = v.pal.mix(("main", "accent", "light", "silver")[(3 * k + k // 4) % 4], "background", .16 + .10 * (k % 3))
            come = (p - .01 - .15 * (3 * k % 8) / 8) * T                 # s since this one set out
            left = 1 - min(1.0, max(0.0, come / walk))
            sit = step(come, walk, walk + .7)
            if come < 0:
                continue
            far = 215 - abs(sx)
            if sit <= 0:
                Honor.walk(self, v, sx + side * far * left, floor, h, coat, who, math.pi * far * (1 - left) / (.26 * h), -side, step(left, 0, .12))
                continue
            # seated, all heads are at the same height: the stools differ, not the people
            high = floor - (.478 * h + 2 + .007 * h) * (1 - sit) - (80 * size - .42 * h) * sit
            face = -side if not across else -side * .3
            if speaker is not None and speaker != k and sit >= 1:
                face = max(-1.0, min(1.0, (self.seat(speaker)[1] - sx) / 90))
            if not across and face * side > 0:
                face = -side * .6                                        # (nobody turns away from the table)
            face = math.copysign(max(.6, abs(face)), face)               # (long hair falls behind the shoulder)
            edge = lambda q: ((106 * math.cos(w + q)) * .93, top + 45 * math.sin(w + q) * (.93 if not front else .80))
            q = 9 / 106 if not across else 11 / 60
            hands = [edge(q), edge(-q)] if not across else sorted((edge(q), edge(-q)))
            talk = 0.0
            if speaker == k:
                a, b = self.turn(n)
                talk = step(p, a, a + .012) * (1 - step(p, b - .012, b))
                x, y = sx - side * (30 if not across else 0), high - .30 * h
                hands = [(hx + (x + (-9, 9)[j] + 4 * math.sin(2.1 * t + 2 * j) - hx) * talk * (.8 if j else .5), hy + (y + 5 * math.sin(2.7 * t + 1.7 * j) - hy) * talk * (.8 if j else .5)) for j, (hx, hy) in enumerate(hands)]
            hands = [mid((sx + (-7, 7)[j], high - 3), q, sit) for j, q in enumerate(hands)]
            seat = high + .065 * h
            wood = self.wood(v, .25)
            for s in (-1, 1):
                v.path([(sx + 7 * s * size, seat + 3), (sx + 10 * s * size, floor)], 2.4 * size, wood, sit, cap=True)
            v.path(arc(sx, seat + 2, 15 * size, q=.34), .6, "light", .5 * sit, closed=True, fill=wood, fill_a=sit)
            feet = [(sx - side * .19 * h * sit + (-5, 5)[j], floor - 4 + 4 * j) for j in (0, 1)]
            if across:                                                   # (towards us or away: the thighs are not seen in their length)
                feet = []
                for s in (-1, 1):
                    v.path([(sx + .045 * h * s, high), (sx + .06 * h * s, floor - 2)], .078 * h, v.pal.mix(coat, (0, 0, 0), .45), 1, cap=True)
            nod = .05 * math.sin(1.3 * t + 2 * k) + (.06 * math.sin(4 * t + k) if speaker not in (None, k) and k % 3 == n % 3 else 0)
            got = body(v, (sx, high), h, coat, who, hands, feet, lean=-side * (.05 if not across else .01) * sit, face=face, turn=.35 if not across else .95, knees=(side, side),
                       elbows=((side, .8), (side, .8)) if not across else ((-1, .6), (1, .6)), nod=nod, away=float(front) * sit, back=(0, 1) if front else (), mouth=talk * (.5 + .5 * math.sin(8 * t) * math.sin(1.3 * t)))
            if talk:
                v.glow(got["head"][0], got["head"][1] - 4, 34, .20 * talk)
        # what each one gives: a light, from the hand to the table; there it stays, and it is joined to all that are there already
        given = 0.0
        for m, k in enumerate(self.TURNS):
            a, b = self.turn(m)
            f = step(p, a + .35 * (b - a), a + .85 * (b - a))
            given += f
            if not 0 < f < 1:                                            # (what is there already lies on the table: round_table)
                continue
            _, sx, floor, size = self.seat(k)
            begin, end = (sx * .80, floor - 66 * size), spot(k)
            x, y = mid(begin, end, f)
            v.spark(x, y - 22 * math.sin(math.pi * f), 1, .95)
        v.tick(given + 1e-6, 0, top, "marimba", .9, height=.5)           # (the same strength and the same pitch for each)

    def round_table(self, v, t, top, spot, one):
        """The table, and on it what has been given so far"""
        wood = self.wood(v, .12)
        v.path(arc(0, 86, 40, q=.36), .8, "light", .4, closed=True, fill=v.pal.mix(wood, (0, 0, 0), .35))
        v.path([(-9, top), (-13, 84), (13, 84), (9, top)], 0, wood, 1, closed=True, fill=v.pal.mix(wood, (0, 0, 0), .25))
        v.path(arc(0, top + 7, 106, q=45 / 106, n=80), 0, wood, 1, closed=True, fill=v.pal.mix(wood, (0, 0, 0), .40))
        v.path(arc(0, top, 106, q=45 / 106, n=80), 1.1, "light", .75, closed=True, fill=wood)
        for r in (99, 58):
            v.path(arc(0, top, r, q=45 / 106, n=80), .6, "light", .22, closed=True)
        there = [step(self.p, self.turn(m)[0] + .85 * (self.turn(m)[1] - self.turn(m)[0]) - 1e-9, self.turn(m)[1] + .01) for m in range(self.SEATS)]
        for m in range(self.SEATS):
            for j in range(m):
                a, b = spot(self.TURNS[j]), spot(self.TURNS[m])
                v.lines([(b, mid(b, a, there[m]))], .6 + .2 * one, "accent", (.34 + .16 * one) * step(there[m], 0, .1))
            if there[m] > 0:
                v.spark(*spot(self.TURNS[m]), 1, .85 + .15 * one)
        v.glow(0, top - 7, 40 + 90 * one, .10 * sum(there) / self.SEATS + .34 * one * (1 + .08 * math.sin(1.7 * t)))


class Performer(Gesture):
    """One person and an art: ballerina (pirouettes, an arabesque), conductor (an orchestra that follows), singer, violinist, songwriter (guitar, notes that become a song), juggler (three balls, then five), magician (cards, rabbit, dove, gone), cyclist (up the hill and down), falconer (a hawk comes to the glove and is let go), applause (a hall claps, first everybody alone, then all in one beat, standing)"""
    about = "discipline, grace, balance (ballerina); leading, working together, timing (conductor); expression, a voice that is heard (singer); mastery (violinist); creating, revising (songwriter); too many tasks at once, coordination (juggler); surprise, illusion, deception (magician); perseverance, effort and reward (cyclist); trust, letting go, training something wild (falconer); celebrating, thanks, recognition, agreement, a mood that joins many (applause)"
    options = dict(what="ballerina")
    WHATS = ["ballerina", "conductor", "singer", "violinist", "songwriter", "juggler", "magician", "cyclist", "falconer", "applause"]

    def light_on(self, v, x, floor, wide=62, a=1.0, top=0.0):
        """A stage: light from above, and where it falls"""
        v.path([(x + top - 7, -150), (x + top + 7, -150), (x + wide, floor), (x - wide, floor)], 0, "text", 1, closed=True, fill=v.pal.mix("accent", "text", .65), fill_a=.10 * a)
        v.path(arc(x, floor, wide * 1.08, q=.17), 0, "text", 1, closed=True, fill=v.pal.mix("accent", "text", .55), fill_a=.20 * a)

    def draw_ballerina(self, v, t):
        p, floor, h, T = self.p, 116.0, 158.0, self.seconds
        self.light_on(v, 0, floor, 78)
        times, angles, opens, _ = spin(T)
        turning = step(p, .10, .14) * (1 - step(p, .60, .64))
        w, open_ = float(np.interp(t, times, angles)), float(np.interp(t, times, opens))
        ara, end = step(p, .63, .70) * (1 - step(p, .80, .86)), step(p, .82, .90)
        front = math.pi / 2                                              # the angle at which one sees the face
        q = w + front
        c = math.cos(q)
        breath = .6 * math.sin(1.4 * t)
        stand = (0.0, floor - 1)
        hip = (0 - 3 * ara, floor - .505 * h - .02 * h * turning - .01 * h * ara + 3 * end * abs(math.sin(math.pi * step(p, .90, .99))) * 4)
        reach, high = .16 * h + .20 * h * open_, .24 - .02 * open_
        ring = lambda d: (reach * math.cos(q + d), hip[1] - high * h - .06 * h * math.sin(q + d) * .3)
        spread_ = .62 + .75 * open_
        spun = [ring(spread_), ring(-spread_)]
        begin = [(-.13 * h, hip[1] - .05 * h + breath), (.13 * h, hip[1] - .05 * h + breath)]
        flying = [(-.36 * h, hip[1] - .26 * h), (.36 * h, hip[1] - .42 * h)]
        thanks = [(-.38 * h, hip[1] - .30 * h - 6 * math.sin(math.pi * step(p, .86, .97))), (.38 * h, hip[1] - .30 * h - 6 * math.sin(math.pi * step(p, .86, .97)))]
        hands = [mid(mid(mid(a, b, turning), d, ara), e, end) for a, b, d, e in zip(begin, spun, flying, thanks)]
        passe = mid((.18 * h * math.cos(q + .5), hip[1] + .235 * h), (.42 * h * math.cos(q), hip[1] + .06 * h), open_)
        free = mid(mid(mid((.05 * h, floor - 1), passe, turning), (-.48 * h, hip[1] - .10 * h), ara), (.09 * h, floor - 1), end)
        lean = .22 * ara + .03 * math.sin(q) * turning
        look = (c if turning > .5 else .5 * (1 - end) + .1) if ara < .5 else 1.0
        away = turning * step(-math.sin(q), .15, .5)
        # veils of light where the hands have been
        for s in (0, 1):
            for k in range(12, 0, -1):
                a, o = float(np.interp(t - .03 * k, times, angles)) + front, float(np.interp(t - .03 * k, times, opens))
                rr, dd = .16 * h + .20 * h * o, (.62 + .75 * o) * (1 - 2 * s)
                v.glow(rr * math.cos(a + dd), hip[1] - high * h - .02 * h * math.sin(a + dd), 9, .10 * turning * (1 - k / 13))
        behind = [k for k in (0, 1) if turning > .5 and math.sin(q + (spread_, -spread_)[k]) < -.1]
        who = self.who(0)
        rose = v.pal.mix("accent", "text", .30)
        turned = -1 if passe[0] > 0 else 1
        body(v, hip, h, rose, (who[0], who[1], "bun" if who[2] != "bald" else "bald"), hands, [stand, free], lean=lean, face=look, turn=max(.25, abs(math.sin(q))) if turning > .5 else .7, knees=(1, turned if turning > .5 else -1 if end > .5 else 1), dress="tutu", legs=v.pal.mix(who[0], "text", .35), away=away, back=behind)
        for k in range(3):                                               # the tutu lies out by the turning
            rx, ry = .27 * h - 4 * k, .050 * h + 2.2 * k * .5
            tilt = .10 * math.sin(q) * turning - .35 * ara
            v.path(put([(rx * math.cos(b) * (1 + .03 * math.sin(14 * b)), ry * math.sin(b)) for b in np.linspace(0, TAU, 57)], hip[0], hip[1] - .02 * h + 2.0 * k, tilt), .7, "text", .6, closed=True, fill=v.pal.mix(rose, "text", .25 + .2 * k), fill_a=.55)
        for k in range(7):                                               # roses at the end
            f = (p - .90 - .008 * k) * T
            if f > 0:
                x = (-1) ** k * (34 + 17 * k)
                y = min(floor + 4 + 2 * (k % 3), -150 + 190 * f + 60 * f * f)
                v.path([(x, y), (x + 9, y + 3)], 1.2, (.30, .50, .25), 1)
                v.dot(x, y, 3.4, "accent", 1)

    def draw_conductor(self, v, t):
        floor = 140.0
        now = self.begins + t
        beat = t / .80
        n, f = int(beat), beat % 1
        spots = ((0, 26), (-38, 10), (42, 8), (6, -38))
        a, b = spots[n % 4], spots[(n + 1) % 4]
        g = f ** 1.35
        tip = lambda f_, n_: (lambda a, b, g: (a[0] + (b[0] - a[0]) * g, a[1] + (b[1] - a[1]) * g - 15 * math.sin(math.pi * g) * (b != spots[3])))(spots[n_ % 4], spots[(n_ + 1) % 4], f_ ** 1.35)
        v.path([(-186, 60), (186, 60)], .8, "steel", .3)
        rows = ((10, -84, 158, 40, .82), (9, -42, 152, 46, .60), (7, 4, 146, 54, .0))
        k = 0
        for row, (many, y0, wide, h, low) in enumerate(rows):
            for i in range(many):
                q = (i + .5) / many * 2 - 1
                x, y = wide * q * 1.12, y0 + 30 * q * q
                band = low + (.18 + .1 * (row == 2)) * (i / many)
                heard = float(self.heard.loud(now, "music", min(.9, .05 + .9 * (i / many)), min(1.0, .2 + .9 * (i / many))))
                due = (n + i + row) % 4 == 0
                lit = max(.25, min(1, 1.5 * heard), math.exp(-3.5 * f) * due)
                v.glow(x, y - .3 * h, .62 * h, .42 * lit)
                sway = 2 * math.sin(math.pi * beat + .3 * i)
                coat = v.pal.mix("field", "silver", .14 + .16 * lit)
                bow = math.sin(math.pi * beat + row)
                side = -1 if q > 0 else 1
                if row == 2:                                             # violins
                    person(v, x + .4 * sway, y, h * 1.9, coat, self.who(k), ((-side * 11, -26), (side * 13 + 5 * bow, -20 - 5 * bow)), sit=True, look=side, a=1, night=True)
                    v.path(put(box(0, 0, 17, 6, 3), x - side * 6, y - 27, -side * .35), .5, "text", .6, closed=True, fill=self.wood(v, .05))
                    v.path([(x + side * 13 + 5 * bow, y - 20 - 5 * bow), (x - side * 13 + 5 * bow, y - 38 - 5 * bow)], .9, "text", .9)
                elif row == 1:                                           # low strings and winds
                    person(v, x + .4 * sway, y, h * 1.8, coat, self.who(k), ((-6, -24), (9 + 4 * bow, -10)), sit=True, look=side, a=1, night=True)
                    if i % 3:
                        v.path(box(x, y - 6, 12, 18, 5), .5, "text", .6, closed=True, fill=self.wood(v, .15))
                        v.path([(x, y - 14), (x - 3, y - 32)], 1.8, self.wood(v, .4), 1)
                        v.path([(x - 11 + 5 * bow, y - 6), (x + 13 + 5 * bow, y - 9)], .9, "text", .9)
                    else:
                        v.path([(x + side * 2, y - 29), (x + side * 13, y - 19)], 2.2, "silver", 1, cap=True)
                else:                                                    # brass, and drums in the middle
                    person(v, x + .4 * sway, y, h * 1.8, coat, self.who(k), ((-6, -21 - 4 * abs(bow) * (i == 4)), (6, -21 - 4 * abs(bow) * (i != 4) * (i in (4, 5)))), sit=True, look=side if i not in (4, 5) else 0, a=1, night=True)
                    if i in (4, 5):
                        v.path(arc(x, y - 8, 11, 0, math.pi, .9), .6, "text", .8, closed=True, fill=v.pal.mix("accent", "steel", .4))
                        v.path(arc(x, y - 8, 11, q=.25), .6, "text", .8, closed=True, fill="silver")
                    else:
                        v.path([(x + side * 2, y - 22), (x + side * 15, y - 25)], 2, "accent", 1)
                        v.path([(x + side * 13, y - 25), (x + side * 19, y - 30), (x + side * 19, y - 20)], .5, "accent", 1, closed=True, fill="accent")
                if due and f < .5:
                    v.spark(x, y - .55 * h, .8 * math.exp(-5 * f), .8)
                k += 1
        # who conducts, from behind
        v.path(box(0, floor + 4, 84, 12, 2), .8, "light", .7, closed=True, fill=self.wood(v, .35))
        x, y = tip(f, n)
        cx, cy = 26.0, 18.0
        hand = (cx + 14 + .62 * x, cy + .62 * y)
        other = (-cx - 14 - .45 * x, cy + 4 + .45 * y + 5 * math.sin(.7 * t))
        lift = 1.6 * math.exp(-5 * f)
        got = body(v, (0, floor - 62 - lift), 128, v.pal.mix("main", "background", .15), self.who(7), [other, hand], [(-9, floor - 2), (9, floor - 2)], face=.1, turn=1.0, away=1, knees=(1, -1), lean=.03 * math.sin(math.pi * beat / 2))
        hx, hy = got["hands"][1]
        end = lambda q: (hx + .55 * q[0] + 12, hy - 24 + .30 * q[1])
        for j in range(14, 0, -1):
            s = beat - .035 * j
            if s > 0:
                v.glow(*end(tip(s % 1, int(s))), 6, .22 * (1 - j / 15), "text")
        v.path([(hx, hy), end((x, y))], 1.4, "text", 1, cap=True)
        v.spark(*end((x, y)), .55 + .45 * math.exp(-6 * f), .8, "text")
        v.tick(beat, x, 0, "card", .22, height=.6 if n % 4 else .3)

    def draw_singer(self, v, t):
        floor, h, now = 104.0, 150.0, self.begins + t
        loud = float(self.heard.loud(now))
        self.light_on(v, 0, floor, 58, 1 + loud)
        mouth = (4, floor - .85 * h)
        for s in (-1, 1):                                                # the sound goes out, in the colors of its bands
            for k in range(26, 0, -1):
                back = k * .055
                z = float(self.heard.loud(now - back))
                r = 16 + 6.6 * k
                line = arc(*mouth, r + 5 * z, -.72, .72, n=17) if s > 0 else arc(*mouth, r + 5 * z, math.pi - .72, math.pi + .72, n=17)
                v.path(line, .7 + 4.2 * z, "accent" if k % 3 else "light", (.10 + .9 * z) * (1 - k / 27) ** .8, cap=True)
        sway = 2.5 * math.sin(1.1 * t)
        hip = (sway * .4, floor - .485 * h)
        up = .5 + .5 * math.sin(.55 * t)
        free = (hip[0] - .30 * h - 6 * up, hip[1] - (.16 + .28 * up) * h)
        mic = (13, floor - .80 * h)
        body(v, hip, h, "accent", self.who(0), [free, (mic[0] + 1, mic[1] + 9)], [(-8, floor - 1), (9, floor - 1)], lean=.012 * sway, face=.45, turn=.9, knees=(1, -1), dress="skirt" if self.seed % 2 else None, mouth=.25 + 1.6 * loud, nod=-.10 * up)
        v.path([(18, floor), (18, floor - .62 * h), mic], 1.8, "silver", 1)
        v.path([(8, floor + 1), (28, floor + 1)], 3, "silver", 1, cap=True)
        v.path([mic, (mic[0] - 3.5, mic[1] - 5)], 6, v.pal.mix("silver", (0, 0, 0), .3), 1, cap=True)
        for k in range(17):                                              # those who listen
            x = -176 + 22 * k
            y = 140 + 5 * (k % 2) + 1.5 * math.sin(1.1 * t + k)
            v.path([(x - 7, y + 14), (x + 7, y + 14)], 15, v.pal.mix("background", "main", .28), 1, cap=True)
            v.dot(x, y, 8, v.pal.mix("background", "main", .28), 1)
            if k % 2:
                lx, ly = x + 9 + 7 * math.sin(1.1 * t), y - 25 - 2 * math.cos(1.1 * t)
                v.path([(x + 8, y + 8), (lx, ly)], 4, v.pal.mix("background", "main", .28), 1, cap=True)
                v.spark(lx, ly - 2, .5 + .3 * math.sin(2 * t + k), .7)

    def draw_violinist(self, v, t):
        floor, h, now = 94.0, 158.0, self.begins + t
        loud = float(self.heard.loud(now, "music"))
        self.light_on(v, -30, floor, 62)
        stroke = math.sin(1.9 * t) * (1 + .12 * math.sin(.7 * t))
        sway = 2.5 * math.sin(.95 * t)
        hip = (-34 + .5 * sway, floor - .485 * h)
        chin = (hip[0] + 11 + .5 * sway, hip[1] - .315 * h)
        w = -.10 + .02 * sway
        along = lambda d, up=0.0: put([(d, -up)], *chin, w)[0]
        bridge = along(23, 3)
        way = (.42, -.907)                                               # of the bow
        frog = (bridge[0] - way[0] * (12 + 26 * (stroke + 1) / 2), bridge[1] - way[1] * (12 + 26 * (stroke + 1) / 2))
        tip = (frog[0] + way[0] * 60, frog[1] + way[1] * 60)
        # the sound: ribbons that leave the violin
        for k in range(5):
            line = []
            for q in np.linspace(0, 1, 34):
                z = float(self.heard.loud(now - 1.6 * q, "music", k / 6, k / 6 + .3))
                line.append((bridge[0] + 26 + 150 * q, bridge[1] - 8 - 26 * q + (k - 2) * 15 * q + (5 + 34 * z) * q ** .5 * math.sin(9 * q - 4.2 * t + k)))
            v.path(line, 1.6, ("accent", "light", "main", "accent", "silver")[k], .75, cap=True)
            v.spark(*line[int((t * .33 + k * .21) % 1 * 33)], .7, .7)
        hold = along(50, -1)
        got = body(v, hip, h, v.pal.mix("main", "background", .1), self.who(2), [frog, hold], [(-42, floor - 1), (-25, floor - 1)], lean=.02 * sway, face=.7, turn=.6, nod=.16, knees=(1, -1), back=(1,))
        violin = [(0, 4), (3, 9), (10, 9.5), (15, 5.5), (20, 5.5), (25, 8.5), (32, 7), (34, 1), (32, -5), (25, -6.5), (20, -4), (15, -4), (10, -7.5), (3, -7), (0, -2)]
        v.path(put([(a, b * .72) for a, b in violin], *chin, w), .8, "text", .6, closed=True, fill=self.wood(v, .02))
        v.path([along(20, 1), along(56, 1)], 3, v.pal.mix(self.wood(v, .6), (0, 0, 0), .3), 1, cap=True)
        v.path([along(3, 1.8), along(23, 3.4), along(56, 1.8)], .6, "text", .9)
        v.path([along(23, 0), along(23, 3.4)], 1.4, "silver", 1)
        v.path([frog, tip], 1.8, self.wood(v, -.1), 1, cap=True)
        v.path([(frog[0] + 2.4, frog[1] + 1.2), (tip[0] + 2.0, tip[1] + 1)], .8, "text", .95)
        v.spark(*bridge, .3 + .7 * min(1, 1.6 * loud), .9)
        v.dot(*got["hands"][0], .03 * h, self.who(2)[0], 1)
        # its string, much larger: the corner runs along two parabolas, forth and back
        y0, a, b = 130.0, -160.0, 160.0
        f = (t * .42) % 1
        q, side = (2 * f, 1) if f < .5 else (2 - 2 * f, -1)
        side = side * (1 if stroke > 0 or True else -1)
        high = (6 + 16 * min(1, 1.6 * loud))
        corner = (a + (b - a) * q, y0 - side * high * 4 * q * (1 - q))
        for s in (-1, 1):
            v.path([(a + (b - a) * x, y0 - s * high * 4 * x * (1 - x)) for x in np.linspace(0, 1, 31)], .6, "steel", .45, dash=(3, 3))
        v.path([(a, y0), corner, (b, y0)], 1.5, "accent", 1)
        v.spark(*corner, .8, .8)
        for x in (a, b):
            v.dot(x, y0, 2.6, "silver", 1)

    def draw_songwriter(self, v, t):
        p, floor, h = self.p, 118.0, 146.0
        self.light_on(v, -78, floor, 60)
        beat = .62
        n, f = divmod(t, beat)
        hip = (-84, floor - 50)
        v.path([(-100, floor - 46), (-68, floor - 46)], 5, self.wood(v, .1), 1, cap=True)
        for x in (-97, -84, -71):
            v.path([(x, floor - 45), (x + (x + 84) * .3, floor)], 2.4, self.wood(v, .3), 1)
        sway = 2 * math.sin(math.pi * t / beat / 2)
        strum = 9 * math.cos(TAU * f / beat)
        sound, w = (-76, floor - 73), -.42
        along = lambda d, up=0.0: put([(d, up)], *sound, w)[0]
        chord = [62, 50, 56, 44][int(t / (4 * beat)) % 4]
        body(v, hip, h, "main", self.who(5), [(sound[0] - 5, sound[1] + strum * .8), along(chord)], [(-58, floor - 1), (-46, floor - 8)], lean=.05 + .004 * sway, face=.8, turn=.6, knees=(-1, -1), nod=.18 + .02 * sway, mouth=.4 + .5 * math.sin(5 * t) * math.sin(.8 * t), back=(0, 1))
        shape = [(-34 * 1, 0)] + [(-14 + 20 * math.cos(b), 19 * math.sin(b)) for b in np.linspace(math.pi, math.pi / 2.6, 8)] + [(5, 13)] + [(12 + 12 * math.cos(b), 14 * math.sin(b)) for b in np.linspace(math.pi / 2, -math.pi / 2, 9)] + [(5, -13)] + [(-14 + 20 * math.cos(b), 19 * math.sin(b)) for b in np.linspace(-math.pi / 2.6, -math.pi, 8)]
        v.path(put(shape, *sound, w), 1, "text", .6, closed=True, fill=self.wood(v, -.0))
        v.path(arc(*along(3), 6.4), 1.2, self.wood(v, .5), 1, closed=True, fill=(.10, .06, .04))
        v.path([along(9), along(76)], 5, v.pal.mix(self.wood(v, .6), (0, 0, 0), .2), 1)
        v.path([along(76), along(88)], 7.5, self.wood(v, .3), 1)
        ring = math.exp(-2.5 * f)
        for s in range(5):
            up = -2.2 + 1.1 * s
            v.path([(along(d, up + ring * .9 * math.sin(math.pi * (d + 22) / 98) * math.sin(47 * t + s))) for d in np.linspace(-22, 76, 13)], .45, "text", .85)
        skin = self.who(5)[0]
        v.dot(sound[0] - 4, sound[1] + strum * .8, 4.6, skin, 1)
        for s in range(3):
            v.path([along(chord - 3 + 3 * s, 3.6), along(chord - 3 + 3 * s, -2)], 2.1, skin, 1, cap=True)
        v.tick(n * 6 + min(6.0, 6 * f / .30) if f < .30 else n * 6 + 6, -76, 40, "marimba", .5, height=.25 + .10 * (int(t / (4 * beat)) % 4) + .25 * min(1, f / .3))
        # the song: two lines on a sheet
        x0, x1 = -28.0, 170.0
        v.path(box(71, -74, 218, 132, 3), .8, "light", .6, closed=True, fill=v.pal.mix("field", "silver", .14))
        lines = (-116.0, -52.0)
        for y in lines:
            for k in range(5):
                v.path([(x0, y + 8 * k), (x1, y + 8 * k)], .7, "silver", .6)
            v.path([(x0 + 7 + 3.6 * math.sin(6.6 * q) * (1 - .4 * q), y + 40 - 48 * q) for q in np.linspace(0, 1, 25)], 1.4, "silver", .9)
        tune = (4, 2, 3, 5, 4, 2, 1, 2, 4, 5, 6, 5, 3, 2, 1, 0)
        many = len(tune)
        for k, high in enumerate(tune):
            at = .05 + .80 * k / many
            q = step(p, at, at + .045)
            if q <= 0:
                continue
            row = k // (many // 2)
            place = (x0 + 30 + 21 * (k % (many // 2)), lines[row] + 32 - 4 * high)
            wrong_ = k in (3, 9, 12)                                      # these did not please, and move
            moved = step(p, at + .10, at + .14) if wrong_ else 1.0
            place = (place[0], place[1] + 13 * (1 - moved) * (1 if k != 9 else -1))
            start = along(20)
            x, y = mid(start, place, q)
            y -= 30 * math.sin(math.pi * q)
            tone = v.pal.mix("text", "accent", 1 - step(p, at + .05, at + .12)) if moved >= 1 else "steel"
            v.path(put(arc(0, 0, 4.6, q=.72, n=15), x, y, -.35), 0, tone, 1, closed=True, fill=tone)
            v.path([(x + 4, y - 1), (x + 4, y - 23)], 1.2, tone, 1)
            if q < 1:
                v.spark(x, y, .9, .8)
            elif 0 < moved < 1:
                v.spark(x, y, .9, .9, "text")
        play = (p - .87) / .11                                           # and now all of it
        if play > 0:
            k = min(many - 1, int(play * many))
            v.glow(x0 + 30 + 21 * (k % 8), lines[k // 8] + 32 - 4 * tune[k], 18, .9)
            v.spark(x0 + 30 + 21 * (k % 8), lines[k // 8] + 32 - 4 * tune[k], .9, 1)

    GRAVITY = 9.80665 * 150 / 1.72                                       # units/s^2, for somebody 1.72 m tall who is drawn 150 high
    PATTERNS = ((3, .36, .40), (5, .27, .32))                            # balls, s between two throws, s that a ball stays in the hand

    def draw_juggler(self, v, t):
        floor, h = 122.0, 150.0
        change = .46 * self.seconds
        balls, beat, dwell = self.PATTERNS[t >= change]
        s = t if t < change else t - change
        self.light_on(v, 0, floor, 64)
        level = floor - .56 * h
        fade = min(step(abs(t - change), 0, .22), 1)
        wheel = 9.0
        x = 0.0
        hands = [holding(side, s, balls, beat, dwell, 34, 9) for side in (-1, 1)]
        hands = [(x + a, level - b) for a, b in hands]
        color = lambda k: ("accent", "light", "main", v.pal.mix("accent", "text", .5), v.pal.mix("main", "text", .4))[k]
        tilt = 3 * math.sin(1.2 * t)
        look = sum(cascade(k, s, balls, beat, dwell, 34, 9, self.GRAVITY)[0] for k in range(balls)) / 120
        plank = lambda d: (d * math.cos(.02 * tilt), floor - 20 + d * math.sin(.02 * tilt))        # on a board on a roller
        v.path(arc(3 * tilt, floor - wheel, wheel, n=25), 1.2, "light", .9, closed=True, fill="main")
        v.path([(3 * tilt, floor - wheel), (3 * tilt + wheel * math.cos(tilt / 3), floor - wheel + wheel * math.sin(tilt / 3))], 1.2, "light", .9)
        v.path([plank(-36), plank(36)], 4, self.wood(v, .05), 1, cap=True)
        body(v, (x - .3 * tilt, floor - 21 - .46 * h), h, "main", self.who(3), hands, [plank(-19), plank(19)], face=.5 * look, turn=1.0, knees=(1, -1), nod=-.05, lean=-.01 * tilt)
        for k in range(balls):
            for j in range(7, 0, -1):
                bx, by, held = cascade(k, s - .022 * j, balls, beat, dwell, 34, 9, self.GRAVITY)
                if not held:
                    v.dot(x + bx, level - 6 - by, 5.2 * (1 - .07 * j), color(k), .10 * fade)
            bx, by, held = cascade(k, s, balls, beat, dwell, 34, 9, self.GRAVITY)
            v.dot(x + bx, level - 6 - by, 5.6, color(k), fade)
            v.dot(x + bx - 1.6, level - 7.8 - by, 1.5, "text", .8 * fade)
            if not held:
                v.glow(x + bx, level - 6 - by, 13, .35 * fade)
        v.tick(s / beat + dwell / beat + (0 if t < change else 1000), hands[0][0], 40, "wood", .55, height=.35 + .3 * (int(s / beat) % 2) + .1 * (balls == 5))
        if abs(t - change) < .4:
            v.spark(0, level - 60, 1 - abs(t - change) / .4, 2)

    def bird(self, v, x, y, z, flap, face=1, tuck=0.0, tilt=0.0, color=None, sit=0.0):
        """A bird, from its side; flap -1 .. 1: where its wings are; tuck: they lie at the body"""
        color = color or v.pal.mix((.50, .34, .22), "silver", .10)
        to = lambda q: [(x + z * face * a, y + z * b) for a, b in put(q, 0, 0, tilt)]
        dark = v.pal.mix(color, (0, 0, 0), .35)
        body_ = put([(-15, 1), (-6, -4.2), (4, -5), (11, -3), (12, 0), (7, 3.6), (-3, 4.4)], 0, 0, -1.05 * sit)
        tail = put([(-13, 0), (-26, -3 + 2 * tuck), (-27, 3), (-13, 2.6)], 0, 0, -1.05 * sit)
        v.path(to(tail), 0, dark, 1, closed=True, fill=dark)
        for far in (1, 0):
            lift = -30 * flap * (1 - tuck)
            span = 1 - .75 * tuck
            wing = [(5, -3), (3 - 4 * tuck, -3 + .55 * lift), (-3 - 10 * tuck + 3 * far, -3 + lift * (1 - .08 * far)), (-9 - 9 * tuck, -2 + .86 * lift), (-10 * span - 8 * tuck, -1 + .35 * lift), (-7, 0)]
            wing = put(wing, 0, 0, -1.05 * sit)
            v.path(to(wing), .5, v.pal.mix(color, "text", .25), .8, closed=True, fill=dark if far else color)
        v.path(to(body_), 0, color, 1, closed=True, fill=color)
        head = put([(12, -2.5)], 0, 0, -1.05 * sit)[0]
        head = (head[0] + 3 * sit, head[1])
        v.dot(*to([head])[0], 4.6 * z, color, 1)
        v.path(to([(head[0] + 3.4, head[1] - 1.6), (head[0] + 8, head[1] + .8), (head[0] + 6.4, head[1] + 2.8), (head[0] + 3, head[1] + 1.8)]), 0, "accent", 1, closed=True, fill=v.pal.mix("accent", (0, 0, 0), .15))
        v.dot(*to([(head[0] + 1.6, head[1] - 1)])[0], .95 * z, (0, 0, 0), 1)

    def draw_magician(self, v, t):
        p, floor, h, T = self.p, 116.0, 146.0, self.seconds
        gone = step(p, .885, .905)
        self.light_on(v, 0, floor, 88)
        who = self.who(8)
        # the table with the hat
        tx = 82.0
        v.path([(tx - 26, floor - 52), (tx + 26, floor - 52), (tx + 22, floor), (tx - 22, floor)], .8, "light", .6, closed=True, fill=v.pal.mix("main", "background", .4))
        for k in range(5):
            v.path([(tx - 20 + 10 * k, floor - 50), (tx - 18 + 9 * k, floor)], .7, "light", .3)
        black = v.pal.mix("field", (0, 0, 0), .55) if v.pal.dark else (.12, .12, .15)
        tap = step(p, .44, .48) * (1 - step(p, .50, .54))
        rabbit = step(p, .50, .58) * (1 - step(p, .66, .70))
        rim = (tx, floor - 80)
        if rabbit > 0:                                                   # first behind the rim
            y = rim[1] + 12 - 26 * rabbit
            fur = (.94, .92, .90)
            for s in (-1, 1):
                w = .16 * s + .12 * math.sin(3 * t + s)
                v.path(put([(0, 0), (0, -22)], tx + 4 * s, y - 6, w), 6, fur, 1, cap=True)
                v.path(put([(0, -4), (0, -19)], tx + 4 * s, y - 6, w), 2.4, (.95, .70, .70), 1, cap=True)
            v.dot(tx, y, 10, fur, 1)
            for s in (-1, 1):
                v.dot(tx + 3.8 * s, y - 1.5, 1.4, (.1, .05, .05), 1)
            v.dot(tx, y + 2.2 + .4 * math.sin(11 * t), 1.3, (.9, .5, .5), 1)
        v.path([(tx - 14, rim[1]), (tx + 14, rim[1]), (tx + 12, floor - 53), (tx - 12, floor - 53)], .8, "silver", .8, closed=True, fill=black)
        v.path([(tx - 12.6, floor - 59), (tx + 12.6, floor - 59)], 4, "accent", 1)
        v.path(arc(*rim, 21, q=.16), .8, "silver", .9, closed=False, fill=None)
        v.path([(tx - 21, rim[1]), (tx - 14, rim[1] + 2.6), (tx + 14, rim[1] + 2.6), (tx + 21, rim[1])], 1.6, "silver", .9)
        # the magician
        fan = step(p, .10, .15) * (1 - step(p, .38, .42))
        lift = step(p, .70, .76)
        hip = (-14, floor - .485 * h)
        circle = TAU * p * 9
        left = mid(mid((-46, floor - 72), (-62, floor - 92), fan), (-54, floor - 128), lift)
        right = mid(mid(mid((24 + 9 * math.cos(circle), floor - 98 + 8 * math.sin(circle)), (38, floor - 92), fan), (tx - 34, floor - 104), tap + rabbit * .4 if tap + rabbit * .4 < 1 else 1), (34, floor - 130), lift)
        a = 1 - gone
        if a > 0:
            cape = "accent"
            v.path([(hip[0] - 13, hip[1] - 40), (hip[0] + 13, hip[1] - 40), (hip[0] + 32 + 2 * math.sin(t), floor - 8), (hip[0] - 32 + 2 * math.sin(t + 1), floor - 8)], 0, cape, 1, closed=True, fill=v.pal.mix("accent", (0, 0, 0), .45), fill_a=a)
            got = body(v, hip, h, black, who, [left, right], [(-23, floor - 1), (-5, floor - 1)], face=.4, turn=1.0, knees=(1, -1), a=a)
            wx, wy = got["hands"][1]
            w = -.7 + .5 * math.sin(circle) * (1 - fan) + 1.1 * tap - .5 * lift
            tip = (wx + 26 * math.cos(w), wy + 26 * math.sin(w))
            if fan < .5:
                v.path([(wx - 4 * math.cos(w), wy - 4 * math.sin(w)), tip], 2.6, (.08, .08, .10), a, cap=True)
                v.path([mid((wx, wy), tip, .82), tip], 2.8, "text", a, cap=True)
                v.spark(*tip, a * (.5 + .5 * abs(math.sin(4 * t))), .8)
        if fan > 0:                                                      # cards from hand to hand, and then a ring of them
            whirl = step(p, .22, .28)
            for k in range(20):
                f = (k / 20 + .35 * t) % 1
                q = mid(left, right, f)
                spring = (q[0], q[1] - 62 * math.sin(math.pi * f))
                b = TAU * f
                ring = (-14 + 104 * math.cos(b), floor - 104 + 30 * math.sin(b))
                x, y = mid(spring, ring, whirl)
                y = y + 60 * (1 - fan) ** 2
                wide = abs(math.cos(b * 1.5 + 2 * t)) * .8 + .2
                v.path(put(box(0, 0, 11 * wide, 15.5, 1.4), x, y, .5 * math.cos(b)), .5, "steel", fan, closed=True, fill="text" if v.pal.dark else "silver", fill_a=fan)
                v.dot(x, y, 2.4 * wide, "accent" if k % 2 else "main", fan)
            v.tick(t * .35 * 20, 0, 0, "card", .6 * fan, height=.6)
        if .50 < p < .56:
            v.spark(tx, rim[1] - 14, 1 - (p - .50) / .06, 2.2)
        if lift > 0:                                                     # a dove
            f = max(0.0, (p - .73) * T)
            x, y = -10 + 26 * math.sin(.9 * f) * min(1, f) + 30 * step(p, .9, 1), floor - 150 - 22 * f ** .8 + 4 * math.sin(3 * f)
            y = max(-112, y)
            v.glow(x, y, 26, .5 * lift)
            self.bird(v, x, y, .95 * lift, math.sin(9 * t), 1 if math.cos(.9 * f) > 0 else -1, color=(.95, .95, .97))
        puff = (p - .875) * T
        if puff > 0:                                                     # and nobody there
            for k in range(46):
                b, z = TAU * self.chance[k], self.chance[50 + k]
                r = (18 + 52 * z) * (1 - math.exp(-2.2 * puff))
                v.dot(-14 + r * math.cos(b) * .8, floor - 66 + 1.25 * r * math.sin(b) - 9 * puff, 10 + 12 * z, v.pal.mix("silver", "main", .25), .28 * math.exp(-.8 * puff))
                if k % 3 == 0:
                    v.spark(-14 + 1.7 * r * math.cos(b), floor - 66 + 1.7 * r * math.sin(b) + 12 * puff * puff, math.exp(-1.1 * puff) * min(1, 8 * puff), .8)
            y = min(floor - 2, floor - 60 + 60 * puff * puff)
            v.path(put([(-2, 0), (24, -3)], -20, y, .3), 2.6, (.08, .08, .10), 1, cap=True)
            v.path(put([(20, -2.6), (24, -3)], -20, y, .3), 2.8, "text", 1, cap=True)

    METRE = 36.0                                                         # units

    def draw_cyclist(self, v, t):
        with window(v):
            self.see_cyclist(v, t)

    def see_cyclist(self, v, t):
        times, way, speeds = ride(self.seconds)
        s, speed = float(np.interp(t, times, way)), float(np.interp(t, times, speeds))
        M, x0, y0 = self.METRE, -14.0, 82.0
        base = height(s)
        up = lambda x: y0 - M * (height(s + (x - x0) / M) - base)
        # the land
        sky = step(s, 40, 66)
        v.glow(96, -74 + 20 * (1 - sky), 90, .35 + .25 * sky)
        v.dot(96, -74 + 20 * (1 - sky), 17, v.pal.mix("accent", "text", .4), .95)
        for layer, (far, tone, high) in enumerate(((.05, .14, 46), (.14, .24, 30))):
            g = s * M * far
            line = [(x, 46 + 14 * layer + 8 * base * far - high * (.5 + .32 * math.sin(.019 * (x + g) + 2.2 * layer) + .18 * math.sin(.047 * (x + g)))) for x in np.linspace(-184, 184, 60)]
            v.path([(-184, 146)] + line + [(184, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", tone))
        for k in range(int((s * M - 260) // 88), int((s * M + 260) // 88) + 1):       # trees beside the road
            x = k * 88 + 31 * self.chance[k % 50] - s * M + x0
            if abs(x) < 182:
                y, z = up(x) - 4, .8 + .5 * self.chance[60 + k % 50]
                a = step(184 - abs(x), 0, 16)
                v.path([(x, y + 4), (x, y - 26 * z)], 3 * z, self.wood(v, .4), a)
                v.dot(x, y - 34 * z, 14 * z, v.pal.mix("main", "background", .35), a)
                v.dot(x + 6 * z, y - 27 * z, 10 * z, v.pal.mix("main", "background", .28), a)
        road = [(x, up(x)) for x in np.linspace(-184, 184, 80)]
        v.path(road + [(184, 146), (-184, 146)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", "steel", .45))
        v.path(road, 2.6, "silver", .9)
        for k in range(int((s - 7) / 1.5), int((s + 8) / 1.5) + 1):
            a, b = x0 + (k * 1.5 - s) * M, x0 + (k * 1.5 + .7 - s) * M
            if -180 < a and b < 180:
                v.path([(a, up(a) + 9), (b, up(b) + 9)], 1.6, "silver", .6)
        # the bicycle: 0.34 m wheels, 1.02 m apart, in the slope of the road
        w = -math.atan(slope(s))
        to = lambda q: put([(a * M, -b * M) for a, b in q], x0, up(x0), w)
        r, back, front, crank = .34, (-.42, .34), (.60, .34), (.02, .30)
        seat, bar = (-.14, .97), (.44, 1.02)
        for c in (back, front):
            q = to([c])[0]
            v.path(arc(*q, r * M, n=37), 2.2, "light", 1, closed=True)
            turn = s / r                                                 # it rolls and does not slip
            for k in range(7):
                b = turn + TAU * k / 7
                v.path([q, (q[0] + r * M * math.cos(b), q[1] + r * M * math.sin(b))], .5, "silver", .7)
        for a, b in ((back, crank), (crank, (-.10, .80)), ((-.10, .80), back), (crank, (.42, .84)), ((-.10, .80), (.41, .86)), ((.41, .90), front)):
            v.path(to([a, b]), 2.6, "accent", 1, cap=True)
        v.path(to([(-.22, .98), (-.04, .97)]), 4, (.1, .1, .1), 1, cap=True)
        v.path(to([(-.10, .80), (-.13, .96)]), 1.8, "silver", 1)
        v.path(to([(.41, .90), (.43, 1.0), (.52, .99), (.53, .90)]), 2, "silver", 1, cap=True)
        gear = 1.9 if slope(s) > .02 else 3.4                            # turns of the wheel for one of the crank
        steep = slope(s)
        coast = step(speed, 10.5, 11.5)
        cad = self.cranked(s, gear)
        pedals = [(crank[0] + .17 * math.cos(-b), crank[1] + .17 * math.sin(-b)) for b in (cad + math.pi, cad)]
        v.path(to(pedals), 1.8, "silver", 1)
        low = step(speed, 7, 12)                                         # bent down when it is fast
        hip = to([(-.13, 1.04)])[0]
        work = 1 - low
        lean = w * .4 + .62 + .22 * low
        body(v, hip, 1.72 * M * 1.02, "light", self.who(1), [to([(.50, 1.03)])[0], to([(.52, 1.01)])[0]], [to([pedals[0]])[0], to([pedals[1]])[0]], lean=lean, face=1, turn=.15, knees=(-1, -1), elbows=(-1, -1), nod=-.42 - .2 * low)
        if speed > 8:                                                    # the wind
            for k in range(9):
                f = (t * (1.1 + .5 * self.chance[k]) + self.chance[20 + k]) % 1
                y = up(x0) - 80 + 72 * self.chance[40 + k]
                v.path([(130 - 290 * f, y + 6 * w), (130 - 290 * f + 26, y)], .9, "text", .35 * step(speed, 8, 12) * math.sin(math.pi * f))
        else:
            for k in range(3):                                           # effort
                f = (t * 1.3 + k / 3) % 1
                if steep > .04:
                    v.dot(hip[0] + 42 + 12 * f, hip[1] - 48 + 24 * f * f, 1.3, "light", .8 * (1 - f))
        top = max(0.0, 1 - abs(s - 62) / 4)
        v.spark(x0 + 14, up(x0) - 62, .9 * top, 1.8)
        v.tick(s / 1.5, x0, up(x0), "card", .30, height=.5)

    def cranked(self, s, gear):
        """The angle of the crank after the way s: it does not jump when the gear changes"""
        out, at = 0.0, 0.0
        for a, b, g in ((0, 12, 2.6), (12, 60, 1.75), (60, 70, 2.8), (70, 112, 9.0), (112, 1e9, 3.4)):
            out += max(0.0, min(s, b) - a) / .34 / g
        return out

    def draw_applause(self, v, t):
        with window(v):
            self.see_applause(v, t)

    def see_applause(self, v, t):
        p, rows = self.p, ((10, -34, 78, 38), (9, 22, 96, 42), (8, 88, 120, 47))
        n = sum(q[0] for q in rows)
        phases, begin = clapping(n, self.seconds, self.seed)
        now = phases[min(len(phases) - 1, int(t / .01))]
        joined = abs(np.exp(1j * TAU * now).mean()) * step(p, .35, .5)
        v.path([(-186, -146), (186, -146), (186, 146), (-186, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", .10))
        v.glow(0, -30, 190, .30 + .25 * step(p, .05, .3))
        for x, w in ((-150, .30), (150, -.30), (-60, .10), (60, -.10)):       # the light of the hall
            w += .10 * math.sin(.5 * t + x)
            end = (x + 330 * math.sin(w), 180)
            v.path([(x - 4, -146), (x + 4, -146), (end[0] + 44, 180), (end[0] - 44, 180)], 0, "accent", 1, closed=True, fill=v.pal.mix("accent", "text", .5), fill_a=.07 * step(p, .3, .6))
        k = 0
        for row, (many, y0, h, apart) in enumerate(rows):
            v.path([(-186, y0 + .62 * h), (186, y0 + .62 * h), (186, 147), (-186, 147)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", .13 + .05 * row))
            for i in range(many):
                x = (i - (many - 1) / 2) * apart + 5 * (self.chance[k] - .5)
                f = now[k] % 1
                on = t > begin[k]
                stand = step(p, .56 + .16 * self.chance[50 + k], .62 + .16 * self.chance[50 + k])
                bounce = 3 * joined * math.exp(-5 * f)
                y = y0 - .24 * h * stand - bounce
                open_ = math.sin(math.pi * f ** .7) if on else .35             # they meet when the phase is whole
                lift = .05 * h * stand
                mx, my = x + .02 * h, y + .055 * h - lift
                gap = .025 * h + .11 * h * open_
                coat = v.pal.mix(("main", "accent", "light", "silver", v.pal.mix("main", "accent", .5))[(k * 7) % 5], "background", .30 - .12 * row)
                got = body(v, (x, y + .22 * h), h, coat, self.who(k), [(mx - gap, my + .02 * h * open_), (mx + gap, my + .02 * h * open_)], [(x - 6, y + .68 * h), (x + 6, y + .68 * h)], face=.35 * math.sin(.4 * t + k), turn=1.0, knees=(1, -1), mouth=.5 * stand)
                if on and f < .22:
                    a = 1 - f / .22
                    v.spark(mx, my, .55 * a, .55 + .3 * row / 2)
                    for q in (-1, 0, 1):
                        w = -math.pi / 2 + .6 * q
                        v.path([(mx + (6 + 9 * (1 - a)) * math.cos(w), my + (6 + 9 * (1 - a)) * math.sin(w)), (mx + (9 + 15 * (1 - a)) * math.cos(w), my + (9 + 15 * (1 - a)) * math.sin(w))], .9, "text", .8 * a, cap=True)
                if k % 4 == 0 and on:
                    v.tick(now[k], x, y, "clap", .55 + .25 * joined, height=self.chance[90 + k], name=f"clap{k}")
                k += 1
            for i in range(many + 1):                                    # the seats before them
                x = (i - many / 2) * apart
                v.path(box(x, y0 + .62 * h, apart * .90, .62 * h, 6), .8, "main", .5, closed=True, fill=v.pal.mix("background", "main", .20 + .06 * row))
        shower = step(p, .60, .68)
        for k in range(90):                                              # paper
            f = (t * (.10 + .06 * self.chance[k]) + self.chance[100 + k]) % 1
            x, y = -186 + 372 * self.chance[200 + k] + 14 * math.sin(7 * f + k), -150 + 300 * f
            wide = abs(math.cos(5 * t + k))
            v.path(put([(-3 * wide, -2), (3 * wide, -2), (3 * wide, 2), (-3 * wide, 2)], x, y, 2 * t + k), 0, "accent", 1, closed=True, fill=("accent", "light", "main", "text")[k % 4], fill_a=.9 * shower * min(1, 8 * f))

    def draw_falconer(self, v, t):
        with window(v):
            self.see_falconer(v, t)

    def see_falconer(self, v, t):
        p, floor, h, T = self.p, 104.0, 138.0, self.seconds
        v.glow(-90, -70, 130, .32)
        v.dot(-90, -70, 15, v.pal.mix("accent", "text", .5), .85)
        for layer, (tone, high, y) in enumerate(((.12, 52, 52), (.20, 34, 76), (.30, 14, 100))):
            line = [(x, y - high * (.5 + .3 * math.sin(.018 * x + 1.7 * layer) + .2 * math.sin(.043 * x + layer))) for x in np.linspace(-184, 184, 60)]
            v.path([(-184, 146)] + line + [(184, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", "main", tone))
        v.path([(-184, floor), (184, floor), (184, 146), (-184, 146)], 0, "main", 1, closed=True, fill=v.pal.mix("background", (.32, .36, .18), .55))
        px = 46.0
        call, release = step(p, .22, .30) * (1 - step(p, .95, 1.0) * .3), step(p, .72, .76) * (1 - step(p, .79, .84))
        glove = (px - 38, floor - 80 - 22 * release + 3 * math.exp(-max(0.0, (p - .455) * T) * 4) * (p > .455))
        rest = (px - 17, floor - 58)
        glove = mid(rest, glove, call)
        look = -1
        sitting = .455 < p < .76
        stroke = step(p, .52, .56) * (1 - step(p, .66, .70))
        other = mid((px + 15, floor - 58), (glove[0] + 9 + 3 * math.sin(3 * t), glove[1] - 14 + 4 * math.sin(3 * t)), stroke)
        got = body(v, (px, floor - .485 * h), h, v.pal.mix("accent", "background", .25), self.who(4), [other, glove], [(px - 9, floor - 1), (px + 8, floor - 1)], face=look, turn=.6, elbows=(1, 1), knees=(1, -1), nod=.20 * (1 - call) * 0 + (.22 if not sitting else -.02) * 1)
        gx, gy = got["hands"][1]
        v.path([mid(got["elbows"][1], (gx, gy), .45), (gx, gy)], 10, v.pal.mix((.45, .28, .16), "steel", .2), 1, cap=True)
        feet = (gx - 1, gy - 6)
        # the hawk: circles high, comes down like a stone, brakes, lands
        def flight(q):
            """-> place, size"""
            circle = lambda f: (18 + 96 * math.cos(f), -92 + 20 * math.sin(f), .95 + .2 * math.sin(f))
            a0 = TAU * .75
            if q < .33:
                return circle(a0 + TAU * (q - .33) * 4.2)
            if q < .455:
                f = (q - .33) / .125
                a, b = circle(a0), (feet[0], feet[1] - 17, 1.35)
                g = f ** 1.7
                x = a[0] + (b[0] - 60 - a[0]) * step(f, 0, .72) + 60 * step(f, .60, 1)
                y = a[1] + (b[1] + 14 - a[1]) * min(1, (f / .8) ** 1.9) - 14 * step(f, .78, 1)
                return x, y, a[2] + (1.35 - a[2]) * f
            if q < .76:
                return feet[0], feet[1] - 17, 1.35
            f = (q - .76) / .24
            return feet[0] - 150 * f + 46 * math.sin(math.pi * f) * 0 - 10 * f, feet[1] - 17 - 124 * f ** .85, 1.35 - .75 * f
        x, y, z = flight(p)
        x2, y2, _ = flight(p + .004)
        going = 1 if x2 > x else -1
        if p < .33:
            self.bird(v, x, y, z, .16 + .10 * math.sin(1.3 * t), going, tilt=-.05)
        elif p < .455:
            f = (p - .33) / .125
            brake = step(f, .74, .92)
            down = math.atan2(y2 - y, abs(x2 - x) + 1e-6)
            for k in range(8, 0, -1):
                q = flight(max(.33, p - .0045 * k))
                v.glow(q[0], q[1], 8, .16 * (1 - k / 9))
            self.bird(v, x, y, z, .9 * brake * abs(math.cos(14 * t)) + .25 * brake, going if brake < .5 else 1, tuck=.95 * step(f, .03, .18) * (1 - brake), tilt=down * (1 - brake) - .5 * brake)
        elif p < .76:
            fresh = (p - .455) * T
            open_ = math.exp(-1.6 * fresh) + step(p, .735, .76)
            self.bird(v, x, y, z, .7 * open_ * abs(math.sin(9 * t)), 1, tuck=1 - min(1, open_), sit=1 - .5 * min(1, open_))
            v.path([(gx + 2, gy), (gx + 6, gy + 12 + math.sin(2 * t))], 1, "silver", .9)
            if fresh < .8:
                v.spark(*feet, 1 - fresh / .8, 1.5)
        else:
            self.bird(v, x, y, z, .75 * math.sin(8.5 * t), -1, tilt=-.35)
            v.trail(lambda s: flight(p - (t - s) / T)[:2] if p - (t - s) / T > .76 else (feet[0], feet[1] - 17), t, .45, .6)
        for k in range(26):                                              # grass
            gx_ = -180 + 360 * self.chance[k]
            v.lines([((gx_ + q, 126), (gx_ + 2 * q + 1.6 * math.sin(1.2 * t + k), 108 + 8 * self.chance[30 + k])) for q in (-2, 0, 2)], 1, v.pal.mix("main", "accent", .35), .7)


def test():
    e, c = joint((0, 0), (3, 4), 4, 1)
    assert abs(math.hypot(*e) - 4) < 1e-9 and abs(math.dist(e, c) - 4) < 1e-9 and c == (3, 4)
    assert abs(math.hypot(*joint((0, 0), (30, 40), 4, 1)[1]) - 7.996) < 1e-9
    # juggling: Shannon's theorem, (flight + dwell) hands = (vacant + dwell) balls; the balls are where the hands are when they are held, and never jump
    g = Performer.GRAVITY
    for balls, beat, dwell in Performer.PATTERNS:
        assert abs((balls * beat - dwell + dwell) * 2 - (2 * beat - dwell + dwell) * balls) < 1e-9
        for k in range(balls):
            t = np.arange(400) * .005 + 20
            q = np.array([cascade(k, s, balls, beat, dwell, 34, 9, g) for s in t])
            assert np.hypot(*np.diff(q[:, :2], axis=0).T).max() < .005 * 700, "a ball jumps"
            for s, (x, y, held) in zip(t, q):
                if held:
                    hx, hy = holding(np.sign(x), s, balls, beat, dwell, 34, 9)
                    assert abs(hx - x) < 1e-6 and abs(hy - y) < 1e-6
        many = [sum(cascade(k, s, balls, beat, dwell, 34, 9, g)[2] and cascade(k, s, balls, beat, dwell, 34, 9, g)[0] < 0 for k in range(balls)) for s in np.arange(300) * .011]
        assert max(many) <= 1, "two balls in one hand"
    t, w, open_, L = spin(16.0)
    speed = np.gradient(w, t)
    assert speed[(open_ < .05) & (t > 4)].mean() > 1.5 * speed[(open_ > .9) & (t > 4)].mean() and abs(w[-1] / TAU - round(w[-1] / TAU)) < 1e-6
    for T in (12.0, 16.0, 25.0):
        t, x, s = ride(T)
        up, down = s[(x > 25) & (x < 50)], s[(x > 85) & (x < 110)]
        assert up.max() < 6 and (len(down) == 0 or down.max() > 1.5 * up.mean()), (up.max(), down)
    claps, _ = clapping(27, 16.0, 3)
    order = np.abs(np.exp(1j * TAU * claps).mean(1))
    assert order[500:640].mean() < .5 < .9 < order[1300:1600].mean() and np.diff(claps, axis=0).min() >= 0, (order[500:640].mean(), order[1300:1600].mean())
    times, lap = [.0, .5, .75], 2.0
    assert [round(struck(q, times, lap), 6) for q in (0, .5, .75, 2.0, 2.5)] == [1, 2, 3, 4, 5]
    table = Gathering(dict(what="round_table"), Rng(5))               # equals: nobody at the head, everybody once and equally long, and opposite each place there is another
    seats = [table.seat(k) for k in range(table.SEATS)]
    assert sorted(table.TURNS) == list(range(table.SEATS)) and min(abs(math.cos(q[0])) for q in seats) > .3, "a head of the table"
    assert np.ptp([b - a for a, b in map(table.turn, range(table.SEATS))]) < 1e-9 and abs(sum(q[1] for q in seats)) < 1e-9 and abs(np.mean([q[2] for q in seats]) - 70) < 1e-9
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for q in [k(dict(what=w), Rng(5)) for k in (Gathering, Performer) for w in k.WHATS]:
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 24):
                    q.draw(v, float(t), .5)
    print("performers all right")


if __name__ == "__main__":
    test()
