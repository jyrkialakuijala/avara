"""Checks name_ideas.txt and writes NameIdeas.md: 25 suggestions, then all names with their good and bad sides.      python3 rank_names.py"""
PICKS = """musical-narrator lanternist chamber-film orrery room-for-words accompanist polite-orchestra light-organ one-take five-minutes-on tell-me-about docent
short-subject etude nocturne radio-lantern first-light long-view filmsmith kajo mousike guided-tour wren narrated-film grain-of-sand""".split()


def main():
    family, rows = None, []
    for line in open("name_ideas.txt", encoding="utf-8"):
        line = line.strip()
        if line.startswith("# "):
            family = line[2:]
        elif line:
            name, good, bad, score = line.split("|")
            rows.append((name, family, good, bad, int(score)))
    known = {r[0]: r for r in rows}
    families = {r[1] for r in rows}
    assert len(known) == len(rows), sorted({r[0] for r in rows if sum(q[0] == r[0] for q in rows) > 1})
    assert len(PICKS) == len(set(PICKS)) == 25 and set(PICKS) <= set(known), set(PICKS) - set(known)
    count = {f: sum(r[1] == f for r in rows) for f in families}
    print(len(rows), "names in", len(families), "families; uneven:", {f: n for f, n in count.items() if n != 20})
    print("picks from", len({known[p][1] for p in PICKS}), "families")
    with open("NameIdeas.md", "w", encoding="utf-8") as f:
        f.write("# Names considered for avara\n\nScores (1 .. 10) are one opinion. It has not been checked whether a name is free.\n\n## 25 different suggestions\n\n| name | family | good | bad | score |\n|---|---|---|---|---|\n")
        for p in PICKS:
            n, fam, good, bad, score = known[p]
            f.write(f"| **{n}** | {fam} | {good} | {bad} | {score} |\n")
        f.write("\n## All names\n")
        last = None
        for n, fam, good, bad, score in rows:
            if fam != last:
                f.write(f"\n### {fam}\n\n| name | good | bad | score |\n|---|---|---|---|\n")
                last = fam
            f.write(f"| {n} | {good} | {bad} | {score} |\n")


main()
