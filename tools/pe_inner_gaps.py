"""Fill the small gaps inside finished land from their own surroundings.

select  find gaps with no original ground at all and list them in config/inner_gaps.json
plan    plan every listed gap (heights, texture and light from its edges)
review  list plans that may look wrong, to judge before staging
stage   package all of them as one reversible release
check   decode the package and check every gap
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from math import ceil, floor, hypot
from multiprocessing import Pool
from os import environ
from pathlib import Path
from statistics import median
from struct import iter_unpack, unpack_from
import json
import pickle

import pe_world_formats as fmt
from pe_cumulative_construction import append_resources, stage_release, supersede
from pe_landmass_atlas import inferred_water, write
from pe_region_surfaces import Bins, exposed_edges, finished_faces, index, upward, world_faces
from pe_region_terrain import PauseMap, Region, load, smoothstep, wall_below
from pe_texture_color import fades_badly, levels
from pe_world_build import digest, encoded, file_hash
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
NAME, CELL, STEP = environ.get("PE_GAPS", "inner-gaps"), 62.5, 12.5  # PE_GAPS=inner-gaps-2 works on the second set; a new set also needs an entry in config/regions.json
FOLDER = ROOT/"analysis/regions"/NAME
LIST = ROOT/f"config/{NAME.replace('-', '_')}.json"
GROUND = ("grass", "grs", "dirt", "mud", "sand", "soil", "ground", "forest", "gravel", "crop", "field", "rock", "cliff", "mount", "desert", "scrub", "swamp")
PAVED = ("road", "tar_", "hiway", "highway", "curb", "conc", "line", "pave", "sidew", "cros", "kerb", "bridge", "rail", "trax", "wall", "brick", "roof",
         "tree", "leaves", "fence", "window", "shadow", "water", "door", "tile", "carpark", "asph", "junct", "block", "sign", "bark", "plant", "bush", "seabed")
COMMON = "argalcode"  # a large stock dictionary of ground textures, for places with only roads around


def around(k):
    return (k[0]+1, k[1]), (k[0]-1, k[1]), (k[0], k[1]+1), (k[0], k[1]-1)


def pieces(cells, link=around):
    todo, found = set(cells), []
    while todo:
        queue = [todo.pop()]
        for k in queue:
            for n in link(k):
                if n in todo:
                    todo.remove(n)
                    queue.append(n)
        found.append(sorted(queue))
    return sorted(found, key=lambda q: (-len(q), q))


# ---- select

def surfaces_in(job):
    """Height of any original surface, whichever way it faces, at a block's sample points."""
    (x0, y0, x1, y1), wanted = job
    tops, files, blocked = {}, {}, set()
    rows = index(ROOT).execute("""select p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,a.path,a.byte_offset,a.stored_bytes,s.minx,s.miny,s.maxx,s.maxy
        from placement p join model_binding b on b.id=p.binding_id join asset a on a.id=b.dff_id join placement_spatial s on s.id=p.id
        where p.interior=0 and p.is_lod=0 and lower(coalesce(p.authored_name,'')) not like 'lod%'
        and s.maxx>=? and s.minx<=? and s.maxy>=? and s.miny<=? and max(s.maxx-s.minx,s.maxy-s.miny)>8""", (x0, x1, y0, y1)).fetchall()
    for x, y, z, a, b, c, d, flags, path, offset, size, u0, v0, u1, v1 in rows:
        touched = [(i, j) for i in range(floor(u0/CELL), floor(u1/CELL)+1) for j in range(floor(v0/CELL), floor(v1/CELL)+1) if (i, j) in wanted]
        if not touched:
            continue
        try:
            if path not in files:
                files[path] = open(ROOT/path, "rb")
            files[path].seek(offset or 0)
            faces = list(world_faces(files[path].read(size), (x, y, z), fmt.instance_rotation((a, b, c, d), flags or 0)))
        except (fmt.FormatError, IndexError, ValueError):
            if max(u1-u0, v1-v0) > 45:
                blocked.update(touched)  # the game may draw this one; leave the place alone
            continue
        for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in faces:
            i0, i1 = ceil(max(x0, min(ax, bx, cx))/STEP-.5), floor(min(x1-.01, max(ax, bx, cx))/STEP-.5)
            j0, j1 = ceil(max(y0, min(ay, by, cy))/STEP-.5), floor(min(y1-.01, max(ay, by, cy))/STEP-.5)
            det = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
            if i0 > i1 or j0 > j1 or abs(det) < 1e-3:
                continue
            for i in range(i0, i1+1):
                for j in range(j0, j1+1):
                    px, py = (i+.5)*STEP, (j+.5)*STEP
                    u, v = ((px-ax)*(cy-ay)-(cx-ax)*(py-ay))/det, ((bx-ax)*(py-ay)-(px-ax)*(by-ay))/det
                    if u >= -1e-6 and v >= -1e-6 and u+v <= 1.000001:
                        tops[i, j] = max(tops.get((i, j), -1e9), az+u*(bz-az)+v*(cz-az))
    return tops, blocked


def select():
    world = json.loads((ROOT/"analysis/region_boundaries/world.json").read_text("utf-8"))
    built, missing = {tuple(k) for k in world["built"]}, {(a, b) for a, b, _ in world["missing"]}
    parts = pieces(missing)
    big = [q for q in parts if len(q)*CELL**2 > 5e6]
    small = [q for q in parts if len(q)*CELL**2 <= 5e6 and len(q) > 1]
    jobs = defaultdict(set)
    for q in small:
        for k in q:
            jobs[k[0]//16, k[1]//16].add(k)
    tops, blocked = {}, set()
    with Pool(10) as pool:
        for part, bad in pool.imap_unordered(surfaces_in, [((i*1000, j*1000, i*1000+1000, j*1000+1000), v) for (i, j), v in jobs.items()]):
            tops.update(part)
            blocked |= bad
    pause, chosen, left = PauseMap(ROOT), [], []
    for q in small:
        count = Counter()
        for i, j in q:
            for a in range(5):
                for b in range(5):
                    k = i*5+a, j*5+b
                    count["wet" if inferred_water(pause.color((k[0]+.5)*STEP, (k[1]+.5)*STEP)) else "bed" if tops.get(k, 0) < -2 else "ground" if k in tops else "none"] += 1
        total = sum(count.values())
        sides = [n for k in q for n in around(k) if n not in set(q)]
        joined = sum(n in built for n in sides)/len(sides)
        why = ("ground the reader cannot open" if set(q) & blocked else "original ground below sea level" if count["bed"] > .3*total
               else "island or loose coast" if joined < .1 else "mostly covered already" if count["none"] < .5*total else None)
        (left if why else chosen).append((q, why))
    # Gaps close to each other are planned together so their ground meets.
    owner = {k: n for n, (q, _) in enumerate(chosen) for k in q}
    def link(n):
        return {owner[a+i, b+j] for a, b in chosen[n][0] for i in range(-4, 5) for j in range(-4, 5) if (a+i, b+j) in owner}
    groups = [sorted(k for n in g for k in chosen[n][0]) for g in pieces(range(len(chosen)), link)]
    groups.sort(key=lambda q: (-len(q), q))
    prefix = {"inner-gaps": "gap", "inner-gaps-2": "mor", "inner-gaps-4": "wee"}.get(NAME, "tin")  # model names must differ between the sets
    rows = [dict(name=f"{prefix}{n:02}", box=box(q), area=round(len(q)*CELL**2/1e6, 3), cells=q) for n, q in enumerate(groups)]
    write(LIST, ("[\n"+",\n".join(json.dumps(r) for r in rows)+"\n]\n").encode())
    print(len(rows), "groups from", len(chosen), "gaps,", round(sum(r["area"] for r in rows), 2), "km2; three large areas kept for later:", len(big))
    reasons = defaultdict(list)
    for q, why in left:
        reasons[why].append(q)
    for why, qs in reasons.items():
        print("left alone:", why, len(qs), "gaps", round(sum(map(len, qs))*CELL**2/1e6, 2), "km2, largest", [box(q) for q in qs[:3]])
    for r in rows[:12]:
        print(r["name"], r["area"], r["box"])


def box(cells):
    return [min(k[0] for k in cells)*CELL, min(k[1] for k in cells)*CELL, (max(k[0] for k in cells)+1)*CELL, (max(k[1] for k in cells)+1)*CELL]


# ---- plan

class Looks:
    """Ground textures of finished models: average light, size on the ground and dictionary."""
    def __init__(self):
        self.db, self.models, self.dictionaries = index(ROOT), {}, {}

    def textures(self, stem):
        if stem not in self.dictionaries:
            row = self.db.execute("select path,byte_offset,stored_bytes from asset where stem=? and member like '%.txd' order by priority desc", (stem,)).fetchone()
            found = {}
            if row:
                with (ROOT/row[0]).open("rb") as handle:
                    handle.seek(row[1] or 0)
                    try:
                        found = {n: c[0] for n, w, _, c in levels(handle.read(row[2])) if not fades_badly(c, w)}
                    except (fmt.FormatError, ValueError, IndexError):
                        pass
            self.dictionaries[stem] = found
        return self.dictionaries[stem]

    def model(self, owner):
        """(dictionary, {texture: [area, metres per repeat, day light, night light]})"""
        if owner in self.models:
            return self.models[owner]
        path, offset, size, txd = self.db.execute("""select a.path,a.byte_offset,a.stored_bytes,i.txd from placement p
            join model_binding b on b.id=p.binding_id join asset a on a.id=b.dff_id join ide i on i.id=b.ide_id where p.id=?""", (owner,)).fetchone()
        with (ROOT/path).open("rb") as handle:
            handle.seek(offset or 0)
            raw = handle.read(size)
        found = {}
        for _, geos, _, _ in fmt.dff_clumps(raw):
            for version, g in geos:
                body, flags, count, verts, _, start = fmt.geometry_layout(g, version)
                if flags & 0x01000000 or not flags & (4 | 128):
                    continue
                at = 16 if fmt.rw_version(version) >= 0x34000 else 28
                colors = at if flags & 8 else None
                uv = at+(4*verts if flags & 8 else 0)
                names = [fmt.name(fmt.child(fmt.child(m, 6), 2)).lower() if fmt.child(m, 6) else "" for t, _, m in fmt.chunks(fmt.child(g, 8)) if t == 7]
                dark = next((bytes(e)[4:] for t, _, e in fmt.chunks(fmt.child(g, 3)) if t == 0x253f2f9 and len(e) >= 4+4*verts), None)
                points = list(fmt.geometry(g, version)[0])
                for b, a, m, c in iter_unpack("<4H", body[start:start+8*count]):
                    if m >= len(names) or not names[m]:
                        continue
                    p, q, r = points[a], points[b], points[c]
                    size_xy = abs((q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))/2
                    (s0, t0), (s1, t1), (s2, t2) = (unpack_from("<2f", body, uv+8*i) for i in (a, b, c))
                    size_uv = abs((s1-s0)*(t2-t0)-(t1-t0)*(s2-s0))/2
                    if size_xy < .5 or size_uv < 1e-6:
                        continue
                    row = found.setdefault(names[m], [0., [], [0.]*3, [0.]*3])
                    row[0] += size_xy
                    row[1].append((size_xy/size_uv)**.5)
                    for i in range(3):
                        day = body[colors+4*a+i] if colors else 110
                        row[2][i] += size_xy*day
                        row[3][i] += size_xy*(dark[4*a+i] if dark else .3*day)
        found = {n: [w, median(s), [v/w for v in d], [v/w for v in k]] for n, (w, s, d, k) in found.items()}
        self.models[owner] = txd.lower(), found
        return self.models[owner]


PLAIN = ("beachbx_sfw_grass_128hv", "ce_ground01.desgreengrass", "ce_ground10.sw_grass01", "beach_sfs.ws_drysand", "ce_farmxref.forestfloor256")  # already used and approved in the bay
STRIPED = ("trans", "blend", "blnd", "mix", "edge", "track", "tyre", "crop", "field")  # look wrong when repeated over open ground


def natural(name):
    return any(w in name for w in GROUND) and not any(w in name for w in PAVED)


def loose_objects(models, looks):
    """Trees, signs and small buildings that the category list does not mark as such."""
    found = set()
    for pid, kind, title, faces in models:
        if not faces or not isinstance(pid, int):
            continue
        x, y, z = (max(p[c] for f in faces for p in f)-min(p[c] for f in faces for p in f) for c in range(3))
        if kind == "road" and max(x, y) < 25 and z > 5 or kind == "vegetation" and max(x, y) < 70 and sum(map(upward, faces)) < .5*len(faces):
            found.add(pid)
        elif kind not in ("road", "terrain", "vegetation") and max(x, y) < 130 and z > 8:
            rows = looks.model(pid)[1]
            if sum(r[0] for n, r in rows.items() if natural(n)) < .3*sum(r[0] for r in rows.values()):
                found.add(pid)
    return found


def small_seabed(face, area, longest=16.):
    """Large sunken triangles cut to a finer size, so only their part under mapped land is replaced.

    Always halving the longest edge gives neighbours the same new points along the edge they share.
    """
    if max(p[2] for p in face) >= -1 or (max(p[0] for p in face) < area[0] or min(p[0] for p in face) > area[2]
                                         or max(p[1] for p in face) < area[1] or min(p[1] for p in face) > area[3]):
        return [face]
    out, stack = [], [tuple(face)]
    while stack:
        f = stack.pop()
        size, i = max((round(hypot(f[i][0]-f[i-2][0], f[i][1]-f[i-2][1]), 3), i) for i in range(3))
        if size <= longest:
            out.append(f)
            continue
        a, b, c = f[i], f[i-2], f[i-1]
        half = tuple((v+w)/2 for v, w in zip(*sorted((a, b))))
        stack += [(a, half, c), (half, b, c)]
    return out


def without_seabed(models, land):
    """Leave out original sea bed lying where land is wanted; land(x, y) says where."""
    def sunk(face, title):
        x, y = (sum(p[c] for p in face)/3 for c in (0, 1))
        return max(p[2] for p in face) < (6 if (title or "").lower().startswith("seabed") else -1) and land(x, y)
    return [(pid, kind, title, [f for f in faces if not sunk(f, title)]) for pid, kind, title, faces in models]


def above_ground(face, level):
    """The part of a triangle above a level, as triangles facing the same way."""
    out = []
    for a, b in zip(face, (*face[1:], face[0])):
        if a[2] >= level:
            out.append(a)
        if (a[2] >= level) != (b[2] >= level):
            low, high = sorted((a, b))  # the same order for both triangles that share this edge
            t = (level-low[2])/(high[2]-low[2])
            out.append((low[0]+(high[0]-low[0])*t, low[1]+(high[1]-low[1])*t, level))
    return [(out[0], out[i], out[i+1]) for i in range(1, len(out)-1)]


def without_buried(models, land, level=1.5):
    """Cut original cliffs and walls off where they go underground, so new land meets them above water.

    Only planning uses the cut shapes; the models stay whole. Roads keep their ramps and tunnels.
    """
    out = []
    for pid, kind, title, faces in models:
        if kind != "road" and isinstance(pid, int):
            rest = []
            for f in faces:
                if min(p[2] for p in f) >= level:
                    rest.append(f)
                    continue
                part = above_ground(f, level)
                line = [p for q in part for p in q if p[2] == level] or f
                x, y = (sum(p[c] for p in line)/len(line) for c in (0, 1))
                rest.extend(part if land(x, y) else [f])
            faces = rest
        out.append((pid, kind, title, faces))
    return out


def without_raised(models, raised, objects=()):
    """Finished ground without objects and bridges, and the faces of those bridges."""
    ground, decks = [], []
    for pid, kind, title, faces in models:
        if pid in objects:
            continue
        rest = []
        for f in faces:
            low = raised.get((pid, floor(sum(p[0] for p in f)/120), floor(sum(p[1] for p in f)/120)))
            (decks if low is not None and min(p[2] for p in f) > low+3 else rest).append(f)
        ground.append((pid, kind, title, rest))
    return ground, decks


class Gap(Region):
    smallest_piece = 8 if NAME == "inner-gaps" else 3  # grid points; smaller pockets are left alone

    def __init__(self, entry, targets, flat):
        cells = [tuple(k) for k in entry["cells"]]
        self.targets, self.flat, self.looks = set(cells), flat, Looks()
        x, y, u, v = box(cells)
        self.area = entry["area"]
        extra = entry.get("settings", {})
        reach = 400
        config = dict(box=[x-200, y-200, u+200, v+200], longest=80, meet_foot_of_walls=True, seed=4100+int(entry["name"][3:]), sites=[], join_regions=True,
                      guides=bool(extra.get("guides")), far_banks_stand=False, model_ids=[33994, 35822], smallest_water=20000, bridge_width=2 if NAME in ("inner-gaps", "inner-gaps-2") else 1,
                      banks={"gap": dict(donors=[[x-reach, y-reach, u+reach, v+reach]] if self.area > .15 else [], relief=extra.get("relief", 3), grass="gap")})
        recipe = load(ROOT/"config/recipes/inner-gap.json")
        if not extra.get("tracks"):
            recipe.pop("tracks")
        super().__init__(ROOT, entry["name"], (config, recipe))
        # Flat ground made earlier stays where a larger gap will be planned later.
        self.keep = config["keep_existing"] = lambda a, b: (floor(a/CELL), floor(b/CELL)) in flat

    def usable(self, models):
        """Finished surfaces that this kind of region has to respect."""
        if NAME == "inner-gaps":
            return models
        # The later sets also cover original sea bed lying under mapped land.
        wanted = lambda x, y: (floor(x/CELL), floor(y/CELL)) in self.targets and not self.map.wet(x, y)
        reach = self.x, self.y, self.u, self.v
        return without_seabed([(pid, kind, title, [q for f in faces for q in small_seabed(f, reach)]) for pid, kind, title, faces in models], wanted)

    def survey(self):
        from pe_region_surfaces import water_polygons
        from pe_region_terrain import installed_extras, standing_walls
        area = self.x-60, self.y-60, self.u+60, self.v+60
        models, failed = finished_faces(ROOT, area)
        models += installed_extras(ROOT, area, self.keep, True)
        models = self.usable(models)
        self.objects = loose_objects(models, self.looks)
        models = without_raised(models, {}, self.objects)[0]
        everything = Bins()
        for pid, _, _, faces in models:
            for f in faces:
                if upward(f):
                    everything.add(f, pid)
        self.bridges = self.raised(models, exposed_edges(models, everything))
        models, decks = without_raised(models, self.bridges)
        self.finished, self.decks = Bins(), Bins()
        for f in decks:
            self.decks.add(f)
        for pid, _, _, faces in models:
            for f in faces:
                if upward(f) and min(p[2] for p in f) > -30:
                    self.finished.add(f, pid)
        self.top = {}
        for k in self.nodes():
            z = [h for h, _ in self.finished.heights(*self.at(k))]
            if z:
                self.top[k] = max(z)
        planes = Bins(100)
        for p in water_polygons(ROOT, area):
            for i in range(1, len(p)-1):
                planes.add((p[0], p[i], p[i+1]))
        self.sea = {k for k in self.nodes() if any(True for _ in planes.heights(*self.at(k)))}
        dry = self.shoreline({k for k in self.nodes() if not self.map.wet(*self.at(k))})
        cell = lambda k: tuple(floor(v/CELL) for v in self.at(k))
        open_land = {k for k in dry if k not in self.top and cell(k) not in self.flat}
        far = self.distance([k for k in open_land if cell(k) in self.targets], 90)
        land = {k for k in open_land if k in far}
        # Go on through neighbouring blocks wherever the game has no surface of any kind.
        wanted = {cell(k) for k in open_land}
        covered, blocked = surfaces_in(((self.x, self.y, self.u, self.v), wanted))
        bare = {k for k in open_land if cell(k) not in blocked and sum(
            (floor(self.at(k)[0]/STEP)+a, floor(self.at(k)[1]/STEP)+b) in covered for a in (-1, 0) for b in (-1, 0)) < 3}
        edge = list(land)
        for _ in range(28):
            edge = {n for k in edge for n in self.around(k) if n in bare and n not in land}
            land.update(edge)
        for q in pieces(land):
            if len(q) < self.smallest_piece:
                land -= set(q)
        if not land:
            return None
        self.land, self.bank, self.domain = land, dict.fromkeys(land, "gap"), set(land)
        off = self.distance(land, self.recipe["shore"]["offshore"])
        for k in off:
            if k not in dry and k not in self.top and cell(k) not in self.flat:
                self.domain.add(k)
                self.bank[k] = "gap"
        self.unwatered = sorted(k for k in self.domain-land if k not in self.sea)
        to_water, to_land = self.distance([k for k in self.nodes() if k not in dry]), self.distance(list(dry))
        self.shore = {k: to_water.get(k, 1e6) if k in dry else -to_land.get(k, 1e6) for k in self.nodes()}
        for _ in range(3):
            self.shore = {k: sum(self.shore.get(n, d) for n in (k, k, *self.around(k)))/6 for k, d in self.shore.items()}
        self.walls, self.models = standing_walls(models), models
        self.rim, self.segments = self.trace_rim([e for e in exposed_edges(models, self.finished) if min(e[0][2], e[1][2]) > -30])
        return len(land), len(failed)

    def raised(self, models, edges):
        """Pieces of bridge and viaduct: high above nearby edges, with an underside or ground beneath.

        Returns {(model, column, row): height of the ground there}, in 40-unit cells.
        """
        cells = defaultdict(list)
        for a, b, _, _ in edges:
            cells[floor((a[0]+b[0])/40), floor((a[1]+b[1])/40)].append(((a[2]+b[2])/2, hypot(b[0]-a[0], b[1]-a[1])))
        under = Bins()
        for pid, _, _, faces in models:
            for f in faces:
                (ax, ay, _), (bx, by, _), (cx, cy, _) = f
                if abs((bx-ax)*(cy-ay)-(cx-ax)*(by-ay)) > .5:
                    under.add(f, (pid, upward(f)))
        spans = {}
        for pid, _, _, faces in models:
            if faces:
                xs, ys = [p[0] for f in faces for p in f], [p[1] for f in faces for p in f]
                spans[pid] = max(max(xs)-min(xs), max(ys)-min(ys))
        votes = defaultdict(lambda: [0., 0., 1e9])
        for a, b, owner, _ in edges:
            z, x, y = ((p+q)/2 for p, q in ((a[2], b[2]), (a[0], b[0]), (a[1], b[1])))
            length = hypot(b[0]-a[0], b[1]-a[1])
            near = sorted(r for m in range(-2, 3) for n in range(-2, 3) for r in cells.get((floor(x/20)+m, floor(y/20)+n), ()))
            total, run, low = sum(r[1] for r in near), 0., z
            for h, size in near:  # the lowest quarter of nearby edges stands for the ground
                run += size
                if run >= .25*total:
                    low = h
                    break
            high = False
            if z > low+5:
                inside = x-1.5*(b[1]-a[1])/length, y+1.5*(b[0]-a[0])/length
                high = any(h < z-4 if up else pid == owner and h < z-.2 for h, (pid, up) in under.heights(*inside))
                # Roofs and towers: small models with nothing at the heights just below them.
                high |= z > low+12 and spans[owner] < 200 and not any(z-10 < h < z-3 for h, _ in near)
            row = votes[owner, floor(x/40), floor(y/40)]
            row[high] += length
            row[2] = min(row[2], low)
        found = {k: v[2] for k, v in votes.items() if v[1] > v[0]}
        for (pid, i, j), low in list(found.items()):  # the middle of a wide deck
            for k in ((pid, i+m, j+n) for m in (-1, 0, 1) for n in (-1, 0, 1)):
                if k not in votes:
                    found[k] = min(low, found.get(k, 1e9))
        return found

    def buildings(self):
        """Lowest floor of each building over the gap, so ground does not rise through it."""
        floors = {}
        for x0, y0, x1, y1, pid, kind in index(ROOT).execute("""select s.minx,s.miny,s.maxx,s.maxy,p.id,p.category from placement p join placement_spatial s on s.id=p.id
                where p.interior=0 and p.is_lod=0 and s.maxx>=? and s.minx<=? and s.maxy>=? and s.miny<=?
                and s.maxx-s.minx<300 and s.maxy-s.miny<300""", (self.x, self.u, self.y, self.v)).fetchall():
            if kind != "building" and (pid not in self.objects or kind in ("vegetation", "road")):
                continue
            nodes = [k for k in self.land if x0 <= self.at(k)[0] <= x1 and y0 <= self.at(k)[1] <= y1]
            if not nodes:
                continue
            row = index(ROOT).execute("""select p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,a.path,a.byte_offset,a.stored_bytes from placement p
                join model_binding b on b.id=p.binding_id join asset a on a.id=b.dff_id where p.id=?""", (pid,)).fetchone()
            if not row:
                continue
            try:
                with (ROOT/row[8]).open("rb") as handle:
                    handle.seek(row[9] or 0)
                    low = min(p[2] for f in world_faces(handle.read(row[10]), row[:3], fmt.instance_rotation(row[3:7], row[7] or 0)) for p in f)
            except (fmt.FormatError, IndexError, ValueError):
                continue
            for k in nodes:
                floors[k] = min(low, floors.get(k, 1e9))
        return floors

    def building_floors(self):
        """Building surfaces within 3 of the planned ground: aprons, yards and squares that count as buildings."""
        floors, db, box = Bins(), index(ROOT), (self.x, self.u, self.y, self.v)
        for *at, flags, path, offset, size in db.execute("""select p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,a.path,a.byte_offset,a.stored_bytes from placement p
                join model_binding b on b.id=p.binding_id join asset a on a.id=b.dff_id join placement_spatial s on s.id=p.id
                where p.interior=0 and p.is_lod=0 and p.category='building' and lower(coalesce(p.authored_name,'')) not like 'lod%'
                and s.maxx>=? and s.minx<=? and s.maxy>=? and s.miny<=? and s.maxx-s.minx>20""", box).fetchall():
            try:
                with (ROOT/path).open("rb") as handle:
                    handle.seek(offset or 0)
                    for f in world_faces(handle.read(size), at[:3], fmt.instance_rotation(at[3:], flags or 0)):
                        if upward(f):
                            floors.add(f)
            except (fmt.FormatError, IndexError, ValueError):
                continue
        found = {k: [h for h, _ in floors.heights(self.at(k)[0]+.01, self.at(k)[1]+.01) if abs(h-self.z[k]) < 3] for k in self.land}
        return {k: min(z) for k, z in found.items() if z}

    def pinned(self):
        """Later sets do not follow sunken edges down: mapped land stays dry and drops off at its rim."""
        fixed = super().pinned()
        if NAME == "inner-gaps":
            return fixed
        return {k: z for k, z in fixed.items() if z > .5 or k not in self.land}

    def heights(self):
        super().heights()
        for k, low in self.buildings().items():
            if low < self.z[k] < low+4 and k not in self.rim_cells:
                self.z[k] = low+.05
        if NAME != "inner-gaps":  # stay hidden under floors that lie flat on the ground
            for k, floor_z in self.building_floors().items():
                if k not in self.rim_cells:
                    self.z[k] = min(self.z[k], floor_z-.3)
        for k in self.domain-set(self.rim_cells):  # room below bridges
            over = [h for h, _ in self.decks.heights(*self.at(k))]
            if over:
                self.z[k] = min(self.z[k], min(over)-1.6)

    def dress(self, looks):
        """Pick up to three textures from one dictionary that suits the surroundings."""
        tally, at, light = Counter(), defaultdict(list), {}
        for p, owner in self.owners.items():
            if not isinstance(owner, int):
                continue
            txd, found = looks.model(owner)
            rows = {n: r for n, r in found.items() if natural(n)}
            if rows:
                name = max(rows, key=lambda n: rows[n][0])
                tally[txd, name] += 1
                at[name].append(p)
                light.setdefault(name, rows[name])
        if sum(tally.values()) < 12:  # only roads around it: ask the wider neighbourhood
            for pid, _, _, _ in finished_faces(ROOT, (self.x-250, self.y-250, self.u+250, self.v+250))[0]:
                txd, found = looks.model(pid)
                for n, r in found.items():
                    if natural(n):
                        tally[txd, n] += r[0]/2000
                        light.setdefault(n, r)
        names = Counter()
        for (_, n), w in tally.items():
            names[n] += w
        # The pause map says whether this is green country or bare desert.
        seen = [self.map.color(*self.at(k))[:3] for k in sorted(self.land)[::5]]
        green = sum(g > r+8 and g > b+20 for r, g, b in seen)/len(seen)
        brown = sum(r > g+8 and g > b+8 for r, g, b in seen)/len(seen)
        for n in names:
            if any(w in n for w in STRIPED):
                names[n] *= .05
            colour = next((looks.textures(t)[n] for t, m in tally if m == n and n in looks.textures(t)), None)
            if colour and green > max(.35, brown) and (colour[0] > colour[1]+4 or any(w in n for w in ("cliff", "rock", "mount"))):
                names[n] *= .12
            if colour and brown > max(.35, green) and colour[1] > colour[0]:
                names[n] *= .3
        self.setting = round(green, 2), round(brown, 2)
        score = {txd: sum(w for n, w in names.items() if n in looks.textures(txd)) for txd in {t for t, _ in tally}}
        if not score or max(score.values()) < .5*sum(names.values()):
            wanted = [(w, next((looks.textures(t)[n] for t, m in tally if m == n and n in looks.textures(t)), None), n) for n, w in names.most_common(3)]
            txd, shelf = COMMON, {n: c for n, c in looks.textures(COMMON).items() if n in PLAIN}
            names, borrowed = Counter(), light
            light = {}
            for w, colour, n in wanted or [(1, (90, 98, 60), None)]:
                same = n if n in shelf else min(sorted(shelf), key=lambda c: sum((a-b)**2 for a, b in zip(shelf[c], colour or (90, 98, 60))))
                names[same] += w
                light.setdefault(same, borrowed.get(n, [1, 14, [105]*3, [30]*3]))
                at[same] += at.get(n, []) if same != n else []
            for n in at:
                light.setdefault(n, None)
        else:
            txd = max(sorted(score), key=score.get)
        chosen = [n for n, _ in names.most_common() if n in looks.textures(txd)][:3]
        chosen = [n for n in chosen if names[n] > .08*names[chosen[0]]]
        spread = {n: list(at[n]) for n in chosen}
        shade = looks.textures(txd)
        for n in at:  # edges whose own texture is in another dictionary use the closest colour
            if n not in chosen and light.get(n):
                other = next((looks.textures(t)[n] for t, m in tally if m == n and n in looks.textures(t)), None)
                near = min(chosen, key=lambda c: sum((a-b)**2 for a, b in zip(shade[c], other))) if other else chosen[0]
                spread[near] += at[n]
        self.order = tuple(f"g{i}" for i in range(len(chosen)))
        self.spread = [spread[n][::max(1, len(spread[n])//90)] for n in chosen]
        materials = {}
        for key, n in zip(self.order, chosen):
            _, scale, day, night = light[n]
            r, g, b = shade[n]
            kind = 9 if g >= r else 27 if r < 1.25*b+25 else 33
            materials[key] = dict(texture=n, uv=round(max(10 if n in PLAIN else 4, min(40, scale)), 1), surface=kind, tint=[[round(v) for v in day], [round(v) for v in night]])
        self.recipe.update(dictionary=txd, materials=materials)
        return txd, chosen

    def layers(self, x, y, z, wild, cut, fade):
        raw = [sum(1/(hypot(x-a, y-b)+18)**2 for a, b in spots)/max(1, len(spots))**.5 if spots else 0. for spots in self.spread]
        raw[0] += 1e-9
        weights, total = {self.order[0]: 1.}, raw[0]
        for name, v in list(zip(self.order, raw))[1:]:
            total += v
            w = smoothstep((v/total-.5)*2.6+.5+.25*self.noise(x*2, y*2, 5))
            if w > .02:
                weights[name] = round(w, 3)
        return weights


def plan_one(job):
    entry, targets, flat = job
    try:
        gap = Gap(entry, targets, flat)
        if gap.survey() is None:
            return entry["name"], "nothing to fill", None
        gap.heights()
        looks = gap.looks
        txd, chosen = gap.dress(looks)
        report = gap.mesh()
        if not gap.triangles:
            return entry["name"], "nothing to fill", None
        gap.keep = ()
        gap.save(FOLDER/"plans"/entry["name"])
        path = FOLDER/"plans"/entry["name"]/"plan.pickle"
        plan = pickle.loads(path.read_bytes())
        config = {k: v for k, v in gap.config.items() if k != "keep_existing"}
        plan.update(order=gap.order, keep_cells=flat, bridges=gap.bridges, objects=gap.objects, region=config, recipe=gap.recipe, unwatered=[gap.at(k) for k in gap.unwatered])
        path.write_bytes(pickle.dumps(plan))
        if entry["area"] > .03:
            palette = {k: tuple(min(255, round(c*1.1)) for c in looks.textures(txd)[m["texture"]]) for k, m in gap.recipe["materials"].items()}
            gap.preview(FOLDER/"plans"/f"{entry['name']}.png", max(2.5, (gap.u-gap.x)/520), palette)
        z = sorted(gap.z[k] for k in gap.land)
        return entry["name"], "ok", dict(land=round(len(gap.land)*STEP**2/1e6, 3), triangles=report["triangles"], unmatched=report["unmatched_edges"], z=[round(z[int(q*(len(z)-1))]) for q in (0, .5, 1)],
                                         textures=[txd, *chosen], map_green_brown=gap.setting, unwatered=len(gap.unwatered))
    except Exception as error:
        return entry["name"], f"failed: {type(error).__name__}: {error}", None


def refuse_installed(name):
    pointer = load(ROOT/"analysis/active_construction_receipt.json")
    package = (ROOT/"analysis"/pointer["receipt"]).parent/"trial_packages"/pointer["manifest_sha256"]
    if name in load(package/"manifest.json")["coverage"].get("regions", {}).get("built", {}):
        raise SystemExit(f"{name} is installed and would count as finished; roll it back before planning")


def plan(only=None):
    refuse_installed(NAME)
    entries = json.loads((LIST).read_text("utf-8"))
    targets = {tuple(k) for e in entries for k in e["cells"]}
    world = json.loads((ROOT/"analysis/region_boundaries/world.json").read_text("utf-8"))
    flat = frozenset({(a, b) for a, b, _ in world["missing"]}-targets)
    jobs = [(e, targets, flat) for e in entries if not only or e["name"] in only]
    for e, _, _ in jobs:
        (FOLDER/"plans"/e["name"]/"plan.pickle").unlink(missing_ok=True)
    results = []
    with Pool(10) as pool:
        for row in pool.imap_unordered(plan_one, jobs, 1):
            results.append(row)
    results.sort()
    good = [r for r in results if r[1] == "ok"]
    print(len(good), "of", len(results), "planned,", round(sum(r[2]["land"] for r in good), 2), "km2,", sum(r[2]["triangles"] for r in good), "triangles")
    for name, state, detail in results:
        if state != "ok":
            print(name, state)
    for r in good[:14]:
        print(r[0], r[2])
    if any(state.startswith("failed") for _, state, _ in results):
        raise SystemExit("Some gaps failed; fix them before staging")


def plans():
    return {p.parent.name: pickle.loads(p.read_bytes()) for p in sorted((FOLDER/"plans").glob("*/plan.pickle"))}


def review():
    """List plans that may look wrong. Delete a plan's folder to drop it; steep is right on a mountain, low on a river bed."""
    found = plans()
    for name, p in found.items():
        z, land, points, edges = p["z"], p["land"], p["points"], Counter()
        for t in p["triangles"]:
            edges.update(tuple(sorted(e)) for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])))
        heights = [sorted(points[i][2] for i in t) for t in p["triangles"]]
        low = sum(z[k] < 0 for k in land)/len(land)
        steep = sum(h[2]-h[0] > 14 and h[0] > -1 for h in heights)/len(heights)
        doubled = sum(n > 2 for n in edges.values())
        if low > .3 or steep > .3 or doubled:
            (ox, oy), k = p["origin"], min(land)
            print(f"{name} near {ox+k[0]*p['step']:.0f}, {oy+k[1]*p['step']:.0f}: {len(land)} points, {low:.0%} below water, {steep:.0%} steep, {doubled} doubled edges")
    print(len(found), "plans,", round(sum(len(p["land"])*p["step"]**2 for p in found.values())/1e6, 2), "km2")


# ---- stage and check

def stage():
    from pe_region_release import models, resources, without_flat_ground
    from pe_road_approach import active_package
    analysis = ROOT/"analysis"
    pointer = load(analysis/"active_construction_receipt.json")
    parent = active_package(ROOT, analysis/"phase9c_construction_batch", pointer["manifest_sha256"])
    previous = parent.manifest["coverage"]
    if NAME in previous.get("regions", {}).get("built", {}):
        raise ValueError("The inner gaps are already installed; roll them back before staging again")
    built, taken, state, removed, land = [], set(), None, Counter(), 0
    for name, p in plans().items():
        if NAME != "inner-gaps":  # the first set used up its own block of model numbers
            p["region"]["model_ids"] = [15065, 15999] if NAME in ("inner-gaps-2", "inner-gaps-3") else [12620, 14382]
        made, _ = models(ROOT, name, p, p["region"], p["recipe"], name, taken)
        taken |= {m[k] for m in made for k in ("id", "lod_id")}
        built += made
        kept, layer, gone = without_flat_ground(ROOT, parent, p, p["region"]["box"], state)
        state = kept, layer
        removed += gone
        land += len(p["land"])*p["step"]**2
    recipe = load(ROOT/"config/recipes/inner-gap.json")
    revision = digest(encoded([parent.checksum, NAME, [digest(m["dff"]+m["col"]) for m in built]]))
    new = resources(built, recipe, "pr"+revision[:8])
    if not built:
        raise ValueError("Nothing planned yet; run plan first")
    interiors, layer = state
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
    record = dict(title="Inner gaps" if NAME == "inner-gaps" else {"inner-gaps-2": "Small remaining gaps", "inner-gaps-3": "Islets and slivers"}.get(NAME, "Last small holes"), tiles=len(built), triangles=sum(m["faces"] for m in built), land_xy=land,
                  model_ids=[min(taken), max(taken)], removed=dict(removed), plan=file_hash(LIST))
    coverage = dict(previous, previous=parent.checksum, parent_receipt=pointer["receipt"], batch="region-"+revision[:12], interiors=layer,
                    regions=dict(files=grown, built={**previous.get("regions", {}).get("built", {}), NAME: record}))
    package = stage_release(ROOT, FOLDER/"release"/revision[:12], game_folder(analysis.parent), revision, coverage, encoded(baseline), before, files)
    write(FOLDER/"staged.json", encoded(dict(package=package.relative_to(ROOT).as_posix(), manifest=package.name, parent=parent.checksum, **record)))
    print(json.dumps(record))


def check_one(job):
    from pe_region_check import geometry
    name, decoded, flat = job
    p = pickle.loads((FOLDER/"plans"/name/"plan.pickle").read_bytes())
    region = dict(p["region"], keep_existing=lambda a, b: (floor(a/CELL), floor(b/CELL)) in flat, far_banks_stand=True)
    results = []
    geometry(ROOT, region, p, decoded, name, lambda title, passed, detail: results.append((title, bool(passed), str(detail)[:230])))
    return name, results


def check():
    from pe_region_check import decode
    package = ROOT/load(FOLDER/"staged.json")["package"]
    manifest = load(package/"manifest.json")
    spots, lods, render, solid, surfaces = decode(package, manifest["coverage"])
    jobs = []
    for name, p in plans().items():
        pick = lambda d: {n: v for n, v in d.items() if n.startswith((name, "lod"+name))}
        jobs.append((name, ({}, pick(lods), pick(render), pick(solid), {}), p["keep_cells"]))
    fails, total = defaultdict(list), Counter()
    with Pool(8) as pool:
        for name, results in pool.imap_unordered(check_one, jobs, 1):
            for title, passed, detail in results:
                total[title] += 1
                if not passed:
                    fails[title].append((name, detail))
    for title, n in total.items():
        print(f"{n-len(fails[title])} of {n} pass |", title)
        for name, detail in sorted(fails[title])[:9]:
            print("     ", name, detail)
    ids = [r[2] for p in (package/"payload").rglob("*.ide") for r in fmt.ide(p.read_bytes(), lambda *a: None)]
    stock = {r[0] for r in index(ROOT).execute("select distinct model_id from ide")}
    print("model numbers free:", len(ids) == len(set(ids)) and not stock & set(ids), "| archives:", sum(t.strip().upper().startswith("IMG ") for t in (package/"payload/data/gta.dat").read_text("latin1").splitlines()), "of 512")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("select", "plan", "review", "stage", "check"))
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()
    plan(args.only) if args.action == "plan" else dict(select=select, review=review, stage=stage, check=check)[args.action]()
