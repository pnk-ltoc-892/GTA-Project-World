"""Write the complete paper plan of remaining regions: plan_region.py [region id ...]  (all when none given)

Needs plan_routes.py and plan_heights.py first. Writes data/region-plans/<id>.json.gz: routes with heights, blocks, areas with the real
neighbourhood each copies, buildings, street objects, signals, traffic, essential buildings, checks. Nothing goes into the game.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import atan2, cos, dist, hypot, log, pi, sin
from multiprocessing import Pool
import gzip
import json
import pickle
import sys

from base import CITIES, NAMES, ROOT, Grid, cached, inside, kept, load, mid, q, survey, workers
from streets import GROUPS
import check_region
import plan_blocks as B
import plan_life as V
import plan_routes as R
from plan_things import Things

OUT = ROOT/"data/region-plans"
PARTS = {"highway": 4, "ramp": 4, "street": 1, "road": 1, "track": 2, "rail": 3, "runway": 5}


@lru_cache(None)
def routes():
    """The missing network without the lines that plan_choice.py leaves out; those are under "dropped"."""
    data, choice = pickle.loads((OUT/"cache/routes.pickle").read_bytes()), json.loads((OUT/"choice.json").read_text("utf-8"))["choice"]
    kept = lambda r: r["kind"] in ("rail", "runway") or choice.get(r["id"], [True])[0]
    data["dropped"] = [r for r in data["routes"] if not kept(r)]
    data["routes"] = [r for r in data["routes"] if kept(r)]
    return data


@lru_cache(None)
def heights():
    out = defaultdict(list)  # a block on the border of two squares has points in more than one part
    for p in sorted((OUT/"cache").glob("heights-*.pickle")):
        for name, rows in pickle.loads(p.read_bytes()).items():
            out[name] += rows
    return dict(out)


# ---- surfaces, widths, original parts --------------------------------------
@lru_cache(None)
def built():
    g = Grid(200)
    for r in cached("profiles.pickle", None)[::2]:  # every other section is plenty here
        if "width" in r and r["type"] in ("highway", "road", "street", "track") and r["width"] < 60 and r.get("surface"):
            g.add(r["x"], r["y"], r)
    return g


def surface(r, city, town):
    """(texture, width, where it comes from): the built road it grows from, else the street of the copied city, else the nearest road of its type."""
    kind = {"ramp": "highway"}.get(r["kind"], r["kind"])
    for end in (r["points"][0], r["points"][-1]):
        near = [(d, v) for d, v in built().near(*end, 40) if v["type"] == kind]
        if near:
            best = min(near, key=lambda t: t[0])[1]
            return best["surface"], round(best["width"]), "continues the built road at its end"
    if town and kind == "street":
        s = next((s for s in load("sources.json") if s["city"] == city and s["road"]), None)
        if s:
            return s["road"][0], 10, f"streets of {NAMES[city]}"
    m = r["points"][len(r["points"])//2]
    for reach in (300, 900, 2400):
        near = [v for d, v in built().near(*m, reach) if v["type"] == kind]
        if len(near) > 10:
            top = Counter(v["surface"] for v in near).most_common(1)[0][0]
            return top, round(mid([v["width"] for v in near if v["surface"] == top])), f"the usual {kind} within {reach}"
    return "", R.WIDE[r["kind"]], "no road of this type near: choose from the surface catalogue"


@lru_cache(None)
def parts():
    """Original bridges, tunnels and interchanges that stand in the game: {(kind, road type): [(length, id, place, middle)]}"""
    types, out = R.read("meta")["types"], defaultdict(list)
    for s in R.read("structures"):
        if s[2] in (0, 3) and s[4] > 15 and s[9]:
            out[s[1], R.KIND[types[s[3]]]].append((s[4], s[0], s[5], s[9][len(s[9])//2], s[6]))
    return out


def part(kind, road, length, at):
    """The original piece that fits best: like length first, then the nearest one."""
    road = {"ramp": "highway"}.get(road, road)
    rows = parts().get((kind, road)) or [r for (k, _), v in parts().items() if k == kind for r in v]
    if not rows:
        return None
    best = min(rows, key=lambda p: abs(log(p[0]/max(20, length)))+dist(p[3], at)/40000)
    return dict(id=best[1], place=best[2], length=best[0], at=best[3])


def area(ring):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(ring, ring[1:]+ring[:1])))/2


def clear(segs, name):
    """No-object zones round every road of a region, standing or planned (config/object_rules.json)."""
    sys.path.insert(0, str(ROOT/"tools"))
    from pe_clear_zones import Zones, along
    rows, ends = [], defaultdict(list)
    for kind, half, line, state, i in segs:
        if kind == "runway" or len(line) < 2:
            continue
        for x, y, _, u, v in along(line, 8.):
            rows.append((i, kind, x, y, 0., half, False, (u, v)))
        for p in (line[0], line[-1]):
            ends[round(p[0]/6), round(p[1]/6)].append((p, half, kind))
    order = ("highway", "ramp", "road", "street", "track", "rail")
    spots = [(*v[0][0], max(h for _, h, _ in v), min((k for _, _, k in v), key=order.index)) for v in ends.values() if len(v) > 2]
    jobs = json.loads((OUT/"raised.json").read_text("utf-8")).get(name, {}).get("interchanges", ()) if (OUT/"raised.json").exists() else ()
    return Zones(rows, spots, [[(j["at"][0]+85*cos(k*pi/4), j["at"][1]+85*sin(k*pi/4)) for k in range(8)] for j in jobs])


def apart(blocks, gap=60, least=6):
    """Blocks that stand in small groups away from the rest."""
    from math import floor
    cells, out, seen = defaultdict(list), set(), set()
    for b in blocks:
        for x, y in b["shape"]:
            cells[floor(x/gap), floor(y/gap)].append((x, y, b["id"]))
    beside = defaultdict(set)
    for (i, j), rows in cells.items():
        for x, y, a in rows:
            beside[a] |= {o for u in (i-1, i, i+1) for v in (j-1, j, j+1) for p, q, o in cells.get((u, v), ()) if o != a and hypot(p-x, q-y) < gap}
    for b in blocks:
        if b["id"] not in seen:
            group, todo = {b["id"]}, [b["id"]]
            while todo:
                for o in beside[todo.pop()]-group:
                    group.add(o)
                    todo.append(o)
            seen |= group
            out |= group if len(group) < least else set()
    return out


# ---- one region -----------------------------------------------------------
def one(name):
    cfg = R.settings()
    region = next(r for r in cfg["regions"] if r["id"] == name)
    data, types = routes(), R.read("meta")["types"]
    mine = [r for r in data["routes"] if r["region"] == name]
    blocks = {p: [b for b in survey("blocks.json") if b["place"] == p] for p in region["places"]}
    pts = [p for r in mine for p in r["points"][::4]]+[b["at"] for v in blocks.values() for b in v]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    box = min(xs)-300, min(ys)-300, max(xs)+300, max(ys)+300
    lines, segs, gone = R.shapes(), [], {r["id"] for r in data["dropped"]}
    for k, s in enumerate(R.read("segments")):
        line = lines.get(k) or s[11]
        if s[0] not in gone and any(box[0] <= x <= box[2] and box[1] <= y <= box[3] for x, y in line[::max(1, len(line)//6)]):
            kind = R.KIND[types[s[1]]]
            segs.append((kind, R.WIDE[kind]/2, line, s[2], s[0]))
    within = lambda x, y: box[0] <= x <= box[2] and box[1] <= y <= box[3]
    levels = [(*p, z) for r in data["routes"] if r["kind"] in ("street", "road", "track") for p, z in zip(r["points"], r["z"]) if within(*p)]
    levels += [(r["x"], r["y"], r["z"]) for r in cached("profiles.pickle", None) if r["type"] in ("street", "road", "track") and within(r["x"], r["y"])]
    land = B.Land([s[:3] for s in segs]+[(r["kind"], R.WIDE[r["kind"]]/2, r["points"]) for r in data["routes"] if any(within(*p) for p in r["points"][::3])], heights(), levels, box)
    fill, things = B.Filler(land, f"{name} houses"), Things(land, f"{name} things", clear(segs, name))
    areas, plots, essential, open_blocks, lacking = [], [], [], [], []
    used, city_at = Counter(), Grid(120)
    for place, spec in region["places"].items():
        todo = [b for b in blocks[place] if b["state"] in ("empty", "blank", "partly built")]
        for b in blocks[place]:
            if b["state"] == "no buildings drawn" and b["area"] > 400:
                green = b["mix"].get("dark green", 0)+b["mix"].get("light green", 0)
                open_blocks.append(dict(id=b["id"], place=place, area=b["area"], at=b["at"], ground="green" if green > .4 else "brown" if b["mix"].get("brown", 0) > .3 else "paved", range=(b.get("ground") or {}).get("range")))
        lone = apart(todo) if len(todo) >= 40 else set()  # a big city keeps together: blocks that lie outside it stay land
        steep = [b for b in todo if ((b.get("ground") or {}).get("range") or 0) > 30 or b["area"] < 700 or b["id"] in lone]
        for b in steep:
            open_blocks.append(dict(id=b["id"], place=place, area=b["area"], at=b["at"], ground="green", range=(b.get("ground") or {}).get("range"), why="outside the city: left as land" if b["id"] in lone else "too steep or too small for a building"))
        todo = [b for b in todo if b not in steep]
        if not todo:
            continue
        big = len(todo) >= 14
        kinds = B.districts(todo, spec["styles"], big)
        need = {b["id"]: b for b in todo}
        for n, (kind, group) in enumerate(B.grouped(todo, kinds)):
            like = spec.get("prefer")
            src = B.source(kind, group, spec["styles"], land, used, prefer=like) or B.source(kind, group, spec["styles"], land, used, 1, like)
            if not src:  # the copied city has none of these: the kind that stands next to them most often
                other = {"industrial": "shops", "apartments": "homes", "homes": "apartments", "downtown": "shops", "shops": "homes"}[kind]
                src = B.source(other, group, spec["styles"], land, used, prefer=like)
                kind = other if src else kind
                kinds.update({b["id"]: kind for b in group})
            if not src:
                lacking.append(f"{place}: no real neighbourhood of {kind} found for {len(group)} blocks")
                continue
            title = f"{place} {kind} {n+1}"
            rows = [s for s in load("sources.json") if s["city"] == src["city"] and s["district"] in src["districts"]]
            look = rows[0] if rows else next((s for s in load("sources.json") if s["city"] == src["city"]), {})
            soil, own = look, V.style(src["city"], src["districts"], kind)
            if spec.get("setting"):  # the same buildings on another place's ground, such as snow
                soil = next((s for s in load("sources.json") if s["city"] == spec["setting"] and s["kind"] == kind), None) or next(s for s in load("sources.json") if s["city"] == spec["setting"])
                own = V.style(spec["setting"], [soil["district"]], kind)
            plot = {}
            try:
                plot = {k: v for k, v in survey(f"{src['city']}/house_plots.json").items() if k in src["districts"]}
            except (OSError, ValueError):
                pass
            areas.append(dict(name=title, place=place, kind=kind, blocks=[b["id"] for b in group], hectares=round(sum(b["area"] for b in group)/1e4, 1), city=src["city"], districts=src["districts"], models=src["models"], slope=src["slope"], why=spec["why"], plot_style=own, setting=spec.get("setting"),
                              uses=list(B.WANT[kind]), road=soil.get("road", [""])[:1], pavement=soil.get("pavement", [""])[:1], yard=[t for t in soil.get("yard", []) if t not in load("textures.json")[spec.get("setting") or src["city"]]["road"]][:3], lamp=[m for m, _ in look.get("lamp", [])], plants=[m for m, _ in soil.get("plants", [])], yards_and_fences=plot))
            for b in group:
                ring = B.clean([tuple(p) for p in b["shape"]])
                plots.append(dict(id=b["id"], ring=ring, area=title, level=(b.get("ground") or {}).get("level"), range=(b.get("ground") or {}).get("range")))
                city_at.add(*b["at"], (src["city"], kind, src["districts"][0]))
        # essential buildings get the first choice of frontage
        given = survey("plan.json")["places"].get(place, {})
        models, offered = survey("models.json"), survey("plan.json")["offered"]
        by_plot = {p["id"]: p for p in plots}
        middle = sorted((b for b in todo if kinds[b["id"]] in ("shops", "downtown")), key=lambda b: dist(b["at"], (mid([t["at"][0] for t in todo]), mid([t["at"][1] for t in todo])))) or todo
        turn = 0
        for service, count in given.get("need", {}).items():
            spots = [g for g in given.get("given", {}).get(service, []) if g["block"] in need and g["block"] in by_plot][:count]
            styled = [m for m in offered.get(service, []) if any(NAMES.get(c) in models[m]["areas"] for c in spec["styles"]) and not models[m]["special"]]
            for i in range(count):
                g = spots[i] if i < len(spots) else None
                choice = ([g["model"]] if g else [])+styled+[m for m in offered.get(service, []) if not models[m]["special"]]
                tries = ([need[g["block"]]] if g else [])+[middle[(turn+k) % len(middle)] for k in range(min(len(middle), 14))]
                if service in ("stadium or arena", "railway station", "car park"):  # rare and large: any block will do, the largest first
                    tries += sorted(todo, key=lambda b: -b["area"])[:30]
                done = False
                for b in tries:
                    if b["id"] not in by_plot:
                        continue
                    p = by_plot[b["id"]]
                    for m in [m for m in choice if int(m) not in B.refused() or service == "power substation"][:6]:  # a substation is all masts and pipes
                        if fill.used[int(m)] < 2 and fill.special(b, p["ring"], p["area"], service, m, g["at"] if g else b["at"], models[m]["box"]):
                            essential.append(dict(service=service, place=place, block=b["id"], model=int(m), name=models[m]["name"], at=fill.lots[-1]["front"]))
                            done = True
                            break
                    if done:
                        break
                turn += 3
                if not done:
                    lacking.append(f"{place}: no room found for {service}")
        by_block = {b["id"]: b for b in todo}
        for a in areas:
            if a["place"] == place:
                for i in a["blocks"]:
                    fill.fill(by_block[i], by_plot[i]["ring"], a["name"], a["kind"], dict(city=a["city"], districts=a["districts"]))
    # streets: what lines them decides what stands on them
    for v in fill.lots:
        c = B.corners(v["front"], v["out"], v["house"])
        things.houses.add((c[0][0]+c[2][0])/2, (c[0][1]+c[2][1])/2, c)
    def city_of(x, y, reach=140):
        hit = min(city_at.near(x, y, reach), default=None, key=lambda t: t[0])
        return hit[1] if hit else (None, None, None)
    joints = defaultdict(list)
    for kind, half, line, state, i in segs:
        if kind in ("street", "road") and len(line) > 1 and R.length_of(line) > 12:
            for a, b in ((line[0], line[min(3, len(line)-1)]), (line[-1], line[-min(4, len(line))])):
                joints[round(a[0]/6), round(a[1]/6)].append((a, atan2(b[1]-a[1], b[0]-a[0]), half, state in (1, 2)))
    nodes = []
    for rows in joints.values():
        ways = []
        for a, ang, half, _ in rows:
            if all(abs((ang-o+pi) % (2*pi)-pi) > .5 for o, _ in ways):
                ways.append((ang, half))
        # a junction that stands already keeps what it has
        if len(ways) >= 3 and any(r[3] for r in rows) and city_of(*rows[0][0])[0]:
            nodes.append(dict(x=rows[0][0][0], y=rows[0][0][1], arms=len(ways), ways=ways))
    things.junctions(nodes, lambda x, y: city_of(x, y)[0])
    streets = []
    for kind, half, line, state, i in segs:
        if kind not in ("street", "road"):
            continue
        m = line[len(line)//2]
        city, group, district = city_of(*m)
        if city and state in (1, 2):
            things.street(line, half, city, group, district)
        if city:
            streets.append(dict(points=line, kind=kind, group=group, city=city, built=state not in (1, 2)))
    things.behind(fill.lots, {p["id"]: p["ring"] for p in plots}, sum(R.length_of(s["points"]) for s in streets if not s["built"])/1000, B.corners)
    # plants in yards and parks, as thick as in the original blocks of the same kind
    usual, by_area = load("blocks.json")["all"], {a["name"]: a for a in areas}
    for p in plots:
        a = by_area[p["area"]]
        names = [n for n in a["plants"] if n] or ["sm_veg_tree4"]
        rate = usual.get(a["kind"], {}).get("plants_per_hectare", [0, 0, 2])[2]
        if rate:
            things.inside(p["ring"], "palm" if "palm" in names[0] else "tree", names, rate*area(p["ring"])/1e4)
    shape, look = {b["id"]: b["shape"] for b in survey("blocks.json")}, {a["place"]: a for a in areas}
    main = {}
    for p, s in region["places"].items():  # the city that most of a place copies
        n = Counter()
        for a in areas:
            n[a["city"]] += a["hectares"]*(a["place"] == p)
        main[p] = n.most_common(1)[0][0] if p in look else next(iter(s["styles"]))
    short = Counter(x.split(": ")[0] for x in lacking if x.endswith("for car park"))
    stand = {(e["place"], e["service"]): e["at"] for e in essential}
    asked = []
    for s in region.get("sites", ()):  # a stadium that found its place among the buildings needs no second one; a station brings its platforms to its building
        if s["type"] == "stadium" and (s["place"], "stadium or arena") in stand:
            continue
        asked.append(dict(s, at=stand[s["place"], "railway station"]) if s["type"] == "station" and (s["place"], "railway station") in stand else s)
    sites = V.sites(mine, blocks, open_blocks, main, asked, {p: s["styles"] for p, s in region["places"].items()})
    V.sort_open(open_blocks, areas, plots, main, short, things.dice)
    parks = Counter(o["place"] for o in open_blocks if o["kind"] == "car park" and not o.get("site"))
    for x in [x for x in lacking if x.endswith("for car park")]:  # an open block serves
        if parks[x.split(": ")[0]] > 0:
            parks[x.split(": ")[0]] -= 1
            lacking.remove(x)
    for s in sites:
        for x in [x for x in lacking if s.get("place") and x.startswith(s["place"]) and {"stadium": "stadium", "station": "railway station"}.get(s["type"], "-") in x][:1]:
            lacking.remove(x)
    for o in open_blocks:
        if o.get("site") or o["area"] > 60000:
            continue
        own = look.get(o["place"])
        names = [n for n in (own["plants"] if own else o["plants"]) if n] or o["plants"] or ["sm_veg_tree4"]
        for what, kind, models in (("trees", "palm" if "palm" in names[0] else "tree", names), ("benches", "bench or table", ["parkbench1", "gardenbencha"]), ("lamps", "lamp", (own and own["lamp"][:1]) or ["lamppost3"])):
            if o["rates"].get(what):
                things.inside(shape[o["id"]], kind, models, o["rates"][what]*o["area"]/1e4)
    # buildings that stand already count for how full a block is
    for p in plots:
        x, y = sum(q[0] for q in p["ring"])/len(p["ring"]), sum(q[1] for q in p["ring"])/len(p["ring"])
        p["standing"] = [ring for _, (ring, _) in land.originals.near(x, y, 400) if inside(sum(q[0] for q in ring)/len(ring), sum(q[1] for q in ring)/len(ring), p["ring"])]
    # routes: surface, original parts, what to watch
    rows, issues, lanes = [], [], Grid(40)
    for kind, half, line, state, i in segs:
        if kind in ("highway", "ramp"):
            for a, b in zip(line, line[1:]):
                for k in range(max(1, round(dist(a, b)/12))+1):
                    t = k/max(1, round(dist(a, b)/12))
                    lanes.add(a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, i)
    for r in mine:
        m = r["points"][len(r["points"])//2]
        city = city_of(*m, 200)[0]
        tex, wide, why = surface(r, city, bool(city))
        wide = wide if 4 <= wide <= 46 else R.WIDE[r["kind"]]
        wide = 34 if r["double"] and r["kind"] == "highway" and wide < 20 else wide
        if r["kind"] in ("highway", "ramp"):  # carriageways side by side: each only as wide as the space between their lines
            beside = [min((d for d, i in lanes.near(*p, 46) if i != r["id"]), default=99) for p in r["points"][2:-2]]
            if beside:
                wide = max(10, min(wide, round(mid(beside))-1))
        reuse = [dict(kind=t, start=a, end=b, height=d, original=part(t, r["kind"], b-a, m)) for t, a, b, d in r["works"] if t in ("bridge", "tunnel") and b-a >= 20]
        rows.append(dict(id=r["id"], kind=r["kind"], state=r["state"], area=r["area"], length=r["length"], left=round(r["length"]*(1-r["share"])), width=wide, surface=tex, surface_from=why, steepest=r["steepest"], points=[[*p, z] for p, z in zip(r["points"], r["z"])], works=r["works"], parts=reuse))
        if r["over_limit"]:
            issues.append(dict(at=[round(c) for c in m], what=f"{r['id']}: {r['kind']} climbs {r['steepest']}% between two fixed ends", do="lengthen it with a bend, or move its join, before cutting the road"))
    for c in data["crossings"]:
        p = c["at"]
        if box[0] < p[0] < box[2] and box[1] < p[1] < box[3] and any(dist(p, r["points"][0]) < 3 or dist(p, r["points"][-1]) < 3 for r in mine):
            issues.append(dict(at=[round(v) for v in p], what=f"{c['kinds'][c['over']]} passes over {c['kinds'][c['under']]}", do=f"deck at least {R.CLEAR['over rail' if c['kinds'][c['under']] == 'rail' else 'over road']} above; no junction here"))
    for p in plots:  # large blocks that stay emptier than the original's
        usual, size = check_region.filling(by_area[p["area"]]["kind"], area(p["ring"])), area(p["ring"])
        now = check_region.L.on_block(p["ring"], [B.corners(v["front"], v["out"], v["house"]) for v in fill.lots if v["plot"] == p["id"]]+p["standing"])[0]
        if usual and size > 6000 and now < usual[0][0]:
            issues.append(dict(at=[round(sum(q[k] for q in p["ring"])/len(p["ring"])) for k in (0, 1)], what=f"block {p['id']} ({size/1e4:.1f} ha) is only {now:.0%} built; originals of its kind and size have {usual[0][0]:.0%} to {usual[0][2]:.0%}", do="add a second row, a car park or a square, or make it a park"))
    crossings = []
    for s in R.read("structures"):
        if s[1] == "interchange" and s[2] in (1, 2) and s[9]:
            p = s[9][len(s[9])//2]
            if any(r["kind"] in ("ramp", "highway") and min(dist(p, k) for k in r["points"][::3]) < 120 for r in mine):
                stand = [o for o in parts().get(("interchange", "ramp"), [])]
                best = min(stand, key=lambda o: abs(log(o[0]/max(1, s[4]))), default=None)
                crossings.append(dict(id=s[0], at=p, drawn=s[6], ramps_length=s[4], reuse=best and dict(id=best[1], place=best[2], about=best[4], at=best[3])))
    ends = [dict(at=[round(v, 1) for v in data["where"][n]], z=round(z, 2)) for n, z in data["pinned"].items() if n in {e for r in mine for e in (r["a"], r["b"])}]
    others = defaultdict(set)
    for r in data["routes"]:
        for n in (r["a"], r["b"]):
            others[n].add(r["region"])
    borders = [dict(at=[round(v, 1) for v in data["where"][n]], z=round(data["z"][n], 2), other=sorted(str(o) for o in others[n] if o != name)) for n in {e for r in mine for e in (r["a"], r["b"])} if len(others[n]) > 1 and n in data["z"]]
    city = dict(name=name, streets=streets, nodes=[dict(x=n["x"], y=n["y"], arms=n["arms"], signals=n.get("signals", False)) for n in nodes], plots=plots, areas={a["name"]: dict(city=a["city"], districts=a["districts"], group=a["kind"], build=True) for a in areas}, lots=fill.lots,
                objects=[dict(kind=o["kind"], name=o["name"], x=o["x"], y=o["y"]) for o in things.rows])
    # only streets we build count for the objects; the built ones have theirs
    test = dict(city, streets=[s for s in streets if not s["built"]] or streets)
    report = check_region.check(test) if len(fill.lots) > 5 and streets else None
    plan = dict(id=name, title=region["title"], number=region["number"], box=[round(v) for v in box], routes=rows, areas=areas, plots=plots, lots=fill.lots, objects=things.rows, nodes=city["nodes"], streets=streets, open_blocks=open_blocks, essential=essential, lacking=lacking, issues=issues, interchanges=crossings,
                fixed_ends=ends, borders=borders, refused=dict(fill.refused.most_common()), check=report)
    for s in sites:
        block = next((o for o in open_blocks if o["id"] == s["block"]), None)
        if block and s["copy"]["hectares"]*1e4 > 1.3*block["area"]:
            issues.append(dict(at=s["at"], what=f"the {s['type']} of {NAMES[s['copy']['city']]} covers {s['copy']['hectares']} ha, its block here has {block['area']/1e4:.1f}", do="copy its middle only, or give it the next block too"))
    zones = V.fitted(V.zones(areas, plots, "P"+name.split("-")[0].upper()), plots)
    carried = {m: V.parts_of(m) for m in {v["model"] for v in fill.lots}}
    plan.update(sites=sites, zones=zones, zone_hits=V.zone_hits(zones, plots), building_parts={m: p for m, p in carried.items() if p}, road_looks={c: dict(zip(("looks", "light"), V.road_looks(c))) for c in {*main.values(), *(a["city"] for a in areas)}}, main_city=main)
    with gzip.open(OUT/f"{name}.json.gz", "wt", encoding="utf-8") as f:
        json.dump(plan, f)
    km = Counter()
    for r in rows:
        km[r["kind"]] += r["left"]/1000
    return name, dict(km={k: round(v, 1) for k, v in km.items()}, blocks=len(plots), areas=len(areas), buildings=len(fill.lots), essential=f"{len(essential)} of {len(essential)+sum('no room' in x for x in lacking)}", things=dict(Counter(o["kind"] for o in things.rows).most_common(8)), junctions=len(nodes), signals=sum(n["signals"] for n in city["nodes"]), issues=len(issues), interchanges=len(crossings), open_kinds=dict(Counter(o["kind"] if not o.get("site") else "site" for o in open_blocks)), sites=[f"{s['type']} like {s['copy']['city']}" for s in sites], zone_hits=plan["zone_hits"], with_parts=sum(v["model"] in plan["building_parts"] for v in fill.lots), lacking=lacking,
                      check=report and f"{report['passed']} of {report['of']}", refused=dict(fill.refused.most_common(4)))


if __name__ == "__main__":
    names = sys.argv[1:] or [r["id"] for r in R.settings()["regions"] if r["id"] not in R.settings()["built_regions"]]  # a finished region keeps the plan it was built from
    if len(names) == 1:
        print(one(names[0]))
    else:
        with Pool(min(len(names), workers(1.1, 2))) as pool:
            for n, s in pool.imap_unordered(one, names, chunksize=1):
                print(n, json.dumps(s), flush=True)
