"""Where a paved road that ends in nowhere could go on: join_ends.py   Writes data/region-plans/joins.json. Run dead_ends.py first.

For every end it looks for the best line to another road: short, not steep, not turning back, through no building, over no water and
across no other road between. Two ends that face each other are joined once. It only proposes; config/connections.json holds what was
decided by eye, and connect_ends.py builds from that.
"""
from collections import defaultdict
from math import floor, hypot
from pathlib import Path
import gzip
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
from pe_where import game as game_folder
OUT = ROOT/"data/region-plans/joins.json"
FAR, STEEP, CELL, ROOM = 330., .13, 60., 9.  # longest line; steepest; from a line to a building's edge


def crossed(a, b, c, d):
    """Whether two pieces cross each other away from their ends."""
    side = lambda p, q, r: (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return side(a, b, c)*side(a, b, d) < 0 and side(c, d, a)*side(c, d, b) < 0


def through(a, b, box, room=ROOM):
    """Whether a line passes a box (x0, y0, x1, y1), with room around it."""
    x0, y0, x1, y1 = box[0]-room, box[1]-room, box[2]+room, box[3]+room
    lo, hi = 0., 1.
    for p, d, u, v in ((a[0], b[0]-a[0], x0, x1), (a[1], b[1]-a[1], y0, y1)):
        if abs(d) < 1e-9:
            if not u <= p <= v:
                return False
            continue
        s, t = sorted(((u-p)/d, (v-p)/d))
        lo, hi = max(lo, s), min(hi, t)
    return lo < hi


def cost(long, ahead, rise, end):
    """What a line costs: its length, more when it turns back or climbs, less when it meets another loose end."""
    return long*(1+max(0., .5-ahead)*.8)+400*max(0., rise/long-.07)-(45 if end else 0)


def propose(row, options):
    """The cheapest allowed option [(long, ahead, rise, end, target)], or None."""
    good = [(cost(*o[:4]), o) for o in options if o[0] <= FAR and o[2] <= STEEP*o[0]+.5 and o[1] > -.6]
    return min(good, key=lambda g: g[0])[1] if good else None


def main():
    import common
    from dead_ends import graph, OUT as ENDS
    from pe_map_build import Mask
    from pe_sea_border import wet as wet_at
    common.PATHS = game_folder(ROOT)/"S&S/Cdimages/default/paths.img"
    nodes, links = common._network()
    near, at = graph(nodes, links), {}
    at = {n: nodes[n][1:4] for n in near}
    rows = [r for r in json.loads(ENDS.read_text("utf-8")) if not r["met"] and not r.get("why")]
    loose, roads, homes = {r["point"] for r in rows}, defaultdict(set), defaultdict(list)
    for a in near:
        for b in near[a]:
            if a < b:
                n = max(1, round(hypot(at[a][0]-at[b][0], at[a][1]-at[b][1])/30))
                for i in range(n+1):
                    roads[floor((at[a][0]+(at[b][0]-at[a][0])*i/n)/CELL), floor((at[a][1]+(at[b][1]-at[a][1])*i/n)/CELL)].add((a, b))
    for t in json.loads(gzip.decompress((ROOT/"data/road-network/viewer/things.json.gz").read_bytes()))["rows"]:
        if t[1] < 2:
            box = min(t[4], t[8]), min(t[5], t[9]), max(t[4], t[8]), max(t[5], t[9])
            if box[2]-box[0] < 250 and box[3]-box[1] < 250:
                for i in range(floor(box[0]/CELL), floor(box[2]/CELL)+1):
                    for j in range(floor(box[1]/CELL), floor(box[3]/CELL)+1):
                        homes[i, j].append(box)
    cells = lambda a, b: {(floor((a[0]+(b[0]-a[0])*k/12)/CELL)+i, floor((a[1]+(b[1]-a[1])*k/12)/CELL)+j) for k in range(13) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    out = []
    for r in rows:
        x, y, z = r["at"]
        n, options = r["point"], []
        own, path = {n}, [n]
        while len(path) < 60 and len(near[path[-1]]) <= 2:  # its own road up to the first junction
            on = [m for m in near[path[-1]] if m not in own]
            if not on:
                break
            own.add(on[0])
            path.append(on[0])
        span = int(FAR//CELL)+1
        i0, j0 = floor(x/CELL), floor(y/CELL)
        here = {e for i in range(i0-span, i0+span+1) for j in range(j0-span, j0+span+1) for e in roads.get((i, j), ())}
        for a, b in here:
            if a in own and b in own:
                continue
            ends = [m for m in (a, b) if m in loose and m != n]
            (ax, ay, az), (bx, by, bz) = at[a], at[b]
            ll = (bx-ax)**2+(by-ay)**2 or 1.
            t = max(0., min(1., ((x-ax)*(bx-ax)+(y-ay)*(by-ay))/ll))
            for q, end in [((ax+t*(bx-ax), ay+t*(by-ay), az+t*(bz-az)), False)]+[(at[m], True) for m in ends]:
                d = hypot(q[0]-x, q[1]-y)
                if d > 12:
                    options.append((d, ((q[0]-x)*r["way"][0]+(q[1]-y)*r["way"][1])/d, abs(q[2]-z), end, q))
        options.sort(key=lambda o: cost(*o[:4]))
        left = []
        for o in options[:60]:
            a, b = (x, y), o[4][:2]
            tip = (b[0]-(b[0]-a[0])*6/o[0], b[1]-(b[1]-a[1])*6/o[0])
            begin = (a[0]+(b[0]-a[0])*4/o[0], a[1]+(b[1]-a[1])*4/o[0])
            here_ = cells(a, b)
            if any(crossed(begin, tip, at[u], at[v]) for c in here_ for u, v in roads.get(c, ())):
                continue
            if any(through(begin, tip, h) for c in here_ for h in homes.get(c, ())):
                continue
            if any(wet_at(a[0]+(b[0]-a[0])*k/20, a[1]+(b[1]-a[1])*k/20) for k in range(1, 20)):
                continue
            left.append(o)
            if len(left) > 5:
                break
        best = propose(r, left)
        out.append(dict(at=r["at"], place=r["place"], long=r["long"], way=r["way"], to=[round(v, 1) for v in best[4]] if best else None, far=round(best[0]) if best else None, rise=round(best[2], 1) if best else None, end=bool(best and best[3])))
    OUT.write_text(json.dumps(out), "utf-8")
    print(len(out), "ends;", sum(bool(o["to"]) for o in out), "with a line to another road")


if __name__ == "__main__":
    main()
