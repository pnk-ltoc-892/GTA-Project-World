"""No-object zones around roads: one rule for the planners and for the check. Distances are in config/object_rules.json.

Zones(rows, spots, stars) holds the roads of a place; zones.why(x, y, z, kind) says which rule an object there would break, or None.
  rows   road samples (name, type, x, y, z, half width, raised, (dx, dy)); z of the road surface
  spots  junctions (x, y, half width, type)
  stars  interchanges as outlines [(x, y), ...]
"""
from collections import defaultdict
from functools import lru_cache
from math import floor, hypot
from pathlib import Path
import json
import pickle
import re

ROOT = Path(__file__).resolve().parents[1]
CELL = 25.
KINDS = [("lamp", r"lamp|streetl|singlelight|doublestreet|bollardlight|floodli"), ("sign", r"traffic_?light|mtraffic|roadsign|hghwysgn|hghway|frway|noparking|sign(?!al)"), ("billboard", r"billb"), ("barrier", r"barrier|bollard|blocker|railing|armco|crash|fence|gate"),
         ("pole", r"telgr|telegr|tlgraph|telepole|tele_?pole|cablepost|pylon|mast"), ("furniture", r"bench|bin\d|hydrant|phone|mailbox|postbox|bus_?sto|bussign|news?stand|papermach|parkingmeter|vend|table"), ("rubbish", r"dump|skip|bag|cardb|box_?pile|tyre|tire|palette|pallet|litter|recycl|barrel|drum|crate")]
KINDS = [(k, re.compile(p)) for k, p in KINDS]
SMALL_PLANT = re.compile(r"bush|hedge|fern|agave|cact|scrub|grass|weed|flower|reed|plant|vbbig|pot")


@lru_cache(None)
def rules():
    return json.loads((ROOT/"config/object_rules.json").read_text("utf-8"))


def kind_of(name, sort):
    """The rule's word for an object, from its name and its type in the city survey (data/city-survey/models.json)."""
    name = name.lower()
    if sort == "plant":
        return "bush" if SMALL_PLANT.search(name) and not re.search(r"tree|palm", name) else "tree"
    if sort in ("building", "building with ground", "structure", "small structure"):
        return "building"
    return next((k for k, r in KINDS if r.search(name)), "barrier" if sort == "fence or wall" else "sign" if sort == "sign" else "other")


def inside(x, y, ring):
    hit = False
    for (a, b), (c, d) in zip(ring, [*ring[1:], ring[0]]):
        if (b > y) != (d > y) and x < (c-a)*(y-b)/(d-b)+a:
            hit = not hit
    return hit


class Zones:
    def __init__(self, rows, spots=(), stars=()):
        self.rows, self.spots, self.stars = defaultdict(list), defaultdict(list), list(stars)
        self.boxes = [(min(p[0] for p in s), min(p[1] for p in s), max(p[0] for p in s), max(p[1] for p in s)) for s in self.stars]
        for r in rows:
            self.rows[floor(r[2]/CELL), floor(r[3]/CELL)].append(r)
        for s in spots:
            self.spots[floor(s[0]/CELL), floor(s[1]/CELL)].append(s)
        self.far = max((max(v.values()) for v in rules()["keep_off"].values()))

    def near(self, x, y, reach, table=None):
        n, i, j = int(reach//CELL)+1, floor(x/CELL), floor(y/CELL)
        for a in range(i-n, i+n+1):
            for b in range(j-n, j+n+1):
                yield from (self.rows if table is None else table).get((a, b), ())

    def why(self, x, y, z=None, kind="tree", wide=0., tall=8.):
        """The first rule broken by an object with its foot at (x, y, z), or None. wide: how far a crown or roof reaches out."""
        set_ = rules()
        for r in self.near(x, y, self.far+18):
            name, road, u, v, level, half, raised = r[:7]
            d = hypot(u-x, v-y)
            if d > half+self.far+wide+4:
                continue
            dx, dy = r[7]
            off, along = abs(-(x-u)*dy+(y-v)*dx), abs((x-u)*dx+(y-v)*dy)
            if along > 5:
                continue
            if raised and z is not None and z < level-set_["bridge"]["deck"]:  # stands on the ground below the deck
                if off-half-wide < set_["bridge"]["sides"] and z+tall > level-set_["bridge"]["deck"]-set_["bridge"]["below"]:
                    return f"under the bridge of {name}, too tall by {z+tall-level+set_['bridge']['deck']+set_['bridge']['below']:.1f}"
                if off-half < set_["keep_off"]["bridge"][kind] and z+tall > level-1:
                    return f"{off-half:.1f} from the bridge of {name}; {kind} needs {set_['keep_off']['bridge'][kind]}"
                continue
            if z is not None and z > level+12:  # a road far below, such as in a tunnel or cutting
                continue
            need = set_["keep_off"]["bridge" if raised else road][kind]
            if off-half < need-1e-6:
                return f"{off-half:.1f} from the edge of {name} ({road}); {kind} needs {need}"
            if wide and off-half-wide < set_["lane"]["beside"] and (z is None or z+tall > level+.3 and z+tall*.3 < level+set_["lane"]["height"]):
                return f"its crown reaches over {name}"
        for a, b, half, road in self.near(x, y, 30, self.spots):
            need = set_["junction"].get(road, {}).get(kind)
            if need and hypot(a-x, b-y) < half+need:
                return f"{hypot(a-x, b-y)-half:.1f} from a junction; {kind} needs {need}"
        if kind not in ("lamp", "sign", "barrier"):
            for box, ring in zip(self.boxes, self.stars):
                if box[0] <= x <= box[2] and box[1] <= y <= box[3] and inside(x, y, ring):
                    return "on the ground of an interchange"
        return None


def hull(points):
    """Smallest convex outline."""
    p = sorted(set(points))
    def side(rows):
        out = []
        for q in rows:
            while len(out) > 1 and (out[-1][0]-out[-2][0])*(q[1]-out[-2][1])-(out[-1][1]-out[-2][1])*(q[0]-out[-2][0]) <= 0:
                out.pop()
            out.append(q)
        return out[:-1]
    return side(p)+side(p[::-1])


def star(points, outside=None):
    """Outline of an interchange's ground: its lines' hull, moved out by the rule."""
    out = rules()["interchange"]["outside"] if outside is None else outside
    ring = hull([(round(p[0], 1), round(p[1], 1)) for p in points])
    x, y = sum(p[0] for p in ring)/len(ring), sum(p[1] for p in ring)/len(ring)
    return [(p[0]+(p[0]-x)/(hypot(p[0]-x, p[1]-y) or 1)*out, p[1]+(p[1]-y)/(hypot(p[0]-x, p[1]-y) or 1)*out) for p in ring]


def along(points, step=6.):
    """(x, y, z or None, dx, dy) every few units of a line of points with or without heights."""
    for a, b in zip(points, points[1:]):
        d = hypot(b[0]-a[0], b[1]-a[1])
        n = max(1, round(d/step))
        for k in range(n):
            t = (k+.5)/n
            if d:
                yield a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t if len(a) > 2 and a[2] is not None and b[2] is not None else None, (b[0]-a[0])/d, (b[1]-a[1])/d


def built(area):
    """Zones of one area we built, from its saved roads (pe_road_cut.py) or raised roads (pe_highway.py): (rows, junctions, interchanges)."""
    folder, rows, spots, stars = ROOT/"analysis/regions"/area, [], [], []
    if (folder/"roads.pickle").exists():
        from pe_road_net import at
        d = pickle.loads((folder/"roads.pickle").read_bytes())
        types = json.loads((ROOT/"config/road_types.json").read_text("utf-8"))
        road = {"link": "street", "lead": "street"}
        arms = defaultdict(list)
        for n, e in d["edges"].items():
            half, kind = types[e["type"]]["half"], road.get(e["type"], e["type"])
            for s, z in zip(e["s"], e["z"]):
                p, u = at(e["points"], s)
                rows.append((n, kind, *p, z, half, False, u))
            arms[e["a"]].append((half, kind)), arms[e["b"]].append((half, kind))
        if (folder/"draped.pickle").exists():  # tracks laid onto original land
            laid = pickle.loads((folder/"draped.pickle").read_bytes())
            for n, l in laid["lines"].items():
                for p, q in zip(l, l[1:]):
                    size = hypot(q[0]-p[0], q[1]-p[1]) or 1.
                    rows.append((n, "track", *p, laid["half"], False, ((q[0]-p[0])/size, (q[1]-p[1])/size)))
        order = ("highway", "ramp", "road", "street", "track")
        for n, v in arms.items():
            if len(v) > 2:
                spots.append((*d["nodes"][n][:2], max(h for h, _ in v), min((k for _, k in v), key=order.index)))
        for b in d["bridges"]:
            (a, c), size = b["ends"], 5.
            rows += [(b["model"], "road", x, y, b["deck"], size, True, (u, v)) for x, y, _, u, v in along([a, c])]
    if (folder/"highway.pickle").exists():
        lines = pickle.loads((folder/"highway.pickle").read_bytes())["lines"]
        kinds = {"twin": "highway", "ramp": "ramp", "road": "road", "lane": "road", "rail": "rail"}
        for n, l in lines.items():
            rows += [(n, kinds.get(l["kind"], "road"), *p, h, up, u) for p, h, up, u in zip(l["points"], l["halves"], l["high"], l["dirs"])]
        ramps = [p[:2] for l in lines.values() if l["kind"] == "ramp" for p in l["points"]]
        while ramps:  # ramps within 150 of each other belong to one interchange
            group, todo = [], [ramps.pop()]
            while todo:
                a = todo.pop()
                group.append(a)
                near = [p for p in ramps if hypot(p[0]-a[0], p[1]-a[1]) < 150]
                ramps = [p for p in ramps if p not in near]
                todo += near
            if len(group) > 6:
                stars.append(star(group))
    return rows, spots, stars
