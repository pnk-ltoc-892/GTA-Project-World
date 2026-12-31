"""Package a planned region as a reversible release: models, collision, distant copies, placements.

Flat ground generated earlier is dropped where the new terrain or finished ground covers it.
Only stages a package; pe_construction_trial.py rehearses, applies and rolls back.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from math import floor, hypot
from pathlib import Path
from struct import iter_unpack, pack
import json
import pickle

import pe_world_formats as fmt
from pe_cumulative_construction import append_resources, stage_release, supersede
from pe_landmass_atlas import write
from pe_prototype_formats import bounds, dff, img
from pe_region_surfaces import index
from pe_region_terrain import LAYERS, kept as in_boxes, region_config
from pe_road_approach import active_package
from pe_texture_color import averages
from pe_world_build import digest, encoded, file_hash, load
from pe_where import game as game_folder

REACH = 250  # collision vertices must stay within 256 units of the model origin
DAY, NIGHT = {"west": 100, "south": 102}, {"west": 35}


def collision(vertices, faces, surfaces, name, ident):
    """COL3 with one surface per face; vertices already sit on the 1/128 grid."""
    points = [tuple(round(v*128) for v in p) for p in vertices]
    if any(not -32768 <= v <= 32767 for p in points for v in p) or len(faces) > 65535:
        raise ValueError(f"Collision range exceeded in {name}")
    coords = [tuple(v/128 for v in p) for p in points]
    box = bounds(coords)
    center = [(a+b)/2 for a, b in zip(box[:3], box[3:])]
    radius = max(sum((a-b)**2 for a, b in zip(p, center))**.5 for p in coords)
    body = b"".join(pack("<3h", *p) for p in points)
    body += bytes(-len(body) % 4)
    start = 116+len(body)
    tris = b"".join(pack("<3H2B", a, c, b, s, 255) for (a, b, c), s in zip(faces, surfaces))
    return (pack("<4sI22sH10f", b"COL3", 112+len(body)+len(tris), name.encode("ascii"), ident & 0xffff, *box, *center, radius)
            + pack("<HHHBx7I3I", 0, 0, len(faces), 0, 2, 0, 0, 0, 116, start, 0, 0, 0, 0)+body+tris)


def neighbour_looks(root, plan):
    """Average ground colour of the finished models along the rim: texture times vertex colour."""
    db = index(root)
    textures, looks = {}, {}
    def palette(stem):
        if stem not in textures:
            row = db.execute("select path,byte_offset,stored_bytes from asset where stem=? and member like '%.txd' order by priority desc", (stem,)).fetchone()
            textures[stem] = {}
            if row:
                with (root/row[0]).open("rb") as handle:
                    handle.seek(row[1] or 0)
                    textures[stem] = {n: c for n, _, _, c in averages(handle.read(row[2]))}
        return textures[stem]
    for owner in {o for o in plan["owners"].values() if isinstance(o, int)}:
        path, offset, size, txd = db.execute("""select a.path,a.byte_offset,a.stored_bytes,i.txd from placement p
            join model_binding b on b.id=p.binding_id join asset a on a.id=b.dff_id join ide i on i.id=b.ide_id where p.id=?""", (owner,)).fetchone()
        with (root/path).open("rb") as handle:
            handle.seek(offset or 0)
            raw = handle.read(size)
        colors = palette(txd.lower())
        day, night, weight = [0.]*3, [0.]*3, 0
        for _, geos, _, _ in fmt.dff_clumps(raw):
            for version, g in geos:
                body, flags, count, verts, _, start = fmt.geometry_layout(g, version)
                if not flags & 8 or flags & 0x01000000:
                    continue
                at = 16 if fmt.rw_version(version) >= 0x34000 else 28
                names = [fmt.name(fmt.child(fmt.child(m, 6), 2)).lower() if fmt.child(m, 6) else "" for t, _, m in fmt.chunks(fmt.child(g, 8)) if t == 7]
                dark = next((bytes(e)[4:] for t, _, e in fmt.chunks(fmt.child(g, 3)) if t == 0x253f2f9 and len(e) >= 4+4*verts), None)
                for _, a, m, _ in iter_unpack("<4H", body[start:start+8*count]):
                    if m < len(names) and "grass" in names[m] and names[m] in colors:
                        for c in range(3):
                            day[c] += body[at+4*a+c]*colors[names[m]][c]
                            night[c] += (dark[4*a+c] if dark else body[at+4*a+c]*.3)*colors[names[m]][c]
                        weight += 1
        if weight > 20:
            looks[owner] = [v/weight for v in day], [v/weight for v in night]
    return looks, palette


class Lighting:
    reach = 160

    def __init__(self, root, plan, recipe):
        looks, palette = neighbour_looks(root, plan)
        self.average = palette(recipe["dictionary"])
        self.materials = recipe["materials"]
        self.cells = defaultdict(list)
        # A quarter of the rim points is plenty for a soft colour blend.
        for p, owner in sorted(plan["owners"].items(), key=lambda row: row[0])[::4]:
            if owner in looks:
                self.cells[floor(p[0]/self.reach), floor(p[1]/self.reach)].append((*p, looks[owner]))
        self.count = len(looks)
        self.cache = {}

    def near(self, x, y):
        key = x, y
        if key not in self.cache:
            i, j = floor(x/self.reach), floor(y/self.reach)
            total, target, closest = 0., [0.]*6, self.reach
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    for px, py, look in self.cells.get((i+a, j+b), ()):
                        d = hypot(px-x, py-y)
                        if d < self.reach:
                            w = 1/(d+4)**2
                            total += w
                            closest = min(closest, d)
                            for c in range(6):
                                target[c] += w*look[c//3][c % 3]
            self.cache[key] = ([v/total for v in target] if total else None, 1-closest/self.reach)
        return self.cache[key]

    def color(self, x, y, cover, texture):
        settings = self.materials[cover]
        if "tint" in settings:  # the surroundings' own average light
            return tuple((*settings["tint"][half], 255) for half in (0, 1))
        plain = [settings.get("day", DAY.get(cover, 112))]*3, [settings.get("night", NIGHT.get(cover, 10))]*3
        target, weight = self.near(x, y)
        if target is None or cover not in ("west", "south", "east") and not settings.get("match"):
            return tuple((*c, 255) for c in plain)
        rows = []
        for half in (0, 1):
            row = []
            for c in range(3):
                wanted = target[3*half+c]/max(20, self.average[texture][c])
                wanted = max(.55*plain[half][c], min((1.9 if half == 0 else 4)*plain[half][c], wanted))
                row.append(max(0, min(255, round(plain[half][c]*(1-weight)+wanted*weight))))
            rows.append((*row, 255))
        return tuple(rows)


def extent(plan, faces):
    points = [plan["points"][i] for n in faces for i in plan["triangles"][n]]
    return [(min(p[c] for p in points), max(p[c] for p in points)) for c in (0, 1, 2)]


def tiles(plan, size):
    groups = defaultdict(list)
    for n, t in enumerate(plan["triangles"]):
        x, y = (sum(plan["points"][i][c] for i in t)/3 for c in (0, 1))
        groups[floor(x/size), floor(y/size)].append(n)
    # Join small leftovers to a neighbour instead of spending a model on them.
    for key in sorted(groups, key=lambda k: (len(groups[k]), k)):
        if len(groups[key]) < 60:
            around = [(key[0]+a, key[1]+b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (key[0]+a, key[1]+b) in groups]
            around = [k for k in around if max(b-a for a, b in extent(plan, groups[k]+groups[key])) < 2*REACH]
            if around:
                groups[max(around, key=lambda k: (len(groups[k]), k))] += groups.pop(key)
    return dict(sorted(groups.items()))


def tile_model(plan, faces, origin, recipe, light, title, distant, near, far):
    """One ground tile: near model, distant copy and collision, from the plan's faces with these numbers."""
    order = plan.get("order", LAYERS)
    lookup, vertices, uv, day, night = {}, [], [], [], []
    drawn = []  # (pass, layer, face): solid bases first, then layers that fade over them
    solid_lookup, solid, solid_faces, surfaces = {}, [], [], []
    for n in faces:
        corners = plan["triangles"][n]
        for depth, cover in enumerate(plan["stacks"][n]):
            material = recipe["materials"][cover]
            shift = [round(o/material["uv"]) for o in origin[:2]]
            row = []
            for i in corners:
                x, y, z = plan["points"][i][:3]
                alpha = round(255*plan["weights"][i].get(cover, 0)) if depth else 255
                if (i, cover, alpha) not in lookup:
                    lookup[i, cover, alpha] = len(vertices)
                    vertices.append((x-origin[0], y-origin[1], z-origin[2]))
                    uv.append((x/material["uv"]-shift[0], y/material["uv"]-shift[1]))
                    a, b = light.color(x, y, cover, material["texture"])
                    day.append((*a[:3], alpha))
                    night.append((*b[:3], alpha))
                row.append(lookup[i, cover, alpha])
            drawn.append((min(depth, 1), order.index(cover), tuple(row)))
        hard = []
        for i in corners:
            if i not in solid_lookup:
                solid_lookup[i] = len(solid)
                solid.append(tuple(p-o for p, o in zip(plan["points"][i][:3], origin)))
            hard.append(solid_lookup[i])
        solid_faces.append(tuple(hard))
        surfaces.append(recipe["materials"][plan["cover"][n]]["surface"])
    passes = sorted({d[:2] for d in drawn})
    drawn.sort(key=lambda d: d[:2])
    triangles, assigned = [d[2] for d in drawn], [passes.index(d[:2]) for d in drawn]
    textures = tuple(recipe["materials"][order[layer]]["texture"] for _, layer in passes)
    make = lambda label: dff(vertices, triangles, uv, textures, label, face_materials=assigned, colors=(day, night))
    return dict(name=title, id=near, lod=distant, lod_id=far, origin=origin, dictionary=recipe["dictionary"], faces=len(faces), dff=make(title), lod_dff=make(distant),
                col=collision(solid, solid_faces, surfaces, title, near))


def models(root, name, plan, region, recipe, stem=None, taken=()):
    light = Lighting(root, plan, recipe)
    if missing := {m["texture"] for m in recipe["materials"].values()}-set(light.average):
        raise ValueError(f"Textures missing from {recipe['dictionary']}: {missing}")
    used = {r[0] for t in ("ide", "placement") for r in index(root).execute(f"select distinct model_id from {t}")}
    low, high = region["model_ids"]
    taken = set(taken)
    for path in (game_folder(root)/"data").glob("pe*/*.ide"):
        taken |= {r[2] for r in fmt.ide(path.read_bytes(), lambda *a: None)}
    free = (i for i in range(low, high+1) if i not in used and i not in taken)
    result = []
    stem = stem or "".join(p[:3] for p in name.split("-"))
    for number, (key, faces) in enumerate(tiles(plan, recipe["tile"]).items()):
        origin = tuple(round((a+b)/2) for a, b in extent(plan, faces))
        near, far = next(free), next(free)
        result.append(dict(tile_model(plan, faces, origin, recipe, light, f"{stem}{number:03}", f"lod{stem}{number:03}", near, far), key=key))
    stems = {m[k] for m in result for k in ("name", "lod")}
    marks = ",".join("?"*len(stems))
    if index(root).execute(f"select 1 from asset where lower(stem) in ({marks}) limit 1", tuple(stems)).fetchone():
        raise ValueError("A generated model name is already used by the game")
    return result, light.count


def resources(built, recipe, tag):
    """One archive, one definition file, one placement file."""
    entries, groups = [], defaultdict(list)
    for m in built:
        entries += [(m["name"]+".dff", m["dff"]), (m["lod"]+".dff", m["lod_dff"])]
        groups[m["key"][0]//3, m["key"][1]//3].append(m)
    for n, (_, items) in enumerate(sorted(groups.items())):
        entries.append((f"{tag}{n:02}.col", b"".join(m["col"] for m in items)))
    near, far = recipe["draw"]
    rows = [f"{m['id']}, {m['name']}, {m['dictionary']}, {near}, 0" for m in built]
    rows += [f"{m['lod_id']}, {m['lod']}, {m['dictionary']}, {far}, 0" for m in built]
    ide = "\r\n".join(["objs", *rows, "end", ""]).encode("ascii")
    def line(ident, title, at, lod):
        return f"{ident}, {title}, 0, {at[0]:.6f}, {at[1]:.6f}, {at[2]:.6f}, 0, 0, 0, 1, {lod}"
    count = len(built)
    lines = [line(m["id"], m["name"], m["origin"], count+n) for n, m in enumerate(built)]
    lines += [line(m["lod_id"], m["lod"], m["origin"], -1) for m in built]
    ipl = "\r\n".join(["inst", *lines, "end", ""]).encode("ascii")
    return {"r.img": img(entries), "r.ide": ide, "r.ipl": ipl}


def without_flat_ground(root, parent, plan, box, before=None):
    """Interior placement files minus the pieces this region replaces or that lie under finished ground."""
    from pe_interior_terrain import ledger_cells, piece_key, placement_key
    payloads, layer = before or (parent.payloads, parent.manifest["coverage"]["interiors"])
    step, (ox, oy) = plan["step"], plan["origin"]
    def state(x, y):
        k = round((x-ox)/step), round((y-oy)/step)
        return "new" if k in plan["domain"] else "done" if k in plan["top"] else "open"
    kept, removed = {}, {}
    for path in layer["files"]:
        if path not in payloads:
            continue
        data = payloads[path]
        if path.endswith(".ipl"):
            lines, gone = [], 0
            for text in data.decode("ascii").splitlines():
                parts = text.split(",")
                if len(parts) == 11:
                    x, y = float(parts[3]), float(parts[4])
                    if box[0] < x < box[2] and box[1] < y < box[3] and not in_boxes(plan.get("keep", ()), x, y) and (floor(x/62.5), floor(y/62.5)) not in plan.get("keep_cells", ()):
                        key = placement_key(x, y)
                        half = 31.25 if isinstance(key, int) else 15.625
                        seen = {state(x+a*half*.9, y+b*half*.9) for a in (-1, -.33, .33, 1) for b in (-1, -.33, .33, 1)}
                        if "new" in seen or seen == {"done"}:
                            removed[key] = "replaced" if "new" in seen else "buried"
                            gone += 1
                            continue
                lines.append(text)
            if gone:
                if not any(len(t.split(",")) == 11 for t in lines):
                    continue
                data = ("\r\n".join(lines)+"\r\n").encode("ascii")
        kept[path] = data
    _, owners = ledger_cells(root/"analysis/regional_terrain_ledger.geojson")
    layer = json.loads(json.dumps(layer))
    for key in removed:
        cell, slot = piece_key(key)
        for field in ["cells_by_region"]+(["quarter_pieces_by_region"] if slot is not None else []):
            if str(owners[cell]) in layer[field]:
                layer[field][str(owners[cell])] -= 1
        layer["area_xy"] -= 62.5**2/(4 if slot is not None else 1)
    layer["placements"] -= len(removed)
    layer["replaced_by_regions"] = sorted({*layer.get("replaced_by_regions", []), *map(str, removed)})
    return kept, layer, Counter(removed.values())


def stage(root, name):
    analysis = root/"analysis"
    region, recipe = region_config(root, name)
    folder = analysis/"regions"/name
    with (folder/"plan.pickle").open("rb") as handle:
        plan = pickle.load(handle)
    pointer = load(analysis/"active_construction_receipt.json")
    parent = active_package(root, analysis/"phase9c_construction_batch", pointer["manifest_sha256"])
    if name in parent.manifest["coverage"].get("regions", {}).get("built", {}):
        raise ValueError("This region is already installed; roll it back before staging it again")
    built, matched = models(root, name, plan, region, recipe)
    revision = digest(encoded([parent.checksum, name, region, recipe, [digest(m["dff"]+m["col"]) for m in built]]))
    new = resources(built, recipe, "pr"+revision[:8])
    grown_plants = None
    if region.get("wetland"):
        from pe_wetland import planted
        taken = {r[2] for path in (game_folder(root)/"data").glob("pe*/*.ide") for r in fmt.ide(path.read_bytes(), lambda *a: None)}
        taken |= {m[n] for m in built for n in ("id", "lod_id")}
        extra, grown_plants = planted(root, name, plan, region, taken, collision)
        revision = digest(encoded([revision, digest(b"".join(extra[k] for k in sorted(extra)))]))
        new.update(extra)
    interiors, layer, removed = without_flat_ground(root, parent, plan, region["box"])
    previous = parent.manifest["coverage"]
    assets = {p: digest(v) for p, v in parent.payloads.items() if p not in ("data/gta.dat", "data/water.dat")}
    old = previous.get("regions", {}).get("files", [])
    files = {}
    append_resources(files, {p: parent.payloads[p] for p in assets if p not in previous["interiors"]["files"] and p not in old}, revision)
    grown = append_resources(files, {p: parent.payloads[p] for p in old}, revision)
    grown += append_resources(files, new, revision)
    layer["files"] = append_resources(files, interiors, revision)
    before = parent.payloads["data/gta.dat"]
    files["data/gta.dat"] = supersede(before, assets, files)
    baseline = json.loads(parent.baseline)
    baseline["parent_release"] = dict(manifest=parent.checksum, revision=parent.manifest["world_revision"], resources=assets)
    record = dict(title=region["title"], tiles=len(built), triangles=sum(m["faces"] for m in built), land_xy=len(plan["land"])*plan["step"]**2,
                  model_ids=[min(m["id"] for m in built), max(m["lod_id"] for m in built)], removed=dict(removed),
                  plan=file_hash(folder/"plan.pickle"))
    if grown_plants:
        record["wetland"] = grown_plants
    done = {**previous.get("regions", {}).get("built", {}), name: record}
    coverage = dict(previous, previous=parent.checksum, parent_receipt=pointer["receipt"], batch="region-"+revision[:12],
                    interiors=layer, regions=dict(files=grown, built=done))
    package = stage_release(root, folder/"release"/revision[:12], game_folder(analysis.parent), revision, coverage, encoded(baseline), before, files)
    write(folder/"staged.json", encoded(dict(package=package.relative_to(root).as_posix(), manifest=package.name, parent=parent.checksum, **record)))
    print(json.dumps(dict(record, matched_neighbours=matched, archive_mb=round(len(new["r.img"])/2**20, 1), files=len(files))))
    return package


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("region")
    print(stage(Path(__file__).resolve().parents[1], parser.parse_args().region))
