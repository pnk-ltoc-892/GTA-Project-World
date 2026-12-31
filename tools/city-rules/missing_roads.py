"""Which roads of the plan that don't stand yet are worth building: missing_roads.py measure paved|track, then missing_roads.py choose;
after connect_ends.py 13-missing-roads: missing_roads.py settle

measure: every pink line of a kept region on the ground as it stands: does it stand already, what is at its ends, how steep is the
ground, do buildings, water or holes lie below it. choose: the lines are chained; what leads to nothing is cut off again and again, since
no paved road may end in nowhere. What stays is written to config/connections.json as "planned" and built by connect_ends.py; what goes
is written to config/dropped_lines.json with its reason, and leaves the pink of the map (pe_latest_map.py).
"""
from collections import defaultdict
from math import hypot
from multiprocessing import Pool
from pathlib import Path
import gzip
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
FOLDER, PLAN, DROPPED = ROOT/"data/region-plans", ROOT/"config/connections.json", ROOT/"config/dropped_lines.json"
STEP, NODE, REACH = 16., 14., 20  # between measured places; ends this close are one place; how far an end looks for a road
SHORT, WET, BESIDE = 24, .4, 16.  # shorter lines are leftovers; share over water or a hole; a road this close runs there already
CLIMB = dict(paved=.24, track=.3)
WORK = {}


def ready():
    from connect_ends import Standing
    WORK["standing"] = Standing()


def measured(job):
    """One line on the ground: share that stands, buildings, water, ends, steepness."""
    i, kind, pts = job
    s, places = WORK["standing"], [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(hypot(b[0]-a[0], b[1]-a[1])/STEP))
        places += [(a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n) for k in range(1, n+1)]
    want = ("road", "track") if kind == "track" else ("road",)
    on, hard, ground = 0, 0, []
    for x, y in places:
        rows = s.at(round(x, 1), round(y, 1))
        ground.append(round(max((r[0] for r in rows if r[2] in ("natural", "road", "track", "walk")), default=-20), 1))
        on += any(r[2] in want for r in rows)
        hard += bool(rows) and max(rows)[2] in ("hard", "other") and max(rows)[0] > ground[-1]+2.5
    def end(p):
        for d in (0, 6, 12, REACH):
            for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)):
                if any(r[2] in want for r in s.at(round(p[0]+u*d, 1), round(p[1]+v*d, 1))):
                    return d
        return 99
    steep = max((abs(b-a)/2/STEP for a, b in zip(ground, ground[2:])), default=0)
    long = sum(hypot(a[0]-b[0], a[1]-b[1]) for a, b in zip(pts, pts[1:]))
    return dict(i=i, kind=kind, pts=pts, long=round(long), on=round(on/len(places), 2), hard=hard, wet=sum(g < .3 for g in ground), n=len(places), a=end(pts[0]), b=end(pts[-1]), steep=round(steep, 2), lo=min(ground), hi=max(ground))


def measure(sort):
    from pe_map_regions import choice, region_at
    kept, data, jobs = choice(), json.loads(gzip.open(FOLDER.parent/"road-network/viewer/latest.json.gz").read()), []
    for i, line in enumerate(data["lines"]):
        kind, pts = data["kinds"][line[0]], list(zip(line[1][::2], line[1][1::2]))
        if kind in ("rail", "runway") or len(pts) < 2 or (kind == "track") != (sort == "track"):
            continue
        around = [region_at(*p) for p in (pts[0], pts[len(pts)//2], pts[-1])]
        if all(r is not None and kept.get(str(r)) != "remove" for r in around):
            jobs.append((i, kind, pts))
    jobs.sort(key=lambda j: (j[2][0][0]//500, j[2][0][1]//500))
    with Pool(4, ready) as pool:
        rows = pool.map(measured, jobs, 4)
    for r in rows:
        r["region"] = region_at(*r["pts"][len(r["pts"])//2])
    (FOLDER/f"pink-{sort}.json").write_text(json.dumps(rows), "utf-8")
    print(len(rows), sort, "lines measured")


def nodes_of(rows):
    """(end places of each line, places that lie on a standing road): ends close together are one place."""
    spots, ends, held = [], {}, set()
    for r in rows:
        got = []
        for p, far in ((r["pts"][0], r["a"]), (r["pts"][-1], r["b"])):
            k = next((k for k, q in enumerate(spots) if hypot(p[0]-q[0], p[1]-q[1]) < NODE), None)
            if k is None:
                spots.append(p)
                k = len(spots)-1
            got.append(k)
            if far <= REACH:
                held.add(k)
        ends[r["i"]] = tuple(got)
    return ends, held


def why_not(r, sort, near):
    """The reason to leave a line out, or None. near(x, y): distance to the nearest road that was added lately."""
    if r["on"] > .8:
        return "stands already"
    if r["long"] < SHORT:
        return "a leftover of a few metres"
    if sum(near(*p) < BESIDE for p in through(r["pts"])) > .55*len(through(r["pts"])):
        return "a road runs there already"
    if r["hard"]:
        return "buildings stand there"
    if r["steep"] > CLIMB[sort]:
        return "too steep"
    if r["wet"] > WET*r["n"]:
        return "over water or a hole"


def by_eye(r, leave):
    """The reason somebody gave after looking at a line, or None. leave: [{"a", "b", "why"}], known by its ends."""
    near = lambda p, q: hypot(p[0]-q[0], p[1]-q[1]) < 12
    p, q = r["pts"][0], r["pts"][-1]
    return next((d["why"] for d in leave if near(p, d["a"]) and near(q, d["b"]) or near(p, d["b"]) and near(q, d["a"])), None)


def through(pts, each=10.):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(hypot(b[0]-a[0], b[1]-a[1])/each))
        out += [(a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n) for k in range(1, n+1)]
    return out


def chosen(rows, sort, near=lambda x, y: 99., leave=()):
    """(lines that stay, {number: reason}). What ends at nothing goes, and then what ended at that."""
    ends, held = nodes_of(rows)
    out = {r["i"]: w for r in rows if (w := by_eye(r, leave) or why_not(r, sort, near))}
    stay = {r["i"]: r for r in rows if r["i"] not in out}
    for i in [i for i in stay if ends[i][0] == ends[i][1]]:
        out[i] = "a ring of its own"
        del stay[i]
    while True:
        count = defaultdict(int)
        for i in stay:
            for k in ends[i]:
                count[k] += 1
        loose = [i for i in stay if any(count[k] == 1 and k not in held for k in ends[i])]
        if not loose:
            return [stay[i] for i in stay], ends, held, out
        for i in loose:
            out[i] = "leads to nothing"
            del stay[i]


def chains(rows, ends, held):
    """The lines joined into roads as long as they run on: [{"pts", "from", "to"}]. from, to: True on a standing road, else the number of
    the road it meets. At a place where more than two meet, the straightest two run on."""
    lines = {r["i"]: list(map(tuple, r["pts"])) for r in rows}
    tips = {i: list(ends[i]) for i in lines}
    at = defaultdict(set)
    for i, (a, b) in tips.items():
        at[a].add(i)
        at[b].add(i)
    def away(i, k):
        """The way a line leaves a place."""
        pts = lines[i] if tips[i][0] == k else lines[i][::-1]
        d = hypot(pts[1][0]-pts[0][0], pts[1][1]-pts[0][1]) or 1
        return (pts[1][0]-pts[0][0])/d, (pts[1][1]-pts[0][1])/d
    for k in sorted(at):
        here = sorted(at[k])
        if k in held or len(here) < 2:
            continue
        i, j = min(((i, j) for n, i in enumerate(here) for j in here[n+1:]), key=lambda t: sum(u*v for u, v in zip(away(t[0], k), away(t[1], k))))
        if tips[i][0] == k:
            lines[i].reverse()
            tips[i].reverse()
        if tips[j][-1] == k:
            lines[j].reverse()
            tips[j].reverse()
        if tips[i][0] == tips[j][-1]:
            continue  # it would close into a ring
        lines[i] += lines[j][1:]
        tips[i][1] = tips[j][1]
        at[tips[j][1]].discard(j)
        at[tips[j][1]].add(i)
        at[k] -= {i, j}
        at[k].add(-1-i)  # it runs through here
        del lines[j], tips[j]
    out = []
    for i, pts in lines.items():
        def met(k):
            through_ = next((-1-m for m in at[k] if m < 0), None)
            while through_ is not None and through_ not in lines:
                through_ = None
            return True if k in held else through_
        a, b = met(tips[i][0]), met(tips[i][1])
        if a is not True:
            pts, a, b = pts[::-1], b, a
        out.append({"i": i, "pts": pts, "from": a, "to": b})
    return out


def choose():
    plan = json.loads(PLAN.read_text("utf-8"))
    file = ROOT/"analysis/regions/12-connections-highways/highway.pickle"
    import pickle
    new = [q[:2] for v in pickle.loads(file.read_bytes())["lines"].values() for q in v["points"]] if file.exists() else []
    cells = defaultdict(list)
    for x, y in new:
        cells[int(x//50), int(y//50)].append((x, y))
    near = lambda x, y: min((hypot(x-u, y-v) for i in (-1, 0, 1) for j in (-1, 0, 1) for u, v in cells.get((int(x//50)+i, int(y//50)+j), ())), default=99.)
    planned, dropped = [], [d for d in json.loads(DROPPED.read_text("utf-8"))["lines"] if d.get("late")] if DROPPED.exists() else []
    for sort in ("paved", "track"):
        if not (FOLDER/f"pink-{sort}.json").exists():
            continue
        rows = json.loads((FOLDER/f"pink-{sort}.json").read_text("utf-8"))
        stay, ends, held, out = chosen(rows, sort, near, plan.get("leave", []))
        roads = chains(stay, ends, held)
        bad = [r for r in roads if r["from"] is not True or r["to"] is None]
        good = [r for r in roads if r not in bad]
        planned += [{"name": f"{sort}-{r['i']}", "kind": sort, "points": [[round(v, 1) for v in p] for p in r["pts"]], **({} if r["to"] is True else {"to": f"{sort}-{r['to']}"})} for r in good]
        kind = {r["i"]: r for r in rows}
        dropped += [dict(kind=kind[i]["kind"], a=[round(v) for v in kind[i]["pts"][0]], b=[round(v) for v in kind[i]["pts"][-1]], long=kind[i]["long"], why=w) for i, w in out.items()]
        tally = defaultdict(lambda: [0, 0])
        for i, w in out.items():
            tally[w][0] += 1
            tally[w][1] += kind[i]["long"]
        print(sort, len(good), "roads to build,", sum(r["long"] for r in stay), "long;", len(bad), "between two new roads left out;", dict(tally))
    plan["planned"] = planned
    save(plan, dropped)


def save(plan, dropped):
    PLAN.write_text(json.dumps(plan, indent=1)+"\n", "utf-8", newline="\n")
    DROPPED.write_text('{"about": "Lines of the plan that are not built, with the reason (tools/city-rules/missing_roads.py). The map no longer shows them as missing.",\n"lines": [\n'+",\n".join(json.dumps(d) for d in dropped)+"\n]}\n", "utf-8", newline="\n")


def remains():
    """After a map run: what the map still shows as missing, although nothing worth building is left of it, goes with its reason."""
    import pe_latest_map as latest
    kinds = latest.KINDS
    left = [(kinds[k], [tuple(q) for q in p]) for k, _, p, _ in json.loads((latest.FOLDER/"trim.json").read_text("utf-8"))["stay"] if kinds[k] not in ("runway", "rail")]
    new = [q[:2] for r in ("12-connections", "13-missing-roads") for v in pickle_of(r).values() for q in v["points"]]
    with Pool(4, ready) as pool:
        rows = pool.map(measured, [(i, k, p) for i, (k, p) in enumerate(left)], 2)
    book = json.loads(DROPPED.read_text("utf-8"))["lines"]
    for r in rows:
        sort = "track" if r["kind"] == "track" else "paved"
        why = why_not(r, sort, lambda x, y: min((hypot(x-u, y-v) for u, v in new), default=99.))
        if not why and r["a"] <= REACH and r["b"] <= REACH:
            print("LOOK", r["kind"], r["pts"][0], r["pts"][-1], r["long"])
            continue
        book.append(dict(kind=r["kind"], a=[round(v) for v in r["pts"][0]], b=[round(v) for v in r["pts"][-1]], long=r["long"], why=why or "leads to nothing", late=True))
    save(json.loads(PLAN.read_text("utf-8")), book)
    print(len(rows), "remains looked at")


def pickle_of(region):
    import pickle
    return pickle.loads((ROOT/f"analysis/regions/{region}-highways/highway.pickle").read_bytes())["lines"]


def settle(region="13-missing-roads"):
    """After the build: a planned road that could not be built becomes a dropped line, with the builder's reason."""
    plan, book = json.loads(PLAN.read_text("utf-8")), json.loads(DROPPED.read_text("utf-8"))
    failed = json.loads((ROOT/f"analysis/regions/{region}/failed.json").read_text("utf-8"))
    ends = {}
    for sort in ("paved", "track"):
        for r in json.loads((FOLDER/f"pink-{sort}.json").read_text("utf-8")):
            ends[f"{sort}-{r['i']}"] = r
    for row in [r for r in plan["planned"] if r["name"] in failed]:
        r = ends[row["name"]]
        book["lines"].append(dict(kind=r["kind"], a=[round(v) for v in r["pts"][0]], b=[round(v) for v in r["pts"][-1]], long=r["long"], why=failed[row["name"]]))
    plan["planned"] = [r for r in plan["planned"] if r["name"] not in failed]
    save(plan, book["lines"])
    print(len(failed), "could not be built;", len(plan["planned"]), "stay")


if __name__ == "__main__":
    dict(measure=measure, choose=choose, settle=settle, remains=remains)[sys.argv[1]](*sys.argv[2:])
