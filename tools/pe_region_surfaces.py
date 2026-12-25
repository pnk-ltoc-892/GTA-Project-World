"""Decode finished ground around a region: surfaces, exposed edges, water and road nodes.

Only reads the source index, the original archives and the installed construction package.
"""
from collections import defaultdict
from math import floor, hypot
from pathlib import Path
from struct import iter_unpack
import json
import sqlite3

import pe_world_formats as fmt

GROUND = ("terrain", "road", "bridge")


class Bins:
    """Triangles indexed by XY cell, for height lookups."""
    def __init__(self, size=25):
        self.size, self.cells = size, defaultdict(list)

    def add(self, face, owner=None):
        xs, ys = [p[0] for p in face], [p[1] for p in face]
        s = self.size
        for i in range(floor(min(xs)/s), floor(max(xs)/s)+1):
            for j in range(floor(min(ys)/s), floor(max(ys)/s)+1):
                self.cells[i, j].append((face, owner))

    def heights(self, x, y):
        for (a, b, c), owner in self.cells.get((floor(x/self.size), floor(y/self.size)), ()):
            d = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if abs(d) < 1e-7:
                continue
            u = ((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/d
            v = ((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/d
            if u >= -1e-5 and v >= -1e-5 and u+v <= 1.00001:
                yield a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]), owner


def index(root):
    return sqlite3.connect((Path(root).resolve()/"analysis/project_eagle_world.sqlite").as_uri()+"?mode=ro", uri=True)


def world_faces(data, origin, quat):
    """Yield upward world-space triangles grouped by geometry, sharing vertex tuples."""
    for frames, geos, atoms, _ in fmt.dff_clumps(data):
        for frame, mesh in atoms or [(-1, 0)]:
            version, g = geos[mesh]
            body, flags, count, _, _, start = fmt.geometry_layout(g, version)
            if flags & 0x01000000 or start+8*count > len(body):
                raise fmt.FormatError("unsupported face layout")
            points = [tuple(fmt.transform(fmt.frame_point(frames, frame if frames else -1, p), origin, quat))
                      for p in fmt.geometry(g, version)[0]]
            for b, a, _, c in iter_unpack("<4H", body[start:start+8*count]):
                yield points[a], points[b], points[c]


def upward(face, minimum=.25):
    a, b, c = face
    u, v = [tuple(q-p for p, q in zip(a, k)) for k in (b, c)]
    n = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
    size = hypot(*n)
    return size > 1e-6 and n[2]/size > minimum


def ground_sheet(faces):
    """Recognise ground by shape: the index files many grass sheets under vegetation."""
    points = [p for f in faces for p in f]
    hull = fmt.convex_hull({(round(p[0], 1), round(p[1], 1)) for p in points})
    base = sum(a[0]*b[1]-a[1]*b[0] for a, b in zip(hull, hull[1:]+hull[:1]))/2
    top = sum((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]) for a, b, c in faces if upward((a, b, c)))/2
    return base > 400 and top > .12*base and top < 1.6*base


def finished_faces(root, box, minimum_span=45):
    """Original ground-like surfaces touching the box: [(placement id, category, faces)]."""
    db, files, result, failed = index(root), {}, [], []
    x, y, u, v = box
    rows = db.execute("""select p.id,p.category,p.authored_name,p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,
        a.path,a.byte_offset,a.stored_bytes,s.maxx-s.minx,s.maxy-s.miny
        from placement p join model_binding b on b.id=p.binding_id join asset a on a.id=b.dff_id
        join placement_spatial s on s.id=p.id where p.interior=0 and p.is_lod=0
        and lower(coalesce(p.authored_name,'')) not like 'lod%'
        and s.maxx>=? and s.minx<=? and s.maxy>=? and s.miny<=?
        and p.category!='building'""", (x, u, y, v)).fetchall()
    for pid, kind, name, px, py, pz, a, b, c, d, flags, path, offset, size, w, h in rows:
        if kind not in GROUND and max(w, h) < minimum_span:
            continue
        try:
            if path not in files:
                files[path] = open(Path(root)/path, "rb")
            handle = files[path]
            handle.seek(offset or 0)
            faces = list(world_faces(handle.read(size), (px, py, pz), fmt.instance_rotation((a, b, c, d), flags or 0)))
        except (fmt.FormatError, IndexError, ValueError) as error:
            failed.append((pid, name, str(error)))
            continue
        if kind not in GROUND and not ground_sheet(faces):
            continue
        result.append((pid, kind, name, faces))
    for handle in files.values():
        handle.close()
    return result, failed


def water_polygons(root, box):
    """Original water near a box, plus the pieces added by regions (pe_water_release.py)."""
    x, y, u, v = box
    found = [json.loads(r[0]) for r in index(root).execute(
        "select polygon from water where maxx>=? and minx<=? and maxy>=? and miny<=?", (x, u, y, v))]
    for region in json.loads((Path(root)/"config/regions.json").read_text("utf-8")).values():
        found += [[[a, b, 0.], [c, b, 0.], [c, d, 0.], [a, d, 0.]] for a, b, c, d in region.get("water", ())
                  if c >= x and a <= u and d >= y and b <= v]
    return found


def exposed_edges(models, bins, offset=.6):
    """Edges with finished ground on one side and nothing on the other."""
    found = []
    for pid, kind, name, faces in models:
        uses = defaultdict(list)
        ups = [f for f in faces if upward(f)]
        for f in ups:
            for a, b in zip(f, (*f[1:], f[0])):
                key = tuple(sorted((tuple(round(q, 2) for q in a), tuple(round(q, 2) for q in b))))
                uses[key].append((a, b))
        for sides in uses.values():
            if len(sides) != 1:
                continue
            a, b = sides[0]
            length = hypot(b[0]-a[0], b[1]-a[1])
            if length < .02:
                continue
            nx, ny = (b[1]-a[1])/length, -(b[0]-a[0])/length  # outside of a counter-clockwise face
            n = max(1, min(8, round(length/12)))
            open_sides = 0
            for k in range(n):
                t = (k+.5)/n
                p = [a[i]+t*(b[i]-a[i]) for i in range(3)]
                near = [z for z, _ in bins.heights(p[0]+nx*offset, p[1]+ny*offset)]
                open_sides += not near
            if open_sides*2 > n:
                found.append((a, b, pid, kind))
    return found
