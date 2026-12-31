"""Mend the original ground of a region: pe_mend_ground.py <region>            (first step of "roads"; about a minute)

holes     Places with no ground at all, original or ours: the sky shows and a car falls through. Each gets a thin plate that begins a
          little below the ground round the hole and runs from edge to edge, in the texture that lies round it.
textures  Original models that ask for a texture their file lacks draw blank and pale. A copy with the nearest texture of the same file
          takes their place: the name cut off after 31 letters, or the stand-in of config/blank_textures.json.
Writes analysis/regions/<region>/mend.pickle. pe_road_cut.py packs it with the highways, so it goes in and out with the roads of the region.
"mend": {"box": [x0, y0, x1, y1], "leave": [[x, y], ...]} in the region's highway settings: where to look, and holes that shall stay.
"""
from collections import Counter, defaultdict
from io import BytesIO
from math import ceil, floor, hypot
from multiprocessing import Pool
from pathlib import Path
import json
import pickle
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
import pe_world_formats as fmt  # noqa: E402
from pe_region_surfaces import index  # noqa: E402

FIND, STEP, TILE = 3., 2., 400.  # distance of the places looked at; size of a plate's squares; one job
UNDER, JUMP = .07, 5.  # the plate's edge lies this far below the ground round it; a height this far off the others belongs to a bridge or roof
MOST = 9000.  # a larger hole is no fault of a seam: it is named and left
TOGETHER = 4  # places this many steps apart belong to one hole: a seam is narrower than the places looked at
GROUND = ("grass", "grs", "dirt", "mud", "sand", "soil", "ground", "forest", "gravel", "crop", "field", "desert", "conc", "pave", "tar", "road", "tarmac")
SOFT = ("grass", "grs", "dirt", "mud", "sand", "soil", "forest", "gravel", "crop", "field", "desert")  # taken before paving, and paving before roadway
NOT = ("blend", "tree", "leaf", "leaves", "bush", "shad", "wire", "fence", "window", "door", "line", "cros", "kerb", "curb")


def rank(texture):
    """What a plate is best made of: soil and grass, then paving, then roadway."""
    return 0 if any(w in texture for w in SOFT) and "road" not in texture and len(texture) < 32 else 1 if any(w in texture for w in ("conc", "pave")) else 2


def grouped(cells, reach=1):
    """Cells no further apart than reach, as sets."""
    left, out, beside = set(cells), [], [(a, b) for a in range(-reach, reach+1) for b in range(-reach, reach+1)]
    while left:
        todo, found = [left.pop()], set()
        while todo:
            i, j = todo.pop()
            found.add((i, j))
            for k in ((i+a, j+b) for a, b in beside):
                if k in left:
                    left.remove(k)
                    todo.append(k)
        out.append(found)
    return out


def below(z, heights, reach=6.):
    """The plate's height at a place where ground stands already: a little below it, so that it neither shows nor flickers."""
    first = [h for h in heights if h-UNDER < z < h+reach]
    if first:
        z = max(first)-UNDER
    for h in sorted(heights, reverse=True):  # further surfaces just there
        if abs(z-h) < UNDER-1e-6:
            z = h-UNDER
    return z


def tucked(z, stands, bridge=3.):
    """Heights with the rim held down: a free corner beside standing ground is no higher than the plate below that ground, or the plate
    would tilt up through its edge. A corner that lies under ground of its own follows only one far below it (a road under a bridge)."""
    out = dict(z)
    for k in z:
        beside = [stands[q] for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and (q := (k[0]+a, k[1]+b)) in stands and z[k]-7 < stands[q] < z[k]]
        if beside and (k not in stands or z[k]-min(beside) > bridge):
            out[k] = min(beside)
    return out


def ring(cells):
    return {(i+a, j+b) for i, j in cells for a in (-1, 0, 1) for b in (-1, 0, 1)}-set(cells)


def settle(hole, rim, rounds=400):
    """Heights over a hole that run evenly from edge to edge. rim: {cell: height}; cells without one are free, like the hole's own."""
    start = sum(rim.values())/len(rim)
    z = {k: start for k in hole} | rim
    free = [k for k in sorted(hole) if k not in rim]
    near = {(i, j): [q for q in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)) if q in z] for i, j in free}
    for _ in range(rounds):
        most = 0.
        for k in free:
            if near[k]:
                new = sum(z[q] for q in near[k])/len(near[k])
                new = z[k]+1.6*(new-z[k])
                most = max(most, abs(new-z[k]))
                z[k] = new
        if most < .002:
            break
    return z


def usual(heights, jump=JUMP):
    """The heights round a hole that belong together: those near the middle one."""
    if not heights:
        return {}
    middle = sorted(heights.values())[len(heights)//2]
    kept, todo = {k: z for k, z in heights.items() if abs(z-middle) <= jump}, True
    while todo:  # a slope: what goes on from a height that belongs, belongs too
        todo = [k for k in heights if k not in kept and any(abs(heights[k]-z) < 1.5 for q in ((k[0]+a, k[1]+b) for a in (-1, 0, 1) for b in (-1, 0, 1)) if (z := kept.get(q)) is not None)]
        kept.update({k: heights[k] for k in todo})
    return kept


def faces(hole, z):
    """Two triangles for each square of cell middles that touches the hole. [(three (x, y, z))]"""
    out, at = [], lambda k: ((k[0]+.5)*STEP, (k[1]+.5)*STEP, round(z[k]*128)/128)
    for i, j in {(i-a, j-b) for i, j in hole for a in (0, 1) for b in (0, 1)}:
        four = (i, j), (i+1, j), (i+1, j+1), (i, j+1)
        if all(k in z for k in four):
            a, b, c, d = map(at, four)
            out += [(a, b, c), (a, c, d)]
        else:
            for three in ((0, 1, 2), (0, 2, 3), (0, 1, 3), (1, 2, 3)):
                if all(four[k] in z for k in three):
                    out.append(tuple(at(four[k]) for k in three))
                    break
    return out


# ---- the ground there is ----
def ours(box, without=()):
    """Triangles of everything this project has installed near a box, or near each of several, without far copies. without: beginnings of model names to leave out,
    such as those of the region that is being planned again."""
    from pe_road_geometry import render_triangles
    from pe_tile_release import parent_of
    parent = parent_of(ROOT)[1]
    boxes = [box] if isinstance(box[0], (int, float)) else box
    spots, out = defaultdict(list), []
    files = list(parent.payloads)  # not only those of the regions: the first ground of ours lies in other files, and plates would flicker on it
    for f in files:
        if f.endswith(".ipl"):
            for r in fmt.ipl(parent.payloads[f], lambda *a: None):
                x, y, _ = r.position
                if not any(round(v, 3) for v in r.rotation[:3]) and any(b[0]-300 < x < b[2]+300 and b[1]-300 < y < b[3]+300 for b in boxes):
                    spots[r.authored_name.lower()].append(r.position)
    for f in files:
        if f.endswith(".img"):
            data = parent.payloads[f]
            for _, name, start, size in fmt.img_directory(BytesIO(data), len(data)):
                if name.endswith(".dff") and name[:-4].lower() in spots and not name.startswith("lod") and not name.lower().startswith(tuple(without)):
                    try:
                        rows = render_triangles(data[start:start+size])
                    except Exception:  # a stock model in a form this reader does not know: nothing to stand on
                        continue
                    out += [tuple(tuple(a+c for a, c in zip(p, o)) for p in t) for o in spots[name[:-4].lower()] for t in rows]
    return out


def locked(world):
    """Extents of the pieces near a place that no reader opens (locked by their author): the hills south of Rose City, the summit of the snow
    mountain. They stand finished in the game, so nothing is missing below them."""
    pids = [pid for pid, name, _ in world.failed]
    return [index(ROOT).execute("select minx,miny,maxx,maxy from placement_spatial where id=?", (pid,)).fetchone() for pid in pids]


def look(job):
    """Empty places of one square of land."""
    from common import World
    from pe_terrain_guard import Field
    x0, y0, x1, y1, own = job
    world, field = World((x0-20, y0-20, x1+20, y1+20)), Field(own)
    shut = locked(world)
    bare = lambda x, y: not field.at(x+.1, y+.1) and not world.at(x+.1, y+.1) and not any(a <= x <= c and b <= y <= d for a, b, c, d in shut)
    out = []
    for i in range(ceil(x0/FIND), ceil(x1/FIND)):
        for j in range(ceil(y0/FIND), ceil(y1/FIND)):
            if bare(i*FIND, j*FIND):
                out.append((i, j))
    return out


def close(job):
    """The plate of one hole. {"at", "size", "faces", "look", "z"} or {"at", "size", "why"}."""
    from common import World
    from pe_terrain_guard import Field
    cells, own = job
    xs, ys = [i*FIND for i, _ in cells], [j*FIND for _, j in cells]
    middle = round(sum(xs)/len(xs)), round(sum(ys)/len(ys))
    world, field = World((min(xs)-40, min(ys)-40, max(xs)+40, max(ys)+40), uv=True), Field(own)
    known = {}
    def ground(k, dx=0., dy=0.):
        """Lowest ground at the middle of a square, or None."""
        x, y = (k[0]+.5)*STEP+dx, (k[1]+.5)*STEP+dy
        zs = [h[0] for h in world.at(x, y) if abs(h[3]) > 1e-6 and not any(w in str(h[1]).lower() for w in NOT[1:7])]+field.at(x, y)
        return min(zs, default=None)
    def at(k):
        if k not in known:
            known[k] = ground(k)
        return known[k]
    hole, todo = set(), [(floor(x/STEP), floor(y/STEP)) for x, y in zip(xs, ys)]
    todo = [(i+a, j+b) for i, j in todo for a in (-1, 0, 1) for b in (-1, 0, 1)]
    close_by = {(i+a, j+b) for i, j in todo for a in range(-9, 10) for b in range(-9, 10)}  # a seam that runs on is found there again
    while todo and len(hole)*STEP**2 < MOST:
        k = todo.pop()
        if k in close_by and k not in hole and at(k) is None:
            hole.add(k)
            todo += [(k[0]+1, k[1]), (k[0]-1, k[1]), (k[0], k[1]+1), (k[0], k[1]-1)]
    row = dict(at=middle, size=len(hole)*STEP**2)
    if row["size"] >= MOST:
        return dict(row, why="too large for a seam")
    hole |= {(floor(x/STEP-.5), floor(y/STEP-.5)) for x, y in ((x+.1, y+.1) for x, y in zip(xs, ys))}  # also a crack narrower than a square
    edge = usual({k: z for k in ring(hole) | hole if (z := at(k)) is not None})
    if not edge:
        return dict(row, why="no ground round it")
    low = {}
    for k, z in edge.items():
        near = [v for d in (-.8, 0, .8) for e in (-.8, 0, .8) if (v := ground(k, d, e)) is not None and abs(v-z) < 1.]
        low[k] = min([z, *near])-UNDER
    z = settle((hole | ring(hole))-low.keys(), low)  # below a bridge or roof the plate runs on
    stands = {}
    for k in z:
        x, y = (k[0]+.5)*STEP, (k[1]+.5)*STEP
        if heights := [h[0] for h in world.at(x, y)]+field.at(x, y):
            z[k] = below(z[k], heights)
            stands[k] = z[k]
    z = tucked(z, stands)
    names = Counter()
    def ask(x, y):
        for h in world.at(x, y):
            t = str(h[1]).lower()
            if any(w in t for w in GROUND) and not any(w in t for w in NOT) and world.names[h[2]][1] in ("road", "terrain", "building with ground", "bridge"):
                names[t, h[2]] += 1
    for k in edge:
        ask((k[0]+.5)*STEP, (k[1]+.5)*STEP)
    green = sum(bool(field.at((k[0]+.5)*STEP, (k[1]+.5)*STEP)) for k in edge) > .2*len(edge)  # our own land lies beside it
    if not any(rank(t) < (1 if green else 2) for t, _ in names):  # only roadway at its edge: soil or paving from a little further off, so that no lane lines show
        for i, j in {(floor(x/6), floor(y/6)) for x, y in zip(xs, ys)}:
            for a in range(-6, 7, 2):
                for b in range(-6, 7, 2):
                    ask((i+a)*6., (j+b)*6.)
    scale = {}
    for t, pid in sorted(names, key=lambda q: (rank(q[0]), -names[q], q))[:6]:
        for c in world.cells.values():
            f = next((f for f in c if f[4] == pid and str(f[3]).lower() == t and len(f) > 5), None)
            if f:
                (ax, ay, az), (bx, by, bz), (cx, cy, cz) = f[:3]
                uv = f[5] if isinstance(f[5], (tuple, list)) and len(f[5]) == 3 else f[5:8]
                flat = abs((bx-ax)*(cy-ay)-(cx-ax)*(by-ay))
                (a, b), (c_, d), (e, g) = (p[:2] for p in uv)
                laid = abs((c_-a)*(g-b)-(e-a)*(d-b))
                if laid > 1e-6 and flat > 1:
                    scale[t] = max(3., min(40., (flat/laid)**.5))
                    break
    return dict(row, faces=faces(hole, z), looks=[(t, pid, n) for (t, pid), n in sorted(names.items(), key=lambda q: (rank(q[0][0]), -q[1], q[0]))[:6]], scale=scale, green=green, z=[round(min(z.values()), 1), round(max(z.values()), 1)])


# ---- textures ----
def books(db, names):
    """{texture file: names of its textures}"""
    from pe_missing_textures import textures
    out = {}
    for name in names:
        row = db.execute("select a.path,a.byte_offset,a.stored_bytes from model_binding b join asset a on a.id=b.txd_id where lower(b.texture_name)=? limit 1", (name,)).fetchone()
        if row:
            with open(ROOT/row[0], "rb") as f:
                f.seek(row[1] or 0)
                out[name] = set(textures(f.read(row[2]))[0])
    return out


def renamed(raw, old, new):
    """A model file with another texture name where the old one stood. The file keeps its size. Returns how many places changed."""
    count, spot, old = 0, 0, old.encode("latin-1")
    for m in list(re.finditer(rb"\x02\x00\x00\x00(....)(....)", bytes(raw), re.S)):
        size = int.from_bytes(m[1], "little")
        spot = m.end()
        if not 0 < size <= 128 or bytes(raw[spot:spot+size]).split(b"\0")[0].lower() != old:
            continue
        if len(new) >= size:
            raise ValueError(f"no room for {new}: at most {size-1} letters")
        raw[spot:spot+size] = new.encode("latin-1").ljust(size, b"\0")
        count += 1
    return count


def stand_in(wanted, have, given):
    """The texture to draw instead of a missing one, or None."""
    if wanted in given:
        return given[wanted]
    cut = wanted.encode("latin-1")[:31].decode("latin-1")
    return cut if len(wanted) > 31 and cut in have else None


def blank(box):
    """Copies of the original models round a box that draw blank, with a texture that is there."""
    import pe_original_trim as trim
    db, given = index(ROOT), json.loads((ROOT/"config/blank_textures.json").read_text("utf-8"))
    rows = db.execute("""select p.id,lower(i.name),lower(b.texture_name),a.path,a.byte_offset,a.stored_bytes from placement p join model_binding b on b.id=p.binding_id
        join ide i on i.id=b.ide_id join asset a on a.id=b.dff_id where p.is_lod=0 and p.interior=0 and b.txd_id is not null and p.x between ? and ? and p.y between ? and ? order by p.id""", (box[0], box[2], box[1], box[3])).fetchall()
    have = books(db, sorted({r[2] for r in rows}))
    shared = {c.lower(): p.lower() for c, p in db.execute("select child,parent from txd_parent")}
    have |= {c: have[c] | books(db, [shared[c]]).get(shared[c], set()) for c in have if c in shared}
    asked, out, open_ = {}, [], defaultdict(set)
    for pid, name, book, path, at, size in rows:
        if (path, at) not in asked:
            with open(ROOT/path, "rb") as f:
                f.seek(at or 0)
                raw = f.read(size)
            try:
                asked[path, at] = {t for t in trim.textures(raw) if t}
            except Exception:  # more than one part, or a form this reader does not know
                asked[path, at] = set()
        lacks = {t for t in asked[path, at] if t not in have.get(book, asked[path, at])}
        if not lacks:
            continue
        swaps = {t: stand_in(t, have[book], given.get(book, {})) for t in lacks}
        for t, s in swaps.items():
            if s is None or s not in have[book]:
                open_[book, t].add(name)
        swaps = {t: s for t, s in swaps.items() if s in have[book]}
        if not swaps:
            continue
        try:
            m = trim.source(db, pid)
            for t, s in swaps.items():
                renamed(m["mesh"], t, s)
        except (ValueError, TypeError) as error:
            open_[book, str(error)].add(name)
            continue
        m["swapped"] = swaps
        out.append(m)
    return out, {f"{b}: {t}": sorted(n) for (b, t), n in open_.items()}


def light(db, pids):
    """Mean light of some originals by day and by night, or None."""
    from pe_junction_lighting import colors
    day, night = [], []
    for pid in pids:
        path, at, size = db.execute("select a.path,a.byte_offset,a.stored_bytes from placement p join model_binding b on b.id=p.binding_id join asset a on a.id=b.dff_id where p.id=?", (pid,)).fetchone()
        with open(ROOT/path, "rb") as f:
            f.seek(at or 0)
            raw = f.read(size)
        try:
            for version, geo in next(iter(fmt.dff_clumps(raw)))[1]:
                rows = colors(geo, version)
                day += [r[0] for r in rows]
                night += [r[1] for r in rows]
        except Exception:
            continue
    mean = lambda v: tuple(round(sum(c[k] for c in v)/len(v)) for k in range(3))
    return (mean(day), mean(night)) if day else None


def squares(box):
    """A box in pieces of the size one process looks at."""
    x0, y0, x1, y1 = box
    rows = [(max(x0, i*TILE), max(y0, j*TILE), min(x1, (i+1)*TILE), min(y1, (j+1)*TILE)) for i in range(floor(x0/TILE), ceil(x1/TILE)) for j in range(floor(y0/TILE), ceil(y1/TILE))]
    return [r for r in rows if r[0] < r[2] and r[1] < r[3]]


def main(region):
    from pe_settings import settings
    net = settings(ROOT, "highways")[region+"-highways"]
    own = net.get("mend", {})
    if not own.get("box"):
        print("no \"mend\" box in the highway settings of this region: nothing mended")
        return 0
    boxes = [own["box"], *own.get("also", ())]  # "also": single holes elsewhere, in finished regions, closed with this release
    built = defaultdict(list)
    for f in ours(boxes):
        for i in range(floor(min(p[0] for p in f)/200), floor(max(p[0] for p in f)/200)+1):
            for j in range(floor(min(p[1] for p in f)/200), floor(max(p[1] for p in f)/200)+1):
                built[i, j].append(f)
    def near(a, b, c, d):
        rows = {f: None for i in range(floor(a/200), floor(c/200)+1) for j in range(floor(b/200), floor(d/200)+1) for f in built.get((i, j), ())}
        return [f for f in rows if max(p[0] for p in f) > a and min(p[0] for p in f) < c and max(p[1] for p in f) > b and min(p[1] for p in f) < d]
    jobs = [(a, b, c, d, near(a-20, b-20, c+20, d+20)) for box in boxes for a, b, c, d in squares(box)]
    db, plates, left = index(ROOT), [], []
    with Pool(5) as pool:
        bare = {k for part in pool.imap_unordered(look, jobs, 1) for k in part}
        holes = sorted(grouped(bare, TOGETHER), key=lambda h: (-len(h), min(h)))
        holes = [h for h in holes if not any(hypot(i*FIND-x, j*FIND-y) < 12 for x, y in own.get("leave", ()) for i, j in h)]
        work = [(sorted(h), near(min(i for i, _ in h)*FIND-40, min(j for _, j in h)*FIND-40, max(i for i, _ in h)*FIND+40, max(j for _, j in h)*FIND+40)) for h in holes]
        for row in pool.imap(close, work, 4):
            (plates if "faces" in row else left).append(row)
    copies, open_ = blank(own["box"])
    book = lambda pid: db.execute("select lower(b.texture_name) from placement p join model_binding b on b.id=p.binding_id where p.id=?", (pid,)).fetchone()[0]
    have, looks, seen, rows = {}, {}, defaultdict(set), []
    for p in plates:
        for t, pid, _ in (q for q in p["looks"] if rank(q[0]) < (1 if p["green"] else 2)):
            b = book(pid)
            if b not in have:
                have |= books(db, [b])
            if t in have.get(b, ()):
                break
        else:
            t, b, pid = "ce_ground01.desgreengrass" if p["green"] else "concretenewb256", "argalcode", None
        key = f"mend {t} {b}"
        looks.setdefault(key, dict(texture=t, book=b, surface=1 if any(w in t for w in ("conc", "pave", "tar", "road")) else 9, period=round(p["scale"].get(t, 10.), 1)))
        if pid is not None and len(seen[b]) < 12:
            seen[b].add(pid)
        n = looks[key]["period"]
        rows += [dict(p=f, uv=tuple((q[0]/n, q[1]/n) for q in f), look=key, lift=(0, 0, 0)) for f in p["faces"]]
    lights = {b: light(db, pids) for b, pids in seen.items()}
    from pe_terrain_guard import Field
    plate = Field([r["p"] for r in rows])
    open_places = [k for h in holes for k in h if not plate.at(k[0]*FIND+.1, k[1]*FIND+.1)]
    folder = ROOT/"analysis/regions"/region
    folder.mkdir(parents=True, exist_ok=True)
    (folder/"mend.pickle").write_bytes(pickle.dumps(dict(faces=rows, looks=looks, light={b: v for b, v in lights.items() if v}, copies=copies, plates=[{k: v for k, v in p.items() if k != "faces"} for p in plates]), 4))
    print(len(holes), "holes,", round(sum(p["size"] for p in plates+left)), "square units;", len(plates), "closed with", len(rows), "faces,", len(open_places), "places still open;", len(copies), "models with a missing texture get another one")
    for r in left:
        print("  LEFT", r["at"], round(r["size"]), r["why"])
    for t, names in open_.items():
        print("  STILL BLANK", t, names[:6])
    for i, j in open_places[:10]:
        print("  STILL OPEN", round(i*FIND), round(j*FIND))
    return int(bool(open_ or left or open_places))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
