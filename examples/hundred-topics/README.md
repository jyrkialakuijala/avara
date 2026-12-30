# A hundred imaginary films: where do they land?

A hundred topics of short films that do not exist (`topics.txt`). Two ways were asked for images, and neither knew of the other or of `library/`:

- the associations of `idea_generator/` (`generator.json`)
- a local language model of 35 billion parameters, six images for each film (`model.jsonl`)

`python3 examples/hundred-topics/land.py` tells how to repeat it.

## What they come back to

Number of films of a hundred, for the main families of images:

| Image | Model | Generator | Picture in avara |
|---|---|---|---|
| door, gate | 19 | 6 | `room` door, shut |
| chair, bench | 16 | 6 | `room` chair |
| stairs, ladder | 13 | 5 | `room` stairs |
| clock, hourglass | 12 | 13 | `clock` |
| tree, stump | 12 | 13 | `remains` stump |
| house, ivy, ruin | 11 | 9 | `remains` house |
| candle | 10 | 3 | `room` candle |
| well, bucket | 10 | 1 | `dryland` well |
| wall, fence | 10 | 2 | `passage` wall |
| rope | 9 | 0 | `remains` rope |
| suitcase, trunk | 8 | 1 | `remains` suitcase |
| key, lock | 7 | 6 | `passage` key |
| rails, station | 7 | 8 | `passage` rails |
| bell | 6 | 4 | `passage` bell |
| boat, ship | 5 | 12 | `dryland` lake, `remains` bottle |

- The generator goes to symbols (hourglass, buried treasure, a shore without a ship), the model to worn things of a household (a rusted hinge, a hollowed step, the pale place where a picture hung).
- They like the same things, but seldom for the same film: both chose a door in 5 films. So each has ideas that the other lacks.

## What the story writer makes of it

A trial with the first four topics (`stories-before/`), written by the same local model. Its task names most of these pictures as examples, so this shows whether it uses them well, not whether it would find them.

- All four stories were valid at the first attempt, and each has one or two of the metaphors, as the task asks.
- They fit: the abandoned house and the empty chair for two sisters who do not speak, the suitcase for a village that is flooded.
- **`morph` with words that are not things is weak.** The writer asks for "dementia", "purpose", "disappearance", and what is drawn is a sign that nobody can read; for "water" an anchor came.

## All hundred

`python3 examples/hundred-topics/land.py films` then wrote the stories (`stories/`) with a changed writer: `morph` takes only things that one can draw, and the words of the topic bring associations from `idea_generator/`.
99 of 100 became a valid story, most at the first attempt; `the-translator` failed four times. They have 605 scenes and use 53 pictures; 24 were never chosen.

| Picture | Stories of 99 | |
|---|---|---|
| `constellation` | 99 | always the last scene: the task demands it |
| `room` chair | 42 | whoever is gone left a chair |
| `ways` | 34 | 33 of the 58 stories that were begun after the task had named it as an example, 1 of the 41 before |
| `relic` amber | 25 | the end of a story that wants to keep something |
| `garden` | 22 | the years go by |

- **The writer takes what its task names.** `constellation` and `ways` show it. A picture that is named as an example is no longer a choice.
- **It likes a chair and a piece of amber too much.** Each is right in its story, but not in every second film of a series.
- **The metaphors fit where the topic has things**: the light a nurse gives away until the well is dry (`burnout`), a last tour over the ice (`the-glacier`), rowing over one's own roofs (`village-under-water`).
- **They do not fit where a thing has no picture**: the last speaker of a language talks to the birds, and we see waves (`the-last-speaker`); a ring becomes a pepper (`the-diver`).
- **29 stories begin by saying that they are imagined**, because the task of this experiment said so. That is a mistake of the task, not of the writer.

The 34 stories with `ways` are not here yet: they need a picture that is not finished.

The writer was changed after this: the last scene is chosen by the story, each film sees other examples of metaphors, and the task no longer calls the topics imaginary. Four topics written again (`burnout`, `the-collector`,
`the-diver`, `the-last-speaker`) ended in four different ways, without an empty chair. `village-under-water` became a film, with three more scenes and another end: `films/village-under-water/story.json`.
