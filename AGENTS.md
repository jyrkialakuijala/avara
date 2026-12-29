# avara, for agents

You are making a film for somebody. `docs/Guide.md` says how the tools work; this says how to decide what they leave open.

## The story

If you write `story.json` yourself, read `examples/ai-11-problems/README.md` first: a text, the story made of it, how the scenes look, and what to learn from
it and what not. Check yours with `python3 story.py films/NAME`.

Before you choose the pictures, look at `library/README.md`: scenes that worked, what each can say, and what we learned while drawing them. `python3 library.py find "words"` searches it.
Begin from an entry and change it; do not take the same ones for every film. When you have made a scene that is worth keeping, add it (`python3 library.py add`).

## The people

Those who are drawn stand for the population of the world, by its numbers. Never pick skin or hair by hand. If the user names an audience, pass it on (`--audience Switzerland`). If the film is about
life in one country, set `"audience"` in the story; avara also notices it by itself when the country is in the title or is named again and again.

## The look: colors and letters

Decide it before the story is written, in this order. Stop at the first one that answers.

1. **The user said it.** Pass it on: `--colors NAME`, or three colors `background,main,accent`. If they said it in words ("like an old photograph"), turn
   the words into three colors and tell them which.
2. **The film belongs to a series.** Then it must look like the others: `--series NAME`. `python3 color_world.py` lists the series. If the user speaks of
   "the next one", "part 2" or "another like that", it is one. The first film of a series fixes the colors for the rest.
3. **The creator has preferences.** They are in `~/.config/avara/creator.json` (or the file in `AVARA_CREATOR`), and `color_world.py` uses them by itself.
   A fixed `accent` with free other colors is often the best: every film is recognized, and each still suits its subject.
4. **The subject.** Leave `--colors` out: the writer of the story chooses, and `colors_why` in `story.json` says why. If you write the story yourself,
   do the same.

### When you know who the user is, but there is no such file

- Look only at what is meant for you: your own memory of this user, what they said in this conversation, and `colors` in the earlier
  `films/*/story.json`. A color they chose or praised counts; one that a program chose for them does not.
- Do not search their mail, photos, home page or accounts for their taste, unless they ask you to.
- If you find something, use it and say so in one line: "I kept the amber of your last two films."
- If you find nothing, do not ask before the first film. Let the subject decide, show a draft, and ask then: people know what they like when they see it.
- When they have said the same thing twice, offer to write it to `creator.json`. Write it only after a yes, and only taste: no names, no other
  facts. `likes` and `avoids` are sent to the model that writes the story, which may be a service elsewhere.
- Several people may use this computer. If the file seems to be somebody else's, set `AVARA_CREATOR` to another one.

### Choosing by the subject

This is the usual case, and it is automatic. If you write the story yourself, set `character`, `colors`, `colors_why` and `font` in it.

- First the character (`python3 looks.py`): `serious`, `light`, `comic`, `children` or `fine`. The lighter the topic, the lighter the colors; comical topics
  get cheesy ones, topics for children saturated ones, fine art and dining little stimulation. The font goes with it.
- It is the audience and the tone that count, not only the subject: cats for children is `children`, cats in veterinary medicine is `serious`.
- A joke about something that hurt people is not `comic`.
- Ask what the subject looks like, or in which light one would meet it: a beehive is dark brown and honey, a glacier is blue-black and the pink of a low
  sun. For something abstract, take the mood.
- Leave out the first cliche: technology is not always blue, nature not always green, danger not always red.
- Colors mean different things in different places: white is for weddings in one and for mourning in another. For flags, parties, religions, illness and
  death, prefer the material or the place to a symbol.
- main must be easy to see on the background, and accent clearly another hue. `colors.wrong()` and `looks.unfit()` check it.
- **The colors also choose the instruments**, because the lights are played: an orange accent is a marimba, yellow a harp, green a flute, blue a celesta,
  violet a music box, red pizzicato, white a glockenspiel. A grave film with a white accent will glitter. Look at both.

- **The number of things in a picture chooses how many play**: a crowded picture has the ensemble, short and small things sound grainy, and one large
  thing alone is a solo. For an intimate sentence take a picture with little in it.

Look at the result before the long render: `python3 film.py films/NAME --sheet`.
