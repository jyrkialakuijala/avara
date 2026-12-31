"""The picture "songbirds": a phrase that is learned and passed on. It is seen as lights that fly from beak to beak, as high as they sound, and it is heard.

  wire   one bird sings, the next one repeats it, a little changed each time; then all, and one answers from far away
  last   the last one who knows some words says them to a bird. The bench is empty, the bird teaches a young one, and a child on the bench learns them from the birds
Each singer is an instrument, and all have the same tune in one harmony (song.py). With a [listen] in the story all of it is sung in that silence.

  python3 songbirds.py       tests
"""
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
import song
from modern import person
from naturalist import shades
from performers import view
from rng import Rng
from stage import step
from work import Gesture, mid, put

TAU = 2 * math.pi
TUNE = (0, 0.0), (7, .30), (14, .52), (5, .74), (12, 1.10)      # semitones over the root, when (s after the first note)
PHRASE = tuple((song.height(n), s) for n, s in TUNE)          # how high in the picture, when
LONG, RINGS = 1.75, .45                      # s: a phrase with its last note; how long a beak stays open
TURN = 1.72                                  # s from singer to singer in a [listen]
QUICK = .05                                  # s before a note its height is there (ticks.py looks between two frames)


def phrase(change, r):
    """The phrase after so many times of being passed on: one note more has moved each time, by one step of the scale; the shape stays"""
    out, scale = [n for n, _ in TUNE], song.SCALE
    for k in range(change):
        n = (1, 3, 2, 4)[k % 4]
        at, way = scale.index(out[n]), 1 if r.uniform() < .5 else -1
        for to in (at + way, at - way):                       # (never the note beside it again)
            if 0 <= to < len(scale) and scale[to] not in out[max(0, n - 1):n + 2]:
                out[n] = scale[to]
                break
    return [(song.height(q), s) for q, (_, s) in zip(out, TUNE)]


def songbird(v, x, y, z, color, breast, face=1, sings=0.0, flap=None, look=0.0):
    """A small round bird that sits at (x, y), or flies if flap is given (-1 .. 1); sings 0 .. 1: head up, beak open"""
    up = -.30 * sings - .10 * look
    at = lambda points, w=0.0, px=0, py=0: [(x + face * z * a, y + z * b) for a, b in put(points, px, py, w)]
    dark = v.pal.mix(color, (0, 0, 0), .38)
    if flap is None:
        v.lines([(at([(q, -3)])[0], at([(q + .6, 1)])[0]) for q in (-1.5, 2.5)], .9 * z, dark, 1)
    v.path(at([(-9, -8), (-23, -1), (-21, 2.4), (-7, -4)]), .5, dark, 1, closed=True, fill=dark)
    oval = [(9.6 * math.cos(w), 7.4 * math.sin(w)) for w in np.linspace(0, TAU, 25)[:-1]]
    v.path(at(oval, -.42, 0, -9), 0, color, 1, closed=True, fill=color)
    v.path(at([(.62 * a + 3.4, .72 * b + 1.4) for a, b in oval], -.42, 0, -9), 0, breast, 1, closed=True, fill=breast)
    hx, hy = 7.2, -18.4 - 1.2 * sings
    v.dot(*at([(hx, hy)])[0], 5.7 * z, color, 1)
    v.dot(*at([(3.3, 2.0)], up, hx, hy)[0], 3.1 * z, breast, 1)
    gape = 2.6 * sings
    for tip, side in ((-gape, -1.5), (gape, 1.5)):
        v.path(at([(4.6, side), (10.8, tip), (4.6, 0)], up, hx, hy), 0, "accent", 1, closed=True, fill=v.pal.mix((.96, .66, .22), (0, 0, 0), .0 if tip < 0 else .18))
    v.dot(*at([(2.2, -1.3)], up, hx, hy)[0], 1.05 * z, (.05, .05, .07), 1)
    v.dot(*at([(2.6, -1.7)], up, hx, hy)[0], .35 * z, (1, 1, 1), .9)
    if flap is None:
        v.path(at([(3, -11), (-3, -14), (-15, -4), (-8, -4.4), (0, -6)]), .4, dark, 1, closed=True, fill=dark)
    else:
        for far in (1, 0):
            v.path(at([(4, -12), (-1, -13 - 20 * flap), (-10, -12 - 23 * flap), (-9, -8)], 0, -2 * far, 0), .4, dark, 1, closed=True, fill=dark if far else v.pal.mix(color, dark, .5))
    return at([(10.8, 0)], up, hx, hy)[0]


class Songbirds(Gesture):
    """Birds that pass a song on: wire (one bird on a wire sings a phrase, the next repeats it, a little changed each time, then all sing and one answers from far away), last (an old person on a bench says the last words of a language to a bird; the bench is empty; the bird teaches a young bird, and a child learns the words from the birds)"""
    about = ("wire: learning, teaching, a tradition, a rumor, gossip, news, a melody, an answer, a conversation, culture that is passed on and changes; "
             "last: a language or a craft that dies out and is kept, a legacy, what remains of somebody, grandparents, memory that others carry. "
             "The song is heard only while nobody speaks: a sentence, [listen], a sentence")
    options = dict(what="wire")
    WHATS = ["wire", "last"]
    seconds = 18.0
    # who sings in turn: (the singers, how often the phrase was passed on, instrument)
    SONGS = dict(wire=(((0,), 0, "flute"), ((1,), 1, "clarinet"), ((2,), 2, "vibraphone"), ((3,), 3, "flute"), ((4,), 3, "clarinet")),
                 last=((("old",), 0, "clarinet"), (("bird",), 0, "flute"), (("bird",), 0, "flute"), (("young",), 1, "vibraphone"), (("child",), 0, "clarinet")))

    def draw(self, v, t, u):
        with view(v):
            super().draw(v, t, u)

    def turns(self):
        """When each song begins, s: in the silence of a [listen], if there is one, else over the scene"""
        n = len(self.SONGS[self.what])
        if self.listen:
            a, b = self.listen
            return [a + .15 + min(TURN, (b - a - .15 - LONG) / (n - 1)) * k for k in range(n)]
        first, last = .12 * self.seconds, .86 * self.seconds - LONG
        return [first + max(LONG * .8, (last - first) / (n - 1)) * k for k in range(n)]

    def song(self, k):
        """-> [(height, time)] of song k"""
        change = self.SONGS[self.what][k][1]
        return [(h, self.turns()[k] + s) for h, s in phrase(change, Rng(self.seed * 31 + 7))]

    def sings(self, who, t):
        """How open the beak of this one is"""
        out = 0.0
        for k, (singers, *_) in enumerate(self.SONGS[self.what]):
            if who in singers:
                for _, at in self.song(k):
                    s = t - at
                    if 0 <= s < RINGS:
                        out = max(out, min(1, s / .05) * (1 - s / RINGS) ** .6)
        return out

    def sound(self, v, t, mouths):
        """The notes as lights from the mouth of the singer to the next one, and as ticks for the music. mouths: [(from, to)] for each song"""
        for k, (_, _, who) in enumerate(self.SONGS[self.what]):
            notes, ((x0, y0), (x1, y1)) = self.song(k), mouths[k]
            for h, at in notes:
                f = (t - at) / 1.5
                if 0 <= f < 1:
                    rise = -14 - 46 * h
                    x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f + rise * math.sin(math.pi * f) ** .7
                    a = min(1, 9 * f) * (1 - f) ** .5
                    v.glow(x, y, 13, .6 * a)
                    v.dot(x, y, 2.5, v.pal.mix("accent", "text", .45), a)
            count = sum(t >= at for _, at in notes) if t < notes[0][1] or t >= notes[-1][1] else float(np.interp(t, [at for _, at in notes], range(1, len(notes) + 1)))
            if t < notes[0][1]:                                              # (it grows by one until the first note, as from note to note)
                count = max(0.0, 1 - (notes[0][1] - t) / .3)
            height = next((h for h, at in notes if t < at + 1e-9 or at == notes[-1][1]), notes[-1][0])
            before = [h for h, at in notes if at <= t]
            if before and count < len(notes):                                # the height of the last note until shortly before the next one
                following = next(at for _, at in notes if at > t)
                height = height if t > following - QUICK else before[-1]
            v.tick(count, x0, y0, "song-" + who, .9, height=height, name=str(k))

    def tree_(self, v, x, y, size, t, leaf, bark):
        v.path([(x, y), (x + .04 * size, y - .5 * size)], .09 * size, bark, 1, cap=True)
        for k in range(11):
            q = self.chance[70 + 3 * k:73 + 3 * k]
            w = TAU * k / 11
            v.dot(x + size * .27 * math.cos(w) * (.6 + .5 * q[0]) + .6 * math.sin(.8 * t + k), y - size * .66 + size * .20 * math.sin(w), size * (.13 + .05 * q[1]), v.pal.mix(leaf, "light" if q[2] > .5 else (.05, .12, .08), .16), 1)

    # ---------------------------------------------------------------- the wire
    def wire(self, x, t):
        return -8 + 24 * (1 - ((x - 5) / 185) ** 2) + .8 * math.sin(.7 * t + .02 * x)

    def draw_wire(self, v, t):
        shades(v, -150, 150, lambda f: v.pal.mix(v.pal.mix((.30, .44, .66), "background", .25), (1.0, .76, .56), min(1, 1.25 * f)))
        v.dot(-104, 58, 13, (1.0, .92, .72), 1)
        v.glow(-104, 58, 90, .22, "light")
        for n, (y, tone, wild) in enumerate(((84, .55, 22), (106, .28, 13))):
            line = [(x, y - wild * (.5 + .5 * math.sin(.019 * x + 2.1 * n + 1)) - .3 * wild * math.sin(.05 * x + n)) for x in range(-190, 200, 8)]
            v.path([(-190, 150)] + line + [(190, 150)], 0, "main", 1, closed=True, fill=v.pal.mix((.16, .22, .30), (1.0, .76, .56), tone))
        self.tree_(v, 146, 100, 62, t, (.20, .32, .27), (.16, .13, .13))
        dark = (.13, .13, .17)
        v.path([(-150, 150), (-150, -46)], 6, dark, 1)
        v.path([(-172, -34), (-128, -34)], 4.4, dark, 1, cap=True)
        for low in (0, 13):
            v.path([(x, self.wire(x, t) + low - (0 if low else 0)) for x in range(-190, 200, 10)], 1.3, dark, .95 if low == 0 else .5)
        places = [(-96, 1), (-40, 1), (16, 1), (72, 1), (143, -1)]
        tones = (((.34, .36, .42), (.90, .42, .20)), ((.28, .42, .58), (.96, .84, .56)), ((.44, .36, .28), (.92, .88, .80)), ((.36, .44, .30), (.94, .80, .34)), ((.22, .20, .26), (.80, .40, .28)))
        songs, mouths = self.SONGS["wire"], []
        turns = self.turns()
        for k, (x, face) in enumerate(places):
            s = self.sings(k, t)
            listens = any(0 < t - turns[j] < LONG for j in range(len(songs)) if k not in songs[j][0])
            singer = next((places[songs[j][0][0]][0] for j in range(len(songs)) if 0 < t - turns[j] < LONG), x + face)
            if k < 4:
                y, z = self.wire(x, t) - 1, 1.25
                if t > turns[-1] + .2:
                    singer = 143                                             # all look at the one who answers
                face = 1 if singer >= x else -1
            else:
                y, z = 47, .62
            hop = 1.6 * abs(math.sin(9 * t + k)) if listens and k < 4 and abs(singer - x) < 70 else 0
            mouths.append(songbird(v, x, y - hop, z, *tones[k], face, s, look=.8 * listens))
        self.sound(v, t, [(mouths[k], mouths[k + 1] if k < 4 else mouths[2]) for k in range(5)])

    # ---------------------------------------------------------------- the last one who knows the words
    def draw_last(self, v, t):
        turns, base = self.turns(), 96.0
        gone = step(t, turns[1] + .2, turns[2] - .1)                           # the old one is no longer there
        year = step(t, turns[1] + .3, turns[3])
        comes = step(t, turns[3] - .1, turns[4] - .25)
        autumn, spring = (.96, .62, .34), (.98, .86, .66)
        shades(v, -150, base, lambda f: v.pal.mix(v.pal.mix((.34, .36, .52), (.42, .64, .82), year), v.pal.mix(autumn, spring, year), f))
        v.dot(-140, 34 - 70 * year, 13, (1.0, .92, .72), 1)
        v.glow(-140, 34 - 70 * year, 80, .22, "light")
        for n in range(2):
            line = [(x, 62 + 16 * n - 14 * math.sin(.016 * x + 2 * n) - 5 * math.sin(.043 * x + n)) for x in range(-190, 200, 8)]
            v.path([(-190, 150)] + line + [(190, 150)], 0, "main", 1, closed=True, fill=v.pal.mix(mid((.34, .28, .30), (.36, .52, .44), year), (1, .84, .66), .32 - .16 * n))
        ground = mid((.36, .29, .20), (.34, .50, .24), year)
        shades(v, base, 150, lambda f: v.pal.mix(ground, (0, 0, 0), .45 * f))
        bark, leaf = (.27, .20, .16), mid((.80, .44, .16), (.44, .66, .28), year)
        v.path([(132, base + 14), (126, 30), (134, -60), (128, -150)], 24, bark, 1)
        v.path([(130, -28), (84, -44), (30, -46)], 7, bark, 1, cap=True)
        v.path([(130, -70), (150, -92), (190, -100)], 9, bark, 1, cap=True)
        thin = 1 - .75 * math.sin(math.pi * year)                             # winter between
        for k in range(46):
            q = self.chance[300 + 3 * k:303 + 3 * k]
            v.dot(40 + 150 * q[0] + math.sin(.8 * t + k), -150 + 78 * q[1] * (.55 + .45 * q[0]), 9 + 8 * q[2], v.pal.mix(leaf, "light" if q[2] > .5 else (.1, .1, .06), .14), thin)
        if thin < .99:                                                        # the leaves fall
            for k in range(20):
                q = self.chance[500 + 2 * k:502 + 2 * k]
                f = (q[0] + .45 * t) % 1
                v.path(put([(-3, 0), (0, -1.5), (3, 0), (0, 1.5)], 170 - 230 * q[1] - 30 * f, -90 + 190 * f, 3 * t + k), 0, "accent", 1, closed=True, fill=(.86, .52, .20), fill_a=(1 - thin) * math.sin(math.pi * f))
        wood = (.46, .32, .21)
        bx, seat = -62.0, 78.0
        for q in (-22, -11):
            v.path([(bx - 52, seat + q - 8), (bx + 52, seat + q - 8)], 6, wood, 1, cap=True)
        v.lines([((bx + s, seat - 34), (bx + s, base + 14)) for s in (-42, 42)], 4.2, (.22, .20, .22), 1)
        there = lambda x, y, h, s: (x + .095 * h, y - .62 * h)
        old, child = self.who(3, 0, "old"), self.who(3, 1, "child")
        talks, h = self.sings("old", t), 122.0
        if gone < 1:
            a = 1 - gone
            coat = v.pal.mix("main", (.2, .2, .24), .35)
            v.path([(bx - 24, seat - 3), (bx + 8, seat - 1), (bx + 12, base + 12)], 11, v.pal.mix(coat, (0, 0, 0), .45), a, cap=True)
            person(v, bx - 24, seat, h, coat, old, [(16, -12 - 7 * talks), (28, -18 - 12 * talks)], sit=True, look=1, a=a)
        if comes > 0:
            h2, x2 = 78.0, bx - 22 - 118 * (1 - comes)
            sat = step(comes, .86, 1)
            say, coat = self.sings("child", t), "accent"
            if sat < .5:
                person(v, x2, base + 12, h2, coat, child, [(-6, -30), (8, -30)], look=1, child=True, walk=9 * t)
            else:
                v.path([(x2, seat - 3), (x2 + 21, seat - 1), (x2 + 23, seat + 19)], 7.5, v.pal.mix(coat, (0, 0, 0), .45), 1, cap=True)
                person(v, x2, seat, h2, coat, child, [(10, -9 - 6 * say), (18, -12 - 10 * say)], sit=True, look=1, child=True)
        v.path([(bx - 54, seat + 3), (bx + 54, seat + 3)], 7.5, wood, 1, cap=True)
        bird = songbird(v, 44, -50, 1.35, (.34, .36, .42), (.90, .42, .20), -1 if t < turns[2] - .2 or t > turns[4] - .5 else 1, self.sings("bird", t), look=.6 * (t < turns[1]))
        lands = step(t, turns[2] - .9, turns[2] - .1)
        young = (88 + 110 * (1 - lands), -45 - 60 * (1 - lands))
        if lands > 0:
            young = songbird(v, *young, .92, (.46, .46, .48), (.92, .66, .44), -1, self.sings("young", t), None if lands >= 1 else math.sin(17 * t), look=.6)
        mouth, small = (bx - 14, seat - 53), (bx - 14, seat - 36)
        self.sound(v, t, [(mouth, bird), (bird, mouth), (bird, (80, -62)), (young, small), (small, bird)])


def test():
    import colors
    import stage
    for change in range(4):
        q = phrase(change, Rng(2))
        assert all(.05 < h <= 1 for h, _ in q) and np.corrcoef([h for h, _ in q], [h for h, _ in PHRASE])[0, 1] > .75, "it can still be recognized"
    assert phrase(0, Rng(2)) == list(PHRASE) and phrase(2, Rng(2)) != phrase(1, Rng(2))
    pal = stage.Palette(colors.scheme("deep-water"))
    for what in Songbirds.WHATS:
        for listen, seconds in ((None, 16.0), (None, 25.0), ((5.0, 14.0), 19.0)):
            q = Songbirds(dict(what=what), Rng(5))
            q.seconds, q.listen = seconds, listen
            heard, last = {}, {}
            v = stage.View(cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24, 24, 20)), pal, 12, 10, 0, 0, .06, 1)
            now = {}
            v.tick = lambda count, x, y, kind, a=1.0, height=None, name="": now.__setitem__(name, (count, kind, height))
            for n in range(int(24 * (seconds + 1))):
                now.clear()
                q.draw(v, n / 24, min(1, n / 24 / seconds))
                assert (v.ox, v.oy) == (12, 10)
                for name, (count, kind, height) in now.items():
                    assert kind in song.KINDS
                    old, before = last.get(name, (0, 0))
                    assert old - 1e-9 <= count < old + 2, (what, name, count, old)
                    if math.floor(count + 1e-9) > math.floor(old + 1e-9):
                        f = (math.floor(count + 1e-9) - old) / (count - old)
                        heard.setdefault(int(name), []).append(((n - 1 + f) / 24, before + (height - before) * f))
                    last[name] = count, height
            for k in range(len(q.SONGS[what])):
                want = q.song(k)
                assert len(heard[k]) == len(want), (what, listen, k)
                for (at, h), (h2, at2) in zip(heard[k], want):
                    assert abs(at - at2) < .045 and song.semitones(h) == song.semitones(h2), (what, listen, k, at, at2, h, h2)
                    assert not listen or listen[0] <= at < listen[1], "all of it while nobody speaks"
    print("songbirds all right")


if __name__ == "__main__":
    test()
