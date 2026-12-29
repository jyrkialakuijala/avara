"""The pictures "molecule", "dna": what life is made of, at its true proportions.

molecule: atoms from the Protein Data Bank and PubChem (data/molecules.npz). Helices are right-handed, as in life: nothing here may be mirrored.
dna: the B form: 0.34 nm from one pair to the next, 10.5 pairs in a turn, 1 nm from the axis to the backbone, a wide and a narrow groove.
python3 molecules.py   checks them
"""
import functools
import math
import os

import numpy as np

import balls
from pictures import Picture
from stage import pink, step

TAU = 2 * math.pi
ATOMS = [(.93, .95, .98), (.36, .38, .42), (.25, .42, .92), (.90, .22, .18), (.95, .80, .22), (.95, .55, .15), (.80, .42, .18), (.35, .75, .35), (.35, .80, .35)]        # H C N O S P Fe Mg Cl, as usual
WIDTH = [1.10, 1.70, 1.55, 1.52, 1.80, 1.80, 2.0, 1.73, 1.75]        # 1e-10 m, van der Waals (Bondi)
FLIP = np.array([1.0, -1.0, 1.0])                                    # a world with y up -> drawing units with y down


@functools.lru_cache(1)
def data():
    with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "molecules.npz")) as z:
        return {k: z[k] for k in z.files}


def names(proteins):
    return sorted({k.split("|")[0] for k in data() if k.endswith("|trace" if proteins else "|bonds")})


def corners(p):
    """A line of places -> lengths, angles, and turns around each link"""
    b = np.diff(p, axis=0)
    long = np.linalg.norm(b, axis=1)
    e = b / long[:, None]
    bend = np.arccos(np.clip((e[:-1] * e[1:]).sum(1), -1, 1))
    n = np.cross(e[:-1], e[1:])
    n /= np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]
    m = np.cross(e[1:-1], n[:-1])
    return long, bend, np.arctan2((m * n[1:]).sum(1), (n[:-1] * n[1:]).sum(1))


def line_of(long, bend, twist, axes=None):
    """The way back. axes: at the middle link: (its direction, the normal there), so that the middle keeps its place"""
    n = len(long) + 1
    out = np.zeros((n, 3))
    e, m = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    out[1] = long[0] * e
    frames = [(e, m)]
    for k in range(1, n - 1):
        if k > 1:                                            # around the last link
            c, s = math.cos(twist[k - 2]), math.sin(twist[k - 2])
            m = m * c + np.cross(e, m) * s
        c, s = math.cos(bend[k - 1]), math.sin(bend[k - 1])
        e = e * c + np.cross(m, e) * s
        e /= math.sqrt(e @ e)                                # (else small errors grow along the chain)
        m = m - (m @ e) * e
        m /= math.sqrt(m @ m)
        out[k + 1] = out[k] + long[k] * e
        frames.append((e, m))
    if axes is None:
        return out
    k = n // 2
    e, m = frames[k - 1]
    here = np.stack([e, m, np.cross(e, m)])
    want = np.stack([axes[0], axes[1], np.cross(axes[0], axes[1])])
    return (out - out[k]) @ here.T @ want


class Molecule(Picture):
    """A molecule or a protein with its real atoms, turning in the light; a protein can also fold from a loose chain"""
    about = ("proteins and molecules: life, medicine, food, chemistry, the very small. what: a protein (" + ", ".join(names(True)) + ") or a small molecule (" + ", ".join(names(False)) +
             "). style: atoms, chain (the backbone as a tube), fold (a loose chain finds its shape: only for proteins)")
    options = dict(what="hemoglobin", style="atoms")
    seconds, weather = 16.0, None

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if out:
            return out
        what, style = given.get("what", "hemoglobin"), given.get("style", "atoms")
        if what not in names(True) + names(False):
            out.append(f"molecule: 'what' is one of {', '.join(names(True) + names(False))}")
        elif style not in ("atoms", "chain", "fold"):
            out.append("molecule: 'style' is atoms, chain or fold")
        elif style != "atoms" and what not in names(True):
            out.append(f"molecule: only a protein has the style '{style}'")
        return out

    def make(self, r):
        self.phase = r.uniform(0, TAU)
        d = data()
        self.places, self.kind = d[self.what + "|at"] / 100.0, d[self.what + "|kind"]
        self.small = self.what + "|bonds" in d
        if self.small:
            self.bonds = d[self.what + "|bonds"]
            return
        self.chain, self.trace = d[self.what + "|chain"], d[self.what + "|trace"]
        self.ids = sorted(set((self.chain % 128).tolist()))
        ends = self.places[self.trace[:, 0]]
        own = self.chain[self.trace[:, 0]]
        self.parts = [np.flatnonzero(own == k) for k in dict.fromkeys(own.tolist())]
        # a chain with a hole (parts that nobody could see) is drawn in pieces
        pieces = []
        for q in self.parts:
            gap = np.flatnonzero(np.linalg.norm(np.diff(ends[q], axis=0), axis=1) > (4.5 if self.kind[self.trace[q[0], 0]] == 1 else 8.5))
            pieces += [x for x in np.split(q, gap + 1) if len(x) > 3]
        self.pieces, self.ends = pieces, ends
        if self.style == "fold":
            self.one = max(pieces, key=len)[:150]
            p = ends[self.one] - ends[self.one].mean(0)
            self.shape = corners(p)
            k = len(p) // 2
            e = p[k] - p[k - 1]
            before = p[k - 1] - p[k - 2]
            m = np.cross(before, e)
            self.axes, self.home = (e / np.linalg.norm(e), m / np.linalg.norm(m)), p

    def tone(self, pal, k):
        return (pal.color("main"), pal.color("light"), pal.mix("main", "accent", .45), pal.mix("light", "steel", .4), pal.mix("main", "light", .5), pal.mix("steel", "accent", .3),
                pal.mix("silver", "main", .3), pal.mix("main", "background", .2), pal.color("silver"), pal.mix("silver", "accent", .3))[k % 10]

    def view(self, p, t):
        return balls.turned(p, .30 * t + self.phase, .30 * math.sin(.17 * t + 1), .06 * t) * FLIP

    def folded(self, t):
        """The backbone of the chain on its way: helices and sheets first, then everything finds its place"""
        long, bend, twist = self.shape
        kind = self.trace[self.one, 1]
        n = len(self.one)
        end = max(7.0, self.seconds * .75)
        local = step(t, 1.5, 1.5 + .45 * (end - 1.5))
        late = step(t, 1.5 + .35 * (end - 1.5), end)
        shape = np.where(kind[1:-2] > 0, local, late)
        shake = (1 - late) * .16
        loose = np.array([pink(.8 * t, .7 * k) for k in range(n - 3)])
        angle = np.array([pink(.8 * t, .7 * k + 99) for k in range(n - 2)])
        far = np.where(np.abs(twist) > 0, math.pi, math.pi)                                     # stretched out
        turn = (twist - far + math.pi) % TAU - math.pi                                          # the shorter way round
        b = .62 + (bend - .62) * np.where(kind[1:-1] > 0, local, late) + shake * .5 * angle
        return line_of(long, b, far + turn * shape + shake * 2.2 * loose, self.axes) + self.home[n // 2] * late

    def draw(self, v, t, u):
        a, pal = step(t, 0, 1.6), v.pal
        per = balls.fine(v)
        if self.small:
            p = self.places + .035 * np.array([[pink(1.5 * t, 3.1 * k + 17 * i) for i in range(3)] for k in range(len(self.places))])      # warmth
            size = 112 / max(2.2, np.linalg.norm(self.places, axis=1).max() + .6)
            p = self.view(p * size, t)
            if per:
                c = np.array([pal.mix(ATOMS[k], "background", .08) for k in self.kind])
                q, r, tone = [p], [np.array([(.24 if k == 0 else .37) * size for k in self.kind])], [c]
                for i, j, order in self.bonds:
                    side = np.cross(p[j] - p[i], [0, 0, 1.0])
                    side = side / max(1e-6, np.linalg.norm(side)) * .20 * size
                    for s in ([0] if order == 1 else [-.7, .7] if order == 2 else [-1.1, 0, 1.1]):
                        thin = size * (.13 if order == 1 else .085)
                        line, k = balls.chain([p[i] + s * side, p[j] + s * side], thin, .3)
                        q, r, tone = q + [line], r + [np.full(len(line), thin)], tone + [np.where(k[:, None] < .5, c[i], c[j])]
                balls.lay(v, *balls.render(per, np.vstack(q), np.concatenate(r), np.vstack(tone), pal), a)
            k = int(t / 2.2) % len(p)                        # one atom after another shines
            v.spark(p[k, 0], p[k, 1], a * math.sin(math.pi * (t / 2.2 % 1)) ** 2, 1.1)
            return
        if self.style == "fold":
            p = self.folded(t)
            size = 128 / max(18.0, np.linalg.norm(p - p.mean(0), axis=1).max() + 3)
            p = self.view((p - p.mean(0)) * size, t * .6)
            if per:
                fine, k = balls.smooth(p, 9 * len(p))
                kind = self.trace[self.one, 1][np.minimum(np.round(k).astype(int), len(p) - 1)]
                tones = np.array([pal.color("steel"), pal.color("main"), pal.color("light")])
                thick = np.array([1.0, 1.5, 1.5])[kind] * max(2.2, size)
                balls.lay(v, *balls.render(per, fine, thick, tones[kind], pal), a)
            for end in (0, -1):
                v.spark(p[end, 0], p[end, 1], a, 1.2)
            return
        far = np.sort(np.linalg.norm(self.places[:, :2], axis=1))[int(.995 * len(self.places))] + 1.5
        size = 134 / far
        heart = self.chain >= 128                            # heme: iron and its ring
        if per:
            if self.style == "atoms":
                p = self.view(self.places * size, t)
                hue = np.array([self.tone(pal, self.ids.index(k % 128)) for k in self.chain])
                shade = np.array([1, 1.0, 1.08, .86, 1.1, .8, 1, 1, 1])[self.kind][:, None]      # (nitrogen a little lighter, oxygen darker)
                hue = np.clip(hue * shade, 0, 1)
                hue[heart] = pal.color("accent")
                balls.lay(v, *balls.render(per, p, np.array(WIDTH)[self.kind] * size, hue, pal), a)
            else:
                p, r, c = [], [], []
                nucleic = self.kind[self.trace[:, 0]] == 5
                for q in self.pieces:
                    fine, k = balls.smooth(self.ends[q], 7 * len(q))
                    at = q[np.minimum(np.round(k).astype(int), len(q) - 1)]
                    kind = self.trace[at, 1]
                    hue = np.array(pal.color("accent") if nucleic[q[0]] else self.tone(pal, self.ids.index(self.chain[self.trace[q[0], 0]] % 128)))
                    p.append(fine)
                    r.append(np.where(nucleic[at], 1.9, np.array([.75, 1.25, 1.05])[kind]))
                    c.append(np.clip(hue[None] * np.array([.82, 1.05, 1.15])[kind][:, None], 0, 1))
                if heart.any():
                    p, r, c = p + [self.places[heart]], r + [np.full(heart.sum(), 1.2)], c + [np.tile(pal.color("accent"), (heart.sum(), 1))]
                balls.lay(v, *balls.render(per, self.view(np.vstack(p) * size, t), np.concatenate(r) * size, np.vstack(c), pal), a)
        glow = self.places[heart & (self.kind == 6)] if heart.any() else self.places[self.trace[::max(1, len(self.trace) // 7), 0]]
        for n, q in enumerate(self.view(glow * size, t)):    # iron, or some places of the chain, shine in turn
            v.spark(q[0], q[1], a * max(0, math.sin(.9 * t + 2.4 * n)) ** 3 * (q[2] > -20), .9)


RISE, ROUND, NARROW = .34 / 1.0, TAU / 10.5, math.radians(140)        # from pair to pair in radii; the angle; between the two strands
SPEED = 2.4                          # pairs that the fork opens in a second
FRAGMENT = 14                        # pairs (in cells 100 to 2000)


class Dna(Picture):
    """The double helix: it turns, is copied at a fork, or is repaired"""
    about = ("what: turning (heredity, a plan, information that is kept), copy (the helix opens; one side is copied at once, the other in pieces that are joined: copying, growth, learning from a pattern), "
             "repair (a damaged place is found, cut out, filled in anew and sealed: maintenance, healing, correcting errors)")
    options = dict(what="turning")
    solo = 1.72
    WHATS = ["turning", "copy", "repair"]
    seconds, weather = 16.0, None

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        if not out and given.get("what", "turning") not in cls.WHATS:
            out.append(f"dna: 'what' is one of {', '.join(cls.WHATS)}")
        return out

    def make(self, r):
        self.bases = [r.below(4) for _ in range(997)]
        self.hurt = [r.below(9) - 4 for _ in range(40)]

    def base(self, pal, k, other=False):
        b = self.bases[k % 997]
        b = 3 - b if other else b                            # A with T, C with G
        return (pal.mix("silver", "background", .15), pal.mix("light", "main", .35), pal.mix("steel", "silver", .3), pal.mix("main", "silver", .35))[b]

    def build(self, axis, normal, angle, ks, strands, R):
        """axis (n, 3), normal (n, 3) in the plane; strands: [(offset of the angle, from, to in ks by a mask, color of the backbone, is it the other one, lift (n, 3) or None)]"""
        p, r, c = [], [], []
        depth = np.array([0, 0, 1.0])
        for offset, mask, color, other, lift, gap in strands:
            at = axis + R * (np.cos(angle + offset)[:, None] * normal + np.sin(angle + offset)[:, None] * depth)
            if lift is not None:
                at = at + lift
            on = np.flatnonzero(mask)
            for part in np.split(on, np.flatnonzero((np.diff(on) > 1) | np.isin(on[1:], gap)) + 1) if len(on) else []:
                if len(part) > 1:
                    q, k = balls.smooth(at[part], 10 * len(part))
                    p, r, c = p + [q], r + [np.full(len(q), .20 * R)], c + [np.tile(color, (len(q), 1))]
                else:
                    p, r, c = p + [at[part]], r + [np.full(len(part), .22 * R)], c + [np.tile(color, (len(part), 1))]
                for i in part:                               # the base reaches to the middle of the pair
                    way = np.cos(angle[i]) * normal[i] + np.sin(angle[i]) * depth
                    way2 = np.cos(angle[i] + NARROW) * normal[i] + np.sin(angle[i] + NARROW) * depth
                    middle = axis[i] + R * .5 * (way + way2) * .55 + (lift[i] if lift is not None else 0)
                    q, _ = balls.chain([at[i], middle], .105 * R, .5)
                    p, r, c = p + [q], r + [np.full(len(q), .105 * R)], c + [np.tile(self.base(self.pal, int(ks[i]), other), (len(q), 1))]
        return p, r, c

    def show(self, v, parts, a, tilt=0.0, spin=0.0, fog=None):
        per = balls.fine(v)
        if not per:
            return
        p = balls.turned(np.vstack([q for s in parts for q in s[0]]), spin, 0, tilt) * FLIP
        r, c = np.concatenate([q for s in parts for q in s[1]]), np.vstack([q for s in parts for q in s[2]])
        balls.lay(v, *balls.render(per, p, r, c, v.pal, fog=fog), a, soft=True)

    def draw(self, v, t, u):
        self.pal = v.pal
        getattr(self, "draw_" + self.what)(v, t, step(t, 0, 1.5))

    def draw_turning(self, v, t, a):
        R, n = 46.0, 34
        ks = np.arange(n)
        axis = np.stack([(ks - (n - 1) / 2) * RISE * R, 0 * ks, 0 * ks], -1).astype(float)
        normal = np.tile([0.0, 1.0, 0], (n, 1))
        every = np.ones(n, bool)
        angle = ks * ROUND + .55 * t
        pal, tilt, spin = v.pal, .62 + .08 * math.sin(.2 * t), .35 * math.sin(.13 * t)
        self.show(v, [self.build(axis, normal, angle, ks, [(0, every, pal.color("main"), False, None, []), (NARROW, every, pal.color("accent"), True, None, [])], R)], a, tilt, spin)
        for s in (0, 1):                                     # a light reads along each strand
            f = (t * .10 + .5 * s) % 1 * (n - 1)
            g = f * ROUND + .55 * t + NARROW * s
            q = balls.turned(np.array([[(f - (n - 1) / 2) * RISE * R, R * math.cos(g), R * math.sin(g)]]), spin, 0, tilt)[0] * FLIP
            v.spark(q[0], q[1], a * step(q[2], -.3 * R, .3 * R) * step(math.sin(math.pi * f / (n - 1)), 0, .2), 1.1, "light" if s else "accent")

    # ---- the fork: k counts the pairs, s = k - SPEED t is the place of a pair as the fork sees it

    def bent(self, s, side):
        """The axis of a daughter helix: it leaves the fork, up or down -> place, normal"""
        f = np.clip(-s / 17, 0, 1)
        y = side * 64 * f * f * (3 - 2 * f)
        slope = side * 64 * 6 * f * (1 - f) / 17 * (s < 0) * -1.0
        return y, slope

    def draw_copy(self, v, t, a):
        R, X, pal = 25.0, 34.0, v.pal
        dx = RISE * R * 1.12
        go = SPEED * t
        first, last = math.ceil(go - 26), math.floor(go + 20)
        ks = np.arange(first, last + 1)
        s = ks - go
        grid = np.linspace(-40, 0, 401)                      # the twist comes back behind the fork, bit by bit
        rate = ROUND * np.clip((-grid - 1) / 8, 0, 1)
        back = np.cumsum(rate[::-1])[::-1] * (grid[1] - grid[0])
        angle = np.where(s > 0, s * ROUND, -np.interp(s, grid, back)) + 1.2
        parts = []
        up = np.tile([0.0, 1.0, 0], (len(ks), 1))
        ahead = s >= 0
        axis = np.stack([X + s * dx, 0 * s, 0 * s], -1)
        old, old2, new = pal.color("main"), pal.mix("main", "light", .45), pal.color("accent")
        if ahead.any():
            parts.append(self.build(axis, up, angle, ks, [(0, ahead, old, False, None, []), (NARROW, ahead, old2, True, None, [])], R))
        tips = []
        for side in (1, -1):
            y, slope = self.bent(s, side)
            place = np.stack([X + s * dx, y, 0 * s], -1)
            along = np.stack([np.full(len(s), dx), slope, 0 * s], -1)
            along /= np.linalg.norm(along, axis=1)[:, None]
            normal = np.stack([-along[:, 1], along[:, 0], 0 * s], -1)
            behind = s < 0
            if side > 0:                                     # copied at once, close behind the fork
                made = s < -5.5
                joined = []
                tips.append((go - 5.5, side))
            else:                                            # copied backwards, in pieces, that are joined later
                part = np.floor_divide(ks, FRAGMENT)
                top = (part + 1) * FRAGMENT
                begun = go - (top + 3)                       # so many pairs has the fork gone on since the piece could begin
                made = (begun > 0) & (ks >= top - 1.9 * begun)
                joined = [i for i, k in enumerate(ks) if k % FRAGMENT == 0 and go - (k + 3) < 1.0 * FRAGMENT]
                m = math.floor((go - 3) / FRAGMENT) * FRAGMENT
                tips.append((max(m - 1.9 * (go - m - 3), m - FRAGMENT), side))
            offset = 0 if side > 0 else NARROW
            parts.append(self.build(place, normal, angle, ks, [(offset, behind, old if side > 0 else old2, side < 0, None, []), (NARROW - offset, behind & made, new, side > 0, None, joined)], R))
        tool, tool2 = pal.mix("steel", "silver", .35), pal.mix("light", "steel", .45)
        ring = np.array([[X + 1.2 * dx, 37 * math.cos(q), 37 * math.sin(q)] for q in np.arange(6) * TAU / 6 + 1.1 * t])
        parts.append(([ring], [np.full(6, 15.5)], [np.where(np.arange(6)[:, None] % 2, tool, pal.mix(tool, "background", .18))]))
        for k, side in tips:                                 # the hands that copy: open towards us
            q = k - go
            y, slope = self.bent(np.array([q]), side)
            hand = np.array([[X + q * dx + 5 * math.cos(3 * g), y[0] + 33 * math.sin(g), -33 * math.cos(g)] for g in np.linspace(-2.0, 2.0, 6)])
            parts.append(([hand], [np.full(6, 14.5)], [np.tile(tool2, (6, 1))]))
        self.show(v, parts, a, fog=None)
        for n, (k, side) in enumerate(tips):
            y, _ = self.bent(np.array([k - go]), side)
            v.spark(X + (k - go) * dx, -y[0], a * (.75 + .25 * math.sin(TAU * k)), 1.0, "accent")
        v.tick(go, X - 5.5 * dx, -self.bent(np.array([-5.5]), 1)[0][0], "marimba", a, height=self.bases[int(go) % 997] / 3, name="copy")

    def draw_repair(self, v, t, a):
        R, n, pal = 38.0, 31, v.pal
        long = 15.0
        turn, s = divmod(max(0, t - 1.0), long)
        at = 15 + self.hurt[int(turn) % 40]
        ks = np.arange(n)
        axis = np.stack([(ks - 15) * RISE * R, 0 * ks, 0 * ks], -1).astype(float)
        normal = np.tile([0.0, 1.0, 0], (n, 1))
        middle = at * ROUND + .10 * 7.0                      # the hurt place looks towards us when it is worked on
        angle = ks * ROUND + .10 * s + (math.pi / 2 - middle)
        cut, out, fill, seal = 5.2, step(s, 5.4, 7.8), 1.9 * (s - 8.0), 12.0
        hole = np.abs(ks - at) <= 4
        there = ~hole if s > cut else np.ones(n, bool)
        filled = hole & (ks < at - 4 + fill)
        every = np.ones(n, bool)
        kink = step(s, .8, 1.0) * (1 - step(s, 5.2, 5.4))
        bump = (kink * 9 * np.exp(-((ks - at) / 1.6) ** 2))[:, None] * (np.cos(angle)[:, None] * normal + np.sin(angle)[:, None] * [0, 0, 1.0])
        strands = [(NARROW, every, pal.color("main"), True, None, []), (0, there, pal.color("light"), False, bump, [])]
        if s > cut and out < 1:
            strands.append((0, hole, pal.mix("light", "background", .75 * out), False, np.tile(out * np.array([30.0, 95.0, 60.0]), (n, 1)), []))
        if filled.any():
            strands.append((0, filled, pal.mix("accent", "light", step(s, 13.0, 14.6)), False, None, []))
        parts = [self.build(axis, normal, angle, ks, strands, R)]
        # one that looks for it, and one that fills
        look = -7 + (at + 7) * step(s, 1.4, 4.2) + .5 * math.sin(5 * s) * (s < 4)
        gone = 260 * step(s, 6.0, 7.6)
        x = lambda k: (k - 15) * RISE * R
        tool, tool2 = pal.mix("steel", "silver", .35), pal.mix("steel", "accent", .35)
        for place, high, color in ((x(look), gone, tool), (x(min(at + 4, at - 4 + max(0, fill))), 260 * (1 - step(s, 7.0, 8.0)) + 260 * step(s, 12.6, 14.2), tool2)):
            hand = np.array([[place + 6 * math.cos(2 * g), high + 48 * math.sin(g), -48 * math.cos(g)] for g in np.linspace(-1.9, 1.9, 7)])
            parts.append(([hand], [np.full(7, 17.0)], [np.tile(color, (7, 1))]))
        self.show(v, parts, a, fog=None)
        g = angle[at]
        y = -(R + 6) * math.cos(g)
        v.spark(x(at), y, a * step(s, .7, .85) * (1 - step(s, 5.2, 6)) * (.6 + .4 * math.sin(9 * s)), 1.5)                                   # the wound
        for k in (at - 4.5, at + 4.5):
            v.spark(x(k), -R * math.cos(k * ROUND + .10 * s + math.pi / 2 - middle), a * step(s, 5.1, 5.2) * (1 - step(s, 5.3, 5.9)), 1.4, "light")       # the cuts
        v.spark(x(at + 4.5), -R * math.cos((at + 4.5) * ROUND + .10 * s + math.pi / 2 - middle), a * step(s, 12.0, 12.15) * (1 - step(s, 12.3, 13.4)), 2.0)    # sealed
        v.tick(turn * 9 + min(9, max(0, fill)), x(at), 0, "marimba", a, height=self.bases[(at + int(max(0, fill))) % 997] / 3, name="repair")


def test():
    import colors
    import stage
    from rng import Rng
    d = data()
    for name in names(True):                                 # to the angles and back
        m = Molecule(dict(what=name, style="fold"), Rng(1))
        p = line_of(*m.shape, m.axes)
        assert np.abs(p + m.home[len(p) // 2] - m.home).max() < .02, name
        kind = m.trace[m.one, 1]
        helix = (kind[:-3] == 1) & (kind[1:-2] == 1) & (kind[2:-1] == 1) & (kind[3:] == 1)
        if helix.sum() > 10:
            assert .5 < np.median(m.shape[2][helix]) < 1.2, (name, "left-handed")                # an alpha helix turns by 50 degrees at each place, to the right
        m.seconds = 16.0
        q = m.folded(60.0)
        assert np.abs((q - q.mean(0)) - (m.home - m.home.mean(0))).max() < .05, name
        assert np.linalg.norm(m.folded(0.0)[0] - m.folded(0.0)[-1]) > 2.2 * np.linalg.norm(m.home[0] - m.home[-1]) or name == "nucleosome", name
    for name in names(False):
        p, b = d[name + "|at"] / 100, d[name + "|bonds"]
        long = np.linalg.norm(p[b[:, 0]] - p[b[:, 1]], axis=1)
        assert .8 < long.min() and long.max() < 1.95, (name, long)
    f = Dna({}, Rng(1))
    f.pal = stage.Palette(colors.scheme("alasin"))
    ks = np.arange(12)
    axis, every = np.stack([ks * RISE, 0 * ks, 0 * ks], -1).astype(float), np.ones(12, bool)
    p = f.build(axis, np.tile([0.0, 1, 0], (12, 1)), ks * ROUND, ks, [(0, every, (1, 1, 1), False, None, [])], 1.0)[0][0]
    p = p[np.round(np.linspace(0, len(p) - 1, 12)).astype(int)]
    assert (corners(p)[2] > 0).all(), "this DNA is left-handed"
    print("molecules all right:", len(names(True)), "proteins,", len(names(False)), "small ones")


if __name__ == "__main__":
    test()
