"""Room between raised roads and the junctions they lead to: bridge_ends.py <region> [--write]

A highway, bridge or ramp that ends on the ground needs a piece of street of at least ROOM before the next junction. Shorter pieces are
merged into the junction by the road network, and a gap opens behind the bridge. Works on the settings, before near_ground.py:
a short piece is made longer by ending the raised road earlier, where the ground allows it, and a missing one is added.
"""
import json
import sys
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules")]
ROOM, REACH, SAME, FALL = 26., 48., 1.5, 5.  # least street; how far to look for one; one place; how far the ground may lie below


def far(p, q):
    return hypot(p[0]-q[0], p[1]-q[1])


def back(line, end, cut):
    """End a raised line `cut` earlier, at its start (0) or its end (-1). Returns the new (point, height)."""
    pts, z = line["points"], line["heights"]
    if len(z) != len(pts):  # heights at even steps along the line
        whole = [0.]
        for p, q in zip(pts, pts[1:]):
            whole.append(whole[-1]+far(p, q))
        at = lambda s: (lambda t: z[int(t)]+(z[min(int(t)+1, len(z)-1)]-z[int(t)])*(t-int(t)))(s/whole[-1]*(len(z)-1))
        z = [at(s) for s in whole]
    rows = [(*p[:2], h) for p, h in zip(pts, z)]
    rows = rows if end == 0 else rows[::-1]
    while len(rows) > 2 and far(rows[0], rows[1]) <= cut:
        cut -= far(rows[0], rows[1])
        rows.pop(0)
    a, b = rows[0], rows[1]
    t = min(.8, cut/max(far(a, b), .01))
    rows[0] = tuple(p+(q-p)*t for p, q in zip(a, b))
    rows = rows if end == 0 else rows[::-1]
    line["points"], line["heights"] = [[round(x, 2), round(y, 2)] for x, y, _ in rows], [round(h, 2) for *_, h in rows]
    line["from" if end == 0 else "to"] = line["heights"][end]
    line.pop("head" if end == 0 else "tail", None)
    return line["points"][end], line["heights"][end]


def nearest(streets, p, leave=()):
    """(distance, place, height) of the nearest street end, or of the nearest place on a street if no end is close."""
    ends = [(far(l["points"][e], p), l["points"][e], l["heights"][e]) for n, l in streets.items() if n not in leave for e in (0, -1)]
    on = []
    for n, l in streets.items():
        if n in leave:
            continue
        for a, b, y, z in zip(l["points"], l["points"][1:], l["heights"], l["heights"][1:]):
            d = far(a, b)
            t = max(0., min(1., ((p[0]-a[0])*(b[0]-a[0])+(p[1]-a[1])*(b[1]-a[1]))/d**2)) if d else 0.
            q = [a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t]
            on.append((far(p, q), q, y+(z-y)*t))
    end, place = min(ends, default=(999, None, 0), key=lambda r: r[0]), min(on, default=(999, None, 0), key=lambda r: r[0])
    return end if end[0] < place[0]+14 else place


def room(streets, raised, ground, fixed=lambda p: False):
    """Changes both in place; returns what was done. ground(x, y): height or a very low number. fixed(p): the end lies on a standing road."""
    done = []
    for name, line in raised.items():
        for key, end in (("from", 0), ("to", -1)):
            if line.get("profile") == "ramp" or isinstance(line.get(key), str) or "heights" not in line or fixed(line["points"][end]):
                continue
            p = line["points"][end]
            here = [n for n, l in streets.items() for e in (0, -1) if far(l["points"][e], p) < SAME]
            if len(here) == 1 and sum(map(far, streets[here[0]]["points"], streets[here[0]]["points"][1:])) >= ROOM:
                continue
            stub = here[0] if len(here) == 1 else None
            if stub:
                l = streets[stub]
                e = -1 if far(l["points"][0], p) < SAME else 0
                d, place, z = far(l["points"][e], p), l["points"][e], l["heights"][e]
            elif here:
                d, place, z = 0., list(p), line["heights"][end]
            else:
                d, place, z = nearest(streets, p)
            if d > REACH or stub and sum(far(place, l["points"][e]) < SAME for l in streets.values() for e in (0, -1)) < 2:
                continue  # nothing near, or a short street that leads nowhere
            if d < ROOM:
                trial = json.loads(json.dumps(line))
                q, h = back(trial, end, ROOM-d)
                if ground(*q) < h-FALL:
                    done.append(f"TIGHT {name} {key} at {[round(v) for v in p]}: only {d:.0f} to the junction, and the ground falls away under the bridge")
                    if stub or here:
                        continue
                else:
                    line.clear()
                    line.update(trial)
            q, h = line["points"][end], line["heights"][end]
            kind = streets[stub]["type"] if stub else "road"
            streets[stub or f"end-{name}-{key}"] = dict(type=kind, points=[list(q), list(place)], heights=[h, round(z, 2)])
            done.append(f"ROOM  {name} {key}: {far(q, place):.0f} of street to {[round(v) for v in place]}, was {d:.0f}")
    return done


def main(region, write):
    import pe_highway as highway
    from pe_road_cut import ground_plan
    path = ROOT/f"config/region_settings/{region}.json"
    data = json.loads(path.read_text("utf-8"))
    area, net = next(iter(data["road_areas"].values())), next(iter(data["highways"].values()))
    plans = area["plan"] if isinstance(area["plan"], list) else [area["plan"]]
    all_ = [p for l in (*area["add"].values(), *net["lines"].values()) for p in l["points"]]
    box = min(p[0] for p in all_)-30, min(p[1] for p in all_)-30, max(p[0] for p in all_)+30, max(p[1] for p in all_)+30
    ground = highway.Under(box, [ground_plan(ROOT, n)[0]/"plan.pickle" for n in sorted({*net["ground"], *plans})])
    held = [v[:2] for v in area.get("leads", {}).values()]
    for line in room(area["add"], net["lines"], ground, lambda p: any(far(p, q) < 12 for q in held)):
        print(line)
    if write:
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
