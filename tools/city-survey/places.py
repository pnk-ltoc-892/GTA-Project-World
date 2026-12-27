"""Work out how a finished city is put together: which side of each building faces the street, what belongs to it, and what each block holds.

places.py    needs models.json and blocks.json; writes <area>/places.json and sets.json, and fills in the other two
"""
from collections import Counter, defaultdict
from math import atan2, cos, degrees, floor, hypot, radians, sin
from multiprocessing import Pool
import time

from city import ROOT, area_of, index, inside, load, save, settings, slug, workers
from models import placements
import pe_world_formats as fmt

PARTS = {"night light", "sign", "roof part", "detail layer", "fence or wall", "overlay", "structure", "street object", "small structure", "plant"}
BUILT = {"building", "building with ground", "small structure"}


def zones(area):
    """Named districts, smallest first: (name, x0, y0, x1, y1)."""
    known = settings()["districts"].get(area, {})
    rows = index(ROOT).execute("select label,code,minx,miny,maxx,maxy from zone where type=0").fetchall()
    rows = [((known.get(a) or known.get(b) or [a])[0], x0, y0, x1, y1) for a, b, x0, y0, x1, y1 in rows if not known or a in known or b in known]
    return sorted(rows, key=lambda r: (r[3]-r[1])*(r[4]-r[2]))


def links():
    """Traffic lines in 50-unit bins."""
    from common import network
    nodes, joins = network()
    bins = defaultdict(list)
    for a, rows in joins.items():
        p = nodes[a]
        if p[0] != "car":
            continue
        for row in rows:
            q = nodes.get(row[0])
            if not q or q[0] != "car" or row[0] < a:
                continue
            for i in range(floor(min(p[1], q[1])/50), floor(max(p[1], q[1])/50)+1):
                for j in range(floor(min(p[2], q[2])/50), floor(max(p[2], q[2])/50)+1):
                    bins[i, j].append((p[1], p[2], p[3], q[1], q[2], q[3]))
    return bins


def ray(bins, x, y, z, dx, dy, reach=70):
    """Distance along a direction to the first traffic line at about this height."""
    best, seen = None, set()
    for k in range(int(reach/20)+1):
        cell = floor((x+dx*k*20)/50), floor((y+dy*k*20)/50)
        if cell in seen:
            continue
        seen.add(cell)
        for ax, ay, az, bx, by, bz in bins.get(cell, ()):
            ex, ey = bx-ax, by-ay
            det = dx*ey-dy*ex
            if abs(det) < 1e-6:
                continue
            t, s = ((ax-x)*ey-(ay-y)*ex)/det, ((ax-x)*dy-(ay-y)*dx)/det
            if 0 <= t <= reach and -.02 <= s <= 1.02 and -8 < az+s*(bz-az)-z < 12 and (best is None or t < best):
                best = t
    return best


def street_level(bins, x, y):
    """Height of the nearest traffic line, or None."""
    best = None
    for i in range(floor(x/50)-1, floor(x/50)+2):
        for j in range(floor(y/50)-1, floor(y/50)+2):
            for ax, ay, az, bx, by, bz in bins.get((i, j), ()):
                d = hypot((ax+bx)/2-x, (ay+by)/2-y)
                if best is None or d < best[0]:
                    best = d, (az+bz)/2
    return best and best[1]


def corners(v, pos, quat):
    """World corners of a model's own wall-aligned box."""
    a = radians(v["axis"])
    c, s = cos(a), sin(a)
    x0, y0, x1, y1 = v["box"]
    return [fmt.transform((u*c-w*s, u*s+w*c, 0), pos, quat)[:2] for u, w in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def front(v, pos, quat, bins):
    """Side that faces the street: (side, distance to each side's street, how sure)."""
    ring = corners(v, pos, quat)
    base = pos[2]+v["low"][2]
    # Side k looks along the axis turned by 90k degrees: sides 0..3 are the edges 1-2, 2-3, 3-0, 0-1.
    far = []
    for k in range(4):
        p, q = ring[(k+1) % 4], ring[(k+2) % 4]
        dx, dy = q[1]-p[1], -(q[0]-p[0])
        n = hypot(dx, dy) or 1
        hits = [ray(bins, p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t, base+1, dx/n, dy/n) for t in (.2, .5, .8)]
        hits = sorted(h for h in hits if h is not None)
        far.append(round(hits[len(hits)//2], 1) if len(hits) >= 2 else None)
    glass, total = v["fronts"], sum(v["fronts"])
    look = [g/total if total > 4 else 0 for g in glass]
    near = [max(0, 1-f/70) if f is not None else 0 for f in far]
    best = min((f for f in far if f is not None), default=None)
    score = [.55*look[k]+.45*near[k]+(.15 if far[k] is not None and far[k] <= best+3 else 0) for k in range(4)]
    side = max(range(4), key=score.__getitem__)
    by_look, by_road = max(range(4), key=look.__getitem__), max(range(4), key=near.__getitem__)
    if total > 4 and best is not None and side == by_look == by_road:
        sure = "sure"
    elif max(score) > 0 and (look[side] > .6 or best is not None and near[side] and sum(f is not None for f in far) == 1):
        sure = "likely"
    else:
        sure = "unsure" if max(score) > 0 else "unknown"
    return side, far, sure


def survey(area):
    models, blocks, bins, areas = load("models.json"), load("blocks.json"), links(), zones(area)
    rows = []
    for r in placements(area):
        v = models[str(r[1])]
        quat = fmt.instance_rotation(r[8:12], r[12] or 0)
        x, y = (r[20]+r[22])/2, (r[21]+r[23])/2
        zone = next((z[0] for z in areas if z[1] <= x <= z[3] and z[2] <= y <= z[4]), None)
        rows.append({"id": r[0], "model": r[1], "name": r[2], "type": v["type"], "use": v["use"], "pos": [round(q, 3) for q in r[5:8]], "quat": [round(q, 5) for q in quat],
                     "at": [round(x, 1), round(y, 1)], "span": [round(q, 1) for q in r[20:24]], "district": zone or "", "block": ""})
    grid = defaultdict(list)
    for b in blocks:
        xs, ys = [p[0] for p in b["shape"]], [p[1] for p in b["shape"]]
        for i in range(floor(min(xs)/100), floor(max(xs)/100)+1):
            for j in range(floor(min(ys)/100), floor(max(ys)/100)+1):
                grid[i, j].append(b)
    votes = defaultdict(Counter)
    for p in rows:
        x, y = p["at"]
        near = [b for b in grid.get((floor(x/100), floor(y/100)), ()) if inside(x, y, b["shape"])]
        if near:
            p["block"] = min(near, key=lambda b: b["area"])["id"]
        v = models[str(p["model"])]
        if p["type"] in BUILT:
            side, far, sure = front(v, p["pos"], p["quat"], bins)
            level = street_level(bins, *p["at"])
            p["level"] = round(level if level is not None else p["pos"][2]+v["low"][2], 1)
            p.update(front=side, street=far, sure=sure, ring=[[round(q, 1) for q in c] for c in corners(v, p["pos"], p["quat"])])
            votes[p["model"]][side, sure] += {"sure": 3, "likely": 2, "unsure": 1, "unknown": 0}[sure]
    # What belongs to each building: parts that stand on it, hang on it or lie within its walls.
    cells = defaultdict(list)
    for p in rows:
        if p["type"] in BUILT:
            a, b, c, d = p["span"]
            for i in range(floor((a-3)/40), floor((c+3)/40)+1):
                for j in range(floor((b-3)/40), floor((d+3)/40)+1):
                    cells[i, j].append(p)
    owned, layers = defaultdict(list), defaultdict(list)

    def within(x, y, p, margin):
        r = p["ring"]
        mx, my = sum(q[0] for q in r)/4, sum(q[1] for q in r)/4
        grown = [[q[0]+margin*(1 if q[0] > mx else -1), q[1]+margin*(1 if q[1] > my else -1)] for q in r]
        return inside(x, y, grown)
    size = lambda p: (p["span"][2]-p["span"][0])*(p["span"][3]-p["span"][1])
    for p in rows:
        if p["type"] not in PARTS | BUILT:
            continue
        x, y = p["at"]
        a, b, c, d = p["span"]
        v = models[str(p["model"])]
        low, high = p["pos"][2]+v["low"][2], p["pos"][2]+v["high"][2]
        found = []
        for q in cells.get((floor(x/40), floor(y/40)), ()):
            if q is p or p["type"] in BUILT and (size(q), q["id"]) <= (size(p), p["id"]):
                continue
            w = models[str(q["model"])]
            base, top = q["pos"][2]+w["low"][2], q["pos"][2]+w["high"][2]
            if not (base-2 < high and low < top+12):
                continue
            if p["type"] in ("street object", "plant") and low < max(base, q["level"])+2.5:
                continue  # stands on the ground: part of the block, not of the building
            points = [(a+(c-a)*i/2, b+(d-b)*j/2) for i in range(3) for j in range(3)]
            share = sum(within(*t, q, 2.5) for t in points)/9
            if share >= (.75 if p["type"] in BUILT else .6):
                found.append((share, -size(q), q))
        if found:
            owned[max(found, key=lambda f: f[:2])[2]["id"]].append(p)
            p["part_of"] = max(found, key=lambda f: f[:2])[2]["id"]
        elif p["type"] in ("detail layer", "night light", "overlay") and p["block"]:
            layers[p["block"]].append(p["id"])
    sets = []
    for p in rows:
        if p["type"] not in BUILT or p.get("part_of"):
            continue
        x, y, z, w = p["quat"]
        turn = 2*atan2(z, w)
        c, s = cos(-turn), sin(-turn)
        members, queue = [], list(owned.get(p["id"], ()))
        for q in queue:
            queue += owned.get(q["id"], ())
            dx, dy = q["pos"][0]-p["pos"][0], q["pos"][1]-p["pos"][1]
            members.append({"model": q["model"], "name": q["name"], "type": q["type"], "offset": [round(dx*c-dy*s, 3), round(dx*s+dy*c, 3), round(q["pos"][2]-p["pos"][2], 3)],
                            "turn": round(degrees(2*atan2(q["quat"][2], q["quat"][3])-turn) % 360, 2), "tilted": abs(q["quat"][0])+abs(q["quat"][1]) > .01})
        sets.append({"main": p["model"], "name": p["name"], "placement": p["id"], "block": p["block"], "district": p["district"], "parts": members})
    save(f"{slug(area)}/places.json", rows)
    save(f"{slug(area)}/sets.json", sets)
    held = defaultdict(lambda: [Counter(), Counter(), [], []])
    for p in rows:
        if p["block"]:
            h = held[p["block"]]
            h[0][p["type"]] += 1
            if p["district"]:
                h[1][p["district"]] += 1
            if p["type"] in BUILT and not p.get("part_of"):
                h[2].append(p["id"])
    for k, v in layers.items():
        held[k][3] = v
    return area, len(rows), len(sets), sum(bool(s["parts"]) for s in sets), dict(votes), dict(held)


def main():
    start = time.time()
    models, blocks = load("models.json"), load("blocks.json")
    counts = Counter()
    for v in models.values():
        v.pop("front", None), v.pop("front_sure", None)
        counts.update(v["areas"])
    votes, held, total = defaultdict(Counter), {}, Counter()
    with Pool(workers()) as pool:
        for area, n, sets, full, v, h in pool.imap_unordered(survey, [a for a, _ in counts.most_common()], chunksize=1):
            total.update(objects=n, sets=sets, with_parts=full)
            for m, c in v.items():
                votes[m].update(c)
            for k, (kinds, names, ids, layer) in h.items():
                if k in held:  # a block on the border of two areas
                    held[k][0].update(kinds), held[k][1].update(names), held[k][2].extend(ids), held[k][3].extend(layer)
                else:
                    held[k] = [kinds, names, ids, layer]
    for m, c in votes.items():
        side = Counter()
        for (k, sure), n in c.items():
            side[k] += n
        k, n = side.most_common(1)[0]
        v = models[str(m)]
        v["front"] = k if n else None
        v["front_sure"] = max((s for (a, s), _ in c.items() if a == k), key=["unknown", "unsure", "likely", "sure"].index)
        if len(c) > 1 and n < .6*sum(side.values()):
            v["front_sure"] = "unsure"
    for b in blocks:
        kinds, names, ids, layer = held.get(b["id"], ({}, Counter(), [], []))
        b.update(objects=dict(kinds), district=names.most_common(1)[0][0] if names else "", buildings=ids, layers=layer)
    save("blocks.json", blocks)
    save("models.json", models)
    print(dict(total), "fronts:", dict(Counter(v["front_sure"] for v in models.values() if "front_sure" in v)), round(time.time()-start), "s")


if __name__ == "__main__":
    main()
