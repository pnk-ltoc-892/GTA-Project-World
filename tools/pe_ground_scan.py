"""Find land without ground in the installed game, or list what lies at a point.

scan                       every 12.5 units of mapped land, whole map (about two minutes)
scan --box x0 y0 x1 y1     one area only
scan --write inner-gaps-5  also list holes of three points or more as fills for pe_inner_gaps.py
at x,y [x,y ...]           every surface at a point, with its height and model

A point counts as bare only when nothing covers it: not ground, buildings, steep faces, undersides, project
models, or an original model that this reader cannot open (the game draws those). Results go to
analysis/region_boundaries/ground_scan.json. Reads only.
"""
from argparse import ArgumentParser
from collections import defaultdict
from math import floor
from multiprocessing import Pool
from pathlib import Path
import json

from pe_inner_gaps import CELL, surfaces_in
from pe_region_surfaces import Bins, finished_faces, index, upward
from pe_region_terrain import PauseMap, installed_extras

ROOT = Path(__file__).resolve().parents[1]
STEP, TILE, LAND = 12.5, 1000, (-5000, -12000, 19000, 15000)
TITLE = (-10000, -7800, 4700, -6200)  # the pause map's printed name, which is not land
everywhere = lambda x, y: True


def covered_by(faces, wanted):
    """Which of the wanted grid points lie under or over a set of faces, whichever way they face."""
    found = set()
    for (ax, ay, _), (bx, by, _), (cx, cy, _) in faces:
        d = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
        if abs(d) < 1e-3:
            continue
        for i in range(floor(min(ax, bx, cx)/STEP), floor(max(ax, bx, cx)/STEP)+1):
            for j in range(floor(min(ay, by, cy)/STEP), floor(max(ay, by, cy)/STEP)+1):
                if (i, j) in wanted:
                    x, y = (i+.5)*STEP, (j+.5)*STEP
                    u, v = ((x-ax)*(cy-ay)-(cx-ax)*(y-ay))/d, ((bx-ax)*(y-ay)-(x-ax)*(by-ay))/d
                    if u >= 0 and v >= 0 and u+v <= 1:
                        found.add((i, j))
    return found


def scan_tile(corner):
    """Land points of one tile, and those with nothing at all."""
    x0, y0 = corner
    land = PauseMap(ROOT)
    n = round(TILE/STEP)
    points = {(round(x0/STEP)+i, round(y0/STEP)+j) for i in range(n) for j in range(n)}
    points = {k for k in points if not land.wet((k[0]+.5)*STEP, (k[1]+.5)*STEP)
              and not (TITLE[0] < k[0]*STEP < TITLE[2] and TITLE[1] < k[1]*STEP < TITLE[3])}
    if not points:
        return 0, []
    box = x0-20, y0-20, x0+TILE+20, y0+TILE+20
    models, unreadable = finished_faces(ROOT, box)
    models += installed_extras(ROOT, box, everywhere, True)
    left = set(points)
    for *_, faces in models:
        left -= covered_by(faces, left)
        if not left:
            return len(points), []
    for pid, *_ in unreadable:
        a, b, c, d = index(ROOT).execute("select minx,miny,maxx,maxy from placement_spatial where id=?", (pid,)).fetchone()
        left = {k for k in left if not (floor(a/STEP) <= k[0] <= floor(c/STEP) and floor(b/STEP) <= k[1] <= floor(d/STEP))}
    if left:
        cells = {(floor(i*STEP/CELL), floor(j*STEP/CELL)) for i, j in left}
        tops, blocked = surfaces_in((box, cells))
        left = {k for k in left if k not in tops and (floor(k[0]*STEP/CELL), floor(k[1]*STEP/CELL)) not in blocked}
    return len(points), sorted(left)


def groups(points, reach=1):
    left, found = set(points), []
    near = [(i, j) for i in range(-reach, reach+1) for j in range(-reach, reach+1)]
    while left:
        queue = [left.pop()]
        for a, b in queue:
            for i, j in near:
                if (a+i, b+j) in left:
                    left.remove((a+i, b+j))
                    queue.append((a+i, b+j))
        found.append(sorted(queue))
    return sorted(found, key=lambda g: (-len(g), g))


def fills(holes, prefix):
    """Holes of three points or more as entries for config/inner_gaps_N.json."""
    cells = {(floor(i*STEP/CELL), floor(j*STEP/CELL)) for g in holes if len(g) >= 3 for i, j in g}
    return [dict(name=f"{prefix}{n:02}", box=[min(k[0] for k in g)*CELL, min(k[1] for k in g)*CELL, (max(k[0] for k in g)+1)*CELL, (max(k[1] for k in g)+1)*CELL],
                 area=round(len(g)*CELL**2/1e6, 3), cells=g) for n, g in enumerate(groups(cells, 3))]


def scan(box, write):
    x0, y0, x1, y1 = box or LAND
    tiles = [(a*TILE, b*TILE) for a in range(floor(x0/TILE), -floor(-x1/TILE)) for b in range(floor(y0/TILE), -floor(-y1/TILE))]
    with Pool(8) as pool:
        results = pool.map(scan_tile, tiles, 1)
    holes = groups(k for _, bare in results for k in bare)
    area = STEP**2/1e6
    centre = lambda g: [round((sum(k[c] for k in g)/len(g)+.5)*STEP) for c in (0, 1)]
    listed = [dict(points=len(g), at=centre(g)) for g in holes]
    total = sum(len(g) for g in holes)
    print(f"{sum(n for n, _ in results)*area:.2f} km2 of land, {total*area:.3f} km2 bare in {len(holes)} holes, {sum(len(g) > 2 for g in holes)} of three points or more")
    for hole in listed[:20]:
        print(f"  {hole['points']:4} points at {hole['at'][0]}, {hole['at'][1]}")
    (ROOT/"analysis/region_boundaries/ground_scan.json").write_text(json.dumps(dict(box=box or LAND, bare_km2=round(total*area, 4), holes=listed)), "utf-8")
    if write:
        path = ROOT/f"config/{write.replace('-', '_')}.json"
        if path.exists():
            raise SystemExit(f"{path.name} exists already; choose a new set name")
        entries = fills(holes, "h"+chr(97+int(write.rsplit("-", 1)[1]) % 26)+"o")
        path.write_text("[\n"+",\n".join(json.dumps(e) for e in entries)+"\n]\n", "utf-8", newline="\n")
        print(len(entries), "fills written to", path.name)


def surfaces_at(x, y):
    """[(height, kind, model)] from the top down, then the unreadable models near the point."""
    box = x-40, y-40, x+40, y+40
    models, unreadable = finished_faces(ROOT, box)
    models += installed_extras(ROOT, box, everywhere, True)
    found = []
    for pid, kind, title, faces in models:
        bins = Bins()
        for f in faces:
            if upward(f):
                bins.add(f, pid)
        found += [(round(z, 1), kind, title or str(pid)) for z, _ in bins.heights(x, y)]
    return sorted(set(found), reverse=True), [name or str(pid) for pid, name, _ in unreadable]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="action", required=True)
    one = sub.add_parser("scan")
    one.add_argument("--box", nargs=4, type=float)
    one.add_argument("--write", metavar="SET")
    sub.add_parser("at").add_argument("points", nargs="+")
    # Points may start with a minus sign, which argparse would take for an option.
    import sys
    args = parser.parse_args([" "+a if a[:1] == "-" and a[1:2].isdigit() and "," in a else a for a in sys.argv[1:]])
    if args.action == "scan":
        scan(args.box, args.write)
    else:
        for text in args.points:
            x, y = map(float, text.split(","))
            surfaces, unreadable = surfaces_at(x, y)
            print(f"{x:g}, {y:g}:", surfaces or "no ground", *(["| near models only the game can read:", unreadable[:4]] if unreadable else []))
