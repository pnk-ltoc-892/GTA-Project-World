"""Raised and embanked roads that carry the original highway's shape along a route, over swamp and water: pe_highway.py <network>

Nothing in the ground is cut. The road stays above every surface below it: on pillars with walls where it is high, with
sloping sides where it is low. Shape, textures and pillar spacing are measured from vclhighway41, 61 and 77.
Lines, heights and surfaces are in config/highways.json. Saves analysis/regions/<network>/highway.pickle; never the game.
"""
from bisect import bisect_right
from collections import defaultdict
from math import atan2, ceil, cos, floor, hypot, sin
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
from pe_road_net import at, length, smooth, spaced  # noqa: E402
from pe_settings import settings  # noqa: E402

STEP, CLEAR, WATER = 6., .35, 4.
SLAB, WALL, THICK = 1.5, 1.5, 1.  # deck thickness, height and thickness of the side walls
HIGH = 2.6  # more than this above the ground: walls and pillars; less: sloping sides
TAPER = 70.  # length over which a road changes its width
ROUND, NOSE = (24., 19., 15., 12., 9., 6., 4., 2.5), 8.  # sizes to try for the rounded corner of a joint; length of the pointed end of a middle strip
PILLAR, APART = 1.4, 54.  # half width of a pillar, distance between pairs
NOT_GROUND = ("powerline", "leaf", "tree", "palm", "shad", "log", "bush", "wire", "cable", "light", "alph", "seabed2", "fern", "branch", "trunk", "bark", "vine", "reed")
q = lambda v: round(v*128)/128
SLANT = .52  # 30 degrees: how far from square a road may meet the side of another
slope = lambda drop: min(1.6*drop, 5.)  # how far a bank runs out; a deep one is steeper

PROFILES = {  # strips across the road: from, to (left is positive), look, texture place at each, height above the road
    "twin": dict(half=12.5, grade=.05, legs=(-8., 8.), strips=((12.5, 7.5, "lane", 0, 1), (7.5, 2.5, "lane", 1, 0), (2.5, -2.5, "median", 0, 1), (-2.5, -7.5, "lane", 0, 1), (-7.5, -12.5, "lane", 1, 0))),
    "road": dict(half=5., grade=.08, legs=(0.,), strips=((5., 0., "road", 1, 0), (0., -5., "road", 0, 1))),
    "lane": dict(half=4., grade=.08, legs=(0.,), strips=((4., 0., "road", 1, 0), (0., -4., "road", 0, 1))),
    "rail": dict(half=3.6, grade=.035, legs=(0.,), strips=((3.6, -3.6, "rail", 0, 1),)),  # needs a "rail" look in the network's settings
    "ramp": dict(half=4., grade=.09, legs=(0.,), strips=((4., 0., "lane", 0, 1), (0., -4., "lane", 1, 0)))}


class Under:
    """The highest solid ground at a place: our own plans first, then the original world."""
    def __init__(self, box, plans):
        from common import World
        from pe_road_cut import Ground
        self.own = [Ground(pickle.loads(p.read_bytes())) for p in plans]
        self.world, self.known = World(box), {}

    def __call__(self, x, y):
        key = round(x*2), round(y*2)
        if key not in self.known:
            zs = [z for g in self.own if (z := g.under(x, y)[0]) is not None]
            for h in self.world.at(x, y):
                if h[0] < 60 and h[3] > 0 and not any(w in str(self.world.names.get(h[1], h[1])).lower() for w in NOT_GROUND):
                    zs.append(h[0])
            self.known[key] = max(zs, default=-20.)
        return self.known[key]


class Line:
    def __init__(self, name, row, under):
        self.name, self.kind, self.shape, self.row = name, row["profile"], PROFILES[row["profile"]], row
        pts = [tuple(map(float, p[:2])) for p in row["points"]]
        pts = pts if row.get("exact") else smooth(pts, 4, row.get("bend", 60.))
        self.pts = spaced(pts, STEP)
        for end, key in ((0, "head"), (-1, "tail")):  # an end that meets a side at a slant: no cross-section where one edge already reaches back
            rim = row.get("rims", {}).get(end)
            if rim and key in row:
                (u, v), (x, y) = row[key], (rim[-1][0]-rim[0][0], rim[-1][1]-rim[0][1])
                back = self.shape["half"]*abs(u*x+v*y)/(abs(u*y-v*x) or 1.)
                tip = self.pts[end]
                if back > 1.5:
                    self.pts = [p for p in self.pts if p is tip or hypot(p[0]-tip[0], p[1]-tip[1]) > back+2.5]
        self.s = [0.]
        for a, b in zip(self.pts, self.pts[1:]):
            self.s.append(self.s[-1]+hypot(b[0]-a[0], b[1]-a[1]))
        self.dirs = []
        for k in range(len(self.pts)):
            a, b = self.pts[max(0, k-1)], self.pts[min(len(self.pts)-1, k+1)]
            d = hypot(b[0]-a[0], b[1]-a[1])
            self.dirs.append(((b[0]-a[0])/d, (b[1]-a[1])/d))
        for end, key in ((0, "head"), (-1, "tail")):
            if key in row:
                d = hypot(*row[key])
                self.dirs[end] = row[key][0]/d, row[key][1]/d
        half = self.shape["half"]
        narrow = row.get("narrow", 0)  # the last stretch narrows to a two-lane road
        self.w = [1-(1-5/half)*max(0, 1-(self.s[-1]-s)/narrow) if narrow else 1. for s in self.s]
        for key, far in (("half_from", lambda s: s), ("half_to", lambda s: self.s[-1]-s)):  # as wide as the road it goes on from, over TAPER
            if key in row:
                self.w = [w+(row[key]/half-1)*max(0, 1-far(s)/TAPER) for w, s in zip(self.w, self.s)]
        self.ground = [max(under(*self.place(k, o)) for o in (-half-1, -half/2, 0, half/2, half+1)) for k in range(len(self.pts))]
        self.middle = [under(*p) for p in self.pts]
        self.mean = [min(under(*self.place(k, o)) for o in (-half-1, 0, half+1)) for k in range(len(self.pts))]
        for x, y, r in row.get("below", ()):  # the road passes under a standing bridge here: its deck is not ground
            for k, q in enumerate(self.pts):
                if hypot(q[0]-x, q[1]-y) < r:
                    self.ground[k] = self.middle[k] = self.mean[k] = -20.
        self.open = [[False]*len(self.pts), [False]*len(self.pts)]  # left, right: another road joins here
        self.left, self.right = [half*w for w in self.w], [half*w for w in self.w]  # how far the surface reaches to each side
        self.gaps = [[], []]  # left, right: stretches along the side where a road ends on it, corners included

    def place(self, k, o, wide=None):
        (x, y), (u, v) = self.pts[k], self.dirs[k]
        return x-v*o, y+u*o

    def half(self, k):
        return self.shape["half"]*self.w[k]

    def across(self, k, o):
        """Where an offset of the road's shape lies at a station; beyond the edge it counts from the edge."""
        half = self.shape["half"]
        if abs(o) > half:
            return self.left[k]+o-half if o > 0 else -self.right[k]+o+half
        return (o+half)/(2*half)*(self.left[k]+self.right[k])-self.right[k]

    def on(self, x, y):
        """(distance along, sideways: left is positive, height) of the nearest place on the line."""
        k, _ = self.nearest(x, y)
        best = None
        for i in (k-1, k):
            if 0 <= i < len(self.pts)-1:
                (ax, ay), (bx, by) = self.pts[i], self.pts[i+1]
                dx, dy = bx-ax, by-ay
                size = hypot(dx, dy)
                t = max(0., min(1., ((x-ax)*dx+(y-ay)*dy)/size**2))
                d = hypot(ax+t*dx-x, ay+t*dy-y)
                if best is None or d < best[0]:
                    best = d, self.s[i]+t*size, ((y-ay)*dx-(x-ax)*dy)/size, self.z[i]+t*(self.z[i+1]-self.z[i])
        return best[1:]

    def leave(self, road, end):
        """A ramp that leaves or joins beside a road: as long as they touch it has the road's height, starts at the road's edge and
        is open to it. Returns the heights {station: z}."""
        order = range(len(self.pts)) if end == 0 else range(len(self.pts)-1, -1, -1)
        pins, along, side, inner = {}, [], None, None
        for k in order:
            s, off, z = road.on(*self.pts[k])
            if side is None:
                side = 1 if off > 0 else -1
            u, v = road.dirs[road.nearest(*self.pts[k])[0]]
            turn = u*self.dirs[k][0]+v*self.dirs[k][1]  # how parallel they are, and which way
            inner = 1 if (turn > 0) == (side > 0) else 0  # the ramp's side towards the road: 0 left, 1 right
            room = (side*off-road.shape["half"])/max(.3, abs(turn))  # from the ramp's middle to the road's edge
            along.append((s, self.s[k]))
            if room > self.half(k)+.3 or len(along) > 26:
                break
            pins[k] = z
            if inner:
                self.right[k] = min(self.right[k], room)
                self.left[k] = max(self.left[k], -room)
            else:
                self.left[k] = min(self.left[k], room)
                self.right[k] = max(self.right[k], -room)
        for row, line, n in ((0, road, 0 if side > 0 else 1), (1, self, inner)):
            line.gaps[n].append((min(p[row] for p in along)-.01, max(p[row] for p in along)))
        return pins

    def nearest(self, x, y):
        k = min(range(len(self.pts)), key=lambda k: (self.pts[k][0]-x)**2+(self.pts[k][1]-y)**2)
        return k, hypot(self.pts[k][0]-x, self.pts[k][1]-y)

    def heights(self, pins):
        """Smooth heights inside the slope limit that never touch the ground and pass through the pins {k: z}."""
        n, g = len(self.s), self.row.get("grade", self.shape["grade"])
        sea = -99 if self.row.get("dry") else WATER  # low ground is taken for a river or sea bed, unless the settings say "dry"
        low = [max(z+CLEAR, sea if z < 1 else -99) for z in self.ground]
        for k, z in (*self.row.get("over", ()), *self.row.get("passes", ())):  # at least this high near a place
            i, _ = self.nearest(*k)
            for j in range(n):
                if abs(self.s[j]-self.s[i]) <= 24:
                    low[j] = max(low[j], z)
        if "heights" in self.row:  # planned heights along the line: the road is never lower
            plan, along = self.row["points"], [0.]
            for a, b in zip(plan, plan[1:]):
                along.append(along[-1]+hypot(b[0]-a[0], b[1]-a[1]))
            k = 0
            for j in range(n):
                s = self.s[j]/self.s[-1]*along[-1]
                while k < len(along)-2 and along[k+1] < s:
                    k += 1
                t = max(0., min(1., (s-along[k])/max(.01, along[k+1]-along[k])))
                low[j] = max(low[j], self.row["heights"][k]*(1-t)+self.row["heights"][k+1]*t)
        meet = self.row.get("meet", 0)  # along the first stretch the road lies close on an original slope
        for j in range(n):
            if self.s[j] < meet:
                low[j] = self.middle[j]+.1
        pins = {(k if k >= 0 else n+k): z for k, z in pins.items()}
        if self.row.get("gentle"):  # no bump where the road comes down to a pinned end: just above the ground there
            for k, z in pins.items():
                for j in range(n):
                    if abs(self.s[j]-self.s[k]) < 16:
                        low[j] = max(self.ground[j]+.05, min(low[j], z+.05*abs(self.s[j]-self.s[k])))
        if self.row.get("gentle") == "bridge":  # the planned height of the deck gives way: it climbs from each end no steeper than the limit
            for k, z in pins.items():
                for j in range(n):
                    low[j] = max(self.ground[j]+.05, min(low[j], z+g*abs(self.s[j]-self.s[k])))
        for k, z in pins.items():
            low[k] = z
        z = [max(low[j]-g*abs(self.s[j]-self.s[k]) for j in range(n)) for k in range(n)]
        floor_z = list(z)
        for _ in range(400):  # a taut string over the ground
            m = [z[0], *((z[k-1]+z[k+1]+2*z[k])/4 for k in range(1, n-1)), z[-1]]
            z = [pins[k] if k in pins else max(m[k], low[k]) for k in range(n)]
        self.z = z
        self.steep = max((abs(b-a)/(t-s) for a, b, s, t in zip(z, z[1:], self.s, self.s[1:])), default=0)
        self.buried = [round(low[k]-z[k], 2) for k in range(n) if z[k] < self.ground[k]+.05 and k not in pins and self.s[k] >= meet]
        high = [z[k]-self.mean[k] > HIGH for k in range(n)]
        for size in (5, 5):  # no short changes of shape
            high = [sum(high[max(0, k-size):k+size+1])*2 > len(high[max(0, k-size):k+size+1]) for k in range(n)]
        self.high = [h or z[k]-self.mean[k] > 5 for k, h in enumerate(high)]


def onto(x, y, u, rim):
    """Where a line along u through a point meets the edge of the road that is joined, with that edge's height there."""
    best = None
    for (ax, ay, az), (bx, by, bz) in zip(rim, rim[1:]):
        dx, dy = bx-ax, by-ay
        det = u[0]*dy-u[1]*dx
        if abs(det) < 1e-9:
            continue
        t = (u[0]*(y-ay)-u[1]*(x-ax))/det  # place on this piece of the edge
        near = max(0., min(1., t))
        off = abs(t-near)
        if best is None or off < best[0]:
            best = off, ax+dx*near, ay+dy*near, az+(bz-az)*near
    return best[1:]


LAID = {"lane": dict(period=7.), "road": dict(period=5., turned=True), "median": dict(period=5.), "rail": dict(period=7.)}


class Build:
    def __init__(self, looks=None):
        self.faces, self.arcs, self.joined = [], [], False
        self.looks = {k: {**LAID.get(k, {}), **({"turned": False} if "texture" in v else {}), **v} for k, v in {**LAID, **(looks or {})}.items()}

    def laid(self, look, t, s):
        """Texture place for a place across the strip (0 to 1) and along the road. A look says how its texture is drawn: "period", the
        length of one repeat; "turned", the road runs along its width; "flip", its line belongs in the middle of a carriageway."""
        r = self.looks[look]
        across, along = 1-t if r.get("flip") else t, s/r.get("period", 7.)
        return (along, across) if r.get("turned") else (across, along)

    def quad(self, look, a, b, c, d, ua, ub, uc, ud, **more):
        """Corners going round, seen from the front."""
        for t, u in (((a, b, c), (ua, ub, uc)), ((a, c, d), (ua, uc, ud))):
            t = tuple(tuple(q(v) for v in p) for p in t)
            if look == "bank" and (t[1][0]-t[0][0])*(t[2][1]-t[0][1])-(t[1][1]-t[0][1])*(t[2][0]-t[0][0]) <= 0:
                continue  # folded over on the inside of a bend; its neighbours cover the place
            if len(set(t)) == 3:
                self.faces.append(dict(p=t, uv=u, look=look, lift=(0, 0, 0), **more))

    def line(self, line):
        shape, half = line.shape, line.shape["half"]
        last, rims = len(line.s)-1, line.row.get("rims", {})
        def station(k, o, up=0.):
            x, y = line.place(k, line.across(k, o))
            rim = rims.get(0) if k == 0 else rims.get(-1) if k == last else None
            if rim:
                x, y, z = onto(x, y, line.dirs[k], rim)
                return x, y, z+up
            return x, y, line.z[k]+up
        def P(k, o, up=0.):  # k may lie between two stations
            i = min(int(k), last)
            if k == i:
                return station(i, o, up)
            return tuple(a+(b-a)*(k-i) for a, b in zip(station(i, o, up), station(i+1, o, up)))
        line.P = P
        drops = [line.z[k]-min(line.mean[k], line.ground[k])+1. for k in range(last+1)]  # how far down the bank reaches
        line.drop = lambda k: drops[int(k)]+(drops[min(int(k)+1, last)]-drops[int(k)])*(k-int(k))
        shut = [e for e in (0, -1) if e in rims] if self.joined else []
        def island(k):  # width of the middle strip: it runs to a point before the road ends on another
            far = min((line.s[k] if e == 0 else line.s[-1]-line.s[k] for e in shut), default=99.)
            return max(0., min(1., (far-NOSE)/NOSE))
        for k in range(last):
            va, vb = line.s[k], line.s[k+1]
            for a, b, look, ta, tb in shape["strips"]:
                if look == "median" and min(island(k), island(k+1)) < 1:
                    p, r = island(k), island(k+1)
                    for near, side, t in ((a, 0, 0.), (b, 1, 1.)):  # road surface beside the point
                        c = [P(k, near), P(k, near*p), P(k+1, near*r), P(k+1, near)]
                        uv = [self.laid("lane", *place) for place in ((.8, va), (.8-.5*(1-p), va), (.8-.5*(1-r), vb), (.8, vb))]
                        c, uv = (c, uv) if side == 0 else (c[::-1], uv[::-1])
                        self.quad("lane", *c, *uv)
                    if p or r:
                        across = lambda w: ((1-w)/2, (1+w)/2)
                        self.quad(look, P(k, a*p), P(k, b*p), P(k+1, b*r), P(k+1, a*r), *(self.laid(look, *place) for place in ((across(p)[0], va), (across(p)[1], va), (across(r)[1], vb), (across(r)[0], vb))))
                    continue
                uv = [self.laid(look, *place) for place in ((ta, va), (tb, va), (tb, vb), (ta, vb))]
                self.quad(look, P(k, a), P(k, b), P(k+1, b), P(k+1, a), *uv)
            high = line.high[k]
            c = lambda *us: [(u/8, v) for u, v in us]
            sa, sb = line.s[k]/8, line.s[k+1]/8
            if high:  # underside, seen from below
                self.quad("concrete", P(k, half+THICK, -SLAB), P(k+1, half+THICK, -SLAB), P(k+1, -half-THICK, -SLAB), P(k, -half-THICK, -SLAB), (0, sa), (0, sb), (half/4, sb), (half/4, sa), under=True)
            for n, side in enumerate((1, -1)):
                free = not (line.open[n][k] or line.open[n][k+1])
                def put(look, p, r, up, vp, tu, i=k, j=k+1, **more):  # a strip along the side between two offsets
                    each = lambda v, e: v(e) if callable(v) else v
                    a, b, c2, d = P(i, side*each(p, i), each(up, i)), P(i, side*each(r, i), each(vp, i)), P(j, side*each(r, j), each(vp, j)), P(j, side*each(p, j), each(up, j))
                    va, vb = (sa+(sb-sa)*(e-k) for e in (i, j))
                    ua, ub, uc, ud = (0, va), (each(tu, i), va), (each(tu, j), vb), (0, vb)
                    if side > 0:
                        self.quad(look, b, a, d, c2, ub, ua, ud, uc, **more)
                    else:
                        self.quad(look, a, b, c2, d, ua, ub, uc, ud, **more)
                for i, j in self.free(line, n, k) if free else ():
                    if high:
                        put("concrete", half, half, 0, WALL, .2, i, j, wall=True)
                        put("concrete", half, half+THICK, WALL, WALL, .15, i, j)
                        put("concrete", half+THICK, half+THICK, WALL, -SLAB, .4, i, j, wall=True)
                    else:
                        put("bank", half, lambda e: half+slope(line.drop(e)), 0, lambda e: -line.drop(e), lambda e: line.drop(e)/5, i, j)
                        for e, near in ((i, k-1), (j, k+1)):  # close the bank's end where a bridge begins
                            if e == int(e) and 0 <= near < last and line.high[near]:
                                d = line.drop(e)
                                a, b, c2 = P(e, side*half), P(e, side*(half+slope(d)), -d), P(e, side*half, -d)
                                for t in ((a, b, c2), (c2, b, a)):
                                    self.faces.append(dict(p=tuple(tuple(q(v) for v in p) for p in t), uv=((0, 0), (d/5, d/5), (0, d/5)), look="bank", lift=(0, 0, 0), wall=True))
                if high and not free:
                    put("concrete", half, half+THICK, 0, -SLAB, .3, wall=True)
            if high != (line.high[k-1] if k else high) or (high and k in (0,)):
                self.cap(line, k, 1 if high else -1)
            if high and k == last-1:
                self.cap(line, last, -1)
        self.legs(line)

    def round(self, ends, under):
        """All roads with rounded corners at their joints. A first pass gives every road its edge, which the corners need."""
        for line in self.lines:
            self.line(line)
        if ends:
            for a, b, end in ends:
                self.corners(a, b, end, under)
            self.faces = []
            for line in self.lines:
                self.line(line)
            for c in self.arcs:
                self.curve(c, under)

    def free(self, line, n, k):
        """The parts of a road's side between stations k and k+1 where no other road joins."""
        rows, a, b = [], line.s[k], line.s[k+1]
        for low, top in sorted(line.gaps[n]):
            if low < b and top > a:
                if low > a+.01:
                    rows.append((a, low))
                a = max(a, top)
        if a < b-.01:
            rows.append((a, b))
        size = line.s[k+1]-line.s[k]
        return [(k+(p-line.s[k])/size, k+1 if r == b else k+(r-line.s[k])/size) for p, r in rows]

    def corners(self, a, b, end, under):
        """Rounded corners where road b ends on the side of road a. Only plans: the faces follow in curve()."""
        last = len(b.s)-1
        here = 0 if end == 0 else last
        tip = self.edge(a, b, end)
        if tip is None:
            return
        side, places = tip  # which side of a, and the place along a of b's left and right corner
        wide = abs(places[0]-places[1])
        for n, sign in enumerate((1, -1)):
            s0, other = places[n], places[1-n]
            way = 1 if s0 > other else -1  # along a, away from b
            for size in ROUND:
                size = min(size, b.s[-1]*.45)
                s1 = s0+way*size
                if not 3 < s1 < a.s[-1]-3 or any(low-.5 < v < top+.5 for low, top in a.gaps[side] for v in (s1, (s0+s1)/2)):
                    continue
                c = self.arc(a, b, side, n, s0, s1, here, size)
                if all(self.fits(p, a, b, under) for p in c["curve"]) and not any(self.within(p, r) for p in c["curve"][1:-1] for r in (a, b)):
                    a.gaps[side].append((min(s0, s1), max(s0, s1)))
                    b.gaps[n].append((0., size) if end == 0 else (b.s[-1]-size, b.s[-1]))
                    self.arcs.append(c)
                    break
        a.gaps[side].append((min(places)-.01, max(places)+.01))

    def edge(self, a, b, end):
        """(side of road a, [place along a of b's left corner, of its right corner])."""
        last = len(b.s)-1
        k = 0 if end == 0 else last
        rim = b.row.get("rims", {}).get(end)
        if not rim:
            return None
        places, side = [], 0
        for sign in (1, -1):
            x, y = b.place(k, sign*b.half(k))
            x, y, _ = onto(x, y, b.dirs[k], rim)
            best = None
            for i in range(len(a.s)-1):
                (px, py), (rx, ry) = a.pts[i], a.pts[i+1]
                dx, dy = rx-px, ry-py
                t = max(0., min(1., ((x-px)*dx+(y-py)*dy)/(dx*dx+dy*dy)))
                d = hypot(px+t*dx-x, py+t*dy-y)
                if best is None or d < best[0]:
                    best = d, a.s[i]+t*(a.s[i+1]-a.s[i]), (y-py)*dx-(x-px)*dy
            places.append(best[1])
            side = 0 if best[2] > 0 else 1
        return side, places

    @staticmethod
    def station(line, s):
        """Where a distance along a road lies, counted in stations."""
        k = max(0, min(len(line.s)-2, bisect_right(line.s, s)-1))
        return k+(s-line.s[k])/(line.s[k+1]-line.s[k])

    def arc(self, a, b, side, n, s0, s1, here, size):
        """The edge a - corner - b as points, and the curve from a to b that rounds it off."""
        oa, ob = a.shape["half"]*(1, -1)[side], b.shape["half"]*(1, -1)[n]
        inner = [s for s in a.s if min(s0, s1)+.2 < s < max(s0, s1)-.2]
        along = [s1, *sorted(inner, reverse=s1 > s0)]
        corner = b.P(here, ob)
        rows = [a.P(self.station(a, s), oa) for s in along]+[corner]
        far = size if here == 0 else b.s[-1]-size
        inner = [s for s in b.s if (0 < s < far-.2 if here == 0 else far+.2 < s < b.s[-1])]
        rows += [b.P(self.station(b, s), ob) for s in sorted([*inner, far], reverse=here != 0)]
        first, last_ = rows[0], rows[-1]
        way = [0.]
        for p, r in zip(rows, rows[1:]):
            way.append(way[-1]+hypot(r[0]-p[0], r[1]-p[1]))
        fine, line = [], list(zip(way, rows))  # more points, so that the curve is round
        for (v, p), (w, r) in zip(line, line[1:]):
            m = max(1, ceil((w-v)/2.5))
            fine += [(v+(w-v)*j/m, tuple(x+(y-x)*j/m for x, y in zip(p, r))) for j in range(m)]
        fine.append(line[-1])
        curve = []
        for w, _ in fine:
            t = w/way[-1]
            f = (1-t)**2, 2*t*(1-t), t*t
            curve.append(tuple(f[0]*p+f[1]*c+f[2]*r for p, c, r in zip(first, corner, last_)))
        ka, kb = self.station(a, s1), self.station(b, far)
        return dict(edge=[p for _, p in fine], curve=curve, corner=corner, high=a.high[int(ka)] or b.high[min(int(kb), len(b.s)-1)], drops=(a.drop(ka), b.drop(kb)), at=s1)

    @staticmethod
    def within(p, road, slack=.2):
        """Whether a point of a corner lies in one of the two roads it joins: a road that swings outward bulges past the curve, whose wall would then stand on it."""
        k, d = road.nearest(p[0], p[1])
        return d < road.half(k)-slack

    def fits(self, p, a, b, under):
        """Whether road surface can lie here: above the ground and clear of every other road."""
        if under(p[0], p[1]) > p[2]-.03:
            return False
        for other in self.lines:
            if other is not a and other is not b:
                k, d = other.nearest(p[0], p[1])
                if d < 60 and abs(other.z[k]-p[2]) < 6 and d < other.half(k)+1.5:
                    return False
        return True

    def curve(self, c, under):
        """The faces of one rounded corner: road surface, then a bank or a side wall along the curve."""
        edge, curve, (cx, cy, _) = c["edge"], c["curve"], c["corner"]
        long, n = 0., len(curve)-1
        def up(look, pts, uv, **more):  # always seen from above
            for tri in ((0, 1, 2), (0, 2, 3)):  # each on its own: a thin piece can be folded
                a, b, d = t = [tuple(q(v) for v in pts[i]) for i in tri]
                size = (b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0])
                if size:
                    self.faces.append(dict(p=tuple(t if size > 0 else t[::-1]), uv=tuple(uv[i] for i in (tri if size > 0 else tri[::-1])), look=look, lift=(0, 0, 0), **more))
        def out(k):  # away from the corner, square to the curve
            p, r = curve[max(0, k-1)], curve[min(n, k+1)]
            d = hypot(r[0]-p[0], r[1]-p[1]) or 1.
            x, y = (r[1]-p[1])/d, (p[0]-r[0])/d
            m = curve[n//2]
            return (x, y) if x*(m[0]-cx)+y*(m[1]-cy) > 0 else (-x, -y)
        for k in range(n):
            p, r, q1, q2 = edge[k], edge[k+1], curve[k+1], curve[k]
            far = [min(1., hypot(e[0]-v[0], e[1]-v[1])/8) for e, v in ((p, q2), (r, q1))]
            step = hypot(q1[0]-q2[0], q1[1]-q2[1])
            place = lambda t, s: self.laid("road", .45+.4*t, s)
            up("road", [p, r, q1, q2], [place(0, long), place(0, long+step), place(far[1], long+step), place(far[0], long)])
            (ax, ay), (bx, by), u, v = out(k), out(k+1), long/8, (long+step)/8
            at = lambda q, x, y, o, h: (q[0]+x*o, q[1]+y*o, q[2]+h)
            if c["high"]:
                turned = (q1[0]-q2[0])*ay-(q1[1]-q2[1])*ax > 0  # out lies to the left of the way along the curve
                def side(o, low, top, inward):
                    pts, uv = [at(q2, ax, ay, o, low), at(q1, bx, by, o, low), at(q1, bx, by, o, top), at(q2, ax, ay, o, top)], [(0, u), (0, v), (.3, v), (.3, u)]
                    if turned != inward:
                        pts, uv = pts[::-1], uv[::-1]
                    self.quad("concrete", *pts, *uv, wall=True)
                side(0., 0., WALL, True)
                side(THICK, -SLAB, WALL, False)
                up("concrete", [at(q2, ax, ay, 0, WALL), at(q1, bx, by, 0, WALL), at(q1, bx, by, THICK, WALL), at(q2, ax, ay, THICK, WALL)], [(0, u), (0, v), (.15, v), (.15, u)])
                low = [tuple((*e[:2], e[2]-SLAB)) for e in (p, r, q1, q2)]
                size = sum(e[0]*f[1]-f[0]*e[1] for e, f in zip(low, low[1:]+low[:1]))
                self.quad("concrete", *(low if size < 0 else low[::-1]), (0, u), (0, v), (.5, v), (.5, u), under=True)
            else:
                drop = [max(c["drops"][0]*(1-t)+c["drops"][1]*t, (q[2]-under(q[0]+x, q[1]+y)+.6) if 0 < t < 1 else 0) for t, q, x, y in ((k/n, q2, ax, ay), ((k+1)/n, q1, bx, by))]
                pts = [q2, q1, at(q1, bx, by, slope(drop[1]), -drop[1]), at(q2, ax, ay, slope(drop[0]), -drop[0])]
                up("bank", pts, [(0, u), (0, v), (drop[1]/5, v), (drop[0]/5, u)])
            long += step

    def cap(self, line, k, way):
        """Close the end of a deck: side walls' ends and the face below the road down to the ground."""
        half = line.half(k)
        P = lambda o, up: (*line.place(k, o), line.z[k]+up)
        def face(o1, o2, low, top):
            a, b, c, d = P(o1, low), P(o2, low), P(o2, top), P(o1, top)
            uv = (o1/8, low/8), (o2/8, low/8), (o2/8, top/8), (o1/8, top/8)
            if way < 0:
                a, b, c, d, uv = b, a, d, c, (uv[1], uv[0], uv[3], uv[2])
            self.quad("concrete", a, b, c, d, *uv, wall=True)
        face(half, half+THICK, -SLAB, WALL)
        face(-half-THICK, -half, -SLAB, WALL)
        foot = max(SLAB, line.z[k]-line.mean[k]+1.5)
        if foot < 12:
            for w in (1, -1):  # an abutment, seen from both sides
                a, b, c, d = P(half+THICK, -foot), P(-half-THICK, -foot), P(-half-THICK, 0), P(half+THICK, 0)
                uv = (0, 0), (half/4, 0), (half/4, foot/8), (0, foot/8)
                self.quad("concrete", *((a, b, c, d) if w > 0 else (b, a, d, c)), *(uv if w > 0 else (uv[1], uv[0], uv[3], uv[2])), wall=True)

    def legs(self, line):
        n = max(1, round(line.s[-1]/APART))
        for j in range(n):
            s = (j+.5)*line.s[-1]/n
            for shift in (0, 12, -12, 20, -20):  # stay clear of a road that passes below
                k = min(range(len(line.s)), key=lambda k: abs(line.s[k]-s-shift))
                spots = [line.place(k, o) for o in line.shape["legs"]]
                if line.high[k] and not any(self.blocked(line, p) for p in spots):
                    for p in spots:
                        self.leg(p, line.dirs[k], line.z[k]-SLAB, min(line.mean[k], line.ground[k])-3)
                    break

    def blocked(self, line, p):
        for other in self.lines:
            if other is not line:
                k, d = other.nearest(*p)
                if d < other.shape["half"]+4:
                    return True
        return False

    def leg(self, p, u, top, low):
        ring = [(p[0]+PILLAR*(a*u[0]-b*u[1]), p[1]+PILLAR*(a*u[1]+b*u[0])) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        for a, b in zip(ring, ring[1:]+ring[:1]):
            self.quad("concrete", (*a, low), (*b, low), (*b, top), (*a, top), (0, low/8), (.35, low/8), (.35, top/8), (0, top/8), wall=True, leg=True)


def join(lines, square=(), beside=()):
    """Find where the side of one road touches another at the same height; there the side stays open.
    square: {(road that ends, road it ends on): place}, which have corners of their own. beside: {(ramp, road)}, which know where they touch."""
    square = dict(square)
    for a in lines:
        for n, side in enumerate((1, -1)):
            for k in range(len(a.s)):
                x, y = a.place(k, side*(a.half(k)+.7))
                for b in lines:
                    if b is a or (a.name, b.name) in beside or (b.name, a.name) in beside:
                        continue
                    i, d = b.nearest(x, y)
                    if (at := square.get((a.name, b.name)) or square.get((b.name, a.name))) and hypot(x-at[0], y-at[1]) < 45:
                        continue
                    u, v = b.dirs[i]
                    along = (x-b.pts[i][0])*u+(y-b.pts[i][1])*v
                    over = -(x-b.pts[i][0])*v+(y-b.pts[i][1])*u
                    reach = 2.5 if i in (0, len(b.s)-1) else STEP
                    if abs(over) < b.half(i)+.4 and abs(along) < reach and abs(b.z[i]-a.z[k]) < 1.2:
                        a.open[n][k] = True


def swung(row, end, out, reach=None):
    """The last stretch of a road as one smooth curve onto the side of the road it joins. Up to SLANT it keeps the slant it comes
    at, as the original's highways do; what is more is turned away. out: square away from the side. Returns the way it leaves the side."""
    pts = [tuple(p) for p in (row["points"] if end == 0 else row["points"][::-1])]
    high = row.get("heights") and list(row["heights"] if end == 0 else row["heights"][::-1])
    if not row.get("exact"):  # round its own bends first, so that the curve goes on from the line as it will lie
        old, pts = pts, smooth(pts, 4, row.get("bend", 60.))
        if high:
            def far(line):
                out = [0.]
                for a, b in zip(line, line[1:]):
                    out.append(out[-1]+hypot(b[0]-a[0], b[1]-a[1]))
                return [v/out[-1] for v in out]
            was, now, z = far(old), far(pts), high
            high = []
            for v in now:
                i = min(len(was)-2, max(0, bisect_right(was, v)-1))
                high.append(z[i]+(z[i+1]-z[i])*min(1., (v-was[i])/((was[i+1]-was[i]) or 1.)))
    run = [0.]
    for a, b in zip(pts, pts[1:]):
        run.append(run[-1]+hypot(b[0]-a[0], b[1]-a[1]))
    k = next((i for i in range(1, len(run)) if run[i] > 60), len(run)-1)
    x, y = pts[k][0]-pts[0][0], pts[k][1]-pts[0][1]
    turn = atan2(out[0]*y-out[1]*x, out[0]*x+out[1]*y)
    keep = max(-SLANT, min(SLANT, turn))
    out = out[0]*cos(keep)-out[1]*sin(keep), out[1]*cos(keep)+out[0]*sin(keep)
    if reach is None:  # the further it has to turn, the longer the curve
        reach = 40.+70*abs(turn-keep)
    reach = min(reach, run[-1]*.7)
    k = next(i for i in range(1, len(run)) if run[i] >= reach-1e-9)
    t = (reach-run[k-1])/(run[k]-run[k-1])
    a, b = pts[k-1], pts[k]
    far = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t
    d = hypot(b[0]-a[0], b[1]-a[1])
    on, pull = ((b[0]-a[0])/d, (b[1]-a[1])/d), .4*hypot(far[0]-pts[0][0], far[1]-pts[0][1])
    p0, p1, p2, p3 = pts[0], (pts[0][0]+out[0]*pull, pts[0][1]+out[1]*pull), (far[0]-on[0]*pull, far[1]-on[1]*pull), far
    n = max(3, round(reach/6))
    curve = [tuple((1-u)**3*p0[c]+3*u*(1-u)**2*p1[c]+3*u*u*(1-u)*p2[c]+u**3*p3[c] for c in (0, 1)) for u in (i/n for i in range(n+1))]
    rest = k if run[k]-reach > 3 or k == len(pts)-1 else k+1
    points = curve+pts[rest:] if hypot(curve[-1][0]-pts[-1][0], curve[-1][1]-pts[-1][1]) > .01 else curve
    row["points"] = [list(p) for p in (points if end == 0 else points[::-1])]
    if high:
        z = high[k-1]+(high[k]-high[k-1])*t
        heights = [high[0]+(z-high[0])*i/n for i in range(n+1)]+(high[rest:] if len(points) > len(curve) else [])
        row["heights"] = heights if end == 0 else heights[::-1]
    return out


def snapped(row, lines, curve=False):
    """The road's settings with its ends moved exactly onto the roads they join: onto the side, or end to end.
    curve: a road that comes at a slant swings round to meet the side squarely, instead of turning on a straight last piece."""
    row = dict(row, points=[list(p) for p in row["points"]])
    for key, end, near, way in (("from", 0, 1, "head"), ("to", -1, -2, "tail")):
        if not isinstance(row.get(key), str):
            continue
        other, (x, y) = lines[row[key]], row["points"][end]
        k, d = other.nearest(x, y)
        u, v = other.dirs[k]
        if k in (0, len(other.s)-1) and d < 9:  # one road goes on as the other
            row["points"][end] = list(other.pts[k])
            sign = 1 if (k == 0) == (end == -1) else -1
            row[way] = [u*sign, v*sign]
            continue
        a, b = row["points"][near]
        side = 1 if -(a-other.pts[k][0])*v+(b-other.pts[k][1])*u > 0 else -1
        along = (x-other.pts[k][0])*u+(y-other.pts[k][1])*v
        row["points"][end] = [other.pts[k][0]+u*along-v*side*other.half(k), other.pts[k][1]+v*along+u*side*other.half(k)]
        out = (-v*side, u*side)
        row.setdefault("rims", {})[end] = [(*other.place(i, side*other.half(i)), other.z[i]) for i in range(max(0, k-5), min(len(other.s), k+6))]
        row[way] = list(out) if end == 0 else [-out[0], -out[1]]
        if curve:
            out = swung(row, end, out)
            row[way] = list(out) if end == 0 else [-out[0], -out[1]]
            continue
        step = [row["points"][end][0]+out[0]*14, row["points"][end][1]+out[1]*14]
        if "heights" in row:  # planned points lie close together: those nearer than the square stretch would turn the road back
            high = row["heights"] = list(row["heights"])
            while len(row["points"]) > 2 and hypot(row["points"][near][0]-row["points"][end][0], row["points"][near][1]-row["points"][end][1]) < 24:
                del row["points"][near], high[near]
            high.insert(1 if end == 0 else len(high)-1, high[end])
        row["points"].insert(1 if end == 0 else len(row["points"])-1, step)
    return row


def solve(root, name, under=None, area=None):
    """area: settings to try out instead of the saved ones."""
    area = area or settings(root, "highways")[name]
    rows = area["lines"]
    pts = [p for r in rows.values() for p in r["points"]]
    box = [min(p[0] for p in pts)-40, min(p[1] for p in pts)-40, max(p[0] for p in pts)+40, max(p[1] for p in pts)+40]
    if under is None:
        if "ground" in area:  # names of the ground plans, as in config/road_areas.json
            from pe_road_cut import ground_plan
            plans = [ground_plan(root, n)[0]/"plan.pickle" for n in area["ground"]]
        else:
            plans = [root/"analysis/regions/vice-gaps/plan.pickle", *(p for p in (root/"analysis/regions").glob("inner-gaps*/plans/*/plan.pickle") if touches(p, box))]
        under = Under(box, plans)
    lines = {}
    for n, r in rows.items():  # in the order of the settings: a road that joins another comes after it
        r = snapped(r, lines, not area.get("square_joints"))
        line = lines[n] = Line(n, r, under)
        pins = {}
        for key, end in (("from", 0), ("to", -1)):
            if key in r:
                v = r[key]
                if isinstance(v, str):  # the height of the road it joins there
                    k, _ = lines[v].nearest(*line.pts[end])
                    pins[end] = lines[v].z[k]
                else:
                    pins[end] = v
        for key, where in (("beside_from", range(0, 5)), ("beside_to", range(-5, 0))):
            if key in r and not area.get("square_joints"):
                pins |= line.leave(lines[r[key]], where[0])
            elif key in r:
                for j in where:
                    k, _ = lines[r[key]].nearest(*line.pts[j])
                    pins[j] = lines[r[key]].z[k]
        line.heights(pins)
    build = Build(area.get("looks"))
    build.lines = list(lines.values())
    build.joined = not area.get("square_joints")  # a finished network can keep the joints it was approved with
    ends = [(lines[line.row[key]], line, end) for line in lines.values() for key, end in (("from", 0), ("to", -1)) if end in line.row.get("rims", {})] if build.joined else []
    beside = {(b.name, b.row[key]) for b in build.lines for key in ("beside_from", "beside_to") if key in b.row} if build.joined else ()
    join(build.lines, {(b.name, a.name): b.pts[end] for a, b, end in ends}, beside)
    build.round(ends, under)
    return area, lines, build.faces, under


def touches(path, box):
    p = pickle.loads(path.read_bytes()).get("points") or [(1e9, 1e9)]
    return min(a[0] for a in p) < box[2] and max(a[0] for a in p) > box[0] and min(a[1] for a in p) < box[3] and max(a[1] for a in p) > box[1]


def main(name):
    area, lines, faces, under = solve(ROOT, name)
    folder = ROOT/"analysis/regions"/name
    folder.mkdir(parents=True, exist_ok=True)
    (folder/"highway.pickle").write_bytes(pickle.dumps(dict(area=area, faces=faces, lines={n: dict(points=[(*p, z) for p, z in zip(v.pts, v.z)], dirs=v.dirs, kind=v.kind, half=v.shape["half"], halves=[v.half(k) for k in range(len(v.s))], high=v.high, open=v.open, ground=v.ground) for n, v in lines.items()}), 4))
    for n, v in lines.items():
        print(f"{n}: {v.s[-1]:.0f} long, height {min(v.z):.1f} to {max(v.z):.1f}, steepest {v.steep*100:.1f}%, raised {100*sum(v.high)//len(v.high)}%, open sides {sum(v.open[0])}+{sum(v.open[1])}, in the ground at {len(v.buried)}")
    print(len(faces), "faces")


if __name__ == "__main__":
    main(sys.argv[1])
