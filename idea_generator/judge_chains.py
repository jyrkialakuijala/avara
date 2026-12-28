"""Lets the local AI model judge chains of causes (chains.py): does a word keep its meaning, and does the end still follow from the beginning?

  python3 idea_generator/judge_chains.py trial [--chains 50] [--seed 1]     can the model judge at all? A quarter of the chains are broken on purpose
  python3 idea_generator/judge_chains.py about breath reed silence          chains from these themes and between them, the judged best first
  python3 idea_generator/judge_chains.py report                             the result of the last trial
  python3 idea_generator/judge_chains.py test                               without the model

Three kinds of question. Joints, for A > B > C: is B the same thing in both links (same), and does A bring about C by way of B (follows)? Wholes: does the end follow
from the beginning (holds), and one sentence that tells it. Fresh: would it make somebody see the first thing in a new way? The first two only throw out nonsense: chains
below ENOUGH points of 14 (follows of the weakest joint + holds). Those that are left are ordered by fresh; ordered by the others, "a drum makes a sound" would win. All marks are from 0 to 7. In a broken chain one concept in the middle was exchanged by chance; the model is
not told. Everything is asked twice, in another order: a mark that changes much from one time to the other is worth little.

The model repeats each chain in its answer, and its marks count for that one. Numbers do not work: asked for lines 1 to 20 it answered 26 to 45, and marks went to other chains.
The answers are kept in judged.jsonl, by name, and never asked again. The model is asked through ask.py, and so only while nothing else waits for it.
"""
import argparse
import json
import os
import re
import time

import ask
import chains
import matrix
from rng_path import Rng

KEPT, TRIAL, BEST = matrix.path("judged.jsonl"), matrix.path("out/judge-trial.json"), matrix.path("out/best-chains.json")
STEPS, JOINTS, WHOLES, ROUNDS, BROKEN = 4, 20, 8, 2, 4           # one chain in BROKEN is broken
ENOUGH = 4
JOINT = """Each line is A > B > C and claims: A directly brings about B, and B directly brings about C.
Give two marks from 0 to 7 for each line.
same: is B the same thing, in the same sense of the word, in both steps? 7: yes. 0: B changes its meaning, as in wisdom > lead > poison (to lead, then the metal).
follows: does A really bring about C by way of B? 7: yes, clearly. 4: sometimes. 0: no, or the words only belong to the same subject, as in snowflake > winter > skiing.
Be strict. Answer with one line for each: the same line again, then same and follows. As "wisdom > lead > poison | 0 1". No other text.

{lines}"""
WHOLE = """Each line is a chain in which every step claims to bring about the next.
For each line give a mark from 0 to 7: does the last one still follow from the first by way of all that stands between? 7: yes, a good short story of cause and effect.
4: possible. 0: it breaks somewhere, because a step is wrong or a word changes its meaning. Be strict.
Then tell the chain in one plain sentence of at most 25 words; if that cannot be done honestly, write a minus sign.
Answer with one line for each: the same chain again, the mark, the sentence. As "rain > flood > ruin | 6 | sentence". No other text.

{lines}"""
FRESH = """Each line is a chain in which every step brings about the next. We look for ideas for short poetic films.
Give each a mark from 0 to 7: would it make somebody see the first thing in a new way? 7: a surprise that one understands at once, and wants to see. 4: nice.
0: everybody knows it already (drum > sound > hearing), or it is only abstract words (emotion > reaction > consequence). Use the whole range; most get 0 to 3.
Answer with one line for each: the same chain again, then the mark. As "rain > flood > ruin | 1". No other text.

{lines}"""


def write(chain):
    return " > ".join(chain)


def parts(chain):
    return [write(chain[n:n + 3]) for n in range(len(chain) - 2)]


def shuffled(some, rng):
    some = list(some)
    for n in range(len(some) - 1, 0, -1):
        k = rng.below(n + 1)
        some[n], some[k] = some[k], some[n]
    return some


def rows_of(text, lines):
    """[(line, [the fields after it])] for each chain that was asked for and comes back word for word"""
    out = []
    for row in text.splitlines():
        chain, *rest = (x.strip() for x in row.strip().strip("|").split("|"))
        chain = re.sub(r"\s*>\s*", " > ", chain.strip("*`\"- ").lower())
        chain = re.sub(r"^\d+\s*[.:)]\s*", "", chain)
        if chain in lines and rest:
            out.append((chain, rest))
    return out


def read_joints(text, lines):
    some = ((line, re.fullmatch(r"([0-7])[\s,|/]+([0-7])", " ".join(rest))) for line, rest in rows_of(text, lines))
    return {line: dict(same=int(m[1]), follows=int(m[2])) for line, m in some if m}


def read_wholes(text, lines):
    return {line: dict(holds=int(rest[0]), told=" ".join(rest[1:])) for line, rest in rows_of(text, lines) if re.fullmatch("[0-7]", rest[0]) and rest[1:]}


def read_fresh(text, lines):
    return {line: dict(fresh=int(rest[0])) for line, rest in rows_of(text, lines) if re.fullmatch("[0-7]", rest[0])}


def kept():
    """{(kind, chain, round): marks}"""
    if not os.path.exists(KEPT):
        return {}
    return {(r["kind"], r["chain"], r["round"]): r for r in map(json.loads, open(KEPT, encoding="utf-8"))}


def judge(some, rng):
    """Asks what is not known yet about these chains"""
    known, todo = kept(), []
    for turn in range(ROUNDS):
        for kind, items, size, form, reader in (
                ("joint", dict.fromkeys(p for c in some for p in parts(c)), JOINTS, JOINT, read_joints),
                ("whole", dict.fromkeys(write(c) for c in some), WHOLES, WHOLE, read_wholes),
                ("fresh", dict.fromkeys(write(c) for c in some), WHOLES, FRESH, read_fresh)):
            left = shuffled([x for x in items if (kind, x, turn) not in known], rng)
            todo += [(kind, turn, left[n:n + size], form, reader) for n in range(0, len(left), size)]
    begun, bad = time.time(), 0
    for n, (kind, turn, lines, form, reader) in enumerate(todo, 1):
        try:
            got = reader(ask.ask(form.format(lines="\n".join(lines))), lines)
        except RuntimeError as e:
            print("  no answer:", e, flush=True)
            got = {}
        bad = 0 if got else bad + 1
        if bad == 3:
            raise SystemExit("three useless answers in a row: stopped")
        with open(KEPT, "a", encoding="utf-8") as f:
            f.write("".join(json.dumps(dict(kind=kind, chain=x, round=turn, **marks), ensure_ascii=False) + "\n" for x, marks in got.items()))
        ask.progress(begun, n, len(todo), f"{kind}s: {len(got)} of {len(lines)} answered")


def draw(count, seed):
    """[(chain, broken)]: the best chain of STEPS links from concepts drawn by chance"""
    names, _, _ = matrix.read_concepts()
    links = chains.direct(names)
    search, rng, some = chains.Chains(len(names), links), Rng(seed), []
    middles = sorted({b for _, b in links} & {a for a, _ in links})
    for a in shuffled(sorted({a for a, _ in links}), rng):
        ends = [level[0] for level in search.grow(a, STEPS)[-1].values()]
        if ends:
            chain, broken = list(max(ends)[1]), len(some) % BROKEN == BROKEN - 1
            while broken:
                at, new = 1 + rng.below(STEPS - 1), middles[rng.below(len(middles))]
                if new not in chain and (chain[at - 1], new) not in links and (new, chain[at + 1]) not in links:
                    chain[at] = new
                    break
            some.append(([names[x] for x in chain], broken))
        if len(some) == count:
            break
    return some


def about(words, count):
    """[(chain, False)]: in turn for each theme the best chains that begin there, and the best from each theme to each other one"""
    names, _, _ = matrix.read_concepts()
    find, links = matrix.Finder(names), chains.direct(names)
    lost = [w for w in words if find(w) is None]
    if lost:
        print("no concepts:", ", ".join(lost))
    themes = list(dict.fromkeys(find(w) for w in words if find(w) is not None))
    lists = [[], []]                                            # alone and between, each a list of lists
    for white in (.5, 1):
        search = chains.Chains(len(names), links, white)
        for a in themes:
            found = search.grow(a, 5)
            lists[0].append(chains.varied([level[0] for level in found[2].values()] + [level[0] for level in found[3].values()], 6))
            for b in themes:
                ways = [x for level in found[1:] for x in level.get(b, ())]
                if ways:
                    lists[1].append(chains.varied(ways, 1))
    out = {}
    for some, share in zip(lists, (count // 2, count)):         # first those that begin at a theme, then those between, best first
        flat = [x for place in range(6) for x in sorted((s[place] for s in some if len(s) > place), key=lambda x: (-x[0], x[1]))]
        for _, c in flat:
            if len(out) >= share:
                break
            out[c] = None
    return [([names[x] for x in c], False) for c in out]


def curve(good, bad):
    """The chance that a good one has the higher mark: 0.5 is guessing"""
    return sum((g > b) + (g == b) / 2 for g in good for b in bad) / (len(good) * len(bad)) if good and bad else float("nan")


def report(some):
    known, rows, twice = kept(), [], dict(same=[], follows=[], holds=[], fresh=[])

    def mark(kind, chain, field):
        got = [known[kind, chain, t][field] for t in range(ROUNDS) if (kind, chain, t) in known]
        if len(got) == 2:
            twice[field].append(abs(got[0] - got[1]))
        return sum(got) / len(got) if got else None
    for chain, broken in some:
        same, follows = ([mark("joint", p, f) for p in parts(chain)] for f in ("same", "follows"))
        holds = mark("whole", write(chain), "holds")
        fresh = mark("fresh", write(chain), "fresh")
        if holds is None or fresh is None or None in same or None in follows:
            continue
        told = next((known["whole", write(chain), t]["told"] for t in range(ROUNDS) if ("whole", write(chain), t) in known), "")
        rows.append(dict(chain=chain, broken=broken, same=min(same), follows=min(follows), holds=holds, fresh=fresh, told=told, both=min(follows) + holds))
    print(f"{len(rows)} chains with all marks, {sum(r['broken'] for r in rows)} of them broken")
    for field in ("same", "follows", "holds", "both", "fresh"):
        good, bad = ([r[field] for r in rows if r["broken"] == b] for b in (False, True))
        again = f", twice the same question: {sum(twice[field]) / len(twice[field]):.1f} apart" if twice.get(field) else ""
        against = f", broken {sum(bad) / len(bad):.1f}, told apart {curve(good, bad):.2f}" if bad and good else ""
        print(f"{field:8} real {sum(good) / max(1, len(good)):.1f}{against}{again}")
    left = sorted((r for r in rows if r["both"] >= ENOUGH), key=lambda r: (-r["fresh"], -r["both"]))
    print(f"{len(left)} are left with {ENOUGH} points or more, {sum(r['broken'] for r in left)} of them broken; the freshest first\nfresh both same")
    for r in left + [None] + sorted((r for r in rows if r["both"] < ENOUGH), key=lambda r: -r["fresh"]):
        print("thrown out:" if r is None else f"{r['fresh']:4.1f} {r['both']:4.1f} {r['same']:4.1f}  {'BROKEN  ' if r['broken'] else ''}{write(r['chain'])}   | {r['told']}")
    return left


def test():
    lines = ["a > b > c", "b > c > d"]
    assert read_joints("a > b > c | 6 4\n**B>c > d** | 0 | 7\na > c > d | 1 1\nnoise 5", lines) == {lines[0]: dict(same=6, follows=4), lines[1]: dict(same=0, follows=7)}
    assert read_wholes("2. a > b > c | 5 | Rain falls.\nb > c > d | 9 | no", lines) == {lines[0]: dict(holds=5, told="Rain falls.")}
    assert read_fresh("| b > c > d | 6 |", lines) == {lines[1]: dict(fresh=6)}
    assert parts(list("abcde")) == ["a > b > c", "b > c > d", "c > d > e"]
    assert curve([2, 3], [1, 1]) == 1 and curve([1], [1]) == .5
    some = draw(20, 3)
    assert some == draw(20, 3) and sum(b for _, b in some) == 5 and all(len(set(c)) == STEPS + 1 for c, _ in some)
    print("judge all right")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("way", choices=["trial", "about", "report", "test"])
    p.add_argument("theme", nargs="*")
    p.add_argument("--chains", type=int, default=50)
    p.add_argument("--seed", type=int, default=1)
    args = p.parse_args()
    if args.way == "test":
        return test()
    if args.way == "trial":
        some = draw(args.chains, args.seed)
        os.makedirs(os.path.dirname(TRIAL), exist_ok=True)
        with open(TRIAL, "w", encoding="utf-8") as f:
            json.dump(some, f)
        judge([c for c, _ in some], Rng(args.seed + 1000))
    elif args.way == "about":
        some = about(args.theme, args.chains)
        judge([c for c, _ in some], Rng(args.seed + 1000))
    else:
        some = json.load(open(TRIAL, encoding="utf-8"))
    left = report(some)
    if args.way == "about":
        with open(BEST, "w", encoding="utf-8") as f:
            json.dump(left, f, indent=1)
        print("kept for storyboard.py:", os.path.relpath(BEST))


if __name__ == "__main__":
    main()
