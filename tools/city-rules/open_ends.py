"""Give every loose end of a region's streets, roads and tracks somewhere to go: open_ends.py <region> [--write]

An end is loose when no line of the region, no line of a neighbouring region's plan and no standing road lies there. A loose end
is led on to the nearest road ahead; a track or a scrap of street that still leads nowhere is left out; the rest is listed.
Run it after the decisions made by hand and before the links to the highways (build_region.py does both).
"""
from math import hypot
from pathlib import Path
import gzip
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools")]
from pe_raised_links import foot, unit  # noqa: E402

MEETS, NEIGHBOUR, STANDS, HIGHWAY = 20., 45., 30., 60.  # closer than this to a line's edge counts as meeting it
REACH = dict(street=60., road=80., track=90.)
STEEP, TRAIL, SCRAP = .12, 400., 60.  # steepest piece to add; a track this long may end in the open; a street shorter than this is a scrap
HALF = dict(twin=12.5)


def long(points):
    return sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(points, points[1:]))


def box(points, room):
    return min(p[0] for p in points)-room, min(p[1] for p in points)-room, max(p[0] for p in points)+room, max(p[1] for p in points)+room


def near(p, lines, room):
    """[(distance, name)] of the lines closer to a place than `room`."""
    out = []
    for n, (b, points) in lines.items():
        if b[0]-room < p[0] < b[2]+room and b[1]-room < p[1] < b[3]+room:
            d = foot(p, points)[0]
            if d < room:
                out.append((d, n))
    return sorted(out)


def loose(name, end, streets, raised, others, standing):
    p = streets[name]["points"][end]
    own = {n: (box(l["points"], 0), l["points"]) for n, l in streets.items() if n != name}
    if near(p, own, MEETS) or near(p, others, NEIGHBOUR) or near(p, standing, STANDS):
        return False
    return not any(foot(p, l["points"])[0] < HALF.get(l["profile"], 5.)+(HIGHWAY if l["profile"] == "twin" else MEETS) for l in raised.values())


def between(p, roads):
    """(road, place, height, number of the new bend) of the place nearest to p on every straight."""
    for n, o in roads.items():
        for i, (a, b) in enumerate(zip(o["points"], o["points"][1:]), 1):
            u, v = b[0]-a[0], b[1]-a[1]
            t = ((p[0]-a[0])*u+(p[1]-a[1])*v)/(u*u+v*v or 1)
            if 0 < t < 1:
                yield n, (round(a[0]+t*u, 2), round(a[1]+t*v, 2)), round(o["heights"][i-1]+t*(o["heights"][i]-o["heights"][i-1]), 2), i


def lead(name, end, streets):
    """Join a loose end to the nearest bend of a road ahead, or to its straight where no bend is near. Returns its name, or None."""
    l = streets[name]
    p, z = l["points"][end], l["heights"][end]
    out = unit(l["points"][1 if end == 0 else -2], p)
    def nearest(spots):
        """(distance, road, place, height, new bend or None) of the nearest place that can be reached."""
        best = None
        for n, q, h, i in spots:
            d = hypot(q[0]-p[0], q[1]-p[1])
            if 1 < d < REACH.get(l["type"], 60.) and (q[0]-p[0])*out[0]+(q[1]-p[1])*out[1] > -.2*d and abs(h-z) < STEEP*d and (best is None or d < best[0]):
                best = d, n, q, h, i
        return best
    ahead = {n: o for n, o in streets.items() if n != name and (o["type"] != "track" or l["type"] == "track")}
    best = nearest((n, q, h, None) for n, o in ahead.items() for q, h in zip(o["points"], o["heights"])) or nearest(between(p, ahead))
    if best is None:
        return None
    if best[4] is not None:
        road = streets[best[1]]
        road["points"].insert(best[4], list(best[2]))
        road["heights"].insert(best[4], best[3])
    k = 0 if end == 0 else len(l["points"])
    l["points"].insert(k, list(best[2]))
    l["heights"].insert(k, best[3])
    return best[1]


def settle(streets, raised, others, standing):
    """Work on the streets until nothing changes. Returns (what was done, what stays open)."""
    done, again = [], True
    while again:
        again, left = False, []
        for n in sorted(streets, key=lambda n: long(streets[n]["points"])):
            ends = [e for e in (0, -1) if loose(n, e, streets, raised, others, standing)]
            for e in list(ends):
                at = [round(v) for v in streets[n]["points"][e]]
                to = lead(n, e, streets)
                if to:
                    done.append(f"{n} at {at}: led on to {to}")
                    ends.remove(e)
                    again = True
            size = long(streets[n]["points"])
            joined = any(foot(o["points"][e], streets[n]["points"])[0] < 1 for m, o in streets.items() if m != n for e in (0, -1))  # another road ends on it
            if ends and not joined and (len(ends) == 2 or streets[n]["type"] == "track" and size < TRAIL or size < SCRAP):
                done.append(f"{n}: left out, {size:.0f} long and leads nowhere")
                del streets[n]
                again = True
            else:
                left += [f"{n} ends at {[round(v) for v in streets[n]['points'][e]]}, height {streets[n]['heights'][e]:.0f}, and meets nothing" for e in ends]
    return done, left


def around(region, bounds):
    """(lines of the neighbouring regions' plans, standing roads) near a region: {name: (box, points)}."""
    inside = lambda b: b[0] < bounds[2] and b[2] > bounds[0] and b[1] < bounds[3] and b[3] > bounds[1]
    others, standing = {}, {}
    for f in sorted((ROOT/"config/region_settings").glob("*.json")):
        if f.stem == region:
            continue
        d = json.loads(f.read_text("utf-8"))
        for part, key in (("road_areas", "add"), ("highways", "lines")):
            for area in d.get(part, {}).values():
                for n, l in area[key].items():
                    b = box(l["points"], 0)
                    if inside(b):
                        others[f"{f.stem}/{n}"] = b, l["points"]
    seen = json.loads(gzip.decompress((ROOT/"data/road-network/viewer/proposal.json.gz").read_bytes()))
    for kind, state, name, _, f in (r[:5] for r in seen["lines"]):
        points = list(zip(f[::2], f[1::2]))
        if state == 0 and "rail" not in seen["kinds"][kind] and len(points) > 1 and inside(box(points, 0)):
            standing[f"{name}/{len(standing)}"] = box(points, 0), points
    return others, standing


def main(region, write):
    path = ROOT/f"config/region_settings/{region}.json"
    data = json.loads(path.read_text("utf-8"))
    streets, raised = next(iter(data["road_areas"].values()))["add"], next(iter(data["highways"].values()))["lines"]
    done, left = settle(streets, raised, *around(region, box([p for l in (*streets.values(), *raised.values()) for p in l["points"]], 60)))
    for line in done:
        print("ENDS ", line)
    for line in left:
        print("OPEN ", line)
    if write:
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
