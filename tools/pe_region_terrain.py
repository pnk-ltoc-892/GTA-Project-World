"""Grow terrain inward from finished edges, borrowing its shape from finished ground nearby.

Reads config/regions.json and its recipe, writes a plan and previews under analysis/regions/<name>.
Nothing here touches the game.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict, deque
from math import cos, floor, hypot, pi, sin
from pathlib import Path
from random import Random
from statistics import median
import json
import pickle

from pe_delaunay import triangulate
from pe_landmass_atlas import inferred_water
from pe_region_surfaces import Bins, exposed_edges, finished_faces, index, upward, water_polygons
from pe_road_geometry import inside
from pe_simple_png import Canvas
from pe_world_radar import RadarGrid, sample
from pe_where import game as game_folder

LAYERS = ("south", "east", "west", "farm", "hay", "crop", "scrub", "forest", "track", "rock", "sand")  # drawn in this order
Q = 128  # collision vertices are stored in 1/128 units


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def region_config(root, name):
    region = load(root/"config/regions.json")[name]
    return region, load(root/f"config/recipes/{region['recipe']}.json")


def smoothstep(v):
    v = max(0., min(1., v))
    return v*v*(3-2*v)


class PauseMap:
    def __init__(self, root):
        db = index(root)
        self.grid = RadarGrid(48000, 96)
        self.raster = dict(db.execute("select digest,payload from radar_raster"))
        self.tile = dict(db.execute("select tile,digest from radar_tile"))

    def color(self, x, y):
        t, u, v = self.grid.world_to_tile(x, y)
        return sample(self.raster[self.tile[t]], min(255, int(u*256)), min(255, int(v*256)))

    def wet(self, x, y):
        return inferred_water(self.color(x, y))

    def track(self, x, y):
        """Brown lines: unpaved tracks."""
        r, g, b = self.color(x, y)[:3]
        return 90 < r < 135 and r > g+6 and g > b+6 and r-b < 50

    def field(self, x, y):
        """Olive areas: fields and dry grass."""
        r, g, b = self.color(x, y)[:3]
        return 105 < r < 135 and g > r+8 and b < 75

    def route(self, x, y):
        r, g, b = self.color(x, y)
        return max(r, g, b) < 64 and max(r, g, b)-min(r, g, b) < 24 or r > 1.8*max(g, b, 1) and 40 < r < 130


def in_channel(channels, x, y):
    """Water the map hides under roads: straight stretches given as x0, y0, x1, y1, half width."""
    for a, b, c, d, half in channels:
        dx, dy = c-a, d-b
        t = max(0., min(1., ((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy)))
        if hypot(x-a-t*dx, y-b-t*dy) < half:
            return True
    return False


def kept(boxes, x, y):
    if callable(boxes):
        return boxes(x, y)
    return any(a <= x <= c and b <= y <= d for a, b, c, d in boxes)


def without_decks(models, landings):
    """Leave out bridge decks near where they land, so the ground can run up to and under them."""
    if not landings:
        return models
    def deck(face):
        return any(min(p[2] for p in face) > z-5 and any(hypot(p[0]-x, p[1]-y) < reach for p in face) for x, y, z, reach in landings)
    return [(pid, kind, name, [f for f in faces if not deck(f)]) for pid, kind, name, faces in models]


def standing_walls(models):
    """Boxes of steep finished faces, by 25-unit cell."""
    cells = defaultdict(list)
    for _, _, _, faces in models:
        for f in faces:
            if not upward(f):
                b = [g(p[c] for p in f) for g in (min, max) for c in range(3)]
                if b[5]-b[2] > 1.5 and b[3]-b[0] < 200 and b[4]-b[1] < 200:
                    for i in range(floor((b[0]-1)/25), floor((b[3]+1)/25)+1):
                        for j in range(floor((b[1]-1)/25), floor((b[4]+1)/25)+1):
                            cells[i, j].append(b)
    return cells


def wall_below(walls, x, y, z):
    """Whether a finished edge stands on a wall instead of ending in the air."""
    return any(b[0]-1 < x < b[3]+1 and b[1]-1 < y < b[4]+1 and b[2] < z-1.5 and b[5] > z-1
               for b in walls.get((floor(x/25), floor(y/25)), ()))


def installed_extras(root, box, keep=(), regions=False):
    """Roads and junctions already built by this project; they count as finished ground.

    Flat ground generated earlier is included only inside the "keep" boxes, and finished
    regions only when asked for.
    """
    from pe_road_geometry import render_triangles
    from pe_world_formats import img_directory, ipl
    target = game_folder(root)
    current = load(root/"analysis/active_construction_receipt.json")
    package = (root/"analysis"/current["receipt"]).parent/"trial_packages"/current["manifest_sha256"]
    manifest = load(package/"manifest.json")
    plain = set(manifest["coverage"]["interiors"]["files"]) | set(manifest["coverage"].get("regions", {}).get("files", []))
    if regions:
        plain -= set(manifest["coverage"].get("regions", {}).get("files", []))
    paths = [target/f["path"] for f in manifest["files"] if f["path"] not in plain and not f["path"].endswith(".dat")]
    flat = [target/p for p in manifest["coverage"]["interiors"]["files"]] if keep else []
    paths += flat
    flat = set(flat)
    for folder in (target/"data").glob("pe_*"):
        if folder.is_dir():
            paths.extend(folder.iterdir())
    spots, meshes = defaultdict(list), {}
    for path in paths:
        if path.suffix == ".ipl":
            for row in ipl(path.read_bytes(), lambda *a: None):
                if row.rotation == (0, 0, 0, 1) and box[0]-200 < row.position[0] < box[2]+200 and box[1]-200 < row.position[1] < box[3]+200:
                    if path in flat and not kept(keep, *row.position[:2]):
                        continue
                    if row.authored_name.lower().startswith("lod"):
                        continue
                    spots[row.authored_name.lower()].append(row.position)
    for path in paths:
        if path.suffix == ".img":
            data = path.read_bytes()
            with path.open("rb") as handle:
                for _, name, start, size in img_directory(handle, len(data)):
                    if name.lower().endswith(".dff") and name[:-4].lower() in spots:
                        # Fading layers repeat the triangle they lie on; counted twice, its open edges would be missed.
                        meshes[name[:-4].lower()] = list({tuple(sorted(f)): f for f in render_triangles(data[start:start+size])}.values())
    return [(f"built:{n}", "road", n, [tuple(tuple(a+b for a, b in zip(p, at)) for p in f) for f in faces])
            for n, faces in meshes.items() for at in spots[n]]


class Region:
    def __init__(self, root, name, settings=None):
        self.root, self.name = root, name
        self.config, self.recipe = settings or region_config(root, name)
        self.order = LAYERS
        self.random = Random(self.config["seed"])
        self.step = self.recipe["spacing"]
        self.x, self.y, self.u, self.v = self.config["box"]
        self.w, self.h = round((self.u-self.x)/self.step)+1, round((self.v-self.y)/self.step)+1
        self.map = PauseMap(root)
        self.waves = [(self.random.uniform(.6, 1.6)/w, self.random.uniform(0, 2*pi), self.random.uniform(0, 2*pi), w)
                      for w in (900, 620, 430, 300) for _ in range(3)]

    def at(self, k):
        return self.x+k[0]*self.step, self.y+k[1]*self.step

    def nodes(self):
        return ((i, j) for i in range(self.w) for j in range(self.h))

    def around(self, k):
        i, j = k
        return ((i+1, j), (i-1, j), (i, j+1), (i, j-1))

    def noise(self, x, y, salt=0):
        total = 0.
        for f, turn, phase, _ in self.waves:
            total += sin((x*cos(turn+salt)+y*sin(turn+salt))*f*6.283+phase+salt*7)
        return total/len(self.waves)**.5

    def distance(self, sources, limit=10**6):
        d = {k: 0. for k in sources}
        queue = deque(sources)
        while queue:  # breadth-first; good to about one grid step
            k = queue.popleft()
            if d[k] >= limit:
                continue
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                n = k[0]+i, k[1]+j
                if 0 <= n[0] < self.w and 0 <= n[1] < self.h:
                    value = d[k]+self.step*(1.414 if i and j else 1)
                    if value < d.get(n, 1e18)-1e-6:
                        d[n] = value
                        queue.append(n)
        return d

    # Stage 1: what is finished, where the gap is, and its exact rim
    def survey(self):
        margin = 60
        box = self.x-margin, self.y-margin, self.u+margin, self.v+margin
        models, self.failed = finished_faces(self.root, box)
        self.keep = self.config.get("keep_existing", ())
        extras = installed_extras(self.root, box, self.keep)
        models += extras
        landings, self.decks = self.config.get("landings", ()), Bins()
        models, every = without_decks(models, landings), models
        for (_, _, _, left), (_, _, _, faces) in zip(models, every):
            if len(left) < len(faces):
                present = set(left)
                for f in faces:
                    if f not in present and upward(f):
                        self.decks.add(f)
        self.finished = Bins()
        for pid, kind, name, faces in models:
            if {name, pid} & set(self.config.get("do_not_join", ())):
                continue
            for face in faces:
                if upward(face):
                    self.finished.add(face, pid)
        self.top = {}
        for k in self.nodes():
            z = [h for h, _ in self.finished.heights(*self.at(k))]
            if z:
                self.top[k] = max(z)
        # Without a water surface a mapped river cell would be a dry pit, so it becomes land.
        planes = Bins(100)
        for p in water_polygons(self.root, box):
            for i in range(1, len(p)-1):
                planes.add((p[0], p[i], p[i+1]))
        self.sea = {k for k in self.nodes() if any(True for _ in planes.heights(*self.at(k)))}
        dry = self.shoreline({k for k in self.nodes() if k not in self.sea or not self.map.wet(*self.at(k))})
        dry |= {k for k in self.nodes() if k not in self.sea and k not in self.top}
        # Beside kept ground, land with nothing to join slopes down to a shore instead.
        bare = {k for k in dry if k not in self.top and kept(self.keep, *self.at(k))}
        dry -= bare
        open_land = {k for k in dry if k not in self.top and not kept(self.keep, *self.at(k))}
        # Narrow slivers beside finished banks are map tolerance, not land to build.
        near = [(i, j) for i in range(-2, 3) for j in range(-2, 3)]
        core = {k for k in open_land if all((k[0]+i, k[1]+j) in open_land for i, j in near)}
        self.bank = {}
        for name, bank in self.config["banks"].items():
            sx, sy = bank["seed"]
            start = round((sx-self.x)/self.step), round((sy-self.y)/self.step)
            if start not in core:
                raise ValueError(f"The seed of bank {name} is not on open land")
            stack = [start]
            self.bank[start] = name
            while stack:
                for n in self.around(stack.pop()):
                    if n in core and n not in self.bank:
                        self.bank[n] = name
                        stack.append(n)
        for _ in range(4):
            for k in [k for k in self.bank]:
                for n in self.around(k):
                    if n in open_land:
                        self.bank.setdefault(n, self.bank[k])
        self.land = set(self.bank)
        reach = self.config.get("offshore", self.recipe["shore"]["offshore"])
        off = self.distance(self.land, reach)
        self.domain = set(self.land)
        for k in sorted(off, key=off.get):
            if 0 < off[k] <= reach and k not in self.top and (k not in dry or k in open_land) and not kept(self.keep, *self.at(k)):
                near = [self.bank[n] for n in ((k[0]+i, k[1]+j) for i in (-1, 0, 1) for j in (-1, 0, 1)) if n in self.bank]
                if near:
                    self.bank[k] = near[0]
                    self.domain.add(k)
        to_water = self.distance([k for k in self.nodes() if k not in dry])
        to_land = self.distance([k for k in dry])
        self.shore = {k: to_water.get(k, 1e6) if k in dry else -to_land.get(k, 1e6) for k in self.nodes()}
        for _ in range(3):  # round off the grid steps in the waterline
            self.shore = {k: sum(self.shore.get(n, d) for n in (k, k, *self.around(k)))/6 for k, d in self.shore.items()}
        avoid = {*self.config.get("do_not_join", ()), *self.config.get("not_an_edge", ())}  # bridge decks that only pass overhead
        edges = exposed_edges([m for m in models if not {m[0], m[2]} & avoid], self.finished)
        self.rim, self.segments = self.trace_rim(edges)
        return dict(finished_models=len(models), project_pieces=len(extras), unreadable=len(self.failed),
                    land_m2=round(len(self.land)*self.step**2/1e6, 2), offshore_m2=round((len(self.domain)-len(self.land))*self.step**2/1e6, 2),
                    rim_km=round(sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in self.segments)/1000, 1))

    def shoreline(self, dry):
        """Ignore bridges drawn over water and ponds drawn inside towns."""
        wide = self.config.get("bridge_width", 2)  # grid steps; anything narrower than twice this counts as a bridge
        ring = [(i, j) for i in range(-wide, wide+1) for j in range(-wide, wide+1)]
        solid = {k for k in dry if all(n in dry or not (0 <= n[0] < self.w and 0 <= n[1] < self.h)
                                       for n in ((k[0]+i, k[1]+j) for i, j in ring))}
        opened = {(k[0]+i, k[1]+j) for k in solid for i, j in ring} & dry
        opened |= dry & set(self.top)
        wet, todo = set(self.nodes())-opened, set(self.nodes())-opened
        while todo:
            stack = [todo.pop()]
            body = list(stack)
            while stack:
                for n in self.around(stack.pop()):
                    if n in todo:
                        todo.remove(n)
                        stack.append(n)
                        body.append(n)
            if len(body)*self.step**2 < self.config.get("smallest_water", 60000):
                wet -= set(body)
        return set(self.nodes())-wet

    def touches(self, x, y):
        i, j = floor((x-self.x)/self.step), floor((y-self.y)/self.step)
        return any((i+a, j+b) in self.domain for a in (0, 1) for b in (0, 1))

    def fills(self, triangle, x, y):
        """Whether a triangle centred at x, y belongs to the new ground."""
        return True

    def trace_rim(self, edges):
        """Points along every finished edge that faces the region, on the collision grid."""
        rim, segments, self.owners = {}, [], {}
        foot = self.config.get("meet_foot_of_walls", False)
        for a, b, owner, _ in edges:
            length = hypot(b[0]-a[0], b[1]-a[1])
            nx, ny = (b[1]-a[1])/length, -(b[0]-a[0])/length
            mx, my = (a[0]+b[0])/2, (a[1]+b[1])/2
            if not any(self.touches(mx+nx*d, my+ny*d) for d in (2, 8, 14)):
                continue
            k = round((mx+nx*8-self.x)/self.step), round((my+ny*8-self.y)/self.step)
            home = any((k[0]+i, k[1]+j) in self.land for i in (-1, 0, 1) for j in (-1, 0, 1))
            if max(a[2], b[2]) > 2 and not home and self.config.get("far_banks_stand"):
                continue  # finished cliffs across the water already reach it
            if self.shore.get(k, 0) < 1 and min(a[2], b[2]) > .8:
                continue  # the river bed does not climb quay walls or bridge decks
            n = max(1, round(length/9))
            row = []
            for k in range(n+1):
                x, y, z = (round((p+(q-p)*k/n)*Q)/Q for p, q in zip(a, b))
                row.append((x, y))
                old = rim.get((x, y), z)
                rim[x, y] = min(z, old) if foot and abs(z-old) > 2 else max(z, old)
                self.owners[x, y] = owner
            segments.extend((p, q) for p, q in zip(row, row[1:]) if p != q)
        # Weld corners that finished models store a hair apart.
        cells, target = defaultdict(list), {}
        for p in sorted(rim, key=lambda p: (rim[p] if foot else -rim[p], p)):
            i, j = floor(p[0]), floor(p[1])
            match = next((q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in cells[i+a, j+b]
                          if hypot(p[0]-q[0], p[1]-q[1]) < .35), None)
            target[p] = match or p
            if match is None:
                cells[i, j].append(p)
        segments = sorted({tuple(sorted((target[a], target[b]))) for a, b in segments if target[a] != target[b]})
        return {p: rim[p] for p in set(target.values())}, segments

    # Stage 2: heights
    def level(self, fixed, start=None, rounds=900):
        """Fill between fixed heights with a smooth surface (over-relaxed averaging)."""
        z = dict(start or {})
        free = [k for k in sorted(self.domain) if k not in fixed]
        if not start:  # begin from the nearest fixed height so large areas settle quickly
            queue = deque(sorted(fixed))
            z.update(fixed)
            while queue:
                k = queue.popleft()
                for n in self.around(k):
                    if n in self.domain and n not in z:
                        z[n] = z[k]
                        queue.append(n)
        z.update(fixed)
        for k in free:  # small pockets between finished walls touch nothing with a known height
            z.setdefault(k, 1. if self.shore[k] > 0 else -.7)
        links = [(k, [n for n in self.around(k) if n in self.domain or n in fixed]) for k in free]
        for parity_round in range(rounds):
            worst = 0.
            for parity in (0, 1):
                for k, ns in links:
                    if (k[0]+k[1]) % 2 == parity and ns:
                        change = 1.9*(sum(z[n] for n in ns)/len(ns)-z[k])
                        z[k] += change
                        worst = max(worst, abs(change))
            if worst < .004:
                break
        return z

    def donor(self, box):
        """Relief of finished ground: heights minus their own broad average, at grid spacing."""
        models, _ = finished_faces(self.root, box)
        bins = Bins()
        for _, _, _, faces in models:
            for face in faces:
                if upward(face):
                    bins.add(face)
        w, h = int((box[2]-box[0])/self.step), int((box[3]-box[1])/self.step)
        z = {}
        for i in range(w):
            for j in range(h):
                heights = [q for q, _ in bins.heights(box[0]+i*self.step, box[1]+j*self.step)]
                if heights:
                    z[i, j] = min(heights)  # ground below any bridge
        coverage = len(z)/(w*h)
        queue = deque(sorted(z))
        while queue:
            i, j = queue.popleft()
            for n in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                if 0 <= n[0] < w and 0 <= n[1] < h and n not in z:
                    z[n] = z[i, j]
                    queue.append(n)
        r = round(self.recipe["relief_blur"]/self.step)
        def blur(source, radius):
            def line(values):
                total, out = [0.], []
                for v in values:
                    total.append(total[-1]+v)
                for k in range(len(values)):
                    a, b = max(0, k-radius), min(len(values), k+radius+1)
                    out.append((total[b]-total[a])/(b-a))
                return out
            rows = [line([source[i, j] for i in range(w)]) for j in range(h)]
            columns = [line([rows[j][i] for j in range(h)]) for i in range(w)]
            return {(i, j): columns[i][j] for i in range(w) for j in range(h)}
        broad = blur(blur(z, r), r)
        fine = blur(z, 1)
        relief = {k: fine[k]-broad[k] for k in z}
        spread = sorted(abs(v) for v in relief.values())[int(.9*len(relief))]
        def value(x, y):
            def fold(v, n):
                v %= 2*(n-1)
                return v if v < n-1 else 2*(n-1)-v
            a, b = fold(x/self.step, w), fold(y/self.step, h)
            i, j = min(int(a), w-2), min(int(b), h-2)
            a, b = a-i, b-j
            return ((relief[i, j]*(1-a)+relief[i+1, j]*a)*(1-b)+(relief[i, j+1]*(1-a)+relief[i+1, j+1]*a)*b)/spread
        return value, round(coverage, 2), round(spread, 1)

    def pinned(self):
        """Grid points that must take the height of a finished edge."""
        cells = defaultdict(list)
        for p, z in self.rim.items():
            cells[floor(p[0]/25), floor(p[1]/25)].append((*p, z))
        def nearest(x, y, reach):
            i, j = floor(x/25), floor(y/25)
            rows = [(hypot(x-a, y-b), z) for m in (-1, 0, 1) for n in (-1, 0, 1) for a, b, z in cells.get((i+m, j+n), ()) if hypot(x-a, y-b) < reach]
            return min(rows) if rows else None
        fixed = {}
        for k in self.domain:
            hit = nearest(*self.at(k), 9)
            if hit:
                fixed[k] = hit[1]
        for k in {n for k in self.domain for n in self.around(k) if n in self.top}:
            hit = nearest(*self.at(k), 24)
            if hit:
                fixed[k] = hit[1]
        return fixed

    def heights(self):
        r, shore = self.recipe, self.recipe["shore"]
        fixed = self.pinned()
        for x, y, z, _ in self.config.get("landings", ()):  # the ground meets a bridge just below its deck
            for k in self.domain:
                if hypot(self.at(k)[0]-x, self.at(k)[1]-y) < 17:
                    fixed[k] = z-.15
        rim_cells = set(fixed)
        for k in self.domain-rim_cells:
            d = self.shore[k]
            if d <= 0:
                fixed[k] = max(-shore["depth"], -.7+.2*d)
            elif d <= self.step*1.1:
                fixed[k] = 1.
        # Recorded traffic points show how high the missing roads run.
        guides = []
        for x, y, z in () if self.config.get("guides") is False else index(self.root).execute("select x,y,z from node where vehicle=1 and x between ? and ? and y between ? and ?",
                                                (self.x, self.u, self.y, self.v)):
            k = round((x-self.x)/self.step), round((y-self.y)/self.step)
            if k in self.domain and k not in rim_cells and self.shore[k] > 40:
                guides.append((x, y, z))
                for i in (-1, 0, 1):
                    for j in (-1, 0, 1):
                        n = k[0]+i, k[1]+j
                        if n in self.domain and n not in rim_cells and self.shore[n] > 40:
                            fixed[n] = z
        self.guides = guides
        base = self.level(fixed)
        if "plateau" in r:
            base = self.raised(base, rim_cells)
        self.site, self.site_level = {}, {}
        for site in self.config["sites"]:
            found = [k for k in self.land if inside(*self.at(k), site["polygon"]) and k not in rim_cells and self.shore[k] > 30]
            if not found:
                raise ValueError(f"Site {site['name']} is outside the region")
            z = max(4., round(site.get("level", median(base[k] for k in found)), 1))
            self.site_level[site["name"]] = z
            for k in found:
                self.site[k] = site["name"]
                fixed[k] = z
        if "plateau" in r:
            base.update(fixed)
        else:
            base = self.level(fixed, base)
        # Relief: borrowed shapes, bent and rescaled, fading out near anything that must line up.
        clear = r["clear"]
        fade = {name: self.distance(keys, clear[name]*2) for name, keys in (
            ("edge", rim_cells), ("site", list(self.site)),
            ("route", [k for k in self.domain if self.map.route(*self.at(k))]+[k for k in fixed if k not in rim_cells and k not in self.site and self.shore[k] > 20]),
            ("shore", [k for k in self.domain if self.shore[k] <= self.step]))}
        self.route, self.site_distance = fade["route"], fade["site"]
        donors, self.donor_report, z = {}, {}, dict(base)
        self.relief = {}
        for name, bank in self.config["banks"].items():
            donors[name] = []
            if not bank["donors"]:
                donors[name].append((lambda x, y: 0., 0., 0.))
            for box in bank["donors"]:
                value, coverage, spread = self.donor(box)
                donors[name].append((value, self.random.uniform(0, 3000), self.random.uniform(0, 3000)))
                self.donor_report[name] = dict(box=box, covered=coverage, donor_relief=spread)
        low, high = r["vary"]
        for k in sorted(self.domain-set(fixed)):
            x, y = self.at(k)
            bank = self.bank[k]
            value, dx, dy = donors[bank][0]
            bent = value(x-self.x+dx+r["warp"]*self.noise(x, y, 1), y-self.y+dy+r["warp"]*self.noise(x, y, 2))
            amount = self.config["banks"][bank]["relief"]*(low+(high-low)*smoothstep(.5+.4*self.noise(x, y, 3)))
            for name in ("edge", "site", "shore"):
                amount *= smoothstep(fade[name].get(k, 1e6)/clear[name])
            near = smoothstep(fade["route"].get(k, 1e6)/clear["route"])
            amount *= r["route_relief"]+(1-r["route_relief"])*near
            self.relief[k] = max(-1.6, min(1.6, bent))
            z[k] += amount*self.relief[k]
        for k in self.land-set(fixed):
            z[k] = max(z[k], 1.2+min(3., .03*self.shore[k]))
        self.track_distance = {}
        if "tracks" in r:
            self.raise_tracks(z, fixed, fade)
        # Settle anything steeper than the recipe allows.
        limit = r["max_slope"]*self.step
        for _ in range(60):
            changed = 0
            for k in self.domain:
                if k in fixed:
                    continue
                for n in self.around(k):
                    if n in z and abs(z[k]-z[n]) > limit:
                        z[k] = z[n]+limit*(1 if z[k] > z[n] else -1)
                        changed += 1
            if not changed:
                break
        # Ease the ground under reserved roads and rail so they can be built at a drivable grade.
        lane = [k for k in self.domain if k not in fixed and self.route.get(k, 1e6) <= self.step*1.5]
        gentle = r["route_slope"]*self.step
        for _ in range(120):
            for k in lane:
                ns = [z[n] for n in self.around(k) if n in z]
                z[k] += .5*(sum(ns)/len(ns)-z[k])
                z[k] = max(min(ns)-gentle, min(max(ns)+gentle, z[k]))
        lane = set(lane)
        for _ in range(12):  # carry the easing into the ground beside the route
            for k in self.domain:
                if k not in fixed and k not in lane and self.route.get(k, 1e6) <= clear["route"]*1.6:
                    z[k] += .35*(sum(z[n] for n in self.around(k) if n in z)/sum(n in z for n in self.around(k))-z[k])
        # Keep the ground, and the points just beside it, below every bridge deck.
        for k in self.domain:
            x, y = self.at(k)
            near = [h for a in (-9, 0, 9) for b in (-9, 0, 9) for h, _ in self.decks.heights(x+a, y+b)]
            if near and z[k] > min(near)-.15:
                z[k] = min(near)-.15
        self.z, self.fixed, self.rim_cells = z, fixed, rim_cells
        def grade(k):
            i, j = k
            def rise(a, b):
                return (z[a]-z[b])/(2*self.step) if a in z and b in z else 0.
            return hypot(rise((i+1, j), (i-1, j)), rise((i, j+1), (i, j-1)))
        self.slope = {k: grade(k) for k in self.domain}
        for _ in range(2):
            self.slope = {k: sum(self.slope.get(n, v) for n in (k, k, *self.around(k)))/6 for k, v in self.slope.items()}
        land = sorted(z[k] for k in self.land)
        return dict(sites=self.site_level, donors=self.donor_report, traffic_guides=len(guides),
                    land_height=[round(land[int(q*(len(land)-1))], 1) for q in (0, .1, .5, .9, 1)])

    def raised(self, base, rim_cells):
        """Lift the ground to each bank's level away from shores and finished edges."""
        p = self.recipe["plateau"]
        rim = self.distance(rim_cells, p["full"]*2)
        result = {}
        for k, z in base.items():
            w = 0.
            if k in self.domain:
                x, y = self.at(k)
                w = (smoothstep((self.shore[k]-p["start"])/(p["full"]-p["start"])*1.4)
                     * smoothstep(rim.get(k, 1e6)/p["full"]))
                goal = self.config["banks"][self.bank[k]]["level"]+p["drift"]*self.noise(x, y, 8)
            result[k] = z+(goal-z)*w if w else z
        return result

    def on_track(self, k):
        x, y = self.at(k)
        return sum(self.map.track(x+a, y+b) for a in (-4, 0, 4) for b in (-4, 0, 4)) >= 2

    def raise_tracks(self, z, fixed, fade):
        """Unpaved tracks run on low, bumpy ridges."""
        t, clear = self.recipe["tracks"], self.recipe["clear"]
        lines = [k for k in self.land if self.on_track(k)]
        self.track_distance = self.distance(lines, t["width"]*2)
        for k, d in self.track_distance.items():
            if k not in self.domain or k in fixed or self.shore[k] <= 0:
                continue
            x, y = self.at(k)
            calm = min(smoothstep(fade[n].get(k, 1e6)/clear[n]) for n in ("edge", "site", "shore"))
            calm *= smoothstep((fade["route"].get(k, 1e6)-8)/clear["route"])
            bumps = sin(x/13+1.7*sin(y/31))*sin(y/11+1.3*sin(x/37))
            z[k] += calm*(t["rise"]*smoothstep(1-d/t["width"])*(1+.35*self.noise(x, y, 9))
                          + t["bumps"]*bumps*smoothstep(1.4*(1-d/t["rough"])))

    # Stage 3: mesh
    def extra_points(self):
        """Points that a kind of region wants in its mesh before the regular grid."""
        return ()

    def covered_by_extra(self, k):
        return False

    def height(self, x, y):
        a, b = (x-self.x)/self.step, (y-self.y)/self.step
        i, j = floor(a), floor(b)
        a, b = a-i, b-j
        total = weight = 0.
        for k, w in (((i, j), (1-a)*(1-b)), ((i+1, j), a*(1-b)), ((i, j+1), (1-a)*b), ((i+1, j+1), a*b)):
            if k in self.z and w > 0:
                total += w*self.z[k]
                weight += w
        return total/weight if weight else None

    def field(self, k):
        """Positive inside forest patches: borrowed hills carry the woodland, as they do nearby."""
        x, y = self.at(k)
        return .8*self.relief.get(k, -.5)+.55*self.noise(x*1.6, y*1.6, 4)

    def mesh(self):
        r = self.recipe
        wild = {k: self.field(k) for k in self.domain}
        ranked = sorted(wild[k] for k in self.land)
        cut = ranked[min(len(ranked)-1, int((1-r["forest"]["share"])*len(ranked)))]
        points, taken = [], defaultdict(list)
        def free(x, y, gap):
            i, j = floor(x/8), floor(y/8)
            m = int(gap//8)+1
            return all(hypot(x-a, y-b) >= gap for c in range(-m, m+1) for d in range(-m, m+1) for a, b in taken.get((i+c, j+d), ()))
        def add(x, y, z, kind):
            x, y, z = (round(v*Q)/Q for v in (x, y, z))
            taken[floor(x/8), floor(y/8)].append((x, y))
            points.append((x, y, z, kind))
        for (x, y), z in sorted(self.rim.items()):
            add(x, y, z, "rim")
        for x, y, z in self.extra_points():
            if free(x, y, 5) and not any(True for _ in self.finished.heights(x, y)):
                add(x, y, z, "extra")
        for k in sorted(self.domain):
            x, y = self.at(k)
            if self.covered_by_extra(k) and k not in self.rim_cells:
                continue
            if self.shore[k] < -50 and k not in self.rim_cells and (k[0] % 2 or k[1] % 2):
                continue  # open sea bed needs less detail
            if k not in self.rim_cells or free(x, y, 7):
                x += self.random.uniform(-1.8, 1.8)
                y += self.random.uniform(-1.8, 1.8)
                if free(x, y, 6.5) and not any(True for _ in self.finished.heights(x, y)):
                    add(x, y, self.height(x, y), "grid")
        # Finished edges must survive as triangle edges; split any the triangulation skips.
        segments = list(self.segments)
        for _ in range(7):
            where = {(p[0], p[1]): i for i, p in enumerate(points)}
            triangles = triangulate([p[:2] for p in points])
            present = {tuple(sorted((a, b))) for t in triangles for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
            missing = [(a, b) for a, b in segments if tuple(sorted((where[a], where[b]))) not in present]
            if not missing:
                break
            lost = set(missing)
            segments = [s for s in segments if s not in lost]
            for a, b in missing:
                za, zb = points[where[a]][2], points[where[b]][2]
                m = tuple(round((p+q)/2*Q)/Q for p, q in zip(a, b))
                if m in (a, b):
                    continue
                if m not in where:
                    where[m] = len(points)
                    add(*m, (za+zb)/2, "rim")
                segments += [(a, m), (m, b)]
        self.unmatched = len(missing)
        self.lost = missing
        kept = []
        for t in triangles:
            p = [points[i] for i in t]
            x, y = (sum(q[c] for q in p)/3 for c in (0, 1))
            if max(hypot(a[0]-b[0], a[1]-b[1]) for a, b in zip(p, p[1:]+p[:1])) > self.config.get("longest", 45):
                continue
            if max(q[2] for q in p) > 1.8 and min(q[2] for q in p) < -.5 and any(q[3] == "rim" for q in p):
                spots = [tuple(sum(w*q[c] for w, q in zip(ws, p)) for c in (0, 1)) for ws in
                         ((.8, .1, .1), (.1, .8, .1), (.1, .1, .8), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45))]
                quay = any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in self.config.get("quays", ()))
                if quay or any(True for q in spots for _ in self.finished.heights(*q)):
                    continue  # a quay wall with its own finished footing
            area = ((p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[1][1]-p[0][1])*(p[2][0]-p[0][0]))/2
            if area < .02 or not self.touches(x, y) or not self.fills(p, x, y) or any(True for _ in self.finished.heights(x, y)):
                continue
            kept.append(t)
        self.points, self.triangles, self.rim_segments = points, kept, segments
        self.weights = [self.layers(p[0], p[1], p[2], wild, cut, (ranked[-1]-ranked[0])*r["forest"]["fade"]) for p in points]
        self.stacks = [self.stack(t) for t in kept]
        self.cover = [max(self.order, key=lambda name: (self.shown(t).get(name, 0), name)) for t in kept]
        counts = Counter(self.cover)
        return dict(points=len(points), triangles=len(kept), unmatched_edges=self.unmatched, unmatched_near=sorted({(round(a[0], -1), round(a[1], -1)) for a, _ in self.lost})[:12], blended=sum(len(s) > 1 for s in self.stacks),
                    cover={k: round(v/len(kept), 3) for k, v in counts.most_common()})

    def layers(self, x, y, z, wild, cut, fade):
        """How strongly each ground cover shows at a point, before upper layers hide it."""
        r = self.recipe
        near = self.domain_near(x, y)
        if not near:
            near = [min(self.domain, key=lambda k: hypot(x-self.at(k)[0], y-self.at(k)[1]))]
        k = min(near, key=lambda k: hypot(x-self.at(k)[0], y-self.at(k)[1]))
        grass = self.config["banks"][self.bank[k]]["grass"]
        west = grass == "west"
        weights = {"south" if west else "east": 1.}
        if west:  # the northern and southern neighbours use different grass
            weights["west"] = smoothstep(.5+(y+90*self.noise(x, y, 5)-2780)/90)
        if grass not in ("west", "east"):
            weights = {grass: 1., **self.farmland(k, x, y)}
        weights["forest"] = (smoothstep(.5+(self.blend(wild, x, y)-cut)/fade)*smoothstep((self.route.get(k, 1e6)-8)/25)
                             * smoothstep(self.site_distance.get(k, 1e6)/40))
        low, high = r["rock"]
        weights["rock"] = smoothstep((self.blend(self.slope, x, y)-low)/(high-low))
        low, high = r["sand"]
        weights["sand"] = smoothstep((high+.7*self.noise(3*x, 3*y, 6)-z)/(high-low)) if self.shore[k] < 130 else 0.
        return {n: round(w, 3) for n, w in weights.items() if w > .02}

    def farmland(self, k, x, y):
        """Crops and dry grass in plots, scrub and dirt along the tracks."""
        weights, t, f = {}, self.recipe["tracks"], self.recipe["fields"]
        if self.shore[k] <= 0:
            return weights
        away = self.blend(self.track_distance, x, y) if any(n in self.track_distance for n in self.domain_near(x, y)) else 1e6
        road = self.route.get(k, 1e6)
        weights["track"] = smoothstep(1.5*(1-away/(2*t["dirt"])))*smoothstep((road-4)/12)
        weights["scrub"] = smoothstep(1.3*(1-away/t["scrub"]))*smoothstep((road-4)/16)
        clear = (smoothstep((away-t["scrub"]*.7)/14)*smoothstep((road-10)/12)*smoothstep((self.shore[k]-55)/20)
                 * smoothstep((self.site_distance.get(k, 1e6)-10)/15)*smoothstep((1.5*f["slope"]-self.blend(self.slope, x, y))/f["slope"]*2))
        spots = [(a, b) for a in (-6, 0, 6) for b in (-6, 0, 6)]
        mapped = sum(self.map.field(x+a, y+b) for a, b in spots)/9
        turn = .35*("main", "south", "east").index(self.bank[k]) if self.bank[k] in ("main", "south", "east") else 0.
        w, h = f["size"]
        u, v = (x*cos(turn)+y*sin(turn))/w, (y*cos(turn)-x*sin(turn))/h
        row = floor(v)
        u += .5*(row % 2)
        inner = min((u-floor(u))*w, (1-u+floor(u))*w, (v-row)*h, (1-v+row)*h)
        kind = Random(f"{self.config['seed']}/{floor(u)}/{row}").random()
        edge = smoothstep((inner-f["gap"])/8)*clear
        if kind < f["crop"]:
            weights["crop"] = edge*.95
        weights["hay"] = max(mapped*smoothstep((road-4)/10), edge if f["crop"] <= kind < f["crop"]+f["hay"] else 0.)
        return weights

    def stack(self, triangle):
        """Covers to draw on one triangle, lowest first; anything fully hidden is left out."""
        corners = [self.weights[i] for i in triangle]
        order = [n for n in self.order if any(n in c for c in corners)]
        base = max((k for k, n in enumerate(order) if all(c.get(n, 0) > .98 for c in corners)), default=0)
        return tuple(order[base:])

    def shown(self, triangle):
        seen, left = {}, 1.
        for name in reversed(self.order):
            w = sum(self.weights[i].get(name, 0) for i in triangle)/3
            seen[name] = left*w
            left *= 1-w
        return seen

    def blend(self, values, x, y):
        a, b = (x-self.x)/self.step, (y-self.y)/self.step
        i, j = floor(a), floor(b)
        a, b = a-i, b-j
        rows = [(values[k], w) for k, w in (((i, j), (1-a)*(1-b)), ((i+1, j), a*(1-b)), ((i, j+1), (1-a)*b), ((i+1, j+1), a*b)) if k in values]
        return sum(v*w for v, w in rows)/max(1e-9, sum(w for _, w in rows))

    def nearest(self, x, y):
        """The closest grid point of the region, searched outward so far places stay quick."""
        far = lambda k: (hypot(x-self.at(k)[0], y-self.at(k)[1]), k)
        i, j = round((x-self.x)/self.step), round((y-self.y)/self.step)
        for r in (2, 6, 18):
            near = [k for k in ((i+a, j+b) for a in range(-r, r+1) for b in range(-r, r+1)) if k in self.domain]
            if near:
                return min(near, key=far)
        return min(self.domain, key=far)

    def domain_near(self, x, y):
        i, j = floor((x-self.x)/self.step), floor((y-self.y)/self.step)
        return [(i+a, j+b) for a in (0, 1) for b in (0, 1) if (i+a, j+b) in self.domain]

    def preview(self, path, scale=3, palette=()):
        """Shaded picture of the planned ground beside the finished ground."""
        colors = dict(farm=(92, 122, 58), hay=(158, 156, 84), crop=(134, 112, 62), scrub=(112, 104, 66), track=(150, 112, 76), west=(98, 128, 58), south=(92, 116, 70), east=(98, 124, 72), forest=(104, 88, 56),
                      sand=(206, 186, 146), rock=(134, 132, 122))
        colors.update(palette)
        ours = Bins()
        for t, cover in zip(self.triangles, self.cover):
            ours.add(tuple(self.points[i][:3] for i in t), cover)
        canvas = Canvas(self.config["box"], scale)
        planes = Bins(100)
        for p in water_polygons(self.root, self.config["box"]):
            for i in range(1, len(p)-1):
                planes.add((p[0], p[i], p[i+1]))
        def ground(x, y):
            best = max(ours.heights(x, y), default=None)
            if best:
                return best
            done = max((h for h, _ in self.finished.heights(x, y)), default=None)
            return None if done is None else (done, None)
        for q in range(canvas.w):
            for row in range(canvas.h):
                x, y = canvas.world(q, row)
                hit = ground(x, y)
                water = any(True for _ in planes.heights(x, y))
                if hit is None:
                    color = (44, 78, 128) if water else (12, 12, 16)
                else:
                    z, cover = hit
                    other = ground(x-4, y+4)
                    light = 1+max(-.45, min(.45, (z-other[0])*.16)) if other else 1
                    base = colors[cover] if cover else (104, 108, 104)
                    if z < 0 and water:
                        base = tuple((a+2*b)//3 for a, b in zip(base, (44, 78, 128)))
                    elif abs(z/5-round(z/5)) < .02:
                        light *= .8
                    color = tuple(max(0, min(255, int(v*light))) for v in base)
                canvas.put(q, row, color)
        canvas.save(path)

    def save(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        data = pickle.dumps(dict(points=self.points, triangles=self.triangles, cover=self.cover, stacks=self.stacks, weights=self.weights, rim=self.rim, owners=self.owners, shore=self.shore, rim_segments=self.rim_segments,
                             banks=[self.bank[self.nearest(*c)]
                                    for c in (tuple(sum(self.points[i][a] for i in t)/3 for a in (0, 1)) for t in self.triangles)],
                             domain=self.domain, land=self.land, top=set(self.top), step=self.step, origin=(self.x, self.y),
                             site_level=self.site_level, sites=self.site, keep=self.keep,
                             routes={k for k, d in self.route.items() if d == 0 and k in self.land}, z=self.z))
        (folder/"plan.pickle").write_bytes(data)  # only once everything is ready


def build(root, name, picture=True):
    from time import time
    start = time()
    region = Region(root, name)
    folder = root/"analysis/regions"/name
    report = {}
    for stage in ("survey", "heights", "mesh"):
        report[stage] = getattr(region, stage)()
        print(stage, round(time()-start), "s", json.dumps(report[stage]), flush=True)
    region.save(folder)
    (folder/"report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    if not picture:
        return
    region.preview(folder/"preview.png")
    print("preview", folder/"preview.png", round(time()-start), "s")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("region")
    parser.add_argument("--no-preview", action="store_true")
    args = parser.parse_args()
    build(Path(__file__).resolve().parents[1], args.region, not args.no_preview)
