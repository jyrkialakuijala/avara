"""The picture "polarity": two things that are opposite and need each other. Their shapes flow into the two halves of a turning yin and yang."""
import math
import zlib

import numpy as np
from scipy.optimize import linear_sum_assignment

import symbols
from forms import many, normal
from pictures import Picture
from rng import Rng
from stage import pink, step

R, COUNT = 122, 2300


class Polarity(Picture):
    """Two poles as a turning yin and yang of grains: first each is its own shape, then they flow together, and each keeps a drop of the other"""
    about = ("two things that are opposite and belong together: old and young, experience and energy, woman and man, order and chaos, work and rest, risk and safety. left and right: their names; "
             "shapes: what stands for each (as in morph), or empty: looked up from the names. lead: who is stronger in the course of the scene, -1 left, 0 both, 1 right")
    options = dict(left="old", right="young", shapes=["", ""], lead=[0.0, 0.0])
    least = dict(shapes=(2, 2), lead=(1, 6))
    seconds, cues, title = 16.0, None, ""
    ALSO = {"old": "deciduous tree", "experience": "deciduous tree", "experienced": "deciduous tree", "young": "seedling", "youth": "seedling", "energetic": "lightning", "energy": "lightning", "man": "male sign", "woman": "female sign", "men": "male sign",
            "women": "female sign", "male": "male sign", "female": "female sign", "work": "gears", "rest": "moon", "day": "sun", "night": "moon", "fast": "rocket", "slow": "snail", "human": "two_minds",
            "machine": "friendly_robot", "ai": "friendly_robot", "order": "crystal", "chaos": "lorenz", "risk": "comet", "safety": "anchor", "stability": "anchor", "change": "butterfly"}
    ready = None

    def prepare(self):
        self.ready = True
        r = Rng(zlib.crc32(f"{self.title}|{self.left}|{self.right}|{'|'.join(self.shapes)}".encode()))
        k = np.arange(COUNT) + .5                             # evenly over the disc
        d, a = np.sqrt(k / COUNT), k * math.pi * (3 - math.sqrt(5))
        p = np.column_stack([d * np.cos(a), d * np.sin(a)])
        up, down = np.hypot(p[:, 0], p[:, 1] + .5), np.hypot(p[:, 0], p[:, 1] - .5)
        left = np.where(up < .5, True, np.where(down < .5, False, p[:, 0] < 0))
        eye = (up < .135) | (down < .135)
        gap = np.minimum(np.where((up < .5) | (p[:, 1] < 0), np.abs(up - .5), 9), np.where((down < .5) | (p[:, 1] > 0), np.abs(down - .5), 9))
        ring = np.minimum(np.abs(up - .135), np.abs(down - .135)) < .022
        keep = ((gap > .013) | (d > .985)) & ~ring
        self.place, self.is_left, self.eye = p[keep], left[keep], eye[keep]
        self.color_left = self.is_left ^ self.eye
        self.start = np.zeros_like(self.place)
        self.move, self.who = {}, []
        used = []
        for side, name, shape in ((True, self.left, self.shapes[0]), (False, self.right, self.shapes[1])):
            on = np.nonzero(self.color_left == side)[0]
            w = symbols.find(shape or self.ALSO.get(name.lower(), name), r, used)
            used.append(w)
            f = symbols.figure(w, r, len(on))
            q = f.at(1.0)[:, :2] * .56 + [-.70 if side else .70, 0]
            goal = self.place[on]
            order = np.zeros(len(on), int)                   # matched by pieces: the whole would take long
            for part in range(4):
                a_, b_ = np.arange(part, len(on), 4), np.arange(part, len(on), 4)
                x, y = linear_sum_assignment(((goal[a_][:, None] - q[b_][None]) ** 2).sum(2))
                order[a_[x]] = b_[y]
            self.move[side] = on, f, order
        self.q, self.puff = many(r, len(self.place)), normal(r, len(self.place), 2)
        self.sign = 1 if r.below(2) else -1

    def draw(self, v, t, u):
        if self.ready is None:
            self.prepare()
        T = self.seconds
        begin, takes = min(6.0, .30 * T), min(3.6, .22 * T)
        f = np.clip((t - begin) / takes * 1.35 - .35 * self.q, 0, 1)
        f = (f * f * (3 - 2 * f))[:, None]
        a = self.start.copy()
        for side, (on, form, order) in self.move.items():
            a[on] = form.at(t)[order][:, :2] * .56 + [-.70 if side else .70, 0]
        a[:, 1] += .012 * math.sin(1.1 * t) * np.where(self.color_left, 1, -1)
        b = self.place
        lead = np.interp(u, np.linspace(.45, .95, len(self.lead)) if len(self.lead) > 1 else [.5], self.lead) + .10 * math.sin(.55 * t)
        d = np.hypot(*b.T)                                    # the stronger side swells: a push across, zero at the edge
        b = b + np.column_stack([(1 - d ** 2) * .30 * lead, 0 * d])
        p = a + (b - a) * f
        swirl = 1.9 * np.sin(math.pi * f[:, 0]) * (1.1 - np.minimum(1, np.hypot(*p.T))) * self.sign
        since = max(0, t - begin - .5 * takes)
        whole = self.sign * (.30 * since + .10 * pink(.4 * t, 2)) * step(since, 0, 3)
        w = swirl + whole * f[:, 0]
        c, s = np.cos(w), np.sin(w)
        p = np.column_stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c]) + np.sin(math.pi * f) * self.puff * .035
        gather = np.clip((t + .5) / 2.2 - .4 * self.q, 0, 1)[:, None]
        p = (p * gather + (1 - gather) * self.puff * .8) * R
        full = float(f.mean())
        r = 1.15 + .85 * full
        for side, color in ((True, "main"), (False, "accent")):
            on = self.color_left == side
            for k, (light, alpha) in enumerate(((0, .75), (.3, .9), (.55, .95))):
                some = on & (np.arange(len(on)) % 3 == k)
                v.dots(p[some].tolist(), r * (1, .85, .65)[k], v.pal.mix(color, "light" if side else "text", light), alpha)
        if full > .02:
            v.path([(R * 1.035 * math.cos(x), R * 1.035 * math.sin(x)) for x in np.linspace(0, 2 * math.pi, 73)], .9, "silver", .7 * full, closed=True)
        turn = whole * full
        for side, name, x, y in ((True, self.left, 0, -.5), (False, self.right, 0, .5)):
            ex, ey = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
            shine = .55 + .25 * math.sin(1.2 * t + 3 * side)
            hx, hy = (-.70 if side else .70), 0
            gx, gy = hx + (ex - hx) * full, hy + (ey - hy) * full
            v.spark(gx * R, gy * R, shine * step(t, .8, 2), 1.0 + .3 * full, "accent" if side else "light")
            # the names go around with their halves, on the outside
            ox, oy = ex * 2 * R * 1.17, ey * 2 * R * 1.10
            wx, wy = hx * R + (ox - hx * R) * full, 100 + (oy - 100) * full + 4
            v.words(wx, wy, name, 14, v.pal.mix("main", "light", .6) if side else "accent", step(t, .8, 1.8), bold=True, align=.5 - .5 * full * max(-1, min(1, ex * 2)), most=110 - 50 * full * min(1, abs(ex * 2)) ** .5, halo=True)      # (beside the circle there is less room)
        for side in (0, 1):                                   # two lights that follow each other around: played as long notes
            v.trail(lambda s, side=side: (R * 1.035 * math.cos(self.sign * .62 * s + math.pi * side), R * 1.035 * math.sin(self.sign * .62 * s + math.pi * side)), t, .7 * full, .8, "accent" if side else "light", length=.8)
