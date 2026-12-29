"""Shared readers for the road and rail study. Reads the original game only; writes only to data/road-network."""
from collections import defaultdict
from functools import lru_cache
from math import floor, hypot
from pathlib import Path
from struct import iter_unpack, unpack_from
import json
import os
import pickle
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools"))
import pe_world_formats as fmt  # noqa: E402
from pe_region_surfaces import index  # noqa: E402
from pe_terrain_material_contacts import draw_faces, material_textures  # noqa: E402

DATA = Path(os.environ.get("ROAD_SURVEY_DATA") or ROOT/"data/road-network")
CACHE = DATA/"cache"
PATHS = ROOT/"game/S&S/Cdimages/default/paths.img"
NAMES = {1: "Los Santos", 2: "San Fierro", 3: "Las Venturas", 4: "SA desert", 5: "Liberty City", 6: "Vice City", 7: "Rose City",
         8: "Carcer City", 9: "Cheyenne/Frostwater", 10: "Independence", 11: "Jackalope", 12: "Cottonmouth", 13: "Upstate Liberty",
         14: "Bullworth", 15: "Rose City countryside", 22: "Redland 02", 23: "Redland 03", 24: "Redland 04", 25: "Redland 05",
         26: "Redland 06", 27: "Redland 07", 28: "Redland 08"}
CITIES = {"Los Santos", "San Fierro", "Las Venturas", "Liberty City", "Vice City", "Rose City", "Carcer City", "Jackalope", "Cottonmouth", "Independence"}


@lru_cache(None)
def zones():
    rows = index(ROOT).execute("select region,minx,miny,maxx,maxy from zone where type=3 and region is not null order by region").fetchall()
    return [r for r in rows if r[0] in NAMES]


@lru_cache(None)
def _place(i, j):
    x, y = i*25+12.5, j*25+12.5
    for r, a, b, c, d in zones():
        if a <= x <= c and b <= y <= d:
            return NAMES[r]
    return "SA countryside" if -3100 < x < 3000 and -3100 < y < 3100 else "Unzoned"


def place(x, y):
    return _place(floor(x/25), floor(y/25))


def save(name, value):
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA/name).write_text(json.dumps(value, indent=1, ensure_ascii=False), "utf-8", newline="\n")


def load(name):
    return json.loads((DATA/name).read_text("utf-8"))


def cached(name, make):
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE/name
    if path.exists():
        return pickle.loads(path.read_bytes())
    value = make()
    temp = path.with_suffix(f".{os.getpid()}.tmp")
    temp.write_bytes(pickle.dumps(value, 4))
    os.replace(temp, path)
    return value


def _network():
    """Traffic and pedestrian points: nodes {id: (kind, x, y, z, flags, width)}, links {id: [(id, left, right, length, light)]}.

    Lane counts are as seen going from the first point to the second: (with, against).
    """
    size = os.path.getsize(PATHS)
    nodes, links = {}, defaultdict(list)
    with open(PATHS, "rb") as h:
        tiles = {}
        for _, name, offset, length in fmt.img_directory(h, size):
            low = name.lower()
            if low.startswith("nodes") and low.endswith(".dat"):
                h.seek(offset)
                tiles[int(low[5:-4])] = h.read(length)
    navi = {}
    for t, d in tiles.items():
        total, vehicles, _, count, _ = unpack_from("<5I", d, 8)
        for k in range(count):
            p = 28+44*total+24*k
            area, node = unpack_from("<2H", d, p+4)
            flags = unpack_from("<I", d, p+10)[0]
            navi[t*65536+k] = (area*65536+node, flags)
    for t, d in tiles.items():
        total, vehicles, _, count, addresses = unpack_from("<5I", d, 8)
        base = 28+44*total+24*count
        navis, lengths = base+4*addresses+768, base+8*addresses+768
        for k in range(total):
            p = 28+44*k
            first = unpack_from("<H", d, p+16)[0]
            width = d[p+22]
            flags = unpack_from("<I", d, p+24)[0]
            x, y, z = (v/8 for v in unpack_from("<3i", d, p+28))
            ident = t*65536+k
            kind = "ped" if k >= vehicles else "boat" if flags & 128 else "car"
            nodes[ident] = (kind, x, y, z, flags, width)
            for a in range(first, first+(flags & 15)):
                area, node = unpack_from("<2H", d, base+4*a)
                other = area*65536+node
                go = back = light = None
                if kind != "ped":
                    n, narea = unpack_from("<2H", d, navis+4*a)
                    hit = navi.get(narea*65536+n)
                    if hit:
                        owner, nf = hit
                        left, right = nf >> 8 & 7, nf >> 11 & 7
                        light = nf >> 16 & 3
                        # The lane record belongs to one end point; the other end sees it reversed.
                        go, back = (left, right) if owner == other else (right, left)
                links[ident].append((other, go, back, d[lengths+a], light))
    return nodes, dict(links)


def network():
    return cached("network.pickle", _network)


# ---- geometry -------------------------------------------------------------

SKIP = ("lod",)


def model_faces(data):
    """Model-space triangles of every drawn face: (a, b, c, texture, uv a, uv b, uv c)."""
    out = []
    for frames, geos, atoms, _ in fmt.dff_clumps(data):
        for frame, mesh in atoms or [(-1, 0)]:
            version, g = geos[mesh]
            body, flags, count, nv, _, start = fmt.geometry_layout(g, version)
            if flags & 0x01000000 or start+8*count > len(body):
                raise fmt.FormatError("unsupported face layout")
            pts = [fmt.frame_point(frames, frame if frames else -1, p) for p in fmt.geometry(g, version)[0]]
            sets = (flags >> 16) & 255 or (2 if flags & 128 else 1 if flags & 4 else 0)
            uvs = list(iter_unpack("<2f", body[start-8*sets*nv:start-8*sets*nv+8*nv])) if sets else [(0., 0.)]*nv
            tex = [str(t).lower() if t else "" for t in material_textures(g)]
            tri = list(iter_unpack("<4H", body[start:start+8*count]))
            try:
                draws = list(draw_faces(g, tri, tex))
            except ValueError:
                draws = tri
            for b, a, m, c in draws:
                if a != b and b != c and a != c:
                    out.append((pts[a], pts[b], pts[c], tex[m] if m < len(tex) else "", uvs[a], uvs[b], uvs[c]))
    return out


class World:
    """Original exterior geometry near a box, as world triangles in bins."""
    def __init__(self, box, size=12.5, small=6, uv=False, collision=False, plants=30):
        from pe_road_geometry import col_triangles
        self.size, self.cells, self.failed = size, defaultdict(list), []
        self.names = {}
        db = index(ROOT)
        x, y, u, v = box
        rows = db.execute("""select p.id,p.category,i.name,p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,a.path,a.byte_offset,a.stored_bytes,a.id,
            s.maxx-s.minx,s.maxy-s.miny,b.col_id from placement p join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id
            join asset a on a.id=b.dff_id join placement_spatial s on s.id=p.id where p.interior in (0,13) and p.is_lod=0
            and s.maxx>=? and s.minx<=? and s.maxy>=? and s.miny<=? and p.category!='vegetation' order by p.id""", (x, u, y, v)).fetchall()
        rows += db.execute("""select p.id,p.category,i.name,p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,a.path,a.byte_offset,a.stored_bytes,a.id,
            s.maxx-s.minx,s.maxy-s.miny,b.col_id from placement p join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id
            join asset a on a.id=b.dff_id join placement_spatial s on s.id=p.id where p.interior in (0,13) and p.is_lod=0
            and s.maxx>=? and s.minx<=? and s.maxy>=? and s.miny<=? and p.category='vegetation'
            and s.maxx-s.minx>? and s.maxy-s.miny>? order by p.id""", (x, u, y, v, plants, plants)).fetchall()
        files, models = {}, {}
        for pid, kind, name, px, py, pz, a, b, c, d, flags, path, off, size_, aid, w, hgt, col in rows:
            low = (name or "").lower()
            if low.startswith("lod") or low.endswith("lod") or max(w, hgt) < small and kind not in ("road", "bridge", "terrain"):
                continue
            quat = fmt.instance_rotation((a, b, c, d), flags or 0)
            self.names[pid] = (low, kind, px, py, pz)
            if collision:
                if not col:
                    continue
                row = db.execute("""select a.path,a.byte_offset,a.stored_bytes,c.record_offset,c.name from collider c
                    join asset a on a.id=c.asset_id where c.id=? and c.embedded=0""", (col,)).fetchone()
                if not row:
                    continue
                key = col
            else:
                key = aid
            if key not in models:
                try:
                    p2, o2, s2 = (row[0], row[1], row[2]) if collision else (path, off, size_)
                    if p2 not in files:
                        files[p2] = open(ROOT/p2, "rb")
                    files[p2].seek(o2 or 0)
                    raw = files[p2].read(s2)
                    if collision:
                        models[key] = [(*t, "") for t in col_triangles(raw, row[3], row[4])]
                    else:
                        models[key] = model_faces(raw)
                except (fmt.FormatError, IndexError, ValueError, KeyError, TypeError, StopIteration) as error:
                    models[key] = None
                    self.failed.append((pid, low, str(error)))
                except Exception as error:  # truncated records raise struct.error
                    models[key] = None
                    self.failed.append((pid, low, repr(error)))
            if not models[key]:
                continue
            memo = {}

            def world(p, memo=memo, quat=quat, o=(px, py, pz)):
                if p not in memo:
                    memo[p] = tuple(fmt.transform(p, o, quat))
                return memo[p]
            for face in models[key]:
                p, q, r = world(face[0]), world(face[1]), world(face[2])
                x0, x1 = min(p[0], q[0], r[0]), max(p[0], q[0], r[0])
                y0, y1 = min(p[1], q[1], r[1]), max(p[1], q[1], r[1])
                if x1 < x or x0 > u or y1 < y or y0 > v:
                    continue
                row2 = (p, q, r, face[3], pid, *(face[4:] if uv else ()))
                for i in range(floor(max(x0, x)/size), floor(min(x1, u)/size)+1):
                    for j in range(floor(max(y0, y)/size), floor(min(y1, v)/size)+1):
                        self.cells[i, j].append(row2)
        for f in files.values():
            f.close()

    def at(self, x, y):
        """Every surface over a point: (z, texture, placement, slope up-component, face)."""
        out = []
        for f in self.cells.get((floor(x/self.size), floor(y/self.size)), ()):
            a, b, c = f[:3]
            d = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if abs(d) < 1e-6:
                continue
            u = ((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/d
            v = ((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/d
            if u >= -1e-4 and v >= -1e-4 and u+v <= 1.0001:
                out.append((a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]), f[3], f[4], d, f))
        return out

    def cut(self, x, y, dx, dy, reach):
        """Vertical slice along (dx, dy) through a point: pieces (t0, z0, t1, z1, texture, placement, facing up)."""
        seen, out = set(), []
        steps = int(2*reach/(self.size/2))+1
        cells = {(floor((x+dx*t)/self.size), floor((y+dy*t)/self.size)) for t in (-reach+2*reach*k/steps for k in range(steps+1))}
        for cell in sorted(cells):
            for f in self.cells.get(cell, ()):
                if id(f) in seen:
                    continue
                seen.add(id(f))
                hits = []
                s = [-(p[0]-x)*dy+(p[1]-y)*dx for p in f[:3]]
                if min(s) > 0 or max(s) < 0:
                    continue
                for k in range(3):
                    m = (k+1) % 3
                    p, q, a, b = f[k], f[m], s[k], s[m]
                    if (a > 0) != (b > 0):
                        w = a/(a-b)
                        hits.append(((p[0]+w*(q[0]-p[0])-x)*dx+(p[1]+w*(q[1]-p[1])-y)*dy, p[2]+w*(q[2]-p[2])))
                if len(hits) == 2:
                    (t0, z0), (t1, z1) = sorted(hits)
                    if t1 > -reach and t0 < reach:
                        a, b, c = f[:3]
                        up = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
                        out.append((t0, z0, t1, z1, f[3], f[4], up > 0))
        out.sort(key=lambda p: (p[0], p[1], p[2], p[3], p[4], p[5]))
        return out


@lru_cache(None)
def held():
    """Test places, with their margins, that learning scripts must skip."""
    path = DATA/"holdout.json"
    return [(t["x"], t["y"], t["margin"]) for s in json.loads(path.read_text("utf-8"))["sets"].values() for t in s] if path.exists() else []


def is_held(x, y):
    return any(hypot(x-a, y-b) < m for a, b, m in held())


def quantiles(values, qs=(.05, .25, .5, .75, .95)):
    v = sorted(values)
    return [round(v[min(len(v)-1, int(q*len(v)))], 2) for q in qs] if v else None
