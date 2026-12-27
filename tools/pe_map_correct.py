"""Correct the pause map picture where its blocks are drawn off their true place.

The shift is measured along the original roads (data/road-network/map_shift_points.pickle). Land we built from the map
keeps its place. Between the two the shift fades evenly. Writes new 256x256 DXT1 images for the tiles that change to
analysis/map_correction/tiles.pickle. It never touches the game.
"""
from collections import defaultdict
from functools import lru_cache
from math import floor, hypot
from multiprocessing import Pool
from pathlib import Path
from random import Random
from struct import pack
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
OUT = ROOT/"analysis/map_correction"
DATA = ROOT/"data/road-network"
CELL = 62.5
BOX = (2000, -1500, 19000, 13500)
NX, NY = int((BOX[2]-BOX[0])/CELL)+1, int((BOX[3]-BOX[1])/CELL)+1
LEAST = 12  # smaller shifts are under a road's width and stay
PX = .512
FADE = 3.  # our land is held still from this many shifts away from a road that moves


def controls(points):
    """[(x, y, dx, dy)]: the shift where a road says it is needed, and none where the map already fits."""
    found = []
    for x, y, u, v, fit, zero in points:
        if fit > .6:
            found.append((x, y, u, v) if hypot(u, v) >= LEAST and fit-zero > .12 else (x, y, 0, 0))
    cells = defaultdict(list)
    for q in found:
        cells[floor(q[0]/300), floor(q[1]/300)].append(q)
    kept = []
    for q in found:  # a point that disagrees with most of its neighbours is a wrong match
        i, j = floor(q[0]/300), floor(q[1]/300)
        near = [r for a in (-1, 0, 1) for b in (-1, 0, 1) for r in cells.get((i+a, j+b), ()) if hypot(r[0]-q[0], r[1]-q[1]) < 300]
        same = sum(hypot(r[2]-q[2], r[3]-q[3]) < 14 for r in near)
        if len(near) >= 4 and same >= .5*len(near):
            kept.append(q)
    return kept


def solve(points, land, rounds=(400, 200, 120), fade=FADE):
    """The shift on a grid: fixed near the points and on our own land, as even as possible elsewhere."""
    fixed = {}
    sums = defaultdict(lambda: [0, 0, 0])
    for x, y, u, v in points:
        k = round((x-BOX[0])/CELL), round((y-BOX[1])/CELL)
        if 0 < k[0] < NX-1 and 0 < k[1] < NY-1:
            s = sums[k]
            s[0] += u; s[1] += v; s[2] += 1
    for k, s in sums.items():
        fixed[k] = s[0]/s[2], s[1]/s[2]
    clear = set()  # no hold close to a road that moves, or the picture would fold
    for (i, j), (u, v) in list(fixed.items()):
        r = fade*hypot(u, v)/CELL
        if r > .5:
            for a in range(-int(r)-1, int(r)+2):
                for b in range(-int(r)-1, int(r)+2):
                    if hypot(a, b) <= r:
                        clear.add((i+a, j+b))
    for i, j in land:
        k = round((i*CELL-BOX[0])/CELL), round((j*CELL-BOX[1])/CELL)
        if 0 < k[0] < NX-1 and 0 < k[1] < NY-1 and k not in clear and k not in fixed:
            fixed[k] = 0, 0
    value = None
    for level, n in zip((4, 2, 1), rounds):
        w, h = (NX-1)//level+1, (NY-1)//level+1
        hold = defaultdict(list)
        for (i, j), d in fixed.items():
            hold[round(i/level), round(j/level)].append(d)
        hold = {k: (sum(a for a, _ in d)/len(d), sum(b for _, b in d)/len(d)) for k, d in hold.items()}
        out = []
        for c in (0, 1):
            g = [[0.]*w for _ in range(h)] if value is None else [[value[c][min(j//2, len(value[c])-1)][min(i//2, len(value[c][0])-1)] for i in range(w)] for j in range(h)]
            free = []
            for j in range(h):
                for i in range(w):
                    if (i, j) in hold:
                        g[j][i] = hold[i, j][c]
                    elif 0 < i < w-1 and 0 < j < h-1:
                        free.append((i, j))
                    else:
                        g[j][i] = 0.
            for _ in range(n):
                for i, j in free:
                    r = g[j]
                    r[i] += 1.8*((r[i-1]+r[i+1]+g[j-1][i]+g[j+1][i])*.25-r[i])
            out.append(g)
        value = out
    return value


def at(field, x, y):
    a, b = (x-BOX[0])/CELL, (y-BOX[1])/CELL
    i, j = floor(a), floor(b)
    if not (0 <= i < NX-1 and 0 <= j < NY-1):
        return 0., 0.
    a, b = a-i, b-j
    out = []
    for g in field:
        r, s = g[j], g[j+1]
        out.append((r[i]*(1-a)+r[i+1]*a)*(1-b)+(s[i]*(1-a)+s[i+1]*a)*b)
    size = hypot(*out)
    k = 0 if size < 2 else min(1, (size-2)/4)  # leave the picture alone where the shift is under a pixel
    return out[0]*k, out[1]*k


def encode(block):
    """One 4x4 block of colours as DXT1 without transparency."""
    if len(set(block)) == 1:
        lo = hi = block[0]
    else:
        spread = max(range(3), key=lambda c: max(p[c] for p in block)-min(p[c] for p in block))
        mean = [sum(p[c] for p in block)/16 for c in range(3)]
        axis = [sum((p[c]-mean[c])*(p[spread]-mean[spread]) for p in block) for c in range(3)]
        ranked = sorted(block, key=lambda p: p[0]*axis[0]+p[1]*axis[1]+p[2]*axis[2])
        lo, hi = ranked[0], ranked[-1]
    pack565 = lambda p: (round(p[0]*31/255) << 11) | (round(p[1]*63/255) << 5) | round(p[2]*31/255)
    a, b = pack565(hi), pack565(lo)
    if a < b:
        a, b = b, a
    if a == b:
        return pack("<HHI", a, b, 0)
    from pe_world_radar import palette
    colours, bits = palette(a, b), 0
    for n, p in enumerate(block):
        bits |= min(range(4), key=lambda k: sum((x-y)**2 for x, y in zip(colours[k], p))) << 2*n
    return pack("<HHI", a, b, bits)


_field = None


def render(job):
    """New image of one tile, or None when nothing in it moves."""
    global _field
    number, path = job
    import mapcrop
    mapcrop.ORIGINAL = True  # always start from the picture as it shipped
    tile = mapcrop.tile
    if _field is None:
        _field = pickle.loads(Path(path).read_bytes())
    ti, tj = number % 96, number//96
    x0, y1 = ti*500-24000, 24000-tj*500
    spots = [[at(_field, x0+i/PX, y1-j/PX) for i in range(0, 257, 16)] for j in range(0, 257, 16)]
    if all(d == (0, 0) for r in spots for d in r):
        return number, None
    def old(u, v):
        return tile(u >> 8, v >> 8)[v & 255][u & 255]
    rows = []
    for j in range(256):
        b, fb = j//16, j % 16/16
        r, s = spots[b], spots[b+1]
        row = []
        for i in range(256):
            a, fa = i//16, i % 16/16
            dx, dy = ((r[a][c]*(1-fa)+r[a+1][c]*fa)*(1-fb)+(s[a][c]*(1-fa)+s[a+1][c]*fa)*fb for c in (0, 1))
            u, v = ti*256+i-dx*PX, tj*256+j+dy*PX
            p, q = floor(u), floor(v)
            u, v = u-p, v-q
            c = old(p, q), old(p+1, q), old(p, q+1), old(p+1, q+1)
            row.append(c[0] if c[0] == c[1] == c[2] == c[3] else tuple(round((c[0][k]*(1-u)+c[1][k]*u)*(1-v)+(c[2][k]*(1-u)+c[3][k]*u)*v) for k in range(3)))
        rows.append(row)
    return number, b"".join(encode(rows[y][x:x+4]+rows[y+1][x:x+4]+rows[y+2][x:x+4]+rows[y+3][x:x+4]) for y in range(0, 256, 4) for x in range(0, 256, 4))


def held_back(job):
    test, points, land = job
    field = solve(points, land)
    return [hypot(*(a-b for a, b in zip(at(field, x, y), (u, v)))) for x, y, u, v in test]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    points = controls(pickle.loads((DATA/"map_shift_points.pickle").read_bytes()))
    land = pickle.loads((DATA/"map_own_land.pickle").read_bytes())
    groups = defaultdict(list)
    for q in points:  # hold back whole neighbourhoods, not single points beside their twins
        groups[floor(q[0]/250), floor(q[1]/250)].append(q)
    names = sorted(groups)
    Random(3).shuffle(names)
    out = set(names[:len(names)//5])
    with Pool(12) as pool:
        test = pool.apply_async(held_back, (([q for k in out for q in groups[k]], [q for k in names if k not in out for q in groups[k]], land),))
        field = solve(points, land)
        path = OUT/"field.pickle"
        path.write_bytes(pickle.dumps(field))
        steep = max(hypot(g[j][i+1]-g[j][i], g[j+1][i]-g[j][i])/CELL for g in field for j in range(NY-1) for i in range(NX-1))
        kept = [hypot(*at(field, i*CELL, j*CELL)) for i, j in land]
        jobs = [((23999-y)//500*96+(x+24000)//500, str(path)) for x in range(BOX[0], BOX[2], 500) for y in range(BOX[1]+1, BOX[3], 500)]
        tiles = {n: d for n, d in pool.imap_unordered(render, jobs, chunksize=6) if d}
        errors = test.get()
    moved = [e for e, q in zip(errors, [q for k in out for q in groups[k]]) if q[2] or q[3]]
    (OUT/"tiles.pickle").write_bytes(pickle.dumps(tiles))
    middle = lambda v: sorted(v)[len(v)//2]
    report = dict(road_points=len(points), moved=sum(bool(q[2] or q[3]) for q in points), tiles_changed=len(tiles), steepest_blend=round(steep, 2),
                  own_land_cells=len(land), own_land_moved_over_6=sum(k > 6 for k in kept), own_land_most=round(max(kept)),
                  held_back=dict(points=len(errors), middle=round(middle(errors), 1), within_12=round(sum(e < 12 for e in errors)/len(errors), 3), of_moved_middle=round(middle(moved), 1), of_moved_within_12=round(sum(e < 12 for e in moved)/len(moved), 3)))
    (OUT/"report.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
