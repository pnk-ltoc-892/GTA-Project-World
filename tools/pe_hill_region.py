"""Plan a hilly region with smooth shorelines from the colours of the pause map.

Uses the gap builder's reading of finished ground, bridges and edges. The region's settings are in
config/regions.json ("cells_of", "box", "leave") and its shape rules in config/recipes/river-hills.json.
Package and check it with pe_region_release.py and pe_region_check.py.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from math import cos, exp, floor, hypot, sin
from time import time
import json
import pickle

import pe_inner_gaps as gaps
from pe_inner_gaps import CELL, ROOT, Gap, Looks, pieces
from pe_region_surfaces import index
from pe_region_terrain import Region, in_channel, kept, load, region_config, smoothstep


def kind(color):
    """What a pause-map colour stands for."""
    r, g, b = color[:3]
    if r > 190 and g > 150 and b < 150:
        return "beach"
    if r > 130 and max(r, g, b)-min(r, g, b) < 20 and r < 185:
        return "rock"
    if g > r+6 and r > 100 and b < 85:
        return "hill"
    if 90 < r < 140 and r >= g and g > b+8:
        return "brown"
    return None


def contour(value, cells, level=.5):
    """Smooth closed or open lines where a grid field crosses a level (marching squares)."""
    links = defaultdict(list)
    def cross(a, b):
        p, q = value[a]-level, value[b]-level
        t = p/(p-q)
        return a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t
    for i, j in cells:
        ring = (i, j), (i+1, j), (i+1, j+1), (i, j+1)
        if any(k not in value for k in ring):
            continue
        hits = [(min(a, b), max(a, b)) for a, b in zip(ring, ring[1:]+ring[:1]) if (value[a] >= level) != (value[b] >= level)]
        for a, b in zip(hits[::2], hits[1::2]):
            links[a].append(b)
            links[b].append(a)
    lines, seen = [], set()
    for start in sorted(links, key=lambda e: (len(links[e]) != 1, e)):
        if start in seen:
            continue
        line, edge = [], start
        while edge is not None:
            seen.add(edge)
            line.append(cross(*edge))
            edge = next((n for n in links[edge] if n not in seen), None)
        if len(line) > 3:
            if len(links[start]) == 2 and hypot(line[0][0]-line[-1][0], line[0][1]-line[-1][1]) < 2:
                line.append(line[0])
            lines.append(line)
    return lines


def spaced(line, gap):
    """Points at an even distance along a line, with the direction there."""
    out, left = [], 0.
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        size = hypot(bx-ax, by-ay)
        if size < 1e-9:
            continue
        at = left
        while at < size:
            out.append((ax+(bx-ax)*at/size, ay+(by-ay)*at/size, (bx-ax)/size, (by-ay)/size))
            at += gap
        left = at-size
    return out


class Hills(Gap):
    smallest_piece = 2

    def __init__(self, name):
        config, recipe = region_config(ROOT, name)
        world = load(ROOT/"analysis/region_boundaries/world.json")
        missing = {(a, b) for a, b, _ in world["missing"]}
        x, y = config["cells_of"]
        whole = next(set(q) for q in pieces(missing) if (floor(x/CELL), floor(y/CELL)) in q)
        leave = config.get("leave", ())
        # Small specks inside the box are filled too; larger places wait for their own turn.
        targets = {k for k in whole if not kept(leave, (k[0]+.5)*CELL, (k[1]+.5)*CELL)}
        targets |= {k for a, b, c, d in config.get("also", ()) for k in ((i, j) for i in range(floor(a/CELL), floor(c/CELL)) for j in range(floor(b/CELL), floor(d/CELL)))}
        small = {k for q in pieces(missing-whole) if len(q) < 40 for k in q}
        flat = frozenset(missing-targets-small)
        config = dict(config, longest=70, meet_foot_of_walls=True, sites=[], join_regions=True, far_banks_stand=False, smallest_water=6000,
                      banks={"gap": dict(donors=config["donors"], relief=recipe["hills"]["relief"], grass="grass")})
        Region.__init__(self, ROOT, name, (config, recipe))
        self.targets, self.flat, self.looks, self.area = targets, flat, Looks(), len(targets)*CELL**2/1e6
        self.keep = config["keep_existing"] = lambda a, b: (floor(a/CELL), floor(b/CELL)) in flat
        self.order = tuple(recipe["materials"])
        mapped = self.map.wet
        self.map.wet = lambda x, y: in_channel(config.get("channels", ()), x, y) or mapped(x, y)

    # ---- shoreline

    def wanted(self, x, y):
        """This region's land and the water just beside it, where original sea bed may be covered."""
        i, j = floor(x/CELL), floor(y/CELL)
        if not any((i+a, j+b) in self.targets for a in (-1, 0, 1) for b in (-1, 0, 1)):
            return False
        return any(not self.map.wet(x+a, y+b) for a in (-28, 0, 28) for b in (-28, 0, 28))

    def touches(self, x, y):
        """Also the slivers between finished edges that are too narrow to hold a grid point."""
        return Region.touches(self, x, y) or (floor(x/CELL), floor(y/CELL)) in self.targets and not self.map.wet(x, y)

    def fills(self, triangle, x, y):
        if Region.touches(self, x, y):
            return True
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (p[:3] for p in triangle)
        flat = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        lean = hypot((by-ay)*(cz-az)-(bz-az)*(cy-ay), (bz-az)*(cx-ax)-(bx-ax)*(cz-az))
        if not hasattr(self, "roads"):
            self.roads = {r[0] for r in index(ROOT).execute("select id from placement where category='road'")}
        between_roads = all(self.owners.get((p[0], p[1])) in self.roads | {None} for p in triangle)
        # Embankments, but not walls; the slot beside a bridge approach may be steeper.
        return max(az, bz, cz)-min(az, bz, cz) < 3 or lean < (4 if between_roads else 1.4)*flat

    def usable(self, models):
        return gaps.without_buried(gaps.without_seabed(models, self.wanted), self.inland)

    def inland(self, x, y):
        """This region's land well clear of the waterline."""
        return self.wanted(x, y) and not any(self.map.wet(x+a, y+b) for a in (-18, 0, 18) for b in (-18, 0, 18))

    def survey(self):
        result = Gap.survey(self)
        s, cell = self.recipe["shore"], lambda k: tuple(floor(v/CELL) for v in self.at(k))
        rough = {k: d > 0 for k, d in self.shore.items()}
        band = self.distance([k for k in rough if any(rough.get(n, rough[k]) != rough[k] for n in self.around(k))], 45)
        # How much of each half-step point's surroundings is land, read from the map at full detail.
        fine, half = {}, self.step/2
        def dry(x, y):
            c = self.map.color(x, y)[:3]
            k = round((x-self.x)/self.step), round((y-self.y)/self.step)
            if k not in band or max(c) < 70 or c[0] > 1.6*max(c[1:]):  # roads and rail say nothing about water
                return rough.get(k, False)
            return not self.map.wet(x, y)
        spots = {}
        for i, j in band:
            for a in (0, 1):
                for b in (0, 1):
                    k = 2*i+a, 2*j+b
                    if k not in spots:
                        x, y = self.x+k[0]*half, self.y+k[1]*half
                        spots[k] = sum(dry(x+p, y+q) for p in (-1.6, 1.6) for q in (-1.6, 1.6))/4
        for _ in range(round((s["curve"]/half)**2/2)):  # repeated averaging rounds the line like a soft brush
            spots = {k: (2*v+sum(spots.get(n, v) for n in self.around(k)))/6 for k, v in spots.items()}
        lines = contour(spots, spots)
        self.lines = [[(self.x+p[0]*half, self.y+p[1]*half) for p in line] for line in lines]
        # Signed distance to the smooth line.
        near = defaultdict(list)
        for line in self.lines:
            for (ax, ay), (bx, by) in zip(line, line[1:]):
                near[floor(ax/50), floor(ay/50)].append((ax, ay, bx, by))
        def away(x, y):
            i, j, best = floor(x/50), floor(y/50), 1e9
            for m in (-1, 0, 1):
                for n in (-1, 0, 1):
                    for ax, ay, bx, by in near.get((i+m, j+n), ()):
                        dx, dy = bx-ax, by-ay
                        t = max(0., min(1., ((x-ax)*dx+(y-ay)*dy)/max(1e-9, dx*dx+dy*dy)))
                        best = min(best, hypot(x-ax-t*dx, y-ay-t*dy))
            return best
        for k in band:
            d = away(*self.at(k))
            if d < 48:
                self.shore[k] = d if spots.get((2*k[0], 2*k[1]), 0) >= .5 else -d
        # Land and river bed from the new line. Rivers get a bed from bank to bank; the open sea only near land.
        reached = self.distance(self.land, 45)
        self.land = {k for k in reached if self.shore[k] > 0 and k not in self.top and cell(k) not in self.flat}
        for q in pieces(self.land):
            if len(q) < self.smallest_piece or len(q) < 150 and not any(cell(k) in self.targets for k in q):
                self.land -= set(q)
        wet = {k for k in self.nodes() if self.shore[k] <= 0}
        deep = self.distance([k for k in wet if self.shore[k] < -s["river"]], s["river"]*1.15)
        off = self.distance(self.land, s["river"]*1.3)
        self.domain = set(self.land)
        for k, d in off.items():
            if k in wet and k not in self.top and cell(k) not in self.flat and (d <= s["offshore"] or k not in deep):
                self.domain.add(k)
        self.bank = dict.fromkeys(self.domain, "gap")
        self.unwatered = sorted(k for k in self.domain-self.land if k not in self.sea)
        from pe_region_surfaces import exposed_edges
        self.rim, self.segments = self.trace_rim([e for e in exposed_edges(self.models, self.finished) if min(e[0][2], e[1][2]) > -30])
        # What the map shows at each land point.
        self.shows, spots = {}, [(a, b) for a in (-4, 0, 4) for b in (-4, 0, 4)]
        for k in self.domain:
            x, y = self.at(k)
            count = Counter(kind(self.map.color(x+a, y+b)) for a, b in spots)
            self.shows[k] = {n: v/9 for n, v in count.items() if n}
        return dict(land_km2=round(len(self.land)*self.step**2/1e6, 2), bed_km2=round((len(self.domain)-len(self.land))*self.step**2/1e6, 2),
                    shorelines=len(self.lines), rim_points=len(self.rim), unreadable=result and result[1])

    # ---- heights

    def bankside(self, d, k):
        """Height at a signed distance from the waterline."""
        s = self.recipe["shore"]
        if d <= 0:
            return -s["depth"]*(1-exp(d/s["deepen"]))
        rise = s["grass"]+(s["rock"]-s["grass"])*self.steep.get(k, 0)
        rise += (s["beach"]-rise)*self.sandy.get(k, 0)
        return rise*d

    def spread(self, keys, reach):
        """1 on the given points, fading smoothly to 0 at a distance."""
        return {k: smoothstep(1-d/reach) for k, d in self.distance(keys, reach).items()}

    def lifts(self):
        """Hilltops from light green patches, ridges from grey marks, knolls from brown patches."""
        r, share = self.recipe, lambda n, v: [k for k in self.land if self.shows[k].get(n, 0) >= v]
        lift, count = dict.fromkeys(self.domain, 0.), Counter()
        def raise_patch(patch, height, skirt, flat):
            inner, inside_ = set(patch), {}
            edge = [k for k in patch if any(n not in inner for n in self.around(k))]
            for k, d in self.distance(edge, 400).items():
                if k in inner:
                    inside_[k] = d
            deepest = max(inside_.values())+self.step
            for k, d in self.distance(patch, skirt).items():
                if k in lift:
                    top = height*(flat+(1-flat)*smoothstep(inside_[k]/deepest)) if k in inner else height*flat*smoothstep(1-d/skirt)
                    lift[k] = max(lift[k], top)
        unit = self.step**2
        level = self.config.get("level", ())
        h, g, n = r["hills"], r["ridges"], r["knolls"]
        for patch in pieces(share("hill", .5)):
            area = len(patch)*unit
            if area >= h["smallest"]:
                raise_patch(patch, min(h["high"], h["low"]+h["rise"]*area**.5), h["skirt"]+.45*area**.5, .7)
                count["hills"] += 1
        for patch in pieces(share("rock", .34)):
            area = len(patch)*unit
            if area >= g["smallest"] and not kept(level, *self.at(patch[0])):
                big = area >= g["mountain_size"]
                raise_patch(patch, g["mountain" if big else "height"], g["mountain_skirt" if big else "skirt"], .55)
                count["ridges"] += 1
        for patch in pieces(share("brown", .8)):
            if len(patch)*unit >= n["smallest"]:
                raise_patch(patch, n["height"], n["skirt"], .7)
                count["knolls"] += 1
        return lift, dict(count)

    def heights(self):
        r, step = self.recipe, self.step
        clear = r["clear"]
        beach = [k for k in self.domain if self.shows[k].get("beach", 0) >= .3]
        self.sandy = self.spread(beach, 60)
        self.steep = self.spread([k for k in self.land if self.shows[k].get("rock", 0) >= .3], 35)
        fixed = self.pinned()
        rim = set(fixed)
        for k in self.domain-rim:
            d = self.shore[k]
            if d <= 0 or d < 22:
                fixed[k] = self.bankside(d, k)
        self.guides = []
        for x, y, z in index(ROOT).execute("select x,y,z from node where vehicle=1 and z>2 and x between ? and ? and y between ? and ?", (self.x, self.u, self.y, self.v)):
            k = round((x-self.x)/step), round((y-self.y)/step)
            if k in self.land and k not in fixed and self.shore[k] > 40:
                fixed[k] = z
                self.guides.append((x, y, z))
        # Paved sites such as the airfield are one level surface.
        for *site, height in self.config.get("pads", ()):
            paved = [k for k in self.land if kept([site], *self.at(k)) and self.shows[k].get("rock", 0) >= .34]
            for k in self.distance(paved, 26):
                if k in self.land and k not in rim and self.shore[k] >= 30 and kept([site], *self.at(k)):
                    fixed[k] = height
        base = self.level(fixed, rounds=260)
        lift, found = self.lifts()
        fade = {n: self.distance(keys, clear[n]*2) for n, keys in (
            ("edge", rim), ("route", [k for k in self.land if self.map.route(*self.at(k))]))}
        self.route, self.site, self.site_level, self.site_distance = fade["route"], {}, {}, {}
        guide = self.distance([k for k in fixed if k not in rim and self.shore[k] > 40], 80)
        value = [(self.donor(b)[0], self.random.uniform(0, 3000), self.random.uniform(0, 3000)) for b in self.config["donors"]]
        z, self.relief = dict(base), {}
        low, high = r["vary"]
        for k in self.domain-set(fixed):
            x, y = self.at(k)
            f, dx, dy = value[int(abs(self.noise(x/3, y/3, 11))*7) % len(value)] if len(value) > 1 else value[0]
            bent = max(-1.6, min(1.6, f(x-self.x+dx+r["warp"]*self.noise(x, y, 1), y-self.y+dy+r["warp"]*self.noise(x, y, 2))))
            self.relief[k] = bent
            calm = smoothstep(fade["edge"].get(k, 1e6)/clear["edge"])*smoothstep((self.shore[k]-20)/clear["shore"])
            calm *= .35+.65*smoothstep(guide.get(k, 1e6)/80)
            small = r["hills"]["relief"]*(low+(high-low)*smoothstep(.5+.4*self.noise(x, y, 3)))
            z[k] += calm*(lift[k]*(1.1 if base[k] < 45 else .75)+small*bent*(.4+.6*smoothstep(fade["route"].get(k, 1e6)/clear["route"])))
        for k in self.land-set(fixed):
            z[k] = max(z[k], min(3.5, self.bankside(self.shore[k], k)))
        self.track_distance = {}
        self.raise_tracks(z, fixed, dict(fade, site={}, shore=self.distance([k for k in self.domain if self.shore[k] <= step], 200)))
        # Settle: grass slopes stay walkable, rock may be steeper.
        for _ in range(80):
            changed = 0
            for k in self.domain:
                if k in fixed:
                    continue
                limit = step*(r["max_slope"]+(r["rock_slope"]-r["max_slope"])*self.steep.get(k, 0))
                for n in self.around(k):
                    if n in z and abs(z[k]-z[n]) > limit:
                        z[k] = z[n]+limit*(1 if z[k] > z[n] else -1)
                        changed += 1
            if not changed:
                break
        # Shelves for the mapped roads and railway, eased into the ground beside them.
        lane = [k for k in self.land if k not in rim and self.route.get(k, 1e6) <= step*1.5 and self.shore[k] > 15]
        gentle, inner = r["route_slope"]*step, set(lane)
        for _ in range(170):
            for k in lane:
                road = [z[n] for n in self.around(k) if n in inner] or [z[k]]
                every = [z[n] for n in self.around(k) if n in z]
                z[k] += .6*(.8*sum(road)/len(road)+.2*sum(every)/len(every)-z[k])
                z[k] = max(min(road)-gentle, min(max(road)+gentle, z[k]))
        beside = [k for k in self.land if k not in fixed and k not in inner and self.route.get(k, 1e6) <= clear["route"]*1.6]
        for _ in range(14):
            for k in beside:
                ns = [z[n] for n in self.around(k) if n in z]
                z[k] += .4*(sum(ns)/len(ns)-z[k])
        free = [k for k in self.land if k not in fixed and k not in inner]
        for _ in range(3):  # round off the last creases
            for k in free:
                ns = [z[n] for n in self.around(k) if n in z]
                z[k] += .35*(sum(ns)/len(ns)-z[k])
        self.z, self.fixed, self.rim_cells = z, fixed, rim
        for k, floor_ in self.buildings().items():
            if floor_ < z[k] < floor_+4 and k not in rim:
                z[k] = floor_+.05
        for k in self.domain-rim:
            over = [h for h, _ in self.decks.heights(*self.at(k))]
            if over:
                z[k] = min(z[k], min(over)-1.6)
        def rise(a, b):
            return (z[a]-z[b])/(2*step) if a in z and b in z else 0.
        self.slope = {k: hypot(rise((k[0]+1, k[1]), (k[0]-1, k[1])), rise((k[0], k[1]+1), (k[0], k[1]-1))) for k in self.domain}
        for _ in range(2):
            self.slope = {k: sum(self.slope.get(n, v) for n in (k, k, *self.around(k)))/6 for k, v in self.slope.items()}
        land, slope, road = sorted(z[k] for k in self.land), sorted(self.slope[k] for k in self.land), sorted(self.slope[k] for k in lane)
        pick = lambda v, digits: [round(v[int(q*(len(v)-1))], digits) for q in (0, .1, .5, .9, 1)]
        return dict(found, guides=len(self.guides), height=pick(land, 1), slope=pick(slope, 2), route_slope=pick(road, 2))

    # ---- mesh and covers

    def extra_points(self):
        """The waterline itself, with a row of points on each side of it."""
        s = self.recipe["shore"]
        rows = [spaced(line, s["spacing"]) for line in self.lines]
        for row in rows:
            for x, y, _, _ in row:
                if self.domain_near(x, y):
                    yield x, y, 0.
        for row in rows:
            for x, y, dx, dy in row:
                for side in (-1, 1):
                    p, q = x-side*dy*s["row"], y+side*dx*s["row"]
                    near = self.domain_near(p, q)
                    if near:
                        k = min(near, key=lambda k: hypot(p-self.at(k)[0], q-self.at(k)[1]))
                        if abs(self.shore[k]) < 25:
                            sign = 1 if self.blend(self.shore, p, q) > 0 else -1
                            yield p, q, self.bankside(sign*s["row"], k)

    def covered_by_extra(self, k):
        return abs(self.shore[k]) < self.recipe["shore"]["row"]+5

    def layers(self, x, y, z, wild, cut, fade):
        r, near = self.recipe, self.domain_near(x, y)
        if not near:
            near = [self.nearest(x, y)]
        k = min(near, key=lambda k: hypot(x-self.at(k)[0], y-self.at(k)[1]))
        road, shore = self.route.get(k, 1e6), self.blend(self.shore, x, y) if self.domain_near(x, y) else self.shore[k]
        def show(name):
            return sum(self.shows[n].get(name, 0) for n in near)/len(near)
        away = self.blend(self.track_distance, x, y) if any(n in self.track_distance for n in self.domain_near(x, y)) else 1e6
        t = r["tracks"]
        weights = {"grass": 1.}
        weights["dry"] = smoothstep(show("hill")*1.5-.2+.18*self.noise(x*2, y*2, 5))*.9
        weights["scrub"] = max(smoothstep(1.3*(1-away/t["scrub"]))*smoothstep((road-4)/16), smoothstep(show("brown")*1.4-.4))
        weights["forest"] = smoothstep(.5+(self.blend(wild, x, y)-cut)/fade)*smoothstep((road-8)/25)
        weights["track"] = smoothstep(1.5*(1-away/(2*t["dirt"])))*smoothstep((road-4)/12)
        low, high = r["rock"]
        weights["rock"] = max(smoothstep((self.blend(self.slope, x, y)-low)/(high-low)), smoothstep(show("rock")*1.6-.3)*smoothstep((road-4)/12)
                              if not kept(self.config.get("level", ()), x, y) else 0.)
        weights["stone"] = weights["rock"]*smoothstep(.5+.9*self.noise(x*3, y*3, 12))*.85
        beach = self.sandy.get(k, 0)
        weights["sand"] = max(smoothstep((3.2+1.2*self.noise(3*x, 3*y, 6)-z)/1.6)*smoothstep(beach*1.6), smoothstep(show("beach")*1.6-.2),
                              smoothstep((.9+.35*self.noise(3*x, 3*y, 6)-z)/.7) if shore < 60 else 0.)
        return {n: round(w, 3) for n, w in weights.items() if w > .02}


SURVEYED = ("shore", "land", "domain", "bank", "rim", "segments", "owners", "finished", "decks", "top", "sea", "bridges", "objects", "walls", "lines", "shows", "unwatered")


def main(name, picture, again):
    gaps.refuse_installed(name)
    start, region = time(), Hills(name)
    report, saved = {}, ROOT/"analysis/regions"/name/"survey.pickle"
    for stage in ("survey", "heights", "mesh"):
        if stage == "survey" and again:
            report[stage], values = pickle.loads(saved.read_bytes())
            vars(region).update(values)
        else:
            report[stage] = getattr(region, stage)()
        if stage == "survey" and not again:
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_bytes(pickle.dumps((report[stage], {n: getattr(region, n) for n in SURVEYED})))
        print(stage, round(time()-start), "s", json.dumps(report[stage]), flush=True)
    folder, region.keep = ROOT/"analysis/regions"/name, ()
    region.save(folder)
    plan = pickle.loads((folder/"plan.pickle").read_bytes())
    plan.update(order=region.order, keep_cells=region.flat, bridges=region.bridges, objects=region.objects, unwatered=[region.at(k) for k in region.unwatered], lines=region.lines)
    (folder/"plan.pickle").write_bytes(pickle.dumps(plan))
    (folder/"report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    if picture:
        colors = dict(grass=(84, 116, 60), dry=(150, 150, 80), scrub=(112, 104, 66), forest=(70, 88, 50), track=(150, 112, 76), rock=(134, 132, 122), stone=(150, 148, 142), sand=(214, 192, 146))
        region.preview(folder/"preview.png", 5, colors)
        print("preview", round(time()-start), "s")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("region")
    parser.add_argument("--no-preview", action="store_true")
    parser.add_argument("--same-survey", action="store_true", help="reuse the last survey while tuning heights")
    args = parser.parse_args()
    main(args.region, not args.no_preview, args.same_survey)
