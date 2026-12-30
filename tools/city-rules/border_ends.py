"""Join a region's streets to the streets of installed regions: border_ends.py <region> [--write]

Neighbouring regions share the places where their roads cross the border, but each smooths its own heights, and a road may turn
exactly there. The region built later gives way: its street ends where the built one ends, at the same height and in the same
direction. Where several of its streets meet at that place, their junction moves ROOM into the region and a short piece leads to
it. The height is held when the roads are cut (raised_ends in pe_road_net.py). Runs first in build_region.py roads; a second run
changes nothing. Ends that lie near a built end without meeting it are listed.
"""
from collections import Counter
from math import hypot
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools")]

SAME, NEAR = 9., 30.  # this close is the same place (half a road and a bit); this close is worth a look
ROOM, LEAD, STRAIGHT = 28., 14., .985  # a junction's distance from the border; the straight piece before the end; what counts as straight


def outer(edges):
    """[(x, y, z, (dx, dy) out of the region, type, name)]: the ends of built streets where no other street of theirs meets."""
    key = lambda p: (round(p[0], 1), round(p[1], 1))
    count = Counter(key(e["points"][k]) for e in edges.values() for k in (0, -1))
    out = []
    for n, e in edges.items():
        for k in (0, -1):
            points = e["points"] if k else e["points"][::-1]
            if count[key(points[-1])] == 1:
                (x, y), (a, b) = points[-1][:2], next((p for p in points[::-1] if hypot(p[0]-points[-1][0], p[1]-points[-1][1]) > 3), points[0])[:2]
                d = hypot(x-a, y-b) or 1.
                out.append((x, y, e["z"][k], ((x-a)/d, (y-b)/d), e["type"], n))
    return out


def edge(x, y, u, v, rim, most=25.):
    """How far the edge of the built road lies from a place in a direction, or None."""
    best = None
    for a, b in rim:
        if min(hypot(a[0]-x, a[1]-y), hypot(b[0]-x, b[1]-y)) > most:
            continue
        dx, dy = b[0]-a[0], b[1]-a[1]
        d = u*dy-v*dx
        if abs(d) < 1e-9:
            continue
        s, t = ((a[0]-x)*dy-(a[1]-y)*dx)/d, ((a[0]-x)*v-(a[1]-y)*u)/d
        if .5 < s < most and -1e-6 <= t <= 1+1e-6 and (best is None or s < best):
            best = s
    return best


def bends(edges, rim):
    """The same rows for places where two built streets meet: a third one ends on the outer edge of their bend."""
    key = lambda p: (round(p[0], 1), round(p[1], 1))
    arms = {}
    for n, e in edges.items():
        for k in (0, -1):
            points = e["points"][::-1] if k else e["points"]
            (x, y), (a, b) = points[0][:2], next((p for p in points if hypot(p[0]-points[0][0], p[1]-points[0][1]) > 10), points[-1])[:2]
            d = hypot(a-x, b-y) or 1.
            arms.setdefault(key(points[0]), []).append(((a-x)/d, (b-y)/d, e["z"][k], e["type"], n, x, y))
    out = []
    for rows in arms.values():
        if len(rows) != 2:
            continue
        u, v = -sum(r[0] for r in rows), -sum(r[1] for r in rows)
        d = hypot(u, v)
        if d < .15:  # straight through: the side is the street's own business, see near
            continue
        x, y, u, v = rows[0][5], rows[0][6], u/d, v/d
        far = edge(x, y, u, v, rim)
        if far:
            out.append((x+u*far, y+v*far, rows[0][2], (u, v), rows[0][3], rows[0][4]))
    return out


def shorten(points, heights, room):
    """Take the first points away that lie within room of the first one, but keep the last."""
    k = 1
    while k < len(points)-1 and hypot(points[k][0]-points[0][0], points[k][1]-points[0][1]) < room:
        k += 1
    return points[k:], heights[k:]


def join(streets, ends):
    """Change the streets so that they go on from the built ends. Returns (what was done, ends that only lie near)."""
    done, near = [], []
    for x, y, z, (u, v), kind, name in ends:
        gap = lambda l, k: hypot(l["points"][k][0]-x, l["points"][k][1]-y)
        here = [(n, k) for n, l in streets.items() if l.get("heights") for k in (0, -1) if gap(l, k) < SAME]
        if not here:
            near += [(n, name, round(x), round(y), round(gap(l, k), 1)) for n, l in streets.items() for k in (0, -1) if gap(l, k) < NEAR]
            continue
        if len(here) == 1:
            (n, k), = here
            l = streets[n]
            points, heights = (l["points"], l["heights"]) if k == 0 else (l["points"][::-1], l["heights"][::-1])
            a, b = points[0], points[1]
            d = hypot(b[0]-a[0], b[1]-a[1]) or 1.
            if gap(l, k) < .01 and abs(heights[0]-z) < .011 and ((b[0]-a[0])*u+(b[1]-a[1])*v)/d > STRAIGHT:
                continue
            rest, high = shorten(points, heights, LEAD+10)
            t = LEAD/max(LEAD, hypot(rest[0][0]-x, rest[0][1]-y))
            points = [[x, y], [round(x+u*LEAD, 2), round(y+v*LEAD, 2)], *rest]
            heights = [round(z, 2), round(z+(high[0]-z)*t, 2), *high]
            l["points"], l["heights"] = (points, heights) if k == 0 else (points[::-1], heights[::-1])
            done.append(f"{n} goes on from {name} at {x:.0f}, {y:.0f}, height {z:.2f}")
            continue
        node = [round(x+u*ROOM, 2), round(y+v*ROOM, 2)]
        level = []
        for n, k in here:
            l = streets[n]
            points, heights = (l["points"], l["heights"]) if k == 0 else (l["points"][::-1], l["heights"][::-1])
            rest, high = shorten(points, heights, ROOM+14)
            level.append((heights[0]+high[0])/2)
            l["points"], l["heights"] = ([node, *rest], [None, *high]) if k == 0 else ([*rest[::-1], node], [*high[::-1], None])
        high = round(min(max(sum(level)/len(level), z-ROOM*.06), z+ROOM*.06), 2)
        for n, k in here:
            streets[n]["heights"][k] = high
        streets[f"meet-{name.lower()}"] = dict(type="road" if any(streets[n]["type"] == "road" for n, _ in here) else streets[here[0][0]]["type"],
                                               points=[[x, y], [round(x+u*ROOM/2, 2), round(y+v*ROOM/2, 2)], node], heights=[round(z, 2), round((z+high)/2, 2), high])
        done.append(f"{', '.join(n for n, _ in here)} meet {ROOM:.0f} inside, led to {name} at {x:.0f}, {y:.0f}, height {z:.2f}")
    return done, near


def installed(region):
    """The outer ends of all installed regions but this one."""
    from pe_tile_release import parent_of
    built = parent_of(ROOT)[1].manifest["coverage"]["regions"]["built"]
    out = []
    for path in sorted((ROOT/"analysis/regions").glob("*/roads.pickle")):
        if path.parent.name in built and path.parent.name != region:
            kept = pickle.loads(path.read_bytes())
            out += outer(kept["edges"])+bends(kept["edges"], kept["rim"])
    return out


def main(region, write):
    path = ROOT/f"config/region_settings/{region}.json"
    data = json.loads(path.read_text("utf-8"))
    streets = next(iter(data["road_areas"].values()))["add"]
    box = [f(p[k] for l in streets.values() for p in l["points"])+s for k, f, s in ((0, min, -40), (1, min, -40), (0, max, 40), (1, max, 40))]
    ends = [e for e in installed(region) if box[0] < e[0] < box[2] and box[1] < e[1] < box[3]]
    done, near = join(streets, ends)
    area = next(iter(data["road_areas"].values()))
    was, area["joined"] = area.get("joined"), sorted([round(float(e[0]), 2), round(float(e[1]), 2)] for e in ends if any(hypot(l["points"][k][0]-e[0], l["points"][k][1]-e[1]) < 1 for l in streets.values() for k in (0, -1)))  # pe_raised_links.py leaves them alone
    print(*("JOIN  "+d for d in done), *(f"NEAR  {n} ends {d} from the end of {m} at {x}, {y}" for n, m, x, y, d in near), sep="\n")
    print(len(done), "joins with installed regions changed")
    if write and (done or was != area["joined"]):
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
