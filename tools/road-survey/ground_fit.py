"""How closely the missing routes can follow the ground we already built, and which terrain tiles they touch.

Reads the stored terrain plans (the installed triangles) and the survey; writes ground_fit.json. Changes nothing.
"""
from collections import Counter, defaultdict
from math import dist, floor
from multiprocessing import Pool
import json
import pickle

from common import ROOT, save
from missing import EVERY, final, share

HALF = dict(highway=12.5, road=6, street=10, track=4, rail=3.5)  # half width, kerb and pavement included
GRADE = dict(highway=.07, road=.11, street=.09, track=.19, rail=.05)  # what nine in ten original routes stay under
EASE = dict(highway=50, road=30, street=20, track=12, rail=60)  # length over which slope changes are smoothed
BANK = .25


def height(tri, x, y):
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
    d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
    if not d:
        return None
    u, v = ((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d, ((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d
    return u*az+v*bz+(1-u-v)*cz if min(u, v, 1-u-v) > -.001 else None


def look(job):
    """Ground heights under the centre, both edges and beyond, for the samples lying on one region's plan."""
    name, samples = job
    with (ROOT/f"analysis/regions/{name}/plan.pickle").open("rb") as handle:
        plan = pickle.load(handle)
    if not isinstance(plan, dict) or "triangles" not in plan or "points" not in plan:
        return name, {}, 0, 0
    P, size = plan["points"], 250
    wanted = {(floor(x/25)+a, floor(y/25)+b) for _, x, y, *_ in samples for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2)}
    cells, tiles = defaultdict(list), Counter()
    for t in plan["triangles"]:
        q = [P[i][:3] for i in t]
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        tiles[floor(sum(xs)/3/size), floor(sum(ys)/3/size)] += 1
        for i in range(floor(min(xs)/25), floor(max(xs)/25)+1):
            for j in range(floor(min(ys)/25), floor(max(ys)/25)+1):
                if (i, j) in wanted:
                    cells[i, j].append(q)

    def at(x, y):
        zs = [z for t in cells.get((floor(x/25), floor(y/25)), ()) if (z := height(t, x, y)) is not None]
        return max(zs) if zs else None
    out, touched = {}, set()
    for key, x, y, dx, dy, half in samples:
        z = at(x, y)
        if z is None:
            continue
        row = [at(x-dy*o, y+dx*o) for o in (-half-20, -half, half, half+20)]
        out[key] = (z, *row)
        for o in (-half-8, 0, half+8):
            touched.add((floor((x-dy*o)/size), floor((y+dx*o)/size)))
    touched &= set(tiles)
    return name, out, len(tiles), len(touched)


def settle(s, z, grade, ease):
    """Smoothest profile inside the slope limit that stays nearest to the ground."""
    n = len(z)
    up, lo = list(z), list(z)
    for i in range(1, n):
        d = grade*(s[i]-s[i-1])
        up[i], lo[i] = max(up[i], up[i-1]-d), min(lo[i], lo[i-1]+d)
    for i in range(n-2, -1, -1):
        d = grade*(s[i+1]-s[i])
        up[i], lo[i] = max(up[i], up[i+1]-d), min(lo[i], lo[i+1]+d)
    h = [(a+b)/2 for a, b in zip(up, lo)]
    k = max(1, round(ease/EVERY/2))
    for _ in range(2):
        h = [sum(h[max(0, i-k):i+k+1])/len(h[max(0, i-k):i+k+1]) for i in range(n)]
    return h


def main():
    t = final()
    grid = defaultdict(float)
    for r in t:
        if r["kind"] in ("road", "highway"):
            grid[floor(r["x"]/125), floor(r["y"]/125)] += EVERY
    town = lambda r: sum(grid.get((floor(r["x"]/125)+a, floor(r["y"]/125)+b), 0) for a in (-1, 0, 1) for b in (-1, 0, 1))/9 > 190
    rows, wet = [], Counter()
    for n, r in enumerate(t):
        if r["state"] != "missing" or r["runway"]:
            continue
        k = "track" if r["kind"] == "snow" else "street" if r["kind"] == "road" and town(r) else r["kind"]
        if k in HALF:
            if r["land"] == "water" or r["z"] is not None and r["z"] < .5:
                wet[k] += share(r)
            else:
                rows.append((n, k, r))
    plans = {p.parent.name for p in (ROOT/"analysis/regions").glob("*/plan.pickle")}-{"sea-floor"}
    cfg = json.loads((ROOT/"config/regions.json").read_text("utf-8"))
    jobs = []
    for name in plans:
        b = cfg.get(name, {}).get("box")
        inside = [(n, r["x"], r["y"], r["dx"], r["dy"], HALF[k]) for n, k, r in rows if not b or b[0] <= r["x"] <= b[2] and b[1] <= r["y"] <= b[3]]
        if inside:
            jobs.append((name, inside))
    ground, tiles = {}, {}
    with Pool(6) as pool:
        for name, out, total, touched in pool.imap_unordered(look, sorted(jobs, key=lambda j: -len(j[1]))):
            for key, v in out.items():
                if key not in ground or v[0] > ground[key][0]:
                    ground[key] = v
            tiles[name] = [touched, total]
    runs = defaultdict(list)
    for n, k, r in rows:
        if n in ground:
            runs[r["line"], k].append((n, r))
    result, places = {}, defaultdict(list)
    move, edge, bank, tilt, km = (defaultdict(list) for _ in range(5))
    for (_, k), rs in runs.items():
        parts, part = [], [rs[0]]
        for a, b in zip(rs, rs[1:]):
            if dist((a[1]["x"], a[1]["y"]), (b[1]["x"], b[1]["y"])) > 3*EVERY:
                parts.append(part)
                part = []
            part.append(b)
        for part in [*parts, part]:
            s = [0.]
            for a, b in zip(part, part[1:]):
                s.append(s[-1]+dist((a[1]["x"], a[1]["y"]), (b[1]["x"], b[1]["y"])))
            z = [ground[n][0] for n, _ in part]
            for h, (n, r) in zip(settle(s, z, GRADE[k], EASE[k]), part):
                g = ground[n]
                sides = [abs(h-v) for v in g[2:4] if v is not None]
                w = share(r)
                move[k].append((abs(h-g[0]), w))
                edge[k].append((max(sides, default=0), w))
                bank[k].append((sum(v/BANK for v in sides), w))
                if len(sides) == 2:
                    tilt[k].append((abs(g[3]-g[2])/(2*HALF[k]), w))
                places[k].append((abs(h-g[0]), r["x"], r["y"]))

    def spread(v, *marks):
        v = sorted(v)
        whole, out, acc, m = sum(w for _, w in v), [], 0, list(marks)
        for q, w in v:
            acc += w
            while m and acc >= m[0]*whole:
                out.append(round(q, 2))
                m.pop(0)
        return out
    under = lambda v, limit: round(sum(w for q, w in v if q <= limit)/sum(w for _, w in v), 3)
    for k in HALF:
        if not move[k]:
            continue
        worst = []
        for d, x, y in sorted(places[k], reverse=True):
            if all(dist((x, y), q[:2]) > 700 for q in worst):
                worst.append((round(x), round(y), round(d)))
            if len(worst) == 8:
                break
        length = sum(w for _, w in move[k])
        result[k] = dict(km=round(length, 1), over_water_km=round(wet[k], 1), centre_moves_50_90_99=spread(move[k], .5, .9, .99),
                         edge_moves_50_90_99=spread(edge[k], .5, .9, .99), centre_within={str(q): under(move[k], q) for q in (.3, 1, 3, 6)}, edge_within={str(q): under(edge[k], q) for q in (.3, 1, 3, 6)},
                         side_slope_50_90=spread(tilt[k], .5, .9), bank_width_mean=round(sum(q*w for q, w in bank[k])/length, 1), full_width=2*HALF[k], worst=worst)
    total = dict(tiles_touched=sum(a for a, _ in tiles.values()), tiles=sum(b for _, b in tiles.values()),
                 road_km2=round(sum(v["km"]*v["full_width"] for v in result.values())/1000, 2), bank_km2=round(sum(v["km"]*v["bank_width_mean"] for v in result.values())/1000, 2))
    save("ground_fit.json", dict(types=result, regions=tiles, total=total))
    for k, v in result.items():
        print(k, v)
    print(total, "samples without a plan under them", len(rows)-len(ground), "of", len(rows))


if __name__ == "__main__":
    main()
