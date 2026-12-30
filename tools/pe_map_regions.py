"""The regions of the map viewer, which the owner marks as kept or removed (2026-12-30).

They follow how the land looks in the game (desert, snow, forest, swamp, town), not the city limits. Each is round or oval and about
as large as a normal city.

pe_map_regions.py cut      divide the land again and write config/map_regions.json. Never after the owner has marked regions
pe_map_regions.py rivers   move the borders in the north onto the rivers, so that the edge of the kept land cuts through nothing
pe_map_regions.py list     the regions, their numbers and the owner's choice

The choice is in config/region_choice.json: {number: "keep" | "remove"}. The viewer writes it. It changes nothing in the game.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import floor, hypot
from multiprocessing import Pool
from pathlib import Path
import gzip
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
PLACES, CHOICE, STORE = ROOT/"config/map_regions.json", ROOT/"config/region_choice.json", ROOT/"data/road-network/viewer"
CELL, ACROSS = 125, 2700  # units; a region is about as wide as Los Santos or Las Venturas
LOOK = 34.  # how much colour counts against distance: smaller follows the look more, larger makes rounder regions
JOINED = [((3100, 11700), (2900, 10800)), ((-2300, 500), (-2300, -1000)), ((14100, -7300), (15400, -7700)), ((13800, 12100), (14500, 10900)), ((16000, 12100), (16500, 10300))]  # small pieces that make one region, seen on the picture of 2026-12-30
# the edge of the land that is built now: along the rivers, the bay and the channel beside Carcer City, west to east (draft of 2026-12-30)
EDGE = [(-4300, 9850), (-3300, 9930), (-2720, 9770), (-2470, 9350), (-1970, 9130), (-1300, 9130), (-720, 9300), (-300, 9850), (200, 10100), (1200, 10230), (2200, 10100), (2870, 9680), (3700, 9100), (4370, 8520), (4780, 7930), (5030, 7770), (5900, 7830), (6370, 7520), (6780, 7020), (7030, 6270), (7370, 6070), (8200, 6100), (8620, 5970), (9030, 6600), (8950, 7430), (8750, 7930), (8280, 8270), (8280, 10600), (8780, 11630), (9870, 11550), (10450, 11500), (11170, 11550), (11300, 10600), (12120, 10600), (12530, 10770), (13030, 11100), (13370, 11100), (14370, 11130), (15370, 11180), (15620, 10970), (16370, 10430), (16730, 10180), (17200, 9570), (20700, 9570)]
NORTH = {2, 3, 4, 5, 9, 10, 14, 15, 1}  # what lies beyond it
QUIET = {8, 12, 13}  # open land on this side that the owner had removed: half-built roads are finished there, nothing new is started
OVER = {2: 11, 3: 12, 4: 12, 5: 6, 14: 22, 15: 24, 9: 8, 10: 8, 1: 8, 11: 2, 12: 3, 13: 14, 22: 15, 24: 15, 30: 15, 16: 15, 6: 5, 7: 5, 8: 9, 17: 9}  # where land on the wrong side goes
WHOLE = [((1350, 4550, 2800, 5900), 21)]  # Basin town in one piece
AROUND = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def row(j):
    """Average colour of the land in each cell of one row of game tiles; nothing for water."""
    import pe_map_game as game
    out = {}
    for i in range(-13, 41):
        t = game.tile_of(i, j)
        for r in range(4) if t else ():
            for c in range(4):
                px = [t[0][3*(v*128+u):3*(v*128+u)+3] for v in range(r*32, r*32+32, 4) for u in range(c*32, c*32+32, 4)]
                px = [p for p in px if any(p)]
                dry = [p for p in px if not (p[2] > p[0]+14 and p[2] >= p[1])]
                if len(dry) > .5*max(24, len(px)):
                    out[i*4+c, j*4+3-r] = tuple(sum(p[k] for p in dry)/len(dry) for k in range(3))
    return out


def near(q, r):
    return ((q[0]+a, q[1]+b) for a in range(-r, r+1) for b in range(-r, r+1) if a*a+b*b <= r*r)


def looks():
    """{cell: how it looks}: colour evened out over a few hundred units, and how built up it is."""
    with Pool(6) as pool:
        raw = {k: c for part in pool.map(row, range(-27, 33)) for k, c in part.items()}
    built = Counter()
    for r in json.loads(gzip.decompress((STORE/"things.json.gz").read_bytes()))["rows"]:
        if r[1] < 2:
            built[floor((r[4]+r[8])/2/CELL), floor((r[5]+r[9])/2/CELL)] += 1
    out = {}
    for q in raw:
        around = [raw[n] for n in near(q, 3) if n in raw]
        if len(around) > 6:  # rocks far out in the sea belong to no region
            town = min(1., sum(built[n] for n in near(q, 3))/22)
            out[q] = (*(sum(c[k] for c in around)/len(around) for k in range(3)), 55*town)
    return out


def groups(cells, joined=2):
    """Pieces of land that hang together, across water up to so many cells."""
    left, out = set(cells), []
    while left:
        part = [left.pop()]
        for q in part:
            for n in near(q, joined):
                if n in left:
                    left.discard(n)
                    part.append(n)
        out.append(part)
    return sorted(out, key=len, reverse=True)


def divide(look):
    """{cell: region}: cells drawn to the nearest centre in place and look, as round pieces of about one size."""
    step, cells = ACROSS/CELL, sorted(look)
    many = round(len(cells)/(.72*step*step))
    centres = [min(cells, key=lambda q: hypot(q[0]-48, q[1]-80))]
    reach = {q: hypot(q[0]-centres[0][0], q[1]-centres[0][1]) for q in cells}
    while len(centres) < many:  # well apart
        n = max(cells, key=lambda q: (reach[q], q))
        centres.append(n)
        for q in cells:
            reach[q] = min(reach[q], hypot(q[0]-n[0], q[1]-n[1]))
    centres = [(*c, *look[c]) for c in centres]
    for _ in range(25):
        mine = {q: min(range(len(centres)), key=lambda k: ((q[0]-centres[k][0])**2+(q[1]-centres[k][1])**2)/step/step+sum((a-b)**2 for a, b in zip(look[q], centres[k][2:]))/LOOK/LOOK/4) for q in cells}
        sums = defaultdict(lambda: [0.]*7)
        for q, k in mine.items():
            for n, v in enumerate((*q, *look[q], 1.)):
                sums[k][n] += v
        centres = [tuple(v/s[6] for v in s[:6]) for k, s in sorted(sums.items())]
    for _ in range(4):
        for size in (1, 1):  # loose pieces and ragged borders go to the neighbour
            for k in set(mine.values()):
                for part in groups([q for q in mine if mine[q] == k])[1:]:
                    beside = Counter(mine[n] for q in part for n in near(q, 6) if n in mine and mine[n] != k)
                    if beside:
                        mine.update((q, beside.most_common(1)[0][0]) for q in part)
            mine = {q: Counter(mine[n] for n in near(q, 4) if n in mine).most_common(1)[0][0] for q in mine}
        size = Counter(mine.values())
        small = min(size, key=size.get)
        if size[small] > .3*step*step:
            break
        part = [q for q in mine if mine[q] == small]
        beside = Counter(mine[n] for q in part for n in near(q, 5) if n in mine and mine[n] != small)
        mine.update((q, beside.most_common(1)[0][0]) for q in part)
    return mine


def outlines(mine):
    """{region: closed lines} with the water close to the shore, so that a region is one smooth shape."""
    full, edge = dict(mine), list(mine)
    for _ in range(3):
        on = {}
        for q in edge:
            for a, b in AROUND:
                n = q[0]+a, q[1]+b
                if n not in full:
                    on.setdefault(n, Counter())[full[q]] += 1
        on = {n: c.most_common(1)[0][0] for n, c in on.items()}
        full.update(on)
        edge = list(on)
    out = {}
    for k in set(mine.values()):
        nxt = defaultdict(list)
        for (x, y), v in full.items():
            if v == k:
                for (a, b), p, q in (((0, -1), (x, y), (x+1, y)), ((1, 0), (x+1, y), (x+1, y+1)), ((0, 1), (x+1, y+1), (x, y+1)), ((-1, 0), (x, y+1), (x, y))):
                    if full.get((x+a, y+b)) != k:
                        nxt[p].append(q)
        rings = []
        while nxt:
            at = next(iter(nxt))
            ring = [at]
            while nxt.get(at):
                at_ = nxt[at].pop()
                if not nxt[at]:
                    del nxt[at]
                at = at_
                ring.append(at)
            n = len(ring)-1
            if n >= 24:
                r = 5
                rings.append([(round(sum(ring[(m+o) % n][0]*(r+1-abs(o)) for o in range(-r, r+1))/(r+1)**2*CELL), round(sum(ring[(m+o) % n][1]*(r+1-abs(o)) for o in range(-r, r+1))/(r+1)**2*CELL)) for m in range(0, n, 2)])
        out[k] = sorted(rings, key=len, reverse=True)
    return out


def kind(cells, look):
    r, g, b, town = (sum(look[q][k] for q in cells)/len(cells) for k in range(4))
    return "town" if town > 26 else "snow" if min(r, g, b) > 150 else "desert" if r > g+18 else "rock" if max(r, g, b)-min(r, g, b) < 16 else "dry grassland" if r > .97*g else "forest and grassland"


def cut():
    if CHOICE.exists() and json.loads(CHOICE.read_text("utf-8")).get("choice"):
        raise SystemExit("The owner has marked regions already; the borders stay as they are")
    look = looks()
    mine = divide(look)
    for a, b in JOINED:
        one, other = (mine[min(mine, key=lambda q: hypot((q[0]+.5)*CELL-p[0], (q[1]+.5)*CELL-p[1]))] for p in (a, b))
        mine = {q: one if k == other else k for q, k in mine.items()}
    shapes, held = outlines(mine), defaultdict(list)
    for q, k in mine.items():
        held[k].append(q)
    names = json.loads((ROOT/"config/map_names.json").read_text("utf-8"))["names"]
    order = sorted(held, key=lambda k: (-round(sum(q[1] for q in held[k])/len(held[k])/22), sum(q[0] for q in held[k])/len(held[k])))  # north to south, west to east
    rows = []
    for n, k in enumerate(order, 1):
        at = [round((sum(q[c] for q in held[k])/len(held[k])+.5)*CELL) for c in (0, 1)]
        here = [m["name"] for m in names if mine.get((floor(m["at"][0]/CELL), floor(m["at"][1]/CELL))) == k]
        rows.append(dict(id=n, name=" and ".join(here[:2]) or kind(held[k], look).capitalize(), look=kind(held[k], look), at=at, km2=round(len(held[k])*CELL*CELL/1e6, 1), rings=shapes[k]))
    save(rows)
    print(len(rows), "regions;", " ".join(f"{r['id']}:{r['km2']}" for r in rows))


def beyond(x, y):
    """Whether a place lies north of the edge."""
    ring, inside = [*EDGE, (30000, 30000), (-30000, 30000)], False
    for (ax, ay), (bx, by) in zip(ring, ring[1:]+ring[:1]):
        if (ay > y) != (by > y) and x < (bx-ax)*(y-ay)/(by-ay)+ax:
            inside = not inside
    return inside


def rivers():
    """Moves the borders onto the rivers: land beyond the edge goes to the regions there, land before it to those on this side."""
    look, rows = looks(), regions()
    at = lambda q: ((q[0]+.5)*CELL, (q[1]+.5)*CELL)
    mine = {q: region_at(*at(q)) for q in look}
    for q, k in mine.items():
        x, y = at(q)
        far = beyond(x, y)
        if far != (k in NORTH) and k in OVER and (far or k != 13) and (k != 8 or far):
            mine[q] = 4 if k == 13 and x < 3600 else OVER[k]
        for (a, b, c, d), k in WHOLE:
            if a < x < c and b < y < d:
                mine[q] = k
    for k in sorted(set(mine.values())):  # loose pieces go to the neighbour on their own side
        for part in groups([q for q in mine if mine[q] == k])[1:]:
            beside = Counter(mine[n] for q in part for n in near(q, 6) if n in mine and mine[n] != k and (mine[n] in NORTH) == (k in NORTH))
            if beside:
                mine.update((q, beside.most_common(1)[0][0]) for q in part)
    shapes, held = outlines(mine), defaultdict(list)
    for q, k in mine.items():
        held[k].append(q)
    for r in rows:
        cells = held[r["id"]]
        if r["km2"] != round(len(cells)*CELL*CELL/1e6, 1) or any(beyond(*p) != (r["id"] in NORTH) for ring in r["rings"] for p in ring):
            r.update(at=[round((sum(q[c] for q in cells)/len(cells)+.5)*CELL) for c in (0, 1)], km2=round(len(cells)*CELL*CELL/1e6, 1), rings=shapes[r["id"]], look=kind(cells, look))
    save(rows)
    print(len(rows), "regions;", " ".join(f"{r['id']}:{r['km2']}" for r in rows))


def save(rows):
    PLACES.write_text('{"about": "Regions of the map viewer, cut by tools/pe_map_regions.py from how the land looks in the game. Names may be changed by hand.",\n"regions": [\n'+",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows)+"\n]}\n", "utf-8", newline="\n")


# ---- used by the viewer and the latest map -----------------------------------------------------------------------------------

@lru_cache(None)
def regions():
    return json.loads(PLACES.read_text("utf-8"))["regions"] if PLACES.exists() else []


def choice():
    return json.loads(CHOICE.read_text("utf-8")).get("choice", {}) if CHOICE.exists() else {}


def choose(wanted):
    """Saves the owner's choice for some regions: {number: "keep", "remove" or "" to take it back}. Returns all choices."""
    known = {str(r["id"]) for r in regions()}
    if not isinstance(wanted, dict) or not all(k in known and v in ("keep", "remove", "") for k, v in wanted.items()):
        raise ValueError("no such region or choice")
    now = {k: v for k, v in sorted({**choice(), **wanted}.items(), key=lambda q: int(q[0])) if v}
    new = CHOICE.with_suffix(".new")
    new.write_text(json.dumps(dict(about="The owner's choice for each region of config/map_regions.json, made in the map viewer: keep = build it now, remove = leave it for later.", choice=now), indent=1)+"\n", "utf-8", newline="\n")
    new.replace(CHOICE)
    return now


@lru_cache(200000)
def cell_region(i, j):
    x, y = (i+.5)*50, (j+.5)*50
    best, far = None, 1e18
    for r in regions():
        inside = False
        for ring in r["rings"]:
            for (ax, ay), (bx, by) in zip(ring, ring[1:]+ring[:1]):
                if (ay > y) != (by > y) and x < (bx-ax)*(y-ay)/(by-ay)+ax:
                    inside = not inside
        if inside:
            return r["id"]
        d = (r["at"][0]-x)**2+(r["at"][1]-y)**2
        if d < far:
            best, far = r["id"], d
    return best


def region_at(x, y):
    """Number of the region at a place; out at sea, of the nearest."""
    return cell_region(floor(x/50), floor(y/50))


def facts(stand, build, homes, missing):
    """{region: what stands and what is missing}: km of roads, tracks and rails, and numbers of buildings. A highway drawn as two lines counts twice."""
    out = {r["id"]: dict(stands=[0., 0., 0.], build=[0., 0., 0.], buildings=[0, 0]) for r in regions()}
    for key, rows in (("stands", stand), ("build", build)):
        for kind, _, p, *_ in rows:
            for (ax, ay), (bx, by) in zip(p, p[1:]):
                d = hypot(bx-ax, by-ay)
                n = max(1, round(d/100))
                for k in range(n):
                    t = (k+.5)/n
                    out[region_at(ax+t*(bx-ax), ay+t*(by-ay))][key][2 if kind == 6 else 1 if kind == 5 else 0] += d/n/1000
    for k, rows in enumerate((homes, missing)):
        for x, y in rows:
            out[region_at(x, y)]["buildings"][k] += 1
    return {k: dict(stands=[round(q, 1) for q in v["stands"]], build=[round(q, 1) for q in v["build"]], buildings=v["buildings"]) for k, v in out.items()}


def main():
    if sys.argv[1:] == ["cut"]:
        cut()
    elif sys.argv[1:] == ["rivers"]:
        rivers()
    elif sys.argv[1:] == ["list"]:
        said = choice()
        for r in regions():
            print(r["id"], r["name"], r["km2"], "km2", said.get(str(r["id"]), "not marked"))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
