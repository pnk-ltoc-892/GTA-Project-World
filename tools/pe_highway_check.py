"""Check a planned highway network before it is built: pe_highway_check.py <network>

Clearance under every crossing, original things standing in the way, plants on the route, and faces turned the wrong way.
"""
from collections import Counter, defaultdict
from math import ceil, floor, hypot
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
from pe_region_surfaces import index  # noqa: E402
from pe_road_net import at  # noqa: E402

SLIVER = .4  # a turned face smaller than this can't be seen
BELOW = json.loads((Path(__file__).resolve().parents[1]/"config/object_rules.json").read_text("utf-8"))["below_bridges"]
ROOM, SLAB = BELOW["least"], BELOW["deck"]  # the owner's rule: trucks fit below every bridge
SOFT = ("shad", "light", "water")


def joints(a, b):
    """Where one of two roads ends on the other at its height: [(x, y)]."""
    return [p[:2] for one, other in ((a, b), (b, a)) for p in (one["points"][0], one["points"][-1])
            if any(hypot(p[0]-u, p[1]-v) < other["half"]+3 and abs(p[2]-w) < 1.2 for u, v, w in other["points"])]


def crossings(lines):
    """Places where one road passes over another: (upper, lower, x, y, free height)."""
    found = []
    names = sorted(lines)
    for a in names:
        for b in names:
            if a == b:
                continue
            worst, met = None, joints(lines[a], lines[b])
            for x, y, z in lines[a]["points"]:
                near = any(hypot(x-p[0], y-p[1]) < 45 for p in met)  # beside a joint a climbing road only seems to pass over the other
                for u, v, w in lines[b]["points"]:
                    if hypot(x-u, y-v) < lines[a]["half"]+lines[b]["half"]-1 and z-w > 1.2+(.1*hypot(x-u, y-v) if near else 0):
                        if worst is None or z-w < worst[0]:
                            worst = z-w, x, y
            if worst:
                found.append((a, b, round(worst[1]), round(worst[2]), round(worst[0]-SLAB, 2)))
    return found


def jumps(lines, most=.2):
    """Pieces of road that rise or drop more steeply than a car can take: [(road, slope, x, y)]."""
    rows = []
    for n, l in lines.items():
        for a, b in zip(l["points"], l["points"][1:]):
            slope = abs(b[2]-a[2])/max(.5, hypot(b[0]-a[0], b[1]-a[1]))
            if slope > most:
                rows.append((n, round(slope, 2), round(a[0]), round(a[1])))
    return rows


def loose(lines, area):
    """Road ends that meet neither another road's side at its height nor a fixed original end. A ramp starts with its outer edge on the road's edge."""
    out = []
    for n, l in lines.items():
        for end, key in ((0, "from"), (-1, "to")):
            if isinstance(area["lines"][n].get(key), (int, float)):
                continue  # a measured original end
            if key not in area["lines"][n] and "beside_"+key not in area["lines"][n]:
                print("LATER open end for the next part:", n, key, [round(v, 1) for v in l["points"][end]])
                continue
            (x, y, z), best = l["points"][end], None
            beside = "beside_"+key in area["lines"][n]
            for m, o in lines.items():
                if m == n:
                    continue
                k = min(range(len(o["points"])), key=lambda k: hypot(o["points"][k][0]-x, o["points"][k][1]-y))
                u, v, w = o["points"][k]
                a, b = o["dirs"][k]
                off, along = abs(-(x-u)*b+(y-v)*a), abs((x-u)*a+(y-v)*b)
                if along < 7:
                    gap = off-o["halves"][k]+(l["half"] if beside else 0) if k not in (0, len(o["points"])-1) or off > 1 else 0
                    best = min(best or (99, 0), (abs(gap), round(abs(z-w), 2)))
            if best is None or best[0] > (4.8 if beside else 1) or best[1] > .4:
                out.append((n, key, round(x), round(y), round(z, 1), best))
    return out


def standing(lines):
    """Original faces in the space a vehicle needs: Counter {(road, texture)} with one place each."""
    from common import World
    hits, where = Counter(), {}
    for n, l in lines.items():
        p = l["points"]
        world = World((min(a[0] for a in p)-20, min(a[1] for a in p)-20, max(a[0] for a in p)+20, max(a[1] for a in p)+20))
        for (x, y, z), (u, v) in zip(p, l["dirs"]):
            for o in (-l["half"], -l["half"]/2, 0, l["half"]/2, l["half"]):
                for h in world.at(x-v*o, y+u*o):
                    if z+.08 < h[0] < z+5:
                        t = str(world.names.get(h[1], h[1])).lower()
                        if not any(w in t for w in SOFT):
                            hits[n, t] += 1
                            where.setdefault((n, t), (round(x), round(y), round(h[0]-z, 1)))
    return hits, where


def corridor(lines, root=None, area=None):
    """Places along the highways, and along an area's streets when given: [(road, x, y, z, half width)]."""
    rows = [(n, *p, l["half"]) for n, l in lines.items() for p in l["points"]]
    if area:
        kept = pickle.loads((root/"analysis/regions"/area/"roads.pickle").read_bytes())
        for n, e in kept["edges"].items():
            for s, z in zip(e["s"], e["z"]):
                rows.append((n, *at(e["points"], s)[0], z, 10. if e["type"] == "street" else 5.))  # with the pavement
    return rows


def intruders(rows, room=5.):
    """Original faces of any slope inside the space a vehicle needs: {placement: [name, road, faces, x, y, height above the road]}."""
    from common import World
    places, found = defaultdict(list), {}
    for r in rows:
        places[floor(r[1]/12.5), floor(r[2]/12.5)].append(r)
    boxes = defaultdict(list)
    for r in rows:
        boxes[floor(r[1]/400), floor(r[2]/400)].append(r)
    for group in boxes.values():
        world = World((min(r[1] for r in group)-8, min(r[2] for r in group)-8, max(r[1] for r in group)+8, max(r[2] for r in group)+8), small=0, plants=0)
        seen = set()
        for cell in {(floor(r[1]/12.5)+i, floor(r[2]/12.5)+j) for r in group for i in (-1, 0, 1) for j in (-1, 0, 1)}:
            near = [r for i in (-1, 0, 1) for j in (-1, 0, 1) for r in places.get((cell[0]+i, cell[1]+j), ())]
            for f in world.cells.get(cell, ()):
                if id(f) in seen or not near or "shad" in f[3].lower():
                    continue
                a, b, c = f[:3]
                size = max(hypot(q[0]-p[0], q[1]-p[1], q[2]-p[2]) for p, q in ((a, b), (b, c), (c, a)))
                n = max(1, min(40, ceil(size/1.5)))
                for i in range(n+1):
                    for j in range(n+1-i):
                        u, v = i/n, j/n
                        x, y, z = (p+(q-p)*u+(r-p)*v for p, q, r in zip(a, b, c))
                        if (floor(x/12.5), floor(y/12.5)) != cell:
                            continue
                        k = min(near, key=lambda r: (r[1]-x)**2+(r[2]-y)**2)
                        if hypot(k[1]-x, k[2]-y) < k[4]+.3 and k[3]+.3 < z < k[3]+room:
                            break
                    else:
                        continue
                    seen.add(id(f))
                    row = found.setdefault(f[4], [world.names[f[4]][0], k[0], 0, round(x), round(y), round(z-k[3], 1), set()])
                    row[2] += 1
                    row[6].add(f[3])
                    break
    return found


def plants(root, lines):
    """Original trees and objects whose foot stands on a road."""
    out = []
    db = index(root)
    for n, l in lines.items():
        seen = set()
        for x, y, z in l["points"]:
            r = l["half"]+1.5
            for i, name, px, py, pz in db.execute("select p.id,p.authored_name,p.x,p.y,p.z from placement p join placement_spatial s on s.id=p.id where s.maxx>? and s.minx<? and s.maxy>? and s.miny<? and p.is_lod=0", (x-r, x+r, y-r, y+r)):
                if i not in seen and hypot(px-x, py-y) < r and abs(pz-z) < 30:
                    seen.add(i)
                    out.append((n, i, name, round(px), round(py), round(pz, 1), round(z, 1)))
    return out


def main(name):
    data = pickle.loads((ROOT/"analysis/regions"/name/"highway.pickle").read_bytes())
    lines, good = data["lines"], True
    for a, b, x, y, free in crossings(lines):
        ok = free >= ROOM
        good &= ok
        print("PASS" if ok else "FAIL", f"{a} over {b} at {x}, {y}: {free} free")
    for row in loose(lines, data["area"]):
        good = False
        print("FAIL end meets nothing:", *row)
    steep = jumps(lines)
    good &= not steep
    print("PASS" if not steep else "FAIL", len(steep), "sudden slopes", steep[:8] or "")
    turned = [f["p"][0] for f in data["faces"] if not f.get("wall") and not f.get("under") and (f["p"][1][0]-f["p"][0][0])*(f["p"][2][1]-f["p"][0][1])-(f["p"][1][1]-f["p"][0][1])*(f["p"][2][0]-f["p"][0][0]) < -2*SLIVER]
    good &= not turned
    print("PASS" if not turned else "FAIL", len(turned), "faces turned the wrong way", sorted({tuple(round(v) for v in p[:2]) for p in turned})[:8] or "")
    hits, where = standing(lines)
    print("PASS" if not hits else "LOOK", len(hits), "kinds of original surface in the road space")
    for k, v in hits.most_common(25):
        print("    ", *k, v, where[k])
    foot = plants(ROOT, lines)
    print("objects standing on a road:", len(foot), Counter(f[2] for f in foot).most_common(30))
    (ROOT/"analysis/regions"/name/"standing.json").write_text(json.dumps(foot))
    raise SystemExit(0 if good else 1)


if __name__ == "__main__":
    main(sys.argv[1])
