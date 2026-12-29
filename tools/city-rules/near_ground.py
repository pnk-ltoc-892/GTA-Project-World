"""Keep the planned heights of a region's roads near the ground they cross: near_ground.py <region> [--write]

The guard refuses ground that moves more than 6. Plan heights were read every 8 to 20 units and smoothed, so a road can run
through a hill or high above a dip. Heights between the two ends of a line are brought to within DEEP of the ground on both
sides wherever the slope limit allows it. Junctions of our own roads move with all roads that meet there; ends at raised roads and at
roads outside the region stay. Places that still differ are listed: move the
line, build a bridge, or leave the road out (tools/city-rules/by_hand/<region>.py).
"""
from math import hypot
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]

DEEP, STEP = 3., 6.  # how near a road is brought to the ground, and how often to look. The cut adds up to 2 at junctions and banks
LIST = 5.2  # what still differs by more is listed
SIDE = dict(street=11., road=6.5, track=5.)  # the outer edge, where the bank begins
MERGE = 22.  # ends this close become one junction when the roads are cut
GAP = -19.  # the ground plans say -20 where they have nothing: a gap, not a height
LEAVE = 6.  # a track that would need a deeper cut is not built
# "grade" on a line, set by hand, allows more, such as for a mountain road.
GRADE = dict(street=.095, road=.095, track=.16)


def walk(points, heights):
    """[(distance, x, y, height, corner number or None)] every STEP along a line, corners included."""
    out, s = [(0., *points[0], heights[0], 0)], 0.
    for i, (a, b) in enumerate(zip(points, points[1:]), 1):
        d = hypot(b[0]-a[0], b[1]-a[1])
        n = max(1, round(d/STEP))
        for k in range(1, n+1):
            t = k/n
            out.append((s+t*d, a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1]), heights[i-1]+t*(heights[i]-heights[i-1]), i if k == n else None))
        s += d
    return out


def band(rows, ground, side):
    """[(lowest, highest)] height allowed at every place by the ground there and to both sides, or None over water and gaps."""
    out = []
    for k, (_, x, y, *_) in enumerate(rows):
        a, b = rows[max(0, k-1)], rows[min(len(rows)-1, k+1)]
        d = hypot(b[1]-a[1], b[2]-a[2]) or 1
        u, v = (b[1]-a[1])/d, (b[2]-a[2])/d
        g = [ground(x-v*o, y+u*o) for o in (-side, 0, side)]
        if g[1] < .5:
            out.append(None)
            continue
        g = [max(-1., q) for q in g if q > GAP]  # a shore: the bank goes down to the water
        low, high = max(g)-DEEP, min(g)+DEEP
        out.append((low, high) if low <= high else ((low+high)/2,)*2)
    return out


def settle(rows, allowed, grade):
    """New heights: as planned where that is inside the band, else at its edge; never steeper than grade; ends unchanged."""
    s, plan = [r[0] for r in rows], [r[3] for r in rows]
    grade = max(grade, abs(plan[-1]-plan[0])/max(1., s[-1])*1.02)
    z = [p if a is None else min(max(p, a[0]), a[1]) for p, a in zip(plan, allowed)]
    floor = [max(plan[0]-grade*q, plan[-1]-grade*(s[-1]-q)) for q in s]
    roof = [min(plan[0]+grade*q, plan[-1]+grade*(s[-1]-q)) for q in s]
    z = [min(max(v, a), b) for v, a, b in zip(z, floor, roof)]
    up, down = list(z), list(z)  # the mean of the lowest line above and the highest line below keeps the slope limit
    for order in (range(1, len(z)), range(len(z)-2, -1, -1)):
        for k in order:
            j = k-1 if order.step == 1 else k+1
            reach = grade*abs(s[k]-s[j])
            up[k], down[k] = max(up[k], up[j]-reach), min(down[k], down[j]+reach)
    return [(a+b)/2 for a, b in zip(up, down)]


def off(z, allowed):
    """How far a height lies outside its band."""
    return 0. if allowed is None else max(allowed[0]-z, z-allowed[1], 0.)


def near(streets, ground):
    """Change the heights of the streets. Returns ([(line, worst before, worst after, place)], worst first)."""
    out = []
    for n, l in streets.items():
        if len(l["points"]) < 2 or not l.get("heights"):
            continue
        rows = walk(l["points"], l["heights"])
        allowed = band(rows, ground, SIDE.get(l["type"], 7.))
        before = max(off(r[3], a) for r, a in zip(rows, allowed))
        if before < .3:
            continue
        z = settle(rows, allowed, l.get("grade") or GRADE.get(l["type"], .095))
        k = max(range(len(z)), key=lambda k: off(z[k], allowed[k]))
        points, heights, last = [], [], None
        for (s, x, y, _, corner), h in zip(rows, z):  # long straights get bends where the ground needs them
            if corner is not None or last is None or s-last >= 11:
                points.append(l["points"][corner] if corner is not None else [round(x, 1), round(y, 1)])
                heights.append(round(h, 2))
                last = s
        heights[0], heights[-1] = l["heights"][0], l["heights"][-1]
        l["points"], l["heights"] = points, heights
        out.append((n, round(before+DEEP, 1), round(off(z[k], allowed[k])+DEEP, 1), [round(v) for v in rows[k][1:3]]))
    return sorted(out, key=lambda r: -r[2])


def junctions(streets, ground, fixed):
    """Bring junctions of our own roads near the ground. fixed: places whose height something else sets. Returns [(place, old, new)]."""
    groups, out = [], []
    for n, l in sorted(streets.items()):
        for e in (0, -1):
            p = l["points"][e]
            near_by = [g for g in groups if any(hypot(p[0]-q[0], p[1]-q[1]) < MERGE for *_, q in g)]
            joined = [(n, e, p), *(r for g in near_by for r in g)]
            groups = [g for g in groups if g not in near_by]+[joined]
    for ends in groups:
        x, y = (sum(p[k] for *_, p in ends)/len(ends) for k in (0, 1))
        if any(hypot(p[0]-q[0], p[1]-q[1]) < 40 for *_, p in ends for q in fixed):
            continue
        ends = [(n, e) for n, e, _ in ends]
        old = sum(streets[n]["heights"][e] for n, e in ends)/len(ends)
        side = max(SIDE.get(streets[n]["type"], 7.) for n, _ in ends)
        if ground(x, y) < .5:
            continue
        g = [max(-1., q) for a in (-side, 0, side) for b in (-side, 0, side) if (q := ground(x+a, y+b)) > GAP]
        low, high = max(g)-DEEP+1, min(g)+DEEP-1
        new = min(max(old, low), high) if low <= high else (low+high)/2
        if abs(new-old) > .3:
            for n, e in ends:
                streets[n]["heights"][e] = round(streets[n]["heights"][e]+new-old, 2)
            out.append(((round(x), round(y)), old, round(new, 2)))
    return out


def main(region, write):
    import pe_highway as highway
    from pe_road_cut import ground_plan
    path = ROOT/f"config/region_settings/{region}.json"
    data = json.loads(path.read_text("utf-8"))
    streets, net = next(iter(data["road_areas"].values()))["add"], next(iter(data["highways"].values()))
    plans = next(iter(data["road_areas"].values()))["plan"]  # the roads may lie on more ground plans than the highways
    plans = plans if isinstance(plans, list) else [plans]
    all_ = [p for l in streets.values() for p in l["points"]]
    box = min(p[0] for p in all_)-30, min(p[1] for p in all_)-30, max(p[0] for p in all_)+30, max(p[1] for p in all_)+30
    ground = highway.Under(box, [ground_plan(ROOT, n)[0]/"plan.pickle" for n in sorted({*net["ground"], *plans})])
    import earlier_roads
    plan = ground
    ground = lambda x, y: z if (z := plan(x, y)) > GAP else max(earlier_roads.heights(x, y), default=z)
    from open_ends import around
    from pe_raised_links import abutments
    for line in abutments(streets, net["lines"], ground):
        print("LIFT ", line)
    ends = [p for l in net["lines"].values() for p in (l["points"][0], l["points"][-1])]+[v[:2] for v in next(iter(data["road_areas"].values())).get("leads", {}).values()]
    others, standing = around(region, box)
    ends += [p for _, points in (*others.values(), *standing.values()) for p in (points[0], points[-1])]
    for place, old, new in junctions(streets, ground, ends):
        print(f"JOIN  {place} moved from {old:.1f} to {new:.1f}")
    rows = near(streets, ground)
    print(len(rows), "of", len(streets), "lines brought nearer to the ground")
    for n, before, after, at in rows:
        if after > LEAVE and streets[n]["type"] == "track":
            del streets[n]
            print(f"OUT   {n}: a track that would differ by {after} at {at}")
        elif after > LIST:
            print(f"DEEP  {n} still differs by {after} at {at} (planned {before})")
    if write:
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
