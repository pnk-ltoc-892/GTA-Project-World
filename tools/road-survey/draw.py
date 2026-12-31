"""Shaded top views and cross-sections of places: draw.py name x,y,size ... Writes data/road-network/pictures/examples/<name>.png."""
from math import floor
from multiprocessing import Pool
import sys

from classes import kind, tally
from common import ROOT, World, cached, network
from pe_simple_png import png

COLOR = dict(road=(70, 70, 76), track=(176, 126, 70), rail=(20, 20, 20), walk=(200, 196, 186), natural=(108, 150, 84), shadow=(84, 104, 84), hard=(170, 160, 150), other=(150, 140, 176))
OUT = ROOT/"data/road-network/pictures/examples"
N = 330


def panel(job):
    """The surface seen from above, coloured by kind and shaded by height."""
    x, y, size, votes = job
    s = size/N
    world = World((x-size/2-5, y-size/2-5, x+size/2+5, y+size/2+5), size=6)
    memo, z, k = {}, [], []
    for r in range(N):
        zr, kr = [], []
        for c in range(N):
            hits = [h for h in world.at(x-size/2+(c+.5)*s, y+size/2-(r+.5)*s) if h[3] > 0 and h[0] < 900]
            solid = [h for h in hits if world.names[h[2]][1] != "vegetation"]
            # Many ground sheets are filed under vegetation; use them where nothing else is drawn.
            hits = solid or hits
            if hits:
                h = max(hits, key=lambda q: q[0])
                if h[1] not in memo:
                    memo[h[1]] = kind(h[1], votes)
                zr.append(h[0])
                kr.append(memo[h[1]])
            else:
                zr.append(None)
                kr.append(None)
        z.append(zr)
        k.append(kr)
    rows = []
    for r in range(N):
        line = bytearray()
        for c in range(N):
            if z[r][c] is None:
                line += bytes((60, 90, 150))
                continue
            a = z[r][max(c-1, 0)] if z[r][max(c-1, 0)] is not None else z[r][c]
            b = z[max(r-1, 0)][c] if z[max(r-1, 0)][c] is not None else z[r][c]
            light = max(.45, min(1.5, 1+((z[r][c]-a)-(b-z[r][c]))/s*.45))
            band = .88 if floor(z[r][c]/2) % 2 else 1
            line += bytes(max(0, min(255, int(v*light*band))) for v in COLOR[k[r][c]])
        rows.append(line)
    return rows


def main():
    name, places = sys.argv[1], [tuple(map(float, a.split(","))) for a in sys.argv[2:]]
    records, _, _ = cached("sections.pickle", None)
    votes = dict(tally(records))
    with Pool(min(8, len(places))) as pool:
        panels = pool.map(panel, [(*p, votes) for p in places], chunksize=1)
    cols = 4
    while len(panels) % cols:
        panels.append([bytearray(b"\xff"*3*N)]*N)
    lines = []
    for i in range(0, len(panels), cols):
        for r in range(N):
            lines.append(b"\xff\xff\xff\xff\xff\xff\xff\xff\xff".join(bytes(p[r]) for p in panels[i:i+cols]))
        lines += [b"\xff"*len(lines[0])]*4
    OUT.mkdir(parents=True, exist_ok=True)
    png(OUT/f"{name}.png", lines)
    print(OUT/f"{name}.png")


if __name__ == "__main__":
    main()
