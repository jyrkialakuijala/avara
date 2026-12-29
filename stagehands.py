"""Who changes the scene: "exit": "gnomes", "stagehand", "curtain", "airplane" or "origami crane" (or another fold of origami.py), and "enter": "stagehand" or "curtain", beside "picture" in a scene.

They work with every picture: its separate things are found in the drawn image. Gnomes come with lanterns and lassos, catch them, and pull them away; a stagehand in black
rolls the whole picture out on a trolley, or the next one in. The act ends when the camera begins to move.
"airplane": the page itself, with the picture on it, is folded to a paper plane and flies away. "origami NAME": it is folded to this shape, in FOLD s for each fold, and then it flies
into the next scene, which contains what it stands for: the real thing appears on top of the paper, and the paper goes away behind it (landing.py).
"""
import functools
import math

import cairo
import numpy as np

import fades
import people
import pictures  # noqa: F401  (first: it and the module below need each other)
import origami
from rng import Rng
from stage import H, W, View, step

EXITS, ENTERS = ["gnomes", "stagehand", "curtain", "airplane"], ["stagehand", "curtain"]
LONG = dict(gnomes=6.4, stagehand=4.6, curtain=2.6, airplane=5.6)          # s; origami: see lasting()
FOLD, SQUARE, TURNED, HOLD = .5, 1.0, .3, .25                # s: for one fold; until the page is a square; until that stands on its corner; the ready one is looked at


def act(what):
    """The name of the act: "origami crane" is "origami" """
    return "origami" if isinstance(what, str) and what.startswith("origami") else what


def lasting(what):
    """How long an act is, s"""
    if act(what) != "origami":
        return LONG.get(what, 0)
    sheet, steps = origami.FOLDS[what[8:]][:2]
    return SQUARE + TURNED * (sheet[-1] == "d") + FOLD * len(steps) + HOLD


def wrong(key, what):
    """What is not right with "exit" or "enter" -> a text, or None"""
    some = EXITS if key == "exit" else ENTERS
    if key == "exit" and act(what) == "origami":
        return None if what[8:] in origami.FOLDS else f"exit 'origami NAME': the name is one of {', '.join(origami.FOLDS)}"
    return None if what in some else f"{key} is one of fade, {', '.join(some)}{', origami NAME' if key == 'exit' else ''}, or left out"


CATCH, PULL = 2.6, 3.1               # s from the beginning of the gnomes' act: the loops land; the pulling begins
GROUND = 347.0


# ------------------------------------------------------------------ the picture as things that can be carried
def drawn(film, p, m, t, u, scale):
    """The picture alone, on nothing"""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, round(W * scale), round(H * scale))
    c = cairo.Context(s)
    c.scale(scale, scale)
    v = View(c, film.pal, film.middle(m), H / 2, 0, 0, 1, 1)
    film.paint(p, v, t, u)
    s.flush()
    return s


def things(image, r, most=4):
    """Finds what hangs together: [(mask as a surface, (x0, y0, x1, y1), its memory)], 1 to most of them. The light close to a
    thing goes with it. The last entry has no box: what is left, soft light far from all things, which goes out."""
    from scipy.ndimage import binary_dilation, distance_transform_edt, label, zoom
    h, w = image.get_height(), image.get_width()
    a = np.frombuffer(image.get_data(), np.uint8).reshape(h, -1, 4)[:, :w, 3]
    q = max(1, w // 320)
    small = a[:h // q * q, :w // q * q].reshape(h // q, q, w // q, q).max((1, 3))
    core = small > 120
    if core.sum() < 30:
        core = small > 12
    names, n = label(binary_dilation(core, iterations=2))
    if n == 0:
        return []
    names = np.where(core, names, 0)
    size = np.bincount(names.ravel(), minlength=n + 1)[1:]
    ys, xs = np.nonzero(names)
    mine = names[ys, xs] - 1
    middle = np.stack([np.bincount(mine, k, n) / np.maximum(1, size) for k in (ys, xs)], 1)
    first = int(np.argmax(size))
    y, x = ys[mine == first], xs[mine == first]
    if size[first] > .55 * size.sum() and size[first] >= .22 * np.ptp(x) * np.ptp(y):
        seeds = [middle[first]]                              # one solid thing, and what lies around it
        owner = np.zeros(n, int)
    else:                                                    # many things, or a thin net, which tears: groups by k-means, from those that are farthest apart
        net = size[first] > .55 * size.sum()
        at = np.stack([ys, xs], 1).astype(float) if net else middle
        weight = np.ones(len(at)) if net else size.astype(float)
        big = at[weight >= np.sort(weight)[-min(len(weight), 12)]] if not net else at
        seeds = [big[np.argmax(((big - np.average(at, 0, weight)) ** 2).sum(1))]]
        while len(seeds) < min(most, len(big)):
            seeds.append(big[np.argmax(np.min([((big - m) ** 2).sum(1) for m in seeds], 0))])
        for _ in range(12):
            owner = np.argmin([((at - m) ** 2).sum(1) for m in seeds], 0)
            seeds = [np.average(at[owner == j], 0, weight[owner == j]) if (owner == j).any() else m for j, m in enumerate(seeds)]
        if net:
            owner = None
    place = np.stack(np.mgrid[0:names.shape[0], 0:names.shape[1]], -1).astype(float)
    if owner is None:
        whose = np.argmin([((place - m) ** 2).sum(-1) for m in seeds], 0)
    else:
        near = distance_transform_edt(names == 0, return_distances=False, return_indices=True)
        whose = owner[names[near[0], near[1]] - 1]
    out, k = [], q * W / w
    left = np.ones(names.shape)
    close = np.clip(1.5 - distance_transform_edt(~core) / 12, 0, 1)

    def memory(part):
        full = np.clip(zoom(part, q, order=1, grid_mode=True, mode="nearest") * 255 + .5, 0, 255).astype(np.uint8)
        b = np.zeros((h, cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8, w)), np.uint8)
        b[:full.shape[0], :full.shape[1]] = full
        return cairo.ImageSurface.create_for_data(b, cairo.FORMAT_A8, w, h), b
    for j in range(len(seeds)):
        ys, xs = np.nonzero(core & (whose == j))
        if len(xs) < 4:
            continue
        part = close * (whose == j)
        left -= part
        s, b = memory(part)
        out.append((s, (xs.min() * k, ys.min() * k, (xs.max() + 1) * k, (ys.max() + 1) * k), b))
    s, b = memory(left)
    return out + [(s, None, b)] if out else []


class Crew:
    """The act at the end or the beginning of one scene"""

    def __init__(self, film, m):
        self.film, self.m = film, m
        self.folk = people.families(5, 700 + 31 * m + film.story.get("seed", 1), film.audience)
        s = film.story["scenes"][m]
        plan = film.scenes[m]
        long = plan["end"] - plan["start"]
        import film as films
        self.exit, self.enter = (None if fades.parts(s.get(k)) else s.get(k) for k in ("exit", "enter"))
        self.leave = long - films.LEAVE + .1                 # s in the scene: the stage is empty
        self.come = (films.ARRIVE if m else 1.5) - .9
        # a short scene has a quicker act
        self.fast = max(1.0, lasting(self.exit) / max(1.0, .55 * long))
        self.begin = self.leave - lasting(self.exit) / self.fast
        self.kept = {}
        self.goes_on = act(self.exit) == "origami" and m + 1 < len(film.scenes)
        self.whole = 1.0
        if act(self.exit) in ("airplane", "origami"):        # the picture has to be ready when the page is taken
            self.whole = long / max(1.0, self.begin - .5)
            film.pictures[m].seconds = long / self.whole

    def draw(self, c, v, p, t, u):
        """Instead of the picture; True if all is done here"""
        f, u = self.film, u * self.whole
        if self.enter and t < self.come + LONG[self.enter]:
            s = t - self.come
            if self.enter == "curtain":
                f.paint(p, v, t, u) if s > 0 else None
                return curtain(v, 1 - step(s, .3, 2.4))
            return self.rolled(c, v, p, t, u, LONG["stagehand"] - s, 1)
        if not self.exit or t < self.begin:
            return f.paint(p, v, t, u)
        s = (t - self.begin) * self.fast
        if self.exit == "curtain":
            if s < 2.4:
                f.paint(p, v, t, u)
            return curtain(v, step(s, 0, 2.2))
        if act(self.exit) == "origami":
            return None if self.goes_on and s >= lasting(self.exit) else self.folded(v, s, self.exit[8:])      # (then it is landing.py that draws it)
        if s > LONG[self.exit]:
            return
        if self.exit == "airplane":
            return self.folded(v, s, None)
        if self.exit == "stagehand":
            return self.rolled(c, v, p, t, u, s, 1)
        self.gnomes(c, v, p, t, u, s)

    # -------------------------------- gnomes
    def caught(self, c):
        """The things as they are when the loops land; and who goes where. Made once for each size of the image"""
        scale = max(.25, min(6.0, c.user_to_device_distance(1, 0)[0]))
        key = round(scale, 3)
        if key not in self.kept:
            f, r = self.film, Rng(500 + self.m)
            when = self.begin + CATCH / self.fast
            image = drawn(f, f.pictures[self.m], self.m, when, when / max(.1, f.scenes[self.m]["end"] - f.scenes[self.m]["start"]), scale)
            *some, rest = things(image, r) or [None]
            team = []
            for n in range(max(2, min(4, len(some))) if some else 0):
                j = n % len(some)
                x0, y0, x1, y1 = some[j][1]
                x, y, side = (x0 + x1) / 2, y0 + (y1 - y0) * .5, 1 if (x0 + x1) / 2 > 380 else -1
                if len(some) == 1:                           # one large thing: they all pull at it, on the same side
                    side, y = 1, y0 + (y1 - y0) * (.34 + .30 * n)
                station = min(604, max(36, (x1 - 120 if len(some) == 1 else (x1 if side > 0 else x0)) + side * (24 + 42 * (n % 2))))
                team.append(dict(thing=j, side=side, aim=(x, y), station=station, late=.12 * n, size=r.uniform(.86, 1.14), hue=n, wide=max(9, (x1 - x0) * .5 + 3)))
            self.kept[key] = image, some, team, scale, rest
        return self.kept[key]

    def gnomes(self, c, v, p, t, u, s):
        f = self.film
        image, some, team, scale, rest = self.caught(c)
        if s < CATCH or not some:
            f.paint(p, v, t, u)
        far = lambda side: (W - f.middle(self.m) + 230) if side > 0 else (f.middle(self.m) + 230)
        gone = lambda q, side: side * far(side) * max(0.0, min(1.05, (q - PULL) / (LONG["gnomes"] - PULL - .15))) ** 1.9
        if s >= CATCH and rest:
            c.save()
            c.push_group()
            c.scale(1 / scale, 1 / scale)
            c.set_source_surface(image, 0, 0)
            c.mask_surface(rest[0], 0, 0)
            c.pop_group_to_source()
            c.paint_with_alpha(1 - step(s, CATCH, CATCH + .8))
            c.restore()
        if s >= CATCH:
            for j, (mask, (x0, y0, x1, y1), _) in enumerate(some):
                g = next(q for q in team if q["thing"] == j) if any(q["thing"] == j for q in team) else team[0]
                q = s - g["late"]
                side = g["side"]
                drop = min(max(0, GROUND - 3 - y1), 210 * max(0, q - CATCH - .15) ** 2)          # it was held by nothing: it comes down
                dx = gone(q, side) - side * 5 * math.exp(-max(0, q - CATCH) / .2) * math.sin(22 * (q - CATCH))
                hop = 4 * abs(math.sin(7 * q)) * step(q, PULL, PULL + .5)
                turn = side * (.10 * step(q, CATCH + .2, PULL + .5) + .03 * math.sin(7 * q) * step(q, PULL, PULL + .4))
                mx, my = (x0 + x1) / 2, y1
                g["now"] = lambda x, y, mx=mx, my=my, dx=dx, drop=drop, hop=hop, turn=turn: (
                    mx + dx + (x - mx) * math.cos(turn) - (y - my) * math.sin(turn), my + drop - hop + (x - mx) * math.sin(turn) + (y - my) * math.cos(turn))
                for o in team:
                    if o["thing"] == j:
                        ax, ay = g["now"](*o["aim"])
                        wide = o["wide"] * .96
                        line(c, [(ax + wide * math.cos(w), ay + wide * min(.32, 9 / wide) * math.sin(w)) for w in np.linspace(math.pi, 2 * math.pi, 21)], 1.5, v.pal.mix("accent", "text", .45), 1)
                c.save()
                c.translate(mx + dx, my + drop - hop)
                c.rotate(turn)
                c.translate(-mx, -my)
                c.scale(1 / scale, 1 / scale)
                c.set_source_surface(image, 0, 0)
                c.mask_surface(mask, 0, 0)
                c.restore()
        for g in team:
            q, side = s - g["late"], g["side"]
            now = next((o["now"] for o in team if o["thing"] == g["thing"] and "now" in o), None) if s >= CATCH else None
            outside = W + 40 if side > 0 else -40
            come = step(q, 0, 1.35)
            x = outside + (g["station"] - outside) * come + gone(q, side) * 1.03
            walk = q * 11 if q < 1.35 or q > PULL else 0.0
            pull = step(q, CATCH + .05, PULL) * (1 - .35 * step(q, 5, 6))
            size = 60 * g["size"]
            y = GROUND + 3 * (g["hue"] % 2)
            ax, ay = now(*g["aim"]) if now else g["aim"]
            hand = (x - side * .20 * size * pull, y - size * (.52 + .34 * (1 - pull) * step(q, 1.2, 1.5)))
            color = v.pal.mix(("accent", "main", "light")[g["hue"] % 3], "text" if v.pal.dark else "accent", .10)
            # the loop: around over the head, through the air, around the thing
            fly = step(q, 2.0, CATCH)
            wide = 13 + (g["wide"] - 13) * fly
            if q > CATCH:
                wide = g["wide"] * (1 - .04 * step(q, CATCH, CATCH + .35))
            up = (x + 2 * math.cos(15 * q), y - size * 1.45)
            lx = up[0] + (ax - up[0]) * fly
            ly = up[1] + (ay - up[1]) * fly - 46 * math.sin(math.pi * fly)
            tilt = .32 + .10 * math.sin(15 * q) * (1 - fly) + fly * (min(.32, 9 / wide) - .32)
            around = [(lx + wide * math.cos(w), ly + wide * tilt * math.sin(w) + 1.5 * math.sin(15 * q + w) * (1 - fly)) for w in np.linspace(0, 2 * math.pi, 41)]
            show = step(q, 1.15, 1.5)
            if show > 0:
                slack = 26 * (1 - pull) * fly
                knot = (lx + side * wide * .98, ly) if fly > .5 else around[int(20 + 19 * math.cos(15 * q))]
                rope = [(hand[0] + (knot[0] - hand[0]) * k / 14, hand[1] + (knot[1] - hand[1]) * k / 14 + slack * 4 * (k / 14) * (1 - k / 14)) for k in range(15)]
                for some_, shut in ((rope, False), (around if q < CATCH else around[:21], q < CATCH)):       # (caught: half of the loop is behind the thing)
                    line(c, some_, 2.8, v.pal.color("background"), show, shut)
                    line(c, some_, 1.5, v.pal.mix("accent", "text", .45), show, shut)
            gnome(c, v.pal, x, y, size, -side if q < PULL else side, walk, pull, hand, color, g["hue"], q, self.folk[g["hue"]].member(0).skin)
            # a lantern in the other hand (a light that moves: it is played), and a flash when the loop closes
            v2 = View(c, v.pal, 0, 0, 0, 0, 1, v.a)
            bx, by = x + side * size * .30, y - size * .36 + 1.5 * math.sin(walk)
            line(c, [(bx, by - 5), (bx, by)], .8, v.pal.color("silver"), 1)
            v2.spark(bx, by + 2, .75 + .1 * math.sin(9 * q), .8, "accent" if g["hue"] % 2 else "light")
            hit = math.exp(-(q - CATCH) / .25) if q > CATCH else 0
            if hit > .03:
                v2.spark(lx, ly, hit, 1.6, "light" if g["hue"] % 2 else "accent")

    # -------------------------------- the page is folded
    def page(self, v):
        """The whole screen as it is when the act begins, on paper. Made once for each size of the image -> the image, its pixels for one unit of the screen, the color of the paper"""
        scale = max(.25, min(6.0, v.c.user_to_device_distance(1, 0)[0]))
        key = "page", round(scale, 3)
        if key not in self.kept:
            f = self.film
            long = max(.1, f.scenes[self.m]["end"] - f.scenes[self.m]["start"])
            self.kept[key] = drawn(f, f.pictures[self.m], self.m, self.begin, self.begin / long * self.whole, scale)
        return self.kept[key], scale, v.pal.mix("background", "text", .07)

    def folded(self, v, s, name):
        """name: a fold of origami.py, or None for an airplane"""
        image, scale, base = self.page(v)
        left = W / 2 - self.film.middle(self.m)                          # the middle of the screen, seen from the middle of the picture
        cx = W / 2 if name is None else self.film.middle(self.m)         # what is in the middle of the sheet
        px = lambda z, w=0.0: [[z / scale * math.cos(w), -z / scale * math.sin(w), z * (-cx * math.cos(w) + H / 2 * math.sin(w))],
                               [z / scale * math.sin(w), z / scale * math.cos(w), z * (-cx * math.sin(w) - H / 2 * math.cos(w))]]
        small = 1 - .38 * step(s, 0, .9 if name is None else .5)                                 # the screen gets a sheet of paper
        way = lambda f: left * (1 - f)
        if name is None:
            m = origami.model("page to airplane")
            n = len(m.states)
            x = n * min(1.0, max(0.0, (s - .8) / 2.8)) - (n - 4) * step(s, 3.65, 4.1)       # it is creased, and then opened for the flight
            fly = max(0.0, (s - 4.0) / (LONG["airplane"] - 4.0))
            z = 320 * small
            to = 700 * fly ** 1.8
            back = -26 * step(s, 3.7, 4.05) * (1 - step(s, 4.05, 4.3))   # a hand takes a swing
            origami.paper(v, m, x, way(step(s, .8, 3.6)) + to + back, 10 * step(s, .8, 3.6) - 150 * fly ** 1.4 + 24 * math.sin(math.pi * min(1, fly)), 0, math.pi / 2 - .30 * step(s, 3.7, 4.3), z=z,
                          image=(image, px(1 / 320, -math.pi / 2), 1.0), base=base, shadow=False)
            return v.tick(x, 0, 0, "card", .8, height=.6)
        mid = self.film.middle(self.m)
        first, m = self.kept.setdefault("square", origami.square(mid / 180, (W - mid) / 180)), origami.model(name)
        n, corner = len(m.states), origami.FOLDS[name][0][-1] == "d"
        x0 = len(first.states) * min(1.0, max(0.0, (s - .45) / (SQUARE - .45)))
        if s < SQUARE:
            origami.paper(v, first, x0, 0, 0, 0, z=180 * small, image=(image, px(1 / 180), 1.0), base=base, shadow=False, pin=True)
            return v.tick(x0, 0, 0, "card", .8, height=.4)
        x = n * min(1.0, max(0.0, (s - SQUARE - TURNED * corner) / (FOLD * n)))
        z = 180 * .62 * (math.sqrt(2) if corner else 1)                  # (what was folded behind is not drawn any more: nobody sees it)
        g = step(x, 0, n)
        z = math.exp((1 - g) * math.log(z) + g * math.log(origami.size_of(m, 210.0, n)))
        turn = math.pi / 4 * (1 - step(s, SQUARE, SQUARE + TURNED)) if corner else 0.0
        width = 1 / 180 / (math.sqrt(2) if corner else 1)
        k = origami.FOLDS[name][0][-1]
        half = origami.model(name).sheet[:, 0].max() if k in "pnr" else 1.0
        origami.paper(v, m, x, 0, -6 * g, 0, turn, marks=origami.FOLDS[name][3], z=z, image=(image, px(width, -math.pi / 4 if corner else 0.0), 1 - step(x, .55 * n, n)), base=base, shadow=False,
                      a=1.0 if half == 1.0 else step(s, SQUARE, SQUARE + .1))
        v.tick(len(first.states) + x, 0, 0, "card", .8, height=.6)

    # -------------------------------- a stagehand with a trolley
    def rolled(self, c, v, p, t, u, s, side):
        """s: s since the beginning of the exit; an entrance runs backwards"""
        f = self.film
        far = W - f.middle(self.m) + 250
        lift = step(s, 1.5, 2.1)
        out = far * max(0.0, min(1.1, (s - 2.2) / 2.2)) ** 1.7
        come = 1 - step(s, 0, 1.4)
        c.push_group()
        f.paint(p, v, t, u)
        image = c.pop_group()
        flat = f.middle(self.m), 330.0
        c.save()
        c.translate(flat[0] + out, flat[1] - 7 * lift)
        c.transform(cairo.Matrix(1 - .10 * lift, 0, -.075 * lift, 1 - .02 * lift, 0, 0))
        c.rotate(.012 * math.sin(9 * s) * step(s, 2.2, 2.6))
        c.translate(-flat[0], -flat[1])
        c.set_source(image)
        c.paint()
        c.restore()
        if s <= 0:
            return
        x = f.middle(self.m) + 118 + come * (W + 60 - f.middle(self.m) - 118) + out        # pulls it behind
        y, size = GROUND, 92.0
        walk = 8.5 * s if s < 1.4 or s > 2.2 else 0.0
        bed = [(x - 262 + 30 * come, y - 21), (x - 34, y - 21)]
        metal, dark = v.pal.color("steel"), v.pal.mix("background", "silver", .16 if v.pal.dark else .85)
        line(c, bed, 4.5, metal, 1)
        line(c, [bed[1], (x - 6, y - 42)], 2.6, metal, 1)
        for w in (bed[0][0] + 12, bed[1][0] - 12):
            for r_, col in ((10.0, metal), (7.0, dark)):
                c.new_path()
                c.arc(w, y - 9, r_, 0, 7)
                c.set_source_rgb(*col)
                c.fill()
            a = x / 10
            line(c, [(w - 7 * math.cos(a), y - 9 - 7 * math.sin(a)), (w + 7 * math.cos(a), y - 9 + 7 * math.sin(a))], 1.2, metal, 1)
        roadie(c, v.pal, x + 8, y, size, 1 if s > 1.6 else -1, walk, step(s, 1.3, 2.2), dark, self.folk[4].member(0).skin)
        v2 = View(c, v.pal, 0, 0, 0, 0, 1, v.a)
        v2.spark(x + 8, y - size * .97, .7, .7, "light")     # the lamp on the cap


def line(c, points, width, color, a, closed=False):
    c.new_path()
    for q in points:
        c.line_to(*q)
    if closed:
        c.close_path()
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(width)
    c.set_source_rgba(*color, a)
    c.stroke()
    c.set_line_cap(cairo.LINE_CAP_BUTT)


def shape(c, points, color, edge=None):
    """A soft closed shape through points (Catmull and Rom)"""
    n = len(points)
    c.new_path()
    c.move_to(*points[0])
    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k - 1) % n] for k in range(4))
        c.curve_to(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6, p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, *p2)
    c.close_path()
    c.set_source_rgb(*color)
    c.fill_preserve()
    c.set_source_rgba(*(edge or (0, 0, 0)), .55)
    c.set_line_width(.8)
    c.stroke()


def gnome(c, pal, x, y, size, look, walk, pull, hand, color, number, t, skin):
    """look: 1 looks to the right; pull 0 .. 1: leans back into the rope"""
    c.save()
    bob = abs(math.sin(walk)) * .035 * size
    c.translate(x, y)
    beard = pal.mix((.96, .95, .92), "background", .04)
    boot, coat = (.25, .17, .13), color
    hat = pal.mix(("main", "accent", "accent")[number % 3], (0, 0, 0) if not pal.dark else (1, 1, 1), .06)
    if number % 3 == 0:
        coat, hat = pal.color("main"), pal.color("accent")
    s = size
    for k in (0, 1):                                         # the legs
        a = .55 * math.sin(walk + math.pi * k) - .25 * pull * look
        fx, fy = (k - .5) * .16 * s + .15 * s * math.sin(a), -max(0, math.cos(walk + math.pi * k)) * .06 * s * (walk > 0)
        line(c, [((k - .5) * .14 * s, -.20 * s), (fx, fy - .05 * s)], .09 * s, boot, 1)
        shape(c, [(fx - .07 * s, fy), (fx - .05 * s, fy - .08 * s), (fx + look * .05 * s, fy - .07 * s), (fx + look * .13 * s, fy - .03 * s), (fx + look * .11 * s, fy)], boot)
    c.translate(0, -.12 * s - bob)
    c.rotate(look * .26 * pull + .05 * math.sin(walk))       # leans the way it goes, against the rope
    c.translate(0, .12 * s)
    shape(c, [(-.21 * s, -.16 * s), (-.19 * s, -.40 * s), (-.12 * s, -.58 * s), (.12 * s, -.58 * s), (.19 * s, -.40 * s), (.21 * s, -.16 * s), (0, -.12 * s)], coat)
    line(c, [(-.19 * s, -.29 * s), (.19 * s, -.29 * s)], .045 * s, boot, 1)
    shape(c, [(-.12 * s, -.62 * s), (-.10 * s, -.74 * s), (.10 * s, -.74 * s), (.12 * s, -.62 * s), (0, -.54 * s)], skin)
    wag = .03 * s * math.sin(walk + 1)
    shape(c, [(-.14 * s, -.63 * s), (-.12 * s, -.45 * s), (wag, -.31 * s), (.12 * s, -.45 * s), (.14 * s, -.63 * s), (.05 * s, -.60 * s), (-.05 * s, -.60 * s)], beard)
    lag = -look * .10 * s * (1 if walk else .3) + .03 * s * math.sin(2.3 * t + number)
    shape(c, [(-.17 * s, -.68 * s), (-.09 * s, -.86 * s), (lag * .4, -1.04 * s), (lag * 1.6, -1.12 * s), (lag * .8 + .05 * s, -1.0 * s), (.10 * s, -.86 * s), (.17 * s, -.68 * s), (0, -.72 * s)], hat)
    c.new_path()
    c.arc(look * .035 * s, -.645 * s, .040 * s, 0, 7)
    c.set_source_rgb(.88, .56, .47)
    c.fill()
    for k in (-1, 1):
        c.new_path()
        c.arc(look * .03 * s + k * .05 * s, -.685 * s, .013 * s, 0, 7)
        c.set_source_rgb(.1, .1, .12)
        c.fill()
    c.restore()
    top = (x + look * .10 * s * pull, y - .50 * s - bob)     # the arms go to the rope
    for d in (-.10, .10):
        line(c, [(top[0] + d * s, top[1]), hand], .085 * s, pal.mix(coat, (0, 0, 0), .12), 1)
    c.new_path()
    c.arc(*hand, .055 * s, 0, 7)
    c.set_source_rgb(*skin)
    c.fill()


def roadie(c, pal, x, y, size, look, walk, pull, dark, skin):
    """A stagehand in black, with a cap, a headset, and a roll of tape on the belt"""
    s, rim = size, pal.mix("silver", "background", .3)
    c.save()
    c.translate(x, y - abs(math.sin(walk)) * .02 * s)
    for k in (0, 1):
        a = .42 * math.sin(walk + math.pi * k)
        knee, foot = (.20 * s * math.sin(a) + .03 * s * look, -.22 * s), (.36 * s * math.sin(a), -max(0, math.cos(walk + math.pi * k)) * .05 * s * (walk > 0))
        for w, col in ((.125, rim), (.105, dark)):
            line(c, [(0, -.44 * s), knee, (foot[0], foot[1] - .03 * s)], w * s, col, 1)
        line(c, [(foot[0], foot[1] - .02 * s), (foot[0] + look * .08 * s, foot[1] - .02 * s)], .05 * s, rim, 1)
    c.rotate(look * .13 * pull)
    shape(c, [(-.12 * s, -.42 * s), (-.13 * s, -.64 * s), (-.11 * s, -.78 * s), (.11 * s, -.78 * s), (.13 * s, -.64 * s), (.12 * s, -.42 * s)], dark, rim)
    c.new_path()
    c.arc(-look * .11 * s, -.42 * s, .045 * s, 0, 7)
    c.set_source_rgb(*pal.color("accent"))
    c.set_line_width(.025 * s)
    c.stroke()
    shape(c, [(-.075 * s, -.84 * s), (-.07 * s, -.94 * s), (.07 * s, -.94 * s), (.075 * s, -.84 * s), (0, -.79 * s)], skin, rim)
    shape(c, [(-.085 * s, -.91 * s), (-.05 * s, -.995 * s), (.05 * s, -.995 * s), (.085 * s, -.91 * s)], dark, rim)
    line(c, [(look * .06 * s, -.915 * s), (look * .15 * s, -.905 * s)], .025 * s, rim, 1)
    line(c, [(-look * .02 * s, -.89 * s), (look * .075 * s, -.835 * s)], .014 * s, pal.color("accent"), 1)       # the microphone
    for d in (0, .05):
        for w, col in ((.085, rim), (.065, dark)):
            line(c, [(-look * .03 * s, -.73 * s), (-look * .12 * s + d * s, -.60 * s), (-look * .20 * s, (-.46 + d) * s)], w * s, col, 1)
    c.new_path()
    c.arc(-look * .20 * s, -.45 * s, .035 * s, 0, 7)
    c.set_source_rgb(*skin)
    c.fill()
    c.restore()


def curtain(v, shut):
    """Two halves of heavy cloth over the picture; shut 0 .. 1. It belongs to the picture, and goes away with it"""
    if shut <= .001:
        return
    c, n = v.c, 9
    top, low, half = -168, 168, 206
    for side in (-1, 1):
        inner = half * (1 - shut)
        v.path([(side * inner, top), (side * half, top), (side * half, low), (side * inner, low)], 0, "accent", 0, closed=True, fill=v.pal.mix("accent", (0, 0, 0), .60))
        for k in range(n):                                   # folds: narrow while it is drawn aside
            a, b = inner + (half - inner) * k / n, inner + (half - inner) * (k + 1) / n
            wave = 5 * math.sin(2.2 * k + 5 * shut) * (1 - .5 * shut)
            for f, f2, col in ((0, .38, v.pal.mix("accent", (0, 0, 0), .52)), (.38, .72, v.pal.mix("accent", (0, 0, 0), .30)), (.72, 1.02, v.pal.mix("accent", (0, 0, 0), .60))):
                x, x2 = side * (a + (b - a) * f), side * (a + (b - a) * f2)
                c.new_path()
                c.move_to(*v.p(x, top))
                c.line_to(*v.p(x2, top))
                c.line_to(*v.p(x2 + wave, low))
                c.line_to(*v.p(x + wave, low))
                c.close_path()
                c.set_source_rgba(*col, v.a)
                c.fill()
    v.path([(-half - 8, top), (half + 8, top)], 5, v.pal.mix("accent", (1, 1, 1), .25), 1)


def test():
    """Do the things together make the whole picture? And is nothing drawn differently before the act?"""
    r = Rng(3)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 640, 360)
    c = cairo.Context(s)
    for k in range(5):
        c.arc(120 + 100 * k, 90 + 40 * (k % 3), 22, 0, 7)
        c.set_source_rgba(1, .5, .2, 1 if k % 2 else .7)
        c.fill()
    s.flush()
    some = things(s, r)
    assert len(some) == 5 and (abs(sum(b[:, :640].astype(int) for _, _, b in some) - 255) < 4).all()
    assert len(things(cairo.ImageSurface(cairo.FORMAT_ARGB32, 640, 360), r)) == 0
    c.rectangle(100, 40, 400, 280)
    c.fill()
    s.flush()
    assert len(things(s, r)) == 2
    print("stagehands all right")


if __name__ == "__main__":
    test()
