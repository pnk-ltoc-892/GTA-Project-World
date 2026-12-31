"""Buildings, objects and special places for the map viewer: what stands in the game and what the plans still lack.

  original       placed by the game's own designers (data/city-survey/<place>/places.json); nothing of it was ever taken away
  built by us    in the releases that are installed now (pe_map_game.installed)
  missing        in the plan of a region that is not built yet (data/region-plans), and what a built region still lacks:
                 services, parks, car parks, squares and whole places such as a stadium

pe_map_things.py            bring the viewer's data up to date (pe_map_build.py does it on every refresh; reads only, a few seconds)
Writes data/road-network/viewer/things.json.gz and things/<i>_<j>.json.gz (small objects by place).
"""
from collections import Counter, defaultdict
from math import floor
from pathlib import Path
import gzip
import json
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey"), str(ROOT/"tools/city-rules"), str(ROOT/"tools/road-survey")]
import pe_map_game as game  # noqa: E402
import pe_world_formats as fmt  # noqa: E402

STORE, PLANS, SURVEY = game.STORE, ROOT/"data/region-plans", ROOT/"data/city-survey"
ORIGINAL, OURS, MISSING = 0, 1, 2
STATES = ["Original", "Built by us", "Missing (planned)"]
CELL = 1500
TREE, SIGN = re.compile("sm_fir", re.I), re.compile("bboard|sign(s?\\d*[a-z]?$|_|\\d)", re.I)
BUILDINGS = ["Homes", "Shops, food, fuel", "Public buildings", "Offices, tall buildings", "Industry", "Other buildings"]
OBJECTS = ["Trees and plants", "Street objects", "Fences and signs"]
PLACES = "Places: parks, farms, stations"
CATS = [*BUILDINGS, *OBJECTS, PLACES]
USE = {"house": 0, "apartments": 0, "shop": 1, "garage or fuel": 1, "hotel": 1, "public": 2, "airport": 2, "office": 3, "high-rise": 3, "mid-height building": 3, "industrial": 4}
THING = {"plant": 6, "street object": 7, "fence or wall": 8, "sign": 8}
PLANTS = {"tree", "palm", "fir or pine", "bush or hedge", "bed or planter", "other plant"}
OPEN = {"park", "car park", "square", "green land with trees"}  # of the plan's open blocks; the others stay plain land on purpose


def odd_one(name):
    """Group of a tree or a sign that the survey calls a building, or None."""
    return 6 if TREE.match(name) else 8 if SIGN.search(name) else None


def category(kind, use="", name=""):
    """Number of the group a model belongs to, or None for ground, roads, parts of a building and the like."""
    if kind == "building" and (odd := odd_one(name)):  # the survey takes some trees and signs for buildings
        return odd
    return USE.get(use, 5) if kind in ("building", "building with ground") else THING.get(kind)


GROUND = re.compile(r"chettest|ystone|ground|grnd|grd\d|gnd_|conc\d|swall|wallbit|nw_bit|god_?dam|liisle|bridk?ge|harbor$|^docks|_docks", re.I)


def terrain(name, v):
    """Whether a "building" is really a piece of land, quay or runway: named so, or as wide as a block with hardly any walls."""
    x0, y0, x1, y1 = v["box"]
    return bool(GROUND.search(name)) and (x1-x0)*(y1-y0) > 2500 or (x1-x0)*(y1-y0) > 15000 and v["walls"] < .35*max(v["up"], 1)


class Rows:
    """Everything the page needs, with names and regions as numbers."""
    def __init__(self, area_of):
        self.area_of, self.names, self.areas, self.models = area_of, {}, {}, []
        self.buildings, self.objects, self.places, self.count = [], defaultdict(list), [], defaultdict(lambda: [0, 0, 0])

    def number(self, table, key, model=None):
        if key not in table:
            table[key] = len(table)
            if table is self.names:
                self.models.append(model)
        return table[key]

    def add(self, cat, state, x, y, name, model, ring=None):
        area = self.number(self.areas, self.area_of(x, y) or "Elsewhere")
        self.count[area, cat][state] += 1
        n = self.number(self.names, name, model)
        if cat < len(BUILDINGS):
            self.buildings.append([cat, state, area, n, *(round(v, 1) for p in ring for v in p[:2])])
        else:
            self.objects[floor(x/CELL), floor(y/CELL)].append([cat, state, area, n, round(x, 1), round(y, 1)])

    def place(self, state, x, y, what, text, half=None):
        area = self.number(self.areas, self.area_of(x, y) or "Elsewhere")
        self.count[area, CATS.index(PLACES)][state] += 1
        self.places.append([state, area, round(x), round(y), what, text, [round(v) for v in half or ()]])


def originals(rows, models):
    for path in sorted(SURVEY.glob("*/places.json")):
        for p in json.loads(path.read_text("utf-8")):
            cat = category(p["type"], p["use"], p["name"])
            if cat is not None and cat < len(BUILDINGS) and terrain(p["name"], models[str(p["model"])]):
                continue
            if cat is None or p.get("part_of"):  # what stands on a building comes with it
                continue
            rows.add(cat, ORIGINAL, *p["at"], p["name"], p["model"], p.get("ring"))
    for s in json.loads((ROOT/"data/city-rules/special.json").read_text("utf-8")):
        rows.place(ORIGINAL, *s["at"], s["type"], "", s["half"])


def ours(rows, placed, models):
    """placed: {tile: [(name, position, rotation, ...)]} of the installed releases; an object lies in every tile it may touch."""
    from places import corners
    by_name = {}
    for k, v in models.items():
        by_name.setdefault(v["name"].lower(), (int(k), v))
    for name, pos, turn in sorted({(a[0], a[1], a[2]) for tile in placed.values() for a in tile}):
        model, v = by_name.get(name, (None, None))
        cat = category(v["type"], v.get("use", ""), name) if v else None  # our own models are ground, yards, roads and decks
        if cat is not None:
            rows.add(cat, OURS, pos[0], pos[1], name, model, corners(v, pos, fmt.instance_rotation(turn, 0)) if cat < len(BUILDINGS) else None)


def still_open(plan, city):
    """(services, open blocks) of a built region's plan that its installed city has no counterpart for. A city built before services
    were recorded (2026-12-29) had none; a park or square may stand on another block than planned, so kinds are counted."""
    def left(rows, kind, have):
        have, out = Counter(have), []
        for r in rows:
            if have[r[kind]] > 0:
                have[r[kind]] -= 1
            else:
                out.append(r)
        return out
    return left(plan["essential"], "service", [s["service"] for s in city.get("services", ())]), left(plan["open_blocks"], "kind", [g["kind"] for g in city.get("grounds", {}).values()])


def taken(lots, square=200):
    """Numbers of the planned houses on whose place the original has a building: that block was never empty."""
    from common import World
    groups, out = defaultdict(list), set()
    for n, (x, y, ring) in enumerate(lots):
        groups[floor(x/square), floor(y/square)].append((n, [(x, y), *(((p[0]+x)/2, (p[1]+y)/2) for p in ring)]))
    for (i, j), found in groups.items():
        world = World((i*square-30, j*square-30, (i+1)*square+30, (j+1)*square+30))
        out |= {n for n, spots in found if sum(any(world.names[h[2]][1] in ("building", "other") for h in world.at(*s)) for s in spots) >= 3}
    return out


def designs():
    """{region: city.json} of the regions still to build whose every object is worked out already (build_region.py <region> city)."""
    plans, out = json.loads((ROOT/"config/region_plans.json").read_text("utf-8")), {}
    for r in (*plans["regions"], *plans.get("parts", ())):
        file = ROOT/f"analysis/regions/{r['id']}-city/city.json"
        if r["id"] not in plans.get("built_regions", ()) and r["id"] not in plans.get("later", ()) and file.exists():
            out[r["id"]] = json.loads(file.read_text("utf-8"))
    return out


def designed(rows, city, title, uses):
    """The houses, objects and services of a design, where the builder will put them."""
    from pe_house_plots import Plot
    for l in city["lots"]:
        plot = Plot(l)
        for box in l["boxes"]:
            ring = plot.corners(box)
            rows.add(category("building", uses.get(l["area"], "house")), MISSING, sum(p[0] for p in ring)/4, sum(p[1] for p in ring)/4, l["area"], None, ring)
    for o in city["objects"]:
        if not o["quad"]:
            rows.add(6 if o["type"] == "plant" else 7, MISSING, o["at"][0], o["at"][1], o["name"], None)
    for s in city.get("services", ()):
        rows.place(MISSING, *s["at"], s["service"], f"{s['name']}, {title}")


def lacking(rows, plan, done, roadside=(), city=None, drawn=lambda x, y: False, stands=()):
    """What a region's plan has and the game doesn't. done: the region is built, so only its open wishes are left; city: what stands there.
    drawn: whether a place belongs to a finished design, which counts instead of the plan."""
    from plan_blocks import corners
    title = plan["title"]
    if done:
        services, blocks = still_open(plan, city or {})
        plan = dict(plan, open_blocks=blocks)
        for e in services:
            rows.place(MISSING, *e["at"], e["service"], f"{e['name']}, planned in {title}; comes in the last pass")
    else:
        lots = [(v, corners(v["front"], v["out"], v["house"])) for v in plan["lots"]]
        lots = [(v, r) for v, r in lots if not drawn(r[0][0], r[0][1])]
        full = taken([(sum(p[0] for p in r)/4, sum(p[1] for p in r)/4, r) for _, r in lots]) if lots else ()
        for n, (v, ring) in enumerate(lots):
            if n in full:
                continue
            rows.add(category("building", v["use"]), MISSING, sum(p[0] for p in ring)/4, sum(p[1] for p in ring)/4, v["name"], v["model"], ring)
        for o in plan["objects"]:
            if drawn(o["x"], o["y"]):
                continue
            rows.add(6 if o["kind"] in PLANTS else 8 if o["kind"] in ("road sign", "billboard") else 7, MISSING, o["x"], o["y"], o["name"], None)
        for r in roadside:
            rows.place(MISSING, *r["at"], r["kind"], f"countryside community beside the road, {title}")
    for b in plan["open_blocks"]:
        if b["kind"] in OPEN and not drawn(*b["at"]):
            rows.place(MISSING, *b["at"], b["kind"], f"open block in {b['place']}, {title}")
    for s in plan["sites"]:
        if any(s["type"] in name for name in stands):
            continue
        rows.place(MISSING, *s["at"], s["type"], f"{s.get('why', '')}; {title}".strip("; "), (s.get("copy") or {}).get("half"))


def within(part):
    """(x, y) -> whether a place belongs to a part of a plan: all south of its "edge", or its map regions ("part": "in:21")."""
    if "edge" in part:
        return lambda x, y: y < part["edge"]
    if str(ROOT/"tools/city-rules") not in sys.path:
        sys.path.append(str(ROOT/"tools/city-rules"))
    import split_region
    return split_region.part(part["part"])


def beyond(plan, built):
    """The rest of a plan of which a part is built, which has a plan of its own. built(x, y): whether a place lies in that part."""
    left = lambda p: not built(*p[:2])
    return dict(plan, lots=[v for v in plan["lots"] if left(v["front"])], objects=[o for o in plan["objects"] if left((o["x"], o["y"]))],
                open_blocks=[b for b in plan["open_blocks"] if left(b["at"])], sites=[s for s in plan["sites"] if left(s["at"])])


def collect():
    from city import area_of
    rows = Rows(area_of)
    models = json.loads((SURVEY/"models.json").read_text("utf-8"))
    originals(rows, models)
    ours(rows, game.installed()[0], models)
    import pe_map_regions as regions
    plans = json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))
    built, parts, areas = set(plans.get("built_regions", ())), {r["id"]: r for r in plans.get("parts", ())}, Counter()
    for name, city in designs().items():
        kinds = {a["name"]: next((u for u in a.get("uses", ()) if u != "small building"), "house") for b in json.loads((ROOT/f"config/region_settings/{name}.json").read_text("utf-8")).get("region_builds", {}).values() for a in b["areas"]}
        designed(rows, city, next(r["title"] for r in (*plans["regions"], *plans.get("parts", ())) if r["id"] == name), kinds)
        areas.update(regions.region_at(*l["front"][:2]) for l in city["lots"])
    drawn = lambda x, y: areas[regions.region_at(x, y)] >= 5  # a map region whose town is designed
    for path in sorted(PLANS.glob("*.json.gz")):
        if path.name[:-8] in parts and path.name[:-8] not in built:
            continue  # its things are in the plan of the whole region too
        plan = json.loads(gzip.open(path).read())
        for part in parts.values():
            if part["of"] == plan["id"] and part["id"] in built:
                plan = beyond(plan, within(part))
        saved = ROOT/f"config/region_settings/{plan['id']}.json"
        builds = json.loads(saved.read_text("utf-8")).get("region_builds", {}) if saved.exists() else {}
        stands = ROOT/f"analysis/regions/{plan['id']}-city/city.json"
        lacking(rows, plan, plan["id"] in built, [r for b in builds.values() for r in b.get("open", ()) if r.get("by") == "roadside"],
                json.loads(stands.read_text("utf-8")) if plan["id"] in built and stands.exists() else None, drawn, {s for b in builds.values() for s in b.get("stands", ())})
    return rows


def write(rows, folder=STORE):
    pack = lambda v: gzip.compress(json.dumps(v, separators=(",", ":"), ensure_ascii=False).encode(), 6, mtime=0)
    cells = folder/"things"
    if cells.exists():
        shutil.rmtree(cells)
    cells.mkdir(parents=True)
    for (i, j), found in rows.objects.items():
        (cells/f"{i}_{j}.json.gz").write_bytes(pack(found))
    (folder/"things.json.gz").write_bytes(pack(dict(cats=CATS, buildings=len(BUILDINGS), states=STATES, cell=CELL, names=list(rows.names), models=rows.models, areas=list(rows.areas),
                                                    rows=rows.buildings, places=rows.places, count=[[a, c, *n] for (a, c), n in sorted(rows.count.items())])))


def sources():
    return [Path(__file__), *game.registered(), *SURVEY.glob("*/places.json"), SURVEY/"models.json", ROOT/"data/city-rules/special.json", *PLANS.glob("*.json.gz"),
            ROOT/"config/region_plans.json", *(ROOT/"config/region_settings").glob("*.json"), *(ROOT/"analysis/regions").glob("*-city/city.json")]


def build(report=print):
    """Writes the data again where something it is made from has changed."""
    paths = [p for p in sources() if p.exists()]
    key, mark = game.signature(paths), STORE/"things.key"
    if (STORE/"things.json.gz").exists() and mark.exists() and mark.read_text() == key:
        return False
    if not any(p.name == "places.json" for p in paths):
        report("no survey of the original places: buildings are not shown")
        return False
    report("collecting buildings and objects")
    rows = collect()
    write(rows)
    mark.write_text(key)
    total = Counter()
    for (_, c), n in rows.count.items():
        for s, v in enumerate(n):
            total["buildings" if c < len(BUILDINGS) else "objects" if c < len(CATS)-1 else "places", STATES[s]] += v
    report("; ".join(f"{a} {b.lower()}: {n}" for (a, b), n in total.items()))
    return True


if __name__ == "__main__":
    build()
