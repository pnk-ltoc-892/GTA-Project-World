"""Small communities beside the original's own country roads: pe_old_roadside.py <region> [--write]

pe_roadside.py looks along the roads we built. In land whose roads are the original's own this one looks along those. The places lie on
ground that is finished, the original's own or ours, and that ground stays: their plots are plates on top of it (pe_yard_ground.py). Kinds, sizes and buildings
are those of config/roadside_communities.json. The setting "old_roads" of a city says where:
  {"regions": [numbers of config/map_regions.json], "below": y, "every": 2000, "empty": 350, "most": 30}
empty: this far from any building that stands, original or ours. Part of the step "plots" of build_region.py, after pe_roadside.py.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import floor, hypot
from multiprocessing import Pool
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
from pe_roadside import BENT, FAR, Near, along, areas, at, chains, level, outline, seated  # noqa: E402

TRY, REACH = 80., 170.  # between places tried along a road; how far from its road a place can reach
SQUARE = 1200.  # our own ground is read once for all places of such a square
LIVED = ("building", "mid-height building", "high-rise", "structure")  # words in the kind of a model that count as something standing
PLANTS = ("plant", "tree", "bush")


@lru_cache(None)
def surveyed():
    """{model name: kind} of the model survey, in the words of World: it knows ground that World calls "other"."""
    words = {"ground": "terrain", "detail layer": "terrain", "overlay": "terrain", "unfinished model": "terrain", "road or paving": "road", "building with ground": "building with ground"}
    out = {}
    for v in json.loads((ROOT/"data/city-survey/models.json").read_text("utf-8")).values():
        out[v["name"].lower()] = "terrain" if meadow(v) else words.get(v["type"], v["type"])
    return out


def meadow(v):
    """Whether a model the survey calls a plant, an interior or unknown is land: wide, and nearly all of it faces up. About 2,500 meadows
    with "grass" in their name are; trees and reeds of the same width consist of upright faces."""
    wide = "low" in v and min(v["high"][k]-v["low"][k] for k in (0, 1)) > 40
    return wide and (v["type"] == "unknown" or v["type"] in ("plant", "interior") and v.get("covered", 0) > .25 and v.get("walls", 0) < v.get("up", 0))


def kind_of(name, kind):
    """The kind of a model in the words of World. What World calls "other" gets the survey's word; whole meadows and hills that World calls
    "vegetation" or "interior" are ground where the survey says so."""
    known = surveyed().get(name.lower(), kind)
    return known if kind == "other" or kind in ("vegetation", "interior") and known == "terrain" else kind


def country_roads(rule):
    """Lines of the original's roads in some regions: [[(x, y, z)]]."""
    import pe_map_regions as regions
    from pe_object_clear import index
    wanted = set(rule["regions"])
    rows = index(ROOT).execute("select r.src,r.dst,r.x1,r.y1,a.z,r.x2,r.y2,b.z from road r join node a on a.id=r.src join node b on b.id=r.dst where r.src<r.dst and max(r.y1,r.y2)<?", (rule["below"],)).fetchall()
    edges = [(a, b, [(x, y, z), (u, v, w)]) for a, b, x, y, z, u, v, w in rows if 1 < hypot(u-x, v-y) < 400 and regions.region_at((x+u)/2, (y+v)/2) in wanted]
    return [l for l in chains(edges) if along(l)[-1] > 250]


def standing(but=None):
    """Places of all buildings: the original's and those of our installed regions, without one that is being planned again."""
    from pe_object_clear import index
    models = json.loads((ROOT/"data/city-survey/models.json").read_text("utf-8"))
    built = {int(k) for k, v in models.items() if any(w in v["type"] for w in LIVED)}
    out = [(x, y) for m, x, y in index(ROOT).execute("select model_id,x,y from placement where is_lod=0") if m in built]
    for name in json.loads((ROOT/"config/region_plans.json").read_text("utf-8")).get("built_regions", ()):
        if name == but:
            continue
        file = ROOT/f"analysis/regions/{name}-city/city.json"
        if file.exists():
            out += [tuple(r["at"][:2]) for r in json.loads(file.read_text("utf-8"))["objects"] if r["quad"]]
    return out


def own_roads(region, others=False):
    """Points of the streets and highways we built or are building there: they belong to pe_roadside.py. others: without this region's own."""
    out = []
    built = {*json.loads((ROOT/"config/region_plans.json").read_text("utf-8")).get("built_regions", ())}
    for name in sorted(built-{region} if others else built | {region}):
        for file, key in ((f"{name}/roads.pickle", "edges"), (f"{name}-highways/highway.pickle", "lines")):
            path = ROOT/"analysis/regions"/file
            for e in pickle.loads(path.read_bytes())[key].values() if path.exists() else ():
                line = [tuple(map(float, p[:2])) for p in e["points"]]
                for a, b in zip(line, line[1:]):
                    n = int(hypot(b[0]-a[0], b[1]-a[1])/20)+1
                    out += [(a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n) for i in range(n+1)]
    return out


class Country:
    """The finished ground around one place, the original's and ours: height, what is in the way, and where the roadway ends."""
    def __init__(self, x, y, textures, own=()):
        from common import World
        from pe_original_blocks import GROUND, look_of
        self.world, self.textures = World((x-REACH, y-REACH, x+REACH, y+REACH)), textures
        self.kind = lambda h: kind_of(*self.world.names[h[2]][:2])
        self.look = lambda h: look_of(h[1], textures)
        self.ground = GROUND
        self.hits = lru_cache(None)(lambda x, y: self.world.at(x+.013, y+.017))
        self.own = defaultdict(list)
        for t in own:
            (ax, ay, _), (bx, by, _), (cx, cy, _) = t
            d = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
            if max(ax, bx, cx) < x-REACH or min(ax, bx, cx) > x+REACH or max(ay, by, cy) < y-REACH or min(ay, by, cy) > y+REACH:
                continue
            if d < -1e-4:
                t = t[0], t[2], t[1]
            elif d < 1e-4:
                continue
            for i in range(floor(min(ax, bx, cx)/10), floor(max(ax, bx, cx)/10)+1):
                for j in range(floor(min(ay, by, cy)/10), floor(max(ay, by, cy)/10)+1):
                    self.own[i, j].append(t)

    def top(self, x, y):
        return max((h for h in self.hits(x, y) if self.kind(h) in self.ground), default=None)

    def ours(self, x, y):
        """Height of our own finished ground, or None."""
        best = None
        for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in self.own.get((floor(x/10), floor(y/10)), ()):
            d = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
            u, v = ((x-ax)*(cy-ay)-(cx-ax)*(y-ay))/d, ((bx-ax)*(y-ay)-(x-ax)*(by-ay))/d
            if u >= -1e-6 and v >= -1e-6 and u+v <= 1.000001:
                z = az+u*(bz-az)+v*(cz-az)
                best = z if best is None or z > best else best
        return best

    def height(self, x, y):
        return max((z for z in ((self.top(x, y) or (None,))[0], self.ours(x, y)) if z is not None), default=None)

    def road(self, x, y):
        h = self.top(x, y)
        return bool(h) and self.look(h) == "road"  # some roads are a layer of their own on the land

    def blocked(self, x, y):
        return self.road(x, y) or any(self.kind(h) not in self.ground and not any(w in self.kind(h) for w in PLANTS) for h in self.hits(x, y))

    def half(self, line, run, s, side):
        """How far the roadway goes on that side of its line, or None where it isn't one plain road."""
        x, y, _, ux, uy = at(line, run, s)
        nx, ny = uy*side, -ux*side
        out = next((d for d in range(0, 18) if not self.road(x+nx*d, y+ny*d)), None)
        return out if out is not None and out >= 3 else None


def on_top(ring, height, pad, step=.4, most=.95):
    """Whether the main building can stand on top of the ground, as Planner.seat and pe_house_plots.steep want it on finished land: its highest place is no
    more than a step above the lowest at the front, and no more than a low wall above the rest. The place may be found anywhere along the front."""
    (ax, ay), (bx, by), (cx, cy) = ring[0], ring[8], ring[9]
    wide, deep = hypot(bx-ax, by-ay), hypot(cx-bx, cy-by)
    ux, uy, nx, ny = (bx-ax)/wide, (by-ay)/wide, (cx-bx)/deep, (cy-by)/deep
    across, back = min(pad[0]+8, wide-4), min(pad[1]+10, deep-2)  # with its paved edge, pumps and the yard behind it
    s = across/2+2
    while s <= wide-across/2-1:
        rows = [[height(ax+ux*(s+across*(i/10-.5))+nx*(1+back*j/6), ay+uy*(s+across*(i/10-.5))+ny*(1+back*j/6)) for i in range(11)] for j in range(7)]
        flat = [z for r in rows for z in r]
        if None not in flat and max(flat)-min(rows[0]) <= step and max(flat)-min(flat) <= most:
            return True
        s += 3
    return False


def ground_of(places, without=()):
    """Our finished ground around some places, split into squares of 100: {square: [triangle]}."""
    from pe_mend_ground import ours
    xs, ys, cells = [p[0] for p in places], [p[1] for p in places], defaultdict(list)
    for t in ours((min(xs)-REACH, min(ys)-REACH, max(xs)+REACH, max(ys)+REACH), without):
        for i in range(floor(min(p[0] for p in t)/100), floor(max(p[0] for p in t)/100)+1):
            for j in range(floor(min(p[1] for p in t)/100), floor(max(p[1] for p in t)/100)+1):
                cells[i, j].append(t)
    return cells


def own_at(cells, x, y):
    found = {id(t): t for i in range(floor((x-REACH)/100), floor((x+REACH)/100)+1) for j in range(floor((y-REACH)/100), floor((y+REACH)/100)+1) for t in cells.get((i, j), ())}
    return list(found.values())


def square(jobs):
    """All places of one square: first what the original alone decides, then with our ground."""
    left = [j for j in jobs if plain(j)]
    if not left:
        return []
    cells = ground_of([at(*j[:3])[:2] for j in left], left[0][3].get("without", ()))
    return [r for j in left if (r := fits(j, cells))]


def plain(job):
    """Whether the road itself is an open, even country road at a place, with one kind of stop short enough for its bends."""
    line, run, s, rules, textures, _ = job
    x, y, z, *_ = at(line, run, s)
    here = Country(x, y, textures)
    ground = here.height(x, y)
    if ground is None or abs(ground-z) > 3:
        return False
    ends = rules["from_junction"]
    return any(here.half(line, run, s, side) is not None and any(outline(line, run, s, side, k["wide"], k["deep"], bent=k.get("bent", BENT)) for k in rules["kinds"].values()
               if ends+k["wide"]/2 <= s <= run[-1]-ends-k["wide"]/2) for side in (1, -1))


def fits(job, cells):
    """What fits at one place beside a road: (x, y, side, {kind: (unevenness, ring)}) or None."""
    line, run, s, rules, textures, sea = job
    x, y, z, *_ = at(line, run, s)
    here = Country(x, y, textures, own_at(cells, x, y))
    ground = here.height(x, y)
    if ground is None or abs(ground-z) > 3:  # a bridge, a tunnel, or a road that was never built
        return None
    best = None
    for side in (1, -1):
        half = here.half(line, run, s, side)
        if half is None:
            continue
        found = {}
        for name, k in rules["kinds"].items():
            if not rules["from_junction"]+k["wide"]/2 <= s <= run[-1]-rules["from_junction"]-k["wide"]/2 or "sea_within" in k and not sea:
                continue
            ring = outline(line, run, s, side, k["wide"], k["deep"], start=half+.5, bent=k.get("bent", BENT))
            rough = ring and level(ring, ground, here.height, here.blocked, k["uneven"], rules["lowest"])
            if rough is not None and rough is not False and ring and seated(ring, here.height, k["pad"]) and on_top(ring, here.height, k["pad"]):
                found[name] = rough, ring
        if found and (best is None or len(found) > len(best[3])):
            best = x, y, side, found
    return best


def choose(spots, rules, rule, built, fuel=()):
    """The places themselves, those near developed land first: [dict(kind, ring, at, border)]."""
    out, count, fuel, kinds = [], Counter(), list(fuel), rules["kinds"]
    for x, y, _, found in sorted(spots, key=lambda r: (built(*r[:2]) > rules["border"], -len(r[3]), min(v[0] for v in r[3].values()))):
        if len(out) >= rule.get("most", 30) or any(hypot(x-r["at"][0], y-r["at"][1]) < rule["every"] for r in out):
            continue
        dry = all(hypot(x-p[0], y-p[1]) >= rules["fuel_apart"] for p in fuel)
        station = next((k for k in kinds if kinds[k].get("fuel") and k in found), None)
        rest = [k for k in found if not kinds[k].get("fuel")]
        if dry and station and sum(count[k] for k in kinds if kinds[k].get("fuel")) <= .4*len(out):
            name = station
        elif rest:
            name = min(rest, key=lambda k: ((count[k]+1)/kinds[k]["weight"], k))
        else:
            continue
        if kinds[name].get("fuel"):
            fuel.append((x, y))
        count[name] += 1
        d = built(x, y)
        out.append(dict(kind=name, ring=[[round(v, 2) for v in p[:2]] for p in found[name][1]], at=[round(x), round(y)], border=None if d == FAR else round(d)))
    return out


def around(stops, lines, textures, without=()):
    """What the planner needs to know of the original there: dict(faces, lines, busy, land), as in pe_original_blocks.py."""
    from pe_original_blocks import GROUND
    faces, land, busy, near = {}, set(), set(), []
    for r in stops:
        here = Country(*r["at"], textures, own_at(ground_of([r["at"]], without), *r["at"]))
        xs, ys = [p[0] for p in r["ring"]], [p[1] for p in r["ring"]]
        for cell in here.world.cells.values():
            for f in cell:
                up = (f[1][0]-f[0][0])*(f[2][1]-f[0][1])-(f[1][1]-f[0][1])*(f[2][0]-f[0][0]) > 0
                kind = kind_of(*here.world.names[f[4]][:2])
                if kind not in GROUND:
                    continue
                corners = f[:3]
                if not up:  # some original roads are drawn from both sides and wound downwards: they count where nothing lies above
                    x, y, z = (sum(p[k] for p in corners)/3 for k in (0, 1, 2))
                    if (h := here.top(x, y)) is None or h[0] > z+.1:
                        continue
                    corners = f[0], f[2], f[1]
                tri = tuple(tuple(round(v, 2) for v in p) for p in corners)
                look = here.look((0, f[3]))
                if look == "road":
                    faces[tri] = look
                land.add(tri)
        land |= {tuple(tuple(round(v, 2) for v in p) for p in t) for rows in here.own.values() for t in rows}
        for i in range(floor(min(xs))-2, floor(max(xs))+3):
            for j in range(floor(min(ys))-2, floor(max(ys))+3):
                if any(here.kind(h) not in GROUND for h in here.hits(i+.5, j+.5)):
                    busy.add((i, j))
        for line in lines:
            part = [p for p in line if hypot(p[0]-r["at"][0], p[1]-r["at"][1]) < 2*REACH]
            if len(part) > 1:
                near.append(part)
    return dict(faces=[dict(p=list(p), lift=(0, 0, 0), look=look) for p, look in faces.items()], lines=near, busy=busy, land=[dict(p=list(p), lift=(0, 0, 0), look="ground") for p in land])


def add(region, write=True, hands=4):
    """Finds the places and puts them into the settings of the city, after those pe_roadside.py found. Returns them."""
    from pe_neighbourhoods import settings as rule_book
    from pe_original_blocks import borrowed
    from pe_plots import area as size, rings
    from pe_settings import save, settings
    build = settings(ROOT, "region_builds")[region+"-city"]
    rule = build.get("old_roads")
    if not rule:
        return []
    rules, lines, stand = json.loads((ROOT/"config/roadside_communities.json").read_text("utf-8")), country_roads(rule), standing(region)
    rules["without"] = [build["stem"]]  # houses and yards of an earlier install of this region
    empty, border = Near(stand, rule["empty"]), Near(stand, rules["border"]*2, 40.)
    raised = Near(own_roads(region), 60., 12.)
    textures = {t.lower() for c in rule_book()["cities"].values() for t in c["road"]}
    taken = [r["at"] for r in build["open"] if r.get("by") == "roadside"]+[r["ring"][0] for r in build["open"]]
    jobs, seen = [], defaultdict(list)
    for line in lines:
        run, s = along(line), TRY
        while s < run[-1]-TRY:
            x, y, z, *_ = at(line, run, s)
            cell = floor(x/TRY), floor(y/TRY)
            if z > rules["lowest"] and empty(x, y) == FAR and raised(x, y) == FAR and not seen[cell] and all(hypot(x-p[0], y-p[1]) > rule["every"]/2 for p in taken):
                seen[cell].append(1)
                jobs.append((line, run, s, rules, textures, z < 12))
            s += TRY
    groups = defaultdict(list)
    for j in jobs:
        x, y = at(*j[:3])[:2]
        groups[floor(x/SQUARE), floor(y/SQUARE)].append(j)
    with Pool(hands) as pool:
        spots = sorted((r for rows in pool.imap_unordered(square, sorted(groups.values(), key=len, reverse=True)) for r in rows), key=lambda r: r[:3])
    stops = choose(spots, rules, rule, border)
    print(f"{len(stops)} communities beside {sum(along(l)[-1] for l in lines)/1000:.0f} km of original country road; {len(jobs)} places tried, {len(spots)} fit:", dict(Counter(r["kind"] for r in stops)))
    for r in stops:
        print("  ", r["kind"], *r["at"], "" if r["border"] is None else f"({r['border']} from the next building)")
    if write and stops:
        roads = pickle.loads((ROOT/f"analysis/regions/{region}/roads.pickle").read_bytes())
        first = sum(size(r) < -build["smallest"] for r in rings(roads["rim"]))+len(build["open"])
        before = sum(bool(a.get("roadside")) for a in build["areas"])
        build["open"] += [dict(ring=r["ring"], by="roadside", kind=r["kind"], at=r["at"], land=True) for r in stops]
        new = areas(stops, rules, first, next((a["plants"] for a in build["areas"] if a.get("plants")), []))
        build["areas"] += [dict(a, name=f"Roadside {before+n+1}: {a['roadside']}") for n, a in enumerate(new)]
        old, more = borrowed(region), around(stops, lines, textures, rules["without"])
        (ROOT/f"analysis/regions/{region}/original.pickle").write_bytes(pickle.dumps(dict(faces=old["faces"]+more["faces"], lines=old["lines"]+more["lines"], busy=old["busy"] | more["busy"], land=old["land"]+more["land"])))
        save(ROOT, "region_builds", region+"-city", build)
    return stops


if __name__ == "__main__":
    add(sys.argv[1], "--write" in sys.argv)
