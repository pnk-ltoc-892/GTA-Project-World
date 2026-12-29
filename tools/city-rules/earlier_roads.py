"""Roads that an earlier phase of this project built (models named pe..., installed before the regions): earlier_roads.py [region ...]

The original game files don't have them, so a lookup in those files calls their strips empty. heights(x, y) gives their surface.
With regions named: lists every place where a new street or raised road of the region lies on such a road or passes it too closely.
"""
import json
import pickle
import sys
from math import floor, hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
KEPT, CELL, ROOM = ROOT/"analysis/regions/earlier-roads.pickle", 40, 4.6  # Terrain of the regions is not among them
_cells = {}


def cells():
    """{cell: [three corners]} of their upward faces; read from the working copy once and kept."""
    if not _cells:
        if not KEPT.exists():
            from pe_region_surfaces import upward
            from pe_region_terrain import installed_extras
            found = {}
            for _, _, _, faces in installed_extras(ROOT, (-20000, -20000, 20000, 20000)):
                for f in faces:
                    if upward(f):
                        X, Y = [p[0] for p in f], [p[1] for p in f]
                        for i in range(floor(min(X)/CELL), floor(max(X)/CELL)+1):
                            for j in range(floor(min(Y)/CELL), floor(max(Y)/CELL)+1):
                                found.setdefault((i, j), []).append(f)
            KEPT.write_bytes(pickle.dumps(found, 4))
        _cells.update(pickle.loads(KEPT.read_bytes()))
    return _cells


def around(x, y, reach):
    """Their triangles in the cells within reach of a place."""
    return list({f: 0 for i in range(floor((x-reach)/CELL), floor((x+reach)/CELL)+1) for j in range(floor((y-reach)/CELL), floor((y+reach)/CELL)+1) for f in cells().get((i, j), ())})


def heights(x, y):
    out = []
    for a, b, c in cells().get((floor(x/CELL), floor(y/CELL)), ()):
        d = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d) < 1e-6:
            continue
        s, t = ((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/d, ((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/d
        if s >= -1e-4 and t >= -1e-4 and s+t <= 1.0001:
            out.append(a[2]+s*(b[2]-a[2])+t*(c[2]-a[2]))
    return sorted(out)


def meets(name):
    """[(kind, line, place, our height, their height, how many samples)]: new roads on or too close over an earlier one, by line."""
    roads = pickle.loads((ROOT/f"analysis/regions/{name}/roads.pickle").read_bytes())
    lines = pickle.loads((ROOT/f"analysis/regions/{name}-highways/highway.pickle").read_bytes())["lines"]
    from loose_ends import at
    found = {}
    rows = [("street", n, [(*at(e["points"], s), z) for s, z in zip(e["s"], e["z"])]) for n, e in roads["edges"].items()]+[("raised", n, l["points"]) for n, l in lines.items()]
    for kind, n, points in rows:
        for p, q in zip(points, points[1:]):
            d = max(.01, hypot(q[0]-p[0], q[1]-p[1]))
            u, v = (q[0]-p[0])/d, (q[1]-p[1])/d
            for o in ((-4, 0, 4) if kind == "street" else (-9, 0, 9)):
                for h in heights(p[0]-v*o, p[1]+u*o):
                    if abs(h-p[2]) < ROOM:
                        found.setdefault((kind, n), []).append((round(p[0]), round(p[1]), round(p[2], 1), round(h, 1)))
    return found


if __name__ == "__main__":
    all_ = cells()
    print(len({f for r in all_.values() for f in r}), "faces of earlier roads in", len(all_), "cells")
    for name in sys.argv[1:]:
        for (kind, n), places in meets(name).items():
            print(f"{name}: {kind} {n}: {len(places)} samples, first {places[0]}, last {places[-1]}")
