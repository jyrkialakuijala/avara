"""Speaks the story with the local Kokoro model: work/narration.wav, work/narration.srt, work/timeline.json.

  ~/kokoro/kokoro/.venv/bin/python narrate.py films/NAME [--first]     --first: only the first piece, a quick test of the voice
Spoken pieces are kept in work/speech, so only changed text is spoken again.
"""
import hashlib
import json
import os
import re
import sys
import time

import numpy as np
import soundfile

import timeline

RATE = 24000
os.environ.setdefault("HF_HUB_OFFLINE", "1")          # the model is on this computer; nothing is asked from the network


def srt_time(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def subtitles(pieces):
    """A piece is shown sentence by sentence, each as long as its share of the letters"""
    out = []
    for p in pieces:
        parts = re.findall(r".+?(?:[.!?:]+(?=\s)|$)\s*", p["text"])
        total, at = sum(map(len, parts)), p["start"]
        for s in parts:
            d = (p["end"] - p["start"]) * len(s) / total
            out.append((at, at + d, s.strip()))
            at += d
    return "".join(f"{n}\n{srt_time(a)} --> {srt_time(b)}\n{s}\n\n" for n, (a, b, s) in enumerate(out, 1))


def main():
    folder = sys.argv[1]
    story = json.load(open(os.path.join(folder, "story.json"), encoding="utf-8"))       # (story.py checks it: that needs the pictures)
    voice, speed, say = story.get("voice", "bm_george"), story.get("speed", .92), story.get("pronounce", {})
    work = os.path.join(folder, "work")
    cache = os.path.join(work, "speech")
    os.makedirs(cache, exist_ok=True)
    pipe, sound = None, {}
    texts = [text for s in story["scenes"] for _, text in timeline.pieces(s["say"])]
    if "--first" in sys.argv:
        texts = texts[:1]
    told = begun = time.time()
    for n, text in enumerate(texts):
        key = hashlib.sha256(json.dumps([voice, speed, say, text]).encode()).hexdigest()[:16]
        path = os.path.join(cache, key + ".wav")
        if not os.path.exists(path):
            if pipe is None:
                import torch
                torch.set_num_threads(1)
                from kokoro import KPipeline
                pipe = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M")
            spoken = text
            if say:
                spoken = re.sub(r"\b(" + "|".join(map(re.escape, say)) + r")\b", lambda m: f"[{m[1]}](/{say[m[1]].strip('/')}/)", text)
            x = np.concatenate([np.asarray(r.audio) for r in pipe(spoken, voice=voice, speed=speed)])
            loud = np.flatnonzero(np.abs(x) > .004)          # cut the silence at both ends
            if not len(loud):
                raise SystemExit(f"Kokoro was silent for: {text}")
            x = x[max(0, loud[0] - RATE // 50):loud[-1] + RATE // 12]
            soundfile.write(path + ".part", x, RATE, format="WAV")
            os.replace(path + ".part", path)
        sound[text] = soundfile.read(path, dtype="float32")[0]
        if time.time() - told > 60 or n + 1 == len(texts):
            told = time.time()
            print(f"speech {n + 1}/{len(texts)}, {told - begun:.0f} s", flush=True)
    if "--first" in sys.argv:
        return print(path)
    plan = timeline.layout(story, lambda s: len(sound[s]) / RATE)
    mix = np.zeros(int(plan["total"] * RATE) + 1, "float32")
    for p in plan["pieces"]:
        i, x = int(p["start"] * RATE), sound[p["text"]]
        mix[i:i + len(x)] += x
    open(os.path.join(work, "narration.srt"), "w").write(subtitles(plan["pieces"]))
    soundfile.write(os.path.join(work, "narration.wav"), mix, RATE)
    json.dump(plan, open(os.path.join(work, "timeline.json"), "w"), indent=1)
    print(f"timeline: {plan['total']:.1f} s, the great moment at {plan['peak']:.1f} s")


if __name__ == "__main__":
    main()
