"""Chains of causes: what follows from a concept after exactly n steps, what leads to it, and how one leads to another.

  python3 idea_generator/chains.py from drought            what follows after --steps links (4)
  python3 idea_generator/chains.py to war                  the same backwards: what leads here
  python3 idea_generator/chains.py between bell love       from one to the other, in 1 to --steps links
  python3 idea_generator/chains.py from rain --white 1     from 0 (obvious) to 1 (odd corners); --top N for more of them
  python3 idea_generator/chains.py test                    against a full search on small matrices

Only direct links are used, from causes.txt and answers.jsonl. Those that causality.py derives are left out: with them a second step might really be the fourth.

A link of strength w (1 to 7) counts as w / 8, and a chain as the product of its links. This is a score, not a probability. Everything leads to memory and change, so
each step is multiplied by (r / (r + g)) ** white: g is what the concept receives from everywhere, r the mean of g (regularized whitening, as in associate.py).

`causes` can be chained; the other kinds (enables, blocks ...) stand only as the last link. A concept occurs only once in a chain. The search keeps the KEEP best chains to
each concept at each step: O(steps * KEEP * links) in time. Nothing here judges the meaning: "wisdom > lead > poison" is a chain, too.
"""
import argparse
import itertools
import math

import causality
import matrix
from rng_path import Rng

KEEP = 30
FULL = 8                     # strength / FULL, so that the strongest link (7) still fades
CAUSES = causality.KIND_ID["causes"]


def direct(names):
    """{(from, to): (kind, strength)}, merged as causality.build() does it: by hand wins a tie"""
    find = matrix.Finder(names)
    links = causality.read_mined(names, find)
    for pair, (kind, w) in causality.read_causes(names, find)[0].items():
        if pair not in links or w >= links[pair][1]:
            links[pair] = kind, w
    return links


class Chains:
    def __init__(self, count, links, white=.5, keep=KEEP):
        self.links, self.keep = links, keep
        got = [0.0] * count
        for (a, b), (kind, w) in links.items():
            if kind == CAUSES:
                got[b] += w / FULL
        some = [g for g in got if g]
        r = sum(some) / len(some) if some else 1.0
        self.next, self.before = {}, {}
        for (a, b), (kind, w) in links.items():
            p = w / FULL * (r / (r + got[b])) ** white
            self.next.setdefault(a, []).append((b, kind, p))
            self.before.setdefault(b, []).append((a, kind, p))

    def grow(self, begin, steps, back=False):
        """For n = 1 .. steps: {concept at the other end: [(score, chain)], best first}. Chains are always written from cause to effect."""
        table = self.before if back else self.next
        open_, found = {begin: [(1.0, (begin,))]}, []       # open_: chains that can go on
        for n in range(1, steps + 1):
            new, done = {}, {}
            for u, some in open_.items():
                for v, kind, p in table.get(u, ()):
                    grown = [(s * p, (v,) + c if back else c + (v,)) for s, c in some if v not in c]
                    if not grown:
                        continue
                    if kind == CAUSES:
                        new.setdefault(v, []).extend(grown)
                        done.setdefault(v, []).extend(grown)
                    elif n == 1 or not back:                 # another kind is the last link of the chain: backwards that is the first step
                        done.setdefault(v, []).extend(grown)
                        if back:
                            new.setdefault(v, []).extend(grown)
            open_ = {v: self.best(some) for v, some in new.items()}
            found.append({v: self.best(some) for v, some in done.items()})
        return found

    def best(self, some):
        return sorted(some, key=lambda x: (-x[0], x[1]))[:self.keep]

    def score(self, chain):
        """Of a chain that is given; None if it is not allowed"""
        s = 1.0
        for n, (a, b) in enumerate(zip(chain, chain[1:])):
            hit = next(((kind, p) for v, kind, p in self.next.get(a, ()) if v == b), None)
            if hit is None or hit[0] != CAUSES and n < len(chain) - 2:
                return None
            s *= hit[1]
        return s


def varied(some, top):
    """The best first; of chains that share more than half of their concepts only the best stays, the common ends not counted"""
    some = sorted(some, key=lambda x: (-x[0], x[1]))
    common = set.intersection(*(set(c) for _, c in some)) if len(some) > 1 else set()
    taken = []
    for s, c in some:
        own = set(c) - common
        if all(2 * len(own & set(d)) <= max(len(own), len(set(d) - common)) for _, d in taken):
            taken.append((s, c))
            if len(taken) == top:
                break
    return taken


def text(chain, names, links):
    out = names[chain[0]]
    for a, b in zip(chain, chain[1:]):
        kind = links[a, b][0]
        out += (" > " if kind == CAUSES else f" -{causality.KINDS[kind]}-> ") + names[b]
    return out


def show(way, begin, end, steps, white, top):
    names, _, _ = matrix.read_concepts()
    find, links = matrix.Finder(names), direct(names)

    def concept(word):
        at = find(word)
        if at is None:
            raise SystemExit(f"'{word}' is no concept: see names.txt")
        return at
    a = concept(begin)
    chains = Chains(len(names), links, white)
    found = chains.grow(a, steps, way == "to")
    if way == "between":
        b = concept(end)
        if a == b:
            raise SystemExit("two different concepts, please")
        some = [x for level in found for x in level.get(b, ())]
        title = f"from {names[a]} to {names[b]}, in up to {steps} steps"
    else:
        some = [level[0] for level in found[-1].values()]          # the best chain to each end
        title = f"{'what leads to' if way == 'to' else 'what follows from'} {names[a]}, {steps} step{'s' * (steps > 1)}: {len(some)} concepts"
    print(title)
    for s, c in varied(some, top):
        far = c[0] if way == "to" else c[-1]
        soonest = next(n for n, level in enumerate(found, 1) if far in level)
        short = f"   (also in {soonest})" if soonest < len(c) - 1 else ""
        print(f"  {s:.4f}  {text(c, names, links)}{short}")
    if not some:
        print("  (nothing)")


def test():
    r = Rng(1)
    count, tried, missed = 7, 0, 0
    for case in range(60):
        links = {(a, b): (CAUSES if r.uniform() < .8 else 1 + r.below(6), 1 + r.below(7))
                 for a in range(count) for b in range(count) if a != b and r.uniform() < .45}
        if not links:
            continue
        full, small = Chains(count, links, r.uniform(), 10 ** 6), None
        small = Chains(count, links, .5, 3)
        for steps in (1, 2, 3, 4):
            want = {}
            for c in itertools.permutations(range(count), steps + 1):
                s = full.score(c)
                if s is not None:
                    want[c] = s
            for back in (False, True):
                got = {}
                for a in range(count):
                    for some in full.grow(a, steps, back)[-1].values():
                        for s, c in some:
                            assert c not in got, "a chain was found twice"
                            assert c[-1 if back else 0] == a
                            got[c] = s
                assert got.keys() == want.keys(), (case, steps, back, got.keys() ^ want.keys())
                assert all(math.isclose(got[c], want[c]) for c in got)
            for a in range(count):                                 # how often a narrow search misses the best
                best = {}
                for c in want:
                    if c[0] == a:
                        best[c[-1]] = max(best.get(c[-1], 0), small.score(c))
                narrow = small.grow(a, steps)[-1]
                for b, s in best.items():
                    tried += 1
                    missed += b not in narrow or not math.isclose(narrow[b][0][0], s)
    print(f"equal to the full search, forwards and backwards; keeping only 3 chains misses the best in {missed} of {tried}")

    names, _, _ = matrix.read_concepts()
    links = direct(names)
    chains, wide = Chains(len(names), links), Chains(len(names), links, keep=10 * KEEP)
    tried = missed = 0
    starts = sorted({a for a, _ in links})
    for _ in range(40):
        a = starts[r.below(len(starts))]
        for few, many in zip(chains.grow(a, 5), wide.grow(a, 5)):
            assert few.keys() <= many.keys()
            for b, some in many.items():
                tried += 1
                missed += b not in few or not math.isclose(few[b][0][0], some[0][0])
            for some in few.values():
                for s, c in some:
                    assert len(set(c)) == len(c) and math.isclose(s, chains.score(c))
        for b, some in chains.grow(a, 3)[-1].items():              # the mirror
            other = chains.grow(b, 3, True)[-1]
            assert math.isclose(other[a][0][0], some[0][0]), (names[a], names[b])
    print(f"{len(links)} direct links: keeping {KEEP} instead of {10 * KEEP} misses the best in {missed} of {tried}; backwards finds the same as forwards")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("way", choices=["from", "to", "between", "test"])
    p.add_argument("concept", nargs="*", help="one, or two for between; quotes around a name of several words")
    p.add_argument("--steps", type=int, default=4)
    p.add_argument("--white", type=float, default=.5)
    p.add_argument("--top", type=int, default=10)
    args = p.parse_args()
    if args.way == "test":
        return test()
    if len(args.concept) != (2 if args.way == "between" else 1):
        p.error("between needs two concepts, from and to need one")
    if args.steps < 1 or args.top < 1 or not 0 <= args.white <= 1:
        p.error("--steps and --top begin at 1, --white is from 0 to 1")
    show(args.way, args.concept[0], args.concept[-1], args.steps, args.white, args.top)


if __name__ == "__main__":
    main()
