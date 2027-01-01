"""Collects what the launch pictures show, from the map as it stands now: collect.py   Writes only to artifacts/launch. Nothing in the game or its data changes.

ours.png     the ground this project built (one point is 31.25 units)
ours.json    its roads, its buildings, the regions and the land areas that the pictures name
"""
from math import ceil, floor
from pathlib import Path
import json
import pickle
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools"))
from pe_landmass_atlas import inferred_water  # noqa: E402
from pe_simple_png import png  # noqa: E402
from pe_world_radar import RadarGrid, sample  # noqa: E402

OUT, VIEW, STEP = ROOT/"artifacts/launch", (-5000, -11500, 18500, 15500), 31.25
# The places as they stand in this map, as outlines. Liberty City has its three districts; the western one is joined to the land behind it.
PLACES = {"San Andreas": [[-3000, -3000], [3000, -3000], [3000, 3000], [-3000, 3000]],
          "Vice City": [[13200, -9800], [16100, -9800], [16100, -5850], [13200, -5850]],
          "Liberty City": [[12891, 8820], [14004, 8723], [14102, 8469], [14336, 8625], [15117, 8547], [15957, 8273], [15957, 6906], [15039, 6398], [13945, 6398], [13789, 7062], [13398, 6828], [12578, 7062], [12578, 7434], [12793, 7492], [12793, 7883], [12910, 7922]]}


def ground():
    """Cells of our ground: {(column, row)}."""
    cells = set()
    for name in json.loads((ROOT/"config/regions.json").read_text("utf-8")):
        if name == "sea-floor":  # the floor under water is not land
            continue
        folder = ROOT/"analysis/regions"/name
        for path in [folder/"plan.pickle"]*(folder/"plan.pickle").exists()+sorted(folder.glob("plans/*/plan.pickle")):
            plan = pickle.loads(path.read_bytes())
            (ox, oy), s, land = plan["origin"], plan["step"], set(plan["land"])
            xs, ys = [k[0] for k in land], [k[1] for k in land]
            for i in range(floor((ox+min(xs)*s)/STEP), ceil((ox+max(xs)*s)/STEP)+1):
                for j in range(floor((oy+min(ys)*s)/STEP), ceil((oy+max(ys)*s)/STEP)+1):
                    if (round(((i+.5)*STEP-ox)/s), round(((j+.5)*STEP-oy)/s)) in land:
                        cells.add((i, j))
    return cells


def inside(x, y, ring):
    return sum((a[1] > y) != (b[1] > y) and x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0] for a, b in zip(ring, ring[1:]+ring[:1])) % 2


def land_of(ring):
    """Land inside an outline in km2, counted as the world survey does."""
    db = sqlite3.connect(f"file:{(ROOT/'analysis/project_eagle_world.sqlite').as_posix()}?mode=ro", uri=True)
    grid, c = RadarGrid(48000, 96), 62.5
    rasters, tile = dict(db.execute("select digest,payload from radar_raster")), dict(db.execute("select tile,digest from radar_tile"))

    def water(x, y):
        t, u, v = grid.world_to_tile(x, y)
        return inferred_water(tuple(sample(rasters[tile[t]], min(255, int(u*256)), min(255, int(v*256))))[:3])
    xs, ys = zip(*ring)
    x0, y0, x1, y1 = min(xs)//c*c, min(ys)//c*c, max(xs), max(ys)
    return round(sum(inside(x0+(i+.5)*c, y0+(j+.5)*c, ring) and sum(not water(x0+(i+a)*c, y0+(j+b)*c) for a in (.2, .5, .8) for b in (.2, .5, .8)) >= 5
                     for i in range(ceil((x1-x0)/c)) for j in range(ceil((y1-y0)/c)))*c*c/1e6, 1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cells, rows = ground(), []
    x0, y0, x1, y1 = (round(v/STEP) for v in VIEW)
    for j in range(y1-1, y0-1, -1):
        rows.append(b"".join(b"\xff\xff\xff" if (i, j) in cells else b"\0\0\0" for i in range(x0, x1)))
    png(OUT/"ours.png", rows)
    roads, houses = {"road": [], "paving": [], "brown": []}, []
    for f in sorted((ROOT/"analysis/real_map/shapes").glob("*.json")):
        for s in json.loads(f.read_text("utf-8")):
            if "line" in s:
                roads[s["kind"]].append([[round(c) for c in p] for p in s["line"]])
            elif s["kind"] == "building":
                houses.append([[round(c, 1) for c in p] for p in s["area"]])
    regions = json.loads((ROOT/"config/map_regions.json").read_text("utf-8"))["regions"]
    (OUT/"ours.json").write_text(json.dumps(dict(
        roads=roads, houses=houses, land={n: land_of(b) for n, b in PLACES.items()}, places=PLACES, ground=round(len(cells)*STEP*STEP/1e6, 1),
        regions=[dict(id=r["id"], name=r["name"], at=r["at"]) for r in regions])), "utf-8")
    found = json.loads((OUT/"ours.json").read_text("utf-8"))
    print("our ground", found["ground"], "km2; land", found["land"], "; buildings", len(houses), "; lines", {k: len(v) for k, v in roads.items()})


if __name__ == "__main__":
    main()
