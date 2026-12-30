"""Check that no object touches a road or bridge and that the no-object zones are kept: pe_object_clear.py <area> [<area> ...] [--staged file.ipl]

An area is a folder of analysis/regions with roads.pickle (streets and roads) or highway.pickle (raised roads and
interchanges). Both the original objects that are still in the installed game and everything our releases placed are read.

  TOUCH  real geometry of an object lies in the space over a road (0.35 to 5 above the surface), or goes through a deck
  NEAR   the object's foot or crown breaks a distance in config/object_rules.json

Ends with an error when anything we placed ourselves touches a road, so it can stand in the build procedure.
Writes analysis/regions/<area>/object_clear.json.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import ceil, floor, hypot
from multiprocessing import Pool
from pathlib import Path
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
import pe_world_formats as fmt  # noqa: E402
from pe_clear_zones import Zones, built, kind_of, rules  # noqa: E402
from pe_layers import feet  # noqa: E402
from pe_map_game import TARGET, registered  # noqa: E402
from pe_region_surfaces import index  # noqa: E402

GROUND = {"ground", "road or paving", "water", "detail layer", "overlay", "night light", "interior", "roof part", "railway", "unknown", "unfinished model"}
LOW, HIGH = .35, 5.
PATCH = 60.  # wider than this both ways, a plant model is a piece of overgrown ground


@lru_cache(None)
def survey():
    """{model name: what the city survey says about it}."""
    return {v["name"]: v for v in json.loads((ROOT/"data/city-survey/models.json").read_text("utf-8")).values()}


def replaced():
    """Original placement lists that our own copies stand in for in the working copy."""
    def lists(root):
        return {a.split(None, 1)[1].strip().lower().replace("\\", "/") for a in (root/"data/gta.dat").read_text("latin-1").splitlines() if a[:4].lower() == "ipl "}
    return lists(ROOT/"game")-lists(TARGET)


def objects(box, extra=()):
    """Every object in a box: dict(name, sort, pos, quat, dff, ours). dff is (archive, offset, size)."""
    x0, y0, x1, y1 = box
    gone, db, info, out = replaced(), index(ROOT), survey(), []
    for name, x, y, z, a, b, c, d, f, path, off, size, listed in db.execute("""select lower(i.name),p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,a.path,a.byte_offset,a.stored_bytes,l.path from placement_spatial s join placement p on p.id=s.id
            join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id join asset a on a.id=b.dff_id join asset l on l.id=p.asset_id
            where p.interior in (0,13) and p.is_lod=0 and s.maxx>=? and s.minx<=? and s.maxy>=? and s.miny<=?""", (x0, x1, y0, y1)):
        if listed.lower().replace("\\", "/").removeprefix("game/") not in gone and name in info:
            out.append(dict(name=name, sort=info[name]["type"], pos=(x, y, z), quat=fmt.instance_rotation((a, b, c, d), f or 0), dff=(path, off or 0, size), ours=False))
    where = {}
    known = {(n, round(x, 1), round(y, 1)) for n, x, y in db.execute("select lower(authored_name),x,y from placement where x between ? and ? and y between ? and ?", (x0-61, x1+61, y0-61, y1+61))}
    quiet = lambda *a: None
    for p in [*registered(), *map(Path, extra)]:
        if p.suffix.lower() != ".ipl" or not p.exists():
            continue
        for row in fmt.ipl(p.read_bytes(), quiet):
            name = (row.authored_name or "").lower()
            x, y = row.position[:2]
            if name not in info or not (x0-60 <= x <= x1+60 and y0-60 <= y <= y1+60):
                continue  # models we made ourselves are ground and roads
            if name not in where:
                found = db.execute("select a.path,a.byte_offset,a.stored_bytes from ide i join model_binding b on b.ide_id=i.id join asset a on a.id=b.dff_id where lower(i.name)=? limit 1", (name,)).fetchone()
                where[name] = found and (found[0], found[1] or 0, found[2])
            if where[name]:
                out.append(dict(name=name, sort=info[name]["type"], pos=tuple(row.position), quat=fmt.instance_rotation(tuple(row.rotation), 0), dff=where[name], ours="" if (name, round(x, 1), round(y, 1)) in known else p.parent.name))  # known: an original in our copy of its list
    return out


@lru_cache(2000)
def faces(dff):
    from common import model_faces
    path, off, size = dff
    try:
        with (ROOT/path).open("rb") as h:
            h.seek(off)
            return [t[:4] for t in model_faces(h.read(size))]
    except Exception:  # models the reader cannot open: judged by their foot only
        return None


def touch(o, zones):
    """Where the object's faces lie in the space over a road: (road, x, y, height over the road, faces) or None."""
    shape = faces(o["dff"])
    if not shape:
        return None
    memo, best, hits = {}, None, 0

    def world(p):
        if p not in memo:
            memo[p] = fmt.transform(p, o["pos"], o["quat"])
        return memo[p]
    pts = [world(p) for f in shape for p in f[:3]]
    x0, y0, x1, y1 = min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)
    reach = hypot(x1-x0, y1-y0)/2
    under = -LOW if min(x1-x0, y1-y0) > PATCH else 1.2  # a patch of ground may touch a deck from below, but not come through it
    rows = [r for r in zones.near((x0+x1)/2, (y0+y1)/2, reach+16) if x0-r[5]-4 < r[2] < x1+r[5]+4 and y0-r[5]-4 < r[3] < y1+r[5]+4]
    if not rows:
        return None
    for f in shape:
        if "shad" in f[3]:
            continue
        a, b, c = map(world, f[:3])
        low, high = min(a[2], b[2], c[2]), max(a[2], b[2], c[2])
        near = [r for r in rows if low < r[4]+HIGH and high > r[4]-(under if r[6] else -LOW) and min(a[0], b[0], c[0]) < r[2]+r[5]+4 and max(a[0], b[0], c[0]) > r[2]-r[5]-4 and min(a[1], b[1], c[1]) < r[3]+r[5]+4 and max(a[1], b[1], c[1]) > r[3]-r[5]-4]
        if not near:
            continue
        size = max(hypot(q[0]-p[0], q[1]-p[1], q[2]-p[2]) for p, q in ((a, b), (b, c), (c, a)))
        n = max(1, min(24, ceil(size/1.2)))
        for i in range(n+1):
            for j in range(n+1-i):
                u, v = i/n, j/n
                x, y, z = (p+(q-p)*u+(r-p)*v for p, q, r in zip(a, b, c))
                k = min(near, key=lambda r: (r[2]-x)**2+(r[3]-y)**2)
                dx, dy = k[7]
                if abs(-(x-k[2])*dy+(y-k[3])*dx) < k[5]-.15 and abs((x-k[2])*dx+(y-k[3])*dy) < 5 and k[4]+(-under if k[6] else LOW) < z < k[4]+HIGH:
                    hits += 1
                    if best is None:
                        best = k[0], round(x), round(y), round(z-k[4], 1)
                    break
            else:
                continue
            break
    return (*best, hits) if best else None


@lru_cache(None)
def shape_of(name):
    """Where an original model's shape lies, or None."""
    found = index(ROOT).execute("select a.path,a.byte_offset,a.stored_bytes from ide i join model_binding b on b.ide_id=i.id join asset a on a.id=b.dff_id where lower(i.name)=? limit 1", (name.lower(),)).fetchone()
    return found and (found[0], found[1] or 0, found[2])


def reaches(row, zones):
    """The same test for an object of a city plan (name, at, quat) that isn't in the game yet."""
    dff = shape_of(row["name"])
    return touch(dict(dff=dff, pos=tuple(row["at"]), quat=tuple(row["quat"])), zones) if dff else None


_zones = None


def start(rows, spots, stars):
    global _zones
    _zones = Zones(rows, spots, stars)


def judge(group):
    out = []
    for o in group:
        info = survey()[o["name"]]
        low, high = info["low"], info["high"]
        stands = feet().get(o["name"].lower(), ((low[0]+high[0])/2, (low[1]+high[1])/2))[:2]  # the pole of a lamp or signal, not the middle of its arm
        foot = fmt.transform((*(stands if o["sort"] != "plant" else (0, 0)), low[2]), o["pos"], o["quat"])
        half = min(high[0]-low[0], high[1]-low[1])/2
        kind = kind_of(o["name"], o["sort"])
        hit = touch(o, _zones)
        why = None if kind == "building" and half > 6 else _zones.why(*foot, kind, 0 if kind in ("lamp", "sign") else min(half, 6) if o["sort"] == "plant" else 0, high[2]-low[2])
        if hit or why:
            out.append(dict(name=o["name"], kind=kind, at=[round(v, 1) for v in foot], ours=o["ours"], touch=hit, near=why))
    return out


def check(areas, extra=()):
    """Findings around the roads of one or more areas that belong together."""
    rows, spots, stars = [], [], []
    for a in areas:
        r, s, t = built(a)
        rows, spots, stars = rows+r, spots+s, stars+t
    box = min(r[2] for r in rows)-60, min(r[3] for r in rows)-60, max(r[2] for r in rows)+60, max(r[3] for r in rows)+60
    zones = Zones(rows, spots, stars)
    todo, shapeless = defaultdict(list), defaultdict(int)
    for o in objects(box, extra):
        info = survey()[o["name"]]
        if "low" not in info:  # a model without a shape: it has no size to compare
            shapeless[o["name"]] += 1
            continue
        half = max(map(abs, (*info["low"][:2], *info["high"][:2])))
        if o["sort"] not in GROUND and any(hypot(r[2]-o["pos"][0], r[3]-o["pos"][1]) < r[5]+half+26 for r in zones.near(*o["pos"][:2], half+30)):
            todo[floor(o["pos"][0]/150), floor(o["pos"][1]/150)].append(o)
    if shapeless:
        print("  not looked at, models without a shape:", dict(shapeless))
    n = max(2, min(12, (os.cpu_count() or 4)-2))
    with Pool(n, start, (rows, spots, stars)) as pool:
        return [f for part in pool.imap_unordered(judge, sorted(todo.values(), key=len, reverse=True)) for f in part], sum(map(len, todo.values()))


def main(args):
    extra = [a for a in args if a.lower().endswith(".ipl")]
    areas = [a for a in args if not a.startswith("--") and a not in extra]
    found, looked = check(areas, extra)
    found.sort(key=lambda f: (not f["touch"], not f["ours"], f["name"]))
    folder = ROOT/"analysis/regions"/areas[0]
    (folder/"object_clear.json").write_text(json.dumps(dict(areas=areas, looked=looked, found=found), indent=1), "utf-8")
    touching, near = [f for f in found if f["touch"]], [f for f in found if not f["touch"]]
    print(f"{'+'.join(areas)}: {looked} objects near roads; {len(touching)} touch a road or bridge ({sum(bool(f['ours']) for f in touching)} placed by us), {len(near)} more stand too close ({sum(bool(f['ours']) for f in near)} placed by us)")
    for f in touching[:60]:
        print("TOUCH", "ours    " if f["ours"] else "original", f["name"], f["kind"], f["at"], "in", *f["touch"])
    for (ours, kind, road), n in Counter((bool(f["ours"]), f["kind"], f["near"].split("(")[-1].split(")")[0] if "(" in f["near"] else f["near"].split(" of ")[0].split(" over ")[0][-40:]) for f in near).most_common(25):
        print("NEAR ", "ours    " if ours else "original", kind, road, n)
    return not any(f["ours"] for f in touching)


if __name__ == "__main__":
    raise SystemExit(0 if main(sys.argv[1:]) else 1)
