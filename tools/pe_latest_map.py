"""The latest map: the world as it stands today. One picture for the map viewer and for the game's pause menu (the owner, 2026-12-30).

  map colours   what stands in the game. What the pause map draws and the game lacks is taken off, so nothing looks built that isn't
  pink          what is still to build: the plan's lines, buildings and places, and dirt areas in regions still to build.
                Nothing is marked in a region the owner removed (config/region_choice.json), and roads that would lead
                nowhere are left out (tools/pe_layout_trim.py)

pe_latest_map.py                                  draw what changed and cut the viewer's background
pe_latest_map.py check                            say whether it fits the game, the plan and the Real-map
pe_latest_map.py look <file.png> x0,y0,size ...   pieces of the game's version, from their north-west corner

It starts from the Real-map (tools/pe_real_map.py) and reads the viewer's data (tools/pe_map_build.py, tools/city-rules/plan_proposal.py and
gap_survey.py). It saves analysis/latest_map/tiles.pickle and data/road-network/viewer/latest.json.gz, and never touches the game:
tools/pe_map_install.py puts it into the pause menu.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha1
from math import floor, hypot
from multiprocessing import Pool
from pathlib import Path
import gzip
import json
import os
import pickle
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
import pe_map_regions as areas_  # noqa: E402
import pe_layout_trim as layout  # noqa: E402
import pe_real_map as real  # noqa: E402

VERSION = 5  # raise when the drawing below changes
FOLDER, STORE = ROOT/"analysis/latest_map", ROOT/"data/road-network/viewer"
AMBER, THIN = (255, 170, 40), 8000  # a town block without buildings, or a larger one than this with one or two
PINK, PALE = (255, 47, 208), (255, 150, 230)  # lines and places; buildings
KINDS = ("highway", "ramp", "runway", "street", "road", "track", "rail")
REACH = (9., 8., 13., 7.5, 7.5, 5., 4.5)  # half of the strip in which a line's own pixels lie
WIDE = (7.2, 7.2, 20., 7.2, 7.2, 4., 4.)  # a pink line, about as wide as the map draws its kind
TWIN = 13.  # a planned highway: one line for both carriageways
FINISHED = {"Los Santos", "San Fierro", "Las Venturas", "SA countryside", "SA desert", "Vice City", "Liberty City", "Carcer City", "Rose City", "Independence", "Cottonmouth", "Bullworth"}
WHOLE = {"Los Santos", "San Fierro", "Las Venturas", "SA countryside", "SA desert"}  # counts as complete (the owner's rule)
GREEN = {"dark green": (57, 105, 43), "light green": (120, 138, 57), "swamp": (0, 61, 10)}
EARTH = {"brown": (115, 101, 82), "desert": (150, 133, 114), "light desert": (197, 178, 123), "sand": (228, 190, 98), "red desert": (216, 140, 87)}
OTHER = {"paving": (155, 154, 155), "snow": (219, 234, 233), "water": (113, 134, 172)}
N, M = 256, 40  # a map image, and how far around it is looked at
flat = lambda x, y: ((x+24000)*real.PX, (24000-y)*real.PX)


# ---- what stands and what doesn't --------------------------------------------------------------------------------------------

def walk(p, every=8.):
    """(x, y, dx, dy, length) of small pieces along a line."""
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        long = hypot(bx-ax, by-ay)
        n = max(1, round(long/every))
        for k in range(n if long else 0):
            t = (k+.5)/n
            yield ax+t*(bx-ax), ay+t*(by-ay), (bx-ax)/long, (by-ay)/long, long/n


def between(p, a, b):
    """The part of a line from length a to length b."""
    out, s = [], 0.
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        d = hypot(bx-ax, by-ay)
        if d and s+d > a and s < b:
            for at in ([max(a, s)] if not out else [])+[min(b, s+d)]:
                t = (at-s)/d
                out.append((ax+t*(bx-ax), ay+t*(by-ay)))
        s += d
    return out


def lacks(p, there, hole=32.):
    """The parts of a line that the game lacks. A road that only crosses it doesn't make it stand, and a small hole is none."""
    runs = []
    for x, y, dx, dy, long in walk(p):
        now = there(x, y, dx, dy)
        if runs and runs[-1][0] == now:
            runs[-1][1] += long
        else:
            runs.append([now, long])
    for value, least in ((True, 48.), (False, hole)):
        while len(runs) > 1 and (small := [n for n, r in enumerate(runs) if r[0] == value and r[1] < least]):
            n = min(small, key=lambda k: runs[k][1])
            long = sum(r[1] for r in runs[max(0, n-1):n+2])
            runs[max(0, n-1):n+2] = [[not value, long]]
    out, s = [], 0.
    for stands, long in runs:
        if not stands:
            out.append(between(p, s, s+long))
        s += long
    return out


def rest(p, off):
    """What is left of a line without the parts that were cut from it, in order."""
    out, at = [], 0.
    for q in off:
        a = along(p, q[0], at)
        b = a+sum(hypot(v[0]-u[0], v[1]-u[1]) for u, v in zip(q, q[1:]))
        if a-at > 1:
            out.append(between(p, at, a))
        at = b
    whole = sum(hypot(v[0]-u[0], v[1]-u[1]) for u, v in zip(p, p[1:]))
    return out+([between(p, at, whole)] if whole-at > 1 else [])


def along(p, q, start=0.):
    """How far along a line a point of it lies, from a given length on."""
    best, at, s = 1e9, start, 0.
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        d = hypot(bx-ax, by-ay)
        if d and s+d >= start:
            t = max(0., min(1., ((q[0]-ax)*(bx-ax)+(q[1]-ay)*(by-ay))/d/d))
            e = hypot(ax+t*(bx-ax)-q[0], ay+t*(by-ay)-q[1])
            if e < best-1e-6 and s+t*d >= start-1e-6:
                best, at = e, s+t*d
        s += d
    return at


def read(name):
    return json.loads(gzip.decompress((STORE/f"{name}.json.gz").read_bytes()))


def survey():
    """(lines to take off, lines that stand, lines to build): each [kind, name, points]."""
    from pe_map_build import Mask
    from rail import lines as trains
    mask, near = Mask(), defaultdict(list)
    for p in trains().values():
        for x, y, dx, dy, _ in walk([q[:2] for q in p]):
            near[floor(x/40), floor(y/40)].append((x, y, dx, dy))

    def rail(x, y, dx, dy):
        i, j = floor(x/40), floor(y/40)
        return any(3 in mask.beside(x+o*dx, y+o*dy, dx, dy, 16) for o in (0, -8, 8)) or any(hypot(a-x, b-y) < 20 and abs(c*dx+d*dy) > .8 for m in (-1, 0, 1) for n in (-1, 0, 1) for a, b, c, d in near.get((i+m, j+n), ()))
    road = lambda reach: lambda x, y, dx, dy: bool(mask.beside(x, y, dx, dy, reach) & {1, 2})
    gone, stand, build = [], [], []
    points = {}  # of each segment, from the viewer's finest level
    for f in (STORE/"cells").glob("0_*.json.gz"):
        for _, layer, n, _, _, _, p in json.loads(gzip.decompress(f.read_bytes())):
            if layer == "s":
                points[n] = list(zip(p[::2], p[1::2]))
    lines = read("proposal")["lines"]
    settled = {q[2] for q in lines if q[1] == 0}  # the plan takes them as standing: only a long hole counts
    for n, s in enumerate(read("segments")):
        name, kind, status, long, built, region, tunnel, p = s[0], s[1], s[2], s[3], s[4], s[6], s[9], points[n]
        if status not in (1, 2) or region in WHOLE:
            stand.append([kind, name, p])
        elif tunnel:  # not to be seen from above
            (gone if built < .5*long else stand).append([kind, name, p])
        else:
            there = rail if kind == 6 else road(16)
            off = lacks(p, there, 120. if name in settled else 32.)
            gone += [[kind, name, q] for q in off]
            stand += [[kind, name, q] for q in rest(p, off)]
    known = {q[1] for q in gone}
    for kind, state, name, _, p, *_ in lines:
        if state in (1, 3):
            parts = [[kind, name, q] for q in lacks(list(zip(p[::2], p[1::2])), rail if kind == 6 else road(24 if "/" in name else 16))]
            build += parts
            gone += parts if name not in known and "/" not in name else []
    return gone, stand, build


@lru_cache(None)
def shut():
    """The places whose map is right as it is: the original cities, and the cities we built, whose shapes the Real-map has."""
    plans = json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))
    return FINISHED | {p for r in plans["regions"] if r["id"] in plans["built_regions"] for p in r["places"]} | {"Los Santos extension", "Vice City north-west gap"}


@lru_cache(None)
def parts():
    """[(places of the plan, whether a spot lies in the built part)] of the plans of which only a part is built."""
    plans = json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))
    whole = {r["id"]: r for r in plans["regions"]}
    from pe_map_things import within
    return [(set(whole[r["of"]]["places"]), within(r)) for r in plans.get("parts", ()) if r["id"] in plans["built_regions"]]


@lru_cache(None)
def cell_open(i, j):
    sys.path.append(str(ROOT/"tools/city-rules"))
    from gap_survey import place
    x, y = (i+.5)*32-24000, 24000-(j+.5)*32
    name = place(x, y)
    return name not in shut() and not any(name in names and built(x, y) for names, built in parts())


def is_open(x, y):
    """Whether a place still has to be built, or lies outside every finished one."""
    return cell_open(floor((x+24000)/32), floor((24000-y)/32))


# ---- the ground of an empty block --------------------------------------------------------------------------------------------

def setup():
    """Every process reads the Real-map in place of the pause map."""
    import mapcrop
    raster, number = mapcrop.store()
    for k, v in real.tiles().items():
        raster[k], number[k] = v, k
    mapcrop.tile.cache_clear()


def nearest(c, colours):
    return min(colours, key=lambda k: sum((a-b)**2 for a, b in zip(colours[k], c)))


def ground(job):
    """The colour for a block or dirt area where nothing stands: what the game shows there, in the shade the map uses around it.
    None where the drawn ground is right already."""
    ring, always = job
    import mapcrop
    import pe_map_game as game
    tile = lru_cache(None)(game.tile_of)
    seen, drawn = [], Counter()
    for v, a, b in real.spans(ring):
        for u in range(a, b, 3) if v % 3 == 0 else ():
            c = mapcrop.tile(u >> 8, v >> 8)[v & 255][u & 255]
            drawn["white" if min(c) > 243 else "paving" if max(c)-min(c) < 16 and 120 < c[0] < 200 else "land"] += 1
            x, y = (u+.5)/real.PX-24000, 24000-(v+.5)/real.PX
            k = floor(x/500), floor(y/500)
            t = tile(*k)
            if t:
                at = min(127, int(((k[1]+1)*500-y)*.256))*128+min(127, int((x-k[0]*500)*.256))
                if not t[1][at] and any(q := t[0][3*at:3*at+3]):
                    seen.append(tuple(q))
    if len(seen) < 3 or not drawn:
        return None
    r, g, b = (sorted(c[k] for c in seen)[len(seen)//2] for k in range(3))
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    around = Counter()
    for v in range(int(min(vs))-90, int(max(vs))+90, 6):
        for u in range(int(min(us))-90, int(max(us))+90, 6):
            if 0 <= u < 96*N and 0 <= v < 96*N:
                c = mapcrop.tile(u >> 8, v >> 8)[v & 255][u & 255]
                name = nearest(c, {**GREEN, **EARTH, **OTHER})
                if sum(abs(p-q) for p, q in zip(c, {**GREEN, **EARTH, **OTHER}[name])) < 30:
                    around[name] += 1
    common = lambda group: max(group, key=lambda k: around[k]*(1+(k == "light green" and r > .97*g and g > 105)))
    if b > r+20 and b > g:
        kind = "water"
    elif max(r, g, b)-min(r, g, b) < 24 and min(r, g, b) > 75:
        kind = "snow" if min(r, g, b) > 185 else "paving"
    elif g >= r-4 and g-b > 12:
        kind = common(GREEN)
    else:
        kind = common(EARTH)
        if not around[kind]:
            kind = common(GREEN)
    wrong = always or drawn["white"] > .015*drawn.total() or kind != "paving" and drawn["paving"] > .4*drawn.total()
    return {**GREEN, **EARTH, **OTHER}[kind] if wrong else None


# ---- one map image -----------------------------------------------------------------------------------------------------------

def strip(p, r, size):
    """{(u, v): distance} of the pixels within r of a line, inside a square window."""
    out = {}
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        dx, dy = bx-ax, by-ay
        ll = dx*dx+dy*dy
        for v in range(max(0, int(min(ay, by)-r)), min(size, int(max(ay, by)+r)+2)):
            y = v+.5
            lo, hi = max(0, int(min(ax, bx)-r)), min(size, int(max(ax, bx)+r)+2)
            if abs(dy) > 1e-6 and abs(dx) > 1e-6:  # only the columns the strip can reach in this row
                reach = r*ll**.5/abs(dy)
                mid = ax+(y-ay)*dx/dy
                lo, hi = max(lo, int(mid-reach)), min(hi, int(mid+reach)+2)
            for u in range(lo, hi):
                x = u+.5
                t = ((x-ax)*dx+(y-ay)*dy)/ll if ll else 0
                t = 0 if t < 0 else 1 if t > 1 else t
                d = (ax+t*dx-x)**2+(ay+t*dy-y)**2
                if d <= r*r and d < out.get((u, v), 1e9):
                    out[u, v] = d
    return out


dark = lambda c: max(c) < 72 and max(c)-min(c) < 30  # a road
red = lambda c: 40 < c[0] < 120 and c[1] < 45 and c[2] < 45  # a railway
white = lambda c: min(c) > 200 and max(c)-min(c) < 11  # a building; snow and salt are tinted
grey = lambda c: max(c)-min(c) < 16 and 120 < c[0] < 200  # paving, rock, the sides of a bridge
brown = lambda c: abs(c[0]-115) < 16 and abs(c[1]-100) < 14 and abs(c[2]-82) < 16  # a track
SIDES = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def clear(rows, size, job):
    """Takes off the window's picture what doesn't stand. Returns {(u, v): colour} of the changed pixels."""
    new, off, inside = {}, set(), {}
    feet, near = set(), set()  # below a building that stands, and close to one
    for ring in job["houses"]:
        for v, a, b in real.spans(ring):
            feet.update((u, v) for u in range(a, b))
            near.update((u, w) for w in range(v-4, v+5) for u in range(a-4, b+4))
    for ring, colour in job["blocks"]:
        for v, a, b in real.spans(ring):
            if 0 <= v < size:
                for u in range(max(0, a), min(size, b)):
                    inside[u, v] = (255, 255, 255) if (u, v) in feet else colour
    lost = []  # the strips of the lines that are taken off
    for kind, p, tunnel in job["gone"]:
        lost.append((kind, tunnel, strip(p, REACH[kind], size)))
    # distance to a line that stands, only where it matters: near a lost line and on black inside an empty block
    care = {(u >> 4, v >> 4) for _, _, s in lost for u, v in s} | {(u >> 4, v >> 4) for u, v in inside if dark(rows[v][u])}
    band, ways = {}, set()
    for kind, p in job["stand"]:
        r = REACH[kind]
        for a, b in zip(p, p[1:]):
            if kind == 2:
                ways.update(strip([a, b], r, size))
            n = max(1, int(max(abs(b[0]-a[0]), abs(b[1]-a[1])))//24)
            for k in range(n):
                c, d = [(a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t) for t in (k/n, (k+1)/n)]
                if any((i, j) in care for i in range(int(min(c[0], d[0])-r) >> 4, (int(max(c[0], d[0])+r) >> 4)+1) for j in range(int(min(c[1], d[1])-r) >> 4, (int(max(c[1], d[1])+r) >> 4)+1)):
                    for q, e in strip([c, d], r, size).items():
                        if e < band.get(q, 1e9):
                            band[q] = e
    new.update((q, c) for q, c in inside.items() if q not in band or not dark(rows[q[1]][q[0]]))
    rim = new.keys()
    for _ in range(2):
        rim = {(u+i, v+j) for u, v in rim for i, j in SIDES}-new.keys()-off
        rim = {(u, v) for u, v in rim if 0 <= u < size and 0 <= v < size and not (dark(rows[v][u]) or red(rows[v][u]))}
        off |= rim
    if job["open"]:  # drawn buildings outside the survey's blocks: farms, lone houses, airports
        seen = set()
        for v in range(size):
            for u, c in enumerate(rows[v]):
                if min(c) > 200 and max(c)-min(c) < 11 and (u, v) not in seen and (u, v) not in new:
                    part = spread_out((u, v), lambda q: q not in new and white(rows[q[1]][q[0]]), size)
                    seen.update(part)
                    if len(part) < 900:  # one building: it stands when one of the game's is at it
                        lone = [] if any(q in near or q in ways for q in part) else part
                    else:
                        lone = [q for q in part if q not in near and q not in ways]
                    lone = [q for q in lone if job["is_open"](*q)]
                    off.update(lone)
                    if lone and len(lone) == len(part):  # and the yard drawn around it
                        yard = spread_out(next(((a+i, b+j) for a, b in part for i, j in SIDES if 0 <= a+i < size and 0 <= b+j < size and grey(rows[b+j][a+i])), None), lambda q: grey(rows[q[1]][q[0]]) or q in off, size, 2600)
                        off.update(q for q in yard if q not in near)
    for kind, tunnel, s in lost:
        for q, d in s.items():
            c = rows[q[1]][q[0]]
            if d < band.get(q, 1e9) and q not in new and (dark(c) or kind == 6 and red(c) or kind == 5 and (brown(c) or d < 13 and not (white(c) or red(c))) or kind == 2 and white(c) or grey(c) and (tunnel and d < 16 or any(q in b for b in job["bridges"]))):
                off.add(q)
    ring = off
    for _ in range(2):  # the soft edge of what was taken off
        ring = {(u+i, v+j) for u, v in ring for i, j in SIDES}-off-new.keys()
        ring = {(u, v) for u, v in ring if 0 <= u < size and 0 <= v < size and not (dark(c := rows[v][u]) or red(c) or white(c) or band.get((u, v), 99) < 12)}
        off |= ring
    # what lies beside it grows over it
    solid = lambda c: not (dark(c) or red(c) or white(c))
    edge = []
    for u, v in off:
        for i, j in SIDES:
            q = u+i, v+j
            if 0 <= q[0] < size and 0 <= q[1] < size and q not in off:
                c = new.get(q) or rows[q[1]][q[0]]
                if solid(c) and all(solid(new.get(w) or rows[w[1]][w[0]]) for a, b in SIDES if (w := (q[0]+a, q[1]+b)) not in off and 0 <= w[0] < size and 0 <= w[1] < size):
                    edge.append((u, v, c))
    left = set(off)
    while edge:
        on = []
        for u, v, c in edge:
            if (u, v) in left:
                left.discard((u, v))
                new[u, v] = c
                on += [(u+i, v+j, c) for i, j in SIDES if (u+i, v+j) in left]
        edge = on
    for q in left:
        new[q] = GREEN["dark green"]
    return new


def spread_out(start, like, size, most=1e9):
    """The pixels of one kind that hang together with a pixel; none if they are more than wanted."""
    if not start:
        return []
    out, seen = [start], {start}
    for u, v in out:
        for i, j in SIDES:
            q = u+i, v+j
            if q not in seen and 0 <= q[0] < size and 0 <= q[1] < size and like(q):
                seen.add(q)
                out.append(q)
        if len(out) > most:
            return []
    return out


def marks(rows, new, size, job):
    """{(u, v): colour} of what is still to build."""
    out = {}
    for ring in job["areas"]:
        for v, a, b in ring_spans(ring):
            if 0 <= v < size:
                for u in range(max(0, a), min(size, b)):
                    if (u+v+job["shift"]) % 8 < 3:
                        out[u, v] = PINK
    for ring in job["bare"]:
        for v, a, b in ring_spans([ring]):
            if 0 <= v < size:
                for u in range(max(0, a), min(size, b)):
                    if (u-v+job["shift"]) % 8 < 2:
                        out[u, v] = AMBER
    for ring in job["homes"]:
        for v, a, b in real.spans(ring):
            if 0 <= v < size:
                for u in range(max(0, a), min(size, b)):
                    out[u, v] = PALE
    for u0, v0 in job["places"]:
        for v in range(max(0, int(v0-9)), min(size, int(v0+10))):
            for u in range(max(0, int(u0-9)), min(size, int(u0+10))):
                if 6 <= hypot(u+.5-u0, v+.5-v0) <= 8.6:
                    out[u, v] = PINK
    for kind, wide, p in job["build"]:
        dashed = kind == 6
        s = 0.
        for a, b in zip(p, p[1:]):
            d = hypot(b[0]-a[0], b[1]-a[1])
            for q in strip([a, b], wide/2, size):
                c = new.get(q) or rows[q[1]][q[0]]
                if dark(c) and kind != 2:  # the road that stands stays in sight where a new one meets or crosses it
                    continue
                if dashed and (s+((q[0]+.5-a[0])*(b[0]-a[0])+(q[1]+.5-a[1])*(b[1]-a[1]))/(d or 1)) % 14 > 9:
                    continue
                out[q] = PINK
            s += d
    return out


def ring_spans(rings):
    """Like spans, for an outline with holes."""
    from math import ceil
    ys = [p[1] for r in rings for p in r]
    for v in range(ceil(min(ys)-.5), ceil(max(ys)-.5)):
        y, cuts = v+.5, []
        for ring in rings:
            for a, b in zip(ring, ring[1:]+ring[:1]):
                if (a[1] > y) != (b[1] > y):
                    cuts.append(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]))
        cuts.sort()
        for a, b in zip(cuts[::2], cuts[1::2]):
            if ceil(b-.5) > ceil(a-.5):
                yield v, ceil(a-.5), ceil(b-.5)


def window(i, j):
    """The pixels of a map image with M more on every side."""
    import mapcrop
    blank = [OTHER["water"]]*N
    rows = []
    for b, lines in ((-1, range(N-M, N)), (0, range(N)), (1, range(M))):
        parts = [mapcrop.tile(i+a, j+b) if 0 <= i+a < 96 and 0 <= j+b < 96 else None for a in (-1, 0, 1)]
        for v in lines:
            west, mid, east = (p[v] if p else blank for p in parts)
            rows.append(west[N-M:]+mid+east[:M])
    return rows


def draw(job):
    """(number, picture of what stands or None, picture with the marks or None) of one map image."""
    import mapcrop
    t = job["tile"]
    i, j = t % 96, t//96
    u0, v0, size = i*N-M, j*N-M, N+2*M
    move = lambda p: [(a-u0, b-v0) for a, b in p]
    rows = window(i, j)
    here = dict(gone=[(k, move(p), w) for k, p, w in job["gone"]], stand=[(k, move(p)) for k, p in job["stand"]], blocks=[(move(p), c) for p, c in job["blocks"]], houses=[move(p) for p in job["houses"]],
                bridges=[strip(move(p), 14., size) for p in job["bridges"]], open=job["open"], is_open=lambda u, v: is_open((u+u0+.5)/real.PX-24000, 24000-(v+v0+.5)/real.PX),
                areas=[[move(r) for r in a] for a in job["areas"]], bare=[move(r) for r in job["bare"]], homes=[move(p) for p in job["homes"]], places=move(job["places"]), build=[(k, w, move(p)) for k, w, p in job["build"]], shift=(u0+v0) % 8)
    new = clear(rows, size, here)
    pink = marks(rows, new, size, here)
    raster, number = mapcrop.store()
    data, mine = raster[number[t]], mapcrop.tile(i, j)
    inner = lambda found: {(u-M, v-M): c for (u, v), c in found.items() if M <= u < M+N and M <= v < M+N}
    new, pink = inner(new), inner(pink)
    new = {q: c for q, c in new.items() if mine[q[1]][q[0]] != c}
    stands = real.redrawn(mine, data, new) if new else None
    marked = real.redrawn(mine, data, {**new, **pink}) if pink else stands
    return t, stands if stands != data else None, marked if marked != data else None


# ---- all of it ---------------------------------------------------------------------------------------------------------------

def spread(shape, add, r=M):
    """Hands a line or outline in map pixels to every image whose window it may touch."""
    seen = set()
    for a, b in zip(shape, shape[1:]+shape[:1] if len(shape) > 2 and shape[0] == shape[-1] else shape[1:]) if len(shape) > 1 else ((shape[0], shape[0]),):
        n = max(1, int(hypot(b[0]-a[0], b[1]-a[1])/200)+1)
        for k in range(n):
            p, q = [(a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t) for t in (k/n, (k+1)/n)]
            for i in range(floor((min(p[0], q[0])-r) / N), floor((max(p[0], q[0])+r) / N)+1):
                for j in range(floor((min(p[1], q[1])-r) / N), floor((max(p[1], q[1])+r) / N)+1):
                    if 0 <= i < 96 and 0 <= j < 96:
                        seen.add(j*96+i)
    for t in seen:
        add(t)


def over(ring, add):
    """The same for an outline, with the images inside it."""
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    for i in range(max(0, floor((min(us)-M)/N)), min(95, floor((max(us)+M)/N))+1):
        for j in range(max(0, floor((min(vs)-M)/N)), min(95, floor((max(vs)+M)/N))+1):
            add(j*96+i)


def by_region(kind, name, p):
    """A line cut where it passes from one region to the next: [kind, name, points, region]."""
    out = []
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        n = max(1, round(hypot(bx-ax, by-ay)/100))
        for k in range(n):
            a, b = [(ax+t*(bx-ax), ay+t*(by-ay)) for t in (k/n, (k+1)/n)]
            r = areas_.region_at((a[0]+b[0])/2, (a[1]+b[1])/2)
            if out and out[-1][3] == r:
                if k:  # still the same straight piece
                    out[-1][2][-1] = b
                else:
                    out[-1][2].append(b)
            else:
                out.append([kind, name, [a, b], r])
    return out


def still_wanted(build, dropped):
    """The lines still to build: without the railways, a later scope of the owner's (2026-12-31), and without the lines that were looked at and
    left out for a reason (config/dropped_lines.json). A line is known by its kind and its two ends."""
    kinds = {k: n for n, k in enumerate(KINDS)}
    spots = defaultdict(list)
    for d in dropped:
        spots[kinds[d["kind"]]].append((d["a"], d["b"]))
    close = lambda p, q: abs(p[0]-q[0]) < 12 and abs(p[1]-q[1]) < 12
    def out(kind, p):
        return kind == kinds["rail"] or any(close(p[0], a) and close(p[-1], b) or close(p[0], b) and close(p[-1], a) for a, b in spots[kind])
    return [q for q in build if not out(q[0], q[2])]


def bare_blocks(survey_, blocks, wanted):
    """The town blocks that stand bare or nearly so: [shape]. survey_: the rows of gap_survey.py. wanted(x, y): the place stays in the map.
    A block with our own houses, a park or a reason to stay open is none."""
    shapes = {b["id"]: b["shape"] for b in blocks}
    bare = lambda b: not b["buildings"] and not (b["ours"] and b["ours"][0]) or 0 < b["buildings"] < 3 and b["area"] > THIN
    return [shapes[b["id"]] for b in survey_ if b["id"] in shapes and "on purpose" not in b["plan"] and bare(b) and wanted(*b["at"])]


def jobs(pool, report):
    """(one job for each map image with something to change, what the viewer draws, what each region holds)."""
    gone, stand, build = survey()
    later = {int(k) for k, v in areas_.choice().items() if v == "remove"}
    build = [q for b in [*build, *layout.ADDED] for q in by_region(*b)]
    things = read("things")
    row_at = lambda r: ((r[4]+r[8])/2, (r[5]+r[9])/2)
    closed = later | areas_.QUIET
    begun = {q[1] for q in stand}
    build = [q for q in build if q[3] not in areas_.QUIET or q[1] in begun and q[0] != 2]
    away = [q for q in build if q[3] in later]  # kept for the viewer, where the owner may take a region back
    here = [q[:3] for s in stand for q in by_region(*s) if q[3] not in later]
    build, cut, dead, _ = layout.trim(here, build, [row_at(r) for r in things["rows"] if r[1] < 2 or r[1] == 2 and areas_.region_at(*row_at(r)) not in closed],
                                      [(r[2], r[3]) for r in things["places"] if r[0] < 2 or areas_.region_at(r[2], r[3]) not in closed], later)
    left = ROOT/"config/dropped_lines.json"
    build = still_wanted(build, json.loads(left.read_text("utf-8"))["lines"] if left.exists() else [])
    (FOLDER/"trim.json").parent.mkdir(parents=True, exist_ok=True)
    (FOLDER/"trim.json").write_text(json.dumps(dict(about="Lines of the draft layout by tools/pe_layout_trim.py: [kind, name, points, region]", stay=build, go=cut, later=away, standing_dead_ends=dead)), "utf-8")
    blank = lambda t: dict(tile=t, gone=[], stand=[], blocks=[], houses=[], bridges=[], areas=[], bare=[], homes=[], places=[], build=[], open=False)
    out = {}
    put = lambda key, value: lambda t: out.setdefault(t, blank(t))[key].append(value)
    fine = lambda p: [(round(a, 1), round(b, 1)) for a, b in (flat(*q) for q in p)]
    tunnel = {s[0] for s in read("segments") if s[9]}
    for kind, name, p in gone:
        p = fine(p)
        spread(p, put("gone", (kind, p, name in tunnel)))
    for w in read("structures"):
        if w[1] == "bridge" and w[2] and len(w[9]) > 1:
            p = fine(w[9])
            spread(p, put("bridges", p))
    for kind, name, p, region in build:
        p = fine(p)
        spread(p, put("build", (kind, TWIN if kind == 0 and "/" in name else WIDE[kind], p)))
    standing = [fine(zip(r[4::2], r[5::2])) for r in things["rows"] if r[1] < 2]
    homes = [[*r[4:12], areas_.region_at((r[4]+r[8])/2, (r[5]+r[9])/2)] for r in things["rows"] if r[1] == 2]
    homes = [r for r in homes if r[8] not in areas_.QUIET]
    for r in homes:
        if r[8] not in later:
            p = fine(zip(r[0:8:2], r[1:8:2]))
            over(p, put("homes", p))
    places = [[r[2], r[3], r[4], areas_.region_at(r[2], r[3])] for r in things["places"] if r[0] == 2]
    places = [r for r in places if r[3] not in areas_.QUIET and (r[2] != "airstrip" or any(q[0] == 2 and min(hypot(x-r[0], y-r[1]) for x, y in q[2]) < 700 for q in build))]
    for r in places:
        if r[3] not in later:
            p = fine([(r[0], r[1])])
            spread(p, put("places", p[0]))
    # blocks and dirt areas of places still to build
    asked = []
    for b in json.loads((ROOT/"data/city-survey/blocks.json").read_text("utf-8")):
        if b["state"] not in ("built", "finished, unlike the map") and is_open(*b["at"]):
            asked.append(((fine(b["shape"]), b["state"] in ("empty", "blank")), None))
    marked = [q for q in read("areas") if q[1] and is_open(*q[7])]
    for q in marked:
        rings = [fine(r) for r in q[8]]
        asked.append(((rings[0], True), rings))
    for ((ring, _), rings), colour in zip(asked, pool.map(ground, [a for a, _ in asked], 8)):
        if colour:
            over(ring, put("blocks", (ring, colour)))
        if rings and areas_.region_at(*[(sum(q[c] for q in ring)/len(ring)) for c in (0, 1)]) not in later:
            over(ring, put("areas", rings))
    gaps = ROOT/"data/region-plans/gaps.json"
    bare = bare_blocks(json.loads(gaps.read_text("utf-8")).get("blocks", []), json.loads((ROOT/"data/city-survey/blocks.json").read_text("utf-8")),
                       lambda x, y: areas_.region_at(x, y) not in closed) if gaps.exists() else []
    bare = [fine(q) for q in bare]
    for p in bare:
        over(p, put("bare", p))
    report(f"{len(bare)} town blocks bare or thin")
    for t in range(96*96):  # buildings the map draws and the game lacks may lie anywhere in open land
        i, j = t % 96, t//96
        x, y = (i+.5)*500-24000, 24000-(j+.5)*500
        if -6500 < x < 20500 and -13500 < y < 16500 and any(is_open(x+a, y+b) for a in (-240, 0, 240) for b in (-240, 0, 240)):
            out.setdefault(t, blank(t))["open"] = True
    for p in standing:
        over(p, lambda t: t in out and (out[t]["open"] or out[t]["blocks"]) and out[t]["houses"].append(p))
    for kind, name, p in stand:
        p = fine(p)
        spread(p, lambda t: t in out and (out[t]["gone"] or out[t]["blocks"] or kind == 2) and out[t]["stand"].append((kind, p)))
    report(f"{len(gone)} parts of lines to take off, {len(build)} to build, {len(standing)} buildings stand, {sum(bool(o['blocks']) for o in out.values())} images with empty blocks")
    ground_ = [[[[round(c) for c in q] for q in r] for r in a[8]]+[areas_.region_at(*a[7])] for a in marked]
    flat_ = [[k, [round(c) for q in p for c in q], r] for k, _, p, r in build+away]
    inside = areas_.facts(stand, build+away, [((r[4]+r[8])/2, (r[5]+r[9])/2) for r in things["rows"] if r[1] < 2], [((r[0]+r[4])/2, (r[1]+r[5])/2) for r in homes])
    return out, dict(lines=flat_, homes=homes, places=places, areas=ground_, bare=[[round(c) for q in p for c in q] for p in bare], facts=inside)


def base(raster, number, t):
    return sha1(raster[number[t]]).hexdigest()


def sources():
    """Everything the picture depends on, in one key."""
    files = [Path(layout.__file__), Path(areas_.__file__)]+[STORE/f"{n}.json.gz" for n in ("segments", "proposal", "things", "areas", "structures")]+[STORE/"game.json", ROOT/"data/city-survey/blocks.json", ROOT/"config/region_plans.json", ROOT/"config/dropped_lines.json", ROOT/"data/region-plans/gaps.json", areas_.PLACES, areas_.CHOICE]
    return sha1("|".join([str(VERSION), real.key(), *(sha1(f.read_bytes()).hexdigest() if f.exists() else "" for f in files)]).encode()).hexdigest()


def saved():
    file = FOLDER/"tiles.pickle"
    return pickle.loads(file.read_bytes()) if file.exists() else dict(key="", keys={}, stands={}, marked={})


def fresh():
    return saved()["key"] == sources()


def build(report=print):
    """Draws the images that changed. Returns False when there was nothing to do."""
    if not (real.FOLDER/"tiles.pickle").exists() or pickle.loads((real.FOLDER/"tiles.pickle").read_bytes())["key"] != real.key():
        real.build()
    key, old = sources(), saved()
    if old["key"] == key and (STORE/"latest.json.gz").exists():
        return False
    import mapcrop
    setup()
    raster, number = mapcrop.store()
    digest = lru_cache(None)(lambda t: base(raster, number, t))
    with Pool(max(2, min(12, (os.cpu_count() or 4)-2)), setup) as pool:
        work, shown = jobs(pool, report)
        keys = {t: sha1(repr((VERSION, sorted(shut()) if o["open"] else 0, o, [digest((t//96+b)*96+t % 96+a) for a in (-1, 0, 1) for b in (-1, 0, 1) if 0 <= t % 96+a < 96 and 0 <= t//96+b < 96])).encode()).hexdigest() for t, o in work.items()}
        todo = [work[t] for t in sorted(work) if old["keys"].get(t) != keys[t]]
        same = {t for t in work if old["keys"].get(t) == keys[t]}
        stands, marked = ({t: p for t, p in old[n].items() if t in same} for n in ("stands", "marked"))
        report(f"drawing {len(todo)} of {len(work)} map images")
        for t, a, b in pool.imap_unordered(draw, todo, chunksize=6):
            if a:
                stands[t] = a
            if b:
                marked[t] = b
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER/"tiles.pickle").write_bytes(pickle.dumps(dict(key=key, keys=keys, stands=stands, marked=marked)))
    pack = json.dumps(dict(version=int(time.time()), kinds=KINDS, **shown), ensure_ascii=False, separators=(",", ":")).encode()
    (STORE/"latest.json.gz").write_bytes(gzip.compress(pack, 6, mtime=0))
    report(f"{len(stands)} images differ from the Real-map, {len(marked)} with the marks")
    return True


def tiles(marks=False):
    """{tile: picture} where the latest map differs from the corrected pause map; with marks as the pause menu shows it."""
    return {**real.tiles(), **saved()["marked" if marks else "stands"]}


def look(out, pieces, marks=True):
    import mapcrop
    from pe_simple_png import png
    raster, number = mapcrop.store()
    for k, v in tiles(marks).items():
        raster[k], number[k] = v, k
    mapcrop.tile.cache_clear()
    strips = []
    for x, y, size in pieces:
        u, v = map(int, flat(x, y))
        n = int(size*real.PX)
        strips.append([b"".join(bytes(mapcrop.tile(a >> 8, b >> 8)[b & 255][a & 255]) for a in range(u, u+n)) for b in range(v, v+n)])
    png(Path(out), [(b"\xff"*12).join(q) for q in zip(*strips)])


def main():
    args = sys.argv[1:]
    if args[:1] == ["check"]:
        good = fresh()
        print("up to date" if good else "out of date: run pe_latest_map.py")
        raise SystemExit(not good)
    if args[:1] == ["look"]:
        look(args[1], [tuple(map(float, a.split(","))) for a in args[2:]])
        return
    build()
    import pe_map_tiles
    pe_map_tiles.build()


if __name__ == "__main__":
    main()
