"""Plan every missing road, track and rail with its finished height: plan_routes.py  Writes data/region-plans/cache/routes.pickle.

The whole missing network is planned as one, so every end that two regions share already has one height. Method:
start on the ground and bend the line only where it is steeper than its type allows, moving both ends alike.
Built roads are fixed points. Water and crossings then lift a line only as far as they need.
"""
from collections import Counter, defaultdict
from math import atan2, cos, dist, hypot, pi, radians, sin
import gzip
import json
import pickle
import sys

from base import NAMES, ROOT, Grid, cached, inside, mid
from water import surface
sys.path.insert(0, str(ROOT/"tools/road-survey"))

VIEW, OUT = ROOT/"data/road-network/viewer", ROOT/"data/region-plans"
KIND = {"highway": "highway", "highway interchange": "ramp", "city road": "street", "outer road": "road", "off-road track": "track", "rail": "rail", "airport runway": "runway"}
LIMIT = {"highway": .05, "ramp": .08, "street": .07, "road": .09, "track": .17, "rail": .035, "runway": .01}  # planned slope; between the original's 75% and 90%
LOW, SHALLOW = 1., 2.  # a road stands this high above the water beside it; water less deep than this is filled, deeper water gets a bridge
CLEAR = {"over road": 7.5, "over rail": 7.5, "water": 5.5}  # deck above what is below: originals 6 to 8 at least
WIDE = {"highway": 25, "ramp": 12.5, "street": 10, "road": 10, "track": 8, "rail": 7, "runway": 40}
STEP = 12


def read(name):
    return json.loads(gzip.open(VIEW/f"{name}.json.gz").read())


def shapes():
    """{index of a segment: every point of its line}; the overview file keeps only three of them."""
    out = {}
    for path in (VIEW/"cells").glob("0_*.json.gz"):
        for item in json.loads(gzip.open(path).read()):
            if item[1] == "s" and item[0] not in out:
                out[item[0]] = list(zip(item[6][::2], item[6][1::2]))
    return out


def settings():
    return json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))


def region_of():
    """A function that gives the plan region of a missing line from its middle and terrain area."""
    s, boxes = settings(), json.loads((ROOT/"config/city_survey.json").read_text("utf-8"))["fill_areas"]
    by_area = {a: r["id"] for r in s["regions"] for a in r["route_areas"] if a}
    places = [(boxes[p], r["id"]) for r in s["regions"] for p in r["places"] if p in boxes]
    def find(x, y, area):
        if any(a <= x <= c and b <= y <= d for a, b, c, d in s["no_road_link"]) or area in s["built_route_areas"]:
            return None
        if area in by_area and by_area[area]:
            return by_area[area]
        hit = [r for (a, b, c, d), r in places if a-300 <= x <= c+300 and b-300 <= y <= d+300]
        return hit[0] if hit else s["regions"][-1]["id"]
    return find


def ground():
    """Checked ground heights along the map's lines: a grid of (height or None over water, line type, built)."""
    from missing import final
    g, rows = Grid(24), final()
    roofs = roofs_in([(r["x"], r["y"], float(r["z"])) for r in rows if r["z"] is not None and r["land"] != "water" and r["state"] != "there"])
    for r in rows:
        if (r["x"], r["y"]) in roofs:
            r = dict(r, z=None)
        if r["z"] is not None and r["land"] != "water" and r["state"] != "there" and float(r["z"]) < 60:  # original ground below a water surface is a river or sea bed
            top = surface(r["x"], r["y"])
            if top is not None and float(r["z"]) < top+LOW:
                r = dict(r, z=top+LOW) if float(r["z"]) > top-SHALLOW else dict(r, land="water")
        g.add(r["x"], r["y"], (None if r["land"] == "water" else "?" if r["z"] is None else float(r["z"]), r["kind"], r["state"] == "there"))
    return g


def roofs_in(points, jump=9, most=16):
    """Places where the height read is a roof: a small group of points that stands a storey or more above the points beside it."""
    g, seen, out = Grid(26), set(), set()
    for x, y, z in points:
        g.add(x, y, (x, y, z))
    for p in points:
        if p in seen or not any(p[2]-q[2] > jump for _, q in g.near(p[0], p[1], 26)):
            continue
        group, todo, beside = {p}, [p], set()
        while todo and len(group) <= most:
            a = todo.pop()
            for _, q in g.near(a[0], a[1], 26):
                if abs(q[2]-a[2]) < 3:
                    if q not in group:
                        group.add(q)
                        todo.append(q)
                else:
                    beside.add(q)
        seen |= group
        level = mid([q[2] for q in group])
        if len(group) <= most and beside and sum(level-q[2] > jump for q in beside) > .6*len(beside):
            out |= {q[:2] for q in group}
    return out


def steady(rows):
    """Ground heights along one line without roofs and other spikes: far above the middle of the 13 samples around, or missing, is filled in from both sides. None stays water."""
    clean = []
    for i, z in enumerate(rows):
        near = sorted(v for v in rows[max(0, i-6):i+7] if isinstance(v, float))
        clean.append("?" if not isinstance(z, float) and z is not None or z is not None and near and z-near[(len(near)-1)//2] > 7 else z)
    known = [i for i, z in enumerate(clean) if isinstance(z, float)]
    if not known:
        return [None if z is None else 0. for z in clean]
    for i, z in enumerate(clean):
        if z == "?":
            a, b = max((k for k in known if k < i), default=None), min((k for k in known if k > i), default=None)
            clean[i] = clean[b] if a is None else clean[a] if b is None else clean[a]+(clean[b]-clean[a])*(i-a)/(b-a)
    return clean


def relax(z, links, fixed, least, turns=260):
    """Bend heights until no link is steeper than its limit. Moves both ends of a link alike, so a change stays local."""
    moving = links
    for turn in range(turns):
        again = []
        for link in (moving if turn % 2 else reversed(moving)):
            a, b, c = link
            d = z[b]-z[a]
            over = abs(d)-c
            if over > .02*c+.004:
                over = over if d > 0 else -over
                fa, fb = a in fixed, b in fixed
                if fa and fb:
                    continue
                share = 1. if fb else 0. if fa else .5
                z[a] += over*share*1.0
                z[b] -= over*(1-share)
                for n in (a, b):
                    if n in least and n not in fixed and z[n] < least[n]:
                        z[n] = least[n]
                again.append(link)
        if not again:
            break
        if turn % 12 == 11:  # every so often look at all links again, otherwise only near those that moved
            moving = links
        else:
            hot = {n for l in again for n in l[:2]}
            moving = [l for l in moving if l[0] in hot or l[1] in hot] if turn % 12 else [l for l in links if l[0] in hot or l[1] in hot]
    return z


def plan():
    types, find, g = read("meta")["types"], region_of(), ground()
    ends, routes = {}, []
    def node(p):
        return ends.setdefault((round(p[0]/3), round(p[1]/3)), ("n", len(ends)))
    built = Grid(40)
    for r in cached("profiles.pickle", None):
        if "width" in r and r["type"] != "off surface":
            built.add(r["x"], r["y"], r)
    pinned, where, near, h = {}, {}, defaultdict(list), {}
    arms = defaultdict(list)
    lines = shapes()
    for k, s in enumerate(read("segments")):
        kind, state = KIND[types[s[1]]], s[2]
        line = lines.get(k) or s[11]
        a, b = line[0], line[-1]
        na, nb = node(a), node(b)
        if state in (0, 3, 4):  # stands already: its ends are fixed
            for n, p in ((na, a), (nb, b)):
                low = min(((d, v[0]) for d, v in g.near(*p, 30) if isinstance(v[0], float)), default=(0, None))[1]
                # an overpass above must not lift the street below it
                hit = min(((d+(0 if low is None else abs(r["z"]-low)*2), r) for d, r in built.near(*p, 25) if KIND_OF.get(r["type"]) in (kind, *ALSO.get(kind, ()))), default=None, key=lambda t: t[0])
                if hit and (r_kind(hit[1]) == kind or low is None or abs(hit[1]["z"]-low) < 5):
                    pinned[n] = hit[1]["z"]
                arms[n].append((kind, True, s[0], a if n == nb else b))
                where[n] = p
            continue
        m = line[len(line)//2]
        region = find(m[0], m[1], s[7])
        pts = [a]
        for p, q in zip(line, line[1:]):
            k = max(1, round(dist(p, q)/STEP))
            pts += [(p[0]+(q[0]-p[0])*i/k, p[1]+(q[1]-p[1])*i/k) for i in range(1, k+1)] if dist(p, q) > .5 else []
        if len(pts) < 2:
            continue
        ids = [na]+[(s[0], i) for i in range(1, len(pts)-1)]+[nb]
        length = sum(dist(p, q) for p, q in zip(pts, pts[1:]))
        found = steady([min(((d, v) for d, v in g.near(*p, 16)), default=(0, ("?",)), key=lambda t: t[0])[1][0] for p in pts])
        for n, p, z in zip(ids, pts, found):
            where[n] = p
            if n not in h or h[n] is not None and z is not None and z < h[n]:
                h[n] = z
        for i, j, p, q in zip(ids, ids[1:], pts, pts[1:]):
            c = LIMIT[kind]*dist(p, q)
            near[i].append((j, c)), near[j].append((i, c))
        arms[na].append((kind, False, s[0], pts[min(2, len(pts)-1)])), arms[nb].append((kind, False, s[0], pts[-min(3, len(pts))]))
        routes.append(dict(id=s[0], kind=kind, state="partly built" if state == 2 else "missing", region=region, place=s[6], area=s[7], ids=ids, points=[(round(x, 1), round(y, 1)) for x, y in pts], length=round(length), share=round(s[4]/max(1, s[3]), 2) if state == 2 else 0, double=bool(s[8]), drawn_tunnel=bool(s[9]), a=na, b=nb))
    # where a highway or railway goes straight on across another road the two pass over each other, and the node splits
    crossings = split(arms, near, routes, where, pinned, h)
    fix = {n: v for n, v in pinned.items() if n in near}
    links = [(a, b, LIMIT[r["kind"]]*max(1., dist(p, q))) for r in routes for a, b, p, q in zip(r["ids"], r["ids"][1:], r["points"], r["points"][1:])]
    wet = {n: CLEAR["water"] for n in near if h.get(n) is None}
    for r in routes:  # nothing but a drawn tunnel runs below a water surface, also where the ground couldn't be read
        for n, p in zip(r["ids"], r["points"]):
            if n in near and n not in wet and not r["drawn_tunnel"] and (top := surface(*p[:2])) is not None and top < 60:
                wet[n] = top+LOW
    z, todo = {n: fix.get(n, h.get(n)) for n in near}, [n for n in near if h.get(n) is not None or n in fix]
    while todo:  # points over water start from the nearest bank
        more = []
        for n in todo:
            for m, _ in near[n]:
                if z.get(m) is None:
                    z[m] = max(z[n], wet.get(m, -1e9))
                    more.append(m)
        todo = more
    z = {n: v if v is not None else CLEAR["water"] for n, v in z.items()}
    need = dict(wet)
    for turn in range(3):  # lift over what is crossed; a lift can change who is above
        relax(z, links, fix, need, 260 if not turn else 120)
        need = dict(wet)
        for c in crossings:
            c["over"], c["under"] = pick_over(c, z)
            if c["over"] in near and c["over"] not in fix:
                need[c["over"]] = max(need.get(c["over"], -1e9), z.get(c["under"], pinned.get(c["under"], 0))+CLEAR["over rail" if c["kinds"][c["under"]] == "rail" else "over road"])
        for n, v in need.items():
            if n not in fix:
                z[n] = max(z[n], v)
    relax(z, links, fix, need, 200)
    return dict(routes=routes, z=z, ground=h, pinned=fix, where=where, arms=dict(arms), crossings=crossings)


def length_of(pts):
    return sum(dist(a, b) for a, b in zip(pts, pts[1:]))


KIND_OF = {"highway": "highway", "road": "road", "street": "street", "track": "track", "rail": "rail"}
ALSO = {"ramp": ("highway", "road"), "road": ("street", "highway", "track"), "street": ("road", "highway"), "highway": ("road", "street"), "track": ("road",), "runway": ("road",)}


def r_kind(r):
    return KIND_OF.get(r["type"])


def pick_over(c, z):
    a, b = c["pair"]
    za, zb = z.get(a, c["old"].get(a)), z.get(b, c["old"].get(b))
    za, zb = za if za is not None else 0, zb if zb is not None else 0
    movable = [n for n in (a, b) if n in z]
    rail = [n for n in (a, b) if c["kinds"][n] == "rail"]
    if len(movable) == 1:
        return movable[0], b if movable[0] == a else a
    if len(rail) == 1 and abs(za-zb) < 6:  # a road climbs more easily than a railway
        return (b, a) if rail[0] == a else (a, b)
    return (a, b) if za >= zb else (b, a)


def split(arms, near, routes, where, pinned, h):
    """Take apart nodes where two lines pass without meeting."""
    by, out = {r["id"]: r for r in routes}, []
    for n, row in list(arms.items()):
        p = where.get(n)
        if not p or len(row) < 4:
            continue
        way = lambda r: atan2(r[3][1]-p[1], r[3][0]-p[0])
        groups = {"rail": [r for r in row if r[0] == "rail"], "highway": [r for r in row if r[0] == "highway"], "other": [r for r in row if r[0] in ("road", "street", "track")]}
        through = lambda g: any(abs((way(a)-way(b)) % (2*pi)-pi) < .5 for i, a in enumerate(g) for b in g[:i])
        first = next((k for k in ("rail", "highway") if len(groups[k]) == 2 and through(groups[k])), None)
        if not first:
            continue
        rest = [r for r in row if r not in groups[first]]
        if len(rest) < 2 or not through(rest):
            continue
        movers = [r for r in groups[first] if not r[1]]
        level = first == "rail" and all(r[0] in ("street", "road", "track") for r in rest)
        new = ("x", n[1])
        for r in movers:
            t = by[r[2]]
            old = t["ids"]
            side = 0 if old[0] == n else -1
            nxt = old[1] if side == 0 else old[-2]
            t["ids"][side] = new
            t["a" if side == 0 else "b"] = new
            for m, c in [e for e in near[n] if e[0] == nxt][:1]:
                near[n].remove((m, c)), near[m].remove((n, c))
                near[new].append((m, c)), near[m].append((new, c))
        if not movers:
            continue
        where[new], h[new] = p, h.get(n)
        if any(r[1] for r in groups[first]) and n in pinned:
            pinned[new] = pinned[n]
        out.append(dict(at=p, pair=(new, n), kinds={new: first, n: rest[0][0]}, level=level, old={n: pinned.get(n), new: pinned.get(new)}))
    return [c for c in out if not c.pop("level") or not near.setdefault(c["pair"][0], []) is None]


def works(r, z, h):
    """What each stretch of a route needs: [(kind, from, to, most height above or below the ground)]."""
    at, tags = [0], []
    for p, q in zip(r["points"], r["points"][1:]):
        at.append(at[-1]+dist(p, q))
    if r["drawn_tunnel"]:
        return [("tunnel", 0, round(at[-1]), 0)]
    for n in r["ids"]:
        v, g = z.get(n), h.get(n)
        d = None if v is None or g is None else v-g
        tags.append(("bridge", d if d is not None else v or 0) if g is None or d > 6 else ("fill", d) if d > 1.5 else ("tunnel", d) if d < -9 else ("cut", d) if d < -1.5 else ("on the ground", d))
    out = []
    for i, (t, d) in enumerate(tags):
        a, b = at[max(0, i-1)] if t == "bridge" else (at[i]+at[max(0, i-1)])/2, at[min(len(at)-1, i+1)] if t == "bridge" else (at[i]+at[min(len(at)-1, i+1)])/2
        if out and out[-1][0] == t:
            out[-1][2], out[-1][3] = b, max(out[-1][3], d or 0, key=abs)
        else:
            out.append([t, a, b, d or 0])
    short = [w for w in out]
    for w in short:
        if w[0] == "tunnel" and w[2]-w[1] < 45:
            w[0] = "cut"
        if w[0] == "bridge" and w[2]-w[1] < 20 and w[3] < 9 and any(o is not w and o[0] == "fill" for o in out):
            w[0] = "fill"
    return [(t, round(a), round(b), round(d, 1)) for t, a, b, d in out]


def main():
    d = plan()
    (OUT/"cache").mkdir(parents=True, exist_ok=True)
    for r in d["routes"]:
        r["works"] = works(r, d["z"], d["ground"])
        r["z"] = [round(d["z"][n], 2) if n in d["z"] else None for n in r["ids"]]
        r["ground"] = [d["ground"].get(n) for n in r["ids"]]
        v = [abs(b-a)/max(1, dist(p, q)) for a, b, p, q in zip(r["z"], r["z"][1:], r["points"], r["points"][1:]) if a is not None and b is not None]
        r["steepest"] = round(max(v)*100, 1) if v else None
        r["over_limit"] = bool(v) and max(v) > LIMIT[r["kind"]]*1.25+.005
    (OUT/"cache/routes.pickle").write_bytes(pickle.dumps(d, 4))
    print(len(d["routes"]), "routes;", len(d["crossings"]), "crossings over or under;", len(d["pinned"]), "joins with built roads")
    km = defaultdict(Counter)
    for r in d["routes"]:
        km[r["region"]][r["kind"]] += r["length"]*(1-r["share"])/1000
        for t, a, b, _ in r["works"]:
            km[r["region"]][t] += (b-a)/1000
        km[r["region"]]["too steep"] += r["over_limit"]
    for k, v in sorted(km.items(), key=lambda t: str(t[0])):
        print(k, {a: round(b, 1) for a, b in v.items()})


if __name__ == "__main__":
    main()
