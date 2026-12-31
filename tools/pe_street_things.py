"""What stands along a new city's streets: lamps, signals, wire poles, hydrants, bins, benches, news stands, street trees, rubbish.

Amounts, places and models are those measured around the neighbourhood that each street's houses are copied from (tools/city-rules:
objects, junctions, district_things). The same rules make the paper plans; here they run along the streets as they were really cut,
after houses, plots, fences and garden plants stand. pe_neighbourhood_plan.py calls furnish() for a region with "street_things": true.
"""
from collections import Counter, defaultdict
from math import atan2, cos, floor, hypot, pi, sin
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules")]

HALF, PAVE = 5., 5.  # of a street: lanes on one side, pavement
PLANTS = ("palm", "tree", "fir or pine", "bush or hedge", "bed or planter", "other plant")
WIDE = 24.  # the largest thing along a street
ARM = .4  # a model that reaches further than this to one side has an arm, which goes over the road


class Land:
    """The streets as the paper planner asks for them."""
    def __init__(self, street):
        self.street = street

    def road_at(self, x, y, pad=0.):
        return any((h := self.street(x+a*pad, y+b*pad)) and h[1] != "pave" for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))



def junction_rows(edges, kinds=("street",)):
    """[dict(x, y, arms, ways=[(angle outwards, half width)])] of a street network."""
    spots = []
    for e in edges.values():
        if e["type"] not in kinds:
            continue
        p = [tuple(map(float, q[:2])) for q in e["points"]]
        for a, b in ((p[0], p[min(3, len(p)-1)]), (p[-1], p[-min(4, len(p))])):
            ang = atan2(b[1]-a[1], b[0]-a[0])
            spot = next((s for s in spots if hypot(s["x"]-a[0], s["y"]-a[1]) < 9), None)
            if spot is None:
                spots.append(spot := dict(x=a[0], y=a[1], ways=[]))
            if all(abs((ang-o+pi) % (2*pi)-pi) > .5 for o, _ in spot["ways"]):
                spot["ways"].append((ang, HALF))
    return [dict(s, arms=len(s["ways"])) for s in spots if len(s["ways"]) >= 3]


def inside(x, y, quad):
    side = [(b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) for a, b in zip(quad, quad[1:]+quad[:1])]
    return all(v >= 0 for v in side) or all(v <= 0 for v in side)


def into(row, houses, models, shape=None):
    """The building that any part of a street object goes into, or None. A board that hangs over a lower roof is no fault."""
    from pe_object_clear import faces, fmt, shape_of
    size = models[str(row["model"])]
    reach = max(abs(size[e][k]) for e in ("low", "high") for k in (0, 1))*1.5
    x, y = row["at"][:2]
    near = [h for h in houses if min(p[0] for p in h["quad"])-reach < x < max(p[0] for p in h["quad"])+reach and min(p[1] for p in h["quad"])-reach < y < max(p[1] for p in h["quad"])+reach]
    shape = shape or near and (dff := shape_of(row["name"])) and faces(dff)
    if not near or not shape:
        return None
    pts = []
    for f in shape:
        a, b, c = (fmt.transform(p, tuple(row["at"]), tuple(row["quat"])) for p in f[:3])
        pts += [a, b, c, *(tuple((p[k]+q[k])/2 for k in range(3)) for p, q in ((a, b), (b, c), (c, a))), tuple((a[k]+b[k]+c[k])/3 for k in range(3))]
    for h in near:
        top = h["at"][2]+models[str(h["model"])]["high"][2]
        if any(p[2] < top-.3 and inside(p[0], p[1], h["quad"]) for p in pts):
            return h["name"]
    return None


def beside_roads(things, lines, rules, places=(), level=None):
    """Objects along country roads and highways: [(kind of road, half width, [(x, y, z)])]. A road bare over kilometres looks unfinished.
    rules: "beside" of config/roadside_communities.json; places: the communities; level(x, y): the ground, to leave raised roads alone."""
    from plan_things import along
    put, short = Counter(), defaultdict(float)
    for road, half, line in lines:
        flat, total = [p[:2] for p in line], sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(line, line[1:]))
        if total < 40:
            continue
        heights, run = [], 0.
        for a, b in zip([line[0], *line], line):
            run += hypot(b[0]-a[0], b[1]-a[1])
            heights.append((run, b[2]))

        def stands(s, side, kind, r):
            x, y, *_ = along(flat, s)
            if level:
                z, ground = min(heights, key=lambda h: abs(h[0]-s))[1], level(x+.1, y+.1)
                if ground is not None and abs(z-ground) > 4:
                    return False
            if "near" in r and not any(hypot(x-u, y-v) < r["near"] for u, v in places):
                return False
            if not things.beside(flat, s, side, half, r["off"], kind, r["names"], 12):
                return False
            things.rows[-1]["fixed"] = r["turn"]
            put[kind] += 1
            return True
        for kind, r in rules[road].items():
            if "gap" in r:  # one row on one side
                side, s = things.dice.choice((1, -1)), 14.
                while s < total-12:
                    stands(s, side, kind, r)
                    s += r["gap"]
                continue
            short[road, kind] += r["per_km"]*total/1000
            for _ in range(4*int(short[road, kind])):
                if short[road, kind] < 1:
                    break
                short[road, kind] -= stands(12+things.dice.random()*(total-24), things.dice.choice((1, -1)), kind, r)
    return dict(put)


def kerb(street, x, y, nx, ny, most=16.):
    """How far the lanes reach from a place on a street to one side, or None where they don't end within reach."""
    if not (h := street(x, y)) or h[1] == "pave":
        return None
    d = 0.
    while d < most:
        d += .5
        h = street(x+nx*d, y+ny*d)
        if not h or h[1] == "pave":
            return d-.25
    return None


def half_of(street, line):
    """Half the lanes of an original street, the middle of what is measured along it, or None where that is no even street."""
    from plan_things import along, length
    total, found = length(line), []
    for k in range(1, max(3, int(total/8))):
        s = total*k/max(3, int(total/8))
        x, y, dx, dy = along(line, s)
        found += [d for side in (1, -1) if (d := kerb(street, x, y, dy*side, -dx*side)) is not None]
    found.sort()
    return found[len(found)//2] if len(found) >= 3 and found[len(found)//2] >= 2.5 else None


def standing(root, lines, models):
    """What the original has along its own streets: [(x, y, name)] of everything small, such as lamps, signs and trees."""
    from pe_region_surfaces import index
    if not lines:
        return []
    xs, ys = [p[0] for l in lines for p in l], [p[1] for l in lines for p in l]
    small = {v["name"].lower() for v in models.values() if "high" in v and max(v["high"][k]-v["low"][k] for k in (0, 1)) < 12}
    rows = index(root).execute("select authored_name, x, y from placement where is_lod=0 and x between ? and ? and y between ? and ?", (min(xs)-20, max(xs)+20, min(ys)-20, max(ys)+20))
    return [(x, y, n.lower()) for n, x, y in rows if n and n.lower() in small]


RING = (0, 0), (.1, 0), (-.1, 0), (0, .1), (0, -.1)  # saving rounds places: right beside a fence is too close


def furnish(planner):
    """Adds the rows of everything along the streets to a pe_neighbourhood_plan.Planner whose houses, plots and plants are done."""
    from plan_things import Things, table
    from base import load
    from pe_object_clear import reaches
    from pe_roadside import risen
    feet, models = load("feet.json"), planner.models
    number = {}
    for k, v in models.items():
        number.setdefault(v["name"].lower(), int(k))
    things = Things(Land(planner.street), f"{planner.settings['seed']} things", planner.zones)
    old_free, old_road = things.free, things.land.road_at
    things.free = lambda x, y, room, kind: old_free(x, y, room, kind) and all(planner.taken(x+a, y+b) is None for a, b in RING) and planner.height(x, y) is not None
    for r in planner.builder.rows:
        if r["type"] == "plant" or r["type"] == "street object":
            things.at.add(*r["at"][:2], r["type"])
    homes = [r for r in planner.builder.rows if r["quad"]]
    middle = lambda r: (sum(p[0] for p in r)/len(r), sum(p[1] for p in r)/len(r))
    lots, spots = [], []
    for r in planner.lots:
        lot = planner.cities[r["city"]][0][r["source"]]
        kind = planner.rules[r["area"]].get("like", "").split(" of ")[0]
        row = dict(city=r["city"], district=lot["main"]["district"], front=r["front"], out=r["out"], house=r["house"], group=kind)
        lots.append(row)
        spots.append((*r["front"][:2], (r["city"], kind, lot["main"]["district"])))
    for r in planner.builder.rows:
        if r["quad"]:
            x, y = middle(r["quad"])
            things.houses.add(x, y, [tuple(p) for p in r["quad"]])

    def owner(x, y, reach):
        near = min(((hypot(a-x, b-y), t) for a, b, t in spots if abs(a-x) < reach and abs(b-y) < reach), default=None, key=lambda t: t[0])
        return near[1] if near and near[0] < reach else None
    main = max({s[2][0] for s in spots}, key=lambda c: sum(s[2][0] == c for s in spots)) if spots else None
    things.junctions(junction_rows(planner.roads["edges"]), lambda x, y: (owner(x, y, 130) or (None,))[0])
    total = 0.
    for name, e in sorted(planner.roads["edges"].items()):
        if e["type"] != "street":
            continue
        line = [tuple(map(float, p[:2])) for p in e["points"]]
        run = sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(line, line[1:]))
        own = owner(*line[len(line)//2], 130)
        if own:
            total += run
        things.street(line, HALF, *(own or (main, "open", None)))
    if planner.settings.get("original_things"):  # streets of the original stand almost bare in its half-built cities
        from pe_original_blocks import borrowed
        first, old = borrowed(planner.settings["area"]), [[tuple(map(float, p[:2])) for p in l] for l in borrowed(planner.settings["area"])["lines"]]
        own_free, busy, lit = things.free, first["busy"], []
        for x, y, name in standing(ROOT, old, models):
            things.at.add(x, y, "original")
            if "lamp" in name or "light" in name:
                lit.append((x, y))
        def beside_old(x, y, room, kind):
            if any(planner.height(x+3*a, y+3*b) is None for a, b in RING):  # at the very edge of a surface, saving could round it off
                return False
            return (floor(x), floor(y)) not in busy and not (kind == "lamp" and any(abs(a-x) < 22 and abs(b-y) < 22 for a, b in lit)) and own_free(x, y, room, kind)
        things.free, before, far = beside_old, len(things.rows), 0.
        for line in old:
            half = half_of(planner.street, line)
            own = owner(*line[len(line)//2], 130)
            if half is None:
                continue
            far += sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(line, line[1:]))
            things.street(line, half, *(own or (main, "open", None)))
        things.free = own_free
        total += far
        lamps_ = sum(r["kind"] == "lamp" for r in things.rows[before:])
        print(f"original streets: {len(lit)} lamps there, {lamps_} more and {len(things.rows)-before-lamps_} other things along {far/1000:.1f} km, {1000*(len(lit)+lamps_)/max(1., far):.0f} lamps per km")
    rules = json.loads((ROOT/"config/roadside_communities.json").read_text("utf-8"))["beside"]
    bare = [("road", HALF, risen(e["points"], e["heights"])) for _, e in sorted(planner.roads["edges"].items()) if e["type"] == "road" and len(e["points"]) > 1]
    high = ROOT/"analysis/regions"/f"{planner.settings['area']}-highways/highway.pickle"
    if high.exists():
        bare += [("highway", line.get("half") or 10., [tuple(map(float, p[:3])) for p in line["points"]]) for _, line in sorted(pickle.loads(high.read_bytes())["lines"].items())]
    beside_roads(things, bare, rules, [r["at"] for r in planner.settings["open"] if r.get("by") == "roadside"], planner.height)
    things.behind(lots, None, total/1000, None)
    count = defaultdict(int)
    from pe_layers import foot as foot_of
    from pe_region_complete import terraced
    shaped = terraced(dict(lots=planner.lots), lambda x, y: None if (z := planner.height(x, y)) is None else (z, "ground"))
    for r in things.rows:
        name = r["name"].lower()
        if name not in number:
            continue
        size = models[str(number[name])]
        if max(size["high"][k]-size["low"][k] for k in (0, 1)) > WIDE:  # a whole patch of trees in one model
            continue
        foot = feet.get(name, (0, 0, models[str(number[name])]["low"][2], 0, 0, 0))
        to_road = r["turn"]-pi/2 if r["kind"] == "signal" else r["turn"]
        if "fixed" in r and r["kind"] != "lamp":
            turn = to_road+r["fixed"]*pi/180
        elif hypot(foot[3], foot[4]) > ARM and r["kind"] in ("signal", "lamp"):
            turn = to_road-atan2(foot[4], foot[3])  # the arm over the road
        elif r["from_kerb"] < 0:
            turn = r["turn"]
        else:
            found = next((t["things"][r["kind"]]["faces"] for t in load("objects.json").get((owner(r["x"], r["y"], 130) or (main,))[0], {}).get("streets", {}).values() if r["kind"] in t["things"]), [[0, 1]])
            turn = to_road+found[0][0]*pi/180
        c, s = cos(turn), sin(turn)
        hit = planner.street(r["x"], r["y"])
        ground = hit[0] if hit else planner.height(r["x"], r["y"])
        if ground is None or hit and hit[1] != "pave":
            continue
        plant = r["kind"] in PLANTS
        if plant:
            foot = 0, 0, foot[2]  # a plant's origin is its trunk
        if plant and not planner.allowed(number[name], r["x"], r["y"], ground):
            continue
        at = r["x"]-foot[0]*c+foot[1]*s, r["y"]-foot[0]*s-foot[1]*c
        planner.builder.put(dict(id=None, model=number[name], name=models[str(number[name])]["name"], type="plant" if plant else "street object", pos=(0, 0, 0), quat=(0, 0, 0, 1)),
                            turn, lambda p, at=at: at, ground-foot[2]-.03, None, None)
        if plant and planner.taken_back():
            continue
        if not plant and planner.zones and reaches(planner.builder.rows[-1], planner.zones):  # a wide board over the lane
            planner.builder.rows.pop()
            continue
        if not plant and planner.settings.get("original_things"):  # beside a shaped plot the ground can lie lower than the land did
            row = planner.builder.rows[-1]
            if (hit := planner.street(*foot_of(row))) and hit[1] != "pave":  # its foot ended up past the kerb
                planner.builder.rows.pop()
                continue
            z = (planner.street(*foot_of(row)) or shaped(*foot_of(row)) or (None,))[0]
            if z is None or abs(row["at"][2]+size["low"][2]-z) > 1.:
                planner.builder.rows.pop()
                continue
        if not plant and into(planner.builder.rows[-1], homes, models):
            planner.builder.rows.pop()
            continue
        count[r["kind"]] += 1
    return dict(count)
