# Idea generator

Original 8-bit ideas: a character with a small sprite, a theme, a conflict with a twist, effects to use, a chiptune, and images that the idea brings to mind,
with a scene that avara can draw. The tables in `ideas.py` are generic: no product, company or character names.

```bash
python3 idea_generator/generate.py --count 3
python3 idea_generator/generate.py --seed 7 --wild .8 --wav idea_generator/out --source idea_generator/out
./make_video.sh idea_generator/out/idea-7.txt idea-7 --mood "playful, a little ominous" --draft
python3 idea_generator/associate.py memory grief --wild .5         # only the associations
```

The melody follows 1/f (pink) steps, tied to the chord on strong beats. The preview is four bars, 5 to 9 s: a sketch to start from, not the music
of the film: `music.py` makes that.

## Associations

About 5600 concepts (`concepts.txt`) and a sparse matrix of the connections between them (`associations.bin`). A link has a signed weight of 4 bits, a
kind (looks, moves, sounds, causes, feels, like, opposite, or kin: the same family) and takes 20 bits in all; with at most 100 links for each concept the file
stays below 1.5 MB. The activations are 32-bit floats.

A thought (`associate.py`) is the sum of the start x and of all the stages on three ways through the matrix:
I(x) + II(x) + IIF(x) + IIFF(x) + IIFFF(x) + IIFFFF(x) + IF(x) + IFF(x) + IFFF(x) + F(x) + FF(x) + FFF(x) + x, where F is a product with the matrix and I with
its transpose. Links count in both directions, so here the two differ only by their noise: with the directions kept apart fewer hidden links were found again. After each
product come regularized whitening (each activation is divided by what the concept gets from everywhere), pink noise over the graph (the same variance for every
concept) that multiplies the activations, and normalization. `--wild` sets how much of whitening and noise there is: 0 is obvious, 1 far-fetched.

The products are in Rust (`sparse_rust`, called from `sparse.py`), with AVX-512 where the processor has it: 16 rows at once for one vector, up to 64 vectors at once without
gathers. Without the library scipy does the same, more slowly.

```bash
cargo build --release --manifest-path idea_generator/sparse_rust/Cargo.toml
cargo test --release --manifest-path idea_generator/sparse_rust/Cargo.toml
```

| Links from | File |
|---|---|
| families, neighbors in a family, words in a name | `concepts.txt` |
| other spellings and forms of a concept: spiderweb = spider web | `aliases.txt` |
| opposites and visual analogies by hand | `links.txt` |
| the local AI model | `answers.jsonl`, by `ask.py` |

`shapes.txt` tells which concepts avara can draw as shapes, where the names of its signs mislead (a suit is a spade of the playing cards). A scene goes from the start over what
it brings to mind; with two starts that lies between them: clock, ring, rain.

```bash
python3 idea_generator/ask.py links        # asks for each concept what it looks like, moves like ...; only while nothing else waits for the model
python3 idea_generator/ask.py judge        # pairs that the algebra expects but nobody has named, judged from -7 to 7; again and again
python3 idea_generator/matrix.py           # builds the matrix, after any change of the files above
python3 idea_generator/matrix.py test      # are hidden links found again?
```

`ask.py` needs two programs: `batchli`, the job queue, which says if the model is free, and `pi` with the local model that is named in `MODEL` at the top of the file
(Qwen4 35B). Everything else here works without them.

The test hides the 218 analogies by hand and 2000 links by the model. Area under the curve (0.5 is chance; against all concepts, also those with
a link of their own, so up to 0.02 too low) for those by hand: 0.59 with the families alone,
0.89 with the answers of the model; 0.71 for a guess by popularity. Whitening does not find more of them; it is there for variety.

## Chains of causes

`chains.py` follows direct causes for several steps: what follows, what leads here, or how one leads to another. It does not judge the meaning: `judge_chains.py` does, with the local model, and
`storyboard.py` chooses the scenes. The plan for the rest is in
`causal-chains-plan.md`.

```bash
python3 idea_generator/chains.py from rain                 # rain > raindrop > puddle > reflection > vanity
python3 idea_generator/chains.py to war --steps 2
python3 idea_generator/chains.py between bell love         # bell > ring > marriage > family > love
python3 idea_generator/chains.py test
python3 idea_generator/judge_chains.py trial                # can the local model tell real chains from broken ones?
python3 idea_generator/judge_chains.py about breath "bow of violin" echo        # chains from these and between them: nonsense thrown out, the freshest first
python3 idea_generator/storyboard.py best                   # a scene of the library for each step, or an idea for a new one
```

Tests: `python3 idea_generator/test_generate.py`. The random numbers come from avara's `rng.py`.
