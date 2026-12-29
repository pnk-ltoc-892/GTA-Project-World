"""Turn the planned highways, interchanges and bridges into lines for config/highways.json: plan_raised.py [region id ...]

  - the two drawn carriageways of a highway become one highway with a middle strip (profile "twin")
  - every star-shaped interchange becomes a compact one (tools/pe_interchange.py): "diamond" where highways cross, "fork" where one ends,
    "road diamond" where a road crosses below a highway, "end" where the highway narrows into a main street
  - every bridge of a road, street, track or railway becomes a raised line between its two banks

Writes data/region-plans/raised.json: {region: {lines, interchanges, kilometres}}, read by plan_to_build.py and plan_proposal.py.
"""
from collections import Counter, defaultdict
from math import atan2, dist, hypot, pi
import json
import pickle
import re
import sys

from base import ROOT, Grid
import plan_routes as R

OUT = R.OUT
PAIR = (8, 52)  # the two carriageways of one highway lie this far apart
FORM = {0: "end", 1: "end", 2: "road diamond", 3: "fork"}  # by the number of highways that leave it; four or more: "diamond"
BRIDGE = {"road": "road", "street": "road", "track": "lane", "rail": "rail"}


def kept():
    choice = json.loads((OUT/"choice.json").read_text("utf-8"))["choice"]
    return [r for r in pickle.loads((OUT/"cache/routes.pickle").read_bytes())["routes"] if r["region"] and (r["kind"] in ("rail", "runway") or choice.get(r["id"], [True])[0])]


def strings(routes):
    """Highway lines strung together end to end where exactly two meet and go straight on: [(ids, points with heights)]."""
    at = defaultdict(list)
    for r in routes:
        at[r["a"]].append(r)
        at[r["b"]].append(r)
    used, out = set(), []
    for r in sorted(routes, key=lambda r: -r["length"]):
        if r["id"] in used:
            continue
        used.add(r["id"])
        ids, pts = [r["id"]], [(*p, z) for p, z in zip(r["points"], r["z"])]
        for end in (1, 0):
            node = r["b"] if end else r["a"]
            while True:
                a, b = (pts[-2], pts[-1]) if end else (pts[1], pts[0])
                best = None
                for o in at[node]:
                    if o["id"] in used:
                        continue
                    line = [(*p, z) for p, z in zip(o["points"], o["z"])]
                    line = line if o["a"] == node else line[::-1]
                    u, v = (b[0]-a[0], b[1]-a[1]), (line[1][0]-line[0][0], line[1][1]-line[0][1])
                    c = (u[0]*v[0]+u[1]*v[1])/((hypot(*u)*hypot(*v)) or 1)
                    if c > .8 and (best is None or c > best[0]):
                        best = c, o, line
                if not best:
                    break
                _, o, line = best
                used.add(o["id"])
                ids.append(o["id"])
                pts = pts+line[1:] if end else line[:0:-1]+pts
                node = o["b"] if o["a"] == node else o["a"]
        out.append((ids, pts))
    return out


def directions(pts):
    out = []
    for k in range(len(pts)):
        a, b = pts[max(0, k-2)], pts[min(len(pts)-1, k+2)]
        d = dist(a[:2], b[:2]) or 1
        out.append(((b[0]-a[0])/d, (b[1]-a[1])/d))
    return out


def twins(rows, standing):
    """One middle line for two carriageways. rows: strings. Returns [(ids, points, profile)]; what has no partner stays a single road."""
    grid = Grid(60)
    ways = [directions(p) for _, p in rows]
    for n, (_, pts) in enumerate(rows):
        for k, p in enumerate(pts):
            grid.add(p[0], p[1], (n, k))
    gone, out = defaultdict(set), []
    for n, (ids, pts) in enumerate(rows):
        merged, single, run = [], [], []
        def close(profile, run):
            if len(run) > 2:
                out.append((ids, run, profile))
        last = None
        for k, p in enumerate(pts):
            if k in gone[n]:
                kind, q = None, None
            else:
                u = ways[n][k]
                best = None
                for d, (m, j) in grid.near(p[0], p[1], PAIR[1]):
                    if m == n and abs(j-k) < 12 or d < PAIR[0] or m != n and j in gone[m] and m < n:
                        continue
                    o, v = rows[m][1][j], ways[m][j]
                    side = abs((o[0]-p[0])*u[0]+(o[1]-p[1])*u[1])
                    if abs(u[0]*v[0]+u[1]*v[1]) > .9 and side < 9 and (best is None or d < best[0]):
                        best = d, m, j
                if best:
                    _, m, j = best
                    for i in range(max(0, j-1), min(len(rows[m][1]), j+2)):
                        gone[m].add(i)
                    o = rows[m][1][j]
                    kind, q = "twin", ((p[0]+o[0])/2, (p[1]+o[1])/2, max(p[2], o[2]) if None not in (p[2], o[2]) else p[2] or o[2])
                else:
                    kind, q = "road", p
            if kind != last and run:
                close(last, run+([q] if q else []))
                run = []
            if kind:
                run.append(q)
            last = kind
        close(last, run)
    return out


def ways_at(c, roads, near=140, far=230):
    """How many ways highways leave a crossing: directions of the road pieces in a ring round it."""
    seen = sorted(atan2(y-c[1], x-c[0]) for _, x, y in {(round(x/9), x, y) for d, (x, y) in roads.near(*c, far) if d > near})
    if not seen:
        return 0
    return max(1, sum((b-a) % (2*pi) > .55 for a, b in zip(seen, seen[1:]+seen[:1])))


def tidy(lines):
    """Take away leftovers beside a highway, join ends that lie close together, and let the last ends meet the highway beside them."""
    size = lambda l: sum(dist(a, b) for a, b in zip(l["points"], l["points"][1:]))
    near = lambda p, l: min(dist(p, (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)) for a, b in zip(l["points"], l["points"][1:]) for t in (0, .25, .5, .75, 1))
    for n in sorted((n for n in lines if n.startswith("hw")), key=lambda n: size(lines[n])):
        l = lines[n]
        if size(l) < 420 and any(m != n and m.startswith("hw") and size(o) > size(l) and all(near(p, o) < 50 for p in l["points"]) for m, o in lines.items()):
            del lines[n]
    def ends():
        for n, l in lines.items():
            if n.startswith("hw"):
                for end in (0, -1):
                    p, q = l["points"][end], l["points"][min(2, len(l["points"])-1) if end == 0 else -min(3, len(l["points"]))]
                    yield n, end, p, atan2(p[1]-q[1], p[0]-q[0])
    while True:
        rows, best = list(ends()), None
        for i, a in enumerate(rows):
            for b in rows[i+1:]:
                d = dist(a[2], b[2])
                if a[0] != b[0] and d < 120:
                    ahead = atan2(b[2][1]-a[2][1], b[2][0]-a[2][0]) if d > 30 else a[3]
                    off = max(abs((a[3]-b[3]) % (2*pi)-pi), abs((ahead-a[3]+pi) % (2*pi)-pi))
                    if off < .9 and (best is None or d < best[0]):
                        best = d, a, b
        if not best:
            break
        _, a, b = best
        one, two = lines[a[0]], lines.pop(b[0])
        turn = lambda l, back: (l["points"][::-1], l["heights"][::-1]) if back else (l["points"], l["heights"])
        p, h = turn(one, a[1] == 0)
        q, g = turn(two, b[1] == -1)
        long = max((one, two), key=size)
        cut = 1 if len(p) > 3 and len(q) > 3 else 0  # leave out the kinks where the two lanes came together
        lines[a[0]] = dict(profile="twin" if "twin" in (one["profile"], two["profile"]) and min(size(one), size(two)) < 350 else long["profile"], points=(p[:-1] if cut else p)+(q[1:] if cut else q), heights=(h[:-1] if cut else h)+(g[1:] if cut else g), of=one["of"]+two["of"])


def unkink(line, sharp=.6, short=130):
    """Take out points that make a highway jump sideways: a sharp turn with a short piece beside it."""
    p, h = list(line["points"]), list(line["heights"])
    while len(p) > 3:
        worst = None
        for k in range(1, len(p)-1):
            a, b = dist(p[k-1], p[k]), dist(p[k], p[k+1])
            turn = abs((atan2(p[k+1][1]-p[k][1], p[k+1][0]-p[k][0])-atan2(p[k][1]-p[k-1][1], p[k][0]-p[k-1][0])+pi) % (2*pi)-pi)
            if turn > sharp and min(a, b) < short and (worst is None or turn > worst[0]):
                worst = turn, k
        if not worst:
            break
        del p[worst[1]], h[worst[1]]
    return dict(line, points=p, heights=h)


def stitch(lines, job):
    """Run the highways through a crossing: opposite arms become one line, a third arm ends on it. Fills in the builder's entry."""
    at, reach, ends = job["at"], job["wide"]/2+90, []
    for n, l in lines.items():
        if n.startswith("hw"):
            for end in (0, -1):
                p, q = l["points"][end], l["points"][1 if end == 0 else -2]
                d = dist(p, at)
                if d < reach and dist(q, at) > d:
                    ends.append((n, end, atan2(q[1]-p[1], q[0]-p[0]), l["heights"][end], d))
    ends = [e for e in sorted(ends, key=lambda e: (lines[e[0]]["profile"] != "twin", e[4]))][:4]
    pairs = sorted(((abs((a[2]-b[2]) % (2*pi)-pi), i, j) for i, a in enumerate(ends) for j, b in enumerate(ends) if i < j and a[0] != b[0]))
    used, through = set(), []
    for off, i, j in pairs:
        if off < .7 and not {i, j} & used and len(through) < 2:
            used |= {i, j}
            through.append((ends[i], ends[j]))
    names = {}
    for a, b in through:
        one, two = names.get(a[0], a[0]), names.get(b[0], b[0])
        if one == two or one not in lines or two not in lines:
            continue
        first, second = lines[one], lines.pop(two)
        turn = lambda l, back: (l["points"][::-1], l["heights"][::-1]) if back else (l["points"], l["heights"])
        p, h = turn(first, dist(first["points"][0], at) < dist(first["points"][-1], at))
        r, g = turn(second, dist(second["points"][-1], at) < dist(second["points"][0], at))
        lines[one] = dict(first, points=p+r, heights=h+g, of=first["of"]+second["of"], profile="twin" if "twin" in (first["profile"], second["profile"]) else first["profile"])
        names[two] = one
        job.setdefault("through", []).append(one)
    for k, e in enumerate(ends):
        n = names.get(e[0], e[0])
        if k not in used and job.get("through") and n in lines and n != job["through"][0]:
            job["stem"] = n
            l, m = lines[n], lines[job["through"][0]]["points"]
            q = min(((dist(on, at), on) for a, b in zip(m, m[1:]) for t in (0, .25, .5, .75, 1) for on in [(a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)]), key=lambda t: t[0])[1]
            spot, z = [round(v, 1) for v in q], e[3]
            if dist(l["points"][0], at) < dist(l["points"][-1], at):
                l["points"], l["heights"] = [spot]+l["points"], [z]+l["heights"]
            else:
                l["points"], l["heights"] = l["points"]+[spot], l["heights"]+[z]
            break
    if len(job.get("through", ())) == 2 and job["form"] == "diamond":
        z = [min(zip(lines[n]["points"], lines[n]["heights"]), key=lambda t: dist(t[0], at))[1] for n in job["through"]]
        up = z.index(max(z))
        job["upper"], job["lower"] = job["through"][up], job["through"][1-up]
        lines[job["upper"]].setdefault("over", []).append([at, round(z[1-up]+7.5, 1)])


def main(names):
    routes, roads = kept(), Grid(80)
    types, shapes = R.read("meta")["types"], R.shapes()
    for k, s in enumerate(R.read("segments")):  # every highway, standing or drawn
        if R.KIND[types[s[1]]] == "highway":
            line = shapes.get(k) or s[11]
            for a, b in zip(line, line[1:]):
                n = max(1, round(dist(a, b)/12))
                for i in range(n):
                    p = a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n
                    roads.add(*p, p)
    regions = names or sorted({r["region"] for r in routes})
    crossings = [s for s in R.read("structures") if s[1] == "interchange" and s[2] in (1, 2) and s[9]]
    result, spots = {}, set()
    for name in regions:
        mine = [r for r in routes if r["region"] == name]
        rows = twins(strings([r for r in mine if r["kind"] == "highway"]), None)
        lines, jobs, km = {}, [], Counter()
        for n, (ids, pts, profile) in enumerate(rows):
            long = sum(dist(a[:2], b[:2]) for a, b in zip(pts, pts[1:]))
            if long < 40:
                continue
            thin = [p for k, p in enumerate(pts) if k % 4 == 0 or k == len(pts)-1]
            lines[f"hw{n+1}"] = dict(profile=profile, points=[[round(p[0], 1), round(p[1], 1)] for p in thin], heights=[round(p[2], 2) for p in thin], of=ids)
            km["highway with middle strip" if profile == "twin" else "single highway"] += long/1000
        ramps = [r for r in mine if r["kind"] == "ramp"]
        for s in crossings:
            c = [(min(p[k] for p in s[9])+max(p[k] for p in s[9]))/2 for k in (0, 1)]
            wide = int((re.findall(r"about (\d+) across", s[6]) or [180])[0])
            if s[0] in spots or not any(dist(c, p) < 150 for r in ramps for p in r["points"][::3]):
                continue
            spots.add(s[0])
            near, ways = [n for n, l in lines.items() if l["profile"] == "twin" and min(dist(p, c) for p in l["points"]) < 150], ways_at(c, roads, wide/2+30, wide/2+110)
            jobs.append(dict(name=s[0].lower(), form=FORM.get(ways, "diamond"), ways=ways, wide=wide, at=[round(v) for v in c], roads=near, ramps_drawn=round(s[4])))
        tidy(lines)
        for n in [n for n in lines if n.startswith("hw")]:
            lines[n] = unkink(lines[n])
        for job in jobs:
            job["roads"] = [n for n, l in lines.items() if n.startswith("hw") and min(dist(p, job["at"]) for p in l["points"]) < 150]
            stitch(lines, job)
        km = Counter({k: v for k, v in km.items() if "highway" not in k})
        for n, l in lines.items():
            if n.startswith("hw"):
                km["highway with middle strip" if l["profile"] == "twin" else "single highway"] += sum(dist(a, b) for a, b in zip(l["points"], l["points"][1:]))/1000
        for r in mine:
            if r["kind"] not in BRIDGE:
                continue
            done = [0.]
            for a, b in zip(r["points"], r["points"][1:]):
                done.append(done[-1]+dist(a, b))
            spans = []
            for _, a, b, high in (w for w in r["works"] if w[0] == "bridge" and w[2]-w[1] >= 20):
                if spans and a-spans[-1][1] < 110:  # close bridges become one, so no short dip is left between them
                    spans[-1][1] = b
                else:
                    spans.append([a, b])
            for n, (a, b) in enumerate(spans):
                part = [(p, z) for p, z, d in zip(r["points"], r["z"], done) if a-26 <= d <= b+26]
                if len(part) > 2:
                    lines[f"{r['id'].lower()}-b{n+1}"] = dict(profile=BRIDGE[r["kind"]], points=[[round(v, 1) for v in p] for p, _ in part], heights=[round(z, 2) for _, z in part], of=[r["id"]])
                    km[f"{r['kind']} bridges"] += (b-a)/1000
        result[name] = dict(lines=lines, interchanges=jobs, km={k: round(v, 1) for k, v in km.items()})
        print(name, len(lines), "lines", dict(result[name]["km"]), Counter(j["form"] for j in jobs))
    (OUT/"raised.json").write_text(json.dumps(result), "utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
