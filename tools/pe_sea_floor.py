"""Give mapped water a surface to swim in and a solid bottom, wherever one of them is missing.

survey   measure ground and water under the whole pause map (about 75 seconds)
plan     bottom heights and water pieces, with a depth map: analysis/regions/sea-floor/depth.png
report   what is still missing in the last survey
Then pe_region_release.py sea-floor and pe_region_install.py install sea-floor.

Depths follow the original cities. Hilly shores fall away like San Fierro bay, flat ones like Vice City's
beaches. The bottom reaches SHELF from the coast and ends deep, as San Andreas does. It starts just under the
ground that is already there, so the two overlap instead of leaving a slit.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from heapq import heappop, heappush
from math import exp, floor, hypot, sin
from multiprocessing import Pool
from pathlib import Path
import json
import pickle

from pe_region_surfaces import Bins, finished_faces, upward
from pe_region_terrain import PauseMap, installed_extras
from pe_water_plan import cover, without
from pe_water_release import levels
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
NAME = "sea-floor"
FOLDER = ROOT/"analysis/regions"/NAME
STEP, TILE, CELL = 25, 1000, 20
AREA = (-6000, -13000, 21000, 16000)
TITLE = (-10000, -7800, 4700, -6200)  # the pause map's printed name, over open sea
DEEP = -110  # anything lower is a hidden original object, not a bottom
SHELF = 24  # steps from the coast: 600 units
GENTLE = ((0, 2), (25, 6), (50, 7), (100, 8), (200, 10.5), (300, 15), (400, 24), (600, 37), (800, 46), (1200, 60))
STEEP = ((0, 4), (25, 18), (50, 32), (75, 40), (100, 45), (200, 50), (400, 55), (1200, 62))
SIDES = (1, 0), (-1, 0), (0, 1), (0, -1)
AROUND = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
spot = lambda k: ((k[0]+.5)*STEP, (k[1]+.5)*STEP)


def curve(table, x):
    for (a, p), (b, q) in zip(table, table[1:]):
        if x <= b:
            return p+(q-p)*(x-a)/(b-a)
    return table[-1][1]


def survey_tile(corner):
    pause, n = PauseMap(ROOT), TILE//STEP
    cells = [(corner[0]//STEP+i, corner[1]//STEP+j) for i in range(n) for j in range(n)]
    inside = lambda x, y: TITLE[0] < x < TITLE[2] and TITLE[1] < y < TITLE[3]
    wet = {k for k in cells if pause.wet(*spot(k)) or inside(*spot(k))}
    box = corner[0]-5, corner[1]-5, corner[0]+TILE+5, corner[1]+TILE+5
    models = finished_faces(ROOT, box)[0]+installed_extras(ROOT, box, lambda x, y: True, True)
    bins = Bins()
    for pid, kind, name, faces in models:
        for f in faces:
            if upward(f):
                bins.add(f, (kind, name or str(pid)))
    heights = {k: tuple(sorted((round(z, 1), *owner) for z, owner in bins.heights(*spot(k)))) for k in cells} if models else {}
    return {k: v for k, v in heights.items() if v}, wet


def survey():
    tiles = [(x, y) for x in range(AREA[0], AREA[2], TILE) for y in range(AREA[1], AREA[3], TILE)]
    ground, wet = {}, set()
    with Pool(8) as pool:
        for a, b in pool.imap_unordered(survey_tile, tiles):
            ground.update(a)
            wet |= b
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER/"survey.pickle").write_bytes(pickle.dumps((ground, wet)))


def solid_land():
    """Test for places where water could lie unseen: every surface there and around it is above the sea."""
    ground, wet = pickle.loads((FOLDER/"survey.pickle").read_bytes())
    above = {k for k, rows in ground.items() if rows[0][0] > .3}
    high = {k for k in above if ground[k][0][0] > .8 and all((n := (k[0]+a, k[1]+b)) in above or n in wet for a, b in AROUND)}
    return lambda x, y: (floor(x/STEP), floor(y/STEP)) in high


def water_levels():
    """Water height by survey cell, from the installed water file."""
    found, low, high = {}, (AREA[0]//STEP, AREA[1]//STEP), (AREA[2]//STEP, AREA[3]//STEP)
    for x0, y0, x1, y1, z in levels((game_folder(ROOT)/"data/water.dat").read_bytes()):
        for i in range(max(low[0], floor(x0/STEP+.5)), min(high[0], floor(x1/STEP+.5))):
            for j in range(max(low[1], floor(y0/STEP+.5)), min(high[1], floor(y1/STEP+.5))):
                found[i, j] = max(z, found.get((i, j), -999))
    return found


def spread(sources, inside, limit=10**6):
    """Straight distance in steps to the nearest source, and which one, walking inside a set."""
    found, queue = {k: (0., k) for k in sources}, [(0., k, k) for k in sorted(sources)]
    while queue:
        d, k, source = heappop(queue)
        if (d, source) != found[k]:
            continue
        for a, b in AROUND:
            n = k[0]+a, k[1]+b
            if n in inside:
                far = hypot(n[0]-source[0], n[1]-source[1])
                if far <= limit and (n not in found or far < found[n][0]-1e-9):
                    found[n] = far, source
                    heappush(queue, (far, n, source))
    return found


def groups(cells):
    left, found = set(cells), []
    while left:
        queue = [left.pop()]
        for i, j in queue:
            for a, b in AROUND:
                if (i+a, j+b) in left:
                    left.remove((i+a, j+b))
                    queue.append((i+a, j+b))
        found.append(queue)
    return sorted(found, key=len, reverse=True)


def bed(rows):
    """Height of the bottom among the surfaces at a point, or None."""
    below = [r[0] for r in rows if DEEP < r[0] < .5]
    return below[-1] if below else None


def bottomless(ground, wet):
    """Wet cells to give a bottom, and steps from the coast."""
    dry = [(k[0]+a, k[1]+b) for k in wet for a, b in SIDES]  # the map's own shoreline
    dry = {k for k in dry if k not in wet and AREA[0] <= k[0]*STEP < AREA[2] and AREA[1] <= k[1]*STEP < AREA[3]}
    coast = spread(dry, wet)
    distance = {k: d for k, (d, _) in coast.items() if d}
    solid = {k for k in wet if k in ground and (bed(ground[k]) is not None or ground[k][0][1] in ("terrain", "vegetation"))}
    near = {k for k in distance if distance[k] <= SHELF}
    # Bays wider than twice the shelf are filled to the middle; the open sea is not.
    middle = {k for k in distance if distance[k] > SHELF}
    edge = lambda g: any(k[0]*STEP <= AREA[0]+50 or k[1]*STEP <= AREA[1]+50 or (k[0]+1)*STEP >= AREA[2]-50 or (k[1]+1)*STEP >= AREA[3]-50 for k in g)
    open_sea = set()
    for g in groups(middle):
        if edge(g):
            open_sea |= set(g)
    missing = {k for g in groups((near | middle-open_sea)-solid) if len(g) >= 6 for k in g}
    return missing, distance, coast, open_sea


def heights(ground, wet, missing, distance, coast, open_sea):
    """Bottom heights on the missing cells and on two rings that slip under what is there."""
    # How hilly the nearest coast is: mean ground within 150 units, smoothed along the shore.
    hills = {}
    def hilly(k):
        if k not in hills:
            rows = [ground[n][-1][0] for a in range(-6, 7, 2) for b in range(-6, 7, 2) if (n := (k[0]+a, k[1]+b)) in ground and n not in wet]
            hills[k] = max(0., min(1., (sum(rows)/len(rows)-7)/20)) if rows else 0.
        return hills[k]
    steep = {k: hilly(coast[k][1]) for k in missing}
    for _ in range(12):
        steep = {k: sum(steep.get((k[0]+a, k[1]+b), v) for a, b in SIDES)/4 for k, v in steep.items()}
    seaward = spread([k for k in open_sea if any((k[0]+a, k[1]+b) in missing for a, b in SIDES)], missing, 7)
    def wanted(k):
        d, w = distance[k]*STEP, steep[k]
        if max(distance.get((k[0]+a, k[1]+b), 0) for a in range(-8, 9, 4) for b in range(-8, 9, 4)) <= 2:
            w *= .3  # creeks stay shallow
        z = (1-w)*curve(GENTLE, d)+w*curve(STEEP, d)
        if k in seaward:  # the outer edge ends out of sight
            z += max(0, 58-z)*(1-seaward[k][0]/7)
        return -z-1.1*sin(k[0]/3.1)*sin(k[1]/3.7)-.7*sin(k[0]/1.7+k[1]/2.3)*(d > 60)
    z = {k: wanted(k) for k in missing}
    rim = {}
    for k in missing:
        near = [v for a, b in SIDES if (n := (k[0]+a, k[1]+b)) in ground and n in wet and (v := bed(ground[n])) is not None]
        if near:
            rim[k] = sum(near)/len(near)-z[k]
    for k, (d, source) in spread(list(rim), missing, 24).items():
        z[k] += rim[source]*exp(-d*STEP/110)
    for _ in range(8):
        z = {k: v if k in rim else (2*v+sum(z.get((k[0]+a, k[1]+b), v) for a, b in SIDES))/6 for k, v in z.items()}
    z = {k: min(v, -3 if distance[k] > 1.5 else -2.4) for k, v in z.items()}
    ring, inner = set(), set(missing)
    for depth in (1, 2):
        ring = {(k[0]+a, k[1]+b) for k in inner for a, b in AROUND}-set(z)
        for k in ring:
            rows = [r for r in ground.get(k, ()) if r[0] > DEEP]
            if not rows:  # open water beyond the shelf
                around = [z[n] for a, b in AROUND if (n := (k[0]+a, k[1]+b)) in z]
                z[k] = (sum(around)/len(around)-2) if around else -60.
                continue
            lowest = min(seen(near) for a, b in [(0, 0)]+AROUND*(depth == 2) if (near := [r[0] for r in ground.get((k[0]+a, k[1]+b), ()) if r[0] > DEEP]))-(depth == 2)
            z[k] = min(lowest-.8, -1.5) if lowest < 6 else -1.5
        inner = ring
    return {k: round(v*128)/128 for k, v in z.items()}, steep


def mesh(missing, z):
    """Triangles over the missing cells and one ring around them."""
    grown = missing | {(k[0]+a, k[1]+b) for k in missing for a, b in AROUND}
    quads = {(i-a, j-b) for i, j in grown for a in (0, 1) for b in (0, 1)}
    quads = [q for q in sorted(quads) if all((q[0]+a, q[1]+b) in z for a in (0, 1) for b in (0, 1))]
    order = sorted({(i+a, j+b) for i, j in quads for a in (0, 1) for b in (0, 1)})
    number = {k: n for n, k in enumerate(order)}
    triangles = []
    for i, j in quads:
        a, b, c, d = number[i, j], number[i+1, j], number[i+1, j+1], number[i, j+1]
        # The diagonal that bends less.
        if abs(z[i, j]-z[i+1, j+1]) <= abs(z[i+1, j]-z[i, j+1]):
            triangles += [(a, b, c), (a, c, d)]
        else:
            triangles += [(a, b, d), (b, c, d)]
    return [(*spot(k), z[k]) for k in order], triangles, order


def surfaces(ground, wet, present, ponds):
    """Water rectangles for mapped water that has none, and for the listed ponds at their own height."""
    pause = PauseMap(ROOT)
    near = lambda i, j: ground.get((floor((i+.5)*CELL/STEP), floor((j+.5)*CELL/STEP)))
    taken = {}
    for box in present:
        for i in range(max(AREA[0]//CELL, floor(box[0]/CELL)), min(AREA[2]//CELL, -floor(-box[2]/CELL))):
            for j in range(max(AREA[1]//CELL, floor(box[1]/CELL)), min(AREA[3]//CELL, -floor(-box[3]/CELL))):
                taken.setdefault((i, j), []).append(box)
    whole = {k for k, rows in taken.items() if any(b[0] <= k[0]*CELL and b[1] <= k[1]*CELL and b[2] >= (k[0]+1)*CELL and b[3] >= (k[1]+1)*CELL for b in rows)}
    in_pond = lambda x, y: any(p["box"][0] < x < p["box"][2] and p["box"][1] < y < p["box"][3] for p in ponds)
    need, pits = set(), set()
    for i in range(AREA[0]//CELL, AREA[2]//CELL):
        for j in range(AREA[1]//CELL, AREA[3]//CELL):
            if (i, j) in whole:
                continue
            x, y = (i+.5)*CELL, (j+.5)*CELL
            wet = pause.wet(x, y) or TITLE[0] < x < TITLE[2] and TITLE[1] < y < TITLE[3]
            rows = near(i, j)
            if wet and not in_pond(x, y) and not (rows and rows[0][0] > 3 and rows[0][1] == "terrain"):
                need.add((i, j))
            elif rows and any(DEEP < r[0] < .3 for r in rows):
                pits.add((i, j))
    need = {k for g in groups(need) if len(g) >= 4 for k in g}
    # Low ground beside the water that the map calls land: the water runs on until the ground rises out of it.
    edge, flooded = need | whole, set()
    for _ in range(8):
        edge = {(i+a, j+b) for i, j in edge for a, b in SIDES} & pits-whole-flooded
        edge = {k for k in edge if (rows := near(*k)) and -25 < rows[0][0] and rows[-1][0] < .3 and not any("road" in r[2].lower() for r in rows)}
        flooded |= edge
    need |= flooded
    pits -= flooded
    shore = {(i+a, j+b) for i, j in need for a, b in AROUND}-pits-whole
    wanted = need | shore
    boxes = []
    for box in cover(wanted, set()):
        part = [v*CELL for v in box]
        touching = {b for i in range(box[0], box[2]) for j in range(box[1], box[3]) for b in taken.get((i, j), ())}
        boxes += without(part, sorted(touching))
    boxes = [[int(v) for v in b] for b in boxes if min(b[2]-b[0], b[3]-b[1]) >= 4]
    for p in ponds:
        boxes.append([*p["box"], p["level"]])
    return sorted(boxes)


def seen(rows):
    """The surface a swimmer meets: the bottom if there is one, or else the lowest ground above water."""
    return max((h for h in rows if h < .5), default=None) if min(rows) < .5 else min(rows)


def poke_tile(job):
    """Where the new bottom would show above ground that is already there: {node: how far to lower it}."""
    corner, quads = job
    box = corner[0]-5, corner[1]-5, corner[0]+TILE+30, corner[1]+TILE+30
    bins, lower = Bins(), {}
    for _, _, _, faces in finished_faces(ROOT, box)[0]+installed_extras(ROOT, box, lambda x, y: True, True):
        for f in faces:
            if upward(f):
                bins.add(f)
    for (i, j), z in quads:
        excess = 0
        for u in (.02, .25, .5, .75, .98):
            for v in (.02, .25, .5, .75, .98):
                here = (z[0]*(1-u)+z[1]*u)*(1-v)+(z[3]*(1-u)+z[2]*u)*v
                rows = [h for h, _ in bins.heights((i+.5+u)*STEP, (j+.5+v)*STEP) if h > DEEP]
                if rows and here > (shown := seen(rows))-.3:
                    excess = max(excess, min(25, here-shown+.8))
        if excess:
            for k in ((i, j), (i+1, j), (i+1, j+1), (i, j+1)):
                lower[k] = max(excess, lower.get(k, 0))
    return lower


def pokes(ground, missing, z):
    """Check every square of the bottom that touches finished ground."""
    jobs = defaultdict(list)
    grown = missing | {(k[0]+a, k[1]+b) for k in missing for a, b in AROUND}
    for i, j in {(i-a, j-b) for i, j in grown for a in (0, 1) for b in (0, 1)}:
        nodes = (i, j), (i+1, j), (i+1, j+1), (i, j+1)
        if all(k in z for k in nodes) and any((i+a, j+b) in ground for a in (-1, 0, 1, 2) for b in (-1, 0, 1, 2)):
            jobs[floor(i*STEP/TILE)*TILE, floor(j*STEP/TILE)*TILE].append(((i, j), [z[k] for k in nodes]))
    found = {}
    with Pool(8) as pool:
        for lower in pool.imap_unordered(poke_tile, sorted(jobs.items(), key=lambda t: -len(t[1]))):
            for k, v in lower.items():
                found[k] = max(v, found.get(k, 0))
    return found


def plan():
    from pe_region_stage import save
    from pe_simple_png import png
    ground, wet = pickle.loads((FOLDER/"survey.pickle").read_bytes())
    regions = json.loads((ROOT/"config/regions.json").read_text("utf-8"))
    region = regions[NAME]
    missing, distance, coast, open_sea = bottomless(ground, wet)
    z, steep = heights(ground, wet, missing, distance, coast, open_sea)
    for _ in range(2):
        found = pokes(ground, missing, z)
        print(len(found), "points of the bottom lowered, by up to", round(max(found.values(), default=0), 1), flush=True)
        for k, v in found.items():
            z[k] = round((z[k]-v)*128)/128
    points, triangles, order = mesh(missing, z)
    # Texture by slope and depth: sand on the shelf, rock on steep drops, darker soil in the deep.
    slope = [max(points[i][2] for i in t)-min(points[i][2] for i in t) for t in triangles]
    middle = [sum(points[i][2] for i in t)/3 for t in triangles]
    base = ["rock" if s > 17 else "deep" if m < -34 else "sand" for s, m in zip(slope, middle)]
    plan = dict(points=points, triangles=triangles, stacks=[[c] for c in base], cover=base, weights=[{} for _ in points], owners={}, order=["sand", "deep", "rock"],
                origin=(STEP/2, STEP/2), step=STEP, land=set(missing), z=z, domain=set(missing), top={}, keep=[list(AREA)])
    (FOLDER/"plan.pickle").write_bytes(pickle.dumps(plan))
    data = (game_folder(ROOT)/"data/water.dat").read_bytes()
    boxes = surfaces(ground, wet, [b[:4] for b in levels(data)], region.get("ponds", ()))
    region["water"] = boxes
    save(regions)
    deep = sorted(z[k] for k in missing)
    print(json.dumps(dict(bottom_km2=round(len(missing)*STEP**2/1e6, 1), triangles=len(triangles), depth_10_50_90=[round(deep[int(len(deep)*q)], 1) for q in (.1, .5, .9)],
                          water_pieces=len(boxes), water_km2=round(sum((b[2]-b[0])*(b[3]-b[1]) for b in boxes)/1e6, 1), covers=Counter(base))))
    rows = []
    for j in range(AREA[3]//STEP-1, AREA[1]//STEP-1, -1):
        row = bytearray()
        for i in range(AREA[0]//STEP, AREA[2]//STEP):
            k = i, j
            here = z.get(k) if k in missing else bed(ground.get(k, ())) if k in wet else None
            if here is not None:
                t = max(0., min(1., -here/60))
                color = (int(150*(1-t)), int(225-150*t), 255-int(70*t)) if k in missing else (int(110-70*t), int(150-90*t), int(160-60*t))
            else:
                color = (12, 25, 60) if k in wet and k not in ground else (84, 96, 66)
            row += bytes(color)
        rows.append(bytes(row))
    png(FOLDER/"depth.png", rows)


def report():
    ground, wet = pickle.loads((FOLDER/"survey.pickle").read_bytes())
    missing, distance, _, _ = bottomless(ground, wet)
    water = water_levels()
    dry = {k for k in distance if k not in water and not (k in ground and ground[k][0][0] > 3)}
    print(f"no bottom: {len(missing)*STEP**2/1e6:.2f} km2; no water surface: {len(dry)*STEP**2/1e6:.2f} km2")
    for title, cells in (("no bottom", missing), ("no surface", dry)):
        for g in groups(cells)[:8]:
            k = g[len(g)//2]
            print(f"  {title}: {len(g)} cells near {spot(k)[0]:.0f}, {spot(k)[1]:.0f}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=("survey", "plan", "report"))
    dict(survey=survey, plan=plan, report=report)[parser.parse_args().action]()
