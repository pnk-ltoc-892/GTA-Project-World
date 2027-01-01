"""One place of the map in three steps, drawn from the current map's own layers: layers.py   Writes ground.png, roads.png and town.png to artifacts/launch.

It uses the scans and the drawing of tools/pe_atlas_map.py. Ground: everything built counts as land. Roads: houses count as their
paved lots. Town: everything, with each plant and lamp that stands there.
"""
from multiprocessing import Pool
from pathlib import Path
from struct import unpack_from
import json
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools"))
import pe_atlas_map as atlas  # noqa: E402
from pe_simple_png import png  # noqa: E402
from pe_world_radar import palette  # noqa: E402

OUT = ROOT/"artifacts/launch"
TILES = [(i, j) for i in range(5, 12) for j in range(-12, -4)]  # Left city: x 2500 to 6000, y -6000 to -2000
plain, land = atlas.around, atlas.base_land


def start(step):
    atlas.setup()
    swap = {"ground": {atlas.ROAD: atlas.NATURAL, atlas.PAVING: atlas.NATURAL, atlas.HOUSE: atlas.NATURAL, atlas.TRACK: atlas.NATURAL, atlas.OTHER: atlas.NATURAL}, "roads": {atlas.HOUSE: atlas.PAVING}}.get(step, {})

    def around(i, j, part, n, m):
        found = plain(i, j, part, n, m)
        return [swap.get(q, q) for q in found] if part == 0 else found
    atlas.around = around
    if step == "ground":  # streets and lots are drawn on the land map too; here they are still grass
        green = atlas.LAND.index("forest")
        built = {atlas.LAND.index("paving"), atlas.LAND.index("grass")}
        atlas.base_land = lambda *q: [green if c in built else c for c in land(*q)]


def main():
    import rail
    rail.lines = dict  # no railway stands in this place, and its paths would need the original game
    roads, rails, under = atlas.lines()
    roads, rails, under = atlas.by_tile(atlas.carried(roads)), atlas.by_tile([(6, p) for p in rails]), atlas.by_tile(under)
    n, left, top = atlas.N, min(i for i, _ in TILES), max(j for _, j in TILES)
    wide, tall = len({i for i, _ in TILES})*n, len({j for _, j in TILES})*n
    for step in ("ground", "roads", "town"):
        jobs = [(q, [], [], []) if step == "ground" else (q, roads.get(q, []), [p for _, p in rails.get(q, ())], under.get(q, [])) for q in TILES]
        rows = [bytearray(3*wide) for _ in range(tall)]
        with Pool(6, start, (step,)) as pool:
            for (i, j), data in pool.imap_unordered(atlas.compose, jobs):
                for block in range(4096):
                    a, b, bits = unpack_from("<HHI", data, block*8)
                    four = palette(a, b)
                    for k in range(16):
                        u, v = (i-left)*n+block % 64*4+k % 4, (top-j)*n+block//64*4+k//4
                        rows[v][3*u:3*u+3] = bytes(four[bits >> 2*k & 3][:3])
        png(OUT/f"{step}.png", [bytes(r) for r in rows])
        print(step, wide, "x", tall)
    names, things = {}, {"corner": [left*500, (top+1)*500], "size": [wide, tall], "plant": [], "lamp": []}
    for line in (atlas.game.TARGET/"data/gta.dat").read_text("latin-1").splitlines():
        m = re.match(r"(IDE|IPL)\s+(\S.*)", line.split("#")[0].strip(), re.I)
        f = m and atlas.game.TARGET/m[2].strip().replace("\\", "/")
        if not m or not f.exists():
            continue
        for row in f.read_text("latin-1").splitlines():
            c = [q.strip().lower() for q in row.split(",")]
            if m[1].upper() == "IDE" and f.stem.lower() == "vegepart" and len(c) > 3 and c[0].isdigit():
                names[int(c[0])] = "plant"
            elif m[1].upper() == "IPL" and len(c) in (11, 12) and c[0].isdigit():
                x, y = float(c[3]), float(c[4])
                if left*500 <= x < left*500+wide*500/n and (top+1)*500-tall*500/n <= y < (top+1)*500:
                    kind = names.get(int(c[0])) or ("lamp" if re.search("lamp|streetl", c[1]) else None)
                    if kind:
                        things[kind].append([round(x), round(y)])
    db = sqlite3.connect(f"file:{(ROOT/'analysis/project_eagle_world.sqlite').as_posix()}?mode=ro", uri=True)
    size = {m: json.loads(b) for m, b in db.execute("select i.model_id,m.bounds from ide i join model_binding b on b.ide_id=i.id join mesh m on m.asset_id=b.dff_id")}
    things["house"] = []  # outline on the ground, and height above it
    for name in ("08a-left-city-city", "14-fill-left-city"):
        for o in json.loads((ROOT/"analysis/regions"/name/"city.json").read_text("utf-8"))["objects"]:
            if o["type"] == "building" and o.get("quad") and o["model"] in size:
                low, high = size[o["model"]][2], size[o["model"]][5]
                things["house"].append([[[round(c, 1) for c in p] for p in o["quad"]], round(min(high-low, high+o["at"][2]-8), 1)])  # the town's ground lies at about 9
    (OUT/"things.json").write_text(json.dumps(things))
    print({k: len(v) for k, v in things.items() if k not in ("corner", "size")})


if __name__ == "__main__":
    main()
