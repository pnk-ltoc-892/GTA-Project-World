"""Stop the game's own grass and stones from growing through our roads: pe_road_grass.py <network> [--stage]

The game sprouts plants on every solid triangle with a grassy surface type (data/plants.dat, data/procobj.dat), and does not
know that a low road lies on top. Triangles of our own ground just below a road get a plain surface type instead. Their
shape and look stay as they are. --stage writes the small release <network>-grass. Run it after the last ground change.
"""
from collections import defaultdict
from math import ceil, hypot
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
from pe_original_trim import Solid  # noqa: E402
from pe_settings import settings  # noqa: E402
from pe_where import game as game_folder  # noqa: E402

LOW, TALL = .04, 2.  # a road this far above the ground can be grown through
PLAIN = "DIRT"
GAME = game_folder(ROOT)/"data"


def words(name):
    """First word of every row of one of the game's surface tables."""
    return [r.split()[0] for r in (GAME/name).read_text("latin-1").splitlines() if r.strip() and r[0] not in "#;"]


def covered(tri, road, step=1.):
    """Does a road lie closely above any part of the triangle?"""
    size = max(hypot(a[0]-b[0], a[1]-b[1]) for a in tri for b in tri)
    n = max(1, min(60, ceil(size/step)))
    for i in range(n+1):
        for j in range(n+1-i):
            x, y, z = (a+(b-a)*i/n+(c-a)*j/n for a, b, c in zip(*tri))
            if any(LOW < h-z < TALL for h, _ in road.found(x, y)):
                return True
    return False


def plain(raw, origin, road, grassy, to):
    """The collision record with a plain surface below the roads: (new bytes, triangles changed, their area)."""
    raw = bytearray(raw)
    if len(raw) < 112 or bytes(raw[:4]) == b"COLL":
        return bytes(raw), 0, 0.
    solid, count, area = Solid(raw), 0, 0.
    points = [tuple(a+b for a, b in zip(p, origin)) for p in solid.vertices()]
    for k, r in enumerate(solid.rows()):
        tri = [points[i] for i in r[:3]]
        if r[3] in grassy and covered(tri, road):
            raw[solid.face+8*k+6] = to
            a, b, c = tri
            count, area = count+1, area+abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
    return bytes(raw), count, area


def main(name, staging):
    from pe_paths import Surface
    from pe_tile_release import installed_tiles, members, parent_of, records, stage
    kinds, sprouting = words("surfinfo.dat"), {*words("plants.dat"), *words("procobj.dat")}
    grassy, to = {i for i, k in enumerate(kinds) if k in sprouting}, kinds.index(PLAIN)
    if to in grassy:
        raise SystemExit(f"{PLAIN} sprouts plants too")
    area = settings(ROOT, "highways")[name]
    faces = [f for f in pickle.loads((ROOT/"analysis/regions"/name/"highway.pickle").read_bytes())["faces"] if not f.get("wall") and not f.get("under")]
    faces += pickle.loads((ROOT/"analysis/regions"/area["streets"]/"roads.pickle").read_bytes())["faces"]
    spots = [p for f in faces for p in f["p"]]
    box = (min(p[0] for p in spots)-400, min(p[1] for p in spots)-400, max(p[0] for p in spots)+400, max(p[1] for p in spots)+400)
    loaded = parent_of(ROOT)
    built = loaded[1].manifest["coverage"]["regions"]["built"]
    for other, row in settings(ROOT, "highways").items():  # this region wrote some of its neighbours' tiles anew, so their roads count again
        if other != name and row.get("streets") in built:
            for f in [*pickle.loads((ROOT/"analysis/regions"/other/"highway.pickle").read_bytes())["faces"], *pickle.loads((ROOT/"analysis/regions"/row["streets"]/"roads.pickle").read_bytes())["faces"]]:
                if not f.get("wall") and not f.get("under") and box[0] < f["p"][0][0] < box[2] and box[1] < f["p"][0][1] < box[3]:
                    faces.append(f)
    road = Surface(faces)
    tiles, by, models, total = installed_tiles(loaded[1], box), defaultdict(set), {}, [0, 0.]
    for n, t in tiles.items():
        by[t.get("archive")].add(n)
    for archive in sorted(a for a in by if a):
        for file, raw in members(loaded[1].payloads[archive]).items():
            for n, old in records(raw) if file.endswith(".col") else ():
                if n in by[archive]:
                    new, count, size = plain(old, tiles[n]["origin"], road, grassy, to)
                    if count:
                        models[n] = dict(col=new)
                        total = [total[0]+count, total[1]+size]
    print(len(models), "ground tiles,", total[0], "triangles,", round(total[1]), "square units no longer sprout plants")
    if staging and models:
        package = stage(ROOT, name+"-grass", models, None, dict(title="No grass through the roads"), loaded)
        print("staged", package.name[:12])


if __name__ == "__main__":
    main(sys.argv[1], "--stage" in sys.argv)
