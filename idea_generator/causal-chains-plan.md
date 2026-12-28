# Plan: ideas from chains of causes

Status: direct links apart (section 1) and the search (`chains.py`, section 2) are built, the judge (`judge_chains.py`, section 4) is being tried, the rest is a proposal. It assumes that the causality matrix (`causality.py`, `causality.bin`) is filled and good.

## The aim

Give a concept, or two, and get a chain of consequences that surprises and still holds, ready to become a film:

    rain > puddle > reflection > vanity > pride

The matrix knows less than a language model about any single link: it is a model's opinion without the context. It is better at three things: going through
*all* chains, finding the rare ones on purpose, and seeing the whole (loops, sources, hubs). So **the matrix proposes, the language model judges, and a person chooses.**

**Nobody has to know about it.** The one who makes a film never sees chains, marks or `--white`: all of this is an engine under the hood that analyzes thoroughly and gives the language
model that writes the story something to be creative with. The commands here are for building and testing it. Sharp and blurred thinking are both wanted, so the engine uses both.

## What the matrix is asked

| Question | Answer |
|---|---|
| `from drought` | the best chains of n steps that begin here |
| `to war` | the same backwards: what leads here, n steps back |
| `between bell love` | the best chains from one to the other |
| `loops fear` | chains that return: what feeds itself, and what holds itself in check |
| `surprise` | no concept given: the best finds of the whole matrix |

## 1. Direct links, kept apart from derived ones

*Order n* means exactly n direct links in a row, so the search needs a matrix of direct links only. Done in `causality.py`:

- Each derived link has a mark in the file, `load(direct=True)` leaves them out, and `what` shows them as "(derived)". The file did not grow.
- `--hops n` adds one direct link in each round and reaches n steps. Before, 3 hops reached 4 steps and 4 hops 8.
- Derived links weaker than `MIN_CHAIN` are dropped. Before, they were raised to 2, and never faded out: 4 hops gave 985,610 links, now 46,448.

## 2. Tracing: `chains.py` (built: `from`, `to`, `between`)

Not `trace.py`: a file of that name would hide a module of Python's standard library. It reads the direct links from `causes.txt` and `answers.jsonl` itself, so it did not have to wait for step 1.

**Strength.** A link of strength w (1 to 7) counts as p = w / 8. A chain has the product of its links, so it fades by itself, and no further decay is needed.
This p is a score, not a probability.

**Search.** For n = 1, 2, ... keep the K = 30 best chains to each concept, and extend each by one link; a concept may occur only once in a chain.
Time O(n K E) for E links, memory O(n K N) for N concepts. It is a beam search: with a finite K, a chain without repetition can be missed, so
the test compares it with a full search on a small matrix.
`to` runs on the transposed matrix; `between` takes from the search forwards the chains that end at the right concept.
Measured with 40 beginnings and up to 5 steps: K = 30 finds the same best chains as K = 300.

**Not the matrix power.** C^n adds up all routes, also those that share most of their links and those that go in circles. It is good for one thing: the total
influence of A on B, as a number beside the chain.

**Hubs.** Everything leads to memory and change: the 50 most caused concepts receive 37 % of all causal strength. As in `associate.py`, the answer is regularized whitening:
each step is multiplied by (r / (r + g))^white, where g is what the concept receives from everywhere and r is the mean of g. 0 is obvious, 1 favors odd corners.

**Kinds.** Only `causes` can be chained freely. Allowed are:

- `causes`, any number of times: "leads to"
- the same, with one other kind as the *last* link: drought > famine > ... *blocks* growth
- after a `blocks`, a `causes` tells only what may be *missing*: drought blocks harvest, harvest causes celebration, so perhaps no celebration. It holds only if there is no other
  cause; such chains are marked "without", and always judged. (Not built: it waits for the judge.)

**Loops.** Closed chains of 2 to 6 links. With an even number of hindering links they reinforce themselves, with an odd number they balance. Each loop is reported once, whatever its beginning.

## 3. Surprise

Three numbers for each chain, each scaled by its rank from 0 to 1:

1. **holds**: the product of the strengths, later corrected by the judge
2. **far**: the first and the last concept are *not* associated in `associations.bin`. Near in causes but far in association is just what one does not think of.
3. **rare**: the whitening above, pooled over the chain

`--wild` from 0 to 1 moves the weight from 1 to 2 and 3, as in `associate.py`. Pink noise over the graph multiplies the scores, so that each `--seed` gives another train of thought.
Of chains that share more than half of their concepts only the best stays.

## 4. The judge

A chain can be wrong although each link is right, because a word changes its meaning on the way: wisdom > **lead** > poison, the metal. Three questions to the local model, through
`ask.ask()` and so behind `batchli`:

1. **Joints.** For A > B > C: is B the same thing in both links, and does A lead to C *by way of* B? 0 to 7. Each joint is asked once and kept in `joints.jsonl`; it serves all later chains.
2. **The whole.** Does the end still follow from the beginning? 0 to 7, and one sentence that tells the chain. If it cannot be told in one sentence, it is not an idea.
3. **Controls.** One chain in ten has a link exchanged by chance. If the judge does not give those clearly less, its marks are worthless, and we see it.

**Wordplay is kept, but apart.** bell > ring > marriage > family > love changes the meaning of *ring*, and rain > puddle > reflection > vanity that of *reflection*. As facts they are false, as pictures
they are the best of all: one shape becomes the other. A joint that fails on meaning but has a drawable concept in the middle gets the mark `turn`, not the bin.

Joints that are judged well or badly correct the matrix: a middle concept that often fails is a word with several meanings, and should become several concepts
("lead (metal)", "lead (guide)"). That changes `concepts.txt` and with it all fingerprints, so do it seldom and many at once.

## 5. From a chain to a film: `generate.py --chain`

- **Text.** `source_text()` gets the chain, the judge's sentence, and for each step its concept, kind and strength. A chain is fiction or an *image*. If the film claims
  that it is true, each link needs a source: the matrix is no evidence.
- **Scenes.** One for each step, 3 to 6 in all. `associate.py` finds a drawable stand-in for abstract concepts. At a `turn` the picture stays and only its meaning changes.
- **Sound.** Each step is one level: `v.tick(count, x, y, "level", height=...)`, so the chord moves by a semitone with each consequence and comes home with the last. A loop
  comes home by itself. (`levels.py` is written, but not yet heard.)
- **Loops as a film.** The last scene is the first one again, now with another meaning.

## 6. Does it help? The test comes first

20 concepts to begin with, drawn by avara's `rng.py`, not chosen. Four steps each. For each concept:

- **A** the best chain by matrix and judge
- **B** the best of as many chains asked directly from the model, chosen by *the same* judge

Mixed, without labels, the sides drawn by chance. For each pair two answers from a person: which one *holds* better, and which one would you rather *see*?

**Keep it if** A is preferred for seeing in at least 15 of 20 (by chance: 2 %), and does not hold worse in 15 of 20 or more. **Drop it if** B is preferred in more than half.
Between the two: 20 more, once.

Also, without a person: A without the judge, and A without whitening. They show which part does the work. Of the direct links 10 % are hidden: how often does the search
still connect their two ends in 2 or 3 steps, against random pairs with equally common ends?

About 130 questions for 600 candidate chains (at most 1,800 joints at 25 for each question, 600 wholes at 10), and those for B.

## 7. Order of work

| Step | Makes | Done when |
|---|---|---|
| 1 | `causality.py`: direct and derived links apart (done) | its test; old and new `what` agree on direct links |
| 2 | `chains.py from, to, between` (done) | equal to a full search on a small matrix; no concept twice; `to` mirrors `from` |
| 3 | judge with joints and controls | controls get clearly less than real chains |
| 4 | the blind test of 20 pairs | **a decision: go on or stop** |
| 5 | `loops`, `surprise` | each loop once, signs right |
| 6 | `generate.py --chain`, and one film | somebody wants to see it |

Steps 1 to 4 are the whole risk. Nothing of 5 and 6 is built before the decision.

## What a trial of the search showed

A small trial on the direct links that exist now (635 by hand, 10,805 by the model), without a judge, four steps, `white` 0 or 0.5. All twelve traces took less than 0.05 s together.

| Chain | |
|---|---|
| curiosity > discovery > knowledge > wisdom > truth | holds, but obvious |
| snow > snowflake > winter > hibernation > survive | snowflakes do not cause winter: association, not cause |
| rain > puddle > reflection > vanity > pride | a `turn`, and a film |
| bell > ring > marriage > family > love | a `turn`, and a film |
| curiosity > learn > wisdom > lead > poison | the change of meaning that the judge must find |

So search is cheap, and judging is the work.

**The assumption is not met yet.** Only 1,245 of the 5,130 concepts are caused by anything, so `to` finds little and chains run into the same few ends. The kinds other than `causes`
have about 100 links in all. The best remedy is to ask the model from the other end too: "what causes X directly?"

## What can go wrong

- **The judge is the model that filled the matrix**, and may like its own mistakes. The controls and the person in step 4 guard against it; another model as judge would be better.
- **Association passes for cause** (snowflake > winter). The question must say "directly brings about", with a counterexample.
- **Prejudice.** Chains about people, peoples, illness or belief can sound like facts. They are never made into a film without a person reading them.
- **A changed `concepts.txt`** makes all indices wrong. `chains.py` reads names and not the packed file, and `joints.jsonl` keeps names, not numbers.
