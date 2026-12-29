"""The picture "archipelago": from a few trees beside a cottage back and up, until thousands of islands lie in the haze. A shift in perspective.

The land is a 1/f surface: what is above the water is an island, at every scale. On it stand tens of thousands of trees and hundreds of cottages, each with its place, so that
those of the beginning are still there in the end. The near trees are drawn one by one and move in the wind, the far ones are small dabs in a raster.
Lengths in m; x to the east, y to the north. The land repeats after SIDE, so that it has no end.

  python3 archipelago.py       tests
"""
import functools
import math

import cairo
import numpy as np

import balls
from pictures import Picture
from rng import Rng
from stage import pink, step

F = np.float32
SIDE, GRID = 6144.0, 1024
LENS = 300.0                                                  # units: the distance of the eye from the screen
TREES = 400                                                   # places for trees along one side
SUN = np.array([-.62, .74, .26])                              # where it is
HAZE = 4800.0                                                 # m


def surface(r, n, power, low, high):
    """A periodic surface whose amplitude falls as 1/k^power; standard deviation 1"""
    z = np.zeros((n, n), complex)
    for i in range(-high, high + 1):
        for j in range(0, high + 1):
            k = math.hypot(i, j)
            if low <= k <= high:
                a = r.uniform(0, 2 * math.pi)
                z[i % n, j] = (math.cos(a) + 1j * math.sin(a)) * k ** -power
    x = np.fft.ifft2(z).real
    return ((x - x.mean()) / x.std()).astype(F)


def wrapped(x, y, field, side):
    """The field at (x, y), between its points"""
    n = field.shape[0]
    i, j = np.asarray(y / side * n, F), np.asarray(x / side * n, F)
    i0, j0 = np.floor(i).astype(np.int32), np.floor(j).astype(np.int32)
    f, g = (i - i0).astype(F), (j - j0).astype(F)
    i1, j1, i0, j0 = (i0 + 1) % n, (j0 + 1) % n, i0 % n, j0 % n
    return (field[i0, j0] * (1 - g) + field[i0, j1] * g) * (1 - f) + (field[i1, j0] * (1 - g) + field[i1, j1] * g) * f


@functools.lru_cache(2)
def world(seed):
    from scipy.ndimage import gaussian_filter
    r = Rng(seed)
    land = surface(r, GRID, 1.52, 4, 190) - .46
    wood = surface(r, 512, 1.3, 4, 90)
    fine = surface(r, 512, 1.15, 2, 120)
    levels = [land] + [gaussian_filter(land, s, mode="wrap") for s in (1.5, 4, 10)]
    n = TREES
    j = np.array([r.uniform(0, 1) for _ in range(3 * n * n)], F).reshape(3, n, n)
    y, x = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    x, y = ((x + j[0]) * SIDE / n).ravel(), ((y + j[1]) * SIDE / n).ravel()
    h, q = wrapped(x, y, land, SIDE), wrapped(x, y, wood, SIDE)
    on = (h > .07) & (q > -.75 + .5 * (j[2].ravel() - .5))
    trees = np.stack([x[on], y[on], 7 + 9 * j[2].ravel()[on]], 1)          # place and height
    kind = (j[0].ravel()[on] * 997 % 1 < .24).astype(int)                # 1: a birch
    huts = []
    while len(huts) < 620:                                               # cottages stand near the water
        a, b = r.uniform(0, SIDE), r.uniform(0, SIDE)
        z = float(wrapped(np.array([a]), np.array([b]), land, SIDE)[0])
        if .05 < z < .16 and all((a - p) ** 2 + (b - q) ** 2 > 45 ** 2 for p, q, *_ in huts):
            huts.append((a, b, r.uniform(-.6, .6), r.below(5)))
    huts = np.array(huts)
    # the place where it begins: a cottage with trees around it, and water behind it
    best, start = -1e9, None
    ahead = np.linspace(45, 260, 24)
    for a, b, *_ in huts:
        side = np.concatenate([wrapped(a + s * ahead, b + ahead, land, SIDE) for s in (-.35, 0, .35)])
        near = wrapped(a + np.linspace(-25, 25, 9), np.full(9, b - 22), land, SIDE)
        d = np.hypot(trees[:, 0] - a, trees[:, 1] - b)
        score = 2.0 * (side < -.03).mean() + 1.5 * (near > .02).mean() + .10 * min(9, ((d < 45) & (d > 8)).sum())
        if score > best:
            best, start = score, (a, b)
    d = np.hypot(trees[:, 0] - start[0], trees[:, 1] - start[1])
    front = (np.abs(trees[:, 0] - start[0]) < 7) & (trees[:, 1] < start[1] + 5) & (trees[:, 1] > start[1] - 60)
    keep = (d > 7) & ~front                                               # nothing stands in the cottage or before it
    trees, kind = trees[keep], kind[keep]
    some = []                                                            # and three trees that are surely there
    for dx, dy, high, k in ((-11, 3, 15, 0), (10.5, -2, 13, 1), (15, 7, 16, 0)):
        if wrapped(np.array([start[0] + dx]), np.array([start[1] + dy]), land, SIDE)[0] > .03:
            some.append((start[0] + dx, start[1] + dy, high, k))
    some = np.array(some, float).reshape(-1, 4)
    trees, kind = np.concatenate([trees, some[:, :3]]), np.concatenate([kind, some[:, 3].astype(int)])
    boats = []
    while len(boats) < 34:
        a, b = (start[0] + r.uniform(-70, 70), start[1] + r.uniform(90, 240)) if not boats else (r.uniform(0, SIDE), r.uniform(0, SIDE))
        s = np.linspace(-20, 45, 14)
        if wrapped(a + s, b + 0 * s, levels[1], SIDE).max() < -.05 or len(boats) == 0 and r.uniform() < .002:
            boats.append((a, b, r.uniform(.8, 1.25), r.uniform(0, 1)))
    return dict(levels=levels, wood=wood, fine=fine, trees=trees.astype(F), kind=kind, huts=huts, start=np.array(start), boats=np.array(boats))


class Archipelago(Picture):
    """Back and up from a cottage between a few trees, over the bay with its sailing boat, until a whole archipelago with thousands of islands and tens of thousands of trees lies in the haze"""
    about = "a shift in perspective, the large picture, how one small place belongs to something vast; also nature, the north, summer, calm, a journey, looking back on a life. Good with place solo, few words, and a [beat]"
    options = dict()
    fills, seconds = True, 18.0

    def make(self, r):
        self.world = world(r.below(6))
        self.chance = [r.uniform(0, 1) for _ in range(200)]

    def eye(self, t):
        """-> place, forward, right, up"""
        f = max(0.0, min(1.0, t / self.seconds))
        go = step(f, .10, .93)
        far = 27 * (2700 / 27) ** go + .5 * t                            # equal times, equal ratios: so a zoom looks even
        pitch = math.radians(7.0 + 11.5 * step(go, .05, .75))
        turn = math.radians(-9 + 34 * go + .15 * t)
        fwd = np.array([math.sin(turn) * math.cos(pitch), math.cos(turn) * math.cos(pitch), -math.sin(pitch)])
        right = np.array([math.cos(turn), -math.sin(turn), 0.0])
        up = np.cross(right, fwd)
        goal = np.array([*self.world["start"], 6.5 * (1 - go)])
        return goal - far * fwd + np.array([0, 0, .9 * (1 - go)]), fwd, right, up

    def place(self, p, eye, z=0.0):
        """Points of the land on the screen -> x, y, distance along the view. The nearest repetition is taken"""
        o, fwd, right, up = eye
        flat = fwd[:2] / math.hypot(*fwd[:2])
        c = o[:2] + flat * (.42 * SIDE * step(o[2], 60, 500) + 10)
        d = (np.asarray(p, float)[:, :2] - c + SIDE / 2) % SIDE - SIDE / 2 + c - o[:2]
        h = np.zeros(len(d)) + z - o[2]
        deep = d @ fwd[:2] + h * fwd[2]
        safe = np.maximum(deep, .5)
        return LENS * (d @ right[:2]) / safe, -LENS * (d @ up[:2] + h * up[2]) / safe, deep

    def air(self, pal):
        warm = np.array(pal.mix((.98, .84, .70), "accent", .14))
        cool = np.array(pal.mix((.47, .64, .83), "main", .16))
        return warm, cool

    def raster(self, v, t, eye, per):
        w, h = round(2 * v.room[0] * per), round(2 * v.room[1] * per)
        o, fwd, right, up = eye
        x = ((np.arange(w) + .5) / w * 2 - 1).astype(F) * v.room[0] / LENS
        y = -((np.arange(h) + .5) / h * 2 - 1).astype(F) * v.room[1] / LENS
        x, y = np.meshgrid(x, y)
        dx, dy, dz = (F(fwd[k]) + x * F(right[k]) + y * F(up[k]) for k in range(3))
        n = np.sqrt(dx * dx + dy * dy + dz * dz)
        dx, dy, dz = dx / n, dy / n, dz / n
        warm, cool = self.air(v.pal)
        sun = SUN / np.linalg.norm(SUN)
        near = np.clip(dx * sun[0] + dy * sun[1] + dz * sun[2], 0, 1)
        high = np.clip(dz, 0, 1)
        sky = warm * (1.02 * np.exp(-high * 5.5))[..., None] + cool * (1 - np.exp(-high * 5.5))[..., None]
        sky = sky + warm * (.24 * near ** 8 + .30 * near ** 90)[..., None]
        s = o[2] / np.maximum(-dz, 1e-4)
        s = np.where(dz < -1e-4, np.minimum(s, 60000), 60000).astype(F)
        gx, gy = o[0] + dx * s, o[1] + dy * s
        foot = s * s / (o[2] * LENS * per) * .5 + s / (LENS * per)       # how much land is in one pixel
        W = self.world
        level = np.clip(np.log2(np.maximum(foot, 1) / 9), 0, 2.999)
        land = np.zeros_like(s)
        k = level.astype(int)
        for i in range(3):
            on = k == i
            if on.any():
                g = (level[on] - i).astype(F)
                land[on] = wrapped(gx[on], gy[on], W["levels"][i], SIDE) * (1 - g) + wrapped(gx[on], gy[on], W["levels"][i + 1], SIDE) * g
        close = np.exp(-foot / 1.2)
        detail = wrapped(gx, gy, W["fine"], 260.0) * close
        middle = wrapped(gx, gy, W["fine"], 1500.0) * np.exp(-foot / 9)
        land = land + .012 * detail * np.exp(-(land / .15) ** 2)
        wood = wrapped(gx, gy, W["wood"], SIDE)
        # water
        gust = wrapped(gx - 5.0 * t, gy - 1.5 * t, W["fine"], 1900.0)
        a, b = wrapped(gx - 1.6 * t, gy + .5 * t, W["fine"], 97.0), wrapped(gx + .7 * t, gy - 1.3 * t, W["fine"], 61.0)
        rough = np.exp(-foot / 2.5) * (.55 + .25 * np.clip(gust, -1, 1.5))
        wave = (a + b) * rough
        flat = np.clip(-dz, 0, 1)
        mirror = (.06 + .94 * (1 - flat) ** 4) * .85
        deep = np.array([.045, .20, .28]) * .8 + np.array(v.pal.color("main")) * .10
        shoal = np.exp(np.minimum(land, 0) / .10)
        body = deep + (np.array([.20, .47, .44]) - deep) * (shoal * .75)[..., None]
        up_ = np.clip(.10 + flat * .9 + .10 * wave, .02, 1)
        seen = warm * np.exp(-up_ * 4.5)[..., None] + cool * (1 - np.exp(-up_ * 4.5))[..., None]
        water = body * (1 - mirror)[..., None] + seen * mirror[..., None]
        water = water * (1 + .10 * wave + .05 * np.clip(gust, -1.5, 1.5) * np.exp(-foot / 60))[..., None]
        way = np.hypot(sun[0], sun[1])
        toward = np.clip((dx * sun[0] + dy * sun[1]) / way / np.maximum(np.sqrt(dx * dx + dy * dy), 1e-3), 0, 1)
        glitter = toward ** 60 * np.clip(.35 + .5 * wave + .25 * gust, 0, 2) * np.exp(-((flat - .20) / .22) ** 2)
        water = water + warm * (.55 * glitter)[..., None]
        # land
        blade = wrapped(gx, gy, W["fine"], 23.0) * np.exp(-foot / .12)
        rock = np.array([.62, .52, .47]) * (1 + .13 * detail + .05 * middle)[..., None]
        grass = (np.array([.47, .52, .22]) + np.array([.10, .03, .0]) * np.clip(middle, -1, 1)[..., None]) * (1 + .15 * detail + .16 * blade)[..., None]
        moss = np.array([.17, .27, .14]) * (1 + .16 * detail + .12 * middle + .14 * blade)[..., None]
        ground = rock + (grass - rock) * step_(land, .035, .075)[..., None]
        ground = ground + (moss - ground) * (step_(land, .07, .11) * step_(wood, -.95, -.55))[..., None]
        ground = ground * (.86 + .22 * near[..., None]) * (.94 + .12 * warm)
        wet = step_(land, -.004, .004)
        c = water * (1 - wet)[..., None] + ground * wet[..., None]
        surf = np.exp(-((land - .0) / .006) ** 2) * (.5 + .5 * np.sin(1.3 * t + 9 * detail)) * np.exp(-foot / 3)
        c = c + (.32 * surf)[..., None]
        shade = wrapped(gx - 9 * t, gy - 3 * t, W["fine"], 5200.0)            # the shadows of clouds
        c = c * (1 - .20 * step_(shade, .35, 1.2) * step(o[2], 40, 200))[..., None]
        # the small trees
        self.dabs(c, t, eye, per, v)
        air = self.hazy(s, near)
        glow = warm * (1.02 + .24 * near ** 8 + .30 * near ** 90)[..., None]      # (what the sky has at the horizon)
        c = c * (1 - air)[..., None] + glow * air[..., None]
        on = step_(-dz, .0, .004)[..., None]
        c = sky * (1 - on) + c * on
        edge = (np.abs(x * LENS / v.room[0]) ** 4 + np.abs(y * LENS / v.room[1]) ** 4) ** .25
        return np.clip(c, 0, 1).astype(F), np.clip((1 - edge) / .14, 0, 1).astype(F) if v.room[0] <= 185 else np.ones_like(s)

    def hazy(self, s, near=0.0):
        return 1 - np.exp(-(np.asarray(s) / HAZE) ** 1.15 * (1 + .5 * near))

    def tones(self, t):
        W = self.world
        k = np.arange(len(W["kind"]))
        q = (k * 7919 % 101 / 101)[:, None]
        spruce = np.array([.10, .22, .13]) + np.array([.07, .09, .02]) * q
        birch = np.array([.42, .50, .16]) + np.array([.30, .02, -.04]) * q ** 3
        return np.where(W["kind"][:, None] == 1, birch, spruce)

    LARGE = 5.5                                                          # units: smaller trees are dabs

    def dabs(self, c, t, eye, per, v):
        W = self.world
        h, w = c.shape[:2]
        x, y, deep = self.place(W["trees"], eye)
        size = LENS * W["trees"][:, 2] / np.maximum(deep, 1)
        on = np.flatnonzero((deep > 5) & (size < self.LARGE) & (np.abs(x) < v.room[0] + 3) & (np.abs(y) < v.room[1] + 6))
        on = on[np.argsort(-deep[on], kind="stable")]
        px, py, s = (x[on] + v.room[0]) * per, (y[on] + v.room[1]) * per, size[on] * per
        tone, birch = self.tones(t)[on], W["kind"][on] == 1
        for i in range(int(math.ceil(s.max())) if len(s) else 0):              # rows, from the foot up
            f = np.clip((i + .5) / np.maximum(s, 1), 0, 1)
            half = np.where(birch, .24 * s * np.sin(math.pi * np.clip(f * .85 + .12, 0, 1)), .24 * s * (1 - f)) + .35
            most = int(math.ceil(half.max())) if len(half) else 0
            for j in range(-most, most + 1):
                a = np.clip(half + .5 - abs(j), 0, 1) * np.clip(s - i, 0, 1)
                q = a > .02
                cx, cy = (px[q] + j).astype(int), (py[q] - i).astype(int)
                ok = (cx >= 0) & (cx < w) & (cy >= 0) & (cy < h)
                cx, cy, b = cx[ok], cy[ok], a[q][ok][:, None]
                light = (.80 + .45 * f[q][ok] - .10 * np.sign(j))[:, None]
                c[cy, cx] = c[cy, cx] * (1 - b) + tone[q][ok] * light * b

    def draw(self, v, t, u):
        a = step(t, 0, 1.2)
        t = max(0.0, t)
        eye = self.eye(t)
        per = balls.fine(v, 1.5)
        if per:
            light, cover = self.raster(v, t, eye, per)
            balls.lay(v, light, cover, a, room=v.room)
        W = self.world
        warm, cool = self.air(v.pal)
        near = v.room[0] if per else 185.0
        things = []
        x, y, deep = self.place(W["trees"], eye)
        size = LENS * W["trees"][:, 2] / np.maximum(deep, 1)
        for i in np.flatnonzero((deep > 5) & (size >= (self.LARGE if per else 30)) & (np.abs(x) < near + size * .3) & (y > -190) & (y - size < v.room[1])):
            things.append((deep[i], "tree", i, x[i], y[i], size[i]))
        hx, hy, hd = self.place(W["huts"], eye)
        for i in np.flatnonzero((hd > 5) & (np.abs(hx) < near) & (np.abs(hy) < v.room[1])):
            z = LENS / hd[i]
            if z > .10:
                things.append((hd[i], "hut", i, hx[i], hy[i], z))
        boats = W["boats"].copy()
        boats[:, 0] += 1.6 * boats[:, 2] * (t - .3 * self.seconds)
        bx, by, bd = self.place(boats, eye)
        for i in np.flatnonzero((bd > 20) & (np.abs(bx) < near) & (np.abs(by) < v.room[1])):
            z = LENS / bd[i]
            if z > .08:
                things.append((bd[i], "boat", i, bx[i], by[i], z))
        tones = self.tones(t)
        fade = lambda x, y: a * (1 if v.room[0] > 185 else min(1.0, max(0.0, (1 - ((x / 185) ** 4 + (y / 150) ** 4) ** .25) / .14)))
        for d, kind, i, x, y, z in sorted(things, key=lambda q: -q[0]):
            air = float(self.hazy(d))
            mixed = lambda c, light=1.0: tuple(min(1.0, q * light * (1 - air) + p * air) for q, p in zip(c, warm))
            getattr(self, kind)(v, i, x, y, z, t, mixed, fade(x, y), tones)

    def tree(self, v, i, x, y, s, t, mixed, a, tones):
        """s: its height on the screen"""
        h = s / 100
        wind = .030 * pink(.8 * t - .015 * x, .37 * (i % 17)) + .022 * math.sin(1.1 * t - .02 * x)
        lean = lambda q, up: (x + h * q + s * wind * (up / 100) ** 2 * 2.0, y - h * up)
        tone, some = tones[i], lambda k: self.chance[(i * 7 + k) % 200]
        if self.world["kind"][i]:                                        # a birch
            v.path([lean(0, 0), lean(0, 30), lean(1, 62)], max(.4, 3.2 * h), mixed((.88, .86, .80)), a, cap=True)
            if s > 60:
                for k in range(7):
                    v.path([lean(-1.4, 6 + 7 * k), lean(.6, 6.6 + 7 * k)], .9 * h, mixed((.18, .16, .15)), a)
            n = 4 if s < 25 else 9 if s < 60 else 60
            for k in range(n):
                b, r = 2.4 * k, math.sqrt((k + .5) / n)
                q = lean(17 * r * math.cos(b) + 2 * math.sin(2.2 * t + k) * (s > 60), 66 + 27 * r * math.sin(b))
                v.dot(*q, h * (13 if n < 10 else 6.0 + 2 * some(k)), mixed(tone, .72 + .5 * some(k) + .22 * math.sin(b)), a)
            return
        v.path([lean(0, 0), lean(0, 18)], max(.4, 3.6 * h), mixed((.33, .23, .17)), a)
        n = 3 if s < 25 else 6 if s < 60 else 12
        for k in range(n):                                               # a spruce, from below
            f, g = k / n, (k + 1.9) / n
            low, top, wide = 9 + 86 * f, min(100, 9 + 86 * g), 21 * (1 - f) ** .85 + 2
            left, right = [], []
            m = 2 if s < 60 else 6
            for j in range(m + 1):
                q = j / m
                left.append(lean(-wide * (1 - q), low + 3.5 * math.sin(math.pi * q) + (1.6 * (j % 2) if m > 2 else 0)))
                right.append(lean(wide * q, low + 3.5 * math.sin(math.pi * q) + (1.6 * (j % 2) if m > 2 else 0)))
            v.path(left + right + [lean(0, top)], 0, mixed(tone), 1, closed=True, fill=mixed(tone, .78 + .5 * f + .12 * some(k)), fill_a=a)
            if s > 25:                                                   # the side of the sun
                v.path([lean(-wide, low), lean(-wide * .25, low + 3), lean(0, top)], 0, mixed(tone), 1, closed=True, fill=mixed((.44, .47, .20)), fill_a=.35 * a)

    WALLS = ((.62, .16, .12), (.62, .16, .12), (.66, .20, .13), (.86, .72, .42), (.90, .88, .82))

    def hut(self, v, i, x, y, z, t, mixed, a, tones):
        """z: units for a metre"""
        _, _, w, k = self.world["huts"][i]
        wall = mixed(self.WALLS[int(k)])
        deep, long = 4.2 * z * (.5 + .4 * abs(w)), 7.0 * z                # the gable to the left, the long side to the right
        g, l = deep, long
        x0 = x - (g + l) / 2
        roof, white = mixed((.27, .25, .27)), mixed((.93, .91, .86))
        v.path([(x0, y), (x0, y - 2.8 * z), (x0 + g / 2, y - 5.0 * z), (x0 + g, y - 2.8 * z), (x0 + g, y)], 0, wall, 1, closed=True, fill=mixed(self.WALLS[int(k)], .74), fill_a=a)
        v.path([(x0 + g, y), (x0 + g, y - 2.8 * z), (x0 + g + l, y - 2.8 * z), (x0 + g + l, y)], 0, wall, 1, closed=True, fill=wall, fill_a=a)
        v.path([(x0 + g * 1.06, y - 2.5 * z), (x0 + g / 2, y - 5.1 * z), (x0 + g / 2 + l, y - 5.1 * z), (x0 + g + l + .3 * z, y - 2.5 * z)], 0, roof, 1, closed=True, fill=roof, fill_a=a)
        if z < 1:
            return
        for q in (x0, x0 + g, x0 + g + l):
            v.path([(q, y), (q, y - 2.6 * z)], .22 * z, white, a)
        v.path([(x0 - .2 * z, y - 2.6 * z), (x0 + g / 2, y - 5.1 * z), (x0 + g * 1.06, y - 2.5 * z)], .22 * z, white, a)
        v.path([(x0 + g / 2 + l * .55, y - 4.6 * z), (x0 + g / 2 + l * .55, y - 6.0 * z)], .8 * z, mixed((.50, .27, .21)), a)
        for q in (.18, .74):
            v.rects([(x0 + g + l * q - .65 * z, y - 2.15 * z, 1.3 * z, 1.2 * z)], white, a)
            v.rects([(x0 + g + l * q - .5 * z, y - 2.0 * z, 1.0 * z, .9 * z)], mixed((1.0, .82, .45)), a)
            v.glow(x0 + g + l * q, y - 1.5 * z, 2.2 * z, .5 * a)
        v.rects([(x0 + g + l * .46 - .5 * z, y - 2.1 * z, 1.0 * z, 2.1 * z)], white, a)
        if z > 3:
            for k in range(16):                                          # smoke
                f = (t * .09 + k / 16) % 1
                v.dot(x0 + g / 2 + l * .55 + z * (9 * f ** 1.4 + 1.2 * f * pink(.7 * t, k)), y - z * (6.2 + 5 * f), z * (.35 + 1.5 * f), (.93, .91, .90), .16 * a * (1 - f))

    def boat(self, v, i, x, y, z, t, mixed, a, tones):
        heel = .10 + .05 * pink(.5 * t, i)
        y = y + .10 * z * math.sin(1.4 * t + i)
        to = lambda q: [(x + z * (p + heel * h), y - z * h) for p, h in q]
        white = mixed((.97, .95, .90))
        for s in (0, 1):                                                 # its wake
            v.path([(x - 4 * z, y), (x - 26 * z, y + (1.6 - 2.2 * s) * z)], max(.25, .25 * z), (1, 1, 1), .30 * a)
        v.path([(x - 3.5 * z, y + .4 * z), (x + 3 * z, y + .4 * z), (x - .5 * z, y + 5.5 * z)], 0, white, 1, closed=True, fill=white, fill_a=.20 * a)
        v.path(to([(-4.2, .9), (4.8, 1.2), (3.2, -.1), (-3.6, -.1)]), 0, white, 1, closed=True, fill=mixed((.55, .22, .13)) if i else white, fill_a=a)
        v.path(to([(.5, 1), (.5, 12.2)]), max(.2, .16 * z), mixed((.5, .4, .3)), a)
        v.path(to([(.3, 1.8), (.3, 12), (-1.6, 7), (-4.0, 1.9)]), 0, white, 1, closed=True, fill=white, fill_a=a)
        v.path(to([(.8, 1.7), (.7, 10.6), (2.8, 5.4), (4.6, 1.5)]), 0, white, 1, closed=True, fill=mixed((.97, .95, .90), .88), fill_a=a)
        if i == 0:
            v.spark(x + z, y - 13 * z, .55 * a, .8)


def step_(x, a, b):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def test():
    q = Archipelago({}, Rng(5))
    W = q.world
    land = W["levels"][0]
    assert .2 < (land > 0).mean() < .45 and len(W["trees"]) > 20000 and len(W["huts"]) > 500, ((land > 0).mean(), len(W["trees"]))
    assert (wrapped(W["trees"][:-3, 0], W["trees"][:-3, 1], land, SIDE) > .06).all(), "trees in the water"
    from scipy.ndimage import label
    isles = label(land > 0)[1]
    assert isles > 300, isles
    a = np.array([[q.place(W["start"][None], q.eye(t))[k][0] for k in range(3)] for t in np.linspace(0, 18, 60)])
    assert np.abs(a[:, 0]).max() < 12 and np.abs(a[:, 1]).max() < 90        # the first cottage stays where one looks
    assert np.all(np.diff(a[:, 2]) > 0) and a[-1, 2] / a[0, 2] > 80
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 96, 78)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        for z in (.05, .26):
            v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 48, 39, 0, 0, z, 1)
            for t in np.linspace(-1, 22, 6):
                q.draw(v, float(t), .5)
    print(f"archipelago all right: {isles} islands, {len(W['trees'])} trees, {len(W['huts'])} cottages")


if __name__ == "__main__":
    test()
