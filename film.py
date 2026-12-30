"""Draws a film: one unbroken camera move through nested pictures. Each picture shrinks to one light inside the next one ("out"), or
the next one grows out of one light in it ("in"). Only drawing: speech and music come from narrate.py and music.py.

  python3 film.py films/NAME --stills 10,60         PNG files into films/NAME/work/stills
  python3 film.py films/NAME --sheet                all scenes on one picture: work/sheet.png
  python3 film.py films/NAME --from 60 --to 70      a piece: work/piece.mp4
"""
import argparse
import importlib.util
import json
import math
import os
import re
import subprocess
import time

import cairo
import numpy as np

import automata
import colors
import fades
import looks
import pictures                      # (first: paper, stagehands and others build on it)
import clocks
import heard
import landing
import paper
import people
import places
import stage
import stagehands
import story as stories
import timeline
import weather
from rng import Rng
from stage import H, W, step, window, words

NEST = math.log(26)                  # how much larger each world is than the one inside it
ARRIVE, LEAVE = 2.7, .9              # s after the start, before the end of a scene: the camera rests between them
DRIFT = .06                          # it never stops: so much zoom in a scene
LEFT = 28                            # the captions


class Camera:
    """The logarithm of the width of the view, over time; a monotone cubic through keys (Fritsch and Butland), as in the film of Alasin"""

    def __init__(self, scenes, ways):
        g, keys = 0.0, [(0.0, -.55)]
        self.home = []
        for n, (s, way) in enumerate(zip(scenes, ways)):
            if n:
                g += NEST if way == "out" else -NEST
            self.home.append(g)
            on = ways[n + 1] if n + 1 < len(ways) else "out"
            d = DRIFT / 2 if on == "out" else -DRIFT / 2
            keys += [(s["start"] + (ARRIVE if n else 1.5), g - d), (s["end"] - LEAVE, g + d)]
        keys += [(scenes[-1]["end"] + 6, g + 3.4), (1e6, g + 3.6)]
        self.t, self.y = (np.array(x) for x in zip(*keys))
        h, d = np.diff(self.t), np.diff(self.y) / np.diff(self.t)
        self.m = np.zeros(len(self.t))
        for i in range(1, len(self.m) - 1):
            if d[i - 1] * d[i] > 0:
                a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
                self.m[i] = (a + b) / (a / d[i - 1] + b / d[i])

    def __call__(self, t):
        i = min(len(self.t) - 2, max(0, int(np.searchsorted(self.t, t, "right")) - 1))
        h = self.t[i + 1] - self.t[i]
        u = (t - self.t[i]) / h
        return float((1 + 2 * u) * (1 - u) ** 2 * self.y[i] + u * (1 - u) ** 2 * h * self.m[i]
                     + u * u * (3 - 2 * u) * self.y[i + 1] + u * u * (u - 1) * h * self.m[i + 1])


def load_more(folder):
    """A film may bring its own pictures"""
    path = os.path.join(folder, "pictures_more.py")
    if os.path.exists(path):
        spec = importlib.util.spec_from_file_location("pictures_more", path)
        more = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(more)
        pictures.PICTURES.update({k.__name__.lower(): k for k in vars(more).values() if isinstance(k, type) and issubclass(k, pictures.Picture) and k is not pictures.Picture})


class Film:
    def __init__(self, folder, draft=False):
        load_more(folder)
        self.folder = folder
        self.story, self.draft = stories.read(os.path.join(folder, "story.json")), draft
        path = os.path.join(folder, "work", "timeline.json")
        self.plan = json.load(open(path)) if os.path.exists(path) else timeline.layout(self.story)
        some = self.story["scenes"]
        if len(self.plan["scenes"]) != len(some):
            raise SystemExit("work/timeline.json is of another version of the story: run narrate.py")
        if not self.in_time():
            print("WARNING: work/timeline.json is older than the words or pauses of story.json, so scenes and words come at their old times: run narrate.py", flush=True)
        self.scenes, self.total, self.peak = self.plan["scenes"], self.plan["total"], self.plan["peak"]
        self.pal = stage.Palette(colors.scheme(self.story.get("colors", "deep-water")))
        stage.FONT = self.story.get("font", "Inter")
        if not looks.installed(stage.FONT):
            print(f"WARNING: the font {stage.FONT} is not installed, another one is used")
        self.ways = [s.get("camera", "out") for s in some]
        self.camera = Camera(self.scenes, self.ways)
        self.pictures = [pictures.PICTURES[s["picture"]](s.get("with") or {}, Rng(1000 + 17 * n)) for n, s in enumerate(some)]
        clocks.different_ticks(self.pictures, self.story["title"])
        self.heard = heard.Heard(folder)
        self.follow_words()
        self.look, self.audience = self.story.get("look", ""), people.audience(self.story)
        for p in self.pictures:
            p.audience = self.audience
        self.places = places.Places(self)
        self.crews = {n: stagehands.Crew(self, n) for n, s in enumerate(some) if any(s.get(k) and not fades.parts(s[k]) for k in ("exit", "enter"))}
        self.landings = {n + 1: landing.Landing(self, n, q.exit[8:], self.scenes[n]["start"] + q.begin + stagehands.lasting(q.exit) / q.fast, ARRIVE) for n, q in self.crews.items() if q.goes_on}
        self.fades = fades.Fades(self.story, self.scenes, self.pal, self.total)
        path = os.path.join(folder, "work", "flashes.json")          # (lights.py: the lights that come at once, and are struck in the music)
        kept = json.load(open(path)) if os.path.exists(path) else {}
        self.flashes = kept["flashes"] if abs(kept.get("total", -1) - self.total) < .01 else []
        r = Rng(5)
        self.dust = [(r.uniform(0, 6.283), r.uniform(0, 1), r.uniform(.3, 1)) for _ in range(170)]

    def in_time(self):
        """Would the story, with the spoken lengths in the timeline, be laid out in the same way again?"""
        pieces = self.plan.get("pieces", [])
        long = {p["text"]: p["end"] - p["start"] for p in pieces}
        now = timeline.layout(self.story, lambda s: long.get(s, 0.0))
        same = [p["text"] for p in now["pieces"]] == [p["text"] for p in pieces] and (now["peak"] is None) == (self.plan["peak"] is None)
        return same and all(abs(a - b) < .01 for a, b in zip([now["total"], now["peak"] or 0, *(p["start"] for p in now["pieces"])],
                                                              [self.plan["total"], self.plan["peak"] or 0, *(p["start"] for p in pieces)]))

    def follow_words(self):
        """The pictures that change with the narration learn how long they are seen, and when their words are spoken"""
        automata.WORDS[:] = [re.sub(r"\[[a-z]+\]", "", x["say"]) for x in self.story["scenes"]]
        for n, (p, plan) in enumerate(zip(self.pictures, self.scenes)):
            p.title, p.seconds = self.story["title"], plan["end"] - plan["start"]
            p.folder, p.heard, p.begins = self.folder, self.heard, plan["start"]
            p.peak = self.peak - plan["start"] if plan["start"] < self.peak < plan["end"] else None
            p.listen = [x - plan["start"] for x in plan["listen"]] if "listen" in plan else None
            pieces, p.cues, after = [x for x in self.plan.get("pieces", []) if x.get("scene") == n], [], 0.0
            kinds = self.story["scenes"][n].get("weather")
            p.weather = weather.Weather(kinds, weather.cued(kinds, pieces, plan["start"]), p.seconds, Rng(77 + n)) if kinds else None
            for shape in getattr(p, getattr(p, "said", "-"), [])[1:]:
                words = [w for w in re.findall(r"[a-z]{3,}", shape.lower())]
                spoken = [x["start"] + (x["end"] - x["start"]) * m.start() / max(1, len(x["text"])) - plan["start"]
                          for x in pieces for m in re.finditer(r"\b(" + "|".join(words or ["-"]) + ")", x["text"].lower())]
                spoken = [t for t in spoken if t > after]
                p.cues.append(spoken[0] if spoken else None)
                after = spoken[0] if spoken else after

    def middle(self, n):
        return self.places.middle(n, 320 if self.pictures[n].wide else 430)

    def frame(self, c, t, still=None, named=True):
        """still: the camera stands where it is at that time; named: with words"""
        when = t if still is None else still
        g = self.camera(when)
        c.set_source_rgb(*self.pal["background"])
        c.paint()
        n = max([i for i, s in enumerate(self.scenes) if when >= s["start"] - 1.0], default=0)
        s = self.scenes[n]
        # the picture before and the next one, as far as they are on the screen
        near = [m for m in (n - 1, n, n + 1) if 0 <= m < len(self.scenes) and abs(g - self.camera.home[m]) < NEST * 1.05
                and self.scenes[m]["start"] - 1.5 < when < self.scenes[m]["end"] + 4]
        mid = self.middle(n)
        if n and when < s["start"] + ARRIVE:
            mid = self.middle(n - 1) + (mid - self.middle(n - 1)) * step(when, s["start"] - 1.0, s["start"] + ARRIVE)
        now = when if still is None else t
        self.specks(c, g, mid, now)
        self.scatter(c, now)
        ending = t - self.scenes[-1]["end"]
        for m in sorted(near, key=lambda m: -self.camera.home[m]):
            self.picture(c, t, m, g, mid, named)
        self.places.veil(c, n, t)
        for q in self.landings.values():
            q.over(c, t)
        self.flash(c, now)
        if named and self.look == "paper":
            paper.cover(c, self.pal.dark)
        if named:
            self.captions(c, t)
        self.end(c, ending, named)
        cover, color = self.fades(t)
        if cover > 0:                                        # (for the measurement of the lights a fade is their going out, whatever its color)
            c.set_source_rgba(*(color if named else self.pal["background"]), cover)
            c.paint()
        if self.draft and named:
            words(c, self.pal, W - 8, 13, f"DRAFT  scene {n + 1}  {t:05.1f} s", 8, "steel", 1, align=1)

    @staticmethod
    def towards(z):
        """How far the view has moved from the middle of a picture (0) to its anchor (1) when it is enlarged z times. Linear in the width of
        the view, 1 / z: only so is it a zoom about one fixed point; linear in z, the smaller picture would slide away."""
        small = math.exp(-NEST)
        return 1 - (1 / z - small) / (1 - small)

    def picture(self, c, t, m, g, mid, named):
        """Picture m: how large it is, what of it is in the middle, and how much of its light is left"""
        z, scene, p = math.exp(self.camera.home[m] - g), self.scenes[m], self.pictures[m]
        cx = cy = 0.0
        a = 1.0
        if z > 1:                    # we are inside it, at the place of a smaller picture
            f = self.towards(z)
            cx, cy = p.anchor[0] * f, p.anchor[1] * f
            a = 1 - step(math.log(z), math.log(1.6), math.log(14))
        elif z < 1:                  # we are in a larger one, where this is one light
            outer = None
            for o in (m + 1, m - 1):
                if 0 <= o < len(self.pictures) and self.camera.home[o] > self.camera.home[m] and (outer is None or abs(o - m) == 1):
                    if abs(g - self.camera.home[o]) < NEST and (outer is None or o == m + 1 and g > self.camera.home[m] + .1 and t > scene["end"] - 2 or o == m - 1 and t < scene["start"] + 3):
                        outer = o
            if outer is not None:
                zo = math.exp(self.camera.home[outer] - g)
                f = self.towards(zo) if zo > 1 else 0
                ax, ay = self.pictures[outer].anchor
                # where its place in the outer picture is on the screen, as a shift of this one
                cx, cy = -(ax - ax * f) * zo / z, -(ay - ay * f) * zo / z
            a = step(math.log(z), math.log(.05), math.log(.32))
            if m == len(self.pictures) - 1 and t > scene["end"]:
                a, cy = step(math.log(z), math.log(.035), math.log(.2)), 60 * (1 - z) / z * step(t, scene["end"], scene["end"] + 5)
        s = self.story["scenes"][m]
        v = stage.View(c, self.pal, mid, H / 2, cx, cy, z, a, after=t - self.peak, energy=s.get("energy", .4), tension=s.get("tension", .3), named=named)
        self.heard.early = not named
        if a > .004:
            u = (t - scene["start"]) / (scene["end"] - scene["start"])
            flat = a < .995          # all of it fades as one
            if flat:
                c.push_group()
                v.a = 1.0
            self.places.set(m, v, t)
            at = t - scene["start"], min(1.2, max(-.2, u))
            show = (lambda: self.crews[m].draw(c, v, p, *at)) if m in self.crews else (lambda: self.paint(p, v, *at))
            if m in self.landings:
                self.landings[m].picture(c, v, t, show)
            else:
                show()
            if flat:
                c.pop_group_to_source()
                c.paint_with_alpha(a)
        if z < .5:                   # and this is the light
            x, y = v.p(0, 0)
            left = 1 - step(math.log(z), math.log(.1), math.log(.5))
            stay = 1 - step(t, scene["end"] + 3.5, scene["end"] + 6) if t > scene["end"] and m + 1 < len(self.pictures) else 1
            stage.glow(c, self.pal, x, y, 26, left * stay * .9)
            stage.glow(c, self.pal, x, y, 8, left * stay)

    def paint(self, p, v, t, u):
        """A picture with its weather, in the look of the film"""
        if self.look == "paper":
            v, t = paper.PaperView.of(v), math.floor(t * paper.RATE) / paper.RATE
        p.draw(v, t, u)
        if p.weather:
            p.weather.draw(v, t)

    def lit(self, t):
        """The flashes of this moment: (age, x, y, strength, color, number)"""
        for n, (begin, color, strength, way) in enumerate(self.flashes):
            age = t - begin
            if 0 <= age < 1.3:
                k = min(len(way) - 1.001, age * 30)
                x, y = pictures.between(way[int(k)], way[int(k) + 1], k % 1)
                yield age, x * W, y * H, strength, color, n

    def scatter(self, c, t):
        """Behind the pictures: a flash lights the surface at the back, and a little of the air (that light widens as by diffusion, the root of
        the time; what the surface gives back only goes out)"""
        for age, x, y, strength, color, n in self.lit(t):
            left = (1.0 if self.pal.dark else .6) * strength * (.5 * math.exp(-age / .12) + .5 * math.exp(-age / .42))
            stage.reflect(c, self.pal, x, y, 230, .42 * left, color)
            stage.scatter(c, self.pal, x, y, 80 + 80 * math.sqrt(age), .15 * left, color, 2.4 * n)

    def flash(self, c, t):
        """In front: the light itself, there in one frame, and a faint bubble that opens"""
        for age, x, y, strength, color, _ in self.lit(t):
            if age > .5:
                continue
            left = strength * math.exp(-age / .09)
            stage.glow(c, self.pal, x, y, 22, .8 * left, color)
            stage.glow(c, self.pal, x, y, 11, left, "text" if self.pal.dark else color)
            c.new_path()
            c.arc(x, y, 5 + 24 * (1 - math.exp(-age / .15)), 0, 2 * math.pi)
            c.set_source_rgba(*self.pal.color(color), .28 * strength * math.exp(-age / .16))
            c.set_line_width(1.1)
            c.stroke()

    def specks(self, c, g, mid, t):
        """Dust in the space between: it shows that the camera moves, and it catches the light of a flash"""
        real = sum(window(t, s["start"] - 1, s["start"] + .5, s["end"] - .5, s["end"] + 1) for s, p in zip(self.scenes, self.pictures) if isinstance(p, (pictures.Sky, pictures.Earth)))
        if real >= .99:                                              # where the real stars are shown, there are no others
            return
        near = [(x, y, s * math.exp(-age / .22), color) for age, x, y, s, color, _ in self.lit(t)]
        for a, phase, q in self.dust:
            f = (phase - g * .30) % 1
            r = 14 * math.exp(3.6 * f)
            x, y, size, a = mid + r * math.cos(a) * 1.2, H / 2 + r * math.sin(a), 1.2 + 2.6 * f * q, .5 * q * math.sin(math.pi * f) * (1 - real)
            stage.glow(c, self.pal, x, y, size, a, "silver")
            for fx, fy, s, color in near:
                stage.glow(c, self.pal, x, y, 1.7 * size, 2.2 * a * s * math.exp(-math.hypot(x - fx, y - fy) / 60), color)

    def captions(self, c, t):
        chapters = []
        for n, (s, plan) in enumerate(zip(self.story["scenes"], self.scenes)):
            if s.get("chapter") and chapters and chapters[-1][0] == s["chapter"]:
                chapters[-1][2] = plan["end"]
            elif s.get("chapter"):
                chapters.append([s["chapter"], plan["start"], plan["end"]])
            a = window(t, plan["start"] + 2.3, plan["start"] + 3.5, plan["end"] - 1.7, plan["end"] - .6)
            lines = s.get("caption") or []
            if self.places.place(n) == "background":
                if plan["start"] < t < plan["end"]:
                    self.places.write(c, n, t)
            elif a > 0 and lines:
                words(c, self.pal, LEFT, 168, lines[0], 38, "accent", a, bold=True, most=196)
                for i, x in enumerate(lines[1:]):
                    words(c, self.pal, LEFT + 1, 191 + 17 * i, x, 12.5, "text" if i == 0 else "silver", a, most=200)
        for name, begin, end in chapters:
            a = window(t, begin + 1.6, begin + 2.8, end - 1.7, end - .6)
            words(c, self.pal, LEFT + 1, 40, name.upper(), 9.5, "silver", a, bold=True)
            c.rectangle(LEFT + 1, 47, 22 * a, 1.6)
            c.set_source_rgba(*self.pal["accent"], a)
            c.fill()

    def end(self, c, t, named):
        if t < 1 or not named:
            return
        words(c, self.pal, W / 2, 172, self.story["title"], 34, "text", step(t, 3.2, 5), bold=True, align=.5, most=560)
        words(c, self.pal, W / 2, 200, self.story["closing"], 14, "accent", step(t, 5, 6.8), align=.5, most=560)


def surface(film, t, height, **how):
    width = round(height * 16 / 9 / 2) * 2
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, width, height)
    c = cairo.Context(s)
    c.scale(width / W, height / H)
    film.frame(c, t, **how)
    s.flush()
    return s


def encode(film, begin, end, height, fps, out, final, sound=None):
    width = round(height * 16 / 9 / 2) * 2
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-"]
    if sound:
        secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", sound], capture_output=True, text=True, check=True).stdout)
        if secs < end - .5:                                          # (else the piece would be silent, or its end, without any message)
            raise SystemExit(f"{sound} has {secs:.1f} s, but the piece ends at {end:.1f} s: --sound takes the sound of the whole film")
        cmd += ["-ss", str(begin), "-i", sound, "-c:a", "aac", "-b:a", "160k"]
    if final:
        cmd += ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    count = round((end - begin) * fps)
    part = out[:-4] + ".part.mp4"
    cmd += ["-c:v", "libx264", "-threads", "1", "-preset", "medium" if final else "veryfast", "-crf", "16" if final else "24", "-pix_fmt", "yuv420p",
            "-t", str(count / fps), "-movflags", "+faststart", part]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    first = told = time.time()
    for n in range(count):
        ff.stdin.write(surface(film, begin + n / fps, height).get_data())
        if time.time() - told > 60 or n + 1 == count:
            told = time.time()
            print(f"frame {n + 1}/{count}, {told - first:.0f} s used, {(told - first) / (n + 1) * (count - n - 1):.0f} s left", flush=True)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    os.replace(part, out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("--stills", help="times in seconds, with commas")
    p.add_argument("--sheet", nargs="?", const=".3,.6,.9", help="these parts of every scene, on one picture")
    p.add_argument("--from", dest="begin", type=float, default=0.0)
    p.add_argument("--to", dest="end", type=float)
    p.add_argument("--height", type=int, default=360)
    p.add_argument("--fps", type=int, default=12)
    p.add_argument("--final", action="store_true", help="fine encoding, without the draft mark")
    p.add_argument("--sound", help="the sound of the whole film, as work/mix.wav: a piece takes its own part of it")
    p.add_argument("--out")
    o = p.parse_args()
    film = Film(o.folder, draft=not o.final)
    work = os.path.join(o.folder, "work")
    os.makedirs(os.path.join(work, "stills"), exist_ok=True)
    if o.stills:
        for t in map(float, o.stills.split(",")):
            b = time.time()
            surface(film, t, o.height).write_to_png(os.path.join(work, "stills", f"{t:06.2f}.png"))
            print(f"{t:.2f} s: {time.time() - b:.3f} s")
    elif o.sheet:
        parts = [float(x) for x in o.sheet.split(",")]
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, len(parts) * 484, len(film.scenes) * 274)
        c = cairo.Context(s)
        for n, scene in enumerate(film.scenes):
            for k, f in enumerate(parts):
                x = surface(film, scene["start"] + f * (scene["end"] - scene["start"]), 270)
                c.set_source_surface(x, 484 * k, 274 * n)
                c.paint()
        s.write_to_png(o.out or os.path.join(work, "sheet.png"))
    else:
        out = o.out or os.path.join(work, "piece.mp4")
        encode(film, o.begin, min(film.total, o.end or film.total), o.height, o.fps, out, o.final, o.sound)
        print(out)


if __name__ == "__main__":
    main()
