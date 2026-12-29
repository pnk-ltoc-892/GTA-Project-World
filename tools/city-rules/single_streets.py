"""Streets that the pause map draws twice, side by side, become one: used by plan_to_build.py; alone it only reports: single_streets.py [region ...]

Two rows of streets less than CLOSE apart cannot both be built: there is no room for a block between them. The row with the
shorter run is dropped, the short pieces between the rows go too, and every street that ended on the dropped row is led on to
the other one. Without this the road cutter merges the rows piece by piece, in a zigzag, and loses the streets around them.
"""
from collections import defaultdict
from math import hypot
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules")]
from pe_road_net import at, length  # noqa: E402

CLOSE, NODE, SAME_WAY = 26., 8., .92


def foot(p, line):
    best = (1e9, line[0])
    for a, b in zip(line, line[1:]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        t = max(0., min(1., ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy or 1)))
        q = a[0]+dx*t, a[1]+dy*t
        best = min(best, (hypot(p[0]-q[0], p[1]-q[1]), q))
    return best


def way(line, end=None):
    whole = length(line)
    a, b = (line[0], line[-1]) if end is None else (at(line, 0)[0], at(line, min(whole, 30))[0]) if end == 0 else (at(line, whole)[0], at(line, max(0, whole-30))[0])
    d = hypot(b[0]-a[0], b[1]-a[1]) or 1
    return (b[0]-a[0])/d, (b[1]-a[1])/d


def single(lines, fixed=()):
    """lines: {name: dict(type, points, heights)}, changed in place. Returns [(dropped, kept beside it)]."""
    pts = {n: [tuple(p) for p in r["points"]] for n, r in lines.items() if r["type"] in ("street", "road")}
    whole = {n: length(p) for n, p in pts.items()}
    twin = defaultdict(set)
    for n, p in pts.items():
        if whole[n] <= CLOSE:
            continue
        marks = [at(p, whole[n]*k/8) for k in range(9)]
        near = []
        for (x, y), (u, v) in marks:
            hits = set()
            for m, o in pts.items():
                if m == n or whole[m] <= CLOSE or min(hypot(x-a, y-b) for a, b in o) > CLOSE+80:
                    continue
                d, q = foot((x, y), o)
                a, b = way(o)
                if 6 < d < CLOSE and abs(a*u+b*v) > SAME_WAY and abs((q[0]-x)*u+(q[1]-y)*v) < .4*d:  # beside it, not ahead
                    hits.add(m)
            near.append(hits)
        if sum(bool(h) for h in near) >= 7:  # another row runs beside it all the way
            twin[n] = set().union(*near)
    ends = defaultdict(list)
    spot = {}
    for n, p in pts.items():
        for e in (0, -1):
            key = next((k for k, q in spot.items() if hypot(p[e][0]-q[0], p[e][1]-q[1]) < NODE), None)
            if key is None:
                key = len(spot)
                spot[key] = p[e]
            ends[key].append((n, e))
    onward = lambda n, e, m, f: sum(a*b for a, b in zip(way(pts[n], e), way(pts[m], f))) < -.85  # one goes straight on as the other
    links = defaultdict(set)
    for group in ends.values():
        for n, e in group:
            for m, f in group:
                if n != m and onward(n, e, m, f):
                    links[n].add(m)

    def row(n, only=None):
        seen, todo = {n}, [n]
        while todo:
            for m in links[todo.pop()]:
                if m not in seen and (only is None or m in only):
                    seen.add(m)
                    todo.append(m)
        return seen
    dropped, done = [], set()
    for n in sorted(twin, key=lambda n: -whole[n]):
        if n in done:
            continue
        mine = row(n, twin)
        others = set().union(*(twin[m] for m in mine))-mine
        other = set().union(*(row(m, twin) for m in others)) if others else set()
        if not other:
            continue
        run = lambda rows: sum(whole[m] for m in set().union(*(row(m) for m in rows)))
        lose, keep = (mine, other) if run(mine) < run(other) else (other & set(twin), mine)
        lose, keep = lose & set(pts), keep & set(pts)
        done |= mine | other
        if not lose:
            continue
        kept = [pts[m] for m in set().union(*(row(m) for m in keep)) if m in pts and m not in lose]
        if not kept:
            continue
        gone = {m for m in lines if m in lose}
        for key, group in ends.items():
            if not any(m in gone for m, _ in group):
                continue
            for m, e in group:
                if m in gone or m in keep:
                    continue
                d, q = min(foot(spot[key], k) for k in kept)
                if d > CLOSE+4:
                    continue
                if any(hypot(spot[key][0]-f[0], spot[key][1]-f[1]) < NODE for f in fixed):
                    continue
                if whole[m] <= CLOSE+4 and min(foot(pts[m][-1 if e == 0 else 0], k)[0] for k in kept) < NODE:
                    gone.add(m)  # a short piece between the rows
                    continue
                corner = min((c for k in keep for c in (pts[k][0], pts[k][-1])), key=lambda c: hypot(c[0]-q[0], c[1]-q[1]))
                lines[m]["points"][e] = list(corner if hypot(corner[0]-q[0], corner[1]-q[1]) < 12 else [round(v, 1) for v in q])
                pts[m] = [tuple(p) for p in lines[m]["points"]]
        for m in gone:
            dropped.append((m, sorted(keep)[0]))
            lines.pop(m, None)
            pts.pop(m, None)
            twin.pop(m, None) if m not in done else None
        for g in ends.values():
            g[:] = [(m, e) for m, e in g if m not in gone]
    return dropped


def report(f):
    area = json.loads(f.read_text("utf-8"))["road_area"]
    before = len(area["add"])
    out = single(area["add"], [v[:2] for v in area["leads"].values()])
    return f"{f.stem} {before} lines, {len(out)} of them doubles: {' '.join(m for m, _ in out)[:400]}"


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(report, [f for f in sorted((ROOT/"data/region-plans/build").glob("*.json")) if len(sys.argv) < 2 or f.stem in sys.argv[1:]]):
            print(line)
