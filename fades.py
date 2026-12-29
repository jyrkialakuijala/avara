"""Fades: "exit": "fade" in a scene covers its end with one color, out of which the next scene comes; "enter": "fade" does the same at its beginning.

The color is black without a word more. Others: "fade white", a color of the film ("fade accent"), or a mixture ("fade main+accent+background", equal parts of light).
  python3 fades.py        tests
"""
from stage import step

OUT = 1.5, .35                       # s before the end of the scene: it begins to cover; all is covered
IN = .8, 2.3                         # s after the start of the next: it begins to open; all is open (the voice begins at 2.2)
PLAIN = {"black": (0.0, 0.0, 0.0), "white": (1.0, 1.0, 1.0)}
NAMES = [*PLAIN, "background", "text", "silver", "steel", "field", "main", "light", "accent"]


def parts(what):
    """The names of the colors in "fade ...", or None if it is not a fade"""
    if not isinstance(what, str) or what.split()[:1] != ["fade"]:
        return None
    return [x.strip() for x in what.split(None, 1)[1].split("+")] if len(what.split()) > 1 else ["black"]


def wrong(what):
    bad = [x for x in parts(what) or () if x not in NAMES]
    return f"fade: no color '{bad[0]}'; one of {', '.join(NAMES)}, or some of them with + between" if bad else ""


def color(pal, what):
    """Mixed as light is, not as the numbers of the screen: so a mixture does not get dark and muddy"""
    some = [PLAIN[x] if x in PLAIN else pal.color(x) for x in parts(what)]
    linear = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    screen = lambda v: 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055
    return tuple(min(1.0, max(0.0, screen(sum(linear(c[k]) for c in some) / len(some)))) for k in range(3))


class Fades:
    """What covers the whole picture, at each time"""

    def __init__(self, story, scenes, pal, total):
        some = story["scenes"]
        leave, come = ([s.get(k) if parts(s.get(k)) else None for s in some] for k in ("exit", "enter"))
        ink = lambda what: color(pal, what) if what else None
        self.scenes, self.total, self.joins = scenes, total, []
        self.first, self.last = ink(come[0]) or pal["background"], ink(leave[-1]) or pal["background"]
        for n in range(1, len(some)):
            a, b = leave[n - 1] or come[n], come[n] or leave[n - 1]
            if a:
                self.joins.append((scenes[n]["start"], ink(a), ink(b)))

    def __call__(self, t):
        """(how much is covered, 0 .. 1; the color)"""
        a, b = 1 - step(t, .2, 2.6), step(t, self.total - 1.8, self.total - .1)
        out = (a, self.first) if a >= b else (b, self.last)
        for at, c, d in self.joins:
            cover = min(step(t, at - OUT[0], at - OUT[1]), 1 - step(t, at + IN[0], at + IN[1]))
            if cover > out[0]:
                q = step(t, at - OUT[1], at + IN[0])         # two colors: one becomes the other while all is covered
                out = cover, tuple(x + (y - x) * q for x, y in zip(c, d))
        return out


def test():
    from stage import Palette
    pal = Palette(dict(background="000000", main="FF0000", accent="00FF00"))
    assert parts("gnomes") is None and parts("fade") == ["black"] and not wrong("fade main + white") and wrong("fade pink")
    r, g, b = color(pal, "fade main+accent")
    assert abs(r - .735) < .01 and r == g and b == 0
    scenes = [dict(start=3.0, end=20.0), dict(start=20.0, end=40.0), dict(start=40.0, end=60.0)]
    f = Fades(dict(scenes=[dict(exit="fade white"), dict(exit="gnomes"), dict(enter="fade main", exit="fade accent")]), scenes, pal, 70)
    for t, cover, want in ((10, 0, None), (20, 1, (1, 1, 1)), (40, 1, (1, 0, 0)), (50, 0, None), (70, 1, (0, 1, 0)), (0, 1, (0, 0, 0))):
        got = f(t)
        assert abs(got[0] - cover) < 1e-9 and (want is None or max(abs(a - b) for a, b in zip(got[1], want)) < 1e-6), (t, got)
    assert f(18.4)[0] == 0 and f(22.4)[0] == 0                # nothing of the scenes themselves is covered
    print("fades all right")


if __name__ == "__main__":
    test()
