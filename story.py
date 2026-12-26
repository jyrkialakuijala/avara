"""The story of a film: films/NAME/story.json. Reads and checks it; every mistake is named, nothing is guessed.

{"title": "...", "closing": "last line on the end card",
 "voice": "bm_george", "speed": 0.92, "soloist": 1, "seed": 2,
 "pronounce": {"SRAM": "ˈɛsɹæm"},
 "scenes": [{"chapter": "Reasoning", "picture": "tree", "with": {...}, "camera": "out",
             "say": "Words. [beat] More words.\n\nA new paragraph. [climax] After the great moment.",
             "caption": ["Big", "smaller line", "smaller line"],
             "tension": 0.3, "energy": 0.4, "brightness": 0.4}]}
"""
import json
import re

import colors
import looks
import pictures
from timeline import MARK

FEELINGS = ("tension", "energy", "brightness")
SCENE = {"chapter", "picture", "with", "camera", "say", "caption", *FEELINGS}
TOP = {"title", "closing", "voice", "speed", "soloist", "seed", "pronounce", "scenes", "mood", "colors", "colors_why", "series", "character", "font"}


def wrong(story):
    """The list of mistakes in a story, for people and for the model that wrote it"""
    if not isinstance(story, dict) or not isinstance(story.get("scenes"), list) or len(story["scenes"]) < 2:
        return ["the story must be an object with a list 'scenes' of 2 scenes or more"]
    out = [f"there is no '{k}' in a story" for k in story if k not in TOP]
    out += [f"'{k}' is missing" for k in ("title", "closing") if not isinstance(story.get(k), str)]
    if not re.fullmatch(r"[ab][fm]_[a-z]+", story.get("voice", "bm_george")):
        out.append("voice: an English voice of Kokoro, such as bm_george or af_heart")
    if not .6 <= story.get("speed", .92) <= 1.3:
        out.append("speed is from 0.6 to 1.3")
    if story.get("soloist", 1) not in range(5):
        out.append("soloist: 0 contrabass, 1 cello, 2 bass flute, 3 synthesizer, 4 basso profondo")
    out += colors.wrong(story["colors"]) if "colors" in story else []
    if story.get("font", "Inter") not in looks.FONTS:
        out.append(f"font: one of {', '.join(looks.FONTS)}")
    if story.get("character", "serious") not in looks.CHARACTERS:
        out.append(f"character: one of {', '.join(looks.CHARACTERS)}")
    marks = 0
    for n, s in enumerate(story["scenes"], 1):
        at = f"scene {n}: "
        if not isinstance(s, dict):
            out.append(at + "is not an object")
            continue
        out += [at + f"there is no '{k}' in a scene" for k in s if k not in SCENE]
        kind = pictures.PICTURES.get(s.get("picture"))
        if not kind:
            out.append(at + f"picture '{s.get('picture')}' is not one of {', '.join(pictures.PICTURES)}")
        else:
            out += [at + e for e in kind.wrong(s.get("with") or {})]
        say = s.get("say")
        if not isinstance(say, str) or not re.sub(MARK, "", say).strip():
            out.append(at + "'say' has no words")
            continue
        marks += say.count("[climax]")
        out += [at + f"'{m}' in say: only [beat] and [climax]" for m in re.findall(r"\[[^\]]*\]", say) if m not in ("[beat]", "[climax]")]
        if s.get("camera", "out") not in ("out", "in"):
            out.append(at + "camera is 'out' or 'in'")
        c = s.get("caption", [])
        if not isinstance(c, list) or len(c) > 4 or any(not isinstance(x, str) for x in c):
            out.append(at + "caption: a list of 0 to 4 texts, the big one first")
        elif c and (len(c[0]) > 16 or any(len(x) > 34 for x in c[1:])):
            out.append(at + "caption: the big text has at most 16 characters, the others 34")
        for k in FEELINGS:
            if not isinstance(s.get(k, .3), (int, float)) or not 0 <= s.get(k, .3) <= 1:
                out.append(at + f"{k} is a number from 0 to 1")
    if marks != 1:
        out.append(f"[climax] must be in the narration exactly once, in the last third; it is there {marks} times")
    return out


def read(path):
    story = json.load(open(path, encoding="utf-8"))
    bad = wrong(story)
    if bad:
        raise SystemExit(f"{path}:\n  " + "\n  ".join(bad))
    return story


if __name__ == "__main__":           # python3 story.py films/NAME (or a story file): checks it
    import os
    import sys
    import film
    path = sys.argv[1] if sys.argv[1].endswith(".json") else os.path.join(sys.argv[1], "story.json")
    film.load_more(os.path.dirname(path))
    print("scenes:", len(read(path)["scenes"]))
