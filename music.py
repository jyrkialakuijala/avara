"""Ambient music for a film, by pajupilli's ambient synthesizer, from what the story feels and what moves in the picture.

  python3 music.py films/NAME [measure] [guide] [lights] [zooms] [solos] [strikes] [render] [mix]      these steps; without any: all eight

  measure   what moves in the picture, and where: work/moves.npz       (as picture_guidance.py of alasin-slide-deck)
  guide     work/guidance.txt, in the language of pajupilli/ambient/GUIDANCE.md
  lights    work/lights.txt: the lights of the picture as notes, each color its own instrument (lights.py)
  strikes   work/strikes.txt: what is struck in the pictures (ticks.py): wood blocks, agogo, cowbell, claves ..., all played by pajupilli
  zooms     work/zooms.f32: what the music does while the camera zooms (zooms.py)
  solos     work/solos.txt: a phrase of one player in the longer pauses of the speaker (solos.py)
  render    work/music.wav, by a copy of the synthesizer (engine/build.sh) whose players keep out of the speaker's way in time and frequency
            and play the lights, the solos and the zooms; without that copy, by pajupilli's own, without these; the level follows the energy some dB more than the synthesizer's own
  mix       work/mix.wav: the music is a little lower, by a slow hand, while somebody speaks
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import wave

import numpy as np

import elements
import film as films
import heard
import lights
import solos
import ticks
import zooms

HERE = os.path.dirname(os.path.abspath(__file__))
AMBIENT, OURS = os.path.expanduser("~/pajupilli/ambient/"), os.path.join(HERE, "engine", "built", "")
FRAME, STEP = 1 / 12, .25            # s between the two frames of a measurement, and between measurements
SMOOTH = .5                          # s, leaky integrator, run in both directions
SIZE, CELLS = (320, 180), (32, 18)
QUICK = .15, .45                     # the part of its light that a pixel gets or loses in FRAME: slow, fast
STILL = .0005                        # what a light that stands still counts for the place
CONTRAST = 3                         # the strongest of the four kinds of movement takes nearly all
BUILD, FALL = 12.0, 8.0              # s, to the culmination and down from it
EARLY = .8                           # s before somebody speaks the players become calm
RIDE, RIDE_SECS = 3.0, .9            # dB, s: a slow hand on the fader
SQUEEZE, REACH, DEEP = 2.5, .40, 30.0  # dB, s, dB: a small compressor, never more than SQUEEZE; it looks ahead as engine/speech.mjs does
CALM = .55                           # while somebody speaks, so much of the energy, the brightness, the new notes and the grains is left out
LEAN, GRAINY = .8, .35               # octaves, 0 .. 1: how far the number and the length of what is seen lead (elements.py)
SPAN = 6.0                           # dB between the soloist alone and everybody, on top of the synthesizer's own 9
STRUCK, PLAYED = -4.0, -27.0          # dB: a full strike beside the loudness of the speech (over 0.05 s; where the voice sounds the engine takes up to 8 dB more), and how the engine plays it
BELOW = 12.0                         # the music is so many dB (loudness units) below the speech, before the compressor


def ramp(x, a, b):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def smooth(x, step, length):
    keep = np.exp(-step / length)
    for _ in range(2):
        y, out = x[0], np.empty_like(x)
        for n, v in enumerate(x):
            y = out[n] = keep * y + (1 - keep) * v
        x = out[::-1]
    return x


def measure(folder, work):
    film = films.Film(folder)
    film.flashes = []                    # (of the last time; they are made after this)
    ink = np.dot(film.pal["background"], (.2126, .7152, .0722))

    def light(t, still):
        s = films.surface(film, t, SIZE[1], still=still, named=False)
        x = np.frombuffer(s.get_data(), np.uint8).reshape(SIZE[1], -1, 4)[:, :SIZE[0]]
        return np.abs(sum(x[..., k] * np.float32(w / 255) for k, w in enumerate((.0722, .7152, .2126))) - np.float32(ink))
    times = np.arange(0, film.total - FRAME, STEP)
    rows, seen = [], []
    told = begun = time.time()
    for n, t in enumerate(times):
        a, b = light(t, t), light(t + FRAME, t)              # the camera stands still, so that a zoom is not taken for moving lights
        seen.append(elements.count(a))
        b = b / max(.5, min(2, float((a * b).sum() / max(1e-9, (a * a).sum()))))
        top, change = np.maximum(a, b), np.abs(b - a)
        quick = ramp(change / np.maximum(.1, top), *QUICK)
        cells = (change * top + STILL * top).reshape(CELLS[1], SIZE[1] // CELLS[1], CELLS[0], SIZE[0] // CELLS[0]).mean((1, 3))
        zoom = abs(film.camera(t + FRAME) - film.camera(t)) / FRAME
        rows.append([(change * top * quick).mean(), (change * top * (1 - quick)).mean(), zoom, *cells.ravel()])
        if time.time() - told > 60 or n + 1 == len(times):
            told = time.time()
            print(f"measured {n + 1}/{len(times)}, {told - begun:.0f} s used, about {(told - begun) / (n + 1) * (len(times) - n - 1):.0f} s left", flush=True)
    np.savez(os.path.join(work, "moves.npz"), times=times, rows=np.array(rows).T, elements=np.array(seen).T)


def guide(folder, work):
    kept = np.load(os.path.join(work, "moves.npz"))
    times = kept["times"]
    fast, slow, zoom, *cells = (smooth(x, STEP, SMOOTH) for x in kept["rows"])
    film = films.Film(folder)
    if abs(times[-1] - film.total) > 1:
        raise SystemExit("work/moves.npz is of another version of the film: run the step 'measure' again")
    some, scenes, peak = film.story["scenes"], film.scenes, film.peak

    def seen(x):                     # by the ear's ratios; the ends of the range from this film's own distribution
        x = np.log(x + 1e-7)
        return ramp(x, *np.quantile(x[times < scenes[-1]["end"]], (.25, .95)))
    camera = ramp(np.log(zoom + 1e-6), np.log(.12), np.log(.7))
    sparks, drift = seen(fast) * (1 - .5 * camera), seen(slow)
    drift *= 1 - sparks
    calm = (1 - sparks) * (1 - drift) * (1 - camera)
    parts = [x ** CONTRAST for x in (sparks, drift, camera, calm)]
    sparks, drift, camera, calm = (x / (sum(parts) + 1e-9) for x in parts)

    # the feelings of the story: held in the middle of a scene, moving from one to the next
    at = [0.0] + [x for s in scenes for x in (s["start"] + .3 * (s["end"] - s["start"]), s["start"] + .8 * (s["end"] - s["start"]))]
    feel = {k: np.interp(times, at, [some[0].get(k, .3)] + [s.get(k, .3) for s in some for _ in (0, 1)]) for k in ("tension", "energy", "brightness")}
    near = np.zeros_like(times)      # after a zoom in: consonant and calm (1); after one out: more tension and detail (-1)
    for a, b, way, *_ in zooms.plan_zooms(film.story, film.plan, films.LEAVE, films.ARRIVE):
        near -= way * ramp(times, a, b) * np.where(times > b, np.exp(-(times - b) / 5), 1)
    speaks = np.zeros_like(times)
    for p in film.plan["pieces"]:
        speaks[(times > p["start"] - EARLY) & (times < p["end"] + .1)] = 1
    speaks = smooth(speaks, STEP, .3)
    alone = np.zeros_like(times)     # a longer pause: one player comes forward (solos.py), the others leave it room
    for a, b, _ in solos.pauses(film.plan):
        alone[(times > a) & (times < b - .2)] = 1
    alone = smooth(alone, STEP, .3)
    great = np.where(times < peak, ramp(times, peak - BUILD, peak), 1 - ramp(times, peak, peak + FALL)) ** 1.5
    # many things: the ensemble; very few: a solo; short and small ones: grains
    kept = elements.read(folder)
    crowd, small = (2 * x - 1 for x in kept[1:]) if kept else (np.zeros_like(times),) * 2                 # -1 .. 1
    alone *= 1 - .6 * np.maximum(crowd, 0)
    begun = ramp(times, 3, 14)       # the soloist alone at the start
    lively = sparks + camera + .6 * drift + .25 * calm
    lively = lively * 2 ** (LEAN * crowd) + .25 * np.maximum(crowd, 0)
    energy = begun * lively * (.25 + .75 * feel["energy"]) * (1 - CALM * speaks) * (1 - .3 * alone) * .8
    after = times > peak
    energy = np.clip(np.maximum(energy, .92 * great), .02, .66 + .26 * great)      # only the culmination has everybody
    tension = np.maximum(feel["tension"] * (.75 + .25 * (1 - calm)), great)
    tension = np.where(after, np.maximum(great, feel["tension"] * .6), tension)
    tension = np.where(great > 0, tension, np.clip(tension * (1 - .6 * np.maximum(near, 0)) + .22 * np.maximum(-near, 0), 0, 1))
    lines = dict(tension=tension,
                 brightness=np.maximum(np.clip(feel["brightness"] * (.6 + .6 * sparks + .3 * camera) * (1 - CALM * speaks), 0, .8), .92 * great),
                 electronic=np.clip(.12 + .25 * feel["tension"] * (1 - great), 0, .4),
                 grains=np.clip((sparks * 2 ** (LEAN * small) + GRAINY * np.maximum(small, 0)) * (1 - 1.3 * CALM * speaks) * (1 - .5 * alone) * (1 - great) + .3 * great, 0, 1),
                 motion=np.maximum(.05 + (.8 * camera + .3 * sparks * feel["energy"]) * (1 - CALM * speaks), .9 * great),
                 solo=1 - energy)
    light = np.array(cells) + 1e-7
    light = (light / light.max(0)) ** 3
    light /= light.sum(0)
    h, x = (v.ravel() for v in np.meshgrid(1 - (np.arange(CELLS[1]) + .5) / CELLS[1], (np.arange(CELLS[0]) + .5) / CELLS[0], indexing="ij"))
    side, height = x @ light, h @ light
    lines.update(side=side, height=height, spread=np.sqrt(np.clip(6 * (x ** 2 @ light - side ** 2 + h ** 2 @ light - height ** 2), 0, 1)))

    every = max(.5, film.total / 440)
    names = {s["start"]: f"# scene {n + 1}: {k['picture']}" for n, (s, k) in enumerate(zip(scenes, some))}
    fixed = sorted({0.0, peak, round(film.total, 2), *names})
    cues = [a + (b - a) * k / m for a, b in zip(fixed, fixed[1:]) for m in [max(1, round((b - a) / every))] for k in range(m)] + [fixed[-1]]
    out = []
    for t in cues:
        now = {k: float(np.interp(t, times, v)) for k, v in lines.items()}
        if t == peak:
            now.update(solo=0, tension=1)
            out.append("# CULMINATION")
        elif t in names:
            out.append(names[t])
        out.append(f"{t:.2f} " + ",".join(f"{k}={min(1, max(0, v)):.2f}" for k, v in now.items()))
    open(os.path.join(work, "guidance.txt"), "w").write("\n".join(out) + "\n")
    print(f"guidance: {len(cues)} cues, one every {every:.2f} s, culmination at {peak:.1f} s")


def stale():
    """Was engine/built made from other sources than those in engine/? (build.sh writes the stamp)"""
    here, stamp = os.path.join(HERE, "engine"), OURS + "stamp"
    now = hashlib.sha256(b"".join(open(os.path.join(here, n), "rb").read() for n in ("patch.py", "percussion.py", "speech.mjs", "onsets.mjs", "instruments.mjs", "strikes.mjs"))).hexdigest()
    return not os.path.exists(stamp) or open(stamp).read().strip() != now


def samples(path):
    with wave.open(path) as f:
        return f.getparams(), np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, f.getnchannels()) / 32768


def render(folder, work, story):
    raw, text = os.path.join(work, "music-raw.wav"), os.path.join(work, "guidance.txt")
    if not os.path.exists(OURS + "check.mjs"):
        made = subprocess.run([os.path.join(HERE, "engine", "build.sh")], capture_output=True, text=True)
        if made.returncode:
            print("WARNING: no room for the speaker and no notes for the lights and solos, engine/build.sh failed:", (made.stdout + made.stderr)[-400:], flush=True)
    ours, more = os.path.exists(OURS + "check.mjs"), []
    if ours and stale():                                     # (not built again by itself: other films may be using it now)
        print("WARNING: engine/built is older than its sources in engine/: run engine/build.sh", flush=True)
    if ours:
        climbs = "levels.py" in open(OURS + "speech.mjs").read()      # (an engine built before there were levels does not know their rows)
        if not climbs and os.path.exists(os.path.join(work, "levels.txt")):
            print("WARNING: engine/built does not know levels yet, they stay silent: run engine/build.sh", flush=True)
        notes = [x for n in ("lights.txt", "solos.txt", "strike-notes.txt", *["levels.txt"] * climbs) if os.path.exists(os.path.join(work, n)) for x in open(os.path.join(work, n))]
        open(os.path.join(work, "notes.txt"), "w").writelines(sorted(notes, key=lambda x: float(x.split()[0])))
        more = [f"-{k}={os.path.join(work, n)}" for k, n in (("speech", "narration.wav"), ("lights", "notes.txt"), ("zooms", "zooms.f32")) if os.path.exists(os.path.join(work, n))]
    call = ["node", (OURS if ours else AMBIENT) + "check.mjs", *more, f"-guide={text}", f"-seed={story.get('seed', 1)}", f"-soloist={story.get('soloist', 1)}"]
    runs, score, both = [(raw, [])], os.path.join(work, "strikes.txt"), os.path.join(work, "music-raw-struck.wav")
    if ours and os.path.exists(score):
        runs.append((both, [f"-strikes={score}"]))           # the same music with the strikes, at the same time: what is more in it are the strikes in their room
    jobs = [subprocess.Popen([*call, *also, f"-wav={path}"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) for path, also in runs]
    said = [job.communicate()[1] for job in jobs]
    for job, err, (path, _) in zip(jobs, said, runs):
        if job.returncode or not os.path.exists(path):
            raise SystemExit("pajupilli ambient: " + next((x for x in err.splitlines() if x.startswith("Error:")), err[-600:]))
    struck = os.path.join(work, "strikes.wav")
    if len(runs) > 1:
        (kind, a), (_, b) = samples(raw), samples(both)
        with wave.open(struck, "wb") as f:
            f.setparams(kind)
            f.writeframes(np.clip(np.round((b - a) * 32768), -32768, 32767).astype("<i2").tobytes())
        os.remove(both)
    elif os.path.exists(struck):
        os.remove(struck)
    cues = [(float(m[1]), 1 - float(m[2])) for m in re.finditer(r"^([\d.]+) .*\bsolo=([\d.]+)", open(text).read(), re.M)]
    with wave.open(raw) as f:
        shape = f.getparams()
        x = np.frombuffer(f.readframes(shape.nframes), "<i2").reshape(-1, shape.nchannels) / 32768
    t = np.arange(0, len(x) / shape.framerate + .01, .01)
    gain = smooth(SPAN * (np.interp(t, *zip(*cues)) - 1), .01, .5)
    x = x * 10 ** (np.interp(np.arange(len(x)) / shape.framerate, t, gain) / 20)[:, None]
    x *= .89 / max(np.abs(x).max(), 1e-9)                    # (silence stays silence)
    with wave.open(os.path.join(work, "music.wav"), "wb") as f:
        f.setparams(shape)
        f.writeframes(np.round(x * 32767).astype("<i2").tobytes())
    print(f"music: {len(x) / shape.framerate:.1f} s")


def loudness(path):
    text = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"^\s*I:\s*(-?[\d.]+) LUFS", text, re.M)[-1])


def ride(speech, music, path):
    """The players make the room (engine/patch.py). Here is only the rest: a slow hand on the fader, RIDE dB lower while somebody speaks, there and
    back in about RIDE_SECS s, which does not follow the gaps between words; and a compressor of at most SQUEEZE dB, keyed by the voice's level
    after a grayscale dilation into the past with a parabola (DEEP dB at REACH s)."""
    shape, voice = samples(speech)
    kind, x = samples(music)
    n = shape.framerate // 100
    level = np.sqrt(np.add.reduceat((voice ** 2).mean(1), np.arange(0, len(voice), n)) / n)
    k = round(RIDE_SECS * 100)
    on = (level > level.max() * .02).astype(float)
    on = np.lib.stride_tricks.sliding_window_view(np.pad(on, k), 2 * k + 1).max(1)               # (from RIDE_SECS before to as much after)
    hann = np.hanning(k + 2)
    soft = np.convolve(np.pad(on, k, mode="edge"), hann / hann.sum(), "same")[k:-k]
    m = round(REACH * 100)
    db = 20 * np.log10(level / np.quantile(level[level > level.max() * .02], .8) + 1e-6)
    db = (np.lib.stride_tricks.sliding_window_view(np.pad(db, (0, m), constant_values=-120), m + 1) - DEEP * (np.arange(m + 1) / m) ** 2).max(1)
    want, much, now = np.clip((db + DEEP) / DEEP, 0, 1), np.zeros(len(db)), 0.0
    for i, w in enumerate(want):                                     # (a leaky integrator: down in 0.10 s, back in 0.60 s)
        now += (w - now) * (1 - np.exp(-.01 / (.10 if w > now else .60)))
        much[i] = now
    down = RIDE * soft + SQUEEZE * much
    x = x * 10 ** (-np.interp(np.arange(len(x)) / kind.framerate, np.arange(len(down)) / 100, down, right=0) / 20)[:, None]
    with wave.open(path, "wb") as f:
        f.setparams(kind)
        f.writeframes(np.round(x * 32767).astype("<i2").tobytes())


def mix(folder, work):
    speech, music, out = (os.path.join(work, n) for n in ("speech48.wav", "music.wav", "mix.wav"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(work, "narration.wav"), "-ar", "48000", "-ac", "2", speech], check=True)
    gain = loudness(speech) - BELOW - loudness(music)
    # the chain of SPATIAL_VIDEO_AMBIENCE.md; then the whole at -16 LUFS, with one gain and no peak above -1.5 dB
    struck = os.path.join(work, "strikes.wav")               # they belong to what is seen: their level does not follow the music's, which is far down in a calm film
    also = ["-i", struck] if os.path.exists(struck) else []
    chain = (f"[1]volume={gain}dB,equalizer=f=1800:t=o:w=2.5:g=-6[quiet];"
             + (f"[2]volume={loudness(speech) + STRUCK - PLAYED}dB[struck];[0][quiet][struck]amix=inputs=3" if also else "[0][quiet]amix=inputs=2")
             + ":normalize=0:duration=longest[mix]")
    part, lead = out + ".part.wav", os.path.join(work, "music-ridden.wav")
    ride(speech, music, lead)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", speech, "-i", lead, *also, "-filter_complex", chain, "-map", "[mix]", "-c:a", "pcm_f32le", part], check=True)
    up = -16 - loudness(part)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", part, "-af", f"volume={up}dB,alimiter=limit=0.84:level=false:latency=true", "-c:a", "pcm_s16le", "-ar", "48000", out], check=True)
    os.remove(part)
    print(f"mix: music {gain:+.1f} dB, all {up:+.1f} dB, loudness {loudness(out):.1f} LUFS")


def begin(folder, work):
    """The pictures that show the sound hear only the voice now: the music does not exist yet"""
    heard.write(folder, music=False)
    measure(folder, work)


def finish(folder, work):
    mix(folder, work)
    heard.write(folder)                                      # now the pictures can show all of it


def main():
    folder, steps = sys.argv[1], sys.argv[2:] or ["measure", "guide", "lights", "zooms", "solos", "strikes", "render", "mix"]
    if set(steps) - {"measure", "guide", "lights", "zooms", "solos", "strikes", "render", "mix"}:
        raise SystemExit(__doc__)
    work = os.path.join(folder, "work")
    story = json.load(open(os.path.join(folder, "story.json"), encoding="utf-8"))
    for s in steps:
        dict(measure=lambda: begin(folder, work), guide=lambda: guide(folder, work), lights=lambda: lights.write(folder), zooms=lambda: zooms.write(folder), solos=lambda: solos.write(folder), strikes=lambda: ticks.write(folder), render=lambda: render(folder, work, story), mix=lambda: finish(folder, work))[s]()


if __name__ == "__main__":
    main()
