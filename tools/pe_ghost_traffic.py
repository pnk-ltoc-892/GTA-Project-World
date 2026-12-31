"""Traffic lines of the original game that run over open land: pe_ghost_traffic.py [--write]

The original has driving lines where it never built ground or road. Since we made the land there, its cars drive half on our highways and
half through the grass (found by the owner on 2026-12-31). This finds those driving points and writes them to config/ghost_traffic.json;
tools/pe_paths.py then puts them out of use. Only the traffic file changes, no region is installed again.

A point is a ghost only if all of this is true: a car point, no boat; nothing the game draws as a road or track within ROOM of it; the
original game has no surface there at all, but the game now shows ground there, which is ours; and it belongs to a run of at least LONG without road. A short piece of line that only
ghosts connected to the rest goes with them. What lies in a region of the original with its own ground is never touched.
"""
from collections import Counter, defaultdict
from math import floor, hypot
from multiprocessing import Pool
from pathlib import Path
from struct import unpack_from
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
OUT = ROOT/"config/ghost_traffic.json"
SOUTH = {29, 31, 35, 41, 43}  # map regions looked at in the game; the others wait in KNOWN_ISSUES.md
KNOWN = SOUTH | {36, 13, 16, 17, 19, 21, 49, 51, 52}  # where such points were found on the whole map, 2026-12-31
ROOM, LONG, SCRAP, SQUARE = 7., 80., 150., 200.


def bare(road, x, y, room=ROOM):
    """No road or track within room of a place."""
    return not any(road(x+a*room/2, y+b*room/2) in (1, 2) for a in range(-2, 3) for b in range(-2, 3))


def drawn(x, y):
    """Whether the game shows any ground at a place now."""
    import pe_map_game as game
    k = floor(x/500), floor(y/500)
    tile = game.tile_of(*k)
    at = min(127, int(((k[1]+1)*500-y)*.256))*128+min(127, int((x-k[0]*500)*.256))
    return bool(tile) and any(tile[0][3*at:3*at+3])


def runs(points, links, chosen):
    """The connected groups of chosen points, with the length of the lines between them: [(length, [points])]."""
    seen, out = set(), []
    for start in sorted(chosen):
        if start in seen:
            continue
        seen.add(start)
        group, todo, long = [start], [start], 0.
        while todo:
            a = todo.pop()
            for b in links[a]:
                if b in chosen:
                    long += hypot(points[a][0]-points[b][0], points[a][1]-points[b][1])/2
                    if b not in seen:
                        seen.add(b)
                        group.append(b)
                        todo.append(b)
        out.append((long, group))
    return out


def ghosts(points, links, empty, void=frozenset()):
    """The points to put out of use. empty: points without road and without original ground. void: points without original ground."""
    gone = {p for long, group in runs(points, links, empty) if long >= LONG for p in group}
    left = set(points)-gone
    beside = {b for a in gone for b in links[a]} & left
    for long, group in runs(points, links, left):  # scraps that nothing but ghosts led to
        if long < SCRAP and beside & set(group):
            gone |= set(group)
    beside = {b for a in gone for b in links[a]} - gone
    for long, group in runs(points, links, set(void)-gone):  # where such a line only crosses a road of ours, or its last bit before the original's land
        if long < SCRAP and beside & set(group):
            gone |= set(group)
    return gone


def without_end(ahead, gone):
    """One-way lines that led only into ghosts, back to the last place where cars can turn off: {points}. ahead: {point: points a car goes to}."""
    into, out = defaultdict(set), set()
    for a, rows in ahead.items():
        for b in rows:
            into[b].add(a)
    todo = [a for g in gone for a in into[g] if a not in gone]
    while todo:
        a = todo.pop()
        if a in out or any(b not in gone and b not in out for b in ahead[a]):
            continue
        out.add(a)
        todo += [b for b in into[a] if b not in gone]
    return out


def no_ground(job):
    """The points of one square where the original game has no surface near their height."""
    from common import World
    (i, j), rows = job
    world = World((i*SQUARE-10, j*SQUARE-10, (i+1)*SQUARE+10, (j+1)*SQUARE+10))
    return [k for k, (x, y, z) in rows if not any(abs(h[0]-z) < 25 for a in (-6, .1, 6) for b in (-6, .1, 6) for h in world.at(x+a, y+b))]


def find():
    import pe_paths as paths
    from pe_map_build import Mask
    from pe_map_regions import region_at
    from pe_original import original_file
    raw = original_file(ROOT, paths.ARCHIVE).read_bytes()
    tiles = {t: paths.decode(raw[s:s+n]) for t, (_, s, n) in paths.places(raw).items()}
    points = {(t, n): paths.place(node) for t, tile in tiles.items() for n, node in enumerate(tile.nodes[:tile.vehicles]) if not node[24] & 128}
    links = {k: [tuple(q[:2]) for q in tiles[k[0]].links[k[1]] if tuple(q[:2]) in points] for k in points}
    road, squares = Mask(), defaultdict(list)
    for k, p in points.items():
        if p[2] < 200 and region_at(*p[:2]) in KNOWN and drawn(*p[:2]):
            squares[floor(p[0]/SQUARE), floor(p[1]/SQUARE)].append((k, p))
    with Pool(4) as pool:
        void = {k for rows in pool.imap_unordered(no_ground, sorted(squares.items()), chunksize=8) for k in rows}
    empty = {k for k in void if bare(road, *points[k][:2])}
    gone = ghosts(points, links, empty, void)
    print("by map region:", dict(Counter(region_at(*points[k][:2]) for k in gone).most_common()))
    gone = {k for k in gone if region_at(*points[k][:2]) in SOUTH}
    ahead = defaultdict(set)
    for (t, n), rows in links.items():
        for d, m, ref, *_ in tiles[t].links[n]:
            if (d, m) in points:
                lane = tiles[ref >> 16].lanes[ref & 65535]
                back, there = lane[11] & 7, lane[11] >> 3 & 7
                if there if unpack_from("<2H", lane, 4) == (t, n) else back:
                    ahead[t, n].add((d, m))
    ends = without_end(ahead, gone)
    print(len(ends), "points of one-way lines that led nowhere else:", [tuple(round(v) for v in points[k][:2]) for k in sorted(ends)][:60:4])
    gone |= ends
    print(len(points), "driving points,", len(void), "on land of ours alone,", len(empty), "of them without a road,", len(gone), "ghosts")
    return points, gone


def main(write):
    points, gone = find()
    if write:
        rows = sorted([*k, *(round(v, 3) for v in points[k])] for k in gone)
        OUT.write_text("[\n"+",\n".join(json.dumps(r) for r in rows)+"\n]\n", "utf-8", newline="\n")
        print("written", len(rows), "of them, those of the south")


if __name__ == "__main__":
    main("--write" in sys.argv)
