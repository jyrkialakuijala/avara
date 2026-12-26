"""The images of README.md, drawn by avara itself.      python3 docs/make_images.py      (from the project folder; about 10 s)"""
import os
import sys

import cairo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import colors
import film as films
import looks
import stage

OUT = os.path.dirname(os.path.abspath(__file__))
FILM = films.Film(os.path.join(os.path.dirname(OUT), "films", "ai-11-problems"))
HOME = FILM.pal


def grid(name, cells, across, height, gap=8, labels=()):
    """cells: [(time, color scheme or None, font)]"""
    wide, down = round(height * 16 / 9), -(-len(cells) // across)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, across * wide + (across - 1) * gap, down * height + (down - 1) * gap)
    c = cairo.Context(s)
    c.set_source_rgb(1, 1, 1)
    c.paint()
    for n, (t, scheme, *font) in enumerate(cells):
        stage.FONT = font[0] if font else "Inter"
        FILM.pal = stage.Palette(colors.scheme(scheme)) if scheme else HOME
        x, y = (n % across) * (wide + gap), n // across * (height + gap)
        c.set_source_surface(films.surface(FILM, t, height), x, y)
        c.rectangle(x, y, wide, height)
        c.fill()
        if labels:
            stage.words(c, FILM.pal, x + wide - 14, y + height - 14, labels[n], 15, "silver", align=1)
    FILM.pal = HOME
    s.write_to_png(os.path.join(OUT, name))


def at(scene, part):
    s = FILM.scenes[scene - 1]
    return s["start"] + part * (s["end"] - s["start"])


grid("banner.png", [(FILM.peak + 1.6, None)], 1, 675)
turn = FILM.scenes[2]["start"]                           # the camera leaves scene 2 for scene 3
grid("zoom.png", [(turn + d, None) for d in (-1.0, .5, 1.0, 2.9)], 4, 225)
grid("scenes.png", [(at(1, .6), None), (at(4, .75), None), (at(6, .45), None), (at(7, .6), None), (at(9, .75), None), (at(11, .75), None)], 2, 360)
grid("colors.png", [(at(3, .45), k) for k in colors.SCHEMES], 3, 225, labels=list(colors.SCHEMES))
grid("looks.png", [(at(n, p), k["example"], k["fonts"][0]) for k in looks.CHARACTERS.values() for n, p in ((4, .75), (6, .5), (13, .35))], 3, 225,
     labels=[x for k in looks.CHARACTERS for x in ("", "", k)])
