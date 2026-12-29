"""A library of scenes that worked, for whoever makes the next film: what each can say, how it looks, and the lines to begin from.

  python3 library.py find "words"                                   what fits an idea
  python3 library.py add films/NAME SCENE NAME "what it can say"    keeps a scene of a film (SCENE counts from 1); a last argument "why it works" may follow
  python3 library.py build                                          draws all again, after a change of the pictures, and writes library/README.md
  python3 library.py test                                           is every entry still a scene that can be made?
"""
import json
import os
import re
import sys
import tempfile

import cairo

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library")
ENTRIES = os.path.join(HERE, "entries.json")
AT, HIGH, LEFT = (.28, .55, .84), 264, 200                    # the moments of a scene; pixels; what is left of the picture is the place of the caption
KEYS = ("picture", "with", "weather", "enter", "exit", "place", "points")
SAMPLE = "Here somebody tells what this picture shows, and there is time to look at it. It begins, it goes on, and it changes while we listen. And then it has become something else."


def entries():
    return json.load(open(ENTRIES, encoding="utf-8")) if os.path.exists(ENTRIES) else {}


def keep(some):
    json.dump(some, open(ENTRIES, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def strip(folder, n, path, at=AT):
    """Three moments of scene n (from 0) of a film, beside each other"""
    from PIL import Image
    import film as films
    f = films.Film(folder)
    f.draft = False
    for s in f.story["scenes"]:
        s.update(caption=s.get("caption", []) if s.get("place") == "background" else [], chapter="")
    s, scale = f.scenes[n], HIGH / 360
    left = LEFT if f.places.place(n) == "beside" else 0      # (what has the whole screen is shown whole)
    wide = round((640 - left) * scale)
    sheet = cairo.ImageSurface(cairo.FORMAT_RGB24, wide * len(at) + 6 * (len(at) - 1), HIGH)
    c = cairo.Context(sheet)
    for k, q in enumerate(at):
        c.save()
        c.rectangle(k * (wide + 6), 0, wide, HIGH)
        c.clip()
        c.set_source_surface(films.surface(f, s["start"] + q * (s["end"] - s["start"]), HIGH), k * (wide + 6) - left * scale, 0)
        c.paint()
        c.restore()
    sheet.flush()
    Image.frombuffer("RGB", (sheet.get_width(), HIGH), bytes(sheet.get_data()), "raw", "BGRX", sheet.get_stride()).save(path, quality=84, optimize=True)


def small_film(entry, folder):
    """A film of this scene alone (and one more, since a film has two)"""
    say = entry.get("say") or SAMPLE
    more = dict(picture="globe", say="And so it ends. [climax] Here.", caption=[])
    if str(entry["scene"].get("exit")).startswith("origami "):           # (what it is folded to has to be there)
        more.update({"picture": "symbol", "with": {"thing": entry["scene"]["exit"][8:]}})
    story = dict(title="Library", closing="End", scenes=[dict(dict(caption=[]), **entry["scene"], say=say.replace("[climax]", "")), more], colors=entry["colors"])
    if entry.get("look"):
        story["look"] = entry["look"]
    json.dump(story, open(os.path.join(folder, "story.json"), "w"))
    return story


def add(folder, scene, name, says, why=""):
    if not re.fullmatch(r"[a-z0-9-]+", name):
        raise SystemExit("the name of an entry: small letters, digits and -")
    story = json.load(open(os.path.join(folder, "story.json"), encoding="utf-8"))
    s = story["scenes"][int(scene) - 1]
    some = entries()
    some[name] = dict(says=says, why=why, scene={k: s[k] for k in KEYS + (("caption",) if s.get("place") == "background" else ()) if s.get(k)}, look=story.get("look", ""), colors=story["colors"], say=s["say"])
    os.makedirs(HERE, exist_ok=True)
    strip(folder, int(scene) - 1, os.path.join(HERE, name + ".jpg"))
    keep(some)
    page()


def page():
    """library/README.md"""
    import pictures
    some = entries()
    out = [open(os.path.join(HERE, "lessons.md"), encoding="utf-8").read().rstrip(), "", f"## The scenes ({len(some)})", ""]
    kinds = {}
    for name, e in some.items():
        kinds.setdefault(e["scene"]["picture"], []).append((name, e))
    for kind in sorted(kinds):
        out += [f"### `{kind}`", "", pictures.PICTURES[kind].about[:1].upper() + pictures.PICTURES[kind].about[1:] + ".", ""]
        for name, e in kinds[kind]:
            scene = dict(e["scene"], **({"(the whole film)": {"look": e["look"]}} if e.get("look") else {}))
            out += [f"**{name}**: {e['says']}" + (f" *{e['why']}*" if e.get("why") else ""), "", f"![{name}]({name}.jpg)", "", "```json", json.dumps(scene, ensure_ascii=False), "```", ""]
    rest = sorted(set(pictures.PICTURES) - set(kinds))
    if rest:
        out += ["### Not in the library yet", "", ", ".join(f"`{k}`" for k in rest) + ". `docs/Guide.md` describes them.", ""]
    open(os.path.join(HERE, "README.md"), "w", encoding="utf-8").write("\n".join(out))
    print(f"library: {len(some)} scenes of {len(kinds)} pictures")


def build():
    for name, e in entries().items():
        if e["scene"]["picture"] in ("photo", "map"):                    # (their files belong to the film they came from: the strip stays)
            continue
        with tempfile.TemporaryDirectory() as folder:
            small_film(e, folder)
            strip(folder, 0, os.path.join(HERE, name + ".jpg"), e.get("at", AT))
    page()


def find(words):
    """The entries whose words fit best"""
    import pictures
    want = set(re.findall(r"[a-z]{3,}", words.lower()))
    stem = lambda s: {w[:5] for w in re.findall(r"[a-z]{3,}", s.lower())}
    rank = []
    for name, e in entries().items():
        near = 3 * len(stem(" ".join(want)) & stem(e["says"] + " " + name)) + len(stem(" ".join(want)) & stem(pictures.PICTURES[e["scene"]["picture"]].about))
        if near:
            rank.append((-near, name, e))
    for _, name, e in sorted(rank, key=lambda x: x[:2])[:6]:
        print(f"{name}: {e['says']}\n  library/{name}.jpg\n  {json.dumps(e['scene'], ensure_ascii=False)}")
    if not rank:
        print("nothing near; look through library/README.md")


def test():
    import story
    bad = 0
    for name, e in entries().items():
        with tempfile.TemporaryDirectory() as folder:
            wrong = [w for w in story.wrong(small_film(e, folder)) if "caption" not in w]
        if wrong or not os.path.exists(os.path.join(HERE, name + ".jpg")):
            bad += 1
            print(name, wrong or "has no picture")
    if bad:
        raise SystemExit(f"{bad} entries are wrong")
    print(f"library all right, {len(entries())} scenes")


if __name__ == "__main__":
    what, *more = sys.argv[1:] or [""]
    dict(add=add, build=build, find=find, test=test).get(what, lambda *_: print(__doc__))(*more)
