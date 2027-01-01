"""The connections between the concepts, as a sparse matrix of signed 4-bit weights.

  python3 idea_generator/matrix.py          builds associations.bin from concepts.txt, links.txt and answers.jsonl (ask.py)
  python3 idea_generator/matrix.py test     how well hidden links are found again, against simpler guesses

A link takes 20 bits: 13 for the concept it leads to, 3 for its kind, 4 for its weight, -7 to 7. LINKS_MOST links for each concept, so that
the file cannot be larger than 1.5 MB for 5600 concepts. The weights stay integers; the activations are 32-bit floats (associate.py).
"""
import hashlib
import json
import os
import re
import sys

import numpy as np
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = ["kin", "looks", "moves", "sounds", "causes", "feels", "like", "opposite"]     # 3 bits
LINKS_MOST = 100
BITS = 13, 3, 4
MAGIC = b"ASSOC1\0\0"


def path(name):
    return os.path.join(HERE, name)


def read_concepts():
    """([concept], {concept: {families}}, {family: (qualities, members)})"""
    names, families, groups = [], {}, {}
    for line in open(path("concepts.txt"), encoding="utf-8"):
        line = line.strip()
        if line.startswith("## "):
            group, qualities = (x.strip() for x in line[3:].split("|"))
            groups[group] = [q.replace("_", " ") for q in qualities.split()], []
        elif line and line[0] != "#":
            for name in (x.strip() for x in line.split(",")):
                if name not in families:
                    names.append(name)
                families.setdefault(name, set()).add(group)
                groups[group][1].append(name)
    wrong = [f"'{n}' may have only the letters a to z, apostrophe, hyphen and space" for n in names if re.search("[^a-z' -]", n)]
    wrong += [f"the quality '{q}' of '{g}' is in no family itself" for g, (some, _) in groups.items() for q in some if q not in families]
    wrong += [f"{len(names)} concepts are too many: at most {(1 << BITS[0]) - 1}"] if len(names) >= 1 << BITS[0] else []
    if wrong:
        raise SystemExit("concepts.txt: " + "\n              ".join(wrong))
    return names, families, groups


def read_aliases(index):
    """{other spelling: concept} from aliases.txt. A line whose concept is not in the list is left out: tests use short lists."""
    pairs = [line.strip().split(" = ") for line in open(path("aliases.txt"), encoding="utf-8") if " = " in line and line[0] != "#"]
    return {a: b for a, b in pairs if b in index and a not in index}


class Finder:
    """The concept that a free text means, or None"""
    def __init__(self, names):
        self.index = {n: i for i, n in enumerate(names)}
        self.alias = read_aliases(self.index)

    def __call__(self, text):
        text = re.sub(r"[^a-z' -]", "", text.lower()).strip()
        text = re.sub(r"^(a|an|the|to|being|very)\s+", "", text)
        tries = [text, text.replace("-", " ")]
        for end, new in (("ies", "y"), ("es", ""), ("s", ""), ("ing", ""), ("ing", "e"), ("ed", ""), ("ed", "e"), ("y", ""), ("ness", ""), ("ly", "")):
            if text.endswith(end) and len(text) > len(end) + 2:
                tries.append(text[:-len(end)] + new)
                if end in ("ing", "ed") and tries[-1][-1:] == tries[-1][-2:-1]:
                    tries.append(tries[-1][:-1])
        return next((self.index[t] for t in (self.alias.get(t, t) for t in tries) if t in self.index), None)


def meant(kind, words):
    """The words of an answer without those that only say that there is no answer: "none", and "nothing" where it comes first. An opposite may be nothing, and so may what is seen in a vacuum"""
    return [w for n, w in enumerate(words) if w != "none" and (w != "nothing" or n or kind == "opposite")]


def gather(names, groups, answers=True):
    """{(from, to): (weight, kind)}; what the local model has judged replaces what the families only suggest"""
    find, links = Finder(names), {}

    def add(a, b, weight, kind, force=False):
        if a is not None and b is not None and a != b and (force or abs(weight) > abs(links.get((a, b), (0,))[0])):
            links[a, b] = weight, kind
    for group, (qualities, members) in groups.items():
        some = [find.index[m] for m in members]
        for q in qualities:
            for m in some:
                add(m, find.index[q], 3, 0)
        for n, m in enumerate(some):                    # what stands near each other in the list belongs together
            for far, weight in ((1, 3), (2, 2), (3, 1)):
                if n + far < len(some):
                    add(m, some[n + far], weight, 0)
    for i, name in enumerate(names):                     # "clock tower" has to do with a clock and with a tower
        for word in name.split() if " " in name else ():
            if len(word) > 2:
                add(i, find(word), 5, 0)
    lost = {}
    for line in open(path("links.txt"), encoding="utf-8"):
        m = re.fullmatch(r"([^#]+?) ([-=]) (.+)", line.strip())
        if m:
            a, b = find(m[1]), find(m[3])
            for text, x in ((m[1], a), (m[3], b)):
                if x is None:
                    lost[text] = lost.get(text, 0) + 1
            add(a, b, *((6, 6) if m[2] == "=" else (-6, 7)), force=True)
    if answers and os.path.exists(path("answers.jsonl")):
        for line in open(path("answers.jsonl"), encoding="utf-8"):
            row = json.loads(line)
            a = find.index.get(row["concept"])
            if "to" in row:                              # a judged pair, also "no link": 0
                b = find.index.get(row["to"])
                if a is not None and b is not None:
                    links[a, b] = max(-7, min(7, int(row["weight"]))), KINDS.index("like")
                continue
            for kind, words in row["links"].items():
                for place, word in enumerate(meant(kind, words)):
                    b = find(word)
                    if b is None:
                        lost[word] = lost.get(word, 0) + 1
                    k = KINDS.index(kind)
                    add(a, b, (-6 if kind == "opposite" else 6) + (place if kind == "opposite" else -place), k)
    return {k: v for k, v in links.items() if v[0]}, lost


def fingerprint(names):
    """The end of associations.bin: which concepts, in which order"""
    return hashlib.sha256("\n".join(names).encode()).digest()[:16]


def pack(count, links):
    rows = [[] for _ in range(count)]
    for (a, b), (weight, kind) in links.items():
        rows[a].append((-abs(weight), b, weight, kind))
    words, sizes = [], []
    for row in rows:
        row = sorted(sorted(row)[:LINKS_MOST], key=lambda x: x[1])
        sizes.append(len(row))
        words += [b | kind << 13 | (weight & 15) << 16 for _, b, weight, kind in row]
    words = np.array(words, np.uint32)
    bits = (words[:, None] >> np.arange(20, dtype=np.uint32) & 1).astype(np.uint8)
    return MAGIC + np.array([count, len(words)], "<u4").tobytes() + np.array(sizes, np.uint8).tobytes() + np.packbits(bits, axis=None, bitorder="little").tobytes()


def unpack(data):
    """(directed 4-bit weights as a sparse int8 matrix, the kinds in the same order)"""
    assert data[:8] == MAGIC, "associations.bin has another format: run matrix.py"
    count, total = np.frombuffer(data, "<u4", 2, 8)
    sizes = np.frombuffer(data, np.uint8, count, 16)
    bits = np.unpackbits(np.frombuffer(data, np.uint8, offset=16 + int(count)), bitorder="little", count=int(total) * 20).reshape(-1, 20)
    words = bits.astype(np.uint32) @ (1 << np.arange(20, dtype=np.uint32))
    weight = ((words >> 16).astype(np.int8) ^ 8) - 8
    starts = np.concatenate([[0], np.cumsum(sizes, dtype=np.int64)])
    return sp.csr_matrix((weight.astype(np.int8), (words & 8191).astype(np.int32), starts), shape=(count, count)), (words >> 13 & 7).astype(np.uint8)


# families whose members are no things: a sign with "thin" in its name does not show thinness
NO_SHAPES = """changes|motions|textures|colors|sounds|feelings|space and position|time|physics|chemistry|mathematics|language|mind|values|taste and smell|social actions
qualities of character|qualities of things|quantities|abstract relations|actions of hands|actions of the body|work and trades|government and society|money and trade|light and shade|health
stages of life|story elements|people and family|patterns|city and village|materials|animal life|art|books and learning|communication|computing|farm|energy and industry""".replace("\n", "|").split("|")


def drawable(names, families, groups):
    """The concepts that avara's picture "morph" has a shape for"""
    sys.path.append(os.path.dirname(HERE))
    import forms
    import symbols
    qualities = {q for some, _ in groups.values() for q in some}
    right, wrong = ({x.strip() for line in part.split("\n")[1:] for x in line.split(",") if x.strip()} for part in open(path("shapes.txt"), encoding="utf-8").read().split("\n## ")[1:])
    if (right | wrong) - set(names) or right & wrong:
        raise SystemExit("shapes.txt: no concepts, or in both parts: " + ", ".join(sorted((right | wrong) - set(names) | right & wrong)))
    known = {**symbols.DRAWN, **forms.FORMS}
    return [n for n in names if n not in wrong and (n in right or n.replace(" ", "_") in known or n not in qualities and families[n] - set(NO_SHAPES) and symbols.named(n))]


FOLDS, LEAK_TESTED = 10, .3
SAMPLE = 2000                # links by the local model that the test hides


def test():
    """Every link by hand and a sample of those by the local model are hidden once, with their way back, in one of FOLDS parts.
    The rank of the hidden one is among all concepts, also those that are linked rightly (at most LINKS_MOST): so the area is up to 0.02 too low."""
    from associate import Mind
    from rng_path import Rng
    names, _, groups = read_concepts()
    links, _ = gather(names, groups)
    r, fold, ranks = Rng(1), {}, {}
    by_hand = {k for k, (weight, kind) in gather(names, groups, answers=False)[0].items() if kind and weight > 0}
    rest = [k for k, (weight, kind) in links.items() if kind and weight > 0 and k not in by_hand]
    for a, b in sorted(by_hand) + [rest[r.below(len(rest))] for _ in range(SAMPLE)]:
        if (b, a) not in fold and links.get((a, b), (0,))[0] > 0:
            fold[a, b] = r.below(FOLDS)
    for part in range(FOLDS):
        hidden = [k for k, f in fold.items() if f == part]
        gone = set(hidden) | {k[::-1] for k in hidden}
        weights, _ = unpack(pack(len(names), {k: v for k, v in links.items() if k not in gone}))
        sources = sorted({a for a, _ in hidden})
        where = {s: n for n, s in enumerate(sources)}
        start = np.zeros((len(names), len(sources)), np.float32)
        start[sources, range(len(sources))] = 1
        guesses = {"popularity": np.repeat(np.asarray(abs(weights).sum(0)).ravel().astype(np.float32)[:, None], len(sources), 1)}
        for leak in (.5, .3, .15):
            mind = Mind(names, weights, leak=leak)
            x = mind.diffuse(start)
            guesses[f"diffusion, leak {leak}"] = x
            if leak == LEAK_TESTED:
                guesses["  without the degree"] = x * mind.rare[:, None]
                for amount in (.25, .5, .75):
                    guesses[f"  whitened, power {amount}"] = mind.whiten(x, amount)
        for name, x in guesses.items():
            for a, b in hidden:
                col = x[:, where[a]]
                ranks.setdefault(((a, b) in by_hand, name), []).append(float((col > col[b]).mean() + .5 * (col == col[b]).mean()))
        print(f"part {part + 1} of {FOLDS}", flush=True)
    group = None
    for (hand, name), x in sorted(ranks.items(), key=lambda k: not k[0][0]):
        x = np.array(x)
        if hand != group:
            print(f"{len(x)} hidden links {'by hand' if hand else 'by the local model'}; the indented ones with leak {LEAK_TESTED}")
            group = hand
        print(f"  {name:32} area under the curve {1 - x.mean():.3f}   among the best 1 %: {(x < .01).mean():.3f}   best 5 %: {(x < .05).mean():.3f}")


def build():
    names, families, groups = read_concepts()
    links, lost = gather(names, groups)
    data = pack(len(names), links)
    weights, kinds = unpack(data)
    for (a, b), (w, k) in list(links.items())[::997]:
        assert weights[a, b] in (w, 0)
    with open(path("associations.bin.new"), "wb") as f:
        f.write(data + fingerprint(names))
    os.replace(path("associations.bin.new"), path("associations.bin"))
    with open(path("drawable.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(drawable(names, families, groups)) + "\n")
    print(f"{len(names)} concepts, {weights.nnz} links ({(weights.data < 0).sum()} negative), {len(data) / 1e6:.2f} MB; at most {len(names) * LINKS_MOST * 20 / 8e6:.2f} MB")
    print("links by kind:", dict(zip(KINDS, np.bincount(kinds, minlength=8).tolist())))
    if lost:
        print(f"{len(lost)} words are no concepts; the most frequent:", sorted(lost, key=lambda k: -lost[k])[:30])


if __name__ == "__main__":
    test() if sys.argv[1:] == ["test"] else build()
