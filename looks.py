"""The character of a subject, and what follows from it: how light and how colorful a film is, and its letters.      python3 looks.py      lists and checks

The writer of the story names the character ("character" in the story) and chooses colors and a font within it; unfit() measures whether they keep to it.
"""
import subprocess

import colors

# background: dark, light or any; chroma: the least and greatest of main and accent in Oklab (grey 0, a pure sRGB red .26); an example: background, main, accent
CHARACTERS = {
    "serious": dict(about="science, technology, history, politics, illness, conflict", background="dark", chroma=(0, .24), look="light in the dark, one warm or cool highlight",
                    fonts=("Inter", "Roboto Slab", "PT Serif"), example="081217,1C8C93,FFB25A"),
    "light": dict(about="everyday life, travel, gardens, hobbies, good news, friendly explanations", background="light", chroma=(.05, .22), look="daylight: a bright, airy background with fresh colors",
                  fonts=("Lato", "Cabin", "Comfortaa"), example="F3FAF6,2E9C86,D9552B"),
    "comic": dict(about="jokes, absurd facts, parody, human foolishness", background="any", chroma=(.14, .40), look="cheesy on purpose: loud colors that should not go together, and do",
                  fonts=("Lobster Two", "Comic Neue"), example="FFE94D,1F9E4A,E0218A"),
    "children": dict(about="made for children: animals, why-questions, fairy tales", background="light", chroma=(.13, .40), look="saturated, clear colors as in a paint box, on a light background",
                     fonts=("Comic Neue", "Andika", "Comfortaa"), example="FFF8DC,1E7FE0,E8372C"),
    "fine": dict(about="fine art, fine dining, wine, design, poetry, classical music", background="any", chroma=(0, .11), look="little stimulation: muted colors near grey, much rest, like linen, stone or a dim gallery",
                 fonts=("EB Garamond", "Linux Libertine O"), example="F4F1EA,6F7F78,9A5B2E"),
}
FONTS = {
    "Inter": "neutral, modern", "Roboto Slab": "sturdy: engineering, industry", "PT Serif": "like a newspaper: history, society", "Lato": "friendly, clear", "Cabin": "warm, hand-drawn proportions",
    "Comfortaa": "round, soft", "Lobster Two": "a swinging sign over a diner", "Comic Neue": "a tidy comic strip", "Andika": "made for those who learn to read",
    "EB Garamond": "a fine old book", "Linux Libertine O": "quiet, classical",
}


def installed(font):
    return font in subprocess.run(["fc-match", "-f", "%{family}", font], capture_output=True, text=True).stdout.split(",")


def chroma(h):
    _, a, b = colors.oklab(h)
    return (a * a + b * b) ** .5


def unfit(character, given):
    """What in these colors does not keep to the character"""
    if character not in CHARACTERS:
        return [f"character is one of {', '.join(CHARACTERS)}"]
    k, c = CHARACTERS[character], colors.scheme(given)
    dark, (low, high), out = colors.luminance(c["background"]) < .18, k["chroma"], []
    if k["background"] != "any" and dark != (k["background"] == "dark"):
        out.append(f"colors: a film of the character '{character}' has a {k['background']} background")
    given = {**c, **(given if isinstance(given, dict) else {})}
    for role in ("main", "accent"):
        x = chroma(given[role])
        if not low <= x <= high:
            out.append(f"colors: {role} {given[role]} is too {'pale' if x < low else 'colorful'} for the character '{character}' (chroma {x:.2f}; it should be {low} to {high}; example: {k['example']})")
    return out


def task():
    rows = [f"""    {n}: {k['about']}. {k['look']}. Background {k['background']}, for example {k['example']} (background, main, accent). Fonts: {', '.join(k['fonts'])}""" for n, k in CHARACTERS.items()]
    return ("- \"character\": what kind of subject it is and for whom, one of these. It leads the colors, the letters and the MOOD in numbers (\"fine\" and quiet subjects keep\n"
            "  \"energy\" under 0.5):\n" + "\n".join(rows) + "\n- \"font\": one of the fonts of that character: " + "; ".join(f"{k}, {v}" for k, v in FONTS.items()) + ".")


if __name__ == "__main__":
    for name, k in CHARACTERS.items():
        b, m, a = k["example"].split(",")
        bad = unfit(name, dict(background=b, main=m, accent=a)) + colors.wrong(k["example"]) + [f"font {f} is not installed" for f in k["fonts"] if not installed(f)]
        print(f"{name:9} main {chroma(m):.2f} accent {chroma(a):.2f} of {k['chroma']}  {', '.join(k['fonts'])}  {bad or 'ok'}")
        assert not bad and set(k["fonts"]) <= set(FONTS)
    for name in colors.SCHEMES:
        assert not unfit("serious", name), unfit("serious", name)
    assert unfit("fine", "FFE94D,1F9E4A,E0218A") and unfit("children", "F4F1EA,6F7F78,9A5B2E") and unfit("light", "deep-water") and unfit("sad", "dawn")
    print("all right")
