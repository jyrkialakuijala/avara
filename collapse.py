"""The picture "collapse": what stands because each part holds another, and falls for the same reason.

dominoes  A falling domino leans on the next one: h sin(a - b) = (s + d) cos b - d, for the angles a and b of two neighbors, the free way s, the height h and the thickness d.
          So the angle of the first of the row is enough to know all behind it. Each touch is heard.
cards     A house of 40 cards, seen from the side: rigid bodies with springs where they touch, and friction. It is calculated once: data/cards.npz

python3 collapse.py           checks both
python3 collapse.py cards     calculates data/cards.npz again (about a minute)
"""
import functools
import math
import os

import numpy as np

import balls
from pictures import Picture
from stage import step

HERE = os.path.dirname(os.path.abspath(__file__))
STOREYS, LEAN = 5, math.radians(17)
THIN = .016                          # half the thickness of a card, in lengths of a card
G = 9.81 / .088                      # lengths of a card (0.088 m) / s^2
TOUCH = .34                          # friction between cards
FRAMES = 240                         # states in a second


def house():
    """(n, 3): the middle of each card and its angle; the lowest storey first, from left to right"""
    out, y = [], THIN
    wide = 2 * (.5 * math.sin(LEAN)) * 2 + 3.0 * THIN
    high = math.cos(LEAN)
    for s in range(STOREYS):
        n = STOREYS - s
        for k in range(n):
            x = (k - (n - 1) / 2) * wide
            for side in (-1, 1):
                out.append((x + side * (.5 * math.sin(LEAN) + THIN), y + high / 2, math.pi / 2 + side * LEAN))
        y += high + 2 * THIN
        if n > 1:                                            # the floor of the next storey: a card reaches from tip to tip
            for k in range(n - 1):
                out.append(((k - (n - 2) / 2) * wide, y + THIN * (.02 + 2.05 * (k % 2)), 0.0))
            y += THIN * (4.1 if n > 2 else 2.02)
    return np.array(out)


PULLED = 5                           # this card is pulled away, towards us


def fall(seconds=2.4, dt=1 / 9000, show=print, pulled=PULLED):
    """-> states (frames, cards, 3). The card PULLED no longer holds anything"""
    q = house()
    n = len(q)
    v = np.zeros((n, 3))
    stiff, damp, r = 5e5, 260.0, 2 * THIN
    ends = np.array([-.5 + THIN, .5 - THIN])
    who = np.repeat(np.arange(n), 2)
    sign = np.tile(ends, n)
    out = []
    every = round(1 / dt / FRAMES)
    other = (who[:, None] != np.arange(n)[None]) & (who[:, None] != pulled) & (np.arange(n)[None] != pulled)
    for k in range(int(seconds / dt)):
        if k % every == 0:
            out.append(q.copy())
        along = np.stack([np.cos(q[:, 2]), np.sin(q[:, 2])], -1)
        arm = sign[:, None] * along[who]
        tip = q[who, :2] + arm
        speed = v[who, :2] + v[who, 2:] * np.stack([-arm[:, 1], arm[:, 0]], -1)
        force, spin = np.zeros((n, 2)), np.zeros(n)
        # tips on the table
        deep = THIN - tip[:, 1]
        on = deep > 0
        push = np.where(on, np.maximum(0, stiff * deep - damp * speed[:, 1]), 0)
        rub = -push * TOUCH * np.clip(speed[:, 0] / .05, -1, 1)
        f = np.stack([rub, push], -1)
        # tips on other cards
        d = tip[:, None] - q[None, :, :2]
        s = np.clip((d * along[None]).sum(2), ends[0], ends[1])
        gap = d - s[..., None] * along[None]
        long = np.sqrt((gap * gap).sum(2))
        i, j = np.nonzero((long < r) & other)
        if len(i):
            normal = gap[i, j] / np.maximum(long[i, j], 1e-9)[:, None]
            a = s[i, j][:, None] * along[j]
            u = speed[i] - v[j, :2] - v[j, 2:] * np.stack([-a[:, 1], a[:, 0]], -1)
            across = np.stack([-normal[:, 1], normal[:, 0]], -1)
            push = np.maximum(0, stiff * (r - long[i, j]) - damp * (u * normal).sum(1))
            g = push[:, None] * normal - (push * TOUCH * np.clip((u * across).sum(1) / .05, -1, 1))[:, None] * across
            np.add.at(f, i, g)
            np.add.at(force, j, -g)
            np.add.at(spin, j, -(a[:, 0] * g[:, 1] - a[:, 1] * g[:, 0]))
        np.add.at(force, who, f)
        np.add.at(spin, who, arm[:, 0] * f[:, 1] - arm[:, 1] * f[:, 0])
        air = .6 + 2.2 * np.abs((v[:, :2] * np.stack([-along[:, 1], along[:, 0]], -1)).sum(1))                     # a card falls flat like a leaf
        v[:, :2] += dt * (force - air[:, None] * v[:, :2] * .5 - [0, G])
        v[:, 2] += dt * (spin - .10 * air * v[:, 2] / 12) * 12
        v[pulled] = 0
        q = q + dt * v
        if k % 4500 == 0:
            show(f"cards: {k * dt:.1f} of {seconds} s, highest {q[:, 1].max():.2f}", flush=True)
    return np.array(out)


@functools.lru_cache(1)
def stored():
    with np.load(os.path.join(HERE, "data", "cards.npz")) as z:
        return z["way"].astype(float) / 4096


COUNT, TALL, THICK, WIDTH, FREE = 118, 27.0, 4.2, 13.0, 9.6          # dominoes; drawing units


def lean(f):
    """The angles of all dominoes, when the wave has come to f: whole ones have been hit, and the last one is on its way"""
    k = min(COUNT - 1, int(f))
    hit = math.asin(FREE / TALL)
    g = min(1.0, f - k)
    end = math.acos(THICK / (FREE + THICK))
    out = np.zeros(COUNT)
    if k == COUNT - 1:                                       # nobody stops the last one
        out[k] = min(math.pi / 2, hit * (f - k) ** 2 * 1.0)
    else:
        out[k] = hit * g ** 1.6
    for i in range(k - 1, -1, -1):
        b = out[i + 1]
        out[i] = min(math.pi / 2, b + math.asin(min(1.0, max(0.0, ((FREE + THICK) * math.cos(b) - THICK) / TALL)))) if b < end else end
    return out


class Collapse(Picture):
    """Something falls: a long row of dominoes, or a house of cards"""
    about = ("what: dominoes (a small push goes all the way: chain reactions, consequences, supply chains, contagion), cards (a house of cards is built and falls when one card is pulled away: bubbles, bad foundations, overconfidence, fragile systems)")
    options = dict(what="dominoes")
    WHATS = ["dominoes", "cards"]
    seconds, weather = 16.0, None

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "dominoes") not in cls.WHATS:
            out.append(f"collapse: 'what' is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.side = 1 if r.below(2) else -1
        self.own = [r.uniform(-1, 1) for _ in range(200)]
        a, out = 0.0, []                                     # a spiral with the same way between all
        for k in range(COUNT):
            q = 158 - 118 * k / COUNT
            out.append((a, q))
            a += (FREE + THICK) / q
        self.places = out

    def draw(self, v, t, u):
        getattr(self, "draw_" + self.what)(v, t, step(t, 0, 1.4))

    # ---- dominoes

    def front(self, t):
        """How far the wave is: slowly at first; it ends a little before the scene does"""
        end = max(7.0, self.seconds * .80)
        s = (t - 2.0) / (end - 2.0)
        return 0.0 if s <= 0 else COUNT * (s ** 1.12) if s < 1 else COUNT + 1.5 * (s - 1) * (end - 2.0)

    def draw_dominoes(self, v, t, a):
        pal, f = v.pal, self.front(t)
        angles = lean(f)
        turn, tilt = .045 * t, .95 + .05 * math.sin(.2 * t)
        c, s = math.cos(tilt), math.sin(tilt)

        def seen(p):                                         # (x, y up, z to us) -> drawing units; from above
            p = np.asarray(p, float)
            x, z = p[..., 0] * math.cos(turn) + p[..., 2] * math.sin(turn), p[..., 2] * math.cos(turn) - p[..., 0] * math.sin(turn)
            y = p[..., 1] - 6
            return np.stack([x, -(y * c - z * s * .92), z * c + y * s], -1)
        per = balls.fine(v)
        boxes, colors, tips = [], [], []
        for k, ((g, q), b) in enumerate(zip(self.places, angles)):
            foot = np.array([q * math.cos(g), 0, q * math.sin(g)])
            on = np.array([-math.sin(g), 0, math.cos(g)])    # the way that the wave goes
            out = np.array([math.cos(g), 0, math.sin(g)]) * WIDTH
            up = np.array([0, math.cos(b), 0]) + on * math.sin(b)
            into = on * math.cos(b) - np.array([0, math.sin(b), 0])
            p = foot + on * THICK / 2 - into * THICK         # it turns around its front edge
            A, B, C = up * TALL, into * THICK, out
            p = p - out / 2
            for x, y, z in ((p, A, C), (p + B, A, C), (p, A, B), (p + C, A, B), (p + A, B, C)):
                boxes.append([x, x + y, x + y + z, x + z])
            tone = pal.mix(pal.mix("main", "light", .30 + .25 * self.own[k]), "accent", .85 * step(b, .02, .5) * (1 - .55 * step(f - k, 3, 26)))
            colors += [tone] * 5
            tips.append(p + A + C / 2)
        if per:
            ring = pal.mix("background", "steel", .35)
            v.path([(172 * math.cos(x), 172 * s * .92 * math.sin(x) + 10) for x in np.linspace(0, 2 * math.pi, 90)], .8, "steel", .5 * a, closed=True, fill=ring, fill_a=.35 * a)
            balls.lay(v, *balls.quads(per, seen(boxes), colors, pal), a)
        k = min(COUNT - 1, int(f))
        x, y, _ = seen(tips[k])
        moving = step(t, 1.4, 2.0) * (f < COUNT)
        v.spark(x, y, a * moving, 1.3)
        v.tick(min(f, COUNT), x, y, "wood", a, height=.25 + .6 * k / COUNT, name="dominoes")
        if f >= COUNT:                                       # the last one has fallen: a light in the middle
            v.spark(x, y, a * step(f, COUNT, COUNT + 1), 1.3 + 2.2 * math.exp(-(f - COUNT) / 2))

    # ---- cards

    def draw_cards(self, v, t, a):
        way = stored()
        n = way.shape[1]
        whole = max(9.0, self.seconds)
        built, pulled = .46 * whole, .58 * whole
        s = max(0, t - pulled) * .30                         # three times slower than it is
        f = min(s * FRAMES, len(way) - 1.001)
        q = way[int(f)] * (1 - f % 1) + way[int(f) + 1] * (f % 1)
        size, pal = 53.0, v.pal
        turn = self.side * (.50 + .10 * math.sin(.21 * t))
        c, s_, tc, ts = math.cos(turn), math.sin(turn), math.cos(.20), math.sin(.20)

        def seen(p):
            x, z = p[..., 0] * c + p[..., 2] * s_, p[..., 2] * c - p[..., 0] * s_
            y = p[..., 1] - 2.30
            return np.stack([x, -(y * tc + z * -ts), z * tc + y * ts], -1) * size
        # it is built card by card, from below
        come = np.clip((t - 1.2) / max(1, built - 1.2) * (n + 2) - np.arange(n), 0, 3) / 3
        come = come * come * (3 - 2 * come)
        there = np.flatnonzero((come > .004) & ((np.arange(n) != PULLED) | (t < pulled + 2.2)))
        along = np.stack([np.cos(q[:, 2]), np.sin(q[:, 2]), 0 * q[:, 2]], -1) * .5
        middle = np.stack([q[:, 0], q[:, 1] + 1.5 * (1 - come), .9 * (1 - come) * np.array(self.own[:n])], -1)
        out = max(0, t - pulled)                             # the card that is pulled, and carried away
        middle[PULLED] += np.array([.5, .15, 1.0]) * (1.3 * out + 1.6 * out * out)
        deep = np.array([0, 0, .36])
        corners = np.stack([middle - along - deep, middle + along - deep, middle + along + deep, middle - along + deep], 1)[there]
        per = balls.fine(v)
        faces = [pal.color("main"), pal.color("accent")]
        paper = np.array(pal.mix("light", (1, 1, 1), .55) if pal.dark else (1, 1, 1))

        def back(k, x, y):                                   # the back of a playing card: a white rim, a line, a lattice
            m = np.minimum(np.minimum(x, 1 - x) * 1.39, np.minimum(y, 1 - y))
            net = (np.abs(((x * 1.39 + y) * 7) % 1 - .5) < .13) | (np.abs(((x * 1.39 - y) * 7) % 1 - .5) < .13)
            inside = m > .10
            part = np.where(inside, np.where(net, .30, 1.0), np.where((m > .055) & (m < .075), 1.0, 0.0))
            return part, np.array(faces[there[k] % 7 in (2, 5)])
        if per:
            x = np.array([[-4.2, 0, -1.3], [4.2, 0, -1.3], [4.2, 0, 1.3], [-4.2, 0, 1.3]])
            v.path([tuple(p[:2]) for p in seen(x)], .7, "steel", .6 * a, closed=True, fill=pal.mix("background", "steel", .30), fill_a=.5 * a)
            if len(there):
                balls.lay(v, *balls.quads(per, seen(corners), np.tile(paper, (len(there), 1)), pal, back), a)
        k = min(n - 1, max(0, int((t - 1.2) / max(1, built - 1.2) * (n + 2)) - 1))
        x, y, _ = seen(middle[k] + along[k] * (1 if along[k][1] >= 0 else -1))
        v.spark(x, y, a * step(t, 1.2, 1.6) * (1 - step(t, built, built + .8)), 1.0, "light")
        x, y, _ = seen(middle[PULLED] - along[PULLED] + deep)
        v.spark(x, y, a * step(t, pulled - 1.0, pulled - .3) * (1 - step(t, pulled + .8, pulled + 1.8)), 1.5)
        v.tick(float(min(n, max(0, (t - 1.2) / max(1, built - 1.2) * (n + 2) - 2))), 0, -40, "wood", a, height=.2 + .6 * k / n, name="built")
        # each card that has come to rest was heard
        low = np.sort(self.landed)
        v.tick(float(np.interp(s, low, np.arange(1, n + 1), left=0)) if s > 0 else 0, 0, 90, "wood", a, height=.3, name="fallen")

    @functools.cached_property
    def landed(self):
        """s, for each card: when it has lost most of its height, or stopped"""
        way = stored()
        end = way[-1, :, 1]
        near = way[:, :, 1] < end + .12
        at = np.array([np.flatnonzero(~near[:, k])[-1] + 1 if (~near[:, k]).any() else 1 for k in range(way.shape[1])]) / FRAMES
        return at + np.arange(len(at)) * 1e-5


def test():
    q = house()
    assert len(q) == 40 and abs(q[:, 0].mean()) < 1e-9
    way = stored()
    assert way.shape[1:] == (40, 3) and np.abs(way[0] - q).max() < 1e-3
    tips = lambda p: np.concatenate([p[:, 1] - .5 * np.abs(np.sin(p[:, 2]))])
    assert min(tips(p).min() for p in way) > -.03, "a card is in the table"
    assert way[-1, :, 1].max() < .45 * way[0, :, 1].max(), ("it still stands", way[-1, :, 1].max())
    step_ = np.abs(np.diff(way, axis=0)).max()
    assert step_ < .25, ("it jumps", step_)
    still = np.abs(way[-1] - way[-12])[:, :2].max()
    old = np.zeros(COUNT)
    for f in np.arange(0, COUNT + 2, .05):                   # nobody stands up again, nobody goes through the next one
        a = lean(f)
        assert (a >= old - 1e-6).all(), (f, np.argmin(a - old))
        old = a
        if f < COUNT - 1:
            i = np.arange(COUNT - 1)
            assert (TALL * np.sin(a[i] - a[i + 1]) <= (FREE + THICK) * np.cos(a[i + 1]) - THICK + 1e-6).all(), f
    print(f"collapse all right: the house of {q[:, 1].max():.1f} cards ends {way[-1, :, 1].max():.1f} high, moving {still:.3f} in the last 0.05 s")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["cards"]:
        way = fall()
        np.savez_compressed(os.path.join(HERE, "data", "cards.npz"), way=np.round(way * 4096).astype(np.int16 if np.abs(way).max() < 7.9 else np.int32))
    test()
