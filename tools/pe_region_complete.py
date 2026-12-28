"""Build a planned city into a release: pe_region_complete.py <region> [check | stage | map]

Takes city.json from pe_neighbourhood_plan.py. Yards take the original ground of the copied lots (pe_yard_ground.py) and
replace the ground tiles' own triangles there, so nothing lies on top of anything. Buildings and objects are placements of original models, each
with its original far version. check tests the plan; stage tests it and packages the release for pe_region_install.py.
map saves what is built for the Real-map; run pe_real_map.py afterwards.
"""
from collections import Counter, defaultdict
from math import atan2, cos, floor, hypot, sin
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
import pe_road_cut as cut  # noqa: E402
import pe_tile_release as release  # noqa: E402
from pe_prototype_formats import img  # noqa: E402
from pe_plots import apart, samples  # noqa: E402
from pe_region_surfaces import index  # noqa: E402


def load(root, region):
    city = json.loads((root/"analysis/regions"/region/"city.json").read_text("utf-8"))
    settings = json.loads((root/"config/region_builds.json").read_text("utf-8"))[region]
    folder = root/"analysis/regions"/settings["area"]
    roads = pickle.loads((folder/"roads.pickle").read_bytes())
    plan = pickle.loads((root/"analysis/regions"/roads["area"]["plan"]/"plan.pickle").read_bytes())
    return settings, city, roads, plan


# ---- ground ----
def pieces(roads, plan):
    """(number of the plan triangle, piece as stored, three points) for all ground outside the roads."""
    points = roads["new"]["points"]
    for n, t in enumerate(plan["triangles"]):
        for p in roads["changed"].get(n, [n]):
            corners = p if isinstance(p, tuple) else t
            yield n, p, [points[i] for i in corners]


def yards(root, settings, city, roads, plan):
    """(ground pieces to take out of the tiles, yard faces, land by plot): the original ground of every copied lot."""
    from pe_neighbourhood_plan import cities
    from pe_yard_ground import surfaces
    sources = {name: (lots, ground) for name, (lots, _, ground) in cities({a["city"] for a in settings["areas"]}).items()}
    from pe_neighbourhoods import settings as rule_book
    book = rule_book()
    return surfaces(city, {a["name"]: a for a in settings["areas"]}, sources, list(pieces(roads, plan)), book["plots"], book["fences"])


def yard_models(root, faces, stem, free, size=120.):
    """Near and far models of the yards, one for each square of land, and the texture file they share."""
    from pe_missing_textures import dictionary, textures as natives
    from pe_prototype_formats import dff
    from pe_region_release import collision
    db, chunks, version, gone = index(root), {}, None, []
    for texture, book in sorted({(f["texture"], f["book"]) for f in faces}):
        if texture in chunks:
            continue
        rows = db.execute("select path,byte_offset,stored_bytes from asset where stem=? and member like '%.txd' order by priority desc", (book,)).fetchall()
        for path, start, length in rows:
            with (root/path).open("rb") as f:
                f.seek(start or 0)
                known, v = natives(f.read(length))
            if texture in known:
                chunks[texture], version = known[texture], v
                break
        else:
            gone.append((texture, book))
    if gone:
        raise SystemExit(f"Textures not found: {gone[:5]}")
    groups = defaultdict(list)
    for f in faces:
        groups[floor(sum(p[0] for p in f["p"])/3/size), floor(sum(p[1] for p in f["p"])/3/size)].append(f)
    built = []
    for number, ((i, j), rows) in enumerate(sorted(groups.items())):
        corners = [p for f in rows for p in f["p"]]
        origin = tuple(round((min(p[c] for p in corners)+max(p[c] for p in corners))/2) for c in (0, 1, 2))
        names = sorted({f["texture"] for f in rows})
        near, far = next(free), next(free)
        name, distant = f"{stem}{number:03}", f"lod{stem}{number:03}"
        lookup, vertices, uv, day, night, tris, mats = {}, [], [], [], [], [], []
        for f in rows:
            shift, row = [round(f["uv"][0][c]) for c in (0, 1)], []  # keeps texture numbers small
            for p, t, d, n in zip(f["p"], f["uv"], f["day"], f["night"]):
                key = p, round(t[0]-shift[0], 5), round(t[1]-shift[1], 5), d, n
                if key not in lookup:
                    lookup[key] = len(vertices)
                    vertices.append(tuple(p[c]-origin[c] for c in (0, 1, 2)))
                    uv.append(key[1:3])
                    day.append((*d[:3], 255))
                    night.append((*n[:3], 255))
                row.append(lookup[key])
            tris.append(tuple(row))
            mats.append(names.index(f["texture"]))
        model = lambda label: dff(vertices, tris, uv, tuple(names), label, face_materials=mats, colors=(day, night))
        lookup, solid, hard, surface = {}, [], [], []
        for f in rows:
            row = []
            for p in f["p"]:
                key = tuple(round((p[c]-origin[c])*128)/128 for c in (0, 1, 2))
                if key not in lookup:
                    lookup[key] = len(solid)
                    solid.append(key)
                row.append(lookup[key])
            if len(set(row)) == 3:
                hard.append(tuple(row))
                surface.append(f["hard"])
        built.append(dict(name=name, id=near, lod=distant, lod_id=far, origin=origin, key=(i, j), dictionary=stem+"tx", faces=len(rows),
                          dff=model(name), lod_dff=model(distant), col=collision(solid, hard, surface, name, near)))
    return built, dictionary(list(chunks.values()), version)


def clear_tracks(roads, plan, reach=40.):
    """Copies of the road data and plan with grass instead of bare dirt beside the dirt tracks, so the tracks stand out. Heights stay."""
    from pe_road_net import spaced
    line = [p for e in roads["edges"].values() if e["type"] == "track" for p in spaced([tuple(map(float, q[:2])) for q in e["points"]], 10.)]
    points, bare = roads["new"]["points"], {"track", "scrub"}
    beside = lambda q: any(hypot(q[0]-x, q[1]-y) < reach for x, y in line)
    near = {i for i, q in enumerate(points) if beside(q)}
    new = dict(roads["new"], weights=[{k: v for k, v in w.items() if k not in bare} if i in near else w for i, w in enumerate(roads["new"]["weights"])])
    def dressed(source):
        cover, stacks = list(source["cover"]), list(source["stacks"])
        for n, t in enumerate(plan["triangles"]):
            if near.issuperset(t):
                stacks[n] = tuple(k for k in stacks[n] if k not in bare) or ("grass",)
                cover[n] = "grass" if cover[n] in bare else cover[n]
        return dict(cover=cover, stacks=stacks)
    return dict(roads, new=dict(new, **dressed(new))), dict(plan, **dressed(plan))


def tiles(root, roads, plan, parent, without=frozenset()):
    """The road area's ground tiles, without some pieces. With nothing left out they equal the installed ones."""
    changed = {n: [p for p in rows if (n, p) not in without] for n, rows in roads["changed"].items()}
    for n, p in without:
        if n not in changed:
            changed[n] = []
    new = {k: (list(v) if isinstance(v, list) else v) for k, v in roads["new"].items()}
    return cut.rebuilt(root, roads["area"], dict(plan=plan, new=new, changed=changed), parent)


# ---- placements ----
class Stock:
    """Original models: far versions and whether everything they need exists."""
    def __init__(self, root):
        self.db = index(root)

    def far(self, source, model):
        """(model, name, offset, turn, quat) of the far version, measured from the original pair."""
        row = self.db.execute("select x,y,z,qx,qy,qz,qw,lod_target,flags from placement where "+("id=?" if source else "model_id=? and lod_target is not null limit 1"), (source or model,)).fetchone()
        if not row or not row[7]:
            return None
        far = self.db.execute("select p.model_id,i.name,p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw from placement p join ide i on i.model_id=p.model_id where p.id=?", (row[7],)).fetchone()
        return far and (row[:7], far)

    def missing(self, model):
        found = self.db.execute("select b.dff_id,b.txd_id,b.col_id from ide i join model_binding b on b.ide_id=i.id where i.model_id=?", (model,)).fetchone()
        return ["shape", "textures", "collision"] if not found else [n for n, v in zip(("shape", "textures", "collision"), found) if v is None]


def written(quat):
    """A world rotation as placement files store it, which is the other way round."""
    x, y, z, w = quat
    return -x, -y, -z, w


def times(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz


def placements(root, city):
    """Placement lines, near ones first, and how many near ones have no far version."""
    from pe_world_formats import instance_rotation
    stock, near, distant, lone = Stock(root), [], [], Counter()
    for r in city["objects"]:
        name = stock.db.execute("select name from ide where model_id=?", (r["model"],)).fetchone()[0]
        far = stock.far(r["source"], r["model"]) if r["type"] != "street object" else None
        link = -1
        if far:
            own, (model, title, *spot) = far
            before, there = instance_rotation(own[3:7], 0), instance_rotation(spot[3:7], 0)
            turn = times(r["quat"], (-before[0], -before[1], -before[2], before[3]))
            a = 2*atan2(turn[2], turn[3])
            dx, dy = spot[0]-own[0], spot[1]-own[1]
            if hypot(dx, dy) < 60:
                at = r["at"][0]+dx*cos(a)-dy*sin(a), r["at"][1]+dx*sin(a)+dy*cos(a), r["at"][2]+spot[2]-own[2]
                link = len(distant)
                distant.append((model, title, at, times(turn, there)))
        if link < 0:
            lone[r["type"]] += 1
        near.append((r["model"], name, r["at"], r["quat"], link))
    def line(model, name, at, quat, lod):
        q = written(quat)
        return f"{model}, {name}, 0, {at[0]:.6f}, {at[1]:.6f}, {at[2]:.6f}, {q[0]:.9f}, {q[1]:.9f}, {q[2]:.9f}, {q[3]:.9f}, {lod}"
    return [line(*n[:4], len(near)+n[4] if n[4] >= 0 else -1) for n in near], [line(*d, -1) for d in distant], lone


# ---- checks ----
def belongs(root, settings, city, roads, street, ready):
    """Whether everything stands where it makes sense: one neighbourhood for each area, fronts on streets, groups whole, own ground."""
    from pe_neighbourhood_plan import cities
    from pe_yard_ground import flat
    rules, rows = {a["name"]: a for a in settings["areas"]}, []
    source = cities({a["city"] for a in settings["areas"]})
    known = lambda r: source[r["city"]][0][r["source"]]
    strange = [(r["area"], known(r)["main"]["name"], known(r)["main"]["district"]) for r in city["lots"]
               if known(r)["main"]["district"] not in rules[r["area"]]["districts"] and known(r)["main"]["model"] not in rules[r["area"]].get("must", ())]
    rows.append(("every area copies one neighbourhood", not strange, f"{len(city['lots'])} lots in {len(rules)} areas {strange[:4]}"))
    lots = {(r["plot"], r["source"]) for r in city["lots"]}
    alone = [r["name"] for r in city["objects"] if r["source"] is not None and (r["plot"], r["block"]) not in lots]
    alone += [known(r)["main"]["name"] for r in city["lots"] if known(r)["main"]["use"] == "garage or fuel" and "small" in known(r)["main"]["type"]]
    whole = [known(r)["main"]["name"] for r in city["lots"] if not any(o["source"] == r["source"] and o["plot"] == r["plot"] and o["quad"] for o in city["objects"])]
    rows.append(("nothing stands without its group", not alone and not whole, f"{alone[:4]} {whole[:4]}"))
    quads, back = [o for o in city["objects"] if o["quad"]], []
    for r in city["lots"]:
        x, y, c, s = *r["front"], cos(r["out"]), sin(r["out"])
        meets = any(street(x+c*d, y+s*d) for d in (1, 2, 3, 4))
        house = next((o["quad"] for o in quads if o["source"] == r["source"] and o["plot"] == r["plot"] and hypot(sum(p[0] for p in o["quad"])/4-x, sum(p[1] for p in o["quad"])/4-y) < 80), None)
        if not meets or house and max((p[0]-x)*c+(p[1]-y)*s for p in house) > 1.5:
            back.append((known(r)["main"]["name"], [round(x), round(y)]))
    rows.append(("every front faces its street at the original distance", not back, f"{len(back)} {back[:5]}"))
    out, faces, land = ready
    from pe_building_sound import askew
    lines = [(a[:2], b[:2]) for e in roads["edges"].values() for a, b in zip(e["points"], e["points"][1:])]
    def off(x, y, way):
        def far(line):
            (ax, ay), (bx, by) = line
            t = max(0, min(1, ((x-ax)*(bx-ax)+(y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2 or 1)))
            return hypot(ax+t*(bx-ax)-x, ay+t*(by-ay)-y)
        a, b = min(lines, key=far)
        return askew(way, atan2(b[1]-a[1], b[0]-a[0]))
    slanted = [(known(r)["main"]["name"], [round(v) for v in r["front"]]) for r in city["lots"] if off(*r["front"], r["out"]) > .2]
    rows.append(("every front runs along its street", not slanted, f"{len(slanted)} {slanted[:5]}"))
    from pe_neighbourhood_plan import UNLIKE
    odd = [(known(r)["main"]["name"], [round(v) for v in r["front"]], r["unlike"] and round(r["unlike"], 1)) for r in city["lots"] if r["unlike"] is None or r["unlike"] > UNLIKE]
    rows.append(("every lot lies on ground shaped like its original ground", not odd, f"{len(odd)} {odd[:5]}"))
    size = Counter()
    for f in faces:
        size[f["plot"]] += 0 if f["upright"] else flat([p[:2] for p in f["p"]])
    off = {k: (round(size[k], 1), round(v, 1)) for k, v in land.items() if abs(size[k]-v) > .002*v+1}
    rows.append(("yards fill their land exactly once", not off, f"{len(out)} ground pieces, {len(faces)} faces {off}"))
    rows += plots(root, settings, city, street, faces)
    need = {m for a in settings["areas"] for m in a.get("must", ())}
    rows.append(("the place has the buildings it needs", need <= {o["model"] for o in quads}, f"{len(need)} wanted"))
    return rows


def plots(root, settings, city, street, faces):
    """Whether every house has ground, bounds and fence of its own, planned for this place."""
    from pe_house_plots import Plot
    from pe_neighbourhoods import settings as rule_book
    from pe_yard_ground import OPEN, WALL
    book, mine = rule_book(), [Plot(r) for r in city["lots"]]
    small = [r["source"] for r in city["lots"] if r["rect"][0] > r["house"][0]+.05 or r["rect"][1] < r["house"][1]-.05 or r["rect"][2] > r["house"][2]+.05 or r["rect"][3] < r["house"][3]-.05]
    crossing = [(a.lot["source"], b.lot["source"]) for i, a in enumerate(mine) for b in mine[:i] if a.lot["plot"] == b.lot["plot"] and not apart(a.corners(), b.corners())]
    rows = [("every house has a plot of its own", not small and not crossing, f"{len(mine)} plots {small[:4]} {crossing[:4]}")]
    allowed = {OPEN, WALL, *(f["texture"] for f in book["fences"].values()), *(a["yard"] for a in settings["areas"] if "yard" in a)}
    for style in book["plots"].values():
        allowed |= {*style["lawn"], style["path"], style["drive"], style["apron"]}
    roads = {t for c in book["cities"].values() for t in c["road"]}
    strange = {f["texture"] for f in faces}-allowed | allowed & roads
    rows.append(("the ground uses only surfaces chosen for plots, never road", not strange, f"{len({f['texture'] for f in faces})} surfaces {sorted(strange)[:5]}"))
    wrong, pieces_, cut_off = [], 0, []
    for p in mine:
        for f in p.lot["fence"]:
            pieces_ += 1
            (a, b), at = f["ends"], None
            at = p.world((a[0]+b[0])/2, (a[1]+b[1])/2)
            if any(q.holds(*at, r, .1) for q in mine if q.lot["plot"] == p.lot["plot"] for r in q.lot["boxes"]) or (s := street(*at)) and s[1] != "pave" or any(p.holds(*at, r, -.05) for r in (p.lot["path"], p.lot["drive"]) if r):
                wrong.append([round(v) for v in at])
        for name in ("path", "drive"):
            r = p.lot[name]
            if r and not any(street(*p.world((r[0]+r[1])/2, r[2]-d)) for d in (.3, 1, 2, 3)):
                cut_off.append((name, [round(v) for v in p.lot["front"]]))
    rows.append(("fences stay clear of houses, streets, paths and drives", not wrong, f"{pieces_} pieces on {sum(bool(p.lot['fence']) for p in mine)} plots {wrong[:5]}"))
    from pe_house_plots import loose_runs
    stubs = [[round(v) for v in r["front"]] for r in city["lots"] if loose_runs(r["fence"])]
    rows.append(("every fence is a whole line, no loose pieces", not stubs, f"{len(stubs)} {stubs[:5]}"))
    rows.append(("every path and drive reaches the pavement", not cut_off, f"{sum(bool(p.lot['path']) for p in mine)} paths, {sum(bool(p.lot['drive']) for p in mine)} drives {cut_off[:5]}"))
    return rows


def terraced(city, land):
    """The finished ground: our terrain with the shaped plots of the houses."""
    from pe_house_plots import Plot
    plots = []
    for r in city["lots"]:
        p = Plot(r)
        ring = p.corners()
        plots.append((min(q[0] for q in ring), min(q[1] for q in ring), max(q[0] for q in ring), max(q[1] for q in ring), p))
    def ground(x, y):
        hit = land(x, y)
        if hit:
            for x0, y0, x1, y1, p in plots:
                if x0 <= x <= x1 and y0 <= y <= y1 and p.holds(x, y):
                    return p.height(x, y, hit[0]), "plot"
        return hit
    return ground


def sound_buildings(city, ground, street):
    """Buildings one can look through, or with walls that end above the ground."""
    import pe_building_sound as sound
    from pe_neighbourhood_plan import SOLID, HANGING, OPEN
    height, bad = lambda x, y: (ground(x, y) or street(x, y) or (None,))[0], []
    for r in (o for o in city["objects"] if o["quad"]):
        parts = [o for o in city["objects"] if o["part_of"] == r["source"] and o["plot"] == r["plot"] and o["type"] in SOLID and hypot(o["at"][0]-r["at"][0], o["at"][1]-r["at"][1]) < 80]
        through, hang = sound.looks([t for o in (r, *parts) for t in sound.moved(o["model"], o["at"], o["quat"])], r["quad"], height)
        if through > OPEN+.05 or hang > .5:
            bad.append((r["name"], [round(v) for v in r["at"][:2]], round(through, 2), round(hang, 2)))
    return bad


def check(root, region, data=None, keep=None):
    settings, city, roads, plan = data or load(root, region)
    from pe_paths import Surface
    street, stock, rows = Surface(roads["faces"]), Stock(root), []
    models = json.loads((root/"data/city-survey/models.json").read_text("utf-8"))
    land = Surface([dict(p=[q[:3] for q in tri], lift=(0, 0, 0), look="ground") for _, _, tri in pieces(roads, plan)])
    ground = terraced(city, land)
    houses = [r for r in city["objects"] if r["quad"]]
    on = [r["name"] for r in houses if any((hit := street(*p)) and hit[1] != "pave" for p in samples(r["quad"], 2.))]
    rows.append(("no building stands on a street", not on, f"{len(houses)} buildings {on[:5]}"))
    hit = [(a["name"], b["name"]) for i, a in enumerate(houses) for b in houses[:i] if hypot(a["quad"][0][0]-b["quad"][0][0], a["quad"][0][1]-b["quad"][0][1]) < 160 and (a["block"] is None or a["block"] != b["block"]) and not apart(a["quad"], b["quad"])]
    rows.append(("no two buildings overlap", not hit, f"{hit[:5]}"))
    from pe_neighbourhood_plan import cities
    towns = cities({a["city"] for a in settings["areas"]})
    def cellar(r):
        home = next((p for _, p, _ in towns.values() if r["source"] in p), None)
        return home[r["source"]]["level"]-home[r["source"]]["pos"][2]-models[str(r["model"])]["low"][2] if home else 0
    air, deep, wet = [], [], []
    for r in houses:
        under = [h[0] for h in (ground(*p) for p in samples(r["quad"], 3.)) if h]
        base = r["at"][2]+models[str(r["model"])]["low"][2]
        if not under or base-min(under) > .6:
            air.append((r["name"], round(base-min(under or [0]), 2), r["at"][:2]))
        if under and max(under)-base > 6 and max(under)-base > cellar(r)+1.5:  # some have deep foundations in the original too
            deep.append((r["name"], round(max(under)-base, 2)))
        if under and min(under) < 1:
            wet.append(r["name"])
    rows.append(("no building floats", not air, f"{air[:6]}"))
    rows.append(("no building sinks or stands in water", not deep and not wet, f"{deep[:4]} {wet[:4]}"))
    loose = [(r["name"], r["at"]) for r in city["objects"] if not r["quad"] and not r["part_of"] and not (ground(*r["at"][:2]) or street(*r["at"][:2]))]
    rows.append(("every object stands on built ground", not loose, f"{loose[:4]}"))
    blocked = [(r["name"], [round(v) for v in r["at"]]) for r in city["objects"] if not r["quad"] and not r["part_of"] and (s := street(*r["at"][:2])) and s[1] != "pave"]
    rows.append(("no object stands on a roadway", not blocked, f"{blocked[:4]}"))
    hang = [(r["name"], [round(v) for v in r["at"][:2]]) for r in city["objects"] if not r["quad"] and not r["part_of"] and (h := ground(*r["at"][:2]) or street(*r["at"][:2]))
            and (r["at"][2]+(m := models[str(r["model"])])["low"][2]-h[0] > 1.5 or max(m["high"][0]-m["low"][0], m["high"][1]-m["low"][1]) > 45)]
    rows.append(("no object hangs in the air or spans a whole street", not hang, f"{hang[:5]}"))
    from pe_house_plots import Plot, steep
    level = lambda x, y: (land(x, y) or street(x, y) or (None,))[0]
    cliff = [([round(v) for v in r["front"]], s) for r in city["lots"] if (s := steep(Plot(r), level))]
    rows.append(("plots run gently into the ground around them", not cliff, f"{cliff[:5]}"))
    from pe_layers import clashes
    count, some = clashes(city["lots"], city["objects"], street)
    rows.append(("no later layer stands in an earlier one", not count, f"{dict(count)} {some[:4]}"))
    bad = sound_buildings(city, ground, street)
    rows.append(("every building is closed on all sides and reaches the ground", not bad, f"{len(bad)} {bad[:6]}"))
    gone = {(r["name"], *m) for r in city["objects"] if (m := stock.missing(r["model"]))}
    rows.append(("every model has shape, textures and collision", all(set(g[1:]) == {"collision"} for g in gone) and not any(g[0] in {h["name"] for h in houses} for g in gone), f"{sorted(gone)[:6]}"))
    ready = yards(root, settings, city, roads, plan)
    rows += belongs(root, settings, city, roads, street, ready)
    if keep is not None:
        keep.extend(ready)
    return rows


def stage(root, region):
    data = settings, city, roads, plan = load(root, region)
    ready = []
    results = check(root, region, data, ready)
    for title, passed, detail in results:
        print("PASS" if passed else "FAIL", "|", title, "|", detail)
    if not all(r[1] for r in results):
        raise SystemExit("Not staged")
    loaded = pointer, parent = release.parent_of(root)
    installed = {n: raw for p, raw in parent.payloads.items() if p.endswith(".img") and p in parent.manifest["coverage"]["regions"]["files"] for n, raw in release.members(raw).items()}
    same = tiles(root, roads, plan, parent)
    different = [n for n, m in same.items() if installed[n+".dff"].rstrip(b"\0") != m["dff"].rstrip(b"\0")]
    if different:
        raise SystemExit(f"The rebuilt ground is not the installed ground: {different[:5]}")
    out, faces, _ = ready
    models = tiles(root, *clear_tracks(roads, plan), parent, out)
    models = {n: m for n, m in models.items() if n not in same or m["dff"] != same[n]["dff"]}
    built, book = yard_models(root, faces, settings["stem"], cut.free_numbers(root, *settings["model_ids"]))
    extra = cut.resources(root, built, [], "ct"+settings["stem"])
    extra["r.img"] = img([*release.members(extra["r.img"]).items(), (settings["stem"]+"tx.txd", book)])
    near, distant, lone = placements(root, city)
    # The yards come first in the placement file, so links to far versions move on by their number.
    lines = extra["r.ipl"].decode("ascii").split("\r\n")
    own = lines[1:lines.index("end")]
    shift = len(own)
    def moved(line):
        *head, lod = line.split(", ")
        return ", ".join([*head, str(int(lod)+shift if int(lod) >= 0 else -1)])
    extra["r.ipl"] = "\r\n".join(["inst", *own, *map(moved, near), *distant, "end", ""]).encode("ascii")
    kinds = Counter(r["type"] for r in city["objects"])
    record = dict(title=settings["title"], model_ids=[built[0]["id"], built[-1]["lod_id"]], yards=len(built), objects=dict(kinds), far_versions=len(distant))
    package = release.stage(root, region, models, extra, record, loaded)
    print("tiles replaced", len(models), "yard models", len(built), "placed", len(near), "with far version", len(distant), "without", dict(lone), package.name[:12])


def real_map(root, region):
    """Shapes of the built city for pe_real_map.py: pavements, plots, buildings, then the roads and their bridges."""
    from pe_paths import bridge_ends
    settings, city, roads, _ = load(root, region)
    flat = lambda pts: [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in pts]
    look = {a["name"]: a.get("map", "dark green") for a in settings["areas"]}
    lines = [(flat(e["points"]), e["type"]) for e in roads["edges"].values()]
    lines += [(flat([roads["nodes"][a], roads["nodes"][b]]), "bridge") for a, b in bridge_ends(roads)]
    shapes = [dict(kind="paving", line=p, width=20) for p, kind in lines if kind in ("street", "link", "highway")]
    shapes += [dict(kind=look.get(k, "dark green"), area=flat(r)) for r, k in zip(city["plots"], city["kinds"])]
    shapes += [dict(kind="building", area=r["quad"]) for r in city["objects"] if r["quad"]]
    shapes += [dict(kind="brown" if kind == "track" else "road", line=p, width=8 if kind == "track" else 10) for p, kind in lines]
    file = root/"analysis/real_map/shapes"/settings["map_file"]
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(shapes), "utf-8")
    print(len(shapes), "shapes", file.name)


if __name__ == "__main__":
    name, act = sys.argv[1], (sys.argv[2:] or ["check"])[0]
    if act == "stage":
        stage(ROOT, name)
    elif act == "map":
        real_map(ROOT, name)
    else:
        rows = check(ROOT, name)
        for title, passed, detail in rows:
            print("PASS" if passed else "FAIL", "|", title, "|", detail)
        raise SystemExit(not all(r[1] for r in rows))
