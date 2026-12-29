"""Where a picture stands on the screen: "place" of a scene in the story.

beside       at the right, with a caption at the left (what a scene has when it says nothing)
solo         alone, on the whole screen, without any words: the picture has the word
background   the whole screen too; it plays alone at first, and steps back behind a veil when the first of the "points" is spoken. The points stand before it.

It is what the music does for the voice. The veil is only as strong as this picture needs: it is measured, so that small text has a contrast of 4.5 (WCAG 2) before its brightest places.
python3 places.py films/NAME      says how strong the veils of a film are
"""
import functools
import re

import cairo
import numpy as np

from colors import luminance
from stage import H, W, step, words

PLACES = ("beside", "solo", "background")
COME, GO = 2.4, 1.6                  # s, how long it takes to fill the screen, and to go back
LEFT, WIDE = 34, 330                 # the text, drawing units of the screen
FEW = 5                              # points in a scene, at most
NEED = 4.6                           # the contrast of small text


def wrong(s):
    """The mistakes of a scene"""
    out = []
    place, some = s.get("place", "beside"), s.get("points", [])
    if place not in PLACES:
        out.append(f"place is one of {', '.join(PLACES)}")
    if not isinstance(some, list) or len(some) > FEW or any(not isinstance(x, str) or not 1 <= len(x) <= 38 for x in some):
        out.append(f"points: a list of at most {FEW} texts of at most 38 characters")
    elif some and place != "background":
        out.append("points need \"place\": \"background\"")
    elif place == "background" and not some and not s.get("caption"):
        out.append("a background needs points or a caption before it")
    if place == "solo" and s.get("caption"):
        out.append("a solo picture has no caption")
    if place != "beside" and any(s.get(k) and not str(s[k]).startswith("fade") for k in ("exit", "enter")):
        out.append("gnomes, stagehand and curtain need the place \"beside\"")
    return out


def spoken(text, pieces, after, end):
    """When the words of a point are heard: at the word of it that is said first, after the point before it"""
    keys = [w[:6] for w in re.findall(r"[a-z]{4,}", text.lower())] or re.findall(r"[a-z0-9]+", text.lower())
    for p in pieces:
        low = p["text"].lower()
        for m in re.finditer(r"\b(" + "|".join(map(re.escape, keys)) + ")", low):
            t = p["start"] + (p["end"] - p["start"]) * m.start() / max(1, len(low))
            if after < t < end:
                return t
    return None


class Places:
    def __init__(self, film):
        self.film, self.some, self.veils = film, film.story["scenes"], {}
        self.off = False             # True while a veil is measured
        self.times = []
        for n, s in enumerate(self.some):
            plan = film.scenes[n]
            points = s.get("points") or []
            pieces = [p for p in film.plan.get("pieces", []) if p.get("scene") == n]
            first, last = plan["start"] + 3.4, plan["end"] - 3.0
            at, after = [], first - 1.2
            for k, x in enumerate(points):
                t = spoken(x, pieces, after, last)
                at.append(t)
                after = t + .6 if t else after
            for k, t in enumerate(at):                       # one whose words are not said comes between its neighbors
                if t is None:
                    a = at[k - 1] if k else first - .1
                    rest = [x for x in at[k + 1:] if x]
                    b = rest[0] if rest else last
                    at[k] = a + (b - a) / (len(at) - k + (0 if rest else 1))
            self.times.append([max(first, t - .25) for t in at])

    def place(self, n):
        return self.some[n].get("place", "beside")

    def full(self, n, t):
        """0: at its usual place, 1: on the whole screen"""
        s = self.film.scenes[n]
        return 0.0 if self.place(n) == "beside" else step(t, s["start"] + .2, s["start"] + .2 + COME) * (1 - step(t, s["end"] - GO, s["end"]))

    def middle(self, n, usual):
        return usual if self.place(n) == "beside" else 320 if self.place(n) == "solo" or self.fills(n) else 410

    def fills(self, n):
        return bool(getattr(self.film.pictures[n], "fills", False))

    def set(self, n, v, t):
        """The view grows, and shows more of the world of a picture that has no end"""
        f = self.full(n, t)
        if f <= 0:
            return
        solo = self.film.pictures[n].solo
        big = 1.2 if self.fills(n) else solo if self.place(n) == "solo" else max(1.45, solo)
        v.z *= 1 + (big - 1) * f
        v.thick = min(3.0, max(.25, v.z))
        if self.fills(n):
            v.room, v.bare = (185 + (1.1 * W / 2 / 1.2 - 185) * f, 150 + (1.1 * H / 2 / 1.2 - 150) * f), step(f, .9, 1)       # (its faded edge goes only when it is outside the screen)

    def text(self, n, t):
        """0 .. 1: is there text before the picture?"""
        s = self.film.scenes[n]
        begin = self.times[n][0] if self.times[n] else s["start"] + 2.3
        return step(t, begin - .9, begin + .3) * (1 - step(t, s["end"] - 2.2, s["end"] - 1.0)) if self.place(n) == "background" else 0.0

    def need(self, n):
        """How strong the veil must be: measured at some moments where the text stands"""
        if n not in self.veils:
            import film as films
            s, seen, rows = self.film.scenes[n], [], 90
            self.off = True
            for f in (.25, .4, .55, .7, .85):
                x = films.surface(self.film, s["start"] + f * (s["end"] - s["start"]), rows, named=False)
                x = np.frombuffer(x.get_data(), np.uint8).reshape(rows, -1, 4)[int(.10 * rows):int(.92 * rows), int(LEFT / W * 160):int((LEFT + WIDE) / W * 160), 2::-1] / 255.0
                seen.append(x.reshape(-1, 3))
            self.off = False
            self.veils[n] = strength(np.concatenate(seen), self.film.pal)
        return self.veils[n]

    def veil(self, c, n, t):
        a = 0 if self.off else self.text(n, t)
        if a <= .004:
            return
        a *= self.need(n)
        back = self.film.pal["background"]
        g = cairo.LinearGradient(0, 0, W, 0)
        right = (LEFT + WIDE) / W
        g.add_color_stop_rgba(0, *back, a)
        g.add_color_stop_rgba(right, *back, a)
        g.add_color_stop_rgba(min(1, right + .30), *back, .35 * a)
        g.add_color_stop_rgba(1, *back, .35 * a)
        c.set_source(g)
        c.paint()

    def write(self, c, n, t):
        """The text before a background"""
        s, plan, pal = self.some[n], self.film.scenes[n], self.film.pal
        out = 1 - step(t, plan["end"] - 1.9, plan["end"] - .9)
        points, lines = s.get("points") or [], s.get("caption") or []
        head = self.times[n][0] - .7 if points else plan["start"] + 2.3
        gap = 34 if len(points) < 5 else 30
        high = (52 if lines else 0) + gap * len(points) + (0 if points else 17 * max(0, len(lines) - 1))
        y = 180 - high / 2 + 30
        if lines:
            words(c, pal, LEFT, y, lines[0], 38, "accent", out * step(t, head, head + 1.0), bold=True, most=WIDE)
            for i, x in enumerate(lines[1:] if not points else []):
                words(c, pal, LEFT + 1, y + 24 + 17 * i, x, 14, "text", out * step(t, head + .3, head + 1.3), most=WIDE)
            y += 46
        for k, (x, at) in enumerate(zip(points, self.times[n])):
            f = step(t, at, at + .7)
            if f <= 0:
                continue
            new = 1 - (step(t, self.times[n][k + 1], self.times[n][k + 1] + .8) if k + 1 < len(points) else 0)       # the one that is spoken of is brighter
            c.arc(LEFT + 5, y + gap * k - 6, 2.6 + 1.2 * new, 0, 6.2832)
            c.set_source_rgba(*pal["accent"], out * f)
            c.fill()
            words(c, pal, LEFT + 18 - 8 * (1 - f), y + gap * k, x, 19, pal.mix("silver", "text", .35 + .65 * new), out * f, most=WIDE - 18)


def strength(seen, pal):
    """The least veil with which nearly all of these colors (n, 3) let the text be read"""
    back = np.array(pal["background"])
    lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4) @ [.2126, .7152, .0722]
    small, big = luminance(pal.mix("silver", "text", .35)), luminance(pal["accent"])
    for a in np.arange(.15, .96, .025):
        y = lin(seen * (1 - a) + back * a)
        y = np.quantile(y, .985 if pal.dark else .015)
        ratio = lambda q: (max(q, y) + .05) / (min(q, y) + .05)
        if ratio(small) >= NEED and ratio(big) >= 3:         # (large letters need less)
            return float(a)
    return .95


def test():
    import colors
    import stage
    pal = stage.Palette(colors.scheme("alasin"))
    n = np.tile([[0.0, 0, 0]], (500, 1))
    assert strength(n, pal) < .2 < .5 < strength(n + 1.0, pal)
    light = stage.Palette(colors.scheme(dict(background="FBF3E4", main="B8772E", accent="2F6F8F")))
    assert strength(n + .95, light) < .2 < .5 < strength(n, light)
    pieces = [dict(start=10.0, end=20.0, text="First comes the water, and then the light arrives.")]
    a = spoken("Water", pieces, 9, 30)
    b = spoken("Light and warmth", pieces, a, 30)
    assert 12 < a < b < 20 and spoken("Nothing of it", pieces, 9, 30) is None
    assert not wrong(dict(place="solo")) and wrong(dict(place="solo", caption=["x"])) and wrong(dict(points=["a"])) and wrong(dict(place="background")) and not wrong(dict(place="background", points=["a"]))
    print("places all right")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        test()
    else:
        import film
        f = film.Film(sys.argv[1])
        for n, s in enumerate(f.story["scenes"]):
            if f.places.place(n) != "beside":
                print(f"scene {n + 1}, {s['picture']}: {f.places.place(n)}" + (f", veil {f.places.need(n):.2f}, points at " + " ".join(f"{t:.1f}" for t in f.places.times[n]) if s["place"] == "background" else ""))
