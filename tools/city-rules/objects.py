"""Where street objects and plants stand: distance from the kerb, spacing, distance to junctions, which part of a lot. objects.py [city ...]

Writes data/city-rules/objects.json (by city and kind of street) and cache/objects-<city>.pickle (each object with its measures).
"""
from collections import Counter, defaultdict
from math import atan2, cos, floor, hypot, pi, sin
from multiprocessing import Pool
import re
import sys
import time

from base import CITIES, TOWNS, Grid, keep, kept, load, mid, places, q, save, workers
from streets import Streets

KINDS = [(k, re.compile(p)) for k, p in (
    ("signal", r"traffic_?light|mtraffic|lights?_traf"), ("billboard", r"billb"), ("cone or road works", r"trafficcone|roadwork|roadbarrier|strtbarrier|warning"), ("level crossing", r"traincross"),
    ("path light", r"bollardlight|bollard.*light|condolight|outsidelight|floodlite|floodlight|flood_lite"), ("lamp", r"lamp|streetl|singlelight|doublestreet"),
    ("wire pole", r"telgrph|telgraph|tlgraph|telepole|tele_?pole|cablepost|telegraph|gay_tel|lgraphpole"), ("hydrant", r"hydrant"), ("letter box at a house", r"mailbox"), ("post box", r"postbox|post_box"),
    ("phone", r"phone"), ("bus stop", r"bustop|bussign|busstop|bus_stop"), ("news stand", r"news?stand|papermach"), ("parking meter", r"parkingmeter"), ("vending machine", r"sprunk$|ext_candy|vendmach"),
    ("street bin", r"^bin\d|wastebin|trashbin|cj_bin|binnt|litterbin"), ("skip or dumpster", r"dumpster|^dump|cj_dump|skip"), ("rubbish", r"blackbag|cardb|box_?pile|tyre|palette|pallet|woodenbox|litter|recycl|rcycl|drum|barrel|oldwood"),
    ("bench or table", r"bench|parktable|pikniktbl"), ("sun bed or beach", r"sunbed|lounge|sunstool|umbrella"), ("fuel pump", r"petrolpump|gaspump"), ("bollard", r"bollard|blocker"), ("barrier", r"barrier"), ("road sign", r"roadsign|hghwysgn|hghway|frway|noparking|carpark\d|sign"),
    ("loose fence", r"dyn_mesh|dyn_f_|fence|tall_f"))]
PLANTS = [(k, re.compile(p)) for k, p in (("hydrant", r"hydrant"), ("palm", r"palm|palwee|josh"), ("fir or pine", r"fir|pine|redwood|cedar"), ("bed or planter", r"planter|pflower|flwbd|flower|kb_|pot"), ("bush or hedge", r"bush|hedge|fern|agave|cact|scrub|grass|weed|vbbig"), ("tree", r"tree|elm|oak|ash|copse|aw_|locust|hazel"))]


def kind(p):
    n = p["name"].lower()
    if p["type"] == "plant":
        return next((k for k, r in PLANTS if r.search(n)), "other plant")
    if p["type"] in ("street object", "sign", "fence or wall", "small structure"):
        return next((k for k, r in KINDS if r.search(n)), None)
    return None


def local(lot, x, y):
    c, s = cos(lot["out"]), sin(lot["out"])
    dx, dy = x-lot["line"][0], y-lot["line"][1]
    return -dx*s+dy*c, -(dx*c+dy*s)


def one(city):
    feet = load("feet.json")
    start, streets = time.time(), Streets(city)
    lots = Grid(40)
    for v in kept(f"lots-{city}.pickle"):
        lots.add(*v["main"]["at"], v)
    rows = []
    for p in places(city):
        k = kind(p)
        if not k or p.get("part_of"):
            continue
        n, a = p["name"].lower(), p["quat"]
        turn = 2*atan2(a[2], a[3])
        c, s = cos(turn), sin(turn)
        foot = feet.get(n, (0, 0, 0, 0, 0, 0))
        x, y, z = p["pos"][0]+foot[0]*c-foot[1]*s, p["pos"][1]+foot[0]*s+foot[1]*c, p["pos"][2]+foot[2]
        reach = foot[3]*c-foot[4]*s, foot[3]*s+foot[4]*c
        hit = streets.nearest(x, y, z)
        rec = dict(id=p["id"], kind=k, name=p["name"].lower(), x=x, y=y, z=z, block=p["block"])
        if hit:
            t, s, r = hit
            edge, walk, step = streets.kerb(t, r)
            rec.update(street=r["class"], off=abs(t)-edge, side=1 if t > 0 else -1, walk=walk, width=r["width"], rise=z-r["z"], i=r["i"], dir=(r["dx"], r["dy"]))
            nx, ny = r["dy"]*rec["side"], -r["dx"]*rec["side"]  # away from the road
            if hypot(*reach) > .4:  # how far the arm reaches over the road, and along it
                rec["over_road"], rec["along_road"] = -(reach[0]*nx+reach[1]*ny), abs(reach[0]*r["dx"]+reach[1]*r["dy"])
            rec["faces"] = round((turn-atan2(-ny, -nx))*180/pi % 360)  # the model's x axis against the way to the road
            j = streets.junction(x, y)
            rec["junction"] = j[0]
            rec["arms"], rec["signals"] = j[1] or (None, None)
        best = None
        for d, v in lots.near(x, y, 60):
            a, b = local(v, x, y)
            if v["span"][0]-1 <= a <= v["span"][1]+1 and -.5 <= b <= v["deep"]+2 and (best is None or d < best[0]):
                best = d, v, a, b
        if best:
            _, v, a, b = best
            h = v["house"]
            rec.update(lot=v["id"], use=v["main"]["use"], part="front" if b < h[2] else "back" if b > h[3] else "side" if a < h[0] or a > h[1] else "at the wall",
                       wall=max(h[0]-a, a-h[1], h[2]-b, b-h[3], 0), border=min(a-v["span"][0], v["span"][1]-a, v["deep"]-b))
        rows.append(rec)
    # spacing: next object of the same kind on the same side; and how the two sides relate
    by = defaultdict(lambda: Grid(40))
    for r in rows:
        if "off" in r and r["off"] < 9:
            by[r["kind"]].add(r["x"], r["y"], r)
    for r in rows:
        if "off" not in r or r["off"] >= 9:
            continue
        same, other = None, None
        for d, w in by[r["kind"]].near(r["x"], r["y"], 90):
            if w is r or abs(w["dir"][0]*r["dir"][1]-w["dir"][1]*r["dir"][0]) > .3:
                continue
            along = abs((w["x"]-r["x"])*r["dir"][0]+(w["y"]-r["y"])*r["dir"][1])
            across = abs((w["x"]-r["x"])*r["dir"][1]-(w["y"]-r["y"])*r["dir"][0])
            if across < 3 and along > .8 and (same is None or along < same):
                same = along
            elif 6 < across < r["width"]+12 and (other is None or along < other):
                other = along
        r["next"], r["facing"] = same, other
    keep(f"objects-{city}.pickle", rows)
    km = Counter()
    for r in streets.rows:
        km[r["class"]] += r["length"]/1000
    table = {}
    for c in km:
        mine = [r for r in rows if r.get("street") == c and r["off"] < 9]
        table[c] = dict(km=round(km[c], 1), things={})
        for k, n in Counter(r["kind"] for r in mine).most_common():
            s = [r for r in mine if r["kind"] == k]
            paired = [r["facing"] < .25*r["next"] for r in s if r.get("next") and r.get("facing") is not None]
            table[c]["things"][k] = dict(count=n, per_km=round(n/max(km[c], .1), 1), from_kerb=q([r["off"] for r in s]), next_same_side=q([r["next"] for r in s if r.get("next")], (.25, .5, .75), 0),
                                         none_opposite=round(sum(r.get("facing") is None for r in s)/n, 2), paired=round(sum(paired)/len(paired), 2) if paired else None,
                                         to_junction=q([r["junction"] for r in s if r["junction"] is not None], (.1, .25, .5), 0), rise=mid([r["rise"] for r in s]), over_road=mid([r["over_road"] for r in s if "over_road" in r]), faces=Counter(round(r["faces"]/90)*90 % 360 for r in s).most_common(2), models=Counter(r["name"] for r in s).most_common(4))
    return city, dict(objects=len(rows), streets=table), round(time.time()-start)


if __name__ == "__main__":
    todo, out = sys.argv[1:] or CITIES+TOWNS, {}
    with Pool(min(len(todo), workers(.6, 2))) as pool:
        for city, table, t in pool.imap_unordered(one, todo, chunksize=1):
            out[city] = table
            print(city, table["objects"], {k: v["km"] for k, v in table["streets"].items()}, t, "s", flush=True)
    save("objects.json", out)
