"""Turn region plans into drafts of the settings that the build tools read.

plan_to_build.py [region ...]                  writes data/region-plans/build/<region>.json with
    road_area      entry for config/road_areas.json: every planned line the road builder can make, with its heights, split where a bridge carries it
    network        entry for config/highways.json: highways, bridges and compact interchanges, as raised lines with their heights
    region_build   entry for config/region_builds.json: each area with the real neighbourhood it copies (plots: see below)
    by_hand        what no builder makes yet: rails, tunnels, runways, and interchanges that need a standing highway
    traffic        signalled junctions, traffic stops and parked cars
    people         rows for info.zon and map.zon, and the kind of each new zone, so the right people and cars appear
    sites          whole original places to copy: airports, harbours, stations, stadiums, beaches, farms
    open_blocks    what each block without buildings becomes, with its surface, plants and parked cars
    building_parts signs, roof parts and night lights that belong to the planned buildings
plan_to_build.py plots <region> <built roads>  once the roads are cut: which numbered plot belongs to which area

Nothing in config/ is changed: copy the entries over when the region starts.
"""
from collections import Counter, defaultdict
from math import dist
from pathlib import Path
import gzip
import json
import pickle
import sys

from base import ROOT, inside, load
from ground_plans import names as ground_names
from plan_life import styles
from single_streets import single

OUT = ROOT/"data/region-plans"
LEVEL = {n: k for k, n in {0: "CS", 1: "LS", 2: "SF", 3: "LV", 4: "DST", 5: "LC", 6: "VC", 7: "RC", 8: "CC", 9: "FW", 10: "IC", 11: "JP", 12: "CM", 13: "UPS", 14: "BW"}.items()}  # numbers of map.zon
CAN = {"street": "street", "road": "road", "track": "track"}  # highways and ramps come from plan_raised.py
NUMBERS = 121400  # first of the model numbers kept free for the regions: 121349 to 150269 are unused, and the original goes up to 180577
HALF = {"twin": 12.5, "road": 5., "lane": 4., "ramp": 4., "rail": 3.6}  # as in tools/pe_highway.py
OPEN, ACROSS = .3, 34.  # the finished cities leave 19% to 40% of their blocks open; two blocks with a street between them
GRADE = {"tr": .15, "or": .09, "cr": .08}  # steepest slope of a bridge that carries a track, road or street
SHARE = dict(network=(0, 499), road_area=(500, 1499), region_build=(1500, 2399))  # each region has 2400: its parts never collide, also when built side by side


def numbers(name, part):
    at = [r["id"] for r in json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))["regions"]].index(name)
    return [NUMBERS+2400*at+v for v in SHARE[part]]


def split(route, bridges):
    """The line's pieces between its bridges, as [(points, heights)]."""
    pts, along = route["points"], [0.]
    for a, b in zip(pts, pts[1:]):
        along.append(along[-1]+dist(a[:2], b[:2]))
    where = lambda p: along[min(range(len(pts)), key=lambda k: dist(pts[k][:2], p))]
    cuts = sorted(sorted((where(b["points"][0]), where(b["points"][-1]))) for b in bridges)
    out, start = [], -1.
    for a, b in [*cuts, (1e9, 1e9)]:
        piece = [p for p, s in zip(pts, along) if start <= s <= a]
        if len(piece) > 1:
            out.append(([p[:2] for p in piece], [p[2] for p in piece]))
        start = max(start, b)
    return out


def beside(p, line):
    best = 1e9
    for a, b in zip(line, line[1:]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy or 1)))
        best = min(best, dist(p[:2], (a[0]+t*dx, a[1]+t*dy)))
    return best


LOW = 7.  # a bridge that starts or ends lower than this can't be as high over water as a highway


MIDDLE_LINE = {"tar_1line256hv"}  # road textures with the centre line at one side


def network(plan, raised, looks):
    """Highways, bridges and crossings as one entry for config/highways.json, and what is left of it for later."""
    lines, crossings, later = {}, [], []
    long = lambda l: sum(dist(a, b) for a, b in zip(l["points"], l["points"][1:]))
    for n, l in sorted(raised["lines"].items(), key=lambda t: -long(t[1])):  # a line that joins another comes after it
        if l["profile"] == "rail":
            later.append(dict(id=n, kind="rail bridge", why="railways come last", points=l["points"]))
            continue
        lines[n] = dict(profile=l["profile"], points=l["points"], heights=l["heights"], **({"grade": GRADE[n.split("-")[0]]} if n.split("-")[0] in GRADE else {}), **({"over": l["over"]} if "over" in l else {}))
        if l["profile"] == "road" and n[:2] != "hw":  # a bridge of a country road: no bump at its ends, and low ends mean a low bridge
            lines[n].update(gentle="bridge", **({"dry": True} if min(l["heights"][0], l["heights"][-1]) < LOW else {}))
        joins = {}
        for key, end in (("from", 0), ("to", -1)):
            near = sorted((beside(l["points"][end], o["points"])-HALF[o["profile"]], m) for m, o in lines.items() if m != n and m[:2] == "hw" and n[:2] == "hw")
            if near and near[0][0] < 22:
                joins[key] = near[0][1]
        if len(set(joins.values())) == 1 and len(joins) == 2 and long(l) < 420:  # a leftover beside the highway it starts and ends on
            del lines[n]
            continue
        lines[n].update(joins)
    for j in raised["interchanges"]:
        if j["form"] == "diamond" and "upper" in j or j["form"] == "fork" and "stem" in j:
            crossings.append({k: j[k] for k in ("form", "name", "upper", "lower", "stem", "through", "at") if k in j})
        else:
            later.append(dict(id=j["name"], kind="interchange", why="meets a standing road or highway: finish it once that road's place is measured", form=j["form"], at=j["at"]))
    base = json.loads((ROOT/"config/highways.json").read_text("utf-8"))["vice-highways"]["looks"]  # concrete, middle strip and bank; lanes and road as in the copied city
    looks = {**base, **{k: looks[v] for k, v in (("lane", "highway"), ("road", "road")) if v in looks}}
    looks["median"] = dict(looks["concrete"])  # plain: a patterned texture repeats as bands across the strip
    if looks["lane"]["texture"] in MIDDLE_LINE:
        looks["lane"] = {**looks["lane"], "flip": True}  # its line runs between the two lanes, not along the edges
    return dict(title=f"{plan['title']}: highways and bridges", lines=lines, interchanges=crossings, looks=looks, still_needed=["light of the copied city", "trim: what stands in the way", "a look at median, concrete and bank"]), later


def read(name):
    return json.loads(gzip.open(OUT/f"{name}.json.gz").read())


def traffic(plan):
    """Signals, stops and parked cars, each at the rate of the copied city."""
    parked, stops = load("hidden.json")["parked cars"], load("junctions.json")
    km = defaultdict(float)
    for s in plan["streets"]:
        if not s["built"]:
            km[s["city"]] += sum(((a[0]-b[0])**2+(a[1]-b[1])**2)**.5 for a, b in zip(s["points"], s["points"][1:]))/1000
    rows = {}
    for city, k in km.items():
        rule = stops.get(city) or stops["all"]
        without = [r["signals_without_traffic_stop"] for r in rule.values() if r["with_signals"] > .1]
        rows[city] = dict(street_km=round(k, 1), parked_cars=round(k*parked.get(city, {}).get("per_km", 0)), cars_stop_at_signals=bool(without) and sum(without)/len(without) < .5)
    for o in plan["open_blocks"]:  # car parks
        if o.get("cars") and not o.get("site"):
            c = plan["main_city"].get(o["place"])
            if c in rows:
                rows[c]["parked_cars"] += o["cars"]
    return dict(signalled=[[n["x"], n["y"]] for n in plan["nodes"] if n["signals"]], by_city=rows)


def people(plan):
    """Zone rows for the map files. The kind (0767) and race (0874) have to be set by a script."""
    names, city, kinds, done = [], [], [], set()
    for z in plan["zones"]:
        x0, y0, x1, y1 = z["box"]
        names.append(f"{z['code']}, 0, {x0}.0, {y0}.0, -100.0, {x1}.0, {y1}.0, 400.0, 1, {z['code']}")
        kinds.append(dict(code=z["code"], area=z["area"], kind=z["kind"], number=z["number"], race=z["race"], like=z["like"]))
        if z["people_now"] != z["people_of"] and z["area"] not in done:
            done.add(z["area"])
            city.append(f"{z['code']}, 3, {x0}.0, {y0}.0, -500.0, {x1}.0, {y1}.0, 500.0, {LEVEL[z['people_of']]}, UNUSED")
    return dict(info_zon=names, map_zon=city, kinds=kinds, still_needed=["a name on screen for each zone (your choice)", "a small script that sets the kinds"])


def draft(plan):
    raised = json.loads((OUT/"raised.json").read_text("utf-8")).get(plan["id"], dict(lines={}, interchanges=[]))
    carried = defaultdict(list)
    for n, l in raised["lines"].items():
        if "-b" in n:
            carried[l["of"][0]].append(l)
    there = OUT/"standing_roads.json"  # standing_roads.py: what the pause map shows a little off, but really stands
    there = json.loads(there.read_text("utf-8")).get(plan["id"], {}) if there.exists() else {}
    stands = {n for n, r in there.items() if r["stands"]}
    raised["lines"] = {n: l for n, l in raised["lines"].items() if not ("-b" in n and l["of"][0] in stands)}
    lines, hand = {}, []
    ravines = {r["id"] for r in plan["routes"] if r["kind"] == "track" and carried[r["id"]]}  # an off-road track that would need a bridge isn't built
    raised["lines"] = {n: l for n, l in raised["lines"].items() if not ("-b" in n and l["of"][0] in ravines)}
    for r in plan["routes"]:
        if r["kind"] in ("highway", "ramp") or r["id"] in stands | ravines:
            continue
        if r["state"] == "partly built" or r["kind"] not in CAN:
            hand.append(dict(id=r["id"], kind=r["kind"], why="partly built: finish the standing road" if r["kind"] in CAN else "no builder for this type yet", left=r["left"], points=r["points"], **({"missing": there[r["id"]]["gaps"]} if r["id"] in there else {})))
            continue
        for k, (pts, heights) in enumerate(split(r, carried[r["id"]])):
            lines[r["id"]+(f"-{k+1}" if carried[r["id"]] else "")] = dict(type=CAN[r["kind"]], points=pts, heights=heights)
        hand += [dict(id=r["id"], kind=p["kind"], why="original part to fit", start=p["start"], end=p["end"], height=p["height"], original=p["original"]) for p in r["parts"] if p["kind"] != "bridge"]
    leads = {}
    for e in plan["fixed_ends"]:
        for name, r in lines.items():
            if any((q[0]-e["at"][0])**2+(q[1]-e["at"][1])**2 < 9 for q in (r["points"][0], r["points"][-1])):
                leads[name] = [*e["at"], e["z"]]
    doubles = single(lines, [v[:2] for v in leads.values()])
    number = lambda a: [p["id"] for p in plan["plots"] if p["area"] == a["name"]]
    areas = [dict(name=a["name"], city=a["city"], districts=[d for d in a["districts"]], uses=a["uses"], plots=[], blocks=number(a), like=f"{a['kind']} of {', '.join(d or 'the land outside named districts' for d in a['districts'])}",
                  paved=a["kind"] in ("shops", "downtown", "industrial"), pavement=a["pavement"], yard_seen=a["yard"], lamp=a["lamp"], plants=a["plants"], plot_style=a["plot_style"], wall=styles()[0].get(a["plot_style"], {}).get("wall")) for a in plan["areas"]]
    service = [dict(service=e["service"], model=e["model"], name=e["name"], block=e["block"], at=e["at"]) for e in plan["essential"]]
    looks = plan["road_looks"].get(next(iter(plan["main_city"].values()), None)) or dict(looks={}, light={})
    stem, table = plan["id"].split("-")[1][:5], json.loads((OUT/"ground_plans.json").read_text("utf-8"))
    below = sorted({n for r in lines.values() for n in ground_names(r["points"], table)})
    high, later = network(plan, raised, looks["looks"])
    high.update(ground=sorted({n for r in high["lines"].values() for n in ground_names(r["points"], table)}), streets=plan["id"], stem=stem+"hwy", model_ids=numbers(plan["id"], "network"))
    hand += later
    return dict(region=plan["id"], title=plan["title"], network=high, road_area=dict(title=f"{plan['title']}: roads", plan=below, box=[0, 0, 1, 1], kinds={}, add=lines, leads=leads, merge=22, spacing=26, transitions=True, stem=stem+"rds", model_ids=numbers(plan["id"], "road_area"), network=f"{plan['id']}-highways", **looks, looks_by_place={p: dict(city=c, **plan["road_looks"].get(c, {})) for p, c in plan["main_city"].items()}),
                region_build=dict(title=plan["title"], area=plan["id"], clear=[plan["id"], plan["id"]+"-highways"], place=plan["title"], seed=7300+plan["number"] if isinstance(plan.get("number"), int) else 7300, open=[], street_things=True, lowest=2.2, map_file=plan["id"]+".json", smallest=420, apart=130, stem=stem+"cty", model_ids=numbers(plan["id"], "region_build"), areas=areas, essential=service, still_needed=["plots of each area: plan_to_build.py plots"]), by_hand=hand, doubles=[m for m, _ in doubles], traffic=traffic(plan), people=people(plan), sites=plan["sites"], building_parts=plan["building_parts"],
                open_blocks=[{k: o.get(k) for k in ("id", "place", "kind", "site", "area", "at", "textures", "plants", "cars")} for o in plan["open_blocks"]])


def match(rings, plots):
    """{area: [number of each outline]}: an outline belongs to the area of the planned block whose middle it holds, or that holds its own middle."""
    middle = lambda r: (sum(p[0] for p in r)/len(r), sum(p[1] for p in r)/len(r))
    out, lost = defaultdict(list), []
    for n, ring in enumerate(rings):
        ring = [tuple(p[:2]) for p in ring]
        hits = Counter(p["area"] for p in plots if inside(*middle(p["ring"]), ring) or inside(*middle(ring), [tuple(q) for q in p["ring"]]))
        if hits:
            out[hits.most_common(1)[0][0]].append(n)
        else:
            lost.append(n)
    return dict(out), lost


def filled(plots, found, lost, kinds, spots):
    """Build on open blocks among built ones until no more than OPEN of all blocks stay open, as in the finished cities.

    Returns ({area: outlines to build on}, {area: outlines that stay open, with that area's plants})."""
    middle = lambda r: (sum(p[0] for p in r)/len(r), sum(p[1] for p in r)/len(r))
    def marks(r):
        out = []
        for p, q in zip(r, [*r[1:], r[0]]):
            n = max(1, int(dist(p[:2], q[:2])//15))
            out += [(p[0]+(q[0]-p[0])*k/n, p[1]+(q[1]-p[1])*k/n) for k in range(n)]
        return out
    edge = [marks(r) for r in plots]
    beside = lambda m, n: any(dist(p, q) < ACROSS for p in edge[m] for q in edge[n])
    area = {n: name for name, ns in found.items() for n in ns}
    todo, built = list(lost), set(area)
    while todo and len(todo) > OPEN*len(plots):
        rows = []
        for n in todo:
            near = [m for m in built if beside(n, m)]  # only planned blocks count: filled ones don't spread
            rows.append((-len(near), sum(1 for q in edge[n])*15, n, near))
        count, _, n, near = min(rows)
        if count > -2:
            break
        names = Counter(area[m] for m in near)
        calm = [(c, x) for x, c in names.items() if kinds.get(x) != "downtown"] or [(-min(dist(middle(plots[n]), at) for at, y in spots if y == x), x) for x, k in kinds.items() if k in ("shops", "apartments") and any(y == x for _, y in spots)] or [(c, x) for x, c in names.items()]
        area[n] = max(calm)[1]
        todo.remove(n)
    out, land = defaultdict(list), defaultdict(list)
    for n, name in sorted(area.items()):
        out[name].append(n)
    green = [(at, name) for at, name in spots if kinds.get(name) != "downtown"] or spots
    for n in sorted(todo):
        land[min((dist(middle(plots[n]), at), name) for at, name in green)[1]].append(n)
    return dict(out), dict(land)


def main():
    a = sys.argv[1:]
    if a[:1] == ["plots"]:
        sys.path.insert(0, str(ROOT/"tools"))
        from pe_plots import area, rings
        rim = pickle.loads((ROOT/f"analysis/regions/{a[2]}/roads.pickle").read_bytes())["rim"]
        plots = sorted((r for r in rings(rim) if area(r) < -420), key=lambda r: (round(min(p[0] for p in r)), round(min(p[1] for p in r))))  # the order pe_neighbourhood_plan.py numbers them in
        from pe_settings import settings
        plots += [[tuple(q) for q in row["ring"]] for row in settings(ROOT, "region_builds").get(a[1]+"-city", {}).get("open", ())]
        found, lost = match(plots, read(a[1])["plots"])
        kinds = {a["name"]: a["kind"] for a in read(a[1])["areas"]}
        found, land = filled(plots, found, lost, kinds, [((sum(q[0] for q in p["ring"])/len(p["ring"]), sum(q[1] for q in p["ring"])/len(p["ring"])), p["area"]) for p in read(a[1])["plots"]])
        print(json.dumps(dict(built=found, open=land), ensure_ascii=False))
        return
    (OUT/"build").mkdir(exist_ok=True)
    for name in a or [r["id"] for r in json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))["regions"]]:
        d = draft(read(name))
        (OUT/f"build/{name}.json").write_text(json.dumps(d, ensure_ascii=False), "utf-8")
        print(name, len(d["road_area"]["add"]), "lines,", len(d["network"]["lines"]), "raised,", len(d["network"]["interchanges"]), "crossings,", len(d["road_area"]["plan"]), "ground plans,", len(d["road_area"]["leads"]), "fixed ends,", len(d["region_build"]["areas"]), "areas,", dict(Counter(h["kind"] for h in d["by_hand"])), {c: r["parked_cars"] for c, r in d["traffic"]["by_city"].items() if r["parked_cars"]})


if __name__ == "__main__":
    main()
