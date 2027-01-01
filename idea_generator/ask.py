"""Lets the local AI model fill the matrix, while nothing else waits for it. What it says is kept in answers.jsonl; it can be stopped and started again.

  python3 idea_generator/ask.py links [--most N]     for each concept what it looks like, moves like, sounds like, causes ...   (about 210 questions)
  python3 idea_generator/ask.py judge [--most N]     then: pairs that the algebra expects but nobody has named, to be judged from -7 to 7
  python3 idea_generator/ask.py show                 how far it is

It needs two programs: batchli, which says if the model is free, and pi with the model MODEL.
After "judge" the matrix is built again and proposes other pairs: that is the iteration. Every pair is asked only once, also a rejected one.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import time

import numpy as np

import matrix
from rng_path import Rng

MODEL = ["pi", "-p", "--model", "llama.cpp/unsloth/Qwen4-35B-A3B-GGUF:IQ4_XS", "--no-tools", "--no-session", "--no-context-files", "--thinking", "off"]
OUT = matrix.path("answers.jsonl")
TOGETHER, PAIRS = 25, 60
LOOK, TELL = 30, 60                  # s
LINKS = """You help to fill a matrix of associations between concepts, for abstract animated films and music. For each concept below write one line:

concept | looks: 4 words | moves: 3 words | sounds: 2 words | causes: 3 words | feels: 2 words | like: 5 words | opposite: 1 word

- looks: things and forms with the same visible shape or surface. moves: things or motions that move in the same way. sounds: what it sounds like.
- causes: what it leads to. feels: the emotion that goes with it.
- like: far-fetched but true visual analogies from quite another field, the best first, as neuron: tree, or murmuration: smoke.
- Each word is one plain English dictionary word (a noun if possible, in the singular), no names, no explanations. Leave out what does not fit: write nothing after its colon.
- Never repeat the concept itself. Keep the spelling of the concept. Answer with the {n} lines only.

EXAMPLE
{example}

CONCEPTS
{concepts}"""
EXAMPLES = ("umbrella | looks: mushroom, dome, jellyfish, tent | moves: open, fold, bloom | sounds: rain, flap | causes: shelter, shadow, dry | feels: comfort, calm | like: jellyfish, parachute, flower, bat, cupola | opposite: bowl",
            "ladder | looks: rail, comb, fence, spine | moves: climb, lean, rise | sounds: creak, step | causes: height, view, fall | feels: courage, fear | like: staircase, zipper, scale, career, railway | opposite: pit")
JUDGE = """Judge how strongly two concepts belong together in the imagination: by shape, movement, sound, cause, feeling or a good visual analogy.
7: a striking or very close connection. 4: clear. 1: weak. 0: none. -7: opposites that exclude each other. Be strict: most pairs of a random list get 0.
Answer with one line for each pair, the number of the pair and the score, as "12: 4". No other text.

{pairs}"""


def free():
    """Nobody else waits for the model, and nobody uses it"""
    done = subprocess.run(["batchli", "status"], capture_output=True, text=True, timeout=60)
    m = re.search(r"^ai=running=(\d+) waiting=(\d+)", done.stdout, re.M)
    if done.returncode or not m:
        raise SystemExit("batchli does not answer: systemctl --user status batchlid")
    return m[1] == m[2] == "0"


def ask(text):
    for name in ("batchli", MODEL[0]):
        if not shutil.which(name):
            raise SystemExit(f"{name} is not installed: ask.py asks the local model {MODEL[3]} through pi, when batchli says that it is free")
    told = 0.0
    while not free():
        if time.time() - told > 1800:
            told = time.time()
            print(time.strftime("%H:%M"), "the model is busy with other work: waiting", flush=True)
        time.sleep(LOOK)
    done = subprocess.run([*MODEL, text], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if done.returncode:
        raise RuntimeError((done.stderr or done.stdout)[-400:])
    return done.stdout


def answers():
    if not os.path.exists(OUT):
        return []
    return [json.loads(x) for x in open(OUT, encoding="utf-8")]


def keep(rows):
    with open(OUT, "a", encoding="utf-8") as f:
        f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def read_links(text, asked):
    """Only lines of concepts that were asked for; unknown fields are ignored. A line with fewer than 3 filled fields counts only if it is whole: all fields are named"""
    rows = {}
    for line in text.splitlines():
        name, *parts = (x.strip() for x in line.strip().strip("*-` ").split("|"))
        name = name.strip("*` ").lower()
        if name not in asked or not parts:
            continue
        links, named = {}, set()
        for part in parts:
            kind, _, words = part.partition(":")
            kind = kind.strip("*` ").lower()
            named.add(kind)
            words = [w.strip().lower() for w in words.split(",")]
            words = [w for w in words if re.fullmatch(r"[a-z][a-z' -]{1,30}", w) and w != name]
            if kind in matrix.KINDS[1:] and words:
                links[kind] = list(dict.fromkeys(words))[:6]
        if len(links) >= 3 or links and named >= set(matrix.KINDS[1:]):
            rows[name] = dict(concept=name, links=links)
    return list(rows.values())


def progress(begun, done, of, more):
    used = time.time() - begun
    print(f"{done}/{of} questions, {used:.0f} s used, about {used / done * (of - done):.0f} s left; {more}", flush=True)


def run(questions, more):
    """questions: [(text, reader)]; a question that fails is asked again at the next start"""
    begun, bad = time.time(), 0
    for n, (text, reader) in enumerate(questions, 1):
        try:
            rows = reader(ask(text))
        except RuntimeError as e:
            print("  no answer:", e, flush=True)
            rows = []
        bad = 0 if rows else bad + 1
        if bad == 5:
            raise SystemExit("five useless answers in a row: stopped")
        keep(rows)
        progress(begun, n, len(questions), more(rows))


def links(most):
    names, _, _ = matrix.read_concepts()
    known = {r["concept"] for r in answers() if "links" in r}
    left = [n for n in names if n not in known]
    r = Rng(len(known))
    for n in range(len(left) - 1, 0, -1):                # in random order: an early stop leaves a fair sample, and the model does not copy from line to line
        k = r.below(n + 1)
        left[n], left[k] = left[k], left[n]
    find, count = matrix.Finder(names), [len(known), 0, 0]

    def more(rows):
        count[0] += len(rows)
        words = [w for x in rows for some in x["links"].values() for w in some]
        count[1] += len(words)
        count[2] += sum(find(w) is not None for w in words)
        return f"{count[0]} of {len(names)} concepts, {count[2] / max(1, count[1]):.0%} of the words are concepts"
    parts = [left[n:n + TOGETHER] for n in range(0, len(left), TOGETHER)][:most]
    example = lambda p: next(x for x in EXAMPLES if x.split(" |")[0] not in p)      # (else its answer would be copied)
    run([(LINKS.format(n=len(p), example=example(p), concepts="\n".join(p)), lambda text, p=p: read_links(text, set(p))) for p in parts], more)


def expected(mind, count, asked, rng):
    """Pairs with a strong association over other concepts and no link of their own. A third of the choice is by chance among the good ones."""
    size, best = len(mind.names), []
    linked = (abs(mind.weights) + abs(mind.weights.T)).tocsr()
    for at in range(0, size, 512):
        start = np.zeros((size, min(512, size - at)), np.float32)
        start[np.arange(at, at + start.shape[1]), np.arange(start.shape[1])] = 1
        x = mind.whiten(mind.diffuse(start), .5) * mind.rare[:, None] * mind.rare[at:at + start.shape[1]]
        x[linked[at:at + start.shape[1]].T.toarray() != 0] = 0
        for col in range(start.shape[1]):
            a = at + col
            taken = 0
            for b in a + 1 + np.argsort(-x[a + 1:, col]):    # the 12 best of those that may be asked: were the 12 best taken first, old pairs would hide the new ones
                if taken == 12 or x[b, col] <= 0:
                    break
                if (mind.names[a], mind.names[b]) not in asked and not mind.families[mind.names[a]] & mind.families[mind.names[b]]:
                    best.append((float(x[b, col]) * (1 + rng.uniform()), a, int(b)))
                    taken += 1
    return [(mind.names[a], mind.names[b]) for _, a, b in sorted(best, reverse=True)[:count]]


def judge(most):
    from associate import Mind
    matrix.build()
    asked = {(r["concept"], r["to"]) for r in answers() if "to" in r}
    pairs = expected(Mind(), (40 if most is None else most) * PAIRS, asked, Rng(len(asked)))

    def reader(text, part):
        found = {int(a): int(b) for a, b in re.findall(r"^\W*(\d+)\W*:\s*(-?\d+)\W*$", text, re.M)}
        return [dict(concept=a, to=b, weight=found[n]) for n, (a, b) in enumerate(part, 1) if -7 <= found.get(n, 99) <= 7]
    parts = [pairs[n:n + PAIRS] for n in range(0, len(pairs), PAIRS)]
    run([(JUDGE.format(pairs="\n".join(f"{n}: {a} + {b}" for n, (a, b) in enumerate(p, 1))), lambda text, p=p: reader(text, p)) for p in parts],
        lambda rows: f"{sum(r['weight'] != 0 for r in rows)} of {len(rows)} pairs belong together")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=["links", "judge", "show"])
    p.add_argument("--most", type=int, help="at most so many questions")
    o = p.parse_args()
    if o.most is not None and o.most < 0:
        p.error("--most is 0 or more")
    if o.step == "show":
        some = answers()
        print(sum("links" in r for r in some), "concepts have been asked,", sum("to" in r for r in some), "pairs have been judged")
    else:
        (links if o.step == "links" else judge)(o.most)
        matrix.build()


if __name__ == "__main__":
    main()
