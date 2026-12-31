"""Paved roads of the finished game that end in nowhere: dead_ends.py [--all]   Writes data/region-plans/dead-ends.json.

The owner's rule of 2026-12-31: a paved road joins another road or loops round; dirt tracks may end. Judged by the traffic network that
stands in the working copy, original and ours alike: an end is a point with one neighbour only. It counts when the surface under its
road is paved, no other road passes within NEAR of it, and the region stays. Ends another road does pass are listed as "beside": there
only the traffic link or the last metres are missing. "purpose" in config/dead_ends.json names ends that are right as they are.
"""
from collections import Counter, defaultdict
from math import atan2, dist, floor, hypot
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
from pe_where import game as game_folder
OUT, KNOWN = ROOT/"data/region-plans/dead-ends.json", ROOT/"config/dead_ends.json"
NEAR, REACH, CELL = 16., 260., 60.  # another road this close is met; how far to look for one to join
UNUSED = -200.  # traffic lines without a road were moved down here (pe_ghost_traffic.py)
OWN = 130.  # so much of the road itself is no other road


def graph(nodes, links):
    """{point: its neighbours} of the roads for cars, looked at from both ends of a link."""
    near = defaultdict(set)
    for n, q in links.items():
        if n in nodes and nodes[n][0] == "car" and nodes[n][3] > UNUSED:
            for m in {l[0] for l in q}:
                if m in nodes and nodes[m][0] == "car" and nodes[m][3] > UNUSED and m != n:
                    near[n].add(m)
                    near[m].add(n)
    return near


def stem(near, n):
    """The points from an end back to the first junction, or to the other end."""
    path = [n]
    while len(path) < 400:
        on = [m for m in near[path[-1]] if m not in path[-2:]]
        if len(on) != 1:
            break
        path.append(on[0])
    return path


def to_line(p, a, b):
    """(distance, nearest point) of a place to a piece of road, seen from above."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = max(0., min(1., ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/((dx*dx+dy*dy) or 1.)))
    q = a[0]+t*dx, a[1]+t*dy, a[2]+t*(b[2]-a[2])
    return hypot(q[0]-p[0], q[1]-p[1]), q


def ends(nodes, links, paved, keep=lambda x, y: True):
    """[dict] of the ends of paved roads. paved(x, y, dx, dy): the surface beside a place of the road, True for a paved one."""
    near = graph(nodes, links)
    at = {n: nodes[n][1:4] for n in near}
    cells = defaultdict(set)
    for a in near:
        for b in near[a]:
            if a < b:
                (x, y, _), (u, v, _) = at[a], at[b]
                k = max(1, round(hypot(u-x, v-y)/(CELL/2)))
                for i in range(k+1):
                    cells[floor((x+(u-x)*i/k)/CELL), floor((y+(v-y)*i/k)/CELL)].add((a, b))
    out = []
    for n in sorted(near):
        if len(near[n]) != 1 or not keep(*at[n][:2]):
            continue
        path = stem(near, n)
        long = sum(dist(at[a][:2], at[b][:2]) for a, b in zip(path, path[1:]))
        votes = []
        for a, b in zip(path[:6], path[1:7]):
            (x, y, _), (u, v, _) = at[a], at[b]
            d = hypot(u-x, v-y)
            if d:
                votes.append(paved((x+u)/2, (y+v)/2, (u-x)/d, (v-y)/d))
        if not votes or sum(votes) < len(votes)/2:
            continue
        x, y, z = at[n]
        a = at[path[1]]
        d = hypot(x-a[0], y-a[1]) or 1
        way = (x-a[0])/d, (y-a[1])/d
        own, gone, best = {n}, 0., []
        for q, m in zip(path, path[1:]):
            gone += dist(at[q][:2], at[m][:2])
            if gone > OWN:
                break
            own.add(m)
        i, j, r = floor(x/CELL), floor(y/CELL), int(REACH//CELL)+1
        for e in {e for p in range(i-r, i+r+1) for q in range(j-r, j+r+1) for e in cells.get((p, q), ())}:
            if not own & set(e):
                far, q = to_line((x, y), at[e[0]], at[e[1]])
                if far < REACH:
                    best.append((round(far, 1), round(q[2]-z, 1), [round(v, 1) for v in q], round(((q[0]-x)*way[0]+(q[1]-y)*way[1])/(far or 1), 2)))
        best.sort()
        level = [b for b in best if abs(b[1]) < 4]
        out.append(dict(point=n, at=[round(v, 1) for v in (x, y, z)], way=[round(v, 2) for v in way], long=round(long), both=len(near[path[-1]]) == 1, met=bool(level and level[0][0] < NEAR), roads=best[:1]+[b for b in best[1:] if b[3] > .3][:3]))
    return out


def main():
    import common
    import pe_map_regions as regions
    from gap_survey import place
    from pe_map_build import Mask
    common.PATHS = game_folder(ROOT)/"S&S/Cdimages/default/paths.img"
    nodes, links = common._network()
    gone, mask = {int(k) for k, v in regions.choice().items() if v == "remove"}, Mask()
    keep = lambda x, y: (r := regions.region_at(x, y)) is not None and r not in gone
    rows = ends(nodes, links, lambda *s: 1 in mask.beside(*s, 8), keep)
    known = json.loads(KNOWN.read_text("utf-8"))["purpose"] if KNOWN.exists() else []
    for r in rows:
        r["place"], r["region"] = place(*r["at"][:2]), regions.region_at(*r["at"][:2])
        r["why"] = next((k["why"] for k in known if hypot(k["at"][0]-r["at"][0], k["at"][1]-r["at"][1]) < 25), None)
    OUT.write_text(json.dumps(rows, ensure_ascii=False), "utf-8")
    from pe_latest_map import WHOLE
    first = [r for r in rows if not r["met"] and not r["why"] and r["place"] in WHOLE]  # car parks, yards and alleys of the original game
    bad = [r for r in rows if not r["met"] and not r["why"] and r["place"] not in WHOLE]
    print(len(rows), "ends of paved roads;", sum(r["met"] for r in rows), "with another road beside them,", sum(bool(r["why"]) for r in rows), "right as they are,", len(first), "in the original San Andreas, which counts as complete")
    for name, c in Counter(r["place"] for r in bad).most_common():
        print(f"  {c:4} {name}")
    if "--all" in sys.argv:
        for r in bad:
            print("DEAD END", r["place"], r["at"], "long", r["long"], "nearest", r["roads"][:2])
    print("paved roads that end in nowhere:", len(bad))
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main())
