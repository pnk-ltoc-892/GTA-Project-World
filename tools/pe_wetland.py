"""Plant wetland with the original swamp's own reeds and trees, set on new ground one by one.

The original plants are modelled in large patches shaped to their own ground, so each plant is copied out
of its patch and stood on the planned surface. Whole compact trees are placed as the game's own models.
pe_region_release.py calls planted() for regions with "wetland" in their settings.
"""
from collections import defaultdict
from math import cos, floor, hypot, pi, sin
from pathlib import Path
from random import Random
from struct import iter_unpack, unpack_from
import pickle

import pe_world_formats as fmt
from pe_prototype_formats import dff, img
from pe_region_surfaces import index

TREES = ("swamptrees1", "swamptrees29", "swamptrees51")  # single trees about 43 wide and 55 tall
FLAGS = 2097156  # as the original plants: drawn late with transparency, visible from both sides


def is_wetland(color):
    """The pause map's darkest green."""
    r, g, b = color[:3]
    return r < 30 and g > r+25 and g < 85 and b < 40


def in_boxes(boxes, x, y):
    return any(a <= x <= c and b <= y <= d for a, b, c, d in boxes)


def belongs(rule, color, x, y):
    """Whether a region's wetland settings claim a point: by colour, by place, or lighter green in the named places."""
    r, g, b = color[:3]
    return (is_wetland(color) or in_boxes(rule.get("boxes", ()), x, y)
            or in_boxes(rule.get("greens", ()), x, y) and r < 85 and g > r+25 and b < 70)


def true_materials(g, triangles):
    """Triangles and texture names from the draw list, for models whose triangle list names one material although several are drawn.

    Vice City's converted models are like that: read plainly, a street is pavement all over."""
    from pe_terrain_material_contacts import draw_faces, draw_mesh, material_textures
    if len({m for _, _, m, _ in triangles}) != 1 or draw_mesh(g) is None or unpack_from("<3I", draw_mesh(g))[1] < 2:
        return None
    try:
        names = [(t or "").lower() for t in material_textures(g)]
        return list(draw_faces(g, triangles, names)), names
    except ValueError:
        return None


def raw_faces(data):
    """Triangles as three (x, y, z, u, v, day, night) corners with their texture name."""
    for frames, geos, atoms, _ in fmt.dff_clumps(data):
        for frame, mesh in atoms or [(-1, 0)]:
            version, g = geos[mesh]
            body, flags, count, verts, _, start = fmt.geometry_layout(g, version)
            at = 16 if fmt.rw_version(version) >= 0x34000 else 28
            uv = at+(4*verts if flags & 8 else 0)
            names = [fmt.name(fmt.child(fmt.child(m, 6), 2)).lower() if fmt.child(m, 6) else "" for t, _, m in fmt.chunks(fmt.child(g, 8)) if t == 7]
            dark = next((bytes(e)[4:] for t, _, e in fmt.chunks(fmt.child(g, 3)) if t == 0x253f2f9 and len(e) >= 4+4*verts), None)
            points = [fmt.frame_point(frames, frame if frames else -1, p) for p in fmt.geometry(g, version)[0]]
            def corner(i):
                day = tuple(body[at+4*i:at+4*i+4]) if flags & 8 else (110, 110, 110, 255)
                night = tuple(dark[4*i:4*i+4]) if dark else tuple(v//3 for v in day[:3])+(255,)
                return (*points[i], *unpack_from("<2f", body, uv+8*i), day, night)
            triangles = list(iter_unpack("<4H", body[start:start+8*count]))
            better = true_materials(g, triangles)
            if better:
                triangles, names = better
            for b, a, m, c in triangles:
                yield (corner(a), corner(b), corner(c)), names[m]


def library(root):
    """Every separate plant in the original patches: faces around its own foot."""
    saved = root/"analysis/regions/wetland_plants.pickle"
    if saved.exists():
        return pickle.loads(saved.read_bytes())
    plants = []
    for path, offset, size in index(root).execute("""select distinct a.path,a.byte_offset,a.stored_bytes from ide i join model_binding b on b.ide_id=i.id
            join asset a on a.id=b.dff_id where i.name like 'swampplants%' order by a.byte_offset""").fetchall():
        with (root/path).open("rb") as handle:
            handle.seek(offset or 0)
            faces = list(raw_faces(handle.read(size)))
        parent = {}
        def top(k):
            while parent[k] != k:
                parent[k] = parent[parent[k]]
                k = parent[k]
            return k
        for f, _ in faces:
            keys = [tuple(round(v, 1) for v in p[:3]) for p in f]
            for k in keys:
                parent.setdefault(k, k)
            parent[top(keys[1])] = parent[top(keys[2])] = top(keys[0])
        sheets = defaultdict(list)
        for f, name in faces:
            sheets[top(tuple(round(v, 1) for v in f[0][:3]))].append((f, name))
        groups = []  # crossed sheets around the same middle are one plant
        for sheet in sheets.values():
            xs, ys = [p[0] for f, _ in sheet for p in f], [p[1] for f, _ in sheet for p in f]
            x, y = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
            near = next((g for g in groups if hypot(g[0]-x, g[1]-y) < 2.5), None)
            if near:
                near[2].extend(sheet)
            else:
                groups.append((x, y, list(sheet)))
        for x, y, sheet in groups:
            z = min(p[2] for f, _ in sheet for p in f)
            if 2 <= len(sheet) <= 16:
                plants.append([(tuple((p[0]-x, p[1]-y, p[2]-z, *p[3:]) for p in f), name) for f, name in sheet])
    saved.write_bytes(pickle.dumps(plants))
    return plants


def spots(root, plan, region):
    """Where plants and trees stand: on wetland colour, off roads, above the water."""
    from pe_region_terrain import PauseMap
    pause, rule, random = PauseMap(root), region["wetland"], Random(region["seed"])
    (ox, oy), step, z = plan["origin"], plan["step"], plan["z"]
    def wet(x, y):
        return belongs(rule, pause.color(x, y), x, y)
    land = [k for k in sorted(plan["land"]) if z[k] > .35 and wet(ox+k[0]*step, oy+k[1]*step)]
    def height(x, y):
        a, b = (x-ox)/step, (y-oy)/step
        i, j = floor(a), floor(b)
        a, b = a-i, b-j
        corners = [z.get(k) for k in ((i, j), (i+1, j), (i, j+1), (i+1, j+1))]
        if None in corners:
            return None
        p, q, r, s = corners
        return min(p*(1-a)*(1-b)+q*a*(1-b)+r*(1-a)*b+s*a*b, p+3)
    def clear(x, y, reach):
        return not any(pause.route(x+reach*cos(t*pi/4), y+reach*sin(t*pi/4)) for t in range(8)) and not pause.route(x, y)
    out = {}
    for name, per_km2, reach, apart in (("trees", rule["trees"], 26, 34), ("plants", rule["plants"], 11, 5)):
        want, found = round(len(land)*step*step/1e6*per_km2), []
        used = defaultdict(list)
        for _ in range(want*6):
            if len(found) >= want or not land:
                break
            k = random.choice(land)
            x, y = ox+(k[0]+random.uniform(-.5, .5))*step, oy+(k[1]+random.uniform(-.5, .5))*step
            h, cell = height(x, y), (floor(x/apart), floor(y/apart))
            if h is None or h < .3 or not clear(x, y, reach):
                continue
            if any(hypot(x-a, y-b) < apart for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in used[cell[0]+i, cell[1]+j]):
                continue
            used[cell].append((x, y))
            found.append((x, y, h))
        out[name] = found
    return out, len(land)*step*step/1e6, random


def planted(root, name, plan, region, taken, collision):
    """Archive, definition and placement files for a region's wetland, and what they hold."""
    db, (found, area, random) = index(root), spots(root, plan, region)
    shelf = library(root)
    used = {r[0] for t in ("ide", "placement") for r in db.execute(f"select distinct model_id from {t}")} | set(taken)
    low, high = region["wetland"]["model_ids"]
    free = (i for i in range(low, high+1) if i not in used)
    tiles = defaultdict(list)
    for x, y, h in found["plants"]:
        tiles[floor(x/250), floor(y/250)].append((x, y, h))
    entries, cols, near_rows, far_rows, near_spots, far_spots, count = [], [], [], [], [], [], 0
    tag = "wl"+"".join(p[:2] for p in name.split("-"))
    for n, (_, items) in enumerate(sorted(tiles.items())):
        origin = tuple(round(sum(p[c] for p in items)/len(items)) for c in (0, 1, 2))
        points, uv, day, night, faces, mats, names = [], [], [], [], [], [], []
        for x, y, h in items:
            plant, turn, size = random.choice(shelf), random.uniform(0, 2*pi), random.uniform(.85, 1.15)
            c, s = cos(turn), sin(turn)
            for corners, texture in plant:
                if texture not in names:
                    names.append(texture)
                first = len(points)
                for px, py, pz, u, v, a, b in corners:
                    points.append((x-origin[0]+size*(px*c-py*s), y-origin[1]+size*(px*s+py*c), h-origin[2]-.25+size*pz))
                    uv.append((u, v))
                    day.append(a)
                    night.append(b)
                faces.append((first, first+1, first+2))
                mats.append(names.index(texture))
            count += 1
        order = sorted(range(len(faces)), key=lambda i: mats[i])
        faces, mats = [faces[i] for i in order], [mats[i] for i in order]
        title, distant, ident, far = f"{tag}{n:03}", f"lod{tag}{n:03}", next(free), next(free)
        make = lambda label: dff(points, faces, uv, tuple(names), label, face_materials=mats, colors=(day, night))
        entries += [(title+".dff", make(title)), (distant+".dff", make(distant))]
        # Plants can be walked through; one hidden sliver below ground gives the model its bounds.
        deep = min(p[2] for p in points)
        cols.append(collision([tuple(p) for p in points]+[(0, 0, deep-1), (.25, 0, deep-1), (0, .25, deep-1)],
                              [(len(points), len(points)+1, len(points)+2)], [region["wetland"]["surface"]], title, ident))
        near_rows.append(f"{ident}, {title}, leo_gen, 299, {FLAGS}")
        far_rows.append(f"{far}, {distant}, leo_gen, 1299, {FLAGS}")
        near_spots.append((ident, title, origin, 0.))
        far_spots.append((far, distant, origin, 0.))
    entries.append((f"{tag}.col", b"".join(cols)))
    stock = {n: i for n, i in db.execute("select name,model_id from ide where name like '%swamptrees%'")}
    for x, y, h in found["trees"]:
        title, turn = random.choice(TREES), random.uniform(0, 2*pi)
        at = x, y, h+27.5-1.2  # the foot of these models is 27.5 below their middle
        near_spots.append((stock[title], title, at, turn))
        far_spots.append((stock["lod"+title], "lod"+title, at, turn))
    size = len(near_spots)
    def line(row, lod):
        ident, title, at, turn = row
        return f"{ident}, {title}, 0, {at[0]:.6f}, {at[1]:.6f}, {at[2]:.6f}, 0, 0, {-sin(turn/2):.6f}, {cos(turn/2):.6f}, {lod}"
    lines = [line(r, size+n) for n, r in enumerate(near_spots)]+[line(r, -1) for r in far_spots]
    text = lambda *rows: "\r\n".join([*rows, "end", ""]).encode("ascii")
    files = {"w.img": img(entries), "w.ide": text("objs", *near_rows, *far_rows), "w.ipl": text("inst", *lines)}
    return files, dict(km2=round(area, 2), plants=count, trees=len(found["trees"]), models=2*len(tiles))
