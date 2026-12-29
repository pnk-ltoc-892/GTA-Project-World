"""Choose which missing roads to build and which to drop: plan_choice.py  (after plan_routes.py)

Owner's rule of 2026-12-28: build every highway, joined across the whole map; keep the best 70 to 80% of the other missing
roads and leave out the rest; never cut off a city or town. Rails and runways are not part of the choice.

How it chooses. The missing lines between two junctions are one chain. Chains are taken in order of worth: how many of the
shortest ways between places use them, against what they cost to build. A chain is dropped when the network that is already
kept offers a way round that is not much longer. How much longer is allowed is set so that each type keeps its share.
Dead ends stay only when they lead somewhere. Every place keeps at least two ways out if it has two now.

Settings and the owner's own wishes are under "roads" in config/region_plans.json.
Writes data/region-plans/choice.json: {line: [kept, why]}, the shares, the highway joins and the check of every place.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from heapq import heappop, heappush
from math import dist
from multiprocessing import Pool
from random import Random
import json
import pickle

from base import Grid, ROOT, survey, workers
import plan_routes as R

OUT = R.OUT
SPEED = {"highway": 2.2, "ramp": 1.6, "road": 1.3, "street": 1., "track": .55}  # how much a way is worth taking
DEAR = {"bridge": 7., "tunnel": 9., "cut": 1.6, "fill": 1.6, "on the ground": 1.}  # cost of a unit of road, level ground is 1
OTHER = ("road", "street", "track")
JOIN = 9.  # line ends this close are one junction


def rules():
    return {"keep": {"road": .77, "street": .88, "track": .64}, "always": [], "never": [], **R.settings().get("roads", {})}


class Graph:
    """Junctions and the ways between them: near[n] = [(other junction, cost, name of the way)]."""
    def __init__(self):
        self.near = defaultdict(list)

    def add(self, a, b, cost, name):
        self.near[a].append((b, cost, name))
        self.near[b].append((a, cost, name))

    def drop(self, a, b, name):
        self.near[a] = [e for e in self.near[a] if e[2] != name]
        self.near[b] = [e for e in self.near[b] if e[2] != name]

    def way(self, a, b, most):
        """Shortest cost from a to b, or None if it is above `most`."""
        best, todo = {a: 0.}, [(0., a)]
        while todo:
            d, n = heappop(todo)
            if n == b:
                return d
            if d > best[n]:
                continue
            for m, c, _ in self.near.get(n, ()):
                if d+c <= most and d+c < best.get(m, 1e18):
                    best[m] = d+c
                    heappush(todo, (d+c, m))
        return None

    def tree(self, a):
        """{junction: (cost, junction before it, way to it)} from one start."""
        best, todo, done = {a: (0., None, None)}, [(0., a)], []
        while todo:
            d, n = heappop(todo)
            if d > best[n][0]:
                continue
            done.append(n)
            for m, c, name in self.near.get(n, ()):
                if m not in best or d+c < best[m][0]:
                    best[m] = d+c, n, name
                    heappush(todo, (d+c, m))
        return best, done

    def parts(self):
        """{junction: number of the connected part}, and the parts' sizes in units."""
        of, size = {}, Counter()
        for s in list(self.near):
            if s in of:
                continue
            k = len(size)
            of[s], todo = k, [s]
            size[k] += 0
            while todo:
                n = todo.pop()
                for m, c, _ in self.near[n]:
                    size[k] += c/2
                    if m not in of:
                        of[m] = k
                        todo.append(m)
        return of, size


@lru_cache(None)
def joints():
    """A function from a point to its junction. Ends within JOIN are one."""
    data = pickle.loads((OUT/"cache/routes.pickle").read_bytes())
    ends = Grid(20)
    root, spots = {}, []

    def find(k):
        while root[k] != k:
            root[k] = root[root[k]]
            k = root[k]
        return k

    def add(p):
        k = len(spots)
        spots.append(p)
        root[k] = k
        for _, o in list(ends.near(*p, JOIN)):
            root[find(k)] = find(o)
        ends.add(*p, k)
    for r in data["routes"]:
        add(r["points"][0]), add(r["points"][-1])
    for _, _, line, _ in standing():
        add(line[0]), add(line[-1])
    def of(p):
        return find(min(ends.near(*p, JOIN), key=lambda t: t[0])[1])
    return of, spots


@lru_cache(None)
def standing():
    """Lines that stand in the game: (kind, id, points, length). In the areas we built, the drawn lines count as built: we moved them where that was better."""
    types, lines, out, ours = R.read("meta")["types"], R.shapes(), [], R.settings()["built_route_areas"]
    for k, s in enumerate(R.read("segments")):
        kind = R.KIND[types[s[1]]]
        if (s[2] in (0, 3) or s[7] in ours) and kind not in ("rail", "runway"):
            line = lines.get(k) or s[11]
            out.append((kind, s[0], line, s[3]))
    return out


def chains(routes, of, built_at):
    """Missing lines strung together between junctions: [dict(kind, ids, a, b, length, cost, points...)]."""
    at = defaultdict(list)
    for r in routes:
        r["u"], r["v"] = of(r["points"][0]), of(r["points"][-1])
        at[r["u"]].append(r)
        at[r["v"]].append(r)
    through = lambda n: len(at[n]) == 2 and n not in built_at and at[n][0]["kind"] == at[n][1]["kind"] and at[n][0] is not at[n][1]
    seen, out = set(), []
    for r in routes:
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        row, ends = [r], []
        for start in ("u", "v"):
            here, n = r, r[start]
            while through(n):
                nxt = next(o for o in at[n] if o is not here)
                if nxt["id"] in seen:
                    break
                seen.add(nxt["id"])
                row.insert(0, nxt) if start == "u" else row.append(nxt)
                n = nxt["v"] if nxt["u"] == n else nxt["u"]
                here = nxt
            ends.append(n)
        length = sum(o["length"] for o in row)
        cost = 0.
        for o in row:
            spent = 0
            for what, a, b, _ in o["works"]:
                cost += DEAR[what]*(b-a)
                spent += b-a
            cost += max(0, o["length"]-spent)+(150 if o["over_limit"] else 0)
            cost += .8*o["length"]*(not o["area"])  # on original land the ground has to be opened and closed again
        out.append(dict(kind=r["kind"], ids=[o["id"] for o in row], a=ends[0], b=ends[1], length=length, cost=cost*(1-sum(o["share"]*o["length"] for o in row)/max(1, length)), region=r["region"], area=r["area"],
                        points=[p for o in row for p in o["points"][::4]], z=[z for o in row for z in o["z"] if z is not None], partly=any(o["share"] > .3 for o in row)))
    return out


def use_of(job):
    """How often each chain lies on a shortest way from some starts to all others."""
    near, starts = job
    g, count = Graph(), Counter()
    g.near = near
    for a in starts:
        best, order = g.tree(a)
        below = Counter()
        for n in reversed(order):
            below[n] += 1
            _, before, name = best[n]
            if before is not None:
                below[before] += below[n]
                if name is not None:
                    count[name] += below[n]
    return count


def survey_boxes():
    """Every town and city that must stay joined: {name: its box}."""
    names = json.loads((ROOT/"config/map_names.json").read_text("utf-8"))["names"]
    return {n["name"]: n.get("box") or [n["at"][0]-900, n["at"][1]-900, n["at"][0]+900, n["at"][1]+900] for n in names}


def ways_out(graph, spots, box, most=3):
    """How many separate ways lead from the junctions in a box to the rest of the largest network (up to `most`)."""
    x0, y0, x1, y1 = box
    inner = {n for n in graph.near if x0 <= spots[n][0] <= x1 and y0 <= spots[n][1] <= y1}
    if not inner:
        return 0
    of, size = graph.parts()
    main = max(size, key=size.get)
    far = {n for n in graph.near if of[n] == main and not (x0-900 <= spots[n][0] <= x1+900 and y0-900 <= spots[n][1] <= y1+900)}
    used, found = set(), 0
    while found < most:
        back, todo = {n: None for n in inner}, list(inner)
        hit = None
        for n in todo:  # breadth first
            if n in far:
                hit = n
                break
            for m, _, name in graph.near[n]:
                if m not in back and (name, n, m) not in used:
                    back[m] = (n, name)
                    todo.append(m)
        if hit is None:
            break
        found += 1
        n = hit
        while back[n]:
            before, name = back[n]
            if (name, n, before) in used:
                used.discard((name, n, before))
            else:
                used.add((name, before, n))
            n = before
    return found


def worth_going(c):
    """Whether a dead end leads somewhere: up a hill, to a building or a site, or far enough to be a trip."""
    if c["kind"] == "track":
        return c["length"] > 260 or len(c["z"]) > 2 and max(c["z"])-min(c["z"]) > 30
    return c["length"] > 260 if c["kind"] == "road" else c["length"] > 90


def choose(verbose=True):
    data, set_ = pickle.loads((OUT/"cache/routes.pickle").read_bytes()), rules()
    of, spots = joints()
    wanted = [r for r in data["routes"] if r["kind"] not in ("rail", "runway") and r["region"]]
    routes, loops = ([r for r in wanted if (r["points"][0] == r["points"][-1]) == same] for same in (False, True))
    built, count = Graph(), Counter()
    for kind, name, line, length in standing():
        a, b = of(line[0]), of(line[-1])
        if a != b:
            built.add(a, b, length/SPEED[kind], None)
        count[a] += 1
        count[b] += 1
    rows = chains(routes, of, set(built.near))
    for n, c in enumerate(rows):
        c["name"] = n
    every = Graph()
    every.near = defaultdict(list, {n: list(v) for n, v in built.near.items()})
    for c in rows:
        if c["a"] != c["b"]:
            every.add(c["a"], c["b"], c["length"]/SPEED[c["kind"]], c["name"])
    starts = Random(7).sample(sorted(every.near), min(360, len(every.near)))
    n = workers(.8, 2)
    with Pool(n) as pool:
        use = sum(pool.map(use_of, [(dict(every.near), starts[k::n]) for k in range(n)]), Counter())
    dead = {n for n, k in count.items() if k == 1}  # a built road that stops here needs its other half
    for c in rows:
        c["use"] = use[c["name"]]
        c["worth"] = (c["use"]+20)/(c["cost"]+60)*(1.6 if c["a"] in dead or c["b"] in dead else 1)*(3 if c["partly"] else 1)
    always, never = set(set_["always"]), set(set_["never"])
    kept, why = {}, {}

    def run(limit, kinds=OTHER):
        """Keep chains by worth until the rest have a good way round. limit: {kind: how much longer a way round may be}."""
        g = Graph()
        g.near = defaultdict(list, {n: list(v) for n, v in built.near.items()})
        keep = {}
        for c in rows:
            if c["kind"] in ("highway", "ramp") and not never & set(c["ids"]):
                keep[c["name"]] = "highway: all are built"
                if c["a"] != c["b"]:
                    g.add(c["a"], c["b"], c["length"]/SPEED[c["kind"]], c["name"])
        for c in sorted((c for c in rows if c["kind"] in kinds), key=lambda c: (not always & set(c["ids"]), -c["worth"])):
            if never & set(c["ids"]) or c["a"] == c["b"] and not always & set(c["ids"]):
                continue
            own = c["length"]/SPEED[c["kind"]]
            most = limit[c["kind"], bool(c["area"])]*own
            round_ = None if always & set(c["ids"]) else g.way(c["a"], c["b"], most)
            if round_ is None:
                keep[c["name"]] = "owner's or planner's wish" if always & set(c["ids"]) else "no way round that is nearly as short"
                g.add(c["a"], c["b"], own, c["name"])
        while True:  # ends that lead nowhere
            gone = [c for c in rows if c["name"] in keep and c["kind"] in OTHER and not always & set(c["ids"]) and any(len(g.near[n]) == 1 for n in (c["a"], c["b"])) and not worth_going(c)]
            if not gone:
                break
            for c in gone:
                del keep[c["name"]]
                g.drop(c["a"], c["b"], c["name"])
        return keep, g
    share = lambda keep, kind: sum(c["length"] for c in rows if c["name"] in keep and c["kind"] == kind)/max(1, sum(c["length"] for c in rows if c["kind"] == kind))
    limit = {}
    for kind in OTHER:  # find how patient a driver has to be for the wanted share
        lo, hi = 1., 12.
        for _ in range(7):
            m = (lo+hi)/2
            trial = {(k, own): 1.8 for k in OTHER for own in (True, False)}
            trial |= limit
            trial[kind, True], trial[kind, False] = m, m*1.8
            keep, _ = run(trial)
            lo, hi = (m, hi) if share(keep, kind) > set_["keep"][kind] else (lo, m)
        limit[kind, True], limit[kind, False] = (lo+hi)/2, (lo+hi)/2*1.8
    keep, graph = run(limit)
    # no place may lose its second way out
    before = {p: ways_out(every, spots, b) for p, b in survey_boxes().items()}
    after = {p: ways_out(graph, spots, b) for p, b in survey_boxes().items()}
    for place, box in survey_boxes().items():
        while after[place] < min(2, before[place]):
            x0, y0, x1, y1 = box
            near = [c for c in rows if c["name"] not in keep and c["kind"] in OTHER and c["a"] != c["b"] and any(x0-900 <= p[0] <= x1+900 and y0-900 <= p[1] <= y1+900 for p in c["points"])]
            if not near:
                break
            c = max(near, key=lambda c: c["worth"])
            keep[c["name"]] = f"second way out of {place}"
            graph.add(c["a"], c["b"], c["length"]/SPEED[c["kind"]], c["name"])
            after[place] = ways_out(graph, spots, box)
    choice = {}
    for c in rows:
        text = keep.get(c["name"]) or ("a loop back to the same junction" if c["a"] == c["b"] else "the way round is nearly as short" if c["use"] else "hardly on any way")
        for i in c["ids"]:
            choice[i] = [c["name"] in keep, text]
    for r in loops:
        choice[r["id"]] = [r["kind"] in ("highway", "ramp") or r["id"] in always, "a small loop"]
    return dict(choice=choice, rows=rows, keep=keep, limit={f"{k} {'our land' if o else 'original land'}": round(v, 2) for (k, o), v in limit.items()}, before=before, after=after, graph=graph, every=every, spots=spots)


def highway_parts(d):
    """The highway network after building: its separate parts, and the shortest way between them over other kept roads."""
    of, spots = joints()
    g, km, where = Graph(), Counter(), defaultdict(list)
    for kind, name, line, length in standing():
        if kind in ("highway", "ramp"):
            g.add(of(line[0]), of(line[-1]), length, None)
    for c in d["rows"]:
        if c["kind"] in ("highway", "ramp") and c["name"] in d["keep"]:
            g.add(c["a"], c["b"], c["length"], c["name"])
    part, size = g.parts()
    big = [k for k in size if size[k] > 1200]
    joined, links = {k: k for k in big}, []

    def root(k):
        while joined[k] != k:
            k = joined[k]
        return k
    ways = []
    for k in big:  # from each part to the others, over roads that stand or are kept
        best, todo = {}, []
        for n, p in part.items():
            if p == k:
                best[n] = 0., None, None
                heappush(todo, (0., n))
        while todo:
            c, n = heappop(todo)
            if c > best[n][0]:
                continue
            if part.get(n, k) != k and part[n] in joined:
                path, m = [], n
                while best[m][1] is not None:
                    path.append((spots[m], best[m][2]))
                    m = best[m][1]
                ways.append((c, k, part[n], [*(p for p, _ in path), spots[m]], [w for _, w in path if w is not None]))
                continue
            for m, cost, name in d["graph"].near.get(n, ()):
                if m not in best or c+cost < best[m][0]:
                    best[m] = c+cost, n, name
                    heappush(todo, (c+cost, m))
    for c, a, b, path, names in sorted(ways, key=lambda w: w[0]):
        if root(a) != root(b):
            joined[root(a)] = root(b)
            links.append(dict(length=round(sum(dist(p, q) for p, q in zip(path, path[1:]))), points=[[round(v) for v in p] for p in path], ours=[i for n in names for i in d["rows"][n]["ids"]]))
    return dict(parts=[dict(km=round(size[k]/1000, 1), at=[round(v) for v in spots[next(n for n, p in part.items() if p == k)]]) for k in sorted(big, key=lambda k: -size[k])], links=links, left_apart=len({root(k) for k in big})-1)


def main():
    d = choose()
    rows, keep = d["rows"], d["keep"]
    total, left = Counter(), Counter()
    by = defaultdict(lambda: [0, 0])
    for c in rows:
        total[c["kind"]] += c["length"]
        left[c["kind"]] += c["length"]*(c["name"] in keep)
        if c["kind"] in OTHER:
            by[str(c["region"])][0] += c["length"]*(c["name"] in keep)
            by[str(c["region"])][1] += c["length"]
    other = sum(left[k] for k in OTHER)/sum(total[k] for k in OTHER)
    ways = highway_parts(d)
    out = dict(about="Which missing lines are built (kept) and which are left out, with the reason. Made by tools/city-rules/plan_choice.py", choice=d["choice"], share={k: round(left[k]/total[k], 3) for k in total}, others=round(other, 3), km_kept={k: round(v/1000, 1) for k, v in left.items()}, km={k: round(v/1000, 1) for k, v in total.items()},
               way_round_allowed=d["limit"], ways_out={p: [d["before"][p], d["after"][p]] for p in d["before"]}, highways=ways, by_region={k: round(a/max(1, b), 2) for k, (a, b) in by.items()})
    (OUT/"choice.json").write_text(json.dumps(out, indent=1), "utf-8")
    print("kept km", out["km_kept"], "of", out["km"])
    print(f"other roads kept: {other:.0%};", "shares", out["share"], "way round allowed", d["limit"])
    print("by region", out["by_region"])
    print("ways out (before > after):", {p: f"{a}>{b}" for p, (a, b) in out["ways_out"].items()})
    print("highway parts", ways["parts"][:14], "links", [(l["length"], l["points"][0], l["points"][-1]) for l in ways["links"]], "apart", ways["left_apart"])


if __name__ == "__main__":
    main()
