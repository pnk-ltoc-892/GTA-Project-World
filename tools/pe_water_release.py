"""Add a region's missing water rectangles to the installed water file, as a reversible release.

The rectangles come from "water" in config/regions.json. Existing water is left as it is.
Only stages a package; pe_construction_trial.py rehearses, applies and rolls back.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from math import ceil, floor
from pathlib import Path
import json

from pe_landmass_atlas import write
from pe_region_terrain import region_config
from pe_road_approach import active_package
from pe_stock_junction_release import publish
from pe_world_build import digest, encoded, load
from pe_original import original_file
from pe_where import game as game_folder
HALF, LIST_LIMIT, CORNER_LIMIT = 24000, 9999, 15200  # half the water map, and "Water quads and triangles list" and "Water vertices" in the limit adjuster settings


def rectangles(data):
    """Bounds (x0, y0, x1, y1) of the axis-aligned four-corner pieces."""
    found = []
    for line in data.decode("ascii").splitlines()[1:]:
        row = [float(v) for v in line.split()]
        if len(row) == 29:
            xs, ys = row[0:28:7], row[1:28:7]
            if len(set(xs)) == len(set(ys)) == 2:
                found.append((min(xs), min(ys), max(xs), max(ys)))
    return found


def levels(data):
    """Bounds and height (x0, y0, x1, y1, z) of every piece, triangles included."""
    rows = [[float(v) for v in line.split()] for line in data.decode("ascii").splitlines()[1:]]
    rows = [(r[0:len(r)//7*7:7], r[1:len(r)//7*7:7], r[2]) for r in rows if len(r) > 20]
    return [(min(xs), min(ys), max(xs), max(ys), z) for xs, ys, z in rows]


def corners(data):
    """Different corner points in the file; the engine stores each one once."""
    rows = [line.split() for line in data.decode("ascii").splitlines()[1:]]
    return len({tuple(r[i:i+7]) for r in rows for i in range(0, len(r)//7*7, 7)})


def extended(data, boxes):
    """The water file with calm rectangles added at the end, at sea level or at a fifth value's height."""
    if not data.startswith(b"processed"):
        raise ValueError("Unexpected water file")
    present = rectangles(data)
    lines = []
    for box in boxes:
        box, level = box[:4], box[4] if len(box) > 4 else 0
        x0, y0, x1, y1 = box
        if any(v != int(v) or v % 4 for v in box) or x0 >= x1 or y0 >= y1:
            raise ValueError(f"Water corners must be ordered multiples of 4: {box}")
        if any(x0 < c and a < x1 and y0 < d and b < y1 for a, b, c, d in present):
            raise ValueError(f"Water would be doubled: {box}")
        present.append(tuple(box))
        lines.append("    ".join(f"{x:.1f} {y:.1f} {level:.1f} 0.0 0.0 0.0 0.0" for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)))+"  1")
    return data.rstrip(b"\r\n")+b"\r\n"+"\r\n".join(lines).encode("ascii")+(b"\r\n" if data.endswith(b"\n") else b"")


def blocks(box):
    """The 500-unit blocks of the engine's water map that a rectangle touches."""
    x0, y0, x1, y1 = box
    return [(i, j) for i in range(floor((x0+HALF)/500), ceil((x1+HALF)/500)) for j in range(floor((y0+HALF)/500), ceil((y1+HALF)/500))]


def list_entries(boxes):
    """Entries the engine needs in its water list: every piece in a shared block, and one end mark per shared block."""
    shared = Counter(k for box in boxes for k in blocks(box))
    return sum(n+1 for n in shared.values() if n > 1)


def largest(cells, xs, ys):
    """The widest rectangle of cells, as (area, column, row, column after, row after)."""
    best, run = (0,), [0]*(len(xs)-1)
    for j in range(len(ys)-1):
        run = [run[i]+1 if (i, j) in cells else 0 for i in range(len(run))]
        stack = []  # columns with rising heights, each with the leftmost column it reaches
        for i in range(len(run)+1):
            height, left = run[i] if i < len(run) else 0, i
            while stack and stack[-1][1] >= height:
                left, tall = stack.pop()
                if tall:
                    best = max(best, ((xs[i]-xs[left])*(ys[j+1]-ys[j+1-tall]), left, j+1-tall, i, j+1))
            stack.append((left, height))
    return best


def pack_block(job):
    """Few rectangles that cover the wanted parts of one block. They may run on under solid land."""
    (a, b), parts, taken, spare = job
    clip = lambda r: (max(r[0], a), max(r[1], b), min(r[2], a+500), min(r[3], b+500))
    taken = [clip(r) for r in taken]
    xs, ys = (sorted({*(range(o-o % 20, o+501, 20) if spare else ()), *(v for r in parts+taken for v in (r[c], r[c+2]))}) for c, o in ((0, a), (1, b)))
    xs, ys = [v for v in xs if a <= v <= a+500], [v for v in ys if b <= v <= b+500]
    spans = lambda rows: {(i, j) for r in rows for i in range(xs.index(r[0]), xs.index(r[2])) for j in range(ys.index(r[1]), ys.index(r[3]))}
    want = spans(parts)
    free = want | {(i, j) for i in range(len(xs)-1) for j in range(len(ys)-1) if (int((xs[i]+xs[i+1])/2-a)//20, int((ys[j]+ys[j+1])/2-b)//20) in spare}-spans(taken)
    found = []
    while want:
        _, i, j, k, m = largest(free, xs, ys)
        cells = {(p, q) for p in range(i, k) for q in range(j, m)}
        free -= cells
        if cells & want:
            # Pull each side in to the wanted water unless the piece fills the block.
            if (xs[i], ys[j], xs[k], ys[m]) != (a, b, a+500, b+500):
                wet = cells & want
                i, k, j, m = min(p for p, _ in wet), max(p for p, _ in wet)+1, min(q for _, q in wet), max(q for _, q in wet)+1
            found.append((xs[i], ys[j], xs[k], ys[m]))
            want -= cells
    return found


def fewer(boxes, stock=(), solid=None):
    """The same water in fewer rectangles, large ones first in each block. With solid, they may also lie under land."""
    parts, taken = defaultdict(list), defaultdict(list)
    for x0, y0, x1, y1 in boxes:
        for i, j in blocks((x0, y0, x1, y1)):
            a, b = 500*i-HALF, 500*j-HALF
            parts[a, b].append(tuple(int(v) for v in (max(x0, a), max(y0, b), min(x1, a+500), min(y1, b+500))))
    for r in stock:
        for i, j in blocks(r):
            if (500*i-HALF, 500*j-HALF) in parts:
                taken[500*i-HALF, 500*j-HALF].append(tuple(map(int, r)))
    jobs = []
    for (a, b), rows in sorted(parts.items()):
        spare = {(i, j) for i in range(25) for j in range(25) if solid(a+20*i+10, b+20*j+10)} if solid else set()
        jobs.append(((a, b), rows, taken[a, b], spare))
    if solid:
        from multiprocessing import Pool
        with Pool(8) as pool:
            found = {r for rows in pool.imap_unordered(pack_block, jobs, 4) for r in rows}
    else:
        found = {r for job in jobs for r in pack_block(job)}
    joined = True
    while joined:
        joined = False
        for c in (0, 1):
            sides = defaultdict(list)
            for r in found:
                sides[r[1-c], r[3-c]].append(r)
            for row in sides.values():
                row.sort(key=lambda r: r[c])
                last = row[0]
                for r in row[1:]:
                    if last[c+2] == r[c]:
                        found -= {last, r}
                        last = (*last[:2], *r[2:])
                        found.add(last)
                        joined = True
                    else:
                        last = r
    return sorted(found)


def uncovered(old, new):
    """Area of the old rectangles that the new ones, which never overlap each other, leave dry."""
    here = defaultdict(list)
    for r in new:
        for k in blocks(r[:4]):
            here[k].append(r)
    dry = 0
    for x0, y0, x1, y1 in old:
        near = {tuple(r[:4]) for k in blocks((x0, y0, x1, y1)) for r in here[k]}
        dry += (x1-x0)*(y1-y0)-sum(max(0, min(x1, c)-max(x0, a))*max(0, min(y1, d)-max(y0, b)) for a, b, c, d in near)
    return dry


def tidy(root):
    """Repack all water this project added, so the engine's water list stays inside its limit."""
    analysis, name = root/"analysis", "water-tidy"
    pointer = load(analysis/"active_construction_receipt.json")
    parent = active_package(root, analysis/"phase9c_construction_batch", pointer["manifest_sha256"])
    before, stock = (game_folder(analysis.parent)/"data/water.dat").read_bytes(), original_file(root, "data/water.dat").read_bytes()
    if before.splitlines()[:len(stock.splitlines())] != stock.splitlines():
        raise ValueError("The original water is no longer the start of the file")
    added = rectangles(before)[len(rectangles(stock)):]
    ponds = [list(b) for b in levels(before)[len(levels(stock)):] if b[4]]  # water above the sea stays as it is
    raised = {tuple(b[:4]) for b in ponds}
    flat = [b for b in added if b not in raised]
    solid, survey = None, analysis/"regions/sea-floor/survey.pickle"
    if survey.exists():
        from pe_sea_floor import solid_land
        solid = solid_land()
    boxes = [[int(v) for v in r] for r in fewer(flat, [b[:4] for b in levels(stock)]+[b[:4] for b in ponds], solid)]+[[*map(int, b[:4]), b[4]] for b in ponds]
    after = extended(stock, boxes)
    if uncovered(added, boxes):
        raise ValueError("Repacking lost water")
    revision = digest(encoded([parent.checksum, name, digest(after)]))
    record = {**parent.manifest["coverage"].get("water_added", {}), name: boxes}
    folder = analysis/"regions"/name
    folder.mkdir(parents=True, exist_ok=True)
    package = publish(root, parent, pointer, folder/"water"/revision[:12], revision, [], {}, set(), "water", water=(before, after), water_added=record)
    write(folder/"staged.json", encoded(dict(package=package.relative_to(root).as_posix(), parent=parent.checksum)))
    print(json.dumps(dict(before=len(added), after=len(boxes), list_before=list_entries(rectangles(before)), list_after=list_entries(rectangles(after)), limit=LIST_LIMIT, corners=corners(after), corner_limit=CORNER_LIMIT)))


def stage(root, name):
    analysis = root/"analysis"
    boxes = region_config(root, name)[0]["water"]
    pointer = load(analysis/"active_construction_receipt.json")
    parent = active_package(root, analysis/"phase9c_construction_batch", pointer["manifest_sha256"])
    before = (game_folder(analysis.parent)/"data/water.dat").read_bytes()
    after = extended(before, boxes)
    if (used := list_entries(rectangles(after))) > LIST_LIMIT:
        print(f"Water list needs {used} entries and holds {LIST_LIMIT}: run this tool with water-tidy before playing")
    revision = digest(encoded([parent.checksum, name, digest(after)]))
    record = {**parent.manifest["coverage"].get("water_added", {}), name: boxes}
    folder = analysis/"regions"/name
    package = publish(root, parent, pointer, folder/"water"/revision[:12], revision, [], {}, set(), "water", water=(before, after), water_added=record)
    write(folder/"water_staged.json", encoded(dict(package=package.relative_to(root).as_posix(), parent=parent.checksum)))
    print(json.dumps(dict(added=len(boxes), area=sum((b[2]-b[0])*(b[3]-b[1]) for b in boxes), pieces=len(after.splitlines())-1)))
    return package


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("region")
    region, home = parser.parse_args().region, Path(__file__).resolve().parents[1]
    print(tidy(home) if region == "water-tidy" else stage(home, region))
