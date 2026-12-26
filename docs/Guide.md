# The avara guide

How to make a film, what decides its look and its music, and which file does what. The [README](../README.md) says what avara is.

## Making a film

```bash
./make_video.sh TEXT.txt NAME --mood "..." --minutes 3 --draft    # a quick look: 640 x 360, 12 frames per second
./make_video.sh TEXT.txt NAME                                                    # the film: 1080p, 30 frames per second
```

The result is `films/NAME/NAME.mp4` (or `NAME-draft.mp4`), with subtitles.

**The story is the place to work.** A language model turns the text into `films/NAME/story.json`. From then on that file is yours: edit it and run
the command again. Only changed sentences are spoken again. Read what the model wrote: it can leave things out or get them wrong.

```json
{
  "picture": "tree",
  "say": "A plan is a path through a tree of choices. [beat] One wrong turn near the root spoils everything above it.",
  "caption": ["One turn", "near the root", "can spoil the whole plan"],
  "tension": 0.4, "energy": 0.45, "brightness": 0.4
}
```

- `[beat]` is a pause, an empty line a longer one. `[climax]`, exactly once in a film, is the silence into which the music culminates.
- `tension`, `energy` and `brightness` are the mood in numbers. They lead the music.
- `camera` is `out` or `in`: how the camera arrives at this scene.
- `pronounce`, for the whole film, spells difficult words in Kokoro's notation: `{"SRAM": "ˈɛsɹæm"}`.

Quick looks while you edit:

```bash
python3 story.py films/NAME                       # is the story in order?
python3 film.py films/NAME --sheet                # three moments of every scene: films/NAME/work/sheet.png
python3 film.py films/NAME --from 60 --to 70      # ten seconds, without sound: films/NAME/work/piece.mp4
```

**A picture of your own:** put a subclass of `Picture` into `films/NAME/pictures_more.py`. Its name in small letters is then a picture like the others.
It draws from the time only, `draw(v, t, u)`, and `anchor` is the place where the picture before it becomes a light. `pictures.py` has 19 examples.

## The look

You do not have to choose colors or letters. The writer of the story names the character of the subject and picks both to suit it, with a reason
that you can read in `story.json`:

| Character | for | Colors | Letters |
|---|---|---|---|
| `serious` | science, technology, history | light in the dark | Inter, Roboto Slab, PT Serif |
| `light` | everyday life, travel, gardens, good news | daylight, fresh | Lato, Cabin, Comfortaa |
| `comic` | jokes, absurd facts, human foolishness | cheesy on purpose | Lobster Two, Comic Neue |
| `children` | films made for children | saturated, like a paint box | Comic Neue, Andika, Comfortaa |
| `fine` | fine art, fine dining, poetry | muted, much rest | EB Garamond, Linux Libertine |

The choice is measured, so a film about fine dining cannot come out in neon. And since the lights play instruments, the colors are heard, too.

You can always decide yourself: `--colors ember`, or three colors, `--colors 081217,1C8C93,FFB25A` (background, main, accent). Films of one
`--series` look alike. Somebody who makes many films can keep a taste, one accent for all of them, or a palette for each character, in `~/.config/avara/creator.json`:

```json
{"accent": "FF9D3D", "likes": "blue and brown, warm lights", "avoids": "neon"}
```

![The same scene in the schemes alasin, deep-water, ember, forest, aurora and dawn](colors.png)

`python3 colors.py` lists these six schemes, `python3 looks.py` the characters. `color_world.py` has the rules, and `AGENTS.md` tells an agent how to
choose for somebody.

## The music

The narration is known before the first note is played, so the music can plan around it.

| When | the music |
|---|---|
| the narrator is about to speak | begins hardly any note that would ring into the word; what sounds fades like a player's decrescendo, and a compressor adds 2.5 dB at most |
| the narrator speaks | is calmer, keeps out of the voice's range, and starts hardly any notes on a p, t or k |
| the narrator pauses | may give one player a solo, longer in a longer pause, over before the next word |
| a light appears | plays a note: its height is the pitch, its side the direction, its color the instrument |
| a light is suddenly there | strikes hard, and its light falls on the background, and a little on the air |
| a light fades in | blends in, too: a soft grain without a stroke (a Gabor window), from the held relative of the instrument |
| a light moves | holds that note, and changes it when the light turns: a semitone for every 10 degrees |
| the camera zooms out | rises an octave without getting thin, and lands on a wide, open chord |
| the camera zooms in | sinks an octave, gains brilliance, and comes to rest in a consonance |
| the great moment comes | brings everybody in, on the second |

The lights and their instruments are in the [README](../README.md#every-light-is-a-note).

Whatever goes on for long is softened a little, so that it stays variety and does not become a habit.

## How it works

```text
text ── language model ──> story ── Kokoro ──> voice and timeline
                                                 │
                    ┌────────────────────────────┼──────────────────────────┐
                    ▼                            ▼                          ▼
              the picture ── lights, zooms ──> music <── pauses, spectrum ── the voice
                    │                            │                          │
                    └────────────────────────> film <───────────────────────┘
```

| Part | Files |
|---|---|
| Everything, in order | `make_video.sh` |
| Story | `write_story.py` writes it, `story.py` checks it and sends mistakes back to the writer |
| Voice | `narrate.py`, `timeline.py`: speech, pauses, subtitles |
| Picture | `film.py`: camera and frames; `pictures.py`, `stage.py`: what is drawn; `looks.py`, `colors.py`, `color_world.py`: colors, letters, and who decides them |
| Music | `music.py`: from the picture's movement to the finished mix; `lights.py`, `paths.py`: lights as notes; `zooms.py`; `solos.py` |
| Synthesizer | `engine/`: a patch for a copy of pajupilli's ambient engine; `engine/build.sh` builds it, pajupilli itself is only read |
| Judges | `judge.py`: words on the screen, levels, and, if Whisper is installed, whether the words can still be understood under the music |
| Benches | `bench_speaker.py`, `engine/onsets.mjs`: how well the music keeps away from the voice |
| Chance | `rng.py`: xoshiro256**, seeded, so the same story and seed play the same music |

The rules of the music have tests: `python3 lights.py test`, and the same for `paths.py`, `solos.py` and `zooms.py`. `python3 reach.py` tells
whether every instrument they name can be heard over its whole range.

## What it needs

- Linux with `python3` (pycairo, NumPy), `node`, `ffmpeg` and the fonts that `python3 looks.py` lists
- [Kokoro](https://github.com/hexgrad/kokoro) for the voice, in `~/kokoro/kokoro` with its own `.venv`
- If you like: `faster-whisper` with its model `small`, only to check the finished sound. It takes no part in making the film: the voice is Kokoro's
- pajupilli in `~/pajupilli` for the music, and Emscripten in `~/emsdk` to build the patched copy
- `pi` with a local model, the default story writer. Another writer: `--writer 'COMMAND'`
- If you have it: `batchli`, a job queue. It draws the full-size picture in pieces. Without it `make_video.sh` does the same by itself, up to four
  pieces at a time, fewer on a small computer

Before the heavy work, `make_video.sh` waits until no alasin job is running (or queued, if there is batchli). `--now` does not wait.

## Also here

[examples/ai-11-problems](../examples/ai-11-problems/README.md): what came out of `samples/ai-11-problems.txt` at each step, and what a writer of stories, human or AI, can
learn from it.

[MusicWords.md](../MusicWords.md): a thousand words and what the music could do with each of them. The images of the README and of this guide are
drawn by avara: `python3 docs/make_images.py`.
