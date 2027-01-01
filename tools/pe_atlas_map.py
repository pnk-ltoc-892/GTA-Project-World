"""The game's pause map, drawn from the game itself in the v_atlas look: pe_atlas_map.py build | check | look <png> x,y,size ...

Everything on it stands in the game: land, coast and heights from the models and the water file, roads and rails from their surfaces,
coloured by the kind of line that runs there, and buildings by their real outlines. Nothing planned is drawn. The regions the owner
removed for now lie under a grey veil (owner, 2027-01-01). Only the colours of open land come from the corrected drawn map.

build   draw what changed (reads game/: pe_original.py fill first); saves analysis/atlas_map/tiles.pickle. pe_map_install.py installs it
check   say whether it fits the game and the settings
look    pieces of it as a picture, from their north-west corner, in world units

Two steps for each map image of 500 units: scan() reads what lies there, compose() draws it with its neighbours around it, so that
no border shows. The look is set in config/atlas_map.json.
"""
from array import array
from collections import defaultdict
from functools import lru_cache
from hashlib import sha1
from math import ceil, floor, hypot
from multiprocessing import Pool
from pathlib import Path
from struct import iter_unpack, unpack_from
import gzip
import json
import os
import pickle
import re
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
import pe_map_game as game  # noqa: E402
import pe_map_regions as areas  # noqa: E402
from pe_map_correct import encode  # noqa: E402

FOLDER, STYLE, STORE = ROOT/"analysis/atlas_map", ROOT/"config/atlas_map.json", game.STORE
SCAN, DRAW, SIZES = 2, 2, 1  # raise when scan(), compose() or chain() changes
N, PX = 256, 256/500  # pixels of a map image; pixels of a unit
C = 64  # coarse cells across an image, for heights, shallow water and the grey veil
EDGE = 24  # pixels around an image that the land colours are filled from
OTHER, ROAD, TRACK, RAIL, PAVING, HOUSE, NATURAL, WATER, NOTHING, BLIND = range(10)
KINDS = ("highway", "ramp", "runway", "street", "road", "track", "rail")
# colours of the drawn map, and what they stand for; None is drawn over the land
DRAWN = [((113, 134, 172), None), ((57, 105, 43), "forest"), ((120, 138, 57), "grass"), ((0, 61, 10), "swamp"), ((115, 101, 82), "dirt"), ((150, 133, 114), "desert"), ((197, 178, 123), "light desert"), ((230, 190, 98), "sand"),
         ((216, 140, 87), "red desert"), ((155, 154, 155), "paving"), ((255, 255, 255), None), ((0, 0, 0), None), ((74, 0, 0), None), ((219, 234, 233), "snow"), ((246, 228, 216), "salt")]
FAR = {128: 1., 64: 1.4, 32: 2., 16: 2.6}  # how much more a highway counts in the smaller sizes, so that it stays in sight; 3 below
NO_HOUSE = re.compile("chettest|bridk?ge|groundwood")  # mountains and bridges that the survey files as buildings
LAND = [name for _, name in DRAWN if name]
rgb = lambda s: tuple(int(s[k:k+2], 16) for k in (1, 3, 5))


def style():
    return json.loads(STYLE.read_text("utf-8"))


# ---- what lies there ---------------------------------------------------------------------------------------------------------

def house_names():
    """Models that are buildings, by the survey of the cities and by our own releases."""
    things = json.loads(gzip.decompress((STORE/"things.json.gz").read_bytes()))
    names = {things["names"][r[3]].lower() for r in things["rows"] if r[1] < 2 and r[0] < things["buildings"]}
    return frozenset(n for n in names if not NO_HOUSE.search(n))


def level(i, j):
    """Height of the water in every pixel of an image, None on dry land."""
    from water import CELL, table
    x0, y1, out, seen = i*500, (j+1)*500, [None]*(N*N), set()
    for a in range(floor(x0/CELL), ceil((x0+500)/CELL)):
        for b in range(floor((y1-500)/CELL), ceil(y1/CELL)):
            for ring, z in table().get((a, b), ()):
                if (key := (tuple(ring), z)) in seen:
                    continue
                seen.add(key)
                p = [((q[0]-x0)*PX, (y1-q[1])*PX) for q in ring]
                for v in range(max(0, ceil(min(q[1] for q in p)-.5)), min(N, ceil(max(q[1] for q in p)-.5))):
                    cut = [c[0]+(d[0]-c[0])*(v+.5-c[1])/(d[1]-c[1]) for c, d in zip(p, p[1:]+p[:1]) if (c[1] > v+.5) != (d[1] > v+.5)]
                    for u in range(max(0, ceil(min(cut)-.5)), min(N, ceil(max(cut)-.5))) if cut else ():
                        at = v*N+u
                        if out[at] is None or z > out[at]:
                            out[at] = z
    return out


def scan(job):
    """What lies in an image: the kind of surface seen from above in every pixel; ground height, water and colour in coarse cells."""
    (i, j), *rest, houses = job
    boxes = []
    _, colour, mask, _, top, mtop, cover = game.draw(((i, j), *rest), N, houses, boxes)
    unseen = set()  # below models that the game draws and our reader can't open
    for x0, y0, x1, y1 in boxes:
        for v in range(max(0, floor(((j+1)*500-y1)*PX)), min(N, ceil(((j+1)*500-y0)*PX))):
            unseen.update(range(v*N+max(0, floor((x0-i*500)*PX)), v*N+min(N, ceil((x1-i*500)*PX))))
    wet, kind = level(i, j), bytearray(N*N)
    high, weight, water, tint = [0.]*(C*C), [0]*(C*C), [0]*(C*C), [[0, 0, 0, 0] for _ in range(C*C)]
    for at in range(N*N):
        z, k, c = top[at], mask[at], cover[at]
        cell = (at//N >> 2)*C+(at % N >> 2)
        if at in unseen and (z < -1e8 or wet[at] is not None and wet[at] > z):
            kind[at] = BLIND
            continue
        if wet[at] is not None and wet[at] > z+.05:
            kind[at] = WATER
            water[cell] += 1
            continue
        if z < -1e8:
            kind[at] = NOTHING
            continue
        if k and not (c in (HOUSE, NATURAL) and z-mtop[at] > 2.5):  # a road below a sign is seen, one below a roof or in a tunnel isn't
            kind[at] = k
        else:
            kind[at] = c
        if c == NATURAL or k and c == PAVING:  # roofs and squares are no hills
            high[cell] += z
            weight[cell] += 1
            if c == NATURAL:
                t = tint[cell]
                t[0] += colour[3*at]
                t[1] += colour[3*at+1]
                t[2] += colour[3*at+2]
                t[3] += 1
    high = array("f", (h/w if w else -1e9 for h, w in zip(high, weight)))
    tint = bytes(c//t[3] if t[3] else 0 for t in tint for c in t[:3])
    return (i, j), zlib.compress(bytes(kind)+high.tobytes()+bytes(water)+tint, 3)


@lru_cache(40)
def seen(i, j):
    """(kinds, heights, water, colours) of a scanned image. Outside the scanned land is sea."""
    path = FOLDER/f"scan/{i}_{j}.bin"
    if not path.exists():
        return bytes([WATER])*(N*N), array("f", [-1e9]*(C*C)), bytes([16])*(C*C), bytes(3*C*C), bytes(C*C), bytes(C*C)
    d = zlib.decompress(path.read_bytes())
    a, b, c = N*N, N*N+4*C*C, N*N+5*C*C
    high = array("f")
    high.frombytes(d[a:b])
    kinds, wet, tint = d[:a], d[b:c], d[c:]
    if BLIND in kinds:  # the drawn map tells what our reader can't
        kinds, wet, shown = bytearray(kinds), bytearray(wet), drawn_kind((47-j)*96+i+48)
        for at, k in enumerate(kinds):
            if k == BLIND:
                kinds[at] = shown[at]
                if shown[at] == WATER:
                    wet[(at//N >> 2)*C+(at % N >> 2)] += 1
        kinds, wet = bytes(kinds), bytes(wet)
    known, green = bytearray(C*C), bytearray(C*C)
    for at in range(C*C):
        r, g, b = tint[3*at:3*at+3]
        if r+g+b:
            known[at], green[at] = 1, g >= r-3 and g-b > 14
    return kinds, high, wet, tint, bytes(known), bytes(green)


@lru_cache(8)
def drawn_kind(t):
    """What the drawn map shows in every pixel, as a kind of surface."""
    import mapcrop
    kinds = [{0: WATER, 10: HOUSE, 11: ROAD, 12: RAIL}.get(n, NATURAL) for n in range(len(DRAWN))]
    covered = lambda c: abs(c[0]-99) < 12 and abs(c[1]-105) < 12 and abs(c[2]-99) < 12  # the grey of a covered road
    near = lru_cache(None)(lambda c: ROAD if covered(c) else kinds[min(range(len(DRAWN)), key=lambda n: sum((a-b)**2 for a, b in zip(DRAWN[n][0], c)))])
    return [near(tuple(c)) for row in mapcrop.tile(t % 96, t//96) for c in row]


def around(i, j, part, n, m):
    """One field of an image with m cells of its neighbours on every side, as one list."""
    out, tiles = [], {(a, b): seen(i+a, j-b)[part] for a in (-1, 0, 1) for b in (-1, 0, 1)}  # b counts to the south
    for b, lines in ((-1, range(n-m, n)), (0, range(n)), (1, range(m))):
        west, mid, east = (tiles[a, b] for a in (-1, 0, 1))
        for v in lines:
            out += [*west[v*n+n-m:v*n+n], *mid[v*n:v*n+n], *east[v*n:v*n+m]]
    return out


# ---- the picture -------------------------------------------------------------------------------------------------------------

def blurred(field, w, r, times=2):
    """A square field with every cell the mean of the cells within r, along and across."""
    for _ in range(times):
        for _ in range(2):  # rows, then the same on the turned field
            out = []
            for v in range(w):
                row = field[v*w:v*w+w]
                total, line = sum(row[:r])+row[0]*r, []
                for u in range(w):
                    total += row[min(w-1, u+r)]
                    line.append(total/(2*r+1))
                    total -= row[max(0, u-r)]
                out.append(line)
            field = [out[u][v] for v in range(w) for u in range(w)]
    return field


def fine(field, w, m, pad):
    """A coarse field (4 pixels a cell, m cells around) between its cells, for the image with pad pixels around it."""
    out, size = [], N+2*pad
    spot = [((u-pad)/4+m-.375) for u in range(size)]
    across = [(int(s), s-int(s)) for s in spot]
    for a, t in across:
        up, low = field[a*w:a*w+w], field[a*w+w:a*w+2*w]
        row = [p+(q-p)*t for p, q in zip(up, low)]
        out += [row[b]+(row[b+1]-row[b])*s for b, s in across]
    return out


@lru_cache(None)
def table():
    """Which land a colour of the drawn map stands for (index in LAND), -1 for what is drawn over it. By 5 bits a channel."""
    out = []
    for n in range(32768):
        c = [(n >> s & 31)*8.226 for s in (10, 5, 0)]
        name = min(DRAWN, key=lambda d: sum((a-b)**2 for a, b in zip(d[0], c)))[1]
        out.append(LAND.index(name) if name else -1)
    return out


def swampy(x, y):
    """The two swamps; elsewhere that dark green is only the soft edge of a drawn road."""
    return y < -6000 and 10500 < x < 13800 or y > 7600 and x < -300


def thin(field, what, least=10):
    """Takes strips of one kind out of an image: real patches of it are wider. At the image's border a strip may go on, so less will do."""
    gone = []
    for first, step, across in ((0, 1, N), (0, N, 1)):
        for line in range(N):
            start, run = first+line*across, 0
            for k in range(N+1):
                if k < N and field[start+k*step] == what:
                    run += 1
                elif run:
                    if run < (3 if k == run or k == N else least):
                        gone += [start+q*step for q in range(k-run, k)]
                    run = 0
    for at in gone:
        field[at] = -1


@lru_cache(64)
def ink(t):
    """The drawn map's land in every pixel of an image; nothing where a road, house or water is drawn, and on their soft edges."""
    import mapcrop
    look, rows = table(), mapcrop.tile(t % 96, t//96)
    out = [look[(c[0] >> 3) << 10 | (c[1] >> 3) << 5 | c[2] >> 3] for row in rows for c in row]
    x, y = (t % 96+.5)*500-24000, 24000-(t//96+.5)*500
    never = {LAND.index(n) for n, good in (("swamp", swampy(x, y)), ("snow", y > 3500)) if not good}  # there it is only the edge of a road or house
    if never:
        out = [-1 if c in never else c for c in out]
    thin(out, LAND.index("dirt"))
    for _ in range(2):  # the soft edge is up to two pixels wide
        over = [at for at, c in enumerate(out) if c < 0]
        for at in over:
            u = at % N
            if u:
                out[at-1] = -1
            if u < N-1:
                out[at+1] = -1
            if at >= N:
                out[at-N] = -1
            if at < N*N-N:
                out[at+N] = -1
    return out


def stroke(out, kind, p, r, size):
    """Notes for every pixel within r of a line how near the line is, as a share of r, and its kind: {pixel: (share, kind)}."""
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        dx, dy = bx-ax, by-ay
        ll = dx*dx+dy*dy
        if max(ax, bx) < -r or max(ay, by) < -r or min(ax, bx) > size+r or min(ay, by) > size+r:
            continue
        for v in range(max(0, int(min(ay, by)-r)), min(size, int(max(ay, by)+r)+2)):
            y = v+.5
            for u in range(max(0, int(min(ax, bx)-r)), min(size, int(max(ax, bx)+r)+2)):
                x = u+.5
                t = ((x-ax)*dx+(y-ay)*dy)/ll if ll else 0
                t = 0 if t < 0 else 1 if t > 1 else t
                d = hypot(ax+t*dx-x, ay+t*dy-y)/r
                if d <= 1 and kind == 0:  # a highway runs on over the streets below it
                    d *= .5
                if d <= 1 and d < out.get(v*size+u, (2,))[0]:
                    out[v*size+u] = d, kind


@lru_cache(None)
def removed():
    return {int(k) for k, v in areas.choice().items() if v == "remove"}


def waiting(x, y):
    """Whether a place lies in a region the owner removed for now."""
    return areas.region_at(x, y) in removed()


def base_land(i, j, size, pad, tracks=()):
    """The land colour (index in LAND) of every pixel: as the map draws it, and grown from beside where something was drawn over it."""
    t = (47-j)*96+i+48
    big = N+2*EDGE
    parts = {(a, b): ink(t+b*96+a) if 0 <= i+48+a < 96 and 0 <= 47-j+b < 96 else [-1]*(N*N) for a in (-1, 0, 1) for b in (-1, 0, 1)}
    field = []
    for b, lines in ((-1, range(N-EDGE, N)), (0, range(N)), (1, range(EDGE))):
        for v in lines:
            field += parts[-1, b][v*N+N-EDGE:v*N+N]+parts[0, b][v*N:v*N+N]+parts[1, b][v*N:v*N+EDGE]
    brown, mud = {}, LAND.index("dirt")
    for q in tracks:  # a track is drawn brown, like a patch of dirt
        stroke(brown, 5, [(x+EDGE-pad, y+EDGE-pad) for x, y in q], 13*PX, big)
    for at in brown:
        if field[at] == mud:
            field[at] = -1
    edge = [at for at, c in enumerate(field) if c >= 0]
    edge = [at for at in edge if (u := at % big) and field[at-1] < 0 or u < big-1 and field[at+1] < 0 or at >= big and field[at-big] < 0 or at < big*big-big and field[at+big] < 0]
    for _ in range(60):  # as far as a wide road or a house
        on = []
        for at in edge:
            c, u = field[at], at % big
            for q, good in ((at-1, u), (at+1, u < big-1), (at-big, at >= big), (at+big, at < big*big-big)):
                if good and field[q] < 0:
                    field[q] = c
                    on.append(q)
        edge = on
        if not on:
            break
    tint, by = seen(i, j)[3], {}
    def own(u, v):
        """From the game's own colour, far from anything the map draws as land."""
        cell = min(C-1, max(0, v >> 2))*C+min(C-1, max(0, u >> 2))
        if cell not in by:
            r, g, b = tint[3*cell:3*cell+3]
            name = "forest" if not r+g+b else "paving" if max(r, g, b)-min(r, g, b) < 16 or min(r, g, b) > 150 else "grass" if g >= r-4 and g > 115 else "forest" if g >= r-4 else "sand" if r > 185 else "desert"
            by[cell] = LAND.index(name)
        return by[cell]
    off = EDGE-pad
    return [c if (c := field[(v+off)*big+u+off]) >= 0 else own(u-pad, v-pad) for v in range(size) for u in range(size)]


def compose(job):
    """(image, its picture) from the scans and the lines that run through it: [(kind, points in world units)]."""
    (i, j), lines, rails, tunnels = job
    look, pad = style(), 4
    size = N+2*pad
    kind = around(i, j, 0, N, pad)
    x0, y1 = i*500, (j+1)*500
    move = lambda p: [((x-x0)*PX+pad, (y1-y)*PX+pad) for x, y, *_ in p]
    if all(k == WATER for k in kind) and not any(w < 16 for w in around(i, j, 2, C, 14)):
        return (i, j), encode([rgb(look["water"]["deep"])]*16)*4096
    near = {}
    for k, p in lines:
        stroke(near, k, move(p), look["roads"][KINDS[k]][1]*PX, size)
    train = {}
    for p in rails:
        stroke(train, 6, move(p), look["rail"][1]*PX, size)
    under = {}
    for k, p in tunnels:
        stroke(under, k, move(p), look["tunnel"]["width"]*PX, size)
    # coarse fields: shallow water, hill shading and the grey veil, each with 14 cells of the neighbours
    m, w = 14, C+28
    wet = [q/16 for q in around(i, j, 2, C, m)]
    reach = max(1, round(look["water"]["reach"]*PX/4/1.5))
    shore = fine(blurred([1-q for q in wet], w, reach), w, m, pad)
    high = around(i, j, 1, C, m)
    some = [0. if h < -1e8 else 1. for h in high]
    num, den = blurred([h if s else 0. for h, s in zip(high, some)], w, 1), blurred(some, w, 1)
    ground = [a/b if b > .02 else 0. for a, b in zip(num, den)]
    relief, k = look["relief"], look["relief"]["strength"]*.7071*PX/8  # a cell is 4 pixels, its neighbours on both sides lie 8 apart
    shade = [1.]*(w*w)
    for v in range(1, w-1):
        for u in range(1, w-1):
            at = v*w+u
            if den[at-1] > .02 and den[at+1] > .02 and den[at-w] > .02 and den[at+w] > .02:
                s = 1+k*((ground[at+1]-ground[at-1])+(ground[at+w]-ground[at-w]))  # light from the north-west
                shade[at] = max(relief["darkest"], min(relief["brightest"], s))
    shade = fine(shade, w, m, pad)
    grey = [1. if waiting(x0+((u-m)*4+2)/PX, y1-((v-m)*4+2)/PX) else 0. for v in range(w) for u in range(w)]
    veil = None
    if any(grey):
        veil = [1.]*(size*size) if all(grey) else fine(blurred(grey, w, max(1, round(look["waiting"]["edge"]*PX/8))), w, m, pad)
    known, leafy = (blurred(list(map(float, around(i, j, n, C, m))), w, 2) for n in (4, 5))
    leafy = fine([a/b if b > .02 else 0. for a, b in zip(leafy, known)], w, m, pad)  # how green the game's own ground is
    base = base_land(i, j, size, pad, [move(p) for k, p in lines if k == 5])
    land, paved, snow, forest, grass = [rgb(look["land"][n]) for n in LAND], *(LAND.index(n) for n in ("paving", "snow", "forest", "grass"))
    roads, house, rail = {KINDS.index(n): rgb(c) for n, (c, _) in look["roads"].items()}, rgb(look["house"]["colour"]), rgb(look["rail"][0])
    deep, pale = rgb(look["water"]["deep"]), rgb(look["water"]["shallow"])
    coast, much, dark = rgb(look["coast"]["colour"]), look["coast"]["strength"], look["house"]["shadow"]
    veiled, strong = rgb(look["waiting"]["colour"]), look["waiting"]["strength"]
    out, sort = [None]*(size*size), bytearray(size*size)  # sort: what a pixel became, to soften the borders between them
    for at, q in enumerate(kind):
        u, v = at % size, at//size
        line = near.get(at)
        if at in train and q in (RAIL, ROAD, PAVING, OTHER, NATURAL, TRACK, HOUSE) and train[at] and rail_here(kind, at, size):
            c, sort[at] = rail, 20
        elif q == WATER or q == NOTHING and base_sea(i, j, u-pad, v-pad):
            g = min(1., 2*shore[at])
            c, sort[at] = tuple(a+(b-a)*g for a, b in zip(deep, pale)), 21
        elif q in (ROAD, TRACK) and line and (q == ROAD or line[1] == 5):
            c, sort[at] = roads[line[1]], 1+line[1]
        elif q == HOUSE:
            c, sort[at] = house, 22
        else:
            n = paved if q in (ROAD, PAVING) else base[at]
            if q == NATURAL and (n == snow and leafy[at] > .6 or n == paved and leafy[at] > .8):  # drawn as snow or stone, but green in the game
                n = forest if n == snow else grass
            s = shade[at] if n != paved or q == NATURAL else 1.
            c, sort[at] = tuple(min(255., a*s) for a in land[n]), 30+n
        out[at] = c
    rim, rims = rgb(look["rim"]["colour"]), {}
    for at in range(2*size+2, size*size-2*size-2):  # a darker edge, so that highways stay in sight from afar
        if sort[at] not in (1, 2, 20, 22) and 2 < at % size < size-2 and 1 in (sort[at-1], sort[at+1], sort[at-size], sort[at+size], sort[at-2], sort[at+2], sort[at-2*size], sort[at+2*size]) and not 3 <= sort[at] <= 6:
            rims[at] = tuple(a+(b-a)*look["rim"]["strength"] for a, b in zip(out[at], rim))
    for at, c in rims.items():
        out[at], sort[at] = c, 23
    for at, (_, k) in under.items():
        if not 1 <= sort[at] <= 6:
            out[at], sort[at] = tuple(a+(b-a)*look["tunnel"]["strength"] for a, b in zip(out[at], roads[k])), 24
    for at in range(size*2+2, size*size):  # thin shadow to the south-east of houses, and the coast
        s = sort[at]
        if s not in (21, 22, 24) and (sort[at-size-1] == 22 or sort[at-2*size-2] == 22):
            out[at] = tuple(a*dark for a in out[at])
        elif s >= 30 and at < size*size-size and 21 in (sort[at-1], sort[at-size], sort[(at+1) % (size*size)], sort[at+size]):
            out[at] = tuple(a+(b-a)*much for a, b in zip(out[at], coast))
    if veil:
        for at, g in enumerate(veil):
            if g > .004 and sort[at] != 21:
                r, e, b = out[at]
                f, grey_ = g*strong, .3*r+.59*e+.11*b
                # most of the colour goes, and light and dark move towards one grey, so that roads stay readable
                out[at] = tuple(a+(.55*grey_+.45*t-a)*f for a, t in zip((r, e, b), veiled))
    soft = {}
    for v in range(pad, pad+N):
        for u in range(pad, pad+N):
            at = v*size+u
            s = sort[at]
            if s != sort[at-1] or s != sort[at+1] or s != sort[at-size] or s != sort[at+size]:
                soft[at] = tuple((4*a+b+c+d+e)/8 for a, b, c, d, e in zip(out[at], out[at-1], out[at+1], out[at-size], out[at+size]))
    for at, c in soft.items():
        out[at] = c
    data = bytearray()
    for v in range(pad, pad+N, 4):
        for u in range(pad, pad+N, 4):
            data += encode([tuple(round(q) for q in out[(v+b)*size+u+a]) for b in range(4) for a in range(4)])
    return (i, j), bytes(data)


def rail_here(kind, at, size):
    """Whether rails lie in the game at a train path; in a tunnel none are seen."""
    u, v = at % size, at//size
    return any(kind[b*size+a] == RAIL for b in range(max(0, v-6), min(size, v+7), 2) for a in range(max(0, u-6), min(size, u+7), 2))


@lru_cache(64)
def drawn_sea(t):
    import mapcrop
    return [c[2] > c[0]+25 and c[2] > c[1]+10 for row in mapcrop.tile(t % 96, t//96) for c in row]


def base_sea(i, j, u, v):
    """Where the game has neither ground nor water, the drawn map tells."""
    u, v = min(N-1, max(0, u)), min(N-1, max(0, v))
    return drawn_sea((47-j)*96+i+48)[v*N+u]


# ---- all of it ---------------------------------------------------------------------------------------------------------------

def lines():
    """(lines of roads that stand, lines of rails, dashes of tunnels): [(kind, points)]. From the game's own traffic lines and the map's lines that stand."""
    from rail import lines as trains
    roads, rails, tunnel, under = {}, [], set(), {}
    for n, s in enumerate(json.loads(gzip.decompress((STORE/"segments.json.gz").read_bytes()))):
        if s[9]:
            tunnel.add(n)
    for f in sorted((STORE/"cells").glob("0_*.json.gz")):
        for uid, layer, n, kind, status, _, p in json.loads(gzip.decompress(f.read_bytes())):
            if (layer == "g" or status in (0, 2, 3)) and (layer == "g" or n not in tunnel):
                roads[uid] = kind, tuple(zip(p[::2], p[1::2]))
            elif layer == "s" and status in (0, 3) and kind < 5:
                under[uid] = kind, tuple(zip(p[::2], p[1::2]))
    rails += [[q[:2] for q in p] for p in trains().values()]
    rails += [p for k, p in roads.values() if k == 6]
    return sorted((k, p) for k, p in roads.values() if k < 6), rails, sorted((k, d) for k, p in under.values() for d in dashes(p))


def dashes(p, on=14., off=24.):  # their round ends reach 6 further on both sides
    """A line cut into dashes."""
    from pe_latest_map import between
    whole = sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(p, p[1:]))
    return [d for k in range(int(whole/(on+off))+1) if len(d := between(p, k*(on+off), k*(on+off)+on)) > 1]


def carried(shapes):
    """The same pieces of lines; a lane of the game that runs along a highway of the map is that highway, whatever its own line says."""
    near = defaultdict(list)
    for kind, p in shapes:
        if kind < 2:
            for a, b in zip(p, p[1:]):
                d = hypot(b[0]-a[0], b[1]-a[1])
                for k in range(n := max(1, round(d/12)) if d else 0):
                    x, y = a[0]+(b[0]-a[0])*(k+.5)/n, a[1]+(b[1]-a[1])*(k+.5)/n
                    near[floor(x/30), floor(y/30)].append((x, y, (b[0]-a[0])/d, (b[1]-a[1])/d, kind))

    def along(x, y, dx, dy):
        i, j = floor(x/30), floor(y/30)
        return min((c for a in (-1, 0, 1) for b in (-1, 0, 1) for u, v, e, f, c in near.get((i+a, j+b), ()) if hypot(u-x, v-y) < 24 and abs(e*dx+f*dy) > .93), default=None)
    out = []
    for kind, p in shapes:
        if kind not in (3, 4):
            out.append((kind, p))
            continue
        for a, b in zip(p, p[1:]):
            d = hypot(b[0]-a[0], b[1]-a[1])
            for k in range(n := max(1, ceil(d/60)) if d else 0):
                c, e = [(a[0]+(b[0]-a[0])*s, a[1]+(b[1]-a[1])*s) for s in (k/n, (k+1)/n)]
                now = along((c[0]+e[0])/2, (c[1]+e[1])/2, (b[0]-a[0])/d, (b[1]-a[1])/d)
                now = kind if now is None else now
                if out and out[-1][0] == now and out[-1][1][-1] == c and isinstance(out[-1][1], list):
                    out[-1][1].append(e)
                else:
                    out.append((now, [c, e]))
    return out


def by_tile(shapes, reach=40.):
    """{tile: pieces of the lines near it}."""
    out = defaultdict(list)
    for kind, p in shapes:
        now = {}
        for a, b in zip(p, p[1:]):
            n = max(1, ceil(hypot(b[0]-a[0], b[1]-a[1])/200))
            for k in range(n):
                c, d = [(a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t) for t in (k/n, (k+1)/n)]
                for i in range(floor((min(c[0], d[0])-reach)/500), floor((max(c[0], d[0])+reach)/500)+1):
                    for j in range(floor((min(c[1], d[1])-reach)/500), floor((max(c[1], d[1])+reach)/500)+1):
                        run = now.setdefault((i, j), [])
                        if run and run[-1][-1] == c:
                            run[-1].append(d)
                        else:
                            run.append([c, d])
        for q, runs in now.items():
            out[q] += [(kind, r) for r in runs]
    return out


def tiles_all():
    return [(i, j) for i in range(floor(game.AREA[0]/500), floor(game.AREA[2]/500)) for j in range(floor(game.AREA[1]/500), floor(game.AREA[3]/500))]


def setup():
    """Every process reads the map as it stands today (pe_latest_map.py) in place of the shipped one."""
    import mapcrop
    import pe_latest_map as latest
    import pe_real_map as real
    raster, number = mapcrop.store()
    for k, v in {**real.tiles(), **latest.saved()["stands"]}.items():
        raster[k], number[k] = v, k
    mapcrop.tile.cache_clear()


def digest(*parts):
    return sha1(repr(parts).encode()).hexdigest()


def scans(pool, want, report):
    """Scans what changed. Returns {tile: key}."""
    from classes import tally
    from common import cached
    extras, txds = game.installed()
    houses = house_names()
    water = sha1((game.TARGET/"data/water.dat").read_bytes()).hexdigest()
    votes = {a: b for a, b in tally(cached("sections.pickle", None)[0]).items() if b > 900}
    file = FOLDER/"scan.json"
    old = json.loads(file.read_text()) if file.exists() else {}
    common = digest(SCAN, game.VERSION, water, sorted(houses))
    sky = game.rooms(extras)
    keys = {q: digest(common, sorted((a[0], a[1], a[4], a[5]) for a in extras.get(q, ())), *((game.SKY,) if q in sky else ())) for q in tiles_all()}
    todo = [q for q in want if old.get(f"{q[0]}_{q[1]}") != keys[q] or not (FOLDER/f"scan/{q[0]}_{q[1]}.bin").exists()]
    if todo:
        from pe_original import whole
        whole(ROOT)
        (FOLDER/"scan").mkdir(parents=True, exist_ok=True)
        report(f"reading {len(todo)} tiles of the game")
        for (i, j), data in pool.imap_unordered(scan, [(q, extras.get(q, ()), txds, votes, houses) for q in todo], 4):
            (FOLDER/f"scan/{i}_{j}.bin").write_bytes(data)
            old[f"{i}_{j}"] = keys[i, j]
        file.write_text(json.dumps(old))
    return keys


def sources():
    """Everything the picture depends on besides the scans, in one key."""
    import pe_latest_map as latest
    files = [STYLE, areas.PLACES, areas.CHOICE, STORE/"segments.json.gz", STORE/"things.json.gz"]
    return digest(SCAN, DRAW, SIZES, game.SKY, latest.saved()["key"], game.signature([p for p in game.registered() if p.exists()]), sha1((game.TARGET/"data/water.dat").read_bytes()).hexdigest(), *(sha1(f.read_bytes()).hexdigest() for f in files))


def saved():
    file = FOLDER/"tiles.pickle"
    return pickle.loads(file.read_bytes()) if file.exists() else dict(key="", keys={}, tiles={})


def fresh():
    import pe_latest_map as latest
    old = saved()
    return latest.fresh() and old["key"] == sources() and "overview" in old


def render(want, report=print):
    """{tile: picture} of some tiles, and their keys; only what changed is drawn."""
    import pe_latest_map as latest
    old = saved()
    drawn = digest(latest.saved()["key"])
    with Pool(max(2, min(12, (os.cpu_count() or 4)-3)), setup) as pool:
        near = [(i+a, j+b) for i, j in want for a in (-1, 0, 1) for b in (-1, 0, 1)]
        inside = set(tiles_all())
        keys = scans(pool, sorted(set(near) & inside), report)
        roads, rails, under = lines()
        roads, rails, under = by_tile(carried(roads)), by_tile([(6, p) for p in rails]), by_tile(under)
        jobs = [((i, j), roads.get((i, j), []), [p for _, p in rails.get((i, j), ())], under.get((i, j), [])) for i, j in want]
        marks = [STYLE.read_text("utf-8"), sorted(areas.choice().items()), areas.PLACES.read_text("utf-8")]
        common = digest(DRAW, drawn, marks)
        mine = {q[0]: digest(common, q, [keys.get((q[0][0]+a, q[0][1]+b)) for a in (-1, 0, 1) for b in (-1, 0, 1)]) for q in jobs}
        out = {q: old["tiles"][q] for q in mine if old["keys"].get(q) == mine[q] and q in old["tiles"]}
        todo = [q for q in jobs if q[0] not in out]
        report(f"drawing {len(todo)} of {len(want)} map images")
        out.update(pool.imap_unordered(compose, todo, 4))
    return out, mine


def build(report=print):
    start = time.time()
    key = sources()
    out, keys = render(tiles_all(), report)
    FOLDER.mkdir(parents=True, exist_ok=True)
    old = saved()
    have = {q: old["sizes"][q] for q in out if "sizes" in old and old.get("made") == SIZES and old["keys"].get(q) == keys[q] and q in old["sizes"]}
    todo = [(q, p) for q, p in out.items() if q not in have]
    report(f"making the smaller sizes of {len(todo)}")
    with Pool(max(2, min(12, (os.cpu_count() or 4)-3))) as pool:
        have.update(pool.imap_unordered(chain, todo, 8))
        overview = whole_map(pool, {number(*q): v[-1] for q, v in have.items()})
    (FOLDER/"tiles.pickle").write_bytes(pickle.dumps(dict(key=key, keys=keys, tiles=out, made=SIZES, sizes=have, overview=overview)))
    report(f"{len(out)} map images in {time.time()-start:.0f} s")


def number(i, j):
    return (47-j)*96+i+48


def sea():
    """The open sea as the game shows it: a stored picture can't hold every colour."""
    from pe_world_radar import palette
    return palette(*unpack_from("<2H", encode([rgb(style()["water"]["deep"])]*16)))[0]


def tiles():
    """{number: [the picture at 256 pixels, at 128 and so on down to 1]} of the drawn part of the map. Around it is open sea."""
    old = saved()
    return {number(*q): [p, *old["sizes"][q][0]] for q, p in old["tiles"].items()}


def open_sea():
    """A picture of open sea at 32 pixels, with its smaller sizes."""
    block = encode([rgb(style()["water"]["deep"])]*16)
    return [block*max(1, (32 >> k)**2//16) for k in range(6)]


def dxt(rows):
    """Rows of colours (r, g, b bytes) as DXT1. Sizes below 4 fill one block."""
    n, m = len(rows), len(rows[0])//3
    if n < 4:
        rows = [b"".join(rows[y*n//4][3*(x*m//4):3*(x*m//4)+3] for x in range(4)) for y in range(4)]
        n = m = 4
    return b"".join(encode([tuple(r[3*(x+k):3*(x+k)+3]) for r in rows[y:y+4] for k in range(4)]) for y in range(0, n, 4) for x in range(0, m, 4))


def pixels(data, n=N):
    """DXT1 as rows of colours."""
    from pe_world_radar import palette
    rows = []
    for v in range(n//4):
        four = [[], [], [], []]
        for a, b, bits in iter_unpack("<HHI", data[v*n*2:(v+1)*n*2]):
            c = packed(palette(a, b))
            for k in range(4):
                q = bits >> 8*k
                four[k] += c[q & 3], c[q >> 2 & 3], c[q >> 4 & 3], c[q >> 6 & 3]
        rows += map(b"".join, four)
    return rows


@lru_cache(16384)
def packed(four):
    return tuple(bytes(c[:3]) for c in four)


def chain(job):
    """(tile, ([its picture at 128, 64 ... 1 pixels], its rows of colours at 32)). Every size averages the whole picture, so that
    nothing flickers when the game shows it small; a highway counts more the smaller it gets."""
    q, data = job
    sums = []  # for each row: sums of the colours and number of the highway's pixels, then of all others
    for row in pixels(data):
        r, g, b = row[::3], row[1::3], row[2::3]
        high = [x > 215 and 150 < y < 215 and z < 120 for x, y, z in zip(r, g, b)]
        sums.append([[v if h else 0 for v, h in zip(p, high)] for p in (r, g, b)]+[list(map(int, high))]
                    + [[0 if h else v for v, h in zip(p, high)] for p in (r, g, b)]+[[1-h for h in high]])
    out, n, at32 = [], N, None
    while n > 1:
        n //= 2
        sums = [[[a+b+c+d for a, b, c, d in zip(p[::2], p[1::2], s[::2], s[1::2])] for p, s in zip(top, low)] for top, low in zip(sums[::2], sums[1::2])]
        k, rows = FAR.get(n, 3.), []
        for p in sums:
            line = bytearray(3*n)
            for c in range(3):
                line[c::3] = bytes(round((h*k+o)/(i*k+m)) for h, o, i, m in zip(p[c], p[4+c], p[3], p[7]))
            rows.append(bytes(line))
        out.append(dxt(rows))
        if n == 32:
            at32 = rows
    return q, (out, at32)


def averaged(rows, k):
    """Rows of colours at 1/k of their size."""
    out = []
    for v in range(0, len(rows), k):
        part, line = rows[v:v+k], bytearray(len(rows[v])//k)
        for c in range(3):
            line[c::3] = bytes(sum(q)//(k*k) for q in zip(*(r[c+3*a::3*k] for r in part for a in range(k))))
        out.append(bytes(line))
    return out


def third(rows):
    return averaged(rows, 3)


def whole_map(pool, parts):
    """The map as one picture of 1024 pixels, with its smaller sizes. parts: {number: rows of colours at 32 pixels}."""
    plain = [bytes(sea())*32]*32
    rows = [b"".join(parts.get(r*96+c, plain)[v] for c in range(96)) for r in range(96) for v in range(32)]
    rows, out = sum(pool.map(third, [rows[v:v+96] for v in range(0, 3072, 96)], 1), []), []
    while True:
        out.append(b"".join(pool.map(dxt, [rows[v:v+32] for v in range(0, len(rows), 32)], 1)))
        if len(rows) == 1:
            return out
        rows = averaged(rows, 2)


def look(out, pieces, half=False):
    """Saves pieces of the map beside each other: [(x, y, size)]."""
    from pe_simple_png import png
    from pe_world_radar import palette
    want = sorted({(i, j) for x, y, s in pieces for i in range(floor(x/500), ceil((x+s)/500)) for j in range(floor((y-s)/500), ceil(y/500))})
    found, _ = render([q for q in want if q in set(tiles_all())])
    strips = []
    for x, y, s in pieces:
        u0, v0, n = round(x*PX), round(-y*PX), round(s*PX)
        rows = [bytearray(3*n) for _ in range(n)]
        for (i, j), data in found.items():
            a0, b0 = i*N-u0, -(j+1)*N-v0
            if a0 >= n or b0 >= n or a0 <= -N or b0 <= -N:
                continue
            for block in range(4096):
                a, b, bits = unpack_from("<HHI", data, block*8)
                four = palette(a, b)
                for k in range(16):
                    u, v = a0+block % 64*4+k % 4, b0+block//64*4+k//4
                    if 0 <= u < n and 0 <= v < n:
                        rows[v][3*u:3*u+3] = bytes(four[bits >> 2*k & 3][:3])
        strips.append(rows)
    png(Path(out), [(b"\xff"*12).join(bytes(q) for q in line) for line in zip(*strips)])


def main():
    args = sys.argv[1:]
    if args == ["build"]:
        build()
    elif args == ["check"]:
        good = fresh()
        print("up to date" if good else "out of date: run pe_atlas_map.py build")
        raise SystemExit(not good)
    elif args[:1] == ["look"] and len(args) > 2:
        look(args[1], [tuple(map(float, a.split(","))) for a in args[2:]])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
