"""Color schemes. A scheme has eight roles; only background, main and accent must be given, the others are mixed from them.

  background  the dark (or light) space        field   quiet structures on it
  text        words, the brightest             steel   lines, edges, things that rest
  silver      secondary words                  main    the subject
  light       the subject, lit                 accent  the one highlight: sparks, the big word of a caption

  python3 colors.py                 lists the schemes with their contrast
"""
import json
import os

SCHEMES = {
    "alasin": dict(background="0C0E12", text="FFFFFF", silver="B4BCC8", steel="5B6472", field="1D2533", main="2B4BDB", light="8DA2FF", accent="F2B632"),
    "deep-water": dict(background="081217", text="F4FAF8", main="1C8C93", light="86E3D6", accent="FFB25A"),
    "ember": dict(background="140C0E", text="FFF7F0", main="B23A48", light="FF9E8A", accent="FFD166"),
    "forest": dict(background="0B120D", text="F6FAF2", main="3E8E5A", light="A5E0A8", accent="F4C95D"),
    "aurora": dict(background="0D0B18", text="F8F6FF", main="6A4BD8", light="B9A6FF", accent="5FE3B1"),
    "dawn": dict(background="1A1420", text="FFF8F3", main="C05A7A", light="FFB3B8", accent="FFC56B"),
}
ABOUT = {     # what each one looks like, for whoever chooses
    "alasin": "steel black, strong blue, brass: metal, machines, precision, night work",
    "deep-water": "blue-green black, teal, lamp orange: sea, depth, data, quiet thinking",
    "ember": "red-brown black, dark red, light gold: fire, blood, heat, conflict, old stories",
    "forest": "green black, leaf green, sun yellow: living things, growth, food, land",
    "aurora": "violet black, violet, sea green: sky, space, the strange, dreams, quantum things",
    "dawn": "plum black, rose, apricot: people, childhood, care, hope, beginnings",
}
ROLES = ("background", "text", "silver", "steel", "field", "main", "light", "accent")
NEEDED = {"text": 7.0, "silver": 4.5, "light": 4.5, "accent": 4.5}      # least contrast against the background (as in WCAG 2)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mix(a, b, t):
    a, b = (rgb(x) if isinstance(x, str) else x for x in (a, b))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def to_hex(c):
    return "".join(f"{round(255 * min(1, max(0, x))):02X}" for x in c)


def luminance(c):
    lin = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in (rgb(c) if isinstance(c, str) else c)]
    return .2126 * lin[0] + .7152 * lin[1] + .0722 * lin[2]


def contrast(a, b):
    x, y = sorted((luminance(a), luminance(b)))
    return (y + .05) / (x + .05)


def scheme(given):
    """given: a name, a JSON file or text with roles, or 'background,main,accent' in hexadecimal -> all eight roles"""
    if isinstance(given, str):
        if given in SCHEMES:
            given = SCHEMES[given]
        elif os.path.exists(given):
            given = json.load(open(given))
        elif given.lstrip().startswith("{"):
            given = json.loads(given)
        elif given.count(",") == 2:
            given = dict(zip(("background", "main", "accent"), given.split(",")))
        else:
            raise SystemExit(f"no color scheme '{given}': one of {', '.join(SCHEMES)}, a JSON file, or background,main,accent as RRGGBB")
    c = {}
    for k, v in given.items():
        v = v.strip().lstrip("#").upper()
        if k not in ROLES or len(v) != 6 or set(v) - set("0123456789ABCDEF"):
            raise SystemExit(f"color scheme: '{k}': '{v}' is not a role ({', '.join(ROLES)}) with a color RRGGBB")
        c[k] = v
    for k in ("background", "main", "accent"):
        if k not in c:
            raise SystemExit(f"color scheme: {k} is missing")
    b = c["background"]
    c.setdefault("text", "FFFFFF" if luminance(b) < .18 else "0C0E12")
    c.setdefault("light", to_hex(mix(c["main"], c["text"], .5 if luminance(b) < .18 else .25)))      # (on a light background more black would be mud)
    grey = mix(b, c["text"], .5)
    c.setdefault("silver", to_hex(mix(mix(b, c["text"], .72), c["main"], .10)))
    c.setdefault("steel", to_hex(mix(mix(b, c["text"], .36), c["main"], .15)))
    c.setdefault("field", to_hex(mix(mix(b, grey, .20), c["main"], .10)))
    for k, least in NEEDED.items():          # words must be readable: move the color towards white or black until they are
        far = "FFFFFF" if luminance(b) < .18 else "000000"
        for _ in range(40):
            if contrast(c[k], b) >= least:
                break
            c[k] = to_hex(mix(c[k], far, .08))
    return c


def oklab(h):
    r, g, b = (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in rgb(h))
    l, m, s = (x ** (1 / 3) for x in (.4122 * r + .5363 * g + .0515 * b, .2119 * r + .6807 * g + .1074 * b, .0883 * r + .2817 * g + .6300 * b))
    return .2105 * l + .7936 * m - .0041 * s, 1.9780 * l - 2.4286 * m + .4506 * s, .0259 * l + .7828 * m - .8087 * s


def wrong(given):
    """What is wrong with a color world, for people and for the model that chose it"""
    if not isinstance(given, (str, dict)):
        return ["colors: a name, or an object with background, main and accent"]
    try:
        c = scheme(given)
    except (SystemExit, AttributeError, ValueError) as e:
        return [f"colors: {e}"]
    out = []
    if .03 < luminance(c["background"]) < .6:
        out.append("colors: the background must be nearly black (or nearly white)")
    if contrast(c["main"], c["background"]) < 2.2:
        out.append("colors: main is too near to the background, it cannot be seen")
    if sum((x - y) ** 2 for x, y in zip(oklab(c["main"])[1:], oklab(c["accent"])[1:])) ** .5 < .10:
        out.append("colors: accent must be clearly another hue than main")
    return out


if __name__ == "__main__":
    for name in SCHEMES:
        c = scheme(name)
        print(f"{name:12}", " ".join(f"{k}=#{v}({contrast(v, c['background']):.1f})" for k, v in c.items()))
