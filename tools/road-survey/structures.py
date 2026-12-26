"""Bridges, raised roads and tunnels found by shape along traffic links. Writes structures.json."""
from collections import Counter, defaultdict
from math import dist
from multiprocessing import Pool
import json

from common import ROOT, World, index, is_held, network, place, quantiles as Q, save
from profiles import profiles


def water_level():
    cells = defaultdict(list)
    for poly, a, b, c, d in index(ROOT).execute("select polygon,minx,maxx,miny,maxy from water"):
        z = sum(p[2] for p in json.loads(poly))/len(json.loads(poly))
        for i in range(int(a//250), int(b//250)+1):
            for j in range(int(c//250), int(d//250)+1):
                cells[i, j].append((a, b, c, d, z))
    return lambda x, y: next((q[4] for q in cells.get((int(x//250), int(y//250)), ()) if q[0] <= x <= q[1] and q[2] <= y <= q[3]), None)


def piers(job):
    """Deck thickness and number of pier faces met under each raised link."""
    (i, j), rows = job
    world = World((i*500-40, j*500-40, i*500+540, j*500+540))
    out = []
    for k, x, y, z, dx, dy, length, width in rows:
        under = [z-h[0] for h in world.at(x, y) if h[3] < 0 and .2 < z-h[0] < 6]
        tall = set()
        for off in (0, width/4, -width/4):
            for p in world.cut(x+dy*off, y-dx*off, dx, dy, length/2):
                if p[2]-p[0] < 1.5 and max(p[1], p[3]) < z+.5 and max(p[1], p[3]) > z-7 and abs(p[3]-p[1]) > 3:
                    tall.add(round((p[0]+p[2])/2/6))
        out.append((k, min(under) if under else None, len({t for t in tall if t-1 not in tall}), length))
    return out


def main():
    nodes, _ = network()
    rows = [r for r in profiles() if "width" in r and r["type"] != "off surface"]
    water = water_level()
    ends = defaultdict(list)
    for r in rows:
        for n in r["i"]:
            ends[n].append(r)
    raised, covered = {}, {}
    for k, r in enumerate(rows):
        r["k"] = k
        w = water(r["x"], r["y"])
        below = r["below"][0] if r["below"] else None
        over = w is not None and r["z"]-w > 1 and (below is None or r["z"]-below < w)
        sides = [e if isinstance(e, str) else e[0] for e in r["ends"]]
        edge = [s for s in (r["L"], r["R"]) if s.get("reach", 0) < 48]  # twin decks run on across the gap
        falls = sum(s != "reach" for s in sides)  # drop, void, or a parapet or cable that rises
        r["over_water"] = over
        if falls == 2 and len(edge) == 2 and (over or below and 3.5 < below < 60):
            raised[k] = r
        if r["above"] and r["above"][0] < 14 and sum(s in ("rise", "void", "drop") and e.get("reach", 0) < 25 for s, e in zip(sides, (r["L"], r["R"]))) == 2:
            covered[k] = r

    jobs = defaultdict(list)
    for k, r in raised.items():
        jobs[int(r["x"]//500), int(r["y"]//500)].append((k, r["x"], r["y"], r["z"], r["dx"], r["dy"], r["length"], r["width"]))
    with Pool(14) as pool:
        supports = {q[0]: q[1:] for part in pool.imap_unordered(piers, sorted(jobs.items())) for q in part}

    def groups(some):
        seen, out = set(), []
        for k in sorted(some):
            if k in seen:
                continue
            seen.add(k)
            todo, g = [k], []
            while todo:
                q = some[todo.pop()]
                g.append(q)
                for n in q["i"]:
                    for r in ends[n]:
                        if r["k"] in some and r["k"] not in seen:
                            seen.add(r["k"])
                            todo.append(r["k"])
            out.append(g)
        return out
    result = {}
    for title, some in (("raised", raised), ("tunnel", covered)):
        found = []
        for g in groups(some):
            length = sum(r["length"] for r in g)
            inside = {r["k"] for r in g}
            joins = {r["k"]: r for q in g for n in q["i"] for r in ends[n] if r["k"] not in inside}.values()
            heights = [r["z"]-(water(r["x"], r["y"]) or 0) if r["over_water"] else r["below"][0] if r["below"] else 0 for r in g]
            sup = [supports[r["k"]] for r in g if r["k"] in supports]
            e = [s for r in g for s in (r["L"], r["R"])]
            xs, ys = [r["x"] for r in g], [r["y"] for r in g]
            join_side = [h for r in joins for s in (r["L"], r["R"]) for d, h in s.get("h", {}).items() if d == 8]
            row = dict(x=round(sum(xs)/len(xs)), y=round(sum(ys)/len(ys)), place=place(xs[0], ys[0]), type=Counter(r["type"] for r in g).most_common(1)[0][0], length=round(length), links=len(g),
                       extent=round(dist((min(xs), min(ys)), (max(xs), max(ys)))), width=Q([r["width"] for r in g], (.5,))[0], height=Q(heights, (.5, .95)), water=round(sum(r["over_water"] for r in g)/len(g), 2),
                       grade=Q([abs(r["rise"])/r["length"]*100 for r in g if r["length"] > 8] or [0], (.5, .95)), join_grade=Q([abs(r["rise"])/r["length"]*100 for r in joins if r["length"] > 8] or [0], (.5, .95)),
                       edge=Counter(s.get("next") for s in e).most_common(2), step=Q([s["step"] for s in e if s.get("step") is not None] or [0], (.5,))[0], join_side=Q(join_side, (.1, .5, .9)) if join_side else None,
                       deck=Q([q[0] for q in sup if q[0]] or [0], (.5,))[0], piers=round(sum(q[1] for q in sup)/max(1, sum(q[2] for q in sup))*100, 2) if sup else None, headroom=Q([r["above"][0] for r in g if r["above"]] or [0], (.1, .5)), models=[m for m, _ in Counter(r["model"] for r in g).most_common(8)])
            if length > (25 if title == "raised" else 45) and not any(is_held(x, y) for x, y in zip(xs, ys)):
                found.append(row)
        found.sort(key=lambda r: -r["length"])
        result[title] = found
        print(f"== {title}: {len(found)}, {sum(r['length'] for r in found)/1000:.1f} km")
        for t in ("highway", "road", "street", "track"):
            s = [r for r in found if r["type"] == t]
            if s:
                print(" ", t, len(s), "length", Q([r["length"] for r in s]), "width", Q([r["width"] for r in s]), "height", Q([r["height"][1] for r in s]), "grade95", Q([r["grade"][1] for r in s]), "join grade95", Q([r["join_grade"][1] for r in s]),
                      "headroom", Q([r["headroom"][1] for r in s if r["headroom"][1]] or [0]), "over water", sum(r["water"] > .3 for r in s))
                print("    deck thickness", Q([r["deck"] for r in s if r["deck"]] or [0]), "piers per 100", Q([r["piers"] for r in s if r["piers"]] or [0]), "no pier", sum(not r["piers"] for r in s))
                print("    land beside the first ground link, 8 out:", Q([r["join_side"][1] for r in s if r["join_side"]] or [0]), "edges", Counter(q[0] for r in s for q in r["edge"][:1]).most_common(4))
        for r in found[:14]:
            print("   ", r["x"], r["y"], r["place"], r["type"], r["length"], "w", r["width"], "h", r["height"], "water", r["water"], "g", r["grade"], r["models"][:3])
    save("structures.json", result)
    # Clearance where a road passes under something short
    under = [r["above"][0] for r in rows if r["above"] and r["above"][0] < 25 and r["k"] not in covered]
    print("clearance under crossings", Q(under, (.01, .05, .1, .25, .5, .75)), len(under))


if __name__ == "__main__":
    main()
