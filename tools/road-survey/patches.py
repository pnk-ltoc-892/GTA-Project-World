"""Brown areas of the pause map that are not lines: dirt patches and wide off-road bands. Writes cache/patches.pickle.

Everything brown is either a traced track or part of a patch here, except hair-thin shading.
Narrow dark brown strips are kept apart: they are bridges, given as their two ends.
Each patch: dict(at, area, width, long, holes, ring, points): points are sample places for comparing with the game.
"""
from collections import defaultdict
from math import dist, floor
from multiprocessing import Pool

from common import cached
from mapcrop import PX, tile
from missing import TITLE, table
from trace_map import AREA, dusk, lines, olive, slim, sort, wood

CELL = 2  # map pixels, about 4 units


def work(job):
    """Brown cells of one tile that no track line covers."""
    (i, j), taken = job
    brown, dark = set(), set()
    for v, row in enumerate(tile(i, j)):
        brown |= {(u, v) for u, c in enumerate(row) if sort(c) == "track" or not sort(c) and not wood(c) and (olive(c) or dusk(c))}
        dark |= {(u, v) for u, c in enumerate(row) if wood(c)}
    if not brown and not dark:
        return [], []
    wide = brown-slim(set(brown), 9)
    thin = slim(set(dark), 5)
    left = {p for p in brown if p in wide or p not in taken} | dark-thin  # a narrow dark strip is a bridge
    cells = defaultdict(int)
    for u, v in left:
        cells[(u+256*i)//CELL, (v+256*j)//CELL] += 1
    return [k for k, n in cells.items() if n >= 2], [(u+256*i, v+256*j) for u, v in thin]


def outline(cells):
    """Longest border loop of a set of cells, as corner points."""
    edges = {}
    for x, y in cells:
        for a, b, side in (((x, y), (x+1, y), (x, y-1)), ((x+1, y), (x+1, y+1), (x+1, y)), ((x+1, y+1), (x, y+1), (x, y+1)), ((x, y+1), (x, y), (x-1, y))):
            if side not in cells:
                edges.setdefault(a, []).append(b)
    loops = []
    while edges:
        start = next(iter(edges))
        loop, at = [start], start
        while at in edges:
            to = edges[at].pop()
            if not edges[at]:
                del edges[at]
            loop.append(to)
            at = to
            if at == start:
                break
        loops.append(loop)
    return sorted(loops, key=len, reverse=True)


def make():
    ls = lines()
    taken = defaultdict(set)
    for r in table():
        if ls[r["line"]][0] != "track":
            continue
        u, v = (r["x"]+24000)*PX, (24000-r["y"])*PX  # the band a track line covers, a little wider than drawn
        reach = int(min(13, r["width"]*PX/2+2))
        for s in range(-4, 5):
            for o in range(-reach, reach+1):
                for e in (0, .5):
                    a, b = floor(u+r["dx"]*s-(-r["dy"])*(o+e)*-1), floor(v-r["dy"]*s+r["dx"]*(o+e))
                    taken[a >> 8, b >> 8].add((a & 255, b & 255))
    x0, y0, x1, y1 = AREA
    jobs = [((i, j), taken.get((i, j), set())) for i in range(int((x0+24000)//500), int((x1+24000)//500)+1) for j in range(int((24000-y1)//500), int((24000-y0)//500)+1)]
    cells, dark = set(), set()
    with Pool(13) as pool:
        for part in pool.imap_unordered(work, jobs, chunksize=12):
            cells.update(part[0])
            dark.update(part[1])
    bridges = []
    while dark:
        group = [dark.pop()]
        for u, v in group:
            for q in [(u+a, v+b) for a in (-1, 0, 1) for b in (-1, 0, 1)]:
                if q in dark:
                    dark.remove(q)
                    group.append(q)
        if len(group) >= 8:
            a = max(group, key=lambda q: dist(q, group[0]))
            b = max(group, key=lambda q: dist(q, a))
            long = dist(a, b)/PX
            if 16 <= long <= 260 and len(group)/PX/PX/long < 26:
                bridges.append([(u/PX-24000, 24000-v/PX) for u, v in (a, b)])
    out, size = [], CELL/PX
    while cells:
        queue = [cells.pop()]
        for x, y in queue:
            for q in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                if q in cells:
                    cells.remove(q)
                    queue.append(q)
        area = len(queue)*size*size
        if area < 350:
            continue
        group = set(queue)
        world = lambda p: (p[0]*size-24000, 24000-p[1]*size)
        loops = outline(group)
        rim = sum(len(q)-1 for q in loops)*size*.8  # a stepped border is longer than the smooth one
        width = 2*area/rim
        mid = world(sorted(queue)[len(queue)//2])
        if width < 4.5 or TITLE[0] < mid[0] < TITLE[2] and TITLE[1] < mid[1] < TITLE[3]:
            continue
        inside = sorted(p for p in queue if all((p[0]+a, p[1]+b) in group for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))) or sorted(queue)
        step = max(1, len(inside)//150)
        out.append(dict(at=min((world((x+.5, y+.5)) for x, y in inside[::step]), key=lambda p: dist(p, mid)), area=round(area), width=round(width, 1), long=round(rim/2),
                        loops=[[world(p) for p in q] for q in loops if len(q) > 12 or q is loops[0]], points=[world((x+.5, y+.5)) for x, y in inside[::step]]))
    return sorted(out, key=lambda p: -p["area"]), sorted(bridges)


def patches():
    return cached("patches.pickle", make)[0]


def strips():
    return cached("patches.pickle", make)[1]


if __name__ == "__main__":
    p = patches()
    print(len(p), "patches,", round(sum(q["area"] for q in p)/1e6, 2), "km2; long bands", sum(q["long"] > 5*q["width"] for q in p), "; largest", [(round(q["at"][0]), round(q["at"][1]), q["area"], q["width"]) for q in p[:6]])
