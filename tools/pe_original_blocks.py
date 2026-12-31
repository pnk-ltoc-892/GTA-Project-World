"""Blocks whose edge is an original street: holes of the original world that our own ground fills. pe_original_blocks.py <region>

In half-built cities the original has the streets and their pavements, but nothing between them. Our ground closes those holes.
Each such piece of ground becomes an outline for houses, like the blocks between our own streets. The original pavement beside it
and the middle lines of the original streets are kept in analysis/regions/<region>/original.pickle; the planner and the checks of
the finished city take them for streets (borrowed). Part of the step "plots" of build_region.py; does nothing in other regions.
"""
from collections import defaultdict
from math import floor, hypot
from pathlib import Path
import gzip
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
BESIDE = 26.  # original streets are read this far around a block
GROUND = ("terrain", "road", "building with ground")  # kinds of original models that carry the ground of a town
FULL = .5  # a block with more of its land under original things is no empty block
TWICE = .3  # a planned block with more of its land inside a block of our own new streets is that block
RIM = .35  # share of a block's edge that has to lie along original ground; the others are blocks of our own streets
WORDS = ("road", "freeway", "hiway", "crosswalk", "lines", "tar", "asphalt")  # in the name of a roadway's texture


def borrowed(region):
    """dict(faces, lines) of the original streets around the blocks of a region, or an empty one."""
    path = ROOT/f"analysis/regions/{region}/original.pickle"
    return dict(dict(faces=[], lines=[], busy=set(), land=[]), **(pickle.loads(path.read_bytes()) if path.exists() else {}))


def loops(triangles):
    """Closed outlines of some triangles given by point numbers: [[number]], the land on the left."""
    edges = set()
    for t in triangles:
        for a, b in zip(t, (*t[1:], t[0])):
            if (b, a) in edges:
                edges.remove((b, a))
            else:
                edges.add((a, b))
    after, out = defaultdict(list), []
    for a, b in sorted(edges):
        after[a].append(b)
    while after:
        start = here = min(after)
        ring, at = [], {}
        while here in after:
            if here in at:  # a point that two outlines share: cut the finished one off
                out.append(ring[at[here]:])
                for p in ring[at[here]:]:
                    at.pop(p, None)
                ring = ring[:len(out[-1])*-1]
            at[here] = len(ring)
            ring.append(here)
            q = after[here].pop()
            if not after[here]:
                del after[here]
            here = q
        if here in at:
            out.append(ring[at[here]:])
    return [r for r in out if len(r) > 2]


def even(points, step=.6):
    """An outline without the points that lie on a straight line."""
    out = [tuple(p[:2]) for p in points]
    k = 0
    while k < len(out) and len(out) > 4:
        (ax, ay), (bx, by), (cx, cy) = out[k-1], out[k], out[(k+1) % len(out)]
        d = hypot(cx-ax, cy-ay)
        if d > 0 and abs((bx-ax)*(cy-ay)-(by-ay)*(cx-ax))/d < step*.1:
            out.pop(k)
        else:
            k += 1
    return out


def look_of(texture, roads):
    """"road" or "pave", as the planner calls the faces of our own streets."""
    t = texture.lower()
    return "road" if t in roads or any(w in t for w in WORDS) else "pave"


def covered(flat, own, parts=16):
    """Share of an outline's land that lies inside one of our own blocks. own: [[(x, y), ...]]"""
    from pe_neighbourhood_plan import inside
    x0, y0, x1, y1 = min(p[0] for p in flat), min(p[1] for p in flat), max(p[0] for p in flat), max(p[1] for p in flat)
    near = [r for r in own if min(p[0] for p in r) < x1 and max(p[0] for p in r) > x0 and min(p[1] for p in r) < y1 and max(p[1] for p in r) > y0]
    spots = [q for i in range(parts) for j in range(parts) if inside(*(q := (x0+(x1-x0)*(i+.5)/parts, y0+(y1-y0)*(j+.5)/parts)), flat)]
    return sum(any(inside(*q, r) for r in near) for q in spots)/len(spots) if spots else 0.


def find(region, build, roads, planned):
    """(outlines, dict(faces, lines, busy)). planned: the plan of the region, with the streets of the original map."""
    from common import World
    from pe_neighbourhoods import settings as rule_book
    from pe_neighbourhood_plan import inside
    from pe_plots import area, rings
    from pe_region_complete import pieces
    from pe_road_cut import ground_parts, joined
    lines = [[tuple(p[:2]) for p in s["points"]] for s in planned["streets"] if s["built"]]
    if not lines:
        return [], None
    plan, points = joined(ground_parts(ROOT, roads["area"])), roads["new"]["points"]
    near = {(floor(x/60)+i, floor(y/60)+j) for l in lines for x, y in l for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)}
    rows = []
    for n, p, corners in pieces(roads, plan):
        if (floor(corners[0][0]/60), floor(corners[0][1]/60)) in near:
            rows.append(p if isinstance(p, tuple) else tuple(plan["triangles"][n]))
    textures = {t.lower() for c in rule_book()["cities"].values() for t in c["road"]}
    own, out, faces, busy = {(round(q[0]), round(q[1])) for a, b in roads["rim"] for q in (a, b)}, [], {}, set()
    def streets_of(world, but=None):
        for cell in world.cells.values():
            for f in cell:
                if world.names[f[4]][1] == "road" and (f[1][0]-f[0][0])*(f[2][1]-f[0][1])-(f[1][1]-f[0][1])*(f[2][0]-f[0][0]) > 0 and not (but and inside(sum(q[0] for q in f[:3])/3, sum(q[1] for q in f[:3])/3, but)):
                    faces[tuple(tuple(round(v, 2) for v in p) for p in f[:3])] = look_of(f[3], textures)
    for r in loops(rows):
        ring = [tuple(map(float, points[i][:3])) for i in r]
        size = area(ring)
        if not build["smallest"] < abs(size) < 120000:
            continue
        x0, y0, x1, y1 = min(p[0] for p in ring), min(p[1] for p in ring), max(p[0] for p in ring), max(p[1] for p in ring)
        world, count, along = World((x0-BESIDE, y0-BESIDE, x1+BESIDE, y1+BESIDE)), 0, 0
        for a, b in zip(ring, ring[1:]+ring[:1]):
            d = hypot(b[0]-a[0], b[1]-a[1])
            if d < .5:
                continue
            x, y = (a[0]+b[0])/2, (a[1]+b[1])/2
            along += d
            beside = [h for s in (-1.5, 1.5) for h in world.at(x+(b[1]-a[1])/d*s, y-(b[0]-a[0])/d*s) if abs(h[0]-(a[2]+b[2])/2) < 2 and world.names[h[2]][1] == "road"]
            count += d if beside and (round(a[0]), round(a[1])) not in own else 0
        if not along or count < RIM*along:
            continue
        flat = [p[:2] for p in ring]
        spots = [(i, j) for i in range(floor(x0), floor(x1)+1) for j in range(floor(y0), floor(y1)+1) if inside(i+.5, j+.5, flat)]
        full = {(i, j) for i, j in spots if any(world.names[h[2]][1] != "terrain" for h in world.at(i+.5, j+.5))}  # something original stands or hangs there
        if len(full) > FULL*len(spots):
            continue  # the original town fills this block already
        out.append(dict(ring=[[round(v, 2) for v in p] for p in even(ring)], by="original"))
        streets_of(world)
        busy |= full
    # Blocks of the plan on the original's own land: nothing of ours lies there, so the original ground gives the heights.
    from pe_mend_ground import ours
    from pe_old_roadside import kind_of, own_roads
    from pe_roadside import FAR, Near
    kind, town = lambda world, n: kind_of(*world.names[n][:2]), Near(own_roads(region, others=True), 150., 12.)
    closed = [[tuple(p[:2]) for p in r] for r in rings(roads["rim"]) if area(r) < -build["smallest"]]
    land, box = set(), lambda r: (min(p[0] for p in r), min(p[1] for p in r), max(p[0] for p in r), max(p[1] for p in r))
    for q in planned["plots"]:
        flat = [tuple(p[:2]) for p in q["ring"]]
        middle = sum(p[0] for p in flat)/len(flat), sum(p[1] for p in flat)/len(flat)
        if q.get("standing") or q["id"] in build.get("leave_blocks", ()) or not build["smallest"] < abs(area(flat)) < 60000 or any(inside(*middle, [p[:2] for p in r["ring"]]) or inside(*r["ring"][0][:2], flat) for r in out) or covered(flat, closed) > TWICE:
            continue
        x0, y0, x1, y1 = box(flat)
        world, bare = World((x0-BESIDE, y0-BESIDE, x1+BESIDE, y1+BESIDE)), 0
        spots = [(i, j, world.at(i+.5, j+.5)) for i in range(floor(x0), floor(x1)+1) for j in range(floor(y0), floor(y1)+1) if inside(i+.5, j+.5, flat)]
        taken = {(i, j) for i, j, hits in spots if any(kind(world, h[2]) not in GROUND or look_of(h[1], textures) == "road" for h in hits)}
        bare, own_land = sum(bool(hits) for _, _, hits in spots), []
        if spots and bare < .8*len(spots) and all(town(*p) == FAR for p in (middle, *flat)):  # our own finished land carries houses as well, but not beside the streets of a town that is built: those wait for the last pass
            own_land = [t for t in ours((x0-BESIDE, y0-BESIDE, x1+BESIDE, y1+BESIDE), [build["stem"]]) if max(p[0] for p in t) > x0-BESIDE and min(p[0] for p in t) < x1+BESIDE and max(p[1] for p in t) > y0-BESIDE and min(p[1] for p in t) < y1+BESIDE]
            have = defaultdict(list)
            for t in own_land:
                for i in range(floor(min(p[0] for p in t)/10), floor(max(p[0] for p in t)/10)+1):
                    for j in range(floor(min(p[1] for p in t)/10), floor(max(p[1] for p in t)/10)+1):
                        have[i, j].append([p[:2] for p in t])
            bare = sum(bool(hits) or any(inside(i+.5, j+.5, t) for t in have.get((floor(i/10), floor(j/10)), ())) for i, j, hits in spots)
        if not spots or bare < .8*len(spots) or len(taken) > FULL*len(spots):
            continue  # a hole without ground, or most of it is built already
        out.append(dict(ring=[[round(v, 2) for v in p] for p in flat], by="land"))
        busy |= taken
        streets_of(world, flat)
        for t in own_land:
            if (up := (t[1][0]-t[0][0])*(t[2][1]-t[0][1])-(t[1][1]-t[0][1])*(t[2][0]-t[0][0])):
                land.add(tuple(tuple(round(v, 2) for v in p) for p in (t if up > 0 else (t[0], t[2], t[1]))))
        for cell in world.cells.values():
            for f in cell:
                if kind(world, f[4]) in GROUND and (f[1][0]-f[0][0])*(f[2][1]-f[0][1])-(f[1][1]-f[0][1])*(f[2][0]-f[0][0]) > 0:
                    land.add(tuple(tuple(round(v, 2) for v in p) for p in f[:3]))
    return out, dict(faces=[dict(p=list(p), lift=(0, 0, 0), look=look) for p, look in faces.items()], lines=lines, busy=busy, land=[dict(p=list(p), lift=(0, 0, 0), look="ground") for p in land])


def add(region, build, roads):
    """Puts the outlines into a city's settings, beside those that stood there. Returns how many."""
    path, plan = ROOT/f"analysis/regions/{region}/original.pickle", ROOT/f"data/region-plans/{region}.json.gz"
    build["open"] = [r for r in build.get("open") or () if r.get("by") not in ("original", "land")]
    if not build.get("original_blocks") or not plan.exists():
        return 0
    found, streets = find(region, build, roads, json.loads(gzip.decompress(plan.read_bytes())))
    if found:
        path.write_bytes(pickle.dumps(streets))
        build["open"] += found
    return len(found)


if __name__ == "__main__":
    from pe_settings import settings
    name = sys.argv[1]
    build = dict(settings(ROOT, "region_builds")[name+"-city"], original_blocks=True)
    print(add(name, build, pickle.loads((ROOT/f"analysis/regions/{name}/roads.pickle").read_bytes())), "blocks between original streets")
