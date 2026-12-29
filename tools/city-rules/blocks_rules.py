"""How finished blocks are filled and how they lie on the land: size, share built over, buildings each, what stands in the middle, ground against the streets around. blocks_rules.py

Writes data/city-rules/blocks.json.
"""
from collections import Counter, defaultdict
from math import floor, hypot
from multiprocessing import Pool
import pickle
import sys

from base import CITIES, ROOT, TOWNS, Grid, inside, mid, places, q, save, survey, workers
from streets import Streets


def one(city):
    import pe_neighbourhoods as N
    streets = Streets(city)
    ground = N.Ground(pickle.loads((ROOT/f"analysis/neighbourhoods/{city}.pickle").read_bytes())["ground"])
    mine = defaultdict(list)
    for p in places(city):
        if p["block"] and not p.get("part_of"):
            mine[p["block"]].append(p)
    out = []
    for b in survey("blocks.json"):
        if b["state"] not in ("built", "finished, unlike the map") or b["id"] not in mine or not b["kind"] or b["area"] > 90000:
            continue
        things = mine[b["id"]]
        houses = [p for p in things if p["type"] in N.HOUSES]
        if not houses:
            continue
        shape, xs, ys = b["shape"], [p[0] for p in b["shape"]], [p[1] for p in b["shape"]]
        step = max(4, (b["area"]/300)**.5)
        n = roof = paved = green = rim = rim_built = 0
        zs, levels = [], []
        for i in range(floor(min(xs)/step), floor(max(xs)/step)+1):
            for j in range(floor(min(ys)/step), floor(max(ys)/step)+1):
                x, y = (i+.5)*step, (j+.5)*step
                if not inside(x, y, shape):
                    continue
                n += 1
                over = any(inside(x, y, h["ring"]) for h in houses)
                roof += over
                edge = min(hypot(x-(a[0]+t*(c[0]-a[0])), y-(a[1]+t*(c[1]-a[1]))) for a, c in zip(shape, shape[1:]+shape[:1]) for t in (max(0, min(1, ((x-a[0])*(c[0]-a[0])+(y-a[1])*(c[1]-a[1]))/((c[0]-a[0])**2+(c[1]-a[1])**2 or 1))),))
                if 5 < edge < 16:
                    rim, rim_built = rim+1, rim_built+over
                if not over:
                    hit = ground.at(x, y, houses[0]["level"]+25, houses[0]["level"]-25)
                    if hit:
                        zs.append(hit[0])
                        t = ground.faces[hit[1]][2]
                        g = "grass" in t or "lawn" in t or "hedge" in t or "bush" in t
                        green, paved = green+g, paved+(not g)
        for (ax, ay), (bx, by) in zip(shape, shape[1:]+shape[:1]):
            for k in range(max(1, int(hypot(bx-ax, by-ay)/25))):
                t = (k+.5)/max(1, int(hypot(bx-ax, by-ay)/25))
                h = streets.nearest(ax+(bx-ax)*t, ay+(by-ay)*t, None, 30)
                if h:
                    levels.append(h[2]["z"])
        if n < 12:
            continue
        zs.sort(), levels.sort()
        r = b["rect"]
        out.append(dict(city=city, id=b["id"], kind=b["kind"], district=b["district"], at=b["at"], area=b["area"], long=max(r[2:4]), short=min(r[2:4]), fill=round(b["area"]/(r[2]*r[3]), 2), houses=len(houses), covered=round(roof/n, 2),
                        rim=round(rim_built/rim, 2) if rim else None, green=round(green/max(1, green+paved), 2), uses=dict(Counter(h["use"] for h in houses)), models=len({h["model"] for h in houses}),
                        inside=round(zs[len(zs)*9//10]-zs[len(zs)//10], 2) if len(zs) > 6 else None, around=round(levels[-1]-levels[0], 2) if levels else None,
                        lift=round(zs[len(zs)//2]-levels[len(levels)//2], 2) if zs and levels else None, plants=sum(p["type"] == "plant" for p in things), objects=sum(p["type"] == "street object" for p in things)))
    return city, out


if __name__ == "__main__":
    todo, rows = sys.argv[1:] or CITIES+TOWNS, []
    with Pool(min(len(todo), workers(1., 2))) as pool:
        for city, r in pool.imap_unordered(one, todo, chunksize=1):
            rows += r
    from base import keep
    keep("block-rows.pickle", rows)
    out = {}
    for scope in ("all", *todo):
        for g in ("homes", "apartments", "shops", "mixed", "downtown", "industrial", "public"):
            s = [r for r in rows if r["kind"] == g and scope in ("all", r["city"])]
            if len(s) < 5:
                continue
            pick = lambda k: [r[k] for r in s if r[k] is not None]
            out.setdefault(scope, {})[g] = dict(blocks=len(s), long=q(pick("long"), digits=0), short=q(pick("short"), digits=0), area=q(pick("area"), digits=0), buildings_per_hectare=q([r["houses"]/r["area"]*1e4 for r in s], digits=1),
                                                covered=q(pick("covered")), street_front_built=q(pick("rim")), green=q(pick("green")), different_models=q([r["models"]/r["houses"] for r in s if r["houses"] > 2]), height_inside=q(pick("inside")),
                                                height_around=q(pick("around")), lift_over_street=q(pick("lift")), plants_per_hectare=q([r["plants"]/r["area"]*1e4 for r in s], digits=0), objects_per_hectare=q([r["objects"]/r["area"]*1e4 for r in s], digits=0))
    save("blocks.json", out)
    for g, t in out["all"].items():
        print(g, t)
