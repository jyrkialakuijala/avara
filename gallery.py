"""Looks at many looks of the picture "morph" at once.

  python3 gallery.py OUT.png [--shapes "time; owl; creative destruction"] [--rows 4] [--across 6] [--seed 1] [--at 9] [--colors deep-water]     one cell for each look
  python3 gallery.py --count 600        how many different looks there are: pairs of nearly equal pictures among so many, drawn at random
"""
import argparse
import math
import zlib

import cairo
import numpy as np

import colors
import film as films  # noqa: F401  (loads the pictures in their order)
import pictures
import stage
import symbols
from rng import Rng


def cell(shapes, seed, t, pal, height, title="gallery", **given):
    p = pictures.Morph({"shapes": shapes, **given}, Rng(seed))
    p.title, p.seconds = title, 4.0 + 6.0 * len(shapes)
    wide = round(height * 1.12)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, wide, height)
    c = cairo.Context(s)
    c.set_source_rgb(*pal["background"])
    c.paint()
    c.scale(height / 330, height / 330)
    v = stage.View(c, pal, wide / height * 165, 165, 0, 0, 1, 1)
    p.draw(v, t, t / p.seconds)
    s.flush()
    return s, p


def looks_of(one):
    """The features of one look: its light in cells of 12 x 12 with a little blur, its fine texture, its edges' directions"""
    seed, ideas = one
    pal = stage.Palette(colors.scheme("deep-water"))
    s, p = cell([ideas[seed % len(ideas)]], seed, 8.0, pal, 144, title=str(seed))
    x = np.frombuffer(s.get_data(), np.uint8).reshape(144, -1, 4)[:, :144, :3].astype(float).sum(2)
    x -= np.median(x)
    big = np.sqrt(np.abs(x).reshape(12, 12, 12, 12).mean((1, 3))).ravel()
    gy, gx = np.gradient(x)
    a = np.histogram(np.arctan2(gy, gx) % math.pi, 8, (0, math.pi), weights=np.hypot(gx, gy))[0]
    f = np.log(np.abs(np.fft.rfft2(x)) + 1)
    d = np.hypot(np.fft.fftfreq(144)[:, None] * 144, np.arange(f.shape[1]))
    f = np.array([f[(d >= 2 ** k) & (d < 2 ** (k + 1))].mean() for k in range(6)])
    return big / np.linalg.norm(big), a / a.sum(), f / np.linalg.norm(f), (p.what[0], p.how[0], p.matter_)


def count(n):
    from concurrent.futures import ProcessPoolExecutor
    ideas = list(symbols.IDEAS)
    with ProcessPoolExecutor(3) as e:
        some = list(e.map(looks_of, [(s, ideas) for s in range(n)], chunksize=20))
    big, a, f = (np.array([x[k] for x in some]) for k in range(3))
    # two looks count as the same if they differ less than one look and itself with another random start of its points would
    d = np.sqrt(sum((q ** 2).sum(1)[:, None] + (q ** 2).sum(1)[None] - 2 * q @ q.T for q in (big, a, f)).clip(0))[np.triu_indices(n, 1)]
    print(f"{n} looks, {len(d)} pairs; distances: closest {d.min():.3f}, 1 of 1000 {np.quantile(d, .001):.3f}, median {np.median(d):.3f}")
    for limit in (.10, .15, .20, .25):
        same = int((d < limit).sum())
        print(f"  the same if closer than {limit:.2f}: {same} pairs -> " + (f"about {len(d) / same:,.0f} different looks" if same else f"more than {len(d) / 3:,.0f} different looks (95 %)"))
    print(f"  different sources (sign, drawing or form): {len({x[3][0] for x in some})} of {n}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", nargs="?")
    p.add_argument("--shapes", default="; ".join(symbols.IDEAS))
    p.add_argument("--rows", type=int, default=4)
    p.add_argument("--across", type=int, default=6)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--at", type=float, default=8.0)
    p.add_argument("--colors", default="deep-water")
    p.add_argument("--height", type=int, default=250)
    p.add_argument("--count", type=int)
    for k in ("way", "motion", "matter"):
        p.add_argument("--" + k, default="")
    o = p.parse_args()
    if o.count:
        return count(o.count)
    some = [[x.strip() for x in s.split(">")] for s in o.shapes.split(";")]
    wide = round(o.height * 1.12)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, o.across * (wide + 4), o.rows * (o.height + 4))
    c = cairo.Context(s)
    pal = stage.Palette(colors.scheme(o.colors))
    for n in range(o.rows * o.across):
        shapes = some[n % len(some)]
        x, q = cell(shapes, o.seed + n, o.at, pal, o.height, title=str(o.seed), way=o.way, motion=o.motion, matter=o.matter)
        i, j = n % o.across * (wide + 4), n // o.across * (o.height + 4)
        c.set_source_surface(x, i, j)
        c.paint()
        label = " > ".join(shapes) + "   " + ", ".join(str(w[1]) if w[0] != "glyph" else symbols.signs()[w[1][1]][1].lower()[:34] for w in q.what) + " · " + "/".join(q.how) + " · " + q.matter_
        stage.words(c, pal, i + 6, j + o.height - 7, label, 9, "silver", most=wide - 10)
    s.write_to_png(o.out)


if __name__ == "__main__":
    main()
