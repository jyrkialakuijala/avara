"""A melody that a picture sings (songbirds.py): the same tune from every singer.      python3 song.py      tests

The picture says v.tick(count, x, y, "song-flute", height=song.height(semitones)); each whole number that count passes is a note (ticks.py finds the very time).
A strike or a light goes to the nearest note of the chord that sounds, and then nobody would know a tune again when the harmony has moved. A song has its exact
intervals instead, over the root of the chord that sounds when it begins; the engine holds that chord until the last note, and the lights go with it (engine/patch.py, as
for journey.py). All songs of one scene are one run: they answer each other in one harmony.

SCALE has no third and no seventh, so that it suits a major and a minor chord.
The rows are those of levels.py: time, instrument, semitones, side, loudness, brilliance, register + length (s; 0: it rings out), -(number of the run).
"""
SCALE = 0, 2, 5, 7, 12, 14, 17       # semitones over the root
LOW = .30                            # the height of the root in the picture; the top of SCALE is 1
# the number in engine.cc, its register (100: the root lies in 392 .. 784 Hz, 200: 196 .. 392, 300: 277 .. 554), dB, does it hold its notes
WHO = {"song-flute": (6, 100, 0.0, True), "song-clarinet": (3, 200, 0.0, True), "song-vibraphone": (12, 300, 0.0, False)}
KINDS = tuple(WHO)
LEVEL = 2.2                          # beside a strong light (measured: 43 of 50 notes are then the strongest pitch in the silence; at 1.0 31)
LONGEST = .85                        # s, a held note


def height(semitones):
    return LOW + (1 - LOW) * semitones / SCALE[-1]


def semitones(h):
    return min(SCALE, key=lambda s: abs(height(s) - h))


def runs(some):
    """[(time, count, side, height, kind, strength, name)], the name ending in the number of the scene -> a run for each scene"""
    out = {}
    for x in sorted(some):
        out.setdefault(x[6].split()[-1], []).append(x)
    return list(out.values())


def score(songs, first=1):
    out = []
    for number, run in enumerate(songs, first):
        for k, (t, _, side, h, kind, much, name) in enumerate(run):
            who, register, trim, holds = WHO[kind]
            following = next((x[0] for x in run[k + 1:] if x[6] == name), t + 9)
            held = max(.10, min(LONGEST, following - t + .02)) if holds else 0
            out.append((t, who, semitones(h), min(1, max(0, side)), LEVEL * min(1, much) ** .7 * 10 ** (trim / 20), .5, register + held, -number))
    return sorted(out)


def test():
    assert [semitones(height(s)) for s in SCALE] == list(SCALE) and height(SCALE[-1]) == 1
    tune = 0, 7, 14
    some = [(1 + 2 * b + .3 * k, k + 1, .5, height(s), kind, .9, f"{kind} {b} 1") for b, kind in enumerate(KINDS) for k, s in enumerate(tune)]
    rows = score(runs(some + [(30, 1, .5, height(5), KINDS[0], .9, "x 0 2")]), 4)
    assert [x[2] for x in rows] == [*tune * 3, 5] and {x[7] for x in rows[:9]} == {-4} and rows[9][7] == -5, "each singer has the same intervals, each scene its harmony"
    assert all(int(x[6]) // 100 * 100 == dict(w[:2] for w in WHO.values())[x[1]] for x in rows)
    assert abs(rows[0][6] - 100.32) < 1e-6 and rows[6][6] == 300, "winds hold a note until the next one, a vibraphone rings"
    print("song all right")


if __name__ == "__main__":
    test()
