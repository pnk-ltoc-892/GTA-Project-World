"""Cut a planned road network into the installed ground and stage it as one reversible release.

The road replaces the ground under it. Ground beside it is raised or lowered to meet the road's edge, fading out
within about four units for each unit of height, and is otherwise left exactly as it was. Only touched tiles are rebuilt.

pe_road_cut.py <area>          plan, cut and check in memory; saves analysis/regions/<area>/roads.pickle
pe_road_cut.py <area> --stage  the same, then stage the release for pe_region_install.py
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from math import atan2, cos, floor, hypot, pi, sin
from pathlib import Path
import json
import pickle

import pe_tile_release as tiles_in
import pe_world_formats as fmt
from pe_prototype_formats import dff, img
from pe_region_release import Lighting, collision, tile_model, tiles
from pe_region_surfaces import index
from pe_region_terrain import region_config
from pe_road_mesh import KERB, LOOKS, meshed, q
from pe_road_net import BRIDGES, at, plan as road_plan
from pe_terrain_join import fit_terrain

BANK, REACH = 4., 40.  # width of a bank for each unit of height, and the most it may take
LIGHT = {"lae2roadscoast": ((126, 125, 122, 255), (31, 21, 10, 255)), "cunteroads2": ((120, 120, 114, 255), (26, 22, 16, 255))}  # close to the original roads' own
SIZE = 25


def height(tri, x, y):
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (p[:3] for p in tri)
    d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
    if not d:
        return None
    u, v = ((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d, ((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d
    return u*az+v*bz+(1-u-v)*cz if min(u, v, 1-u-v) > -.0005 else None


class Ground:
    """The planned triangles of a region, by place."""
    def __init__(self, plan):
        self.points, self.triangles = plan["points"], plan["triangles"]
        self.cells = defaultdict(list)
        for n, t in enumerate(self.triangles):
            xs, ys = [self.points[i][0] for i in t], [self.points[i][1] for i in t]
            for i in range(floor(min(xs)/SIZE), floor(max(xs)/SIZE)+1):
                for j in range(floor(min(ys)/SIZE), floor(max(ys)/SIZE)+1):
                    self.cells[i, j].append(n)

    def under(self, x, y):
        """(height, triangle) of the ground at a place, or (None, None)."""
        best = None, None
        for n in self.cells.get((floor(x/SIZE), floor(y/SIZE)), ()):
            z = height([self.points[i] for i in self.triangles[n]], x, y)
            if z is not None and (best[0] is None or z > best[0]):
                best = z, n
        return best


class Stock:
    """Original surfaces where the road runs on beyond our ground."""
    def __init__(self, root, boxes):
        import sys
        sys.path.append(str(root/"tools/road-survey"))
        from common import World
        self.worlds = [(b, World(b)) for b in boxes]

    def __call__(self, x, y, top=99.):
        for (a, b, c, d), world in self.worlds:
            if a <= x <= c and b <= y <= d:
                zs = [h[0] for h in world.at(x, y) if h[3] > 0 and h[0] < top]
                return max(zs) if zs else None
        return None


class Pull:
    """How far the ground beside the road moves: all of the difference at the road's edge, nothing at the bank's end."""
    def __init__(self, rim, ground):
        self.cells = defaultdict(list)
        self.count = 0
        for a, b in rim:
            n = max(1, round(hypot(b[0]-a[0], b[1]-a[1])/1.5))
            for k in range(n):
                t = (k+.5)/n
                x, y, z = (p+(r-p)*t for p, r in zip(a, b))
                g = ground.under(x, y)[0]
                if g is not None:
                    dz = z-g
                    self.cells[floor(x/20), floor(y/20)].append((x, y, dz, min(REACH, max(2., BANK*abs(dz)))))
                    self.count += 1

    def __call__(self, x, y):
        i, j = floor(x/20), floor(y/20)
        total = pull = strongest = 0.
        for a in (-2, -1, 0, 1, 2):
            for b in (-2, -1, 0, 1, 2):
                for px, py, dz, width in self.cells.get((i+a, j+b), ()):
                    d = hypot(px-x, py-y)
                    if d < width:
                        w = 1/(d+.05)**2
                        f = 1-d/width
                        total += w
                        pull += w*dz*f
                        strongest = max(strongest, f)
        return pull/total if total else 0.


def leads(area, net, stock):
    """Lines that start on an original street: exact first height, then just clear of everything they cross."""
    fixed, least, flare = [], [], {}
    for name, (x, y, z) in area["leads"].items():
        e = net.edges[name]
        end = 0 if hypot(e["points"][0][0]-x, e["points"][0][1]-y) < hypot(e["points"][-1][0]-x, e["points"][-1][1]-y) else 1
        pts = e["points"] if end == 0 else e["points"][::-1]
        pts = [(x, y), *[p for p in pts if hypot(p[0]-x, p[1]-y) > 4 and p != pts[0]]]
        e["points"] = pts if end == 0 else pts[::-1]
        e["length"] = sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(e["points"], e["points"][1:]))
        net.nodes[e["a" if end == 0 else "b"]] = (x, y)
        e["fine"] = (end, 2.8, 60.)  # first row, and how far rows stand close together
        fixed.append((x, y, z))
        flare[name, end] = (8., 9.)
        for k in range(1, 60):
            s = k if end == 0 else e["length"]-k
            p, u = at(e["points"], s)
            around = [stock(p[0]+m*u[0]-o*u[1], p[1]+m*u[1]+o*u[0]) for o in (-8, -6, -4, -2, 0, 2, 4, 6, 8) for m in (-1, 0, 1)]
            around = [v for v in around if v is not None]
            if around:
                least.append((*p, max(around)+.07))
    return fixed, least, flare


def skirts(mesh, ground, stock):
    """Sloping sides where the road lies on original ground instead of ours."""
    out = defaultdict(lambda: [0., 0.])
    rim = [e for e in mesh.rim]
    for a, b in rim:
        d = hypot(b[0]-a[0], b[1]-a[1]) or 1
        for p in (a, b):
            out[p][0] += (b[1]-a[1])/d
            out[p][1] -= (b[0]-a[0])/d
    def foot(p):
        nx, ny = out[p]
        d = hypot(nx, ny) or 1
        width = 1.
        for _ in range(3):
            x, y = p[0]+nx/d*width, p[1]+ny/d*width
            seen = [v for v in (stock(x, y, p[2]+.5), ground.under(x, y)[0]) if v is not None]
            z = min(max(seen), p[2]) if seen else p[2]-1
            width = max(.4, 2.5*(p[2]-z)+.3)
        return q(x), q(y), q(z-.12)
    faces = []
    for a, b in rim:
        if all(ground.under(*p[:2])[0] is not None for p in (a, b)):
            continue
        fa, fb = foot(a), foot(b)
        if all(ground.under(*p[:2])[0] is not None for p in (fa, fb)):
            continue
        d = hypot(b[0]-a[0], b[1]-a[1])
        for tri, uv in (((a, fa, fb), ((0, 0), (.4, 0), (.4, d/11.4))), ((a, fb, b), ((0, 0), (.4, d/11.4), (0, d/11.4)))):
            size = (tri[1][0]-tri[0][0])*(tri[2][1]-tri[0][1])-(tri[1][1]-tri[0][1])*(tri[2][0]-tri[0][0])
            if size > 1/256:
                faces.append(dict(p=tri, uv=uv, look="pave", lift=(0, 0, 0)))
    return faces


def cut(plan, ground, mesh, pull):
    """The plan with the road taken out of it. Returns (new plan, {old triangle: [new triangles]}, refined road faces)."""
    points = [tuple(p[:3]) for p in plan["points"]]
    edge = Counter()
    for t in plan["triangles"]:
        for a, b in zip(t, (*t[1:], t[0])):
            edge[a, b] += 1
    rim = {i for a, b in edge if (b, a) not in edge for i in (a, b)}  # shared with other ground: never moves
    moved = {}
    boxes = {(floor(p[0]/SIZE)+i, floor(p[1]/SIZE)+j) for f in mesh.faces for p in f["p"] for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)}
    near = sorted({n for c in boxes for n in ground.cells.get(c, ())})
    for i in sorted({i for n in near for i in plan["triangles"][n]}-rim):
        d = pull(*points[i][:2])
        if abs(d) >= 1/128:
            moved[i] = d
            points[i] = (*points[i][:2], q(points[i][2]+d))
    old = [tuple(points[i] for i in plan["triangles"][n]) for n in near]
    kept, road = fit_terrain(old, [f["p"] for f in mesh.faces])
    lookup = {(*(round(v*128) for v in p),): i for i, p in enumerate(points)}
    weights = list(plan["weights"])
    new = dict(plan, points=[(*p, *old_p[3:]) for p, old_p in zip(points, plan["points"])], triangles=list(plan["triangles"]), cover=list(plan["cover"]), stacks=list(plan["stacks"]))
    changed = {}
    for n, before, pieces in zip(near, old, kept):
        if pieces == [before]:
            if any(i in moved for i in plan["triangles"][n]):
                changed[n] = [n]
            continue
        corners = plan["triangles"][n]
        own = {(*(round(v*128) for v in points[i]),): i for i in corners}
        rows = []
        for f in pieces:
            row = []
            for p in f:
                key = (*(round(v*128) for v in p),)
                if key in own:
                    row.append(own[key])
                    continue
                if key not in lookup:
                    lookup[key] = len(new["points"])
                    new["points"].append((*p, "road"))
                    weights.append({})
                i = lookup[key]
                if i >= len(points):
                    (ax, ay, _), (bx, by, _), (cx, cy, _) = before
                    d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
                    u, v = ((by-cy)*(p[0]-cx)+(cx-bx)*(p[1]-cy))/d, ((cy-ay)*(p[0]-cx)+(ax-cx)*(p[1]-cy))/d
                    for cover in plan["stacks"][n]:
                        w = sum(max(0, min(1, m))*plan["weights"][c].get(cover, 0) for m, c in zip((u, v, 1-u-v), corners))
                        weights[i] = {**weights[i], cover: min(1, max(w, weights[i].get(cover, 0)))}
                row.append(i)
            rows.append(tuple(row))
        changed[n] = rows
    new["weights"] = weights
    faces = []
    for f, parts in zip(mesh.faces, road):
        if len(parts) == 1:
            faces.append(f)
            continue
        flat = tuple(p for p in f["p"])
        for part in parts:
            uv, lift = [], []
            for p in part:
                (ax, ay, _), (bx, by, _), (cx, cy, _) = flat
                d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
                u, v = ((by-cy)*(p[0]-cx)+(cx-bx)*(p[1]-cy))/d, ((cy-ay)*(p[0]-cx)+(ax-cx)*(p[1]-cy))/d
                w = u, v, 1-u-v
                uv.append(tuple(sum(m*t[c] for m, t in zip(w, f["uv"])) for c in (0, 1)))
                lift.append(sum(m*t for m, t in zip(w, f["lift"])))
            faces.append(dict(p=part, uv=tuple(uv), look=f["look"], lift=tuple(lift)))
    return new, changed, faces, moved


def kerb_faces(mesh):
    """Upright kerb sides, facing the road."""
    faces = []
    for a, b, la, lb, va, vb, outer in mesh.kerbs:
        ta, tb = (*a[:2], q(a[2]+la)), (*b[:2], q(b[2]+lb))
        side = (b[0]-a[0])*(outer[1]-a[1])-(b[1]-a[1])*(outer[0]-a[0])
        if side > 0:  # pavement on the left of a to b, so the road is on the right
            a, b, ta, tb, va, vb = b, a, tb, ta, vb, va
        for tri, uv in (((a, ta, tb), ((.87, va), (.85, va), (.85, vb))), ((a, tb, b), ((.87, va), (.85, vb), (.87, vb)))):
            if len(set(tri)) == 3:
                faces.append(dict(p=tri, uv=uv, look="pave", lift=(0, 0, 0), wall=True))
    return faces


def road_models(faces, stem, free, size=250):
    """Road models by map square and texture dictionary."""
    groups = defaultdict(list)
    for f in faces:
        x, y = (sum(p[c] for p in f["p"])/3 for c in (0, 1))
        groups[LOOKS[f["look"]][1], floor(x/size), floor(y/size)].append(f)
    built = []
    for number, ((book, i, j), rows) in enumerate(sorted(groups.items())):
        corners = [p for f in rows for p in f["p"]]
        origin = tuple(round((min(p[c] for p in corners)+max(p[c] for p in corners))/2) for c in (0, 1, 2))
        names = sorted({LOOKS[f["look"]][0] for f in rows})
        near, far = next(free), next(free)
        name, distant = f"{stem}{number:03}", f"lod{stem}{number:03}"
        def model(label, chosen):
            lookup, vertices, uv, tris, mats = {}, [], [], [], []
            for f in chosen:
                row = []
                shift = [round(f["uv"][0][c]) for c in (0, 1)]  # keeps texture numbers small
                for p, t, up in zip(f["p"], f["uv"], f["lift"]):
                    key = p, up, round(t[0]-shift[0], 5), round(t[1]-shift[1], 5)
                    if key not in lookup:
                        lookup[key] = len(vertices)
                        vertices.append((p[0]-origin[0], p[1]-origin[1], q(p[2]+up)-origin[2]))
                        uv.append((t[0]-shift[0], t[1]-shift[1]))
                    row.append(lookup[key])
                tris.append(tuple(row))
                mats.append(names.index(LOOKS[f["look"]][0]))
            day, night = LIGHT[book]
            return dff(vertices, tris, uv, tuple(names), label, face_materials=mats, colors=([day]*len(vertices), [night]*len(vertices)))
        lookup, solid, hard, surfaces = {}, [], [], []
        for f in rows:
            row = []
            for p, up in zip(f["p"], f["lift"]):
                key = p[0]-origin[0], p[1]-origin[1], q(p[2]+up)-origin[2]
                if key not in lookup:
                    lookup[key] = len(solid)
                    solid.append(key)
                row.append(lookup[key])
            hard.append(tuple(row))
            surfaces.append(LOOKS[f["look"]][2])
        far_rows = [f for f in rows if not f.get("wall")]
        built.append(dict(name=name, id=near, lod=distant, lod_id=far, origin=origin, key=(i, j), dictionary=book, faces=len(rows),
                          dff=model(name, rows), lod_dff=model(distant, far_rows or rows), col=collision(solid, hard, surfaces, name, near)))
    return built


def resources(root, built, bridges, tag, draw=(299, 1299)):
    entries, groups = [], defaultdict(list)
    for m in built:
        entries += [(m["name"]+".dff", m["dff"]), (m["lod"]+".dff", m["lod_dff"])]
        groups[m["key"][0]//3, m["key"][1]//3].append(m)
    for n, (_, items) in enumerate(sorted(groups.items())):
        entries.append((f"{tag}{n:02}.col", b"".join(m["col"] for m in items)))
    rows = [f"{m[i]}, {m[n]}, {m['dictionary']}, {far}, 0" for i, n, far in (("id", "name", draw[0]), ("lod_id", "lod", draw[1])) for m in built]
    spots, distant = [], []
    for m in built:
        spots.append((m["id"], m["name"], m["origin"], 0.))
        distant.append((m["lod_id"], m["lod"], m["origin"], 0.))
    db = index(root)
    for b in bridges:
        ident, = db.execute("select model_id from ide where name=?", (b["model"],)).fetchone()
        far, turned = db.execute("select model_id,qz from placement where id=(select lod_target from placement where model_id=? and lod_target is not null limit 1)", (ident,)).fetchone()
        name, = db.execute("select name from ide where model_id=?", (far,)).fetchone()
        near_turn, = db.execute("select qz from placement where model_id=? limit 1", (ident,)).fetchone()
        half = pi if abs(abs(turned)-abs(near_turn)) > .5 else 0.  # some distant copies are stored the other way round
        spots.append((ident, b["model"], b["at"], b["turn"]))
        distant.append((far, name, b["at"], b["turn"]+half))
    def line(ident, title, place, turn, lod):
        turn = (turn+pi) % (2*pi)-pi
        return f"{ident}, {title}, 0, {place[0]:.6f}, {place[1]:.6f}, {place[2]:.6f}, 0, 0, {-sin(turn/2):.9f}, {cos(turn/2):.9f}, {lod}"
    count = len(spots)
    lines = [line(*s, count+n) for n, s in enumerate(spots)]+[line(*s, -1) for s in distant]
    text = lambda head, body: "\r\n".join([head, *body, "end", ""]).encode("ascii")
    return {"r.img": img(entries), "r.ide": text("objs", rows), "r.ipl": text("inst", lines)}


def build(root, name):
    """Everything in memory: the cut plan, the changed triangles and the road's faces."""
    area, types, net, _ = road_plan(root, name)
    with (root/"analysis/regions"/area["plan"]/"plan.pickle").open("rb") as handle:
        plan = pickle.load(handle)
    ground = Ground(plan)
    boxes = [(x-14, y-24, x+66, y+24) for x, y, _ in area.get("leads", {}).values()]
    stock = Stock(root, boxes)
    fixed, least, flare = leads(area, net, stock) if boxes else ([], [], {})
    fixed += [(*e, b["deck"]) for b in net.bridges for e in b["ends"]]
    def level(x, y):
        z = ground.under(x, y)[0]
        return z if z is not None else stock(x, y)
    mesh = meshed(net, types, level, fixed, least, flare)
    pull = Pull(mesh.rim, ground)
    new, changed, faces, moved = cut(plan, ground, mesh, pull)
    faces = faces+kerb_faces(mesh)+skirts(mesh, ground, stock)
    return dict(area=area, net=net, mesh=mesh, plan=plan, new=new, changed=changed, faces=faces, moved=moved, ground=ground, stock=stock)


def rebuilt(root, area, result, parent):
    """The touched ground tiles with their old numbers, names and places."""
    region, recipe = region_config(root, area["plan"])
    plan, new = result["plan"], result["new"]
    light = Lighting(root, plan, recipe)
    where = tiles_in.installed_tiles(parent)
    stem = "".join(p[:3] for p in area["plan"].split("-"))
    models, first = {}, len(plan["triangles"])
    for number, (key, faces) in enumerate(tiles(plan, recipe["tile"]).items()):
        if not any(n in result["changed"] for n in faces):
            continue
        rows = []
        for n in faces:
            pieces = result["changed"].get(n, [n])
            for p in pieces:
                if isinstance(p, tuple):
                    new["triangles"].append(p)
                    new["cover"].append(plan["cover"][n])
                    new["stacks"].append(plan["stacks"][n])
                    rows.append(len(new["triangles"])-1)
                else:
                    rows.append(p)
        title = f"{stem}{number:03}"
        old = where[title]
        origin = tuple(round(v) for v in old["origin"])
        models[title] = tile_model(new, rows, origin, recipe, light, title, old["lod"], old["id"], old["lod_id"])
    return models


def free_numbers(root, low, high):
    db = index(root)
    used = {r[0] for t in ("ide", "placement") for r in db.execute(f"select distinct model_id from {t} where model_id between ? and ?", (low, high))}
    for path in (root/"analysis/phase6_working_game/data").glob("pe*/*.ide"):
        used |= {r[2] for r in fmt.ide(path.read_bytes(), lambda *a: None)}
    return (i for i in range(low, high+1) if i not in used)


def summary(result):
    net, mesh = result["net"], result["mesh"]
    km = Counter()
    for e in net.edges.values():
        km[e["type"]] += round(e["length"])
    lift = sorted(abs(v) for v in result["moved"].values())
    return dict(lines=len(net.edges), junctions=sum(len(j["arms"]) > 1 for j in mesh.joints.values()), length=dict(km), bridges=len(net.bridges), steep=mesh.steep,
                overlaps=len(mesh.twice), unfilled=len(mesh.failed), road_faces=len(result["faces"]), ground_triangles_changed=len(result["changed"]), of=len(result["plan"]["triangles"]),
                ground_points_moved=len(lift), most_moved=round(max(lift, default=0), 2), typical_move=round(lift[len(lift)//2], 2) if lift else 0)


def stage(root, name, result):
    area = result["area"]
    loaded = tiles_in.parent_of(root)
    models = rebuilt(root, area, result, loaded[1])
    built = road_models(result["faces"], area["stem"], free_numbers(root, *area["model_ids"]))
    extra = resources(root, built, result["net"].bridges, "rd"+area["stem"])
    record = dict(title=area["title"], roads=len(built), model_ids=[built[0]["id"], built[-1]["lod_id"]], **{k: v for k, v in summary(result).items() if k in ("length", "bridges", "junctions")})
    package = tiles_in.stage(root, name, models, extra, record, loaded)
    return package, models, built


def main(root, name, staging):
    result = build(root, name)
    print(json.dumps(summary(result)))
    folder = root/"analysis/regions"/name
    folder.mkdir(parents=True, exist_ok=True)
    kept = {k: result[k] for k in ("area", "new", "changed", "faces", "moved")}
    kept["rim"], kept["bridges"] = result["mesh"].rim, result["net"].bridges
    kept["edges"], kept["nodes"] = result["net"].edges, result["net"].nodes
    if staging:
        package, models, built = stage(root, name, result)
        print("tiles replaced", len(models), "road models", len(built), package.name[:12])
    (folder/"roads.pickle").write_bytes(pickle.dumps(kept, 4))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("area")
    parser.add_argument("--stage", action="store_true")
    args = parser.parse_args()
    main(Path(__file__).resolve().parents[1], args.area, args.stage)
