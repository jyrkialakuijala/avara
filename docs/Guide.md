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
- `[listen]`, at most once in a scene, is a silence of 9 s in which something moves and is heard. `ways` makes all of its way in it, so that its two instruments play while nobody speaks: a sentence, `[listen]`, a sentence. For another picture it is only a long pause; a picture of your own finds the silence in `self.listen` (from, to: s after the beginning of the scene). `judge.py` says so if the voice covers such a sound.
- `tension`, `energy` and `brightness` are the mood in numbers. They lead the music.
- `camera` is `out` or `in`: how the camera arrives at this scene.
- `pronounce`, for the whole film, spells difficult words in Kokoro's notation: `{"SRAM": "ˈɛsɹæm"}`.

Quick looks while you edit:

```bash
python3 story.py films/NAME                       # is the story in order?
python3 film.py films/NAME --sheet                # three moments of every scene: films/NAME/work/sheet.png
python3 film.py films/NAME --from 60 --to 70      # ten seconds, without sound: films/NAME/work/piece.mp4
```

**A picture for nearly anything:** `morph` is a cloud of a thousand points that becomes one shape after another, each when its word is spoken:

```json
{"picture": "morph", "with": {"shapes": ["temple", "sprout_of_ruins"], "way": "pile"}, "say": "An old temple falls. [beat] And out of the ruins, a sprout."}
```

- A shape is an idea (`creative destruction`, `ai friend`, `exponential change`, `time`, `speed`, `efficiency`, `duration`, `lasting` ...), a thing (`owl`, `rocket`), a form
  (`julia`, `galaxy`, `double_pendulum`, `forest`), or any words: what they mean is looked up. `python3 symbols.py` lists the ideas, `python3 forms.py` and `automata.py` the forms.
- `way`, how one becomes the next: `wind`, `pile`, `flow`, `whirl`, `contour`, `burst`, `rain`. `matter`: `dust`, `stars`, `threads`, `bricks` ... `motion`: `breathe`, `turn`, `swim` ...
  What is left out is drawn from the title of the film, so each film has its own looks, and the same film always the same.
- Signs of faiths and parties appear only if the story names them.
- `python3 gallery.py OUT.png --shapes "time; owl; wind > snail"` shows many looks at once.

**Photographs:** put them into `films/NAME/photos` before the story is written.

```json
{"picture": "photo", "with": {"files": ["grandmother.jpg", "house.jpg"], "names": ["Grandmother", "The house"], "moves": ["in", "left"], "at": [0.5, 0.3, 0.5, 0.5], "credit": "Family album"}, "say": "..."}
```

- The camera moves slowly over each one and a little into its depth. `at` is the point that matters, `x, y` from 0 to 1, for each photograph.
- `style` makes an abstraction: only the structure is from the photograph, and all colors are the film's own. `areas`, `contours`, `engraving`, or `grains`, a cloud with depth.
- Structures from elsewhere: `python3 photos.py films/NAME --find "leaf veins"` brings pictures that are marked as public domain or CC0, and writes down where they are from in `photos/SOURCES.json`.
  The marks are set by the people who uploaded them: look at the page before you publish. The search words are sent to openverse.org.
- Your photographs stay on this computer, and nothing in them is invented. Use only those that you have the right to use.
- Depth needs `onnxruntime`, and a model of 99 MB (Depth Anything V2 Small, Apache 2.0) that is downloaded once. Without it, the camera moves only over the surface.

**The real world:** these pictures are drawn from real data, listed with their licenses in [data/README.md](../data/README.md).

| Picture | What it shows | For example |
|---|---|---|
| `sky` | All 118,217 stars of the Hipparcos catalogue whose brightness is known, with their colors and movements. Closer views bring out fainter stars. `years` lets them move. | `{"look": ["Orion", "Pleiades"]}`, `{"look": ["Big Dipper"], "years": 100000}` |
| `earth` | The Earth from space, with the clouds of one real day, the snow of the month, the lights of the towns, and the right stars behind | `{"look": ["Amazon", "Finland"], "months": [1, 7], "light": "dusk"}` |
| `map` | The streets of a town from OpenStreetMap, growing from the middle | `{"place": "Helsinki", "across": 4000}` |
| `flags` | `countries` (195), `all` (with territories), `cantons` (26 shields), or names | `{"show": ["Finland", "Japan"]}` |
| `polarity` | Two shapes that flow into a turning yin and yang | `{"left": "old", "right": "young"}` |
| `garden` | Plants that grow branch by branch | with `"weather"`, see below |
| `blueprint` | A drawing that draws itself, then moves: `clock`, `planetary_gears`, `engine`, `arch`, `cathedral` | `{"what": "clock"}` |
| `game` | A thinking game that plays itself by its real rules: `chess_sacrifice`, `knights_tour`, `go_ladder`, `go_territory`, `poker`, `solitaire`, `dominoes`, `sudoku`, `hanoi` | `{"what": "go_ladder"}` |
| `papercut` | A small paper theatre: figures rise between layers of `hills`, `waves`, `forest`, `town` or `clouds` when they are named | `{"shapes": ["owl", "fox"], "land": "forest"}` |
| `comb` | A stick goes over `rods`, `points` or `bars`, and each springs back and sounds | `{"what": "rods"}` |
| `modern` | Life today: `rgb_fans`, `espresso`, `doorbell`, `phone_call`, `self_driving`, `satellites` (true orbits), `homes` | `{"what": "homes"}` |
| `work` | Tools: `hammer`, `screwdriver`, `saw`. Progress: `bridge`, `space` (a calculated flight to orbit), `chip`, `laboratory`, `robot` (it is mended), `care` (a person mends a robot, later the robot operates on that person), `robots` (every robot always builds two, until 16383 of them are about 10 pixels high) | `{"what": "bridge"}` |
| `gesture` | `partners` and `parent` (hand in hand while the years go by), `grandparent`, `trophy`, `tea` (a pause that heals) | `{"what": "tea"}` |
| `emoji` | `meanings` (one sign, and up to four ways to read it; 16 signs are known, or give `readings`), `talk` (a misunderstanding in signs), `moods` (a smile goes through a crowd). Needs the font Noto Color Emoji | `{"sign": "👍"}` |
| `crystal` | `freezing` (a cold melt freezes from many seeds), `snowflake`, `sublimation` (blades grow from a vapor). Calculated | `{"what": "freezing"}` |
| `machine` | The memory of a lattice of old computers, in which programs that copy themselves arise and spread ([Keimli](https://github.com/jyrkialakuijala/keimli)): `68000`, `pdp11`, `vax`. Made to stand behind `points` | `{"which": "vax"}` |
| `gathering` | `fireplace`, `fire_dance` (with drums that are heard), `library` (one book wakes others), `university`, `round_table` (a meeting of equals: no head of the table, each speaks equally long, and what they give is joined), `soup` (two people, a kettle over an open fire) | `{"what": "fire_dance"}` |
| `performer` | `ballerina`, `conductor`, `singer`, `violinist`, `songwriter`, `juggler`, `magician`, `cyclist`, `falconer`, `applause`. The orchestra, the singer and the violin follow the sound of the film | `{"what": "juggler"}` |
| `absorbed` | One person and one thing: `scrolling` (the day goes by unseen), `bonsai`, `painting`, `gardening`, `reading` | `{"what": "scrolling"}` |
| `harvest` | Patient growth: `apple`, `cherry`, `carrots` | `{"what": "cherry"}` |
| `chance` | Luck and its law: `dice`, `coin` | `{"what": "dice"}` |
| `tale` | Fairy tales: `book` (all of them), `dragon`, `pegasus`, `knights`, `royal`, `dwarf`, `orc` | `{"what": "book"}` |
| `hummingbird` | `flowers` (it hovers, drinks, flies backwards and darts; once in slow motion), `gestalt` (scattered strokes come together and are a bird) | `{"what": "gestalt"}` |
| `distribution` | How accidents add up; every grain is a real random sum: `binary` (a Galton board), `flat`, `linear` (1, 2, 3 ... of them become a bell), `skewed` (the bell comes late; mean and median), `wide` (one that is much wider than the others decides alone), `heavy` (extreme values: never a bell), `average` (four different ones with the same mean and standard deviation) | `{"what": "skewed"}` |
| `neuralnet` | A real feed-forward neural network, small enough to draw every weight: `forward` (points go in, an answer comes out), `training` (it learns to tell two spirals apart) | `{"what": "training"}` |
| `shore` | Waves break and run up the sand while the sun sets, the stars come and it dawns again; the third wave takes the footprints. It fills the screen: good with `"place": "solo"` or `"background"` | `{}` |
| `clock` | Urgency: `alarm` (it ticks beside a sleeper, rings, and they sit up), `station` (the minute jumps, the train leaves, one runs and just makes it), `countdown` (to zero, in a ring), `hourglass` (the last of the sand, silent). The first three go tik-tok-tik-tok-tikety-tok; `tick`: `wood`, `agogo` or `cowbell`; left out, each clock of a film gets another one | `{"what": "countdown", "tick": "agogo"}` |
| `dryland` | Places that something has left: `desert` (a light leaves footprints on the dunes, the wind fills them), `lake` (it dries out, the mud cracks, the boat lies on the ground), `well` (each bucket finds less water, the last one a stone) | `{"what": "lake"}` |
| `relic` | Things that keep time: `mirror` (it breaks, and each shard shows another one), `fossil` (covered layer by layer, and found again), `amber` (resin closes over an ant and becomes a stone full of light) | `{"what": "mirror"}` |
| `room` | Still things in which something changes slowly: `chair` (empty, while days and seasons pass), `door` (it opens at the end of a dark corridor), `shut` (it closes), `candle` (it gives its flame to others), `cage` (the bird leaves), `bowl` (broken, mended with gold), `stairs` (always up, and nowhere) | `{"what": "chair"}` |
| `remains` | What is left, and what it still holds: `stump` (a young tree grows from a felled one), `house` (abandoned, ivy, a tree through the roof), `bottle` (a ship in a storm of its own), `lighthouse` (a lost boat turns towards its beam), `rope` (strands break, the last one holds), `suitcase` (the town that somebody left stands up in it) | `{"what": "suitcase"}` |
| `passage` | What lies between here and there: `wall` (night and day on its two sides; two people take it down stone by stone), `key` (a lock cut open: the third key lifts every pin to the line), `bell` (silent for years, it swings, and windows light up where its sound arrives), `rails` (the last train leaves, a wood grows over them, a deer comes) | `{"what": "wall"}` |
| `naturalist` | `herbarium` (flowers are cut and kept in a book, and lose their colors), `telescope` (Jupiter's moons where they really stood, night after night), `microscope` (small animals in a drop; what is seen becomes an eye) | `{"what": "telescope"}` |
| `aquarium` | Fish compete: `contest` (colors, tails, chess: three winners), or only `colors`, `tails`, `chess`. In the end the aquarium is small, and outside it does not matter much | `{"what": "contest"}` |
| `songbirds` | A phrase that is passed on, seen as lights and heard: `wire` (from bird to bird, a little changed each time), `last` (the last one who knows some words says them to a bird; later a child learns them from the birds). It is sung in a `[listen]` | `{"what": "last"}` |
| `interest` | Interest on interest, exactly calculated: `coins` (7 % a year for 42 years; with a `[climax]` in the scene the interest on the interest overtakes all the rest just then), `orchard` (an apple eaten, or planted: 1 tree or 32), `debt` (20 % a year, downwards) | `{"what": "coins"}` |
| `windmill` | `flour` (the wind steals a hat, and grinds the bread: an old mill, open to look inside), `power` (wind 1, 2, 3 lights 1, 8, 27 houses: the power grows with the third power of the wind) | `{"what": "flour"}` |
| `tools` | The same work with a bad tool and a good one: `breaks` (the nail bends, the hammer breaks, its head flies away, and the worker is upset), `better` (then somebody hands over a good hammer, and a bird moves into the house), `beside` (two workers: one breaks hammer after hammer, the other builds house after house). With a `[climax]` in the scene the hammer breaks, or in `better` the last good blow falls, just then | `{"what": "better"}` |
| `ways` | Two that go different ways: `funicular` (two cars on one rope: one rises as the other sinks, they meet halfway, and each ends where the other was; the sound does the same), `journey` (two people leave one house, over the ridge and along the water, and meet again; `end`, seen and heard: `question`, `journey`, `happy`, `sad`, `revelation`) | `{"what": "journey", "end": "happy"}` |
| `coconut` | A problem that does not give in: `everything` (knife, hammer, car, steam roller and hydraulic press break on a coconut one after another and stand there steaming), or one of `knife`, `hammer`, `car`, `roller`, `press`. Comic: not where somebody is hurt | `{"what": "everything"}` |
| `honor` | `pedestal` (what everybody walks past is raised into the light; `thing`: `shoe`, `cup`, `book`, `seedling`, `coconut`), `medals` (a race decided at the line; bronze, silver, gold) | `{"what": "pedestal", "thing": "book"}` |
| `conflict` | `amplitude` (from a doubt to a war it is one line on a logarithmic scale, and it can come down again; five `names`), `arms_race` (each builds because the other builds: Richardson's equations), `exchange` (two people propose, and both may accept, refute or bank; what is refuted becomes the ground under what holds; three `answers`), `one_way` (only one side may say no: the other falls silent, and the tower leans) | `{"what": "exchange"}` |
| `justice` | `court` (two sides speak equally long, a real balance weighs what they bring), `police` (a call in the night, the fastest way through the town), `prison` (the sun walks through a cell, days are counted; with `"release": false` the door stays shut) | `{"what": "court"}` |
| `insects` | `ladybug` (summer, a small beautiful moment: it climbs a blade of grass that bends under it, and flies away), `ants` (work: a leaf is carried home, and they find the shorter of two ways together), `bees` (many bring a little each, a comb fills), `wasps` (urgency, danger: an alarm spreads from one to all) | `{"what": "bees"}` |
| `foraging` | `berries` (from bush to bush, on to the next one when it gets slow; a bird gets the rest), `mushrooms` (the eye learns to see them; under the ground they are one web) | `{"what": "mushrooms"}` |
| `rally` | Two sides of a net play together, and the eye goes with the ball from concept to concept: `volley` (people) or `pong` (an old video game). 2 to 6 `names`, first those of the left side. Good for a polarity | `{"what": "pong", "names": ["supply", "demand"]}` |
| `dominoes` | 3 or 4 dry concepts (`names`) are shot with a sling at the "tower of xyzzy", xyzzy being what shall go; each brings down more than the one before | `{"names": ["measure", "simplify", "share"], "tower": "tower of waste"}` |
| `puzzle` | Wooden pieces come together, with wood blocks, and only the last ones show the shape. 12 `shape`s cut in 9 ways (`cut`), 108 kinds, each cut anew: leave both out, and nobody knows it. `python3 puzzle.py sheet FILE` shows them | `{"word": "together"}` |
| `origami` | A sheet is folded step by step into one of 109 folds (`fold`), from the valley fold to the crane: `python3 origami.py sheet FILE` shows them. `"begin": "folded"` begins with the ready one and unfolds it | `{"fold": "crane"}` |
| `symbol` | One real thing that stands for an idea, alive where it lives: a boat on the water, a crane in the sky, a house, a heart (`thing`, one of 60 folds of `origami`; `word` below it). Made for the scene after `"exit": "origami NAME"` | `{"thing": "crane", "word": "peace"}` |
| `archipelago` | From a few trees at a cottage up to hundreds of islands with tens of thousands of trees: a shift in perspective. Best with `"place": "solo"` | `{}` |
| `season` | `sunrise`, `sunset` (the colors of the sky are calculated from the height of the sun), `spring`, `summer`, `autumn`, `winter`, or a whole `year` of one tree | `{"what": "sunrise"}` |
| `field` | Worlds made of one formula, pixel by pixel: `melting`, `endless`, `tower`, `glass`, `clouds`, `marble`, `smoke`, `rose` (stained glass), `slime` (a slime mold finds its ways); fractals in space `mandelbulb`, `mandelbox`, `sponge`, `julia`; curved space `hyperbolic`, `droste` (a picture in itself), `lensing` (a black hole bends the light) | `{"what": "lensing"}` |
| `knot` | The theory of knots: `trefoil`, `eight`, `five`, `many`, `rings` (Borromeo), `chain`, `undone` (a tangle that was no knot) | `{"what": "undone"}` |
| `molecule` | Real proteins and molecules; `style`: `atoms`, `chain`, `fold` (a loose chain finds its shape) | `{"what": "lysozyme", "style": "fold"}` |
| `dna` | The double helix: `turning`, `copy` (the fork of replication), `repair` | `{"what": "repair"}` |
| `cell` | `cell` (cut open), `division`, `membrane` (a channel lets ions through), `walker` (kinesin carries a load) | `{"what": "walker"}` |
| `collapse` | `dominoes` (a spiral of 118), `cards` (a house of cards is built, one is pulled out, it falls) | `{"what": "cards"}` |
| `sound` | The real voice and music of the film: `ridges`, `flight`, `mandala`, `plate` (sand on a sounding plate) | `{"what": "ridges"}` |
| `scales` | One zoom through sizes, in squares of 10ⁿ m | `{"names": ["cell", "human", "Earth"], "sizes": [1e-5, 1.7, 1.27e7]}` |
| `year` | A long time as one year | `{"span": 4.5e9, "names": ["life", "people"], "ago": [3.8e9, 3e5]}` |
| `bubbles` | Quantities that move on two axes from then to now | names, `x`, `y`, `x2`, `y2`, `size` |

What avara can take from a hundred documentaries, and what it cannot do: [VisualIdeas.md](VisualIdeas.md).

- Places, stars and flags are visited when their names are spoken. Constellations are also shapes for `morph`: `"orion"`.
- `make_video.sh` fetches the maps once with `python3 maps.py films/NAME`; only the corners of the map are sent out. The line "© OpenStreetMap contributors" under a map
  is a condition of its license: leave it there. Do not map the home of a private person.
- A thing that disappears, or is ignored for years: `{"picture": "morph", "with": {"shapes": ["envelope", "black hole"]}}`.
- **Weather** belongs to a scene: `"weather": ["wind", "rain", "winter", "spring"]`. Each begins when its word is spoken. Things sway in the wind, grow in the rain, sleep in winter, and wake in spring.
- **Paper**: `"look": "paper"` beside the title cuts every picture of the film out of paper, with shadows and grain, moving 12 times a second.
- **Ticks**: what passes over elements in a row (teeth of a gear, weeks of a year, cards, rods) is struck, ta-ga-ta-ga, each a little different. The picture only says when, how hard and how high (`v.tick`); `ticks.py` writes the score, and pajupilli plays it inside the ambient music, in the same room and chord: wood blocks, claves, congas, triangle, claps, a shaker, marimba and xylophone, and for clocks wood blocks, agogo or cowbell. Their level is set beside the voice (`STRUCK` in `music.py`), not by the music, which may be very soft. A picture of your own says `v.tick(count, x, y, "wood")` while it draws
- **Levels**: generations, iterations, doublings, layers. With each one a chord or an arpeggio moves by a semitone, up or down, and the last level is the chord that sounds in the music: chromatic on the way, home at the end (`levels.py`). Ornaments are remembered, so they are rare: only a slow run's last level is an arpeggio, each time of another shape. `generations`, `square`, and the robots, the dilution series and the chip of `work` have it. A picture of your own says `v.tick(count, x, y, "level", height=...)` while it draws; it climbs if `height` grows. One run at a time, and none while a zoom moves the harmony itself
- **Narrowing and widening**: a wedge. One voice goes down while another goes up when something widens, and they close into one note when it narrows; the middle, a note of the chord that sounds, stands still (`width.py`). A film has two pairs of instruments, by turns, of twelve; vibraphone and flute, and bassoon and oboe, the most often. The coin of `chance` has it. A picture of your own says `v.tick(COUNT * w, x, y, "width")` with `w` from 0 to 1 while it draws. For a long scene that opens or closes: `pajupilli -tuneup form=widen` or `form=narrow`, an orchestra's tuning and its inverse
- **Changing places**: a swap, an exchange, roles reversed. Two unlike instruments cross: one short and the other long, or one simple in its spectrum and the other rich; each ends on the note where the other began, and they meet in one note on the way (`swap.py`). If the picture swaps back, they go back. The funicular of `ways` has it. A picture of your own says `v.tick(COUNT * w, x, y, "swap")`, `w` from 0 to 1
- **A melody**: `v.tick(count, x, y, "song-flute", height=...)`, also `song-clarinet` and `song-vibraphone`: each whole number is a note, with `height=song.height(semitones over the root)`. Every singer keeps the same intervals, and the engine holds the chord until the last note (`song.py`, `songbirds.py`).
- **A question, a journey**: two instruments leave one note, go far apart and come together again (`journey.py`). `v.tick(COUNT * w, x, y, "question")` ends higher and stays open; `"journey"` ends lower, in one note; `"journey-happy"` lower, a major third or a fifth apart; `"journey-sad"` a minor third; `"revelation"` an octave. The journey of `ways` has them, by its `end`
- **People** are sampled from the population of the world (`people.py`), so that nobody is favored. If a film is about life in one country, avara notices it and draws the people who live there, by the figures of the United Nations. You can say it yourself: `--audience Switzerland`, or `"audience": "Kenya + Uganda"` in the story; a part of the world such as `"Europe"`; or `"world"`.
- **Pictures that hear**: every picture has `self.heard` (`heard.py`): `self.heard.loud(t + self.begins)`, `self.heard.bands(...)`. The film is looked at twice: after the narration in a small, quick pass, to which the music is made (then only the voice is heard), and after the music for the final images (then voice, music and ticks are heard). `python3 music.py films/NAME mix` writes `work/heard.npz` anew.
- **Stars** are real wherever a picture shows a night sky (`nightsky.py`): place, brightness and color from the Hipparcos catalogue, and Mercury, Venus, Mars, Jupiter and Saturn where they stood that evening, as bright as they were. Each scene has its own evening between 2020 and 2049, over a town somewhere on the Earth. In a picture of your own: `nightsky.draw(v, self.chance[0], t, horizon)`, never dots by chance. `sky` can also look at a planet: `"look": ["Mars"]`
- **Pixels**: `field` calculates each pixel; at 1080p its heaviest pictures take up to 0.6 s of one core for an image.
- **Place** (`places.py`): `"place": "solo"` gives a picture the whole screen, without words. `"place": "background"` does it too, and the picture steps back behind a veil when the first of the `"points"` is spoken: up to 5 short texts, each of which appears at its word. The veil is as strong as this picture needs it (`python3 places.py films/NAME` tells). Without `place` a picture stands at the right, beside its caption.
- **Fades**: `"exit": "fade"` lets a scene go out into black, and the next one comes out of it. It never tires, and it is the safe choice when a topic needs care. Any color will do: `"fade white"`, a color of the film (`"fade accent"`), or a mixture (`"fade main+accent"`). In the first scene `"enter"`, and in the last one `"exit"`, set the color in which the film begins and ends.
- **Changing the scenery**: `"exit": "gnomes"` in a scene lets gnomes with lassos catch what is on the stage and pull it away; `"stagehand"` rolls it out on a trolley; `"curtain"` closes. `"enter"` may be `"stagehand"` or `"curtain"`. They work with every picture. `"airplane"` folds the page itself, with the picture on it, to a paper plane that flies away; `"origami crane"` (or another name of `origami`) folds it to that shape, 0.5 s for each fold. The fold has to mean something: the next scene must contain the real thing, and `story.py` checks it. The paper flies to the real one's place, the real one appears on top of it, and the paper goes away behind. `{"picture": "symbol", "with": {"thing": "sailboat", "word": "trade"}}` shows any of the 60 folds that stand for something (`python3 symbolic.py sheet FILE` shows them beside the real things); `insects` has the ladybug, and `emoji` its sign (a heart). Choose the thing that the next sentence is about, with 2 to 6 folds (a sailboat takes 2.6 s, a crane 7.6 s, and in a short scene it all goes faster). The picture is ready before its page is folded.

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
| many things are seen | more of the ensemble plays, and more pauses are left to it |
| very few things are seen | one player comes forward: a solo, and nearly every longer pause has one |
| they are short or small | is grainier; long ones are held notes |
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
| Shapes | `morph.py`: the picture that changes; `forms.py`: fractals, attractors, bodies, nature, physics; `automata.py`: life on a grid, with a small relative of [Keimli](https://github.com/jyrkialakuijala/keimli); `symbols.py`: signs of all fonts, drawn symbols, ideas, ornaments; `train_neural.py`: networks that grow a symbol out of noise |
| Music | `music.py`: from the picture's movement to the finished mix; `elements.py`: how many things are seen, and how long they are; `lights.py`, `paths.py`: lights as notes; `ticks.py`, `levels.py`: strikes and levels; `zooms.py`; `solos.py` |
| Synthesizer | `engine/`: a patch for a copy of pajupilli's ambient engine; `engine/build.sh` builds it, pajupilli itself is only read |
| Judges | `judge.py`: words on the screen, levels, and, if Whisper is installed, whether the words can still be understood under the music |
| Benches | `bench_speaker.py`, `engine/onsets.mjs`: how well the music keeps away from the voice |
| Chance | `rng.py`: xoshiro256**, seeded, so the same story and seed play the same music |

The rules of the music have tests: `python3 lights.py test`, and the same for `elements.py`, `levels.py`, `paths.py`, `solos.py`, `ticks.py`, `width.py` and `zooms.py`. `python3 elements.py films/NAME` shows for each scene what it leans to. `python3 reach.py` tells
whether every instrument they name can be heard over its whole range.

## What it needs

- Linux with `python3` (pycairo, NumPy, SciPy, fontTools, Pillow), `node`, `ffmpeg` and the fonts that `python3 looks.py` lists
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
