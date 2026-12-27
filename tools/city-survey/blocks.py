"""Cut the whole map into blocks from the pause map, with the buildings drawn on them: blocks.py

Writes data/city-survey/blocks.json, and loose.json for buildings drawn on open land. Roads and water separate blocks; rails do not.
A block's name comes from its position, so it stays the same between runs.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import atan2, ceil, cos, degrees, floor, hypot, radians, sin
from multiprocessing import Pool
import gzip
import json
import pickle
import time

from city import DATA, MAP, ROOT, map_grid, save, workers
import pe_world_formats as fmt

COLOURS = {"building": (255, 255, 255), "paving": (152, 152, 152), "dark green": (49, 101, 41), "light green": (123, 138, 57), "brown": (115, 97, 82),
           "water": (115, 134, 173), "sand": (222, 190, 99), "road": (0, 0, 0), "rail": (74, 8, 8), "under": (99, 105, 99), "snow": (220, 232, 231)}
NAMES = list(COLOURS)
B, P, G, L, D, W, S, R, T, U, N = range(11)
LAND, TILE, MARGIN = (-5000, -12000, 18600, 15200), 2950, 500
VERSION = 2  # raise when the shapes below change: they are stored, because the pause map never does
SMALL, OPEN = 250, 70000  # square units: ignored below, and treated as open land above


def classes(grid):
    memo = {}

    def of(c):
        if c not in memo:
            far = [sum((a-b)**2 for a, b in zip(c, COLOURS[n])) for n in NAMES]
            memo[c] = N if far[N] < 60 else min(range(10), key=far.__getitem__)  # snow only when exact: blurred white looks like it
        return memo[c]
    rows = [bytearray(of(c) for c in row) for row in grid]
    h, w = len(rows), len(rows[0])
    # Blurred borders between two colours read as a third one: give such single pixels the colour of a neighbour.
    for _ in range(2):
        old = [bytes(r) for r in rows]
        for v in range(1, h-1):
            for u in range(1, w-1):
                k = old[v][u]
                if k == old[v][u-1] == old[v][u+1] or k in (R, B):
                    continue
                near = [old[v][u-1], old[v][u+1], old[v-1][u], old[v+1][u]]
                if near.count(k) <= (1 if k in (P, U) else 2) and (k not in (P,) or R in near and near.count(R) >= 2):
                    best = Counter(n for n in near if n != k).most_common(1)
                    if best:
                        rows[v][u] = best[0][0]
    return rows


def parts(rows, wanted):
    """Connected groups of pixels whose class is wanted."""
    h, w = len(rows), len(rows[0])
    seen = [bytearray(w) for _ in range(h)]
    for v in range(h):
        for u in range(w):
            if seen[v][u] or rows[v][u] not in wanted:
                continue
            seen[v][u] = 1
            queue = [(u, v)]
            for a, b in queue:
                for c, d in ((a+1, b), (a-1, b), (a, b+1), (a, b-1)):
                    if 0 <= c < w and 0 <= d < h and not seen[d][c] and rows[d][c] in wanted:
                        seen[d][c] = 1
                        queue.append((c, d))
            yield queue


def split(cells, reach=3):
    """Separate areas joined only by a strip narrower than about 12 units, such as a river bank under a bridge."""
    depth, queue = {}, []
    inside = set(cells)
    for u, v in cells:
        if not {(u+1, v), (u-1, v), (u, v+1), (u, v-1)} <= inside:
            depth[u, v] = 1
            queue.append((u, v))
    for u, v in queue:
        if depth[u, v] <= reach:
            for q in ((u+1, v), (u-1, v), (u, v+1), (u, v-1)):
                if q in inside and q not in depth:
                    depth[q] = depth[u, v]+1
                    queue.append(q)
    core, owner, count = {q for q in cells if depth.get(q, 99) > reach}, {}, 0
    order = []
    while core:
        first = core.pop()
        group = [first]
        for u, v in group:
            for q in ((u+1, v), (u-1, v), (u, v+1), (u, v-1)):
                if q in core:
                    core.remove(q)
                    group.append(q)
        if len(group)*MAP*MAP >= 2*SMALL:
            for q in group:
                owner[q] = count
            count += 1
            order += group
    if count < 2:
        return [cells]
    for u, v in order:
        for q in ((u+1, v), (u-1, v), (u, v+1), (u, v-1)):
            if q in inside and q not in owner:
                owner[q] = owner[u, v]
                order.append(q)
    out = [[] for _ in range(count)]
    for q, k in owner.items():
        out[k].append(q)
    return out


def rectangle(points):
    """Smallest rectangle around points: centre, long side, short side, direction of the long side in degrees."""
    hull = fmt.convex_hull([tuple(p) for p in points])
    best = None
    for a, b in zip(hull, hull[1:]+hull[:1]):
        t = atan2(b[1]-a[1], b[0]-a[0])
        c, s = cos(t), sin(t)
        us, vs = [x*c+y*s for x, y in hull], [y*c-x*s for x, y in hull]
        w, d = max(us)-min(us), max(vs)-min(vs)
        if best is None or w*d < best[0]:
            u, v = (max(us)+min(us))/2, (max(vs)+min(vs))/2
            best = w*d, u*c-v*s, u*s+v*c, w, d, degrees(t)
    if not best:
        return None
    _, x, y, w, d, t = best
    if d > w:
        w, d, t = d, w, t+90
    return [round(x, 1), round(y, 1), round(w, 1), round(d, 1), round(t % 180, 1)]


def outline(cells):
    """Outer border of a pixel group as a ring of pixel corners, simplified."""
    cells = set(cells)
    after = defaultdict(list)
    for u, v in cells:
        for n, a, b in (((u, v-1), (u, v), (u+1, v)), ((u+1, v), (u+1, v), (u+1, v+1)), ((u, v+1), (u+1, v+1), (u, v+1)), ((u-1, v), (u, v+1), (u, v))):
            if n not in cells:
                after[a].append(b)
    best = []
    while after:
        start = min(after)
        ring, at, came = [start], start, None
        while True:
            to = after[at]
            if len(to) > 1 and came:  # touching corners: turn right, to stay on this ring
                to.sort(key=lambda q: -(came[0]*(q[1]-at[1])-came[1]*(q[0]-at[0])))
            q = to.pop(0)
            if not to:
                del after[at]
            came, at = (q[0]-at[0], q[1]-at[1]), q
            if at == start:
                break
            ring.append(at)
        if len(ring) > len(best):
            best = ring
    return best


def simple(ring, tol):
    """Fewer points on a closed ring, none further than tol from the original."""
    far = max(range(len(ring)), key=lambda k: hypot(ring[k][0]-ring[0][0], ring[k][1]-ring[0][1]))
    out = []
    for piece in (ring[:far+1], ring[far:]+ring[:1]):
        keep, stack = {0, len(piece)-1}, [(0, len(piece)-1)]
        while stack:
            i, j = stack.pop()
            (ax, ay), (bx, by) = piece[i], piece[j]
            n = hypot(bx-ax, by-ay)
            worst, at = tol, None
            for k in range(i+1, j):
                x, y = piece[k]
                d = abs((bx-ax)*(y-ay)-(by-ay)*(x-ax))/n if n else hypot(x-ax, y-ay)
                if d > worst:
                    worst, at = d, k
            if at:
                keep.add(at)
                stack += [(i, at), (at, j)]
        out += [piece[k] for k in sorted(keep)][:-1]
    return out


@lru_cache(None)
def lines():
    return json.load(gzip.open(ROOT/"data/road-network/viewer/segments.json.gz"))


def streets(box):
    """Road lines of the map viewer near the box, in 40-unit bins: (x0, y0, x1, y1, id, built)."""
    rows = lines()
    bins = defaultdict(list)
    for r in rows:
        if r[0][:2] in ("RL", "TR", "OT") or r[2] == 3:
            continue
        for (a, b), (c, d) in zip(r[11], r[11][1:]):
            if max(a, c) < box[0]-50 or min(a, c) > box[2]+50 or max(b, d) < box[1]-50 or min(b, d) > box[3]+50:
                continue
            for i in range(floor((min(a, c)-20)/40), floor((max(a, c)+20)/40)+1):
                for j in range(floor((min(b, d)-20)/40), floor((max(b, d)+20)/40)+1):
                    bins[i, j].append((a, b, c, d, r[0], r[2]))
    return bins


def nearest(bins, x, y, reach):
    best = None
    for a, b, c, d, name, state in bins.get((floor(x/40), floor(y/40)), ()):
        n = (c-a)**2+(d-b)**2
        t = max(0, min(1, ((x-a)*(c-a)+(y-b)*(d-b))/n)) if n else 0
        e = hypot(x-a-t*(c-a), y-b-t*(d-b))
        if e < reach and (best is None or e < best[0]):
            best = e, name, state
    return best


def thin(cells):
    """Whether a white group is only a line, as in the middle of a highway or runway."""
    cells = set(cells)
    core = sum(1 for u, v in cells if {(u+1, v), (u-1, v), (u, v+1), (u, v-1), (u+1, v+1), (u-1, v-1), (u+1, v-1), (u-1, v+1)} <= cells)
    return core < .12*len(cells)


def build(core):
    """Blocks whose centre lies in one tile, and the drawn buildings of land too large to be a block."""
    box = [max(-24000, core[0]-MARGIN), max(-24000, core[1]-MARGIN), core[2]+MARGIN, core[3]+MARGIN]
    grid, x0, y1 = map_grid(box)
    if len({c for row in grid[::6] for c in row[::6]}) < 3:
        return [], []
    rows = classes(grid)
    h, w = len(rows), len(rows[0])
    for cells in list(parts(rows, {B})):
        if thin(cells):
            edge = Counter(rows[d][c] for u, v in cells for c, d in ((u+1, v), (u-1, v), (u, v+1), (u, v-1)) if 0 <= c < w and 0 <= d < h and rows[d][c] != B)
            k = edge.most_common(1)[0][0] if edge else P
            for u, v in cells:
                rows[v][u] = R if edge[R] > .3*sum(edge.values()) else k
    world = lambda u, v: (x0+u*MAP, y1-v*MAP)
    cell = MAP*MAP
    out, loose = [], []
    mine = lambda x, y: core[0] <= x < core[2] and core[1] <= y < core[3]
    for cells in (piece for whole in parts(rows, {B, P, G, L, D, T, S, U, N}) for piece in split(whole)):
        if len(cells)*cell < SMALL:
            continue
        inside = set(cells)
        mix = Counter(rows[v][u] for u, v in cells)
        front, shore, length = [], 0, 0
        for u, v in cells:
            for c, d in ((u+1, v), (u-1, v), (u, v+1), (u, v-1)):
                if (c, d) in inside or not (0 <= c < w and 0 <= d < h):
                    continue
                length += 1
                if rows[d][c] == W:
                    shore += 1
                elif rows[d][c] == R:
                    front.append(world((u+c+1)/2, (v+d+1)/2))
        drawn = []
        here = {}
        for u, v in cells:
            if rows[v][u] == B:
                here[u, v] = 1
        while here:
            queue = [next(iter(here))]
            del here[queue[0]]
            for a, b in queue:
                for q in ((a+1, b), (a-1, b), (a, b+1), (a, b-1)):
                    if q in here:
                        del here[q]
                        queue.append(q)
            if len(queue) < 6:
                continue
            ring = simple(outline(queue), 1.1)
            r = rectangle([world(*p) for p in ring])
            if r and r[3] >= 4:
                area = len(queue)*cell
                drawn.append({"area": round(area), "rect": r, "fill": round(min(1, area/(r[2]*r[3])), 2), "shape": [[round(q, 1) for q in world(*p)] for p in ring]})
        area = len(cells)*cell
        if area > OPEN or any(u in (0, w-1) or v in (0, h-1) for u, v in cells):
            loose += [d for d in drawn if mine(*d["rect"][:2])]
            continue
        ring = simple(outline(cells), 1.5)
        shape = [[round(q, 1) for q in world(*p)] for p in ring]
        r = rectangle(shape)
        middle = min(cells, key=lambda q: abs(world(*q)[0]-r[0])+abs(world(*q)[1]-r[1]))
        at = [round(q) for q in world(*middle)]
        if not mine(*at):
            continue
        out.append({"id": f"B{at[0]//10}_{at[1]//10}", "area": round(area), "at": at, "rect": r, "shape": shape, "verge": 2*area/(length*MAP*.85) < 14,
                    "mix": {NAMES[k]: round(n/len(cells), 3) for k, n in mix.most_common()},
                    "border": round(length*MAP*.85), "water_side": round(shore*MAP*.85), "street_side": round(len(front)*MAP*.85),
                    "touch": front, "drawn": sorted(drawn, key=lambda d: -d["area"])})
    return out, loose


def shapes():
    store = DATA/"shapes.pickle"
    if store.exists():
        version, found = pickle.loads(store.read_bytes())
        if version == VERSION:
            return found
    tiles = [(x, y, x+TILE, y+TILE) for x in range(LAND[0], LAND[2], TILE) for y in range(LAND[1], LAND[3], TILE)]
    with Pool(workers()) as pool:
        found = pool.map(build, tiles, chunksize=1)
    DATA.mkdir(parents=True, exist_ok=True)
    store.write_bytes(pickle.dumps((VERSION, found)))
    return found


def name_streets(blocks):
    bins = streets((LAND[0], LAND[1], LAND[2], LAND[3]))
    for b in blocks:
        front, names = Counter(), {}
        for x, y in b.pop("touch"):
            hit = nearest(bins, x, y, 24)
            front[hit[1] if hit else "other"] += 1
            if hit:
                names[hit[1]] = hit[2]
        b["streets"] = [[k, round(n*MAP*.85), names.get(k)] for k, n in front.most_common() if n > 3]


def main():
    start = time.time()
    blocks, loose = [], []
    for a, b in shapes():
        blocks += a
        loose += b
    title = lambda x, y: x < 4000 and -7900 < y < -6100  # the map's printed name
    blocks = sorted((b for b in blocks if not title(*b["at"])), key=lambda b: (-b["at"][1], b["at"][0]))
    name_streets(blocks)
    seen = Counter()
    for b in blocks:
        seen[b["id"]] += 1
        if seen[b["id"]] > 1:
            b["id"] += "abcdefgh"[seen[b["id"]]-2]
    loose = sorted((d for d in loose if not title(*d["rect"][:2])), key=lambda d: (-d["rect"][1], d["rect"][0]))
    save("blocks.json", blocks)
    save("loose.json", loose)
    print(len(blocks), "blocks with", sum(len(b["drawn"]) for b in blocks), "drawn buildings;", len(loose), "drawn on open land;", round(time.time()-start), "s")


if __name__ == "__main__":
    main()
