"""Judge every block: what stands there, ground level, district type, and which buildings of the catalogue fit the drawn shapes: grade.py

Fills in blocks.json, and writes recipes.json (what finished districts are made of), sites.json (groups of buildings missing on open
land) and fill.json (totals for each place to fill).
"""
from collections import Counter, defaultdict
from math import floor, hypot
from multiprocessing import Pool
import time

from city import DATA, ROOT, area_of, inside, load, save, settings, slug, workers
from places import BUILT

STEP = 14


def guess(b):
    """District type from the drawing alone."""
    mix, drawn = b["mix"], b["drawn"]
    white, green = mix.get("building", 0), mix.get("dark green", 0)+mix.get("light green", 0)
    areas = sorted(d["area"] for d in drawn)
    middle = areas[len(areas)//2] if areas else 0
    if b["verge"]:
        return "verge"
    if b["mix"].get("snow", 0) > .3:
        return "open land"
    if not drawn or white < .02:
        return "open land" if mix.get("light green", 0) > .5 else "park" if green > .5 else "beach" if mix.get("sand", 0) > .4 else "paved"
    if any(d["area"] > 15000 and .72 < d["fill"] < .93 for d in drawn) and len(drawn) < 4:
        return "stadium"
    if middle < 420 and len(drawn) >= 3 and white < .6:
        return "homes"
    if mix.get("brown", 0) > .25 or b["water_side"] > .3*b["border"] and white < .45:
        return "industrial"
    if green > .55 and white < .3:
        return "park"
    if white > .55 and middle > 700:
        return "downtown"
    return "mixed shops"


def quart(values, digits=1):
    v = sorted(values)
    return [round(v[int(q*(len(v)-1))], digits) for q in (.1, .5, .9)] if v else None


def cover(shape, rings):
    """Share of a drawn shape that lies on real buildings."""
    xs, ys = [q[0] for q in shape], [q[1] for q in shape]
    n = hit = 0
    for i in range(7):
        for j in range(7):
            x, y = min(xs)+(max(xs)-min(xs))*(i+.5)/7, min(ys)+(max(ys)-min(ys))*(j+.5)/7
            if inside(x, y, shape):
                n += 1
                hit += any(inside(x, y, r) for r in rings)
    return hit/n if n else 0


def around(bins, shape):
    xs, ys = [q[0] for q in shape], [q[1] for q in shape]
    seen = {}
    for i in range(floor(min(xs)/100), floor(max(xs)/100)+1):
        for j in range(floor(min(ys)/100), floor(max(ys)/100)+1):
            for r in bins.get((i, j), ()):
                seen[id(r)] = r
    return list(seen.values())


def levels(job):
    """Surfaces at points: (height, the original game's or ours)."""
    from pe_region_surfaces import Bins, finished_faces, upward
    from pe_region_terrain import installed_extras
    box, points = job
    bins = Bins()
    for pid, kind, name, faces in finished_faces(ROOT, box)[0]:
        for f in faces:
            if upward(f):
                bins.add(f, "original")
    for *_, faces in installed_extras(ROOT, box, lambda x, y: True, True):
        for f in faces:
            if upward(f):
                bins.add(f, "ours")
    return [(block, [(round(z, 2), o) for z, o in bins.heights(x, y) if z > -110]) for block, x, y in points]


def ground(blocks):
    tiles = defaultdict(list)
    for b in blocks:
        xs, ys = [q[0] for q in b["shape"]], [q[1] for q in b["shape"]]
        step = max(STEP, (b["area"]/60)**.5)  # about 60 points at most
        for i in range(floor(min(xs)/step), floor(max(xs)/step)+1):
            for j in range(floor(min(ys)/step), floor(max(ys)/step)+1):
                x, y = (i+.5)*step, (j+.5)*step
                if inside(x, y, b["shape"]):
                    tiles[floor(x/600), floor(y/600)].append((b["id"], x, y))
    jobs = sorted((((i*600, j*600, i*600+600, j*600+600), p) for (i, j), p in tiles.items()), key=lambda q: -len(q[1]))
    found = defaultdict(list)
    with Pool(workers()) as pool:
        for rows in pool.imap_unordered(levels, jobs):
            for name, zs in rows:
                found[name].append(zs)
    out = {}
    for name, rows in found.items():
        # Original pieces can include towers and decks, so take the surface nearest the block's usual level.
        tops = sorted(max(zs)[0] for zs in rows if zs)
        if not tops:
            continue
        usual = tops[len(tops)//4]
        near = [min(zs, key=lambda q: abs(q[0]-usual)) for zs in rows if zs]
        z = sorted(q[0] for q in near)
        out[name] = {"level": round(z[len(z)//2], 1), "range": round(z[int(.95*(len(z)-1))]-z[int(.05*(len(z)-1))], 1),
                     "original": round(sum(q[1] == "original" for q in near)/len(near), 2), "bare": round(1-len(near)/len(rows), 2)}
    return out


def settlement(x, y):
    for name, (a, b, c, d) in settings()["fill_areas"].items():
        if a <= x <= c and b <= y <= d:
            return name
    name = area_of(x, y)
    return "Other land" if name == "Unzoned" else name


def content(mine):
    """District type from the real buildings of a block."""
    if not mine:
        return ""
    n, uses = len(mine), Counter(v["use"] for _, v in mine)
    share = lambda *names: sum(uses[u] for u in names)/n
    roofs, plots = sorted(v["roof"] for _, v in mine), sorted((v["box"][2]-v["box"][0])*(v["box"][3]-v["box"][1]) for _, v in mine)
    tall = roofs[int(.75*(n-1))]
    if tall >= 30 or share("high-rise", "office") >= .4:
        return "downtown"
    if share("industrial") >= .4:
        return "industrial"
    if share("apartments", "hotel") >= .4:
        return "apartments"
    if share("house") >= .5 or n > 2 and plots[n//2] < 320 and roofs[n//2] < 10:
        return "homes"
    if share("shop", "garage or fuel") >= .35:
        return "shops"
    return "public" if share("public") >= .4 else "mixed"


def recipes(blocks, real):
    """What a finished block of each type is made of, over all cities."""
    groups = defaultdict(list)
    for b in blocks:
        if b.get("kind") and b["area"] > 1500 and b["state"] == "built":
            groups[b["kind"]].append(b)
    out = {}
    for kind, rows in sorted(groups.items()):
        area = sum(b["area"] for b in rows)
        mine = [real[i] for b in rows for i in b["buildings"]]
        things = Counter()
        for b in rows:
            things.update(b["objects"])
        out[kind] = {"blocks": len(rows), "places": dict(Counter(area_of(*b["at"]) for b in rows).most_common(6)), "block_size": quart([b["area"] for b in rows]),
                     "building_share": quart([b["mix"].get("building", 0) for b in rows], 2), "buildings_per_hectare": round(len(mine)/area*1e4, 2),
                     "height": quart([v["roof"] for _, v in mine]), "uses": dict(Counter(v["use"] for _, v in mine).most_common()),
                     "to_street": quart([min(f for f in p["street"] if f is not None) for p, _ in mine if any(f is not None for f in p["street"])]),
                     "objects_per_hectare": {k: round(n/area*1e4, 2) for k, n in things.most_common()},
                     "objects_range": quart([sum(b["objects"].values())/b["area"]*1e4 for b in rows])}
    return out


def fits(shape, stock):
    """Catalogue buildings whose length, width and filled share of the rectangle match, best first."""
    w, s = shape["rect"][2:4]
    found = []
    for x, y, full, m in stock.get(round(w/12), ()):
        if abs(x-w) <= max(3, .12*w) and abs(y-s) <= max(3, .12*s) and abs(full-shape["fill"]) < .25:
            found.append((abs(x-w)/w+abs(y-s)/s+abs(full-shape["fill"]), m))
    found.sort()
    return len(found), [m for _, m in found[:60]]


def main():
    start = time.time()
    models, blocks, loose = load("models.json"), load("blocks.json"), load("loose.json")
    real, bins, structures = {}, defaultdict(list), Counter()
    areas = {a for v in models.values() for a in v["areas"]}
    for area in areas:
        for p in load(f"{slug(area)}/places.json"):
            if p["type"] in BUILT and not p.get("part_of"):
                real[p["id"]] = p, models[str(p["model"])]
            if "ring" in p or p["type"] == "structure" and p["span"][2]-p["span"][0] > 6 and p["span"][3]-p["span"][1] > 6:
                a, b, c, d = p["span"]
                ring = p.get("ring") or [[a, b], [c, b], [c, d], [a, d]]
                for i in range(floor(a/100), floor(c/100)+1):
                    for j in range(floor(b/100), floor(d/100)+1):
                        bins[i, j].append(ring)
    drawn = [d for b in blocks for d in b["drawn"]]+loose
    for d in drawn:
        d["built"] = round(cover(d["shape"], around(bins, d["shape"])), 2)
    test = [d for b in blocks if area_of(*b["at"]) == "Los Santos" for d in b["drawn"] if d["area"] > 100]
    print("test on Los Santos: drawn shapes with a real building:", sum(d["built"] >= .5 for d in test), "of", len(test), round(time.time()-start), "s")

    marks = set(settings()["landmarks"].split())
    stock = defaultdict(list)
    for m, v in models.items():
        v["special"] = v["name"] in marks or v.get("type", "").startswith("building") and (v["use"] in ("public", "airport") or v["roof"] > 150)
        if v["type"] == "building" and not v["special"] and v["roof"] > 3 and v["gap"] < .15:
            x, y = sorted((v["box"][2]-v["box"][0], v["box"][3]-v["box"][1]), reverse=True)
            for k in range(round(x*.86/12)-1, round(x*1.15/12)+2):
                stock[k].append((x, y, v["tall"], m))
    want = []
    for b in blocks:
        b["place"], b["guess"] = settlement(*b["at"]), guess(b)
        b["kind"] = content([real[i] for i in b["buildings"]])
        b["dense"] = round(sum(n for k, n in b["objects"].items() if k not in ("ground", "water", "road or paving"))/b["area"]*1e4, 1)
        small = sum(1 for i in b["buildings"] if real[i][1]["roof"] > 2.6)
        b["city"] = sum(n for k, n, _ in b["streets"] if k[:2] == "CR") >= .6*max(1, b["street_side"])
        blank = not b["drawn"] and b["city"] and 1500 < b["area"] < 40000 and b["street_side"] > .75*b["border"] and b["mix"].get("dark green", 0) < .5 and b["mix"].get("sand", 0) < .4
        if b["guess"] == "verge":
            b["state"] = "nothing to build"
        elif b["drawn"]:
            area = sum(d["area"] for d in b["drawn"])
            done = sum(d["area"] for d in b["drawn"] if d["built"] >= .4)/area
            b["state"] = "built" if done >= .6 else "partly built" if small else "empty"
        else:
            b["state"] = "built" if small else "blank" if blank else "no buildings drawn"
        if b["state"] in ("partly built", "empty", "blank"):
            want.append(b)
    found = ground(want)
    print(len(want), "blocks measured for ground", round(time.time()-start), "s")
    for b in want:
        g = b["ground"] = found.get(b["id"])
        # On the original game's own ground, with its own objects around, the map's drawing is just out of date.
        inside_fill = b["place"] in settings()["fill_areas"]
        if inside_fill and b["dense"] < 3:
            continue  # bare ground in a city still to be filled
        if g and g["original"] > .6 and (b["dense"] >= 6 or b["state"] == "partly built"):
            b["state"] = "finished, unlike the map" if b["state"] != "blank" else "no buildings drawn"
        elif b["state"] == "blank" and g and g["original"] > .6:
            b["state"] = "no buildings drawn"
    for b in blocks:
        if b["state"] in ("empty", "partly built", "blank"):
            size = "small" if b["area"] < 4000 else "medium" if b["area"] < 12000 else "large"
            b["group"] = f"{'nothing drawn' if b['state'] == 'blank' else b['guess']}, {size}"
            for d in b["drawn"]:
                if d["built"] < .4:
                    d["fit_count"], d["fits"] = fits(d, stock)
    # Missing buildings on open land, grouped when less than 80 units apart.
    left, sites = [d for d in loose if d["built"] < .4], []
    while left:
        group = [left.pop()]
        for a in group:
            near = [d for d in left if hypot(d["rect"][0]-a["rect"][0], d["rect"][1]-a["rect"][1])-(d["rect"][2]+a["rect"][2])/2 < 80]
            group += near
            ids = {id(d) for d in near}
            left = [d for d in left if id(d) not in ids]
        x, y = sum(d["rect"][0] for d in group)/len(group), sum(d["rect"][1] for d in group)/len(group)
        for d in group:
            d["fit_count"], d["fits"] = fits(d, stock)
        sites.append({"id": f"S{round(x)//10}_{round(y)//10}", "at": [round(x), round(y)], "place": settlement(x, y), "drawn": group})
    # Elsewhere on the original game's ground the drawing is just out of date; in a city to fill it still counts.
    for s, zs in zip(sites, spots([s["at"] for s in sites])):
        s["ours"] = bool(zs) and (max(zs)[1] == "ours" or s["place"] in settings()["fill_areas"])
    sites = [s for s in sites if s["ours"]]
    fill = {}
    for b in blocks:
        if b["state"] in ("empty", "partly built", "blank"):
            f = fill.setdefault(b["place"], Counter())
            f[b["state"]] += 1
            f["area"] += b["area"]
            f["shapes"] += sum(d["built"] < .4 for d in b["drawn"])
            f["with_fit"] += sum(d.get("fit_count", 0) > 0 for d in b["drawn"])
    for s in sites:
        f = fill.setdefault(s["place"], Counter())
        f["sites"] += 1
        f["shapes"] += len(s["drawn"])
        f["with_fit"] += sum(d["fit_count"] > 0 for d in s["drawn"])
    save("blocks.json", blocks)
    save("models.json", models)
    save("sites.json", sites)
    save("recipes.json", recipes(blocks, real), 1)
    save("fill.json", {k: dict(v) for k, v in sorted(fill.items(), key=lambda q: -q[1]["area"])}, 1)
    print(dict(Counter(b["state"] for b in blocks)), len(sites), "sites", round(time.time()-start), "s")
    for k, v in sorted(fill.items(), key=lambda q: -q[1]["area"]):
        print(f"  {k:32}", dict(v))


def spots(points):
    jobs = [((x-20, y-20, x+20, y+20), [(k, x, y)]) for k, (x, y) in enumerate(points)]
    if not jobs:
        return []
    with Pool(workers()) as pool:
        return [rows[0][1] for rows in pool.imap(levels, jobs, chunksize=4)]


if __name__ == "__main__":
    main()
