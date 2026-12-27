"""Turn the map viewer's missing lines of one area into road centre lines with junctions, widths and heights.

Settings per area are in config/road_areas.json, road types in config/road_types.json. Nothing here writes game files.
"""
from collections import defaultdict
from math import atan2, cos, hypot, pi, sin, tan
import gzip
import json

STEP = 6.  # distance between samples along a line
SIDE = 5.  # pavement width
CORNER = 5.  # kerb radius at a junction


def settings(root, name):
    area = json.loads((root/"config/road_areas.json").read_text("utf-8"))[name]
    return area, json.loads((root/"config/road_types.json").read_text("utf-8"))


def area_lines(root, name, box):
    """The area's map lines as they were when it was first planned. The viewer renames and drops lines once they are built."""
    kept = root/"analysis/regions"/name/"lines.json"
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(json.dumps(viewer_lines(root, box)), "utf-8")
    return {n: dict(line, points=[tuple(p) for p in line["points"]]) for n, line in json.loads(kept.read_text("utf-8")).items()}


def viewer_lines(root, box):
    """{line id: dict(kind, state, points)} for the lines that touch a box."""
    store = root/"data/road-network/viewer"
    read = lambda p: json.loads(gzip.open(p).read())
    meta, rows = read(store/"meta.json.gz"), read(store/"segments.json.gz")
    found = {}
    for path in (store/"cells").glob("0_*.json.gz"):
        for item in read(path):
            if item[1] == "s" and item[0] not in found:
                flat = item[6]
                pts = list(zip(flat[::2], flat[1::2]))
                if any(box[0] <= x <= box[2] and box[1] <= y <= box[3] for x, y in pts):
                    found[item[0]] = pts
    return {rows[n][0]: dict(kind=meta["types"][rows[n][1]], state=meta["statuses"][rows[n][2]], points=p) for n, p in found.items()}


def length(pts):
    return sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(pts, pts[1:]))


def at(pts, s):
    """Point and unit direction at a distance along a line."""
    for a, b in zip(pts, pts[1:]):
        d = hypot(b[0]-a[0], b[1]-a[1])
        if s <= d or b is pts[-1]:
            t = s/d if d else 0
            return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t), ((b[0]-a[0])/d, (b[1]-a[1])/d)
        s -= d


def spaced(pts, step):
    n = max(1, round(length(pts)/step))
    total = length(pts)
    return [at(pts, total*k/n)[0] for k in range(n)]+[pts[-1]]


def simple(pts, tolerance):
    """Fewest points that stay within a tolerance of the line."""
    if len(pts) < 3:
        return list(pts)
    a, b = pts[0], pts[-1]
    d = hypot(b[0]-a[0], b[1]-a[1]) or 1
    off = [abs((p[0]-a[0])*(b[1]-a[1])-(p[1]-a[1])*(b[0]-a[0]))/d if d > 1 else hypot(p[0]-a[0], p[1]-a[1]) for p in pts]
    k = max(range(len(pts)), key=off.__getitem__)
    return [a, b] if off[k] <= tolerance else simple(pts[:k+1], tolerance)[:-1]+simple(pts[k:], tolerance)


def smooth(pts, rounds=3, reach=25.):
    """Round the bends: corners are cut at most `reach` from each corner point."""
    for _ in range(rounds):
        out = [pts[0]]
        for a, b, c in zip(pts, pts[1:], pts[2:]):
            for q, o in ((a, 0), (c, 1)):
                d = hypot(q[0]-b[0], q[1]-b[1])
                t = min(.25, reach/d) if d else 0
                out.append((b[0]+(q[0]-b[0])*t, b[1]+(q[1]-b[1])*t))
        pts = [*out, pts[-1]]
        reach /= 2
    return pts


def moved(pts, a, b):
    """The line with its ends moved to a and b; the shift fades out along it."""
    total, s, out = length(pts) or 1, 0., []
    da, db = (a[0]-pts[0][0], a[1]-pts[0][1]), (b[0]-pts[-1][0], b[1]-pts[-1][1])
    for k, p in enumerate(pts):
        if k:
            s += hypot(p[0]-pts[k-1][0], p[1]-pts[k-1][1])
        t = s/total
        out.append((p[0]+da[0]*(1-t)+db[0]*t, p[1]+da[1]*(1-t)+db[1]*t))
    return out


class Net:
    """Nodes {id: [x, y]} and edges {id: dict(a, b, points, type)}."""

    def __init__(self, area, lines):
        self.nodes, self.edges = [], {}
        leave, types = set(area.get("leave", ())), area.get("types", {})
        for name, line in sorted(lines.items()):
            if line["state"] == "built" or name in leave or not all(self.inside(area["box"], p) for p in line["points"]):
                if name not in area.get("take", ()):
                    continue
            self.add(name, line["points"], types.get(name) or area["kinds"][line["kind"]])
        for name, row in area.get("add", {}).items():
            self.add(name, [tuple(p) for p in row["points"]], row["type"])

    @staticmethod
    def inside(box, p):
        return box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]

    def node(self, p, reach=7.):
        for n, q in enumerate(self.nodes):
            if hypot(q[0]-p[0], q[1]-p[1]) <= reach:
                return n
        self.nodes.append(tuple(map(float, p)))
        return len(self.nodes)-1

    def add(self, name, pts, kind):
        self.edges[name] = dict(a=self.node(pts[0]), b=self.node(pts[-1]), points=[tuple(map(float, p)) for p in pts], type=kind)

    def arms(self):
        found = defaultdict(list)
        for name, e in self.edges.items():
            found[e["a"]].append((name, 0))
            found[e["b"]].append((name, 1))
        return found

    def merge(self, shortest):
        """Pull junctions together that are too close for two separate junctions."""
        while True:
            short = [(length(e["points"]), n) for n, e in self.edges.items() if e["a"] != e["b"] and length(e["points"]) < shortest and not e.get("keep")]
            if not short:
                break
            e = self.edges.pop(min(short)[1])
            a, b = e["a"], e["b"]
            count = {n: len(v) for n, v in self.arms().items()}
            # The junction with more roads hardly moves.
            wa, wb = count.get(a, 0)+.01, count.get(b, 0)+.01
            self.nodes[a] = tuple((p*wa+q*wb)/(wa+wb) for p, q in zip(self.nodes[a], self.nodes[b]))
            for o in self.edges.values():
                o["a"], o["b"] = (a if o[k] == b else o[k] for k in "ab")
        for n in [n for n, e in self.edges.items() if e["a"] == e["b"]]:
            del self.edges[n]

    def pair(self, spacing):
        """Set the two carriageways of a twin highway to an even distance, and keep the short links between them."""
        links = [(n, e) for n, e in self.edges.items() if e["type"] == "highway" and length(e["points"]) < 24]
        partner = {}
        for n, e in links:
            e["type"], e["keep"] = "link", True
            partner[e["a"]], partner[e["b"]] = e["b"], e["a"]
        for a, b in [(a, b) for a, b in partner.items() if a < b]:
            along = [0., 0.]
            for e in self.edges.values():
                if e["type"] == "highway" and {e["a"], e["b"]} & {a, b}:
                    flip = 1 if e["points"][0][0] < e["points"][-1][0] else -1
                    d = length(e["points"])
                    end = 0 if e["a"] in (a, b) else d
                    _, u = at(e["points"], min(max(end, 15), d-15) if d > 30 else d/2)
                    along = [p+flip*q for p, q in zip(along, u)]
            size = hypot(*along)
            nx, ny = -along[1]/size, along[0]/size
            p, q = self.nodes[a], self.nodes[b]
            mid = (p[0]+q[0])/2, (p[1]+q[1])/2
            side = 1 if (p[0]-q[0])*nx+(p[1]-q[1])*ny > 0 else -1
            self.nodes[a] = mid[0]+side*nx*spacing/2, mid[1]+side*ny*spacing/2
            self.nodes[b] = mid[0]-side*nx*spacing/2, mid[1]-side*ny*spacing/2
        # Lines between two paired places run as one middle line, offset to each side.
        done = set()
        for n, e in list(self.edges.items()):
            if n in done or e["type"] != "highway":
                continue
            want = {partner.get(e["a"]), partner.get(e["b"])}
            other = next((m for m, o in self.edges.items() if m != n and o["type"] == "highway" and {o["a"], o["b"]} == want and None not in want), None)
            if not other:
                continue
            o = self.edges[other]
            done |= {n, other}
            one = spaced(moved(e["points"], self.nodes[e["a"]], self.nodes[e["b"]]), 12)
            two = o["points"] if o["a"] == partner[e["a"]] else o["points"][::-1]
            two = moved(two, self.nodes[partner[e["a"]]], self.nodes[partner[e["b"]]])
            total = length(two)
            two = [at(two, total*k/(len(one)-1))[0] for k in range(len(one))]
            middle = smooth(simple([((p[0]+q[0])/2, (p[1]+q[1])/2) for p, q in zip(one, two)], 2.5))
            middle = spaced(middle, 8)
            a, c = middle[len(middle)//2-1], middle[len(middle)//2+1]
            r = one[len(one)//2]
            side = 1 if -(c[1]-a[1])*(r[0]-a[0])+(c[0]-a[0])*(r[1]-a[1]) > 0 else -1
            for edge, s in ((e, side), (o, -side)):
                row = []
                for k, p in enumerate(middle):
                    q, r2 = middle[max(0, k-1)], middle[min(len(middle)-1, k+1)]
                    d = hypot(r2[0]-q[0], r2[1]-q[1])
                    row.append((p[0]-s*spacing/2*(r2[1]-q[1])/d, p[1]+s*spacing/2*(r2[0]-q[0])/d))
                row = moved(row, self.nodes[e["a"]] if edge is e else self.nodes[partner[e["a"]]], self.nodes[e["b"]] if edge is e else self.nodes[partner[e["b"]]])
                if edge is o and o["a"] != partner[e["a"]]:
                    row = row[::-1]
                edge["points"], edge["done"], edge["inner"] = row, True, (-s if edge is e or o["a"] == partner[e["a"]] else s)

    def side_joins(self, reach=20):
        """Where a line ends beside another line, make a junction there."""
        for n, rows in list(self.arms().items()):
            if len(rows) > 1:
                continue
            x, y = self.nodes[n]
            best = None
            for name, e in self.edges.items():
                if name == rows[0][0]:
                    continue
                total = length(e["points"])
                for k in range(1, int(total/3)):
                    p = at(e["points"], 3*k)[0]
                    d = hypot(p[0]-x, p[1]-y)
                    if d <= reach and 12 < 3*k < total-12 and (best is None or d < best[0]):
                        best = d, name, 3*k, p
            if best:
                _, name, s, p = best
                e = self.edges[name]
                self.nodes[n] = p
                total = length(e["points"])
                cut = [at(e["points"], total*k/40)[0] for k in range(41)]
                k = round(40*s/total)
                self.edges[name+"+"] = dict(e, a=n, points=[p, *cut[k+1:]])
                e.update(b=n, points=[*cut[:k], p])

    def finish(self, types):
        """Straight streets, rounded bends, and straight last pieces before each junction."""
        for n, e in self.edges.items():
            a, b = self.nodes[e["a"]], self.nodes[e["b"]]
            pts = moved(e["points"], a, b)
            if not e.get("done"):
                pts = smooth(simple(pts, types[e["type"]].get("tolerance", 3)))
            total = length(pts)
            straight = min(24., total*.3)
            if total <= 45:
                pts = [a, b]  # too short to bend between two junctions
            else:
                pts = [a, *(at(pts, straight+(total-2*straight)*k/max(1, round((total-2*straight)/STEP)))[0] for k in range(max(1, round((total-2*straight)/STEP))+1)), b]
            e["points"] = pts
        self.square(types)
        for e in self.edges.values():
            e["length"] = length(e["points"])

    def square(self, types, limit=.4):
        """Turn the last piece of a side road towards a right angle where it would meet a through road at a slant."""
        for n, rows in self.arms().items():
            if len(rows) < 3:
                continue
            arms = []
            for name, end in rows:
                pts = self.edges[name]["points"]
                pts = pts if end == 0 else pts[::-1]
                u = at(pts, 1)[1]
                arms.append((name, end, atan2(u[1], u[0])))
            turn = lambda a, b: (b-a+pi) % (2*pi)-pi
            rank = lambda name: (self.edges[name]["type"] == "highway", types[self.edges[name]["type"]]["half"])
            one, two = max(((p, q) for i, p in enumerate(arms) for q in arms[i+1:]), key=lambda c: (abs(turn(c[0][2], c[1][2])) > 2.6, rank(c[0][0])[0] and rank(c[1][0])[0], abs(turn(c[0][2], c[1][2]))))
            line = one[2]+turn(one[2], two[2]+pi)/2  # direction of the through road
            for name, end, angle in arms:
                if (name, end) in (one[:2], two[:2]):
                    continue
                side = 1 if turn(line, angle) > 0 else -1
                off = turn(angle, line+side*pi/2)
                off = max(-limit, min(limit, off))*(abs(off) > .12)
                e = self.edges[name]
                pts = e["points"] if end == 0 else e["points"][::-1]
                if off and len(pts) > 2:
                    d = hypot(pts[1][0]-pts[0][0], pts[1][1]-pts[0][1])
                    knee = pts[0][0]+d*cos(angle+off), pts[0][1]+d*sin(angle+off)
                    rest = pts[1:]
                    total = length(rest)
                    fade = min(60., total*.8)
                    s, out = 0., [pts[0]]
                    for k, p in enumerate(rest):
                        if k:
                            s += hypot(p[0]-rest[k-1][0], p[1]-rest[k-1][1])
                        w = max(0., 1-s/fade)**2
                        out.append((p[0]+w*(knee[0]-rest[0][0]), p[1]+w*(knee[1]-rest[0][1])))
                    e["points"] = smooth(out if end == 0 else out[::-1], 2, max(1.5, min(9, d-15)))


def corners(net, types, extra={}):
    """Order the arms round every junction and work out where each arm starts. Fills e["trim"] and returns {node: arms}.

    An arm is dict(edge, end, u, half, trim); u points away from the junction. extra: more room at some junctions, by node.
    """
    result = {}
    for e in net.edges.values():
        e["trim"] = [0., 0.]
    for n, rows in net.arms().items():
        arms = []
        for name, end in rows:
            e = net.edges[name]
            pts = e["points"] if end == 0 else e["points"][::-1]
            u = at(pts, 1)[1]
            arms.append(dict(edge=name, end=end, u=u, half=types[e["type"]]["half"], angle=atan2(u[1], u[0])))
        arms.sort(key=lambda a: a["angle"])
        paved = any(types[net.edges[a["edge"]]["type"]].get("side") for a in arms)
        if len(arms) > 1:
            for a in arms:
                a["trim"] = 2.
            for k, a in enumerate(arms):
                b = arms[(k+1) % len(arms)]
                gap = (b["angle"]-a["angle"]) % (2*pi) or 2*pi
                a["gap"] = gap
                if gap < 2.6:
                    back = CORNER/tan(gap/2)
                    for p, q in ((a, b), (b, a)):
                        p["trim"] = max(p["trim"], (q["half"]+p["half"]*cos(gap))/sin(gap)+back)
                else:
                    for p in (a, b):
                        p["trim"] = max(p["trim"], abs(p["half"]/tan(gap/2))+1)
            for a in arms:
                a["trim"] += .5+extra.get(n, 0)  # keeps the outer corners of neighbours apart, so no hair-thin faces appear
                net.edges[a["edge"]]["trim"][a["end"]] = a["trim"]
        else:
            arms[0]["trim"] = 0.
        result[n] = dict(arms=arms, paved=paved)
    return result


def crowded(net):
    """Lines too short for the junctions at their ends."""
    return [(n, round(e["length"], 1), [round(t, 1) for t in e["trim"]]) for n, e in net.edges.items() if e["length"]-sum(e["trim"]) < 1]


def heights(net, types, ground, fixed=(), least=(), rounds=1500):
    """Fill e["s"] and e["z"]: heights near the ground, smooth, inside each type's slope limit, level in junctions.

    fixed: [(x, y, z)] points where the line must have this height. least: [(x, y, z)] where it must be at least that high.
    """
    value, want, keep, floor_at, links = [], [], [], [], []
    def new(g):
        value.append(g if g is not None else 0.)
        want.append(g)
        keep.append(False)
        floor_at.append(None)
        return len(value)-1
    level = {n: new(ground(*p)) for n, p in enumerate(net.nodes)}
    for name, e in net.edges.items():
        total = e["length"]
        a, b = e["trim"]
        inner = max(1, round((total-a-b)/STEP))
        s = [a+(total-a-b)*k/inner for k in range(inner+1)]
        if "fine" in e:
            end, first, reach = e["fine"]
            reach = min(reach, total-a-b-3)
            close = [0., first, *(first+2.5*k for k in range(1, int((reach-first)/2.5)+1))]
            close = [a+v for v in close] if end == 0 else [total-b-v for v in close][::-1]
            s = sorted([v for v in s if (v > close[-1]+2 if end == 0 else v < close[0]-2)]+close)
        ids = [level[e["a"]]]
        for q in s[1:-1]:
            ids.append(new(ground(*at(e["points"], q)[0])))
        ids.append(level[e["b"]])
        e["s"], e["ids"] = s, ids
        grade = types[e["type"]]["grade"]
        for p, q, i, j in zip(s, s[1:], ids, ids[1:]):
            links.append((i, j, max(q-p, .5), grade))
        for rows, put in ((fixed, "z"), (least, "low")):
            for x, y, z in rows:
                k = min(range(len(s)), key=lambda k: hypot(at(e["points"], s[k])[0][0]-x, at(e["points"], s[k])[0][1]-y))
                p = at(e["points"], s[k])[0]
                if hypot(p[0]-x, p[1]-y) < (1.3 if "fine" in e else STEP*.75+.5):
                    if put == "z":
                        value[ids[k]], keep[ids[k]] = z, True
                    else:
                        floor_at[ids[k]] = max(z, floor_at[ids[k]] or -99)
    near = defaultdict(list)
    for i, j, d, g in links:
        near[i].append((j, d))
        near[j].append((i, d))
    for turn in range(rounds):
        for i, z in enumerate(value):
            if keep[i] or not near[i]:
                continue
            w = sum(1/d for _, d in near[i])
            mean = sum(value[j]/d for j, d in near[i])/w
            z = mean if want[i] is None else (want[i]+4*mean)/5
            value[i] = max(z, floor_at[i]) if floor_at[i] is not None else z
    # Then flatten what is still too steep, moving both ends equally.
    for turn in range(4000):
        worst = 0
        for i, j, d, g in links:
            over = abs(value[j]-value[i])-g*d
            if over > .005:
                share = (0 if keep[i] else 1, 0 if keep[j] else 1)
                if not sum(share):
                    continue
                worst = max(worst, over)
                move = over/sum(share)*(1 if value[j] > value[i] else -1)
                value[i] += move*share[0]
                value[j] -= move*share[1]
        for i, low in enumerate(floor_at):
            if low is not None and value[i] < low:
                value[i] = low
        if not worst:
            break
    for e in net.edges.values():
        e["z"] = [value[i] for i in e["ids"]]
        e["ground"] = [want[i] for i in e["ids"]]
    net.level = {n: value[i] for n, i in level.items()}
    steep = [(n, round(max(abs(b-a)/(q-p) for a, b, p, q in zip(e["z"], e["z"][1:], e["s"], e["s"][1:])), 3)) for n, e in net.edges.items() if len(e["z"]) > 1]
    return [(n, g) for n, g in steep if g > types[net.edges[n]["type"]]["grade"]*1.05]


BRIDGES = {"cs_roadbridge04": dict(length=80., half=7., top=.35)}  # original decks, measured: straight, level, lying along x


def cut_for_bridges(net, rows):
    """Split lines at their bridges. Each end is a new open end on the deck's own line. Returns placements."""
    placed = []
    for n, row in enumerate(rows):
        size, e = BRIDGES[row["model"]], net.edges.pop(row["edge"])
        total = length(e["points"])
        s = min((3*k for k in range(int(total/3))), key=lambda q: hypot(at(e["points"], q)[0][0]-row["at"][0], at(e["points"], q)[0][1]-row["at"][1]))
        half = size["length"]/2
        first, last = at(e["points"], s-half)[0], at(e["points"], s+half)[0]
        d = hypot(last[0]-first[0], last[1]-first[1])
        u = (last[0]-first[0])/d, (last[1]-first[1])/d
        mid = (first[0]+last[0])/2, (first[1]+last[1])/2
        ends = [(mid[0]+q*half*u[0], mid[1]+q*half*u[1]) for q in (-1, 1)]
        for part, side, end in (("a", -1, ends[0]), ("b", 1, ends[1])):
            limit = s-half-30 if side < 0 else total-(s+half+30)
            keep = [at(e["points"], q*limit/max(1, round(limit/STEP)) if side < 0 else total-q*limit/max(1, round(limit/STEP)))[0] for q in range(max(1, round(limit/STEP))+1)] if limit > 6 else [e["points"][0 if side < 0 else -1]]
            pts = [*keep, (end[0]+side*14*u[0], end[1]+side*14*u[1]), end]
            net.nodes.append(end)
            new = dict(type=e["type"], points=pts, a=e["a"] if side < 0 else e["b"], b=len(net.nodes)-1, deck=(size["half"], row["deck"]))
            if "inner" in e:
                new["inner"] = e["inner"]*(1 if side < 0 else -1)
            pts = smooth(simple(pts[:-1], .5), 2)+[end]
            new["points"], new["length"] = pts, length(pts)
            net.edges[f"{row['edge']}{part}"] = new
        placed.append(dict(model=row["model"], at=(*mid, row["deck"]-size["top"]), turn=atan2(u[1], u[0]), ends=ends, deck=row["deck"]))
    return placed


def plan(root, name):
    """The area's cleaned network with junctions, before heights."""
    area, types = settings(root, name)
    net = Net(area, area_lines(root, name, area["box"]))
    net.side_joins()
    net.pair(area["spacing"])
    net.merge(area["merge"])
    net.finish(types)
    net.bridges = cut_for_bridges(net, area.get("bridges", ()))
    return area, types, net, corners(net, types)
