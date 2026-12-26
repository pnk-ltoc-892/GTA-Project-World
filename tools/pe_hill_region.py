"""Plan a hilly region with smooth shorelines from the colours of the pause map.

Uses the gap builder's reading of finished ground, bridges and edges. The region's settings are in
config/regions.json ("cells_of", "box", "leave") and its shape rules in config/recipes/river-hills.json.
Package and check it with pe_region_release.py and pe_region_check.py.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict, deque
from math import cos, exp, floor, hypot, radians, sin
from random import Random
from time import time
import json
import pickle

import pe_inner_gaps as gaps
from pe_inner_gaps import CELL, ROOT, Gap, Looks, pieces
from pe_region_surfaces import index
from pe_wetland import belongs, in_boxes, is_wetland
from pe_region_terrain import Region, in_channel, kept, load, region_config, smoothstep


def kind(color):
    """What a pause-map colour stands for."""
    r, g, b = color[:3]
    if is_wetland(color):
        return "wetland"
    if r > 190 and g > 150 and b < 150:
        return "beach"
    if g > r+6 and b > r+4 and b < g+10 and r > 130:  # snow, and the grey-green off-road lines across it
        return "snow" if r > 200 else "trail"
    if r > 130 and max(r, g, b)-min(r, g, b) < 20 and r < 185:
        return "rock"
    if g > r+6 and r > 100 and b < 85:
        return "hill"
    if 90 < r < 140 and r >= g and g > b+8:
        return "brown"
    if 140 <= r < 190 and r > g+8 and g > b+8:
        return "desert"
    return None


def plain(color):
    """The map's ordinary green land. Without it, "fill_shows" gives such land the nearest rock or brown."""
    r, g, b = color[:3]
    return g > r+30 and g > b+35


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


def in_outline(x, y, outline):
    inside = False
    for (a, b), (c, e) in zip(outline, outline[1:]+outline[:1]):
        if (b > y) != (e > y) and x < (c-a)*(y-b)/(e-b)+a:
            inside = not inside
    return inside


class Hills(Gap):
    smallest_piece = 2

    def __init__(self, name):
        config, recipe = region_config(ROOT, name)
        world = load(ROOT/"analysis/region_boundaries/world.json")
        missing = {(a, b) for a, b, _ in world["missing"]}
        if config.get("cells_of"):
            x, y = config["cells_of"]
            whole = next(set(q) for q in pieces(missing) if (floor(x/CELL), floor(y/CELL)) in q)
        else:  # several separate pieces, such as islands: everything inside the outlines
            whole = {k for k in missing if any(in_outline((k[0]+.5)*CELL, (k[1]+.5)*CELL, o) for o in config["within"])}
        leave = config.get("leave", ())
        # Small specks inside the box are filled too; larger places wait for their own turn.
        targets = {k for k in whole if not kept(leave, (k[0]+.5)*CELL, (k[1]+.5)*CELL)}
        if config.get("within"):  # stage borders drawn as outlines
            targets = {k for k in targets if any(in_outline((k[0]+.5)*CELL, (k[1]+.5)*CELL, o) for o in config["within"])}
        targets = {k for k in targets if not any(in_outline((k[0]+.5)*CELL, (k[1]+.5)*CELL, o) for o in config.get("without", ()))}
        targets |= {k for a, b, c, d in config.get("also", ()) for k in ((i, j) for i in range(floor(a/CELL), floor(c/CELL)) for j in range(floor(b/CELL), floor(d/CELL)))}
        small = {k for q in pieces(missing-whole) if len(q) < 40 for k in q}
        flat = frozenset(missing-targets-small)
        config = dict(config, longest=70, meet_foot_of_walls=True, sites=[], join_regions=True, far_banks_stand=False, smallest_water=config.get("smallest_pond", 6000),
                      banks={"gap": dict(donors=config["donors"], relief=recipe["hills"]["relief"], grass="grass")})
        Region.__init__(self, ROOT, name, (config, recipe))
        self.targets, self.flat, self.looks, self.area = targets, flat, Looks(), len(targets)*CELL**2/1e6
        self.keep = config["keep_existing"] = lambda a, b: (floor(a/CELL), floor(b/CELL)) in flat
        self.order = tuple(recipe["materials"])
        mapped = self.map.wet
        ponds, known = config.get("wetland", {}).get("ponds"), {}
        def pond(x, y):
            """Ponds and creeks between the roads, anywhere the map shows wetland."""
            k = round(x/4), round(y/4)
            if k not in known:
                known[k] = False
                if self.noise(4*x, 4*y, 21) > ponds or abs(self.noise(2.6*x, 2.6*y, 22)) < .17 and self.noise(1.3*x, 1.3*y, 23) > .2:
                    known[k] = is_wetland(self.map.color(x, y)) and not any(
                        self.map.route(x+d*cos(t*.785), y+d*sin(t*.785)) for d in (12, 26, 40) for t in range(8))
            return known[k]
        self.map.wet = lambda x, y: in_channel(config.get("channels", ()), x, y) or mapped(x, y) or bool(ponds) and pond(x, y)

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
        ignored = self.config.get("ignore", ())  # placements hidden behind or under others, such as a sea wall below a road
        models = [m for m in models if m[0] not in ignored]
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
        for k in wet:  # middles of wide lakes that earlier stages left without a bed
            if k not in self.top and kept(self.config.get("beds", ()), *self.at(k)):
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
            swamp = self.config.get("wetland")
            if self.recipe.get("plain_green"):
                count = Counter(kind(c) or ("green" if plain(c) else None) for c in (self.map.color(x+a, y+b) for a, b in spots))
            if swamp and in_boxes(swamp.get("boxes", ()), x, y):
                count = Counter(wetland=len(spots))  # every islet inside the swamp belongs to it
            elif swamp and "greens" in swamp:
                count = Counter("wetland" if belongs(swamp, self.map.color(x+a, y+b), x, y) else kind(self.map.color(x+a, y+b)) for a, b in spots)
            if "snow" not in self.recipe["materials"]:  # white summits outside the snow region are bare rock
                count["rock"] += count.pop("snow", 0)+count.pop("trail", 0)
            seen = max(1, 9-count[None]) if self.recipe.get("fill_shows") else 9  # road pixels don't dilute what lies beside them
            self.shows[k] = {n: v/seen for n, v in count.items() if n}
        if self.recipe.get("fill_shows"):  # ground under mapped roads looks like the land beside them
            known = {k: k for k in self.domain if self.shows[k]}
            queue = deque(sorted(known))
            while queue:
                k = queue.popleft()
                for n in self.around(k):
                    if n in self.shows and n not in known:
                        known[n] = known[k]
                        queue.append(n)
            self.shows = {k: self.shows[known.get(k, k)] for k in self.shows}
        return dict(land_km2=round(len(self.land)*self.step**2/1e6, 2), bed_km2=round((len(self.domain)-len(self.land))*self.step**2/1e6, 2),
                    shorelines=len(self.lines), rim_points=len(self.rim), unreadable=result and result[1])

    # ---- heights

    def shaped(self):
        """Heights of an approved terrain concept, read from the grid named in the settings."""
        if not self.config.get("shape"):
            return lambda x, y: None
        grid = load(ROOT/self.config["shape"])
        (ox, oy), step, rows = grid["origin"], grid["step"], grid["rows"]
        def height(x, y):
            a, b = (x-ox)/step, (y-oy)/step
            i, j, total, weight = floor(a), floor(b), 0., 0.
            for m, n, w in ((i, j, (i+1-a)*(j+1-b)), (i+1, j, (a-i)*(j+1-b)), (i, j+1, (i+1-a)*(b-j)), (i+1, j+1, (a-i)*(b-j))):
                if 0 <= n < len(rows) and 0 <= m < len(rows[n]) and rows[n][m] is not None:
                    total, weight = total+w*rows[n][m], weight+w
            return total/weight if weight > .2 else None
        return height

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

    def named_hills(self, x, y):
        """Height added by the hills listed in the settings: x, y, height, half length, half width, angle."""
        total = 0.
        for _, cx, cy, height, long, wide, angle in self.config.get("hills", ()):
            c, s, p, q = cos(radians(angle)), sin(radians(angle)), x-cx, y-cy
            e = ((p*c+q*s)/long)**2+((q*c-p*s)/wide)**2
            if e < 6:
                total += height*exp(-e)
        return total

    def relief_sizes(self):
        """Size of the borrowed shapes at each point, by what the map shows, with soft borders."""
        sizes = self.recipe.get("relief_by")
        if not sizes:
            return {}
        out = {k: next((v for n, v in sizes.items() if self.shows[k].get(n, 0) >= .34), self.recipe["hills"]["relief"]) for k in self.domain}
        for _ in range(12):
            out = {k: (2*v+sum(out.get(n, v) for n in self.around(k)))/6 for k, v in out.items()}
        return out

    def on_track(self, k):
        x, y = self.at(k)
        if any(in_outline(x, y, o) for o in self.config.get("wild", ())):  # off-road islands draw their tracks a little greyer
            for a in (-4, 0, 4):
                for b in (-4, 0, 4):
                    red, green, blue = self.map.color(x+a, y+b)[:3]
                    if 100 < red < 135 and red >= green and green > blue+10:
                        return True
        return super().on_track(k)

    def climb_tracks(self, z, fixed, fade):
        """Brown tracks climb, crest and drop in waves, cutting through the hills they cross."""
        t = self.recipe["tracks"].get("climb")
        if not t:
            return None
        brown = {k for k in self.land if self.on_track(k)}
        # Wide brown marks are steep ground, not tracks.
        thin = {k for k in brown if sum((k[0]+a, k[1]+b) in brown for a in range(-2, 3) for b in range(-2, 3)) <= 15}
        beside = lambda k: [(k[0]+a, k[1]+b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and (k[0]+a, k[1]+b) in thin]
        def along(start):
            seen, queue = {start: 0.}, deque([start])
            while queue:
                k = queue.popleft()
                for n in beside(k):
                    if n not in seen:
                        seen[n] = seen[k]+self.step*hypot(n[0]-k[0], n[1]-k[1])
                        queue.append(n)
            return seen
        level, left = {k: z[k] for k in thin}, set(thin)
        for _ in range(10):
            level = {k: (level[k]+sum(level[n] for n in beside(k)))/(1+len(beside(k))) for k in level}
        self.tracks, wish = {}, {}
        while left:
            reach = along(min(left))
            left -= set(reach)
            path = along(max(sorted(reach), key=reach.get))
            if max(path.values()) < t["shortest"]:
                continue
            self.tracks.update(path)
            turn = self.random.uniform(0, 6.283)
            for k, d in path.items():
                calm = (1-self.city.get(k, 0))*smoothstep(fade["edge"].get(k, 1e6)/90)*smoothstep((self.shore[k]-25)/60)*smoothstep((fade["route"].get(k, 1e6)-15)/50)
                wish[k] = level[k]+calm*t["height"]*sin(6.283*d/t["wave"]+turn)*(1+.25*self.noise(*self.at(k), 14))
        owner, queue = {k: (0., k) for k in wish}, deque(wish)
        while queue:
            k = queue.popleft()
            d, source = owner[k]
            if d < t["bank"]:
                for n in self.around(k):
                    if n in z and d+self.step < owner.get(n, (1e9,))[0]:
                        owner[n] = d+self.step, source
                        queue.append(n)
        for k, (d, source) in owner.items():
            if k not in fixed and self.shore[k] > 15:
                w = smoothstep(1-(d-t["half"])/(t["bank"]-t["half"]))
                z[k] = wish[source]*w+z[k]*(1-w)
        return len(self.tracks)

    def track_grades(self, z):
        """Steepness along the finished tracks, in percent: median, 90th percentile, and share above 10%."""
        found = []
        for k, d in self.tracks.items():
            n = [m for m in ((k[0]+a, k[1]+b) for a in (-2, 0, 2) for b in (-2, 0, 2)) if m in self.tracks and abs(self.tracks[m]-d) > 1.5*self.step]
            if n:
                found.append(max(abs(z[m]-z[k])/abs(self.tracks[m]-d) for m in n))
        found.sort()
        return [round(100*found[len(found)*q//100]) for q in (50, 90)]+[round(100*sum(v > .1 for v in found)/len(found))] if found else None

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
        self.guides, soft = [], {}  # soft guides shape the broad level but do not pin the ground
        for x, y, z in index(ROOT).execute("select x,y,z from node where vehicle=1 and z>2 and x between ? and ? and y between ? and ?", (self.x, self.u, self.y, self.v)):
            k = round((x-self.x)/step), round((y-self.y)/step)
            if k in self.land and k not in fixed and self.shore[k] > 40 and z < self.config.get("guides_below", 1e9):  # some original road points float in the sky
                (soft if self.config.get("soft_guides") else fixed)[k] = z
                self.guides.append((x, y, z))
        # Paved sites such as the airfield are one level surface.
        for *site, height in self.config.get("pads", ()):
            paved = [k for k in self.land if kept([site], *self.at(k)) and self.shows[k].get("rock", 0) >= .34]
            for k in self.distance(paved, 26):
                if k in self.land and k not in rim and self.shore[k] >= 30 and kept([site], *self.at(k)):
                    fixed[k] = height
        # Flat country settles to one height away from the shore and finished edges, so roads can cross it easily.
        settled, near_rim = {**soft, **fixed}, self.distance(rim, 90)
        for *site, height, shore in self.config.get("settle", ()):
            settled.update({k: height for k in self.land if k not in settled and k not in near_rim and self.shore[k] > shore and kept([site], *self.at(k))})
        # City sites are one level surface that fades into the country around them.
        self.city, firm = {}, set()
        for name, height, outline in self.config.get("cities", ()):
            ground = [k for k in self.land if in_outline(*self.at(k), outline)]
            if name in self.config.get("firm", ()):  # roads crossing the site keep its height too, as on a runway
                held = [k for k in ground if k not in fixed and k not in near_rim]
                fixed.update(dict.fromkeys(held, height))
                firm.update(held)
            if height is not None:  # without a height the site keeps the level of its neighbours and old roads
                settled.update({k: height for k in ground if k not in fixed and k not in near_rim and self.shore[k] > 60})
            for k, d in self.distance(ground, 200).items():
                self.city[k] = max(self.city.get(k, 0), 1-smoothstep(d/200))
        # Long even climbs from one point to another, held back near shores and finished edges.
        for x0, y0, z0, x1, y1, z1, outline in self.config.get("climbs", ()):
            wide, back = (x1-x0)**2+(y1-y0)**2, self.distance(rim, 900)
            for k in self.land:
                x, y = self.at(k)
                if k not in settled and k not in near_rim and self.shore[k] > 60 and in_outline(x, y, outline):
                    t = max(0., min(1., ((x-x0)*(x1-x0)+(y-y0)*(y1-y0))/wide))
                    settled[k] = min(z0+(z1-z0)*t, 4+.13*self.shore[k], 12+.09*back.get(k, 900))
        shape = self.shaped()
        for k in self.land:
            if k not in settled and k not in near_rim and self.shore[k] > (22 if any(in_outline(*self.at(k), o) for o in self.config.get("bold", ())) else 45):
                z = shape(*self.at(k))
                if z is not None:
                    settled[k] = z
        base = self.level(settled, rounds=260)
        lift, found = self.lifts()
        fade = {n: self.distance(keys, clear[n]*2) for n, keys in (
            ("edge", rim), ("route", [k for k in self.land if self.map.route(*self.at(k)) or k in soft]))}  # soft guides also mark roads the map hides
        self.route, self.site, self.site_level, self.site_distance = fade["route"], {}, {}, {}
        guide = self.distance([k for k in fixed if k not in rim and self.shore[k] > 40], 80)
        value = [(self.donor(b)[0], self.random.uniform(0, 3000), self.random.uniform(0, 3000)) for b in self.config["donors"]]
        z, self.relief, size = dict(base), {}, self.relief_sizes()
        low, high = r["vary"]
        for k in self.domain-set(fixed):
            x, y = self.at(k)
            f, dx, dy = value[int(abs(self.noise(x/3, y/3, 11))*7) % len(value)] if len(value) > 1 else value[0]
            bent = max(-1.6, min(1.6, f(x-self.x+dx+r["warp"]*self.noise(x, y, 1), y-self.y+dy+r["warp"]*self.noise(x, y, 2))))
            self.relief[k] = bent
            calm = smoothstep(fade["edge"].get(k, 1e6)/clear["edge"])*smoothstep((self.shore[k]-20)/(35 if any(in_outline(x, y, o) for o in self.config.get("bold", ())) else clear["shore"]))
            calm *= .35+.65*smoothstep(guide.get(k, 1e6)/80)
            calm *= 1-.95*self.city.get(k, 0)
            small = size.get(k, r["hills"]["relief"])*(low+(high-low)*smoothstep(.5+.4*self.noise(x, y, 3)))
            z[k] += calm*(self.named_hills(x, y)*(.8+.2*bent)+lift[k]*(1.1 if base[k] < 45 else .75)+small*bent*(.4+.6*smoothstep(fade["route"].get(k, 1e6)/clear["route"])))
        for k in self.land-set(fixed):
            z[k] = max(z[k], min(3.5, self.bankside(self.shore[k], k)))
        self.track_distance = {}
        self.raise_tracks(z, fixed, dict(fade, site={}, shore=self.distance([k for k in self.domain if self.shore[k] <= step], 200)))
        report = self.climb_tracks(z, fixed, fade)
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
        lane = [k for k in self.land if k not in rim and k not in firm and self.route.get(k, 1e6) <= step*1.5 and self.shore[k] > 15]
        gentle, inner = r["route_slope"]*step, set(lane)
        pull = r.get("route_pull", .2)  # how much the ground beside a route bends it
        for _ in range(r.get("route_rounds", 170)):
            for k in lane:
                road = [z[n] for n in self.around(k) if n in inner] or [z[k]]
                every = [z[n] for n in self.around(k) if n in z]
                z[k] += .6*((1-pull)*sum(road)/len(road)+pull*sum(every)/len(every)-z[k])
                z[k] = max(min(road)-gentle, min(max(road)+gentle, z[k]))
        if r.get("route_limit"):  # no corridor point may differ from the next by more than the allowed grade
            near = {k: [(n, r["route_limit"]*step*hypot(n[0]-k[0], n[1]-k[1])) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b)
                        for n in [(k[0]+a, k[1]+b)] if n in inner or n in firm or n in rim and self.route.get(n, 1e6) <= step*1.5] for k in lane}
            for k in lane:  # also across short breaks in the mapped lines
                near[k] += [(n, r["route_limit"]*step*3) for a, b in ((3, 0), (-3, 0), (0, 3), (0, -3), (2, 2), (2, -2), (-2, 2), (-2, -2)) for n in [(k[0]+a, k[1]+b)] if n in inner]
            for turn in range(400):
                moved = 0.
                for k in (lane if turn % 2 else reversed(lane)):
                    if near[k]:
                        low, high = max(z[n]-g for n, g in near[k]), min(z[n]+g for n, g in near[k])
                        new = (low+high)/2 if low > high else max(low, min(high, z[k]))
                        moved, z[k] = max(moved, abs(new-z[k])), new
                if moved < .01:
                    break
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
        low = self.distance([k for k in fixed if z[k] < 1], 60)
        for k in self.land-set(fixed):  # shaping tracks and roads must not leave pits below the water
            z[k] = max(z[k], min(3.5, self.bankside(self.shore[k], k), .2+.06*low.get(k, 60)))  # rising gently from low finished ground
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
        if report:
            found["track_grade"] = self.track_grades(z)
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

    def crops(self, mapped, away, road, x, y, plain=0.):
        """Plots of ploughed land, hay and dry grass where the map draws olive fields, and on a share of the flat green land if the recipe says so."""
        f, turn = self.recipe["fields"], radians(self.config.get("field_angle", 0))
        w, h = f["size"]
        u, v = (x*cos(turn)+y*sin(turn))/w, (y*cos(turn)-x*sin(turn))/h
        row = floor(v)
        u += .5*(row % 2)
        inner = min((u-floor(u))*w, (1-u+floor(u))*w, (v-row)*h, (1-v+row)*h)
        if Random(f"plain/{self.config['seed']}/{floor(u)}/{row}").random() < f.get("plain", 0):
            mapped = max(mapped, plain)
        edge = smoothstep((inner-f["gap"])/7)*smoothstep(mapped*2-.7)*smoothstep((away-f["track"])/8)*smoothstep((road-10)/10)
        pick = Random(f"{self.config['seed']}/{floor(u)}/{row}").random()
        for name in ("crop", "hay", "dry"):
            pick -= f["shares"][name]
            if pick < 0:
                return {"dry": 0., name: edge}
        return {"dry": 0.}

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
        if any(in_outline(x, y, o) for o in self.config.get("wild", ())):  # rough dry grass and scrub
            weights["dry"] = max(weights["dry"], .85*smoothstep(.5+.7*self.noise(x*2.5, y*2.5, 19)))
            weights["scrub"] = max(weights["scrub"], .8*smoothstep(.05+.8*self.noise(x*4, y*4, 23)))
        if "fields" in r:
            flat = show("green")*smoothstep((.13-self.slope.get(k, 0))/.05)*smoothstep((38-z)/8)*smoothstep((shore-70)/20)
            weights.update(self.crops(show("hill"), away, road, x, y, flat))
        if "pine" in r["materials"]:  # dark forest grass on the higher green slopes
            weights["pine"] = smoothstep((z-20+14*self.noise(x*2, y*2, 17))/22)
        if "wet" in r["materials"]:
            swamp = smoothstep(show("wetland")*1.6-.2)
            weights["wet"] = swamp
            weights["mud"] = swamp*smoothstep((1.5+.6*self.noise(3*x, 3*y, 8)-z)/1.1)
        if "desert" in r["materials"]:
            weights["desert"] = smoothstep(show("desert")*1.5-.25+.15*self.noise(x*2, y*2, 7))
        swamp = weights.get("wet", 0.)
        weights["forest"] = smoothstep(.5+(self.blend(wild, x, y)-cut)/fade)*smoothstep((road-8)/25)
        weights["track"] = smoothstep(1.5*(1-away/(2*t["dirt"])))*smoothstep((road-4)/12)
        low, high = r["rock"]
        weights["rock"] = max(smoothstep((self.blend(self.slope, x, y)-low)/(high-low)), smoothstep(show("rock")*1.6-.3)*smoothstep((road-4)/12)
                              if not kept(self.config.get("level", ()), x, y) and self.city.get(k, 0) < .5 else 0.)
        weights["stone"] = weights["rock"]*smoothstep(.5+.9*self.noise(x*3, y*3, 12))*.85
        if "snow" in r["materials"]:
            steep = self.blend(self.slope, x, y)
            snow = smoothstep(show("snow")*1.5+show("trail")*1.5-.25+.2*self.noise(x*3, y*3, 15))
            snow = max(snow, smoothstep(self.city.get(k, 0)*2-.5))  # towns stand on snow, whatever their blocks look like on the map
            weights["snow"] = snow
            weights["worn"] = snow*smoothstep(show("trail")*3-.3)*smoothstep((road-16)/8)  # not the soft edges of paved roads
            low, high = r["bare"]
            weights["bare"] = snow*smoothstep((steep+.12*self.noise(x*4, y*4, 16)-low)/(high-low))*(1-weights["worn"])
            for n in ("rock", "stone", "forest"):
                weights[n] *= 1-snow
        beach = self.sandy.get(k, 0)
        weights["sand"] = max(smoothstep((3.2+1.2*self.noise(3*x, 3*y, 6)-z)/1.6)*smoothstep(beach*1.6), smoothstep(show("beach")*1.6-.2),
                              smoothstep((.9+.35*self.noise(3*x, 3*y, 6)-z)/.7) if shore < 60 else 0.)
        for n in ("sand", "rock", "stone"):
            weights[n] *= 1-swamp  # wetland banks are mud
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
        colors = dict(grass=(84, 116, 60), dry=(150, 150, 80), scrub=(112, 104, 66), forest=(70, 88, 50), track=(150, 112, 76), rock=(134, 132, 122), stone=(150, 148, 142), sand=(214, 192, 146), desert=(196, 164, 122), wet=(58, 78, 44), mud=(104, 86, 66), crop=(128, 96, 58), hay=(186, 172, 92), snow=(232, 238, 242), worn=(150, 140, 126), bare=(168, 170, 178), pine=(56, 84, 58))
        region.preview(folder/"preview.png", 5, colors)
        print("preview", round(time()-start), "s")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("region")
    parser.add_argument("--no-preview", action="store_true")
    parser.add_argument("--same-survey", action="store_true", help="reuse the last survey while tuning heights")
    args = parser.parse_args()
    main(args.region, not args.no_preview, args.same_survey)
