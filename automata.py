"""Life on a grid: cellular automata whose patterns are clouds of points that flow along with them.

Each rule gives a film of weights (moments, rows, columns). The points settle where it is bright, and from one moment to the next they move
only a little (weighted Voronoi, each time from the last places), so that a front or a spiral carries them. But the light comes first: a point with too
little of it goes at once to where there is more, and a long way is a jump, not a flow. So a point is no mark that can be followed.
decompress    a small relative of Keimli (Jyrki Alakuijala): neighbours trade bits, a majority smooths each bit plane, and every cell is unpacked
              against a dictionary, here the words that the narrator speaks
neural        a neural automaton trained to grow a symbol from noise (train_neural.py makes them; neural/NAME.npz);
              while there is none, corals grow in its place
python3 automata.py      checks each
"""
import functools
import glob
import math
import os
import zipfile

import numpy as np
from scipy.ndimage import convolve, uniform_filter, zoom
from scipy.spatial import cKDTree

from forms import FORMS, GROUPS, Form, many, solid

FINER = 3                               # as many times finer are the cells of a trained automaton for the points that show it
SIZE, EVERY, MOMENTS = 64, .25, 120     # cells, s, moments: 30 s; then it stands still
WORDS = ["we begin with very little and copy what we find until something begins to copy itself"]     # film.py puts the narration here; one film at a time
HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = 1                             # of neural/*.npz: how grown() perceives and acts, and what train_neural.py trained for; another rule, another number


def around(x):
    return sum(np.roll(x, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j)


def life(r):
    born, stay = [((3,), (2, 3)), ((3, 6), (2, 3)), ((3, 6, 7, 8), (3, 4, 6, 7, 8)), ((3,), (1, 2, 3, 4, 5)), ((3,), (2, 3, 4))][r.below(5)]        # Conway, HighLife, Day and Night, Maze, slow growth
    x = (many(r, SIZE, SIZE) < .30).astype(int)
    if r.below(2):
        x = np.maximum(x[:, ::-1], x)
    for _ in range(MOMENTS):
        yield x
        k = around(x)
        x = np.where(x, np.isin(k, stay), np.isin(k, born)).astype(int)


def rule_lines(r):
    """An elementary automaton: each row is the next moment, the picture is its history"""
    rule, wide = [30, 90, 110, 150, 105, 45, 73, 22, 126, 60][r.below(10)], SIZE * 2
    row = np.zeros(wide, int)
    row[wide // 2] = 1
    if r.below(3) == 0:
        row = (many(r, wide) < .5).astype(int)
    out = np.zeros((SIZE, wide))
    for k in range(MOMENTS):
        if k < SIZE:
            out[k] = row
            row = (rule >> (np.roll(row, 1) * 4 + row * 2 + np.roll(row, -1))) & 1
        yield out[:, SIZE // 2:SIZE // 2 + SIZE] + 1e-4


def spirals(r):
    """A cyclic automaton: each state is eaten by the next; out of noise come spirals"""
    n, need = 8 + r.below(6), 1
    x = np.floor(many(r, SIZE, SIZE) * n).astype(int)
    for k in range(MOMENTS):
        yield np.where(x == 0, 1.0, np.where(x == 1, .4, 0)) + 1e-4
        for _ in range(3 if k < 40 else 1):
            x = np.where(sum((np.roll(x, s, a) == (x + 1) % n) for s in (-1, 1) for a in (0, 1)) >= need, (x + 1) % n, x)


def sides(r):
    """Neighbours agree with each other (Ising, cooled): from disorder to domains"""
    x = np.where(many(r, SIZE, SIZE) < .5, 1, -1)
    odd = np.add.outer(np.arange(SIZE), np.arange(SIZE)) % 2
    for k in range(MOMENTS):
        yield (x > 0) * (1 + .4 * (around(x) < 5)) + 1e-4
        hot = 2.6 - 1.4 * min(1, k / 60)
        for side in (0, 1):
            e = x * (np.roll(x, 1, 0) + np.roll(x, -1, 0) + np.roll(x, 1, 1) + np.roll(x, -1, 1))
            x = np.where((odd == side) & (many(r, SIZE, SIZE) < np.exp(-2 * e / hot)), -x, x)


def forest(r):
    """Fire takes the forest, and from the ashes it grows again (Drossel and Schwabl)"""
    x = (many(r, SIZE, SIZE) < .35).astype(int)
    grow = r.uniform(.03, .06)
    for k in range(MOMENTS):
        yield np.where(x == 2, 2.2, x * .55) + 1e-4
        fire = around((x == 2).astype(int)) > 0
        strike = many(r, SIZE, SIZE) < (.0008 if k > 5 else 0)
        x = np.where(x == 2, 0, np.where(x == 1, np.where(fire | strike, 2, 1), (many(r, SIZE, SIZE) < grow).astype(int)))


def corals(r):
    """Two substances that feed and eat (Gray and Scott): spots that divide, worms, corals"""
    f, k = [(.0367, .0649), (.0545, .062), (.03, .062), (.025, .06), (.039, .058), (.018, .051)][r.below(6)]
    a, b = np.ones((SIZE, SIZE)), np.zeros((SIZE, SIZE))
    for _ in range(3 + r.below(9)):
        i, j = 6 + r.below(SIZE - 12), 6 + r.below(SIZE - 12)
        b[i - 3:i + 3, j - 3:j + 3] = .5
        a[i - 3:i + 3, j - 3:j + 3] = .5
    a -= .02 * many(r, SIZE, SIZE)
    near = np.array([[.05, .2, .05], [.2, -1, .2], [.05, .2, .05]])
    for _ in range(MOMENTS):
        yield np.clip(b * 3 - .25, 0, 1) + 1e-4
        for _ in range(45):
            q = a * b * b
            a, b = a + convolve(a, near, mode="wrap") * .8 - q + f * (1 - a), b + convolve(b, near, mode="wrap") * .4 + q - (f + k) * b


def convolved(r):
    """An untrained neural automaton: a small convolution and an activation, again and again; noise becomes cells and worms"""
    k, how = np.array([[.68, -.9, .68], [-.9, -.66, -.9], [.68, -.9, .68]]), lambda x: 1 - np.exp2(-.6 * x * x)
    r.below(2)                                               # (there was a second rule, but it went dark within 10 s; the draw stays, for the films that had this one)
    x = many(r, SIZE, SIZE)
    for _ in range(MOMENTS):
        yield np.clip(uniform_filter(x, 1), 0, 1) ** 1.6 + 1e-4
        for _ in range(2):
            x = np.clip(how(convolve(x, k, mode="wrap")), 0, 1)


def smooth_life(r):
    """Life with soft rules (Lenia, Chan): a ring around each place decides whether it grows"""
    q = 9
    i, j = np.mgrid[-q:q + 1, -q:q + 1]
    d = np.hypot(i, j) / q
    ring = np.where((d > 0) & (d < 1), np.exp(4 - 1 / np.maximum(1e-9, d * (1 - d))), 0)
    ring = np.fft.fft2(np.fft.ifftshift(np.pad(ring / ring.sum(), ((SIZE // 2 - q, SIZE // 2 - q - 1),) * 2)))
    m, s = r.uniform(.14, .17), r.uniform(.016, .023)
    x = np.zeros((SIZE, SIZE))
    for _ in range(7):
        i, j = r.below(SIZE), r.below(SIZE)
        x[np.ix_(np.arange(i, i + 16) % SIZE, np.arange(j, j + 16) % SIZE)] = many(r, 16, 16)
    for _ in range(MOMENTS):
        yield x ** 1.3 + 1e-4
        for _ in range(2):
            u = np.fft.ifft2(np.fft.fft2(x) * ring).real
            x = np.clip(x + .1 * (2 * np.exp(-((u - m) / s) ** 2 / 2) - 1), 0, 1)
        if x.sum() < 20:                                     # it has died out: life is sown again
            x = np.maximum(x, many(r, SIZE, SIZE) * (zoom(many(r, 8, 8), SIZE / 8, order=1) > .6))


def decompress(r):
    """Keimli in small: trade bits (more to the right), smooth them (more below), unpack each cell against the narration"""
    text = np.frombuffer(" ".join(WORDS).encode()[:4000], np.uint8)
    text = np.tile(text, -(-400 // len(text)))
    x = np.floor(many(r, SIZE, SIZE, 7) * 256).astype(np.uint8)
    x = np.concatenate([x, x[..., ::-1], x[..., :2]], 2)
    trade = np.linspace(.02, .5, SIZE)[None, :, None]
    calm = np.linspace(.05, .8, SIZE)[:, None]
    last, pool = None, many(r, 1 << 17).astype(np.float32)

    def chance(*shape):              # numbers from a pool, each time from another place and in other steps: millions are needed
        n = math.prod(shape)
        return pool[(r.below(1 << 17) + (2 * r.below(9000) + 1) * np.arange(n)) & ((1 << 17) - 1)].reshape(shape)
    for k in range(MOMENTS):
        light = np.unpackbits(x[..., :4], axis=2).mean(2)
        some = .55 * (x[..., 3] % 7 / 6) + .45 * light
        last = some if last is None else .5 * last + .5 * some
        a, b = np.quantile(uniform_filter(last, 3), (.55, .97))
        yield np.clip((uniform_filter(last, 3) - a) / (b - a + 1e-6), 0, 1.2) ** 1.6 + 1e-3
        for axis in (0, 1):
            s = 1 if r.below(2) else -1
            mask = np.packbits(chance(SIZE, SIZE, 16, 8) < trade[..., None], axis=3)[..., 0]
            x = (x & ~mask) | (np.roll(x, s, axis) & mask)
        bits = np.unpackbits(x, axis=2).astype(int)
        vote = bits + sum(np.roll(bits, s, a) for s in (-1, 1) for a in (0, 1))
        x = np.where((chance(SIZE, SIZE) < calm)[..., None], np.packbits(vote > 2, axis=2), x)
        at, new = x[..., 0].astype(int) * len(text) // 256, []       # a header chooses a window, five commands copy from it
        for c in range(1, 6):
            d = at + x[..., c] % 64
            new += [text[(d + e) % len(text)] for e in range(3)]
        x = np.stack([text[at], *new], 2)


def network(name):
    """neural/NAME.npz, if it is one that grown() can run"""
    path = os.path.join(HERE, "neural", name + ".npz")
    try:
        with np.load(path) as f:
            w = {k: f[k] for k in f.files}
        hidden, c = w["b"].shape
        if int(w.get("version", 1)) != VERSION:
            raise ValueError(f"version {int(w['version'])}, not {VERSION}")
        if c < 4 or w["a"].shape != (4 * c, hidden) or w["a0"].shape != (hidden,) or w["size"] < 8:
            raise ValueError("the sizes of its layers do not fit together")
        if not all(np.isfinite(w[k]).all() for k in ("a", "a0", "b", "noise")):
            raise ValueError("not all of its numbers are finite")
    except (ValueError, KeyError, OSError, EOFError, zipfile.BadZipFile) as e:
        raise RuntimeError(f"{path} cannot be used ({e}): train it again with train_neural.py {name}, or remove it") from e
    return w


def grown(name, r):
    """The trained automaton of a symbol, run here in NumPy: it perceives its neighbours, two layers decide, a random half of the cells acts"""
    w = network(name)
    size, c = int(w["size"]), w["b"].shape[1]
    x = np.zeros((c, size, size), np.float32)
    x[:] = (many(r, c, size, size) - .5) * float(w["noise"])
    x[3:, size // 2, size // 2] = 1                          # one seed in the noise: it is the middle of what will grow
    dx = np.outer([1, 2, 1], [-1, 0, 1]) / 8
    kinds = [None, dx, dx.T, np.array([[1, 2, 1], [2, -12, 2], [1, 2, 1]]) / 16]
    for _ in range(MOMENTS):
        yield np.clip(x[0], 0, 1) + 1e-4
        for _ in range(2):
            seen = np.concatenate([x if k is None else convolve(x, k[None], mode="constant") for k in kinds]).reshape(4 * c, -1).T
            y = (np.maximum(seen @ w["a"] + w["a0"], 0) @ w["b"]).T.reshape(c, size, size)
            x = x + y * (many(r, size, size) < .5)


def carried(r, film, n, start=None, every=EVERY, wide=None):
    """Points that flow with a film of weights"""
    film = np.array(list(film), np.float32)
    t, h, w = film.shape
    y, x = np.mgrid[0:h, 0:w]
    cells = np.column_stack([x.ravel(), y.ravel()]).astype(float)
    p = many(r, n, 2) * [w - 1, h - 1] if start is None else start[:, :2] * max(w, h) / 2 / (wide or 1) + [(w - 1) / 2, (h - 1) / 2]
    way = []
    for k in range(t):
        m = film[k].ravel()
        for _ in range(6 if k == 0 and start is None else 2):
            near = cKDTree(p).query(cells)[1]
            mass = np.bincount(near, m, n)
            q = np.column_stack([np.bincount(near, m * cells[:, j], n) for j in (0, 1)]) / np.maximum(mass, 1e-9)[:, None]
            poor = mass < .25 * m.sum() / n                  # too little light here: over to where there is more
            if poor.any() and (~poor).any():
                rich = np.argsort(-mass)[:(~poor).sum()]       # (none of the poor themselves: then some would stay in the dark)
                rich = np.resize(rich, poor.sum())
                q[poor] = q[rich] + many(r, len(rich), 2) - .5
            p = p + (q - p) * .8
        way.append(p.copy())
    way = (np.array(way, np.float32) - [(w - 1) / 2, (h - 1) / 2]) / (max(w, h) / 2) * (wide or 1)

    def at(s):
        f = min(max(0, s / every), t - 1.001)
        i = int(f)
        a, b = way[i], way[i + 1]
        far = np.abs(b - a).max(1) > .5                      # a jump, not a flow: it is made at once
        return solid(np.where(far[:, None], b if f - i > .5 else a, a + (b - a) * (f - i)))
    return Form(at(0), at=at)


def _form(rule):
    def f(r, n):
        return carried(r, rule(r), n)
    f.__name__ = rule.__name__
    return f


for _rule in (life, rule_lines, spirals, sides, forest, corals, convolved, smooth_life, decompress):
    FORMS[_rule.__name__] = _form(_rule)
    GROUPS.setdefault("automaton", []).append(_rule.__name__)


@functools.cache
def trained():
    return sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(HERE, "neural", "*.npz")))


def neural(r, n):
    names = trained()
    if not names:
        return FORMS["corals"](r, n)
    return carried(r, (zoom(x, FINER, order=1) for x in grown(names[r.below(len(names))], r)), n)      # (more lit cells than points, or some have no place)


FORMS["neural"] = neural
GROUPS["automaton"].append("neural")


if __name__ == "__main__":
    import time
    from concurrent.futures import ThreadPoolExecutor
    from rng import Rng
    for name in trained():
        network(name)
    for k in GROUPS["automaton"]:
        if k == "neural" and not trained():
            print("neural: NOT CHECKED, there is no neural/*.npz (train_neural.py)", flush=True)
            continue
        b = time.time()
        for seed in range(3):
            f = FORMS[k](Rng(seed), 900)
            for t in (0, 3.1, 29, 50):
                p = f.at(t)
                assert p.shape == (900, 3) and np.isfinite(p).all() and np.abs(p).max() < 1.3, (k, seed, t)
        print(f"{k} {(time.time() - b) / 3:.2f} s", flush=True)
    print("all right")
