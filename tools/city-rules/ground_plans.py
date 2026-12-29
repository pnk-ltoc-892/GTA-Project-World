"""Which finished ground plan lies where: ground_plans.py   Writes data/region-plans/ground_plans.json {name: [100-unit cells]}.

names(points) gives the plans below a road, for "plan" in config/road_areas.json. Run it again after new terrain.
"""
from concurrent.futures import ProcessPoolExecutor
from math import dist, floor
import json
import pickle

from base import ROOT

FILE, CELL = ROOT/"data/region-plans/ground_plans.json", 100


def cells(path):
    plan = pickle.loads(path.read_bytes())
    pts, out = plan["points"], set()
    for t in plan["triangles"]:
        x, y = [p[0] for p in (pts[i] for i in t[:3])], [p[1] for p in (pts[i] for i in t[:3])]
        out.update((a, b) for a in range(floor(min(x)/CELL), floor(max(x)/CELL)+1) for b in range(floor(min(y)/CELL), floor(max(y)/CELL)+1))
    parts = path.relative_to(ROOT/"analysis/regions").parts
    return parts[0] if len(parts) == 2 else f"{parts[0]}/{parts[2]}", sorted(out)


def names(points, table=None):
    table = table or json.loads(FILE.read_text("utf-8"))
    want = set()
    for a, b in zip(points, points[1:]):
        n = max(1, int(dist(a[:2], b[:2])//40)+1)
        want.update((floor((a[0]+(b[0]-a[0])*k/n)/CELL), floor((a[1]+(b[1]-a[1])*k/n)/CELL)) for k in range(n+1))
    return [n for n, c in table.items() if want & {tuple(v) for v in c}]


def main():
    base = ROOT/"analysis/regions"
    paths = [*base.glob("*/plan.pickle"), *base.glob("inner-gaps*/plans/*/plan.pickle")]
    paths = [p for p in paths if p.parent.name not in ("sea-floor",)]
    with ProcessPoolExecutor(6) as pool:
        table = dict(pool.map(cells, sorted(paths, key=lambda p: -p.stat().st_size)))
    FILE.write_text(json.dumps(table, separators=(",", ":")), "utf-8")
    print(len(table), "ground plans", FILE.stat().st_size//1000, "kB")


if __name__ == "__main__":
    main()
