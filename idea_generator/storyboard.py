"""Scenes for a chain of causes: for each step one from avara's library, or an idea for a new one, and what goes on from scene to scene.

  python3 idea_generator/storyboard.py "echo > repetition > boredom > daydream"      for this chain (more than one: one in each pair of quotes)
  python3 idea_generator/storyboard.py best [--top 8]                                for the best that judge_chains.py about left
  python3 idea_generator/storyboard.py test                                          without the model

A scene fits clearly when what it can say, in library/entries.json, names the concept. Associations alone are not enough: they gave computer fans for friction. So the local
model sees the whole chain and the whole library, with the clear ones named, and may answer that none fits: then it says what a new scene would show.
Writes out/storyboard.json and, to look at, out/storyboard.jpg.
"""
import argparse
import json
import os
import re

import ask
import judge_chains
import matrix
from associate import Mind, read_drawable, seeds_in

LIBRARY = os.path.join(os.path.dirname(matrix.HERE), "library")
OUT, SHEET = matrix.path("out/storyboard.json"), matrix.path("out/storyboard.jpg")
CLEAR = 4                     # at most this many clear scenes are named to the model for each step
TASK = """You choose the pictures for a short poetic film without a story in words. The film follows a chain of causes, one scene for each step:

{chain}

These are the scenes that we have, with what each can say:
{library}

{clear}For each step choose the scene that lets one feel the step, not only its word. Each scene at most once. Most steps have no good scene here: then write none; a wrong picture is worse.
Something must go on from each scene to the next: a light, a shape, a color or a movement that becomes the next thing. Where a word changes its meaning on the way, the picture stays and only
its meaning changes.
Answer with exactly {n} lines, one for each step, and no other text:
step | name of the scene, or none | what one sees, concrete, at most 20 words | what goes on into the next scene, at most 12 words"""


def clear_scenes(mind, entries):
    """{concept: [scene]}: those that name it, first those that say little else"""
    out = {}
    for name, entry in entries.items():
        said = seeds_in(mind, re.sub("[^a-z' -]", " ", entry["says"].lower()))
        for i in said:
            out.setdefault(mind.names[i], []).append((len(said), name))
    return {c: [name for _, name in sorted(some)] for c, some in out.items()}


def read(text, chain, entries):
    """[(scene or None, what one sees, what goes on)], or None if the lines do not fit the chain. A scene that is not in the library counts as none"""
    rows = [[x.strip(" *`\"") for x in line.strip().strip("|").split("|")] for line in text.splitlines() if line.count("|") >= 3]
    rows = [r for r in rows if len(r) == 4 and re.sub(r"^\d+[.:)]?\s*", "", r[0]).lower() in chain]
    if [re.sub(r"^\d+[.:)]?\s*", "", r[0]).lower() for r in rows] != list(chain):
        return None
    out, used = [], set()
    for _, name, sees, on in rows:
        name = name if name in entries and name not in used else None
        used.add(name)
        out.append((name, sees, on))
    return out


def board(chain, mind, entries, clear, can):
    named = [(c, clear[c][:CLEAR]) for c in chain if c in clear]
    hint = "These name a step themselves, look at them first: " + "; ".join(f"{c}: {', '.join(s)}" for c, s in named) + ".\n" if named else ""
    text = TASK.format(chain=" > ".join(chain), n=len(chain), clear=hint, library="\n".join(f"{k}: {e['says']}" for k, e in entries.items()))
    for _ in range(2):
        got = read(ask.ask(text), chain, entries)
        if got:
            break
    else:
        return None
    steps = []
    for c, (name, sees, on) in zip(chain, got):
        step = dict(concept=c, scene=name, clear=name in clear.get(c, ()), sees=sees, goes_on=on)
        if name is None:
            i = mind.find(c)
            step["shape"] = mind.names[mind.stand_in([i], can, -1)]           # something that avara can draw, for a start
        steps.append(step)
    return dict(chain=list(chain), steps=steps)


def sheet(boards):
    from PIL import Image, ImageDraw, ImageFont
    w, h, top = 330, 264, 40
    img = Image.new("RGB", (w * max(len(b["steps"]) for b in boards), (h + top) * len(boards)), "#101010")
    draw, font = ImageDraw.Draw(img), ImageFont.load_default(15)

    def wrapped(text, width):
        lines = [""]
        for word in text.split():
            if len(lines[-1]) + len(word) >= width:
                lines.append("")
            lines[-1] += word + " "
        return "\n".join(lines)
    for r, b in enumerate(boards):
        for q, s in enumerate(b["steps"]):
            x, y = q * w, r * (h + top)
            draw.text((x + 6, y + 2), f"{s['concept']}\n{s['scene'] or 'new scene'}", fill="white", font=font)
            if s["scene"]:
                p = Image.open(os.path.join(LIBRARY, s["scene"] + ".jpg")).convert("RGB")
                third = p.width // 3
                p = p.crop((third, 0, 2 * third, p.height))
                p.thumbnail((w - 6, h))
                img.paste(p, (x, y + top))
            else:
                draw.rectangle((x + 2, y + top, x + w - 6, y + top + h - 4), outline="#666666")
                draw.text((x + 14, y + top + 14), wrapped(s["sees"], 38) + f"\n\n(shape: {s['shape']})", fill="#ffcc88", font=font)
    img.save(SHEET, quality=88)


def test():
    entries = {"a-b": dict(says="rain"), "c": dict(says="mirror")}
    text = "1. rain | a-b | drops | light\nmirror | none | glass | -"
    assert read(text, ["rain", "mirror"], entries) == [("a-b", "drops", "light"), (None, "glass", "-")]
    assert read("rain | a-b | x | y\nmirror | a-b | x | y", ["rain", "mirror"], entries)[1][0] is None          # not twice
    assert read("rain | made-up | x | y\nmirror | c | x | y", ["rain", "mirror"], entries)[0][0] is None
    assert read(text, ["mirror", "rain"], entries) is None
    entries, mind = json.load(open(os.path.join(LIBRARY, "entries.json"), encoding="utf-8")), Mind()
    clear = clear_scenes(mind, entries)
    assert "dance-around-the-fire" in clear["fire"] + clear["dance"] and all(n in entries for s in clear.values() for n in s)
    print(f"storyboard all right: {len(clear)} concepts are named by {len(entries)} scenes")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("chains", nargs="+")
    p.add_argument("--top", type=int, default=8)
    args = p.parse_args()
    if args.chains == ["test"]:
        return test()
    if args.chains == ["best"]:
        if not os.path.exists(judge_chains.BEST):
            raise SystemExit("first python3 idea_generator/judge_chains.py about THEME ...")
        chains = [r["chain"] for r in json.load(open(judge_chains.BEST, encoding="utf-8"))][:args.top]
    else:
        chains = [[c.strip() for c in x.split(">")] for x in args.chains]
    mind, entries, can, boards = Mind(), json.load(open(os.path.join(LIBRARY, "entries.json"), encoding="utf-8")), read_drawable(), []
    wrong = [c for chain in chains for c in chain if c not in mind.names]
    if wrong:
        raise SystemExit("no concepts: " + ", ".join(wrong))
    clear = clear_scenes(mind, entries)
    for n, chain in enumerate(chains, 1):
        b = board(chain, mind, entries, clear, can)
        print(f"\n{n}/{len(chains)}  {' > '.join(chain)}" + ("" if b else ": no useful answer"), flush=True)
        for s in b["steps"] if b else ():
            print(f"  {s['concept']:14} {(s['scene'] or 'NEW') + ('*' if s['clear'] else ''):28} {s['sees']}  -> {s['goes_on']}", flush=True)
        boards += [b] if b else []
    if boards:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(boards, f, indent=1)
        sheet(boards)
        print("\n(* the scene names the concept itself)", os.path.abspath(SHEET))


if __name__ == "__main__":
    main()
