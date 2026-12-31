"""Off-road tracks over the original's own land: pe_draped_tracks.py <region> [--write]

pe_road_cut.py cuts a track into our ground. Original ground can't be cut: a track planned at its own height floats over one hill and
runs below the next, and dozens of originals would have to be changed. So a track that runs over original land is laid onto it: every
triangle of the ground below the track is cut out along the track's edges and drawn again OVER higher, with the track's texture. The
track follows the ground exactly, and no original changes. Where a road lies, the track stops: it ends at the road's edge.
--write takes such tracks (more than OWN of them on original land) out of "add" and keeps them as "draped" in the road settings.
Trees within reach are gone round. Writes analysis/regions/<region>/draped.pickle; pe_road_cut.py packs it with the highways.
"""
from collections import defaultdict
from math import ceil, floor, hypot
from pathlib import Path
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
HALF, OVER, LONG, OWN = 4., .05, 6., .75  # half the width; height over the ground; length of one piece; share on original land
TREE, AWAY = 6.2, 1.5  # a trunk keeps this far from the middle; how far the line moves in one round
REACH, STEEP = 45., .55  # how far a track's end is led on to a road; steeper ground along the track is named
LEVEL = 6.  # ground this far above or below the ground next to it is a bridge or a cellar
PLANT = ("tree", "leaf", "leaves", "bush", "shad", "bark", "fern", "wire", "plant", "branch")


def inside_of(polygon, a, b):
    """The part of a flat polygon [(x, y, ...)] left of the line a to b."""
    out, side = [], lambda p: (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
    for p, q in zip(polygon, polygon[1:]+polygon[:1]):
        s, t = side(p), side(q)
        if s >= 0:
            out.append(p)
        if s*t < 0:
            k = s/(s-t)
            out.append(tuple(v+(w-v)*k for v, w in zip(p, q)))
    return out


def cut_out(triangle, piece):
    """The part of a triangle that lies over a convex piece (corners against the clock), as a polygon with heights."""
    out = [tuple(p[:3]) for p in triangle]
    for a, b in zip(piece, piece[1:]+piece[:1]):
        out = inside_of(out, a, b)
        if len(out) < 3:
            return []
    return out


def rows_of(points, half=HALF, step=LONG):
    """Left and right edge along a line, with the distance run: [(left, right, s)]."""
    from pe_road_net import at, length
    total = length(points)
    n, out = max(1, ceil(total/step)), []
    for k in range(n+1):
        p, u = at(points, total*k/n)
        q, w = at(points, min(total, total*k/n+1.)), at(points, max(0., total*k/n-1.))
        d = q[0][0]-w[0][0], q[0][1]-w[0][1]
        size = hypot(*d) or 1.
        u = (d[0]/size, d[1]/size) if size > .1 else u
        out.append(((p[0]-u[1]*half, p[1]+u[0]*half), (p[0]+u[1]*half, p[1]-u[0]*half), total*k/n))
    return out


def round_trees(points, trunks, room=TREE):
    """The line led round trunks, its ends kept."""
    line = [tuple(p) for p in points]
    for _ in range(12):
        moved = False
        for k in range(1, len(line)-1):
            x, y = line[k]
            t = min(trunks, key=lambda t: hypot(t[0]-x, t[1]-y), default=None)
            if t and (d := hypot(x-t[0], y-t[1])) < room:
                a, b = line[k-1], line[k+1]
                u, v = -(b[1]-a[1]), b[0]-a[0]
                size = hypot(u, v) or 1.
                side = 1 if (x-t[0])*u+(y-t[1])*v >= 0 else -1
                push = min(AWAY, room-d+.2)*side/size
                line[k] = x+u*push, y+v*push
                moved = True
        if not moved:
            break
        line = [line[0], *(((a[0]+4*b[0]+c[0])/6, (a[1]+4*b[1]+c[1])/6) for a, b, c in zip(line, line[1:], line[2:])), line[-1]]
    return line


class Ground:
    """Everything one can drive on along a line: the original and what this project has installed."""
    def __init__(self, points):
        from common import World
        from pe_mend_ground import ours
        from pe_original_ends import roads
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        box = min(xs)-60, min(ys)-60, max(xs)+60, max(ys)+60
        self.world, known, self.cells = World(box), roads(), defaultdict(list)
        seen = set()
        for c in self.world.cells.values():
            for f in c:
                if id(f) not in seen:
                    seen.add(id(f))
                    kind, t = self.world.names[f[4]][1], str(f[3]).lower()
                    if not any(w in t for w in PLANT):
                        self.put(f[:3], "road" if t in known or kind in ("road", "bridge") and "dirt" not in t and "track" not in t else "building" if kind.startswith("building") else "land")
        for t in ours(box):
            self.put(t, "own")
        self.trunks = [(v[2], v[3]) for v in self.world.names.values() if v[1] == "vegetation" and "tree" in v[0]]

    def put(self, t, kind):
        a, b, c = t
        d = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d) < 1e-4:
            return
        row = (tuple(a), tuple(b), tuple(c)) if d > 0 else (tuple(a), tuple(c), tuple(b)), kind
        for i in range(floor(min(p[0] for p in t)/10), floor(max(p[0] for p in t)/10)+1):
            for j in range(floor(min(p[1] for p in t)/10), floor(max(p[1] for p in t)/10)+1):
                self.cells[i, j].append(row)

    def heights(self, x, y):
        """[(height, kind, triangle)] from the top down."""
        out = []
        for t, kind in self.cells.get((floor(x/10), floor(y/10)), ()):
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
            d = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
            u, v = ((x-ax)*(cy-ay)-(cx-ax)*(y-ay))/d, ((bx-ax)*(y-ay)-(x-ax)*(by-ay))/d
            if u >= -1e-6 and v >= -1e-6 and u+v <= 1+1e-6:
                out.append((az+u*(bz-az)+v*(cz-az), kind, t))
        return sorted(out, key=lambda h: -h[0])

    def near(self, x, y, z):
        """The ground next to a height: (height, kind) or None. The top one of those within LEVEL."""
        return next(((h, kind) for h, kind, _ in self.heights(x, y) if abs(h-z) < LEVEL), None)


def drape(points, z, ground, period):
    """(faces, [(x, y, z)] of the middle) of a track laid onto the ground. z: height where it starts."""
    from pe_road_net import at, length
    faces, middle, rows = [], [], rows_of(points)
    for (a, b, s), (c, d, t) in zip(rows, rows[1:]):
        m = (a[0]+b[0]+c[0]+d[0])/4, (a[1]+b[1]+c[1]+d[1])/4
        here = ground.near(*m, z)
        if here is None:
            tops = [h for h in ground.heights(*m) if h[1] != "building"]
            if not tops:
                continue
            here = min(tops, key=lambda h: abs(h[0]-z))[:2]
        z = here[0]
        middle.append((*m, z))
        piece = [b, d, c, a]
        if sum(p[0]*q[1]-q[0]*p[1] for p, q in zip(piece, piece[1:]+piece[:1])) < 0:
            piece.reverse()
        found = {t_ for i in range(floor(min(p[0] for p in piece)/10), floor(max(p[0] for p in piece)/10)+1) for j in range(floor(min(p[1] for p in piece)/10), floor(max(p[1] for p in piece)/10)+1) for t_ in ground.cells.get((i, j), ())}
        ux, uy, long = (c[0]+d[0]-a[0]-b[0])/2, (c[1]+d[1]-a[1]-b[1])/2, t-s
        size = hypot(ux, uy) or 1.
        for triangle, kind in sorted(found):
            if kind in ("road", "building"):
                continue
            part = cut_out(triangle, piece)
            if not part:
                continue
            x, y, h = (sum(p[k] for p in part)/len(part) for k in range(3))
            if abs(h-z) > LEVEL:
                continue
            over = next((q for q in ground.heights(x, y) if q[0]-h < LEVEL), None)
            if over and over[0]-h > .02:  # another ground lies on top there: that one carries the track
                continue
            def uv(p):
                along = ((p[0]-(a[0]+b[0])/2)*ux+(p[1]-(a[1]+b[1])/2)*uy)/size
                across = ((p[0]-(a[0]+b[0])/2)*uy-(p[1]-(a[1]+b[1])/2)*ux)/size
                return across/(2*HALF)+.5, (s+along)/period
            q = lambda v: round(v*128)/128
            part = [(q(x), q(y), q(z_+OVER)) for x, y, z_ in part]
            for k in range(1, len(part)-1):
                tri = part[0], part[k], part[k+1]
                if (tri[1][0]-tri[0][0])*(tri[2][1]-tri[0][1])-(tri[1][1]-tri[0][1])*(tri[2][0]-tri[0][0]) > 1/64:
                    faces.append(dict(p=tri, uv=tuple(uv(p) for p in tri), look="track", lift=(0, 0, 0)))
    return faces, middle


def way_round(points, height, wide=90., step=5., easy=.13, most=.42):
    """A line between the same ends that avoids steep ground, or None. height(x, y): the land there, None where no track can lie.
    It keeps within some width of the old line; a slope of "easy" costs as much as a detour of the same length again."""
    from heapq import heappop, heappush
    from pe_road_net import at, length
    points = [tuple(p[:2]) for p in points]
    spine = [at(points, s)[0] for s in range(0, int(length(points)), 10)]+[points[-1]]
    x0, y0 = points[0][:2]
    place, known = lambda c: (x0+c[0]*step, y0+c[1]*step), {}
    def level(c):
        if c not in known:
            x, y = place(c)
            known[c] = height(x, y) if min(hypot(x-p[0], y-p[1]) for p in spine) <= wide else None
        return known[c]
    start, end = (0, 0), (round((points[-1][0]-x0)/step), round((points[-1][1]-y0)/step))
    if level(start) is None or level(end) is None:
        return None
    ways = [(a, b) for a in range(-2, 3) for b in range(-2, 3) if (abs(a), abs(b)) in ((0, 1), (1, 0), (1, 1), (1, 2), (2, 1))]
    cost, back, todo = {start: 0.}, {}, [(0., start)]
    while todo:
        guess, c = heappop(todo)
        if c == end:
            out = [end]
            while out[-1] in back:
                out.append(back[out[-1]])
            return [tuple(points[0][:2]), *(place(q) for q in out[-2:0:-1]), tuple(points[-1][:2])]
        for a, b in ways:
            q = c[0]+a, c[1]+b
            if (z := level(q)) is None:
                continue
            far = hypot(a, b)*step
            slope = abs(z-known[c])/far
            across = max((abs(w-z)/step for side in ((-b, a), (b, -a)) if (w := level((q[0]+max(-1, min(1, side[0])), q[1]+max(-1, min(1, side[1]))))) is not None), default=0.)
            d = cost[c]+far*(1+(slope/easy)**2+(across/(2*easy))**2)
            if slope <= most and d < cost.get(q, 1e9):
                cost[q], back[q] = d, c
                heappush(todo, (d+hypot(end[0]-q[0], end[1]-q[1])*step, q))
    return None


def on_original(points, ground, step=10.):
    """Share of a line that runs over original land."""
    from pe_road_net import spaced
    spots = spaced(points, step)
    return sum(any(h[1] != "own" for h in ground.heights(x, y)) for x, y in spots)/len(spots)


def led_on(points, z, old_edge, end):
    """The line with its end led on to the edge of the road ahead."""
    if (e := old_edge(*points[end], z)) and 2. < e[0] < REACH:
        q = tuple(map(float, e[1]))
        q = q[0]+e[3][0]*1.5, q[1]+e[3][1]*1.5
        return [q, *points] if end == 0 else [*points, q]
    return points


def lay(job):
    """One track: dict(name, original (share on original land), faces, middle, text, good)."""
    from pe_raised_links import old_edge
    from pe_road_net import simple
    n, l, fresh, period = job
    points = [tuple(p) for p in l["points"]]
    ground = Ground(points)
    if fresh and on_original(points, ground) < OWN:
        return dict(name=n, stays=True)
    points = led_on(led_on(simple(points, .5), l["heights"][0], old_edge, 0), l["heights"][-1], old_edge, -1)
    first = track(n, points, l, ground, period)
    if first["good"]:
        return first
    def land(x, y):
        rows = ground.heights(x, y)
        clear = rows and rows[0][1] != "building" and all(hypot(t[0]-x, t[1]-y) > HALF+1 for t in ground.trunks)
        return rows[0][0] if clear else None
    other = way_round(points, land)
    second = other and track(n, other, l, ground, period)
    return dict(second, text=second["text"]+", led round steep ground") if second and second["good"] else first


def track(n, points, l, ground, period):
    from pe_road_net import length, smooth
    points = smooth(points, 3, 25.)
    points = round_trees([((a[0]+b[0])/2, (a[1]+b[1])/2) for a, b, _ in rows_of(points)], ground.trunks)
    rows, middle = drape(points, l["heights"][0], ground, period)
    steepest = max(((abs(b[2]-a[2])/(hypot(b[0]-a[0], b[1]-a[1]) or 1), a) for a, b in zip(middle, middle[2:])), default=(0, (0, 0)))
    size = sum(abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2 for a, b, c in (f["p"] for f in rows))
    trees = sum(any(hypot(t[0]-x, t[1]-y) < HALF for x, y, _ in middle) for t in ground.trunks)
    text = f"{n}: {length(points):.0f} long, {len(rows)} faces over {100*size/(length(points)*2*HALF):.0f}% of it, steepest {100*steepest[0]:.0f}% at {steepest[1][0]:.0f}, {steepest[1][1]:.0f}, trees on it {trees}"
    return dict(name=n, stays=False, faces=rows, middle=middle, text=text, good=steepest[0] <= STEEP and not trees)


def main(region, write):
    from multiprocessing import Pool
    from pe_road_mesh import LOOKS, use
    from pe_settings import save, settings
    area, net = settings(ROOT, "road_areas")[region], settings(ROOT, "highways")[region+"-highways"]
    use(area.get("looks"))
    old, new = dict(area.get("draped", {})), {n: l for n, l in area["add"].items() if l["type"] == "track"}
    with Pool(4) as pool:
        done = [r for r in pool.imap(lay, [(n, l, n in new, LOOKS["track"][3]) for n, l in sorted((old | new).items())], 1) if not r["stays"]]
    for r in done:
        print(r["text"])
    lines, bad = {r["name"]: (old | new)[r["name"]] for r in done}, [r["name"] for r in done if not r["good"]]
    folder = ROOT/"analysis/regions"/region
    folder.mkdir(parents=True, exist_ok=True)
    (folder/"draped.pickle").write_bytes(pickle.dumps(dict(lines={r["name"]: r["middle"] for r in done}, faces=[f for r in done for f in r["faces"]], half=HALF), 4))
    if write and lines != old:
        area["draped"] = lines
        for n in lines:
            area["add"].pop(n, None)
            area.get("leads", {}).pop(n, None)
            for link in [q for q in net["lines"] if q.startswith("old-"+n.lower()+"-")]:
                del net["lines"][link]
        save(ROOT, "road_areas", region, area)
        save(ROOT, "highways", region+"-highways", net)
    print(len(done), "tracks laid onto original land,", sum(len(r["faces"]) for r in done), "faces;", "too steep or a tree in the way: "+", ".join(bad) if bad else "all of them can be driven")
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], "--write" in sys.argv))
