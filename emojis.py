"""The picture "emoji": small signs, and what people mean by them.

  meanings   one sign in the middle, and around it people who read it differently. The readings of MEANINGS are those in common use; a story can give its own
  talk       two people write to each other in signs. What is meant and what is read are not the same; it hurts, and they find each other again
  moods      a mood goes through a crowd: each face is lifted by the gladdest one beside it

The signs are of the font Noto Color Emoji; the faces that change are drawn here, so that a smile can grow.
  python3 emojis.py       tests
"""
import functools
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
import people
from modern import arc, box, person
from pictures import Picture
from rng import Rng
from stage import step

TAU = 2 * math.pi
FONT = "Noto Color Emoji"
# sign: [(what it says, the mood of who reads it so, -1 .. 1)]
MEANINGS = {
    "🙏": [("thank you", .8), ("please", .1), ("I am praying", .3), ("forgive me", -.4)],
    "🙂": [("I am friendly", .7), ("I am not amused", -.6), ("I do not know what to say", -.1)],
    "👍": [("yes, good", .8), ("I have read it", .1), ("talk to me no more", -.7), ("in some places: an insult", -1)],
    "💀": [("death", -.9), ("I die of laughter", 1), ("I am so embarrassed", -.2)],
    "😭": [("I am sad", -1), ("I am so happy", 1), ("this is too funny", .9), ("this is too cute", .7)],
    "🔥": [("danger", -.8), ("this is excellent", 1), ("a lot is going on", .1)],
    "👀": [("I see it", .1), ("tell me more", .6), ("I saw what you did", -.4)],
    "👏": [("well done", .9), ("I say it slowly for you", -.6), ("welcome", .6)],
    "👋": [("hello", .8), ("goodbye", -.3), ("our friendship is over", -.9)],
    "🙃": [("I am joking", .6), ("all goes wrong, and I smile", -.5), ("I am silly today", .7)],
    "😅": [("that was close", .4), ("I am ashamed", -.3), ("it is hot here", 0)],
    "❤": [("I love you", 1), ("thank you", .7), ("I have seen it", .2), ("I am with you in this", .1)],
    "✨": [("magic", .8), ("something new", .6), ("I do not mean it seriously", .1), ("made by a machine", 0)],
    "🌹": [("love", .9), ("farewell", -.6), ("I admire you", .7)],
    "🤝": [("we agree", .7), ("together", .8), ("a deal, no more", -.1)],
    "🎉": [("we did it", 1), ("happy birthday", .9), ("at last it is over", .2)],
}


@functools.lru_cache(64)
def sign(code, size=136):
    """The sign as an image, or None if no font here has it"""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 2 * size, 2 * size)
    c = cairo.Context(s)
    c.select_font_face(FONT)
    c.set_font_size(size)
    c.move_to(size * .3, size * 1.4)
    c.show_text(code)
    s.flush()
    x = np.frombuffer(s.get_data(), np.uint8).reshape(2 * size, -1, 4)
    seen = x[..., 3] > 8
    if seen.sum() < 40 or x[seen][:, :3].std() < 2:                      # (nothing, or an empty box)
        return None
    rows, cols = np.flatnonzero(seen.any(1)), np.flatnonzero(seen.any(0))
    a, b, q, w = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(w - q), int(b - a))
    c = cairo.Context(out)
    c.set_source_surface(s, -int(q), -int(a))
    c.paint()
    return out


def show(v, code, x, y, size, a=1.0, turn=0.0):
    """The sign with its middle at (x, y); size: its longer side"""
    s = sign(code)
    if a * v.a <= .004 or size <= 0:
        return
    if s is None:
        face(v, x, y, size / 2, .5, a)
        return
    w, h = s.get_width(), s.get_height()
    c, k = v.c, size * v.z / max(w, h)
    c.save()
    c.translate(*v.p(x, y))
    c.rotate(turn)
    c.scale(k, k)
    c.set_source_surface(s, -w / 2, -h / 2)
    c.get_source().set_filter(cairo.FILTER_GOOD)
    c.paint_with_alpha(min(1, a * v.a))
    c.restore()


def face(v, x, y, r, mood, a=1.0, t=0.0, color=None, look=0.0):
    """A round face; mood: -1 in tears, 0 calm, 1 laughing. All between is possible"""
    skin = color or v.pal.mix((1.0, .80, .25), "accent", .15)
    if mood < 0 and color is None:
        skin = v.pal.mix(skin, "main", -.45 * mood)
    ink = (.24, .14, .05)
    v.path(arc(x, y, r, n=41), max(.4, r * .05), v.pal.mix(skin, (0, 0, 0), .3), a, closed=True, fill=skin, fill_a=a)
    v.path(arc(x - .05 * r, y - .12 * r, r * .80, math.pi * 1.12, math.pi * 1.55, n=11), r * .12, v.pal.mix(skin, (1, 1, 1), .5), .55 * a, cap=True)
    joy, grief = max(0.0, mood), max(0.0, -mood)
    laugh = step(mood, .72, .95)
    for s in (-1, 1):
        ex, ey = x + s * .36 * r + .10 * look * r, y - .18 * r
        open_ = (1 - laugh) * (1 - .35 * grief)
        if open_ > .25:
            v.path([(ex, ey - .13 * r * open_), (ex, ey + .13 * r * open_)], .19 * r, ink, a, cap=True)
        else:                                                            # eyes that laugh: arches
            v.path([(ex + q * .19 * r, ey + .05 * r - .15 * r * (1 - q * q)) for q in np.linspace(-1, 1, 7)], .10 * r, ink, a, cap=True)
        brow = .10 * r * grief
        if grief > .15 or mood > .3:
            v.path([(ex - .17 * r, ey - .34 * r + (brow if s < 0 else -brow)), (ex + .17 * r, ey - .34 * r + (-brow if s < 0 else brow))], .07 * r, ink, a * max(step(grief, .15, .4), .6 * step(joy, .3, .6)), cap=True)
    wide, curve = r * (.34 + .16 * joy), r * (.30 * joy - .26 * grief)
    my = y + .36 * r + (.10 * r if mood < 0 else -.02 * r)
    mouth = [(x + .10 * look * r + q * wide, my + curve * (1 - q * q) - curve * .5) for q in np.linspace(-1, 1, 13)]
    if joy > .45:                                                        # an open mouth
        f = step(joy, .45, .95)
        roof = [(q[0], my - curve * .5 + .02 * r) for q in mouth[::-1]]
        v.path([(px, py + .16 * r * f * (1 - ((px - x) / wide) ** 2)) for px, py in mouth] + roof, .06 * r, ink, a, closed=True, fill=(.45, .10, .10), fill_a=a * f)
    else:
        v.path(mouth, .10 * r, ink, a, cap=True)
    tears = max(step(grief, .75, 1), step(mood, .93, 1))
    if tears > 0:
        for s in (-1, 1):
            f = (t * .7 + .5 * (s > 0)) % 1
            v.path([(x + s * .46 * r, y - .02 * r + .55 * r * f), (x + s * .47 * r, y + .10 * r + .55 * r * f)], .13 * r, (.45, .75, 1.0), a * tears * math.sin(math.pi * f), cap=True)


def bubble(v, x, y, w, h, side, color, a=1.0):
    """Around (x, y); its tail is at the lower left (-1), the lower right (1) or nowhere (0)"""
    q = box(x, y, w, h, min(w, h) * .32)
    v.path(q, .8, "light", .5 * a, closed=True, fill=color, fill_a=a)
    if side:
        v.path([(x + side * (w * .5 - 16), y + h / 2 - 1), (x + side * (w * .5 + 5), y + h / 2 + 9), (x + side * (w * .5 - 5), y + h / 2 - 7)], 0, "light", 1, closed=True, fill=color, fill_a=a)


def spread(n, near, begin, seconds, pull=.75, dt=.05):
    """How gladness goes from face to face: the gladdest neighbor g lifts a face, dm/dt = pull max(0, g), and who is glad becomes gladder by itself. -> (times, n)"""
    m = np.array(begin, float)
    out = [m.copy()]
    for k in range(int(seconds / dt)):
        lifts = np.array([max(0.0, max(m[j] for j in near[i])) for i in range(n)])
        drive = pull * lifts * (m < .97) + .9 * (m > .1) * (1 - m)
        m = np.clip(m + dt * drive, -1, 1)
        out.append(m.copy())
    return np.array(out)


class Emoji(Picture):
    """Emojis and their social meaning: meanings (one sign, given as "sign", and up to four different ways in which people read it; "readings" gives other texts than the known ones), talk (two people write in signs, misunderstand each other, and make up), moods (gladness spreads through a crowd of faces)"""
    about = "communication, feelings, misunderstanding, social media, generations, irony, one sign with many meanings, moods that spread. what: meanings, talk, moods. Known signs: " + " ".join(MEANINGS)
    options = dict(what="meanings", sign="🙏", readings=["auto"])
    least = dict(readings=(1, 4))
    WHATS = ["meanings", "talk", "moods"]
    seconds, audience = 16.0, "world"

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if out:
            return out
        if given.get("what", "meanings") not in cls.WHATS:
            out.append(f"emoji: what is one of {', '.join(cls.WHATS)}")
        code, texts = given.get("sign", "🙏").replace("\ufe0f", ""), given.get("readings", ["auto"])
        if sign(code) is None and sign("🙏") is not None:
            out.append(f"emoji: '{code}' is not a sign of the font {FONT}")
        if texts == ["auto"] and code not in MEANINGS:
            out.append(f"emoji: give the 'readings' of {code}; known are {' '.join(MEANINGS)}")
        if any(len(x) > 30 for x in texts):
            out.append("emoji: a reading has at most 30 characters")
        return out

    @classmethod
    def stands(cls, given):
        from symbolic import MEANS
        code = given.get("sign", "🙏").replace("\ufe0f", "")
        return {k for k, m in MEANS.items() if m[0] == code} if given.get("what", "meanings") == "meanings" else set()

    def thing_at(self, fold, t):
        return 0, 0, 78 * (1 + .04 * math.sin(2.4 * t)), None

    def make(self, r):
        self.seed = r.below(1 << 30)
        self.sign = self.sign.replace("\ufe0f", "")
        self.chance = [r.uniform(0, 1) for _ in range(300)]
        known = MEANINGS.get(self.sign, [])
        self.read = known if self.readings == ["auto"] else [(x, dict(known).get(x, .45 - .5 * (k % 2))) for k, x in enumerate(self.readings)]
        if self.what == "moods":
            self.spots = [(46 * (q + (k % 2) / 2), 40 * k) for k in range(-3, 4) for q in range(-4, 4) if abs(46 * (q + (k % 2) / 2)) < 172]
            far = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])
            self.near = [[j for j, b in enumerate(self.spots) if j != i and far(a, b) < 50] for i, a in enumerate(self.spots)]
            begin = [-.45 - .5 * r.uniform(0, 1) for _ in self.spots]
            self.first = min(range(len(self.spots)), key=lambda i: far(self.spots[i], (-95, 40)))
            begin[self.first] = .35
            self.moods = spread(len(self.spots), self.near, begin, 14.0)

    def draw(self, v, t, u):
        t = max(0.0, t)
        getattr(self, "draw_" + self.what)(v, t, min(1.0, t / self.seconds))

    def draw_meanings(self, v, t, p):
        n = len(self.read)
        spots = {1: [(0, 96)], 2: [(-96, 74), (96, 74)], 3: [(-104, -62), (104, -62), (0, 104)], 4: [(-108, -78), (108, -78), (-108, 80), (108, 80)]}[n]
        beat = 1 + .04 * math.sin(2.4 * t)
        come = step(t, 0, .7)
        if self.part == "thing":
            return show(v, self.sign, 0, 0, 78 * beat * come)
        now = min(n - 1, int((p - .10) / .74 * n)) if .10 < p < .84 else -1
        v.glow(0, 0, 84, .30 * come)
        for k, ((x, y), (text, mood)) in enumerate(zip(spots, self.read)):
            on = .10 + .74 * k / n
            a = step(p, on, on + .05)
            if a <= 0:
                continue
            bright = a * (1.0 if k == now or now < 0 else .55)
            q = [(x * f, y * f) for f in np.linspace(.40, .40 + .24 * a, 9)]
            v.path(q, 1.4, "accent", .6 * bright, dash=(3, 3))
            f = min(1, a * 1.02)
            if a < 1:
                v.spark(*q[-1], .8, .8)
            face(v, x, y - 8, 23, mood * step(p, on + .01, on + .09), a, t + k, look=-.8 * (x > 0) + .8 * (x < 0))
            if k == now:
                v.glow(x, y - 8, 40, .30)
            v.words(x, y + 31, text, 12.5, "text", bright, align=.5, most=170 if n > 1 else 300)
        if self.part == "all":
            show(v, self.sign, 0, 0, 78 * beat * come)

    def draw_talk(self, v, t, p):
        """Four messages: sign, from whom (0 left), what the sender feels, how the other one reads it"""
        said = [("🙂", 0, .6, -.45), ("👍", 1, .1, -.8), ("😭", 0, -.9, .1), ("❤", 1, .9, .95)]
        each, begin = .195, .06
        who = [people.families(9, self.seed, self.audience)[k].member(k, "adult") for k in (0, 1)]
        feel = [.3, .3]
        for k, (code, s, mine, theirs) in enumerate(said):
            at = begin + each * k
            f, g = step(p, at, at + .03), step(p, at + .075, at + .12)
            feel[s] += (mine - feel[s]) * f
            feel[1 - s] += (theirs - feel[1 - s]) * g
        both = step(p, .84, .92)
        feel = [m + (.95 - m) * both for m in feel]
        floor = 138.0
        v.path([(-178, floor), (178, floor)], 1.2, "steel", .5)
        for s in (0, 1):
            x = -134 if s == 0 else 134
            way = 1 if s == 0 else -1
            person(v, x, floor, 128, ("light", "accent")[s], who[s], ((-way * 15, -56), (way * 17, -70)) if way > 0 else ((-17, -70), (15, -56)), look=way, night=True)
            hx = x + way * 17
            v.path(put_phone(hx, floor - 74), .7, "light", .9, closed=True, fill=v.pal.mix("background", (0, 0, 0), .3))
            v.glow(hx, floor - 74, 15, .4)
            # what goes on inside: a thought above the head
            y = -52.0
            for q, z in ((.0, 2.0), (.45, 3.0), (.95, 4.4)):
                v.dot(x + way * 3 * q, floor - 134 - 13 * q, z, v.pal.mix("field", "silver", .25), .9)
            v.path([(x + (31 + 2.5 * math.cos(6 * w)) * math.cos(w), y + (28 + 2.5 * math.cos(6 * w)) * math.sin(w)) for w in np.linspace(0, TAU, 73)], .8, "silver", .6, closed=True, fill=v.pal.mix("field", "silver", .18))
            face(v, x, y, 20, feel[s], 1, t + s, look=.6 * way)
        # the messages, the new ones below
        many = sum(p > begin + each * k for k in range(4))
        for k, (code, s, *_) in enumerate(said):
            at = begin + each * k
            q = step(p, at, at + .045)
            if q <= 0:
                continue
            shift = sum(step(p, begin + each * j, begin + each * j + .045) for j in range(k + 1, 4))
            x, y = (-34 if s == 0 else 34), 74 - 52 * shift
            x0, y0 = (-117, floor - 74) if s == 0 else (117, floor - 74)
            px, py = x0 + (x - x0) * q, y0 + (y - y0) * q - 18 * math.sin(math.pi * q)
            old = 1 - .45 * step(shift, .5, 1.5) if k < 3 else 1.0
            size = .25 + .75 * q
            bubble(v, px, py, 58 * size, 44 * size, (-1 if s == 0 else 1) if q > .95 else 0, v.pal.mix("background", ("light", "accent")[s], .30), old)
            pulse = 1 + (.10 * math.sin(5 * t) if k == 3 else 0)
            show(v, code, px, py, 31 * size * pulse, old)
            if 0 < q < 1:
                v.spark(px, py - 22 * size, .7, .8)
            read = (p - at - .075) * self.seconds
            if 0 < read < .7:                                            # it is read
                v.spark(117 if s == 0 else -117, floor - 74, 1 - read / .7, 1.0, "text")
        v.tick(many + .0, 0, 74 - 10 * many, "xylophone", .5, height=.4 + .1 * many)
        if both > 0:
            for k in range(9):
                f = (t * .25 + self.chance[k]) % 1
                show(v, "❤", -70 + 140 * self.chance[20 + k] + 8 * math.sin(4 * f + k), 60 - 190 * f, 9 + 6 * self.chance[40 + k], both * .8 * math.sin(math.pi * f))

    def draw_moods(self, v, t, p):
        k = min(len(self.moods) - 1.001, max(0.0, p - .10) / .74 * (len(self.moods) - 1))
        n = int(k)
        now = self.moods[n] + (self.moods[n + 1] - self.moods[n]) * (k - n)
        soon = self.moods[min(len(self.moods) - 1, n + 6)]
        glad = 0
        for i, (x, y) in enumerate(self.spots):
            for j in self.near[i]:
                if j > i:
                    both = max(0.0, min(now[i], now[j]))
                    v.path([self.spots[i], self.spots[j]], .8 + both, v.pal.mix("steel", "accent", both), .25 + .5 * both)
        for i, (x, y) in enumerate(self.spots):
            m = float(now[i])
            hop = 2.4 * max(0.0, m) * abs(math.sin(5 * t + 1.7 * i))
            face(v, x, y - hop, 15.5, m, 1, t + self.chance[i])
            glad += m > .1
            if m < .4 and soon[i] > .1 and m > -.2:                      # now it catches the smile
                v.spark(x, y - hop, 1 - abs(m - .1) / .3, 1.2)
            if m > .9:
                v.glow(x, y - hop, 25, .16 * (1 + math.sin(2 * t + i)))
        v.tick(float(np.clip((now + .3) / .5, 0, 1).sum()), 0, 0, "marimba", .7, height=.2 + .7 * glad / len(self.spots))


def put_phone(x, y):
    return box(x, y, 10, 17, 2)


def test():
    from pictures import PICTURES
    assert sign("🙏") is not None, f"the font {FONT} is missing"
    for code, some in MEANINGS.items():
        assert sign(code) is not None and 2 <= len(some) <= 4 and len({x for x, _ in some}) == len(some), code
        assert all(len(x) <= 30 and -1 <= m <= 1 for x, m in some), code
        assert len(some) < 3 or max(m for _, m in some) - min(m for _, m in some) > .15, code          # they do not all feel the same
    q = Emoji(dict(what="moods"), Rng(3))
    m = q.moods
    assert (m[0] > 0).sum() == 1 and (m[-1] > .5).all()                  # one smile, and in the end everybody's
    first = [(m[:, i] > .1).argmax() for i in range(len(q.spots))]
    far = [math.hypot(x - q.spots[q.first][0], y - q.spots[q.first][1]) for x, y in q.spots]
    assert np.corrcoef(first, far)[0, 1] > .9                            # it comes later where it is farther
    assert not Emoji.wrong(dict(sign="❤️")) and Emoji.wrong(dict(sign="🧦")) and not Emoji.wrong(dict(sign="🧦", readings=["warm feet", "I am at home"]))
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for given in [dict(what=w) for w in Emoji.WHATS] + [dict(sign=k) for k in MEANINGS]:
            e = Emoji(given, Rng(5))
            for t in np.linspace(-1, 20, 16):
                e.draw(v, float(t), .5)
    assert "emoji" in PICTURES
    print(f"emojis all right: {len(MEANINGS)} signs, {sum(map(len, MEANINGS.values()))} readings")


if __name__ == "__main__":
    test()
