"""Own copies of original swamp models that reach into new roads: pe_original_trim.py <network> [part/parts | after <city>]

Originals are never changed. A copy gets a new number and name, and a copy of the original's placement list names it
instead; the release then loads that list in place of the original one.
Plants and trees that touch the road space are hidden as a whole. Mounds named under "settle" are lowered beside the road.
Every other byte stays: shape, light, textures and transparency. Settings are under "trim" in config/highways.json.
after <city>: once the city stands, trims the installed copies again, against the true edge of the pavement and the plots,
and stages them as the small release <city>-trim.
"""
from collections import defaultdict
from math import ceil, floor, hypot
from pathlib import Path
from struct import iter_unpack, pack_into, unpack_from
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
import pe_world_formats as fmt  # noqa: E402
from pe_highway_check import corridor, intruders  # noqa: E402
from pe_region_surfaces import index  # noqa: E402
from pe_settings import settings  # noqa: E402

PLANTS = ("swampplants", "swamptrees")
TRUNK = "gen_log"
ROOM = 5.
EDGE = .5  # a corner that a neighbour shares stays, and may leave this much ground over the edge of a pavement
DEEPEST = 8.  # lowering original ground further than this cuts into a hill: move the road or leave it out
UNDER, SLOPE, REST = .3, .5, 1.5  # mounds: this far below the road, rising again at this slope, after this much level ground


def source(db, place):
    keys = "name model dff dff_at dff_size col list line x y z".split()
    row = db.execute("""select i.name,i.model_id,a.path,a.byte_offset,a.stored_bytes,b.col_id,l.path,p.source_line,p.x,p.y,p.z,p.qx,p.qy,p.qz,i.raw
        from placement p join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id join asset a on a.id=b.dff_id join asset l on l.id=p.asset_id where p.id=?""", (place,)).fetchone()
    if any(row[11:14]):
        raise ValueError(f"{row[0]} is turned; only straight placements are supported")
    out = dict(zip(keys, row), raw=row[14])
    with open(ROOT/out["dff"], "rb") as f:
        f.seek(out["dff_at"])
        out["mesh"] = bytearray(f.read(out["dff_size"]))
    path, at, size, record = db.execute("select a.path,a.byte_offset,a.stored_bytes,c.record_offset from collider c join asset a on a.id=c.asset_id where c.id=?", (out["col"],)).fetchone()
    with open(ROOT/path, "rb") as f:
        f.seek(at+record)
        head = f.read(8)
        out["solid"] = bytearray(head+f.read(unpack_from("<I", head, 4)[0]))
    return out


class Mesh:
    """Places of the points and triangles inside a model file, so they can be changed where they stand."""
    def __init__(self, raw):
        self.raw = raw
        (frames, geos, atoms, _), = fmt.dff_clumps(bytes(raw))
        (version, geo), = geos
        body, flags, count, points, _, start = fmt.geometry_layout(geo, version)
        base = bytes(raw).find(bytes(body))
        if base < 0 or flags & 0x01000000:
            raise ValueError("Unsupported model layout")
        self.tris, self.count = base+start, count
        self.at, self.points = base+start+8*count+24, points
        frame = atoms[0][0] if atoms else -1
        self.shift = fmt.frame_point(frames, frame if frames else -1, (0., 0., 0.))
        if any(abs(v) > 1e-4 for v in (*(a-b-c for a, b, c in zip(fmt.frame_point(frames, frame, (1., 2., 3.)), self.shift, (1., 2., 3.))),)):
            raise ValueError("Turned model frame")
        self.lists = []
        spot = 0
        while (spot := bytes(raw).find(b"\x0e\x05\x00\x00", spot)) >= 0:  # the draw list
            size, _ = unpack_from("<2I", raw, spot+4)
            kind, groups, total = unpack_from("<3I", raw, spot+12)
            if kind == 0 and total == 3*count and 0 < groups < 64:
                p = spot+24
                for _ in range(groups):
                    n, material = unpack_from("<2I", raw, p)
                    self.lists.append((p+8, n, material))
                    p += 8+4*n
                break
            spot += 4
        if sum(n for _, n, _ in self.lists) != 3*count:
            raise ValueError("Unsupported draw list")

    def vertices(self):
        return [tuple(v+s for v, s in zip(p, self.shift)) for p in iter_unpack("<3f", self.raw[self.at:self.at+12*self.points])]

    def faces(self):
        """[(three point numbers, material, place in the draw list)]"""
        out = []
        for at, n, material in self.lists:
            row = unpack_from(f"<{n}I", self.raw, at)
            out += [(row[k:k+3], material, at+4*k) for k in range(0, n, 3)]
        return out

    def hide(self, gone):
        """gone: indexes into faces(). Their triangles shrink to a point in both lists."""
        dead = set()
        for k, (tri, _, at) in enumerate(self.faces()):
            if k in gone:
                dead.add(frozenset(tri))
                pack_into("<3I", self.raw, at, tri[0], tri[0], tri[0])
        for k in range(self.count):
            b, a, m, c = unpack_from("<4H", self.raw, self.tris+8*k)
            if frozenset((a, b, c)) in dead:
                pack_into("<4H", self.raw, self.tris+8*k, a, a, m, a)

    def lower(self, k, z):
        pack_into("<f", self.raw, self.at+12*k+8, z-self.shift[2])


class Solid:
    """The same for a collision record."""
    def __init__(self, raw):
        self.raw = raw
        self.count, = unpack_from("<H", raw, 76)
        self.vert, self.face = (4+v for v in unpack_from("<2I", raw, 96))

    def rows(self):
        return [unpack_from("<3H2B", self.raw, self.face+8*k) for k in range(self.count)]

    def vertices(self):
        top = max((i for r in self.rows() for i in r[:3]), default=-1)
        return [tuple(v/128 for v in p) for p in iter_unpack("<3h", self.raw[self.vert:self.vert+6*(top+1)])]

    def keep(self, rows):
        flags, = unpack_from("<I", self.raw, 80)
        pack_into("<I", self.raw, 80, flags & ~8)  # the groups that speed up the search no longer fit
        for k, r in enumerate(rows):
            pack_into("<3H2B", self.raw, self.face+8*k, *r)
        pack_into("<H", self.raw, 76, len(rows))
        self.count = len(rows)

    def lower(self, k, z):
        pack_into("<h", self.raw, self.vert+6*k+4, round(z*128))


def parts(points, faces, same=1.2):
    """Whole plants: faces that share points, then pieces that stand on one spot. Returns [(face numbers, centre, materials)]."""
    link = {}
    def root(v):
        while link.setdefault(v, v) != v:
            link[v] = link[link[v]]
            v = link[v]
        return v
    name = lambda i: tuple(round(v, 2) for v in points[i])
    for tri, _, _ in faces:
        a = root(name(tri[0]))
        for i in tri[1:]:
            link[root(name(i))] = a
    groups = defaultdict(list)
    for k, (tri, _, _) in enumerate(faces):
        groups[root(name(tri[0]))].append(k)
    out = []
    for rows in groups.values():
        spots = [points[i] for k in rows for i in faces[k][0]]
        c = tuple((min(p[a] for p in spots)+max(p[a] for p in spots))/2 for a in (0, 1))
        near = next((g for g in out if hypot(g[1][0]-c[0], g[1][1]-c[1]) < same), None)
        if near:
            near[0].extend(rows)
            near[2].update(faces[k][1] for k in rows)
        else:
            out.append((rows, c, {faces[k][1] for k in rows}))
    return out


class Space:
    """The room above the roads."""
    def __init__(self, rows):
        self.cells = defaultdict(list)
        for r in rows:
            self.cells[floor(r[1]/20), floor(r[2]/20)].append(r)

    def near(self, x, y, reach=1):
        i, j = floor(x/20), floor(y/20)
        rows = [r for a in range(-reach, reach+1) for b in range(-reach, reach+1) for r in self.cells.get((i+a, j+b), ())]
        return min(((hypot(r[1]-x, r[2]-y)-r[4], r[3]) for r in rows), default=None)

    def hit(self, a, b, c, low=.2):
        size = max(hypot(*(q[k]-p[k] for k in range(3))) for p, q in ((a, b), (b, c), (c, a)))
        n = max(1, min(40, ceil(size/1.2)))
        for i in range(n+1):
            for j in range(n+1-i):
                x, y, z = (p+(q-p)*i/n+(r-p)*j/n for p, q, r in zip(a, b, c))
                near = self.near(x, y)
                if near and near[0] < .5 and near[1]+low < z < near[1]+ROOM:
                    return near[1]
        return None


def clear_plants(model, space, textures):
    """Hide every plant with a face in the road space. A crown goes with the nearest trunk. Returns faces hidden."""
    mesh, o = Mesh(model["mesh"]), (model["x"], model["y"], model["z"])
    points = [tuple(a+b for a, b in zip(p, o)) for p in mesh.vertices()]
    faces = mesh.faces()
    groups = parts(points, faces)
    trunks = [g for g in groups if any(TRUNK in textures[m] for m in g[2])]
    if trunks:
        whole = {id(t): list(t[0]) for t in trunks}
        for g in groups:
            if not any(g is t for t in trunks):
                t = min(trunks, key=lambda t: hypot(t[1][0]-g[1][0], t[1][1]-g[1][1]))
                whole[id(t)] += g[0]
        groups = [(rows,) for rows in whole.values()]
    gone = set()
    for g in groups:
        if any(space.hit(*(points[i] for i in faces[k][0])) is not None for k in g[0]):
            gone |= set(g[0])
    key = lambda pts: frozenset(tuple(round(v*16) for v in p) for p in pts)
    dead = [key([tuple(v-w for v, w in zip(points[i], o)) for i in faces[k][0]]) for k in gone]
    mesh.hide(gone)
    solid = Solid(model["solid"])
    if solid.count and gone:
        spots = solid.vertices()
        centre = lambda pts: tuple(sum(p[k] for p in pts)/3 for k in range(3))
        ends = [centre([tuple(v-w for v, w in zip(points[i], o)) for i in faces[k][0]]) for k in gone]
        cells = defaultdict(list)
        for e in ends:
            cells[tuple(floor(v) for v in e)].append(e)
        def matched(r):
            c = centre([spots[i] for i in r[:3]])
            i, j, k = (floor(v) for v in c)
            return any(max(abs(a-b) for a, b in zip(c, e)) < .05 for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) for e in cells.get((i+x, j+y, k+z), ()))
        rows = [r for r in solid.rows() if not matched(r)]
        model["solid_gone"] = solid.count-len(rows)
        solid.keep(rows)
    return len(gone), len(dead)


def shared(model, names):
    """Corners of a model that a neighbour outside `names` shares: lowering one opens a gap. {(x, y, z) in whole units}, with the
    places round each, since the two are not always rounded alike."""
    from common import World
    pts = [tuple(a+b for a, b in zip(p, (model["x"], model["y"], model["z"]))) for p in Mesh(model["mesh"]).vertices()]
    box = [f(p[k] for p in pts)+d for f, d in ((min, -2), (max, 2)) for k in (0, 1)]
    world, out = World(tuple(box)), set()
    for faces in world.cells.values():
        for f in faces:
            if world.names[f[4]][0].lower() not in names:
                for p in f[:3]:
                    out |= {(floor(p[0]+i), floor(p[1]+j), floor(p[2]+k)) for i in (-.2, .2) for j in (-.2, .2) for k in (-.2, .2)}
    return out


def settle(model, space, fixed=frozenset()):
    """Lower a mound to just below the road and let it rise again beside it. Corners in `fixed` (shared) stay.
    Returns the most a point moved."""
    o, most = (model["x"], model["y"], model["z"]), 0.
    for kind in (Mesh(model["mesh"]), Solid(model["solid"])):
        faces = [t for t, _, _ in kind.faces()] if isinstance(kind, Mesh) else [r[:3] for r in kind.rows()]
        points = [list(a+b for a, b in zip(p, o)) for p in kind.vertices()]
        old = [p[2] for p in points]
        stays = [(floor(p[0]), floor(p[1]), floor(p[2])) in fixed for p in points]
        for p, stay in zip(points, stays):
            near = space.near(p[0], p[1], 2)
            if near and not stay:
                p[2] = min(p[2], near[1]-UNDER+max(0., near[0]-REST)*SLOPE)
        for _ in range(8):  # wide triangles can still cross the road between their corners
            left = 0
            for t in faces:
                z = space.hit(*(points[i] for i in t), low=-.05)
                if z is not None:
                    left += 1
                    for i in t:
                        if stays[i]:
                            continue
                        points[i][2] = min(points[i][2], max(z-UNDER, points[i][2]-1.))
            if not left:
                break
        for k, (p, z) in enumerate(zip(points, old)):
            if p[2] < z:
                kind.lower(k, p[2]-o[2])
                most = max(most, z-p[2])
    return most


def hide_inside(model, ring, low=-1e9):
    """Hide all faces and collision that lie inside an outline and above a height, such as an original bridge that ours replaces."""
    from city import inside
    o, ring, count = (model["x"], model["y"], model["z"]), [tuple(p) for p in ring], []
    within = lambda pts: all(inside(p[0]+o[0], p[1]+o[1], ring) and p[2]+o[2] >= low for p in pts)
    mesh, solid = Mesh(model["mesh"]), Solid(model["solid"])
    points = mesh.vertices()
    gone = {k for k, (tri, _, _) in enumerate(mesh.faces()) if within([points[i] for i in tri])}
    mesh.hide(gone)
    if solid.count:
        spots = solid.vertices()
        rows = [q for q in solid.rows() if not within([spots[i] for i in q[:3]])]
        count = solid.count-len(rows)
        solid.keep(rows)
    return len(gone), count or 0


def textures(raw):
    """Texture name of each material of a model."""
    from pe_terrain_material_contacts import material_textures
    (_, geos, _, _), = fmt.dff_clumps(bytes(raw))
    return [(n or "").lower() for n in material_textures(geos[0][1])]


def finish(model, number):
    """New number and name in the copy."""
    model["id"], model["title"] = number, "vt"+model["name"][-18:]
    model["solid"][8:30] = model["title"].encode("ascii").ljust(22, b"\0")
    pack_into("<H", model["solid"], 30, number & 0xffff)  # like the original, for numbers above 65535


def replaced(root, payloads, paths):
    """{original path: (our file, its bytes)} of the original lists that an earlier release already loads a copy of."""
    registered = {v.strip().upper() for v in payloads["data/gta.dat"].splitlines()}
    out = {}
    for path in paths:
        if b"IPL "+path.split("/", 1)[1].replace("/", "\\").encode().upper() in registered:
            continue
        own = (root/path).read_bytes().split(b"\n")
        rows = {f: v.split(b"\n") for f, v in payloads.items() if f.endswith(".ipl") and v[:4] != b"bnry" and v.count(b"\n")+1 == len(own)}
        same = {f: sum(a == b for a, b in zip(v, own))/len(own) for f, v in rows.items()}
        best = max(same, key=same.get, default=None)
        if best is None or same[best] < .5:
            raise ValueError(f"{path} is loaded no longer, and no copy of it was found")
        out[path] = best, payloads[best]
    return out


def lists(root, models, copies=None):
    """The original placement lists with the copies' numbers and names: {original path: new bytes}. copies: from replaced(); such a list is changed further."""
    out = {}
    for path in sorted({m["list"] for m in models}):
        lines = (copies[path][1] if path in (copies or {}) else (root/path).read_bytes()).split(b"\n")
        for m in (m for m in models if m["list"] == path):
            row = lines[m["line"]-1].split(b",")
            if path in (copies or {}) and int(row[0]) != m["model"]:
                print(m["name"], "has been changed by an earlier release and stays as it is")
                continue
            if int(row[0]) != m["model"] or row[1].strip().decode().lower() != m["name"].lower():
                raise ValueError(f"Line {m['line']} of {path} is not {m['name']}")
            row[0], row[1] = str(m["id"]).encode(), b" "+m["title"].encode()
            lines[m["line"]-1] = b",".join(row)
        out[path] = b"\n".join(lines)
    return out


def work(name, part=0, count=1):
    area = settings(ROOT, "highways")[name]
    lines = pickle.loads((ROOT/"analysis/regions"/name/"highway.pickle").read_bytes())["lines"]
    rows, trim, db = corridor(lines, ROOT, area.get("streets")), area["trim"], index(ROOT)
    names = sorted({r[0] for r in rows})
    group = {n: k % count for k, n in enumerate(names)}
    found = intruders([r for r in rows if group[r[0]] == part])
    (ROOT/"analysis/regions"/name/f"trim_found{part}.pickle").write_bytes(pickle.dumps(found, 4))


def build(name, count):
    area = settings(ROOT, "highways")[name]
    folder, trim, db = ROOT/"analysis/regions"/name, area["trim"], index(ROOT)
    rows = corridor(pickle.loads((folder/"highway.pickle").read_bytes())["lines"], ROOT, area.get("streets"))
    space, found, good, models = Space(rows), {}, True, []
    for k in range(count):
        found.update(pickle.loads((folder/f"trim_found{k}.pickle").read_bytes()))
    for title, what in trim.get("hide", {}).items():  # {original: {"ring": [[x, y], ...], "low": height}}
        place, = (v[0] for v in db.execute("select p.id from placement p join ide i on i.model_id=p.model_id where lower(i.name)=? and p.is_lod=0", (title.lower(),)))
        m = source(db, place)
        print("PASS", title, "hidden inside its outline: %d faces, %d solid" % hide_inside(m, what["ring"], what.get("low", -1e9)))
        models.append(m)
    for place, row in sorted(found.items()):
        title = row[0]
        if title in trim.get("leave", {}) or title in trim.get("hide", {}):
            continue
        plant = title.startswith(PLANTS) or title in trim.get("plants", ())
        if not plant and title not in trim.get("settle", ()):
            good = False
            print("FAIL in the road and not dealt with:", place, *row)
            continue
        m = source(db, place)
        if plant:
            hidden, _ = clear_plants(m, space, textures(m["mesh"]))
            note = f"{hidden} faces hidden, {m.get('solid_gone', 0)} solid"
            changed = hidden
        else:
            changed = settle(m, space, shared(m, {r[0].lower() for r in found.values() if r[0] in trim.get("settle", ())}))
            note = f"lowered by up to {changed:.2f}"
            if changed > DEEPEST:
                good = False
                print("FAIL", title, "would be cut into like a hill: move the road or leave it out")
        mesh = Mesh(m["mesh"])
        pts = [tuple(a+b for a, b in zip(p, (m["x"], m["y"], m["z"]))) for p in mesh.vertices()]
        left = sum(space.hit(*(pts[i] for i in t), low=.2 if plant else EDGE) is not None for t, _, _ in mesh.faces() if len(set(t)) == 3)
        good &= not left
        if left or not plant:
            print("PASS" if not left else "FAIL", title, note, "still in the road:", left)
        if changed:
            models.append(m)
    print("PASS" if good else "FAIL", len(models), "copies of", len(found), "models found in the road space")
    (folder/"trim.pickle").write_bytes(pickle.dumps(models, 4))
    return good


def paving(faces, space, step=1.):
    """Paved places outside the even width of the streets, such as wider corners: rows for Space."""
    rows = {}
    for f in faces:
        a, b, c = (p[:3] for p in f["p"])
        z0 = f.get("lift", (0, 0, 0))
        size = max(hypot(q[0]-p[0], q[1]-p[1]) for p, q in ((a, b), (b, c), (c, a)))
        n = max(1, min(60, ceil(size/step)))
        for i in range(n+1):
            for j in range(n+1-i):
                x, y, z = (p+(q-p)*i/n+(r-p)*j/n+(o or 0) for p, q, r, o in zip(a, b, c, z0 if isinstance(z0, (tuple, list)) else (0, 0, z0)))
                near = space.near(x, y)
                if near is None or near[0] > -.3:
                    rows[round(x/step), round(y/step)] = ("pavement", x, y, z, .6)
    return list(rows.values())


def plots(lots, space, step=2.):
    """The plots of a city as rows for Space, at the height of the street beside them."""
    from pe_house_plots import Plot
    rows = []
    for p in map(Plot, lots):
        x0, x1, y0, y1 = p.rect
        reach = ceil(max(abs(v) for v in p.rect)*1.5/step)
        for i in range(-reach, reach+1):
            for j in range(-reach, reach+1):
                x, y = p.x+i*step, p.y+j*step
                if p.holds(x, y):
                    near = space.near(x, y, 3)
                    if near:
                        rows.append(("plot", x, y, near[1], step*.75))
    return rows


def after(name, city):
    from pe_tile_release import installed_tiles, parent_of, stage
    area = settings(ROOT, "highways")[name]
    folder, streets = ROOT/"analysis/regions"/name, area["streets"]
    rows = corridor(pickle.loads((folder/"highway.pickle").read_bytes())["lines"], ROOT, streets)
    road = Space(rows)
    rows += paving(pickle.loads((ROOT/"analysis/regions"/streets/"roads.pickle").read_bytes())["faces"], road)
    lots = json.loads((ROOT/"analysis/regions"/city/"city.json").read_text("utf-8"))["lots"]
    paved, full = Space(rows), Space(rows+plots(lots, road))
    loaded = parent_of(ROOT)
    copies = pickle.loads((folder/"trim.pickle").read_bytes())
    where, good, models = installed_tiles(loaded[1], alone={"vt"+m["name"][-18:] for m in copies}), True, {}
    for m in copies:
        old, plant = (bytes(m["mesh"]), bytes(m["solid"])), m["name"].startswith(PLANTS) or m["name"] in area["trim"].get("plants", ())
        title = "vt"+m["name"][-18:]
        fixed = frozenset() if plant else shared(m, {c["name"].lower() for c in copies})
        # three times: lowering one corner of a wide triangle can bring its middle up to the next piece of pavement
        done = clear_plants(m, full, textures(m["mesh"]))[0] if plant else max(settle(m, paved, fixed), settle(m, paved, fixed), settle(m, paved, fixed))
        mesh = Mesh(m["mesh"])
        pts = [tuple(a+b for a, b in zip(p, (m["x"], m["y"], m["z"]))) for p in mesh.vertices()]
        left = sum((full if plant else paved).hit(*(pts[i] for i in t), low=.2 if plant else EDGE) is not None for t, _, _ in mesh.faces() if len(set(t)) == 3)
        good &= not left
        if left or (bytes(m["mesh"]), bytes(m["solid"])) != old:
            print("PASS" if not left else "FAIL", title, "faces hidden" if plant else "lowered by", round(done, 2), "still in the way:", left)
        if (bytes(m["mesh"]), bytes(m["solid"])) != old:
            finish(m, where[title]["id"])
            models[title] = dict(dff=bytes(m["mesh"]), col=bytes(m["solid"]))
    if good and models:
        (folder/"trim_after.pickle").write_bytes(pickle.dumps(copies, 4))
        package = stage(ROOT, city+"-trim", models, None, dict(title="Original swamp pieces kept off the pavement and the plots"), loaded)
        print("staged", package.name[:12], sorted(models))
    raise SystemExit(0 if good else 1)


def main():
    name = sys.argv[1]
    if len(sys.argv) > 3 and sys.argv[2] == "after":
        return after(name, sys.argv[3])
    if len(sys.argv) > 2:
        return work(name, *map(int, sys.argv[2].split("/")))
    import subprocess
    jobs = [subprocess.Popen([sys.executable, "-B", __file__, name, f"{k}/4"]) for k in range(4)]
    if any([j.wait() for j in jobs]):
        raise SystemExit(1)
    raise SystemExit(0 if build(name, 4) else 1)


if __name__ == "__main__":
    main()
