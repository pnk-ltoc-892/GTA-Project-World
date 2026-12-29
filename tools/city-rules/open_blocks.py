"""What finished cities do with ground that is not built over: parks, squares, car parks, yards, open land. open_blocks.py [city ...]

Every block of a finished city is sampled: kind of ground, benches, trees, lamps, parked cars, height. Blocks that are hardly built
are sorted by what they are; for built blocks the share of car park and green is kept. Writes data/city-rules/open_blocks.json.
"""
from collections import Counter, defaultdict
from math import floor
from multiprocessing import Pool
import sys

from base import CITIES, NAMES, TOWNS, Grid, inside, keep, kept, load, mid, places, q, save, survey, workers
from objects import kind as thing
from special import cover, every_piece, land, parked_cars

FACTS = ("trees", "benches", "lamps", "bins", "loose", "cars")


def sort(r):
    """What an open block is, from its ground and what stands on it."""
    g, ha = r["ground"], r["area"]/1e4
    soft = g.get("grass", 0)+g.get("soil", 0)
    if g.get("sand", 0) > .4:
        return "beach or sand"
    if g.get("parking", 0) > .3 or r["cars"]/ha > 12 and soft < .4:
        return "car park"
    if soft > .5:
        return "park" if r["benches"]/ha > .8 or r["lamps"]/ha > 3 and r["trees"]/ha > 5 or g.get("paved", 0) > .12 and r["trees"]/ha > 6 else "green land with trees" if r["trees"]/ha > 6 else "open grass or soil"
    if r["benches"]/ha > 1.5 or r["trees"]/ha > 12 and r["loose"]/ha < 8:
        return "square"
    return "paved yard"


def one(job):
    city, part, of = job
    from streets import GROUPS
    pieces, road = every_piece(), set(load("textures.json")[city]["road"])
    mine, parked, out = defaultdict(list), Grid(60), []
    for c in parked_cars():
        parked.add(c[0], c[1], c)
    for p in places(city):
        if p["block"]:
            mine[p["block"]].append(p)
    blocks = [b for b in survey("blocks.json") if b["id"] in mine or b["place"] == NAMES[city]]
    blocks = sorted((b for b in blocks if 500 < b["area"] < 160000), key=lambda b: (b["at"][0]//300, b["at"][1]))
    size = len(blocks)/of
    for b in blocks[int(part*size):int((part+1)*size)]:
        shape, things = b["shape"], [p for p in mine[b["id"]] if p["type"] not in ("interior", "night light")]
        if not things:
            continue
        xs, ys = [p[0] for p in shape], [p[1] for p in shape]
        ground = land((min(xs), min(ys), max(xs), max(ys)), pieces)
        houses = [p for p in things if p["type"] in ("building", "building with ground") and "ring" in p]
        level = mid([p["pos"][2] for p in things if p["type"] in ("street object", "plant")]) or mid([p["pos"][2] for p in things])
        step, n, tex, roof, total, zs = max(3, (b["area"]/260)**.5), Counter(), Counter(), 0, 0, []
        for i in range(floor(min(xs)/step), floor(max(xs)/step)+1):
            for j in range(floor(min(ys)/step), floor(max(ys)/step)+1):
                x, y = (i+.5)*step, (j+.5)*step
                if not inside(x, y, shape):
                    continue
                total += 1
                if any(inside(x, y, h["ring"]) for h in houses):
                    roof += 1
                    continue
                hit = ground.at(x, y, level+20, level-30)
                if hit:
                    f = ground.faces[hit[1]]
                    c = cover(f[2], f[3], road)
                    n[c] += 1
                    tex[f[2]] += c != "road"
                    zs.append(hit[0])
        known = sum(n.values())
        if total < 12 or known+roof < .5*total:
            continue
        zs.sort()
        kinds = Counter(thing(p) for p in things)
        x, y = b["at"]
        reach = max(max(xs)-min(xs), max(ys)-min(ys))
        r = dict(id=b["id"], city=city, district=b["district"], at=b["at"], area=b["area"], kind=b["kind"], built=round(roof/total, 2), ground={k: round(v/max(1, known), 2) for k, v in n.items()}, textures=[t for t, v in tex.most_common(3) if v],
                 trees=sum(kinds[k] for k in ("tree", "palm", "fir or pine")), benches=kinds["bench or table"], lamps=kinds["lamp"]+kinds["path light"], bins=kinds["street bin"], loose=kinds["skip or dumpster"]+kinds["rubbish"], cars=sum(inside(c[0], c[1], shape) for _, c in parked.near(x, y, reach)),
                 rise=round(zs[len(zs)*9//10]-zs[len(zs)//10], 1) if len(zs) > 5 else None, uses=dict(Counter(GROUPS.get(h["use"], "other") for h in houses)), plants=[k for k, _ in Counter(p["name"].lower() for p in things if p["type"] == "plant").most_common(4)], things=[k for k, _ in Counter(p["name"].lower() for p in things if p["type"] == "street object").most_common(5)])
        if r["built"] < .1 and len(houses) <= 2:
            r["open"] = sort(r)
        out.append(r)
    keep(f"open-{city}-{part}.pickle", out)
    return city, part, out


def main():
    todo, rows = sys.argv[1:] or CITIES+TOWNS, []
    every_piece(), parked_cars()
    big = ("los-santos", "vice-city", "liberty-city", "las-venturas", "san-fierro", "carcer-city", "sa-countryside", "upstate-liberty", "cottonmouth")
    jobs = [(c, k, 6 if c in big else 2) for c in todo for k in range(6 if c in big else 2)]
    with Pool(min(len(jobs), workers(.6, 2.5))) as pool:
        for city, part, out in pool.imap_unordered(one, jobs, chunksize=1):
            rows += out
            print(city, part, len(out), flush=True)
    keep("open-block-rows.pickle", rows)
    summary(rows)


def summary(rows):
    out = {"open": {}, "built": {}}
    for scope in ("all", *CITIES, *TOWNS):
        some = [r for r in rows if scope in ("all", r["city"])]
        for k in sorted({r.get("open") for r in some} - {None}):
            s = [r for r in some if r.get("open") == k]
            if len(s) < (3 if scope == "all" else 4):
                continue
            rate = lambda f: q([r[f]/r["area"]*1e4 for r in s], (.25, .5, .75), 1)
            out["open"].setdefault(scope, {})[k] = dict(blocks=len(s), area=q([r["area"] for r in s], (.1, .25, .5, .75, .9), 0), ground={g: round(sum(r["ground"].get(g, 0) for r in s)/len(s), 2) for g in ("grass", "soil", "paved", "parking", "sand", "road")}, per_hectare={f: rate(f) for f in FACTS},
                                                         rise=mid([r["rise"] for r in s if r["rise"] is not None], 1), textures=[t for t, _ in Counter(t for r in s for t in r["textures"][:2]).most_common(5)], plants=[t for t, _ in Counter(t for r in s for t in r["plants"][:2]).most_common(5)], things=[t for t, _ in Counter(t for r in s for t in r["things"][:3]).most_common(6)],
                                                         examples=[[r["city"], *r["at"], r["area"]] for r in sorted(s, key=lambda r: -(r["trees"]+3*r["benches"]+r["lamps"]+r["cars"])/r["area"]**.5)[:4]])
        for k in ("homes", "apartments", "shops", "mixed", "downtown", "industrial", "public"):
            s = [r for r in some if r["kind"] == k and "open" not in r]
            if len(s) >= 6:
                out["built"].setdefault(scope, {})[k] = {g: round(sum(r["ground"].get(g, 0)*(1-r["built"]) for r in s)/len(s), 2) for g in ("grass", "soil", "paved", "parking")} | dict(blocks=len(s), with_car_park=round(sum(r["ground"].get("parking", 0)*(1-r["built"])*r["area"] > 250 for r in s)/len(s), 2), cars_per_hectare=q([r["cars"]/r["area"]*1e4 for r in s], (.5, .9), 1))
    out["share_open"] = {c: round(sum("open" in r for r in rows if r["city"] == c)/max(1, sum(r["city"] == c for r in rows)), 2) for c in CITIES+TOWNS}
    save("open_blocks.json", out)
    print(len(rows), "blocks", {c: v for c, v in out["share_open"].items()})
    for k, v in out["open"]["all"].items():
        print(k, v)
    for k, v in out["built"]["all"].items():
        print(k, v)


if __name__ == "__main__":
    main()
