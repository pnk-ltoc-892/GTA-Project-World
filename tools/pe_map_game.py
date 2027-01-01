"""Top-down picture of the game as installed, and a mask of its road, track and rail surfaces, in 500-unit tiles.

Reads original models through the World Inspector index and the project's releases registered in the working copy.
Each tile is cached with a key made from what lies in it, so only tiles that changed are drawn again.
"""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha1
from math import floor, hypot
from multiprocessing import Pool
from pathlib import Path
import json
import pickle
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
sys.path.insert(0, str(ROOT/"tools/road-survey"))
import pe_world_formats as fmt  # noqa: E402
from pe_region_surfaces import index  # noqa: E402
from pe_texture_color import averages  # noqa: E402
from pe_where import game as game_folder  # noqa: E402

TARGET = game_folder(ROOT)
STORE = ROOT/"data/road-network/viewer"
SIZE, PX = 500, 128
VERSION = 3  # raise when the drawing below changes
AREA = (-6500, -13500, 20500, 16500)
KINDS = {"road": 1, "track": 2, "rail": 3}


def registered():
    """The project's own files named in the working copy's gta.dat."""
    lines = (TARGET/"data/gta.dat").read_text("latin-1").splitlines()
    return [TARGET/p.replace("\\", "/") for a in lines if len(a.split(None, 1)) == 2 for p in [a.split(None, 1)[1].strip()] if p.lower().replace("/", "\\").startswith("data\\pe")]


@lru_cache(None)
def terrain_names():
    """Name stems of the ground this project built, such as "norrun" for north-runway. Its dirt and rock textures are ground, not tracks and roads."""
    regions = json.loads((ROOT/"config/regions.json").read_text("utf-8"))
    regions = regions.get("regions", regions)
    names = regions if isinstance(regions, dict) else [r["id"] for r in regions]
    return frozenset("".join(w[:3] for w in n.split("-")) for n in names if not n.startswith(("inner-gaps", "missing-textures")))


def is_ground(name):
    return name.rstrip("0123456789") in terrain_names()


def signature(paths):
    return sha1("|".join(f"{p.as_posix()}{p.stat().st_size}{p.stat().st_mtime_ns}" for p in sorted(paths)).encode()).hexdigest()


@lru_cache(None)
def originals():
    """{name: (archive, offset, size, dictionary, sort)} of every placed piece of the original, by its first placement.
    All at once: asking for thousands of names one by one went through the whole index each time and took over nine minutes."""
    rows = index(ROOT).execute("""select lower(i.name),a.path,a.byte_offset,a.stored_bytes,i.txd,p.category,min(p.id) from placement p join model_binding b on b.id=p.binding_id
        join ide i on i.id=b.ide_id join asset a on a.id=b.dff_id group by lower(i.name)""")
    return {n: tuple(r) for n, *r in rows}


def original(name):
    """Place in the archives and dictionary of an original piece that a release uses again, such as a bridge. Plants are left out."""
    row = originals().get(name)
    return ((row[0], row[1] or 0, row[2]), (row[3] or "").lower()) if row and row[4] != "vegetation" else None


def installed():
    """Placements of the project's releases: {tile: [(name, position, archive, offset, size, dictionary)]}."""
    paths = [p for p in registered() if p.exists()]
    key, store = signature(paths)+"+originals", STORE/"installed.pickle"
    if store.exists():
        old, value = pickle.loads(store.read_bytes())
        if old == key:
            return value
    texture, archive, reused, at = {}, {}, {}, defaultdict(list)
    quiet = lambda *a: None
    for p in paths:
        if p.suffix.lower() == ".ide":
            for _, section, _, name, txd, _ in fmt.ide(p.read_bytes(), quiet):
                texture[name.lower()] = txd.lower()
        elif p.suffix.lower() == ".img":
            with p.open("rb") as h:
                for _, name, start, size in fmt.img_directory(h, p.stat().st_size):
                    archive[name.lower()] = (p.relative_to(ROOT).as_posix(), start, size)
    for p in paths:
        if p.suffix.lower() != ".ipl":
            continue
        for row in fmt.ipl(p.read_bytes(), quiet):
            name = (row.authored_name or "").lower()
            if name.startswith("lod") or "_lod" in name:
                continue
            if name+".dff" not in archive:
                if name not in reused:
                    reused[name] = original(name)
                if not reused[name]:
                    continue
                archive[name+".dff"], texture[name] = reused[name]
            x, y = row.position[:2]
            item = (name, tuple(row.position), tuple(row.rotation), *archive[name+".dff"], texture.get(name, ""))
            for i in range(floor((x-256)/SIZE), floor((x+256)/SIZE)+1):
                for j in range(floor((y-256)/SIZE), floor((y+256)/SIZE)+1):
                    at[i, j].append(item)
    value = (dict(at), {k: v for k, v in archive.items() if k.endswith(".txd")})
    STORE.mkdir(parents=True, exist_ok=True)
    store.write_bytes(pickle.dumps((key, value)))
    return value


_txds = {}


@lru_cache(400)
def colours(stem):
    """Average colour of each texture in a dictionary."""
    try:
        if stem in _txds:
            path, start, size = _txds[stem]
        else:
            row = index(ROOT).execute("select path,byte_offset,stored_bytes from asset where stem=? and lower(coalesce(member,path)) like '%.txd' order by priority desc", (stem,)).fetchone()
            if not row:
                return {}
            path, start, size = row
        with (ROOT/path).open("rb") as h:
            h.seek(start or 0)
            return {n: c for n, _, _, c in averages(h.read(size), 60)}
    except FileNotFoundError:
        raise
    except (fmt.FormatError, OSError, struct.error, IndexError, ValueError, TypeError):
        return {}


@lru_cache(64)
def model(path, start, size):
    from common import model_faces
    try:
        with (ROOT/path).open("rb") as h:
            h.seek(start or 0)
            return model_faces(h.read(size))
    except FileNotFoundError:  # the game or its original was moved: never draw that as bare land
        raise
    except Exception:  # the reader's known gaps: the game still draws these
        return None


COVER = {"road": 4, "walk": 4, "track": 6, "natural": 6}  # as pe_atlas_map.py numbers them: paving, land; a house is 5, other things 0


SKY = 850  # above this stand only rooms that the game hides in the sky; the highest thing outdoors is at 701


def rooms(extras):
    """Tiles with rooms in the sky above them."""
    found = index(ROOT).execute("select s.minx,s.miny,s.maxx,s.maxy from placement_spatial s join placement p on p.id=s.id where p.z>?", (SKY,)).fetchall()
    tiles = {(i, j) for a, b, c, d in found if c-a < 2000 and d-b < 2000 for i in range(floor(a/SIZE), floor(c/SIZE)+1) for j in range(floor(b/SIZE), floor(d/SIZE)+1)}
    return tiles | {q for q, rows in extras.items() if any(r[1][2] > SKY for r in rows)}


def draw(job, n=PX, houses=None, blind=None):
    """One tile from above, n pixels across. With the names of the houses it also returns the heights of the top, the heights of the
    road, track or rail in the mask, and what the top is (COVER). blind: a list that gets the boxes of the models our reader can't open.
    With houses the rooms in the sky are left out."""
    (i, j), extras, txds, votes = job
    from classes import kind
    _txds.update({k[:-4]: v for k, v in txds.items()})
    x0, y1, step = i*SIZE, (j+1)*SIZE, SIZE/n
    rows = index(ROOT).execute("""select p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,a.path,a.byte_offset,a.stored_bytes,i.txd,lower(i.name),p.category,s.maxx-s.minx,s.maxy-s.miny,p.id,s.minx,s.miny,s.maxx,s.maxy
        from placement_spatial s join placement p on p.id=s.id join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id join asset a on a.id=b.dff_id
        where p.interior in (0,13) and p.is_lod=0 and s.maxx>=? and s.minx<=? and s.maxy>=? and s.miny<=? order by p.id""", (x0, x0+SIZE, y1-SIZE, y1)).fetchall()
    items = [((x, y, z), fmt.instance_rotation((a, b, c, d), f or 0), path, off, size, (txd or "").lower(), name) for x, y, z, a, b, c, d, f, path, off, size, txd, name, cat, w, h, *_ in rows
             if not (name.startswith("lod") or name.endswith("lod") or "shad" in name or cat == "vegetation" and max(w, h) < 30 or max(w, h) < 4)]
    if blind is not None:
        blind += [r[17:21] for r in rows if r[13] != "vegetation" and max(r[14], r[15]) > 30 and r[2] <= SKY and not r[12].startswith("lod") and model(r[8], r[9], r[10]) is None]
    items += [(pos, fmt.instance_rotation(q, 0), path, off, size, txd, name) for name, pos, q, path, off, size, txd in extras]
    if houses is not None:
        items = [q for q in items if q[0][2] <= SKY]
    top, rgb, mask, mtop = [-1e9]*(n*n), [None]*(n*n), bytearray(n*n), [-1e9]*(n*n)
    kinds, cover, covers = {}, bytearray(n*n), {}
    for pos, quat, path, off, size, txd, name in items:
        faces = model(path, off, size)
        if not faces:
            continue
        look, memo, ground = colours(txd), {}, is_ground(name)
        house = houses is not None and name in houses
        foot = min(fmt.transform(q, pos, quat)[2] for f in faces for q in f[:3])+2.5 if house else 0  # its yard lies lower
        for a, b, c, tex, *_ in faces:
            p = []
            for q in (a, b, c):
                if q not in memo:
                    w = fmt.transform(q, pos, quat)
                    memo[q] = ((w[0]-x0)/step, (y1-w[1])/step, w[2])
                p.append(memo[q])
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = p
            det = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
            if det > -.02:  # y runs down here, so upward faces are negative
                continue
            lo, hi = max(0, int(min(ay, by, cy)-.5)+1 if min(ay, by, cy) > .5 else 0), min(n-1, floor(max(ay, by, cy)-.5))
            if lo > hi or max(ax, bx, cx) < 0 or min(ax, bx, cx) > n:
                continue
            gx, gy = ((bz-az)*(cy-ay)-(cz-az)*(by-ay))/det, ((cz-az)*(bx-ax)-(bz-az)*(cx-ax))/det
            if tex not in kinds:
                kinds[tex] = 9 if (k := kind(tex, votes)) == "shadow" else KINDS.get(k, 0)
            k = kinds[tex]
            if k == 9:
                continue
            if ground:
                k = 0
            if houses is not None:
                if tex not in covers:
                    covers[tex] = COVER.get(kind(tex, votes), 0)
                what = 6 if ground else 5 if house and max(az, bz, cz) > foot and not k else covers[tex]
            else:
                what = 0
            c3 = look.get(tex)
            if not c3:
                c3 = (120, 120, 116) if k == 1 else (125, 128, 105)
            shade = max(.5, min(1.22, (1+(gx*.7+gy*.7)/step*.9)/(1+.25*hypot(gx, gy)/step)))
            col = (min(255, int(c3[0]*shade)), min(255, int(c3[1]*shade)), min(255, int(c3[2]*shade)))
            edges = ((ax, ay, bx, by), (bx, by, cx, cy), (cx, cy, ax, ay))
            for v in range(lo, hi+1):
                yy, l, r = v+.5, 1e9, -1e9
                for ex, ey, fx, fy in edges:
                    if (ey <= yy) != (fy <= yy):
                        xx = ex+(yy-ey)*(fx-ex)/(fy-ey)
                        l, r = min(l, xx), max(r, xx)
                if l > r:
                    continue
                u0, u1 = max(0, floor(l+.5)), min(n-1, floor(r-.5))
                z = az+(u0+.5-ax)*gx+(yy-ay)*gy
                for at in range(v*n+u0, v*n+u1+1):
                    if z > top[at]+.01:
                        top[at], rgb[at], cover[at] = z, col, what
                    if k and z > mtop[at]:
                        mask[at], mtop[at] = k, z
                    z += gx
    out = bytearray()
    for at in range(n*n):
        c, z = rgb[at], top[at]
        if c is None:
            c = (0, 0, 0)
        elif z < -.2:  # under the sea
            d = min(1, .45-z/60)
            c = (int(c[0]*(1-d)*.7+52*d), int(c[1]*(1-d)*.8+92*d), int(c[2]*(1-d)*.9+134*d))
        out += bytes(c)
    return ((i, j), bytes(out), bytes(mask), any(rgb), *((top, mtop, cover) if houses is not None else ()))


def build(report=print, workers=14):
    """Bring every tile up to date. Returns the tiles drawn again."""
    from classes import kind, tally
    from common import cached
    extras, txds = installed()
    folder = STORE/"game"
    folder.mkdir(parents=True, exist_ok=True)
    keys = json.loads((STORE/"game.json").read_text()) if (STORE/"game.json").exists() else {}
    votes = {a: b for a, b in tally(cached("sections.pickle", None)[0]).items() if b > 900}
    _txds.update({k[:-4]: v for k, v in txds.items()})
    earthy = {t for t in {a[6] for rows in extras.values() for a in rows if is_ground(a[0])} if any(KINDS.get(kind(n, votes)) for n in colours(t))}  # ground of ours with a road-like texture
    jobs, new = [], {}
    for i in range(floor(AREA[0]/SIZE), floor(AREA[2]/SIZE)):
        for j in range(floor(AREA[1]/SIZE), floor(AREA[3]/SIZE)):
            key = sha1(repr((VERSION, sorted((a[0], a[1], a[4], a[5]) for a in extras.get((i, j), ())), *["ground"]*any(is_ground(a[0]) and a[6] in earthy for a in extras.get((i, j), ())))).encode()).hexdigest()
            name = f"{i}_{j}"
            new[name] = key
            if keys.get(name) != key or not (folder/f"{name}.bin").exists():
                jobs.append(((i, j), extras.get((i, j), ()), txds, votes))
    if jobs:
        from pe_original import whole
        whole(ROOT)  # an original model that can't be opened draws nothing, and bare tiles would replace the good ones
        report(f"drawing {len(jobs)} game tiles")
        jobs.sort(key=lambda q: -len(q[1]))
        with Pool(min(workers, len(jobs))) as pool:
            for (i, j), rgb, mask, some in pool.imap_unordered(draw, jobs, chunksize=2):
                (folder/f"{i}_{j}.bin").write_bytes(rgb+mask if some else b"")
        (STORE/"game.json").write_text(json.dumps(new))
    return [q[0] for q in jobs]


def tile_of(i, j):
    """(RGB, mask) of a tile, or None where the game has nothing."""
    path = STORE/f"game/{i}_{j}.bin"
    data = path.read_bytes() if path.exists() else b""
    return (data[:3*PX*PX], data[3*PX*PX:]) if data else None


if __name__ == "__main__":
    import time
    start = time.time()
    print("drawn", len(build()), "tiles in", round(time.time()-start), "s")
