"""Associative thinking over the matrix of concepts.

  python3 idea_generator/associate.py clock grief          what the two make one think of, and scenes for avara
  python3 idea_generator/associate.py --wild 1 bureaucracy  from 0 (obvious) to 1 (far-fetched); --seed N for another train of thought

The weights are signed 4-bit integers, the activations 32-bit floats. One thought is the sum of the start x and of what it becomes on the way:
  I(x) + II(x) + IIF(x) + IIFF(x) + IIFFF(x) + IIFFFF(x) + IF(x) + IFF(x) + IFFF(x) + F(x) + FF(x) + FFF(x) + x
read from the left: IIF is twice backward, then forward. F is a product with the matrix, normalized by the degrees, and I with its transpose.
Links count in both directions here, so that the matrix is its own transpose and I and F differ only by their noise: with the directions kept
apart, fewer hidden links were found again. After each product:
  whiten     each activation is divided by what the concept gets from everywhere, regularized: clichés lose, particulars gain
  noise      pink over the graph: the same power in each octave of diffusion steps, so that whole regions light up, not only single words;
             it multiplies the activations: added, it would light up concepts that have nothing to do with the start
  normalize  to the length 1, so that each stage counts the same in the sum
--wild sets how much of whitening and noise there is. The products are in Rust (sparse.py).
"""
import argparse
import json
import math
import os

import numpy as np
import scipy.sparse as sp

import matrix
import sparse
from rng_path import Rng
from sparse import normal, unit

LEAK = .3
STEPS = 12                   # of the diffusion
OCTAVES = 5                  # of the pink noise
STAGES = "I II IIF IIFF IIFFF IIFFFF IF IFF IFFF F FF FFF".split()       # each is one product more than the stage without its last letter
FIELDS = 64                  # noises that measure how much of the pink noise each concept gets
RIDGE = .15                  # regularization of the whitening, relative to the mean of the common activation
WHITE = .35, .7              # the power of the whitening at each stage: at wild = 0, and what wild = 1 adds; more would favor odd corners
NOISE = 1.0                  # standard deviation of the logarithm of the activation at each stage, at wild = 1; .75 of it at .5
# avara's own words for how one shape becomes the next, how it moves, and what it is made of; by the concepts that call for them
WAYS = dict(wind="wind scatter dandelion", pile="sand accumulate heap", flow="flow liquid river", whirl="whirl vortex spin", contour="contour line drawing",
            burst="explode burst fireworks", rain="rain drop fall", swallow="black hole swallow vanish")
MOTIONS = dict(breathe="breathe breath sleep", turn="turn rotate orbit", sway="sway tree wind", twist="twist helix spiral", wave="wave ocean ripple", pulse="pulse heartbeat beat",
               swim="swim fish underwater", tilt="tilt balance seesaw", stretch="stretch elastic expand", still="stillness stone silence")
MATTERS = dict(dust="dust sand ash", stars="star night sky sparkle", threads="thread weave yarn", bricks="brick wall building", rings="ring circle ripple", needles="needle spike pine",
               streaks="rain speed comet", shards="glass broken crystal", crosses="cross stitch grid", pearls="pearl bubble dew")


class Mind:
    def __init__(self, names=None, weights=None, leak=LEAK):
        self.names, self.families, _ = matrix.read_concepts()
        if weights is None:
            with open(matrix.path("associations.bin"), "rb") as f:
                data = f.read()
            if not data.endswith(matrix.fingerprint(self.names)):       # (the links are numbers of concepts: the order counts, too)
                raise SystemExit("associations.bin was not made from this concepts.txt: run python3 idea_generator/matrix.py")
            weights, _ = matrix.unpack(data)
        if weights.shape[0] != len(self.names):
            raise SystemExit("the matrix has another number of concepts")
        self.weights, self.leak = weights, leak          # 4-bit integers; only the scales below are floats
        self.find = matrix.Finder(self.names)
        both = (weights.astype(np.int16) + weights.T.astype(np.int16)).tocsr()
        scale = 1 / np.sqrt(np.asarray(abs(both).sum(1)).ravel() + 1.0)
        self.S = (sp.diags(scale) @ both.astype(np.float32) @ sp.diags(scale)).tocsr().astype(np.float32)    # no eigenvalue beyond 1
        self.matrix = sparse.Matrix(both, scale, scale)  # the same, for the products
        self.rare = np.sqrt(scale).astype(np.float32)                       # a hub is near everything, and says nothing; all of the degree divided out would favor odd corners
        common = sparse.Matrix(abs(both), scale, scale).diffuse(np.ones(len(self.names), np.float32), leak, STEPS)      # what each concept gets when all are active
        self.common = common / common.mean() + RIDGE
        self.spread = None                                # of the pink noise, for each concept

    def diffuse(self, start):
        """x <- leak * start + (1 - leak) * S x, a leaky integrator over the graph"""
        return self.matrix.diffuse(start, self.leak, STEPS)

    def whiten(self, x, amount=1.0):
        white = self.common ** -np.float32(amount)
        return x * (white[:, None] if x.ndim > 1 else white)

    def pink(self, rng, count=1):
        """`count` noises, one in each column. With the same variance for every concept: diffusion gathers the noise at the hubs, and think()
        would light them up whatever the start is"""
        size = len(self.names)
        if self.spread is None:                          # measured once, on FIELDS noises of its own; regularized
            power = (self.matrix.octaves(normal(Rng(1), size * FIELDS).reshape(size, FIELDS), OCTAVES) ** 2).mean(1)
            self.spread = np.sqrt(power + .1 * power.mean()).astype(np.float32)
        white = np.stack([normal(rng, size) for _ in range(count)], axis=1)
        return unit(self.matrix.octaves(white, OCTAVES) / self.spread[:, None])

    def think(self, seeds, rng, wild=.5):
        start = np.zeros(len(self.names), np.float32)
        start[seeds] = 1 / math.sqrt(len(seeds))
        amount = WHITE[0] + WHITE[1] * wild
        noise = np.exp(np.float32(wild * (2 - wild) * NOISE * math.sqrt(len(start))) * self.pink(rng, len(STAGES)))
        at, total = {"": start}, unit(self.whiten(start, amount))
        for k, stage in enumerate(STAGES):
            at[stage] = unit(self.whiten(self.matrix @ at[stage[:-1]], amount) * noise[:, k])
            total = total + at[stage]
        return unit(total)

    def surprises(self, seeds, x, count=8, only=None):
        """The strongest that are not linked to the seeds already, and not all from one corner"""
        near = set(seeds)
        for s in seeds:
            near |= set(self.weights[s].indices) | set(self.weights[:, s].nonzero()[0])
        words = {w for s in seeds for w in self.names[s].split()}
        out, crowd = [], {}
        for i in np.argsort(-x):
            f = min(self.families[self.names[i]])
            if i in near or words & set(self.names[i].split()) or only is not None and self.names[i] not in only:
                continue
            if x[i] <= 0 or crowd.get(f, 0) >= 2 or self.families[self.names[i]] & set().union(*(self.families[self.names[s]] for s in seeds)):
                continue
            crowd[f] = crowd.get(f, 0) + 1
            out.append(int(i))
            if len(out) == count:
                break
        return out

    def link(self, a, b):
        """How strongly a leads to b over other concepts, two steps far"""
        return float((self.S[a] @ self.S[:, b]).sum() + self.S[a, b])

    def bridge(self, a, b, count=3):
        """What two concepts have in common: where the diffusions from both meet, less what is common to all"""
        start = np.zeros((len(self.names), 2), np.float32)
        start[a, 0] = start[b, 1] = 1
        x = np.maximum(0, self.whiten(self.diffuse(start), .5))
        x[[a, b]] = 0
        x *= self.rare[:, None]
        both = np.sqrt(x[:, 0] * x[:, 1])
        return [int(i) for i in np.argsort(-both)[:count] if both[i] > 0]

    def stand_in(self, seeds, can, *others):
        """A seed that can be drawn; else the nearest concept that can: bureaucracy is drawn as a labyrinth"""
        for s in seeds:
            if self.names[s] in can and s not in others:
                return s
        start = np.zeros(len(self.names), np.float32)
        start[seeds] = 1
        x = self.diffuse(start) * self.rare
        return next(int(i) for i in np.argsort(-x) if self.names[i] in can and i not in others)

    def pick(self, table, x):
        def score(words):
            some = [self.find(w) for w in words.split()]
            some = [i for i in some if i is not None]
            return sum(float(x[i]) for i in some) / max(1, len(some))
        return max(table, key=lambda k: score(table[k]))

    def scene(self, *shapes):
        """A scene for avara's picture "morph": each shape becomes the next"""
        start = np.zeros(len(self.names), np.float32)
        start[list(shapes)] = 1
        x = self.whiten(self.diffuse(start), .5)
        return dict(picture="morph", **{"with": dict(shapes=[self.names[i] for i in shapes], way=self.pick(WAYS, x), motion=self.pick(MOTIONS, x), matter=self.pick(MATTERS, x))})


def scene_of(mind, seeds, middle, can):
    """One start becomes what it brings to mind. With two starts that lies between them: robot, scarecrow, garden"""
    first = mind.stand_in(seeds[:1] if len(seeds) == 2 else seeds, can, middle)
    return mind.scene(first, middle, *([mind.stand_in(seeds[1:], can, middle, first)] if len(seeds) == 2 else []))


def seeds_in(mind, text):
    """The concepts that a text speaks of; the longest names first"""
    words, out = [w.strip(",.;:'") for w in text.lower().split()], []
    most = max(len(name.split()) for name in mind.names)
    n = 0
    while n < len(words):
        for size in range(most, 0, -1):
            i = mind.find(" ".join(words[n:n + size])) if n + size <= len(words) and (size > 1 or len(words[n]) > 3) else None
            if i is not None:
                out.append(i)
                n += size
                break
        else:
            parts = words[n].split("-")                      # ("x-ray" is a concept; "mushroom-knight" is none, but two)
            words[n:n + 1] = parts if len(parts) > 1 else []
    return list(dict.fromkeys(out))


def read_drawable():
    return set(open(matrix.path("drawable.txt"), encoding="utf-8").read().split("\n"))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("concepts", nargs="+")
    p.add_argument("--wild", type=float, default=.5)
    p.add_argument("--seed", type=int, default=1)
    o = p.parse_args()
    if not 0 <= o.wild <= 1:
        p.error("--wild is from 0 to 1")
    mind = Mind()
    seeds = [mind.find(c) for c in o.concepts]
    if None in seeds:
        raise SystemExit("not a concept: " + ", ".join(c for c, s in zip(o.concepts, seeds) if s is None))
    rng = Rng(o.seed)
    x = mind.think(seeds, rng, o.wild)
    print("thinks of:")
    for i in mind.surprises(seeds, x, 10):
        print(f"  {mind.names[i]:24} by way of {', '.join(mind.names[k] for k in mind.bridge(seeds[0], i))}")
    print("scenes for avara (story.json):")
    can = read_drawable()
    for i in mind.surprises(seeds, x, 3, can):
        print("  " + json.dumps(scene_of(mind, seeds, i, can)))


if __name__ == "__main__":
    main()
