"""Ranks the concepts of music_words.txt for priority and diversity: writes MusicWords.md and music_words.tsv.

Greedy choice (maximal marginal relevance): next comes the word with the highest priority less a penalty for each earlier word of the same family,
the same musical device, or a similar description. Earlier words are forgotten by a leaky integrator, so that a family may come back later.
"""
import re
import sys

COUNT = 1000
DEVICE = dict(R="rhythm", P="pitch", H="harmony", T="timbre", D="dynamics", X="texture", S="space", F="motif", Z="silence", U="tuning")
MEANS = dict(g="now", m="motif", e="engine")
FAMILY, KIND, ALIKE = 2.2, .55, 3.0        # penalties, in steps of priority
KEEP_FAMILY, KEEP_KIND = .97, .80          # what is left of a penalty after each further word
COMMON = set("a an and the of in on to one two its it is are with by from for that then each until after over under all no not into at as or other than "
             "note notes chord voice voices very more less low high soft softly short long slow slowly".split())


def main():
    rows, family, seen, bad = [], None, {}, []
    for n, line in enumerate(open("music_words.txt", encoding="utf-8"), 1):
        line = line.strip()
        if line.startswith("## "):
            family = line[3:]
        elif line and line[0] != "#":
            part = line.split("|")
            if len(part) != 4 or not re.fullmatch("[1-9]", part[1]) or part[2][0] not in DEVICE or part[2][1:] not in MEANS:
                bad.append(f"line {n}: {line}")
                continue
            word = part[0]
            if word in seen:
                bad.append(f"line {n}: '{word}' is in line {seen[word]} already")
                continue
            seen[word] = n
            rows.append(dict(word=word, p=int(part[1]), device=part[2][0], means=part[2][1], text=part[3], family=family,
                             bag=set(re.findall("[a-z]+", part[3].lower())) - COMMON))
    print(len(rows), "different words;", len(bad), "lines are wrong", *bad, sep="\n  ")
    if bad or len(rows) < COUNT:
        sys.exit(1)
    fam, kind, order = {}, {}, []
    for r in rows:
        r["near"] = 0.0
    while rows and len(order) < COUNT:
        best = max(rows, key=lambda r: r["p"] - FAMILY * fam.get(r["family"], 0) - KIND * kind.get(r["device"], 0) - ALIKE * r["near"])
        rows.remove(best)
        order.append(best)
        fam = {k: v * KEEP_FAMILY for k, v in fam.items()}
        kind = {k: v * KEEP_KIND for k, v in kind.items()}
        fam[best["family"]] = fam.get(best["family"], 0) + 1
        kind[best["device"]] = kind.get(best["device"], 0) + 1
        for r in rows:
            both = len(r["bag"] & best["bag"]) / max(1, len(r["bag"] | best["bag"]))
            r["near"] = max(r["near"], both)
    print(f"{len(rows)} words are left out, beyond the first {COUNT}:", ", ".join(sorted(r["word"] for r in rows)))
    with open("music_words.tsv", "w", encoding="utf-8") as f:
        f.write("rank\tword\tpriority\tdevice\tmeans\tfamily\tmusic\n")
        for n, r in enumerate(order, 1):
            f.write(f"{n}\t{r['word']}\t{r['p']}\t{DEVICE[r['device']]}\t{MEANS[r['means']]}\t{r['family']}\t{r['text']}\n")
    count = {m: sum(r["means"] == k for r in order) for k, m in MEANS.items()}
    top = order[:100]
    with open("MusicWords.md", "w", encoding="utf-8") as f:
        f.write(f"""# 1000 words and what the music does with them

Made by `rank_words.py` from `music_words.txt`: change that file, not this one. `music_words.tsv` is the same list for programs.

- **Rank**: priority and diversity together. Any first part of the list (20, 100, 300 words) is a varied set by itself.
- **P**: priority alone, 9 the highest: how often the concept carries a sentence, and how clearly its reflection is heard. A judgement, not a measurement.
- **Means**: `now` ({count['now']}): cues of the guidance language can come near to it today. `motif` ({count['motif']}): needs a function that plays chosen notes, chords or instruments.
  `engine` ({count['engine']}): needs new sound synthesis, tuning or timing.

Rules of use: the concept must be what the sentence is about; the word alone is not enough. The reflection sounds in the pause after the words, not under them.
Only soft held sounds that last longer than the pause (ocean, tide, climate) may go on under the next words: a compressor keyed by the voice makes the room.
The films are short (3 to 5 minutes), so there may be many. What comes back is made less intense each time (about 3 dB softer, fewer notes), not left out:
then it is variety and does not tire. "-like" intervals (third-like, fifth-like) are the nearest ones in the scale of the scene.

| Rank | Word | P | Device | Means | What happens in the music |
|---:|---|---:|---|---|---|
""")
        for n, r in enumerate(order, 1):
            f.write(f"| {n} | {r['word']} | {r['p']} | {DEVICE[r['device']]} | {MEANS[r['means']]} | {r['text']} |\n")
    print("means:", count, "| first 100:", len({r['family'] for r in top}), "families,", {DEVICE[k]: sum(r['device'] == k for r in top) for k in DEVICE},
          "mean priority", sum(r["p"] for r in top) / 100)
    print("\n".join(f"{n:3} {r['word']:14} {r['p']} {DEVICE[r['device']]:9}{MEANS[r['means']]:7}{r['text']}" for n, r in enumerate(order[:40], 1)))


if __name__ == "__main__":
    main()
