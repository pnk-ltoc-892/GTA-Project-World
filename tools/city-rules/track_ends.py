"""Fit a region's lines to the original roads that stand there: track_ends.py <region> [--write]

Two things the traced map gets wrong where a region is mostly original land:
- A planned line that runs along an original road is that road: it is left out. One that only begins or ends on it starts where it
  leaves it. The surface counts, not the traffic points: some original roads have points and were never built, and the dirt
  roads round Jackalope have their faces turned down, so that they look like empty ground.
- A track that ends in open country is led on to the nearest original road, over the gentlest ground. One that finds none, and
  meets no other line, is left out.
Raised lines are not changed here: compare them by eye with what stands. Settings: "keep" in the area names lines to leave alone.
"""
from heapq import heappop, heappush
from math import hypot
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
STEP, REACH = 8., 230.  # squares of the search, how far it looks
STEEPEST, EASY = .3, .08  # a track climbs up to the first; steeper than the second costs a detour
NEAR = 15.  # two ends that meet
CLEAR = 22.  # a way led on stays this far from our own lines, also from the one it belongs to
BESIDE = .5  # share of a line on an original road from which it is left out


def beside(p, a, b):
    """(distance, height) of the nearest point on a road from a to b."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/((dx*dx+dy*dy) or 1)))
    return hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy), a[2]+(b[2]-a[2])*t


def lead(at, height, roads, reach=REACH, lowest=1., level=None, ours=()):
    """[((x, y), z)] from a place to the nearest original road over the gentlest ground, or None. height(x, y) -> z or None;
    level: height of the line there, which the ground must have too; ours: points of our own lines, which the way keeps clear of."""
    known, taken = {}, [p for p in ours if hypot(p[0]-at[0], p[1]-at[1]) < 1.5*reach]
    def z(c):
        if c not in known:
            x, y = at[0]+c[0]*STEP, at[1]+c[1]*STEP
            own = hypot(x-at[0], y-at[1]) > CLEAR and any(hypot(x-p[0], y-p[1]) < CLEAR for p in taken)
            known[c] = None if own else height(x, y)
        return known[c]
    if z((0, 0)) is None or level is not None and abs(z((0, 0))-level) > 2:
        return None
    best, back, heap = {(0, 0): 0.}, {}, [(0., (0, 0))]
    while heap:
        cost, c = heappop(heap)
        if cost > best[c]:
            continue
        x, y = at[0]+c[0]*STEP, at[1]+c[1]*STEP
        if any(d < STEP+1 and abs(h-z(c)) < 1.5 for d, h in (beside((x, y), a, b) for a, b in roads)):
            way = [c]
            while way[-1] in back:
                way.append(back[way[-1]])
            return [((round(at[0]+i*STEP, 1), round(at[1]+j*STEP, 1)), round(z((i, j))+.1, 2)) for i, j in reversed(way)]
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                n = c[0]+i, c[1]+j
                if not (i or j) or max(map(abs, n))*STEP > reach or z(n) is None or z(n) < lowest:
                    continue
                run = STEP*hypot(i, j)
                grade = abs(z(n)-z(c))/run
                if grade <= STEEPEST and (new := cost+run*(1+30*max(0, grade-EASY))) < best.get(n, 1e9):
                    best[n], back[n] = new, c
                    heappush(heap, (new, n))
    return None


def standing_share(points, on_road):
    """Share of a line that runs on an original road. on_road(x, y)."""
    from pe_road_net import spaced
    spots = spaced(points, 15.)
    return sum(bool(on_road(*p[:2])) for p in spots)/len(spots)


def off_road(line, on_road):
    """Takes the ends of a line that run along an original road away, up to the last point on it."""
    flags = [bool(on_road(*p[:2])) for p in line["points"]]
    a = next((k for k, f in enumerate(flags) if not f), 0)
    b = next((k for k, f in enumerate(reversed(flags)) if not f), 0)
    a, b = max(0, a-1), len(flags)-max(0, b-1)
    if b-a > 1:
        line["points"], line["heights"] = line["points"][a:b], line["heights"][a:b]
    return b-a < len(flags)


def fit(lines, others, roads_near, height_near, keep=(), surface_near=None):
    """Changes the lines ({name: {type, points, heights}}) in place. Returns what was done, as text."""
    told = []
    for n in [n for n, e in lines.items() if n not in keep]:
        on_road = surface_near(lines[n]["points"]) if surface_near else lambda x, y: False
        if standing_share(lines[n]["points"], on_road) >= BESIDE:
            del lines[n]
            told.append(f"OUT   {n}: an original road runs there")
        elif lines[n]["type"] == "track" and off_road(lines[n], on_road):
            told.append(f"CUT   {n}: begins or ends where it leaves the original road")
    tips = {(n, i): e["points"][i] for n, e in lines.items() for i in (0, -1)}
    ends = [((n, i), p) for (n, i), p in tips.items()]+[(None, e["points"][i]) for e in others.values() for i in (0, -1)]
    met = {k: any(q is not p and m != k and hypot(q[0]-p[0], q[1]-p[1]) < NEAR for m, q in ends) for k, p in tips.items()}
    for (n, i), p in tips.items():
        if lines[n]["type"] != "track" or met[n, i] or n in keep:
            continue
        ours = [q for m, e in [*lines.items(), *others.items()] for q in e["points"]]
        way = lead(p, height_near(p), roads_near([p]), level=lines[n]["heights"][i], ours=ours)
        if way is None:
            told.append(f"OPEN  {n} at [{p[0]:.0f}, {p[1]:.0f}]: no way to an original road")
            continue
        met[n, i], more = True, way[2-len(way) % 2::2] if len(way) > 1 else []  # every second square, and always the last
        e = lines[n]
        pts, high = [list(q) for q, _ in more], [z for _, z in more]
        e["points"], e["heights"] = (pts[::-1]+e["points"], high[::-1]+e["heights"]) if i == 0 else (e["points"]+pts, e["heights"]+high)
        told.append(f"LED   {n} at [{p[0]:.0f}, {p[1]:.0f}]: {len(way)*STEP:.0f} on to an original road")
    groups = {n: {n} for n in lines}  # lines that meet each other
    for (a, i), p in tips.items():
        for (b, j), q in tips.items():
            if a != b and hypot(p[0]-q[0], p[1]-q[1]) < NEAR and groups[a] is not groups[b]:
                both = groups[a] | groups[b]
                for n in both:
                    groups[n] = both
    outside = {k for k, p in tips.items() if any(m is None and hypot(q[0]-p[0], q[1]-p[1]) < NEAR for m, q in ends)}
    joined = lambda n, i: (n, i) in outside or met[n, i] and not any(m not in (None, (n, i)) and hypot(q[0]-tips[n, i][0], q[1]-tips[n, i][1]) < NEAR for m, q in ends)
    for n in list(lines):
        if lines[n]["type"] == "track" and n not in keep and not any(joined(m, i) for m in groups[n] for i in (0, -1)):
            del lines[n]
            told.append(f"OUT   {n}: meets nothing")
    return told


def main(region, write):
    from common import World
    from pe_passes import standing
    from pe_settings import save, settings
    area, net = settings(ROOT, "road_areas")[region], settings(ROOT, "highways")[region+"-highways"]
    def box(points, more):
        return min(p[0] for p in points)-more, min(p[1] for p in points)-more, max(p[0] for p in points)+more, max(p[1] for p in points)+more
    def height_near(p):
        world = World(box([p], REACH+STEP))
        return lambda x, y: max((h[0] for h in world.at(x, y)), default=None)
    def surface_near(points):
        world = World(box(points, 20.))
        return lambda x, y: any(world.names[h[2]][1] == "road" for i in (0, -4, 4) for j in (0, -4, 4) for h in world.at(x+i, y+j))
    def built(rows):
        """Only roads that have a surface."""
        world = World(box([p for r in rows for p in r], 10.)) if rows else None
        return [r for r in rows if any(abs(h[0]-r[0][2]) < 3 for i in (-3, 0, 3) for j in (-3, 0, 3) for h in world.at(r[0][0]+i, r[0][1]+j))]
    print("\n".join(fit(area["add"], net["lines"], lambda points: built(standing(box(points, REACH))), height_near, area.get("keep", ()), surface_near)) or "nothing to change")
    if write:
        save(ROOT, "road_areas", region, area)


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
