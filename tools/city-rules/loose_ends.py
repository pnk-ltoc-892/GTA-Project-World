"""Raised roads that end in nothing: loose_ends.py <region>...

Every end of a built highway, bridge or ramp must lie on a street, on another raised road or on an original road at the same height,
or at the border where a region that is not built yet goes on. Where a street begins right at the end, the heights must agree within
STEP. "open" in the settings of the raised roads, {"hw1 from": "why"}, names the ends that are meant to stay open. Lists the others with the nearest original road ahead.
"""
import json
import pickle
import sys
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
import earlier_roads  # noqa: E402
import pe_original_ends as ends  # noqa: E402
from common import World  # noqa: E402

NEAR, RISE, AHEAD, STEP = 9., 1.2, 60, .35  # to a street or raised road; in height; how far to look on; a car drives over this


def loose(lines, streets, original, neighbours=()):
    """[(line, end, (x, y, z), original road ahead or None, (distance, rise) of the nearest street, the same and name of a raised road)]. original(x, y): heights of original roads there."""
    found = []
    for name, line in lines.items():
        for key, end in (("from", 0), ("to", -1)):
            x, y, z = line["points"][end]
            u, v = line["dirs"][end]
            if end == 0:
                u, v = -u, -v
            meets = lambda q, reach: hypot(q[0]-x, q[1]-y) < reach and abs(q[2]-z) < RISE
            touch = min(((hypot(q[0]-x, q[1]-y), abs(q[2]-z)) for q in streets), default=(99, 0))
            if touch[0] < 1.5 and touch[1] <= STEP or touch[0] >= 1.5 and any(meets(q, NEAR+(line["halves"][end]/2 if line["kind"] == "twin" else 0)) for q in streets) or any(hypot(q[0]-x, q[1]-y) < NEAR for q in neighbours):
                continue
            if any(meets(q, NEAR+max(o["halves"])) for n, o in lines.items() if n != name for q in o["points"]):
                continue
            here = [h for d in (1, 3, 5) for o in (0, -4, 4, -7, 7) for h in original(x+u*d-v*o, y+v*d+u*o)]
            if any(abs(h-z) < RISE for h in here):
                continue
            ahead = next(((d, round(h, 1)) for d in range(1, AHEAD, 2) for s in (0, -6, 6) for h in original(x+u*d-v*s, y+v*d+u*s) if abs(h-z) < 12), None)
            street = min(((round(hypot(q[0]-x, q[1]-y), 1), round(q[2]-z, 1)) for q in streets), default=None)
            other = min(((round(hypot(q[0]-x, q[1]-y), 1), round(q[2]-z, 1), n) for n, o in lines.items() if n != name for q in o["points"]), default=None)
            found.append((name, key, (round(x, 1), round(y, 1), round(z, 1)), ahead, street, other))
    return found


def dropped(lines, add, streets, reach=3.):
    """[(line, end, (x, y), distance to the nearest street)]: ends whose own connecting piece (end-..., stub-...) stands in the settings, but
    was left out when the roads were cut, so that a gap stays. add: the planned roads; streets: [(x, y, z)] as they were cut."""
    out = []
    for name, line in lines.items():
        for key, end in (("from", 0), ("to", -1)):
            if any(f"{kind}-{name}-{key}" in add for kind in ("end", "stub")):
                x, y = line["points"][end][:2]
                far = min((hypot(q[0]-x, q[1]-y) for q in streets), default=99.)
                if far > reach:
                    out.append((name, key, (round(x, 1), round(y, 1)), round(far, 1)))
    return out


def whole_of(name):
    """The plan a part was taken out of, or None. Its settings still hold copies of the part's own lines, which are no neighbours."""
    return next((r["of"] for r in json.loads((ROOT/"config/region_plans.json").read_text("utf-8")).get("parts", ()) if r["id"] == name), None)


def region(name):
    lines = pickle.loads((ROOT/f"analysis/regions/{name}-highways/highway.pickle").read_bytes())["lines"]
    roads = pickle.loads((ROOT/f"analysis/regions/{name}/roads.pickle").read_bytes())
    streets = [(*p, z) for e in roads["edges"].values() for s, z in zip(e["s"], e["z"]) for p in [at(e["points"], s)]]
    own, apart = list(streets), {name, whole_of(name)}
    standing = json.loads((ROOT/"config/road_areas.json").read_text("utf-8"))
    for file in (ROOT/"analysis/regions").glob("*/roads.pickle"):  # streets of other regions, where they stand or are built already
        if file.parent.name not in apart and (file.parent.name in standing or (ROOT/f"config/region_settings/{file.parent.name}.json").exists()):
            streets += [(*p, z) for e in pickle.loads(file.read_bytes())["edges"].values() for s, z in ((e["s"][0], e["z"][0]), (e["s"][-1], e["z"][-1])) for p in [at(e["points"], s)]]
    neighbours = [q for f in (ROOT/"config/region_settings").glob("*.json") if f.stem not in apart
                  for net in json.loads(f.read_text("utf-8")).get("highways", {}).values() for l in net["lines"].values() for q in (l["points"][0], l["points"][-1])]
    kinds, worlds = ends.roads(), {}

    def original(x, y):
        cell = int(x//200), int(y//200)
        if cell not in worlds:
            worlds[cell] = World((cell[0]*200-5, cell[1]*200-5, cell[0]*200+205, cell[1]*200+205))
        w = worlds[cell]
        return [t[0] for t in w.at(x, y) if str(w.names.get(t[1], t[1])).lower() in kinds]+earlier_roads.heights(x, y)
    whole = json.loads((ROOT/f"config/region_settings/{name}.json").read_text("utf-8"))
    settings = whole["highways"][name+"-highways"]
    found = loose(lines, streets, original, neighbours)
    known = {r[:2] for r in found}
    found += [(n, key, (*p, round(lines[n]["points"][0 if key == "from" else -1][2], 1)), None, (far, 0), None) for n, key, p, far in dropped(lines, whole["road_areas"][name]["add"], own) if (n, key) not in known]
    return [r for r in found if f"{r[0]} {r[1]}" not in settings.get("open", {})]


def at(points, s):
    for a, b in zip(points, points[1:]):
        d = hypot(b[0]-a[0], b[1]-a[1])
        if s <= d and d:
            return a[0]+(b[0]-a[0])*s/d, a[1]+(b[1]-a[1])*s/d
        s -= d
    return tuple(points[-1][:2])


def missed(leads, streets, edges, most=.6):  # a street square to a sloping road is that much higher on one side
    """[(street, place, how far beside it, how far above or below)]: streets that should start on an original road and don't."""
    out = []
    for n, (x, y, z) in leads.items():
        if n not in streets:
            continue
        aside, off = min((hypot(e["points"][k][0]-x, e["points"][k][1]-y), e["z"][k]-z) for e in edges.values() for k in (0, -1))
        if aside > 3 or abs(off) > most:
            out.append((n, (round(x), round(y)), round(aside, 1), round(off, 2)))
    return out


def main():
    bad = 0
    for name in sys.argv[1:]:
        found = region(name)
        bad += len(found)
        for line, key, place, ahead, street, other in found:
            print(f"LOOSE  {name}: {line} {key} at {place}", f"- an original road {ahead[0]} ahead at height {ahead[1]}" if ahead else "- no original road ahead;", f"nearest street {street}, raised {other}")
        print(f"{name}: {len(found)} raised roads end in nothing")
        area = next(iter(json.loads((ROOT/f"config/region_settings/{name}.json").read_text("utf-8"))["road_areas"].values()))
        for street, place, aside, off in missed(area.get("leads", {}), area["add"], pickle.loads((ROOT/f"analysis/regions/{name}/roads.pickle").read_bytes())["edges"]):
            bad += 1
            print(f"LOOSE  {name}: {street} should start on an original road at {place}, but ends {aside} beside it and {off:+} in height")
        for (kind, line), places in earlier_roads.meets(name).items():
            tips = [places[0][:2], places[-1][:2]]
            if hypot(tips[0][0]-tips[1][0], tips[0][1]-tips[1][1]) > 40:
                bad += 1
                print(f"LOOSE  {name}: {kind} {line} runs into a road built before the regions, from {places[0]} to {places[-1]}; join it, pass over it, or leave it out")
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
