"""Turns a text about a topic into films/NAME/story.json with a language model: by default the local one, through pi.

  python3 write_story.py TEXT.txt films/NAME --mood "..." [--colors NAME] [--minutes 3] [--writer 'COMMAND']
The writer command gets the task as its last argument and prints JSON; e.g. --writer 'claude -p'. Mistakes that story.py finds go back to it.
"""
import argparse
import collections
import functools
import json
import math
import os
import re
import shlex
import subprocess
import sys
import zlib

import color_world
import colors
import looks
import people
import pictures
import story as stories
import symbols
from rng import Rng

IG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "idea_generator")
if IG not in sys.path:
    sys.path.insert(0, IG)

LOCAL = "pi -p --model llama.cpp/unsloth/Qwen4-35B-A3B-GGUF:IQ4_XS --no-tools --no-session --no-context-files"          # (AGENTS.md here is for agents with tools: a writer without them tries to call them)
TASK = """You write the script of a short narrated film. The film is one unbroken camera move through abstract animated pictures; each picture shrinks to
one light inside the next one. A calm narrator speaks over it, with ambient music.

Turn the SOURCE into a story as JSON. Be flexible: it is a narration to listen to, not a list that is read aloud. Rules:
- About {words} words in "say" altogether, in {scenes} scenes or so. Short spoken sentences. No headings, bullets, symbols or abbreviations that cannot be spoken.
- Only facts from the source; add no numbers, names or claims. Use the exact technical terms of the source, and make each understandable by its context.
- One idea in each scene. Every idea gets the picture that shows it best. Do not use a picture twice (those with "what": not the same "what" twice), except "morph": use it for at most a third of the scenes, each time with other shapes. "bars" and "events" only with data from the source.
- "[beat]" is a short pause: 1 or 2 in a scene, never more than 3, only where the listener needs a moment. Sentences follow each other without it. An empty line (\\n\\n) a longer one. Exactly one "[climax]" in the whole film, in the last scene, between two sentences: there the
  narrator is silent for 5 s and the music culminates. "[listen]" is a silence of 9 s in which a picture is heard: only where the description of that picture below asks for it.
- THE LAST SCENE ends this story and no other: the thing or the place of the beginning, changed by what happened, or what is left, or what begins now. Choose its picture by that. "constellation" (many subjects
  that become one figure) is only for an overview of at least five subjects; a story about people, a place or one thing ends with that person, place or thing.
- "caption": a big text (at most 16 characters) and 1 or 2 small lines (at most 34 characters each) that go on from it. No caption for constellation.
- "place" (may be left out) belongs to a scene: "solo": the picture alone on the whole screen, without a caption: for 1 to 3 scenes of a film whose picture is the strongest, with few words and a [beat], so that it and the music can speak. "background": the picture fills the screen, and before it stand "points": 2 to 5 short texts (at most 38 characters), each of which appears when its words are spoken: for a list, a summary, topics or reasons; use in each point a word that you also say, in the same order. Good for both are field, season, sky, earth, cell, sound, crystal (freezing) and machine: something that slowly grows, so that it stays alive behind the text. Most scenes have no "place"
- The picture also chooses how the music plays: many things in it bring the ensemble, short and small things a grainy sound, and one large thing alone a solo. Change between crowded and empty pictures, and give an intimate sentence an empty one.
- "chapter": the same short name for scenes that belong together; leave it out in the first and the last scene. "camera": "in" for the first scene of a
  chapter except the first chapter, otherwise leave it out.
- "tension", "energy", "brightness" from 0 to 1 lead the music. They follow the MOOD: a course with a rise towards the climax, not one level.
- THE ELEMENTS TAKE TURNS. Where a strong picture begins or changes, the narrator says little or nothing: a [beat] or an empty line before and after it. Where an idea is difficult, the words lead, and
  the energy of the music is low. Never describe in words what the picture shows already. At least one scene in four is short, with at most 20 words.
- Think of the visual analogy first, then take the picture for it: change as one continuous deformation (morph), a long time as one year (year), size as a zoom (scales), a mechanism as a drawing that starts
  to move (blueprint), a town as a circuit (map), a network under the ground (network), a thing that is lost as grains that are blown away (morph with "way": "wind"), decline and return as seasons (garden), nations
  that catch up (bubbles). An analogy must be true to the source in the point that matters.
- THE SHAPES OF A MORPH ARE THINGS THAT ONE CAN DRAW AND NAME AT SIGHT: hourglass, snail, rocket, owl, candle, road, key, bread. Never a word such as memory, purpose, silence, water or connection:
  nobody could read its picture. If there is no such thing for the scene, take another picture than morph.
- A FEELING NEEDS A THING, not a diagram. Some of very many: {things}. PICTURES has more of them: look for the one that belongs to this story alone, not for the first that would fit any story. One or two
  such things in a film are strong, and more are too many. Never say in "say" what the thing means: speak of the person or the matter, and let the picture be the rest.
- That a picture is named in these rules is no reason to take it.
- Say what is known, what is inferred and what is imagined, if the source does.
- The real world: "sky" has the real stars, "earth" is the Earth from space (good for nature), "map" shows the streets of a real town, "flags" the countries, "polarity" two opposites that need each
  other, "conflict" a disagreement of any size (and why a no that both may say is useful), "justice" a court, the police or a prison, "rally" two sides that play a ball over a net from concept to concept (a polarity that needs both), "insects" work (ants), gathering (bees), alarm (wasps) or a small summer moment (ladybug), "foraging" searching and knowing when to move on. Three or four dry concepts against one problem can be shot at the "tower of ..." in "dominoes" (never for people), and under a long explanation "puzzle" keeps up a question. Use them where the source speaks of such things, not as decoration. What disappears or is ignored for years falls into a "black hole" in "morph": ["letter", "black hole"].
- "weather" (may be left out) belongs to a scene, beside "picture": a list of some of wind, rain, storm, winter, spring, sun, autumn, calm, in the order in which "say" names them. It suits "garden"
- "exit" and "enter" (may be left out) belong to a scene, beside "picture": who changes the scenery. "exit": "gnomes" (they catch the things with lassos and pull them away), "stagehand" (rolls it out on a trolley), "curtain", "airplane" (the page is folded to a paper plane and flies away) or "origami NAME" (it is folded to something that stands for what the next scene says: a sailboat for trade, a crane for peace, a house for home. The next scene must show the real thing, which appears on top of the paper: take the picture "symbol" with the same NAME as thing, or "insects" for ladybug, or "emoji" with that sign); "enter": "stagehand" or "curtain". Only in light, comic or children's films, or where something is taken away, replaced or staged; at most 3 in a film, never in a grave one
- "exit": "fade" lets the scene go out into black, and the next one comes out of it. Nobody gets tired of it: use it as often as it helps, and make it the first choice where a topic needs careful handling (illness, death, war, loss, disaster, abuse), to give the listener a moment; no gnomes, stagehand or strong color there. It says that time has passed, that something ended, or that we go to another place. Fades in colors are the exception, at most 2 in a film: "fade white" for birth, memory, awakening or blinding light; "fade accent", "fade main+accent" and other colors of the film for a change of mood
- "look": "paper" (may be left out) belongs to the whole film, beside "title": everything is cut out of paper. It suits fairy tales, crafts, children, and what is told warmly
- "audience" (may be left out) belongs to the whole film, beside "title": who the people are that are drawn. Leave it out when the topic belongs to everybody: then they stand for the whole world. When the film is about life in one place, name its country ("Switzerland"), or several ("Kenya + Uganda"); a city by its country. A film that only mentions a country is not about it
  (rain lets it grow, winter puts it to sleep, spring wakes it) and "morph". At most two scenes of a film have it, and only if it fits what is said.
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
{causal}{brings}
Answer with the JSON object only."""
EXAMPLE = {"title": "Bread", "closing": "Flour, water, time.", "voice": "af_heart", "speed": .92, "soloist": 2, "scenes": [
    {"picture": "globe", "say": "Almost everywhere on Earth, somebody is baking. [beat] It begins with very little.", "caption": ["Bread", "begins with very little"], "tension": .1, "energy": .3, "brightness": .4},
    {"chapter": "The dough", "picture": "cycle", "with": {"stages": ["mix", "rest", "fold", "rest"]}, "say": "The dough is worked, and then left alone. [beat] And again.", "caption": ["Rest", "does half of the work"], "tension": .2, "energy": .4, "brightness": .4},
    None]}
# How the example may end: each film sees another one, since a small model copies it
ENDS = [{"picture": "gathering", "with": {"what": "soup"}, "say": "None of it is much alone. [climax] Somebody breaks the loaf, and gives away the larger half.", "caption": ["Shared", "the larger half"]},
        {"picture": "season", "with": {"what": "sunrise"}, "say": "The streets are still dark. [climax] And the first loaf is already warm.", "caption": ["Morning", "the first loaf is warm"]},
        {"picture": "symbol", "with": {"thing": "house", "word": "home"}, "say": "One can forget a street, and a number. [climax] Not the smell behind the door."},
        {"picture": "gesture", "with": {"what": "grandparent"}, "say": "Nobody wrote it down. [climax] The small hands learn it from the old ones.", "caption": ["Handed on", "from hand to hand"]},
        {"picture": "constellation", "with": {"items": ["flour", "water", "salt", "time", "fire"], "groups": [3, 2]}, "say": "None of it is much alone. [climax] Together, they feed the world."}]
# What a feeling can be; each film sees a few of them, so that not every film has the same empty chair
THINGS = [("somebody who is missed", 'an empty chair ("room")'), ("a broken self-image", 'a mirror ("relic")'), ("exhaustion", 'a well that runs dry ("dryland")'), ("a purpose that is gone", 'a boat on a dry lake ("dryland")'),
          ("a moment that is kept", 'an ant in amber ("relic")'), ("what remains", 'a fossil ("relic")'), ("forgiveness", 'a bowl mended with gold ("room")'), ("effort without an end", 'stairs that come back to their beginning ("room")'),
          ("a home that was left", 'a town in a suitcase ("remains")'), ("starting again", 'a stump that grows ("remains")'), ("a dream kept small", 'a ship in a bottle ("remains")'), ("trust under strain", 'the last strand of a rope ("remains")'),
          ("a separation", 'a wall that two people take down ("passage")'), ("understanding at last", 'the key that fits ("passage")'), ("news or a warning", 'a bell ("passage")'), ("a place that was left behind", 'the railway without trains ("passage")'),
          ("love that takes", 'flowers that lose their colors in a book ("naturalist")'), ("curiosity", 'an eye at a telescope or a microscope ("naturalist")'), ("a contest that matters only to those in it", 'fish in a small aquarium ("aquarium")'),
          ("a chain that nobody can stop", 'falling dominoes ("collapse")'), ("a wish that is made with patience", 'a sheet that is folded to a crane ("origami")'), ("guilt and a second chance", 'a prison door ("justice")'),
          ("somebody who stays awake for others", 'a lighthouse ("remains")'), ("praise for what is ordinary", 'a shoe on a pedestal ("honor")'), ("care over many years", 'a small tree and its scissors ("absorbed")'), ("how small our traces are", 'steps that the sea takes ("shore")')]
SHOWN = 7

HERE = os.path.dirname(os.path.abspath(__file__))
WHOLE = os.path.join(HERE, "samples", "ai-11-problems.txt"), os.path.join(HERE, "examples", "ai-11-problems", "ai-11-problems-story.json")      # a text, and the story made of it


def whole(source):
    """A complete example for the task: a text and its story. Nothing if it is the text to be told now: the writer would only copy the answer."""
    text, story = (open(p, encoding="utf-8").read().strip() for p in WHOLE)
    if text == source.strip():
        return ""
    return f"""
EXAMPLE OF A WHOLE FILM (another subject, 4 minutes). See how the list becomes speech, how each idea gets its picture, and how the mood rises and falls.
Take nothing from it but the craft: no sentence, caption, title or color. It is older than some of the rules above (it has no "morph" and too few short scenes): the rules count.
ITS SOURCE
{text}
ITS STORY
{json.dumps(json.loads(story), ensure_ascii=False)}
"""


def varied(source):
    """-> (what a feeling can be, the short example), another choice for each source"""
    r, some = Rng(zlib.crc32(source.encode())), list(THINGS)
    picked = [some.pop(r.below(len(some))) for _ in range(SHOWN)]
    end = {**ENDS[r.below(len(ENDS))], "tension": .3, "energy": .6, "brightness": .7}
    return ", ".join(f"{a} is {b}" for a, b in picked), {**EXAMPLE, "scenes": [*EXAMPLE["scenes"][:-1], end]}


def ask(writer, task):
    done = subprocess.run([*shlex.split(writer), task], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if done.returncode:
        raise SystemExit(f"the writer failed ({writer}): {(done.stderr or done.stdout)[-600:]}")
    return done.stdout


def parse(text):
    """-> (the story, []) or (None, what is wrong). There may be words around it, with braces too: the longest object counts"""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    best, bad, at = None, None, 0
    while (at := text.find("{", at)) >= 0:
        try:
            got, end = json.JSONDecoder().raw_decode(text, at)
            if best is None or end - at > best[1]:
                best = got, end - at
            at = end
        except json.JSONDecodeError as e:
            if bad is None or e.pos - at > bad[0]:           # the one that went well for longest is the story with a mistake in it
                bad = e.pos - at, str(e)
            at += 1
    if bad and (best is None or bad[0] > best[1]):
        return None, [f"not valid JSON: {bad[1]}"]
    return (best[0], []) if best else (None, ["the answer has no JSON object"])


def thin(say):
    """Fewer short pauses: the last one in the scene stays, where the point is made, and in a long scene one in the middle"""
    parts = re.split(r"\s*\[beat\]\s*", say)
    n = len(parts) - 1
    keep = {n} | ({(n + 1) // 2} if n > 4 else set())
    return parts[0] + "".join((" [beat] " if k in keep else " ") + p for k, p in enumerate(parts[1:], 1)) if n > 1 else say


def given_photos(folder):
    """The photographs that the user has put into the folder of the film"""
    here = os.path.join(folder, "photos")
    some = sorted(f for f in os.listdir(here) if re.search(r"\.(jpe?g|png|webp|tiff?)$", f, re.I) and not f.endswith(".depth.png")) if os.path.isdir(here) else []
    path = os.path.join(here, "SOURCES.json")
    told = json.load(open(path)) if os.path.exists(path) else {}
    if not some:
        return "\nThere are no photographs for this film: do not use the picture \"photo\".\n"
    return ("\nPHOTOGRAPHS for the picture \"photo\" (use only these names; you cannot see them, so say nothing about what is in them that their name or title does not tell):\n"
            + "\n".join(f"- {f}" + (f": '{told[f]['title']}', {told[f].get('by') or 'maker unknown'}; only for its structure: use an abstract style" if f in told else "") for f in some) + "\n")


def causal_block(source):
    """A causal map of the source's ideas — what they do to one another — as creative material for the writer.
    It is analysis, not content: the writer uses it to choose pictures, analogies and the flow of scenes, and never reads it aloud.
    Empty when the causal engine is not built or the source touches no concept."""
    try:
        import causality
        names, S, K = causality.load()
        if names is None:
            return ""
        low = source.lower()
        idx = {n: i for i, n in enumerate(names)}
        found = []
        for name in names:
            hits = sum(len(re.findall(r"\b" + re.escape(v.lower()) + r"\b", low)) for v in {name, name.replace("_", " ")})
            if hits:
                found.append((hits, name))
        if not found:
            return ""
        found.sort(key=lambda t: (-t[0], t[1]))
        Sn = causality.normalize(S)
        lines = []
        for hits, name in found[:8]:
            a = idx[name]
            # kinds and targets come from K (aligned with S); normalized strengths are looked up by target,
            # because normalize() reorders each row and would misalign a positional read against K.
            kr = K[a].tocoo(); sr = S[a].tocoo(); nr = Sn[a].tocoo()
            norm = {nr.col[i]: nr.data[i] for i in range(len(nr.data))}
            edges = [(norm.get(sr.col[i], sr.data[i]), causality.KINDS[int(kr.data[i])], names[sr.col[i]]) for i in range(len(sr.data))]
            helps = sorted([e for e in edges if e[0] > 0], reverse=True)[:4]
            hinders = sorted([e for e in edges if e[0] < 0])[:2]
            if not helps and not hinders:
                continue
            lines.append(f"  {name} — " + ", ".join(f"{kind} {t}" for _, kind, t in helps + hinders) + ".")
        if not lines:
            return ""
        return ("\nCAUSAL MAP of the topic (what these ideas do to one another; use it to choose pictures, analogies and the order of ideas — "
                "do not read it aloud, and do not state it as fact from the source; the source stays the only source of facts):\n"
                + "\n".join(lines) + "\n")
    except Exception:
        return ""


def morphs(story):
    return [(n, s) for n, s in enumerate(story["scenes"], 1) if isinstance(s, dict) and s.get("picture") == "morph" and isinstance((s.get("with") or {}).get("shapes"), list)]


def near(word, count=3):
    """The things nearest to a word, by the associations of idea_generator, that people will know when they see them"""
    mind, things = associative()
    seeds = seeds_of(mind, word) if mind else []
    if not seeds:
        return []
    import numpy as np
    start = np.zeros(len(mind.names), np.float32)
    start[seeds] = 1
    x = mind.diffuse(start) * mind.rare
    return [mind.names[i] for i in np.argsort(-x) if x[i] > 0 and mind.names[i] in things][:count]


def dust(story):
    """What is wrong with the morphs of a new story. (Not in story.py: the older stories stay as they are)"""
    some, most = morphs(story), math.ceil(len(story["scenes"]) / 3)
    out = [f"{len(some)} of {len(story['scenes'])} scenes are morph, at most {most} may be: give the others a picture that shows a thing or a place"] if len(some) > most else []
    for n, s in some:
        for word in s["with"]["shapes"]:
            if isinstance(word, str) and not symbols.readable(word):
                other = near(word)
                out.append(f"scene {n}: morph: nobody could read a picture of '{word}'; take a thing that one can draw" + (f", near to it are {', '.join(other)}" if other else "") + ", or another picture than morph")
    return out


def drawn_things(story):
    """Leaves out each shape that cannot be read; if none is left in the scene, the nearest thing takes its place"""
    for _, s in morphs(story):
        some = [k for k in s["with"]["shapes"] if isinstance(k, str)]
        s["with"]["shapes"] = [k for k in some if symbols.readable(k)] or list(dict.fromkeys(q for k in some for q in near(k, 1))) or some


@functools.cache
def associative():
    """-> the associations of idea_generator, and the things in it that can be drawn; or None, if it is not there"""
    try:
        import associate
        mind = associate.Mind()
        return mind, {k for k in associate.read_drawable() if k in mind.names and symbols.readable(k)}
    except (ImportError, OSError) as e:
        print(f"without associations: {e}", flush=True)
        return None, set()


def seeds_of(mind, text, most=6):
    """The concepts that a text speaks of, the most frequent and the rarest first"""
    import associate
    low = f" {re.sub(r'[^a-z ]+', ' ', text.lower())} "
    some = associate.seeds_in(mind, text)
    return sorted(some, key=lambda i: -low.count(f" {mind.names[i]} ") * float(mind.rare[i]))[:most]


def associations(text):
    """What the words of the text bring to mind, for the writer: ideas that a language model would not have. Empty without idea_generator"""
    mind, _ = associative()
    seeds = seeds_of(mind, text) if mind else []
    if not seeds:
        return ""
    own, count = {w for s in seeds for w in mind.names[s].split()}, collections.Counter()
    for seed in range(6):                                            # six trains of thought; what comes back in several counts more
        x = mind.think(seeds, Rng(seed + 1), .5)
        count.update([mind.names[i] for i in x.argsort()[::-1][:60] if not own & set(mind.names[i].split())][:30])
    some = [k for k, _ in count.most_common(24)]
    return f"""
WHAT IT BRINGS TO MIND (by a net of associations that does not know the story): {', '.join(some)}.
Most of it will not fit. If one or two of these are true to the matter and not the first thing that everybody would think of, let them choose a picture or an analogy. Never list them, and do not mention this.
"""


def write(source, folder, mood, scheme, why, minutes, writer, who, series=None, show=True, audience=None, think=None):
    """scheme: the colors, or None: the writer chooses them by the subject; show: with the whole example"""
    things, example = varied(source)
    example.update(character="light", font="Cabin")
    if not scheme:
        example.update(colors={"background": "FBF3E4", "main": "B8772E", "accent": "2F6F8F"}, colors_why="Flour and crust, and the blue paper of the flour bag.")
    task = TASK.format(words=round(minutes * 115), scenes=max(4, round(minutes * 3.2)), pictures=pictures.catalogue(), mood=mood, source=source, color_task=looks.task() + ("" if scheme else "\n" + color_world.task(who)),
                       example=json.dumps(example, ensure_ascii=False), whole=whole(source) if show else "", causal=causal_block(source), things=things, brings=associations(think or source)) + given_photos(folder)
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
            if attempt > 2:
                drawn_things(story)                                  # (a small model may never find a thing for each: then the nearest one is taken)
            bad = stories.wrong(story)
            bad += [x for x in dust(story) if attempt < 3 or "morph, at most" not in x] if not bad else []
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
            if stories.pauses(story) > .5:                           # (small models put one after nearly every sentence)
                for s in story["scenes"]:
                    s["say"] = thin(s["say"])
            story["mood"] = mood
            story["seed"] = 1 + zlib.crc32(story["title"].encode()) % 9999      # (each film its own: else all begin with the same instruments)
            if audience:                                             # (what the user says counts more than what the writer thinks)
                story["audience"] = audience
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
    p.add_argument("--audience", help="whose people are drawn: world, a country such as Switzerland, or several with + between; without it: the country that the film is about, or else the world")
    p.add_argument("--minutes", type=float, default=3)
    p.add_argument("--writer", default=LOCAL)
    p.add_argument("--think", help="words from which the associations start; without it: the source")
    p.add_argument("--no-example", action="store_true", help="without the whole example in the task (to compare)")
    o = p.parse_args()
    if o.audience:
        try:
            people.shares(o.audience)
        except ValueError as e:
            raise SystemExit(str(e))
    who = color_world.creator()
    scheme, why = color_world.given(o.colors, o.series, who)
    if scheme and scheme not in colors.SCHEMES:
        scheme = colors.scheme(scheme)
    if scheme and colors.wrong(scheme):
        print("WARNING: " + "; ".join(colors.wrong(scheme)))
    s = write(open(o.source, encoding="utf-8").read(), o.folder, o.mood, scheme, why, o.minutes, o.writer, who, o.series, not o.no_example, o.audience, o.think)
    print(f"colors: {json.dumps(s['colors'])}, {s['colors_why']}\nletters: {s['font']}, character: {s['character']}")
    print(f"{o.folder}/story.json: '{s['title']}', {len(s['scenes'])} scenes, {sum(len(x['say'].split()) for x in s['scenes'])} words")


def test():
    good = {"title": "A {b} c", "scenes": [{"say": "x"}]}
    j = json.dumps(good)
    for text in (j, "Here {it} is:\n```json\n" + j + "\n```\nI used {braces}, and {\"a\": 1}.", "<think>{no}</think>" + j):
        assert parse(text) == (good, []), text
    assert parse("none")[0] is None and parse(j[:-3])[0] is None and "not valid" in parse("so: " + j.replace('"say": "x"', '"say" "x"'))[1][0]
    scene = lambda *shapes: {"picture": "morph", "with": {"shapes": list(shapes)}, "say": "x"}
    other = {"picture": "globe", "say": "x"}
    assert all(symbols.readable(k) for k in ("hourglass", "clock", "owl", "boat", "bread", "key")) and not any(symbols.readable(k) for k in ("dementia", "purpose", "water", "field", "memory"))
    assert dust({"scenes": [scene("owl", "clock"), other, other]}) == [] and len(dust({"scenes": [scene("owl", "dementia"), scene("key"), other]})) == 2
    fixed = {"scenes": [scene("water", "clock", "qqq")]}
    drawn_things(fixed)
    assert fixed["scenes"][0]["with"]["shapes"] == ["clock"], fixed
    fixed = {"scenes": [scene("time")]}
    drawn_things(fixed)
    assert all(map(symbols.readable, fixed["scenes"][0]["with"]["shapes"])), fixed
    associative(), causal_block("A clockmaker with memory loss.")
    import causality                                                  # (both parts of idea_generator are found, whichever comes first)
    assert "\n" in associations("A clockmaker with dementia repairs clocks.") and associations("qqq zzz") == ""
    seen, ends = set(), set()
    for k in range(60):                                                  # every end and every thing comes, and each is a scene that can be made
        things, example = varied(f"source {k}")
        assert things == varied(f"source {k}")[0] and things.count(" is ") >= SHOWN
        seen |= {a for a, _ in THINGS if a + " is " in things}
        ends.add(example["scenes"][-1]["picture"])
        assert not [x for s in example["scenes"] for x in pictures.PICTURES[s["picture"]].wrong(s.get("with", {}))], example
    assert len(seen) == len(THINGS) and len(ends) == len(ENDS), (len(seen), ends)
    assert all(re.search(r'\("(\w+)"\)', b)[1] in pictures.PICTURES for _, b in THINGS)
    print("write_story all right")


if __name__ == "__main__":
    test() if sys.argv[1:] == ["test"] else main()
