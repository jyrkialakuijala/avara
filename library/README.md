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

## The scenes (245)

### `absorbed`

Doomscrolling, modern isolation, loneliness, lost time, attention taken away (scrolling); patience, years of care (bonsai); creativity, flow, seeing (painting); care, growth, calm, working with nature (gardening); an evening alone and content, sinking into a story, learning (reading). All but the first are special states of mind: quiet, awake, forgetting oneself.

**day-goes-by-unseen**: somebody scrolls while sun, bird, child and moon go by: isolation, doomscrolling, lost time

![day-goes-by-unseen](day-goes-by-unseen.jpg)

```json
{"picture": "absorbed", "with": {"what": "scrolling"}}
```

**bonsai-forty-years**: a small tree is cut with care for forty years: patience, devotion

![bonsai-forty-years](bonsai-forty-years.jpg)

```json
{"picture": "absorbed", "with": {"what": "bonsai"}}
```

**landscape-stroke-by-stroke**: somebody paints a landscape: flow, creativity, seeing

![landscape-stroke-by-stroke](landscape-stroke-by-stroke.jpg)

```json
{"picture": "absorbed", "with": {"what": "painting"}}
```

**garden-begins-to-bloom**: planting and watering: care, calm, nature

![garden-begins-to-bloom](garden-begins-to-bloom.jpg)

```json
{"picture": "absorbed", "with": {"what": "gardening"}}
```

**armchair-and-orange-lamp**: a thick book in an armchair in the light of a lamp: calm, learning, an evening alone

![armchair-and-orange-lamp](armchair-and-orange-lamp.jpg)

```json
{"picture": "absorbed", "with": {"what": "reading"}}
```

### `aquarium`

What seems so important inside does not matter much outside, relative values, a bubble, ranking, comparison, vanity, status, competition, every measure has another winner, what counts depends on whom one asks, a small world and a large one, perspective (contest); beauty, showing off (colors); measuring, size, pride (tails); a quiet mind wins, strategy, sacrifice, the underrated one (chess).

**who-is-the-best-fish**: relative values, vanity, status: what matters inside does not matter much outside *Three contests have three winners, and then the aquarium is small on a window sill.*

![who-is-the-best-fish](who-is-the-best-fish.jpg)

```json
{"picture": "aquarium", "with": {"what": "contest"}}
```

### `archipelago`

A shift in perspective, the large picture, how one small place belongs to something vast; also nature, the north, summer, calm, a journey, looking back on a life. Good with place solo, few words, and a [beat].

**from-cottage-to-archipelago**: from a cottage up to hundreds of islands: a shift in perspective, the large picture

![from-cottage-to-archipelago](from-cottage-to-archipelago.jpg)

```json
{"picture": "archipelago", "with": {}, "place": "solo"}
```

### `arm`

Words and reality, robots, craft, touching, trying with the hands.

**robot-arm**: the machine that has to touch the world

![robot-arm](robot-arm.jpg)

```json
{"picture": "arm", "with": {"word": "cup"}}
```

### `blueprint`

Engineering, architecture, clocks, how something works, precision, planning, invention. what: clock (pendulum, anchor escapement and wheels: one turn in a minute, one in an hour), planetary_gears, engine (piston, rod and crank), cathedral (the forces go down through the flying buttresses), arch (a hanging chain turned over: the shape that stands).

**clockwork**: precision, time that is counted, one part that drives the next

![clockwork](clockwork.jpg)

```json
{"picture": "blueprint", "with": {"what": "clock"}}
```

**planetary-gears**: roles that fit into each other; slow strength from fast motion

![planetary-gears](planetary-gears.jpg)

```json
{"picture": "blueprint", "with": {"what": "planetary_gears"}}
```

**four-stroke-engine**: a cycle that gives power: in, together, fire, out

![four-stroke-engine](four-stroke-engine.jpg)

```json
{"picture": "blueprint", "with": {"what": "engine"}}
```

**arch-from-a-chain**: the right form is found, not forced: a hanging chain, turned over, stands as an arch

![arch-from-a-chain](arch-from-a-chain.jpg)

```json
{"picture": "blueprint", "with": {"what": "arch"}}
```

**cathedral**: a work of generations, forces led to the ground

![cathedral](cathedral.jpg)

```json
{"picture": "blueprint", "with": {"what": "cathedral"}}
```

### `bubbles`

How several countries, firms, species or things changed in two respects at once, and who caught up; only with numbers from the source. names; x and y: their values at the beginning; x2 and y2: at the end; size: how large each is; x_name and y_name: what is measured, with its unit; begin and end: the two times.

**bubbles**: many of different size; who is large beside whom

![bubbles](bubbles.jpg)

```json
{"picture": "bubbles"}
```

### `cell`

What: cell (life, a whole of many parts, a factory, a city), division (growth, one becomes two, inheritance, a company that splits), membrane (borders that let the right ones through: security, trust, exchange), walker (a motor protein that carries a load, step by step: work, logistics, persistence).

**living-cell**: a cell cut open: a whole of many parts, a factory, a city

![living-cell](living-cell.jpg)

```json
{"picture": "cell", "with": {"what": "cell"}}
```

**cell-divides**: one cell becomes two: growth, inheritance, a company that splits

![cell-divides](cell-divides.jpg)

```json
{"picture": "cell", "with": {"what": "division"}}
```

**ion-channel**: a border that lets only the right ones through: trust, security, exchange

![ion-channel](ion-channel.jpg)

```json
{"picture": "cell", "with": {"what": "membrane"}}
```

**kinesin-walks**: a motor protein carries its load step by step: work, logistics, persistence

![kinesin-walks](kinesin-walks.jpg)

```json
{"picture": "cell", "with": {"what": "walker"}}
```

### `chance`

Luck, chance, risk, probability, decisions under uncertainty, games, statistics, many small accidents that make a law. what: dice, coin.

**luck-makes-a-triangle**: two dice, then hundreds of throws: luck, randomness, probability

![luck-makes-a-triangle](luck-makes-a-triangle.jpg)

```json
{"picture": "chance", "with": {"what": "dice"}}
```

**coin-finds-one-half**: a coin is flipped again and again: chance, decisions, statistics

![coin-finds-one-half](coin-finds-one-half.jpg)

```json
{"picture": "chance", "with": {"what": "coin"}}
```

### `clock`

Urgency, a deadline, now or never, time is running out (countdown, hourglass); a wake-up call, a warning, ignoring no longer (alarm); the last chance, being just in time, punctuality (station).

**alarm-clock-rings**: an alarm clock rings and jumps about, and somebody sits up in bed: a wake-up call, a warning

![alarm-clock-rings](alarm-clock-rings.jpg)

```json
{"picture": "clock", "with": {"what": "alarm"}}
```

**last-train**: the minute jumps, the train leaves, and one who ran is just inside: the last chance, being in time

![last-train](last-train.jpg)

```json
{"picture": "clock", "with": {"what": "station"}}
```

**seconds-to-zero**: the last seconds in a ring, down to zero: a deadline, now or never

![seconds-to-zero](seconds-to-zero.jpg)

```json
{"picture": "clock", "with": {"what": "countdown"}}
```

**last-of-the-sand**: the last sand runs through the hourglass: time is running out

![last-of-the-sand](last-of-the-sand.jpg)

```json
{"picture": "clock", "with": {"what": "hourglass"}}
```

### `cloud`

The familiar against the unknown, data, a crowd, leaving what is known.

**cloud-of-examples**: many examples, and what they have in common

![cloud-of-examples](cloud-of-examples.jpg)

```json
{"picture": "cloud", "with": {"inside": "the training data", "outside": "new rules, rare cases"}}
```

### `coconut`

A stubborn problem, brute force does not help, resilience, a hard nut, robustness, trying everything; comic and light. Not where somebody is hurt.

**unbreakable-coconut**: knife, hammer, car, steam roller and hydraulic press all break on a coconut and steam: a stubborn problem, brute force, resilience, comic

![unbreakable-coconut](unbreakable-coconut.jpg)

```json
{"picture": "coconut", "with": {"what": "everything"}}
```

**press-against-coconut**: a hydraulic press gives everything and bursts, the coconut blinks: more force does not help

![press-against-coconut](press-against-coconut.jpg)

```json
{"picture": "coconut", "with": {"what": "press"}}
```

### `collapse`

What: dominoes (a small push goes all the way: chain reactions, consequences, supply chains, contagion), cards (a house of cards is built and falls when one card is pulled away: bubbles, bad foundations, overconfidence, fragile systems).

**domino-spiral**: a small push goes all the way: chain reactions, consequences, contagion

![domino-spiral](domino-spiral.jpg)

```json
{"picture": "collapse", "with": {"what": "dominoes"}}
```

**house-of-cards**: a house of cards is built, and falls when one card is pulled out: bubbles, bad foundations

![house-of-cards](house-of-cards.jpg)

```json
{"picture": "collapse", "with": {"what": "cards"}}
```

### `comb`

One after another, counting, checking each one, data in an array, rows and columns, routine, texture, rhythm, craft. what: rods (a stick over a fence), points (an array that is read row by row), bars (two mallets on a xylophone).

**stick-on-a-fence**: one after another; texture; routine that is alive

![stick-on-a-fence](stick-on-a-fence.jpg)

```json
{"picture": "comb", "with": {"what": "rods"}}
```

**array-read-by-rows**: data, checking each one, a machine that reads

![array-read-by-rows](array-read-by-rows.jpg)

```json
{"picture": "comb", "with": {"what": "points"}}
```

**two-mallets**: taking turns; practice; play

![two-mallets](two-mallets.jpg)

```json
{"picture": "comb", "with": {"what": "bars"}}
```

### `conflict`

Conflict, war, fight, quarrel, argument, disagreement, escalation and de-escalation, tension, peace (amplitude); rivalry, mistrust, threat, an arms race, a spiral, disarmament (arms_race); debate, critique, review, science, refuting, proposing, negotiation, compromise, learning from a no, honest feedback, an agreement (exchange); power, silence, fear, nobody contradicts the boss, a bad decision (one_way). names: the five steps of amplitude; answers: the three words of exchange.

**from-doubt-to-war-and-back**: one line from a doubt to a war, and down again: conflict, war, quarrel, escalation, de-escalation, peace *The amplitude grows by the same factor at each step, as on a logarithmic scale; in the end it is small, not zero.*

![from-doubt-to-war-and-back](from-doubt-to-war-and-back.jpg)

```json
{"picture": "conflict", "with": {"what": "amplitude"}}
```

**each-builds-because-the-other-builds**: two towers grow in answer to each other until both answer less: rivalry, mistrust, an arms race, disarmament *Lewis F. Richardson's equations: nobody wants the height, and it comes from the answers alone.*

![each-builds-because-the-other-builds](each-builds-because-the-other-builds.jpg)

```json
{"picture": "conflict", "with": {"what": "arms_race"}}
```

**a-no-that-carries**: two people propose, and both may accept, refute or bank: debate, critique, review, science, negotiation, learning from a no *What was refuted becomes the ground, what was early waits on a shelf, and each idea comes sooner than the last.*

![a-no-that-carries](a-no-that-carries.jpg)

```json
{"picture": "conflict", "with": {"what": "exchange"}}
```

**only-one-may-say-no**: one side refutes all, the other falls silent, and the tower leans: power, fear, silence, a bad decision *The counterexample to a-no-that-carries: the same rules, but the faults of one side are never named.*

![only-one-may-say-no](only-one-may-say-no.jpg)

```json
{"picture": "conflict", "with": {"what": "one_way"}}
```

### `constellation`

The end: everything together, connections, an overview (needs [climax] in this scene).

**constellation**: many things that together make one figure; a good last scene

![constellation](constellation.jpg)

```json
{"picture": "constellation", "with": {"items": ["generalization", "reasoning and planning", "symbol grounding", "sample efficiency", "continual learning", "long-term memory", "calibrated uncertainty", "interpretability", "evaluation", "training data", "compute and energy"], "groups": [3, 3, 3, 2]}}
```

### `crystal`

Order out of disorder, growth, patience, cold, chemistry, purity, structure that nobody planned, ideas that spread and meet. what: freezing, snowflake, sublimation.

**frost-closes**: ice grows from many seeds until it meets: cold, order, ideas that spread

![frost-closes](frost-closes.jpg)

```json
{"picture": "crystal", "with": {"what": "freezing"}, "place": "solo"}
```

**one-snowflake**: a flake grows six equal arms: symmetry, uniqueness, winter

![one-snowflake](one-snowflake.jpg)

```json
{"picture": "crystal", "with": {"what": "snowflake"}}
```

**blades-from-vapor**: a solid becomes vapor, and crystals grow from it: purity, transformation, chemistry

![blades-from-vapor](blades-from-vapor.jpg)

```json
{"picture": "crystal", "with": {"what": "sublimation"}}
```

**frost-behind-points**: a list before growing ice

![frost-behind-points](frost-behind-points.jpg)

```json
{"picture": "crystal", "with": {"what": "freezing"}, "place": "background", "caption": ["Slowly"], "points": ["It begins small", "Everything takes its turn", "Somebody thought about it"]}
```

### `distribution`

Statistics, randomness, the bell curve, central limit theorem, many small causes (binary, flat, linear); incomes, waiting times, why the mean is not the usual (skewed); one large risk or factor among small ones (wide); crises, extreme events, why models fail (heavy); why an average hides what matters (average).

**balls-make-a-bell**: balls fall left or right at every pin and pile up to a bell: many small accidents, order out of chance

![balls-make-a-bell](balls-make-a-bell.jpg)

```json
{"picture": "distribution", "with": {"what": "binary"}}
```

**flat-ones-become-a-bell**: one flat distribution is a box, two a triangle, eight a bell: the central limit theorem

![flat-ones-become-a-bell](flat-ones-become-a-bell.jpg)

```json
{"picture": "distribution", "with": {"what": "flat"}}
```

**slopes-become-a-bell**: even slopes add up to a bell: where the sum forgets its parts

![slopes-become-a-bell](slopes-become-a-bell.jpg)

```json
{"picture": "distribution", "with": {"what": "linear"}}
```

**skewed-and-its-mean**: a skewed distribution: the mean is not the middle; incomes, waiting times; the bell comes late

![skewed-and-its-mean](skewed-and-its-mean.jpg)

```json
{"picture": "distribution", "with": {"what": "skewed"}}
```

**one-wide-decides**: one source much wider than all others decides the sum alone: the largest risk, where effort should go

![one-wide-decides](one-wide-decides.jpg)

```json
{"picture": "distribution", "with": {"what": "wide"}}
```

**never-a-bell**: extreme values: averaging does not help and there is never a bell; crises, rare events, models that fail

![never-a-bell](never-a-bell.jpg)

```json
{"picture": "distribution", "with": {"what": "heavy"}}
```

**same-average**: four different distributions with the same mean and the same spread: what an average hides

![same-average](same-average.jpg)

```json
{"picture": "distribution", "with": {"what": "average"}}
```

### `dna`

What: turning (heredity, a plan, information that is kept), copy (the helix opens; one side is copied at once, the other in pieces that are joined: copying, growth, learning from a pattern), repair (a damaged place is found, cut out, filled in anew and sealed: maintenance, healing, correcting errors).

**double-helix**: the double helix: heredity, a plan

![double-helix](double-helix.jpg)

```json
{"picture": "dna", "with": {"what": "turning"}}
```

**dna-is-copied**: the fork of replication: one side is copied at once, the other in pieces: growth, copying

![dna-is-copied](dna-is-copied.jpg)

```json
{"picture": "dna", "with": {"what": "copy"}}
```

**dna-is-repaired**: a damaged place is cut out and filled in anew: healing, maintenance, correcting errors

![dna-is-repaired](dna-is-repaired.jpg)

```json
{"picture": "dna", "with": {"what": "repair"}}
```

### `dominoes`

Getting rid of something bad step by step, measures against a problem, fighting waste, bureaucracy, debt, noise, errors or prejudice, playful destruction, special fun for 3 or 4 dry concepts; increasing effect. names: what is shot, 3 or 4 short words; tower: what is written on it, 'tower of' and the thing that shall go. Never for people, nor where real buildings fell.

**tower-of-waste**: getting rid of a problem step by step, measures against waste, bureaucracy or debt, special fun for dry concepts *What falls has a reason: nothing below carries it any more.*

![tower-of-waste](tower-of-waste.jpg)

```json
{"picture": "dominoes", "with": {"names": ["measure", "simplify", "share", "repair"], "tower": "tower of waste"}}
```

### `dryland`

Emptiness, loss, drought, being forgotten, exhaustion. desert: solitude, a long way, traces that vanish, time, searching; lake: stranded, a means without its purpose, climate, an industry or a love that is over, too late; well: burnout, a source used up, giving more than comes back, resources, scarcity.

**footprints-in-the-desert**: a light walks over the dunes and the wind fills its footprints: solitude, a long way, traces that vanish, searching

![footprints-in-the-desert](footprints-in-the-desert.jpg)

```json
{"picture": "dryland", "with": {"what": "desert"}}
```

**a-boat-on-a-dry-lake**: the lake dries out and the boat lies on cracked mud: stranded, a means without its purpose, climate, too late

![a-boat-on-a-dry-lake](a-boat-on-a-dry-lake.jpg)

```json
{"picture": "dryland", "with": {"what": "lake"}}
```

**the-well-runs-dry**: each bucket finds less water, the last one a stone: burnout, a source used up, giving more than comes back

![the-well-runs-dry](the-well-runs-dry.jpg)

```json
{"picture": "dryland", "with": {"what": "well"}}
```

### `earth`

Nature, climate, seasons, travel, migration, the whole of mankind, distances, day and night. look: names of countries, towns, seas, deserts, mountains, or 'latitude, longitude'. months: [7] is July, [1, 7] goes from winter to summer. light: day, dusk or night.

**earth-journey**: one world; travel from place to place; the seasons

![earth-journey](earth-journey.jpg)

```json
{"picture": "earth", "with": {"look": ["Amazon", "Sahara", "Finland"], "months": [1, 4]}}
```

### `emoji`

Communication, feelings, misunderstanding, social media, generations, irony, one sign with many meanings, moods that spread. what: meanings, talk, moods. Known signs: 🙏 🙂 👍 💀 😭 🔥 👀 👏 👋 🙃 😅 ❤ ✨ 🌹 🤝 🎉.

**folded-hands-four-ways**: one emoji, four meanings: misunderstanding, culture, politeness

![folded-hands-four-ways](folded-hands-four-ways.jpg)

```json
{"picture": "emoji", "with": {"sign": "🙏"}}
```

**thumb-is-read-four-ways**: yes, seen, stop, or an insult: generations and places read it differently

![thumb-is-read-four-ways](thumb-is-read-four-ways.jpg)

```json
{"picture": "emoji", "with": {"sign": "👍"}}
```

**chat-goes-wrong**: two people misunderstand each other in signs, and make up: communication, feelings

![chat-goes-wrong](chat-goes-wrong.jpg)

```json
{"picture": "emoji", "with": {"what": "talk"}}
```

**smile-spreads**: one smile goes through a sad crowd: moods, social media, influence, hope

![smile-spreads](smile-spreads.jpg)

```json
{"picture": "emoji", "with": {"what": "moods"}}
```

### `few`

Little against much, a handful and an ocean, efficiency.

**handful-and-ocean**: a handful against an ocean; learning from little

![handful-and-ocean](handful-and-ocean.jpg)

```json
{"picture": "few", "with": {"few": 5, "few_label": "a person", "many_label": "a machine"}}
```

### `field`

What: melting (rigid shapes flow into one: merging, cooperation, compromise), endless (a lattice without end: scale, repetition, data centers), tower (a twisted building: ambition, architecture), mandelbulb, mandelbox, sponge, julia (fractals in space: complexity out of a small rule, the inside of a thought, the unknown), clouds (weather, vagueness, dreams, the cloud), marble (ink in water: moods, mixing, art), smoke (fire, breath, what passes), hyperbolic (more and more room towards the edge: possibilities, infinity), droste (a picture in itself: self-reference, recursion, consciousness), rose (stained glass: light through many pieces, faith, craft, variety), glass (glass balls float over a sea at dusk: calm, clarity, transparency, fragile things), lensing (a black hole bends the light: gravity, what cannot be seen), slime (a slime mold finds its ways: networks, search, intelligence without a brain).

**shapes-melt-together**: four rigid shapes flow into one and part again: merging, cooperation, compromise

![shapes-melt-together](shapes-melt-together.jpg)

```json
{"picture": "field", "with": {"what": "melting"}}
```

**lattice-without-end**: flight through a lattice that never ends: scale, data centers, repetition

![lattice-without-end](lattice-without-end.jpg)

```json
{"picture": "field", "with": {"what": "endless"}}
```

**turning-tower**: a twisted tower whose windows go on and off: ambition, a city that never sleeps

![turning-tower](turning-tower.jpg)

```json
{"picture": "field", "with": {"what": "tower"}}
```

**mandelbulb**: a fractal in space: endless detail out of one small rule

![mandelbulb](mandelbulb.jpg)

```json
{"picture": "field", "with": {"what": "mandelbulb"}}
```

**mandelbox**: a fractal like a machine or a lost temple: the inside of a complicated system

![mandelbox](mandelbox.jpg)

```json
{"picture": "field", "with": {"what": "mandelbox"}}
```

**menger-cathedral**: a cube full of holes of every size: infinite surface, structure, emptiness

![menger-cathedral](menger-cathedral.jpg)

```json
{"picture": "field", "with": {"what": "sponge"}}
```

**quaternion-julia**: a shape that folds out of four dimensions: ideas that we see only a part of

![quaternion-julia](quaternion-julia.jpg)

```json
{"picture": "field", "with": {"what": "julia"}}
```

**glass-over-the-sea**: glass balls float over a sea at dusk: calm, clarity, fragile things

![glass-over-the-sea](glass-over-the-sea.jpg)

```json
{"picture": "field", "with": {"what": "glass"}}
```

**sea-of-clouds**: clouds from above with a low sun: distance, dreams, the weather

![sea-of-clouds](sea-of-clouds.jpg)

```json
{"picture": "field", "with": {"what": "clouds"}}
```

**ink-in-water**: ink in water: moods, mixing, thoughts that are not yet formed

![ink-in-water](ink-in-water.jpg)

```json
{"picture": "field", "with": {"what": "marble"}}
```

**smoke-rises**: smoke from a fire: what passes, breath, memory

![smoke-rises](smoke-rises.jpg)

```json
{"picture": "field", "with": {"what": "smoke"}}
```

**hyperbolic-tiles**: more and more tiles towards the edge, all of the same size: possibilities, infinity

![hyperbolic-tiles](hyperbolic-tiles.jpg)

```json
{"picture": "field", "with": {"what": "hyperbolic"}}
```

**picture-in-itself**: a framed picture hangs in itself: self-reference, recursion, consciousness

![picture-in-itself](picture-in-itself.jpg)

```json
{"picture": "field", "with": {"what": "droste"}}
```

**rose-window**: the sun goes by behind stained glass: many pieces make one light

![rose-window](rose-window.jpg)

```json
{"picture": "field", "with": {"what": "rose"}}
```

**black-hole-bends-light**: a black hole with its disk: gravity, what can only be seen by what it does to others

![black-hole-bends-light](black-hole-bends-light.jpg)

```json
{"picture": "field", "with": {"what": "lensing"}}
```

**slime-mold-network**: a slime mold connects its food: networks, intelligence without a brain

![slime-mold-network](slime-mold-network.jpg)

```json
{"picture": "field", "with": {"what": "slime"}}
```

**points-over-glass**: a list or a summary, before a calm sea with glass balls

![points-over-glass](points-over-glass.jpg)

```json
{"picture": "field", "with": {"what": "glass"}, "place": "background", "caption": ["In short"], "points": ["It begins small", "Everything takes its turn", "Somebody thought about it"]}
```

### `flags`

Countries, nations together, trade, sport, diplomacy, who takes part, Switzerland and its cantons. show: names of countries or cantons in English, or 'countries' (the 195 member and observer states of the United Nations), 'all' (with territories), or 'cantons'.

**flags-of-five**: nations taking part, meeting, comparing

![flags-of-five](flags-of-five.jpg)

```json
{"picture": "flags", "with": {"show": ["Finland", "Japan", "Kenya", "Brazil", "Switzerland"]}}
```

**all-countries**: the whole of mankind; everybody is counted

![all-countries](all-countries.jpg)

```json
{"picture": "flags", "with": {"show": ["countries"]}}
```

### `foraging`

Gathering, picking the easy ones first, diminishing returns, knowing when to move on, exploring and exploiting, leaving something for others, late summer (berries); searching, learning to see, discovery, patience, a hidden network, knowing what to leave alone, autumn, the forest (mushrooms).

**berries-and-when-to-go-on**: picking the easy ones first, diminishing returns, when to move on, leaving something for others *The hand gets slower, as the law says, and one hears it.*

![berries-and-when-to-go-on](berries-and-when-to-go-on.jpg)

```json
{"picture": "foraging", "with": {"what": "berries"}}
```

**mushrooms-and-the-web-below**: searching, learning to see, discovery, a hidden network, autumn, the forest *The red one is left standing. Under the ground, the web stays when its fruits are taken.*

![mushrooms-and-the-web-below](mushrooms-and-the-web-below.jpg)

```json
{"picture": "foraging", "with": {"what": "mushrooms"}}
```

### `game`

Strategy, decisions, plans, risk, competition, patience, how AI learned to play. what: chess_sacrifice (giving up the queen to win: a short loss for a larger aim), knights_tour (one path through everything), go_ladder (a chase whose end was decided long before), go_territory (influence and balance, many small steps), poker (deciding without knowing everything; chance), solitaire (order out of a mixed deck, patience), dominoes (each one is 1.5 times larger: a small cause, a large effect), sudoku (each answer makes the next one possible), hanoi (a large task made of smaller ones; doubling).

**queen-sacrifice**: a loss that serves a larger aim; courage

![queen-sacrifice](queen-sacrifice.jpg)

```json
{"picture": "game", "with": {"what": "chess_sacrifice"}}
```

**knights-tour**: one path that leaves nothing out; a thorough search

![knights-tour](knights-tour.jpg)

```json
{"picture": "game", "with": {"what": "knights_tour"}}
```

**go-ladder**: a chase whose end was decided long before; warning signs *It behaves as the idea does: White has no choice from the first stone.*

![go-ladder](go-ladder.jpg)

```json
{"picture": "game", "with": {"what": "go_ladder"}}
```

**go-territory**: influence, balance, many small steps that become a border

![go-territory](go-territory.jpg)

```json
{"picture": "game", "with": {"what": "go_territory"}}
```

**poker-odds**: deciding without knowing everything; luck and judgement

![poker-odds](poker-odds.jpg)

```json
{"picture": "game", "with": {"what": "poker"}}
```

**solitaire**: order out of disorder; patience

![solitaire](solitaire.jpg)

```json
{"picture": "game", "with": {"what": "solitaire"}}
```

**growing-dominoes**: a small cause with a large effect

![growing-dominoes](growing-dominoes.jpg)

```json
{"picture": "game", "with": {"what": "dominoes"}}
```

**sudoku**: each answer makes the next one possible

![sudoku](sudoku.jpg)

```json
{"picture": "game", "with": {"what": "sudoku"}}
```

**tower-of-hanoi**: a large task made of small ones; doubling

![tower-of-hanoi](tower-of-hanoi.jpg)

```json
{"picture": "game", "with": {"what": "hanoi"}}
```

### `garden`

Growth, patience, seasons, care, a start-up, learning, rest and return, anything that sleeps for a time and goes on; give the scene a 'weather': some of wind, rain, storm, winter, spring, sun, autumn, calm, in the order in which the narration names them.

**garden-through-the-year**: patience, hibernation and beginning again: growth waits for its season

![garden-through-the-year](garden-through-the-year.jpg)

```json
{"picture": "garden", "with": {"plants": ["tree", "flower", "fern", "willow"]}, "weather": ["wind", "rain", "winter", "spring"]}
```

**stagehand-changes-the-scene**: one thing is replaced by another; how things are staged

![stagehand-changes-the-scene](stagehand-changes-the-scene.jpg)

```json
{"picture": "garden", "weather": ["rain", "wind"], "exit": "stagehand"}
```

### `gathering`

Community, warmth, stories, home (fireplace); ritual, celebration, rhythm, belonging, ancient times (fire_dance); knowledge, memory, research (library); learning, teaching, graduation (university); a meeting of equals, dialogue, negotiation, cooperation, democracy, consensus, everybody is heard (round_table); romance, sharing, patience, a recipe, ingredients that become something new, a mixture (soup).

**stories-by-the-fire**: a family listens by the fire: home, warmth, telling stories

![stories-by-the-fire](stories-by-the-fire.jpg)

```json
{"picture": "gathering", "with": {"what": "fireplace"}}
```

**dance-around-the-fire**: people dance around a fire and drum: ritual, belonging, celebration

![dance-around-the-fire](dance-around-the-fire.jpg)

```json
{"picture": "gathering", "with": {"what": "fire_dance"}}
```

**one-book-wakes-others**: a book is opened and others begin to shine: knowledge, connections, research

![one-book-wakes-others](one-book-wakes-others.jpg)

```json
{"picture": "gathering", "with": {"what": "library"}}
```

**the-penny-drops**: a lecture; one after another understands, the caps fly: learning, graduation

![the-penny-drops](the-penny-drops.jpg)

```json
{"picture": "gathering", "with": {"what": "university"}}
```

**a-table-without-a-head**: a round table: a meeting of equals; dialogue, negotiation, cooperation, democracy, each voice counts the same *No place is the first, seated heads are level, and each has the same time.*

![a-table-without-a-head](a-table-without-a-head.jpg)

```json
{"picture": "gathering", "with": {"what": "round_table"}}
```

**soup-for-two**: a soup over an open fire, shared by two: romance, patience, a mixture that becomes something new *The colour of the soup keeps count of what went in; the steam of the two bowls becomes one.*

![soup-for-two](soup-for-two.jpg)

```json
{"picture": "gathering", "with": {"what": "soup"}}
```

### `gesture`

Being together, love, family, trust, generations (partners, parent, grandparent); success, an award, a goal that is reached (trophy); healing, comfort, care, patience, a pause, also for grave and personal topics (tea).

**hand-in-hand**: two people meet and grow old hand in hand: love, partnership, staying together

![hand-in-hand](hand-in-hand.jpg)

```json
{"picture": "gesture", "with": {"what": "partners"}}
```

**parent-and-child**: the child grows up, the parent grows old, the hands stay together: family, care, time

![parent-and-child](parent-and-child.jpg)

```json
{"picture": "gesture", "with": {"what": "parent"}}
```

**grandparent-walks**: an old hand and a small one: generations, passing something on

![grandparent-walks](grandparent-walks.jpg)

```json
{"picture": "gesture", "with": {"what": "grandparent"}}
```

**winner-lifts-the-cup**: the winner lifts the cup: success, an award, a goal that is reached

![winner-lifts-the-cup](winner-lifts-the-cup.jpg)

```json
{"picture": "gesture", "with": {"what": "trophy"}}
```

**cup-of-tea**: tea is made: healing, comfort, patience, a pause

![cup-of-tea](cup-of-tea.jpg)

```json
{"picture": "gesture", "with": {"what": "tea"}}
```

### `globe`

The whole subject at once, the world, a beginning.

**globe-of-links**: everything is connected with everything

![globe-of-links](globe-of-links.jpg)

```json
{"picture": "globe"}
```

### `harvest`

Patience, slow growth, investment that pays off late, seasons, nature, food, gratitude (apple); beauty that passes, spring, renewal (cherry); hidden progress, work that nobody sees until the end, results (carrots).

**tree-carries-apples**: a tree grows, blooms and carries apples: patience, results, gratitude

![tree-carries-apples](tree-carries-apples.jpg)

```json
{"picture": "harvest", "with": {"what": "apple"}}
```

**blossoms-then-cherries**: a sea of blossoms, then cherries: spring, beauty that passes

![blossoms-then-cherries](blossoms-then-cherries.jpg)

```json
{"picture": "harvest", "with": {"what": "cherry"}}
```

**carrots-grow-unseen**: roots grow in the ground and are pulled out: hidden progress, results

![carrots-grow-unseen](carrots-grow-unseen.jpg)

```json
{"picture": "harvest", "with": {"what": "carrots"}}
```

### `honor`

Appreciation, admiration, thanks, seeing the worth of what is ordinary, also putting somebody too high (pedestal); competition, the three best, rank, sport, effort that is rewarded (medals).

**boot-on-a-pedestal**: a worn boot that everybody walked past is raised on a pedestal: appreciation, thanks, the worth of the ordinary

![boot-on-a-pedestal](boot-on-a-pedestal.jpg)

```json
{"picture": "honor", "with": {"what": "pedestal"}}
```

**gold-silver-bronze**: a race is decided at the line, then bronze, silver and gold: competition, the three best places

![gold-silver-bronze](gold-silver-bronze.jpg)

```json
{"picture": "honor", "with": {"what": "medals"}}
```

### `hummingbird`

Lightness, swiftness, agility, small and quick teams, precision, energy, exotic places, joy, a short precious moment (flowers); gestalt, the whole and its parts, seeing a pattern, an idea that takes shape, emergence (gestalt).

**hummingbird-at-flowers**: it hovers, drinks and darts away: lightness, swiftness, small and agile, exotic

![hummingbird-at-flowers](hummingbird-at-flowers.jpg)

```json
{"picture": "hummingbird", "with": {"what": "flowers"}}
```

**strokes-become-a-bird**: scattered strokes are suddenly a bird: gestalt, the whole and its parts, an idea takes shape

![strokes-become-a-bird](strokes-become-a-bird.jpg)

```json
{"picture": "hummingbird", "with": {"what": "gestalt"}}
```

### `insects`

Summer, a small beautiful moment, luck, childhood, lightness, taking off (ladybug); work, diligence, logistics, cooperation without a boss, a shorter way that is found together, swarm intelligence (ants); gathering a resource together, saving, community, contributions, crowdfunding, open knowledge, abundance (bees); urgency, danger, anger, an alarm that spreads, an attack, a warning not to disturb something (wasps).

**a-ladybug-takes-off**: summer, a small beautiful moment, luck, lightness, taking off *The blade bends as a beam does, and swings back when nobody sits on it any more.*

![a-ladybug-takes-off](a-ladybug-takes-off.jpg)

```json
{"picture": "insects", "with": {"what": "ladybug"}}
```

**ants-find-the-short-way**: work, diligence, logistics, a shorter way that nobody knew, swarm intelligence, cooperation without a boss *A real simulation of the double bridge: scent, evaporation, choice. The leaf gets smaller bite by bite.*

![ants-find-the-short-way](ants-find-the-short-way.jpg)

```json
{"picture": "insects", "with": {"what": "ants"}}
```

**bees-fill-the-comb**: gathering a resource together, contributions, saving, community, abundance *Each brings so little that one sees why there have to be many.*

![bees-fill-the-comb](bees-fill-the-comb.jpg)

```json
{"picture": "insects", "with": {"what": "bees"}}
```

**the-alarm-spreads**: urgency, danger, an alarm that spreads, exponential growth, do not disturb *For a long time there are few. Then one of them looks at us.*

![the-alarm-spreads](the-alarm-spreads.jpg)

```json
{"picture": "insects", "with": {"what": "wasps"}, "exit": "fade"}
```

### `interest`

Coins: compound interest, saving, starting early, patience, small habits that add up, why the last years give the most; orchard: consuming or investing, giving on, teaching teachers, growth from growth, generations; debt: debt that grows by itself, neglect, a small problem that is left alone.

**interest-on-the-interest**: compound interest, starting early, small habits that add up *Three colors tell what no curve tells: which part comes from where. The third one is nothing for years, and then it is most of it.*

![interest-on-the-interest](interest-on-the-interest.jpg)

```json
{"picture": "interest", "with": {"what": "coins"}}
```

**eat-the-apple-or-plant-it**: consuming or investing, giving on, growth from growth *Both have the same tree and the same apples. Only what they do with them differs: 1 or 32.*

![eat-the-apple-or-plant-it](eat-the-apple-or-plant-it.jpg)

```json
{"picture": "interest", "with": {"what": "orchard"}}
```

**stairs-that-lead-down**: a debt that grows by itself, a small problem that is left alone *The same law as for savings, turned over.*

![stairs-that-lead-down](stairs-that-lead-down.jpg)

```json
{"picture": "interest", "with": {"what": "debt"}}
```

### `justice`

A court, a trial, law, judgment, evidence, fairness, a hearing, both sides, a decision that is weighed (court); police, an emergency, a call for help, safety, protection, a search, a crime in the night (police); prison, punishment, guilt, captivity, waiting, time that is lost, hope, release, a second chance (prison). release: does the door of the prison open in the end.

**both-sides-are-weighed**: two sides speak equally long and their reasons lie on a balance: a court, a trial, law, evidence, judgment, fairness *The balance is a real one, a damped pendulum: it swings with each piece, and only in the end it rests.*

![both-sides-are-weighed](both-sides-are-weighed.jpg)

```json
{"picture": "justice", "with": {"what": "court"}}
```

**a-call-in-the-night**: a call, the fastest way through a dark town, and somebody is there: police, an emergency, help, safety *The way is calculated, street by street; the windows light up around the house that called.*

![a-call-in-the-night](a-call-in-the-night.jpg)

```json
{"picture": "justice", "with": {"what": "police"}}
```

**days-on-the-wall**: sunlight walks through a cell, days are counted, a door opens: prison, punishment, waiting, lost time, release, a second chance *The patch of light moves as the sun and the window say; it is the only thing that comes and goes.*

![days-on-the-wall](days-on-the-wall.jpg)

```json
{"picture": "justice", "with": {"what": "prison"}}
```

### `knot`

What: trefoil (the simplest real knot: what holds, a problem that cannot be pulled straight), eight, five, many (more and more crossings), rings (the rings of Borromeo: three hold together, and if one goes, all are free: teams, alliances, dependence), chain (links), undone (a tangle that comes undone by itself into a ring: it was no knot at all: a confusion that clears, a problem that was none).

**trefoil**: the simplest real knot: a problem that cannot be pulled straight

![trefoil](trefoil.jpg)

```json
{"picture": "knot", "with": {"what": "trefoil"}}
```

**borromean-rings**: three rings hold together, no two of them do: teams, dependence

![borromean-rings](borromean-rings.jpg)

```json
{"picture": "knot", "with": {"what": "rings"}}
```

**tangle-comes-undone**: a tangle becomes a ring by itself: it was no knot at all: confusion that clears

![tangle-comes-undone](tangle-comes-undone.jpg)

```json
{"picture": "knot", "with": {"what": "undone"}}
```

### `machine`

Computers, the history of computing, the origin of life, evolution, software, competition, something that spreads. which: 68000 (Motorola 68000), pdp11 (PDP-11), vax (VAX-11/780).

**programs-on-the-68000**: programs that copy themselves arise in random memory: the origin of life, computers

![programs-on-the-68000](programs-on-the-68000.jpg)

```json
{"picture": "machine", "with": {"which": "68000"}, "place": "solo"}
```

**pdp11-behind-points**: a list before the memory of old computers: history of computing

![pdp11-behind-points](pdp11-behind-points.jpg)

```json
{"picture": "machine", "with": {"which": "pdp11"}, "place": "background", "caption": ["By itself"], "points": ["It begins by chance", "Copies make copies", "They meet and compete"]}
```

**vax-behind-points**: a list before territories of programs: evolution, competition

![vax-behind-points](vax-behind-points.jpg)

```json
{"picture": "machine", "with": {"which": "vax"}, "place": "background", "caption": ["By itself"], "points": ["It begins by chance", "Copies make copies", "They meet and compete"]}
```

### `map`

A town, a neighbourhood, traffic, growth, networks, logistics, where something happened. place: the name of a town; at: [latitude, longitude] of the middle, if it is not the middle of the town; across: the width in metres, 800 to 12000. Never the home of a private person.

**city-map**: this very place: streets where people live

![city-map](city-map.jpg)

```json
{"picture": "map", "with": {"place": "Helsinki", "at": [60.1695, 24.9454], "across": 4000}}
```

### `modern`

Everyday life, technology, comfort, being connected. what: rgb_fans (three fans blow air: computing, cooling, energy), espresso (morning, a pause, pressure, craft), doorbell (a visit, a delivery, news, opportunity), phone_call (reaching somebody far away), self_driving (cars that see and stop for people: trust, autonomy, safety), satellites (true orbits and periods: navigation, the view from above), homes (families behind lit windows in the evening: society, care, belonging).

**three-fans**: computing, energy, heat that must go somewhere

![three-fans](three-fans.jpg)

```json
{"picture": "modern", "with": {"what": "rgb_fans"}}
```

**espresso**: morning, a pause, pressure that becomes something good; craft

![espresso](espresso.jpg)

```json
{"picture": "modern", "with": {"what": "espresso"}}
```

**doorbell**: a visit, news, an opportunity at the door

![doorbell](doorbell.jpg)

```json
{"picture": "modern", "with": {"what": "doorbell"}}
```

**phone-call**: reaching somebody far away; asking for help; reconciliation

![phone-call](phone-call.jpg)

```json
{"picture": "modern", "with": {"what": "phone_call"}}
```

**self-driving-cars**: machines that see us and stop; trust and safety

![self-driving-cars](self-driving-cars.jpg)

```json
{"picture": "modern", "with": {"what": "self_driving"}}
```

**satellites**: what works unseen above us; navigation; the whole from outside

![satellites](satellites.jpg)

```json
{"picture": "modern", "with": {"what": "satellites"}}
```

**families-at-home**: society, care, belonging; what a statistic is made of *Nine small stories at once: one can look a second time and find something new.*

![families-at-home](families-at-home.jpg)

```json
{"picture": "modern", "with": {"what": "homes"}}
```

### `molecule`

Proteins and molecules: life, medicine, food, chemistry, the very small. what: a protein (antibody, aquaporin, crambin, green fluorescent protein, hemoglobin, insulin, lysozyme, myoglobin, nucleosome, potassium channel, protease, ubiquitin) or a small molecule (adenosine triphosphate, ammonia, ascorbic acid, aspirin, benzene, caffeine, capsaicin, carbon dioxide, cholesterol, dopamine, epinephrine, ethanol, glucose, methane, nicotine, oxygen, penicillin G, serotonin, theobromine, vanillin, water). style: atoms, chain (the backbone as a tube), fold (a loose chain finds its shape: only for proteins).

**hemoglobin**: the red of the blood, with its four hearts of iron: breath, life

![hemoglobin](hemoglobin.jpg)

```json
{"picture": "molecule", "with": {"what": "hemoglobin"}}
```

**antibody**: an antibody: defense, recognition, vaccines

![antibody](antibody.jpg)

```json
{"picture": "molecule", "with": {"what": "antibody"}}
```

**protein-folds**: a loose chain finds its shape: order out of a sequence, AlphaFold

![protein-folds](protein-folds.jpg)

```json
{"picture": "molecule", "with": {"what": "lysozyme", "style": "fold"}}
```

**nucleosome**: DNA wound around proteins: how a long text is kept in a small place

![nucleosome](nucleosome.jpg)

```json
{"picture": "molecule", "with": {"what": "nucleosome", "style": "chain"}}
```

**caffeine**: the molecule of coffee and tea: alertness, small causes

![caffeine](caffeine.jpg)

```json
{"picture": "molecule", "with": {"what": "caffeine"}}
```

### `morph`

Nearly everything that has no diagram: moods, ideas, change, time, speed, growth; best with 2 to 4 shapes, each named by words that are spoken in this scene, in that order. A shape is an idea (time, speed, efficiency, duration, lasting, creative destruction, ai friend, exponential change, memory, knowledge, connection, nature, water, space, energy, danger, money, body, sound, chaos, order, journey, light, disappearance), a thing (hourglass, snail, rocket, owl, volcano, handshake ...) or a form (galaxy, julia, fern, lorenz, whirls, double_pendulum, forest, corals, decompress ...).

**galaxy-hourglass-owl**: time that passes and becomes wisdom; one thing blown away and another formed from its dust

![galaxy-hourglass-owl](galaxy-hourglass-owl.jpg)

```json
{"picture": "morph", "with": {"shapes": ["galaxy", "hourglass", "owl"], "way": "wind", "matter": "stars", "motion": "breathe"}}
```

**temple-to-sprout**: creative destruction: something old falls, and something new grows from its stones

![temple-to-sprout](temple-to-sprout.jpg)

```json
{"picture": "morph", "with": {"shapes": ["temple", "sprout_of_ruins"], "way": "pile", "matter": "bricks", "motion": "still"}}
```

**doubling-to-rocket**: exponential change: slow, slow, and then all at once

![doubling-to-rocket](doubling-to-rocket.jpg)

```json
{"picture": "morph", "with": {"shapes": ["doubling", "exponential", "rocket"], "way": "burst", "matter": "dust", "motion": "breathe"}}
```

**robot-two-minds-star**: AI as a smart friend: a machine, a conversation, a star to go by

![robot-two-minds-star](robot-two-minds-star.jpg)

```json
{"picture": "morph", "with": {"shapes": ["friendly_robot", "two_minds", "guiding_star"], "way": "flow", "matter": "stars", "motion": "breathe"}}
```

**sunflower-butterfly**: order that grows by itself; transformation

![sunflower-butterfly](sunflower-butterfly.jpg)

```json
{"picture": "morph", "with": {"shapes": ["decompress", "sunflower", "butterfly"], "way": "whirl", "matter": "dust", "motion": "swim"}}
```

**message-into-black-hole**: something disappears, or is ignored for years: a letter falls into a black hole *The light that is left behind says that it is gone.*

![message-into-black-hole](message-into-black-hole.jpg)

```json
{"picture": "morph", "with": {"shapes": ["envelope", "black hole"]}}
```

### `naturalist`

Sad ownership, collecting, to have and to lose, love that takes, beauty that was kept and died, memory, naming (herbarium); curiosity, patience, wonder, discovery, longing for what is far, looking without taking (telescope); curiosity for the small, hidden life, a world in a drop, attention, science (microscope).

**flowers-kept-in-a-book**: sad ownership, love that takes, collecting, to have and to lose *Each flower that is kept loses its color, and the bee finds nothing in the end.*

![flowers-kept-in-a-book](flowers-kept-in-a-book.jpg)

```json
{"picture": "naturalist", "with": {"what": "herbarium"}}
```

**moons-of-jupiter-in-a-notebook**: curiosity, patience, discovery, looking without taking *The moons stand where they really stood; only dots are kept. The round view becomes the pupil of an eye.*

![moons-of-jupiter-in-a-notebook](moons-of-jupiter-in-a-notebook.jpg)

```json
{"picture": "naturalist", "with": {"what": "telescope"}}
```

**a-world-in-a-drop**: curiosity for the small, hidden life, attention *What is seen becomes the eye of the one who looks. It is a pair with the telescope.*

![a-world-in-a-drop](a-world-in-a-drop.jpg)

```json
{"picture": "naturalist", "with": {"what": "microscope"}}
```

### `neuralnet`

Artificial intelligence, machine learning, deep learning, how a network computes (forward); learning from mistakes, training, practice, getting better, a pattern is found (training).

**net-computes**: a point goes through a feed-forward neural network, layer after layer, and an answer comes out: how AI computes

![net-computes](net-computes.jpg)

```json
{"picture": "neuralnet", "with": {"what": "forward"}}
```

**net-learns**: a real neural network learns to tell two spirals apart: learning from mistakes, training, practice

![net-learns](net-learns.jpg)

```json
{"picture": "neuralnet", "with": {"what": "training"}}
```

### `odds`

Guessing, probability, choices between words or answers, uncertainty.

**likely-words**: guessing the next word; honest uncertainty

![likely-words](likely-words.jpg)

```json
{"picture": "odds", "with": {"start": "The capital of Australia is", "words": ["Sydney", "Canberra", "Melbourne", "Perth"], "weights": [0.9, 0.72, 0.3, 0.1], "truth": 1, "quiet": "I do not know"}}
```

### `origami`

Patience, transformation, much from little, precision, craft, Japan, a plan that is carried out step by step, a gift, a wish, a message (dart plane, envelope), home (house), peace (crane). fold: one of: valley fold, mountain fold, book fold, triangle fold, handkerchief, shawl, letter fold, zigzag fold, cupboard fold, double cupboard, kite fold, diamond fold, blintz fold, double blintz, pleat, accordion, rolling fold, inside reverse fold, waterbomb base, preliminary base, bird base, balloon base, dart plane, glider, arrow plane, delta plane, stunt plane, rocket, house, barn, church, tent, paper hat, helmet, witch hat, sailboat, boat, cup, envelope, letter with a seal, wallet, picture frame, fortune teller, bookmark, shirt, tie, skirt, gem, ice cream, pizza slice, lamp, lantern, bucket, flower pot, parcel, fan, crown, check mark, corner sign, arrow, star point, mountain, notebook, menu card, tulip, leaf, fir tree, acorn, strawberry, carrot, lily bud, lotus, tree, dog, cat, fox, wolf, rabbit, bear, panda, koala, pig, cow, mouse, elephant, frog face, frog, owl, penguin, chick, swan, duck, goose, crow, dove, parrot, fish, tropical fish, whale, shark, seal, turtle, ladybug, cicada, butterfly, bat, crane, snake, heart. begin: sheet (it is folded before our eyes) or folded (it is ready, and is unfolded again at the end: good after a scene with "exit": "origami ...").

**the-crane-unfolds**: peace, hope, transformation, it can become something else, going back to the beginning *It begins with the shape to which the page before was folded.*

![the-crane-unfolds](the-crane-unfolds.jpg)

```json
{"picture": "origami", "with": {"fold": "crane", "begin": "folded"}}
```

**a-sheet-becomes-a-boat**: much from little, a journey, setting out, transformation, patience *Only two folds.*

![a-sheet-becomes-a-boat](a-sheet-becomes-a-boat.jpg)

```json
{"picture": "origami", "with": {"fold": "sailboat"}}
```

### `papercut`

Fairy tales, children, history told lightly, nature, anything warm or playful. shapes: 1 to 6 things as in morph, each is raised when it is named; land: hills, waves, forest, town or clouds.

**paper-animals**: a fairy tale; told to children; things raised one by one as they are named

![paper-animals](paper-animals.jpg)

```json
{"picture": "papercut", "with": {"shapes": ["owl", "elephant", "tree"], "land": "hills"}, "exit": "gnomes", "(the whole film)": {"look": "paper"}}
```

**paper-town**: small lives in a town; adventure among roofs

![paper-town](paper-town.jpg)

```json
{"picture": "papercut", "with": {"shapes": ["rocket", "snail", "fox", "ship"], "land": "town"}, "exit": "curtain", "(the whole film)": {"look": "paper"}}
```

**gnomes-take-it-away**: what was here is taken away, with a smile *It works with every picture; keep it for light topics.*

![gnomes-take-it-away](gnomes-take-it-away.jpg)

```json
{"picture": "papercut", "with": {"shapes": ["owl", "elephant", "tree"], "land": "hills"}, "exit": "gnomes"}
```

### `passage`

Wall: separation, prejudice, a border, a silence between two, reconciliation in small steps; key: understanding, access, the answer after several failures, trust, a code; bell: a call, a warning, the end of a silence, news that spreads, a community; rails: a connection that ended, a region that is left behind, an old industry, time after us, calm.

**a-wall-is-taken-down**: night on one side of a wall, day on the other; two people knock, look through a chink, and take it down stone by stone: separation, prejudice, a border, reconciliation in small steps

![a-wall-is-taken-down](a-wall-is-taken-down.jpg)

```json
{"picture": "passage", "with": {"what": "wall"}}
```

**the-third-key-fits**: a lock cut open: two keys do not fit, the third lifts every pin to the line and the door opens: understanding, access, the answer after several failures, trust

![the-third-key-fits](the-third-key-fits.jpg)

```json
{"picture": "passage", "with": {"what": "key"}}
```

**the-bell-wakes-the-village**: a bell that was silent for years swings, and windows light up where its sound arrives: a call, a warning, the end of a silence, news that spreads

![the-bell-wakes-the-village](the-bell-wakes-the-village.jpg)

```json
{"picture": "passage", "with": {"what": "bell"}}
```

**the-last-train-and-after**: the last train leaves, the railway rusts, a wood grows over it and a deer comes: a connection that ended, a region left behind, an old industry, time after us

![the-last-train-and-after](the-last-train-and-after.jpg)

```json
{"picture": "passage", "with": {"what": "rails"}}
```

### `performer`

Discipline, grace, balance (ballerina); leading, working together, timing (conductor); expression, a voice that is heard (singer); mastery (violinist); creating, revising (songwriter); too many tasks at once, coordination (juggler); surprise, illusion, deception (magician); perseverance, effort and reward (cyclist); trust, letting go, training something wild (falconer); celebrating, thanks, recognition, agreement, a mood that joins many (applause).

**pirouettes**: a dancer turns faster with the arms drawn in: grace, discipline, balance

![pirouettes](pirouettes.jpg)

```json
{"picture": "performer", "with": {"what": "ballerina"}}
```

**orchestra-follows**: a conductor and an orchestra: leading, working together

![orchestra-follows](orchestra-follows.jpg)

```json
{"picture": "performer", "with": {"what": "conductor"}}
```

**a-voice-is-heard**: somebody sings and the sound goes out: expression, being heard

![a-voice-is-heard](a-voice-is-heard.jpg)

```json
{"picture": "performer", "with": {"what": "singer"}}
```

**violin-and-string**: a violin and its string, seen large: mastery, art and physics

![violin-and-string](violin-and-string.jpg)

```json
{"picture": "performer", "with": {"what": "violinist"}}
```

**song-is-written**: notes come and are moved until it is a song: creating, revising

![song-is-written](song-is-written.jpg)

```json
{"picture": "performer", "with": {"what": "songwriter"}}
```

**three-balls-then-five**: a juggler gets more balls: too many tasks, coordination

![three-balls-then-five](three-balls-then-five.jpg)

```json
{"picture": "performer", "with": {"what": "juggler"}}
```

**magician-vanishes**: cards, a rabbit, a dove, nobody there: surprise, illusion

![magician-vanishes](magician-vanishes.jpg)

```json
{"picture": "performer", "with": {"what": "magician"}}
```

**up-the-hill-and-down**: a cyclist climbs and flies down: perseverance, effort and reward

![up-the-hill-and-down](up-the-hill-and-down.jpg)

```json
{"picture": "performer", "with": {"what": "cyclist"}}
```

**hawk-comes-to-the-glove**: a hawk comes and is let go: trust, letting go, training

![hawk-comes-to-the-glove](hawk-comes-to-the-glove.jpg)

```json
{"picture": "performer", "with": {"what": "falconer"}}
```

**applause-finds-its-beat**: a hall claps until all fall into one beat: celebrating, thanks, success

![applause-finds-its-beat](applause-finds-its-beat.jpg)

```json
{"picture": "performer", "with": {"what": "applause"}}
```

### `photo`

Real people, places and moments of which there are photographs; history, memory. ONLY with files that the user has given, by their exact names. files: 1 to 6; names: what is said when each appears (or empty); moves: in, out, left, right, up or down for each (or empty); at: the point that matters in each, x and y from 0 to 1 (or empty); credit: whose photographs they are; style: photo, or an abstraction in the colors of the film that takes only the structure: areas, contours (height lines of its light), engraving, grains (a cloud with depth).

**photograph-with-depth**: it really was so: a place and a moment

![photograph-with-depth](photograph-with-depth.jpg)

```json
{"picture": "photo", "with": {"files": ["as08-14-2383.jpg", "as11-40-5875.jpg", "as11-40-5903.jpg"], "names": ["Earth", "A flag", "Standing on the Moon"], "moves": ["in", "right", "in"], "at": [0.5, 0.45, 0.5, 0.5, 0.5, 0.27], "credit": "Photographs: NASA"}}
```

### `polarity`

Two things that are opposite and belong together: old and young, experience and energy, woman and man, order and chaos, work and rest, risk and safety. left and right: their names; shapes: what stands for each (as in morph), or empty: looked up from the names. lead: who is stronger in the course of the scene, -1 left, 0 both, 1 right.

**old-and-young**: two that need each other: old and young, experience and energy, man and woman

![old-and-young](old-and-young.jpg)

```json
{"picture": "polarity", "with": {"left": "old", "right": "young"}}
```

### `puzzle`

Suspense, a question that is answered at the end, solving a problem step by step, parts that become a whole, pieces of evidence, collaboration, a plan or product that comes together, research, logic. Good under a longer explanation, since one wants to see what it will be. shape: any, or triangle, square, pentagon, hexagon, octagon, circle, star, heart, cross, arrow, house, kite; cut: any, or straight, cells, jigsaw, bricks, waves, fan, triangles, squares, hexagons; word: what is written below when it is complete, or nothing. Leave shape and cut out, and it is a new one each time.

**a-wooden-puzzle**: suspense, solving a problem, parts that become a whole, evidence, research, a plan that comes together *The outline comes last, and it is another puzzle each time.*

![a-wooden-puzzle](a-wooden-puzzle.jpg)

```json
{"picture": "puzzle", "exit": "airplane"}
```

### `rally`

A polarity, two sides that need each other, a dialogue, give and take, cooperation and competition, trade, ideas that go back and forth, teamwork, to and fro between concepts (volley); the same for technology, games, computers, dry or abstract concepts, supply and demand, question and answer (pong). names: 2 to 6 short words, first those of the left side, then those of the right side.

**volleyball-of-concepts**: a dialogue, give and take, two sides that need each other, teamwork, a polarity *The names light up when it is their turn; nobody wins.*

![volleyball-of-concepts](volleyball-of-concepts.jpg)

```json
{"picture": "rally", "with": {"what": "volley", "names": ["question", "doubt", "answer", "trust"]}}
```

**pong-of-concepts**: supply and demand, question and answer, a polarity, technology, games, to and fro *The eye goes from word to word, with nothing else to look at.*

![pong-of-concepts](pong-of-concepts.jpg)

```json
{"picture": "rally", "with": {"what": "pong", "names": ["supply", "price", "demand", "need"]}}
```

### `relic`

Mirror: identity in pieces, a broken self-image, shame, a family or a truth that falls apart, many versions of one person; fossil: deep time, what remains, old habits and institutions, memory, evidence, being found again; amber: one moment that is kept, nostalgia, memory, stuck in beauty, protection that is also a prison.

**a-broken-mirror**: somebody looks into a mirror, it breaks, and each shard shows another one: identity in pieces, shame, a truth or a family that falls apart, many versions of one person

![a-broken-mirror](a-broken-mirror.jpg)

```json
{"picture": "relic", "with": {"what": "mirror"}}
```

**a-fossil-is-found**: an ammonite sinks to the ground of a sea, is covered layer by layer, and is found again: deep time, what remains, old habits, evidence

![a-fossil-is-found](a-fossil-is-found.jpg)

```json
{"picture": "relic", "with": {"what": "fossil"}}
```

**an-ant-in-amber**: resin closes over an ant and becomes a stone full of light: a moment that is kept, nostalgia, memory, protection that is also a prison

![an-ant-in-amber](an-ant-in-amber.jpg)

```json
{"picture": "relic", "with": {"what": "amber"}}
```

### `remains`

Stump: starting again, resilience, what was cut and lives; house: abandonment, forgetting, nature takes back, a family that is gone; bottle: a dream kept small, longing, safety that is a prison; lighthouse: guidance, somebody who stays awake for others, a warning, lonely duty; rope: strain, trust, a risk that is ignored, the last reserve; suitcase: homesickness, migration, exile, memory that is carried along.

**a-stump-grows-again**: a felled tree goes through rain and winter, and a young tree grows from it: starting again, resilience, what was cut and lives

![a-stump-grows-again](a-stump-grows-again.jpg)

```json
{"picture": "remains", "with": {"what": "stump"}}
```

**nobody-lives-here**: the last light goes out, ivy climbs the house, the roof falls in and a tree grows out: abandonment, forgetting, nature takes back

![nobody-lives-here](nobody-lives-here.jpg)

```json
{"picture": "remains", "with": {"what": "house"}}
```

**a-ship-in-a-bottle**: a ship in a bottle goes through a storm of its own and never gets past the cork: a dream kept small, longing, safety that is a prison

![a-ship-in-a-bottle](a-ship-in-a-bottle.jpg)

```json
{"picture": "remains", "with": {"what": "bottle"}}
```

**the-lighthouse-is-awake**: a beam goes round over the dark sea, and a boat that was lost turns towards it: guidance, somebody who is awake for others, lonely duty

![the-lighthouse-is-awake](the-lighthouse-is-awake.jpg)

```json
{"picture": "remains", "with": {"what": "lighthouse"}}
```

**the-last-strand-holds**: a rope carries a stone, strand after strand breaks, and the last one holds: strain, trust, a risk that is ignored

![the-last-strand-holds](the-last-strand-holds.jpg)

```json
{"picture": "remains", "with": {"what": "rope"}}
```

**a-town-in-a-suitcase**: an old suitcase opens and the town that somebody left stands in it with lit windows: homesickness, migration, exile, memory

![a-town-in-a-suitcase](a-town-in-a-suitcase.jpg)

```json
{"picture": "remains", "with": {"what": "suitcase"}}
```

### `room`

Chair: absence, somebody who is missed, waiting, grief, old age; door: an opportunity, hope, a secret, a decision; shut: an end, exclusion, a chance that is over; candle: hope, teaching, passing something on, remembrance, a life that gives; cage: freedom, leaving, fear of freedom, release; bowl: healing, repair, forgiveness, scars that are worth something, resilience; stairs: futility, routine, ambition without an end, bureaucracy, addiction.

**an-empty-chair**: days and seasons pass over an empty chair with a shawl: absence, somebody who is missed, waiting, grief

![an-empty-chair](an-empty-chair.jpg)

```json
{"picture": "room", "with": {"what": "chair"}}
```

**a-door-opens**: at the end of a dark corridor a door opens and light falls out: an opportunity, hope, a secret, a decision

![a-door-opens](a-door-opens.jpg)

```json
{"picture": "room", "with": {"what": "door"}}
```

**a-door-closes**: the light in the corridor becomes a line and is gone: an end, exclusion, a chance that is over

![a-door-closes](a-door-closes.jpg)

```json
{"picture": "room", "with": {"what": "shut"}}
```

**one-candle-lights-many**: a candle gives its flame to others before it goes out: hope, teaching, passing something on, remembrance

![one-candle-lights-many](one-candle-lights-many.jpg)

```json
{"picture": "room", "with": {"what": "candle"}}
```

**the-open-cage**: a bird sees that the cage is open, waits, and flies: freedom, leaving, the fear of freedom

![the-open-cage](the-open-cage.jpg)

```json
{"picture": "room", "with": {"what": "cage"}}
```

**mended-with-gold**: a bowl breaks and is mended with gold: healing, repair, forgiveness, scars that are worth something

![mended-with-gold](mended-with-gold.jpg)

```json
{"picture": "room", "with": {"what": "bowl"}}
```

**stairs-without-end**: an impossible staircase that always goes up and gets nowhere: futility, routine, ambition without an end, addiction

![stairs-without-end](stairs-without-end.jpg)

```json
{"picture": "room", "with": {"what": "stairs"}}
```

### `scales`

Very small and very large things in relation: atoms, cells, people, planets, galaxies; how far apart two sizes are. names: what is seen, from the smallest to the largest or the other way; sizes: their real widths in metres, in the same order; shapes: what stands for each as in morph, or an empty list.

**powers-of-ten**: from the very small to the very large

![powers-of-ten](powers-of-ten.jpg)

```json
{"picture": "scales"}
```

### `season`

What: sunrise (beginnings, hope, a new era), sunset (an end in peace, a farewell, the day's work is done), spring (awakening, a fresh start), summer (fullness, success, ease), autumn (harvest, letting go, a decline that is beautiful), winter (rest, hard times, silence, waiting), year (all four pass by: time, cycles, patience).

**sunrise**: the sun rises over water: beginnings, hope, a new era

![sunrise](sunrise.jpg)

```json
{"picture": "season", "with": {"what": "sunrise"}, "place": "solo"}
```

**sunset**: the sun sets: an end in peace, farewell

![sunset](sunset.jpg)

```json
{"picture": "season", "with": {"what": "sunset"}, "place": "solo"}
```

**spring-comes**: a tree blossoms: awakening, a fresh start

![spring-comes](spring-comes.jpg)

```json
{"picture": "season", "with": {"what": "spring"}}
```

**summer-meadow**: a tree in full leaf, flowers: fullness, ease

![summer-meadow](summer-meadow.jpg)

```json
{"picture": "season", "with": {"what": "summer"}}
```

**autumn-leaves**: leaves turn and fall: harvest, letting go

![autumn-leaves](autumn-leaves.jpg)

```json
{"picture": "season", "with": {"what": "autumn"}}
```

**winter-snow**: snow falls on a bare tree: rest, hard times, waiting

![winter-snow](winter-snow.jpg)

```json
{"picture": "season", "with": {"what": "winter"}}
```

**year-of-a-tree**: one tree goes through the year: time, cycles, patience

![year-of-a-tree](year-of-a-tree.jpg)

```json
{"picture": "season", "with": {"what": "year"}, "place": "solo"}
```

### `shore`

Eternity, the lasting nature, time, patience, breath, calm, coming and going, how small our traces are, consolation; also for grave and personal topics. Good with place solo or as a background, few words, and a [beat].

**waves-on-a-shore**: waves hit the shore through day and night and take the footprints: eternity of nature, how small our traces are, consolation

![waves-on-a-shore](waves-on-a-shore.jpg)

```json
{"picture": "shore", "with": {}, "place": "solo"}
```

### `sky`

The night, astronomy, navigation, myths, orientation, being small, very long times (with 'years': the constellations dissolve, because the stars really move). look: names of constellations or stars, 'big dipper', 'pleiades', 'milky way', 'north pole', 'all', or 'right ascension, declination' in degrees.

**real-stars**: where we are; the same sky for everybody; the stars are those of the real sky

![real-stars](real-stars.jpg)

```json
{"picture": "sky", "with": {"look": ["Orion", "Pleiades", "Big Dipper"]}}
```

**stars-in-100000-years**: what seems eternal changes too, only slowly

![stars-in-100000-years](stars-in-100000-years.jpg)

```json
{"picture": "sky", "with": {"look": ["Big Dipper"], "years": 100000}}
```

### `songbirds`

Wire: learning, teaching, a tradition, a rumor, gossip, news, a melody, an answer, a conversation, culture that is passed on and changes; last: a language or a craft that dies out and is kept, a legacy, what remains of somebody, grandparents, memory that others carry. The song is heard only while nobody speaks: a sentence, [listen], a sentence.

**a-song-goes-from-bird-to-bird**: learning, a tradition, a rumor, an answer: something is passed on and changes a little *What is heard is seen: each note is a light, as high as it sounds. All of them look at the one who sings.*

![a-song-goes-from-bird-to-bird](a-song-goes-from-bird-to-bird.jpg)

```json
{"picture": "songbirds", "with": {"what": "wire"}}
```

**the-birds-keep-the-words**: a language or a craft that dies out and is kept, what remains of somebody *The bench is empty for a while, and nothing is said about it. The clarinet of the old one comes back with the child.*

![the-birds-keep-the-words](the-birds-keep-the-words.jpg)

```json
{"picture": "songbirds", "with": {"what": "last"}}
```

### `sound`

What: ridges (each line is the spectrum of one moment, the last ones behind it: a voice, speech, a signal), flight (over a land made of the sound: music, a journey), mandala (rings run outwards with every word and note: resonance, community, meditation), plate (Chladni: sand on a plate that sounds: order that comes from vibration, physics of music). It moves with the real sound of the film.

**voice-as-ridges**: the narrator's voice as a landscape of lines: speech, a signal, listening

![voice-as-ridges](voice-as-ridges.jpg)

```json
{"picture": "sound", "with": {"what": "ridges"}}
```

**flight-over-the-sound**: a flight through a valley made of the sound: music, a journey

![flight-over-the-sound](flight-over-the-sound.jpg)

```json
{"picture": "sound", "with": {"what": "flight"}}
```

**mandala-of-sound**: rings run outwards with every word: resonance, community

![mandala-of-sound](mandala-of-sound.jpg)

```json
{"picture": "sound", "with": {"what": "mandala"}}
```

**sand-on-a-plate**: sand finds the still lines of a sounding plate: order out of vibration

![sand-on-a-plate](sand-on-a-plate.jpg)

```json
{"picture": "sound", "with": {"what": "plate"}}
```

### `spiral`

Memory, time, history, attention, a long record.

**spiral-of-time**: memory, and time that comes around

![spiral-of-time](spiral-of-time.jpg)

```json
{"picture": "spiral", "with": {"now": "now", "past": "long ago"}}
```

### `square`

Costs that grow faster than the use, areas, scaling, energy.

**growing-square**: costs that grow faster than the use

![growing-square](growing-square.jpg)

```json
{"picture": "square", "with": {"side": "context", "area": "work"}}
```

### `symbol`

A symbol for what is said, one thing alone, a calm moment. After a scene with "exit": "origami NAME" and the same name here as thing, the real one appears on top of the folded paper. thing (what it stands for): sailboat (setting out, a journey, trade, trust in the wind); boat (a voyage, many in one boat); swan (grace, faithfulness, what became beautiful late); duck (calm above, busy below); goose (watchfulness); fish (food, life in the water, one of many); tropical fish (variety, a reef); whale (something very large, the ocean, protection of nature); shark (danger, competition); seal (play, the arctic); crane (peace, a wish, long life, healing); dove (peace); parrot (repeating, language, the tropics); owl (wisdom, night); butterfly (transformation, lightness); dart plane (travel, speed, a message that is sent); rocket (a launch, ambition, growth); house (home, family, safety, the cost of living); church (faith, a village, a wedding); tent (adventure, a night outside, shelter); mountain (a great task, a view, what stays); tree (growth, nature, generations); fir tree (the forest, winter); tulip (spring, a present, tenderness); lotus (purity, calm, beauty that comes out of mud); flower pot (care, something small that grows); leaf (nature, autumn, letting go); strawberry (summer, sweetness); carrot (food, a reward that draws one on); ladybug (luck, summer, a small moment); snake (danger, temptation, medicine); frog (a leap, wet land); dog (friendship, faithfulness); cat (independence, comfort); fox (cleverness); wolf (the wild, the pack); rabbit (speed, many children); bear (strength, falling prices); panda (protection of species, China); koala (Australia, sleep); pig (luck, savings, farming); cow (farming, milk); mouse (something small and quick); penguin (standing together, the cold); chick (a beginning, youth); heart (love, health, courage); envelope (a message, news); letter with a seal (a love letter, something private); parcel (a delivery, trade); cup (a pause, talking, hospitality); crown (power, victory, honor); gem (value, rarity); lantern (a feast, light in the dark); shirt (clothing, a team); tie (office, formality); picture frame (memory, art); notebook (learning, notes, a plan); ice cream (summer, a treat); pizza slice (sharing, a share of the whole); bucket (work, cleaning, a store that fills or leaks). word: what is written below it, or nothing.

**a-boat-sets-out**: trade, a journey, setting out, courage, trust: the page before it becomes a paper boat, and the paper boat a real one *The paper meant the boat already. The real one appears on top of it, on the same water.*

![a-boat-sets-out](a-boat-sets-out.jpg)

```json
{"picture": "symbol", "with": {"thing": "sailboat", "word": "trade"}, "exit": "origami crane"}
```

**a-crane-for-peace**: peace, reconciliation, a wish, healing, a good end *After a page that was folded to a crane, nobody has to explain the symbol.*

![a-crane-for-peace](a-crane-for-peace.jpg)

```json
{"picture": "symbol", "with": {"thing": "crane", "word": "peace"}}
```

**rowing-over-the-roofs**: many in one boat, leaving together, a flood, going on *Three people from anywhere, few words, and only the oars move.*

![rowing-over-the-roofs](rowing-over-the-roofs.jpg)

```json
{"picture": "symbol", "with": {"thing": "boat"}}
```

### `tale`

Stories, fairy tales, fantasy, imagination, childhood, telling (book); a great danger, courage, making peace (dragon); freedom, inspiration, dreams (pegasus); competition, honor (knights); a happy end, romance (royal); patient work, treasures (dwarf); conflict and reconciliation (orc).

**book-of-fairy-tales**: all the figures rise from a book: stories, imagination, childhood

![book-of-fairy-tales](book-of-fairy-tales.jpg)

```json
{"picture": "tale", "with": {"what": "book"}}
```

**knight-befriends-dragon**: fire, courage, and peace: a great danger, making friends

![knight-befriends-dragon](knight-befriends-dragon.jpg)

```json
{"picture": "tale", "with": {"what": "dragon"}}
```

**pegasus-over-clouds**: a rider on a winged horse: freedom, dreams, inspiration

![pegasus-over-clouds](pegasus-over-clouds.jpg)

```json
{"picture": "tale", "with": {"what": "pegasus"}}
```

**joust**: two knights ride at each other: competition, honor

![joust](joust.jpg)

```json
{"picture": "tale", "with": {"what": "knights"}}
```

**prince-and-princess-dance**: a waltz in a hall: a happy end, romance

![prince-and-princess-dance](prince-and-princess-dance.jpg)

```json
{"picture": "tale", "with": {"what": "royal"}}
```

**dwarf-digs-gems**: gems out of a mountain, blow by blow: patient work, treasures

![dwarf-digs-gems](dwarf-digs-gems.jpg)

```json
{"picture": "tale", "with": {"what": "dwarf"}}
```

**orc-and-dwarf-make-peace**: they fight, get tired and shake hands: conflict, reconciliation

![orc-and-dwarf-make-peace](orc-and-dwarf-make-peace.jpg)

```json
{"picture": "tale", "with": {"what": "orc"}}
```

### `tools`

Breaks: bad tools, cheap things, frustration, anger at work, a job that fails though one tries hard, saving at the wrong end, poor equipment or software; better: the right tool, help from a colleague, investing in equipment, a second try, craft, relief; beside: bad against good tools, productivity, the same effort and another result, unequal conditions.

**the-hammer-breaks**: bad tools, cheap things, anger at work, trying hard and failing all the same *The bird only waits and looks. The nail bends a little more each time, so one sees it coming.*

![the-hammer-breaks](the-hammer-breaks.jpg)

```json
{"picture": "tools", "with": {"what": "breaks"}}
```

**somebody-hands-over-a-good-hammer**: the right tool, help from a colleague, a second try, relief *Same worker, same nail, same arms: only the hammer is another one.*

![somebody-hands-over-a-good-hammer](somebody-hands-over-a-good-hammer.jpg)

```json
{"picture": "tools", "with": {"what": "better"}}
```

**one-heap-and-many-houses**: bad against good tools, productivity, the same effort and another result *Both work all the time. At the left a heap of hammers grows, at the right a row of houses.*

![one-heap-and-many-houses](one-heap-and-many-houses.jpg)

```json
{"picture": "tools", "with": {"what": "beside"}}
```

### `tree`

Decisions, plans, search, causes and consequences, evolution, descent.

**branching-tree**: one thought that branches; reasoning

![branching-tree](branching-tree.jpg)

```json
{"picture": "tree", "with": {"root": "the question", "bad": "a shortcut", "good": "cause and effect"}}
```

### `ways`

Funicular: an exchange, trading places, roles reversed, a swap, give and take, a balance, one rises because another sinks; journey: a journey, parting and meeting again, two ways to one place, an open question, a search. end, for journey: question (it stays open), journey, happy, sad, revelation (something great is understood). The way is heard only while nobody speaks: a sentence, [listen], a sentence.

**each-takes-the-others-place**: two cars on one rope trade places: an exchange, a swap, roles reversed, give and take, balance *Both hang on the same rope, so neither can move without the other; the two instruments cross at the very moment when the cars do.*

![each-takes-the-others-place](each-takes-the-others-place.jpg)

```json
{"picture": "ways", "with": {"what": "funicular"}}
```

**two-ways-and-a-signpost**: they part, meet again higher up, and do not know which way to go: a question, doubt, a decision, a search *The way ends higher than it began, and so does the music, which stays open.*

![two-ways-and-a-signpost](two-ways-and-a-signpost.jpg)

```json
{"picture": "ways", "with": {"what": "journey", "end": "question"}}
```

**two-ways-to-one-lamp**: two people take different ways and arrive at the same place in the evening: a journey, coming home, patience

![two-ways-to-one-lamp](two-ways-to-one-lamp.jpg)

```json
{"picture": "ways", "with": {"what": "journey", "end": "journey"}}
```

**they-meet-under-blossoms**: a reunion, a happy end, spring, joy after a long way *The tree waits all the time and blooms only when both are there.*

![they-meet-under-blossoms](they-meet-under-blossoms.jpg)

```json
{"picture": "ways", "with": {"what": "journey", "end": "happy"}}
```

**they-meet-in-the-rain**: a sad journey, a farewell, disappointment, being together and still apart *They arrive at the same place and leave a gap between them.*

![they-meet-in-the-rain](they-meet-in-the-rain.jpg)

```json
{"picture": "ways", "with": {"what": "journey", "end": "sad"}}
```

**the-moon-comes-up**: a revelation, understanding at last, awe, something great that was there all the time *The day has to go first; the moon rises from behind the hills that one has looked at all the time.*

![the-moon-comes-up](the-moon-comes-up.jpg)

```json
{"picture": "ways", "with": {"what": "journey", "end": "revelation"}}
```

### `windmill`

Flour: turning resistance into something good, using what one cannot stop, change, adversity, invention, food, patient work, old craft, Holland; power: wind energy, renewable energy, electricity, a small difference that makes a large one, what is free and is there for all.

**the-wind-takes-a-hat-and-makes-bread**: turning what one cannot stop into something good, change, old craft, food *The hat goes round on the sail all the time: what annoys and what feeds is the same wind. One can look inside and follow the grain.*

![the-wind-takes-a-hat-and-makes-bread](the-wind-takes-a-hat-and-makes-bread.jpg)

```json
{"picture": "windmill", "with": {"what": "flour"}}
```

**twice-the-wind-eight-times-the-light**: wind energy, a small difference that makes a large one *1, 2, 3 and 1, 8, 27: true, and nobody expects it.*

![twice-the-wind-eight-times-the-light](twice-the-wind-eight-times-the-light.jpg)

```json
{"picture": "windmill", "with": {"what": "power"}}
```

### `work`

Craft, building, repair, effort that adds up, a plan carried out, technology, research, reaching a goal. what: hammer, screwdriver, saw, bridge, space, chip, laboratory, robot, care (humans and machines help each other, medicine, trust), robots (machines that make machines, automation, exponential growth, what is coming).

**hammer-and-nails**: three nails go into wood, blow by blow: craft, persistence

![hammer-and-nails](hammer-and-nails.jpg)

```json
{"picture": "work", "with": {"what": "hammer"}}
```

**screw-pulls-together**: a screw joins two boards: joining, precision

![screw-pulls-together](screw-pulls-together.jpg)

```json
{"picture": "work", "with": {"what": "screwdriver"}}
```

**saw-cuts-plank**: a plank is cut: work by hand, separation

![saw-cuts-plank](saw-cuts-plank.jpg)

```json
{"picture": "work", "with": {"what": "saw"}}
```

**bridge-meets**: a bridge grows from both sides until it meets: cooperation, connecting

![bridge-meets](bridge-meets.jpg)

```json
{"picture": "work", "with": {"what": "bridge"}}
```

**flight-to-orbit**: a rocket from the ground to orbit: ambition, a great goal

![flight-to-orbit](flight-to-orbit.jpg)

```json
{"picture": "work", "with": {"what": "space"}}
```

**processor-in-layers**: a processor grows layer on layer: technology, complexity from simple steps

![processor-in-layers](processor-in-layers.jpg)

```json
{"picture": "work", "with": {"what": "chip"}}
```

**dilution-series**: a pipette halves the strength from tube to tube: research, medicine, dose

![dilution-series](dilution-series.jpg)

```json
{"picture": "work", "with": {"what": "laboratory"}}
```

**robot-is-mended**: a broken robot is mended and greets: repair, a second chance

![robot-is-mended](robot-is-mended.jpg)

```json
{"picture": "work", "with": {"what": "robot"}}
```

**they-heal-each-other**: a person mends a robot, later the robot operates on the person: trust, giving back, medicine

![they-heal-each-other](they-heal-each-other.jpg)

```json
{"picture": "work", "with": {"what": "care"}}
```

**robots-build-robots**: 1, 2, 4, 8, 16 robots: automation, doubling, machines that make machines

![robots-build-robots](robots-build-robots.jpg)

```json
{"picture": "work", "with": {"what": "robots"}}
```

### `year`

The age of the universe, the Earth, life, mankind or a company: how late the late things came. span: how many years the whole circle is; names and ago: what happened, and how many years ago, the oldest first; only with numbers from the source.

**history-as-one-year**: how late we came: all of history as one year

![history-as-one-year](history-as-one-year.jpg)

```json
{"picture": "year"}
```

### Not in the library yet

`bars`, `cycle`, `events`, `flow`, `generations`, `layers`, `network`, `overwrite`, `race`, `waves`. `docs/Guide.md` describes them.
