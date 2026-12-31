"""The water surface of the installed game: surface(x, y) gives its height, or None on dry land. Reads water.dat of the working copy."""
from collections import defaultdict
from functools import lru_cache
from math import floor

from base import ROOT
from pe_where import game as game_folder

CELL = 100


@lru_cache(1)
def table():
    cells = defaultdict(list)
    for line in (game_folder(ROOT)/"data/water.dat").read_text("ascii", "replace").splitlines()[1:]:
        v = line.split()
        if len(v) not in (22, 29):  # three or four corners of seven numbers, and the kind
            continue
        p = [(float(v[i]), float(v[i+1]), float(v[i+2])) for i in range(0, len(v)-1, 7)]
        if int(v[-1]) & 1 == 0 or min(c[2] for c in p) < -5:  # unseen, or in a cave
            continue
        ring = [p[0], p[1], p[3], p[2]] if len(p) == 4 else p
        x, y = [c[0] for c in p], [c[1] for c in p]
        for a in range(floor(min(x)/CELL), floor(max(x)/CELL)+1):
            for b in range(floor(min(y)/CELL), floor(max(y)/CELL)+1):
                cells[a, b].append((ring, sum(c[2] for c in p)/len(p)))
    return cells


def surface(x, y):
    best = None
    for ring, z in table().get((floor(x/CELL), floor(y/CELL)), ()):
        side = [(b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) for a, b in zip(ring, ring[1:]+ring[:1])]
        if min(side) >= -1e-6 or max(side) <= 1e-6:
            best = z if best is None else max(best, z)
    return best
