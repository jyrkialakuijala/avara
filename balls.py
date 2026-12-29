"""Balls and tubes in space, drawn as biologists do since David Goodsell: soft light, dark lines where the depth jumps, shadow in the hollows.

  render(per, p, r, color, pal)   p: (n, 3) places in drawing units, x to the right, y down, z towards the eye; r: radii; color: (n, 3)
                                  -> light (rows, columns, 3), cover (rows, columns), for lay()
  quads(per, corners, color, pal) flat pieces with four corners: cards, boxes
  chain(path, r)                  a tube: so many balls along a line that they flow together
"""
import cairo
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter

F = np.float32
WIDE, HIGH = 185, 150


def render(per, p, r, color, pal, line=1.0, more=None, fog=None):
    """more: so many times finer inside, against stairs; fog: (z where it begins, z where nothing is left)"""
    p, color = np.asarray(p, F), np.asarray(color, F)
    n = len(p)
    r = np.broadcast_to(np.asarray(r, F), n)
    more = more or (2 if n * (r.mean() * per) ** 2 < 3e5 else 1)
    q = per * more
    w, h = round(2 * WIDE * per) * more, round(2 * HIGH * per) * more
    x, y, z, rr = (p[:, 0] + WIDE) * q, (p[:, 1] + HIGH) * q, p[:, 2] * q, np.maximum(r * q, .55)
    deep = np.full(w * h, -1e9, F)
    parts = []
    seen = (x > -rr) & (x < w + rr) & (y > -rr) & (y < h + rr)
    size = np.ceil(rr).astype(int)
    size = np.where(size > 12, (size + 7) // 8 * 8, np.where(size > 4, (size + 1) // 2 * 2, size))
    for s in np.unique(size[seen]):
        some = np.flatnonzero(seen & (size == s))
        j, i = np.meshgrid(np.arange(-s, s + 1), np.arange(-s, s + 1))
        for a in range(0, len(some), max(1, int(1.5e6 / j.size))):
            k = some[a:a + max(1, int(1.5e6 / j.size))]
            u, v = np.floor(x[k]).astype(int)[:, None] + j.ravel(), np.floor(y[k]).astype(int)[:, None] + i.ravel()
            d2 = rr[k, None] ** 2 - (u + .5 - x[k, None]) ** 2 - (v + .5 - y[k, None]) ** 2
            ok = (d2 > 0) & (u >= 0) & (u < w) & (v >= 0) & (v < h)
            at, d = (v * w + u)[ok], (z[k, None] + np.sqrt(np.maximum(d2, 0)))[ok].astype(F)
            np.maximum.at(deep, at, d)
            parts.append((at, d, np.broadcast_to(k[:, None], ok.shape)[ok]))
    who = np.full(w * h, -1)
    for at, d, k in parts:
        top = d >= deep[at]
        who[at[top]] = k[top]
    who, deep = who.reshape(h, w), deep.reshape(h, w)
    on = who >= 0
    if not on.any():
        return np.zeros((h // more, w // more, 3), F), np.zeros((h // more, w // more), F)
    k = who[on]
    i, j = np.nonzero(on)
    normal = np.stack([(j + .5 - x[k]) / rr[k], (i + .5 - y[k]) / rr[k], (deep[on] - z[k]) / rr[k]], -1)
    normal /= np.maximum(1e-6, np.linalg.norm(normal, axis=1))[:, None]
    sun = np.array([-.45, -.62, .64], F)
    day = np.clip(normal @ sun, 0, 1)
    half = np.clip(normal @ (np.array([-.25, -.34, .905], F)), 0, 1) ** 50
    floor = deep[on].min() - 6 * q
    flat = np.where(on, deep, floor)
    unit = 6 * q
    hollow = np.clip((gaussian_filter(flat, unit, mode="nearest", truncate=2) - flat) / (3.2 * unit), 0, 1)[on]
    c = color[k] * (.52 + .50 * day)[:, None] * (1 - .62 * hollow)[:, None] + .16 * half[:, None]
    jump = maximum_filter(flat, 3) - flat                    # something before it, much nearer: a line
    ink = np.clip((jump / q - 5) / 8, 0, 1)[on] * .85 * line
    dark = np.array(pal.mix("background", (0, 0, 0), .4) if pal.dark else pal.mix("text", "main", .15), F)
    c = c * (1 - ink)[:, None] + dark * ink[:, None]
    cover = on.astype(F)
    if fog:
        f = np.clip((deep[on] / q - fog[1]) / (fog[0] - fog[1]), 0, 1)
        cover[on] = f
    light = np.zeros((h, w, 3), F)
    light[on] = np.clip(c, 0, 1)
    if more > 1:
        shape = h // more, more, w // more, more
        full = cover.reshape(shape).mean((1, 3))
        light = (light * cover[..., None]).reshape(*shape, 3).mean((1, 3)) / np.maximum(full, 1e-4)[..., None]
        cover = full
    return light, cover


def quads(per, corners, color, pal, pattern=None, more=2):
    """corners: (n, 4, 3) in drawing units, y down, z to the eye, parallelograms; color: (n, 3). pattern(k, u, v) -> how much of a second color and which: (part, (m, 3)) at places 0 .. 1"""
    c, color = np.asarray(corners, float), np.asarray(color, F)
    q = per * more
    w, h = round(2 * WIDE * per) * more, round(2 * HIGH * per) * more
    c = (c + [WIDE, HIGH, 0]) * q
    a, b, d = c[:, 0], c[:, 1] - c[:, 0], c[:, 3] - c[:, 0]
    n = np.cross(b, d)
    n /= np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]
    n *= np.where(n[:, 2:] < 0, -1, 1)
    sun = np.array([-.45, -.70, .55])
    day = .50 + .55 * np.clip(n @ (sun / np.linalg.norm(sun)), 0, 1)
    deep, light = np.full((h, w), -1e9, F), np.zeros((h, w, 3), F)
    det = b[:, 0] * d[:, 1] - b[:, 1] * d[:, 0]
    for k in np.flatnonzero(np.abs(det) > 1e-6):
        x0, x1 = max(0, int(c[k, :, 0].min())), min(w, int(c[k, :, 0].max()) + 2)
        y0, y1 = max(0, int(c[k, :, 1].min())), min(h, int(c[k, :, 1].max()) + 2)
        if x0 >= x1 or y0 >= y1:
            continue
        x, y = np.arange(x0, x1) + .5 - a[k, 0], (np.arange(y0, y1) + .5 - a[k, 1])[:, None]
        u, v = (x * d[k, 1] - y * d[k, 0]) / det[k], (y * b[k, 0] - x * b[k, 1]) / det[k]
        z = a[k, 2] + u * b[k, 2] + v * d[k, 2]
        on = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1) & (z > deep[y0:y1, x0:x1])
        if not on.any():
            continue
        tone = np.broadcast_to(color[k], (int(on.sum()), 3))
        if pattern:
            part, other = pattern(k, u[on], v[on])
            tone = tone * (1 - part)[:, None] + other * part[:, None]
        deep[y0:y1, x0:x1][on] = z[on]
        light[y0:y1, x0:x1][on] = tone * day[k]
    on = deep > -1e8
    if on.any():
        flat = np.where(on, deep, deep[on].min() - 6 * q)
        soft = 5 * q
        hollow = np.clip((gaussian_filter(flat, soft, mode="nearest", truncate=2) - flat) / (4 * soft), 0, 1)
        light *= (1 - .55 * hollow)[..., None]
    shape = h // more, more, w // more, more
    cover = on.astype(F).reshape(shape).mean((1, 3))
    return np.clip(light.reshape(*shape, 3).mean((1, 3)) / np.maximum(cover, 1e-4)[..., None], 0, 1), cover


def lay(v, light, cover, a=1.0, soft=False, room=(WIDE, HIGH)):
    """Put it on the view, over all of its place"""
    h, w = cover.shape
    if soft:                                                 # what is wider than the picture ends softly
        x, y = (np.clip((1 - np.abs((np.arange(n) + .5) / n * 2 - 1)) * q / 14, 0, 1).astype(F) for n, q in ((w, WIDE), (h, HIGH)))
        cover = cover * (x * x * (3 - 2 * x))[None] * (y * y * (3 - 2 * y))[:, None]
    data = np.empty((h, w, 4), np.uint8)
    for i in range(3):
        data[..., i] = np.round(np.clip(light[..., 2 - i], 0, 1) * cover * 255)
    data[..., 3] = np.round(cover * 255)
    s = cairo.ImageSurface.create_for_data(memoryview(data), cairo.FORMAT_ARGB32, w, h)
    c = v.c
    c.save()
    c.translate(*v.p(-room[0], -room[1]))
    c.scale(2 * room[0] * v.z / w, 2 * room[1] * v.z / h)
    c.set_source_surface(s, 0, 0)
    c.get_source().set_filter(cairo.FILTER_BILINEAR)
    c.paint_with_alpha(min(1, a * v.a))
    c.restore()
    s.finish()


def fine(v, most=1.5):
    """Pixels in a drawing unit, or None: so small that nobody looks (lights.py, paths.py, ticks.py)"""
    per = abs(v.c.user_to_device_distance(1, 0)[0]) * v.z
    return None if per < .08 or v.a <= .004 else min(per, most * max(1.0, min(1.5, v.z)))


def chain(path, r, apart=.22):
    """-> places, and how far along the line each is (0 .. number of points - 1)"""
    path = np.asarray(path, float)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    s = np.linspace(0, way[-1], max(2, int(way[-1] / (apart * r))))
    k = np.interp(s, way, np.arange(len(path)))
    return np.stack([np.interp(s, way, path[:, i]) for i in range(3)], -1), k


def smooth(path, n):
    """n places on a smooth line through the points (Catmull and Rom), and how far along each is"""
    path = np.asarray(path, float)
    m = len(path)
    k = np.linspace(0, m - 1, n)
    i = np.minimum(k.astype(int), m - 2)
    f = (k - i)[:, None]
    a, b, c, d = path[np.maximum(i - 1, 0)], path[i], path[i + 1], path[np.minimum(i + 2, m - 1)]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3), k


def turned(p, a, b=0.0, c=0.0):
    """Turned around y by a, then around x by b, then around z by c"""
    p = np.asarray(p, float)
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    x, z = np.cos(a) * x + np.sin(a) * z, np.cos(a) * z - np.sin(a) * x
    y, z = np.cos(b) * y - np.sin(b) * z, np.cos(b) * z + np.sin(b) * y
    x, y = np.cos(c) * x - np.sin(c) * y, np.cos(c) * y + np.sin(c) * x
    return np.stack([x, y, z], -1)
