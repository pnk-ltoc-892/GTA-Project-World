"""Which missing roads of the plans really stand, a little beside the planned line: standing_roads.py [region ...]

The pause map lies up to 30 units off in places, and some roads have rare textures, so a finished road can look unfinished or
even missing. Along every route that isn't built (missing ones from 80 long) the
nearest original road surface is looked for within REACH on both sides, at about the same height. A route whose road runs
beside it nearly all the way needs no work; of the others the missing stretches are given, from original end to original end.
Writes data/region-plans/standing_roads.json; plan_to_build.py leaves the standing ones out.
"""
from math import hypot
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
from pe_original_ends import roads  # noqa: E402
from pe_road_net import at, length  # noqa: E402
from common import World  # noqa: E402

OUT = ROOT/"data/region-plans/standing_roads.json"
STEP, REACH, HIGH, JUMP, GAP = 8., 34, 7., 9, 26.
FAR, END = 70, 90.  # a junction on the pause map may lie farther off: how far to look near a route's ends, and how long that end may be
# across: how far; how much higher; sideways change between steps; longest gap of a standing road
DIRT = ("dirttrack", "dirt_road", "des_dirt1", "grassroad", "desertroad", "road_dirt")


def surfaces(track):
    book = roads()
    return lambda t: t in book or "road" in t or track and any(w in t for w in DIRT)


def scan(points, track=False, reach=REACH):
    """Stations along a route: [(distance, x, y, [(offset, height) of road surface])]."""
    q = [tuple(p[:2]) for p in points]
    whole, is_road = length(q), surfaces(track)
    world = World((min(p[0] for p in q)-reach-9, min(p[1] for p in q)-reach-9, max(p[0] for p in q)+reach+9, max(p[1] for p in q)+reach+9))
    run = [0.]
    for a, b in zip(points, points[1:]):
        run.append(run[-1]+hypot(b[0]-a[0], b[1]-a[1]))
    out, s, k = [], 0., 0
    while s <= whole:
        while k < len(run)-2 and run[k+1] < s:
            k += 1
        t = (s-run[k])/max(.01, run[k+1]-run[k])
        z = points[k][2]*(1-t)+points[k+1][2]*t
        (x, y), (u, v) = at(q, s)
        hits = []
        for o in range(-reach, reach+1, 2):
            h = [a[0] for a in world.at(x-v*o, y+u*o) if a[3] > 0 and abs(a[0]-z) < HIGH and is_road(str(world.names.get(a[1], a[1])).lower())]
            if h:
                hits.append((o, max(h)))
        out.append((s, x, y, hits))
        s += STEP
    return out


def follow(rows):
    """The road that runs along the route: at each station the middle of the surface nearest to where it was before, or None."""
    best = []
    for start in range(0, len(rows), 4):  # begin at different places, keep the longest chain
        for first in ([o for o, _ in rows[start][3]] or [None])[::6]:
            if first is None:
                continue
            line, here = [None]*len(rows), first
            for way in (range(start, len(rows)), range(start-1, -1, -1)):
                here, lost = first, 0
                for i in way:
                    near = [(o, z) for o, z in rows[i][3] if abs(o-here) <= JUMP*(1+lost)]
                    if near:
                        mid = sum(o for o, _ in near)/len(near)
                        line[i], here, lost = (mid, near[len(near)//2][1]), mid, 0
                    else:
                        lost += 1
            if sum(p is not None for p in line) > sum(p is not None for p in best):
                best = line
    return best or [None]*len(rows)


def gaps(rows, line):
    out, k = [], 0
    while k < len(rows):
        if line[k] is None:
            j = k
            while j+1 < len(rows) and line[j+1] is None:
                j += 1
            out.append([round(rows[k][0]), round(rows[j][0]+STEP), [round(v) for v in rows[k][1:3]], [round(v) for v in rows[j][1:3]]])
            k = j
        k += 1
    return out


def region_rows(region):
    from plan_to_build import read
    rows = {}
    for r in read(region)["routes"]:
        partly = r.get("state") == "partly built"
        if r["kind"] == "rail" or not partly and (r.get("state") == "built" or r["length"] < 80):
            continue
        stations = scan(r["points"], r["kind"] == "track")
        line = follow(stations)
        holes = gaps(stations, line)
        for h in [h for h in holes if (h[0] == 0 or h[1] > stations[-1][0]) and h[1]-h[0] <= END]:
            if all(s[3] for s in scan(r["points"], r["kind"] == "track", FAR) if h[0] <= s[0] < h[1]):
                holes.remove(h)
        if not partly and any(b-a > GAP for a, b, *_ in holes):
            continue
        share = 1-sum(b-a for a, b, *_ in holes)/(len(stations)*STEP)
        longest = max((b-a for a, b, *_ in holes), default=0)
        beside = sorted(p[0] for p in line if p)
        if not partly and share <= .85:
            continue
        rows[r["id"]] = dict(kind=r["kind"], state=r.get("state"), length=r["length"], share=round(share, 2), longest=longest, beside=round(beside[len(beside)//2]) if beside else None, stands=share > .85 and longest <= GAP, gaps=[h for h in holes if h[1]-h[0] > GAP])
    return region, rows


def main(only):
    from concurrent.futures import ProcessPoolExecutor
    book = json.loads(OUT.read_text("utf-8")) if OUT.exists() else {}
    names = [n for f in sorted((ROOT/"data/region-plans").glob("*.json.gz")) if (n := f.name.split(".")[0])[:2].isdigit() and (not only or n in only)]
    with ProcessPoolExecutor(8) as pool:
        for region, rows in pool.map(region_rows, names):
            book[region] = rows
            good = [r for r in rows.values() if r["stands"]]
            print(f"{region}: {len(rows)} partly built or standing, {len(good)} really stand, {sum(r['state'] != 'partly built' for r in good)} of them planned as missing ({sum(r['length'] for r in good):.0f} of {sum(r['length'] for r in rows.values()):.0f} long)", flush=True)
    OUT.write_text(json.dumps(book, indent=1), "utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
