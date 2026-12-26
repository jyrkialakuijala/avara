"""Who decides the look of a film: its colors and its letters.      python3 color_world.py          what is known about the creator and the series
                                            python3 color_world.py test

The first of these that says something decides:
  1. the person who asks for the film:   --colors
  2. the series it belongs to:           --series NAME, series/NAME.json; the first film of a series makes that file
  3. the creator's own colors:           "colors" in the creator's preferences
  4. the subject, and this is the usual case: the writer of the story names its character (looks.py) and chooses colors and a font that suit it, within
     what the creator likes and avoids, and says why ("colors_why" in the story)
The font goes the same way: a series keeps it, a creator may fix it, else the subject decides.

The creator's preferences are a file that the creator writes, or an agent with the creator's consent: ~/.config/avara/creator.json, or the path in
AVARA_CREATOR. All of it is optional:
  {"colors": "ember",                      the same world for every film: a name from colors.py, or an object with background, main, accent
   "accent": "F2B632",                     or only the same highlight in every film: the topic decides the rest
   "palettes": {"serious": {...}, ...},    or one world for each character of looks.py: a family, in which the subject still decides how light and how colorful
   "font": "Lato",                         the same letters in every film (a name from looks.py)
   "likes": "dark blue, warm lamplight",   for the writer, in words
   "avoids": "neon, pure red"}
"likes" and "avoids" go to the writer of the story, which may be a service elsewhere; nothing else does.
"""
import json
import os
import re
import sys

import colors
import looks

HERE = os.path.dirname(os.path.abspath(__file__))
KNOWN = {"colors", "palettes", "accent", "font", "likes", "avoids"}
SERIES = {"colors", "font"}


def read(path, known):
    if not os.path.exists(path):
        return {}
    try:
        x = json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"{path}: not valid JSON: {e}")
    if not isinstance(x, dict) or set(x) - known:
        raise SystemExit(f"{path}: an object with some of: {', '.join(sorted(known))}")
    bad = colors.wrong(x["colors"]) if "colors" in x else []
    if "palettes" in x:
        if not isinstance(x["palettes"], dict) or set(x["palettes"]) - set(looks.CHARACTERS):
            bad.append(f"palettes: an object with some of {', '.join(looks.CHARACTERS)}")
        else:
            bad += [f"{k}: {e}" for k, v in x["palettes"].items() for e in colors.wrong(v) or looks.unfit(k, v)]
    if "accent" in x and not re.fullmatch(r"#?[0-9A-Fa-f]{6}", str(x["accent"])):
        bad.append("accent is a color RRGGBB")
    if x.get("font", "Inter") not in looks.FONTS:
        bad.append(f"font is one of {', '.join(looks.FONTS)}")
    bad += [f"{k} is a text" for k in ("likes", "avoids") if not isinstance(x.get(k, ""), str)]
    if bad:
        raise SystemExit(f"{path}: " + "; ".join(bad))
    return x


def creator():
    return read(os.path.expanduser(os.environ.get("AVARA_CREATOR") or "~/.config/avara/creator.json"), KNOWN)


def series_path(name):
    if not re.fullmatch(r"[a-z0-9-]+", name):
        raise SystemExit("--series NAME: small letters, digits and -")
    return os.path.join(HERE, "series", name + ".json")


def given(asked, series, who):
    """-> (colors, why), or (None, None) when the topic decides"""
    if asked:
        return asked, "asked for"
    if series:
        kept = read(series_path(series), SERIES)
        if "colors" in kept:
            return kept["colors"], f"the series '{series}'"
    if "colors" in who:
        return who["colors"], "the creator's own colors"
    return None, None


def task(who):
    """The part of the writer's task about colors, when the topic decides"""
    out = ["""- "colors": the color world of the film, from the subject, within what its character says. Think of what the subject looks like, or the light in which one
  would meet it: its material, place, hour or temperature; if it is abstract, its mood. Avoid the first cliche (not blue only because it is technology).
  An object of your own: {"background": "RRGGBB", "main": "RRGGBB", "accent": "RRGGBB"}. main is the subject, of middle lightness, easy to see on the
  background; accent is the one highlight, clearly another hue than main; on a light background accent is strong and rather dark, on a dark one light.
  For the character "serious" also one of these names will do:
""" + "\n".join(f"    {k}: {v}" for k, v in colors.ABOUT.items()) + """
- "colors_why": one short sentence that says why these colors suit this subject."""]
    if who.get("palettes"):
        out.append(f"  For {', '.join(who['palettes'])} this creator has colors of their own, which replace yours: choose the character with care.")
    if who.get("accent"):
        out.append(f"  The accent of this creator's films is always {who['accent'].lstrip('#')}: choose a background and a main color that go with it.")
    if who.get("likes"):
        out.append(f"  The creator likes: {who['likes']}. Follow it where it suits the subject.")
    if who.get("avoids"):
        out.append(f"  The creator does not want: {who['avoids']}. This is binding.")
    return "\n".join(out)


def font(series, who):
    """The font that is decided already, or None"""
    return (read(series_path(series), SERIES).get("font") if series else None) or who.get("font")


def finish(chosen, who, character=None):
    """The writer's choice -> colors for the story: the creator's palette for that character, or the choice with the creator's accent"""
    if character in who.get("palettes", {}):
        return who["palettes"][character]
    if not who.get("accent"):
        return chosen
    base = colors.scheme(chosen)
    return {"background": base["background"], "main": base["main"], "accent": who["accent"].lstrip("#").upper()}


def keep(series, chosen, letters="Inter"):
    """The first film of a series decides for the next ones"""
    path = series_path(series)
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump({"colors": chosen, "font": letters}, open(path, "w"), indent=1)
        print(f"series/{series}.json: the next films of this series have the same colors and letters")


def test():
    global HERE
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        HERE = d
        own = {"colors": "dawn"}
        assert given(None, None, {}) == (None, None)
        assert given(None, "rivers", own)[0] == "dawn"
        keep("rivers", "forest")
        keep("rivers", "ember")                                              # the first one stays
        assert given(None, "rivers", own)[0] == "forest" and given("ember", "rivers", own)[0] == "ember"
        path = os.path.join(d, "creator.json")
        for text, good in (('{"accent": "F2B632", "avoids": "neon"}', True), ('{"accent": "gold"}', False), ('{"colours": "dawn"}', False), ('{"colors": "mud"}', False), ("{", False)):
            open(path, "w").write(text)
            try:
                read(path, KNOWN)
                ok = True
            except SystemExit:
                ok = False
            assert ok == good, text
    assert finish("forest", {"accent": "#f2b632"})["accent"] == "F2B632" and finish("forest", {}) == "forest"
    assert "neon" in task({"avoids": "neon"}) and "binding" not in task({})
    assert font(None, {"font": "Lato"}) == "Lato" and font(None, {}) is None
    mine = {"palettes": {"fine": {"background": "15110E", "main": "70839C", "accent": "D8A56C"}}}
    assert finish("forest", mine, "fine")["main"] == "70839C" and finish("forest", mine, "serious") == "forest"
    assert set(colors.ABOUT) == set(colors.SCHEMES) and not any(colors.wrong(k) for k in colors.SCHEMES)
    assert colors.wrong({"background": "081217", "main": "1C8C93", "accent": "2A9AA0"}) and colors.wrong({"background": "888888", "main": "1C8C93", "accent": "FFB25A"})
    assert colors.wrong({"background": "081217", "main": "0A1A20", "accent": "FFB25A"}) and colors.wrong("nothing") and colors.wrong({"main": "1C8C93"}) and colors.wrong(5)
    print("all right")


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        test()
    elif len(sys.argv) > 1:
        raise SystemExit(__doc__)
    else:
        print("creator:", json.dumps(creator(), ensure_ascii=False) if creator() else "no preferences: the topic decides")
        folder = os.path.join(HERE, "series")
        for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            print("series", f[:-5] + ":", json.dumps(read(os.path.join(folder, f), SERIES)))
