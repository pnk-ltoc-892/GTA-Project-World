"""Add traffic and pedestrian points for our own streets to the working copy's paths.img, or take them out again.

pe_paths.py [dry-run [region] | install | restore]
dry-run with a region tries its traffic before it stands in the game; without, only installed regions count.
The road areas are listed in config/paths.json. The archive is always built from the original in game/, which is only
read, so restore gives back exactly the original bytes. The game must be closed.

What the format needs (measured over all 288,609 original points):
- In each tile vehicle points come first, then walking points. New vehicle points therefore move the numbers of the old
  walking points in the same tile, and every link to them is renumbered. Old vehicle points keep their numbers.
- A lane record belongs to the lower-numbered end of its link, lies half way and points towards that end.
- In a lane record the high three bits are the lanes that leave its owner, the low three those that come to it. One-way roads
  have zero on one side (read from the Los Santos coast highway).
- A link's length is a whole number, rounded down, and at most 255.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
from io import BytesIO
from math import atan2, cos, floor, hypot, pi
from pathlib import Path
from struct import pack, pack_into, unpack_from
import json
import os
import pickle
import re
import subprocess

import pe_highway_paths as highway
from pe_road_net import SIDE, at, length
from pe_world_formats import SECTOR, fla4, img_directory
from pe_settings import settings, traffic_areas  # noqa: E402
from pe_original import original_file
from pe_where import game as game_folder  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "S&S/Cdimages/default/paths.img"
HEAD = b"\xff\xff\xff\xffFLA4"
FILL, TAIL = b"\xff\xff\0\0"*192, bytes(384)
FLAGS = 0xF1000  # as on 107,000 original street points: not a highway, normal traffic, full chance
STEP, WALK_STEP, SMALL = 16., 12., 10
CELL = 750


@dataclass
class Tile:
    """One tile. nodes: raw 44 bytes each; links[n]: [tile, node, lane reference, length, crossing] for node n."""
    vehicles: int = 0
    nodes: list = field(default_factory=list)
    lanes: list = field(default_factory=list)
    links: list = field(default_factory=list)


def decode(data):
    if data[:8] != HEAD:
        raise ValueError("Not a path tile")
    total, vehicles, _, lanes, count = unpack_from("<5I", data, 8)
    p = 28+44*total
    refs, tile = p+24*lanes, Tile(vehicles)
    tile.nodes = [bytes(data[28+44*n:72+44*n]) for n in range(total)]
    tile.lanes = [bytes(data[p+24*n:p+24*n+24]) for n in range(lanes)]
    lane, far, cross = refs+4*count+768, refs+8*count+768, refs+9*count+768
    first = 0
    for raw in tile.nodes:
        n = raw[24] & 15
        if n and unpack_from("<H", raw, 16)[0] != first:
            raise ValueError("The links of a path tile are not in order")
        tile.links.append([[*unpack_from("<2H", data, refs+4*k), unpack_from("<I", data, lane+4*k)[0], data[far+k], data[cross+k]]
                           for k in range(first, first+n)])
        first += n
    if first != count:
        raise ValueError("A path tile has links that belong to no point")
    return tile


def encode(tile):
    links, nodes, first = [k for row in tile.links for k in row], [], 0
    for raw, row in zip(tile.nodes, tile.links, strict=True):
        if len(row) > 15:
            raise ValueError("A path point can have at most 15 links")
        raw = bytearray(raw)
        pack_into("<H", raw, 16, first)
        raw[24] = raw[24] & 240 | len(row)
        nodes.append(bytes(raw))
        first += len(row)
    if max(first, len(nodes)) > 65535:
        raise ValueError("A path tile is full")
    out = [HEAD, pack("<5I", len(nodes), tile.vehicles, len(nodes)-tile.vehicles, len(tile.lanes), len(links)), *nodes, *tile.lanes]
    if links:
        out += [b"".join(pack("<2H", *k[:2]) for k in links), FILL, b"".join(pack("<I", k[2]) for k in links),
                bytes(k[3] for k in links), bytes(k[4] for k in links), TAIL]
    out = b"".join((*out, b"EOF\0"))
    return out+bytes(-len(out) % SECTOR)


def cell(x, y):
    """The tile a place belongs to."""
    a, b = floor((x+24000)/CELL), floor((y+24000)/CELL)
    if not (0 <= a < 64 and 0 <= b < 64):
        raise ValueError(f"{x}, {y} is outside the path map")
    return b*64+a


def place(raw):
    return tuple(v/8 for v in unpack_from("<3i", raw, 28))


def node(tile, number, xyz, vehicle, width, flags=FLAGS):
    x, y, z = (round(v*8) for v in xyz)
    return pack("<2I4H3H2BI4i", 0, 0, x & 65535, y & 65535, z & 65535, 0x7FFE, 0, tile, number, width, int(vehicle), flags, x, y, z, width)


def stuck(points, links, waiting):
    """The islands of driving points no original road leads to. Allowed only while an end of theirs waits for a region that
    isn't built, and if cars can go from every place of the island to every other. Anything else is an error."""
    lost = set(trapped(points, links))
    ahead, back, both = defaultdict(set), defaultdict(set), defaultdict(set)
    for a, b, there, home in links:
        for x, y, way in ((a, b, there), (b, a, home)):
            both[x].add(y)
            if way:
                ahead[x].add(y)
                back[y].add(x)
    def reach(start, ways):
        seen, todo = {start}, [start]
        while todo:
            for k in ways[todo.pop()]:
                if k not in seen:
                    seen.add(k)
                    todo.append(k)
        return seen
    islands, left = [], set(lost)
    while left:
        start = min(left, key=str)
        island = reach(start, both)
        left -= island
        if any(k not in points for k in island) or not island & waiting or reach(start, ahead) != island or reach(start, back) != island:
            bad = sorted(map(str, lost & island))
            raise ValueError(f"Cars can't come from or get back to the old roads at {len(bad)} points: {bad[:4]}")
        islands.append(sorted(island, key=str))
    return islands


def add(tiles, points, links):
    """Add points {key: (x, y, z, vehicle, width)} and links (a, b, lanes from a to b, lanes from b to a) to {tile number: Tile}.

    An end of a link is a key of `points` or the (tile, number) an original point has now. Changes `tiles` in place and
    returns {key or old address: new address} for the new points and every old point that was renumbered.
    """
    fresh = defaultdict(lambda: ([], []))
    for key, (x, y, z, vehicle, width) in points.items():
        fresh[cell(x, y)][not vehicle].append(key)
    where, shift = {}, {}
    for t, (cars, walkers) in fresh.items():
        tile = tiles[t]
        old, base = tile.vehicles, len(tile.nodes)
        if cars and base > old:
            shift[t] = old, len(cars)
            where.update({(t, n): (t, n+len(cars)) for n in range(old, base)})
        where.update({k: (t, old+n) for n, k in enumerate(cars)})
        where.update({k: (t, base+len(cars)+n) for n, k in enumerate(walkers)})
        make = lambda keys: [node(*where[k], points[k][:3], points[k][3], points[k][4]) for k in keys]
        moved = []
        for raw in tile.nodes[old:]:
            raw = bytearray(raw)
            pack_into("<H", raw, 20, unpack_from("<H", raw, 20)[0]+len(cars))
            moved.append(bytes(raw))
        tile.nodes = [*tile.nodes[:old], *make(cars), *moved, *make(walkers)]
        tile.links = [*tile.links[:old], *([] for _ in cars), *tile.links[old:], *([] for _ in walkers)]
        tile.vehicles = old+len(cars)
    if shift:
        for tile in tiles.values():
            for row in tile.links:
                for k in row:
                    start, by = shift.get(k[0], (65536, 0))
                    if k[1] >= start:
                        k[1] += by
    for a, b, there, back in links:
        a, b = (where.get(k, k) for k in (a, b))
        if a > b:
            a, b, there, back = b, a, back, there
        (ta, na), (tb, nb) = a, b
        car = na < tiles[ta].vehicles
        if a == b or car != (nb < tiles[tb].vehicles) or any(k[:2] == [tb, nb] for k in tiles[ta].links[na]):
            raise ValueError(f"The link {a} to {b} is doubled or joins a driving and a walking point")
        p, q = place(tiles[ta].nodes[na]), place(tiles[tb].nodes[nb])
        far, flat = sum((u-v)**2 for u, v in zip(p, q))**.5, hypot(p[0]-q[0], p[1]-q[1])
        if far >= 256 or flat < 1:
            raise ValueError(f"The link {a} to {b} is {far:.1f} long")
        reference = 0
        if car:
            reference = ta << 16 | len(tiles[ta].lanes)
            if not 0 < there+back or max(there, back) > 7:
                raise ValueError(f"The link {a} to {b} has {there} and {back} lanes")
            x, y = (round((u+v)*4) for u, v in zip(p[:2], q[:2]))
            tiles[ta].lanes.append(pack("<2h2H2b2B2H2i", (x+32768) % 65536-32768, (y+32768) % 65536-32768, ta, na,
                                        *(int(100*(u-v)/flat) for u, v in zip(p[:2], q[:2])), 0, back | there << 3, 0, 0, x, y))
        for (s, n), (d, m) in ((a, b), (b, a)):
            tiles[s].links[n].append([d, m, reference, int(far), 0])
    return where


# ---- streets ----
ENDS = 45.  # an original driving point this close to a road's end takes its traffic on
SQUARE = 5.  # squares in which a surface looks for its faces


class Surface:
    """Height of the built streets, pavement kerbs included."""
    def __init__(self, faces):
        self.cells = defaultdict(list)
        for f in faces:
            tri = [(*p[:2], p[2]+up) for p, up in zip(f["p"], f["lift"])]
            xs, ys = zip(*(p[:2] for p in tri))
            for i in range(floor((min(xs)-.02)/SQUARE), floor((max(xs)+.02)/SQUARE)+1):
                for j in range(floor((min(ys)-.02)/SQUARE), floor((max(ys)+.02)/SQUARE)+1):
                    self.cells[i, j].append((tri, f["look"]))

    def __call__(self, x, y):
        """(height, look) of the highest street face at a place, or None beside the streets."""
        found = self.found(x, y)
        return max(found) if found else None

    def found(self, x, y):
        """(height, look) of every street face at a place."""
        found = []
        for ((ax, ay, az), (bx, by, bz), (cx, cy, cz)), look in self.cells.get((floor(x/SQUARE), floor(y/SQUARE)), ()):
            d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if d:
                u, v = ((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d, ((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d
                if min(u, v, 1-u-v) > -.001:
                    found.append((u*az+v*bz+(1-u-v)*cz, look))
        return found


def bridge_ends(roads):
    """Pairs of road ends that a bridge joins."""
    loose = Counter(n for e in roads["edges"].values() for n in (e["a"], e["b"]))
    loose, pairs = [n for n, c in loose.items() if c == 1], []
    gap = lambda a, b: hypot(roads["nodes"][a][0]-roads["nodes"][b][0], roads["nodes"][a][1]-roads["nodes"][b][1])
    for bridge in roads["area"].get("bridges", ()):
        near = lambda a, b: hypot((roads["nodes"][a][0]+roads["nodes"][b][0])/2-bridge["at"][0], (roads["nodes"][a][1]+roads["nodes"][b][1])/2-bridge["at"][1])
        found = [(near(a, b), a, b) for a in loose for b in loose if a < b and 60 < gap(a, b) < 95 and near(a, b) < 20]
        pairs.append(min(found)[1:])
    return pairs


def on_road(points, faces, most=.6):
    """Every point of a raised road must lie on its surface."""
    surface, off = Surface(faces), []
    for key, (x, y, z, *_) in points.items():
        heights = [round(h-z, 2) for h, _ in surface.found(x, y)]
        heights = heights or [round(h-z, 2) for a in (-.02, 0, .02) for b in (-.02, 0, .02) for h, _ in surface.found(x+a, y+b)]  # corners are rounded to 1/128: a line's end can lie just past its last face
        if not any(abs(h) < most for h in heights):
            off.append((key[2:], round(x, 1), round(y, 1), round(z, 1), heights))
    if off:
        raise ValueError(f"{len(off)} path points are not on the road: {off[:8]}")


def network(roads, rules, old, more=({}, []), whole=True):
    """(points, links, open places) for all roads of an area: traffic along the middle, walks on every pavement, corners and crossings.

    old: {address: (x, y, z, vehicle)} of the original points near the area. Lanes: one each way, or two on a one-way carriageway.
    """
    surface, points, links, seen = Surface(roads["faces"]), {}, [], set()
    edges = {n: e for n, e in sorted(roads["edges"].items()) if e["type"] != "track" and n not in rules["leave"]}

    def put(key, x, y, z=None, vehicle=True):
        if key not in points:
            hit = surface(x, y)
            if vehicle and z is None and (not hit or hit[1] == "pave"):  # the very end of a street, shared with the pavement's edge or rounded away
                hit = max((h for a in (-.02, 0, .02) for b in (-.02, 0, .02) for h in surface.found(x+a, y+b) if h[1] != "pave"), default=hit)
            if z is None and (not hit or vehicle and hit[1] == "pave"):
                raise ValueError(f"The path point {key} at {x:.1f}, {y:.1f} is not on the road")
            points[key] = x, y, hit[0] if z is None else z, vehicle, 0 if vehicle else 16
        return key

    def link(a, b, there=1, back=1):
        if a != b and (a, b) not in seen:
            seen.update(((a, b), (b, a)))
            links.append((a, b, there, back))

    def drive(name, line, a, b, ends=(None, None)):
        """Traffic from junction a to b along a line; `ends` gives the heights where there is no road face, on bridges."""
        whole, way = length(line), rules["one_way"].get(name)
        count = max(1, round(whole/STEP))
        height = lambda k: None if ends[0] is None else ends[0]+(ends[1]-ends[0])*k/count
        keys = [put(("car", a), *line[0], height(0)), *(put(("car", name, k), *at(line, whole*k/count)[0], height(k)) for k in range(1, count)), put(("car", b), *line[-1], height(count))]
        lanes = (1, 1) if not way else (2, 0) if (line[-1][0] > line[0][0]) == (way == "east") else (0, 2)
        for p, q in zip(keys, keys[1:]):
            link(p, q, *lanes)
    arms = defaultdict(list)
    for name, e in edges.items():
        line, trim = [tuple(map(float, p[:2])) for p in e["points"]], (float(e["s"][0]), float(e["s"][-1]))
        drive(name, line, e["a"], e["b"])
        count, walks = max(1, round((trim[1]-trim[0])/WALK_STEP)), {}
        for side in (1, -1):  # 1 is the left side seen from a to b
            keys = []
            for k in range(count+1):
                (x, y), (dx, dy) = at(line, trim[0]+(trim[1]-trim[0])*k/count)
                x, y = x-dy*side*(5+SIDE/2), y+dx*side*(5+SIDE/2)
                hit = surface(x, y)
                if hit and hit[1] == "pave":
                    keys.append(put(("walk", name, side, k), x, y, None, False))
                elif keys:
                    break
            if len(keys) == count+1:  # a pavement along the whole road
                walks[side] = keys
                for p, q in zip(keys, keys[1:]):
                    link(p, q)
            else:
                for key in keys:
                    points.pop(key)
        for end, node_, flip in ((0, e["a"], 1), (-1, e["b"], -1)):
            (_, _), (dx, dy) = at(line, trim[end])
            arms[node_].append((atan2(dy*flip, dx*flip), {side*flip: keys[end] for side, keys in walks.items()}))
    for n, rows in arms.items():
        rows.sort(key=lambda r: r[0])
        for (_, here), (_, after) in zip(rows, rows[1:]+rows[:1]):
            if len(here) == 2:
                link(here[1], here[-1])  # the crossing at the mouth of this road
            if len(rows) > 1 and 1 in here and -1 in after:  # round the corner to the next road, counted leftwards
                link(here[1], after[-1])
    for a, b in bridge_ends(roads):
        ends = [("car", n) in points for n in (a, b)]
        if all(ends):
            names = [n for n, e in edges.items() if a in (e["a"], e["b"])]
            drive(names[0], [points["car", a][:2], points["car", b][:2]], a, b, (points["car", a][2], points["car", b][2]))
    for name, spot in rules["joins"].items():
        e, lead = edges[name], roads["area"]["leads"][name]
        end = min((e["a"], e["b"]), key=lambda n: hypot(roads["nodes"][n][0]-lead[0], roads["nodes"][n][1]-lead[1]))
        target = min((hypot(x-spot[0], y-spot[1]), t) for t, (x, y, _, car) in old.items() if car)
        if target[0] > 3:
            raise ValueError(f"No original point at {spot}")
        way = rules["one_way"].get(name)
        link(("car", end), target[1], *((1, 1) if not way else (0, 2) if way == "east" else (2, 0)))
        if way:
            continue
        # Walkers follow the edge of the lead, from the first pavements to the promenade.
        other = e["b"] if end == e["a"] else e["a"]
        a, b = points["car", end][:2], points["car", other][:2]
        d = hypot(b[0]-a[0], b[1]-a[1])
        dx, dy = (b[0]-a[0])/d, (b[1]-a[1])/d
        for side in (1, -1):
            first = [put(("walk", name, side, k), a[0]+dx*s-dy*side*3.8, a[1]+dy*s+dx*side*3.8, None, False) for k, s in enumerate((3., d/2-3, d-17))]
            for p, q in zip(first, first[1:]):
                link(p, q)
            near = min((k for _, ends_ in arms[other] for k in ends_.values()), key=lambda k: hypot(points[k][0]-points[first[-1]][0], points[k][1]-points[first[-1]][1]))
            link(first[-1], near)
            far, address = min((hypot(x-points[first[0]][0], y-points[first[0]][1]), t) for t, (x, y, z, car) in old.items() if not car and abs(z-points[first[0]][2]) < 2)
            if far < 30:
                link(first[0], address)
    if rules.get("ends"):  # a road of a planned region that ends on an original road: traffic goes on there
        for n, rows in arms.items():
            if len(rows) != 1 or ("car", n) not in points:
                continue
            x, y, z = points["car", n][:3]
            ahead = rows[0][0]+pi
            near = [(d, t) for t, (a, b, c, car) in old.items() if car and abs(c-z) < 4 and (d := hypot(a-x, b-y)) < ENDS and (d < 8 or cos(atan2(b-y, a-x)-ahead) > .3)]
            if near:
                link(("car", n), min(near)[1])
    points.update(more[0])
    links += more[1]
    small = {k for g in groups(points, links) if len(g) < SMALL for k in g}  # stubs between two carriageways
    points, links = {k: v for k, v in points.items() if k not in small}, [k for k in links if k[0] not in small and k[1] not in small]
    if whole and (lost := trapped(points, links)):  # several regions are checked together, once they are joined
        raise ValueError(f"Cars can't come from or get back to the old roads at {len(lost)} points: {sorted(map(str, lost))[:4]}")
    return points, links


def border(points, links, planned, reach=8., level=1.5):
    """Where a street of one region ends at a road of another: (links between the two, ends that wait for a planned region).

    points: with keys (region, "car", ...). planned: [(x, y)], the ends of the roads of regions that aren't installed yet.
    """
    joined, more, waiting = defaultdict(int), {}, set()
    for a, b, *_ in links:
        joined[a] += 1
        joined[b] += 1
    ends = [k for k, v in points.items() if v[3] and joined[k] == 1 and len(k) == 3 and k[1] == "car"]
    near = defaultdict(list)
    for k, v in points.items():
        if v[3]:
            near[int(v[0]//reach), int(v[1]//reach)].append(k)
    for k in ends:
        x, y, z = points[k][:3]
        cell_ = int(x//reach), int(y//reach)
        others = [(hypot(points[q][0]-x, points[q][1]-y), str(q), q) for i in (-1, 0, 1) for j in (-1, 0, 1) for q in near[cell_[0]+i, cell_[1]+j]
                  if q[0] != k[0] and abs(points[q][2]-z) < level]
        if others and min(others)[0] < reach:
            q = min(others)[2]
            more.setdefault(frozenset((k, q)), (k, q, 1, 1))
        elif any(hypot(px-x, py-y) < reach for px, py in planned):
            waiting.add(k)
    return list(more.values()), waiting


HOOK, SAME = 40., 6.  # a joining road's end looks this far for the road it lies on; closer than this to a point it takes that point alone


class Everywhere:
    """All driving points and links there are, the game's own and ours: to hook an end onto whatever road it meets."""
    def __init__(self, tiles, points, links, gone=frozenset()):
        self.at = {(t, n): place(raw) for t, tile in tiles.items() for n, raw in enumerate(tile.nodes[:tile.vehicles]) if (t, n) not in gone}
        self.at.update({k: v[:3] for k, v in points.items() if v[3]})
        self.flow, self.cells, self.near_ = defaultdict(lambda: [0, 0]), defaultdict(set), defaultdict(list)  # flow: lanes that arrive, lanes that leave
        for t, tile in tiles.items():
            for n, row in enumerate(tile.links[:tile.vehicles]):
                for d, m, reference, *_ in row:
                    a, b = (t, n), (d, m)
                    if a in self.at and b in self.at and a < b:
                        lane = tiles[reference >> 16].lanes[reference & 65535]
                        first = unpack_from("<2H", lane, 4)
                        self.add(*((a, b) if first == a else (b, a)), lane[11] >> 3 & 7, lane[11] & 7)
        for a, b, there, back in links:
            if a in self.at and b in self.at:
                self.add(a, b, there, back)
        for k, v in self.at.items():
            self.near_[floor(v[0]/HOOK), floor(v[1]/HOOK)].append(k)

    def add(self, a, b, there, back):
        for k, comes, goes in ((a, back, there), (b, there, back)):
            self.flow[k][0] += comes
            self.flow[k][1] += goes
        (x, y, _), (u, v, _) = self.at[a], self.at[b]
        n = max(1, int(hypot(u-x, v-y)/(HOOK/2)))
        for i in range(n+1):
            self.cells[floor((x+(u-x)*i/n)/HOOK), floor((y+(v-y)*i/n)/HOOK)].add((a, b))

    def ways(self, k):
        """(cars come here, cars can leave from here), for a new link at the end k of a road."""
        comes, goes = self.flow[k]
        return (int(bool(comes)), int(bool(goes))) if comes or goes else (1, 1)

    def point(self, xyz, most=8.):
        """The driving point that stands at a place."""
        i, j = floor(xyz[0]/HOOK), floor(xyz[1]/HOOK)
        d, _, k = min(((hypot(self.at[k][0]-xyz[0], self.at[k][1]-xyz[1])+.2*abs(self.at[k][2]-xyz[2]), str(k), k) for a in (-1, 0, 1) for b in (-1, 0, 1) for k in self.near_.get((i+a, j+b), ())), default=(99, "", None))
        if d > most:
            raise ValueError(f"No driving point at {xyz}: the nearest is {d:.0f} away")
        return k

    def road(self, xyz, own):
        """The points of the road that passes a place, own points left out: one when it is close, else both ends of the link."""
        i, j, best = floor(xyz[0]/HOOK), floor(xyz[1]/HOOK), None
        for a, b in {e for u in (-1, 0, 1) for v in (-1, 0, 1) for e in self.cells.get((i+u, j+v), ())}:
            if a in own or b in own:
                continue
            p, q = self.at[a], self.at[b]
            dx, dy = q[0]-p[0], q[1]-p[1]
            s = max(0., min(1., ((xyz[0]-p[0])*dx+(xyz[1]-p[1])*dy)/((dx*dx+dy*dy) or 1.)))
            far = hypot(p[0]+s*dx-xyz[0], p[1]+s*dy-xyz[1])
            up = abs(p[2]+s*(q[2]-p[2])-xyz[2])
            if far < HOOK and up < 6 and (best is None or (far+up, str((a, b))) < best[0]):
                best = (far+up, str((a, b))), a, b, s*hypot(dx, dy), (1-s)*hypot(dx, dy)
        if not best:
            return []
        _, a, b, before, after = best
        return [a] if before < SAME else [b] if after < SAME else [a, b]


def hooked(tiles, points, links, loose, ties, gone=frozenset()):
    """(new points, new links): the ends of joining roads on the roads they meet, and the ties of config/traffic_ties.json.

    loose: [(key, keys of the same road)]. ties: [{"a", "b", "via"}]. The game's own links stay as they are, so two of its points are
    tied over a point of ours between them."""
    every, fresh, more, seen = Everywhere(tiles, points, links, gone), {}, [], {frozenset((a, b)) for a, b, *_ in links}
    def link(a, b, there, back):
        if a != b and there+back and frozenset((a, b)) not in seen:
            seen.add(frozenset((a, b)))
            more.append((a, b, there, back))
    for k, own in loose:
        found = every.road(points[k][:3], own)
        if not found:
            print(f"LOOSE  the joining road at {[round(v) for v in points[k][:2]]} finds no traffic to join")
        for q in found:
            there = hypot(points[k][0]-every.at[q][0], points[k][1]-every.at[q][1])
            comes, goes = every.ways(q)
            link(k, q, goes, comes) if there >= 1 or q in points else link(k, q, 1, 1)
    for n, tie in enumerate(ties):
        a, b = every.point(tie["a"]), every.point(tie["b"])
        p, q = every.at[a], every.at[b]
        way = [tuple(v) for v in tie.get("via", ()) if min(hypot(v[0]-p[0], v[1]-p[1]), hypot(v[0]-q[0], v[1]-q[1])) > 3]
        if a == b or hypot(p[0]-q[0], p[1]-q[1]) < 3:
            continue
        if not way and a not in points and b not in points:
            way = [tuple((u+v)/2 for u, v in zip(p, q))]
        keys = [("tie", "car", n, i) for i in range(len(way))]
        fresh.update({k: (*v, True, 0) for k, v in zip(keys, way)})
        there, back = every.ways(a)
        for u, v in zip([a, *keys], [*keys, b]):
            link(u, v, there, back)
    return fresh, more


def one_point(points, links, least=1., place_of=lambda k: None):
    """Two regions put a point each on the place where their streets meet, a street begins on a point the game already has, or two corners of one junction fall together.
    A link needs some length: keep one of the two, and always the game's own. place_of(key) gives the place of a point of the game."""
    same = {}
    def kept(k):
        while k in same:
            k = same[k]
        return k
    for a, b, *_ in links:
        if (a in points) != (b in points):
            mine, its = (a, b) if a in points else (b, a)
            spot = place_of(its)
            if spot and mine not in same and hypot(points[mine][0]-spot[0], points[mine][1]-spot[1]) < least:
                same[mine] = its
    for a, b, *_ in links:
        if a in points and b in points and points[a][3] == points[b][3] and a not in same and kept(b) != a and hypot(points[a][0]-points[b][0], points[a][1]-points[b][1]) < least+.2*(a[0] == b[0]):
            same[a] = b  # in one region: the corner of two roads that leave in nearly the same direction; places are rounded when they are saved
    out = {}
    for a, b, there, back in links:
        a, b = kept(a), kept(b)
        if a != b:
            out.setdefault(frozenset((a, b)), (a, b, there, back))
    return {k: v for k, v in points.items() if k not in same}, list(out.values())


def off_road(name):
    """Bridges and ramps of tracks. Tracks have no traffic, so these have none either."""
    return name.startswith("track-") or any(name.lower().startswith(p+"tr-") for p in ("", "link-", "old-", "end-", "stub-"))


def planned_ends(root, installed):
    """The ends of all roads of the regions that have settings but no traffic yet."""
    out = []
    for f in sorted((root/"config/region_settings").glob("*.json")):
        if f.stem not in installed:
            whole = json.loads(f.read_text("utf-8"))
            rows = [r for a in whole["road_areas"].values() for r in a["add"].values()]+[r for n in whole.get("highways", {}).values() for r in n["lines"].values()]
            out += [tuple(r["points"][k][:2]) for r in rows if r.get("points") for k in (0, -1)]
    return out


def groups(points, links):
    """The new walking points in groups that hang together, largest first. Links to original points don't count."""
    near, left, out = defaultdict(set), {k for k, v in points.items() if not v[3]}, []
    for a, b, *_ in links:
        if a in left and b in left:
            near[a].add(b)
            near[b].add(a)
    while left:
        queue = [left.pop()]
        for k in queue:
            fresh = near[k] & left
            left -= fresh
            queue += fresh
        out.append(queue)
    return sorted(out, key=len, reverse=True)


def trapped(points, links):
    """Driving points that a car can't reach from the old network, or can't get back from, going only the allowed way."""
    out = set()
    for forward in (True, False):
        after = defaultdict(set)
        for a, b, there, back in links:
            a, b = (k if k in points else "old" for k in (a, b))
            if there:
                after[a if forward else b].add(b if forward else a)
            if back:
                after[b if forward else a].add(a if forward else b)
        seen, queue = {"old"}, ["old"]
        for k in queue:
            fresh = after[k]-seen
            seen |= fresh
            queue += fresh
        out |= {k for k, v in points.items() if v[3]}-seen
    return out


# ---- archive ----
def places(data):
    """{tile number: (row in the directory, start, size)}"""
    return {int(m[1]): (row, start, size) for row, name, start, size in img_directory(BytesIO(data), len(data))
            if (m := re.fullmatch(r"nodes(\d+)\.dat", name.lower()))}


def patched(data, tiles):
    """The archive with new contents for some tiles. A tile that grew goes to the end; everything else stays where it is."""
    out, where = bytearray(data), places(data)
    for number, raw in sorted(tiles.items()):
        row, start, size = where[number]
        if len(raw) <= size:
            out[start:start+size] = raw+bytes(size-len(raw))
        else:
            pack_into("<I2H", out, 8+32*row, len(out)//SECTOR, len(raw)//SECTOR, unpack_from("<H", out, 8+32*row+6)[0] and len(raw)//SECTOR)
            out += raw
    return bytes(out)


def checked(before, after, fresh, where, gone=frozenset(), cuts=frozenset()):
    """Read a new archive back and compare it with the original. Returns counts; raises on any fault.

    gone: original points put out of use; cuts: pairs of original points whose link was taken away. All else must be as it was."""
    old, new = places(before), places(after)
    if old.keys() != new.keys():
        raise ValueError("The archive lost or gained tiles")
    raw = {t: after[s:s+n] for t, (_, s, n) in new.items()}
    same = {t for t, (_, s, n) in old.items() if raw[t] == before[s:s+n]}
    nodes, links = {}, {}
    for t, data in raw.items():
        fla4(data, t)
        tile = decode(data)
        if encode(tile) != data[:len(encode(tile))]:
            raise ValueError(f"Tile {t} does not read back")
        for n, row in enumerate(tile.links):
            nodes[t, n] = tile.nodes[n], n < tile.vehicles
            links[t, n] = {tuple(k[:2]): k[2:] for k in row}
    added = {where[k] for k in fresh}
    for t, (_, s, n) in old.items():
        if t in same:
            continue
        for k, (a, b) in enumerate(zip((tile := decode(before[s:s+n])).nodes, tile.links)):
            at_ = where.get((t, k), (t, k))
            now = nodes[at_][0]
            a = highway.sunk(a) if (t, k) in gone else a
            if now[:16]+now[22:24]+now[25:] != a[:16]+a[22:24]+a[25:] or (now[24] ^ a[24]) & 240:
                raise ValueError(f"The original point {t}, {k} changed")
            kept = {where.get(tuple(q[:2]), tuple(q[:2])): q[2:] for q in b if ((t, k), tuple(q[:2])) not in cuts}
            if {d: v for d, v in links[at_].items() if d not in added} != kept:
                raise ValueError(f"The links of the original point {t}, {k} changed")
    for a in added:
        if not links[a]:
            raise ValueError(f"The new point {a} has no link")
        for b, (reference, _, _) in links[a].items():
            if b not in nodes or links[b].get(a, [None])[0] != reference or nodes[a][1] != nodes[b][1]:
                raise ValueError(f"The new link {a} to {b} does not work both ways")
    sunk = {where.get(a, a) for a in gone}
    if any(b not in sunk for a in sunk for b in links[a]):
        raise ValueError("A point out of use is still joined to a road")
    return dict(**(dict(out_of_use=len(gone)) if gone else {}), points=len(added), driving=sum(nodes[a][1] for a in added), links=sum(len(links[a]) for a in added), tiles_changed=len(old)-len(same))


def built(original, also=None):
    """The archive with all streets of config/paths.json, and what was added."""
    tiles = {t: decode(original[s:s+n]) for t, (_, s, n) in places(original).items()}
    points, links, gone, cuts, ends, loose = {}, [], set(), set(), [], []
    ghosts = ROOT/"config/ghost_traffic.json"  # original lines over open land (pe_ghost_traffic.py)
    if ghosts.exists():
        rows = json.loads(ghosts.read_text("utf-8"))
        if any(max(abs(u-v) for u, v in zip(place(tiles[t].nodes[n]), q)) > .01 for t, n, *q in rows):
            raise ValueError("config/ghost_traffic.json doesn't fit the original paths; run pe_ghost_traffic.py --write again")
        gone |= {(t, n) for t, n, *_ in rows}
        cuts |= highway.cut(tiles, gone)
    for rules in traffic_areas(ROOT, also):
        roads = pickle.loads((ROOT/"analysis/regions"/rules["area"]/"roads.pickle").read_bytes())
        x0, y0, x1, y1 = roads["area"]["box"]
        if x1-x0 < 2:  # a region made from its plan: its roads say how large it is
            raised = ROOT/"analysis/regions"/str(rules.get("raised"))/"highway.pickle"
            rows = [*roads["edges"].values(), *(pickle.loads(raised.read_bytes())["lines"].values() if raised.exists() else ())]
            places_ = [q for e in rows for q in e["points"]]
            x0, y0, x1, y1 = (f(q[k] for q in places_) for f, k in ((min, 0), (min, 1), (max, 0), (max, 1)))
        steps = lambda a, b: [a-60+k*300 for k in range(int((b-a+120)//300)+1)]+[b+60]
        around = {cell(x, y) for x in steps(x0, x1) for y in steps(y0, y1)}
        old = {(t, n): (*place(raw), n < tiles[t].vehicles) for t in around for n, raw in enumerate(tiles[t].nodes)}
        old = {k: v for k, v in old.items() if x0-60 < v[0] < x1+60 and y0-60 < v[1] < y1+60 and k not in gone}
        more, open_ = ({}, []), []
        if "raised" in rules:
            every = {(t, n): (*place(raw), n < tile.vehicles and not raw[24] & 128) for t, tile in tiles.items() for n, raw in enumerate(tile.nodes)}
            away = highway.unbuilt(every, rules["unbuilt"])
            gone |= away
            cuts |= highway.cut(tiles, away)
            old = {k: v for k, v in old.items() if k not in away}
            raised = pickle.loads((ROOT/"analysis/regions"/rules["raised"]/"highway.pickle").read_bytes())
            rows = {n: r for n, r in settings(ROOT, "highways")[rules["raised"]]["lines"].items() if not off_road(n) and n not in rules["leave"]}  # "leave": roads one may drive, without traffic, such as the way onto an airfield
            x0, y0, x1, y1 = (f(q[c] for v in raised["lines"].values() for q in v["points"]) for f, c in ((min, 0), (min, 1), (max, 0), (max, 1)))
            near = {} if rules.get("anywhere") else {q: v for q, v in every.items() if q not in gone and x0-60 < v[0] < x1+60 and y0-60 < v[1] < y1+60 and v[2] < 60}
            more = highway.network({n: raised["lines"][n] for n in rows}, rows, dict(enumerate(roads["nodes"])), near, open_)
            on_road(more[0], roads["faces"]+[dict(f, lift=(0, 0, 0)) for f in raised["faces"] if not f.get("wall") and not f.get("under") and f["look"] != "bank"])
        p, k = network(roads, rules, old, more, whole=False)
        name = lambda q: (rules["area"], *q) if isinstance(q[0], str) else q
        points.update({name(q): v for q, v in p.items()})
        links += [(name(a), name(b), *lanes) for a, b, *lanes in k]
        if rules.get("anywhere"):  # joining roads: each end goes onto the road it meets, whoever built that
            loose += [(name(k), {q for q in points if q[0] == rules["area"] and q[3] == e["name"]}) for e in open_ for k in {*e["out"], *e["into"]}]
            open_ = []
        ends += [dict(e, area=rules["area"], out=list(map(name, e["out"])), into=list(map(name, e["into"]))) for e in open_]
        print(rules["area"], "groups of walking points", [len(g) for g in groups(p, k)])
    more, alone = highway.meet(ends, points)
    links += more
    more, waiting = border(points, links, planned_ends(ROOT, {r["area"] for r in traffic_areas(ROOT, also)}))
    links += more
    print(len(more), "streets go on in the next region,", len(waiting), "wait for a region that isn't built")
    for e in alone:
        print(f"OPEN  {e['name']} of {e['area']} ends in the open until the next region is built; cars turn round there")
    ties = ROOT/"config/traffic_ties.json"
    new, more = hooked(tiles, points, links, loose, json.loads(ties.read_text("utf-8"))["ties"] if ties.exists() else [], gone)
    points.update(new)
    links += more
    print(len(loose), "ends of joining roads and", len(new), "points of ties:", len(more), "links")
    for island in stuck(points, links, waiting | {k for e in alone for k in (*e["out"], *e["into"])}):
        print(f"ISLAND  {len(island)} driving points around {[round(v) for v in points[island[0]][:2]]} wait for a neighbouring region")
    points, links = one_point(points, links, place_of=lambda k: place(tiles[k[0]].nodes[k[1]]))
    where = add(tiles, points, links)
    changed = {}
    for t, (_, s, n) in places(original).items():
        raw = encode(tiles[t])
        if raw+bytes(max(0, n-len(raw))) != original[s:s+n]:
            changed[t] = raw
    wanted = patched(original, changed)
    return wanted, checked(original, wanted, points, where, gone, cuts), {str(k): v[:3] for k, v in points.items()}


def digest(data):
    return sha256(data).hexdigest()


def main():
    from pe_baseline_verify import update_working_copy_baseline
    from pe_prototype_patch import walk_file
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="dry-run", choices=("dry-run", "install", "restore"))
    parser.add_argument("region", nargs="?")
    args = parser.parse_args()
    action, also = args.action, args.region
    if also and action != "dry-run":
        parser.error("a region can only be named for a dry-run")
    if also and also not in {r["area"] for r in traffic_areas(ROOT, also)}:
        parser.error(f"no traffic settings for {also}")
    if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    copy, folder = game_folder(ROOT), ROOT/"analysis/paths"
    target, receipt = walk_file(copy, ARCHIVE), folder/"receipt.json"
    original, current = original_file(ROOT, ARCHIVE).read_bytes(), target.read_bytes()
    ours = json.loads(receipt.read_text())["installed"] if receipt.exists() else None
    if digest(current) not in (digest(original), ours):
        raise SystemExit("The installed paths are neither the original nor a build of this tool; nothing changed")
    wanted, counts = original, {}
    folder.mkdir(parents=True, exist_ok=True)
    if action != "restore":
        wanted, counts, points = built(original, also)
        (folder/("trial.json" if also else "points.json")).write_text(json.dumps(points), "utf-8")
    if action != "dry-run":
        if action == "install":
            receipt.write_text(json.dumps(dict(archive=ARCHIVE, original=digest(original), installed=digest(wanted), **counts)))
        temporary = target.with_name("paths.img.new")
        temporary.write_bytes(wanted)
        os.replace(temporary, target)
        if target.read_bytes() != wanted:
            raise SystemExit("The written archive differs; run restore")
        rows = json.loads((ROOT/"analysis/working_copy_sha256_baseline.json").read_text("utf-8"))["files"]
        name = next((r["rel_path"] for r in rows if r["rel_path"].replace("\\", "/").lower() == ARCHIVE.lower()), ARCHIVE)
        active = json.loads((ROOT/"analysis/active_construction_receipt.json").read_text())["manifest_sha256"]
        update_working_copy_baseline(ROOT, copy, active, [name])
    print(json.dumps(dict(action=action, **counts, sha256=digest(wanted), original=wanted == original, written=action != "dry-run")))


if __name__ == "__main__":
    main()
