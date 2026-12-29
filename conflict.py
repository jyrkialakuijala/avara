"""The picture "conflict": from a doubt to a war it is one line, and only its amplitude differs; and what a refutation is good for.

  amplitude   one wave, from a doubt between two people to a war between crowds. Along the line the amplitude grows by the same FACTOR from step to step: a logarithmic scale, as
              Lewis F. Richardson (Statistics of Deadly Quarrels, 1960) proposed for all quarrels that kill. In the end it sinks. It does not become zero: they still differ, and talk
  arms_race   two sides build because the other one builds: Richardson's equations dx/dt = k y - a x + g, dy/dt = k x - a y + g. With k > a both grow without a limit;
              when they answer less than they tire (k < a), the same equations bring both down to g / (a - k)
  exchange    two people propose ideas, and each may accept, refute or bank those of the other. What is wrong becomes the ground under what holds, what is early waits on a shelf, and
              since a no is taken well, the next idea comes sooner
  one_way     the same, but only one side may refute. The other one falls silent, and the faults of the first, which nobody names, make the tower lean

  python3 conflict.py       tests
"""
import collections
import math

import numpy as np

import people
import pictures  # noqa: F401  (first: it and the modules below need each other)
from modern import arc, box
from performers import body
from rng import Rng
from stage import pink, step
from work import Work, mid, put

TAU = 2 * math.pi

# ------------------------------------------------------------------ amplitude
STEPS, FACTOR, LEAST = 5, 2.08, 3.6                           # how many; how much more from each to the next; the amplitude of the first
CROWD = (1, 1, 4, 12, 40)                                     # people on each side


def amplitude(q, calm=0.0):
    """At the place q (0 .. STEPS - 1) of the scale; calm: 0 as it is, 1 everywhere as small as a debate"""
    return LEAST * FACTOR ** (q + (min(q, 1.0) - q) * calm)


# ------------------------------------------------------------------ arms race
def race(seconds, k=.95, a=.45, g=.5, turn=.56, less=.12, n=2400):
    """Richardson's equations, x and y; from the part "turn" of the time on they answer less. -> t, x, y in parts of the highest"""
    t = np.linspace(0, seconds, n)
    dt, w = 9.0 / n, np.zeros((n, 2))                          # (9 units of time in a scene, however long it is)
    w[0] = .25, 0
    for i in range(1, n):
        answer = k + (less - k) * step(t[i] / seconds, turn, turn + .08)
        x, y = w[i - 1]
        w[i] = x + dt * (answer * y - a * x + g), y + dt * (answer * x - a * y + g)
    return t, *(w / w.max()).T


# ------------------------------------------------------------------ exchange
Idea = collections.namedtuple("Idea", "begin takes who kind answer slot")      # who: 0 left, 1 right; kind: sound, early, wrong; answer: accepted, banked, refuted
WELCOME, SILENCED = 1.09, .52                                 # what an answer does to the will to propose: a no that both may say; a no that only one may say
KINDS = ("wrong", "sound", "wrong", "early", "sound")          # of five ideas; their order is drawn


def talk(both, r, most=15):
    """-> [Idea] with times in parts of the whole talk, and the will of both sides after each idea. Whoever has the will saved up to 1 proposes"""
    will, saved, out, wills, deck, slots = [1.0, 1.0], [.5, .0], [], [], [], collections.Counter()
    now = 0.0
    while len(out) < most:
        wait = [(1 - s) / w for s, w in zip(saved, will)]
        who = 0 if wait[0] <= wait[1] else 1
        saved = [s + w * wait[who] for s, w in zip(saved, will)]
        saved[who] = 0.0
        if not deck:
            deck = list(KINDS)
            for i in range(4, 0, -1):
                j = r.below(i + 1)
                deck[i], deck[j] = deck[j], deck[i]
        kind = deck.pop()
        if both:
            answer = dict(sound="accepted", early="banked", wrong="refuted")[kind]
            will = [w * WELCOME for w in will]
        else:
            answer = "refuted" if who else "accepted"
            will[1] *= SILENCED if who else 1.0
        out.append(Idea(now, wait[who], who, kind, answer, slots[answer]))
        slots[answer] += 1
        wills.append(tuple(will))
        now += wait[who]
    return [i._replace(begin=i.begin / now, takes=i.takes / now) for i in out], wills


class Conflict(Work):
    """Disagreement in all its sizes, and what it is good for: amplitude (one wave from a doubt to a war, on a logarithmic scale, and down again to a conversation), arms_race (two sides build because the other builds, until they answer less), exchange (two people propose, and each may accept, refute or bank an idea of the other; what is refuted becomes the ground under what holds), one_way (only one side may say no: the other falls silent, and the tower of the first leans)"""
    about = ("conflict, war, fight, quarrel, argument, disagreement, escalation and de-escalation, tension, peace (amplitude); rivalry, mistrust, threat, an arms race, a spiral, disarmament (arms_race); "
             "debate, critique, review, science, refuting, proposing, negotiation, compromise, learning from a no, honest feedback, an agreement (exchange); power, silence, fear, "
             "nobody contradicts the boss, a bad decision (one_way). names: the five steps of amplitude; answers: the three words of exchange")
    options = dict(what="exchange", names=["doubt", "debate", "quarrel", "fight", "war"], answers=["accepted", "refuted", "banked"])
    least = dict(names=(STEPS, STEPS), answers=(3, 3))
    WHATS = ["amplitude", "arms_race", "exchange", "one_way"]

    def make(self, r):
        super().make(r)
        self.ideas = {w: talk(w == "exchange", Rng(self.seed))[0] for w in ("exchange", "one_way")}
        self.courses = {}

    def who(self, k):
        return people.families(9, self.seed, self.audience)[k % 9].member(k // 9, "adult")

    # ---- amplitude
    def draw_amplitude(self, v, t):
        p, left, wide, level = self.p, -158.0, 71.0, -48.0
        pen, calm = (STEPS - .5) * step(p, .04, .56) ** .9 - .02, step(p, .68, .90)
        beat = lambda q: math.sin(TAU * 1.55 * q - 2.2 * t) * (1 + .22 * pink(.35 * t + .9 * q, 1)) + .16 * math.sin(TAU * 4.1 * q + 3.1 * t)
        where = lambda q: (left + wide * q, level + amplitude(max(0, q), calm) * beat(q))
        for k in range(STEPS):                                          # the scale
            x, on = left + wide * k, step(pen, k - .25, k + .15)
            v.path([(x, level - 82), (x, 118)], .6, "steel", .30 * on, dash=(2, 4))
            v.words(x, 134, self.names[k], 13, v.pal.mix("light", "accent", k / (STEPS - 1)), on * (1 - .55 * calm * (k > 1)), bold=True, align=.5, most=66)
        if pen > 0:
            many = np.linspace(-.30, pen, max(3, int(150 * pen / STEPS) + 3))
            for a, b in zip(many[:-1:3], many[3::3]):                   # its color changes along the line
                q = [where(x) for x in np.linspace(a, b, 5)]
                hot = min(1.0, max(0.0, a) / (STEPS - 1)) * (1 - calm)
                v.path(q, 1.5 + 1.5 * hot, v.pal.mix("light", "accent", hot), .95, cap=True)
            v.spark(*where(pen), 1 - step(p, .56, .66), 1 + .4 * pen / STEPS)
            if calm > 0:                                                # what is left of it is a conversation: a light goes to and fro
                v.trail(lambda s: where(.5 + 1.6 * (.5 - .5 * math.cos(1.3 * s))), t, calm, .9, "light")
        for k in range(STEPS):
            on = step(pen, k - .3, k + .2)
            if on <= 0:
                continue
            n, x = CROWD[k], left + wide * k
            rows = max(1, round(math.sqrt(n * 2.4)))
            h = (46, 46, 32, 23, 16)[k]
            hot = amplitude(k, calm) / amplitude(STEPS - 1)
            for side in (-1, 1):
                for j in range(n - 1, -1, -1):
                    row, col = j % rows, j // rows
                    gap = (9, 9, 8, 8, 7)[k] + 3 * (1 - calm) * (k > 1)
                    px = x + side * (gap + col * h * .36 - 1.6 * (row % 2)) - side * 1.5 * hot * max(0, math.sin(5 * t + j))
                    py = 112 - (rows - 1 - row) * h * .36
                    skin, hair, _ = self.who(2 * j + (side > 0) + 5 * k)
                    coat = v.pal.mix("main" if side < 0 else "accent", "background", .10 + .25 * self.chance[(11 * j + k) % 800])
                    v.path([(px, py - .50 * h), (px, py - .06 * h)], .27 * h, coat, on, cap=True)
                    v.dot(px - .03 * h * -side, py - .82 * h, .135 * h, hair, on)
                    v.dot(px - .03 * h * side, py - .79 * h, .125 * h, skin, on)
        v.tick(max(0, min(STEPS, pen + .5)), 0, 0, "drum", .8, height=min(1, max(0, .8 - .15 * pen)))

    # ---- arms race
    BLOCKS, HIGH = 13, 13.5

    def draw_arms_race(self, v, t):
        T, floor = self.seconds, 112.0
        if T not in self.courses:
            self.courses[T] = race(T)
        when, *both = self.courses[T]
        x, y = (self.BLOCKS * float(np.interp(t, when, q)) for q in both)
        dim = min(1.0, (x + y) / (2 * self.BLOCKS))
        v.glow(0, -46, 150, .55 * (1 - .75 * dim))                       # the light between them
        v.dot(0, -46, 21, v.pal.mix("accent", "text", .3), .95 - .6 * dim)
        v.path([(-184, floor), (184, floor)], 1.2, "steel", .9)
        for side, n, coat in ((-1, x, "main"), (1, y, "accent")):
            for k in range(int(n) + 1):
                a = step(n - k, 0, .5)
                if a > 0:
                    yy = floor - self.HIGH * (k + .5) - 18 * (1 - a)
                    v.path(box(side * 50 + 1.4 * (self.chance[k + 40 * (side > 0)] - .5), yy, 42, self.HIGH - 1.2, 1.5), .8, "light", .6 * a, closed=True, fill=v.pal.mix(coat, "background", .25 + .25 * self.chance[80 + k]), fill_a=a)
            h, px = 104.0, side * 132
            up = min(1.0, n / self.BLOCKS)
            busy = math.sin(3.2 * t + side) * step(abs(np.interp(t + .2, when, both[side > 0]) - np.interp(t - .2, when, both[side > 0])), .002, .02)
            hands = [(px - side * (34 - 4 * j), floor - 48 - 34 * up + 8 * busy * (1 - 2 * j)) for j in (0, 1)]
            hip = (px, floor - .478 * h)
            body(v, hip, h, v.pal.mix(coat, "background", .12), self.who(3 * (side > 0) + 1), hands if side > 0 else hands[::-1], [(px - 7, floor - 2), (px + 8, floor - 2)], lean=-side * .06, face=-side, nod=side * .22 * up)
        v.tick(round(x) + 1e-6, -50, 0, "stone", .8, height=x / self.BLOCKS, name="left")
        v.tick(round(y) + 1e-6, 50, 0, "stone", .8, height=y / self.BLOCKS, name="right")

    # ---- exchange, one_way
    GROUND, TILE = 78.0, (36.0, 13.0)

    def tile(self, v, x, y, i, w=0.0, a=1.0, seen=0.0, dead=0.0):
        """An idea; seen: how well its fault is seen; dead: it does not shine any more"""
        color = v.pal.mix("light" if i.who == 0 else "accent", "background", .10 + .55 * dead)
        W, H = self.TILE
        v.path(put(box(0, 0, W - 1.5, H - 1.5, 2.5), x, y, w), .8, "text", .55 * a * (1 - .6 * dead), closed=True, fill=color, fill_a=.92 * a)
        if i.kind == "wrong" and seen > 0:                              # a crack through it
            v.path(put([(-3, -H / 2 + 1), (2, -1.5), (-2, 1.5), (3, H / 2 - 1)], x, y, w), 1.7, "background", a * seen)

    def slot(self, i, last):
        W, H = self.TILE
        if self.what == "one_way":
            if i.answer == "accepted":
                return self.tower(i.slot)
            return (48 + 40 * (i.slot % 2) + 9 * (i.slot // 2), self.GROUND - H / 2 - (H + 1) * (i.slot // 2), .16 * (self.chance[i.slot] - .5))
        if i.answer == "refuted":
            row, col = divmod(i.slot, 5)
            return ((col - 2) * W + (row % 2 - .5) * 6, self.GROUND + H * (row + .5) + 3, 0.0)
        if i.answer == "banked" and not last:
            return ((i.slot - 1) * 44.0, -112.0, 0.0)
        k = i.slot if i.answer == "accepted" else self.sound + i.slot
        for row, n in enumerate((4, 3, 2, 1, 1, 1)):                    # a pyramid
            if k < n:
                return ((k - (n - 1) / 2) * W, self.GROUND - H * (row + .5), 0.0)
            k -= n
        return 0.0, self.GROUND - H * 6.5, 0.0

    def tower(self, k):
        """The tower of one side: each fault that nobody named turns all that comes after it"""
        x, y, w = -14.0, self.GROUND, 0.0
        done = [i for i in self.ideas["one_way"] if i.answer == "accepted"]
        for i in done[:k + 1]:
            H = self.TILE[1]
            place = x + H / 2 * math.sin(w), y - H / 2 * math.cos(w), w
            x, y = x + H * math.sin(w), y - H * math.cos(w)
            w += .085 * (i.kind == "wrong")
        return place

    def draw_exchange(self, v, t):
        self.see_talk(v, t)

    def draw_one_way(self, v, t):
        self.see_talk(v, t)

    def see_talk(self, v, t):
        ideas, p, both = self.ideas[self.what], self.p, self.what == "exchange"
        self.sound = sum(i.answer == "accepted" for i in ideas)
        q = (p - .04) / .76                                             # the talk; after it, what was banked gets its time
        v.path([(-184, self.GROUND), (184, self.GROUND), (184, 128), (-184, 128)], 0, "steel", 1, closed=True, fill=v.pal.mix("background", "steel", .30))
        v.path([(-184, self.GROUND), (184, self.GROUND)], 1.1, "steel", .9)
        if both:
            v.path([(-68, -104), (68, -104)], 2.2, self.wood(v, .1), .9, cap=True)
        now = next((i for i in ideas if i.begin <= q < i.begin + i.takes), None)
        part = (q - now.begin) / now.takes if now else 0.0
        quiet = 0.0 if both else sum(step(q, i.begin + .7 * i.takes, i.begin + i.takes) for i in ideas if i.who == 1) / max(1, sum(i.who for i in ideas))
        h, floor, places = 142.0, self.GROUND, []
        for side in (0, 1):
            s = 2 * side - 1
            px, sad = s * 134.0, quiet * side
            rest = [(px - s * 20 + 5 * j, floor - .47 * h) for j in (0, 1)]
            hands = list(rest)
            if now and now.who == side:                                 # offers it
                give = step(part, 0, .14) * (1 - step(part, .30, .48))
                hands[0] = mid(rest[0], (px - s * 44, floor - .66 * h), give)
            if now and now.who != side:                                 # tries it, and answers
                hold = step(part, .22, .38) * (1 - step(part, .62, .85))
                hands[0] = mid(rest[0], (px - s * 42, floor - .70 * h), hold)
                hands[1] = mid(rest[1], (px - s * 38, floor - .62 * h), hold)
            yes = .10 * math.sin(TAU * 2 * part) * step(part, .62, .68) * (1 - step(part, .94, 1)) if now and now.who == side and both else 0.0      # a nod: the no is taken
            coat = v.pal.mix(("main", "accent")[side], "background", .12 + .45 * sad)
            got = body(v, (px, floor - .478 * h), h, coat, self.who(4 * side + 2), hands if s > 0 else hands[::-1], [(px - 8 + 9 * s * sad, floor - 2), (px + 9 + 9 * s * sad, floor - 2)],
                       lean=s * (.02 + .10 * sad), face=-s * (1 - .3 * sad), nod=-s * (yes + .45 * sad), mouth=(.5 + .5 * math.sin(9 * t)) * give if now and now.who == side else 0.0)
            places.append(got)
        landed = collections.Counter()
        shake = .012 * math.sin(2.1 * t) * step(q, .5, 1) * (not both)
        for i in ideas:
            f = (q - i.begin) / i.takes
            if f <= 0:
                continue
            s = 2 * i.who - 1
            begin, held = (s * 88, floor - .67 * h), (-s * 84, floor - .74 * h)
            x1, y1, w1 = self.slot(i, False)
            go, fall = step(f, .06, .30), step(f, .60, .92)
            x, y = mid(mid(begin, held, go), (x1, y1), fall)
            y -= 34 * math.sin(math.pi * go) * (go < 1) + (10 * math.sin(math.pi * fall) if i.answer != "refuted" else 0)
            seen = step(f, .38, .50) if i.answer == "refuted" else step(q, .75, 1.0) * (not both)
            later = 0.0
            if i.answer == "banked":                                     # its time has come
                b = .83 + .035 * i.slot
                later = step(p, b, b + .055)
                x2, y2, _ = self.slot(i, True)
                x, y = mid((x, y), (x2, y2), later)
            if not both and i.answer == "accepted":
                x += shake * (self.GROUND - y)
            dead = fall * (.80 if i.answer == "refuted" else .45 * (1 - later) if i.answer == "banked" else 0)
            self.tile(v, x, y, i, w1 * fall + shake * (not both), step(f, .02, .12), seen, dead)
            if f < 1:
                v.spark(x, y, (1 - step(f, .80, 1)) * step(f, 0, .1), 1.1, "light" if i.who == 0 else "accent")
                word = self.answers[("accepted", "refuted", "banked").index(i.answer)]
                v.words(-s * 128, -92, word, 13, "text", step(f, .42, .52) * (1 - step(f, .86, 1)), bold=True, align=.5, most=96, halo=True)
                if both and i.answer == "refuted":                       # and it gives something back to the one who proposed
                    hx, hy = places[i.who]["head"]
                    v.glow(hx, hy, 30, .5 * math.sin(math.pi * step(f, .55, 1)), "light" if i.who == 0 else "accent")
            landed[i.answer] += f >= .92
            landed["later"] += later >= .95
        whole = step(p, .93, .99) * both
        v.glow(0, self.GROUND - 34, 120, .45 * whole)
        for name, kind, high in (("accepted", "marimba", .45), ("refuted", "wood", .3), ("banked", "card", .6), ("later", "marimba", .75)):
            v.tick(landed[name] + 1e-6, 0, 0, kind, .9, height=min(1, high + .04 * landed[name]), name=name)


def test():
    a = [amplitude(k) for k in range(STEPS)]
    assert np.ptp(np.diff(np.log(a))) < 1e-9 and a[-1] < 84, "not a logarithmic scale"
    assert np.allclose([amplitude(k, 1) for k in (1, 2, 4)], a[1]) and amplitude(0, 1) == a[0] > 0
    t, x, y = race(16.0)
    top = int(np.argmax(x))
    assert .5 < t[top] / 16 < .72 and x[-1] < .4 * x[top] and abs(x[-1] - y[-1]) < .02, (t[top], x[-1], y[-1])
    assert np.diff(x[:top], 2)[top // 3:top // 2].min() > 0, "it does not accelerate"
    assert race(16.0, less=.95)[1].argmax() == len(t) - 1, "without a change it has to grow on"
    for seed in range(50):
        some, will = talk(True, Rng(seed))
        assert all((i.kind == "wrong") == (i.answer == "refuted") for i in some) and sum(i.who for i in some) in (7, 8)
        assert some[-1].takes < some[1].takes and will[-1][0] == will[-1][1] > 2
        one, will = talk(False, Rng(seed))
        late = [i.begin for i in one if i.who]
        assert 2 <= len(late) <= 5 and all(np.diff(late, 2) > 0) and will[-1][1] < .3 and sum(i.kind == "wrong" for i in one if not i.who) >= 2, (seed, len(late))
        for s in (some, one):
            assert abs(sum(i.takes for i in s) - 1) < 1e-9
    draw_all(Conflict)
    print("conflict all right")


def draw_all(kind):
    """Every one, small, in a dark and in a light palette"""
    import cairo
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for q in [kind(dict(what=w), Rng(5)) for w in kind.WHATS]:
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 24):
                    q.draw(v, float(t), .5)


if __name__ == "__main__":
    test()
