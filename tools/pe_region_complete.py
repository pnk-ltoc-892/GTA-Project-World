"""Build a planned city into a release: pe_region_complete.py <region> [check | stage | map]

Takes city.json from pe_neighbourhood_plan.py. Yards take the original ground of the copied lots (pe_yard_ground.py) and
replace the ground tiles' own triangles there, so nothing lies on top of anything. Buildings and objects are placements of original models, each
with its original far version. check tests the plan; stage tests it and packages the release for pe_region_install.py.
map saves what is built for the Real-map; run pe_real_map.py afterwards.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from functools import lru_cache
from math import atan2, cos, floor, hypot, sin
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
import pe_road_cut as cut  # noqa: E402
import pe_tile_release as release  # noqa: E402
from pe_original import original_file  # noqa: E402
from pe_prototype_formats import img  # noqa: E402
from pe_plots import apart, samples  # noqa: E402
from pe_region_surfaces import index  # noqa: E402
from pe_settings import settings as saved  # noqa: E402


def load(root, region):
    city = json.loads((root/"analysis/regions"/region/"city.json").read_text("utf-8"))
    settings = saved(root, "region_builds")[region]
    folder = root/"analysis/regions"/settings["area"]
    roads = pickle.loads((folder/"roads.pickle").read_bytes())
    plan = cut.joined(cut.ground_parts(root, roads["area"]))
    return settings, city, roads, plan


FLOATS = .6  # a building's foot may stay this far above the lowest ground under it


@lru_cache(None)
def survey():
    return json.loads((ROOT/"data/city-survey/models.json").read_text("utf-8"))


# ---- ground ----
def pieces(roads, plan):
    """(number of the plan triangle, piece as stored, three points) for all ground outside the roads."""
    points = roads["new"]["points"]
    for n, t in enumerate(plan["triangles"]):
        for p in roads["changed"].get(n, [n]):
            corners = p if isinstance(p, tuple) else t
            yield n, p, [points[i] for i in corners]


SPARSE = .12  # a block whose plots cover less than this keeps the terrain between them


def terrain_looks(root, area):
    """(triangle number) -> (texture, dictionary, units for one repeat, day, night), as the terrain itself draws it."""
    from pe_region_release import DAY, NIGHT
    parts = cut.ground_parts(root, area)
    starts, rows = [part["start"] for part in parts], [(part["plan"]["cover"], cut.recipe_of(root, part)) for part in parts]
    def look(number):
        k = bisect_right(starts, number)-1
        covers, recipe = rows[k]
        cover = covers[number-starts[k]]
        m = recipe["materials"][cover]
        tone = lambda key, usual: (*(m["tint"][key == "night"] if "tint" in m else [m.get(key, usual)]*3), 255)
        return m["texture"].lower(), recipe["dictionary"], m["uv"], tone("day", DAY.get(cover, 112)), tone("night", NIGHT.get(cover, 10))
    look.textures = {m["texture"].lower() for _, recipe in rows for m in recipe["materials"].values()}
    return look


def yards(root, settings, city, roads, plan):
    """(ground pieces to take out of the tiles, yard faces, land by plot): the original ground of every copied lot."""
    from pe_neighbourhood_plan import cities, sources as source_cities, towns_of
    from pe_original_blocks import borrowed
    from pe_yard_ground import surfaces
    towns = list(towns_of(settings))
    towns += sorted({a["plot_style"].split("/")[0] for a in settings["areas"] if "/" in a.get("plot_style", "")}-{*towns})  # whose paths and lawns are copied
    whole = source_cities(settings)
    whole |= cities(set(towns)-set(whole))
    sources = {name: (lots, ground) for name, (lots, _, ground) in whole.items()}
    from pe_neighbourhoods import settings as rule_book
    book = rule_book()
    return surfaces(city, {a["name"]: a for a in settings["areas"]}, sources, list(pieces(roads, plan)), book["plots"], book["fences"], settings.get("water"), terrain_looks(root, roads["area"]), settings.get("sparse", SPARSE),
                    [f["p"] for f in borrowed(settings["area"])["land"]] if city.get("finished") or any(r.get("over") for r in city["lots"]) else ())


def joined_thin(groups):
    """A square of land with thin strips only has nothing to stand on, and no model can be made of it: a square beside it takes them."""
    for key in [k for k, rows in groups.items() if all(f.get("part") == "thin" for f in rows)]:
        near = [(abs(a)+abs(b), (key[0]+a, key[1]+b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and any(f.get("part") != "thin" for f in groups.get((key[0]+a, key[1]+b), ()))]
        rows = groups.pop(key)
        if near:
            groups[min(near)[1]] += rows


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
    joined_thin(groups)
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
            if f.get("part") == "thin":  # nothing to run into
                continue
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
    return cut.rebuilt(root, roads["area"], dict(plan=plan, new=new, changed=changed, parts=cut.ground_parts(root, roads["area"])), parent)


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
    from pe_neighbourhood_plan import asked, sources
    from pe_yard_ground import flat
    rules, rows = {a["name"]: a for a in settings["areas"]}, []
    source = sources(settings)
    known = lambda r: source[r["city"]][0][r["source"]]
    strange = [(r["area"], known(r)["main"]["name"], known(r)["main"]["district"]) for r in city["lots"]
               if not any(r["city"] == c["city"] and known(r)["main"]["district"] in c["districts"] for c in (rules[r["area"]], *rules[r["area"]].get("second", ()))) and known(r)["main"]["model"] not in asked(rules[r["area"]])
               and [r["city"], r["source"], r["plot"]] not in [list(s["lot"]) for s in city.get("services", ())]]
    rows.append(("every area copies one neighbourhood", not strange, f"{len(city['lots'])} lots in {len(rules)} areas {strange[:4]}"))
    lots = {(r["plot"], r["source"]) for r in city["lots"]}
    alone = [r["name"] for r in city["objects"] if r["source"] is not None and (r["plot"], r["block"]) not in lots]
    alone += [known(r)["main"]["name"] for r in city["lots"] if known(r)["main"]["use"] == "garage or fuel" and "small" in known(r)["main"]["type"]]
    whole = [known(r)["main"]["name"] for r in city["lots"] if not any(o["source"] == r["source"] and o["plot"] == r["plot"] and o["quad"] for o in city["objects"])]
    rows.append(("nothing stands without its group", not alone and not whole, f"{alone[:4]} {whole[:4]}"))
    quads, back = [o for o in city["objects"] if o["quad"]], []
    for r in city["lots"]:
        x, y, c, s = *r["front"], cos(r["out"]), sin(r["out"])
        meets = any(street(x+c*d, y+s*d) for d in range(1, 5+round(r.get("back") or 0)))
        house = min((hypot(sum(p[0] for p in o["quad"])/4-x, sum(p[1] for p in o["quad"])/4-y), o["quad"]) for o in quads if o["source"] == r["source"] and o["plot"] == r["plot"])[1]  # a copy of it may stand nearby
        if not meets or house and max((p[0]-x)*c+(p[1]-y)*s for p in house) > 1.5:
            back.append((known(r)["main"]["name"], [round(x), round(y)]))
    rows.append(("every front faces its street at the original distance", not back, f"{len(back)} {back[:5]}"))
    out, faces, land = ready
    from pe_building_sound import askew
    from pe_original_blocks import borrowed
    lines = [(a[:2], b[:2]) for line in [*(e["points"] for e in roads["edges"].values()), *borrowed(settings["area"])["lines"]] for a, b in zip(line, line[1:])]
    def off(x, y, way):
        def far(line):
            (ax, ay), (bx, by) = line
            t = max(0, min(1, ((x-ax)*(bx-ax)+(y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2 or 1)))
            return hypot(ax+t*(bx-ax)-x, ay+t*(by-ay)-y)
        a, b = min(lines, key=far)
        return askew(way, atan2(b[1]-a[1], b[0]-a[0]))
    slanted = [(known(r)["main"]["name"], [round(v) for v in r["front"]]) for r in city["lots"] if off(*r["front"], r["out"]) > .2]
    rows.append(("every front runs along its street", not slanted, f"{len(slanted)} {slanted[:5]}"))
    from pe_neighbourhood_plan import unlike
    odd = [(known(r)["main"]["name"], [round(v) for v in r["front"]], r["unlike"] and round(r["unlike"], 1)) for r in city["lots"] if r["unlike"] is None or r["unlike"] > unlike(settings)]
    rows.append(("every lot lies on ground shaped like its original ground", not odd, f"{len(odd)} {odd[:5]}"))
    size = Counter()
    for f in faces:
        size[f["plot"]] += 0 if f["upright"] else flat([p[:2] for p in f["p"]])
    off = {k: (round(size[k], 1), round(v, 1)) for k, v in land.items() if abs(size[k]-v) > .002*v+1}
    rows.append(("yards fill their land exactly once", not off, f"{len(out)} ground pieces, {len(faces)} faces {off}"))
    from pe_yard_ground import undrawn
    planned, drawn, gaps = undrawn(city["lots"], faces)
    rows.append(("every planned fence is drawn", abs(planned-drawn) < .5, f"{planned} pieces planned, {drawn:g} drawn"))
    rows.append(("every plot is closed all round: no line of sky at its edge", not gaps, f"{sum(f['part'] in ('thin', 'wall') for f in faces)} edge faces, {len(gaps)} plots open {[([round(v) for v in p], q) for p, q in gaps[:5]]}"))
    rows += plots(root, settings, city, street, faces, roads["area"])
    need = [set(m if isinstance(m, list) else [m]) for a in settings["areas"] if not a.get("roadside") for m in a.get("must", ())]
    rows.append(("the place has the buildings it needs", all(any(o["model"] in m for o in quads) for m in need), f"{len(need)} wanted"))
    return rows


def plots(root, settings, city, street, faces, area):
    """Whether every house has ground, bounds and fence of its own, planned for this place."""
    from pe_house_plots import Plot
    from pe_neighbourhoods import settings as rule_book
    from pe_yard_ground import OPEN, WALL
    book, mine = rule_book(), [Plot(r) for r in city["lots"]]
    small = [r["source"] for r in city["lots"] if r["rect"][0] > r["house"][0]+.05 or r["rect"][1] < r["house"][1]-.05 or r["rect"][2] > r["house"][2]+.05 or r["rect"][3] < r["house"][3]-.05]
    slim = lambda p: p.corners([p.rect[0]+.02, p.rect[1]-.02, p.rect[2]+.02, p.rect[3]-.02])  # plots grow until they touch, and are rounded then
    crossing = [(a.lot["source"], b.lot["source"]) for i, a in enumerate(mine) for b in mine[:i] if a.lot["plot"] == b.lot["plot"] and not apart(slim(a), slim(b))]
    rows = [("every house has a plot of its own", not small and not crossing, f"{len(mine)} plots {small[:4]} {crossing[:4]}")]
    allowed = {OPEN, WALL, *(f["texture"] for f in book["fences"].values()), *(a["yard"] for a in settings["areas"] if "yard" in a), *(a["wall"] for a in settings["areas"] if "wall" in a), *(a["own"]["texture"] for a in settings["areas"] if "own" in a), *terrain_looks(root, area).textures}
    for style in book["plots"].values():
        allowed |= {*style["lawn"], style["path"], style["drive"], style["apron"]}
    from pe_yard_mix import misplaced, sameness, surfaces as mixed
    for r in settings["areas"]:
        allowed |= {t for group in (mixed(r) or {}).values() for t in group}
    if city.get("grounds"):
        from pe_open_blocks import rules as open_places
        allowed |= {t for pair in open_places()["bays"] for t in pair} | set(open_places()["airfield"]["surfaces"].values())
    bare = misplaced(city["lots"], city["plots"], city.get("between", {}), city["objects"], street)
    rows.append(("house, yard and plants belong together: nothing grows out of concrete or a path", not bare, f"{[[round(v) for v in city['objects'][n]['at'][:2]] for n in bare[:5]]}"))
    alike = sameness(city["lots"])
    rows.append(("houses change their ground: no single layer round all of them", not alike, f"{sum(bool(r.get('ground')) for r in city['lots'])} with a mix {alike[:4]}"))
    roads = {t for c in book["cities"].values() for t in c["road"]}
    used = {f["texture"] for f in faces}
    strange = used-allowed | {f["texture"] for f in faces if not f["upright"]} & roads  # a garden wall may look like one of the road surfaces
    rows.append(("the ground uses only surfaces chosen for plots, never road", not strange, f"{len(used)} surfaces {sorted(strange)[:5]}"))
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
    plots = defaultdict(list)  # by square of 20, in the order of the lots
    for r in city["lots"]:
        p = Plot(r)
        ring = p.corners()
        x0, y0, x1, y1 = min(q[0] for q in ring), min(q[1] for q in ring), max(q[0] for q in ring), max(q[1] for q in ring)
        for i in range(floor(x0/20), floor(x1/20)+1):
            for j in range(floor(y0/20), floor(y1/20)+1):
                plots[i, j].append((x0, y0, x1, y1, p))
    def ground(x, y):
        hit = land(x, y)
        if hit:
            for x0, y0, x1, y1, p in plots.get((floor(x/20), floor(y/20)), ()):
                if x0 <= x <= x1 and y0 <= y <= y1 and p.holds(x, y):
                    return p.height(x, y, hit[0]), "plot"
        return hit
    return ground


def gap(row, ground, models):
    """How far the lowest ground under a building lies below its foot."""
    under = [h[0] for h in (ground(*p) for p in samples(row["quad"], 3.)) if h]
    return row["at"][2]+models[str(row["model"])]["low"][2]-min(under or [0])


def sound_buildings(city, ground, street):
    """Buildings one can look through, with walls that end above the ground, or that float."""
    import pe_building_sound as sound
    from pe_neighbourhood_plan import SOLID, HANGING, OPEN
    height, bad, models = lambda x, y: (ground(x, y) or street(x, y) or (None,))[0], [], survey()
    for r in (o for o in city["objects"] if o["quad"]):
        parts = [o for o in city["objects"] if o["part_of"] == r["source"] and o["plot"] == r["plot"] and o["type"] in SOLID and hypot(o["at"][0]-r["at"][0], o["at"][1]-r["at"][1]) < 80]
        through, hang = sound.looks([t for o in (r, *parts) for t in sound.moved(o["model"], o["at"], o["quat"])], r["quad"], height)
        if through > OPEN+.05 or hang > .5 or gap(r, ground, models) > FLOATS:
            bad.append((r["name"], [round(v) for v in r["at"][:2]], round(through, 2), round(hang, 2)))
    return bad


def check(root, region, data=None, keep=None):
    settings, city, roads, plan = data or load(root, region)
    from pe_paths import Surface
    from pe_original_blocks import borrowed
    street, stock, rows = Surface(roads["faces"]+borrowed(settings["area"])["faces"]), Stock(root), []
    models = json.loads((root/"data/city-survey/models.json").read_text("utf-8"))
    land = Surface([dict(p=[q[:3] for q in tri], lift=(0, 0, 0), look="ground") for _, _, tri in pieces(roads, plan)]+borrowed(settings["area"])["land"])
    ground = terraced(city, land)
    houses = [r for r in city["objects"] if r["quad"]]
    on = [r["name"] for r in houses if any((hit := street(*p)) and hit[1] != "pave" for p in samples(r["quad"], 2.))]
    rows.append(("no building stands on a street", not on, f"{len(houses)} buildings {on[:5]}"))
    hit = [(a["name"], b["name"]) for i, a in enumerate(houses) for b in houses[:i] if hypot(a["quad"][0][0]-b["quad"][0][0], a["quad"][0][1]-b["quad"][0][1]) < 160 and (a["block"] is None or a["block"] != b["block"]) and not apart(a["quad"], b["quad"])]
    rows.append(("no two buildings overlap", not hit, f"{hit[:5]}"))
    from pe_neighbourhood_plan import sources
    towns = sources(settings)
    def cellar(r):
        home = next((p for _, p, _ in towns.values() if r["source"] in p), None)
        return home[r["source"]]["level"]-home[r["source"]]["pos"][2]-models[str(r["model"])]["low"][2] if home else 0
    air, deep, wet = [], [], []
    for r in houses:
        under = [h[0] for h in (ground(*p) for p in samples(r["quad"], 3.)) if h]
        base = r["at"][2]+models[str(r["model"])]["low"][2]
        if not under or base-min(under) > FLOATS:
            air.append((r["name"], round(base-min(under or [0]), 2), r["at"][:2]))
        if under and max(under)-base > 6 and max(under)-base > cellar(r)+1.5:  # some have deep foundations in the original too
            deep.append((r["name"], round(max(under)-base, 2)))
        if under and min(under) < 1:
            wet.append(r["name"])
    rows.append(("no building floats", not air, f"{air[:6]}"))
    from pe_house_plots import Plot
    from pe_neighbourhood_plan import buried
    plots_, hidden = [Plot(r) for r in city["lots"] if r.get("rect")], []
    for r in houses:
        x, y = (sum(p[c] for p in r["quad"])/len(r["quad"]) for c in (0, 1))
        size, home = models[str(r["model"])], next((p for p in plots_ if p.holds(x, y)), None)
        if home and r["source"] == home.lot["source"] and buried(r["at"][2]+size["high"][2]-(home.top[0]*x+home.top[1]*y+home.top[2]), size["high"][2]-size["low"][2]):
            hidden.append((r["name"], [round(x), round(y)]))
    from pe_street_things import into
    walls = [(r["name"], hit, [round(v) for v in r["at"][:2]]) for r in city["objects"] if r["type"] == "street object" and r["part_of"] is None and (hit := into(r, houses, models))]
    asked = [e["service"] for e in settings.get("essential") or ()]
    if "services" in city:  # cities planned before 2026-12-29 were approved without them
        have = {s["service"] for s in city["services"]}
        never = sorted(set(asked)-have)
        rows.append(("the plan's essential buildings stand", not never and len(city["missing"]) <= len(asked)*.15, f"{len(city['services'])} of {len(asked)}, missing {city['missing']}"))
    if "services" in city:  # cities built before 2026-12-29 have no communities along their roads
        from pe_roadside import empty_roads, poor
        built = {(o["plot"], o["source"]): o["model"] for o in city["objects"] if o["quad"]}
        rows.append(("every roadside community has its buildings", *poor(settings, [dict(r, model=built.get((r["plot"], r["source"]))) for r in city["lots"]])))
        rows.append(("no long country road stays empty", *empty_roads(settings, roads["edges"])))
    if "grounds" in city:
        kinds, town = Counter(g["kind"] for g in city["grounds"].values()), len({r["plot"] for r in city["lots"] if r["plot"] < city["closed"] or r["plot"] in city.get("old", ())})
        rows.append(("a town has a park, a square and a car park", town < 8 or not settings.get("open_places", True) or {"park", "square", "car park"} <= set(kinds), f"{town} blocks with houses, {dict(kinds)}"))
    if settings.get("lot_rise"):
        from pe_open_blocks import rise
        level_ = lambda x, y: (land(x, y) or street(x, y) or (None,))[0]
        far = [([round(v) for v in p.lot["front"][:2]], d and round(d, 1)) for p in plots_ if (d := rise(p, level_, street)) is None or d > settings["lot_rise"]+.05]
        rows.append((f"no house stands more than {settings['lot_rise']:g} above or below its street", not far, f"{len(far)} {far[:4]}"))
    rows.append(("no street object goes into a building", not walls, f"{len(walls)} {walls[:5]}"))
    rows.append(("every building shows above its ground", not hidden, f"{len(hidden)} {hidden[:5]}"))
    rows.append(("no building sinks or stands in water", not deep and not wet, f"{deep[:4]} {wet[:4]}"))
    from pe_layers import clashes, foot
    loose = [(r["name"], r["at"]) for r in city["objects"] if not r["quad"] and not r["part_of"] and not (ground(*foot(r)) or street(*foot(r)))]
    rows.append(("every object stands on built ground", not loose, f"{loose[:4]}"))
    blocked = [(r["name"], [round(v) for v in r["at"]]) for r in city["objects"] if not r["quad"] and not r["part_of"] and (s := street(*foot(r))) and s[1] != "pave"]
    rows.append(("no object stands on a roadway", not blocked, f"{blocked[:4]}"))
    hang = [(r["name"], [round(v) for v in r["at"][:2]]) for r in city["objects"] if not r["quad"] and not r["part_of"] and (h := ground(*foot(r)) or street(*foot(r)))
            and (r["at"][2]+(m := models[str(r["model"])])["low"][2]-h[0] > 1.5 or max(m["high"][0]-m["low"][0], m["high"][1]-m["low"][1]) > 45)]
    rows.append(("no object hangs in the air or spans a whole street", not hang, f"{hang[:5]}"))
    from pe_house_plots import Plot, steep
    level = lambda x, y: (land(x, y) or street(x, y) or (None,))[0]
    cliff = [([round(v) for v in r["front"]], s) for r in city["lots"] if (s := steep(Plot(r), level, settings.get("wall_height", 1.)))]
    rows.append(("plots run gently into the ground around them", not cliff, f"{cliff[:5]}"))
    if settings.get("clear"):
        from pe_neighbourhood_plan import too_close, zones
        zone = zones(settings["clear"])
        close = [(r["name"], [round(v) for v in r["at"][:2]], why) for r in city["objects"] if r["type"] == "plant" and not r["part_of"] and (why := too_close(r, models, zone))]
        rows.append(("plants keep their distance from roads and bridges", not close, f"{len(close)} {close[:4]}"))
        from pe_object_clear import reaches
        into = [(r["name"], [round(v) for v in r["at"][:2]], hit[0]) for r in city["objects"] if (hit := reaches(r, zone))]
        rows.append(("nothing reaches into the space over a road", not into, f"{len(into)} {into[:5]}"))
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


def forget():
    """Give back the memory of what only the checks needed: the ground of the copied cities and the shapes of their buildings."""
    import gc
    import pe_building_sound
    import pe_yard_ground
    for kept in (pe_yard_ground.used_in, pe_yard_ground.filler):
        kept.__defaults__[-1].clear()
    pe_building_sound.shape.cache_clear()
    survey.cache_clear()
    gc.collect()


def stage(root, region):
    data = settings, city, roads, plan = load(root, region)
    ready = []
    results = check(root, region, data, ready)
    for title, passed, detail in results:
        print("PASS" if passed else "FAIL", "|", title, "|", detail)
    if not all(r[1] for r in results):
        raise SystemExit("Not staged")
    out, faces, _ = ready
    forget()
    loaded = pointer, parent = release.parent_of(root)
    same = tiles(root, roads, plan, parent)
    installed = {n: raw for p, raw in parent.payloads.items() if p.endswith(".img") and p in parent.manifest["coverage"]["regions"]["files"] for n, raw in release.members(raw).items() if n.endswith(".dff") and n[:-4] in same}
    different = [n for n, m in same.items() if installed[n+".dff"].rstrip(b"\0") != m["dff"].rstrip(b"\0")]
    if different:
        raise SystemExit(f"The rebuilt ground is not the installed ground: {different[:5]}")
    installed.clear()
    models = tiles(root, *clear_tracks(roads, plan), parent, out)
    models = {n: m for n, m in models.items() if n not in same or m["dff"] != same[n]["dff"]}
    built, book = yard_models(root, faces, settings["stem"], cut.free_numbers(root, *settings["model_ids"]))
    faces.clear()
    ready.clear()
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
    parked = []
    if settings.get("lot_rise"):  # cities planned since 2026-12-30
        from pe_parked import rows as cars
        from pe_paths import Surface
        from pe_original_blocks import borrowed
        first = borrowed(settings["area"])
        land, street = Surface([dict(p=[q[:3] for q in tri], lift=(0, 0, 0), look="ground") for _, _, tri in pieces(roads, plan)]+first["land"]), Surface(roads["faces"]+first["faces"])
        ground = terraced(city, land)
        parked = cars(city, lambda x, y: ground(x, y) or street(x, y))
        print(len(parked), "parked cars and planes")
        parked = ["cars", *parked, "end"] if parked else []
    extra["r.ipl"] = "\r\n".join(["inst", *own, *map(moved, near), *distant, "end", *parked, ""]).encode("ascii")
    kinds = Counter(r["type"] for r in city["objects"])
    record = dict(title=settings["title"], model_ids=[built[0]["id"], built[-1]["lod_id"]], yards=len(built), objects=dict(kinds), far_versions=len(distant))
    lists = {}
    if settings.get("take"):  # our own trees on land that gets a house now (fill_blocks.py)
        from pe_make_way import without
        for path in parent.manifest["coverage"]["regions"]["files"]:
            if path.endswith(".ipl"):
                new, gone = without(parent.payloads[path], [r[:3] for r in settings["take"] if r[3] == path])
                if gone:
                    lists[path] = new
                    record.setdefault("taken", []).extend([[q[1], *map(float, q[3:6])] for q in gone])
        print(len(record.get("taken", ())), "trees of ours give way to houses")
    package = release.stage(root, region, models, extra, record, loaded, lists=lists)
    cut.wear(root, settings["area"], region, roads["area"], *worn_state(roads, plan), out)
    print("tiles replaced", len(models), "yard models", len(built), "placed", len(near), "with far version", len(distant), "without", dict(lone), package.name[:12])


def worn_state(roads, plan):
    """What cut.wear needs: the plan, the new points and the changed triangles as the city's tiles were written."""
    now, dressed = clear_tracks(roads, plan)
    return dressed, now["new"], now["changed"]


def save_ground(root, region):
    """Save the finished ground of a region installed before this was done at staging. It has to equal the installed tiles."""
    data = settings, city, roads, plan = load(root, region)
    out, _, _ = yards(root, settings, city, roads, plan)
    parent = release.parent_of(root)[1]
    installed = {n: raw for p, raw in parent.payloads.items() if p.endswith(".img") and p in parent.manifest["coverage"]["regions"]["files"] for n, raw in release.members(raw).items()}
    ours = tiles(root, *clear_tracks(roads, plan), parent, out)
    different = [n for n, m in ours.items() if installed[n+".dff"].rstrip(b"\0") != m["dff"].rstrip(b"\0")]
    print(len(ours), "tiles made again,", len(different), "differ from the installed ones", different[:8])
    if different:
        raise SystemExit("Not saved")
    cut.wear(root, settings["area"], region, roads["area"], *worn_state(roads, plan), out)
    print("saved the finished ground of", settings["area"])


def cleared(settings, roads, plan, step=2.):
    """Our land and water in the boxes of "redraw", as strips, over what the pause map showed there. Original land stays."""
    from pe_paths import Surface
    if "redraw" not in settings:
        return []
    sandy = settings.get("sandy", ())  # covers of the ground plan that are bare sand
    land, out = Surface([dict(p=[q[:3] for q in tri], lift=(0, 0, 0), look="sand" if plan["cover"][n] in sandy else "dark green") for n, _, tri in pieces(roads, plan)]), []
    for x0, y0, x1, y1 in settings["redraw"]:
        y = y0
        while y < y1:
            start, kind, x = x0, None, x0
            while x <= x1:
                hit = land(x, y+step/2) if x < x1 else None
                now = None if hit is None else "water" if hit[0] < 0 else "sand" if hit[0] < 1.2 else hit[1]
                if now != kind:
                    if kind:
                        out.append(dict(kind=kind, area=[[start, y], [x, y], [x, y+step], [start, y+step]]))
                    start, kind = x, now
                x += step
            y += step
    return out


def unmapped(root, area, raised, ours, keep=(), reach=130.):
    """Road lines of the pause map beside our highways where no road exists: neither ours nor an original one. As small squares
    of the colour next to them. keep: boxes that stay as drawn, such as runways."""
    sys.path.insert(0, str(root/"tools/road-survey"))
    import mapcrop
    import pe_highway_paths as highway
    import pe_paths as paths
    from pe_real_map import COLOURS, PX, paint
    rules = next(r for r in saved(root, "paths")["areas"] if r["area"] == area)
    data = original_file(root, paths.ARCHIVE).read_bytes()
    xs, ys = zip(*(p[:2] for v in raised.values() for p in v["points"]))
    real = defaultdict(list)
    for t, (_, start, size) in paths.places(data).items():
        tile = paths.decode(data[start:start+size])
        old = {n: (*paths.place(raw), True) for n, raw in enumerate(tile.nodes[:tile.vehicles])}
        for n in old.keys()-highway.unbuilt(old, rules["unbuilt"]):
            x, y = old[n][:2]
            real[floor(x/20), floor(y/20)].append((x, y))
    drawn = {((t % 96)*256+u, (t//96)*256+v) for t, row in paint(ours).items() for u, v in row}
    dark = lambda c: max(c) < 70 and max(c)-min(c) < 12
    pixel = lru_cache(None)(mapcrop.pixel)
    where = lambda u, v: ((u+.5)/PX-24000, 24000-(v+.5)/PX)
    near = set()
    for v in raised.values():
        for x, y, *_ in v["points"][::4]:
            a, b, r = int((x+24000)*PX), int((24000-y)*PX), int(reach*PX)
            near |= {(a+i, b+j) for i in range(-r, r+1, 2) for j in range(-r, r+1, 2)}
    near = {(a+i, b+j) for a, b in near for i in (0, 1) for j in (0, 1)}
    def built(u, v):
        x, y = where(u, v)
        if any(a <= x <= c and b <= y <= d for a, b, c, d in keep):
            return True
        i, j = floor(x/20), floor(y/20)
        return any(hypot(x-p, y-q) < 22 for a in (-1, 0, 1) for b in (-1, 0, 1) for p, q in real.get((i+a, j+b), ()))
    lines = {k for k in near if dark(pixel(*k))}
    lines |= {(u, v) for u, v in near-lines if any({(u-i, v), (u+k, v)} <= lines or {(u, v-i), (u, v+k)} <= lines for i in range(1, 5) for k in range(1, 5))}  # the pale middle line
    soft = {(u+i, v+j) for u, v in lines for i in range(-2, 3) for j in range(-2, 3)}  # lines have soft edges
    gone = {k for k in lines if not built(*k)}
    away = {(u+i, v+j) for u, v in gone for i in range(-2, 3) for j in range(-2, 3)}-drawn
    away = {k for k in away if k in gone or k not in lines}
    out = []
    for u, v in sorted(away):
        beside = next((c for r in range(1, 40) for i, j in ((r, 0), (-r, 0), (0, r), (0, -r), (r, r), (-r, -r), (r, -r), (-r, r)) if (u+i, v+j) not in soft and not dark(c := pixel(u+i, v+j))), None)
        if beside:
            kind = min((k for k in COLOURS if k not in ("road", "rail", "under", "building", "paving")), key=lambda k: sum((a-b)**2 for a, b in zip(COLOURS[k], beside)))
            x, y = where(u, v)
            out.append(dict(kind=kind, area=[[round(x+a, 1), round(y+b, 1)] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
    return out


def real_map(root, region):
    """Shapes of the built city for pe_real_map.py: pavements, plots, buildings, then the roads and their bridges."""
    from pe_paths import bridge_ends
    settings, city, roads, plan = load(root, region)
    flat = lambda pts: [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in pts]
    look = {a["name"]: a.get("map", "dark green") for a in settings["areas"]}
    lines = [(flat(e["points"]), e["type"]) for e in roads["edges"].values()]
    lines += [(flat([roads["nodes"][a], roads["nodes"][b]]), "bridge") for a, b in bridge_ends(roads)]
    shapes = cleared(settings, roads, plan)+[dict(kind="paving", line=p, width=20) for p, kind in lines if kind in ("street", "link", "highway")]
    shapes += [dict(kind=look.get(k, "dark green"), area=flat(r)) for r, k in zip(city["plots"], city["kinds"])]
    if "network" in roads["area"]:
        raised = pickle.loads((root/"analysis/regions"/roads["area"]["network"]/"highway.pickle").read_bytes())["lines"]
        extra = [(flat(v["points"]), 2*v["half"]) for v in raised.values()]
        shapes = unmapped(root, settings["area"], raised, shapes+[dict(kind="road", line=p, width=w) for p, w in extra]+[dict(kind="road", line=p, width=10) for p, _ in lines], settings.get("keep_lines", ()))+shapes
        lines += extra
    shapes += [dict(kind="building", area=r["quad"]) for r in city["objects"] if r["quad"]]
    shapes += [dict(kind="brown" if kind == "track" else "road", line=p, width=8 if kind == "track" else kind if isinstance(kind, (int, float)) else 10) for p, kind in lines]
    file = root/"analysis/real_map/shapes"/settings["map_file"]
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(shapes), "utf-8")
    print(len(shapes), "shapes", file.name)


if __name__ == "__main__":
    name, act = sys.argv[1], (sys.argv[2:] or ["check"])[0]
    if act == "stage":
        stage(ROOT, name)
    elif act == "ground":
        save_ground(ROOT, name)
    elif act == "map":
        real_map(ROOT, name)
    else:
        rows = check(ROOT, name)
        for title, passed, detail in rows:
            print("PASS" if passed else "FAIL", "|", title, "|", detail)
        raise SystemExit(not all(r[1] for r in rows))
