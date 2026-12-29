"""Build the faces of a planned road network: strips, junctions, corners, crossings and kerbs.

A face is dict(p=three points, uv, look). Each road face lies on the road's own height; `lift` raises kerb corners
afterwards, so the outline used to cut the ground has no walls in it. All points sit on the 1/128 collision grid.
"""
from collections import defaultdict
from math import acos, cos, floor, hypot, pi, sin, tan

from pe_road_net import CORNER, SIDE, at, corners, give_way, heights
from pe_terrain_engine import triangulate_polygon

KERB = .15
LOOKS = {  # texture, dictionary, collision surface, units per repeat along the road
    "street": ("dt_road", "lae2roadscoast", 1, 10.2), "highway": ("cos_hiwaymid_256", "lae2roadscoast", 1, 12.5),
    "crossing": ("crossing_law", "lae2roadscoast", 1, 20.), "pave": ("kbpavement_test", "lae2roadscoast", 4, 11.4),
    "road": ("tar_1line256hv", "cunteroads2", 1, 10.), "track": ("dirttracksgrass256", "cunteroads2", 27, 10.)}
TURNED = {"road"}  # textures drawn with the road's direction along their width
FULL = {"track"}  # textures that show the whole width instead of one half
q = lambda v: round(v*128)/128


def use(rows):
    """Take an area's own surfaces: {look: dict(texture, book, surface, period, turned, full)}. Without rows nothing changes."""
    for look, r in (rows or {}).items():
        LOOKS[look] = r["texture"], r["book"], r["surface"], r["period"]
        for group, key in ((TURNED, "turned"), (FULL, "full")):
            (group.add if r.get(key) else group.discard)(look)


def turn(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


class Mesh:
    def __init__(self, net, types, joints, flare=None, taper=None):
        self.net, self.types, self.joints, self.flare, self.taper = net, types, joints, flare or {}, taper or {}
        self.faces, self.kerbs, self.rows, self.failed = [], [], {}, []
        for name in net.edges:
            self.untangle(name)
        for name in net.edges:
            self.strip(name)
        for n, joint in joints.items():
            if len(joint["arms"]) > 1:
                self.junction(n, joint)

    # ---- pieces ----
    def face(self, look, pts, uv, lift=(0, 0, 0)):
        if len(set(p[:2] for p in pts)) < 3:
            return
        size = turn(*pts)
        if abs(size) < 1/512:
            return
        if size < 0:
            pts, uv, lift = (pts[0], pts[2], pts[1]), (uv[0], uv[2], uv[1]), (lift[0], lift[2], lift[1])
        self.faces.append(dict(p=tuple(pts), uv=tuple(uv), look=look, lift=tuple(lift)))

    def quad(self, look, a, b, c, d, ua, ub, uc, ud, lift=(0, 0, 0, 0)):
        """Corners in order round the quad, cut along the shorter diagonal."""
        if hypot(a[0]-c[0], a[1]-c[1]) <= hypot(b[0]-d[0], b[1]-d[1]):
            self.face(look, (a, b, c), (ua, ub, uc), (lift[0], lift[1], lift[2]))
            self.face(look, (a, c, d), (ua, uc, ud), (lift[0], lift[2], lift[3]))
        else:
            self.face(look, (a, b, d), (ua, ub, ud), (lift[0], lift[1], lift[3]))
            self.face(look, (b, c, d), (ub, uc, ud), (lift[1], lift[2], lift[3]))

    def pavement(self, a, b, oa, ob, va, vb, la=KERB, lb=KERB, wa=SIDE, wb=SIDE):
        """One pavement piece from kerb a-b to outer edge oa-ob; the road lies on the kerb's right side seen from a to b or left."""
        w = .87/SIDE
        self.quad("pave", a, b, ob, oa, (.87, va), (.87, vb), (.87-w*wb, vb), (.87-w*wa, va), (la, lb, 0, 0))
        if (la or lb) and a[:2] != b[:2]:
            self.kerbs.append((a, b, la, lb, va, vb, oa if oa[:2] != a[:2] else ob))

    # ---- strips ----
    def widths(self, name, s):
        """Half width of the road, and pavement width on the left and right, at a distance along a line."""
        e = self.net.edges[name]
        kind = self.types[e["type"]]
        half = kind["half"]
        plain = {"pave": (SIDE, SIDE), None: (0., 0.), "outer": (0., SIDE) if e.get("inner", 0) > 0 else (SIDE, 0.)}[kind["side"]]
        left, right = plain
        total = e["length"]
        for end, node in ((0, e["a"]), (1, e["b"])):
            d = (s if end == 0 else total-s)
            near = d-e["trim"][end]
            if (name, end) in self.taper:  # the road goes on as one of another width
                wide, reach = self.taper[name, end]
                half = wide+(half-wide)*max(0., min(1., near/reach))
            if len(self.joints[node]["arms"]) > 1 and self.joints[node]["paved"]:
                t = max(0., min(1., near/12))
                left, right = max(left, SIDE*(1-t)), max(right, SIDE*(1-t))
            elif end == 1 and "deck" in e:
                t = max(0., min(1., d/16))
                half = max(half, e["deck"][0]*(1-t)+half*t)
                left, right = left*t, right*t
            elif (name, end) in self.flare and len(self.flare[name, end]) > 2:  # a raised road goes on: its width, and the pavements run out
                wide, reach, _ = self.flare[name, end]
                t = max(0., min(1., d/reach))
                half = wide*(1-t)+half*t
                left, right = left*t, right*t
            elif (name, end) in self.flare:
                wide, reach = self.flare[name, end]
                t = max(0., min(1., d/reach))
                half = max(half, half+(wide-half)*(1-t)**2)
        return half, left if left > .3 else 0., right if right > .3 else 0.

    def row(self, name, k):
        """Points across a line at its k-th height sample: outer left, kerb left, middle, kerb right, outer right."""
        if (name, k) not in self.rows:
            e = self.net.edges[name]
            s, z = e["s"][k], e["z"][k]
            p, u = at(e["points"], s)
            a, b = at(e["points"], max(0, s-3))[0], at(e["points"], min(e["length"], s+3))[0]
            if 0 < k < len(e["s"])-1:
                d = hypot(b[0]-a[0], b[1]-a[1])
                u = (b[0]-a[0])/d, (b[1]-a[1])/d
            half, left, right = self.widths(name, s)
            nx, ny = -u[1], u[0]
            place = lambda o, up=0.: (q(p[0]+nx*o), q(p[1]+ny*o), q(q(z)+up))
            up = lambda w: KERB*min(1, w/2)
            self.rows[name, k] = dict(OL=place(half+left, up(left)), KL=place(half), C=place(0), KR=place(-half), OR=place(-half-right, up(right)),
                                      lift=(up(left), up(right)), side=(left, right), s=s, half=half)
        return self.rows[name, k]

    def untangle(self, name):
        """On the inside of a tight bend the outer points of neighbouring rows can swap places; let them share one point."""
        e = self.net.edges[name]
        last = len(e["s"])-1
        for x in ("OL", "KL", "KR", "OR"):
            for order in (range(1, last), range(last-1, 0, -1)):
                step = 1 if order.step > 0 else -1
                for k in order:
                    here, before = self.row(name, k), self.row(name, k-step)
                    ux, uy = here["C"][0]-before["C"][0], here["C"][1]-before["C"][1]
                    if (here[x][0]-before[x][0])*ux+(here[x][1]-before[x][1])*uy <= .04*(ux*ux+uy*uy):
                        here[x] = before[x]

    def strip(self, name):
        e = self.net.edges[name]
        look = self.types[e["type"]]["surface"]
        period = LOOKS[look][3]
        for k in range(len(e["s"])-1):
            a, b = self.row(name, k), self.row(name, k+1)
            va, vb = a["s"]/period, b["s"]/period
            for x, edge in (("KL", 1.), ("KR", 0. if look in FULL else 1.)):
                middle = .5 if look in FULL else 0.
                uv = [(middle, va), (middle, vb), (edge, vb), (edge, va)]
                self.quad(look, a["C"], b["C"], b[x], a[x], *((v, u) for u, v in uv) if look in TURNED else uv)
            pa, pb = a["s"]/LOOKS["pave"][3], b["s"]/LOOKS["pave"][3]
            for n, (kerb, outer) in enumerate((("KL", "OL"), ("KR", "OR"))):
                if a["side"][n] or b["side"][n]:
                    self.pavement(a[kerb], b[kerb], a[outer], b[outer], pa, pb, a["lift"][n], b["lift"][n], a["side"][n], b["side"][n])

    # ---- junctions ----
    def mouth(self, arm):
        """An arm's first row seen from the junction: left and right swap for lines that end here."""
        e = self.net.edges[arm["edge"]]
        r = self.row(arm["edge"], 0 if arm["end"] == 0 else len(e["s"])-1)
        n = arm["end"]
        names = ("OL", "KL", "C", "KR", "OR") if n == 0 else ("OR", "KR", "C", "KL", "OL")
        got = dict(zip(("OL", "KL", "C", "KR", "OR"), (r[x] for x in names)))
        pts = e["points"] if n == 0 else e["points"][::-1]
        got["u"] = at(pts, max(arm["trim"]-1, .5))[1]
        got["lift"] = r["lift"] if n == 0 else r["lift"][::-1]
        return got

    @staticmethod
    def curve(a, u, b, v, radius, z):
        """Seven points from a to b round a corner; u and v point away from the junction along each edge."""
        det = u[0]*v[1]-u[1]*v[0]
        if abs(det) < .02:  # the edges run on as one another: a gentle line from one to the other
            return [a, *((q(a[0]+(b[0]-a[0])*w), q(a[1]+(b[1]-a[1])*w), z) for w in (.2, .35, .5, .65, .8)), b]
        t = ((b[0]-a[0])*v[1]-(b[1]-a[1])*v[0])/det
        x = a[0]+t*u[0], a[1]+t*u[1]
        la, lb = (a[0]-x[0])*u[0]+(a[1]-x[1])*u[1], (b[0]-x[0])*v[0]+(b[1]-x[1])*v[1]
        cosine = max(-.999, min(.999, u[0]*v[0]+u[1]*v[1]))
        back = radius/tan(acos(cosine)/2) if radius > 0 else 0
        ta, tb = min(max(back, 0), max(la, 0)), min(max(back, 0), max(lb, 0))
        p, r = (x[0]+ta*u[0], x[1]+ta*u[1]), (x[0]+tb*v[0], x[1]+tb*v[1])
        bend = [((1-w)**2*p[0]+2*w*(1-w)*x[0]+w*w*r[0], (1-w)**2*p[1]+2*w*(1-w)*x[1]+w*w*r[1]) for w in (0, .25, .5, .75, 1)]
        return [a, *((q(m[0]), q(m[1]), z) for m in bend), b]

    def junction(self, n, joint):
        """Fill one junction. If its middle line can't run straight from mouth to mouth, it goes through the middle point."""
        size = len(self.faces), len(self.kerbs), len(self.failed)
        self.join(n, joint, False)
        if len(self.failed) > size[2]:
            del self.faces[size[0]:], self.kerbs[size[1]:], self.failed[size[2]:]
            self.join(n, joint, True)

    def join(self, n, joint, bent):
        arms, z = joint["arms"], q(self.net.level[n])
        centre = (q(self.net.nodes[n][0]), q(self.net.nodes[n][1]), z)
        kinds = [self.types[self.net.edges[a["edge"]]["type"]] for a in arms]
        rank = {"highway": 3, "street": 2, "road": 1, "track": 0}
        mouths = [self.mouth(a) for a in arms]
        count = len(arms)
        # The road that runs through: the straightest pair, better surfaces first when nearly straight.
        def through(i, j):
            c = -(arms[i]["u"][0]*arms[j]["u"][0]+arms[i]["u"][1]*arms[j]["u"][1])
            same = kinds[i]["surface"] == kinds[j]["surface"]
            return (c > .75 and same, c > .75, rank[kinds[i]["surface"]]+rank[kinds[j]["surface"]] if c > .75 else 0, c)
        i, j = max(((i, j) for i in range(count) for j in range(i+1, count)), key=lambda p: through(*p))
        look = max((kinds[i]["surface"], kinds[j]["surface"]), key=rank.get)
        sides = []  # kerb line of each gap between neighbours, going round
        for k in range(count):
            a, b = mouths[k], mouths[(k+1) % count]
            gap = arms[k]["gap"]
            if gap < 2.6:
                kerb = self.curve(a["KL"], a["u"], b["KR"], b["u"], CORNER, z)
                outer = self.curve(a["OL"], a["u"], b["OR"], b["u"], CORNER-SIDE, q(z+KERB)) if joint["paved"] else kerb
            else:
                # The outside of a bend, or the straight side of a T: through the point beside the middle.
                m = [(a[x][c]+b[y][c])/2 for x, y in (("KL", "KR"),) for c in (0, 1)]
                half = (self.net_half(arms[k])+self.net_half(arms[(k+1) % count]))/2
                angle = arms[k]["angle"]+gap/2
                far = 1/max(.5, sin(gap/2))
                if abs(gap-pi) < .03:
                    side = [(*(q(v) for v in m), z)]
                    m2 = [(a["OL"][c]+b["OR"][c])/2 for c in (0, 1)]
                    rim = [(*(q(v) for v in m2), a["OL"][2])]
                else:
                    side = [(q(centre[0]+half*far*cos(angle)), q(centre[1]+half*far*sin(angle)), z)]
                    w = half+(SIDE if joint["paved"] else 0)
                    rim = [(q(centre[0]+w*far*cos(angle)), q(centre[1]+w*far*sin(angle)), q(z+(KERB if joint["paved"] else 0)))]
                kerb, outer = [a["KL"], *side, b["KR"]], [a["OL"], *rim, b["OR"]]
            sides.append(kerb)
            if joint["paved"]:
                s = 0.
                for p0, p1, o0, o1 in zip(kerb, kerb[1:], outer, outer[1:]):
                    d = max(hypot(p1[0]-p0[0], p1[1]-p0[1]), hypot(o1[0]-o0[0], o1[1]-o0[1]))
                    self.pavement(p0, p1, o0, o1, s/LOOKS["pave"][3], (s+d)/LOOKS["pave"][3])
                    s += d
        period = LOOKS[look][3]
        middle = [centre] if bent else []
        for first, second in ((i, j), (j, i)):
            # The half of the junction on the left of the road, going from arm `first` out ... round to arm `second`.
            a, b = mouths[first], mouths[second]
            between = [(first+1+k) % count for k in range((second-first-1) % count)]
            ax = b["C"][0]-a["C"][0], b["C"][1]-a["C"][1]
            size = hypot(*ax)
            ax = ax[0]/size, ax[1]/size
            along = lambda p: ((p[0]-a["C"][0])*ax[0]+(p[1]-a["C"][1])*ax[1])/period
            def across(edge, side=0. if first == j else 1.):
                def uv(p):
                    u = (side if look in FULL else 1.) if p[:2] in edge else .5 if look in FULL else 0.
                    return (along(p), u) if look in TURNED else (u, along(p))
                return uv
            if not between:
                kerb = sides[first]
                edge = {p[:2] for p in kerb}
                self.fill(look, [*middle, a["C"], *kerb, b["C"]], across(edge))
                continue
            # The lane edge runs straight between the points where the side roads' corners begin and end.
            on, off = sides[first], sides[(second-1) % count]
            start, stop = on[1] if len(on) > 3 else on[0], off[-2] if len(off) > 3 else off[-1]
            edge = {p[:2] for p in (a["KL"], start, stop, b["KR"])}
            lane = [*middle, a["C"], a["KL"], start, stop, b["KR"], b["C"]]
            loop = [start]
            for k in [first, *between]:
                kerb = sides[k]
                kerb = kerb[kerb.index(start)+1:] if k == first else kerb[1:]
                last = (k+1) % count == second
                loop += kerb[:kerb.index(stop)+1] if last else kerb
                if not last:
                    nxt = mouths[(k+1) % count]
                    loop += [nxt["C"], nxt["KL"]]
            nx, ny = stop[1]-start[1], start[0]-stop[0]  # towards the side roads
            size = hypot(nx, ny)
            m = (start[0]+stop[0])/2, (start[1]+stop[1])/2
            side = max((kinds[k]["surface"] for k in between), key=rank.get)
            crossing = side in ("street", "highway") and joint["paved"]
            un = nx/size, ny/size
            depth = max((p[0]-m[0])*un[0]+(p[1]-m[1])*un[1] for p in loop) or 1
            wide = max(20., 2*max(abs((p[0]-m[0])*ax[0]+(p[1]-m[1])*ax[1]) for p in loop))
            whole = [*middle, a["C"], a["KL"], *(p for p in loop if p not in (a["KL"], b["KR"])), b["KR"], b["C"]]
            if not self.can_fill(loop) or not self.can_fill(lane):  # the through road bends here: one plain surface
                self.fill(look, whole, lambda p: (.5+.9*((p[0]-m[0])*nx+(p[1]-m[1])*ny)/size/60, along(p)))
                continue
            self.fill(look, lane, across(edge))
            if crossing:
                uv = lambda p: (((p[0]-m[0])*ax[0]+(p[1]-m[1])*ax[1])/20, ((p[0]-m[0])*un[0]+(p[1]-m[1])*un[1])/depth)
                self.fill("crossing", loop, uv)
            else:
                uv = lambda p: (.5+.9*((p[0]-m[0])*ax[0]+(p[1]-m[1])*ax[1])/wide, ((p[0]-m[0])*un[0]+(p[1]-m[1])*un[1])/LOOKS[side][3])
                self.fill(side, loop, uv)

    def net_half(self, arm):
        return self.types[self.net.edges[arm["edge"]]["type"]]["half"]

    def can_fill(self, loop):
        kept = self.faces, self.failed
        self.faces, self.failed = [], []
        self.fill("pave", loop, lambda p: (0., 0.))
        good = not self.failed
        self.faces, self.failed = kept
        return good

    def fill(self, look, loop, uv):
        ring = []
        for p in loop:
            if not ring or ring[-1][:2] != p[:2]:
                ring.append(p)
        while ring[0][:2] == ring[-1][:2]:
            ring.pop()
        grid = [tuple(round(v*128) for v in p) for p in ring]
        if sum(a[0]*b[1]-a[1]*b[0] for a, b in zip(grid, grid[1:]+grid[:1])) < 0:
            ring, grid = ring[::-1], grid[::-1]
        try:
            tris = triangulate_polygon(grid)
        except ValueError as error:
            self.failed.append((look, str(error), ring))
            return
        for tri in tris:
            pts = [ring[k] for k in tri]
            self.face(look, pts, [uv(p) for p in pts])


def outline(faces):
    """Directed outer edges of the road, and any edge used twice in one direction (an overlap)."""
    seen, twice = set(), []
    for f in faces:
        p = f["p"]
        for a, b in zip(p, (*p[1:], p[0])):
            if (a, b) in seen:
                twice.append((a, b))
            seen.add((a, b))
    return [e for e in seen if e[::-1] not in seen], twice


def buried(faces, rim, size=16):
    """Places on the road's edge that lie on another part of the road: two roads that cross or touch without a junction."""
    cells = defaultdict(list)
    for f in faces:
        xs, ys = [p[0] for p in f["p"]], [p[1] for p in f["p"]]
        for i in range(floor(min(xs)/size), floor(max(xs)/size)+1):
            for j in range(floor(min(ys)/size), floor(max(ys)/size)+1):
                cells[i, j].append(f["p"])
    out = []
    for a, b in rim:
        d = hypot(b[0]-a[0], b[1]-a[1])
        if d < .05:
            continue
        n = max(2, round(d/2))
        for t in ((k+.5)/n for k in range(n)):  # just outside the edge
            x, y = a[0]+(b[0]-a[0])*t+(b[1]-a[1])/d*.06, a[1]+(b[1]-a[1])*t-(b[0]-a[0])/d*.06
            if any(all((r[0]-p[0])*(y-p[1])-(r[1]-p[1])*(x-p[0]) > 0 for p, r in zip(f, (*f[1:], f[0]))) for f in cells.get((floor(x/size), floor(y/size)), ())):
                out.append((x, y))
                break
    return out


def meshed(net, types, ground, fixed=(), least=(), flare=None, rounds=6, change=False):
    """Heights and mesh. change: proper transitions between kinds of road (pe_road_transitions.py). A junction whose corners overlap gets a little more room, and everything is built again."""
    import pe_road_transitions as T
    extra, known, taper, landing = {}, {}, T.taper(net, types) if change else {}, T.landing(net, types) if change else {}
    def look(x, y):  # the same places are asked for again in every round
        if (x, y) not in known:
            known[x, y] = ground(x, y)
        return known[x, y]
    left_out, tries = [], [rounds, *([3]*14 if change else [])]
    last = [sum(tries[:k+1])-1 for k in range(len(tries))]
    for turn in range(sum(tries)):
        joints = corners(net, types, extra)
        steep = heights(net, types, look, fixed, least, 30, landing, only_outline=change)
        mesh = Mesh(net, types, joints, flare, taper)
        rim, twice = outline(mesh.faces)
        spots = [e[0] for e in twice]+[ring[0] for _, _, ring in mesh.failed]
        if change and not spots:
            spots = buried(mesh.faces, rim)
        if not spots:
            break
        if change and turn in last:  # more room didn't help
            gone = give_way(net, types, [s[:2] for s in spots])
            if not gone:
                break
            left_out += gone
            extra, taper, landing = {}, T.taper(net, types), T.landing(net, types)
            continue
        for x, y, *_ in spots:
            n = min(joints, key=lambda n: hypot(net.nodes[n][0]-x, net.nodes[n][1]-y))
            extra[n] = extra.get(n, 0)+1
    steep = heights(net, types, look, fixed, least, landing=landing)
    mesh = Mesh(net, types, joints, flare, taper)
    rim, twice = outline(mesh.faces)
    mesh.unsettled = {}  # {place: lines there} where roads still lie on each other
    for x, y in [s[:2] for s in ([e[0] for e in twice]+[ring[0] for _, _, ring in mesh.failed]+buried(mesh.faces, rim))] if change else ():
        mesh.unsettled.setdefault((round(x, -2), round(y, -2)), sorted(n for n, e in net.edges.items() if min(hypot(p[0]-x, p[1]-y) for p in e["points"]) < 24))
    mesh.steep, mesh.rim, mesh.twice, mesh.extra, mesh.left_out = steep, rim, twice, extra, left_out
    return mesh
