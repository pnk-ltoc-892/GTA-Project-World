"""Give highways the height to pass over the streets that run below them: pe_passes.py <region> [--write]

A street that crosses a highway and goes on behind it needs room for a lorry: "below_bridges" in config/object_rules.json. The highway climbs,
because streets stay on the ground. The same goes for original roads, and for bridges and links away from their ends. Streets that end at the highway are joined to it by pe_raised_links.py and are left alone. The heights go
into the highway's "passes" and are made anew at every run. pe_look.py measures the result on the built surfaces.
"""
from math import hypot
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]

BELOW = json.loads((ROOT/"config/object_rules.json").read_text("utf-8"))["below_bridges"]
ROOM = BELOW["wanted"]+BELOW["deck"]+.5  # free height, deck, and a little for the slopes of both roads
AWAY = 60.  # nearer to its end than this a raised road comes down to join a road
ENDS = 34.  # a street that goes on less than this behind the highway's middle ends there


def crossing(a, b, c, d):
    """Shares of the pieces a-b and c-d at which they cross, or None."""
    size = (b[0]-a[0])*(d[1]-c[1])-(b[1]-a[1])*(d[0]-c[0])
    if abs(size) < 1e-9:
        return None
    t = ((c[0]-a[0])*(d[1]-c[1])-(c[1]-a[1])*(d[0]-c[0]))/size
    u = ((c[0]-a[0])*(b[1]-a[1])-(c[1]-a[1])*(b[0]-a[0]))/size
    return (t, u) if 0 <= t <= 1 and 0 <= u <= 1 else None


def far(pts, k):
    """How far along a line its point k lies."""
    return sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(pts[:k+1], pts[1:k+1]))


def goes_on(streets, name, end, seen=None):
    """Whether another street begins where this one ends."""
    p = streets[name]["points"][end]
    return any(n != name and min(hypot(p[0]-q[0], p[1]-q[1]) for q in r["points"]) < 12 for n, r in streets.items())


def standing(box):
    """Original roads of the untouched game inside a box, from its traffic points: [((x, y, z), (x, y, z))]."""
    from pe_object_clear import index
    db, (x0, y0, x1, y1) = index(ROOT), box
    rows = db.execute("select r.x1,r.y1,a.z,r.x2,r.y2,b.z from road r join node a on a.id=r.src join node b on b.id=r.dst where r.src<r.dst and max(r.x1,r.x2)>? and min(r.x1,r.x2)<? and max(r.y1,r.y2)>? and min(r.y1,r.y2)<?", (x0, x1, y0, y1))
    return [(r[:3], r[3:]) for r in rows if hypot(r[0]-r[3], r[1]-r[4]) < 400]


def is_built(x, y, z):
    """Whether the original has a surface where its traffic data have a road. Some of those roads were never built, such as one through the empty land of Jackalope city."""
    from common import World
    world = World((x-6, y-6, x+6, y+6))
    return any(abs(h[0]-z) < 3 for i in (-3, 0, 3) for j in (-3, 0, 3) for h in world.at(x+i, y+j))


def tight(lines, there, built=lambda x, y, z: True):
    """Existing roads that cross a finished raised road with less room than a truck needs, or at its own height: [(name, x, y, free)]."""
    out = []
    for name, l in lines.items():
        pts, run = l["points"], 0.
        whole = sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(pts, pts[1:]))
        box = min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)
        near = [(c, d) for c, d in there if max(c[0], d[0]) > box[0] and min(c[0], d[0]) < box[1] and max(c[1], d[1]) > box[2] and min(c[1], d[1]) < box[3]]
        for a, b in zip(pts, pts[1:]) if near else ():
            size = hypot(b[0]-a[0], b[1]-a[1])
            for c, d in near:
                hit = crossing(a, b, c, d)
                if hit and AWAY < run+size*hit[0] < whole-AWAY:
                    free = a[2]+(b[2]-a[2])*hit[0]-c[2]-(d[2]-c[2])*hit[1]-BELOW["deck"]
                    if -BELOW["deck"]-3 < free < BELOW["least"] and built(*(c[k]+(d[k]-c[k])*hit[1] for k in (0, 1, 2))):
                        out.append((name, round(a[0]), round(a[1]), round(free, 1)))
            run += size
    return out


def over_standing(raised, lines, built=lambda x, y, z: True):
    """The same as passes() for roads that already stand there."""
    out, told = {}, []
    for h, row in raised.items():
        pts, run = [p[:2] for p in row["points"]], 0.
        whole = sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(pts, pts[1:]))
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            size = hypot(b[0]-a[0], b[1]-a[1])
            for c, d in lines:
                hit = crossing(a, b, c, d)
                if not hit or not AWAY < run+size*hit[0] < whole-AWAY:
                    continue
                z = c[2]+(d[2]-c[2])*hit[1]
                if "heights" in row and row["heights"][k]+(row["heights"][k+1]-row["heights"][k])*hit[0] < z-3:
                    continue  # our road passes below that one
                x, y = c[0]+(d[0]-c[0])*hit[1], c[1]+(d[1]-c[1])*hit[1]
                if not built(x, y, z):
                    continue
                out.setdefault(h, []).append([[round(x, 1), round(y, 1)], round(z+ROOM, 1)])
                told.append(f"{h} passes over an existing road at {x:.0f}, {y:.0f}: at least {z+ROOM:.1f}, that road lies at {z:.1f}")
            run += size
    return out, told


def passes(streets, raised):
    """{highway: [[place, least height]]} for every street that runs below it, and what crosses where."""
    out, told = {}, []
    for h, row in raised.items():
        wide = row["profile"] in ("twin", "single")
        if row["profile"] == "ramp" or "beside_from" in row or "beside_to" in row:
            continue
        pts = [p[:2] for p in row["points"]]
        for n, r in streets.items():
            line, run, whole = r["points"], 0., sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(r["points"], r["points"][1:]))
            for k, (c, d) in enumerate(zip(line, line[1:])):
                size = hypot(d[0]-c[0], d[1]-c[1])
                for j, (a, b) in enumerate(zip(pts, pts[1:])):
                    hit = crossing(a, b, c, d)
                    if not hit:
                        continue
                    way = far(pts, j)+hypot(b[0]-a[0], b[1]-a[1])*hit[0]
                    if not wide and not AWAY < way < far(pts, len(pts)-1)-AWAY:
                        continue
                    at = run+size*hit[1]
                    if at < ENDS and not goes_on(streets, n, 0) or whole-at < ENDS and not goes_on(streets, n, -1):
                        continue
                    z = r["heights"][k]+(r["heights"][k+1]-r["heights"][k])*hit[1]
                    x, y = c[0]+(d[0]-c[0])*hit[1], c[1]+(d[1]-c[1])*hit[1]
                    out.setdefault(h, []).append([[round(x, 1), round(y, 1)], round(z+ROOM, 1)])
                    told.append(f"{h} passes over {n} at {x:.0f}, {y:.0f}: at least {z+ROOM:.1f}, the street lies at {z:.1f}")
                run += size
    return out, told


def main(region, write):
    from pe_settings import save, settings
    streets, net = settings(ROOT, "road_areas")[region]["add"], settings(ROOT, "highways")[region+"-highways"]
    found, told = passes(streets, net["lines"])
    xs, ys = ([p[c] for r in net["lines"].values() for p in r["points"]] for c in (0, 1))
    more, tell = over_standing(net["lines"], standing((min(xs), min(ys), max(xs), max(ys))), is_built) if net["lines"] else ({}, [])
    for n, rows in more.items():
        found.setdefault(n, []).extend(rows)
    told += tell
    for n, row in net["lines"].items():
        row.pop("passes", None)
        if n in found:
            row["passes"] = found[n]
    print("\n".join(told) or "No street runs below a highway")
    if write:
        save(ROOT, "highways", region+"-highways", net)


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
