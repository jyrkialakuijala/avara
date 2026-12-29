# What the Lenses review of 27 December was worth

2026-12-27. One review, 48 findings, by a panel of models; it stopped at its budget, so it is not complete. Each was checked against the code. **Fixed** is done, **banked** is right but its time
has not come, **refuted** is wrong or does no harm. The review itself (`LensesReview.md`) is not in git; the names below are its own.

## Fixed

| Finding | What was done |
|---|---|
| Tef776a47 inputs beyond the engine's limits overwrite its memory | `speech.mjs`, and `strikes.mjs`, which had the same fault: an error that says how many are too many |
| Tf7443e16 the width of a row is not checked | `patch.py` stops the build if `speech.mjs` has another layout or other limits |
| T172e2bb2 `build.sh FOLDER` could delete a folder, or lose its result | relative to the caller; only an engine is replaced; its own staging folder |
| Tf3fc9268 an old `engine/built` goes unnoticed | a stamp; `music.py` warns. It does not build by itself, since another film may be using the engine |
| Tbaf41996 a silent recording takes all the room | every band is free |
| T9ba8b03b lights out of order are dropped | sorted. `music.py` always sorted them: only a file made by hand was at risk |
| T6c05b868 `onsets.mjs` counts beyond the end | stops there; `-` instead of NaN |
| T1798cc41 `tones.bin` is read unchecked | its name, length, players and pitches are checked |
| T88fa8c88 silent music becomes NaN | silence stays silence |
| T65777885 a dead queue makes a draft wait forever | stops after three looks and names `--now` |
| T608ac1a8 previews with old timing | `film.py` lays the story out again with the spoken lengths, and warns if anything moves |
| T84a864aa the check of `neural` tests corals | says NOT CHECKED |
| T1bf87ef0 networks are not checked | version, sizes and finite numbers, with an error that names the file |
| T61e6b6f9 a half-written network can be read | written beside it, then renamed |
| Td84e5f2a the third rule of `convolved` is never used | not as proposed: the third is almost all white, and the second, which was used, went dark within 10 s. Only the first is left |
| Ta8dac8aa points jump | said in the module |
| Tfecebddb old pairs hide new ones | the 12 best are taken from those that may be asked |
| Tce83b4ad `--most 0` asked 40 questions | 0 is 0, negative is refused |
| T05141db9 sparse answers are thrown away | they count if the line is whole |
| T66b4169c `batchli` and `pi` are not named | README, and a message instead of a traceback |
| T50f79c99 the matrix is built twice | once |
| T760f8dfc only the first 600 concepts are searched | all |
| T42071b96 another order of concepts goes unnoticed | a fingerprint at the end of `associations.bin` |
| Td67585ec `x-ray` is not found in a text | the exact name first, then its parts; names of any length |
| Tda6ad726 rules of `concepts.txt` | in its header; mistakes are named |
| Td84ca343 what `--wild` does | README and `associate.py` |
| T6dbc282c the area under the curve | the README says against what it is measured. The error is at most 0.02, since a concept has at most 100 links of 5130 |
| T0ed91d88, Ta911bd46, Td4c54aa1, Tcbba06b4 `music_words.txt` | a key in the header; the codes of digital, binary, random and probable; the 26 words left out are printed |
| Td27f918a, T623a11c2, Te2a1ac25, T05ff7f0f, Tedec4b74 the READMEs promise too much | word times are estimates; which story made the pictures; what the judge samples; where the example is older than the rules (the writer is told, too) |
| T033f1ae1 the caption "every generation narrower" | "each generation can be narrower", in the example. The finished film still has the old one |
| T2d21dcac the Moon in `films/tides` | new, half, full, half. `tides.mp4` was drawn before |
| T004e8371, T4245121c music that does not fit into the pause | loop, count, poetry and layer now sound after the words. Soft held sounds that are longer than a pause (ocean, tide, climate) may go on under the voice, and compression makes the room: decided by Jyrki, 2026-12-27. `music.py` has such a compressor, of at most 2.5 dB; whether that is enough for them can be heard when a program plays the list |

## Banked

| Finding | When |
|---|---|
| Tf14f01b9 `automata.WORDS` belongs to the last film constructed | when one process draws two films in turn. Now each draws one, or finishes one before the next |
| T2ec90258 10 of the 16 bytes of `decompress` are never seen | if its 2.5 s for a form ever matter. The random draws must stay the same, or films change |
| Ta0c0bd06 "crash" and "crash of a system" are two keys | when a program looks words up in the list: then one word with several senses |
| T05e6ed6f `#` is a heading in `name_ideas.txt` and a comment in `music_words.txt` | if names are collected again; avara has its name |

## Refuted

| Finding | Why |
|---|---|
| Tae38611a `speech48.wav` stays after its last use | it is not the last: `judge.py` takes the speech out of the mix with it. The spoken text is also in `work/speech` and `timeline.json`: who wants it gone removes `work` |
| T6f3278c4 `decompress` loses the narration after 4000 bytes | nobody reads the words in the picture: they are bytes to copy patterns from. A letter cut in two raises nothing, since they are never decoded. Only the comment was wrong (`themes.py`), and is mended |
| Ta5ee6ad8 the search for pairs grows with the square of the vocabulary | true, but the format ends at 8191 concepts, 2.6 times the work of today's 5130, which takes 10 s before questions that take minutes |
| T9caad713 the logarithm in `Speaker::at` is calculated again and again | tens of milliseconds for a film, by its own estimate: not worth a change of the engine |

# The second review: the end of its list

2026-12-28. A Lenses review by the local model (36 problems). Its list was removed before it was read; the last nine findings were still in the log, and one of them was cut off. Checked against the code.

## Fixed

| Finding | What was done |
|---|---|
| T9cbf012e no great moment when `[climax]` is followed only by a mark | `timeline.py`, with a test |
| T587b4685 `months: [12, 3]` ran backwards through summer | always forwards |
| T21927da5, T2bba87c7 `reach.py` does not check the glide, and guesses the range of the steps | both from the window in the engine; the marimba and xylophone of `ticks.py` too |
| Ta84d406b braces around the story make a good answer look invalid | the longest JSON object counts, with a test |
| Tb204a366 bad coordinates crash or misplace the camera | two numbers within the range of angles, or "no place is known" |
| T4ee7cbfb the place of `[climax]` is not checked | from 60 % to 95 % of the estimated length, for films of 4 scenes or more |

## Banked

| Finding | When |
|---|---|
| T73850329 the wait for alasin is made for one computer | elsewhere it finds nothing and does not wait, which is right there. A setting if Jyrki wants one. Found beside it and fixed: it saw only `alasin`, not its sister projects |

## Nothing to do

| Finding | Why |
|---|---|
| (cut off) without `neural/*.npz` the form `neural` becomes corals | five networks are there since today |
