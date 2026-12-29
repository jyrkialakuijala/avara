"""Fetches the maps of a film from OpenStreetMap, once; they are kept in films/NAME/maps.

  python3 maps.py films/NAME

What is sent out is only the corners of the map. The data is © OpenStreetMap contributors, under the Open Database License (ODbL); the picture "map" writes this under each map.
"""
import gzip
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import film  # noqa: F401  (all pictures)
import pictures
import story as stories
import world
from rng import Rng

SERVER = os.environ.get("AVARA_OVERPASS", "https://overpass-api.de/api/interpreter")


def fetch(lat, lon, across):
    up, side = across * .56 / 110950, across * .56 / (111320 * math.cos(math.radians(lat)))
    box = f"({lat - up:.5f},{lon - side:.5f},{lat + up:.5f},{lon + side:.5f})"
    roads = "motorway|trunk|primary|secondary|tertiary" + ("|residential|unclassified|pedestrian|living_street" if across <= 7000 else "")
    q = f"""[out:json][timeout:60][maxsize:200000000];(way[highway~"^({roads})$"]{box};way[railway~"^(rail|tram|subway|light_rail)$"]{box};way[natural~"^(water|coastline)$"]{box};
way[waterway=river]{box};way[leisure=park]{box};relation[natural=water]{box};);out tags geom{box};"""
    for wait in (5, 30, 90, 0):
        try:
            r = urllib.request.Request(SERVER, urllib.parse.urlencode({"data": q}).encode(), {"User-Agent": "narrated-film-maker"})
            return json.load(urllib.request.urlopen(r, timeout=90))
        except (urllib.error.URLError, TimeoutError) as e:
            if getattr(e, "code", 0) not in (0, 429, 502, 503, 504) or not wait:
                raise SystemExit(f"OpenStreetMap's server: {e}")
            print(f"the server is busy ({e}), again in {wait} s", flush=True)
            time.sleep(wait)


def simple(j):
    ways = []
    for e in j["elements"]:
        tag = e.get("tags", {})
        kind = tag.get("highway") or ("rail" if "railway" in tag else None) or tag.get("natural") or ("river" if "waterway" in tag else None) or tag.get("leisure")
        for g in [e.get("geometry")] if e["type"] == "way" else [m.get("geometry") for m in e.get("members", []) if m.get("role") == "outer"]:
            run = []
            for p in (g or []) + [None]:
                if p:
                    run.append([round(p["lat"], 6), round(p["lon"], 6)])
                else:                                        # it left the box here
                    if len(run) > 1:
                        ways.append([kind, run])
                    run = []
    return ways


def main():
    folder = sys.argv[1]
    if not os.path.exists(os.path.join(folder, "story.json")):
        raise SystemExit(__doc__)
    film.load_more(folder)                                   # (the film's own pictures, or the story would be refused)
    for s in stories.read(os.path.join(folder, "story.json"))["scenes"]:
        if s["picture"] != "map":
            continue
        m = pictures.PICTURES["map"](s.get("with") or {}, Rng(1))
        lat, lon = m.middle()
        path = world.map_file(folder, (lat, lon), m.across)
        if os.path.exists(path):
            continue
        ways = simple(fetch(lat, lon, m.across))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with gzip.open(path + ".part", "wt") as f:
            json.dump(dict(copyright="© OpenStreetMap contributors, Open Database License (ODbL) 1.0, https://www.openstreetmap.org/copyright", at=[lat, lon], across=m.across, ways=ways), f, separators=(",", ":"))
        os.replace(path + ".part", path)
        print(f"{m.place}: {len(ways)} lines, {os.path.getsize(path) / 1e3:.0f} kB", flush=True)
        time.sleep(1)


if __name__ == "__main__":
    main()
