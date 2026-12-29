"""What a page was folded to ("exit": "origami NAME") goes over into the next scene, because it stands for something there: it stays on the screen while the camera moves, and flies to the place
of the real thing (a paper boat to the boat). The real one appears on top of it, and the paper goes away behind.

The next picture says where the real thing is (Picture.stands, Picture.thing_at), and can be drawn without it or only it (Picture.part).

  python3 landing.py       tests
"""
import math

import pictures  # noqa: F401  (first: it and the modules below need each other)
import origami
from stage import H, View, step

FLY, REAL, GONE = .3, (.25, .95), (.80, 1.60)    # s after the start of the scene: it flies; s after it has landed: the real thing appears; the paper goes


def wrong(fold, after):
    """after: the next scene. -> what is not right, or None"""
    kind = pictures.PICTURES.get(after.get("picture"))
    if kind is None or fold in kind.stands(after.get("with") or {}):
        return None
    from symbolic import MEANS
    if fold not in MEANS:
        return f"exit 'origami {fold}': this fold stands for nothing. Those that do: {', '.join(MEANS)}"
    return (f"exit 'origami {fold}': the next scene has to show the real thing, and '{after.get('picture')}' does not. Take one that does, such as "
            f'{{"picture": "symbol", "with": {{"thing": "{fold}"}}}}, or another exit')


def tall(fold):
    """From its middle to its lower edge, in units of its sheet"""
    m = origami.model(fold)
    return max(float(f.here()[:, 1].max()) for f in m.last) - float(m.box(len(m.states))[0][1])


class Landing:
    """From scene m into the next one. begin: when it is folded, s in the film"""

    def __init__(self, film, m, name, begin, arrive):
        self.film, self.m, self.name, self.begin = film, m, name, begin
        self.start = film.scenes[m + 1]["start"]
        self.fly, self.land = self.start + FLY, self.start + arrive
        self.end = self.land + GONE[1]
        self.next, self.now = film.pictures[m + 1], None
        self.tall = tall(name)

    def only(self, part, paint):
        self.next.part = part
        try:
            paint()
        finally:
            self.next.part = "all"

    def picture(self, c, v, t, paint):
        """The next picture, without the thing that is still a piece of paper; t: s in the film"""
        self.now = v, paint, t
        if t >= self.end:
            return paint()
        self.only("rest", paint)

    def over(self, c, t):
        """The folded paper, over all pictures; and on it the real thing"""
        if not self.begin <= t < self.end:
            return
        f = self.film
        v, s = View(c, f.pal, 0, 0, 0, 0, 1, 1), t - self.land
        m = origami.model(self.name)
        n = len(m.states)
        x, y, size, foot = self.next.thing_at(self.name, t - self.start)
        if foot is not None:                                             # it stands or swims where the real one does
            y = foot - self.tall * origami.size_of(m, .94 * size, n)
        there = f.middle(self.m + 1) + x, H / 2 + y, size
        if self.now and self.now[2] == t and self.now[0].z < 1.8:        # the camera still moves a little: the place moves with it
            w = self.now[0]
            z = min(1.0, (1.8 - w.z) / .5)
            there = tuple(a + (b - a) * z for a, b in zip(there, (*w.p(x, y), size * w.z)))
        go, real, gone = step(t, self.fly, self.land), step(s, *REAL), step(s, *GONE)
        x0, y0 = f.middle(self.m), H / 2 - 6
        z = math.exp((1 - go) * math.log(origami.size_of(m, 210.0, n)) + go * math.log(origami.size_of(m, .94 * there[2], n)))
        x, y = x0 + (there[0] - x0) * go, y0 + (there[1] - y0) * go - 26 * math.sin(math.pi * go)
        if gone < 1:
            c.push_group()                                               # (as a whole: its layers do not shine through each other)
            origami.paper(v, m, n, x, y, 0, .16 * math.sin(2 * math.pi * go), z=z, shadow=False, marks=origami.FOLDS[self.name][3])
            c.pop_group_to_source()
            c.paint_with_alpha(1 - gone)
        if real > 0 and self.now and self.now[2] == t:
            c.push_group()
            self.only("thing", self.now[1])
            c.pop_group_to_source()
            c.paint_with_alpha(real)
        v.tick(min(1.0, max(0.0, s * 24 + 1)), x, y, "marimba", .8, height=.4, name="land")


def test():
    from symbolic import MEANS
    boat = {"picture": "symbol", "with": {"thing": "sailboat"}}
    assert wrong("sailboat", boat) is None and "real thing" in wrong("crane", boat) and "nothing" in wrong("valley fold", {"picture": "waves"})
    assert wrong("ladybug", {"picture": "insects", "with": {"what": "ladybug"}}) is None and wrong("ladybug", {"picture": "insects", "with": {"what": "bees"}})
    assert wrong("heart", {"picture": "emoji", "with": {"sign": "❤"}}) is None and wrong("heart", {"picture": "emoji"})
    assert wrong("crane", {"picture": "origami", "with": {"begin": "folded"}}) is None
    for name, kind in pictures.PICTURES.items():                         # who says that it shows something can tell where
        for given in ({}, *({"what": w} for w in getattr(kind, "WHATS", []) if "what" in kind.options), {"thing": "crane"} if name == "symbol" else {}):
            for fold in kind.stands(given):
                from rng import Rng
                assert fold in MEANS and len(kind(given, Rng(1)).thing_at(fold, 2.5)) == 4, (name, given)
    assert all(0 < tall(k) < 1.5 for k in MEANS)
    assert REAL[0] < GONE[0] < REAL[1] < GONE[1]                         # there is always something to see
    print("landing all right")


if __name__ == "__main__":
    test()
