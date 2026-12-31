"""Cut a planned road network into the installed ground and stage it as one reversible release.

The road replaces the ground under it. Ground beside it is raised or lowered to meet the road's edge, fading out
within about four units for each unit of height, and is otherwise left exactly as it was. Only touched tiles are rebuilt.

pe_road_cut.py <area>          plan, cut and check in memory; saves analysis/regions/<area>/roads.pickle
pe_road_cut.py <area> --stage  the same, then stage the release for pe_region_install.py
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from math import atan2, cos, floor, hypot, pi, sin
from pathlib import Path
import json
import pickle

import pe_tile_release as tiles_in
import pe_wetland_clear as wetland
import pe_world_formats as fmt
from pe_prototype_formats import dff, img
from pe_region_release import Lighting, collision, tile_model, tiles
from pe_region_surfaces import index
from pe_region_terrain import region_config
from pe_road_mesh import KERB, LOOKS, meshed, q, use
from pe_road_net import BRIDGES, at, plan as road_plan, raised_ends, raised_widths, spaced
from pe_terrain_join import fit_terrain
from pe_settings import settings  # noqa: E402
from pe_where import game as game_folder  # noqa: E402

BANK, REACH = 4., 40.  # width of a bank for each unit of height, and the most it may take
LIGHT = {"lae2roadscoast": ((126, 125, 122, 255), (31, 21, 10, 255)), "cunteroads2": ((120, 120, 114, 255), (26, 22, 16, 255))}  # close to the original roads' own
SIZE = 25


def height(tri, x, y):
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (p[:3] for p in tri)
    d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
    if not d:
        return None
    u, v = ((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d, ((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d
    return u*az+v*bz+(1-u-v)*cz if min(u, v, 1-u-v) > -.0005 else None


def ground_plan(root, name):
    """(folder of the plan, stem of its tiles). Gap fills are named set/piece, such as inner-gaps/gap03."""
    if "/" in name:
        group, piece = name.split("/")
        return root/"analysis/regions"/group/"plans"/piece, piece
    return root/"analysis/regions"/name, "".join(p[:3] for p in name.split("-"))


def worn_ground(root, region, kept={}):
    """The ground a finished region left behind: dict(city, parts={plan name: plan}, history={plan name: [regions]}), or None."""
    path = root/"analysis/regions"/region/"ground.pickle"
    if not path.exists():
        return None
    key = path, path.stat().st_mtime_ns
    if key not in kept:
        kept.clear()
        kept[key] = pickle.loads(path.read_bytes())
    return kept[key]


def worn_by(root, name, area):
    """{plan name: the region that changed it last}, for the plans of this area that installed regions have built on.

    Two regions may lie on one ground plan and share tiles. The later one is cut from the ground the earlier one left, or
    its tiles would put grass back where the other's roads and yards are."""
    from pe_settings import settings as saved
    built = tiles_in.parent_of(root)[1].manifest["coverage"]["regions"]["built"]
    mine, best = {area["plan"]} if isinstance(area["plan"], str) else {*area["plan"]}, {}
    for region, row in saved(root, "road_areas").items():
        plans = {row["plan"]} if isinstance(row["plan"], str) else {*row["plan"]}
        if region == name or region not in built or not plans & mine:
            continue
        left = worn_ground(root, region)
        if left is None or left["city"] not in built:
            raise SystemExit(f"{region} is installed on the same ground, but its finished ground is not saved. Install its city, or run: pe_region_complete.py <its city> ground")
        for plan in plans & mine:
            past = left["history"][plan]
            if name not in past and len(past) > best.get(plan, (0,))[0]:
                best[plan] = len(past), region
    return {plan: region for plan, (_, region) in sorted(best.items())}


def wear(root, name, city, area, plan, new, changed, without=frozenset()):
    """Save the ground a region leaves behind, for the regions built after it on the same plans."""
    out = dict(city=city, parts={}, history={})
    for part in ground_parts(root, area):
        own, lookup = part["plan"], {}
        homes = own.get("home") or home_tiles(root, part)
        kept = dict(own, points=[], weights=[], triangles=[], cover=[], stacks=[], home=[])
        for i in range(len(own["triangles"])):
            n = i+part["start"]
            for p in changed.get(n, [n]):
                if (n, p) in without:
                    continue
                row = []
                for k in p if isinstance(p, tuple) else plan["triangles"][n]:
                    if k not in lookup:
                        lookup[k] = len(kept["points"])
                        kept["points"].append(new["points"][k])
                        kept["weights"].append(new["weights"][k])
                    row.append(lookup[k])
                kept["triangles"].append(tuple(row))
                look = plan if isinstance(p, tuple) else new
                kept["cover"].append(look["cover"][n])
                kept["stacks"].append(look["stacks"][n])
                kept["home"].append(homes[i])
        out["parts"][part["name"]] = kept
        past = area.get("worn", {}).get(part["name"])
        out["history"][part["name"]] = [*(worn_ground(root, past)["history"][part["name"]] if past else []), name]
    path = root/"analysis/regions"/name/"ground.pickle"
    path.with_suffix(".new").write_bytes(pickle.dumps(out, 4))
    path.with_suffix(".new").replace(path)
    return out


def recipe_of(root, part):
    return part["plan"]["recipe"] if "/" in part["name"] else region_config(root, part["name"])[1]


def home_tiles(root, part):
    """The number of the tile every triangle of an untouched plan belongs to."""
    home = [0]*len(part["plan"]["triangles"])
    for number, faces in enumerate(tiles(part["plan"], recipe_of(root, part)["tile"]).values()):
        for n in faces:
            home[n] = number
    return home


def ground_parts(root, area):
    """The ground plans an area lies on, one or several: [dict(name, stem, plan, start)]; start = its first triangle in the joined plan."""
    names, parts, start, worn = area["plan"], [], 0, area.get("worn", {})
    for name in [names] if isinstance(names, str) else names:
        folder, stem = ground_plan(root, name)
        plan = worn_ground(root, worn[name])["parts"][name] if name in worn else pickle.loads((folder/"plan.pickle").read_bytes())
        parts.append(dict(name=name, stem=stem, plan=plan, start=start))
        start += len(plan["triangles"])
    return parts


def joined(parts):
    """One plan for the cut. A single plan is returned as it is."""
    if len(parts) == 1:
        return parts[0]["plan"]
    out = dict(points=[], weights=[], triangles=[], cover=[], stacks=[], joined=True)
    for part in parts:
        shift = len(out["points"])
        plan = part["plan"]
        out["points"] += plan["points"]
        out["weights"] += plan["weights"]
        out["cover"] += plan["cover"]
        out["stacks"] += plan["stacks"]
        out["triangles"] += [tuple(i+shift for i in t) for t in plan["triangles"]]
    return out


class Ground:
    """The planned triangles of a region, by place."""
    def __init__(self, plan):
        self.points, self.triangles = plan["points"], plan["triangles"]
        self.cells, self.fine = defaultdict(list), {}
        for n, t in enumerate(self.triangles):
            xs, ys = [self.points[i][0] for i in t], [self.points[i][1] for i in t]
            for i in range(floor(min(xs)/SIZE), floor(max(xs)/SIZE)+1):
                for j in range(floor(min(ys)/SIZE), floor(max(ys)/SIZE)+1):
                    self.cells[i, j].append(n)

    def under(self, x, y):
        """(height, triangle) of the ground at a place, or (None, None)."""
        best, key = (None, None), (floor(x/5), floor(y/5))
        near = self.fine.get(key)
        if near is None:  # the few triangles that reach this 5-unit square, found once
            x0, y0 = key[0]*5-.01, key[1]*5-.01
            near = self.fine[key] = []
            for n in self.cells.get((floor(x/SIZE), floor(y/SIZE)), ()):
                a, b, c = (self.points[i] for i in self.triangles[n])
                if min(a[0], b[0], c[0]) <= x0+5.02 and max(a[0], b[0], c[0]) >= x0 and min(a[1], b[1], c[1]) <= y0+5.02 and max(a[1], b[1], c[1]) >= y0:
                    near.append(n)
        for n in near:
            z = height([self.points[i] for i in self.triangles[n]], x, y)
            if z is not None and (best[0] is None or z > best[0]):
                best = z, n
        return best


class Stock:
    """Original surfaces where the road runs on beyond our ground."""
    def __init__(self, root, boxes):
        import sys
        sys.path.append(str(root/"tools/road-survey"))
        from common import World
        self.worlds = [(b, World(b)) for b in boxes]

    def __call__(self, x, y, top=99.):
        for (a, b, c, d), world in self.worlds:
            if a <= x <= c and b <= y <= d:
                zs = [h[0] for h in world.at(x, y) if h[3] > 0 and h[0] < top]
                return max(zs) if zs else None
        return None


class Pull:
    """How far the ground beside the road moves: all of the difference at the road's edge, nothing at the bank's end."""
    def __init__(self, rim, ground):
        self.cells, self.edge = defaultdict(list), defaultdict(list)
        self.count = 0
        for a, b in rim:
            for i in range(floor(min(a[0], b[0])/20), floor(max(a[0], b[0])/20)+1):
                for j in range(floor(min(a[1], b[1])/20), floor(max(a[1], b[1])/20)+1):
                    self.edge[i, j].append((a, b))
            n = max(1, round(hypot(b[0]-a[0], b[1]-a[1])/1.5))
            for k in range(n):
                t = (k+.5)/n
                x, y, z = (p+(r-p)*t for p, r in zip(a, b))
                g = ground.under(x, y)[0]
                if g is not None:
                    dz = z-g
                    self.cells[floor(x/20), floor(y/20)].append((x, y, dz, min(REACH, max(2., BANK*abs(dz)))))
                    self.count += 1

    def __call__(self, x, y):
        i, j = floor(x/20), floor(y/20)
        total = pull = strongest = 0.
        for a in (-2, -1, 0, 1, 2):
            for b in (-2, -1, 0, 1, 2):
                for px, py, dz, width in self.cells.get((i+a, j+b), ()):
                    d = hypot(px-x, py-y)
                    if d < width:
                        w = 1/(d+.05)**2
                        f = 1-d/width
                        total += w
                        pull += w*dz*f
                        strongest = max(strongest, f)
        return pull/total if total else 0.

    def on_edge(self, x, y, near=.03):
        """Height of the road's edge at a place that lies on it, else None. The average of __call__ is a little off there."""
        for i, j in {(floor((x+a)/20), floor((y+b)/20)) for a in (-near, near) for b in (-near, near)}:
            for a, b in self.edge.get((i, j), ()):
                size = (b[0]-a[0])**2+(b[1]-a[1])**2
                t = max(0, min(1, ((x-a[0])*(b[0]-a[0])+(y-a[1])*(b[1]-a[1]))/size)) if size else 0
                if hypot(a[0]+t*(b[0]-a[0])-x, a[1]+t*(b[1]-a[1])-y) < near:
                    return a[2]+t*(b[2]-a[2])
        return None


def leads(area, net, stock):
    """Lines that start on an original street: exact first height, then just clear of everything they cross."""
    fixed, least, flare = [], [], {}
    for name, (x, y, z) in area["leads"].items():
        far = lambda n: min(hypot(p[0]-x, p[1]-y) for p in (net.edges[n]["points"][0], net.edges[n]["points"][-1]))
        if name not in net.edges and name[-2:] in (" a", " b") and name[:-2] in net.edges:  # a short piece held at both ends
            name = name[:-2]
        if area.get("transitions") and (name not in net.edges or far(name) > 30):  # merged into another line, or split: take the line that ends there now
            name = min((n for n in net.edges if "fine" not in net.edges[n]), key=far, default=None)
            if name is None or far(name) > 30:
                continue
        e = net.edges[name]
        end = 0 if hypot(e["points"][0][0]-x, e["points"][0][1]-y) < hypot(e["points"][-1][0]-x, e["points"][-1][1]-y) else 1
        pts = e["points"] if end == 0 else e["points"][::-1]
        pts = [(x, y), *[p for p in pts if hypot(p[0]-x, p[1]-y) > 4 and p != pts[0]]]
        e["points"] = pts if end == 0 else pts[::-1]
        e["length"] = sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(e["points"], e["points"][1:]))
        net.nodes[e["a" if end == 0 else "b"]] = (x, y)
        e.setdefault("fine", (end, 2.8, 60.))  # first row, and how far rows stand close together
        fixed.append((x, y, z))
        flare[name, end] = (8., 9.)
        for k in range(1, 60):
            s = k if end == 0 else e["length"]-k
            p, u = at(e["points"], s)
            around = [stock(p[0]+m*u[0]-o*u[1], p[1]+m*u[1]+o*u[0], z+1.5+.15*k) for o in (-8, -6, -4, -2, 0, 2, 4, 6, 8) for m in (-1, 0, 1)]
            around = [v for v in around if v is not None]  # what stands higher, a bridge or a roof, is not in the way
            if around:
                least.append((*p, max(around)+.07))
    return fixed, least, flare


def skirts(mesh, ground, stock):
    """Sloping sides where the road lies on original ground instead of ours."""
    out = defaultdict(lambda: [0., 0.])
    rim = [e for e in mesh.rim]
    for a, b in rim:
        d = hypot(b[0]-a[0], b[1]-a[1]) or 1
        for p in (a, b):
            out[p][0] += (b[1]-a[1])/d
            out[p][1] -= (b[0]-a[0])/d
    def foot(p):
        nx, ny = out[p]
        d = hypot(nx, ny) or 1
        width = 1.
        for _ in range(3):
            x, y = p[0]+nx/d*width, p[1]+ny/d*width
            seen = [v for v in (stock(x, y, p[2]+.5), ground.under(x, y)[0]) if v is not None]
            z = min(max(seen), p[2]) if seen else p[2]-1
            width = max(.4, 2.5*(p[2]-z)+.3)
        return q(x), q(y), q(z-.12)
    faces = []
    for a, b in rim:
        if all(ground.under(*p[:2])[0] is not None for p in (a, b)):
            continue
        fa, fb = foot(a), foot(b)
        if all(ground.under(*p[:2])[0] is not None for p in (fa, fb)):
            continue
        d = hypot(b[0]-a[0], b[1]-a[1])
        for tri, uv in (((a, fa, fb), ((0, 0), (.4, 0), (.4, d/11.4))), ((a, fb, b), ((0, 0), (.4, d/11.4), (0, d/11.4)))):
            size = (tri[1][0]-tri[0][0])*(tri[2][1]-tri[0][1])-(tri[1][1]-tri[0][1])*(tri[2][0]-tri[0][0])
            if size > 1/256:
                faces.append(dict(p=tri, uv=uv, look="pave", lift=(0, 0, 0)))
    return faces


def turned(changed, points, alike=lambda m, n: True, rounds=8):
    """Rounds of turned_once: a piece may wait for its neighbour to be turned first."""
    count, gone = 0, set()  # sides taken away never come back
    for _ in range(rounds):
        now = turned_once(changed, points, alike, gone)
        count += now
        if not now:
            break
    return count


def turned_once(changed, points, alike, gone, thin=.12, rise=.06):
    """Remove hair-thin ground pieces that stand like a wall. Works on {old triangle: [pieces]} in place; returns how many.

    Where the road's edge bends a little in height, a piece can join three corners that lie almost in one line. The ground behind
    it then runs straight past the bend, and a step stays between road and ground. The pair gets its shared side the other way.
    alike(m, n): whether two old triangles look the same, so that a piece of one may take land from the other.
    """
    flat = lambda a, b, c: (points[b][0]-points[a][0])*(points[c][1]-points[a][1])-(points[b][1]-points[a][1])*(points[c][0]-points[a][0])
    far = lambda a, b: hypot(points[b][0]-points[a][0], points[b][1]-points[a][1])
    side, wall = {}, []
    def note(n, row, least=rise):
        for i in range(3):
            side[row[i], row[i-2]] = n
        a, b, c = max((row[i:]+row[:i] for i in range(3)), key=lambda t: far(t[2], t[0]))  # c to a is the longest side, b the corner beside it
        size, long = abs(flat(a, b, c)), far(c, a)
        if long > .1 and size/long < thin:
            t = max(0., min(1., far(a, b)/long))
            if abs(points[a][2]+t*(points[c][2]-points[a][2])-points[b][2]) >= least:
                wall.append((n, a, b, c, size/long))
    for n, rows in changed.items():
        for row in rows:
            if not isinstance(row, int):
                note(n, tuple(row))
    count, asked = 0, set()
    while wall:
        n, a, b, c, width = wall.pop()
        row = next((r for r in changed[n] if not isinstance(r, int) and {*r} == {a, b, c}), None)
        joins = lambda r: not isinstance(r, int) and r is not row and any((r[i], r[i-2]) == (a, c) for i in range(3))
        m = n if any(map(joins, changed[n])) else side.get((a, c))
        if row is None or m is None or m != n and not alike(m, n):
            continue
        pair = next(filter(joins, changed[m]), None)
        if pair is None:
            continue
        d = next(v for v in pair if v not in (a, c))
        one, two, way = flat(a, b, d), flat(b, c, d), flat(a, c, d)
        if frozenset((b, d)) not in gone and one*way > 0 and two*way > 0 and min(abs(one)/max(far(a, b), far(b, d), far(d, a)), abs(two)/max(far(b, c), far(c, d), far(d, b))) > width:
            changed[n] = [(a, b, d) if r is row else r for r in changed[n]]  # in one ground triangle the next line works on this list
            changed[m] = [(b, c, d) if r is pair else r for r in changed[m]]
            count += 1
            gone.add(frozenset((a, c)))
            note(n, (a, b, d))
            note(m, (b, c, d))
        elif frozenset(pair) not in asked and abs(way)/max(far(a, c), far(c, d), far(d, a)) < thin:
            asked.add(frozenset(pair))
            note(m, tuple(pair), -1.)  # as thin itself: it has to be turned first
    return count


def stitched(changed, triangles, points, weights, border, near=.1, apart=.02):
    """Where two ground plans meet, one may have points on the border that the other's longer edge passes by. That is no
    matter while both are flat there, but it opens a crack once a road moves one end of the edge. The changed triangles take
    over the points on their edges. `border` holds the numbers of all points on the edge of a plan. Changes all lists in place
    and returns how many points were taken over."""
    cells, count = defaultdict(set), 0
    for i in border:
        cells[floor(points[i][0]/SIZE), floor(points[i][1]/SIZE)].add(i)
    def thin(a, b, c):  # a sliver along the edge: its own third corner is as near as any other point
        (ax, ay), (bx, by), (cx, cy) = (points[i][:2] for i in (a, b, c))
        return abs((bx-ax)*(cy-ay)-(by-ay)*(cx-ax)) < 3*near*hypot(bx-ax, by-ay)
    def between(a, b):
        """[(how far along, number)] of the border points on the edge from a to b that lie off its line in height."""
        (ax, ay, az), (bx, by, bz) = points[a][:3], points[b][:3]
        long, out = hypot(bx-ax, by-ay), {}
        if long < .5:
            return []
        for i in range(floor(min(ax, bx)/SIZE), floor(max(ax, bx)/SIZE)+1):
            for j in range(floor(min(ay, by)/SIZE), floor(max(ay, by)/SIZE)+1):
                for k in cells.get((i, j), ()):
                    x, y, z = points[k][:3]
                    t = ((x-ax)*(bx-ax)+(y-ay)*(by-ay))/long**2
                    if .2 < t*long < long-.2 and hypot(ax+t*(bx-ax)-x, ay+t*(by-ay)-y) < near:
                        out[round(x, 2), round(y, 2)] = t, k
        out = sorted(out.values())
        return out if any(abs(az+t*(bz-az)-points[k][2]) > apart for t, k in out) else []
    for n, rows in list(changed.items()):
        todo, done, split = [triangles[r] if isinstance(r, int) else r for r in rows], [], False
        while todo:
            t = todo.pop()
            for a, b, c in ((t[0], t[1], t[2]), (t[1], t[2], t[0]), (t[2], t[0], t[1])):
                found = [] if thin(a, b, c) else between(a, b)
                if found:
                    row = [a]
                    for u, k in found:
                        row.append(len(points))
                        points.append((*points[k][:3], "road"))
                        weights.append({w: weights[a].get(w, 0)*(1-u)+weights[b].get(w, 0)*u for w in {*weights[a], *weights[b]}})
                    todo += [(p, q_, c) for p, q_ in zip(row, [*row[1:], b])]
                    split, count = True, count+len(found)
                    break
            else:
                done.append(t)
        if split:
            changed[n] = done
    return count


def cut(plan, ground, mesh, pull):
    """The plan with the road taken out of it. Returns (new plan, {old triangle: [new triangles]}, refined road faces)."""
    points = [tuple(p[:3]) for p in plan["points"]]
    edge = Counter()
    # where two plans meet, the same place has a point in each; compare places there, so both move together
    name = (lambda i: tuple(round(v*128) for v in points[i])) if plan.get("joined") else (lambda i: i)
    for t in plan["triangles"]:
        for a, b in zip(t, (*t[1:], t[0])):
            edge[name(a), name(b)] += 1
    rim = {i for a, b in edge if (b, a) not in edge for i in (a, b)}  # shared with other ground: never moves
    if plan.get("joined"):
        rim = {i for i in range(len(points)) if name(i) in rim}
    moved = {}
    boxes = {(floor(p[0]/SIZE)+i, floor(p[1]/SIZE)+j) for f in mesh.faces for p in f["p"] for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)}
    near = sorted({n for c in boxes for n in ground.cells.get(c, ())})
    for i in sorted({i for n in near for i in plan["triangles"][n]}-rim):
        edge_z = pull.on_edge(*points[i][:2])
        d = pull(*points[i][:2]) if edge_z is None else edge_z-points[i][2]
        if abs(d) >= 1/128:
            moved[i] = d
            points[i] = (*points[i][:2], q(points[i][2]+d))
    old = [tuple(points[i] for i in plan["triangles"][n]) for n in near]
    kept, road = fit_terrain(old, [f["p"] for f in mesh.faces])
    lookup = {(*(round(v*128) for v in p),): i for i, p in enumerate(points)}
    weights = list(plan["weights"])
    new = dict(plan, points=[(*p, *old_p[3:]) for p, old_p in zip(points, plan["points"])], triangles=list(plan["triangles"]), cover=list(plan["cover"]), stacks=list(plan["stacks"]))
    changed = {}
    for n, before, pieces in zip(near, old, kept):
        if pieces == [before]:
            if any(i in moved for i in plan["triangles"][n]):
                changed[n] = [n]
            continue
        corners = plan["triangles"][n]
        own = {(*(round(v*128) for v in points[i]),): i for i in corners}
        rows = []
        for f in pieces:
            row = []
            for p in f:
                key = (*(round(v*128) for v in p),)
                if key in own:
                    row.append(own[key])
                    continue
                if key not in lookup:
                    lookup[key] = len(new["points"])
                    new["points"].append((*p, "road"))
                    weights.append({})
                i = lookup[key]
                if i >= len(points):
                    (ax, ay, _), (bx, by, _), (cx, cy, _) = before
                    d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
                    u, v = ((by-cy)*(p[0]-cx)+(cx-bx)*(p[1]-cy))/d, ((cy-ay)*(p[0]-cx)+(ax-cx)*(p[1]-cy))/d
                    for cover in plan["stacks"][n]:
                        w = sum(max(0, min(1, m))*plan["weights"][c].get(cover, 0) for m, c in zip((u, v, 1-u-v), corners))
                        weights[i] = {**weights[i], cover: min(1, max(w, weights[i].get(cover, 0)))}
                row.append(i)
            rows.append(tuple(row))
        changed[n] = rows
    turned(changed, new["points"], lambda m, n: plan["cover"][m] == plan["cover"][n] and plan["stacks"][m] == plan["stacks"][n])
    if plan.get("joined"):
        stitched(changed, plan["triangles"], new["points"], weights, rim)
    new["weights"] = weights
    faces = []
    for f, parts in zip(mesh.faces, road):
        if len(parts) == 1:
            faces.append(f)
            continue
        flat = tuple(p for p in f["p"])
        for part in parts:
            uv, lift = [], []
            for p in part:
                (ax, ay, _), (bx, by, _), (cx, cy, _) = flat
                d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
                u, v = ((by-cy)*(p[0]-cx)+(cx-bx)*(p[1]-cy))/d, ((cy-ay)*(p[0]-cx)+(ax-cx)*(p[1]-cy))/d
                w = u, v, 1-u-v
                uv.append(tuple(sum(m*t[c] for m, t in zip(w, f["uv"])) for c in (0, 1)))
                lift.append(sum(m*t for m, t in zip(w, f["lift"])))
            faces.append(dict(p=part, uv=tuple(uv), look=f["look"], lift=tuple(lift)))
    return new, changed, faces, moved


def kerb_faces(mesh):
    """Upright kerb sides, facing the road."""
    faces = []
    for a, b, la, lb, va, vb, outer in mesh.kerbs:
        ta, tb = (*a[:2], q(a[2]+la)), (*b[:2], q(b[2]+lb))
        side = (b[0]-a[0])*(outer[1]-a[1])-(b[1]-a[1])*(outer[0]-a[0])
        if side > 0:  # pavement on the left of a to b, so the road is on the right
            a, b, ta, tb, va, vb = b, a, tb, ta, vb, va
        for tri, uv in (((a, ta, tb), ((.87, va), (.85, va), (.85, vb))), ((a, tb, b), ((.87, va), (.85, vb), (.87, vb)))):
            if len(set(tri)) == 3:
                faces.append(dict(p=tri, uv=uv, look="pave", lift=(0, 0, 0), wall=True))
    return faces


def road_models(faces, stem, free, size=250):
    """Road models by map square and texture dictionary."""
    groups = defaultdict(list)
    for f in faces:
        x, y = (sum(p[c] for p in f["p"])/3 for c in (0, 1))
        groups[LOOKS[f["look"]][1], floor(x/size), floor(y/size)].append(f)
    built = []
    for number, ((book, i, j), rows) in enumerate(sorted(groups.items())):
        corners = [p for f in rows for p in f["p"]]
        origin = tuple(round((min(p[c] for p in corners)+max(p[c] for p in corners))/2) for c in (0, 1, 2))
        names = sorted({LOOKS[f["look"]][0] for f in rows})
        near, far = next(free), next(free)
        name, distant = f"{stem}{number:03}", f"lod{stem}{number:03}"
        def model(label, chosen):
            lookup, vertices, uv, tris, mats = {}, [], [], [], []
            for f in chosen:
                row = []
                shift = [round(f["uv"][0][c]) for c in (0, 1)]  # keeps texture numbers small
                for p, t, up in zip(f["p"], f["uv"], f["lift"]):
                    key = p, up, round(t[0]-shift[0], 5), round(t[1]-shift[1], 5)
                    if key not in lookup:
                        lookup[key] = len(vertices)
                        vertices.append((p[0]-origin[0], p[1]-origin[1], q(p[2]+up)-origin[2]))
                        uv.append((t[0]-shift[0], t[1]-shift[1]))
                    row.append(lookup[key])
                tris.append(tuple(row))
                mats.append(names.index(LOOKS[f["look"]][0]))
            day, night = LIGHT[book]
            return dff(vertices, tris, uv, tuple(names), label, face_materials=mats, colors=([day]*len(vertices), [night]*len(vertices)))
        lookup, solid, hard, surfaces = {}, [], [], []
        for f in rows:
            row = []
            for p, up in zip(f["p"], f["lift"]):
                key = p[0]-origin[0], p[1]-origin[1], q(p[2]+up)-origin[2]
                if key not in lookup:
                    lookup[key] = len(solid)
                    solid.append(key)
                row.append(lookup[key])
            hard.append(tuple(row))
            surfaces.append(LOOKS[f["look"]][2])
        far_rows = [f for f in rows if not f.get("wall")]
        built.append(dict(name=name, id=near, lod=distant, lod_id=far, origin=origin, key=(i, j), dictionary=book, faces=len(rows),
                          dff=model(name, rows), lod_dff=model(distant, far_rows or rows), col=collision(solid, hard, surfaces, name, near)))
    return built


def resources(root, built, bridges, tag, draw=(299, 1299)):
    entries, groups = [], defaultdict(list)
    for m in built:
        entries += [(m["name"]+".dff", m["dff"]), (m["lod"]+".dff", m["lod_dff"])]
        groups[m["key"][0]//3, m["key"][1]//3].append(m)
    for n, (_, items) in enumerate(sorted(groups.items())):
        entries.append((f"{tag}{n:02}.col", b"".join(m["col"] for m in items)))
    rows = [f"{m[i]}, {m[n]}, {m['dictionary']}, {far}, 0" for i, n, far in (("id", "name", draw[0]), ("lod_id", "lod", draw[1])) for m in built]
    spots, distant = [], []
    for m in built:
        spots.append((m["id"], m["name"], m["origin"], 0.))
        distant.append((m["lod_id"], m["lod"], m["origin"], 0.))
    db = index(root)
    for b in bridges:
        ident, = db.execute("select model_id from ide where name=?", (b["model"],)).fetchone()
        far, turned = db.execute("select model_id,qz from placement where id=(select lod_target from placement where model_id=? and lod_target is not null limit 1)", (ident,)).fetchone()
        name, = db.execute("select name from ide where model_id=?", (far,)).fetchone()
        near_turn, = db.execute("select qz from placement where model_id=? limit 1", (ident,)).fetchone()
        half = pi if abs(abs(turned)-abs(near_turn)) > .5 else 0.  # some distant copies are stored the other way round
        spots.append((ident, b["model"], b["at"], b["turn"]))
        distant.append((far, name, b["at"], b["turn"]+half))
    def line(ident, title, place, turn, lod):
        turn = (turn+pi) % (2*pi)-pi
        return f"{ident}, {title}, 0, {place[0]:.6f}, {place[1]:.6f}, {place[2]:.6f}, 0, 0, {-sin(turn/2):.9f}, {cos(turn/2):.9f}, {lod}"
    count = len(spots)
    lines = [line(*s, count+n) for n, s in enumerate(spots)]+[line(*s, -1) for s in distant]
    text = lambda head, body: "\r\n".join([head, *body, "end", ""]).encode("ascii")
    return {"r.img": img(entries), "r.ide": text("objs", rows), "r.ipl": text("inst", lines)}


def uncover(plan, new, changed, x, y):
    """Where two ground plans already lay over each other on the seabed and a road raises both, take away the lower, hidden sheet."""
    found = []
    for n, t in enumerate(plan["triangles"]):
        for p in changed.get(n, [n]):
            a, b, c = (new["points"][i] for i in (p if isinstance(p, tuple) else t))
            d = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(d) < 1e-9:
                continue
            u, v = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/d, ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/d
            if min(u, v, 1-u-v) >= 0:
                found.append((u*a[2]+v*b[2]+(1-u-v)*c[2], n))
    if len({n for _, n in found}) != 2:
        raise SystemExit(f"Not two sheets at {x}, {y}: {found}")
    changed[min(found)[1]] = []


def build(root, name):
    """Everything in memory: the cut plan, the changed triangles and the road's faces."""
    area, types, net, _ = road_plan(root, name)
    use(area.get("looks"))
    LIGHT.update({book: tuple((*c, 255) for c in pair) for book, pair in area.get("light", {}).items()})
    area = dict(area, worn=worn_by(root, name, area))  # kept with the roads, so that the same ground is found again
    parts = ground_parts(root, area)
    plan = joined(parts)
    ground = Ground(plan)
    boxes = [(x-66, y-66, x+66, y+66) if area.get("leads_round") else (x-14, y-24, x+66, y+24) for x, y, _ in area.get("leads", {}).values()]  # leads_round: ends in any direction
    stock = Stock(root, boxes)
    fixed, least, flare = leads(area, net, stock) if boxes else ([], [], {})
    fixed += [(*e, b["deck"]) for b in net.bridges for e in b["ends"]]
    if area.get("meets"):  # a street begins at the height of the bridge or highway it leads on from
        ends = raised_ends(root, area)
        for x, y, half in raised_widths(root, area):
            for n, rows in net.arms().items():
                if len(rows) == 1 and hypot(x-net.nodes[n][0], y-net.nodes[n][1]) < 1.5:
                    flare.setdefault(rows[0], (half, min(16., .4*net.edges[rows[0][0]]["length"]), "on"))
        fixed += [p for n, rows in net.arms().items() if len(rows) == 1 for p in ends if hypot(p[0]-net.nodes[n][0], p[1]-net.nodes[n][1]) < 1.5]
    least = least+[tuple(p) for p in area.get("least", ())]  # places set by hand, such as a level crossing over original rails
    if "dry" in area:  # streets over low or flooded ground stay this high; the ground beside them is raised to a bank
        least = least+[(*p, area["dry"]) for e in net.edges.values() for p in spaced(e["points"], 3.)]
    def level(x, y):
        z = ground.under(x, y)[0]
        return z if z is not None else stock(x, y)
    mesh = meshed(net, types, level, fixed, least, flare, change=area.get("transitions", False))
    if getattr(mesh, "unsettled", None):
        raise SystemExit("Roads still lie on each other here. Put one line of each place under \"leave\" in the area's settings, or move its points:\n"+"\n".join(f"  near {x:.0f}, {y:.0f}: {' '.join(names)}" for (x, y), names in mesh.unsettled.items()))
    pull = Pull(mesh.rim, ground)
    new, changed, faces, moved = cut(plan, ground, mesh, pull)
    for spot in area.get("hidden", ()):
        uncover(plan, new, changed, *spot)
    faces = faces+kerb_faces(mesh)+skirts(mesh, ground, stock)
    return dict(area=area, net=net, mesh=mesh, plan=plan, new=new, changed=changed, faces=faces, moved=moved, ground=ground, stock=stock, parts=parts)


BURIED = 4.  # how far below its place the one face of a covered tile lies


def rebuilt(root, area, result, parent):
    """The touched ground tiles with their old numbers, names and places."""
    where = tiles_in.installed_tiles(parent)
    models = {}
    for part in result["parts"]:
        models.update(rebuilt_part(root, part, result, where))
    return models


def rebuilt_part(root, part, result, where):
    plan, own, models = result["plan"], part["plan"], {}
    recipe = recipe_of(root, part)
    light, stem = Lighting(root, own, recipe), part["stem"]
    new = result["new"] if plan is own else {**{k: v for k, v in own.items() if k == "order"}, **result["new"]}
    groups = defaultdict(list)
    if "home" in own:  # ground that an earlier region has changed keeps the tiles it had
        for n, number in enumerate(own["home"]):
            groups[number].append(n)
    else:
        groups.update(enumerate(tiles(own, recipe["tile"]).values()))
    for number, faces in sorted(groups.items()):
        faces = [n+part["start"] for n in faces]
        if not any(n in result["changed"] for n in faces):
            continue
        rows = []
        for n in faces:
            pieces = result["changed"].get(n, [n])
            for p in pieces:
                if isinstance(p, tuple):
                    new["triangles"].append(p)
                    new["cover"].append(plan["cover"][n])
                    new["stacks"].append(plan["stacks"][n])
                    rows.append(len(new["triangles"])-1)
                else:
                    rows.append(p)
        if not rows:  # plots cover the whole tile, but a model needs a face: one of its own, out of sight below them
            n, first = faces[0], len(new["points"])
            for i in plan["triangles"][n]:
                x, y, z = plan["points"][i][:3]
                new["points"].append((x, y, z-BURIED))
                new["weights"].append(plan["weights"][i])
            new["triangles"].append((first, first+1, first+2))
            new["cover"].append(plan["cover"][n])
            new["stacks"].append(plan["stacks"][n])
            rows.append(len(new["triangles"])-1)
        title = f"{stem}{number:03}"
        old = where[title]
        origin = tuple(round(v) for v in old["origin"])
        models[title] = tile_model(new, rows, origin, recipe, light, title, old["lod"], old["id"], old["lod_id"])
    return models


def free_numbers(root, low, high):
    db = index(root)
    used = {r[0] for t in ("ide", "placement") for r in db.execute(f"select distinct model_id from {t} where model_id between ? and ?", (low, high))}
    for path in (game_folder(root)/"data").glob("pe*/*.ide"):
        used |= {r[2] for r in fmt.ide(path.read_bytes(), lambda *a: None)}
    return (i for i in range(low, high+1) if i not in used)


def summary(result):
    net, mesh = result["net"], result["mesh"]
    km = Counter()
    for e in net.edges.values():
        km[e["type"]] += round(e["length"])
    lift = sorted(abs(v) for v in result["moved"].values())
    return dict(lines=len(net.edges), junctions=sum(len(j["arms"]) > 1 for j in mesh.joints.values()), length=dict(km), bridges=len(net.bridges), steep=mesh.steep,
                overlaps=len(mesh.twice), unfilled=len(mesh.failed), road_faces=len(result["faces"]), ground_triangles_changed=len(result["changed"]), of=len(result["plan"]["triangles"]),
                ground_points_moved=len(lift), most_moved=round(max(lift, default=0), 2), typical_move=round(lift[len(lift)//2], 2) if lift else 0)


def mended(root, area, copies, free):
    """The plates over holes of the original ground (pe_mend_ground.py), as models. Its copies with another texture join the trimmed ones."""
    from pe_mend_ground import renamed
    path = root/"analysis/regions"/area["streets"]/"mend.pickle"
    if not path.exists():
        return []
    mend, place = pickle.loads(path.read_bytes()), lambda m: (m["list"], m["line"])
    there = {place(m): m for m in copies}
    for m in mend["copies"]:
        if place(m) in there:  # trimmed as well: the same texture goes into the trimmed copy
            for old, new in m["swapped"].items():
                renamed(there[place(m)]["mesh"], old, new)
        else:
            copies.append(m)
    use(mend["looks"])
    for book, pair in mend["light"].items():
        LIGHT.setdefault(book, tuple((*c, 255) for c in pair))
    for look in mend["looks"].values():
        LIGHT.setdefault(look["book"], ((130, 130, 130, 255), (25, 25, 28, 255)))
    return road_models(mend["faces"], area["stem"]+"m", free, 500)


def network(root, name, payloads):
    """The area's raised roads (pe_highway.py) and its trimmed copies of originals (pe_original_trim.py).

    payloads: files of the installed release. Returns (road models, new files, original placement lists the new files take the place
    of, {file of an earlier release: new bytes} where that one holds the list already).
    """
    import pe_original_trim as trim
    area = settings(root, "highways")[name]
    folder = root/"analysis/regions"/name
    use(area["looks"])
    LIGHT.update({book: tuple((*c, 255) for c in pair) for book, pair in area["light"].items()})
    own = [LIGHT[look["book"]] for look in settings(root, "road_areas")[area["streets"]].get("looks", {}).values() if look["book"] in LIGHT]
    for look in area["looks"].values():  # a book without light of its own is as bright as the region's streets
        if look["book"] not in LIGHT:
            LIGHT[look["book"]] = tuple(tuple(round(sum(v[k][i] for v in own)/len(own)) for i in range(4)) for k in (0, 1))
    free = free_numbers(root, *area["model_ids"])
    built = road_models(pickle.loads((folder/"highway.pickle").read_bytes())["faces"], area["stem"], free)
    copies = pickle.loads((folder/"trim.pickle").read_bytes())
    built += mended(root, area, copies, free)
    draped = root/"analysis/regions"/area["streets"]/"draped.pickle"  # tracks laid onto original land (pe_draped_tracks.py)
    if draped.exists() and (laid := pickle.loads(draped.read_bytes())["faces"]):
        built += road_models(laid, area["stem"]+"d", free, 500)
    for m in copies:
        trim.finish(m, next(free))
    files = {"h"+k: v for k, v in resources(root, built, [], "rd"+area["stem"]).items()}
    if not copies:
        return built, files, [], {}
    entries = [(m["title"]+".dff", bytes(m["mesh"])) for m in copies]+[("vtsolid.col" if name == "vice-highways" else area["stem"]+"ts.col", b"".join(bytes(m["solid"]) for m in copies))]
    rows = []
    for m in copies:
        parts = [v.strip() for v in m["raw"].split(",")]
        rows.append(", ".join([str(m["id"]), m["title"], *parts[2:]]))
    before = trim.replaced(root, payloads, sorted({m["list"] for m in copies}))
    lists = trim.lists(root, copies, before)
    further = {before[p][0]: lists.pop(p) for p in list(lists) if p in before}
    files.update({"t.img": img(entries), "t.ide": "\r\n".join(["objs", *rows, "end", ""]).encode("ascii")})
    files.update({f"t{k}.ipl": v for k, (_, v) in enumerate(sorted(lists.items()))})
    return built, files, [p.split("/", 1)[1] for p in sorted(lists)], further


def stage(root, name, result):
    area = result["area"]
    loaded = tiles_in.parent_of(root)
    models = rebuilt(root, area, result, loaded[1])
    built = road_models(result["faces"], area["stem"], free_numbers(root, *area["model_ids"]))
    extra = resources(root, built, result["net"].bridges, "rd"+area["stem"])
    unlisted, further = [], {}
    if "network" in area:
        highways, more, unlisted, further = network(root, area["network"], loaded[1].payloads)
        built, extra = built+highways, {**extra, **more}
    areas = [name]+([area["network"]] if "network" in area else [])
    plants, placed, counts = wetland.cleared(loaded[1], wetland.zones_of(areas), lambda x, y: result["ground"].under(x, y)[0])
    print("wetland beside the roads:", ", ".join(f"{v} {k}" for k, v in counts.items()) or "nothing too close")
    models.update(plants)
    record = dict(title=area["title"], roads=len(built), model_ids=[built[0]["id"], built[-1]["lod_id"]], **{k: v for k, v in summary(result).items() if k in ("length", "bridges", "junctions")})
    package = tiles_in.stage(root, name, models, extra, record, loaded, unlisted, {**(placed or {}), **further})
    return package, models, built


def main(root, name, staging):
    result = build(root, name)
    print(json.dumps(summary(result)))
    if result["mesh"].left_out:
        print("left out, because they lay on another road:", *result["mesh"].left_out)
    folder = root/"analysis/regions"/name
    folder.mkdir(parents=True, exist_ok=True)
    kept = {k: result[k] for k in ("area", "new", "changed", "faces", "moved")}
    kept["rim"], kept["bridges"] = result["mesh"].rim, result["net"].bridges
    kept["edges"], kept["nodes"] = result["net"].edges, result["net"].nodes
    (folder/"roads.pickle").write_bytes(pickle.dumps(kept, 4))  # first: the release asks it where the roads lie
    if staging:
        package, models, built = stage(root, name, result)
        print("tiles replaced", len(models), "road models", len(built), package.name[:12])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("area")
    parser.add_argument("--stage", action="store_true")
    args = parser.parse_args()
    main(Path(__file__).resolve().parents[1], args.area, args.stage)
