# A library of scenes

For whoever makes the next film, person or AI. Each entry tells what a scene can *say*, shows three moments of it, and gives the lines to begin from.
`python3 library.py find "loss and beginning again"` searches it.

It is here to begin from, not to choose from. If every film takes the same scenes, all films become one film.

## How to use it

1. Begin with the sentence that is spoken, not with a picture. What is the one thing that the listener should feel or understand there?
2. Look for an analogy that behaves like the idea: that grows as it grows, breaks as it breaks. A ladder in Go says "it was decided long ago" because it really was.
3. Take the nearest entry, and change at least one thing: the shapes, the way they change, the matter, the weather, the colors.
4. If nothing fits, make a new picture (`pictures_more.py` in the folder of the film), and add it here when it was good:
   `python3 library.py add films/NAME 3 a-short-name "what it can say" "why it works"`

## What we learned while drawing them

- **Real rules are more beautiful than invented motion.** Orbits, gears, chess moves, cars that brake: they are right in details that nobody would think of, and those who know the subject
  see it. Write a test for each rule; one of our gears stood half a tooth beside its place, and only a test saw it.
- **Something small should happen all the time, and one large thing in each scene.** Let the elements take turns: when the picture is busy, voice and music leave it room.
- **Repeat, but never exactly.** Every second stroke a little different, each element with a character that it keeps, and all of it wandering slowly (a 1/f spectrum).
- **People make a scene warm**, also when they are only a few round shapes. Give them something to do: a wave, a book, a cat.
- **Light is an instrument.** Every `spark` and `trail` is played by the music. Three to eight lights that mean something are better than a hundred.
- **Elements in a row can be heard.** `v.tick(count, x, y)` makes a small wooden strike as each is passed; good at 6 to 15 in a second, and only for some seconds.
- **Generations and iterations climb.** `v.tick(count, x, y, "level", height=...)` moves a chord or an arpeggio by a semitone with each level, and the last one is home. For things that go on from what was before, 3 to 15 of them; what is only counted keeps its small strikes.
- **What is said as a number is calculated.** The chances in poker, the pressure of the coffee, the date in the year.
- **A joke needs a light topic.** Gnomes and stagehands belong in few films. A fade to black belongs in every film, and it is the safe choice when a topic needs care.
- **Look at it, several moments beside each other, before you believe it.** The usual faults: a shape without its fill, something hidden behind something else, words too small, white on white in a
  light film, a thing that runs out of the picture, an outline that nobody recognizes.
- **Try it in a dark and in a light palette**, and with `"look": "paper"`.
- **People are sampled, never picked.** `people.families(n, seed)` draws them from the population of the world, with the same light on every face. A hand that picks "some variety" favors
  somebody without noticing; ours did.
- **Let the real thing be the drawing.** Atoms from the Protein Data Bank, a house of cards that a simulation lets fall, light bent by the true equation: each was better at the first try than anything invented, and it can be checked.
- **What life is made of has a right and a left.** Helices of proteins and DNA are right-handed; a mirrored axis makes them wrong, and biologists see it at once. `molecules.py` tests it.
- **Let the strongest picture have the screen.** A sky, a black hole, a cell: `"place": "solo"`, few words, a `[beat]`. And where there is a list, `"place": "background"` with `points`: the picture steps back while they are read, as the music does for the voice.
- **What grows by itself is the best background.** Memory in which programs spread, ice that closes: they change all the time, but slowly and everywhere, so they stay alive under the veil and never pull the eye away from the text.
- **A sign has no meaning alone.** What a hand, a cup or an emoji says depends on who reads it. Show the reader's face, too.
- **Give people joints.** With two bones in each arm and leg (`performers.body`) a figure can sit, kneel, dance and hold things. Look at the knees and elbows in every sheet: they are wrong first.
- **Attention is a subject.** Somebody who scrolls and somebody who paints sit equally still. What happens around them tells the difference: the day goes by unseen, or something grows.
- **A law makes a crowd alive.** Applause that falls into one beat, robots that double, dice that pile up to a triangle: a simple rule that is really calculated gives more than many hand-made movements.
- **Show the exception together with the rule.** Many small accidents make a bell; one large one among them, or extreme ones, do not. Whoever has seen only the bell has learned half of it.
- **What lasts needs something that does not.** Waves alone are a pattern; with footprints that one of them takes, and a day that passes above them, they are eternity.
- **In a comic scene the hero does nothing.** The machines may burst as they like; the coconut only blinks. What is broken stays in the picture, and so each failure adds to the last.
- **A conflict is a size, not a kind.** Doubt, debate, quarrel, fight and war are one line, and it can come down again. In the end it is small, not zero: they still differ, and talk. No weapons are needed, and a fade after it.
- **Show what a no is good for.** What was refuted lies in the ground and carries what holds. Beside it, the case where only one side may say no: the faults stay, and the tower leans.
- **Honor something plain.** A worn boot on a pedestal says more about appreciation than a crown does, when one has seen before how everybody walked past it.
- **Urgency is a rhythm.** Even ticks are patient. Tik-tok-tik-tok-tikety-tok hurries, though the clock goes no faster: the triplet stumbles forward, and the last tok falls on the moment that all wait for.
- **Each small animal has one feeling.** A ladybug alone is a summer moment, ants are work, bees bring something together, wasps are alarm. Take the one that the sentence means, not "insects".
- **Suspense needs an outline that comes late.** In a puzzle the inner pieces go first, one or two are tried the wrong way round, and all wait for the last one. Whoever knows the shape early stops looking.
- **Let the eye travel with a ball.** Between two sides that need each other, a ball says more than an arrow: it has to come back, and each concept is lit just when it is its turn.
- **Destruction is funnier when it grows.** Few stones, more stones, all of them. Let what was shot go back to its place and stay lit: the concepts are what one shall remember, not the heap.
- **A fold must mean something.** Fold the old page to what the next sentence is about: a boat for trade, a crane for peace. The real one appears on top of the paper, and the paper goes away behind it. A paper shape that only turns into another shape says nothing. The old picture has to be ready before somebody takes its page.
