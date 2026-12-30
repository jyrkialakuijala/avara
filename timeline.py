"""Lays the narration out in time. All times in seconds."""
import re

MARK = re.compile(r"\s*\[(beat|climax|listen)\]\s*")

OPENING = 3.0        # before the first scene
LEAD = 2.2           # silence at the start of a scene: the camera arrives
TAIL = 1.0           # silence at its end
PAUSE = dict(start=0.0, beat=.75, paragraph=1.2, listen=9.0)        # listen: nobody speaks while something moves and is heard (swap.py, journey.py)
BEFORE, AFTER = 1.3, 3.6         # silence on both sides of the great moment
CLOSING = 13.0       # the end card, after the last word
WORDS_PER_SECOND = 140 / 60


def pieces(say):
    """[(pause before: 'start', 'beat', 'paragraph', 'listen' or 'climax', text), ...]"""
    out, pause = [], "start"
    for p in re.split(r"\n\s*\n", say.strip()):
        parts = MARK.split(p.replace("\n", " "))       # text, mark, text, mark, ...
        for i, s in enumerate(parts):
            if i % 2:
                pause = "climax" if "climax" in (s, pause) else "listen" if "listen" in (s, pause) else "beat" if pause != "start" else pause
            elif s.strip():
                out.append((pause, s.strip()))
                pause = "beat"
        if pause not in ("climax", "listen"):
            pause = "paragraph"
    return out


def layout(story, duration_of=lambda s: len(s.split()) / WORDS_PER_SECOND):
    t, scenes, spoken, peak = OPENING, [], [], None
    for n, s in enumerate(story["scenes"]):
        begin, at, quiet = t, t + LEAD, None
        parts = pieces(s["say"])
        for pause, text in parts:
            if pause == "climax":
                peak = at + BEFORE
                at = peak + AFTER
            else:
                if pause == "listen":
                    quiet = [at, at + PAUSE[pause]]
                at += PAUSE[pause]
            d = duration_of(text)
            spoken.append(dict(start=at, end=at + d, text=text, scene=n))
            at += d
        if peak is None and "[climax]" in s["say"]:          # no words after it, perhaps a [beat]
            peak = at + BEFORE
            at = peak + AFTER
        if quiet is None and "[listen]" in s["say"]:         # the same
            quiet = [at, at + PAUSE["listen"]]
            at = quiet[1]
        t = at + TAIL
        scenes.append(dict(start=begin, end=t, **({"listen": quiet} if quiet else {})))
    return dict(scenes=scenes, pieces=spoken, peak=peak, total=t + CLOSING)


def test():
    for say in ("Now. [climax]", "Now. [climax] [beat]", "Now. [climax]\n\n[beat]", "Now. [climax] Then."):
        t = layout(dict(scenes=[dict(say="One two."), dict(say=say)]))
        assert t["peak"] and t["scenes"][1]["start"] < t["peak"] < t["total"], say
    assert layout(dict(scenes=[dict(say="One. [beat] Two.")]))["peak"] is None
    for say in ("[listen] One.", "One. [listen] Two.", "One.\n\n[listen]\n\nTwo.", "One. [beat] [listen] [beat] Two.", "One. [listen]", "One. [listen] Two. [climax] Three."):
        t = layout(dict(scenes=[dict(say=say)]))
        a, b = t["scenes"][0]["listen"]
        assert b - a == PAUSE["listen"] and t["scenes"][0]["start"] < a and b < t["scenes"][0]["end"], say
        assert all(p["end"] <= a + 1e-9 or p["start"] >= b - 1e-9 for p in t["pieces"]) and not any("[" in p["text"] for p in t["pieces"]), ("nobody speaks", say)
    assert "listen" not in layout(dict(scenes=[dict(say="One. [beat] Two.")]))["scenes"][0]
    print("timeline all right")


if __name__ == "__main__":
    test()
