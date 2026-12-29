"""What a plan needs besides roads and buildings: yard styles, road surfaces with their light, zones with their people, open blocks by kind,
whole special places to copy, and the signs and roof parts of each building. Used by plan_region.py.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import dist, hypot
import json

from base import NAMES, ROOT, load, mid, survey

OPEN_LAND = "open grass or soil"
# people and cars by city, as PECore names them; the others use the common files
PEOPLE_OF = {"los-santos": "LS", "san-fierro": "SF", "las-venturas": "LV", "vice-city": "VC", "liberty-city": "LC", "carcer-city": "CC", "rose-city": "RC", "independence": "IC", "cottonmouth": "CM", "bullworth": "BW", "jackalope": "JP", "upstate-liberty": "UPS",
             "cheyenne-frostwater": "FW", "sa-desert": "DST"}
USUAL = {"homes": "average homes", "apartments": "poor homes", "shops": "shopping", "downtown": "business", "industrial": "industry"}  # where the copied neighbourhood has no kind set
WILD = ("desert", "countryside", "park", "golf club", "airport", "airport runway")  # kinds that never belong to blocks of buildings in a city


@lru_cache(None)
def styles():
    import pe_neighbourhoods as N
    made = json.loads((ROOT/"config/neighbourhoods.json").read_text("utf-8"))["plots"]
    return N.settings()["plots"], {k.lower(): k for k in made}


def style(city, districts, kind):
    """Name of the yard style: made by hand for that district, else measured there, else that of the city's blocks of this kind."""
    have, made = styles()
    suits = lambda name: kind == "apartments" or bool(have[name].get("paved")) == (kind != "homes")  # no lawns round a warehouse, no paving round a house
    for d in districts:
        if d and d.lower() in made and suits(made[d.lower()]):
            return made[d.lower()]
    for d in districts:
        if f"{city}/{d}" in have and suits(f"{city}/{d}"):
            return f"{city}/{d}"
    for k in (kind, {"apartments": "homes", "downtown": "shops", "industrial": "shops", "shops": "downtown", "homes": "apartments"}[kind], "open land"):
        if f"{city}/{k}" in have:
            return f"{city}/{k}"


def road_looks(city):
    """(looks, light) as config/road_areas.json wants them."""
    looks, light = {}, {}
    for kind, name, hard in (("street", "street", 1), ("road", "road", 1), ("highway", "highway", 1), ("crossing", "crossing", 1), ("track", "track", 27), ("pavement", "pave", 4)):
        rows = [r for r in load("surfaces.json").get(city, {}).get("roads", {}).get(kind, ()) if r["texture"].isascii()]  # one name has a broken letter
        if rows:
            r = rows[0]
            looks[name] = dict(texture=r["texture"], book=r["book"], surface=hard, period=r["period"], **{k: True for k in ("turned", "full") if r[k]})
            light.setdefault(r["book"], [r["day"], r["night"]])
    if "street" in looks:
        looks.setdefault("road", looks["street"])
    return looks, light


# ---- zones ----------------------------------------------------------------
def zone_of(city, districts, kind):
    """(kind of zone, race, copied from): what the main script sets for the copied neighbourhood, else the usual one for such blocks."""
    town = city in ("sa-countryside", "sa-desert", "upstate-liberty", "cheyenne-frostwater")
    votes, race, codes = Counter(), Counter(), []
    for code, z in load("people.json")["zones"].items():
        if z["city"] == city and z["kind"] and set(z["districts"]) & {d for d in districts if d} and z["kind"] != "gangland" and (town or z["kind"] not in WILD):  # gang land belongs to the story
            votes[z["kind"]] += z["buildings"]
            race[z["race"]] += z["buildings"]
            codes.append((z["kind"], code))
    if votes:
        kind = votes.most_common(1)[0][0]
        return kind, race.most_common(1)[0][0], sorted(c for k, c in codes if k == kind)
    return ("countryside" if town and kind == "homes" else USUAL[kind]), None, []


def rows_of(kind):
    """Zones of the map files: weather (4) or radio (5) as boxes."""
    from pe_region_surfaces import index
    return [(c, r, min(a, u), min(b, v), max(a, u), max(b, v)) for c, r, a, b, u, v in index(ROOT).execute("select code,region,minx,miny,maxx,maxy from zone where type=?", (kind,))]


@lru_cache(None)
def other_zones():
    return {"weather": rows_of(4), "radio": rows_of(5)}


def zones(areas, plots, prefix):
    """One named zone for each area, with the zones that stand there already."""
    from people import KINDS, level_at, zone_at
    known, rings, out = load("people.json")["zones"], defaultdict(list), []
    for p in plots:
        rings[p["area"]].append(p["ring"])
    for n, a in enumerate(areas):
        mine = rings[a["name"]]
        if not mine:
            continue
        pts = [p for r in mine for p in r]
        box = [round(f(p[i] for p in pts)+s*4) for f, s in ((min, -1), (max, 1)) for i in (0, 1)]
        kind, race, like = zone_of(a["city"], a["districts"], a["kind"])
        at = [(sum(p[0] for p in r)/len(r), sum(p[1] for p in r)/len(r)) for r in mine]
        there = Counter(zone_at(*p) for p in at)
        m = mid([p[0] for p in at]), mid([p[1] for p in at])
        now = level_at(*m)
        out.append(dict(area=a["name"], code=f"{prefix}{n:03d}", box=box, kind=kind, number=KINDS.index(kind), race=race, like=like, people_of=PEOPLE_OF.get(a["city"], "CS"), people_now=now,
                        there={k or "none": v for k, v in there.items()}, kinds_there=sorted({known[k]["kind"] for k in there if k in known and known[k]["kind"]}),
                        **{w: next((c for c, _, x, y, u, v in sorted(rows, key=lambda r: (r[4]-r[2])*(r[5]-r[3])) if x <= m[0] <= u and y <= m[1] <= v), None) for w, rows in other_zones().items()}))
    return out


def hits(rows, plots):
    """[(block, its area's zone, whether it lies in a zone of that kind)]: the smallest box around a place counts, as in the game."""
    of, out = {r["area"]: r for r in reversed(rows)}, []
    for p in plots:
        x, y = sum(q[0] for q in p["ring"])/len(p["ring"]), sum(q[1] for q in p["ring"])/len(p["ring"])
        hit = min((r for r in rows if r["box"][0] <= x <= r["box"][2] and r["box"][1] <= y <= r["box"][3]), key=lambda r: (r["box"][2]-r["box"][0])*(r["box"][3]-r["box"][1]), default=None)
        mine = of.get(p["area"])
        out.append((p, mine, bool(hit and mine and (hit["kind"], hit["people_of"]) == (mine["kind"], mine["people_of"]))))
    return out


def fitted(rows, plots):
    """Areas are no boxes, so their zones overlap. Blocks that end up in a neighbour's zone get a small one of their own."""
    n = len(rows)
    for p, mine, right in hits(rows, plots):
        if not right and mine:
            box = [round(f(q[i] for q in p["ring"])+s*2) for f, s in ((min, -1), (max, 1)) for i in (0, 1)]
            rows.append(dict(mine, code=f"{mine['code'][:-3]}{n:03d}", box=box, block=p["id"]))
            n += 1
    return rows


def zone_hits(rows, plots):
    """Share of blocks in a zone of the planned kind."""
    return round(sum(r for *_, r in hits(rows, plots))/max(1, len(plots)), 2)


# ---- open blocks ----------------------------------------------------------
def sort_open(rows, areas, plots, city_of_place, need, dice):
    """Give every open block one of the measured kinds: car parks by the shops, squares downtown, parks by the homes, the rest as the copied city leaves its open land."""
    table, by = load("open_blocks.json")["open"], defaultdict(list)
    kind_of = {a["name"]: a["kind"] for a in areas}
    built = defaultdict(list)
    for p in plots:
        built[kind_of[p["area"]]].append((sum(q[0] for q in p["ring"])/len(p["ring"]), sum(q[1] for q in p["ring"])/len(p["ring"])))
    near = lambda o, *kinds: min((dist(o["at"], p) for k in kinds for p in built[k]), default=9e9)
    for o in rows:
        by[o["place"]].append(o)
    for place, mine in by.items():
        city = city_of_place.get(place)
        own = table.get(city, {})
        share = {k: own.get(k, {}).get("blocks", 0) for k in table["all"]}
        if sum(share.values()) < 12:
            share = {k: v["blocks"] for k, v in table["all"].items()}
        total, free = sum(share.values()), []
        for o in mine:
            o["kind"] = None
            if o.get("why") or o["area"] > 26000 or near(o, *built) > 260:
                o["kind"] = OPEN_LAND
            else:
                free.append(o)
        def give(kind, count, fits, order):
            for o in sorted((o for o in free if o["kind"] is None and fits(o)), key=order)[:count]:
                o["kind"] = kind
        want = lambda k: round(share.get(k, 0)/total*len(free))
        flat = lambda o: (o.get("range") or 0) < 4
        give("car park", max(need.get(place, 0), want("car park")), lambda o: 1500 < o["area"] < 12000 and flat(o), lambda o: near(o, "shops", "downtown", "industrial")-(120 if o["ground"] == "paved" else 0))
        give("square", want("square"), lambda o: 600 < o["area"] < 12000 and flat(o), lambda o: near(o, "downtown", "shops"))
        give("park", want("park"), lambda o: o["ground"] == "green" and o["area"] > 1500, lambda o: near(o, "homes", "apartments"))
        give("green land with trees", want("green land with trees"), lambda o: o["ground"] == "green", lambda o: dice.random())
        for o in free:
            o["kind"] = o["kind"] or ("paved yard" if o["ground"] == "paved" else OPEN_LAND)
        for o in mine:
            r = own.get(o["kind"]) or table["all"][o["kind"]]
            every = table["all"][o["kind"]]["per_hectare"]
            o["rates"] = {k: dice.choice(v) for k, v in every.items() if any(v)}  # one of the quarter points: half of the parks have no bench
            o["textures"], o["plants"] = r["textures"][:3], [p for p in r["plants"] if "hydrant" not in p][:3]
            o["cars"] = round(o["rates"].get("cars", 0)*o["area"]/1e4)


# ---- special places -------------------------------------------------------
def sites(routes, blocks, open_blocks, city_of_place, spec, styles_of):
    """Whole original places to copy: one for each airport, and those that config/region_plans.json asks for."""
    every, out = load("special.json"), []
    runs = [r for r in routes if r["kind"] == "runway"]
    groups = []
    for r in runs:
        m = r["points"][len(r["points"])//2]
        g = next((g for g in groups if dist(g[0], m) < 900), None)
        groups.append([m, [r]]) if g is None else g[1].append(r)
    town = len([b for v in blocks.values() for b in v if b["city"]]) < 60 or len(city_of_place) > 9
    wanted = [dict(type="airstrip" if town or sum(r["length"] for r in g) < 700 else "airport", at=[round(c) for c in m[:2]], runway=round(max(r["length"] for r in g)), why="drawn runway", city=next(iter(city_of_place.values()), None)) for m, g in groups]
    for s in spec:
        mine = blocks.get(s.get("place"), [])
        middle = [mid([b["at"][i] for b in mine]) for i in (0, 1)] if mine else None
        if s.get("at"):
            at = s["at"]
        elif s.get("area"):  # farms and the like: the middle of the tracks of one stretch of land
            pts = [r["points"][len(r["points"])//2] for r in routes if r["area"] == s["area"] and r["kind"] in ("track", "road")]
            m = mid([p[0] for p in pts]), mid([p[1] for p in pts])
            at = min(pts, key=lambda p: dist(p[:2], m))
        elif s["type"] == "station":  # where a railway passes closest to the middle
            pts = [p for r in routes if r["kind"] == "rail" for p in r["points"]] or [middle]
            at = min(pts, key=lambda p: dist(p[:2], middle))
        elif s["type"] == "stadium":  # the open block that is closest to the size it needs, not too far out
            free = [o for o in open_blocks if o["place"] == s["place"] and (o.get("range") or 0) < 9 and o["area"] > 12000]
            at = min(free, key=lambda o: (abs(o["area"]-60000)/60000+dist(o["at"], middle)/1500), default=dict(at=middle))["at"]
        else:  # the longest water front
            at = max(mine, key=lambda b: b.get("water_side", 0))["at"]
        wanted.append(dict(type=s["type"], at=[round(c) for c in at[:2]], why=s["why"], city=s.get("city") or city_of_place.get(s.get("place")), place=s.get("place")))
    for w in wanted:
        rows = [s for s in every if s["type"] == w["type"]] or [s for s in every if s["type"] == "airport"]
        size, block = w.get("runway", 0), min(open_blocks, key=lambda o: dist(o["at"], w["at"]), default=None)
        ways = [w["city"], *styles_of.get(w.get("place"), ()), *(c for v in styles_of.values() for c in v)]  # the style of the place first, then of its region
        rows.sort(key=lambda s: (ways.index(s["city"]) if s["city"] in ways else 99, abs(2*max(s["half"])-size) if size else 0, -s["parts"]))
        s = rows[0]
        if block and dist(block["at"], w["at"]) < 60 and w["type"] in ("stadium", "harbour", "beach", "marina or pier"):
            block["site"] = w["type"]
        out.append(dict(w, block=block["id"] if block and block.get("site") else None, copy=dict(city=s["city"], at=s["at"], half=s["half"], hectares=s["hectares"], parts=s["parts"], different=s["different"], ground=s["ground"], ways_in=s["ways_in"], parked=s["parked"], buildings=[m for m, _ in s["building_models"]], picture=s.get("picture")),
                        others=[f"{NAMES[o['city']]} ({o['at'][0]}, {o['at'][1]})" for o in rows[1:3]]))
    return out


# ---- parts of buildings ---------------------------------------------------
@lru_cache(None)
def parts():
    return load("building_parts.json")


def parts_of(model):
    """Signs, roof parts and night lights that belong to a building and stand on or right beside it, in the building's own frame."""
    r = parts().get(str(model))
    if not r:
        return []
    x0, y0, x1, y1 = survey("models.json")[str(model)]["box"]
    return [p for p in r["parts"] if x0-4 <= p["at"][0] <= x1+4 and y0-4 <= p["at"][1] <= y1+4 and p["type"] != "fence or wall"]
