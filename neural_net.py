"""The picture "neuralnet": a feed-forward neural network, a real one, so small that every number of it can be drawn.

It has two inputs, three hidden layers and one output (2, 8, 8, 6, 1; tanh), and learns to tell the two arms of a spiral apart. Backpropagation with Adam, in numpy, at the
beginning of the film. Lines are its weights (color: the sign, width: the size), lights its activations, and the field at the right is what it answers for every point.

  forward    a point goes in, layer after layer lights up, and an answer comes out; then the next point
  training   it begins with chance and is wrong; error by error the weights move, and the answer bends around the spiral

  python3 neural_net.py       tests
"""
import functools
import math

import cairo
import numpy as np

import pictures  # noqa: F401  (first: it and the modules below need each other)
import balls
from modern import arc, box
from pictures import Picture
from rng import Rng
from stage import step

SIZES = (2, 8, 8, 6, 1)
STEPS, KEPT = 4000, 90                                        # of the training; how many states of it are kept


def spirals(r, n=90):
    """Two arms, one turned by half a turn -> points in -1 .. 1, and to which arm they belong (-1, 1)"""
    out, arm = [], []
    for k in range(n):
        for s in (-1, 1):
            f = (k + .5) / n
            w, d = 7.0 * math.sqrt(f) + (0 if s > 0 else math.pi), .08 + .86 * math.sqrt(f)
            out.append((d * math.cos(w) + .018 * (r.uniform(-1, 1) + r.uniform(-1, 1)), d * math.sin(w) + .018 * (r.uniform(-1, 1) + r.uniform(-1, 1))))
            arm.append(s)
    return np.array(out), np.array(arm, float)


def forward(net, x):
    """-> the activations of all layers"""
    out = [x]
    for w, b in net:
        out.append(np.tanh(out[-1] @ w + b))
    return out


@functools.lru_cache(8)
def trained(seed):
    """-> points, arms, the kept states [(W, b), ...], their errors, and the step of each"""
    r = Rng(seed)
    x, y = spirals(r)
    normal = lambda n: np.array([math.sqrt(-2 * math.log(1 - r.uniform(0, 1))) * math.cos(2 * math.pi * r.uniform(0, 1)) for _ in range(n)])
    net = [[normal(a * b).reshape(a, b) * (2.6 if a == 2 else 1.2) / math.sqrt(a), normal(b) * .3] for a, b in zip(SIZES, SIZES[1:])]
    first, second = ([[np.zeros_like(q) for q in one] for one in net] for _ in range(2))
    when = sorted({0} | {int(round(STEPS * (k / (KEPT - 1)) ** 3.4)) for k in range(KEPT)})
    kept, errors = [], []
    for n in range(STEPS + 1):
        a = forward(net, x)
        miss = a[-1][:, 0] - y
        if n in when:
            kept.append([(w.copy(), b.copy()) for w, b in net])
            errors.append(float((miss ** 2).mean()))
        back = (2 * miss / len(y))[:, None] * (1 - a[-1] ** 2)
        for k in range(len(net) - 1, -1, -1):
            step_ = [a[k].T @ back + 2e-5 * net[k][0], back.sum(0)]         # (a little regularization)
            if k:
                back = (back @ net[k][0].T) * (1 - a[k] ** 2)
            for j, g in enumerate(step_):
                first[k][j] = .9 * first[k][j] + .1 * g
                second[k][j] = .999 * second[k][j] + .001 * g * g
                net[k][j] = net[k][j] - .02 * (1 - .85 * n / STEPS) * (first[k][j] / (1 - .9 ** (n + 1))) / (np.sqrt(second[k][j] / (1 - .999 ** (n + 1))) + 1e-8)
    return x, y, kept, np.array(errors), when


def right(x, y, net):
    return float((np.sign(forward(net, x)[-1][:, 0]) == y).mean())


class NeuralNet(Picture):
    """A real feed-forward neural network, small enough to draw every weight: forward (points go in, layer after layer lights up, an answer comes out), training (it begins with chance, and error by error it learns to tell two spirals apart)"""
    about = "artificial intelligence, machine learning, deep learning, how a network computes (forward); learning from mistakes, training, practice, getting better, a pattern is found (training)"
    options = dict(what="training")
    WHATS = ["forward", "training"]
    seconds = 18.0
    X = (-70.0, -34.0, 2.0, 38.0, 68.0)                                  # where the layers stand
    LEFT, RIGHT, WIDE = (-136.0, 0.0), (134.0, 0.0), 84.0

    @classmethod
    def wrong(cls, given):
        out = super().wrong(given)
        return out or ([] if given.get("what", "training") in cls.WHATS else [f"neuralnet: what is one of {', '.join(cls.WHATS)}"])

    def make(self, r):
        self.x, self.y, self.kept, self.errors, self.when = self.found(r.below(1 << 30))
        self.order = [r.below(len(self.x)) for _ in range(400)]
        self.fields = {}

    @staticmethod
    def found(seed):
        for k in range(12):                                              # some beginnings end in a corner; take one that learns it
            out = trained((seed + k) % 64)
            if right(out[0], out[1], out[2][-1]) > .985:
                return out
        return out

    def spot(self, layer, k):
        n = SIZES[layer]
        return self.X[layer], (k - (n - 1) / 2) * (58 if n == 2 else 27.0)

    def tone(self, v, a):
        """-1: one arm, 1: the other"""
        return "accent" if a > 0 else "light"

    def state(self, p):
        if self.what == "forward":
            return self.kept[-1], len(self.kept) - 1.0
        g = step((p - .10) / .76, 0, 1) * (len(self.kept) - 1)
        i, f = min(int(g), len(self.kept) - 2), 0
        f = g - i
        return [(a[0] * (1 - f) + b[0] * f, a[1] * (1 - f) + b[1] * f) for a, b in zip(self.kept[i], self.kept[i + 1])], g

    def draw(self, v, t, u):
        t = max(0.0, t)
        p = min(1.0, t / self.seconds)
        net, g = self.state(p)
        lap = 1.9 if self.what == "forward" else .95
        n, f = int(t / lap), t / lap % 1
        i = self.order[n % 400]
        point, arm = self.x[i], self.y[i]
        acts = [q[0] for q in forward(net, point[None])]
        wave = -.35 + f * (6.2 if self.what == "forward" else 5.6)            # how far it has come: 0 the inputs, 4 the answer
        self.plane(v, *self.LEFT, 1.0)
        for (a, b), s in zip(self.x, self.y):
            v.dot(self.LEFT[0] + a * self.WIDE / 2, self.LEFT[1] - b * self.WIDE / 2, 1.5, self.tone(v, s), .75)
        px, py = self.LEFT[0] + point[0] * self.WIDE / 2, self.LEFT[1] - point[1] * self.WIDE / 2
        shown = step(f, 0, .04) * (1 - step(f, .94, 1))
        v.path(arc(px, py, 4.5, n=21), 1.2, "text", shown, closed=True)
        v.glow(px, py, 14, .7 * shown)
        for k in range(2):                                               # its two coordinates go in
            x, y = self.spot(0, k)
            q = step(wave, -.35, 0)
            v.path([(px, py), (px + (x - px) * q, py + (y - py) * q)], .8, "text", .5 * shown * (1 - step(wave, .6, 1.4)), dash=(3, 3))
            v.words(x - 9, y + 4, "xy"[k], 12, "silver", 1, align=1)
        # the weights
        for layer, (w, _) in enumerate(net):
            big = 2.2
            for a in range(w.shape[0]):
                for b in range(w.shape[1]):
                    q = min(1.0, abs(w[a, b]) / big)
                    if q < .02:
                        continue
                    one, two = self.spot(layer, a), self.spot(layer + 1, b)
                    line = [(one[0] + (two[0] - one[0]) * s, one[1] + (two[1] - one[1]) * (s * s * (3 - 2 * s))) for s in np.linspace(0, 1, 9)]
                    v.path(line, .35 + 1.9 * q, self.tone(v, w[a, b]), .10 + .42 * q)
                    f_ = wave - layer
                    flow = abs(acts[layer][a] * w[a, b])
                    if 0 < f_ < 1 and flow > .25:                         # what flows now
                        s = f_ * f_ * (3 - 2 * f_)
                        j = min(7, int(f_ * 8))
                        x = one[0] + (two[0] - one[0]) * f_
                        v.glow(x, one[1] + (two[1] - one[1]) * s, 5 + 3 * min(1, flow), .55 * min(1, flow), "accent" if acts[layer][a] * w[a, b] > 0 else "light")
        for layer, size in enumerate(SIZES):
            here = step(wave, layer - .12, layer + .12) * (1 - .55 * step(wave, layer + .7, layer + 2.2)) * shown
            for k in range(size):
                x, y = self.spot(layer, k)
                a = float(acts[layer][k])
                r = 7.6 if layer in (0, 4) else 6.0
                tone = v.pal.mix("field", self.tone(v, a), abs(a) * here)
                v.path(arc(x, y, r, n=25), 1.1, v.pal.mix("steel", self.tone(v, a), .3 + .7 * abs(a) * here), 1, closed=True, fill=tone)
                if abs(a) * here > .15:
                    v.glow(x, y, 16, .55 * abs(a) * here, "accent" if a > 0 else "light")
        # what it answers everywhere
        x0, y0 = self.RIGHT
        self.answer(v, net, g)
        self.plane(v, x0, y0, 1.0, fill=False)
        for j, ((a, b), s) in enumerate(zip(self.x, self.y)):
            v.dot(x0 + a * self.WIDE / 2, y0 - b * self.WIDE / 2, 1.3, self.tone(v, s), 1)
        out = step(wave, 4.0, 4.5) * shown
        good = np.sign(acts[-1][0]) == arm
        qx, qy = x0 + point[0] * self.WIDE / 2, y0 - point[1] * self.WIDE / 2
        ox, oy = self.spot(4, 0)
        if out > 0:
            v.path([(ox + 8, oy), (ox + 8 + (qx - ox - 8) * out, oy + (qy - oy) * out)], .8, "text", .5 * out, dash=(3, 3))
            v.path(arc(qx, qy, 4.5, n=21), 1.3, "text", out, closed=True)
            v.spark(qx, qy, out * (.9 if good else .3), 1.0)
            if not good:                                                 # an error goes back through the net
                v.path([(qx - 4, qy - 4), (qx + 4, qy + 4)], 1.8, "text", out, cap=True)
                v.path([(qx - 4, qy + 4), (qx + 4, qy - 4)], 1.8, "text", out, cap=True)
        if self.what == "training":
            self.error(v, g, p)
        v.tick(n + step(wave, 3.9, 4.3), qx, qy, "xylophone" if good else "card", .6, height=.35 + .5 * (acts[-1][0] + 1) / 2)

    def plane(self, v, x, y, a, fill=True):
        v.path(box(x, y, self.WIDE + 8, self.WIDE + 8, 5), 1, "steel", .8 * a, closed=True, fill="field" if fill else None)

    def answer(self, v, net, g):
        n = 56 if balls.fine(v) else 7
        s = (np.arange(n) + .5) / n * 2 - 1
        x, y = np.meshgrid(s, -s)
        z = forward(net, np.stack([x.ravel(), y.ravel()], 1))[-1][:, 0].reshape(n, n)
        one, two, none = (np.array(v.pal.color(q)) for q in ("accent", "light", "field"))
        a = np.abs(z)[..., None] ** 1.5 * .55
        c = none * (1 - a) + np.where(z[..., None] > 0, one, two) * a
        data = np.empty((n, n, 4), np.uint8)
        data[..., :3] = np.round(np.clip(c[..., ::-1], 0, 1) * 255)
        data[..., 3] = 255
        image = cairo.ImageSurface.create_for_data(memoryview(data), cairo.FORMAT_ARGB32, n, n)
        w = self.WIDE + 6
        v.c.save()
        v.c.translate(*v.p(self.RIGHT[0] - w / 2, self.RIGHT[1] - w / 2))
        v.c.scale(w * v.z / n, w * v.z / n)
        v.c.set_source_surface(image, 0, 0)
        v.c.get_source().set_extend(cairo.EXTEND_PAD)
        v.c.rectangle(0, 0, n, n)
        v.c.clip()
        v.c.paint_with_alpha(min(1, v.a))
        v.c.restore()
        image.finish()

    def error(self, v, g, p):
        """The error of each state so far"""
        x0, y0, wide, high = -70.0, 138.0, 138.0, 24.0
        v.path([(x0, y0 - high), (x0, y0), (x0 + wide, y0)], .9, "steel", .9)
        e = self.errors / self.errors.max()
        n = int(g)
        line = [(x0 + wide * k / (len(e) - 1), y0 - high * e[k]) for k in range(n + 1)]
        if n + 1 < len(e):
            f = g - n
            line.append((x0 + wide * g / (len(e) - 1), y0 - high * (e[n] * (1 - f) + e[n + 1] * f)))
        if len(line) > 1:
            v.path(line, 1.6, "accent", 1, cap=True)
        v.spark(*line[-1], .8, .7)


def test():
    q = NeuralNet(dict(what="training"), Rng(5))
    first, last = right(q.x, q.y, q.kept[0]), right(q.x, q.y, q.kept[-1])
    assert first < .8 and last > .985 and q.errors[-1] < .1 * q.errors[0], (first, last)
    # the gradient that is used is the true one: a small step of one weight against it
    r = Rng(3)
    x, y = spirals(r, 20)
    net = [(w.copy(), b.copy()) for w, b in q.kept[10]]
    a = forward(net, x)
    back = (2 * (a[-1][:, 0] - y) / len(y))[:, None] * (1 - a[-1] ** 2)
    for k in (3, 2, 1):
        back = (back @ net[k][0].T) * (1 - a[k] ** 2)
    slope = (a[0].T @ back)[1, 3]
    miss = []
    for e in (1e-5, -1e-5):
        net[0][0][1, 3] += e
        miss.append(((forward(net, x)[-1][:, 0] - y) ** 2).mean())
        net[0][0][1, 3] -= e
    assert abs((miss[0] - miss[1]) / 2e-5 - slope) < 1e-6 + 1e-4 * abs(slope)
    import colors
    import stage
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 64, 52)
    for scheme in ("deep-water", dict(background="FBF3E4", main="B8772E", accent="2F6F8F")):
        v = stage.View(cairo.Context(s), stage.Palette(colors.scheme(scheme)), 32, 26, 0, 0, .17, 1)
        for what in NeuralNet.WHATS:
            q = NeuralNet(dict(what=what), Rng(5))
            for q.seconds in (7.0, 23.0):
                for t in np.linspace(-1, q.seconds + 4, 20):
                    q.draw(v, float(t), .5)
    print(f"neural_net all right: {first:.0%} of the points at first, {last:.0%} in the end")


if __name__ == "__main__":
    test()
