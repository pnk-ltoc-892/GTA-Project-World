"""Find the blocks that streets and a highway close together: highway_blocks.py <roads area> <highways>

The planner knows the closed loops of the cut streets by itself. Land between streets and a raised highway or its links lies
outside those loops; this traces its outline, which goes into the city's settings as an "open" ring marked "by": "highway".
"""
from collections import defaultdict
from math import ceil, floor, hypot
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools")]
from pe_highway_paths import inside  # noqa: E402
from pe_plots import area, rings  # noqa: E402

VERGE, SIDE = 6., 3.  # land that stays free beside a highway, and beside a link or ramp
LARGEST, SMALLEST, WHOLE = 60000, 420, 250000  # above WHOLE a ring of streets is countryside, not one block
STREETS = .3  # the least share of a block's outline that lies on streets
SNAP = 1.6


def inside_triangle(p, x, y):
    s = [(b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) for a, b in ((p[0], p[1]), (p[1], p[2]), (p[2], p[0]))]
    return min(s) >= -1e-9 or max(s) <= 1e-9


def covered(triangles):
    """The unit squares whose middle lies in a triangle."""
    out = set()
    for p in triangles:
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        for i in range(floor(min(xs)), ceil(max(xs))+1):
            for j in range(floor(min(ys)), ceil(max(ys))+1):
                if (i, j) not in out and inside_triangle(p, i+.5, j+.5):
                    out.add((i, j))
    return out


def corridor(points, room):
    """The unit squares closer than `room` to a line."""
    out = set()
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        d2 = (bx-ax)**2+(by-ay)**2
        for i in range(floor(min(ax, bx)-room), ceil(max(ax, bx)+room)):
            for j in range(floor(min(ay, by)-room), ceil(max(ay, by)+room)):
                if (i, j) in out:
                    continue
                x, y = i+.5, j+.5
                t = max(0., min(1., ((x-ax)*(bx-ax)+(y-ay)*(by-ay))/d2)) if d2 else 0.
                if (ax+(bx-ax)*t-x)**2+(ay+(by-ay)*t-y)**2 < room*room:
                    out.add((i, j))
    return out


def spread(start, shut, most, wide):
    """All free squares joined to one, or None when there are more than `most` or one is in the open country `wide`."""
    seen, todo = {start}, [start]
    while todo:
        i, j = todo.pop()
        for q in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
            if q not in seen and q not in shut:
                if q in wide:
                    return None, seen
                seen.add(q)
                todo.append(q)
        if len(seen) > most:
            return None, seen
    return seen, seen


def outline(cells):
    """The longest closed edge of some squares, clockwise."""
    after = defaultdict(list)
    for i, j in cells:
        for a, b, q in (((i, j), (i, j+1), (i-1, j)), ((i, j+1), (i+1, j+1), (i, j+1)), ((i+1, j+1), (i+1, j), (i+1, j)), ((i+1, j), (i, j), (i, j-1))):
            if q not in cells:
                after[a].append(b)
    loops = []
    while after:
        here = start = min(after)
        ring, came = [], None
        while True:
            ways = after[here]
            to = ways[0] if len(ways) == 1 or came is None else max(ways, key=lambda q: (q[0]-here[0])*came[1]-(q[1]-here[1])*came[0])  # squares that touch by a corner stay apart
            ways.remove(to)
            if not ways:
                del after[here]
            ring.append(here)
            came, here = (to[0]-here[0], to[1]-here[1]), to
            if here == start:
                break
        loops.append(ring)
    return max(loops, key=len)


def simple(points, room):
    """Fewer points along the same line."""
    if len(points) < 3:
        return points
    a, b = points[0], points[-1]
    d = hypot(b[0]-a[0], b[1]-a[1]) or 1.
    far = [abs((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))/d if d > 1 else hypot(p[0]-a[0], p[1]-a[1]) for p in points]
    k = max(range(1, len(points)-1), key=far.__getitem__)
    return simple(points[:k+1], room)[:-1]+simple(points[k:], room) if far[k] > room else [a, b]


def ring_of(cells, rim):
    """The outline of a block, exactly on the streets' edge where one runs beside it. Also: the share that does."""
    ring, on = outline(cells), 0
    out = []
    for x, y in ring:
        best = None
        for a, b in rim[floor(x/8), floor(y/8)]:
            d2 = (b[0]-a[0])**2+(b[1]-a[1])**2
            t = max(0., min(1., ((x-a[0])*(b[0]-a[0])+(y-a[1])*(b[1]-a[1]))/d2)) if d2 else 0.
            q = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t
            far = hypot(q[0]-x, q[1]-y)
            if far < SNAP and (best is None or far < best[0]):
                best = far, q
        on += best is not None
        out.append((best[1] if best else (float(x), float(y)), best is not None))
    first = next((k for k in range(len(out)) if out[k][1] != out[k-1][1]), 0)
    out, runs = out[first:]+out[:first], []
    for p, street in out:
        if not runs or runs[-1][0] != street:
            runs.append((street, []))
        runs[-1][1].append(p)
    line = [p for street, run in runs for p in simple(run, .15 if street else 1.2)]
    return [[round(v, 2) for v in p] for k, p in enumerate(line) if hypot(p[0]-line[k-1][0], p[1]-line[k-1][1]) > .3], on/len(out)


def blocks(roads, lines):
    """[outline] of every block closed by streets and raised roads together."""
    shut = covered([q[:2] for q in f["p"][:3]] for f in roads["faces"])
    near, town = set(), set()  # squares of 40 with streets in or beside them
    for e in roads["edges"].values():
        if e["type"] == "street":
            town |= {(floor(p[0]/40)+a, floor(p[1]/40)+b) for p in e["points"] for a in (-1, 0, 1) for b in (-1, 0, 1)}
    for row in lines.values():
        room = row["half"]+(VERGE if row["half"] > 6 else SIDE)
        lane = corridor([p[:2] for p in row["points"]], room)
        shut |= lane
        if row["half"] > 6:
            near |= lane
    rim = defaultdict(list)
    for a, b in roads["rim"]:
        for i in range(floor((min(a[0], b[0])-SNAP)/8), floor((max(a[0], b[0])+SNAP)/8)+1):
            for j in range(floor((min(a[1], b[1])-SNAP)/8), floor((max(a[1], b[1])+SNAP)/8)+1):
                rim[i, j].append((a[:2], b[:2]))
    closed = [[q[:2] for q in r] for r in rings(roads["rim"]) if SMALLEST < -area(r) < WHOLE]  # streets alone close these: a highway above changes nothing
    out, seen, wide = [], set(), set()
    for i, j in sorted(c for c in near if (floor(c[0]/40), floor(c[1]/40)) in town):
        for q in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
            if q in shut or q in seen:
                continue
            cells, looked = spread(q, shut, LARGEST, wide)
            seen |= looked
            if cells is None:
                wide |= looked
            if cells and len(cells) >= SMALLEST:
                ring, share = ring_of(cells, rim)
                x, y = sorted(cells)[len(cells)//2]
                if share >= STREETS and not any(inside(x+.5, y+.5, r) for r in closed):
                    out.append(ring)
    return sorted(out)


def main(area, high):
    folder = ROOT/"analysis/regions"
    found = blocks(pickle.loads((folder/area/"roads.pickle").read_bytes()), pickle.loads((folder/high/"highway.pickle").read_bytes())["lines"])
    print(json.dumps(found))


if __name__ == "__main__":
    main(*sys.argv[1:3])
