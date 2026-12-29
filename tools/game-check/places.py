"""Choose viewpoints for a built region: places.py <region> [how many districts]

Writes analysis/regions/tour/<region>/places.json for pe_region_views.py: the largest groups of houses from the street and from
above, the ends of the highways, close views of the joints, the longest bridges and the steepest street. Everything comes from what was really built.
"""
from math import atan2, degrees, hypot
import json
import pickle
import sys

from common import ROOT
from pe_paths import Surface  # noqa: E402


def yaw(a, b):
    return round(degrees(atan2(-(b[0]-a[0]), b[1]-a[1])))


def groups(spots, reach=160):
    """Spots that lie near each other, the largest group first."""
    left, out = list(spots), []
    while left:
        g, k = [left.pop()], 0
        while k < len(g) and len(g) < 60:
            near = [p for p in left if hypot(p[0]-g[k][0], p[1]-g[k][1]) < reach]
            g += near
            left = [p for p in left if p not in near]
            k += 1
        out.append(g)
    return sorted(out, key=len, reverse=True)


def joints(raised, rows, most=6):
    """Close views down on the places where raised roads join, the busiest first: from 45 back along the road that is joined."""
    spots = [(raised[n]["points"][end], r[key]) for n, r in rows.items() for key, end in (("from", 0), ("to", -1), ("beside_from", 0), ("beside_to", -1)) if isinstance(r.get(key), str)]
    out = []
    for n, g in enumerate(groups([p for p, _ in spots])[:most]):
        x, y = (sum(p[c] for p in g)/len(g) for c in (0, 1))
        p, road = min(spots, key=lambda t: hypot(t[0][0]-x, t[0][1]-y))
        line = raised[road]["points"]
        k = min(range(len(line)), key=lambda k: hypot(line[k][0]-p[0], line[k][1]-p[1]))
        q = line[k-8] if k >= 8 else line[min(len(line)-1, k+8)]
        out.append([f"joint{n+1}", round(q[0], 1), round(q[1], 1), yaw(q, p), -28, .6, round(q[2], 1)])
    return out


def passages(roads, passes, most=4):
    """From the street, 40 before a highway, towards the opening below it: every street that pe_passes.py gave room."""
    street, out = Surface(roads["faces"]), []
    lines = [[tuple(map(float, p[:2])) for p in e["points"]] for e in roads["edges"].values() if len(e["points"]) > 2]
    for n, (x, y) in enumerate(passes[:most]):
        q, i = min(((q, i) for q in lines for i in range(len(q))), key=lambda t: hypot(t[0][t[1]][0]-x, t[0][t[1]][1]-y))
        spots = [p for p in (q[k] for k in range(len(q))) if 28 < hypot(p[0]-x, p[1]-y) < 60 and street(*p)]
        if spots:
            p = min(spots, key=lambda p: abs(hypot(p[0]-x, p[1]-y)-40))
            out.append([f"under{n+1}", round(p[0], 1), round(p[1], 1), yaw(p, (x, y)), -2, .1, round(street(*p)[0], 1)])
    return out


def choose(roads, raised, houses, districts=5):
    street, rows = Surface(roads["faces"]), []
    lines = [[tuple(map(float, p[:2])) for p in e["points"]] for e in roads["edges"].values() if len(e["points"]) > 2]
    def stand(name, x, y, climb, pitch, toward=None):
        q, i = min(((q, i) for q in lines for i in range(len(q))), key=lambda t: hypot(t[0][t[1]][0]-x, t[0][t[1]][1]-y))
        p, hit = q[i], street(*q[i])
        if hit:
            rows.append([name, round(p[0], 1), round(p[1], 1), yaw(p, toward or (q[i+3] if i+3 < len(q) else q[i-3] if i > 2 else q[-1])), pitch, climb, round(hit[0], 1)])
    for n, g in enumerate(groups(houses)[:districts]):
        middle = [sum(p[c] for p in g)/len(g) for c in (0, 1)]
        stand(f"town{n+1}_street", *middle, .15, -6)
        far = max(g, key=lambda p: hypot(p[0]-middle[0], p[1]-middle[1]))
        stand(f"town{n+1}_above", *far, .9, -24, middle)
    def on(name, line, k, climb=.35, pitch=-14):
        q = line["points"]
        k = min(max(k, 0), len(q)-1)
        ahead = q[min(k+8, len(q)-1)] if k < len(q)-8 else q[max(0, k-8)]
        rows.append([name, round(q[k][0], 1), round(q[k][1], 1), yaw(q[k], ahead), pitch, climb, round(q[k][2], 1)])
    long = sorted(raised.items(), key=lambda t: -len(t[1]["points"]))
    for name, line in [t for t in long if t[1]["half"] > 6][:3]:
        on(name+"_start", line, 2)
        on(name+"_middle", line, len(line["points"])//2)
    for name, line in [t for t in long if t[1]["half"] <= 6][:3]:
        on(name+"_bridge", line, 1)
    return rows


if __name__ == "__main__":
    region, folder = sys.argv[1], ROOT/"analysis/regions"
    roads = pickle.loads((folder/region/"roads.pickle").read_bytes())
    high = pickle.loads((folder/f"{region}-highways/highway.pickle").read_bytes())
    raised = high["lines"]
    houses = [tuple(sum(p[c] for p in o["quad"])/len(o["quad"]) for c in (0, 1)) for o in json.loads((folder/f"{region}-city/city.json").read_text("utf-8"))["objects"] if o.get("quad")]
    below = [at for r in high["area"]["lines"].values() for at, _ in r.get("passes", ())]
    rows = joints(raised, high["area"]["lines"])+passages(roads, below)+choose(roads, raised, houses, int(sys.argv[2]) if len(sys.argv) > 2 else 5)
    (folder/"tour"/region).mkdir(parents=True, exist_ok=True)
    (folder/"tour"/region/"places.json").write_text(json.dumps(rows), "utf-8")
    print(region, len(rows), "places:", ", ".join(r[0] for r in rows))
