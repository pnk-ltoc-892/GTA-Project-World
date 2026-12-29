"""Every real neighbourhood that can be copied: what stands there, how many lots suit copying, its streets, lamps, trees and slopes. sources.py

Writes data/city-rules/sources.json, used to choose a model for each unfinished block.
"""
from collections import Counter, defaultdict
from multiprocessing import Pool

from base import CITIES, TOWNS, kept, mid, places, q, save, survey, workers
from streets import GROUPS, Streets


def one(city):
    import pe_neighbourhood_plan as P
    rows = [r for r in kept("lot-rows.pickle") if r["city"] == city]
    lots = {v["id"]: v for v in kept(f"lots-{city}.pickle")}
    by_place, objects = {p["id"]: p for p in places(city)}, kept(f"objects-{city}.pickle")
    s, by, near = Streets(city), defaultdict(list), defaultdict(list)
    for r in rows:
        by[r["district"]].append(r)
    where = {r["id"]: r["district"] for r in rows}
    for o in objects:
        if o.get("lot") in where:
            near[where[o["lot"]]].append(o)
    out = []
    for d, mine in by.items():
        if len(mine) < 6:
            continue
        good, uses = defaultdict(set), Counter(r["use"] for r in mine)
        for r in mine:
            v = lots[r["id"]]
            try:
                if P.usable(v, dict(districts=[d]), by_place, ()):
                    good[r["use"]].add(r["model"])
            except (KeyError, ValueError, ZeroDivisionError):
                pass
        xs, ys = [r["at"][0] for r in mine], [r["at"][1] for r in mine]
        box = min(xs)-50, min(ys)-50, max(xs)+50, max(ys)+50
        st = [r for r in s.rows if box[0] <= r["x"] <= box[2] and box[1] <= r["y"] <= box[3] and r["type"] in ("street", "road")]
        road, walk = Counter(), Counter()
        for r in st:
            road[r["surface"]] += r["length"]
            for side in (r["L"], r["R"]):
                if side.get("next_tex") and .04 < (side.get("step") or 0) < .7:
                    walk[side["next_tex"]] += r["length"]
        g = Counter(r["group"] for r in mine)
        pick = lambda k: [r[k] for r in mine if r.get(k) is not None]
        plants = Counter(o["name"] for o in near[d] if o["kind"] in ("palm", "tree", "fir or pine", "bush or hedge"))
        lamps = Counter(o["name"] for o in objects if o["kind"] == "lamp" and box[0] <= o["x"] <= box[2] and box[1] <= o["y"] <= box[3])
        yards = Counter()
        for r in mine:
            for t, n in r["surfaces"]:
                if t:
                    yards[t] += n
        out.append(dict(city=city, district=d, lots=len(mine), kind=g.most_common(1)[0][0], mix={k: round(n/len(mine), 2) for k, n in g.most_common(4)}, uses=dict(uses), copyable={k: len(v) for k, v in good.items()}, models=sum(len(v) for v in good.values()),
                        front=mid(pick("front")), setback=mid(pick("setback")), gap=mid([r[f"gap_{k}"] for r in mine for k in ("left", "right") if f"gap_{k}" in r]), lot_width=mid(pick("wide")), lot_depth=mid(pick("deep")), height=mid(pick("roof")), grade=mid([abs(r["rise"])/r["length"]*100 for r in st]),
                        street_width=mid([r["width"] for r in st]), level=mid([r["z"] for r in st]), road=[t for t, _ in road.most_common(2)], pavement=[t for t, _ in walk.most_common(2)], lamp=lamps.most_common(2), plants=plants.most_common(5), yard=[t for t, _ in yards.most_common(4)], at=[round(mid(xs)), round(mid(ys))]))
    return out


if __name__ == "__main__":
    rows = []
    with Pool(min(12, workers(.6, 2))) as pool:
        for r in pool.imap_unordered(one, CITIES+TOWNS, chunksize=1):
            rows += r
    rows.sort(key=lambda r: (-r["models"], r["city"]))
    save("sources.json", rows)
    print(len(rows), "neighbourhoods;", sum(r["models"] for r in rows), "buildings that suit copying")
    for r in rows:
        print(r["city"], r["district"], r["lots"], r["mix"], "copy", r["copyable"], "front", r["front"], "set", r["setback"], "h", r["height"], "grade", r["grade"], r["road"][:1], r["pavement"][:1], [l[0] for l in r["lamp"]], [p[0] for p in r["plants"][:2]])
