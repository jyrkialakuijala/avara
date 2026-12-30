"""Where do a hundred imaginary films land? Which images they call for, by two ways that do not know of each other.

  python3 examples/hundred-topics/land.py generator      the associations of idea_generator, for the words of each topic -> generator.json
  python3 examples/hundred-topics/land.py model          the local language model says which things it would show -> model.jsonl; goes on where it stopped
  python3 examples/hundred-topics/land.py films [N]      the story writer of avara makes a story of 2 minutes from each topic (or the first N left) -> stories/NAME.json; goes on where it stopped
  python3 examples/hundred-topics/land.py count          what both come back to, and whether library/ has it
"""
import collections
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
AVARA = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [AVARA, os.path.join(AVARA, "idea_generator")]
MODEL = "pi -p --model llama.cpp/unsloth/Qwen4-35B-A3B-GGUF:IQ4_XS --no-tools --no-session".split()
TOGETHER, AT_ONCE = 2, 5                                    # questions; films in one question: waiting for the model takes longer than its answer
ASK = """You are the production designer of {n} short films without actors that have nothing to do with each other.
{films}

For each film name the 6 strongest VISUAL METAPHORS: concrete things or places that a camera can look at, and in which something slowly changes, so that the picture says what the film feels.
No people, no faces, no text, no abstract shapes. Prefer things with a history (worn, broken, kept, abandoned, overgrown) over symbols that everybody uses.
Do not give two films the same thing. Answer with 6 lines for each film and nothing else, each line: number of the film | thing in at most 3 words | what it stands for in at most 6 words | what changes in it in at most 10 words"""


def topics():
    with open(os.path.join(HERE, "topics.txt"), encoding="utf-8") as f:
        return [[x.strip() for x in line.split("|")] for line in f if line.strip() and line[0] != "#"]


def generator():
    import associate
    from rng import Rng
    mind, out = associate.Mind(), {}
    for n, (name, about, words) in enumerate(topics()):
        seeds = associate.seeds_in(mind, words)
        own = {w for s in seeds for w in mind.names[s].split()}
        count = collections.Counter()
        for seed in range(6):                                # six trains of thought; what comes back in several counts more
            x = mind.think(seeds, Rng(100 * n + seed), .5)
            count.update([mind.names[i] for i in x.argsort()[::-1][:60] if not own & set(mind.names[i].split())][:30])
        out[name] = count.most_common(40)
    json.dump(out, open(os.path.join(HERE, "generator.json"), "w"), indent=0)
    print(len(out), "topics")


def ask(some):
    films = "\n".join(f"Film {n}: {t[1]}" for n, t in enumerate(some, 1))
    with tempfile.TemporaryDirectory() as empty:             # (in avara's folder pi reads AGENTS.md, and the model would know our library)
        done = subprocess.run([*MODEL, ASK.format(n=len(some), films=films)], capture_output=True, text=True, stdin=subprocess.DEVNULL, cwd=empty)
    return some, sort_out(some, done.stdout), (done.stderr or done.stdout)[-200:]


def sort_out(some, text):
    """-> {topic: its images}. Nothing at all if the numbers do not go up from film to film with six lines each: then the model counted the lines instead, and we cannot tell whose they are"""
    text, out, order = re.sub(r"<think>.*?</think>", "", text, flags=re.S), collections.defaultdict(list), []
    for line in text.splitlines():
        row = [re.sub(r"\*+", "", x).strip() for x in line.strip().strip("|").split("|")]
        number = re.fullmatch(r"(?:film )?(\d+)\.?", row[0].lower())
        if len(row) >= 4 and number:
            order.append(int(number[1]))
            if 1 <= order[-1] <= len(some) and 0 < len(row[1]) < 50:
                out[some[order[-1] - 1][0]].append(row[1:4])
    return out if order == [n for n in range(1, len(some) + 1) for _ in range(6)] else collections.defaultdict(list)


def test():
    some = [["a"], ["b"]]
    good = "\n".join(f"{n} | thing {n}{k} | x | y" for n in (1, 2) for k in range(6))
    crossed = "\n".join(f"{k + 1} | thing {n}{k} | x | y" for n in (1, 2) for k in range(6))
    assert sort_out(some, good)["b"][0] == ["thing 20", "x", "y"] and not sort_out(some, crossed) and not sort_out(some, good[:-30])
    print("land all right")


def model():
    path = os.path.join(HERE, "model.jsonl")
    have = {json.loads(x)["topic"] for x in open(path, encoding="utf-8")} if os.path.exists(path) else set()
    todo, began = [t for t in topics() if t[0] not in have], time.time()
    jobs, films = [todo[k:k + AT_ONCE] for k in range(0, len(todo), AT_ONCE)], 0
    with ThreadPoolExecutor(TOGETHER) as pool, open(path, "a", encoding="utf-8") as f:
        for n, job in enumerate(as_completed([pool.submit(ask, k) for k in jobs]), 1):
            some, out, error = job.result()
            for name, *_ in some:
                if len(out[name]) >= 4:
                    f.write(json.dumps({"topic": name, "images": out[name][:6]}, ensure_ascii=False) + "\n")
                    films += 1
                else:
                    print("no answer for", name, repr(error[-80:]), flush=True)
            f.flush()
            spent = time.time() - began
            print(f"{n} of {len(jobs)} questions, {films} films, {spent:.0f} s spent, about {spent / n * (len(jobs) - n):.0f} s left", flush=True)


SOURCE = """{about}

That is the whole story so far: invent what happens. Tell it as a small story about this one matter, with a beginning, a turn and an end. People have no names.
Begin in the middle of it: never say that it is imagined, invented, a story or a film."""


def film(topic):
    name, about, *_ = topic
    began = time.time()
    with tempfile.TemporaryDirectory() as f:
        with open(os.path.join(f, "source.txt"), "w", encoding="utf-8") as g:
            g.write(SOURCE.format(about=about))
        done = subprocess.run([sys.executable, os.path.join(AVARA, "write_story.py"), os.path.join(f, "source.txt"), f, "--minutes", "2", "--mood", "that of the story", "--think", topic[-1]],
                              capture_output=True, text=True, stdin=subprocess.DEVNULL, cwd=AVARA)
        path = os.path.join(f, "story.json")
        story = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None
    log = done.stdout + done.stderr
    if story:
        json.dump(story, open(os.path.join(HERE, "stories", name + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return name, story, log.count("story: attempt"), log, time.time() - began


def films(most=None):
    os.makedirs(os.path.join(HERE, "stories"), exist_ok=True)
    todo = [t for t in topics() if not os.path.exists(os.path.join(HERE, "stories", t[0] + ".json"))][:most]
    began = time.time()
    with ThreadPoolExecutor(TOGETHER) as pool:
        for n, job in enumerate(as_completed([pool.submit(film, t) for t in todo]), 1):
            name, story, tries, log, took = job.result()
            what = ", ".join(s["picture"] + (":" + str(s["with"]["what"]) if "what" in s.get("with", {}) else "") for s in story["scenes"]) if story else "NOTHING: " + log[-300:]
            wrong = [x.strip() for x in log.splitlines() if x.startswith("  ")]
            spent = time.time() - began
            print(f"{n} of {len(todo)}, {spent:.0f} s spent, about {spent / n * (len(todo) - n):.0f} s left; {name}, {tries} attempts, {took:.0f} s: {what}" + (f"\n    mistakes: {'; '.join(wrong)[:400]}" if wrong else ""), flush=True)


def count():
    made = json.load(open(os.path.join(HERE, "generator.json")))
    said = [json.loads(x) for x in open(os.path.join(HERE, "model.jsonl"), encoding="utf-8")]
    films = collections.defaultdict(set)
    for row in said:
        for thing, *_ in row["images"]:
            for w in set(re.findall(r"[a-z]{3,}", thing.lower())):
                films[w].add(row["topic"])
    print("the model, words of its images, by the number of films:")
    print(", ".join(f"{w} {len(f)}" for w, f in sorted(films.items(), key=lambda x: -len(x[1])) if len(f) > 2))
    both = collections.Counter(w for name, some in made.items() for w, k in some if k > 1)
    print("the generator, by the number of films:")
    print(", ".join(f"{w} {k}" for w, k in both.most_common(160)))


if __name__ == "__main__":
    {"generator": generator, "model": model, "films": films, "count": count, "test": test}[sys.argv[1]](*map(int, sys.argv[2:])) if sys.argv[1:] else print(__doc__)
