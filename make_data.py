"""Packs the free data that some pictures need into data/ (needed only to make data/ again; data/README.md says where each file is from).

  python3 make_data.py FOLDER_WITH_DOWNLOADS
"""
import csv
import io
import json
import os
import sys
import zipfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CANTONS = dict(ZH="Zurich", BE="Bern", LU="Lucerne", UR="Uri", SZ="Schwyz", OW="Obwalden", NW="Nidwalden", GL="Glarus", ZG="Zug", FR="Fribourg", SO="Solothurn", BS="Basel-Stadt",
               BL="Basel-Landschaft", SH="Schaffhausen", AR="Appenzell Ausserrhoden", AI="Appenzell Innerrhoden", SG="St. Gallen", GR="Graubünden", AG="Aargau", TG="Thurgau",
               TI="Ticino", VD="Vaud", VS="Valais", NE="Neuchâtel", GE="Geneva", JU="Jura")


def sky(raw, out):
    late = {x["hip"]: x for x in csv.DictReader(open(os.path.join(raw, "rest.csv")))}

    def number(x, other=0.0):
        try:
            return float(x)
        except ValueError:
            return other

    def angle(s):
        a, b, c = s.split()
        return (-1 if a.startswith("-") else 1) * (abs(int(a)) + int(b) / 60 + float(c) / 3600)
    rows = []
    for x in csv.DictReader(open(os.path.join(raw, "hip.csv"))):
        if number(x["vmag"], None) is None:
            continue
        if number(x["ra"], None) is None:
            y = late[x["hip"]]
            x["ra"], x["de"] = 15 * angle(y["rahms"]), angle(y["dedms"])
        rows.append([int(x["hip"]), float(x["ra"]), float(x["de"]), float(x["vmag"]), number(x["b_v"], .6), number(x["plx"]), number(x["pmra"]), number(x["pmde"])])
    a = np.array(sorted(rows, key=lambda q: q[3]))
    np.savez_compressed(os.path.join(out, "stars.npz"), hip=a[:, 0].astype(np.int32), ra=a[:, 1].astype(np.float32), dec=a[:, 2].astype(np.float32), mag=np.round(a[:, 3] * 100).astype(np.int16),
                        bv=np.round(a[:, 4] * 100).astype(np.int16), plx=a[:, 5].astype(np.float16), pmra=a[:, 6].astype(np.float32), pmde=a[:, 7].astype(np.float32))
    lines = {f["id"]: f["geometry"]["coordinates"] for f in json.load(open(os.path.join(raw, "lines.json")))["features"]}
    about = {f["id"]: f["properties"] for f in json.load(open(os.path.join(raw, "cons.json")))["features"]}
    names = {k: v["name"] for k, v in json.load(open(os.path.join(raw, "names.json"))).items() if v["name"]}
    cons = {k: dict(name=about[k]["name"], en=about[k]["en"], lines=lines[k]) for k in lines if k in about}
    json.dump(dict(constellations=cons, stars=names), open(os.path.join(out, "sky.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print(len(a), "stars,", len(cons), "constellations,", len(names), "names of stars")


def earth(raw, out):
    day = Image.open(os.path.join(raw, "jul.jpg")).convert("RGB")
    day.save(os.path.join(out, "earth_day.jpg"), quality=88)
    night = np.asarray(Image.open(os.path.join(raw, "night.jpg")).convert("RGB")).astype(float)
    light = np.clip((night.min(2) - 45) / 190, 0, 1)
    Image.fromarray((light ** .8 * 255).astype(np.uint8)).save(os.path.join(out, "earth_lights.jpg"), quality=85)
    x = np.asarray(Image.open(os.path.join(raw, "day.jpg")).convert("RGB").resize((2048, 1024))).astype(float)
    ground = np.asarray(day.resize((2048, 1024))).astype(float)
    hole = x.sum(2) < 24
    hole |= np.roll(hole, 2, 1) | np.roll(hole, -2, 1)
    cloud = np.clip((x.min(2) - .8 * ground.min(2) - 50) / 160, 0, 1)
    cloud = np.where(ground.min(2) > 150, .25 * cloud, cloud)                 # ice is no cloud
    for row, bad in zip(cloud, hole):                                        # the gaps between the passes of the satellite
        if bad.any() and not bad.all():
            k = np.arange(len(row))
            row[bad] = np.interp(k[bad], k[~bad], row[~bad], period=len(row))
        elif bad.all():
            row[:] = 0
    Image.fromarray((cloud * 255).astype(np.uint8)).save(os.path.join(out, "earth_clouds.jpg"), quality=82)
    small = np.asarray(day.resize((1440, 720))).astype(float)
    land = small.sum(2) > 75
    lat = 90 - (np.arange(720) + .5) / 4
    months = []
    for m in ("01", "03", "05", "07", "09", "11"):
        s = np.asarray(Image.open(os.path.join(raw, f"snow{m}.png")).convert("RGBA")).astype(float)
        some = (s[..., 3] > 0) * (1 - .75 * s[..., 1] / 255)
        dark = lat > np.where(m in ("01", "11"), 62, 90 if m in ("05", "07", "09") else 80)            # polar night: the satellite sees nothing
        months.append(np.maximum(some, (dark[:, None] & land & (s[..., 3] == 0)) * 1.0) * land)
    Image.fromarray((np.concatenate(months) * 255).astype(np.uint8)).save(os.path.join(out, "earth_snow.png"))


def places(raw, out):
    some = {}

    def put(name, x, y):
        if name and name.lower() not in some:
            some[name.lower()] = [round(float(x), 2), round(float(y), 2)]
    load = lambda f: json.load(open(os.path.join(raw, f + ".json")))["features"]
    for f in load("countries"):
        p = f["properties"]
        for k in ("NAME", "NAME_EN"):
            put(p[k], p["LABEL_X"], p["LABEL_Y"])
    cities = sorted(load("places"), key=lambda f: -f["properties"]["pop_max"])
    for f in cities:
        p = f["properties"]
        put(p["name"], p["longitude"], p["latitude"])
        put(p["nameascii"], p["longitude"], p["latitude"])

    def middle(g):
        rings = [g["coordinates"][0]] if g["type"] == "Polygon" else [q[0] for q in g["coordinates"]]
        best = max((np.array(q) for q in rings), key=lambda q: abs(np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1])))
        x, y = best[:-1].T
        c = x * best[1:, 1] - best[1:, 0] * y
        return ((x + best[1:, 0]) * c).sum() / (3 * c.sum()), ((y + best[1:, 1]) * c).sum() / (3 * c.sum())
    for file, keys in (("regions", ("NAME_EN", "NAME")), ("marine", ("name_en", "name"))):
        for f in load(file):
            for k in keys:
                put(f["properties"].get(k), *middle(f["geometry"]))
    for f in load("points"):
        put(f["properties"].get("name_en") or f["properties"]["name"], *f["geometry"]["coordinates"])
    for k, v in {"amazon": [-62, -4], "himalaya": [84, 28.5], "greenland": [-42, 72], "sahara": [13, 23], "north pole": [0, 89], "south pole": [0, -89], "pacific": [-150, 0], "atlantic": [-32, 15],
                 "arctic": [0, 80], "great barrier reef": [147, -18.5], "siberia": [100, 63], "galapagos": [-90.7, -.6], "hawaii": [-156, 20.2], "scandinavia": [17, 64]}.items():
        some[k] = v
    json.dump(dict(names=some, cities=[[p["name"], round(p["longitude"], 2), round(p["latitude"], 2), int(p["pop_max"])] for p in (f["properties"] for f in cities[:400])]),
              open(os.path.join(out, "places.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print(len(some), "places")


def flags(raw, out):
    import gi
    gi.require_version("Rsvg", "2.0")
    import cairo
    from gi.repository import Rsvg
    base = os.path.join(raw, "flags", "country-flags-main")
    names = json.load(open(os.path.join(base, "countries.json")))
    told = {}
    with zipfile.ZipFile(os.path.join(out, "flags.zip"), "w", zipfile.ZIP_STORED) as z:
        def keep(code, name, im):
            b = io.BytesIO()
            im = im.convert("RGBA")
            im.resize((max(1, round(im.width * 300 / im.height)), 300), Image.LANCZOS).quantize(128, Image.Quantize.FASTOCTREE).save(b, "PNG", optimize=True)
            z.writestr(code + ".png", b.getvalue())
            told[code] = name
        for f in sorted(os.listdir(os.path.join(base, "svg"))):
            h = Rsvg.Handle.new_from_file(os.path.join(base, "svg", f))
            ok, w, high = h.get_intrinsic_size_in_pixels()
            if not ok:
                box = h.get_intrinsic_dimensions().out_viewbox
                w, high = box.width, box.height
            wide = round(600 * w / high)
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, wide, 600)
            r = Rsvg.Rectangle()
            r.x, r.y, r.width, r.height = 0, 0, wide, 600
            h.render_document(cairo.Context(s), r)
            b = io.BytesIO()
            s.write_to_png(b)
            keep(f[:-4].upper(), names.get(f[:-4].upper(), f[:-4].upper()), Image.open(b))
        for code, name in CANTONS.items():
            p = os.path.join(raw, "cantons", code + ".png")
            if os.path.exists(p):
                keep("CH-" + code, name, Image.open(p))
            else:
                print("missing:", name)
        z.writestr("names.json", json.dumps(told, ensure_ascii=False))
    print(len(told), "flags and shields")


def residents(folder, target="data"):
    """data/residents.json: how many live in each country, and in which part of the world they were born. folder: with stock.xlsx and dest.xlsx (United Nations,
    International Migrant Stock 2024: "destination and origin", and "destination")"""
    import json
    import openpyxl
    PARTS = {906: "Eastern Asia", 920: "South-Eastern Asia", 5501: "Southern Asia", 5500: "Central and Western Asia", 922: "Central and Western Asia", 912: "Northern Africa", 1834: "Sub-Saharan Africa",
             947: "Sub-Saharan Africa", 908: "Europe", 904: "Latin America and the Caribbean", 905: "Northern America", 909: "Oceania"}
    INNER = {910: 1834, 911: 1834, 913: 1834, 914: 1834, 923: 908, 924: 908, 925: 908, 926: 908, 915: 904, 916: 904, 931: 904, 927: 909, 928: 909, 954: 909, 957: 909}
    APART = {729: ("Sudan, Africa", "Northern Africa"), 232: ("Eritrea and Ethiopia", "Sub-Saharan Africa"),
             231: ("Eritrea and Ethiopia", "Sub-Saharan Africa"), 706: ("Somalia", "Sub-Saharan Africa")}         # countries that are groups of their own in people.py, and the part they are taken from
    clean = lambda s: str(s).strip().rstrip("*").strip()
    book = openpyxl.load_workbook(folder + "/dest.xlsx", read_only=True)
    code, part, home = {}, None, {}
    for r in book["Table 1"].iter_rows(min_row=12, values_only=True):
        if not isinstance(r[4], (int, float)) and not str(r[4]).isdigit():
            continue
        k = int(r[4])
        if k in PARTS or k in INNER:
            part = PARTS[INNER.get(k, k)]
        elif r[3] not in (None, "", "None") and part:            # (only countries have a type of data)
            code[clean(r[1])], home[k] = k, APART[k][0] if k in APART else part
    people = {}
    for r in book["Table 2"].iter_rows(min_row=11, values_only=True):
        if clean(r[1]) in code:
            people[clean(r[1])] = max(float(x) for x in r[11:12])        # thousands, 2024, both sexes
    born = {}
    for r in openpyxl.load_workbook(folder + "/stock.xlsx", read_only=True)["Table 1"].iter_rows(min_row=12, values_only=True):
        n = clean(r[1])
        if n in code and r[6] is not None:
            born.setdefault(n, {})[int(r[6])] = float(r[14] or 0)
    out = {}
    for n, k in code.items():
        some, total = born.get(n, {}), max(1.0, 1000 * people[n])
        known = {}
        for q, p in PARTS.items():
            if q != 947:
                known[p] = known.get(p, 0) + some.get(q, 0)
        for q, (own, whole) in APART.items():
            known[own] = known.get(own, 0) + some.get(q, 0)
            known[whole] = max(0, known[whole] - some.get(q, 0))
        away, seen = some.get(900, 0), sum(known.values())
        away = away if seen else 0                                                    # (nothing known of them: as the others there)
        known = {p: x * away / seen for p, x in known.items()} if seen else {}       # (origin not known: shared out as the known ones)
        known[home[k]] = known.get(home[k], 0) + max(0, total - away)
        whole = sum(known.values())
        out[n] = dict(people=round(people[n], 1), born={p: round(x / whole, 5) for p, x in sorted(known.items(), key=lambda x: -x[1]) if x / whole > 5e-5})
    json.dump(out, open(target + "/residents.json", "w", encoding="utf-8"), indent=0, ensure_ascii=False)
    print(len(out), "countries and areas,", round(sum(x["people"] for x in out.values()) / 1000), "million people")


def along_axes(at):
    """The longest way lies along x, the shortest along z; never as in a mirror: life knows left and right"""
    import numpy as np
    at = at - at.mean(0)
    turn = np.linalg.svd(at)[2]
    turn[2] *= np.sign(np.linalg.det(turn))
    return at @ turn.T


def molecules(folder, target="data"):
    """data/molecules.npz: proteins and DNA (NAME.pdb from the Protein Data Bank) and small molecules (NAME.sdf from PubChem). Lengths in units of 1e-12 m"""
    import glob
    import numpy as np
    KINDS = ["H", "C", "N", "O", "S", "P", "FE", "MG", "CL"]
    NAMES = {"4HHB": "hemoglobin", "3I40": "insulin", "2LYZ": "lysozyme", "1GFL": "green fluorescent protein", "1IGT": "antibody", "1AOI": "nucleosome", "1BL8": "potassium channel", "1UBQ": "ubiquitin",
             "1CRN": "crambin", "1MBN": "myoglobin", "1J4N": "aquaporin", "6LU7": "protease"}
    out = {}
    for path in sorted(glob.glob(folder + "/*.pdb")):
        name = NAMES.get(os.path.basename(path)[:-4])
        if not name:
            continue
        at, kind, chain, trace, bends, seen = [], [], [], [], {}, set()
        for line in open(path, encoding="ascii", errors="replace"):
            if line.startswith("ENDMDL"):
                break
            if line.startswith("HELIX"):
                bends.update({(line[19], k): 1 for k in range(int(line[21:25]), int(line[33:37]) + 1)})
            if line.startswith("SHEET"):
                bends.update({(line[21], k): 2 for k in range(int(line[22:26]), int(line[33:37]) + 1)})
            if line[:6] not in ("ATOM  ", "HETATM") or line[17:20] == "HOH" or line[16] not in " A":
                continue
            e = line[76:78].strip().upper() or line[12:14].strip().upper()
            if line[:6] == "HETATM" and line[17:20].strip() != "HEM" or e not in KINDS or e == "H":
                continue
            key = line[21], line[22:27], line[12:16]
            if key in seen:
                continue
            seen.add(key)
            if line[:6] == "ATOM  " and line[12:16].strip() in ("CA", "P"):
                trace.append((len(at), bends.get((line[21], int(line[22:26])), 0)))
            at.append([float(line[a:a + 8]) for a in (30, 38, 46)])
            kind.append(KINDS.index(e))
            chain.append(ord(line[21]) + (128 if line[17:20].strip() == "HEM" else 0))
        at = np.array(at) - np.mean(at, 0)
        at = along_axes(at)
        out[name + "|at"], out[name + "|kind"] = np.round(at * 100).astype(np.int32 if np.abs(at).max() > 327 else np.int16), np.array(kind, np.uint8)
        out[name + "|chain"], out[name + "|trace"] = np.array(chain, np.uint8), np.array(trace, np.int32)
    for path in sorted(glob.glob(folder + "/*.sdf")):
        lines = open(path, encoding="ascii", errors="replace").read().split("\n")
        if len(lines) < 5 or "V2000" not in lines[3]:
            continue
        n, m = int(lines[3][:3]), int(lines[3][3:6])
        at = np.array([[float(q[a:a + 10]) for a in (0, 10, 20)] for q in lines[4:4 + n]])
        at = along_axes(at)
        name = os.path.basename(path)[:-4].replace("_", " ")
        out[name + "|at"], out[name + "|kind"] = np.round(at * 100).astype(np.int16), np.array([KINDS.index(q[31:34].strip().upper()) for q in lines[4:4 + n]], np.uint8)
        out[name + "|bonds"] = np.array([[int(q[:3]) - 1, int(q[3:6]) - 1, int(q[6:9])] for q in lines[4 + n:4 + n + m]], np.uint8)
    np.savez_compressed(target + "/molecules.npz", **out)
    print(len({k.split("|")[0] for k in out}), "molecules,", os.path.getsize(target + "/molecules.npz"), "bytes")



MACHINES = {"68000": (21, 100, 2600), "pdp11": (20, 6, 420), "vax": (23, 90, 1500)}      # Keimli's number, the first and the last turn


def machines(folder, target="data", shape=(162, 288), frames=48):
    """data/machines.npz: the memory of a lattice of small computers over time. folder: Keimli (github.com/jyrkialakuijala/keimli), built. For each cell: how
    much it is like its neighbors (high 4 bits: 0 random, 15 the same program as around it), and its place among the colors (low 4 bits)"""
    import subprocess
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    h, w = shape
    out = {}

    def one(name):
        kind, a, b = MACHINES[name]
        turns = np.unique(np.round(np.geomspace(a, b, frames)).astype(int))             # (what grows by copying itself is seen evenly in the logarithm)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "colors")
            told = subprocess.run(["node", os.path.join(HERE, "record_machines.mjs"), folder, path, str(kind), str(w), str(h), ",".join(map(str, turns))], check=True, capture_output=True, text=True)
            print(name, told.stdout.strip(), flush=True)
            x = np.fromfile(path, np.uint8).reshape(-1, h, w, 3).astype(np.float32) / 255
        same = sum((np.abs(np.roll(x, k, (1, 2)) - x).max(-1) < .13).astype(np.float32) for k in [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b])
        order = np.clip((same - 1) / 4, 0, 1)                                           # (of 8 neighbors: five that are like it are enough)
        hue = np.arctan2(np.sqrt(3) * (x[..., 1] - x[..., 2]), 2 * x[..., 0] - x[..., 1] - x[..., 2]) / (2 * np.pi) % 1
        return name, turns, (np.round(order * 15).astype(np.uint8) << 4) | (np.floor(hue * 16).astype(np.uint8) & 15)
    with ThreadPoolExecutor(3) as pool:
        for name, turns, x in pool.map(one, MACHINES):
            out[name], out[name + "|turns"] = x, turns
    np.savez_compressed(target + "/machines.npz", **out)
    print("machines:", os.path.getsize(target + "/machines.npz"), "bytes")


def crystals(folder, target="data"):
    """data/crystals.npz: when each place freezes, by simulation (crystals.py); folder is not used"""
    sys.path.insert(0, HERE)
    import pictures  # noqa: F401  (it brings the others, in the right order)
    import crystals as some
    np.savez_compressed(target + "/crystals.npz", **some.simulate())
    print("crystals:", os.path.getsize(target + "/crystals.npz"), "bytes")


if __name__ == "__main__":
    target = os.path.join(HERE, "data")
    os.makedirs(target, exist_ok=True)
    for part in sys.argv[2:] or ["sky", "earth", "places", "flags"]:
        globals()[part](sys.argv[1], target)
