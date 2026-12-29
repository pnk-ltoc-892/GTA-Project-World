"""The two ground rules a road network fails most often, measured on the cut in memory: ground_moved.py <road area>

pe_terrain_guard.py asks the same of the written release, but only after two minutes of packing. Here: how far the ground
beside the roads moves (at most 6), and whether ground and road meet without a step as high as a kerb (.15).
"""
from collections import defaultdict
from math import floor, hypot
from pathlib import Path
from random import Random
import pickle
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools")]
MOST, KERB, NEAR = 6., .15, 40.


def height(tri, x, y):
    """The height of a triangle at a place, or None outside it."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
    d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
    if abs(d) < 1e-9:
        return None
    u, v = ((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d, ((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d
    return az*u+bz*v+cz*(1-u-v) if min(u, v, 1-u-v) > -1e-5 else None


def grouped(places, room=NEAR):
    """[(how many, worst, x, y)] of places [(value, x, y)] that lie together."""
    out = []
    for value, x, y in sorted(places, reverse=True):
        g = next((g for g in out if hypot(g[2]-x, g[3]-y) < room), None)
        if g:
            g[0] += 1
        else:
            out.append([1, value, x, y])
    return out


def moved(old, triangles, spots=4):
    """[(how far, x, y)] at places on the changed triangles. old(x, y) gives the height before, or None."""
    dice, out = Random(5), []
    for t in triangles:
        for k in range(spots):
            u, v = (1/3, 1/3) if k == 0 else sorted((dice.random(), dice.random()))
            w = (u, v, 1-u-v) if k == 0 else (u, v-u, 1-v)
            x, y, z = (sum(w[i]*t[i][c] for i in range(3)) for c in range(3))
            was = old(x, y)
            if was is not None:
                out.append((abs(z-was), round(x), round(y)))
    return out


def steps(rim, triangles):
    """[(step, x, y)] along the edge of the road, where the ground beside it lies higher or lower."""
    cells, out = defaultdict(list), []
    for t in triangles:
        for i in range(floor(min(p[0] for p in t)/12.5), floor(max(p[0] for p in t)/12.5)+1):
            for j in range(floor(min(p[1] for p in t)/12.5), floor(max(p[1] for p in t)/12.5)+1):
                cells[i, j].append(t)
    for a, b in rim:
        size = hypot(b[0]-a[0], b[1]-a[1])
        if size < .1:
            continue
        for k in (.25, .75):
            x, y, z = (p+k*(q-p) for p, q in zip(a, b))
            x, y = x+.01*(b[1]-a[1])/size, y-.01*(b[0]-a[0])/size
            beyond = [h for t in cells.get((floor(x/12.5), floor(y/12.5)), ()) if (h := height(t, x, y)) is not None]
            if beyond and (step := min(abs(h-z) for h in beyond)) >= KERB:
                out.append((round(step, 2), round(x), round(y)))
    return out


def beside(edges, x, y):
    """The nearest road to a place: its name, its height there and how far away its middle is."""
    best = (1e9, "", 0.)  # distance, road, share of its length
    for n, e in edges.items():
        q, run = e["points"], 0.
        for a, b in zip(q, q[1:]):
            u, v = b[0]-a[0], b[1]-a[1]
            t = max(0., min(1., ((x-a[0])*u+(y-a[1])*v)/(u*u+v*v or 1)))
            best = min(best, (hypot(a[0]+t*u-x, a[1]+t*v-y), n, run+t*hypot(u, v)))
            run += hypot(u, v)
    e = edges[best[1]]
    k = min(range(len(e["s"])), key=lambda k: abs(e["s"][k]-best[2]))
    return f"{best[0]:.0f} beside {best[1]}, {e['z'][k]:.1f} high on ground of {e['ground'][k]:.1f}"


def main(area):
    from pe_road_cut import Ground, ground_plan
    from pe_settings import settings
    data = pickle.loads((ROOT/f"analysis/regions/{area}/roads.pickle").read_bytes())
    row = settings(ROOT, "road_areas")[area]
    plans = row["plan"] if isinstance(row["plan"], list) else [row["plan"]]
    before = [Ground(pickle.loads((ground_plan(ROOT, n)[0]/"plan.pickle").read_bytes())) for n in plans]
    def old(x, y):
        return max((z for g in before if (z := g.under(x, y)[0]) is not None), default=None)
    points, new = data["new"]["points"], data["new"]["triangles"]
    triangles = [tuple(points[i][:3] for i in (new[n] if isinstance(n, int) else n)) for v in data["changed"].values() for n in v]
    accepted = [(*a["at"], a["radius"], a["limit"]) for a in row.get("accepted", ())]
    far = [m for m in moved(old, triangles) if m[0] > MOST and not any(hypot(m[1]-x, m[2]-y) <= r and m[0] <= top for x, y, r, top in accepted)]
    edge = steps(data["rim"], triangles)
    for n, worst, x, y in grouped(far):
        print(f"FAIL  the ground moves {worst:.1f} at ({x}, {y}), {n} places around there: ground {old(x, y) or 0:.1f}, {beside(data['edges'], x, y)}")
    for n, worst, x, y in grouped(edge):
        print(f"FAIL  a step of {worst:.2f} between road and ground at ({x}, {y}), {beside(data['edges'], x, y)}")
    print(f"{len(triangles)} changed ground triangles, {len(far)} places moved more than {MOST:.0f}, {len(edge)} steps")
    return 1 if far or edge else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
