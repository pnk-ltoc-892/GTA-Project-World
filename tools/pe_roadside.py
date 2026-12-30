"""Small communities along the country roads of a region: pe_roadside.py <region> [--write]

Fuel stations, groceries, places to eat, hamlets, farms and beach stops, every few stretches of road (owner, 2026-12-29). Places next
to land that is already developed come first, so that the empty edge of a finished region fills up as well. Each place gets an outline
beside the road, which goes into the city's settings marked "by": "roadside", and an area of its own with the buildings it must have;
pe_neighbourhood_plan.py then builds it like any other block. Kinds, sizes and distances: config/roadside_communities.json.
Runs at the end of the step "plots" of build_region.py, after the roads are final. Every run starts anew.
"""
from collections import Counter, defaultdict
from math import cos, floor, hypot, radians
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]

STEP, HALF, BENT = 12., 5., 7.  # between places tried; half a country road; how far the road may leave a straight front
FAR = 1e9


class Near:
    """Distance to the nearest of many places, up to a reach. thin: one place in each square of this size is enough."""
    def __init__(self, places, reach, thin=0):
        self.reach, self.cells = reach, defaultdict(list)
        if thin:
            places = {(floor(p[0]/thin), floor(p[1]/thin)): p for p in places}.values()
        for p in places:
            self.cells[floor(p[0]/reach), floor(p[1]/reach)].append(p[:2])

    def __call__(self, x, y):
        i, j = floor(x/self.reach), floor(y/self.reach)
        d = min((hypot(p[0]-x, p[1]-y) for a in (-1, 0, 1) for b in (-1, 0, 1) for p in self.cells.get((i+a, j+b), ())), default=FAR)
        return d if d <= self.reach else FAR


class Land:
    """Height of the ground near some places; triangles can be very large, so only the squares near those places are filled."""
    SQUARE = 32.

    def __init__(self, triangles, places, reach=130.):
        q, r = self.SQUARE, int(reach//self.SQUARE)+1
        self.cells = {(floor(p[0]/q)+a, floor(p[1]/q)+b): [] for p in places for a in range(-r, r+1) for b in range(-r, r+1)}
        for tri in triangles:
            xs, ys = [p[0] for p in tri], [p[1] for p in tri]
            i0, i1, j0, j1 = floor(min(xs)/q), floor(max(xs)/q), floor(min(ys)/q), floor(max(ys)/q)
            if (i1-i0+1)*(j1-j0+1) > len(self.cells):
                keys = [k for k in self.cells if i0 <= k[0] <= i1 and j0 <= k[1] <= j1]
            else:
                keys = [(i, j) for i in range(i0, i1+1) for j in range(j0, j1+1) if (i, j) in self.cells]
            for k in keys:
                self.cells[k].append(tri)

    def __call__(self, x, y):
        best = None
        for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in self.cells.get((floor(x/self.SQUARE), floor(y/self.SQUARE)), ()):
            d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if d:
                u, v = ((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d, ((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d
                if u >= -1e-6 and v >= -1e-6 and u+v <= 1.000001:
                    z = u*az+v*bz+(1-u-v)*cz
                    best = z if best is None or z > best else best
        return best


def along(line):
    out = [0.]
    for a, b in zip(line, line[1:]):
        out.append(out[-1]+hypot(b[0]-a[0], b[1]-a[1]))
    return out


def at(line, run, s):
    """(x, y, z, way x, way y) at a distance along a line of (x, y, z)."""
    k = next((k for k in range(len(run)-1) if run[k+1] >= s), len(run)-2)
    a, b = line[k], line[k+1]
    d = run[k+1]-run[k] or 1.
    t = max(0., min(1., (s-run[k])/d))
    return (*(a[c]+(b[c]-a[c])*t for c in range(3)), (b[0]-a[0])/d, (b[1]-a[1])/d)


def risen(points, heights):
    """A built road's line as (x, y, z). heights: (distance along it, height) pairs."""
    line, k, out = [(float(p[0]), float(p[1])) for p in points], 0, []
    for p, s in zip(line, along(line)):
        while k < len(heights)-2 and heights[k+1][0] < s:
            k += 1
        (s0, z0), (s1, z1) = heights[k], heights[min(k+1, len(heights)-1)]
        out.append((*p, z0+(z1-z0)*max(0., min(1., (s-s0)/((s1-s0) or 1.)))))
    return out


def chains(edges, turn=35.):
    """Roads as long as one drives them: pieces (first end, last end, line) joined where a road leads straight on through a junction."""
    ways, ends = [], defaultdict(list)
    for n, (a, b, line) in enumerate(edges):
        for node, p, q in ((a, line[0], line[1]), (b, line[-1], line[-2])):
            d = hypot(q[0]-p[0], q[1]-p[1]) or 1.
            ends[node].append((n, (q[0]-p[0])/d, (q[1]-p[1])/d))
    mate = {}
    for node, rows in ends.items():
        pairs = sorted((u[1]*v[1]+u[2]*v[2], u[0], v[0]) for i, u in enumerate(rows) for v in rows[i+1:] if u[0] != v[0])
        for way, m, n in pairs:
            if way < -cos(radians(turn)) and (m, node) not in mate and (n, node) not in mate:
                mate[m, node], mate[n, node] = n, m
    left = set(range(len(edges)))
    while left:
        n = start = min(left)
        node, seen = edges[n][0], {n}
        while (m := mate.get((n, node))) is not None and m not in seen:  # back to where this road begins
            seen.add(m)
            n, node = m, edges[m][1] if edges[m][0] == node else edges[m][0]
        line = []
        while n is not None and n in left:
            left.discard(n)
            a, b, own = edges[n]
            own = own if a == node else own[::-1]
            line += own[1:] if line else own
            node = b if a == node else a
            n = mate.get((n, node))
        left.discard(start)
        ways.append(line)
    return ways


def within(p, ring):
    odd = False
    for a, b in zip(ring, ring[1:]+ring[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]:
            odd = not odd
    return odd


class Crossed:
    """Whether a road runs through an outline."""
    def __init__(self, lines, step=6., square=60.):
        self.square, self.cells = square, defaultdict(list)
        for line in lines:
            run = along(line)
            for k in range(int(run[-1]//step)+2):
                p = at(line, run, min(run[-1], k*step))[:2]
                self.cells[floor(p[0]/square), floor(p[1]/square)].append(p)

    def __call__(self, ring):
        xs, ys, q = [p[0] for p in ring], [p[1] for p in ring], self.square
        return any(within(p, ring) for i in range(floor(min(xs)/q), floor(max(xs)/q)+1) for j in range(floor(min(ys)/q), floor(max(ys)/q)+1) for p in self.cells.get((i, j), ()))


def outline(line, run, s, side, wide, deep, start=HALF-1, bent=BENT):
    """The land beside a road: its front follows the road, its back lies `deep` behind. None where the road bends too much for that."""
    ends = [at(line, run, s-wide/2), at(line, run, s+wide/2)]
    (ax, ay), (bx, by) = ends[0][:2], ends[1][:2]
    d = hypot(bx-ax, by-ay)
    if d < wide*.96:
        return None
    ux, uy = (bx-ax)/d, (by-ay)/d
    nx, ny = uy*side, -ux*side
    front = []
    for k in range(9):
        x, y, *_ = at(line, run, s-wide/2+wide*k/8)
        if abs((x-ax)*nx+(y-ay)*ny) > bent:
            return None
        front.append((x+nx*start, y+ny*start))
    return front+[(bx+nx*(start+deep), by+ny*(start+deep)), (ax+nx*(start+deep), ay+ny*(start+deep))]


def level(ring, line_z, height, blocked, uneven, lowest):
    """How uneven the land inside an outline is against its road, or None where nothing can be built."""
    front, back = ring[:9], ring[9:]
    worst = 0.
    for k in range(9):
        a, t = front[k], k/8
        b = back[1][0]+(back[0][0]-back[1][0])*t, back[1][1]+(back[0][1]-back[1][1])*t
        for v in (.14, .3, .5, .75, 1.):
            x, y = a[0]+(b[0]-a[0])*v, a[1]+(b[1]-a[1])*v
            z = height(x, y)
            if z is None or z < lowest or blocked(x, y):
                return None
            worst = max(worst, abs(z-line_z))
            if worst > uneven:
                return None
    return worst


def seated(ring, height, pad, front=.7, all_round=1.4):
    """Whether the main building finds level ground somewhere along the front. pad: its width and depth. The limits are a little
    tighter than those of pe_neighbourhood_plan.Planner.seat, which decides in the end."""
    (ax, ay), (bx, by), (cx, cy) = ring[0], ring[8], ring[9]
    wide, deep = hypot(bx-ax, by-ay), hypot(cx-bx, cy-by)
    ux, uy, nx, ny = (bx-ax)/wide, (by-ay)/wide, (cx-bx)/deep, (cy-by)/deep
    s = pad[0]/2+2
    while s <= wide-pad[0]/2-2:
        rows = [[height(ax+ux*(s+pad[0]*u)+nx*(4+pad[1]*v), ay+uy*(s+pad[0]*u)+ny*(4+pad[1]*v)) for u in (-.5, -.25, 0, .25, .5)] for v in (0, .33, .67, 1)]
        if all(z is not None for r in rows for z in r) and max(rows[0])-min(rows[0]) <= front and max(abs(z-(max(rows[0])+min(rows[0]))/2) for r in rows for z in r) <= all_round:
            return True
        s += 4
    return False


def find(lines, height, blocked, rules, border=lambda x, y: FAR, sea=lambda x, y: FAR, fuel=(), crossed=None):
    """[dict(kind, ring, at, border)] beside some roads. lines: [[(x, y, z)]]; border and sea: distance to developed land and to the
    sea; fuel: where fuel stations stand already. Places at a border come first, then the evenest ones."""
    spots, kinds, crossed = [], rules["kinds"], crossed or Crossed(lines)
    for n, line in enumerate(lines):
        run = along(line)
        s = rules["from_junction"]
        while s < run[-1]-rules["from_junction"]:
            x, y, z, *_ = at(line, run, s)
            for side in (1, -1):
                fits = {}
                for name, k in kinds.items():
                    if not rules["from_junction"]+k["wide"]/2 <= s <= run[-1]-rules["from_junction"]-k["wide"]/2 or "sea_within" in k and sea(x, y) > k["sea_within"]:
                        continue
                    ring = outline(line, run, s, side, k["wide"], k["deep"], bent=k.get("bent", BENT))
                    rough = ring and not crossed(ring) and level(ring, z, height, blocked, k["uneven"], rules["lowest"])
                    if rough is not None and rough is not False and ring and seated(ring, height, k["pad"]):
                        fits[name] = rough, ring
                if fits:
                    spots.append((x, y, border(x, y), fits))
            s += STEP
    spots.sort(key=lambda r: (r[2] > rules["border"], round(r[2]/150) if r[2] <= rules["border"] else 0, -len(r[3]), min(v[0] for v in r[3].values())))
    out, count, fuel = [], Counter(), list(fuel)
    for x, y, d, fits in spots:
        if any(hypot(x-r["at"][0], y-r["at"][1]) < rules["apart"] for r in out):
            continue
        dry = all(hypot(x-p[0], y-p[1]) >= rules["fuel_apart"] for p in fuel)
        station = next((k for k in kinds if kinds[k].get("fuel") and k in fits), None)  # the large one where it fits
        if dry and station:
            name = station
        else:  # the kind there is least of, so that a drive changes all the time
            left = [k for k in fits if not kinds[k].get("fuel")]
            if not left:
                continue
            name = min(left, key=lambda k: ("sea_within" not in kinds[k], (count[k]+1)/kinds[k]["weight"], k))
            if "sea_within" in kinds[name] and count[name] > min((count[k] for k in left), default=0):
                name = min(left, key=lambda k: ((count[k]+1)/kinds[k]["weight"], k))
        if kinds[name].get("fuel"):
            fuel.append((x, y))
        count[name] += 1
        out.append(dict(kind=name, ring=[[round(v, 2) for v in p] for p in fits[name][1]], at=[round(x), round(y)], border=None if d == FAR else round(d)))
    return out


def models(names):
    """{name: number} of buildings to copy."""
    rows = json.loads((ROOT/"data/city-survey/models.json").read_text("utf-8"))
    wanted = {n.lower() for n in names}
    return {v["name"].lower(): int(k) for k, v in rows.items() if v["name"].lower() in wanted}


def areas(stops, rules, first, plants):
    """The settings of each place: an area of its own, whose outline has the number `first` and up."""
    source, number, out = rules["source"], models({m for k in rules["kinds"].values() for row in k["must"] for m in row}), []
    for n, r in enumerate(stops):
        k = rules["kinds"][r["kind"]]
        must = [[number[m] for m in row] for row in k["must"]]
        turn = [row[n % len(row):]+row[:n % len(row)] for row in must]  # not the same café every time
        out.append(dict(name=f"Roadside {n+1}: {r['kind']}", roadside=r["kind"], city=source["city"], districts=k["districts"], uses=k["uses"], plots=[first+n], blocks=[],
                        like=("homes" if k["plot_style"].endswith("homes") or r["kind"] == "farm" else "shops")+" of "+", ".join(k["districts"]), paved=k["plot_style"].endswith("shops"),
                        must=turn, repeat=12, whole=True, ground="country", plot_style=k["plot_style"], plants=plants, wall=source["wall"], lamp=source["lamp"], pavement=source["pavement"], yard_seen=source["yard_seen"]))
    return out


def built_up(blocked, rings):
    """Also blocked: the blocks of a town that get houses of their own. The planner compares only houses of one block."""
    from pe_neighbourhood_plan import inside
    boxes = [(min(p[0] for p in r), max(p[0] for p in r), min(p[1] for p in r), max(p[1] for p in r), r) for r in rings]
    return lambda x, y: blocked(x, y) or any(a <= x <= b and c <= y <= d and inside(x, y, r) for a, b, c, d, r in boxes)


def strip(build):
    """Takes the places of an earlier run out of a city's settings."""
    build["open"] = [r for r in build.get("open", ()) if r.get("by") != "roadside"]
    build["areas"] = [a for a in build["areas"] if not a.get("roadside")]


def poor(settings, lots):
    """(good, text): whether the communities stand. One building fewer than wished is allowed, a place without any is not."""
    count = Counter(r["area"] for r in lots)
    rows = [(a["name"], count[a["name"]]) for a in settings["areas"] if a.get("roadside")]
    empty = [n for n, k in rows if not k]
    thin = [n for n, k in rows if k == 1]
    have = {(r["area"], r.get("model")) for r in lots}
    dry = [a["name"] for a in settings["areas"] if "fuel" in a.get("roadside", "") and not any((a["name"], m) in have for m in a["must"][0])]
    return not empty and not dry and len(thin) <= len(rows)*.25, f"{len(rows)} communities, {sum(k for _, k in rows)} buildings; empty: {empty}; no fuel: {dry}; only one building: {thin}"


def empty_roads(settings, edges, reach=1100., share=.25):
    """(good, text): how much of the country roads lies far from any community, city street or service. Steep land can leave some."""
    spots = [r["at"] for r in settings["open"] if r.get("by") == "roadside"]
    spots += [(float(p[0]), float(p[1])) for e in edges.values() if e["type"] == "street" for p in e["points"][::3]]
    near, far, total = Near(spots, reach, 40.), 0., 0.
    for e in edges.values():
        if e["type"] == "road":
            line = [(float(p[0]), float(p[1])) for p in e["points"]]
            for a, b in zip(line, line[1:]):
                d = hypot(b[0]-a[0], b[1]-a[1])
                total += d
                far += d*(near(*a) == FAR)
    return far <= total*share or total < reach, f"{far/1000:.1f} of {total/1000:.1f} km lie more than {reach:.0f} from any place"


def outdated(ground, cut):
    """Whether roads were cut from another ground than the one of today: a finished neighbour changes the ground that both share."""
    return len(cut) < len(ground) or any(hypot(a[0]-b[0], a[1]-b[1]) > .01 for a, b in zip(ground, cut))


def surroundings(region, roads):
    """(height, blocked, border, sea) of a region as it is built."""
    from functools import lru_cache
    from pe_neighbourhood_plan import planned_rails, viaducts
    from pe_passes import standing
    from pe_paths import Surface
    from pe_region_complete import pieces
    from pe_road_cut import ground_parts, joined
    rules, folder = json.loads((ROOT/"config/roadside_communities.json").read_text("utf-8")), ROOT/"analysis/regions"
    parts = ground_parts(ROOT, roads["area"])
    whole = joined(parts)
    if outdated(whole["points"], roads["new"]["points"]):
        raise SystemExit(f"The roads of {region} were cut from an older ground: a neighbour was finished since. First run: build_region.py {region} roads --again")
    drive = [p[:2] for e in roads["edges"].values() if e["type"] == "road" for p in risen(e["points"], e["heights"])]
    land = Land(([q[:3] for q in tri] for _, _, tri in pieces(roads, whole)), drive)
    street = Surface(roads["faces"])
    height = lru_cache(None)(land)
    city = Near([p for e in roads["edges"].values() if e["type"] == "street" for p in ((float(q[0]), float(q[1])) for q in e["points"])], rules["from_city"])
    path = folder/f"{region}-highways/highway.pickle"
    raised = [p for l in pickle.loads(path.read_bytes())["lines"].values() for p in l["points"]] if path.exists() else []
    high = Near(raised, rules["from_highway"])
    below = viaducts([f"{region}-highways"]) or (lambda x, y: False)
    rail = planned_rails(region) or (lambda x, y: False)  # laid in the last round: its line stays free
    blocked = lru_cache(None)(lambda x, y: street(x, y) is not None or city(x, y) < FAR or high(x, y) < FAR or below(x, y) or rail(x, y))
    pts = [(float(p[0]), float(p[1])) for e in roads["edges"].values() for p in e["points"]]
    box = min(p[0] for p in pts)-rules["border"], min(p[1] for p in pts)-rules["border"], max(p[0] for p in pts)+rules["border"], max(p[1] for p in pts)+rules["border"]
    there = [p for line in standing(box) for p in line]
    for other in json.loads((ROOT/"config/region_plans.json").read_text("utf-8")).get("built_regions", ()):
        file = folder/other/"roads.pickle"
        if other != region and file.exists():
            there += [(float(p[0]), float(p[1])) for e in pickle.loads(file.read_bytes())["edges"].values() for p in e["points"] if box[0] < float(p[0]) < box[2] and box[1] < float(p[1]) < box[3]]
    low = Near([(p[0], p[1]) for part in parts for p in part["plan"]["points"] if -8 < p[2] < .4], 200., 15.)
    return rules, height, blocked, Near(there, rules["border"], 30.), low


def add(region, write=True):
    """Finds the places of a region and puts them into its settings. Returns them."""
    from functools import lru_cache
    from pe_plots import area as size, rings
    from pe_settings import save, settings
    build, roads = settings(ROOT, "region_builds")[region+"-city"], pickle.loads((ROOT/f"analysis/regions/{region}/roads.pickle").read_bytes())
    rules, height, blocked, border, sea = surroundings(region, roads)
    strip(build)
    outlines = [r for r in rings(roads["rim"]) if size(r) < -build["smallest"]]+[r["ring"] for r in build["open"]]
    taken = [[p[:2] for p in outlines[n]] for a in build["areas"] if a.get("build", True) for n in a["plots"] if n < len(outlines)]
    poor_ground = [[[x-40, y-40], [x+40, y-40], [x+40, y+40], [x-40, y+40]] for x, y in build.get("no_stops", ())]  # places where a stop turned out badly
    blocked = lru_cache(None)(built_up(blocked, taken+poor_ground))
    every = [(e, risen(e["points"], e["heights"])) for e in roads["edges"].values() if len(e["points"]) > 1]
    lines = chains([(e["a"], e["b"], line) for e, line in every if e["type"] == "road"])
    planned = [e["at"] for e in build.get("essential") or () if e["service"] == "fuel station"]
    stops = find(lines, height, blocked, rules, border, sea, planned, Crossed([line for _, line in every]))
    first = sum(size(r) < -build["smallest"] for r in rings(roads["rim"]))+len(build["open"])
    build["open"] += [dict(ring=r["ring"], by="roadside", kind=r["kind"], at=r["at"]) for r in stops]
    build["areas"] += areas(stops, rules, first, next((a["plants"] for a in build["areas"] if a.get("plants")), []))
    km = sum(along(l)[-1] for l in lines)/1000
    print(f"{len(stops)} roadside communities along {km:.1f} km of country road, {sum(r['border'] is not None for r in stops)} of them near developed land:", dict(Counter(r["kind"] for r in stops)))
    for r in stops:
        print("  ", r["kind"], *r["at"], "" if r["border"] is None else f"({r['border']} from developed land)")
    if write:
        save(ROOT, "region_builds", region+"-city", build)
    return stops


if __name__ == "__main__":
    add(sys.argv[1], "--write" in sys.argv)
