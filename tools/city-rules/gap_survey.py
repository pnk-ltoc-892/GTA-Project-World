"""What is missing anywhere on the map, small things too, and where the viewer's plan disagrees with the game: gap_survey.py

Reads the installed game through the map viewer's data (refresh it first), changes nothing in the game. Parts run side by side, about a minute.
  lines    planned lines marked as standing that the game lacks, and lines marked to build that already stand
  holes    places without any surface where the pause map draws land
  blocks   blocks where the pause map draws buildings and none stands, and whether a plan covers them
  things   lamps, signals, plants and other objects by place, with the kilometres of road they stand along
  traffic  roads without driving points and towns without walkers
  life     parked cars, entrances and named zones by place
Writes data/region-plans/gaps.json. Then corrects the viewer's plan (proposal.json.gz): what a finished region did not get is still to
build, with the reason. Run it after plan_proposal.py and after every install.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import floor, hypot
from multiprocessing import Pool
from struct import unpack_from
import gzip
import json
import pickle
import re
import sys
import time

from base import ROOT
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
from pe_where import game as game_folder

VIEW, OUT = ROOT/"data/road-network/viewer", ROOT/"data/region-plans"
KINDS = ("highway", "ramp", "runway", "street", "road", "track", "rail")
TARGET = game_folder(ROOT)


def read(name):
    return json.loads(gzip.open(VIEW/f"{name}.json.gz").read())


@lru_cache(None)
def boxes():
    return json.loads((ROOT/"config/city_survey.json").read_text("utf-8"))["fill_areas"]


def place(x, y):
    from city import area_of
    return next((p for p, (a, b, c, d) in boxes().items() if a <= x <= c and b <= y <= d), None) or area_of(x, y) or "Elsewhere"


def cities():
    """The plans of the cities that stand in the game; trial runs of later regions lie beside them."""
    built = {*json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))["built_regions"], "los-santos", "vice-island"}
    return [f for f in (ROOT/"analysis/regions").glob("*-city/city.json") if f.parent.name[:-5] in built]


def walk(p, every=16.):
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        long = hypot(bx-ax, by-ay)
        for k in range(max(1, round(long/every))):
            t = (k+.5)/max(1, round(long/every))
            yield ax+t*(bx-ax), ay+t*(by-ay), (bx-ax)/(long or 1), (by-ay)/(long or 1), long/max(1, round(long/every))


def lines():
    from pe_map_build import Mask
    from rail import lines as trains
    mask, near, out = Mask(), defaultdict(list), []
    for p in trains().values():
        for x, y, dx, dy, _ in walk([q[:2] for q in p], 8.):
            near[floor(x/40), floor(y/40)].append((x, y, dx, dy))
    rail = lambda x, y, dx, dy: any(hypot(a-x, b-y) < 20 and abs(c*dx+d*dy) > .8 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b, c, d in near.get((floor(x/40)+i, floor(y/40)+j), ()))
    tunnel = {s[0] for s in read("segments") if s[9]}
    for kind, state, name, why, flat, *own in read("proposal")["lines"]:
        state = own[0] if own else state  # the plan's own word, before any correction
        if state == 2:
            continue
        p = list(zip(flat[::2], flat[1::2]))
        rows = [(x, y, long, rail(x, y, dx, dy) or 3 in mask.beside(x, y, dx, dy, 16) if kind == 6 else bool(mask.beside(x, y, dx, dy, 40 if "/" in name else 28) & {1, 2})) for x, y, dx, dy, long in walk(p)]
        total = sum(r[2] for r in rows) or 1
        there = sum(r[2] for r in rows if r[3])
        x, y = rows[len(rows)//2][:2]
        out.append(dict(id=name, kind=KINDS[kind], state=state, long=round(total), there=round(there/total, 2), at=[round(x), round(y)], ends=[list(p[0]), list(p[-1])], place=place(x, y), tunnel=name in tunnel))
    return out


def hole_row(j):
    import pe_map_game as game
    from mapcrop import tile
    n, found = game.PX, set()
    for i in range(-13, 41):
        t = game.tile_of(i, j)
        rgb = t[0] if t else bytes(3*n*n)
        if t and rgb.find(b"\0\0\0") < 0:
            continue
        try:
            rows = tile(i+48, 47-j)
        except (KeyError, IndexError):
            continue
        land = lambda v, u: (c := rows[min(255, max(0, v))][min(255, max(0, u))])[0] is not None and not (c[2] > c[0]+18 and c[2] > c[1]+8)
        for v in range(n):
            for u in range(n):
                at = 3*(v*n+u)
                if rgb[at] == rgb[at+1] == rgb[at+2] == 0 and all(land(2*v+a, 2*u+b) for a in (-3, 1, 4) for b in (-3, 1, 4)):
                    found.add((i*n+u, (j+1)*n-1-v))
    return found


def clusters(found):
    import pe_map_game as game
    unit, seen, out = game.SIZE/game.PX, set(), []
    for s in found:
        if s in seen:
            continue
        group = [s]
        seen.add(s)
        for a, b in group:
            for q in ((a+i, b+j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                if q in found and q not in seen:
                    seen.add(q)
                    group.append(q)
        if len(group) >= 3:
            xs, ys = [a*unit for a, _ in group], [b*unit for _, b in group]
            x, y = sorted(xs)[len(xs)//2], sorted(ys)[len(ys)//2]
            out.append(dict(size=round(len(group)*unit*unit), at=[round(x), round(y)], box=[round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))], place=place(x, y), spots=[(a*unit+2, b*unit+2) for a, b in group[::max(1, len(group)//40)]]))
    return sorted(out, key=lambda r: -r["size"])


def proved(hole):
    """The hole, unless the original game has a surface at most of its places."""
    from common import World
    a, b, c, d = hole["box"]
    spots = hole.pop("spots")
    world = World((a-5, b-5, c+5, d+5))
    from pe_mend_ground import locked
    shut = locked(world)
    open_ = [q for q in spots if not world.at(*q) and not any(a <= q[0] <= c and b <= q[1] <= d for a, b, c, d in shut)]
    return dict(hole, size=round(hole["size"]*len(open_)/len(spots)), at=[round(v) for v in (open_ or spots)[len(open_ or spots)//2]]) if len(open_) > .3*len(spots) else None


def blocks():
    from city import inside
    rows, spots = json.loads((ROOT/"data/city-survey/blocks.json").read_text("utf-8")), defaultdict(list)
    for r in read("things")["rows"]:
        if r[1] < 2:
            x, y = (r[4]+r[8])/2, (r[5]+r[9])/2
            spots[floor(x/200), floor(y/200)].append((x, y, r[1]))
    planned = {}
    for f in OUT.glob("*.json.gz"):
        plan = json.loads(gzip.open(f).read())
        planned.update({p["id"]: plan["id"] for p in plan["plots"]})
        planned.update({p["id"]: plan["id"]+", open on purpose" for p in plan["open_blocks"]})
    yards = []
    for f in cities():  # blocks of ours, houses or a park on them
        city = json.loads(f.read_text("utf-8"))
        full = {l["plot"] for l in city["lots"]} | {int(k) for k in city.get("grounds", {})}
        yards += [([q[:2] for q in ring], k in full, f.parent.name) for k, ring in enumerate(city["plots"])]
    frames = [(min(q[0] for q in r), min(q[1] for q in r), max(q[0] for q in r), max(q[1] for q in r)) for r, *_ in yards]
    out = []
    for b in rows:
        if b["state"] not in ("empty", "blank", "partly built"):
            continue
        s = b["shape"]
        x0, y0, x1, y1 = (f(q[k] for q in s) for f, k in ((min, 0), (min, 1), (max, 0), (max, 1)))
        have = [q for i in range(floor(x0/200), floor(x1/200)+1) for j in range(floor(y0/200), floor(y1/200)+1) for q in spots.get((i, j), ()) if inside(q[0], q[1], s)]
        x, y = b["at"]
        mine = next(((full, name) for (r, full, name), (a, c, d, e) in zip(yards, frames) if a <= x <= d and c <= y <= e and inside(x, y, r)), None)
        out.append(dict(id=b["id"], was=b["state"], at=[round(x), round(y)], area=round(b["area"]), buildings=len(have), place=place(x, y), plan=planned.get(b["id"], ""), ours=mine))
    return out


def things():
    head, out = read("things"), defaultdict(Counter)
    groups = [("lamp", re.compile(r"lamp|streetl|light_?post|mlamp|doublestreet", re.I)), ("signal", re.compile(r"traffic|signal", re.I)), ("wire pole", re.compile(r"telgrphpole|telegraph|pole", re.I)), ("bin or skip", re.compile(r"bin|dump|skip", re.I)), ("bench or table", re.compile(r"bench|table", re.I)), ("bus stop", re.compile(r"bus_?st|shelter", re.I))]
    for f in (VIEW/"things").glob("*.json.gz"):
        for cat, state, area, n, x, y in json.loads(gzip.open(f).read()):
            if state == 2:
                continue
            name, where = head["names"][n], place(x, y)
            out[where]["plant" if cat == 6 else next((g for g, r in groups if r.search(name)), "other")] += 1
            out[where]["by us"] += state == 1
    for r in head["rows"]:
        if r[1] < 2:
            out[place((r[4]+r[8])/2, (r[5]+r[9])/2)]["building"] += 1
    return {k: dict(v) for k, v in out.items()}


def traffic():
    from pe_paths import decode, place as spot, places
    found = next(iter(p for p in TARGET.rglob("paths.img")), None)
    data, drive, foot, near, kms = found.read_bytes(), 0, Counter(), defaultdict(list), Counter()
    for t, (_, s, n) in places(data).items():
        tile = decode(data[s:s+n])
        for k, raw in enumerate(tile.nodes):
            x, y = spot(raw)[:2]
            if k < tile.vehicles:
                near[floor(x/60), floor(y/60)].append((x, y))
                drive += 1
            else:
                foot[place(x, y)] += 1
    out = []
    for kind, state, name, why, flat, *_ in read("proposal")["lines"]:
        if state == 2 or kind in (2, 6):
            continue
        rows = [(x, y, long, any(hypot(a-x, b-y) < 60 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in near.get((floor(x/60)+i, floor(y/60)+j), ()))) for x, y, _, _, long in walk(list(zip(flat[::2], flat[1::2])), 30.)]
        total = sum(r[2] for r in rows) or 1
        x, y = rows[len(rows)//2][:2]
        kms[place(x, y)+"|"+KINDS[kind]] += total if state == 0 else 0
        if state == 0 and total > 60:
            out.append(dict(id=name, kind=KINDS[kind], long=round(total), driven=round(sum(r[2] for r in rows if r[3])/total, 2), at=[round(x), round(y)], place=place(x, y)))
    return dict(file=found.relative_to(ROOT).as_posix(), driving=drive, walkers=dict(foot), km={k: round(v/1000, 2) for k, v in kms.items()}, lines=out)


def life():
    from pe_region_surfaces import index
    import people
    cars, doors, zones, seen = Counter(), Counter(), Counter(), set()
    for path, member, at, size in index(ROOT).execute("select path,member,byte_offset,stored_bytes from asset where lower(coalesce(member,path)) like '%.ipl'"):
        with (ROOT/path).open("rb") as f:
            f.seek(at or 0)
            raw = f.read(size) if size else f.read()
        if raw[:4] == b"bnry":
            n, start = unpack_from("<I", raw, 20)[0], unpack_from("<I", raw, 60)[0]
            for k in range(n):
                if start+48*k+12 <= len(raw):
                    x, y = unpack_from("<2f", raw, start+48*k)
                    cars[place(x, y)] += 1
            continue
        section = ""
        for line in raw.decode("latin1").splitlines():
            line = line.strip().lower()
            if line in ("inst", "cull", "path", "grge", "enex", "pick", "cars", "jump", "tcyc", "auzo", "mult", "zone", "occl"):
                section = line
            elif line == "end":
                section = ""
            elif section in ("enex", "cars", "pick") and line and line[0] != "#":
                v = [q.strip() for q in line.split(",")]
                try:
                    x, y, z = float(v[0]), float(v[1]), float(v[2])
                except (ValueError, IndexError):
                    continue
                if z < 700:
                    (cars if section == "cars" else doors)[place(x, y)] += 1
    for f in cities():
        for l in json.loads(f.read_text("utf-8"))["lots"]:
            zones[f.parent.name+"|"+str(people.zone_at(*l["front"]))+"|"+str(people.level_at(*l["front"]))] += 1
    return dict(cars=dict(cars), doors=dict(doors), zones=dict(zones))


def either_way(job):
    """Share of a line with an original road or dirt road below it, whichever way its faces point (the picture shows only those that point up)."""
    from common import World
    name, flat = job
    p = list(zip(flat[::2], flat[1::2]))
    spots = [q[:2] for q in walk(p, 25.)]
    world = World((min(q[0] for q in spots)-20, min(q[1] for q in spots)-20, max(q[0] for q in spots)+20, max(q[1] for q in spots)+20))
    return name, sum(any(world.names[h[2]][1] == "road" for i in (0, -6, 6) for j in (0, -6, 6) for h in world.at(x+i, y+j)) for x, y in spots)/len(spots)


def correct(data, pool):
    """Marks planned lines of finished places that the game lacks as still to build, with the reason. Returns their kilometres by region and kind."""
    file = VIEW/"proposal.json.gz"
    prop, built, routes = read("proposal"), json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))["built_regions"], {}
    for r in built:
        routes.update({q["id"]: (r, q) for q in json.loads(gzip.open(OUT/f"{r}.json.gz").read())["routes"]})
    seg = {s[0]: s for s in read("segments")}
    found = {q["id"]: q for q in data["lines"]}
    own = lambda q: q["place"] in ("Vice City", "Vice City north-west gap", "Los Santos extension") and q["id"] in seg and seg[q["id"]][2] in (1, 2)
    asked = [r for r in prop["lines"] if (q := found.get(r[2])) and (r[5] if len(r) > 5 else r[1]) == 0 and q["there"] < .4 and q["long"] > 40 and not q["tunnel"] and (r[2] in routes or own(q))]
    share = dict(pool.map(either_way, [(r[2], r[4]) for r in asked if r[0] != 2], chunksize=8))
    km = defaultdict(lambda: defaultdict(float))
    for r in prop["lines"]:
        if len(r) > 5 and r[1] != r[5]:  # corrected before: back to the plan's own word
            r[1], r[3] = r[5], ""
    for r in asked:
        if share.get(r[2], 0) >= .6:
            continue
        region, route = routes.get(r[2], ("vice-city-and-extension", None))
        why = "airport or runway: no tool yet" if r[0] == 2 else "off-road track that needs a bridge: left out so far" if route and route["kind"] == "track" and any(p["kind"] == "bridge" for p in route["parts"]) \
            else "half built: its missing part was never handed to the builder" if route and route["state"] == "partly built" else "not built yet" if not route else "left out while building"
        r[1], r[3], r[5:] = 1, "Not in the game although the region is finished: "+why, [0]
        found[r[2]]["state"], found[r[2]]["why"], found[r[2]]["region"] = 1, why, region
        km[region][KINDS[r[0]]+" | "+why] += found[r[2]]["long"]/1000
    layout = ROOT/"config/layout_choices.json"
    chosen = {i: v for rows in json.loads(layout.read_text("utf-8"))["regions"].values() for i, v in rows.items()} if layout.exists() else {}
    for r in prop["lines"]:
        if r[2] in chosen and r[2] not in routes and r[1] in (1, 3):
            what, _, reason, _ = chosen[r[2]]
            if what in ("leave out", "stands", "beside"):
                r[5:] = [r[1]]
                r[1] = 0 if what == "stands" else 2
            r[3] = {"leave out": "Left out: ", "look": "Look in the game first: ", "stands": "Stands already: ", "beside": "Not needed: ", "finish": "Half built, only the missing part is made: ", "change": "Settle first: "}[what]+reason
    import pickle
    from pe_map_build import Mask
    where = {r["id"]: r["region"] for r in pickle.loads((OUT/"cache/routes.pickle").read_bytes())["routes"]}
    later = dict(paved=0., tracks=0.)
    mask, total = Mask(), {k: [0., 0.] for k in prop["kinds"]}  # missing km to build, and with those the plan leaves out in regions still to build

    def missing(r):
        rows = list(walk(list(zip(r[4][::2], r[4][1::2]))))
        there = found[r[2]]["there"] if r[2] in found else sum(q[4] for q in rows if mask.beside(*q[:4], 28) & {1, 2})/max(1, sum(q[4] for q in rows))
        return sum(q[4] for q in rows)*(1-there)/1000
    for r in prop["lines"]:
        ours = len(r) > 5 and r[1] == 1 and r[5] == 0  # open in a finished region: for the last pass
        if r[1] == 1 or r[1] == 2 and where.get(r[2]) and where[r[2]] not in built:
            km_ = missing(r)
            if ours:
                later["tracks" if prop["kinds"][r[0]] == "track" else "paved"] += km_
                continue
            total[prop["kinds"][r[0]]][0] += km_*(r[1] == 1)
            total[prop["kinds"][r[0]]][1] += km_
    prop["total"] = {k: [round(a, 1), round(b, 1)] for k, (a, b) in total.items()}
    prop["later"] = {k: round(v) for k, v in later.items()}
    prop["shares"] = [round((total["street"][0]+total["road"][0])/max(1, total["street"][1]+total["road"][1]), 3), round(total["track"][0]/max(1, total["track"][1]), 3)]
    with gzip.open(file, "wt", encoding="utf-8") as f:
        json.dump(prop, f, ensure_ascii=False, separators=(",", ":"))
    return {a: {b: round(v, 1) for b, v in c.items()} for a, c in km.items()}


PARTS = dict(lines=lines, blocks=blocks, things=things, traffic=traffic, life=life)


def part(name):
    start = time.time()
    try:
        return name, PARTS[name]() if name in PARTS else hole_row(int(name)), time.time()-start, ""
    except Exception as e:
        import traceback
        return name, None, time.time()-start, traceback.format_exc()[-700:]


def main():
    want = sys.argv[1:] or [*PARTS, "holes"]
    file = OUT/"gaps.json"
    data = json.loads(file.read_text("utf-8")) if file.exists() else {}
    jobs, found = [n for n in want if n != "holes"]+([str(j) for j in range(-27, 33)] if "holes" in want else []), set()
    with Pool(8) as pool:
        for name, got, took, wrong in pool.imap_unordered(part, jobs):
            if wrong:
                print("FAILED", name, wrong)
            elif name in PARTS:
                data[name] = got
                print(name, f"{took:.0f} s")
            else:
                found |= got
    if "holes" in want:
        with Pool(8) as pool:
            data["holes"] = sorted((h for h in pool.imap_unordered(proved, clusters(found), chunksize=4) if h), key=lambda h: -h["size"])
        print("holes", len(data["holes"]))
    if "lines" in want:
        with Pool(8) as pool:
            data["left"] = correct(data, pool)
        for region, rows in data["left"].items():
            print("still to build in", region, rows)
    file.write_text(json.dumps(data, separators=(",", ":")), "utf-8")


if __name__ == "__main__":
    main()
