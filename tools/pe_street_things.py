"""What stands along a new city's streets: lamps, signals, wire poles, hydrants, bins, benches, news stands, street trees, rubbish.

Amounts, places and models are those measured around the neighbourhood that each street's houses are copied from (tools/city-rules:
objects, junctions, district_things). The same rules make the paper plans; here they run along the streets as they were really cut,
after houses, plots, fences and garden plants stand. pe_neighbourhood_plan.py calls furnish() for a region with "street_things": true.
"""
from collections import defaultdict
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import json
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


RING = (0, 0), (.1, 0), (-.1, 0), (0, .1), (0, -.1)  # saving rounds places: right beside a fence is too close


def furnish(planner):
    """Adds the rows of everything along the streets to a pe_neighbourhood_plan.Planner whose houses, plots and plants are done."""
    from plan_things import Things, table
    from base import load
    from pe_object_clear import reaches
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
    things.behind(lots, None, total/1000, None)
    count = defaultdict(int)
    for r in things.rows:
        name = r["name"].lower()
        if name not in number:
            continue
        size = models[str(number[name])]
        if max(size["high"][k]-size["low"][k] for k in (0, 1)) > WIDE:  # a whole patch of trees in one model
            continue
        foot = feet.get(name, (0, 0, models[str(number[name])]["low"][2], 0, 0, 0))
        to_road = r["turn"]-pi/2 if r["kind"] == "signal" else r["turn"]
        if hypot(foot[3], foot[4]) > ARM and r["kind"] in ("signal", "lamp"):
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
        count[r["kind"]] += 1
    return dict(count)
