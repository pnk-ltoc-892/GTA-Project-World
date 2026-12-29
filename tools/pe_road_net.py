"""Turn the map viewer's missing lines of one area into road centre lines with junctions, widths and heights.

Settings per area are in config/road_areas.json, road types in config/road_types.json. Nothing here writes game files.
"""
from collections import defaultdict
from math import atan2, cos, hypot, pi, sin, tan
import gzip
import json
import pickle
from pe_settings import settings as saved  # noqa: E402

STEP = 6.  # distance between samples along a line
SIDE = 5.  # pavement width
CORNER = 5.  # kerb radius at a junction


def settings(root, name):
    area = saved(root, "road_areas")[name]
    types = json.loads((root/"config/road_types.json").read_text("utf-8"))
    return area, {k: {**v, **area.get("slopes", {}).get(k, {})} for k, v in types.items()}  # a hilly area sets its own "grade" and level "landing"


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


def crossings(one, two):
    """[(place along one, place along two)] where two lines cross."""
    out, s = [], 0.
    for a, b in zip(one, one[1:]):
        t = 0.
        for c, d in zip(two, two[1:]):
            ux, uy, vx, vy = b[0]-a[0], b[1]-a[1], d[0]-c[0], d[1]-c[1]
            det = ux*vy-uy*vx
            if det:
                p, r = ((c[0]-a[0])*vy-(c[1]-a[1])*vx)/det, ((c[0]-a[0])*uy-(c[1]-a[1])*ux)/det
                if 0 <= p <= 1 and 0 <= r <= 1:
                    out.append((s+p*hypot(ux, uy), t+r*hypot(vx, vy)))
            t += hypot(vx, vy)
        s += hypot(ux, uy)
    return out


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


def unfolded(pts, sharp=1.5):
    """The line without points where it turns back on itself, such as a hook left where an end was moved to a junction."""
    pts = list(pts)
    while len(pts) > 2:
        worst = max(range(1, len(pts)-1), key=lambda k: bend(pts[k-1], pts[k], pts[k+1]))
        if bend(pts[worst-1], pts[worst], pts[worst+1]) < sharp:
            break
        del pts[worst]
    return pts


def bend(a, b, c):
    ux, uy, vx, vy = b[0]-a[0], b[1]-a[1], c[0]-b[0], c[1]-b[1]
    if not (ux or uy) or not (vx or vy):
        return pi
    return abs(atan2(ux*vy-uy*vx, ux*vx+uy*vy))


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
            if name in leave:
                continue
            self.add(name, [tuple(p) for p in row["points"]], row["type"])
            if row.get("curved"):  # its bends come from real roads (pe_curves.py): keep them as they are
                self.edges[name]["round"] = True
            if row.get("heights"):  # planned heights, one for each point
                done, whole = [0.], length(row["points"])
                for p, q in zip(row["points"], row["points"][1:]):
                    done.append(done[-1]+hypot(q[0]-p[0], q[1]-p[1]))
                self.edges[name]["heights"] = [(d/whole, z) for d, z in zip(done, row["heights"])]
                if row.get("grade"):  # a mountain road, set by hand
                    self.edges[name]["grade"] = row["grade"]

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

    def hold(self, ends):
        """A street that meets the end of a raised road stays, however short: without it a gap opens behind the bridge."""
        count = {n: len(v) for n, v in self.arms().items()}
        for e in self.edges.values():
            for k in "ab":
                x, y = self.nodes[e[k]][:2]
                if count[e[k]] == 1 and any(hypot(p[0]-x, p[1]-y) < 1.5 for p in ends):
                    e["keep"] = True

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

    def unzip(self, near=26, angle=.35):
        """Streets drawn twice, as two lines a few units apart, leave a junction side by side. Make them one, up to where they really part."""
        gone = []
        for _ in range(20*len(self.edges)):
            best = None
            for n, rows in self.arms().items():
                ways = []
                for name, end in rows:
                    e = self.edges[name]
                    pts = e["points"] if end == 0 else e["points"][::-1]
                    pts = [self.nodes[n], *pts[1:-1], self.nodes[e["b"] if end == 0 else e["a"]]]
                    ways.append((length(pts), name, pts, e["b"] if end == 0 else e["a"], end))
                ways.sort(key=lambda w: w[:2])
                for i, (d, name, pts, far, _) in enumerate(ways):
                    u = at(pts, min(d, 70.))[0]
                    for long, other, line, end, side in ways[i+1:]:
                        if other == name or self.edges[name]["type"] != self.edges[other]["type"]:
                            continue
                        v = at(line, min(long, 70.))[0]
                        turn = atan2(u[1]-pts[0][1], u[0]-pts[0][0])-atan2(v[1]-pts[0][1], v[0]-pts[0][0])
                        if far != end and abs((turn+pi) % (2*pi)-pi) > angle:
                            continue
                        spots = [min((hypot(p[0]-q[0], p[1]-q[1]), s) for s in [long*k/60 for k in range(61)] for q in [at(line, s)[0]]) for p in (at(pts, d*j/4)[0] for j in range(1, 5))]
                        if max(s[0] for s in spots) <= near:
                            best = n, name, other, line, far, end, side, spots[-1][1], long
                            break
                    if best:
                        break
                if best:
                    break
            if not best:
                return gone
            n, name, other, line, far, end, side, s, long = best
            e = self.edges[other]
            if far == end or long-s < 12:  # the same street twice
                if far != end and self.nodes[far] != self.nodes[end]:  # the ends lie side by side: one junction
                    for o in self.edges.values():
                        o["a"], o["b"] = (end if o[k] == far else o[k] for k in "ab")
                del self.edges[name]
            else:  # the longer one goes on from the end of the shorter one
                rest = [self.nodes[far], *(at(line, s+(long-s)*k/20)[0] for k in range(1, 20)), self.nodes[end]]
                if e.get("heights"):
                    share = s/long if side == 0 else 1-s/long
                    e["heights"] = part(e["heights"], share, 1.) if side == 0 else part(e["heights"], 0., share)
                e["points"] = rest if side == 0 else rest[::-1]
                e["a" if side == 0 else "b"] = far
            for m in [m for m, o in self.edges.items() if o["a"] == o["b"]]:
                del self.edges[m]
            gone.append(name)
        return gone

    def cross(self):
        """Make a junction where two lines cross without one."""
        found = True
        while found:
            found = None
            names = sorted(self.edges)
            boxes = {n: [f(p[c] for p in self.edges[n]["points"]) for f, c in ((min, 0), (min, 1), (max, 0), (max, 1))] for n in names}
            for i, n in enumerate(names):
                e = self.edges[n]
                for m in names[i+1:]:
                    o, a, b = self.edges[m], boxes[n], boxes[m]
                    if a[0] > b[2] or b[0] > a[2] or a[1] > b[3] or b[1] > a[3] or {e["a"], e["b"]} & {o["a"], o["b"]}:
                        continue
                    found = next(((n, m, s, t) for s, t in crossings(e["points"], o["points"])), None)
                    if found:
                        break
                if found:
                    break
            if found:
                n, m, s, t = found
                ends = [(name, end) for name, where in ((n, s), (m, t)) for end, near in (("a", where <= 1), ("b", where >= length(self.edges[name]["points"])-1)) if near]
                if ends:  # one line ends right at the other: its own junction serves, there is nothing to cut off
                    node = self.edges[ends[0][0]][ends[0][1]]
                else:
                    node = len(self.nodes)
                    self.nodes.append(at(self.edges[n]["points"], s)[0])
                for name, where in ((n, s), (m, t)):
                    mine = [end for other, end in ends if other == name]
                    if not mine:
                        self.split(name, where, node)
                    elif self.edges[name][mine[0]] != node:
                        self.edges[name][mine[0]] = node
                        self.edges[name]["points"][0 if mine[0] == "a" else -1] = self.nodes[node]

    def split(self, name, s, node):
        e = self.edges[name]
        total, p = length(e["points"]), self.nodes[node]
        cut = [at(e["points"], total*k/40)[0] for k in range(41)]
        more = dict(e, a=node, points=[p, *(c for k, c in enumerate(cut) if total*k/40 > s+1)])
        if e.get("heights"):
            more["heights"], e["heights"] = part(e["heights"], s/total, 1.), part(e["heights"], 0., s/total)
        self.edges[name+"x"+str(node)] = more
        e.update(b=node, points=[*(c for k, c in enumerate(cut) if total*k/40 < s-1), p])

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
                if e.get("heights"):
                    self.edges[name+"+"]["heights"], e["heights"] = part(e["heights"], s/total, 1.), part(e["heights"], 0., s/total)
                e.update(b=n, points=[*cut[:k], p])

    def finish(self, types):
        """Straight streets, rounded bends, and straight last pieces before each junction."""
        for n, e in self.edges.items():
            a, b = self.nodes[e["a"]], self.nodes[e["b"]]
            pts = moved(e["points"], a, b)
            if not e.get("done") and not e.get("round"):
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


def give_way(net, types, spots):
    """Where two lines lie on top of each other, leave out the one that is needed least. Returns the names left out."""
    gone = []
    for x, y in spots:
        near = sorted((min(hypot(p[0]-x, p[1]-y) for p in spaced(e["points"], 6.)), n) for n, e in net.edges.items())
        two = [n for d, n in near if d < 22][:4]
        if any(n in gone or n+" (eased)" in gone for n in two) or not two:
            continue
        if len(two) == 1:  # one line in a bend too tight for its width: cut the bend
            e = net.edges[two[0]]
            pts = [p for p in spaced(e["points"], 6.)[1:-1] if hypot(p[0]-x, p[1]-y) > 26]
            e["points"] = smooth([e["points"][0], *pts, e["points"][-1]], 3, 40.)
            e["length"] = length(e["points"])
            gone.append(two[0]+" (eased)")
            continue
        ends = net.arms()
        def needed(n):  # an end that goes nowhere else would be cut off
            e = net.edges[n]
            left = {m: set(v) for m, v in links(net, n).items()}
            seen, todo = {e["a"]}, [e["a"]]
            while todo:
                for m in left.get(todo.pop(), ()):
                    if m not in seen:
                        seen.add(m)
                        todo.append(m)
            return e["b"] not in seen
        free = [n for n in two if not needed(n) or min(len(ends[net.edges[n]["a"]]), len(ends[net.edges[n]["b"]])) == 1 and net.edges[n]["length"] < 40]
        if free:
            n = min(free, key=lambda n: (types[net.edges[n]["type"]]["half"], net.edges[n]["length"]))
            del net.edges[n]
            gone.append(n)
            continue
        if branch(net, types, two):
            gone.append(two[0]+" (moved)")
            continue
        if meet(net, *two[:2]):
            gone.append(two[0]+" (joined)")
            continue
        short = min((n for d, n in near if d < 30), key=lambda n: net.edges[n]["length"], default=None)
        if short and net.edges[short]["length"] < 60:  # both are needed: one junction instead of two close ones
            contract(net, short)
            gone.append(short)
    if gone:
        net.unzip()
        for e in net.edges.values():
            e["points"] = unfolded(e["points"])
            e["length"] = length(e["points"])
    return gone


def meet(net, n, m):
    """Two needed lines without a common junction that come too close: one junction where they are nearest."""
    e, o = net.edges[n], net.edges[m]
    shared = {e["a"], e["b"]} & {o["a"], o["b"]}
    one, two = ([(k*3., at(v["points"], k*3.)[0]) for k in range(int(v["length"]//3)+1)]+[(v["length"], v["points"][-1])] for v in (e, o))
    if shared:  # they part, and come close again further on
        far = lambda v, rows: [r for r in rows if all(r[0] > 60 if v["a"] == n else r[0] < v["length"]-60 for n in shared)]
        one, two = far(e, one), far(o, two)
        if not one or not two:
            return False
    d, s, t, p, r = min((hypot(p[0]-r[0], p[1]-r[1]), s, t, p, r) for s, p in one for t, r in two)
    if d > 24:
        return False
    middle = (p[0]+r[0])/2, (p[1]+r[1])/2
    ends = []
    for name, v, place in ((n, e, s), (m, o, t)):  # an end that is near anyway becomes the junction
        ends.append("a" if place < 24 else "b" if place > v["length"]-24 else None)
    net.nodes.append(middle)
    new = len(net.nodes)-1
    for name, v, place, end in ((n, e, s, ends[0]), (m, o, t, ends[1])):
        if end is None:
            net.split(name, place, new)
        else:
            old = v[end]
            for w in net.edges.values():
                for k in "ab":
                    if w[k] == old:
                        w[k] = new
    for name in [k for k, v in net.edges.items() if v["a"] == v["b"]]:
        del net.edges[name]
    for v in net.edges.values():
        if new in (v["a"], v["b"]):
            v["points"] = moved(v["points"], net.nodes[v["a"]], net.nodes[v["b"]])
        v["length"] = length(v["points"])
    return True


def branch(net, types, names, room=9.):
    """Two lines that leave a junction side by side: let the lesser one leave the other further on, where they really part."""
    for n in names:
        for m in names:
            e, o = net.edges.get(n), net.edges.get(m)
            if n == m or not e or not o or (types[e["type"]]["half"], e["length"]) > (types[o["type"]]["half"], o["length"]):
                continue
            for node in {e["a"], e["b"]} & {o["a"], o["b"]}:
                pts = e["points"] if e["a"] == node else e["points"][::-1]
                line = [at(o["points"], o["length"]*k/80)[0] for k in range(81)]
                wide = types[e["type"]]["half"]+types[o["type"]]["half"]+room
                s = 6.
                while s < e["length"]-14:
                    p = at(pts, s)[0]
                    d, k = min((hypot(p[0]-q[0], p[1]-q[1]), k) for k, q in enumerate(line))
                    if d > wide:
                        break
                    s += 3.
                else:
                    continue
                if s < 9:
                    continue
                if o["a"] != node:
                    k = 80-k  # counted from the shared junction
                if k*o["length"]/80 >= o["length"]-24:  # side by side all the way: go on from its other junction
                    new = o["b"] if o["a"] == node else o["a"]
                elif k*o["length"]/80 <= 24:
                    continue
                else:
                    k = k if o["a"] == node else 80-k
                    net.nodes.append(line[k])
                    new = len(net.nodes)-1
                    net.split(m, k*o["length"]/80, new)
                    for name in (m, m+"x"+str(new)):
                        net.edges[name]["length"] = length(net.edges[name]["points"])
                rest = [net.nodes[new], *(at(pts, s+(e["length"]-s)*k/20)[0] for k in range(0, 21))]
                if e.get("heights"):
                    e["heights"] = part(e["heights"], s/e["length"], 1.) if e["a"] == node else part(e["heights"], 0., 1-s/e["length"])
                e["points"], e["a" if e["a"] == node else "b"] = rest if e["a"] == node else rest[::-1], new
                e["length"] = length(e["points"])
                return True
    return False


def contract(net, name):
    """Take a short line out and make its two junctions one."""
    e = net.edges.pop(name)
    a, b, count = e["a"], e["b"], net.arms()
    wa, wb = len(count.get(a, ()))+.01, len(count.get(b, ()))+.01
    net.nodes[a] = tuple((p*wa+q*wb)/(wa+wb) for p, q in zip(net.nodes[a], net.nodes[b]))
    for n, o in list(net.edges.items()):
        if not {o["a"], o["b"]} & {a, b}:
            continue
        o["a"], o["b"] = (a if o[k] == b else o[k] for k in "ab")
        if o["a"] == o["b"]:
            del net.edges[n]
            continue
        o["points"] = moved(o["points"], net.nodes[o["a"]], net.nodes[o["b"]])
        o["length"] = length(o["points"])


def links(net, without=None):
    out = defaultdict(set)
    for n, e in net.edges.items():
        if n != without:
            out[e["a"]].add(e["b"])
            out[e["b"]].add(e["a"])
    return out


def crowded(net):
    """Lines too short for the junctions at their ends."""
    return [(n, round(e["length"], 1), [round(t, 1) for t in e["trim"]]) for n, e in net.edges.items() if e["length"]-sum(e["trim"]) < 1]


def planned(rows, t):
    """Height at a share of a line's length from [(share, z)]."""
    for (s0, z0), (s1, z1) in zip(rows, rows[1:]):
        if t <= s1:
            return z0+(z1-z0)*max(0., min(1., (t-s0)/max(1e-9, s1-s0)))
    return rows[-1][1]


def part(rows, a, b):
    """The planned heights between two shares of a line, with shares of that piece."""
    inside = [(s, z) for s, z in rows if a < s < b]
    return [((s-a)/max(1e-9, b-a), z) for s, z in [(a, planned(rows, a)), *inside, (b, planned(rows, b))]]


def heights(net, types, ground, fixed=(), least=(), rounds=1500, landing=None, only_outline=False):
    """Fill e["s"] and e["z"]: heights near the ground, smooth, inside each type's slope limit, level in junctions.

    fixed: [(x, y, z)] points where the line must have this height. least: [(x, y, z)] where it must be at least that high.
    landing: {(line, end): (length, slope)} ends that stay nearly level. A line with "heights" [(share of its length, z)] follows
    those planned heights instead of the ground.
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
            ids.append(new(planned(e["heights"], q/total) if e.get("heights") else ground(*at(e["points"], q)[0])))
        ids.append(level[e["b"]])
        e["s"], e["ids"] = s, ids
        grade = e.get("grade") or types[e["type"]]["grade"]
        for p, q, i, j in zip(s, s[1:], ids, ids[1:]):
            flat = [g for end, d in ((0, q-a), (1, total-b-p)) for reach, g in [(landing or {}).get((name, end), (0, 0))] if d <= reach]
            links.append((i, j, max(q-p, .5), min([grade, *flat])))
        xs, ys = [p[0] for p in e["points"]], [p[1] for p in e["points"]]
        x0, y0, x1, y1 = min(xs)-STEP-2, min(ys)-STEP-2, max(xs)+STEP+2, max(ys)+STEP+2
        for rows, put in ((fixed, "z"), (least, "low")):
            for x, y, z in rows:
                if not (x0 < x < x1 and y0 < y < y1):
                    continue
                k = min(range(len(s)), key=lambda k: hypot(at(e["points"], s[k])[0][0]-x, at(e["points"], s[k])[0][1]-y))
                p = at(e["points"], s[k])[0]
                if hypot(p[0]-x, p[1]-y) < (1.3 if "fine" in e else STEP*.75+.5):
                    if put == "z":
                        value[ids[k]], keep[ids[k]] = z, True
                    else:
                        floor_at[ids[k]] = max(z, floor_at[ids[k]] or -99)
    if only_outline:  # only the outlines are wanted
        for e in net.edges.values():
            e["z"] = e["ground"] = [0.]*len(e["ids"])
        net.level = {n: 0. for n in level}
        return []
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
    return [(n, g) for n, g in steep if g > (net.edges[n].get("grade") or types[net.edges[n]["type"]]["grade"])*1.05]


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


def raised_ends(root, area):
    """[(x, y, z)]: both ends of every raised road built for this area (pe_highway.py runs first) and of its neighbours', and the open street ends of installed regions."""
    own = root/"analysis/regions"/area["network"]/"highway.pickle"
    others = [f for f in sorted((root/"analysis/regions").glob("*-highways/highway.pickle")) if f != own and (root/"config/region_settings"/(f.parent.name[:-9]+".json")).exists()]
    import sys
    sys.path.append(str(root/"tools/city-rules"))
    from border_ends import installed  # streets of regions that stand already: ours go on at their height
    beside = [e[:3] for e in installed(area["network"][:-9])]
    return [line["points"][end] for f in (own, *others) for line in pickle.loads(f.read_bytes())["lines"].values() for end in (0, -1)]+beside


def raised_widths(root, area):
    """[(x, y, half width)]: ends of this area's own raised roads."""
    lines = pickle.loads((root/"analysis/regions"/area["network"]/"highway.pickle").read_bytes())["lines"].values()
    return [(*line["points"][end][:2], line["halves"][end] if "halves" in line else line["half"]) for line in lines for end in (0, -1)]


def plan(root, name):
    """The area's cleaned network with junctions, before heights."""
    area, types = settings(root, name)
    net = Net(area, area_lines(root, name, area["box"]))
    if area.get("meets"):
        net.hold([p for p in raised_ends(root, area)])
    net.side_joins()
    net.pair(area["spacing"])
    net.merge(area["merge"])
    if area.get("transitions"):  # new areas, made from the plans
        net.unzip()
        net.cross()
        net.merge(area["merge"])
        net.unzip()
        for e in net.edges.values():
            a, b = net.nodes[e["a"]], net.nodes[e["b"]]
            e["points"] = unfolded([a, *(p for p in e["points"][1:-1] if min(hypot(p[0]-a[0], p[1]-a[1]), hypot(p[0]-b[0], p[1]-b[1])) > 8), b])
    net.finish(types)
    net.bridges = cut_for_bridges(net, area.get("bridges", ()))
    return area, types, net, corners(net, types)
