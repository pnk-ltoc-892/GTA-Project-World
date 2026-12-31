"""Plan a region's missing sea-level water from the pause map and write it to config/regions.json.

"water_area" gives the boxes to fill and seed points on the water. Water joined to a seed is
covered with rectangles that run a little under the shore and never double existing water.
"""
from argparse import ArgumentParser
from collections import deque
from math import floor
from pathlib import Path
import json

from pe_region_surfaces import Bins, finished_faces, upward
from pe_region_terrain import PauseMap, in_channel, load
from pe_water_release import rectangles
from pe_where import game as game_folder

CELL = 20


def cover(need, allowed):
    """Non-overlapping boxes of allowed cells that cover every needed cell."""
    left, free, found = set(need), set(allowed) | set(need), []
    for start in sorted(need, key=lambda k: (k[1], k[0])):
        if start not in left:
            continue
        best, (i, j) = None, start
        width, limit = 0, 10**9
        gain = {}
        height = 0
        while height < 100:
            width = 0
            while width < min(limit, 100) and (i+width, j+height) in free:
                width += 1
            if not width:
                break
            limit = width
            height += 1
            gain[height] = width
        for h, w in gain.items():
            used = sum((i+a, j+b) in left for a in range(w) for b in range(h))
            score = used-.35*(w*h-used)
            if best is None or score > best[0]:
                best = score, w, h
        _, w, h = best
        block = {(i+a, j+b) for a in range(w) for b in range(h)}
        left -= block
        free -= block
        found.append((i, j, i+w, j+h))
    return found


def without(box, taken):
    """The parts of a box outside the taken boxes."""
    parts = [tuple(box)]
    for a, b, c, d in taken:
        rest = []
        for x0, y0, x1, y1 in parts:
            if not (x0 < c and a < x1 and y0 < d and b < y1):
                rest.append((x0, y0, x1, y1))
                continue
            lo, hi = max(y0, b), min(y1, d)
            rest += [p for p in ((x0, y0, x1, lo), (x0, hi, x1, y1), (x0, lo, max(x0, a), hi), (min(x1, c), lo, x1, hi))
                     if p[0] < p[2] and p[1] < p[3]]
        parts = rest
    return parts


def plan(root, name):
    path = root/"config/regions.json"
    regions = load(path)
    area = regions[name]["water_area"]
    pause, need, cells = PauseMap(root), set(), set()
    for box in area["boxes"]:
        cells |= {(i, j) for i in range(floor(box[0]/CELL), floor(box[2]/CELL)) for j in range(floor(box[1]/CELL), floor(box[3]/CELL))}
    hull = [f(b[n] for b in area["boxes"]) for n, f in enumerate((min, min, max, max))]
    ground = Bins()
    for box in area["boxes"]:
        for _, _, _, faces in finished_faces(root, box)[0]:
            for f in faces:
                if upward(f):
                    ground.add(f)
    pits = set()
    for k in cells:
        x, y = (k[0]+.5)*CELL, (k[1]+.5)*CELL
        top = max((z for z, _ in ground.heights(x, y)), default=None)
        if top is not None and top < -.5:  # a finished river bed is water even where the map is a little off
            pits.add(k)
        if k in pits or pause.wet(x, y) or in_channel(regions[name].get("channels", ()), x, y):
            need.add(k)
    queue = deque((floor(x/CELL), floor(y/CELL)) for x, y in area["seeds"])
    if any(k not in need for k in queue):
        raise ValueError("A water seed is not on mapped water")
    joined = set(queue)
    ring = [(a, b) for a in range(-3, 4) for b in range(-3, 4)]  # reaches under bridges
    while queue:
        i, j = queue.popleft()
        for a, b in ring:
            n = i+a, j+b
            if n in need and n not in joined:
                joined.add(n)
                queue.append(n)
    shore = {(i+a, j+b) for i, j in joined for a in (-1, 0, 1) for b in (-1, 0, 1)} & cells
    needed = shore-(pits-joined)
    # Water already in the file, except what this region added before.
    present = rectangles((game_folder(root)/"data/water.dat").read_bytes())
    mine = {tuple(b) for b in regions[name].get("water", ())}
    present = [b for b in present if tuple(b) not in mine]
    near = [b for b in present if b[0] < hull[2] and b[2] > hull[0] and b[1] < hull[3] and b[3] > hull[1]]
    inside = {k for k in needed if any(a <= k[0]*CELL and (k[0]+1)*CELL <= c and b <= k[1]*CELL and (k[1]+1)*CELL <= d for a, b, c, d in near)}
    boxes = []
    for box in cover(needed-inside, cells-(pits-joined)):
        boxes += without([v*CELL for v in box], near)
    boxes = sorted([int(v) for v in b] for b in boxes)
    regions[name]["water"] = boxes
    text = json.dumps(regions, indent=2)
    # Keep short number lists on one line so the file stays readable.
    import re
    text = re.sub(r"\[\s+(-?[\d.]+(?:,\s+-?[\d.]+)*)\s+\]", lambda m: "["+re.sub(r"\s+", " ", m[1])+"]", text)
    path.write_text(text+"\n", encoding="utf-8", newline="\n")
    print(json.dumps(dict(pieces=len(boxes), needed_km2=round(len(needed)*CELL**2/1e6, 2), added_km2=round(sum((c-a)*(d-b) for a, b, c, d in boxes)/1e6, 2), pits_left_dry=len(pits-joined))))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("region")
    plan(Path(__file__).resolve().parents[1], parser.parse_args().region)
