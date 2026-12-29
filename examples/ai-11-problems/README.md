# An example: from a text to a film

What came out of [`samples/ai-11-problems.txt`](../../samples/ai-11-problems.txt), a dense list of eleven problems, on the way to a film of 4 minutes. If you write stories for
avara, whether you are a person or an AI, this is what to aim for, in its
craft. It is older than some of the rules in `write_story.py`: it has no `morph`, and no scene of at most 20 words, where one in four should be so short. Where they differ, the rules count.

| Step | File | Made by |
|---|---|---|
| The text | [`samples/ai-11-problems.txt`](../../samples/ai-11-problems.txt) | anybody |
| **The story** | [`ai-11-problems-story.json`](ai-11-problems-story.json) | **an AI (Claude)**, in the place of `write_story.py`'s model |
| When each scene and spoken passage comes; the subtitles inside of a passage are estimated by their length | [`ai-11-problems-timeline.json`](ai-11-problems-timeline.json), [`ai-11-problems-narration.srt`](ai-11-problems-narration.srt) | `narrate.py`, from the spoken voice |
| What is seen | [`ai-11-problems-scenes.jpg`](ai-11-problems-scenes.jpg), one moment of each scene | `film.py` |

Only the story is for the AI to write. Everything after it is computed from the story: `make_video.sh` does that.

![One moment of each of the thirteen scenes](ai-11-problems-scenes.jpg)

## What to learn from it

- **A list becomes speech.** The source has headings, bullets and brackets; the story has short sentences that can be spoken.
- **The term comes after its meaning.** "Update a model, and it may lose what it already knew. That is catastrophic forgetting."
- **One idea, one picture.** A wrong step is a branch near the root of a tree, forgetting is new color over old, four times the work is a square.
- **Pauses carry weight.** `[beat]` stands before the turn of the thought, not after every sentence. `[climax]` comes once, at the end.
- **The mood has a course.** `tension` starts at 0.12, is highest near the end (0.6) and falls before the climax.
- **The end is more than a sum.** The last scene joins the subjects instead of repeating them.

## Where it takes liberties

Do not learn these: they go beyond the source. The Australian cities in the scene `odds` are only an illustration, "weight, balance and friction" and
"narrower" are free wording, and the last scene suggests connections that the source does not name. The rule is: only facts from the source.

## How it is used

`write_story.py` shows the source and the story to the model as a complete example, unless the text to be told is this one. `--no-example` leaves it out.
The colors are three here, as the writer gives them; the film itself used its creator's palette. `python3 story.py examples/ai-11-problems/ai-11-problems-story.json` checks the story.
