# Ideas from documentaries

Techniques and analogies of well-known documentaries, and what avara has for each. The lists that this is made from were written from memory: check a detail of a film before
you quote it. Only the ideas are taken: no pictures, music or designs of these films.

## The most important one: the elements take turns

The films that are balanced best (*Apollo 11*, *Cosmos*, *The Farthest*, *Planet Earth*) never have everything at once.

- Where the picture is strong, the narrator is silent.
- Where the idea is difficult, the music steps back.
- An effect comes only where a camera cannot go.

In avara the music steps back by itself. The story has to do the rest: `[beat]` and empty lines around strong pictures, short scenes among longer ones, and `energy` low where the words are difficult.

## What there is

| Idea | Known from | In avara |
|---|---|---|
| One zoom through all sizes | *Cosmic Zoom*, *Powers of Ten* | `scales`; the film itself is one zoom, too |
| All of time as one year | *Cosmos* | `year` |
| A drawing that starts to move | *How a Watch Works*, *Around the Corner*, *Cathedral* | `blueprint` |
| Numbers that travel | *The Joy of Stats* | `bubbles` |
| One species becomes the next | *Walking with Monsters* | `morph`, `"way": "flow"` |
| Solid things as clouds of points | *Rome's Invisible City* | `morph` |
| Seasons pass, plants have a will | *Planet Earth*, *The Private Life of Plants* | `garden` with `weather`; `earth` with two `months` |
| A town as a circuit | *Koyaanisqatsi* | `map` |
| What cannot be seen, shown by its shadow | *Black Holes: The Edge of All We Know* | `morph` with `"black hole"` |
| Real data as a place to travel in | *Hubble 3D* | `sky`, `earth` |
| Very long times made visible | *Chasing Ice* | `sky` with `years` |
| Repeating patterns that carry the film | *Koyaanisqatsi* | the music, which follows lights, camera and voice |
| A photograph as a place: slow moves, and depth | *City of Gold*, *The Civil War*, *The Kid Stays in the Picture* | `photo` |

## From shaders

| Idea | In avara |
|---|---|
| Signed distance functions, smooth unions, folding, repetition | `field`: `melting`, `endless`, `tower`, `mandelbox`, `sponge` |
| Clouds with light that is absorbed and scattered | `field`: `clouds` |
| Reaction and diffusion, slime molds | `morph` with `corals`; `field`: `slime` |
| Noise moved by noise, flows without sources | `field`: `marble`, `smoke` |
| Sound that is seen | `sound` |
| Curved space | `field`: `hyperbolic`, `droste`, `lensing` |
| Glass | `field`: `glass`, `rose` |
| Oil paint (Kuwahara), old screens (scan lines, phosphor) | not yet: they would be a `look` of the whole film, like `paper` |
| A real fluid (Navier and Stokes), jump flooding | not yet |

Code from shadertoy.com is not used: most of it may not be. The formulas are free, and each is named in the file that uses it.

## What is missing

| Idea | Known from | What it needs |
|---|---|---|
| Drawings that give way to the real people | *Tower*, *Waltz with Bashir* | film material |
| The water runs out of the sea | *Drain the Oceans* | depths of the sea floor (free data exist) |
| Front lines on a map | *Why We Fight*, *WWII from Space* | borders by year |
| Other mechanisms: differential, Antikythera, lock, bridge | *Around the Corner* | one method each in `drawings.py` |
| Voices and sounds of the time | *Apollo 11*, *They Shall Not Grow Old* | recordings, and a place for them in the mix |
| Photoreal animals | *Prehistoric Planet* | another kind of renderer: not avara's way |
