"""Look for hard faults in a region plan, with its own geometry: check_plan.py [region ...]

The rule check (check_region.py) asks whether a city looks like the original. This one asks whether it can stand at all:
nothing overlaps, stands in a road, hangs in the air or climbs too steeply. Prints the count of every fault and exits 1 if any is found.
"""
from collections import Counter
from math import cos, dist, floor, hypot, sin
from multiprocessing import Pool
import gzip
import json
import sys

from base import ROOT, Grid, workers
from not_buildings import refused
from water import surface

OUT = ROOT/"data/region-plans"
HALF = {"highway": 12.5, "ramp": 6, "street": 5, "road": 5, "track": 4, "rail": 3.5, "runway": 20}
STEEP = {"highway": 5, "ramp": 8, "street": 7, "road": 9, "track": 17, "rail": 3.5, "runway": 1}


def outline(v):
    c, s, (a, b, n, f) = cos(v["out"]), sin(v["out"]), v["house"]
    return [(v["front"][0]-s*u-c*w, v["front"][1]+c*u-s*w) for u, w in ((a, n), (b, n), (b, f), (a, f))]


def cut(a, b):
    """How deep two convex outlines overlap (0 or less: apart)."""
    best = 1e9
    for ring in (a, b):
        for p, q in zip(ring, ring[1:]+ring[:1]):
            n = hypot(q[0]-p[0], q[1]-p[1]) or 1
            x, y = (q[1]-p[1])/n, (p[0]-q[0])/n
            u, v = [i[0]*x+i[1]*y for i in a], [i[0]*x+i[1]*y for i in b]
            best = min(best, max(u)-min(v), max(v)-min(u))
    return best


def off(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy or 1)))
    return hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy)


def within(p, ring):
    odd = False
    for a, b in zip(ring, ring[1:]+ring[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]:
            odd = not odd
    return odd


def faults(plan):
    """[(fault, place, told)]"""
    out, quads, houses, roads = [], [outline(v) for v in plan["lots"]], Grid(80), Grid(60)
    rings = {p["id"]: p for p in plan["plots"]}
    middle = lambda r: (sum(p[0] for p in r)/len(r), sum(p[1] for p in r)/len(r))
    sunk = lambda r, i: any(w[0] == "tunnel" and w[1]-6 <= i*12 <= w[2]+6 for w in r["works"])
    for k, q in enumerate(quads):
        houses.add(*middle(q), k)
    for r in plan["routes"]:
        for i, (a, b) in enumerate(zip(r["points"], r["points"][1:])):
            roads.add((a[0]+b[0])/2, (a[1]+b[1])/2, (a, b, HALF[r["kind"]], r["id"], sunk(r, i)))
            run = dist(a[:2], b[:2])
            if run > 6 and abs(a[2]-b[2])/run*100 > STEEP[r["kind"]]*1.35+1 and not any(r["id"] in x["what"] for x in plan["issues"]):
                out.append(("line too steep and not listed", a[:2], f"{r['id']} {r['kind']} {abs(a[2]-b[2])/run*100:.0f}%"))
        deep = [p for i, p in enumerate(r["points"][1:-1], 1) if not sunk(r, i) and (top := surface(*p[:2])) is not None and p[2] < top+.3]
        if deep:
            out.append(("line under water", deep[0][:2], f"{r['id']} {r['kind']}, {len(deep)} points, lowest {min(p[2] for p in deep)}"))
    for s in plan.get("streets", ()):  # streets that stand already
        if s["built"]:
            for a, b in zip(s["points"], s["points"][1:]):
                n = floor(dist(a, b)/40)+1  # long pieces in parts, so they are found by their middle
                for i in range(n):
                    p, r = ([a[c]+(b[c]-a[c])*j/n for c in (0, 1)] for j in (i, i+1))
                    roads.add((p[0]+r[0])/2, (p[1]+r[1])/2, (p, r, HALF[s["kind"]], "a standing street", False))
    for k, (v, q) in enumerate(zip(plan["lots"], quads)):
        m, half = middle(q), dist(q[0], q[2])/2
        for _, o in houses.near(*m, half+130):
            if o > k and cut(q, quads[o]) > 1.2:
                out.append(("two buildings overlap", v["front"], f"{v['name']} and {plan['lots'][o]['name']}, {cut(q, quads[o]):.1f} deep"))
        for ring in rings[v["plot"]].get("standing", []):
            if within(middle(ring), q) or within(m, ring) or any(within(p, ring) for p in q):
                out.append(("overlaps a building of the original", v["front"], v["name"]))
        for d, (a, b, wide, name, under) in roads.near(*m, half+45):
            if not under and (min(off(p, a, b) for p in q) < wide or within(((a[0]+b[0])/2, (a[1]+b[1])/2), q)):
                out.append(("building in a planned road", v["front"], f"{v['name']} in {name}"))
                break
        if not within(m, rings[v["plot"]]["ring"]):
            out.append(("building outside its block", v["front"], v["name"]))
        if v["z"] is None:
            out.append(("no height known", v["front"], v["name"]))
        elif v.get("street") is not None and abs(v["z"]-v["street"]) > 1.6:
            out.append(("floor away from its street", v["front"], f"{v['name']}: {v['z']-v['street']:.1f}"))
    for o in plan["objects"]:
        p = o["x"], o["y"]
        if any(within(p, quads[k]) and cut([p, (p[0]+.1, p[1]), (p[0], p[1]+.1)], quads[k]) > .5 for _, k in houses.near(*p, 90)):
            out.append(("object inside a building", p, o["name"]))
        if any(not under and off(p, a, b) < wide-.3 for _, (a, b, wide, _, under) in roads.near(*p, 40)):
            out.append(("object in a planned road", p, f"{o['kind']} {o['name']}"))
    return out+missing(plan)


def missing(plan):
    """What a finished plan must also say: real buildings only, a yard style, a kind of zone and a use for every open block."""
    out, bad, used = [], refused(), Counter(v.get("model") for v in plan["lots"])
    for v in plan["lots"]:
        if v.get("model") in bad and "service" not in v:
            out.append(("no real building", v["front"], v["name"]))
    if "zones" not in plan:
        return out
    known, at = json.loads((ROOT/"config/neighbourhood_styles.json").read_text("utf-8")), {p["area"]: p["ring"][0] for p in plan["plots"]}
    made = json.loads((ROOT/"config/neighbourhoods.json").read_text("utf-8"))
    zoned = {z["area"]: z for z in plan["zones"]}
    for a in plan["areas"]:
        style = {**known["plots"], **made["plots"]}.get(a.get("plot_style"))
        if not style:
            out.append(("no yard style", at.get(a["name"], (0, 0)), a["name"]))
        elif any(f not in known["fences"] and f not in made["fences"] for rows in (style.get("fences") or {}).values() if isinstance(rows, list) for f in rows):
            out.append(("yard style names a fence that is not set up", at.get(a["name"], (0, 0)), a["plot_style"]))
        if a["name"] in at and not 0 <= zoned.get(a["name"], {}).get("number", -1) < 20:
            out.append(("no kind of zone", at[a["name"]], a["name"]))
    codes = Counter(z["code"] for z in plan["zones"])
    out += [("zone name used twice or too long", (0, 0), c) for c, n in codes.items() if n > 1 or len(c) > 7]
    out += [("open block without a use", o["at"], o["id"]) for o in plan["open_blocks"] if not o.get("kind") and not o.get("site")]
    return out


def one(name):
    return name, faults(json.loads(gzip.open(OUT/f"{name}.json.gz").read()))


if __name__ == "__main__":
    names = sys.argv[1:] or [r["id"] for r in json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))["regions"]]
    total = 0
    with Pool(min(len(names), workers(.6, 2))) as pool:
        for name, rows in pool.imap(one, names):
            total += len(rows)
            print(name, dict(Counter(r[0] for r in rows)) or "no faults")
            for kind in Counter(r[0] for r in rows):
                print("   ", kind, *[(tuple(round(c) for c in r[1]), r[2]) for r in rows if r[0] == kind][:3])
    sys.exit(bool(total))
