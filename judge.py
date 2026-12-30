"""Automatic judges of a film. Prints what is wrong; the exit code is 1 if something is.

  python3 judge.py films/NAME [words] [levels] [speech]      without any: all three

  words    no words of the pictures and captions leave the screen or cover each other, at 5 places in each scene
  levels   the music: is its loudest second at the great moment, how far is it below the speech while somebody speaks; and a note (not a mistake) if the voice
           covers a sound that means something: levels, a widening, a swap, a journey (ticks.py)
  speech   a check only, the voice is Kokoro's: Whisper listens to the speech alone and to the mix: the part of the words that it gets wrong, in both.
           Without faster-whisper or its model this check is left out
"""
import json
import os
import re
import sys
import wave

import numpy as np

WHISPER = "small"
HEARD = .4                           # s that a note needs to be heard before somebody speaks


def say_words(folder, work):
    import cairo
    import film as films
    import stage
    film, boxes, bad = films.Film(folder), [], []
    real = stage.words

    def note(c, pal, x, y, s, size, color="silver", a=1.0, bold=False, align=0.0, most=None, halo=False):
        if a > .35 and s:
            w = stage.width_of(c, s, size, bold)
            if most and w > most:
                size, w = size * most / w, most
            if size < 6.5:
                bad.append(f"{now:.1f} s: '{s}' is too small ({size:.1f})")
            x0, y0 = c.user_to_device(x - align * w, y - .74 * size)
            x1, y1 = c.user_to_device(x - align * w + w, y + .20 * size)
            boxes.append((x0, y0, x1, y1, s))
        real(c, pal, x, y, s, size, color, a, bold, align, most, halo)
    stage.words = films.words = note
    for n, s in enumerate(film.scenes):
        for f in (.2, .4, .6, .75, .9):
            now = s["start"] + f * (s["end"] - s["start"])
            boxes.clear()
            films.surface(film, now, stage.H)
            for i, a in enumerate(boxes):
                if a[0] < 4 or a[1] < 2 or a[2] > stage.W - 4 or a[3] > stage.H - 2:
                    bad.append(f"{now:.1f} s, scene {n + 1}: '{a[4]}' leaves the screen")
                for b in boxes[:i]:
                    if min(a[2], b[2]) - max(a[0], b[0]) > 1 and min(a[3], b[3]) - max(a[1], b[1]) > 1:
                        bad.append(f"{now:.1f} s, scene {n + 1}: '{a[4]}' covers '{b[4]}'")
    stage.words = films.words = real
    return sorted(set(bad))


def read(path):
    with wave.open(path) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, f.getnchannels()) / 32768
        return x, f.getframerate()


def covered(rows, pieces):
    """Notes about the runs of work/levels.txt that nobody can hear, since somebody speaks: all music is far below the voice then"""
    out, runs = [], {}
    for x in rows:
        runs.setdefault(x[7], set()).add(x[0])
    spoken = lambda t: any(p["start"] - .1 < t + HEARD and t < p["end"] for p in pieces)
    for times in sorted(map(sorted, runs.values())):
        n = sum(map(spoken, times))
        if n > len(times) / 2 or spoken(times[-1]):
            out.append(f"the voice covers {n} of {len(times)} steps of the sound at {times[0]:.1f} .. {times[-1]:.1f} s{', and its end' if spoken(times[-1]) else ''}: a [listen] in the story makes room")
    return out


def levels(folder, work):
    plan = json.load(open(os.path.join(work, "timeline.json")))
    music, rate = read(os.path.join(work, "music.wav"))
    n = len(music) // rate
    power = (music[:n * rate].reshape(n, -1) ** 2).mean(1)
    level = 10 * np.log10(power + 1e-12)
    top, bad = int(np.argmax(level)), []
    print(f"levels: loudest second {top} s, the great moment {plan['peak']:.1f} s; quietest to loudest tenth {np.quantile(level[4:-6], .1):.1f} .. {np.quantile(level[4:-6], .9):.1f} dB")
    if not -2 <= top - plan["peak"] <= 5:
        bad.append(f"the loudest second of the music ({top} s) is not at the great moment ({plan['peak']:.1f} s)")
    # the speech is in the mix unchanged but for one gain: what is left after taking it away is the music as it is heard
    out, rate = read(os.path.join(work, "mix.wav"))
    speech, _ = read(os.path.join(work, "speech48.wav"))
    m = min(len(out), len(speech))
    out, speech = out[:m].mean(1), speech[:m].mean(1)
    rest = out - speech * (out @ speech) / (speech @ speech)
    spoken = np.zeros(m, bool)
    for p in plan["pieces"]:
        spoken[int(p["start"] * rate):int(p["end"] * rate)] = True
    db = lambda x: 10 * np.log10((x ** 2).mean() + 1e-12)
    under, pause = db(out[spoken]) - db(rest[spoken]), db(rest[~spoken]) - db(rest[spoken])
    print(f"levels: the music is {under:.1f} dB below the speech while somebody speaks, and {pause:+.1f} dB louder in the pauses; peak of the mix {20 * np.log10(np.abs(out).max()):.1f} dB")
    path = os.path.join(work, "levels.txt")
    rows = [list(map(float, x.split())) for x in open(path)] if os.path.exists(path) else []
    for x in covered(rows, plan["pieces"]):
        print("NOTE " + x)
    if under < 14:
        bad.append(f"the music is only {under:.1f} dB below the speech")
    return bad


def plain(s):
    return re.findall(r"[a-z0-9']+", s.lower().replace("-", " "))


def errors(want, got):
    """Edit distance of words"""
    row = list(range(len(got) + 1))
    for i, a in enumerate(want, 1):
        last, row[0] = row[0], i
        for j, b in enumerate(got, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (a != b))
    return row[-1]


def speech(folder, work):
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(WHISPER, device="cpu", compute_type="int8", cpu_threads=1, local_files_only=True)
    except (ImportError, FileNotFoundError) as e:      # (a model that is not here is a FileNotFoundError, too)
        print(f"speech: not checked, Whisper is not installed ({type(e).__name__})", flush=True)
        return None
    plan = json.load(open(os.path.join(work, "timeline.json")))
    want = plain(" ".join(p["text"] for p in plan["pieces"]))
    found = {}
    for name in ("speech48.wav", "mix.wav"):
        got = plain(" ".join(s.text for s in model.transcribe(os.path.join(work, name), language="en", beam_size=1)[0]))
        found[name] = errors(want, got) / len(want)
        print(f"speech: Whisper gets {100 * found[name]:.1f} % of {len(want)} words wrong in {name}", flush=True)
    return ["the music makes words hard to understand"] if found["mix.wav"] > found["speech48.wav"] + .02 else []


def main():
    folder, which = sys.argv[1], sys.argv[2:] or ["words", "levels", "speech"]
    work, bad, done = os.path.join(folder, "work"), [], []
    for name in which:
        found = dict(words=say_words, levels=levels, speech=speech)[name](folder, work)
        if found is not None:            # None: this check could not be made
            bad, done = bad + found, done + [name]
    print("\n".join("WRONG " + b for b in bad) or ("nothing wrong: " + ", ".join(done) if done else "nothing was checked"))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
