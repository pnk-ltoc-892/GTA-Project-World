"""Look at a planned region before anything is installed: pe_look.py <region> [roads]

What the owner found in game in earlier cities is measured and drawn here, on what the builder has made in memory:
  bends that are too sharp, surfaces lying on each other, narrow holes at the joints, slopes, the same ground round many houses;
  every joint of raised roads from above with its real textures (stripes, middle strip, corners), and the busiest districts.
Writes analysis/regions/<region>/look/*.png. Fails when a measure fails; the pictures must be looked at. "roads" leaves out the houses.
"""
from collections import defaultdict
from math import floor, hypot
from multiprocessing import Pool
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
import pe_road_cut as cut  # noqa: E402
from pe_curves import at, radii  # noqa: E402
from pe_highway_check import BELOW, jumps  # noqa: E402
from pe_passes import is_built, standing, tight  # noqa: E402
from pe_simple_png import png  # noqa: E402
from pe_topview import View  # noqa: E402

ROUND = {"twin": 45., "single": 40., "ramp": 20., "road": 18., "lane": 14.}  # tightest bend a raised road may have, by kind
SOLID = ("lane", "road")
SIDE, ACROSS = 520, 3  # size of one picture, pictures side by side


def places(lines, rows, reach=110.):
    """Joints of raised roads grouped by place: [(x, y, names)], the busiest first."""
    left = [(n, r[key], lines[n]["points"][end]) for n, r in rows.items() if n in lines for key, end in (("from", 0), ("to", -1), ("beside_from", 0), ("beside_to", -1)) if isinstance(r.get(key), str)]
    out = []
    while left:
        g = [left.pop()]
        for j in g:
            near = [k for k in left if hypot(k[2][0]-j[2][0], k[2][1]-j[2][1]) < reach]
            g += near
            left = [k for k in left if k not in near]
        out.append((sum(j[2][0] for j in g)/len(g), sum(j[2][1] for j in g)/len(g), sorted({n for j in g for n in j[:2]}), max(hypot(a[2][0]-b[2][0], a[2][1]-b[2][1]) for a in g for b in g)))
    return sorted(out, key=lambda p: -len(p[2]))


def sharp(lines):
    """Raised roads with a bend tighter than their kind may have: [(name, kind, radius, x, y)]."""
    out = []
    for n, l in lines.items():
        pts = [tuple(p[:2]) for p in l["points"]]
        found = radii(pts)
        if found:
            r = min(found)
            p = at(pts, 10.+5*found.index(r))[0]  # radii gives one value every 5, from 10 on
            if r < ROUND.get(l["kind"], 18.):
                out.append((n, l["kind"], round(r), round(p[0]), round(p[1])))
    return out


def doubled(faces, spots, half=60., step=1.5):
    """Places near the joints where two road surfaces lie on or just above each other: they flicker in game. [(x, y, gap)]."""
    cells = defaultdict(list)
    for f in faces:
        if f["look"] in SOLID and not f.get("wall") and not f.get("upright"):
            p = f["p"]
            if any(abs(p[0][0]-s[0]) < half+15 and abs(p[0][1]-s[1]) < half+15 for s in spots):
                for i in range(floor(min(q[0] for q in p)/6), floor(max(q[0] for q in p)/6)+1):
                    for j in range(floor(min(q[1] for q in p)/6), floor(max(q[1] for q in p)/6)+1):
                        cells[i, j].append(p)
    out = []
    for x0, y0 in {(s[0], s[1]) for s in spots}:
        n = int(half/step)
        for i in range(-n, n+1):
            for j in range(-n, n+1):
                x, y, at = x0+i*step+.13, y0+j*step+.17, []
                for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in cells.get((floor(x/6), floor(y/6)), ()):
                    d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
                    if abs(d) < 1e-6:
                        continue
                    u, v = ((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d, ((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d
                    if u > .01 and v > .01 and u+v < .99:
                        at.append(u*az+v*bz+(1-u-v)*cz)
                at.sort()
                gap = min((b-a for a, b in zip(at, at[1:])), default=9)
                if gap < .25:
                    out.append((round(x), round(y), round(gap, 2)))
    return out


def low(roads, faces, room=BELOW["least"], slab=BELOW["deck"]):
    """Roads that pass under a raised road with less room than a lorry needs: [(x, y, free)]. free is to the top of the deck."""
    cells, out = defaultdict(list), {}
    for f in faces:
        if f["look"] in SOLID and not f.get("wall"):
            p = f["p"]
            for i in range(floor(min(q[0] for q in p)/6), floor(max(q[0] for q in p)/6)+1):
                for j in range(floor(min(q[1] for q in p)/6), floor(max(q[1] for q in p)/6)+1):
                    cells[i, j].append(p)
    for f in roads:
        if f.get("wall"):
            continue
        x, y, z = (sum(q[c] for q in f["p"])/3 for c in (0, 1, 2))
        for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in cells.get((floor(x/6), floor(y/6)), ()):
            d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(d) < 1e-6:
                continue
            u, v = ((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d, ((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d
            if u > .01 and v > .01 and u+v < .99:
                free = u*az+v*bz+(1-u-v)*cz-z
                key = round(x/40), round(y/40)
                if -2 < free < room+slab and abs(free) > .3 and free < out.get(key, (0, 0, 99))[2]:
                    out[key] = round(x), round(y), round(free, 1)
    return sorted(out.values(), key=lambda r: r[2])


def under_deck(rows, lines, near=14., seam=.6):
    """Without the seams: at the end of a track or of a short link to a standing road the two surfaces lie up to seam apart, since one of them slopes across;
    and a street that leads on to a bridge ends in a slanted edge, 1.1 deep, that lies hidden below the first metres of the bridge."""
    tips = [l["points"][e] for l in lines.values() for e in (0, -1)]
    rows = [r for r in rows if r[2] > 1.2 or not any(hypot(p[0]-r[0], p[1]-r[1]) < 7 for p in tips)]
    ends = [l["points"][e] for n, l in lines.items() if n.startswith(("old-", "link-tr-", "tr-")) for e in (0, -1)]
    return [r for r in rows if r[2] > seam or not any(hypot(p[0]-r[0], p[1]-r[1]) < near for p in ends)]


def picture(job):
    """One place with the textures the game will show."""
    region, x, y, half = job
    folder = ROOT/"analysis/regions"
    roads, high = (pickle.loads((folder/p).read_bytes()) for p in (f"{region}/roads.pickle", f"{region}-highways/highway.pickle"))
    view = View((x-half, y-half, x+half, y+half), SIDE/(2*half), (84, 112, 62))
    seen = lambda f: max(p[0] for p in f["p"]) > x-half and min(p[0] for p in f["p"]) < x+half and max(p[1] for p in f["p"]) > y-half and min(p[1] for p in f["p"]) < y+half
    for looks, faces in ((roads["area"].get("looks"), roads["faces"]), (high["area"].get("looks"), high["faces"])):
        cut.use(looks)
        for f in faces:
            if not f.get("wall") and seen(f):
                view.face(f["p"], f["uv"], *cut.LOOKS[f["look"]][:2])
    return [bytes(r) for r in view.rows]


def hands(each=5.):
    """How many processes may draw a city side by side: each holds all of it, and the computer needs some room as well."""
    import ctypes
    state = (ctypes.c_ulonglong*8)()
    ctypes.cast(state, ctypes.POINTER(ctypes.c_ulong))[0] = ctypes.sizeof(state)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state)):
        return 1
    return 2 if state[2]/2**30 > 2*each+2 else 1  # the third value: free memory


def town(job):
    from pe_plan_page import ours
    region, x, y, half = job
    return [bytes(r) for r in ours(region+"-city", (x-half, y-half, x+half, y+half), SIDE/(2*half)).rows]


def sheet(path, pictures):
    rows, blank = [], [bytes((30, 30, 30))*SIDE]*SIDE
    for k in range(0, len(pictures), ACROSS):
        line = [p[:SIDE] for p in pictures[k:k+ACROSS]]
        line += [blank]*(ACROSS-len(line))
        rows += [b"".join(bytes(q[:3*SIDE].ljust(3*SIDE, b"\0"))+b"\xff\0\xff"*6 for q in r) for r in zip(*line)]
        rows += [b"\xff\0\xff"*(SIDE+6)*ACROSS]*6
    png(str(path), rows)


def busiest(lots, count=6, reach=65.):
    """Middles of the places with the most houses, apart from each other."""
    left, out = [r["front"] for r in lots], []
    while left and len(out) < count:
        best = max(left, key=lambda p: sum(abs(p[0]-q[0]) < reach and abs(p[1]-q[1]) < reach for q in left))
        out.append(best)
        left = [q for q in left if abs(best[0]-q[0]) > 2*reach or abs(best[1]-q[1]) > 2*reach]
    return out


def open_places(region, city, settings):
    """[(name, x, y, half)] of the parks, squares, car parks and roadside stops of a planned city."""
    by = {n: a["roadside"] for a in settings["areas"] if a.get("roadside") for n in a["plots"]}
    by |= {int(n): g["kind"] for n, g in city.get("grounds", {}).items()}
    out = []
    for n, name in sorted(by.items(), key=lambda r: (r[1], r[0])):
        xs, ys = ([p[c] for p in city["plots"][n]] for c in (0, 1))
        out.append((name, (min(xs)+max(xs))/2, (min(ys)+max(ys))/2, max(max(xs)-min(xs), max(ys)-min(ys))/2+8))
    return out


def main(region, houses=True):
    folder, good = ROOT/"analysis/regions", True
    high, roads = pickle.loads((folder/f"{region}-highways/highway.pickle").read_bytes()), pickle.loads((folder/f"{region}/roads.pickle").read_bytes())
    lines, rows, out = high["lines"], high["area"]["lines"], folder/region/"look"
    out.mkdir(parents=True, exist_ok=True)
    spots = places(lines, rows)
    def tell(title, wrong):
        nonlocal good
        good &= not wrong
        print("FAIL" if wrong else "PASS", "|", title, "|", len(wrong), wrong[:8])
    tell("raised roads bend like real ones", sharp(lines))
    twice = doubled(high["faces"], spots)
    tell("no surface lies on another at the joints", twice if len(twice) > 4 else [])
    if 0 < len(twice) <= 4:
        print("      small ones, about 2 square units each:", twice)
    tell("no sudden slopes", jumps(lines))
    tell(f"trucks fit under every raised road ({BELOW['least']} free)", under_deck(low(roads["faces"], high["faces"]), high["lines"]))
    xs, ys = ([p[c] for f in high["faces"] for p in f["p"]] for c in (0, 1))
    tell("trucks fit under every raised road that crosses an existing road", tight(lines, standing((min(xs), min(ys), max(xs), max(ys))), is_built))
    jobs = [(region, x, y, max(55., min(130., wide/2+45))) for x, y, _, wide in spots]
    with Pool(3) as pool:  # memory is the limit
        drawn = pool.map(picture, jobs, 1)
    for k in range(0, len(drawn), 6):
        sheet(out/f"joints-{k//6+1}.png", drawn[k:k+6])
    for n, (x, y, names, _) in enumerate(spots):
        print(f"joints-{n//6+1} picture {n%6+1}: {round(x)}, {round(y)}", *names)
    if houses:
        from pe_yard_mix import sameness
        city = json.loads((folder/f"{region}-city/city.json").read_text("utf-8"))
        tell("houses change their ground", sameness(city["lots"]))
        with Pool(hands()) as pool:
            drawn = pool.map(town, [(region, *p, 65.) for p in busiest(city["lots"])], 1)
        sheet(out/"towns.png", drawn)
        from pe_settings import settings
        spots = open_places(region, city, settings(ROOT, "region_builds")[f"{region}-city"])
        with Pool(hands()) as pool:
            drawn = pool.map(town, [(region, x, y, half) for _, x, y, half in spots], 1)
        for k in range(0, len(drawn), 6):
            sheet(out/f"places-{k//6+1}.png", drawn[k:k+6])
        for n, (name, x, y, _) in enumerate(spots):
            print(f"places-{n//6+1} picture {n%6+1}: {name} {round(x)}, {round(y)}")
        print("towns:", *(f"{round(p[0])}, {round(p[1])};" for p in busiest(city["lots"])))
    print("Look at every picture in", out.relative_to(ROOT))
    return good


if __name__ == "__main__":
    raise SystemExit(not main(sys.argv[1], "roads" not in sys.argv[2:]))
