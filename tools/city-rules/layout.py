"""One simple form for a city on paper, read from a built region, an original district or a plan, so all three can be checked alike.

layout = dict(name, streets=[dict(points, kind)], nodes=[dict(x, y, arms)], plots=[dict(id, ring, area)], areas={name: dict(city, districts, group, build)},
              lots=[dict(plot, area, front, out, house=[left, right, near, far], model, group)], objects=[dict(kind, name, x, y)])
Heights belong to the terrain checks, not here.
"""
from collections import Counter, defaultdict
from math import cos, dist, floor, hypot, sin
import json
import pickle

from base import ROOT, Grid, inside, kept, places, survey
from objects import kind
from streets import GROUPS, Streets
from pe_settings import settings as saved  # noqa: E402

STREET_TYPES = ("street", "road")


def quad(lot):
    """Corners of a lot's building in the world. Along the street is to the left of the way out, as in the lots reader."""
    c, s, (a, b, n, f) = cos(lot["out"]), sin(lot["out"]), lot["house"]
    return [(lot["front"][0]-s*u-c*v, lot["front"][1]+c*u-s*v) for u, v in ((a, n), (b, n), (b, f), (a, f))]


def built(region, roads):
    """A region we built: analysis/regions/<region>/city.json with the roads it stands on."""
    data = json.loads((ROOT/f"analysis/regions/{region}/city.json").read_text("utf-8"))
    net = pickle.loads((ROOT/f"analysis/regions/{roads}/roads.pickle").read_bytes())
    settings = saved(ROOT, "region_builds")[region]
    models = survey("models.json")
    arms = Counter(n for e in net["edges"].values() if e["type"] in STREET_TYPES for n in (e["a"], e["b"]))
    use = lambda a: Counter(GROUPS.get(u, "other") for u in a.get("uses") or ["house"]).most_common(1)[0][0]
    areas = {a["name"]: dict(city=a["city"], districts=a["districts"], group=use(a), build=a.get("build", True)) for a in settings["areas"]}
    main = {}
    for o in data["objects"]:
        if o["part_of"] is None and o["type"].startswith("building"):
            main.setdefault((o["plot"], o["source"]), []).append(o)
    lots = []
    for v in data["lots"]:
        mine = main.get((v["plot"], v["source"]), [])
        o = min(mine, key=lambda o: dist(o["at"][:2], v["front"]), default=None)
        lots.append(dict(plot=v["plot"], area=v["area"], front=v["front"], out=v["out"], house=v["house"], model=o and o["model"], group=GROUPS.get((models.get(str(o and o["model"])) or {}).get("use"), "other"), roof=(models.get(str(o and o["model"])) or {}).get("roof")))
    fake = lambda o: dict(name=o["name"], type=o["type"])
    return dict(name=region, streets=[dict(points=[p[:2] for p in e["points"]], kind=e["type"]) for e in net["edges"].values()], nodes=[dict(x=net["nodes"][n][0], y=net["nodes"][n][1], arms=k) for n, k in arms.items() if k >= 3],
                plots=[dict(id=i, ring=[p[:2] for p in r], area=k) for i, (r, k) in enumerate(zip(data["plots"], data["kinds"]))], areas=areas, lots=lots,
                objects=[dict(kind=k, name=o["name"], x=o["at"][0], y=o["at"][1]) for o in data["objects"] if (k := kind(fake(o)))])


def original(city, district):
    """An original district in the same form, as a check of the checker."""
    s, rows = Streets(city), [r for r in kept("lot-rows.pickle") if r["city"] == city and r["district"] == district]
    lots = {v["id"]: v for v in kept(f"lots-{city}.pickle")}
    group = Counter(r["group"] for r in rows).most_common(1)[0][0]
    blocks = {b["id"]: b for b in survey("blocks.json")}
    mine = sorted({r["block"] for r in rows if r["block"] in blocks and blocks[r["block"]]["area"] < 90000})
    xs, ys = [r["at"][0] for r in rows], [r["at"][1] for r in rows]
    near = Grid(60)
    for r in rows:
        near.add(*r["at"], 1)
    close = lambda x, y: any(True for _ in near.near(x, y, 60))
    street = [r for r in s.rows if r["type"] in STREET_TYPES and close(r["x"], r["y"])]
    ends = lambda r: [(r["x"]-r["dx"]*r["length"]/2, r["y"]-r["dy"]*r["length"]/2), (r["x"]+r["dx"]*r["length"]/2, r["y"]+r["dy"]*r["length"]/2)]
    return dict(name=f"{city} {district}", streets=[dict(points=ends(r), kind=r["type"]) for r in street], nodes=[dict(x=x, y=y, arms=t[0]) for c in s.joints.cells.values() for x, y, t in c if close(x, y)],
                plots=[dict(id=b, ring=blocks[b]["shape"], area="all") for b in mine], areas={"all": dict(city=city, districts=[district], group=group, build=True)},
                lots=[dict(plot=r["block"], area="all", front=lots[r["id"]]["line"], out=lots[r["id"]]["out"], house=lots[r["id"]]["house"], model=r["model"], group=r["group"], roof=r["roof"]) for r in rows],
                objects=[dict(kind=o["kind"], name=o["name"], x=o["x"], y=o["y"]) for o in kept(f"objects-{city}.pickle") if min(xs)-60 < o["x"] < max(xs)+60 and min(ys)-60 < o["y"] < max(ys)+60 and close(o["x"], o["y"])])


# ---- measures -------------------------------------------------------------
def on_block(ring, quads):
    """(share under buildings, share of the strip along the block's edge that is built)"""
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    size = max(4, ((max(xs)-min(xs))*(max(ys)-min(ys))/350)**.5)
    n = roof = rim = front = 0
    edges = list(zip(ring, ring[1:]+ring[:1]))
    for i in range(floor(min(xs)/size), floor(max(xs)/size)+1):
        for j in range(floor(min(ys)/size), floor(max(ys)/size)+1):
            x, y = (i+.5)*size, (j+.5)*size
            if not inside(x, y, ring):
                continue
            over = any(inside(x, y, q) for q in quads)
            d = min(hypot(x-a[0]-t*(b[0]-a[0]), y-a[1]-t*(b[1]-a[1])) for a, b in edges for t in (max(0, min(1, ((x-a[0])*(b[0]-a[0])+(y-a[1])*(b[1]-a[1]))/((b[0]-a[0])**2+(b[1]-a[1])**2 or 1))),))
            n, roof = n+1, roof+over
            if 5 < d < 16:
                rim, front = rim+1, front+over
    return (roof/n if n else 0), (front/rim if rim else 0)


def neighbours(lots):
    """[(lot, next lot, gap, difference in setback)] of buildings side by side on one street."""
    out, bins = [], Grid(60)
    for v in lots:
        bins.add(*v["front"], v)
    for v in lots:
        c, s, h, best = cos(v["out"]), sin(v["out"]), v["house"], None
        for _, o in bins.near(*v["front"], 110):
            if o is v or o["plot"] != v["plot"] or cos(o["out"]-v["out"]) < .94:
                continue
            pts = [(-(x-v["front"][0])*s+(y-v["front"][1])*c, -(x-v["front"][0])*c-(y-v["front"][1])*s) for x, y in quad(o)]
            gap, near = min(p[0] for p in pts)-h[1], min(p[1] for p in pts)
            if -3 < gap < 30 and abs(near-h[2]) < 12 and (best is None or gap < best[0]):
                best = gap, o, abs(near-h[2])
        if best:
            out.append((v, best[1], best[0], best[2]))
    return out


def twins(lots, reach=100):
    """How many lots have the same building again within reach."""
    bins, n = Grid(60), 0
    for v in lots:
        bins.add(*v["front"], v)
    for v in lots:
        n += any(o is not v and o["model"] == v["model"] for _, o in bins.near(*v["front"], reach))
    return n


def length(points):
    return sum(dist(a, b) for a, b in zip(points, points[1:]))
