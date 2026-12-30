"""The sea between the kept land and the regions that wait (the owner's decision of 2026-12-30): pe_sea_border.py

Everything beyond the edge (EDGE in pe_map_regions.py) keeps what stands there, but water separates it from the rest of the map.
A channel of WIDTH runs close to the edge, where it takes the least land, the fewest buildings and the fewest standing roads; most of
it is river or bay already. Roads and rails over it end at the shore. Afterwards it checks that no land joins the two sides and that
every kept town still hangs on the road network. This only works out the plan (analysis/latest_map/sea.json); nothing in the game changes.
"""
from collections import defaultdict
from functools import lru_cache
from heapq import heappop, heappush
from math import cos, floor, hypot, pi, sin
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
import pe_map_regions as areas  # noqa: E402
OUT = ROOT/"analysis/latest_map/sea.json"
WIDTH, CELL, ASIDE = 300., 40, 480.  # of open water between the shores; the search grid; how far from the edge the channel may lie
AHEAD = 60.  # a line ends so far before the shore


@lru_cache(None)
def store():
    import mapcrop
    import pe_latest_map as latest
    raster, number = mapcrop.store()
    for k, v in latest.tiles().items():
        raster[k], number[k] = v, k
    mapcrop.tile.cache_clear()
    return lru_cache(None)(mapcrop.tile), latest


def wet(x, y):
    tile, latest = store()
    u, v = map(int, latest.flat(x, y))
    r, g, b = tile(u >> 8, v >> 8)[v & 255][u & 255][:3]
    return b > r+30 and b > g+14


def pieces(line, step):
    for a, b in zip(line, line[1:]):
        n = max(1, round(hypot(b[0]-a[0], b[1]-a[1])/step))
        for k in range(n):
            yield a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n
    yield tuple(line[-1][:2])


def course(stand, houses):
    """The middle of the channel: the cheapest way from the western to the eastern sea, close to the edge."""
    cell = lambda x, y: (round(x/CELL), round(y/CELL))
    n = int(ASIDE//CELL)
    free = {(i+a, j+b) for i, j in (cell(x, y) for x, y in pieces(areas.EDGE, CELL)) for a in range(-n, n+1) for b in range(-n, n+1) if a*a+b*b <= n*n}
    price = defaultdict(float)
    r = int(WIDTH/2//CELL)+1
    for x, y in houses:
        i, j = cell(x, y)
        for a in range(-r, r+1):
            for b in range(-r, r+1):
                if hypot((i+a)*CELL-x, (j+b)*CELL-y) < WIDTH/2+25:
                    price[i+a, j+b] += 30
    for kind, _, p in stand:
        for q in {cell(x, y) for x, y in pieces(p, 20)}:
            price[q] += (25, 25, 25, 10, 10, 2, 5)[kind]
    ring = [(0, 0)]+[(d*cos(k*pi/4), d*sin(k*pi/4)) for d in (WIDTH/4, WIDTH/2) for k in range(8)]
    @lru_cache(None)
    def cost(q):
        return 1+8*sum(not wet(q[0]*CELL+u, q[1]*CELL+v) for u, v in ring)/len(ring)+price.get(q, 0)
    start, end = cell(*areas.EDGE[0]), cell(*areas.EDGE[-1])
    best, came, todo = {start: 0.}, {}, [(0., start)]
    while todo:
        d, q = heappop(todo)
        if q == end:
            break
        if d > best[q]:
            continue
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                m = q[0]+a, q[1]+b
                if (a or b) and m in free and d+cost(m)*hypot(a, b) < best.get(m, 1e18):
                    best[m], came[m] = d+cost(m)*hypot(a, b), q
                    heappush(todo, (best[m], m))
    way = [end]
    while way[-1] != start:
        way.append(came[way[-1]])
    way = [(x*CELL, y*CELL) for x, y in way[::-1]]
    for _ in range(6):  # a natural line instead of steps
        way = [way[0]]+[tuple((a[k]+2*b[k]+c[k])/4 for k in (0, 1)) for a, b, c in zip(way, way[1:], way[2:])]+[way[-1]]
    return way[::2]+[way[-1]]


def beyond(x, y, way):
    """Whether a place lies on the side that waits."""
    ring, inside = [*way, (30000, way[-1][1]), (30000, 30000), (-30000, 30000), (-30000, way[0][1])], False
    for (ax, ay), (bx, by) in zip(ring, ring[1:]+ring[:1]):
        if (ay > y) != (by > y) and x < (bx-ax)*(y-ay)/(by-ay)+ax:
            inside = not inside
    return inside


class Sea:
    def __init__(self, way):
        self.way, self.at = way, defaultdict(list)
        for x, y in pieces(way, 15):
            self.at[floor(x/400), floor(y/400)].append((x, y))

    def far(self, x, y):
        """How far from the middle of the channel, up to 400."""
        i, j = floor(x/400), floor(y/400)
        return min((hypot(u-x, v-y) for a in (-1, 0, 1) for b in (-1, 0, 1) for u, v in self.at.get((i+a, j+b), ())), default=400.)

    def split(self, p, ahead=AHEAD):
        """The pieces of a line that lie outside the channel."""
        out, now = [], []
        for q in pieces(p, 10):
            if self.far(*q) > WIDTH/2+ahead:
                now.append((round(q[0], 1), round(q[1], 1)))
            elif now:
                out.append(now)
                now = []
        out += [now] if now else []
        return [q for q in out if len(q) > 3]


def joined(sea):
    """Pairs of places on both sides that dry land still joins; none when the sea is closed."""
    size, dry = 20, {}
    def land(i, j):
        if (i, j) not in dry:
            x, y = (i+.5)*size, (j+.5)*size
            dry[i, j] = 0 if sea.far(x, y) < WIDTH/2 or wet(x, y) else 1
        return dry[i, j]
    near = {(floor(x/size)+a, floor(y/size)+b) for x, y in pieces(sea.way, 100) for a in range(-15, 16) for b in range(-15, 16)}
    seen, bad = set(), []
    for q in near:
        if q in seen or not land(*q):
            continue
        part, sides = [q], set()
        seen.add(q)
        for i, j in part:
            sides.add(beyond((i+.5)*size, (j+.5)*size, sea.way))
            for m in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                if m in near and m not in seen and land(*m):
                    seen.add(m)
                    part.append(m)
        if len(sides) > 1:
            bad.append(((q[0]+.5)*size, (q[1]+.5)*size, len(part)))
    return bad


def networks(stand, sea):
    """Kept towns and the road network each hangs on once the sea is there: {town: (network, its length in km)}."""
    import pe_layout_trim as layout
    plan = json.loads((ROOT/"analysis/latest_map/trim.json").read_text("utf-8"))["stay"]
    lines = [[k, n, p] for k, n, q in [*stand, *(r[:3] for r in plan)] if k < 5 for p in sea.split(q, 0) if len(p) > 1 and not beyond(*p[len(p)//2], sea.way)]
    lines = [[k, n, p[::4]+([p[-1]] if (len(p)-1) % 4 else [])] for k, n, p in lines]
    nets = layout.trim(lines, [], [], [])[3]
    out = {}
    for town in json.loads((ROOT/"config/map_names.json").read_text("utf-8"))["names"]:
        x, y = town["at"]
        if not beyond(x, y, sea.way):
            near = defaultdict(float)
            for p, g in nets["edges"]:
                if any(hypot(u-x, v-y) < 900 for u, v in p):
                    near[g] = nets["size"][g]
            g = max(near, key=near.get, default=None)
            out[town["name"]] = (g, round(near[g]/1000, 1) if g is not None else 0)
    return out


def build(report=print):
    import gzip
    import pe_latest_map as latest
    _, stand, _ = latest.survey()
    things = json.loads(gzip.decompress((latest.STORE/"things.json.gz").read_bytes()))["rows"]
    houses = [((r[4]+r[8])/2, (r[5]+r[9])/2) for r in things if r[1] < 2]
    way = course(stand, houses)
    sea = Sea(way)
    side = lambda p: beyond(*p[len(p)//2], way)
    cutoff = [[k, name, [q for q in sea.split(p)]] for k, name, p in stand if any(sea.far(*q) < WIDTH/2 for q in pieces(p, 20))]
    crossing = [c for c in cutoff if len({side(q) for q in c[2]}) > 1]
    lost = [h for h in houses if sea.far(*h) < WIDTH/2+15]
    dug = sum(not wet(x, y) for x, y in ((i*20+10, j*20+10) for i, j in {(floor(x/20)+a, floor(y/20)+b) for x, y in pieces(way, 20) for a in range(-8, 9) for b in range(-8, 9)}) if sea.far(x, y) < WIDTH/2)*400
    shore = []  # sand along the new banks only
    for s in (1, -1):
        now = []
        pts = list(pieces(way, 20))
        for a, b in zip(pts, pts[1:]):
            d = hypot(b[0]-a[0], b[1]-a[1]) or 1
            q = a[0]-(b[1]-a[1])/d*s*(WIDTH/2+6), a[1]+(b[0]-a[0])/d*s*(WIDTH/2+6)
            if not wet(*q) and sea.far(*q) > WIDTH/2-2:
                now.append((round(q[0]), round(q[1])))
            else:
                shore += [now] if len(now) > 2 else []
                now = []
        shore += [now] if len(now) > 2 else []
    made = dict(about="The sea between the kept land and the regions that wait, by tools/pe_sea_border.py", width=WIDTH, way=[(round(x), round(y)) for x, y in way], shore=shore, cut=cutoff, dug_km2=round(dug/1e6, 2), buildings=[(round(x), round(y)) for x, y in lost])
    OUT.write_text(json.dumps(made), "utf-8")
    report(f"channel {sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(way, way[1:]))/1000:.1f} km, {WIDTH:.0f} wide; land to dig {dug/1e6:.2f} km2; {len(lost)} buildings in it {made['buildings']}")
    report("lines over it: "+", ".join(f"{latest.KINDS[k]} {n} {[round(v) for v in p[0][-1]] if p else ''}" for k, n, p in crossing))
    report(f"land that still joins both sides: {joined(sea) or 'none'}; both ends in the open sea: {all(wet(x, way[k][1]) for k, xs in ((0, range(-23900, -4300, 100)), (-1, range(20700, 23900, 100))) for x in xs)}")
    nets = networks(stand, sea)
    main = max(nets.values(), key=lambda v: v[1])[0]
    report(f"{sum(g == main for g, _ in nets.values())} of {len(nets)} kept towns on one road network; others: "+(", ".join(f"{n} {km} km" for n, (g, km) in nets.items() if g != main) or "none"))
    return made


if __name__ == "__main__":
    build()
