"""The picture "aquarium": five fish compete, and every contest puts them in another order. Outside the aquarium it does not matter much who won.

  contest       colors, then tails, then chess
  colors        only who is the most colorful
  tails         only who has the longest tail; it is measured
  chess         only the game: the plain gray fish gives its queen and mates (the last moves of Paul Morphy's game in the opera of Paris, 1858)
In the end the view always goes back: the numbers burst like bubbles, the aquarium is small on a window sill, and outside gulls and a whale go their way and do not look in.

  python3 aquarium.py         checks the orders, the moves and the mate, and draws everything once
"""
import contextlib
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import view
from rng import Rng
from stage import pink, step
from work import Gesture, mid, put

TAU = 2 * math.pi

# length and height of the body, length and width of the tail, colors: body, belly, pattern, fins
FISH = (dict(name="mandarin", long=43, high=21, tail=11, wide=15, tones=((.05, .36, .82), (.10, .72, .72), (1.0, .50, .10), (.96, .32, .20)), pattern="waves"),
        dict(name="veil", long=37, high=15, tail=46, wide=58, tones=((.52, .10, .36), (.72, .20, .40), (.36, .08, .40), (.76, .16, .34)), pattern="scales"),
        dict(name="gold", long=36, high=25, tail=25, wide=32, tones=((.98, .52, .14), (1.0, .78, .42), (.98, .66, .26), (1.0, .60, .24)), pattern="scales"),
        dict(name="angel", long=31, high=29, tail=17, wide=20, tones=((.88, .86, .72), (.95, .94, .88), (.16, .16, .20), (.80, .78, .62)), pattern="bars"),
        dict(name="gray", long=33, high=12, tail=8, wide=11, tones=((.50, .53, .55), (.68, .70, .70), (.42, .45, .47), (.56, .58, .60)), pattern="plain"))


def colorful(k):
    """How far its colors are from gray and from each other"""
    q = np.array(FISH[k]["tones"])
    return float((q.max(1) - q.min(1)).mean() + np.linalg.norm(q - q.mean(0), axis=1).mean())


ORDERS = dict(colors=sorted(range(5), key=lambda k: -colorful(k)), tails=sorted(range(5), key=lambda k: -FISH[k]["tail"]), chess=[4, 3, 2, 0, 1])
PLACES = ((0, -43), (-72, -34), (74, -24), (-122, 16), (124, 26))     # of the first to the last
PARTS = (("colors", .0, .17), ("tails", .17, .33), ("chess", .33, .70))
ENDS = .70                           # then the view goes back
WHITE, BLACK = 4, 1                  # who plays

# files a..h are 0..7, ranks 1..8 are 0..7
START = {"Kc1": 1, "Rd1": 1, "Qb3": 1, "Bg5": 1, "Pa2": 1, "Pb2": 1, "Pc2": 1, "Pe4": 1, "Pf2": 1, "Pg2": 1, "Ph2": 1,
         "Ke8": 0, "Qe6": 0, "Nd7": 0, "Bf8": 0, "Rh8": 0, "Pa7": 0, "Pe5": 0, "Pf7": 0, "Pg7": 0, "Ph7": 0}
MOVES = (("b3", "b8"), ("d7", "b8"), ("d1", "d8"))
square = lambda s: ("abcdefgh".index(s[0]), int(s[1]) - 1)
STEPS = dict(N=[(1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)], B=[(1, 1), (1, -1), (-1, 1), (-1, -1)], R=[(1, 0), (-1, 0), (0, 1), (0, -1)])
STEPS["Q"] = STEPS["K"] = STEPS["B"] + STEPS["R"]


def position(n):
    """{square: (piece, is it white)} after n moves"""
    at = {square(k[1:]): (k[0], w) for k, w in START.items()}
    for a, b in MOVES[:n]:
        at[square(b)] = at.pop(square(a))
    return at


def reaches(at, a):
    """The squares that the piece on a attacks"""
    kind, white = at[a]
    if kind == "P":
        return {(a[0] + s, a[1] + (1 if white else -1)) for s in (-1, 1)}
    out = set()
    for dx, dy in STEPS[kind]:
        x, y = a
        while True:
            x, y = x + dx, y + dy
            if not (0 <= x < 8 and 0 <= y < 8):
                break
            out.add((x, y))
            if (x, y) in at or kind in "NK":
                break
    return out


def checked(at, white):
    king = next(a for a, q in at.items() if q == ("K", white))
    return any(king in reaches(at, a) for a, q in at.items() if q[1] != white)


def moves(at, white):
    """All legal ones (without castling, taking in passing and promotion: none is possible here)"""
    out = []
    for a, (kind, w) in at.items():
        if w != white:
            continue
        to = reaches(at, a)
        if kind == "P":
            d = 1 if w else -1
            to = {b for b in to if b in at}
            for n in range(1, 3 if a[1] == (1 if w else 6) else 2):
                if (a[0], a[1] + n * d) in at:
                    break
                to.add((a[0], a[1] + n * d))
        for b in to:
            if b in at and at[b][1] == white:
                continue
            new = dict(at)
            new[b] = new.pop(a)
            if not checked(new, white):
                out.append((a, b))
    return out


def on_board(f, r):
    """The middle of a square (file, rank) on the screen: White sits at the left, the a-file is far"""
    d = (f + .5) / 8
    return (r - 3.5) * (15.5 + 5.0 * d), 52 + 52 * d ** 1.12


PIECES = dict(P=(9, 3.0), R=(11, 3.6), N=(12, 3.6), B=(14, 3.6), Q=(17, 4.2), K=(19, 4.3))


def piece(v, kind, x, y, white, turn=0.0, z=1.0):
    h, r = PIECES[kind]
    h, r = h * z, r * z
    tone, edge = ((.95, .91, .80), (.42, .34, .24)) if white else ((.24, .17, .20), (.80, .66, .56))
    to = lambda q: put([(a, -b) for a, b in q], x, y + 1.5, turn)
    v.path(to([(r * math.cos(g), .32 * r * math.sin(g)) for g in np.linspace(0, TAU, 17)]), .5, edge, 1, closed=True, fill=tone)
    if kind == "N":
        some = [(-r * .8, 0), (-r * .7, h * .30), (-r * .15, h * .52), (-r * .95, h * .50), (-r * 1.05, h * .66), (-r * .2, h * .93), (r * .05, h * 1.05), (r * .3, h * .90), (r * .85, h * .55), (r * .8, 0)]
        some = [(a if white else a, b) for a, b in some] if not white else [(-a, b) for a, b in some]
    else:
        waist, top = .34 * r, .62 * r
        side = [(.85 * r, 0), (.62 * r, h * .16), (waist, h * .36), (waist, h * .60), (top, h * .68)]
        side += dict(P=[(.5 * r, h * .74), (.62 * r, h * .86), (.35 * r, h)], R=[(.80 * r, h * .74), (.80 * r, h)], B=[(.55 * r, h * .74), (.62 * r, h * .84), (.12 * r, h)],
                     Q=[(.45 * r, h * .74), (.85 * r, h * .98), (.45 * r, h * .88), (.22 * r, h)], K=[(.45 * r, h * .74), (.75 * r, h * .90), (.16 * r, h * .92), (.16 * r, h * 1.08)])[kind]
        some = side + [(-a, b) for a, b in side[::-1]]
    v.path(to(some), .5, edge, 1, closed=True, fill=tone)
    if kind == "K":
        v.path(to([(-.42 * r, h * 1.01), (.42 * r, h * 1.01)]), 1.1, tone, 1)


def fish(v, k, x, y, t, face=1.0, z=1.0, vivid=1.0, spread=1.0, tilt=0.0, a=1.0):
    """One of FISH, its middle at (x, y); face: -1 .. 1 to which side it looks (0: it turns, seen from the front); vivid: 0 is almost gray; spread: of its fins"""
    q = FISH[k]
    L, H = q["long"], q["high"]
    if abs(face) < .16:
        face = .16 if face >= 0 else -.16
    gray = lambda c: tuple(p * vivid + (1 - vivid) * (.30 * c[0] + .59 * c[1] + .11 * c[2]) * .9 for p in c)
    body, belly, mark, fin = map(gray, q["tones"])
    beat = 5.2 + 1.1 * k
    bend = lambda s: (1.0 + 2.6 * max(0, .5 - s) ** 1.5) * math.sin(beat * t - 3.2 * (.5 - s) + k) * (.6 + .02 * L)                    # s: from the tail -.5 to the mouth .5
    c, w = math.cos(tilt), math.sin(tilt)

    def to(some):
        return [(x + z * face * (p * c + r * w), y + z * (r * c - p * w)) for p, r in some]
    dark = v.pal.mix(body, (0, 0, 0), .45)
    # the tail: rays, each a little later than the one before
    root = (-.46 * L, bend(-.46))
    rays, n = [], 15
    for i in range(n):
        g = (i / (n - 1) - .5) * 2
        long = q["tail"] * (1 - (.10 if q["tail"] > 20 else .28) * math.cos(math.pi * g / 2) ** 2) * (.80 + .20 * spread)
        line = []
        for f in np.linspace(0, 1, 7):
            line.append((root[0] - long * f, root[1] + g * q["wide"] / 2 * spread * f ** .75 + (1.0 + .10 * q["tail"]) * f * math.sin(beat * .62 * t - 3.0 * f - .5 * g) + .10 * q["tail"] * f * f))
        rays.append(line)
    v.path(to([root] + [r[-1] for r in rays]), 0, fin, 1, closed=True, fill=fin, fill_a=.35 * a)
    v.path(to(rays[0] + [r[-1] for r in rays[1:-1]] + rays[-1][::-1]), .7, v.pal.mix(fin, (1, 1, 1), .3), .9 * a, closed=True, fill=fin, fill_a=.55 * a)
    for r in rays[1:-1]:
        v.path(to(r), .7, v.pal.mix(fin, (1, 1, 1), .35), .55 * a)
    half = lambda s: H / 2 * max(0.0, 1 - abs((s - .07) / (.57 if s < .07 else .43)) ** 2.1) ** .75 + 1.4 * step(-s, .3, .5)
    along = np.linspace(-.5, .5, 25)
    # fins above and below
    tall = dict(angel=1.05, veil=.95, gold=.5, mandarin=.75, gray=.42)[q["name"]] * (H if q["name"] == "angel" else 15) * (.55 + .45 * spread)
    for s in (-1, 1):
        some, n = [], 9
        for i, f in enumerate(np.linspace(.22, -.36, n)):
            up = math.sin(math.pi * (i + .6) / n) ** .8 * tall * (1 if s < 0 else .72 if q["name"] != "angel" else 1)
            some.append((f * L - .45 * up + .8 * math.sin(beat * .5 * t + i), s * (half(f) + up) + bend(f)))
        v.path(to([(.22 * L, s * half(.22) * .8 + bend(.22))] + some + [(-.36 * L, s * half(-.36) * .8 + bend(-.36))]), .6, v.pal.mix(fin, (1, 1, 1), .3), .8 * a, closed=True, fill=fin, fill_a=.70 * a)
        for (p, r), f in zip(some, np.linspace(.22, -.36, n)):
            v.path(to([(f * L, s * half(f) * .8 + bend(f)), (p, r)]), .5, v.pal.mix(fin, (1, 1, 1), .4), .5 * a)
    edge = [(s * L, -half(s) + bend(s)) for s in along] + [(s * L, half(s) + bend(s)) for s in along[::-1]]
    v.path(to(edge), .9, dark, a, closed=True, fill=body, fill_a=a)
    low = [(s * L, .25 * half(s) + bend(s)) for s in along] + [(s * L, .93 * half(s) + bend(s)) for s in along[::-1]]
    v.path(to(low), 0, belly, 1, closed=True, fill=belly, fill_a=.65 * a)
    if q["pattern"] == "waves":
        for i in range(5):
            line = [(s * L, half(s) * (.62 - .34 * i + .16 * math.sin(17 * s + 1.8 * i)) + bend(s)) for s in np.linspace(-.40, .30, 21)]
            v.path(to(line), 1.9, mark, a, cap=True)
            v.path(to([(p, r + 1.3) for p, r in line]), .6, (.10, .10, .34), .6 * a)
    elif q["pattern"] == "bars":
        for s in (-.24, .02, .27):
            v.path(to([(s * L - 1.5 * abs(f), .95 * f * half(s) + bend(s)) for f in np.linspace(-1, 1, 7)]), 2.6, mark, .85 * a, cap=True)
    elif q["pattern"] == "scales":
        for i in range(7):
            for j in range(-2, 3):
                s = -.34 + .085 * i + (.042 if j % 2 else 0)
                r = j * .30 * half(s)
                v.path(to([(s * L + 1.9 * math.cos(g), r + 1.9 * math.sin(g) + bend(s)) for g in np.linspace(-1.2, 1.2, 6)]), .7, mark if i % 2 else dark, .55 * a)
    else:
        v.path(to([(s * L, -.05 * half(s) + bend(s)) for s in np.linspace(-.4, .28, 9)]), .8, mark, .8 * a)
    hx = .26 * L
    v.path(to([(hx + .06 * L * math.cos(g) - 1, .62 * half(.24) * math.sin(g) + bend(.24)) for g in np.linspace(1.9, 4.4, 9)]), .9, dark, .7 * a)                          # the gill
    flap = .5 + .5 * math.sin(3.4 * t + k)
    v.path(to([(.16 * L, 1.5), (.02 * L, 3 + 4 * flap), (-.05 * L, 6 + 5 * flap), (.05 * L, 6.5 + 3 * flap)]), .5, v.pal.mix(fin, (1, 1, 1), .4), .9 * a, closed=True, fill=fin, fill_a=.85 * a)
    ex, ey, er = .355 * L, -.20 * half(.32) - .4, 1.5 + .055 * H
    v.dot(*to([(ex, ey)])[0], er * z, (.97, .95, .88), a)
    v.dot(*to([(ex + .35, ey)])[0], .62 * er * z, (.05, .05, .07), a)
    v.dot(*to([(ex + .7, ey - .3 * er)])[0], .22 * er * z, (1, 1, 1), a)
    v.path(to([(.495 * L, .8), (.45 * L, 1.6 + .5 * math.sin(2.1 * t + k))]), .8, dark, a, cap=True)


class Aquarium(Gesture):
    """Five fish in an aquarium compete: contest (who has the finest colors, then who has the longest tail, then who plays chess best; each time the order is another one), or only one of the contests: colors, tails, chess. In the end the view goes back: the aquarium is small on a window sill, and outside, where gulls fly and a whale dives, nobody cares who won"""
    about = "what seems so important inside does not matter much outside, relative values, a bubble, ranking, comparison, vanity, status, competition, every measure has another winner, what counts depends on whom one asks, a small world and a large one, perspective (contest); beauty, showing off (colors); measuring, size, pride (tails); a quiet mind wins, strategy, sacrifice, the underrated one (chess)"
    options = dict(what="contest")
    WHATS = ["contest", "colors", "tails", "chess"]

    def draw(self, v, t, u):
        self.p, t = min(1.0, max(0.0, t / self.seconds)), max(0.0, t)
        with view(v):
            back = step(self.p, ENDS + .02, ENDS + .13)
            if back > 0:
                self.outside(v, t, back)
            with self.smaller_world(v, back):
                self.tank(v, t, back)

    def part(self, p):
        """-> which contest, how far it is, which one came before"""
        if self.what != "contest":
            return self.what, min(1.0, p / ENDS), None
        for n, (name, a, b) in enumerate(PARTS):
            if p < b:
                return name, (p - a) / (b - a), PARTS[n - 1][0] if n else None
        return "chess", 1.0, "tails"

    @contextlib.contextmanager
    def smaller_world(self, v, back):
        """The whole aquarium, which fills the view at first and then stands on the sill"""
        z = math.exp(math.log(.27) * back)
        x, y = -100 * (1 - z) / .73, 61.5 * (1 - z) / .73
        old = v.ox, v.oy, v.cx, v.cy, v.z, v.thick
        ox, oy = v.p(x, y)
        v.c.save()
        v.ox, v.oy, v.cx, v.cy, v.z, v.thick = ox, oy, 0, 0, old[4] * z, max(.3, old[5] * z)
        try:
            v.c.new_path()
            for k, q in enumerate(box(0, 0, 366, 286, 26 * (1 - back) + 6 * back)):
                (v.c.line_to if k else v.c.move_to)(*v.p(*q))
            v.c.close_path()
            v.c.clip()
            yield
        finally:
            v.ox, v.oy, v.cx, v.cy, v.z, v.thick = old
            v.c.restore()

    # ---- where the fish are
    def roam(self, k, t):
        q = self.chance[10 * k:][:4]
        return 128 * math.sin((.24 + .10 * q[0]) * t + TAU * q[1]) , -30 + 24 * k - 26 + 13 * math.sin((.5 + .2 * q[2]) * t + TAU * q[3])

    def judged(self, name, k, t):
        x, y = PLACES[ORDERS[name].index(k)]
        x += 26 if name == "tails" and x == 0 else 0                     # (the longest tail needs room)
        return x + 3.5 * math.sin(.9 * t + 2 * k), y + 3.0 * math.sin(1.3 * t + k)

    def carrying(self, f):
        """-> (which move, how far) while pieces are moved; f: how far the game is"""
        g = (f - .13) / .21
        n = min(3, max(0, int(g))) if g > 0 else 0
        return n, step(g - n, .33, .70) if g > 0 and n < 3 else 0.0, g

    def player(self, k, t, f):
        """Where a player is: it waits at its side, and takes its pieces with the mouth"""
        s = -1 if k == WHITE else 1
        rest = s * 112 + 2 * math.sin(t + k), 40 + 3 * math.sin(1.3 * t + k)
        game = self.carrying(f)[2]
        n = 1 if k == BLACK else 0 if game < 1.5 else 2                  # its move; it comes while the other one goes
        g = step(game - n, .33, .70)
        a, b = (on_board(*square(q)) for q in MOVES[n])
        kind = position(n)[square(MOVES[n][0])][0]
        px, py = mid(a, b, g)
        high = PIECES[kind][0] * .8 + 15 * math.sin(math.pi * g)
        nose = px + s * .5 * FISH[k]["long"], py - high
        return mid(rest, nose, step(game - n, -.25, .33) * (1 - step(game - n, .70, 1.25)))

    def where(self, k, t):
        p = min(1.0, max(0.0, t / self.seconds))
        name, f, before = self.part(p)
        start = self.judged(before, k, t) if before else self.roam(k, t)
        if name != "chess":
            return mid(start, self.judged(name, k, t), step(f, .08, .42) if before is None else step(f, 0, .32))
        if k in (WHITE, BLACK):
            x = self.player(k, t, f)
        else:                                                            # the others look on
            x = {0: (-52, -22), 2: (52, -26), 3: (0, -50)}[k]
            x = x[0] + 4 * math.sin(.7 * t + k), x[1] + 3 * math.sin(1.1 * t + 2 * k)
        x = mid(start, x, step(f, 0, .15))
        return mid(x, self.judged("chess", k, t), step(f, .79, .90))

    def shown(self, name, f):
        """How much of the numbers is seen"""
        return step(f, .42, .52) * (1 - step(f, .93, 1.0) * (self.what == "contest")) if name != "chess" else step(f, .84, .90)

    # ---- the aquarium
    def tank(self, v, t, back):
        p = self.p
        name, f, _ = self.part(p)
        n = 60
        for k in range(n):
            q = k / (n - 1)
            v.rects([(-184, -144 + 288 / n * k, 368, 288 / n + .7)], v.pal.mix(v.pal.mix((.22, .60, .70), "main", .15), v.pal.mix((.03, .15, .27), "main", .12), q ** .8))
        for k in range(6):                                               # light that comes down
            x = -170 + 68 * k + 12 * pink(.25 * t, k)
            v.path([(x, -130), (x + 24, -130), (x - 30, 122), (x - 84, 122)], 0, "text", 1, closed=True, fill=(.80, .96, .95), fill_a=.045 + .02 * math.sin(.8 * t + 2 * k))
        for k in range(17):                                              # plants
            side = -1 if k % 2 else 1
            x = side * (182 - 5.5 * k * (.6 + .4 * self.chance[100 + k])) if k < 13 else side * (100 - 9 * (k - 13))
            high = (66 + 96 * self.chance[120 + k]) if k < 13 else 26
            green = v.pal.mix((.16, .50, .30), (.45, .62, .22) if k % 3 == 0 else (.06, .30, .28), .6 * self.chance[140 + k])
            line = [(x + 13 * q * pink(.35 * t, .5 * k) + 5 * q * math.sin(4 * q + .9 * t + k), 124 - high * q) for q in np.linspace(0, 1, 12)]
            v.path(line, 1.6, green, .95, cap=True)
            for i in range(1, 11):
                for s in (-1, 1):
                    a, b = line[i]
                    v.path([(a, b), (a + s * 6, b - 4), (a + s * 11 * (1 - .05 * i), b - 4 + 1.5 * math.sin(t + i + k))], 2.2, green, .85, cap=True)
        sand = v.pal.mix((.78, .66, .46), (.10, .26, .34), .30)
        v.path([(-184, 146)] + [(x, 108 + 4 * math.sin(.03 * x + 1) + 2 * math.sin(.09 * x)) for x in np.linspace(-184, 184, 60)] + [(184, 146)], 0, sand, 1, closed=True, fill=sand)
        for k in range(150):
            q = self.chance[200 + 4 * k:][:4]
            v.dot(-182 + 364 * q[0], 116 + 28 * q[1], .8 + 1.5 * q[2], v.pal.mix(sand, (.95, .90, .78) if k % 2 else (.35, .28, .24), .3 + .4 * q[3]), .9)
        pump = -150
        for k in range(15):                                              # bubbles
            g = (t * (.16 + .05 * self.chance[850 + k % 40]) + k / 15) % 1
            v.path(arc(pump + 7 * math.sin(9 * g + k) + 10 * g, 116 - 242 * g ** .9, 1.2 + 2.4 * g, n=13), .8, (.85, .97, 1), .75 * step(g, 0, .05), closed=True)
        chess = (step(f, .02, .12) if self.what == "contest" else 1) if name == "chess" else 0
        if chess > 0:
            self.board(v, t, f, chess)
        shown = self.shown(name, f)
        gone = step(p, ENDS + .01, ENDS + .17)
        order = ORDERS[name]
        for k in sorted(range(5), key=lambda k: k in (WHITE, BLACK)):
            (x, y), (x1, y1) = self.where(k, t), self.where(k, t + .12)
            near = (x1 - x) / .12
            look = 1.0 if x < 0 else -1.0                                # to the middle, when it rests
            if name == "chess":
                look = 1.0 if k == WHITE else -1.0 if k == BLACK else look
            if k == order[0] and name != "chess":
                look = 1.0
            look = look + (1.0 - look) * step(p, ENDS + .10, ENDS + .15)                            # all look out at the whale
            free = 1 - step(f, .02, .12) if name == "chess" and k in (WHITE, BLACK) else 1
            face = math.tanh(1.6 * look * (1 - min(1, abs(near) / 22) * free) + near / 9 * free)
            r = order.index(k)
            vivid = .92
            if name == "colors":                                         # each shows what it has
                g = step(f, .10, .40)
                vivid = .50 + .50 * g + .16 * g * math.sin(3.1 * t + k) * (r < 3)
            spread = 1.0
            if name == "tails":
                spread = 1 + .22 * step(f, .16, .40) * (.8 + .2 * math.sin(2 * t + k))
            if shown > 0 and r == 0 and gone < .5:
                v.glow(x, y, 50, .55 * shown * (1 - 2 * gone))
            fish(v, k, x, y, t, face, 1.0, min(1.1, vivid), spread, .10 * math.sin(.8 * t + k) + .004 * (y - y1) / .12)
            if name == "tails":
                self.measure(v, k, x, y, face, step(f, .30, .44) * (1 - step(f, .88, .97)), order)
            self.number(v, k, r, x, y, shown, gone, t)
        self.sign(v, name, f, t, 1 - gone)
        # the surface and the glass
        top = [(x, -128 + 1.6 * math.sin(.06 * x + 1.7 * t) + .9 * math.sin(.13 * x - 2.1 * t)) for x in np.linspace(-184, 184, 70)]
        v.path([(-184, -146)] + top + [(184, -146)], 0, "text", 1, closed=True, fill=v.pal.mix((.55, .66, .70), "background", .45))
        v.path(top, 1.6, (.86, .98, 1), .85)
        for x in (-150, -138):
            v.path([(x, -100), (x - 14, 20)], 5 if x == -150 else 2, (1, 1, 1), .10, cap=True)
        if back > 0:
            v.path(box(0, 0, 364, 284, 6), 7, (.80, .92, .95), .9 * back, closed=True)

    def number(self, v, k, r, x, y, shown, gone, t):
        """The place that a fish got, in a bubble; in the end they rise and burst"""
        if shown <= 0:
            return
        high = FISH[k]["high"] / 2 + dict(angel=30, veil=16).get(FISH[k]["name"], 13) + 10
        rise = 190 * max(0.0, gone - .06 * k) ** 1.5
        bx, by = x + 3 * math.sin(3 * rise / 20 + k) * min(1, rise / 10), y - high - rise
        a = shown * (1 - step(-by, 112, 122))
        size = (11.5 if r == 0 else 8.5) * (.6 + .4 * shown)
        v.path(arc(bx, by, size, n=25), 1.3, "accent" if r == 0 else (.88, .97, 1), a, closed=True, fill=v.pal.mix("accent", (0, 0, 0), .25) if r == 0 else (.10, .28, .38), fill_a=.75 * a)
        v.dot(bx - .4 * size, by - .45 * size, .16 * size, (1, 1, 1), .9 * a)
        v.words(bx, by + .36 * size, str(r + 1), 1.15 * size, (1, 1, 1), a, bold=True, align=.5)

    def measure(self, v, k, x, y, face, a, order):
        """A ruler along the tail"""
        if a <= 0:
            return
        q = FISH[k]
        s = 1 if face >= 0 else -1
        x0, long, low = x - s * .46 * q["long"], q["tail"] * a, y + max(q["wide"] / 2 * 1.2, q["high"] / 2) + 9
        tone = "accent" if order[0] == k else (.93, .97, .95)
        v.path([(x0, low), (x0 - s * long, low)], 1.6, tone, a, cap=True)
        for i in range(int(long / 5) + 1):
            v.path([(x0 - s * 5 * i, low), (x0 - s * 5 * i, low - (5 if i % 2 == 0 else 3))], 1.0, tone, a)
        for q in (x0, x0 - s * long):
            v.path([(q, low + 3), (q, low - 7)], 1.3, tone, a)

    def sign(self, v, name, f, t, a):
        """What counts now: colors, a ruler, or a chess piece"""
        a = a * step(f, 0, .10) * (1 - step(f, .92, 1.0))
        if a <= 0:
            return
        v.path(box(0, -108, 58, 23, 11), 1, (.90, .97, 1), .6 * a, closed=True, fill=(.05, .16, .24), fill_a=.62 * a)
        if name == "colors":
            for k, c in enumerate(((.95, .26, .20), (1.0, .66, .12), (.35, .78, .35), (.16, .55, .95), (.66, .34, .86))):
                v.dot(-18 + 9 * k, -108 + 1.2 * math.sin(2.2 * t - k), 3.6, c, a)
        elif name == "tails":
            v.path(box(0, -108, 42, 9, 1), .7, (.4, .3, .1), a, closed=True, fill=(.96, .82, .42), fill_a=a)
            for k in range(11):
                v.path([(-19 + 3.8 * k, -112.5), (-19 + 3.8 * k, -107 if k % 5 == 0 else -109.5)], .8, (.3, .2, .1), a)
        else:
            v.c.push_group()
            piece(v, "N", -10, -101.5, True, z=1.1)
            piece(v, "K", 9, -100, False, z=.85)
            v.c.pop_group_to_source()
            v.c.paint_with_alpha(a)

    def board(self, v, t, f, a):
        """The board, the pieces, and the king that falls"""
        v.c.push_group()
        edge = lambda r, d: ((r - 4) * (15.5 + 5.0 * d), 52 + 52 * d ** 1.12)
        frame = [edge(-.35, -.0), edge(8.35, 0), edge(8.35, 1.04), edge(-.35, 1.04)]
        v.path([(x, y + 7) for x, y in frame], 0, "text", 1, closed=True, fill=(.20, .12, .10))
        v.path(frame, .8, (.18, .10, .08), 1, closed=True, fill=(.44, .27, .18))
        for i in range(8):
            for r in range(8):
                light = (i + r) % 2                                      # a1 is dark
                v.path([edge(r, i / 8), edge(r + 1, i / 8), edge(r + 1, (i + 1) / 8), edge(r, (i + 1) / 8)], 0, "text", 1, closed=True, fill=(.86, .80, .66) if light else (.34, .46, .42))
        n, g, _ = self.carrying(f)
        at = position(n)
        fell = step((f - .76) * self.seconds * (.32 if self.what == "contest" else ENDS), .0, .7)
        moving = MOVES[n] if n < 3 and g > 0 else None
        for (i, r), (kind, white) in sorted(at.items()):                 # the far ones first
            x, y = on_board(i, r)
            if moving and (i, r) == square(moving[0]):
                continue
            if moving and (i, r) == square(moving[1]):
                x, y, = x + 26 * step(g, .8, 1), y
                if g > .8:                                               # it is taken
                    continue
            king = kind == "K" and not white
            if king and n >= 1 and not (n == 3 and fell > 0):
                v.glow(x, y - 8, 14, .4 * (n != 2) + .1)
            piece(v, kind, x, y, white, 1.35 * fell if king and n == 3 else 0.0)
        if moving:
            kind, white = at[square(moving[0])]
            x, y = mid(on_board(*square(moving[0])), on_board(*square(moving[1])), g)
            piece(v, kind, x, y - 15 * math.sin(math.pi * g), white)
        if n == 3 and fell < 1:
            x, y = on_board(*square("d8"))
            v.spark(x, y - 6, 1 - fell, 1.4)
        v.c.pop_group_to_source()
        v.c.paint_with_alpha(a)

    # ---- the world outside
    def outside(self, v, t, back):
        line, n = 6.0, 60
        for k in range(n):
            q = k / (n - 1)
            v.rects([(-184, -144 + (line + 144) / n * k, 368, (line + 144) / n + .7)], v.pal.mix(v.pal.mix((.30, .50, .72), "main", .15), (.98, .80, .62), q ** 1.6))
        for k in range(n):
            q = k / (n - 1)
            v.rects([(-184, line + 100 / n * k, 368, 100 / n + .7)], v.pal.mix((.46, .60, .66), (.05, .20, .32), q ** .7))
        s = max(0.0, self.p - ENDS - .08) / (.22 - .02) * 4.4            # the whale comes and goes, and the sea is as before
        up = step(s, .2, 1.4) * (1 - step(s, 2.6, 3.9))
        for k in range(46):
            q = self.chance[600 + 4 * k:][:4]
            y = line + 3 + 88 * q[1] ** 1.6
            w = 4 + 22 * q[1]
            x = -184 + 368 * q[0] + 5 * math.sin(.7 * t + k)
            v.path([(x - w, y), (x + w, y)], 1.0, (.93, .92, .84), .12 + .20 * (.5 + .5 * math.sin(1.3 * t + 2 * k)))
        if up > 0:
            self.fluke(v, 74, 50, up, s)
        for k in range(5):                                               # gulls
            q = self.chance[660 + 4 * k:][:4]
            x, y = -150 + 90 * k * .8 + (15 + 6 * q[0]) * (t - (ENDS + .05) * self.seconds), -92 + 50 * q[1] - 4 * math.sin(.9 * t + k)
            z, up_ = 6 + 6 * q[2], .5 + .8 * math.sin((5 + q[3]) * t + k)
            v.path([(x - z, y - .45 * z * up_), (x - .45 * z, y - .32 * z), (x, y), (x + .45 * z, y - .32 * z), (x + z, y - .45 * z * up_)], 1.6, (.97, .97, .95), .9, cap=True)
        # wall, frame, sill
        wall = v.pal.mix((.30, .25, .24), "background", .35)
        wood = v.pal.mix((.62, .48, .35), "background", .12)
        v.rects([(-184, -144, 18, 290), (166, -144, 18, 290), (-184, -144, 368, 15), (-184, 100, 368, 46)], wall)
        for some in ([(-166, -129), (166, -129)], [(-166, 100), (-166, -129)], [(166, 100), (166, -129)]):
            v.path(some, 7, wood, 1, cap=True)
        v.path([(-14, -129), (-14, 100)], 4, wood, 1)
        v.path([(-178, 100), (178, 100), (184, 112), (-184, 112)], 0, wood, 1, closed=True, fill=v.pal.mix(wood, (1, 1, 1), .10))
        v.rects([(-184, 112, 368, 5)], v.pal.mix(wood, (0, 0, 0), .35))
        v.path(arc(-98, 105, 56, q=.08), 0, "text", 1, closed=True, fill=(0, 0, 0), fill_a=.28)

    def fluke(self, v, x, y, up, s):
        """The tail of a whale: far away, and still larger than the whole aquarium"""
        deep, pale = (.10, .15, .20), (.52, .60, .64)
        z, turn = 1.0, .05 * math.sin(1.1 * s)
        drop = 112 * (1 - up)
        half = [(4.5, 40), (5, 10), (7, -14), (17, -30), (38, -43), (62, -46), (84, -38), (70, -55), (46, -66), (22, -66), (5, -57), (0, -52)]
        half = [(a, b * (.55 + .45 * up) if b < 0 else b) for a, b in half]
        both = half + [(-a, b) for a, b in half[-2::-1]]
        some, n = [], len(both)
        for k in range(n):                                               # rounded (Catmull and Rom)
            a, b, c, d = (np.array(both[(k + j) % n], float) for j in (-1, 0, 1, 2))
            some += [tuple(.5 * (2 * b + (c - a) * q + (2 * a - 5 * b + 4 * c - d) * q * q + (3 * b - a - 3 * c + d) * q ** 3)) for q in (0, .25, .5, .75)]
        v.c.save()
        v.c.new_path()
        for k, q in enumerate([(-184, -144), (184, -144), (184, y + 1), (-184, y + 1)]):
            (v.c.line_to if k else v.c.move_to)(*v.p(*q))
        v.c.close_path()
        v.c.clip()
        body = put(some, x, y + drop, turn, z)
        v.path(body, 1.2, v.pal.mix(deep, pale, .4), 1, closed=True, fill=deep)
        for side in (-1, 1):
            v.path(put([(side * 9, -26), (side * 24, -40), (side * 44, -50), (side * 64, -49)], x, y + drop, turn, z), 2.2, pale, .45, cap=True)
            v.glow(*put([(side * 40, -54)], x, y + drop, turn, z)[0], 20, .22 * up)
        for k in range(44):                                              # water runs off
            q = self.chance[700 + 3 * k:][:3]
            a = -80 + 160 * q[0]
            g = (1.1 * s + q[1]) % 1
            b = -40 + 8 * abs(a) / 80 + 80 * g * g
            px, py = put([(a, b)], x, y + drop, turn, z)[0]
            v.path([(px, py), (px, py + 4 + 5 * g)], 1.1, (.90, .96, 1), .75 * (1 - g) * step(up, .3, .8))
        v.c.restore()
        for k in range(4):                                               # rings on the water
            g = (.45 * s + k / 4) % 1
            v.path(arc(x, y + 2, 12 + 74 * g, q=.12), 1.4, (.92, .97, 1), .6 * (1 - g) * min(1, 2 * up), closed=True)


def test():
    assert ORDERS["colors"][0] == 0 and ORDERS["tails"][0] == 1 and ORDERS["chess"][0] == 4 and all(sorted(q) == list(range(5)) for q in ORDERS.values()), ORDERS
    assert ORDERS["colors"][-1] == 4 == ORDERS["tails"][-1] and ORDERS["chess"][-1] == ORDERS["tails"][0]                                    # the last of two is the first of the third
    for n, (a, b) in enumerate(MOVES):                                   # the game: legal moves, a check that can only be answered so, and mate
        assert (square(a), square(b)) in moves(position(n), int(n % 2 == 0)), (n, a, b)
    assert checked(position(1), 0) and moves(position(1), 0) == [(square("d7"), square("b8"))]
    assert checked(position(3), 0) and not moves(position(3), 0), "no mate"
    import colors
    import stage
    for what in Aquarium.WHATS:
        q = Aquarium(dict(what=what), Rng(5))
        for q.seconds in (8.0, 16.0, 25.0):
            for k in range(5):
                way = np.array([q.where(k, s) for s in np.arange(0, q.seconds, .02)])
                assert np.hypot(*np.diff(way, axis=0).T).max() < 9 * max(1, 16 / q.seconds) and np.abs(way[:, 0]).max() < 150, (what, q.seconds, k, np.hypot(*np.diff(way, axis=0).T).max(), np.abs(way[:, 0]).max())
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for q in [Aquarium(dict(what=w), Rng(5)) for w in Aquarium.WHATS]:
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 24):
                    q.draw(v, float(t), .5)
                    assert (v.ox, v.oy, v.cx, v.cy, v.z) == (32, 26, 0, 0, .17)
    print("aquarium all right")


if __name__ == "__main__":
    test()
