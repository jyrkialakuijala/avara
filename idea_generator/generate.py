#!/usr/bin/env python3
"""Makes original 8-bit ideas: a character, a theme, a conflict, effects and a chiptune. No product or company names.

  python3 idea_generator/generate.py                    one idea, with a new seed
  python3 idea_generator/generate.py --seed 7           the same idea every time
  python3 idea_generator/generate.py --count 5          five ideas
  python3 idea_generator/generate.py --wav DIR          also a short preview of each tune
  python3 idea_generator/generate.py --source DIR       also a text of each idea, for write_story.py and make_video.sh
  python3 idea_generator/generate.py --effects          the list of all generic effects
"""
import argparse
import json
import os
import shlex
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # avara's own rng.py
import associate
import chiptune
import ideas
from rng import Rng


def choice(rng, items):
    return items[rng.below(len(items))]


def sample(rng, items, count):
    pool = list(items)
    return [pool.pop(rng.below(len(pool))) for _ in range(count)]


def sprite(rng, size=12):
    """Mirrored figure: body, outline and eyes, two pixels per terminal row."""
    half = size // 2
    grid = [[0] * size for _ in range(size)]
    for y in range(1, size - 1):
        for x in range(1, half):
            chance = 0.25 + 0.7 * x / (half - 1)
            if x == half - 1 or rng.uniform() < chance:
                grid[y][x] = grid[y][size - 1 - x] = 1 if y < size // 2 else 2
    for y in range(size):
        for x in range(size):
            if not grid[y][x] and any(
                    0 <= y + b < size and 0 <= x + a < size and grid[y + b][x + a] in (1, 2)
                    for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0))):
                grid[y][x] = 3
    grid[3][half - 2] = grid[3][half + 1] = 4
    hue = choice(rng, [(203, 80), (80, 33), (220, 130), (141, 39), (208, 28)])
    colours = {1: hue[0], 2: hue[1], 3: 236, 4: 231}
    lines = []
    for y in range(0, size, 2):
        line = "    "
        for top, bottom in zip(grid[y], grid[y + 1]):
            fg = f"38;5;{colours[top]}" if top else "39"
            bg = f"48;5;{colours[bottom]}" if bottom else "49"
            if top:
                line += f"\x1b[{fg};{bg}m▀"
            elif bottom:
                line += f"\x1b[38;5;{colours[bottom]};49m▄"
            else:
                line += "\x1b[0m "
        lines.append(line + "\x1b[0m")
    return "\n".join(lines)


def draw_idea(rng):
    return dict(hero=f"{choice(rng, ideas.ADJECTIVES)} {choice(rng, ideas.ROLES)}",
                mood=choice(rng, list(ideas.MOODS)), ability=choice(rng, ideas.ABILITIES),
                flaw=choice(rng, ideas.FLAWS), place=choice(rng, ideas.PLACES),
                want=choice(rng, ideas.WANTS), opponent=choice(rng, ideas.OPPONENTS),
                twist=choice(rng, ideas.TWISTS), visuals=sample(rng, ideas.VISUALS, 3),
                sounds=sample(rng, ideas.SOUNDS, 3))


def images(idea, seed, wild):
    """What the idea makes one think of, and a scene for avara. Its own random numbers: the rest of the idea stays the same."""
    mind = associate.Mind()
    text = " ".join(idea[k] for k in ("hero", "ability", "place", "want", "opponent"))
    seeds = associate.seeds_in(mind, text)
    if not seeds:
        return [], None
    x, can = mind.think(seeds, Rng(seed), wild), associate.read_drawable()
    some = [(mind.names[i], [mind.names[k] for k in mind.bridge(max(seeds, key=lambda s: mind.link(s, i)), i, 2)]) for i in mind.surprises(seeds, x, 4)]
    shapes = mind.surprises(seeds, x, 1, can)
    return some, mind.scene(mind.stand_in(seeds, can, shapes[0]), shapes[0]) if shapes else None


def source_text(idea):
    """The idea as a text to be told: write_story.py takes only what the text says."""
    return f"""An imagined 8-bit game. Everything here is fiction.

The hero is the {idea['hero']}, who {idea['ability']}. The hero has one flaw: the hero {idea['flaw']}.
The story takes place in {idea['place']}. The mood is {idea['mood']}.
The hero must {idea['want']}. In the way stands {idea['opponent']}.
In the end it turns out that {idea['twist']}.

What the player sees: {'; '.join(text for text, _ in idea['visuals'])}.
What the player hears: {'; '.join(text for text, _ in idea['sounds'])}.
Images that go with it: {', '.join(name for name, _ in idea.get('images', []))}.
"""


def show(seed, wav_dir, source_dir, wild):
    rng = Rng(seed)
    idea = draw_idea(rng)
    idea["images"], scene = images(idea, seed, wild)
    hero, mood = idea["hero"], idea["mood"]
    print(f"=== idea {seed} ===\n{sprite(rng)}")
    print(f"Character  the {hero}, who {idea['ability']}")
    print(f"Flaw       {idea['flaw']}")
    print(f"Theme      {mood}: {idea['place']}")
    print(f"Conflict   must {idea['want']}, against {idea['opponent']}")
    print(f"Twist      {idea['twist']}")
    for title, table in (("Visuals", idea["visuals"]), ("Sounds", idea["sounds"])):
        for i, (text, cue) in enumerate(table):
            print(f"{title if i == 0 else '':10} {text} [{cue}]")
    for n, (name, bridge) in enumerate(idea["images"]):
        print(f"{'Images' if n == 0 else '':10} {name} (by way of {', '.join(bridge)})")
    if scene:
        print(f"Scene      {json.dumps(scene)}")
    tune = chiptune.compose(rng, mood, ideas.MOODS[mood], ideas.DUTIES)
    notes = [chiptune.note_name(chiptune.pitch(tune, d)) if d is not None else "-"
             for d in tune["lead"]]
    print(f"Chiptune   tonic {chiptune.note_name(tune['root'])[:-1]}, scale {tune['scale']} semitones, "
          f"beat {tune['beat_hz']} Hz, lead pulse width {tune['duty']}")
    print(f"  chords   scale degrees {' '.join(str(c + 1) for c in tune['chords'])}")
    for bar in range(chiptune.BARS):
        print(f"  {'lead' if bar == 0 else '':8} " + " ".join(f"{n:3}" for n in notes[bar * 8:bar * 8 + 8]))
    print(f"  advice   {tune['advice']}")
    if source_dir:
        os.makedirs(source_dir, exist_ok=True)
        path = os.path.join(source_dir, f"idea-{seed}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(source_text(idea))
        print(f"Source     {os.path.abspath(path)}")
    if wav_dir:
        os.makedirs(wav_dir, exist_ok=True)
        path = os.path.abspath(os.path.join(wav_dir, f"idea-{seed}.wav"))
        duration = chiptune.render(rng, tune, path)
        print(f"\n# {duration:.1f} s preview\necho 'Idea {seed}: {mood} theme for the {hero}'\n"
              f"mpv {shlex.quote(path)}")
    print()


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--count", type=int, default=1)
    parser.add_argument("--wav", metavar="DIR")
    parser.add_argument("--source", metavar="DIR")
    parser.add_argument("--wild", type=float, default=.5, help="how far-fetched the images are, 0 to 1")
    parser.add_argument("--effects", action="store_true")
    args = parser.parse_args()
    if args.effects:
        for title, table in (("Visuals", ideas.VISUALS), ("Sounds", ideas.SOUNDS)):
            print(title)
            for text, cue in table:
                print(f"  {cue:15} {text}")
        return
    seed = args.seed if args.seed is not None else int.from_bytes(os.urandom(4), "little")
    for i in range(args.count):
        show(seed + i, args.wav, args.source, args.wild)


if __name__ == "__main__":
    main()
