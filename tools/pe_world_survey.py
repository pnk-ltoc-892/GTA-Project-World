"""Survey the whole pause map: finished land, missing land and the edges to grow from.

Ground is recognised by shape (pe_region_surfaces), not by the index's categories.
Reads only. Writes world.json and world.png to analysis/region_boundaries.
"""
from argparse import ArgumentParser
from collections import Counter, deque
from math import ceil, floor
from multiprocessing import Pool
from pathlib import Path
from time import time
import json
import pickle
import sqlite3

from pe_landmass_atlas import inferred_water
from pe_region_surfaces import finished_faces, index, upward
from pe_simple_png import png
from pe_world_radar import RadarGrid, sample

ROOT = Path(__file__).resolve().parents[1]
CELL, HALF, PARTS = 62.5, 24000, 4  # each cell is checked at 4 x 4 points
STEP = CELL/PARTS
SEABED = -2.  # lower surfaces under mapped land are seabed, not finished land
BLOCK = 2000


def cover(box):
    """Sample points of one block with finished ground: {(i, j): height}."""
    x0, y0, x1, y1 = box
    models, failed = finished_faces(ROOT, box)
    tops = {}
    for _, _, _, faces in models:
        for f in faces:
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = f
            i0, i1 = ceil(max(x0, min(ax, bx, cx))/STEP-.5), floor(min(x1-.01, max(ax, bx, cx))/STEP-.5)
            j0, j1 = ceil(max(y0, min(ay, by, cy))/STEP-.5), floor(min(y1-.01, max(ay, by, cy))/STEP-.5)
            if i0 > i1 or j0 > j1 or not upward(f):
                continue
            d = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
            for i in range(i0, i1+1):
                for j in range(j0, j1+1):
                    x, y = (i+.5)*STEP, (j+.5)*STEP
                    u, v = ((x-ax)*(cy-ay)-(cx-ax)*(y-ay))/d, ((bx-ax)*(y-ay)-(x-ax)*(by-ay))/d
                    if u >= -1e-6 and v >= -1e-6 and u+v <= 1.000001:
                        z = az+u*(bz-az)+v*(cz-az)
                        if z > tops.get((i, j), SEABED):
                            tops[i, j] = z
    return tops, len(models), [f[0] for f in failed]


def around(k):
    return (k[0]+1, k[1]), (k[0]-1, k[1]), (k[0], k[1]+1), (k[0], k[1]-1)


def pieces(cells):
    todo, found = set(cells), []
    while todo:
        queue = [todo.pop()]
        for k in queue:
            for n in around(k):
                if n in todo:
                    todo.remove(n)
                    queue.append(n)
        found.append(queue)
    return sorted(found, key=len, reverse=True)


def survey(workers):
    db = index(ROOT)
    blocks = [(x, y, x+BLOCK, y+BLOCK) for x in range(-HALF, HALF, BLOCK) for y in range(-HALF, HALF, BLOCK)]
    tops, models, failed = {}, 0, set()
    with Pool(workers) as pool:
        for part, n, bad in pool.imap_unordered(cover, blocks):
            tops.update(part)
            models = models+n
            failed.update(bad)
    solid = set(tops)
    # Buildings, and ground models this reader cannot open but the game can, count by their footprint.
    for pid, kind, x0, y0, x1, y1 in db.execute("""select p.id,p.category,s.minx,s.miny,s.maxx,s.maxy from placement p join placement_spatial s on s.id=p.id
            where p.interior=0 and p.is_lod=0 and s.maxx-s.minx<900 and s.maxy-s.miny<900""").fetchall():
        if pid not in failed and (kind != "building" or max(x1-x0, y1-y0) > 400):
            continue
        for i in range(ceil(x0/STEP-.5), floor(x1/STEP-.5)+1):
            for j in range(ceil(y0/STEP-.5), floor(y1/STEP-.5)+1):
                solid.add((i, j))
    ours = set()
    for name in json.loads((ROOT/"config/regions.json").read_text("utf-8")):
        folder = ROOT/"analysis/regions"/name
        for path in [folder/"plan.pickle"]*(folder/"plan.pickle").exists()+sorted(folder.glob("plans/*/plan.pickle")):
            plan = pickle.loads(path.read_bytes())
            (ox, oy), s, land = plan["origin"], plan["step"], set(plan["land"])
            xs, ys = [k[0] for k in land], [k[1] for k in land]
            for i in range(floor((ox+min(xs)*s)/STEP), ceil((ox+max(xs)*s)/STEP)+1):
                for j in range(floor((oy+min(ys)*s)/STEP), ceil((oy+max(ys)*s)/STEP)+1):
                    if (round(((i+.5)*STEP-ox)/s), round(((j+.5)*STEP-oy)/s)) in land:
                        ours.add((i, j))
    grid = RadarGrid(48000, 96)
    rasters = dict(db.execute("select digest,payload from radar_raster"))
    tile = dict(db.execute("select tile,digest from radar_tile"))
    def color(x, y):
        t, u, v = grid.world_to_tile(x, y)
        return tuple(sample(rasters[tile[t]], min(255, int(u*256)), min(255, int(v*256))))[:3]
    count, share = Counter(), Counter()
    for (i, j) in solid | ours:
        count[floor(i/PARTS), floor(j/PARTS)] += 1
    for (i, j) in ours:
        share[floor(i/PARTS), floor(j/PARTS)] += 1
    built = {k for k, n in count.items() if n*2 >= PARTS*PARTS}
    n = round(HALF/CELL)
    land, look = set(), {}
    for i in range(-n, n):
        for j in range(-n, n):
            seen = [color((i+a)*CELL, (j+b)*CELL) for a in (.2, .5, .8) for b in (.2, .5, .8)]
            look[i, j] = seen[4]
            if sum(not inferred_water(c) for c in seen) >= 5:
                land.add((i, j))
    # Heights of finished cells, for describing the edges a region would join.
    height = {}
    for (i, j), z in tops.items():
        height.setdefault((floor(i/PARTS), floor(j/PARTS)), []).append(z)
    height = {k: sorted(v)[len(v)//2] for k, v in height.items()}
    return dict(models=models, failed=len(failed), built=built, ours={k for k, m in share.items() if m*2 >= PARTS*PARTS}, land=land, look=look, height=height)


def report(world, started):
    area = lambda cells: round(len(cells)*CELL*CELL/1e6, 2)
    missing = world["land"]-world["built"]
    groups = pieces(missing)
    specks = [g for g in groups if len(g) < 16]
    core = set().union(*(g for g in pieces(world["built"]) if len(g) >= 64))
    edge = {k for k in core if any(n in missing for n in around(k))}
    far = {k: 0 for k in edge}
    queue = deque(sorted(edge))
    while queue:
        k = queue.popleft()
        for n in around(k):
            if n in missing and n not in far:
                far[n] = far[k]+1
                queue.append(n)
    gaps = []
    for g in groups:
        if len(g) < 64:
            break
        cells = set(g)
        sides = [n for k in g for n in around(k) if n not in cells]
        joins = [n for n in sides if n in core]
        z = sorted(world["height"][k] for k in joins if k in world["height"])
        gaps.append(dict(area=area(g), box=[min(k[0] for k in g)*CELL, min(k[1] for k in g)*CELL, (max(k[0] for k in g)+1)*CELL, (max(k[1] for k in g)+1)*CELL],
                         joined=round(len(joins)/len(sides), 2), reach=round(max(far.get(k, 0) for k in g)*CELL),
                         edge_height=[round(z[len(z)*t//100]) for t in (10, 50, 90)] if z else [], cells=sorted(g)))
    out = ROOT/"analysis/region_boundaries"
    near = {k for k in missing if far.get(k, 999)*CELL <= 1000}
    summary = dict(ground_models=world["models"], counted_by_footprint=world["failed"], mapped_land=area(world["land"]), finished=area(world["land"] & world["built"]),
                   argal_included=area(world["ours"]), missing=area(missing), specks=dict(area=area([k for g in specks for k in g]), count=len(specks)),
                   within_1000_of_finished=area(near))
    (out/"world.json").write_text(json.dumps(dict(summary=summary, cell=CELL, built=sorted(world["built"]), edge=sorted(edge),
        missing=[[*k, far.get(k, -1)] for k in sorted(missing)], height=[[*k, round(z, 1)] for k, z in sorted(world["height"].items())], gaps=gaps)), "utf-8")
    xs, ys = [k[0] for k in world["land"]], [k[1] for k in world["land"]]
    ramp = ((250, (255, 214, 90)), (500, (255, 160, 60)), (1000, (235, 100, 60)), (2000, (190, 60, 90)), (1e9, (120, 50, 120)))
    rows = []
    for j in range(max(ys)+4, min(ys)-5, -1):
        row = bytearray()
        for i in range(min(xs)-4, max(xs)+5):
            k = i, j
            c = (255, 255, 255) if k in edge else (70, 190, 110) if k in world["ours"] else tuple(v//2+35 for v in world["look"].get(k, (0, 0, 0))) if k in world["built"] \
                else next(c for d, c in ramp if far.get(k, 999)*CELL <= d) if k in missing else (28, 48, 78)
            row += bytes(c)*3
        rows += [row]*3
    png(out/"world.png", rows)
    print(json.dumps(summary))
    for g in gaps[:25]:
        print({k: v for k, v in g.items() if k != "cells"})
    print("image left", (min(xs)-4)*CELL, "top", (max(ys)+5)*CELL, "units per pixel", round(CELL/3, 2), "seconds", round(time()-started))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=8)
    begun = time()
    report(survey(parser.parse_args().workers), begun)
