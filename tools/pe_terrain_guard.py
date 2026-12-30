"""Check a road release against the ground it was cut into, by decoding both packages.

It reads the packaged files, not the plan, so it also catches faults made while writing them.
pe_terrain_guard.py <area> [--package folder]
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from io import BytesIO
from math import floor, hypot
from pathlib import Path
from random import Random
from struct import unpack_from
import json
import pickle

import pe_world_formats as fmt
from pe_road_geometry import col_triangles, render_triangles
from pe_settings import settings  # noqa: E402

REACH = 40.
key = lambda p: tuple(round(v*128) for v in p)
face_key = lambda f: min((f[i], f[(i+1) % 3], f[(i+2) % 3]) for i in range(3))


def decoded(read, paths, names=None, stem=None):
    """{model: dict(origin, draw, solid)} in world places for chosen tiles and for models whose name starts with stem."""
    spots, wanted = {}, set(names or ())
    for path in paths:
        if path.endswith(".ipl"):
            for r in fmt.ipl(read(path), lambda *a: None):
                spots[r.authored_name] = r.position
    pick = lambda n: n in wanted or stem and n.startswith(stem)
    found = defaultdict(dict)
    for path in paths:
        if not path.endswith(".img"):
            continue
        data = read(path)
        rows = [(n, s, z) for _, n, s, z in fmt.img_directory(BytesIO(data), len(data))]
        if not any(pick(n[:-4]) for n, _, _ in rows if n.endswith(".dff")):
            continue
        for name, start, size in rows:
            raw = data[start:start+size]
            base = name[:-4]
            if name.endswith(".dff") and (pick(base) or base.startswith("lod") and pick(base[3:])):
                kind, n = ("draw", base) if pick(base) else ("far", base[3:])
                o = spots[n]
                found[n][kind] = [tuple(tuple(a+b for a, b in zip(p, o)) for p in f) for f in render_triangles(raw)]
            elif name.endswith(".col"):
                for n, _, _, at, _ in fmt.col(raw):
                    if pick(n):
                        o = spots[n]
                        found[n]["solid"] = [tuple(tuple(a+b for a, b in zip(p, o)) for p in f) for f in col_triangles(raw, at, n)]
                        faces = at+4+unpack_from("<I", raw, at+100)[0]
                        found[n]["surface"] = [raw[faces+8*k+6] for k in range(len(found[n]["solid"]))]
    return dict(found)


class Field:
    def __init__(self, faces, size=12.5):
        self.size, self.cells = size, defaultdict(list)
        for f in faces:
            xs, ys = [p[0] for p in f], [p[1] for p in f]
            for i in range(floor(min(xs)/size), floor(max(xs)/size)+1):
                for j in range(floor(min(ys)/size), floor(max(ys)/size)+1):
                    self.cells[i, j].append(f)

    def at(self, x, y):
        out = []
        for a, b, c in self.cells.get((floor(x/self.size), floor(y/self.size)), ()):
            d = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if abs(d) < 1e-6:
                continue
            u = ((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/d
            v = ((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/d
            if u >= -1e-5 and v >= -1e-5 and u+v <= 1.00001:
                out.append(a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]))
        return out


def once(faces):
    return list({face_key(tuple(map(key, f))): f for f in faces}.values())


def compare(old, new, roads, rim, accepted=()):
    """Rules, as [(title, passed, detail)]. old and new are the ground tiles, roads the road models, rim the road's outline.

    accepted: [(x, y, radius, limit)] places where the ground may move more, each shown to the owner.
    """
    results = []
    rule = lambda title, passed, detail: results.append((title, bool(passed), detail))
    # ---- drawn and solid agree ----
    apart = 0
    for models in (new, roads):
        for m in models.values():
            drawn = {face_key(tuple(map(key, f))) for f in m["draw"]}
            up = [(f[0], f[2], f[1]) for f in m["solid"] if (f[2][0]-f[0][0])*(f[1][1]-f[0][1])-(f[2][1]-f[0][1])*(f[1][0]-f[0][0]) > 1e-9]  # upright kerbs are not in the drawn list
            solid = {face_key(tuple(map(key, f))) for f in up}
            apart += len(drawn ^ solid)
    rule("collision matches what is drawn", not apart, f"{apart} faces differ in {len(new)} ground tiles and {len(roads)} road models")
    rule("every tile kept a distant copy", all(m.get("far") and len(once(m["far"])) == len(once(m["draw"])) for m in new.values()), f"{len(new)} tiles")
    # ---- ground away from the road is untouched ----
    edge = defaultdict(list)
    for a, b in rim:
        n = max(1, round(hypot(b[0]-a[0], b[1]-a[1])/2))
        for k in range(n):
            t = (k+.5)/n
            x, y = a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])
            edge[floor(x/REACH), floor(y/REACH)].append((x, y))
    def distance(x, y):
        i, j = floor(x/REACH), floor(y/REACH)
        return min((hypot(px-x, py-y) for a in (-1, 0, 1) for b in (-1, 0, 1) for px, py in edge.get((i+a, j+b), ())), default=REACH*1.01)
    before = {face_key(tuple(map(key, f))) for m in old.values() for f in m["draw"]}
    after = {face_key(tuple(map(key, f))) for m in new.values() for f in m["draw"]}
    lost = [f for f in before-after if min(distance(p[0]/128, p[1]/128) for p in f) > REACH]
    added = [f for f in after-before if min(distance(p[0]/128, p[1]/128) for p in f) > REACH]
    rule("ground beyond 40 units from a road is identical", not lost and not added, f"{len(before & after)} of {len(before)} triangles identical, {len(lost)+len(added)} changed too far away")
    old_field, new_field = Field([f for m in old.values() for f in once(m["draw"])]), Field([f for m in new.values() for f in once(m["draw"])])
    road_faces = [f for m in roads.values() for f in once(m["draw"])]
    flat = [f for f in road_faces if abs((f[1][0]-f[0][0])*(f[2][1]-f[0][1])-(f[1][1]-f[0][1])*(f[2][0]-f[0][0])) > 1e-4]
    road_field = Field(flat)
    # ---- how far the ground moved, what covers it, and doubles ----
    random = Random(5)
    holes, doubled, low, moves, count = [], [], [], [], 0
    spots = [p for m in old.values() for f in once(m["draw"]) for p in [tuple(sum(q[c] for q in f)/3 for c in (0, 1))]]
    spots += [(x+random.uniform(-6, 6), y+random.uniform(-6, 6)) for x, y in spots for _ in range(3)]
    for x, y in spots:
        was = old_field.at(x, y)
        if not was:
            continue
        count += 1
        ground, road = new_field.at(x, y), road_field.at(x, y)
        if not ground and not road:
            holes.append((round(x, 1), round(y, 1)))
        elif ground and road:
            doubled.append((round(x, 1), round(y, 1), round(max(road)-max(ground), 2)))
        elif len(ground) > 1 and max(ground)-min(ground) > .01 and len(was) == 1:
            doubled.append((round(x, 1), round(y, 1), 0))
        if ground:
            moves.append((abs(max(ground)-max(was)), round(x), round(y)))
    rule("no holes between road and ground", not holes, f"{count} places looked at, {len(holes)} holes {holes[:4]}")
    rule("one surface at every place", len(doubled) <= count*2e-4, f"{len(doubled)} doubled {doubled[:4]}")
    moves.sort()
    free = [m for m in moves if m[0] > 6 and not any(hypot(m[1]-x, m[2]-y) <= r and m[0] <= top for x, y, r, top in accepted)]
    rule("ground beside roads moves less than 6", not free, f"{len([m for m in moves if m[0] > 6])} places over 6, {len(free)} not accepted, nine in ten places under {moves[int(.9*len(moves))][0]:.2f}, most {moves[-1][0]:.2f} at {moves[-1][1:]}")
    # ---- the ground's own open edges must lie on its old outer edge or on the road's edge ----
    def open_edges(faces):
        c = Counter((a, b) for f in faces for a, b in zip(map(key, f), map(key, (*f[1:], f[0]))))
        return {e for e in c if e[::-1] not in c}, {e for e in c if c[e] > 1}
    was_open, was_twice = open_edges(f for m in old.values() for f in once(m["draw"]))
    now_open, twice = open_edges(f for m in new.values() for f in once(m["draw"]))
    def lay_double(a, b):  # two ground plans overlapped here before
        x, y = (a[0]+b[0])/256, (a[1]+b[1])/256
        size = hypot(b[0]-a[0], b[1]-a[1]) or 1
        nx, ny = .05*(b[1]-a[1])/size, -.05*(b[0]-a[0])/size
        return any(len(old_field.at(x+k*nx, y+k*ny)) > 1 for k in (-1, 1))
    fresh = [(round(a[0]/128, 1), round(a[1]/128, 1)) for a, b in twice-was_twice if not lay_double(a, b)]
    lines = defaultdict(list)
    for a, b in [(tuple(v/128 for v in a), tuple(v/128 for v in b)) for a, b in was_open]+list(rim):
        for i in range(floor(min(a[0], b[0])/12.5)-1, floor(max(a[0], b[0])/12.5)+2):
            for j in range(floor(min(a[1], b[1])/12.5)-1, floor(max(a[1], b[1])/12.5)+2):
                lines[i, j].append((a, b))
    def met(a, b):  # something at the same height continues on the other side
        x, y, z = ((p+r)/256 for p, r in zip(a, b))
        size = hypot(b[0]-a[0], b[1]-a[1])/128 or 1
        nx, ny = (b[1]-a[1])/128/size, -(b[0]-a[0])/128/size
        return any(abs(h-z) < .05 for h in new_field.at(x+.01*nx, y+.01*ny)+road_field.at(x+.01*nx, y+.01*ny))
    def beside(x, y, z):
        for a, b in lines.get((floor(x/12.5), floor(y/12.5)), ()):
            d = (b[0]-a[0])**2+(b[1]-a[1])**2
            t = max(0, min(1, ((x-a[0])*(b[0]-a[0])+(y-a[1])*(b[1]-a[1]))/d)) if d else 0
            if hypot(a[0]+t*(b[0]-a[0])-x, a[1]+t*(b[1]-a[1])-y) < .03 and abs(a[2]+t*(b[2]-a[2])-z) < .6:
                return True
        return False
    cracks = [(round(x, 1), round(y, 1), round(z, 2)) for a, b in now_open for x, y, z in [((a[0]+b[0])/256, (a[1]+b[1])/256, (a[2]+b[2])/256)] if not beside(x, y, z) and not met(a, b)]
    wet = [c for c in cracks if c[2] <= -.25]  # below the water, where two ground plans meet
    cracks = [c for c in cracks if c[2] > -.25]
    rule("no cracks in the ground", not cracks and not fresh, f"{len(now_open)} open edges, {len(cracks)} away from the road and the old outer edge {cracks[:5]}, {len(wet)} more under water, {len(twice)} doubled, {len(was_twice)} before, {len(fresh)} where the ground was single {fresh[:4]}")
    steps, looked = [], 0
    for a, b in rim:
        size = hypot(b[0]-a[0], b[1]-a[1])
        if size < .1:
            continue
        nx, ny = (b[1]-a[1])/size, -(b[0]-a[0])/size
        for t in (.25, .75):
            x, y, z = (p+t*(r-p) for p, r in zip(a, b))
            beyond = new_field.at(x+.01*nx, y+.01*ny)
            if beyond:
                looked += 1
                step = min(abs(h-z) for h in beyond)
                if step >= .15 and not any(hypot(x-u, y-v) <= r for u, v, r, _ in accepted):  # a kerb is .15; bends leave slivers .02 wide
                    steps.append((round(step, 2), round(x), round(y)))
    steps.sort(reverse=True)
    rule("road and ground meet without a step", not steps, f"{looked} places along road edges, {len(steps)} with a step as high as a kerb {steps[:6]}")
    return results


def check(root, area_name, package=None):
    area = settings(root, "road_areas")[area_name]
    folder = root/"analysis/regions"/area_name
    staged = json.loads((folder/"staged.json").read_text())
    package = Path(package) if package else root/staged["package"]
    manifest = json.loads((package/"manifest.json").read_text())
    parent = None
    for path in (root/"analysis").rglob(f"trial_packages/{staged['parent']}"):
        parent = path
        break
    before = json.loads((parent/"manifest.json").read_text())
    tiles = manifest["coverage"]["regions"]["built"][area_name]["replaced_tiles"]
    read = lambda base: lambda p: (base/"payload"/p).read_bytes()
    from pe_road_cut import ground_plan
    stem = tuple(ground_plan(root, n)[1] for n in ([area["plan"]] if isinstance(area["plan"], str) else area["plan"]))
    count = len([1 for _ in tiles])
    new = decoded(read(package), manifest["coverage"]["regions"]["files"], None, stem)
    old = decoded(read(parent), before["coverage"]["regions"]["files"], None, stem)
    roads = decoded(read(package), manifest["coverage"]["regions"]["files"], None, area["stem"])
    with (folder/"roads.pickle").open("rb") as handle:
        rim = pickle.load(handle)["rim"]
    results = compare(old, new, roads, rim, [(*a["at"], a["radius"], a["limit"]) for a in area.get("accepted", ())])
    results.append(("only listed tiles changed", all(old[n] == new[n] for n in old if n not in tiles) and set(old) == set(new), f"{count} of {len(old)} tiles replaced"))
    (folder/"guard.json").write_text(json.dumps([dict(check=t, passed=p, detail=d) for t, p, d in results], indent=1))
    return results


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("area")
    parser.add_argument("--package")
    args = parser.parse_args()
    rows = check(Path(__file__).resolve().parents[1], args.area, args.package)
    for title, passed, detail in rows:
        print("PASS" if passed else "FAIL", "|", title, "|", detail)
    raise SystemExit(0 if all(r[1] for r in rows) else 1)
