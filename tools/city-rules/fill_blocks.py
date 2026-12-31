"""Fill the bare blocks of finished towns: fill_blocks.py <part> prepare | plan | install   (parts: config/fill_parts.json)

A town that stands is never planned again. The blocks still bare are taken as they lie in the game now, with the streets beside them,
the ground's height and everything that stands there (the working copy, original and ours), and handed to the ordinary house planner as
blocks "on land": it lays yards on top of the ground, so no tile and no road changes, and everything goes in as one release.
prepare writes the settings and what stands there; plan places the houses, checks them and draws them; install packs and installs.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import ceil, floor, hypot
from multiprocessing import Pool
from pathlib import Path
import json
import pickle
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey"), str(ROOT/"tools/city-rules")]
BOOK = ROOT/"config/fill_parts.json"
BESIDE, NEAR = 26., 7.  # streets are read this far round a block; a pavement lies this close to its roadway
FULL, SOLID = .75, .8  # more of a block than this taken: nothing to fill; less than this with ground: a hole
SPOT = 120.  # a town's own block this close to the free place of a service is offered to it
WORK = {}


def ready():
    from connect_ends import Standing
    WORK["standing"], WORK["stems"] = Standing(), tuple(stems())


def turned_up(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def sorted_faces(world, kind, solid):
    """(roadway, pavement, ground) triangles of a piece of the game, and the square metres that something else stands on. kind(texture): the
    surface; solid(place): the piece carries the ground of the town."""
    road, walk, land, things = [], [], [], []
    seen = set()
    for cell in world.cells.values():
        for f in cell:
            key = f[:3]
            if key in seen:
                continue
            seen.add(key)
            if not solid(f[4]):
                things.append(f)
            elif (up := turned_up(*f[:3])) > 0:
                sort = kind(f[3])
                (road if sort == "road" else walk if sort == "walk" else land).append(f[:3])
    return road, walk, land, things


def cells_of(p, room=0.):
    """The square metres a triangle covers, a little generous."""
    x0, x1, y0, y1 = min(q[0] for q in p)-room, max(q[0] for q in p)+room, min(q[1] for q in p)-room, max(q[1] for q in p)+room
    a, b, c = p[0][:2], p[1][:2], p[2][:2]
    whole = turned_up(a, b, c)
    for i in range(floor(x0), floor(x1)+1):
        for j in range(floor(y0), floor(y1)+1):
            q = i+.5, j+.5
            if abs(whole) < 1 or all(v*whole >= -abs(whole)*.75 for v in (turned_up(a, b, q), turned_up(b, c, q), turned_up(c, a, q))):
                yield i, j


def look_at(job):
    """One block as it lies in the game: dict(id, faces, land, busy, share taken, share with ground), or None without any ground."""
    from complete import Installed
    from city import inside
    key, ring = job
    s = WORK["standing"]
    x0, y0, x1, y1 = (f(p[k] for p in ring)+d for f, k, d in ((min, 0, -BESIDE), (min, 1, -BESIDE), (max, 0, BESIDE), (max, 1, BESIDE)))
    near = {repr(q): q for i in range(floor(x0/500)-1, floor(x1/500)+2) for j in range(floor(y0/500)-1, floor(y1/500)+2) for q in s.extras.get((i, j), ())}
    world = Installed((x0, y0, x1, y1), list(near.values()), plants=0)
    from pe_original_blocks import GROUND
    from pe_old_roadside import kind_of
    from pe_map_game import is_ground
    def solid(place):
        name, kind = str(world.names[place][0]).lower(), world.names[place][1]
        if kind != "installed":
            return kind_of(name, kind) in GROUND
        own = kind_of(name, "?")
        return own in GROUND if own != "?" else is_ground(name) or name.startswith(WORK["stems"])
    road, walk, land, things = sorted_faces(world, s.kind, lru_cache(None)(solid))
    if not road and not land and not walk:
        return None
    beside = set()
    for f in road:
        for i, j in cells_of(f, 1.):
            beside.add((i//3, j//3))
    reach = ceil(NEAR/3)
    close = {(i+a, j+b) for i, j in beside for a in range(-reach, reach+1) for b in range(-reach, reach+1)}
    faces, ground = [(f, "road") for f in road], list(land)
    for f in walk:
        x, y = sum(p[0] for p in f)/3, sum(p[1] for p in f)/3
        faces.append((f, "pave")) if (floor(x)//3, floor(y)//3) in close else ground.append(f)
    floor_ = defaultdict(lambda: -99.)
    for f in ground:
        z = max(p[2] for p in f)
        for q in cells_of(f):
            floor_[q] = max(floor_[q], z)
    taken = set()
    for f in things:
        low, high = min(p[2] for p in f[:3]), max(p[2] for p in f[:3])
        for q in cells_of(f[:3], .5):
            if high > floor_[q]+.3 and low < floor_[q]+12:  # hangs high above, or lies in the ground: not in the way
                taken.add(q)
    flat = [p[:2] for p in ring]
    spots = [(i, j) for i in range(floor(x0), floor(x1)+1) for j in range(floor(y0), floor(y1)+1) if inside(i+.5, j+.5, flat)]
    streets = {q for f, _ in faces for q in cells_of(f)}
    have = sum(q in floor_ or q in streets for q in spots)/max(1, len(spots))
    free = sum(q in floor_ and q not in taken and q not in streets for q in spots)
    trim = lambda f: tuple(tuple(round(v, 2) for v in p) for p in f)
    return dict(id=key, faces=[(trim(f), look) for f, look in faces], land=[trim(f) for f in ground], busy=taken, free=free, have=round(have, 2), size=len(spots))


def stems():
    """Beginnings of the names of our own roads and yards: they are ground, not things that stand on it."""
    from pe_settings import settings
    out = set()
    for a in (*settings(ROOT, "road_areas").values(), *settings(ROOT, "highways").values()):
        if isinstance(a, dict) and a.get("stem"):
            out.add(a["stem"].lower())
    for b in settings(ROOT, "region_builds").values():
        if isinstance(b, dict) and b.get("stem"):
            out |= {b["stem"].lower(), "ct"+b["stem"].lower()}
    return sorted(out)


def styles():
    """[(x, y, area of a town's settings)] of every house of ours that stands: a bare block is built like its neighbours."""
    from pe_settings import settings
    out = []
    for name, build in settings(ROOT, "region_builds").items():
        file = ROOT/f"analysis/regions/{name}/city.json"
        if not isinstance(build, dict) or not file.exists() or name[:2] in ("14", "15", "16", "17", "18"):
            continue
        rules = {a["name"]: a for a in build["areas"]}
        out += [(*r["front"][:2], rules[r["area"]]) for r in json.loads(file.read_text("utf-8"))["lots"] if r["area"] in rules and rules[r["area"]].get("plot_style") and not rules[r["area"]].get("roadside")]
    return out


def style_at(x, y, houses, own=None):
    """The area that most of the nearest houses belong to."""
    near = sorted((hypot(a-x, b-y), n) for n, (a, b, r) in enumerate(houses) if not own or r["city"] == own)[:9]
    votes = Counter()
    for d, n in near:
        votes[houses[n][2]["name"]] += 1/(d+30)
    best = votes.most_common(1)[0][0]
    return next(houses[n][2] for _, n in near if houses[n][2]["name"] == best), near[0][0]


def rings_of(part):
    """[(id, outline, place)] of the blocks a part fills: those that stand bare or thin, and those a missing service may use."""
    from pe_latest_map import THIN
    from pe_map_regions import choice, region_at
    from pe_original_blocks import even
    from city import inside
    from pe_plots import area
    gone = {int(k) for k, v in choice().items() if v == "remove"}
    shapes = {b["id"]: b["shape"] for b in json.loads((ROOT/"data/city-survey/blocks.json").read_text("utf-8"))}
    own = []
    for file in sorted((ROOT/"analysis/regions").glob("*/city.json")):
        if file.parent.name[:2] not in ("14", "15", "16", "17", "18"):
            own += [r for r in json.loads(file.read_text("utf-8"))["plots"]]
    boxes = [(min(p[0] for p in r), min(p[1] for p in r), max(p[0] for p in r), max(p[1] for p in r)) for r in own]
    def drawn(x, y, other):
        """Our own outline of the block a place lies in, else the map's."""
        hits = [r for r, (a, b, c, d) in zip(own, boxes) if a <= x <= c and b <= y <= d and inside(x, y, [p[:2] for p in r])]
        return min(hits, key=lambda r: abs(area([tuple(p[:2]) for p in r]))) if hits else other
    out = []
    for b in json.loads((ROOT/"data/region-plans/gaps.json").read_text("utf-8"))["blocks"]:
        r = region_at(*b["at"])
        bare = not b["buildings"] and not (b["ours"] and b["ours"][0]) or 0 < b["buildings"] < 3 and b["area"] > THIN
        if bare and b["place"] in part["places"] and r not in gone and b["id"] in shapes and b["id"] not in part["leave"] and "on purpose" not in b["plan"]:
            out.append((b["id"], drawn(*b["at"], shapes[b["id"]]), b["place"]))
    for n, e in enumerate(services(part)):
        near = sorted((max(a-e["at"][0], e["at"][0]-c, b-e["at"][1], e["at"][1]-d, 0), k) for k, (a, b, c, d) in enumerate(boxes))[:3]
        out += [(f"S{k}", own[k], "service") for far, k in near if far < SPOT]
    seen, rows = set(), []
    for key, ring, place in out:
        ring = [tuple(map(float, p[:2])) for p in ring]
        mark = tuple(sorted((round(x), round(y)) for x, y in ring[:40]))
        if mark not in seen:
            seen.add(mark)
            rows.append((key, [tuple(p) for p in even(ring)], place))
    return rows


def services(part):
    from pe_settings import settings
    book = settings(ROOT, "region_builds")
    return [e for n in part.get("services_of", ()) for e in book[n+"-city"]["essential"] if e["service"] != "railway station" and e.get("at")]


def street_lines(rings):
    """The middle lines of the traffic beside the blocks, as the game has them now."""
    import common
    common.PATHS = ROOT/"analysis/phase6_working_game/S&S/Cdimages/default/paths.img"
    nodes, links = common._network()
    near = {(floor(x/60)+i, floor(y/60)+j) for r in rings for x, y in r for i in (-1, 0, 1) for j in (-1, 0, 1)}
    on = {n for n, v in nodes.items() if v[0] == "car" and v[3] > -50 and (floor(v[1]/60), floor(v[2]/60)) in near}
    return [[tuple(nodes[a][1:3]), tuple(nodes[b][1:3])] for a in on for b, *_ in links[a] if b in nodes and nodes[b][0] == "car" and nodes[b][3] > -50 and (b not in on or str(a) < str(b))]


def prepare(name):
    part = json.loads(BOOK.read_text("utf-8"))[name]
    rows = rings_of(part)
    jobs = sorted(((k, r) for k, r, _ in rows), key=lambda j: (floor(j[1][0][0]/500), floor(j[1][0][1]/500)))
    with Pool(4, ready) as pool:
        found = {k: v for (k, _), v in zip(jobs, pool.imap(look_at, jobs, 2))}
    houses, blocks, left = styles(), [], {}
    for key, ring, place in rows:
        v = found[key]
        why = "no ground" if not v or v["have"] < SOLID else "full" if v["free"] < (1-FULL)*v["size"] or v["free"] < 350 else None
        if why:
            left[key] = why
            continue
        x, y = sum(p[0] for p in ring)/len(ring), sum(p[1] for p in ring)/len(ring)
        blocks.append((key, ring, v, *style_at(x, y, houses, part.get("own"))))
    areas, faces, land, busy = {}, {}, set(), set()
    for n, (key, ring, v, style, far) in enumerate(blocks):
        a = areas.setdefault(style["name"], {**{k: q for k, q in style.items() if k not in ("name", "plots", "blocks", "planned_districts")}, "name": "fill: "+style["name"], "plots": [], "blocks": []})
        a["plots"].append(n)
        a["blocks"].append(key)
        faces.update({f: look for f, look in v["faces"]})
        land.update(v["land"])
        busy |= v["busy"]
    clear = json.loads((ROOT/"config/region_settings/13-missing-roads.json").read_text("utf-8"))["road_areas"]
    networks = [f"{n}-highways" for n in ("12-connections", "13-missing-roads")]
    build = dict(title=part["title"], area=name, clear=[*near_networks(blocks), *networks], place=part["title"], seed=part["seed"], street_things=True, lowest=2.2, map_file=f"{name}.json", smallest=420, apart=130, stem=part["stem"], model_ids=part["model_ids"], original_things=False, lot_rise=3.,
                 essential=services(part), areas=list(areas.values()), open=[dict(ring=[[round(c, 2) for c in p] for p in r], by="land") for _, r, *_ in blocks], **(dict(own_parts=True) if part.get("own") else {}))
    empty = dict(title=part["title"]+": streets", plan=[], box=[0, 0, 1, 1], add={}, leads={}, stem=part["stem"][:6]+"rd", model_ids=[120899-2*list(json.loads(BOOK.read_text("utf-8"))).index(name), 120900-2*list(json.loads(BOOK.read_text("utf-8"))).index(name)], looks=next(iter(clear.values()))["looks"], light=next(iter(clear.values()))["light"], meets=True)
    (ROOT/f"config/region_settings/{name}.json").write_text(json.dumps(dict(road_areas={name: empty}, highways={}, region_builds={name+"-city": build}, paths=dict(areas=[])), indent=1)+"\n", "utf-8", newline="\n")
    folder = ROOT/f"analysis/regions/{name}"
    folder.mkdir(parents=True, exist_ok=True)
    rows = lambda items: [dict(p=[list(q) for q in p], lift=(0, 0, 0), look=look) for p, look in items]
    (folder/"original.pickle").write_bytes(pickle.dumps(dict(faces=rows(faces.items()), lines=street_lines([r for _, r, *_ in blocks]), busy=busy, land=rows((p, "ground") for p in land)), 4))
    (folder/"roads.pickle").write_bytes(pickle.dumps(dict(area=empty, new=dict(points=[], weights=[]), changed={}, faces=[], moved=[], rim=[], bridges=[], edges={}, nodes=[]), 4))
    (folder/"left.json").write_text(json.dumps(left, indent=0), "utf-8")
    print(len(blocks), "blocks to fill,", round(sum(v["free"] for _, _, v, *_ in blocks)/1e4, 1), "ha free;", dict(Counter(left.values())), "left;", len(build["essential"]), "services;", {a["name"][6:]: len(a["plots"]) for a in areas.values()})
    print("farthest from a house of ours:", sorted((round(far), key) for key, _, _, _, far in blocks)[-5:])


def near_networks(blocks):
    """The road areas and highways of ours that run near the blocks: nothing is placed close to their junctions and bridges."""
    from pe_settings import settings
    x0, y0, x1, y1 = (f(p[k] for _, r, *_ in blocks for p in r)+d for f, k, d in ((min, 0, -100), (min, 1, -100), (max, 0, 100), (max, 1, 100)))
    out = []
    for sort, file, lines in (("road_areas", "roads.pickle", "edges"), ("highways", "highway.pickle", "lines")):
        for n in settings(ROOT, sort):
            path = ROOT/f"analysis/regions/{n}/{file}"
            if path.exists() and n[:2] not in ("12", "13", "14", "15", "16", "17", "18"):
                rows = pickle.loads(path.read_bytes())[lines].values()
                if any(x0 < p[0] < x1 and y0 < p[1] < y1 for v in rows for p in v["points"]):
                    out.append(n)
    return out


def step(*args):
    print("--", *args[:3], flush=True)
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT).returncode == 0


def plan(name):
    city = name+"-city"
    return step("tools/pe_neighbourhood_plan.py", city) and step("tools/pe_region_complete.py", city, "check")


def install(name):
    """The original engine limits, pack, install, our limits again."""
    if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    city, tool = name+"-city", "tools/pe_engine_limits.py"
    step(tool, "restore")
    try:
        good = step("tools/pe_region_complete.py", city, "stage") and step("tools/pe_region_install.py", "install", city)
    finally:
        limits = step(tool, "install")
    return good and limits and step("tools/pe_region_complete.py", city, "map")


if __name__ == "__main__":
    raise SystemExit(0 if dict(prepare=prepare, plan=plan, install=install)[sys.argv[2]](sys.argv[1]) in (None, True) else 1)
