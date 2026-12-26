"""Turns a text about a topic into films/NAME/story.json with a language model: by default the local one, through pi.

  python3 write_story.py TEXT.txt films/NAME --mood "..." [--colors NAME] [--minutes 3] [--writer 'COMMAND']
The writer command gets the task as its last argument and prints JSON; e.g. --writer 'claude -p'. Mistakes that story.py finds go back to it.
"""
import argparse
import json
import os
import re
import shlex
import subprocess

import color_world
import colors
import looks
import pictures
import story as stories

LOCAL = "pi -p --model llama.cpp/unsloth/Qwen4-35B-A3B-GGUF:IQ4_XS --no-tools --no-session"
TASK = """You write the script of a short narrated film. The film is one unbroken camera move through abstract animated pictures; each picture shrinks to
one light inside the next one. A calm narrator speaks over it, with ambient music.

Turn the SOURCE into a story as JSON. Be flexible: it is a narration to listen to, not a list that is read aloud. Rules:
- About {words} words in "say" altogether, in {scenes} scenes or so. Short spoken sentences. No headings, bullets, symbols or abbreviations that cannot be spoken.
- Only facts from the source; add no numbers, names or claims. Use the exact technical terms of the source, and make each understandable by its context.
- One idea in each scene. Every idea gets the picture that shows it best. Do not use a picture twice. "bars" and "events" only with data from the source.
- "[beat]" is a short pause, an empty line (\\n\\n) a longer one. Exactly one "[climax]" in the whole film, in the last scene, between two sentences: there the
  narrator is silent for 5 s and the music culminates. The last scene is "constellation", with the subjects of the film as its items.
- "caption": a big text (at most 16 characters) and 1 or 2 small lines (at most 34 characters each) that go on from it. No caption for constellation.
- "chapter": the same short name for scenes that belong together; leave it out in the first and the last scene. "camera": "in" for the first scene of a
  chapter except the first chapter, otherwise leave it out.
- "tension", "energy", "brightness" from 0 to 1 lead the music. They follow the MOOD: a course with a rise towards the climax, not one level.
- "with" has the options of the picture. Fill in all of its texts to suit the subject, at most 22 characters each.
- "soloist": 0 contrabass, 1 cello, 2 bass flute, 3 synthesizer, 4 basso profondo. "voice": bm_george (calm British man), bf_emma (British woman),
  af_heart (warm American woman), am_michael (American man). "speed": 0.85 slow and grave to 1.05 lively. Choose them by the MOOD.
{color_task}

PICTURES
{pictures}

EXAMPLE OF THE FORM (another subject)
{example}
{whole}
MOOD: {mood}

SOURCE
{source}

Answer with the JSON object only."""
EXAMPLE = {"title": "Bread", "closing": "Flour, water, time.", "voice": "af_heart", "speed": .92, "soloist": 2, "scenes": [
    {"picture": "globe", "say": "Almost everywhere on Earth, somebody is baking. [beat] It begins with very little.", "caption": ["Bread", "begins with very little"], "tension": .1, "energy": .3, "brightness": .4},
    {"chapter": "The dough", "picture": "cycle", "with": {"stages": ["mix", "rest", "fold", "rest"]}, "say": "The dough is worked, and then left alone. [beat] And again.", "caption": ["Rest", "does half of the work"], "tension": .2, "energy": .4, "brightness": .4},
    {"picture": "constellation", "with": {"items": ["flour", "water", "time"], "groups": [2, 1]}, "say": "None of it is much alone. [climax] Together, they feed the world.", "tension": .3, "energy": .6, "brightness": .7}]}

HERE = os.path.dirname(os.path.abspath(__file__))
WHOLE = os.path.join(HERE, "samples", "ai-11-problems.txt"), os.path.join(HERE, "examples", "ai-11-problems", "ai-11-problems-story.json")      # a text, and the story made of it


def whole(source):
    """A complete example for the task: a text and its story. Nothing if it is the text to be told now: the writer would only copy the answer."""
    text, story = (open(p, encoding="utf-8").read().strip() for p in WHOLE)
    if text == source.strip():
        return ""
    return f"""
EXAMPLE OF A WHOLE FILM (another subject, 4 minutes). See how the list becomes speech, how each idea gets its picture, and how the mood rises and falls.
Take nothing from it but the craft: no sentence, caption, title or color.
ITS SOURCE
{text}
ITS STORY
{json.dumps(json.loads(story), ensure_ascii=False)}
"""


def ask(writer, task):
    done = subprocess.run([*shlex.split(writer), task], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if done.returncode:
        raise SystemExit(f"the writer failed ({writer}): {(done.stderr or done.stdout)[-600:]}")
    return done.stdout


def parse(text):
    m = re.search(r"\{.*\}", re.sub(r"<think>.*?</think>", "", text, flags=re.S), re.S)
    if not m:
        return None, ["the answer has no JSON object"]
    try:
        return json.loads(m[0]), []
    except json.JSONDecodeError as e:
        return None, [f"not valid JSON: {e}"]


def write(source, folder, mood, scheme, why, minutes, writer, who, series=None, show=True):
    """scheme: the colors, or None: the writer chooses them by the subject; show: with the whole example"""
    example = {**EXAMPLE, "character": "light", "font": "Cabin"}
    if not scheme:
        example.update(colors={"background": "FBF3E4", "main": "B8772E", "accent": "2F6F8F"}, colors_why="Flour and crust, and the blue paper of the flour bag.")
    task = TASK.format(words=round(minutes * 115), scenes=max(4, round(minutes * 3.2)), pictures=pictures.catalogue(), mood=mood, source=source, color_task=looks.task() + ("" if scheme else "\n" + color_world.task(who)),
                       example=json.dumps(example, ensure_ascii=False), whole=whole(source) if show else "")
    prompt = task
    for attempt in range(1, 5):
        print(f"story: attempt {attempt}, by '{writer}'", flush=True)
        answer = ask(writer, prompt)
        story, bad = parse(answer)
        if story is not None and not scheme and isinstance(story, dict) and story.get("character") in looks.CHARACTERS:
            kind = story["character"]
            if kind in who.get("palettes", {}):                      # (these replace the writer's: no attempt is lost for them)
                story["colors"] = who["palettes"][kind]
                story["colors_why"] = f"the creator's own palette for the character '{kind}'"
            elif attempt > 2 and (not story.get("colors") or colors.wrong(story["colors"]) or looks.unfit(kind, story["colors"])):
                story["colors"] = looks.CHARACTERS[kind]["example"]  # (a small model may never get them right)
                story["colors_why"] = f"the example for the character '{kind}': the writer's own colors did not fit"
        if story is not None:
            bad = stories.wrong(story)
            bad += [f"'{k}' is missing" for k in ("character", "font") if not story.get(k)]
            if not bad and story["font"] not in looks.CHARACTERS[story["character"]]["fonts"]:
                bad.append(f"font: for the character '{story['character']}' one of {', '.join(looks.CHARACTERS[story['character']]['fonts'])}")
            if not scheme:
                bad += [f"'{k}' is missing" for k in ("colors", "colors_why") if not story.get(k)]
                bad += looks.unfit(story["character"], story["colors"]) if not bad else []
                if not bad:
                    story["colors"] = color_world.finish(story["colors"], who, story["character"])
                    bad = stories.wrong(story)
        if not bad:
            story["mood"] = mood
            if scheme:
                story.update(colors=scheme, colors_why=why)
            story["font"] = color_world.font(series, who) or story["font"]
            if series:
                story["series"] = series
                color_world.keep(series, story["colors"], story["font"])
            os.makedirs(folder, exist_ok=True)
            json.dump(story, open(os.path.join(folder, "story.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            return story
        print("  " + "\n  ".join(bad), flush=True)
        prompt = task + "\n\nYOUR LAST ANSWER\n" + answer[-20000:] + "\n\nIT HAS THESE MISTAKES. Correct them and answer with the whole JSON object:\n- " + "\n- ".join(bad)
    raise SystemExit("the writer did not make a story without mistakes in 4 attempts")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("folder")
    p.add_argument("--mood", default="calm, curious and clear; hopeful at the end")
    p.add_argument("--colors", help="a name, a JSON file or background,main,accent; without it: the series, the creator, or the subject decides (color_world.py)")
    p.add_argument("--series", help="films that belong together have the same colors")
    p.add_argument("--minutes", type=float, default=3)
    p.add_argument("--writer", default=LOCAL)
    p.add_argument("--no-example", action="store_true", help="without the whole example in the task (to compare)")
    o = p.parse_args()
    who = color_world.creator()
    scheme, why = color_world.given(o.colors, o.series, who)
    if scheme and scheme not in colors.SCHEMES:
        scheme = colors.scheme(scheme)
    if scheme and colors.wrong(scheme):
        print("WARNING: " + "; ".join(colors.wrong(scheme)))
    s = write(open(o.source, encoding="utf-8").read(), o.folder, o.mood, scheme, why, o.minutes, o.writer, who, o.series, not o.no_example)
    print(f"colors: {json.dumps(s['colors'])}, {s['colors_why']}\nletters: {s['font']}, character: {s['character']}")
    print(f"{o.folder}/story.json: '{s['title']}', {len(s['scenes'])} scenes, {sum(len(x['say'].split()) for x in s['scenes'])} words")


if __name__ == "__main__":
    main()
