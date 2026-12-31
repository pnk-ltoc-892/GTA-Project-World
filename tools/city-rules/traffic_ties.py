"""Where a road's surface goes on but its traffic ends: traffic_ties.py [--write]

Every end of the traffic network outside San Andreas is followed over the road surface to the points of other roads near it. If the
surface carries a car all the way, without a step, the two are tied: config/traffic_ties.json, read by tools/pe_paths.py.
Nothing in the world changes by this; only cars go on where they turned round before.
"""
from math import cos, dist, floor, hypot, sin
from multiprocessing import Pool
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
from pe_where import game as game_folder
OUT = ROOT/"config/traffic_ties.json"
FAR, STEP, CLIMB, MISSED = 70., 2., .9, 2  # longest tie; how finely the surface is felt; most it may rise in a step; steps that may lack a road surface
ORIGINAL = {"Los Santos", "San Fierro", "Las Venturas", "SA countryside", "SA desert"}  # finished by Rockstar: they stay as they are
LONG, STRIDE = 700., 5.  # how far a road without traffic is followed, and in which steps
WORK = {}


def ready(cells):
    WORK["cells"] = cells
    from connect_ends import Standing
    WORK["standing"] = Standing()


def carried(road, a, b, z):
    """The height at b of a surface followed from a, or None where it breaks off. road(x, y, z) -> (height, texture) or None."""
    n, missed = max(1, round(hypot(b[0]-a[0], b[1]-a[1])/STEP)), 0
    for k in range(n+1):
        r = road(a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n, z)
        if r and abs(r[0]-z) <= CLIMB*(missed+1):
            z, missed = r[0], 0
        else:
            missed += 1
            if missed > MISSED:
                return None
    return None if missed else z


def best(row, road, floor_at):
    """The point an end can be tied to: (length, point) or None. Points ahead of the end come before those beside it."""
    x, y, z = row["at"]
    z0 = floor_at(x, y, z)
    found = []
    for q in row["near"]:
        d = hypot(q[0]-x, q[1]-y)
        ahead = ((q[0]-x)*row["way"][0]+(q[1]-y)*row["way"][1])/(d or 1)
        if d >= 1 and ahead > -.3:
            found.append((d*(1.6-.6*ahead), d, q))
    for _, d, q in sorted(found)[:10]:
        z1 = carried(road, (x, y), q, z0)
        if z1 is not None and abs(z1-floor_at(*q)) < 1.:
            return round(d, 1), q
    return None


def led_on(row, road, z, others):
    """Follow a road round its bends from an end to the first point of another road: (length, point, places on the way) or None.

    others(x, y) -> [points near a place]. Each step goes on in the middle of the surface, so a bend is followed and a wide place crossed."""
    (x, y), (u, v), gone, way = row["at"][:2], row["way"], 0., []
    while gone < LONG:
        px, py = x+u*STRIDE, y+v*STRIDE
        r = road(px, py, z)
        if not r or abs(r[0]-z) > 1.6:
            turned = [(abs(a), px_, py_, q) for a in (.35, -.35, .7, -.7, 1., -1.) for px_, py_ in [(x+(u*cos(a)-v*sin(a))*STRIDE, y+(u*sin(a)+v*cos(a))*STRIDE)] if (q := road(px_, py_, z)) and abs(q[0]-z) <= 1.6]
            if not turned:
                return None
            _, px, py, r = min(turned)
        z, sides = r[0], []
        for side in (1, -1):
            o = 0.
            while o < 14 and (q := road(px-v*side*(o+1.5), py+u*side*(o+1.5), z)) and abs(q[0]-z) < 1.2:
                o += 1.5
            sides.append(o)
        if max(sides) < 14:  # a junction or square is wider: straight over it
            o = (sides[0]-sides[1])/2
            px, py = px-v*o, py+u*o
        d = hypot(px-x, py-y)
        if d < 1:
            return None
        u, v = (px-x)/d, (py-y)/d
        x, y, gone = px, py, gone+d
        way.append([round(x, 1), round(y, 1), round(z, 1)])
        near = [(hypot(q[0]-x, q[1]-y), q) for q in others(x, y) if abs(q[2]-z) < 6 and hypot(q[0]-x, q[1]-y) < 9]
        if near:
            return round(gone, 1), min(near)[1], way[3:-2:4]
    return None


def one(row):
    s = WORK["standing"]
    road = lambda x, y, z: s.road(x, y, z, 2.5)
    got = best(row, road, s.floor)
    if got:
        return (*got, [])
    own = {tuple(q) for q in row["own"]}
    others = lambda x, y: [q for i in (-1, 0, 1) for j in (-1, 0, 1) for q in WORK["cells"].get((floor(x/FAR)+i, floor(y/FAR)+j), ()) if q not in own]
    return led_on(row, road, s.floor(*row["at"]), others)


def rows_of():
    """The ends outside the original places, each with the points of other roads near it."""
    import common
    import dead_ends
    common.PATHS = game_folder(ROOT)/"S&S/Cdimages/default/paths.img"
    nodes, links = common._network()
    near, cells, out = dead_ends.graph(nodes, links), {}, []
    for n in near:
        x, y = nodes[n][1:3]
        cells.setdefault((floor(x/FAR), floor(y/FAR)), []).append(n)
    taken = {tuple(r["at"]) for r in json.loads((ROOT/"data/region-plans/dead-ends.json").read_text("utf-8")) if r["place"] in ORIGINAL}
    for r in json.loads(dead_ends.OUT.read_text("utf-8")):
        if tuple(r["at"]) in taken:
            continue
        x, y, z = r["at"]
        n = min((m for i in (-1, 0, 1) for j in (-1, 0, 1) for m in cells.get((floor(x/FAR)+i, floor(y/FAR)+j), ())), key=lambda m: dist(nodes[m][1:4], r["at"]))
        own, gone, path = {n}, 0., dead_ends.stem(near, n)
        for a, b in zip(path, path[1:]):
            gone += dist(nodes[a][1:3], nodes[b][1:3])
            if gone > dead_ends.OWN:
                break
            own.add(b)
        others = {m for i in (-1, 0, 1) for j in (-1, 0, 1) for m in cells.get((floor(x/FAR)+i, floor(y/FAR)+j), ())}-own
        out.append(dict(at=r["at"], way=r["way"], place=r["place"], met=r["met"], own=[[round(v, 1) for v in nodes[m][1:4]] for m in own], near=[[round(v, 1) for v in nodes[m][1:4]] for m in others if hypot(nodes[m][1]-x, nodes[m][2]-y) < FAR and abs(nodes[m][3]-z) < 9]))
    places = {k: [tuple(round(v, 1) for v in nodes[m][1:4]) for m in v_] for k, v_ in cells.items()}
    return sorted(out, key=lambda r: (floor(r["at"][0]/500), r["at"][1])), places


def main(write):
    rows, cells = rows_of()
    with Pool(4, ready, (cells,)) as pool:
        got = pool.map(one, rows, 6)
    ties = {i: dict(t, long=round(hypot(t["a"][0]-t["b"][0], t["a"][1]-t["b"][1]), 1)) for i, t in enumerate(json.loads((ROOT/"config/connections.json").read_text("utf-8")).get("ties", []))}  # seen by eye
    for r, g in zip(rows, got):
        if g:
            ties.setdefault(frozenset((tuple(r["at"]), tuple(g[1]))), dict(a=r["at"], b=g[1], long=g[0], **({"via": g[2]} if g[2] else {})))
    print(len(rows), "ends outside San Andreas;", sum(map(bool, got)), "can be tied,", len(ties), "ties;", sum(r["met"] and not g for r, g in zip(rows, got)), "ends beside another road can't")
    (ROOT/"data/region-plans/ties-look.json").write_text(json.dumps([dict(r, near=len(r["near"]), own=len(r["own"]), tie=g) for r, g in zip(rows, got)]), "utf-8")
    if write:
        ends = lambda t: frozenset((tuple(t["a"]), tuple(t["b"])))
        kept = json.loads(OUT.read_text("utf-8"))["ties"] if OUT.exists() else []  # roads tied before no longer end, so they are not found again
        have = {ends(t) for t in kept}
        body = ",\n".join(json.dumps(t) for t in [*kept, *(t for t in ties.values() if ends(t) not in have)])
        OUT.write_text('{"about": "Places where a road goes on but its traffic ended (tools/city-rules/traffic_ties.py); tools/pe_paths.py links them.",\n"ties": [\n'+body+"\n]}\n", "utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main("--write" in sys.argv))
