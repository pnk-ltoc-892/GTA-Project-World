"""How far the original game keeps objects from its roads: roadside.py   Writes data/city-rules/roadside.json.

For highways, ramps, bridges, junctions, country roads and streets: the distance from the edge of the road to the foot of
every tree, plant, lamp, pole and sign, how many stand in each strip beside the road, and how many hang over or under it.
These are the measurements behind the no-object zones in config/object_rules.json.
"""
from collections import Counter, defaultdict
from math import atan2, cos, hypot, sin
import json

from base import ROOT, Grid, cached, load, q, save
from objects import KINDS, PLANTS

BANDS = (0, 2, 5, 10, 15, 25, 40)
PLANT = {k for k, _ in PLANTS}-{"hydrant"}


def objects():
    """(x, y, z of the foot, height, half width, kind, name) of every loose original object and plant."""
    from pe_region_surfaces import index
    feet = load("feet.json")
    rows = index(ROOT).execute("""select p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,lower(i.name),p.category,s.minx,s.maxx,s.miny,s.maxy,p.mesh_bounds from placement p join model_binding b on b.id=p.binding_id
        join ide i on i.id=b.ide_id join placement_spatial s on s.id=p.id where p.is_lod=0 and p.interior in (0,13) and p.category in ('vegetation','other')""")
    for x, y, z, a, b, c, d, name, cat, x0, x1, y0, y1, bounds in rows:
        table = PLANTS if cat == "vegetation" else KINDS
        kind = next((k for k, r in table if r.search(name)), "other plant" if cat == "vegetation" else None)
        if not kind or name.startswith("lod") or "shad" in name:
            continue
        foot, t = feet.get(name, (0, 0, 0, 0, 0, 0)), 2*atan2(c, d)
        yield x+foot[0]*cos(t)-foot[1]*sin(t), y+foot[0]*sin(t)+foot[1]*cos(t), z+foot[2], x1-x0, y1-y0, kind, name


def main():
    grid, arms = Grid(30), Counter()
    rows = [r for r in cached("profiles.pickle", None) if r["type"] in ("highway", "road", "street") and "width" in r and r["width"] < 50]
    for r in rows:
        for n in r["i"]:
            arms[n] += 1
    km = Counter()
    for r in rows:
        low = min((h for k in "LR" for d, h in (r[k] or {}).get("h", {}).items() if d in (5, 8, 12)), default=0)
        r["group"] = "highway bridge" if r["type"] == "highway" and low < -5 else "ramp" if r["type"] == "highway" and r["width"] < 13 and max(arms[n] for n in r["i"]) > 2 else r["type"]
        km[r["group"]] += r["length"]/1000
        n = max(1, round(r["length"]/20))
        for k in range(n):
            s = ((k+.5)/n-.5)*r["length"]
            grid.add(r["x"]+r["dx"]*s, r["y"]+r["dy"]*s, r)
    out = defaultdict(lambda: defaultdict(list))
    over = defaultdict(Counter)
    for x, y, z, w, h, kind, name in objects():
        best = {}
        for d, r in grid.near(x, y, 60):
            if d < best.get(r["group"], (99,))[0]:
                best[r["group"]] = d, r
        for g, (d, r) in best.items():
            u, v = x-r["x"], y-r["y"]
            across, along = -u*r["dy"]+v*r["dx"], u*r["dx"]+v*r["dy"]
            if abs(along) > r["length"]/2+12:
                continue
            off = abs(across)-r["width"]/2
            if z < r["z"]-5:  # stands below a raised road
                over[g]["below, within 5 of the deck" if off < 5 else "below, further out"] += 1
                continue
            if z > r["z"]+6:
                continue
            group = "tree" if kind in ("tree", "palm", "fir or pine", "other plant") else "bush" if kind in PLANT else kind
            if off < 45:
                out[g][group].append((off, name, round(x), round(y), 2*max(0, min(w, h)/2)))
    table = {}
    for g, kinds in out.items():
        table[g] = dict(km=round(km[g], 1), below=dict(over[g]), kinds={})
        for k, v in sorted(kinds.items(), key=lambda t: -len(t[1])):
            if len(v) < 12:
                continue
            offs = [o[0] for o in v]
            table[g]["kinds"][k] = dict(count=len(v), from_edge=q(offs, (.02, .05, .1, .25, .5)), on_the_road=sum(o < -.5 for o in offs), per_km={f"{a} to {b}": round(sum(a <= o < b for o in offs)/km[g], 2) for a, b in zip(BANDS, BANDS[1:])}, models=Counter(o[1] for o in v).most_common(3))
    save("roadside.json", table)
    for g, t in table.items():
        print(g, t["km"], "km", t["below"])
        for k in ("tree", "bush", "lamp", "road sign", "wire pole", "billboard", "barrier"):
            if k in t["kinds"]:
                print("   ", k, {a: b for a, b in t["kinds"][k].items() if a != "models"})


if __name__ == "__main__":
    main()
