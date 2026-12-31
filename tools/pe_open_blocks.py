"""Parks, squares and car parks on the empty blocks inside a town, so that it isn't only houses and bare grass.

Owner's rule of 2026-12-29: a complete city has parks, parking and places to be, in proportion. config/open_blocks.json holds the
proportions, measured in the original cities. Paths, paving and bays are flat shapes that pe_yard_ground.py cuts into the finished
ground, so nothing floats or sinks; benches, lamps and trees stand on the same ground. reserve(planner) takes the blocks once the
services of the town stand and before its houses; lay(planner) builds them when all houses stand.

Steep blocks between houses are slope parks: slopes(planner) lays a walk from the street up to a viewpoint before the houses stand, so
that they leave it free. The houses keep to the street, where the ground is no more than "lot_rise" above or below it (rise()); the
hill behind them gets the walk, benches and trees.
"""
from collections import Counter
from heapq import heappop, heappush
from math import atan2, ceil, cos, hypot, pi, sin
from pathlib import Path
from random import Random
import json

BOOK = Path(__file__).resolve().parents[1]/"config/open_blocks.json"
GREEN = "park", "slope park"
WAY = 3.  # width of a park path
COURT = 26., 15.
RUNWAY, TAXI, APART = 30., 13., 18.  # widths, and the taxiway's middle from the runway's edge
VIEW = 4.5  # half the width of a viewpoint


def rules():
    return json.loads(BOOK.read_text("utf-8"))


def size(ring):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(ring, ring[1:]+ring[:1])))/2


class Frame:
    """A block seen along its longer side: u along it, v across, from the middle of its smallest rectangle."""
    def __init__(self, ring):
        best = None
        for a, b in zip(ring, ring[1:]+ring[:1]):
            if hypot(b[0]-a[0], b[1]-a[1]) < 4:
                continue
            w = atan2(b[1]-a[1], b[0]-a[0])
            us, vs = [p[0]*cos(w)+p[1]*sin(w) for p in ring], [p[1]*cos(w)-p[0]*sin(w) for p in ring]
            box = min(us), max(us), min(vs), max(vs)
            land = (box[1]-box[0])*(box[3]-box[2])
            if best is None or land < best[0]:
                best = land, w, box
        _, w, (a, b, c, d) = best
        if d-c > b-a:
            w, (a, b, c, d) = w+pi/2, (c, d, -b, -a)
        self.way, self.c, self.s, self.wide, self.deep = w, cos(w), sin(w), b-a, d-c
        self.x, self.y = (a+b)/2*self.c-(c+d)/2*self.s, (a+b)/2*self.s+(c+d)/2*self.c

    def world(self, u, v):
        return self.x+u*self.c-v*self.s, self.y+u*self.s+v*self.c

    def local(self, x, y):
        x, y = x-self.x, y-self.y
        return x*self.c+y*self.s, y*self.c-x*self.s

    def box(self, a, b, c, d):
        """Corners of a rectangle a..b along, c..d across, anticlockwise."""
        return [self.world(a, c), self.world(b, c), self.world(b, d), self.world(a, d)]


def rim(ring, x, y):
    """Distance of a place from the edge of a block."""
    def far(a, b):
        dx, dy = b[0]-a[0], b[1]-a[1]
        t = max(0., min(1., ((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy or 1.)))
        return hypot(a[0]+t*dx-x, a[1]+t*dy-y)
    return min(far(a, b) for a, b in zip(ring, ring[1:]+ring[:1]))


def holds(shape, x, y, room=0.):
    """Whether a place lies in a convex anticlockwise shape, or within "room" of it."""
    return all((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) >= -room*hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(shape, shape[1:]+shape[:1]))


def grade(ring, height, frame):
    """The steepest slope across a block, over a tenth of it and at least 10 units."""
    worst, step = 0., max(10., frame.wide/10)
    n, m = ceil(frame.wide/2/step), ceil(frame.deep/2/step)
    from city import inside
    z = {(i, j): height(*frame.world(i*step, j*step)) for i in range(-n, n+1) for j in range(-m, m+1) if inside(*frame.world(i*step, j*step), ring)}
    for (i, j), a in z.items():
        for q in ((i+1, j), (i, j+1)):
            if a is not None and z.get(q) is not None:
                worst = max(worst, abs(z[q]-a)/step)
    return worst


def choose(blocks, book):
    """{block number: kind}. blocks: {number: {"at", "land", "grade", "far": distance to the town, "beside": kind of town there,
    "town": whether it is a block meant for houses, "busy": whether a service stands on it}}. Empty land goes first; of the town's
    own blocks the smallest that will do, as squares and car parks lie among the shops."""
    built, out = sum(b["town"] for b in blocks.values()), {}
    for kind, r in book["kinds"].items():
        want = max(1 if built >= 8 else 0, round(built*r["share"]))
        fits = [n for n, b in blocks.items() if not b["busy"] and r["size"][0] <= b["land"] <= r["size"][1] and b["grade"] <= r["grade"] and b["far"] <= book["reach"]]
        for n in sorted(fits, key=lambda n: (blocks[n]["beside"] not in r["near"], blocks[n]["town"], blocks[n]["far"], blocks[n]["land"]*(1 if blocks[n]["town"] else -1), n)):
            if sum(k == kind for k in out.values()) >= want:
                break
            if n not in out and all(k != kind or hypot(blocks[n]["at"][0]-blocks[m]["at"][0], blocks[n]["at"][1]-blocks[m]["at"][1]) >= r["apart"] for m, k in out.items()):
                out[n] = kind
    return out


def is_steep(ring, height, book):
    """Whether a block is too steep for houses all over, by the same measure as the layout (plan_layout.py)."""
    from city import inside
    xs, ys, step = [p[0] for p in ring], [p[1] for p in ring], 8
    rows = [z for i in range(int((max(xs)-min(xs))/step)+1) for j in range(int((max(ys)-min(ys))/step)+1)
            if inside(x := min(xs)+i*step, y := min(ys)+j*step, ring) and (z := height(x, y)) is not None]
    fall = max(rows)-min(rows) if rows else 0.
    return fall > book["fall"] and fall > book["steep"]*max(1., size(ring))**.5


def rise(plot, height, street):
    """How far the ground below a house, and the level it stands on, lie above or below the street in front of it; None without a street."""
    from math import cos, sin
    (x, y), out = plot.lot["front"][:2], plot.lot["out"]
    far = round(plot.lot.get("back") or 0)  # it stands back from the kerb so much
    here = next((s[0] for d in range(1, 7+far) if (s := street(x+cos(out)*d, y+sin(out)*d))), None)
    if here is None:
        return None
    u0, u1, v0, v1 = plot.pad
    spots = [plot.world(u0+(u1-u0)*i/4, v0+(v1-v0)*j/4) for i in range(5) for j in range(5)]
    rows = [z for p in spots if (z := height(*p)) is not None]
    if plot.lot.get("top"):
        a, b, c = plot.lot["top"]
        rows += [a*p[0]+b*p[1]+c for p in spots]
    return max((abs(z-here) for z in rows), default=0.)


def climb(free, height, street, ring, step=3.):
    """(viewpoint, [walk from a street up to it]) on the free land of a steep block, or None. A walk goes round what is too steep and
    is led to the street the easiest way; a second one comes from another side when that is no great detour."""
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    x0, y0 = min(xs), min(ys)
    at = lambda c: (x0+c[0]*step, y0+c[1]*step)
    cells = {}
    for i in range(int((max(xs)-x0)/step)+1):
        for j in range(int((max(ys)-y0)/step)+1):
            x, y = at((i, j))
            if all(free(x+a, y+b) for a, b in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2))) and (z := height(x, y)) is not None:
                cells[i, j] = z
    around = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    def slope(c):
        return max((abs(cells[q]-cells[c])/step/hypot(a, b) for a, b in around if (q := (c[0]+a, c[1]+b)) in cells), default=9.)
    def door(c):
        x, y = at(c)
        return next(((x+cos(k*pi/4)*d, y+sin(k*pi/4)*d) for d in (4, 6, 8) for k in range(8) if street(x+cos(k*pi/4)*d, y+sin(k*pi/4)*d)), None)
    doors = {c: d for c in cells if rim(ring, *at(c)) < 7 and (d := door(c))}
    edge = {c: rim(ring, *at(c)) for c in cells}
    behind = max(8., .6*max(edge.values(), default=0.))  # behind the houses, not beside the street
    tops = sorted((c for c in cells if edge[c] >= behind and all((c[0]+a, c[1]+b) in cells for a, b in around)), key=lambda c: -(cells[c]-25*slope(c)))
    tried = []
    for top in tops:
        if len(tried) == 6:
            break
        if any(hypot(top[0]-t[0], top[1]-t[1])*step < 18 for t in tried):
            continue
        tried.append(top)
        cost, back, todo = {top: 0.}, {}, [(0., top)]
        while todo:
            d, c = heappop(todo)
            if d > cost[c]:
                continue
            for a, b in around:
                q = c[0]+a, c[1]+b
                if q in cells:
                    far = hypot(a, b)*step
                    g = abs(cells[q]-cells[c])/far
                    if g < .5 and (e := d+far*(1+(g/.12)**2)) < cost.get(q, 1e9):
                        cost[q], back[q] = e, c
                        heappush(todo, (e, q))
        found = sorted((cost[c], c) for c in doors if c in cost)
        if not found:
            continue
        first = found[0]
        other = next((r for r in found if hypot(r[1][0]-first[1][0], r[1][1]-first[1][1])*step > .5*size(ring)**.5 and r[0] < 2.5*first[0]+60), None)
        ways = []
        for _, c in [first]+([other] if other else []):
            line = [doors[c], at(c)]
            while c in back:
                c = back[c]
                line.append(at(c))
            for _ in range(4):
                line = [line[0], *(((a[0]+2*b[0]+c_[0])/4, (a[1]+2*b[1]+c_[1])/4) for a, b, c_ in zip(line, line[1:], line[2:])), line[-1]]
            ways.append([line[0], *line[1:-1:2], line[-1]] if len(line) > 4 else line)
        return at(top), ways
    return None


def ribbon(line, half):
    """Convex pieces along a line, anticlockwise, that meet without a gap."""
    side = []
    for k, (x, y) in enumerate(line):
        a, b = line[max(0, k-1)], line[min(len(line)-1, k+1)]
        d = hypot(b[0]-a[0], b[1]-a[1]) or 1.
        side.append((-(b[1]-a[1])/d*half, (b[0]-a[0])/d*half))
    out = []
    for (a, b), (m, n) in zip(zip(line, line[1:]), zip(side, side[1:])):
        for piece in ([(a[0]-m[0], a[1]-m[1]), (b[0]-n[0], b[1]-n[1]), (b[0]+n[0], b[1]+n[1])], [(a[0]-m[0], a[1]-m[1]), (b[0]+n[0], b[1]+n[1]), (a[0]+m[0], a[1]+m[1])]):
            p, q, r = piece
            if (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]) > .01:
                out.append(piece)
    return out


def slope_park(walk, look, height):
    """(shapes, [(thing, x, y, turn)]) of the walk and the viewpoint of a steep block."""
    (x, y), ways = walk
    shapes, things = [shape([(x+VIEW*cos(k*pi/6), y+VIEW*sin(k*pi/6)) for k in range(12)], look["paving"])], []
    here = height(x, y) or 0.
    down = max((k*pi/8 for k in range(16)), key=lambda w: sum(here-z for d in (8, 16, 24) if (z := height(x+cos(w)*d, y+sin(w)*d)) is not None))
    for v in (1.6, -1.6):  # the benches stand uphill and look down over the town
        things.append(("bench", x-cos(down)*2-sin(down)*v, y-sin(down)*2+cos(down)*v, down+pi))
    things.append(("bin", x-cos(down)*2-sin(down)*3.4, y-sin(down)*2+cos(down)*3.4, 0.))
    for line in ways:
        shapes += [shape(p, look["path"]) for p in ribbon(line, WAY/2)]
        run, side = 5., 1
        for a, b in zip(line, line[1:]):
            d = hypot(b[0]-a[0], b[1]-a[1])
            run += d
            if run >= 13. and hypot(b[0]-x, b[1]-y) > VIEW+3:
                w = atan2(b[1]-a[1], b[0]-a[0])
                v = side*(WAY/2+.7)
                things.append(("lamp" if side > 0 else "bench", (a[0]+b[0])/2-sin(w)*v, (a[1]+b[1])/2+cos(w)*v, w+side*pi/2))
                run, side = 0., -side
    return shapes, things


def middle(ring, frame, step=4.):
    """The place of a block farthest from its edge, and that distance; near the middle of the block where several are alike."""
    from city import inside
    n, m = int(frame.wide/2/step), int(frame.deep/2/step)
    spots = [frame.world(i*step, j*step) for i in range(-n, n+1) for j in range(-m, m+1)]
    rows = [(min(rim(ring, *p), 24.), -hypot(p[0]-frame.x, p[1]-frame.y), p) for p in spots if inside(*p, ring)]
    room, _, p = max(rows)
    return p, room


def shape(ring, texture, frame=None):
    return dict(ring=[[round(v, 3) for v in p] for p in ring], texture=texture, **(dict(frame=[round(v, 5) for v in frame]) if frame else {}))


def park(ring, frame, look, dice, flat):
    """(shapes, [(thing, x, y, turn)]): a round place in the middle, paths to every side, and a ball court where there is room."""
    from city import inside
    (x, y), room = middle(ring, frame)
    r = max(4., min(9., room*.45))
    ways = [frame.way+k*pi/2 for k in range(4)]
    place = [(x+r*cos(frame.way+(k+.5)*pi/6), y+r*sin(frame.way+(k+.5)*pi/6)) for k in range(12)]
    shapes, things, reach = [shape(place, look["paving"])], [], []
    for w in ways:
        d = r
        while inside(x+cos(w)*d, y+sin(w)*d, ring):
            d += 1.
        reach.append(d)
        a, b, e = r*.9, d+.5, WAY/2
        shapes.append(shape([(x+cos(w)*u-sin(w)*v, y+sin(w)*u+cos(w)*v) for u, v in ((a, -e), (b, -e), (b, e), (a, e))], look["path"]))
        side = 1
        u = r+7.
        while u < d-5:
            v = side*(e+.7)
            things.append(("lamp" if side > 0 else "bench", x+cos(w)*u-sin(w)*v, y+sin(w)*u+cos(w)*v, w+side*pi/2))
            side, u = -side, u+11.
    for k in range(4):  # benches round the middle look at it, between the paths
        w = frame.way+pi/4+k*pi/2
        things.append(("bench", x+(r-1.1)*cos(w), y+(r-1.1)*sin(w), w))
    things.append(("bin", x+(r-1.)*cos(frame.way+pi/8), y+(r-1.)*sin(frame.way+pi/8), 0.))
    if r >= 8 and flat:
        things.append(("pavilion", x, y, frame.way))
    u0, v0 = frame.local(x, y)
    court = None
    if flat:
        spots = [(su*(r+4+COURT[0]/2+k*4), sv*(WAY/2+3+COURT[1]/2+j*3)) for su in (1, -1) for sv in (1, -1) for k in range(8) for j in range(4)]
        for du, dv in spots:
            box = frame.box(u0+du-COURT[0]/2, u0+du+COURT[0]/2, v0+dv-COURT[1]/2, v0+dv+COURT[1]/2)
            rows = [frame.world(u0+du+COURT[0]*i/8, v0+dv+COURT[1]*j/4) for i in range(-4, 5) for j in range(-2, 3)]
            if all(inside(*p, ring) for p in rows) and min(rim(ring, *p) for p in box) > 4 and not any(hypot(p[0]-x, p[1]-y) < r+2 for p in rows):
                court = u0+du, v0+dv
                shapes.append(shape(box, look["concrete"]))
                break
    if court:
        for end in (1, -1):  # the board looks along -y of the model
            things.append(("hoop", *frame.world(court[0]+end*(COURT[0]/2-1.6), court[1]), frame.way-end*pi/2))
        for end in (1, -1):
            things.append(("bench", *frame.world(court[0]+end*5, court[1]+COURT[1]/2+1.2), frame.way+pi/2))
    tables, tries = 0, 0
    while tables < size(ring)//4000+1 and tries < 200:
        tries += 1
        px, py = frame.world((dice.random()-.5)*frame.wide, (dice.random()-.5)*frame.deep)
        if inside(px, py, ring) and rim(ring, px, py) > 6 and not any(holds(s["ring"], px, py, 2.5) for s in shapes) and all(hypot(px-t[1], py-t[2]) > 5 for t in things):
            things.append(("table", px, py, dice.random()*pi))
            tables += 1
    return shapes, things


def square(ring, frame, look, dice, flat):
    """A paved square with lawns round a fountain, benches along them and lamps at their corners."""
    from city import inside
    (x, y), room = middle(ring, frame)
    u0, v0 = frame.local(x, y)
    shapes, things = [], [("fountain", x, y, frame.way)]
    gap = 4.5
    for su in (1, -1):
        for sv in (1, -1):
            best = None
            for long in range(28, 5, -2):
                for deep in range(18, 4, -2):
                    a, b = sorted((u0+su*gap, u0+su*(gap+long)))
                    c, d = sorted((v0+sv*gap, v0+sv*(gap+deep)))
                    rows = [frame.world(a+(b-a)*i/4, c+(d-c)*j/3) for i in range(5) for j in range(4)]
                    if (best is None or long*deep > best[0]) and all(inside(*p, ring) and rim(ring, *p) > 3 for p in rows):
                        best = long*deep, (a, b, c, d)
            if not best:
                continue
            a, b, c, d = best[1]
            shapes.append(shape(frame.box(a, b, c, d), look["grass"]))
            edge = c-.7 if sv > 0 else d+.7
            for k in range(max(1, int((b-a)//9))):
                things.append(("bench", *frame.world(a+(b-a)*(k+.5)/max(1, int((b-a)//9)), edge), frame.way+(pi/2 if sv > 0 else -pi/2)))
            things.append(("lamp", *frame.world(a-.8 if su > 0 else b+.8, edge), frame.way))
    things.append(("bin", *frame.world(u0+3.4, v0), 0.))
    shapes.append(shape(frame.box(-frame.wide, frame.wide, -frame.deep, frame.deep), look["paving"]))
    return shapes, things


def car_park(ring, frame, look, dice, flat, bay, taken=lambda x, y: False):
    """Rows of marked bays with aisles between them, on asphalt, and lamps between the rows. taken(x, y): where a building stands."""
    from city import inside
    wide, long, aisle = 2*bay["wide"], bay["long"], bay["aisle"]  # the picture shows two bays
    shapes, things, v, up = [], [], -frame.deep/2+2.5, False
    while v+long < frame.deep/2-2:
        n, run = int(frame.wide//wide), []
        for i in range(n+1):
            a = -frame.wide/2+(frame.wide-n*wide)/2+i*wide
            rows = [frame.world(a+wide*p/2, v+long*q/2) for p in range(3) for q in range(3)]
            if i < n and all(inside(*p, ring) and rim(ring, *p) > 1.8 and not taken(*p) for p in rows):
                run.append(a)
                continue
            if len(run) > 1:
                x, y = frame.world(run[0], v)
                shapes.append(shape(frame.box(run[0], run[-1]+wide, v, v+long), look["bays"], (x, y, frame.way, wide, long)))
                if up:
                    things += [("lamp", *frame.world(run[0]+(run[-1]+wide-run[0])*(k+.5)/m, v), frame.way+pi/2) for m in [max(1, round(len(run)*wide/26))] for k in range(m)]
            run = []
        up = not up
        v += long+(aisle if up else 0.)
    shapes.append(shape(frame.box(-frame.wide, frame.wide, -frame.deep, frame.deep), look["asphalt"]))
    return shapes, things


def airfield(frame, free, look):
    """(shapes, [(thing, x, y, turn)]) of a small airfield on a level block: a runway along it, a taxiway beside it with a way across at each
    end, and an apron with hangars. free(x, y): whether the ground is free. Painted lines come first: what is laid first stays on top."""
    U, V = [k*4-frame.wide/2 for k in range(int(frame.wide/4)+1)], [k*4-frame.deep/2 for k in range(int(frame.deep/4)+1)]
    open_ = {(i, j): free(*frame.world(u, v)) for i, u in enumerate(U) for j, v in enumerate(V)}
    def longest(j0, j1):
        """The longest stretch along the block that is free over some rows: (length, first, last)."""
        best, start = (0, 0, 0), None
        for i in range(len(U)+1):
            ok = i < len(U) and all(open_[i, j] for j in range(j0, j1+1))
            if ok and start is None:
                start = i
            if not ok and start is not None:
                best, start = max(best, (U[i-1]-U[start], U[start], U[i-1])), None
        return best
    def rows(low, high):
        """The rows of the grid that a strip from low to high covers, or None beyond the block."""
        a, b = int((low+frame.deep/2)//4), int(-(-(high+frame.deep/2)//4))
        return (a, b) if a >= 0 and b < len(V) else None
    def beside(v, u0, u1):
        """(hangars, length, side, taxiway, its ends, apron) of the better side of a runway, or None."""
        out = []
        for side in (1, -1):
            w = v+side*(RUNWAY/2+APART)
            r = rows(w-TAXI/2-2, w+TAXI/2+2)
            if not r or (t := longest(*r))[0] < 120:
                continue
            a, b, apron = max(t[1]+3, u0+4), min(t[2]-3, u1-4), None
            for depth in range(120, 55, -8):
                c, d = sorted((w+side*TAXI/2, w+side*(TAXI/2+depth)))
                q = rows(c, d)
                if q and (t := longest(*q))[0] >= 66:
                    e, f = max(t[1], a)+3, min(t[2], b, max(t[1], a)+280)-3
                    if f-e >= 60:
                        apron = depth, c, d, e, f, min(4, int((f-e)//60))
                        break
            out.append((apron[5] if apron else 0, b-a, side, w, a, b, apron))
        return max(out, key=lambda r: r[:2], default=None)
    plans = []
    for v in V:
        if (r := rows(v-RUNWAY/2-4, v+RUNWAY/2+4)) and (t := longest(*r))[0] >= 200:
            plans.append((t[0], v, t[1]+6, t[2]-6, beside(v, t[1]+6, t[2]-6)))
    if not plans:
        return [], []
    most = max(p[0] for p in plans)
    _, v, u0, u1, more = max((p for p in plans if p[0] >= .8*most), key=lambda p: (p[4][0] if p[4] else -1, p[0]))
    shapes, things = [], []
    def lay_(a, b, c, d, texture, size):
        x, y = frame.world(a, c)
        shapes.append(shape(frame.box(a, b, c, d), texture, (x, y, frame.way, size, size)))
    paint = look["stripe"]
    for k in range(int((u1-u0-80)//44)):  # the broken line along the middle
        lay_(u0+42+k*44, u0+66+k*44, v-.5, v+.5, paint, 9.)
    for w in (v-RUNWAY/2+1, v+RUNWAY/2-1.6):
        lay_(u0+2, u1-2, w, w+.6, paint, 9.)
    for a in (u0+5, u1-23):  # the bars where the runway begins
        for k in range(8):
            w = v-RUNWAY/2+4+k*(RUNWAY-9.8)/7
            lay_(a, a+18, w, w+1.8, paint, 9.)
    lay_(u0, u1, v-RUNWAY/2, v+RUNWAY/2, look["runway"], 9.)
    if not more:
        return shapes, things
    _, _, side, w, a, b, apron = more
    for u in (a+TAXI/2, b-TAXI/2):
        c, d = sorted((v+side*RUNWAY/2, w))
        lay_(u-TAXI/2, u+TAXI/2, c, d, look["taxi"], 9.)
    lay_(a, b, w-.25, w+.25, paint, 9.)
    lay_(a, b, w-TAXI/2, w+TAXI/2, look["taxi"], 9.)
    if apron:  # behind the taxiway, with a row of hangars at its back
        depth, c, d, a, b, n = apron
        lay_(a, b, c, d, look["apron"], 12.)
        for k in range(n):  # their doors look over the apron to the runway
            u = a+(b-a)*(k+.5)/n
            things.append(("hangar", *frame.world(u, w+side*(TAXI/2+depth-30)), frame.way+(0. if side > 0 else pi)))
        for k in range(n+1):
            things.append(("floodlight", *frame.world(a+2+(b-a-4)*k/n, w+side*(TAXI/2+3)), frame.way))
    return shapes, things


def looks(planner, area):
    """The ground textures of an area's open places: only those of the cities whose ground the region has at hand."""
    from pe_neighbourhood_plan import towns_of
    from pe_yard_ground import used_in
    from pe_yard_mix import even, surfaces
    known = set().union(*(used_in(planner.cities[c][2]) for c in towns_of(planner.settings)))
    have = surfaces(area) or {}
    first = lambda *groups: next((t for g in groups for t in even(have.get(g, ())) if t in known), None)
    out = dict(path=first("paving", "concrete"), concrete=first("concrete", "paving"), grass=first("grass"))
    out["paving"] = next((t for t in reversed(even(have.get("paving", ()))) if t in known), out["path"])
    out["bays"], out["asphalt"] = next(((a, b) for a, b in rules()["bays"] if {a, b} <= known), (None, None))
    return out


def whole(planner, number, ring):
    """Share of a block's outline that is free land."""
    rows = planner.empty[number]
    return sum(v == 1 for row in rows for v in row)/max(1., size(ring))


def fields(planner):
    """{block number: "airfield"} of the blocks that the settings name for one, by a place in each."""
    from city import inside
    return {n: "airfield" for p in planner.settings.get("airfields", ()) for n, r in enumerate(planner.plots) if inside(*p, [q[:2] for q in r])}


def reserve(planner):
    """{block number: kind} of the blocks that stay free of houses for a park, a square or a car park."""
    if not planner.settings.get("open_places", True):
        return {}
    build, busy, blocks = {n: a for a in planner.settings["areas"] for n in a["plots"] if not a.get("roadside")}, {r["plot"] for r in planner.lots}, {}
    between = [*range(planner.closed), *sorted(getattr(planner, "old", ()))]  # blocks between streets, ours or original ones
    town = [n for n in between if n in build and build[n].get("build", True)]
    for n in between if town else ():
        if n not in build:
            continue
        ring = [p[:2] for p in planner.plots[n]]
        if whole(planner, n, ring) < .85:
            continue  # an original road or building lies in it
        frame, near = Frame(ring), min(town, key=lambda m: min(hypot(p[0]-q[0], p[1]-q[1]) for p in ring for q in planner.plots[m]))
        blocks[n] = dict(town=n in town, busy=n in busy, at=(frame.x, frame.y), land=size(ring), grade=grade(ring, planner.height, frame), beside=build[near].get("like", "").split(" of ")[0],
                         far=min(hypot(p[0]-q[0], p[1]-q[1]) for p in ring for q in planner.plots[near]))
    return choose(blocks, rules())


def slopes(planner, kept):
    """{block number: (viewpoint, walks)} of the steep blocks for houses, with the walk already kept free of them."""
    if not planner.settings.get("lot_rise"):
        return {}
    build, book, out = {n: a for a in planner.settings["areas"] for n in a["plots"] if not a.get("roadside")}, rules()["slope park"], {}
    for n in (*range(planner.closed), *sorted(planner.old)):
        ring = [p[:2] for p in planner.plots[n]]
        if n in kept or n not in build or not build[n].get("build", True) or size(ring) < book["size"] or not is_steep(ring, planner.height, book):
            continue
        walk = climb(planner.masks[n].free, planner.height, planner.street, ring)
        if walk is None:
            print("steep block", n, "has no way up: trees only")
            walk = None, []
        spots = [(p, WAY/2+1.5) for line in walk[1] for a, b in zip(line, line[1:]) for p in (a, ((a[0]+b[0])/2, (a[1]+b[1])/2), b)]+([(walk[0], VIEW+2)] if walk[0] else [])
        shut = lambda x, y: any(hypot(x-p[0], y-p[1]) < r for p, r in spots)
        planner.masks[n].close(shut)
        m = planner.masks[n]
        for j, row in enumerate(planner.empty[n]):
            for i, v in enumerate(row):
                if v and shut(m.x+i+.5, m.y+j+.5):
                    row[i] = 0
        out[n] = walk
    return out


def leftover(planner, kept, walks):
    """{block number: kind} of the blocks between streets that got no house at all: a park, or a slope park where they are steep. The
    walks of the steep ones are added to "walks"."""
    if not planner.settings.get("lot_rise"):
        return {}
    build, book, out = {n: a for a in planner.settings["areas"] for n in a["plots"] if not a.get("roadside")}, rules(), {}
    filled = {r["plot"] for r in planner.lots}
    bare = planner.settings.get("bare", ())
    from city import inside
    for n in (*range(planner.closed), *sorted(planner.old)):
        ring = [p[:2] for p in planner.plots[n]]
        if n in kept or n in walks or n in filled or n not in build or size(ring) < 600 or any(inside(*p, ring) for p in bare):
            continue
        if size(ring) >= 2000 and grade(ring, planner.height, Frame(ring)) <= book["kinds"]["park"]["grade"]:
            out[n] = "park"
            continue
        out[n], walks[n] = "slope park", climb(planner.masks[n].free, planner.height, planner.street, ring) or (None, [])
    return out


def large(settings, sites=()):
    """The large buildings a region should have, as rows of its list of essential buildings. sites: the special places of its plan."""
    book, rows = rules()["large"], []
    blocks = {n: a for a in settings["areas"] if a.get("build", True) and not a.get("roadside") for n in a["plots"]}
    for service, r in book.items():
        if service == "about":
            continue
        at = [s["at"] for s in sites if s["type"] == r.get("site")]
        if "from_blocks" in r and len(blocks) >= r["from_blocks"]:
            at = [None]  # among the shops, wherever a block is large enough
        rows += [dict(service=service, model=None, name=service, at=p, alone=True) for p in at[:1]]
    return rows


def lay(planner, kinds, walks=None):
    """{block number: {"kind", "shapes", "trees"}} of the reserved blocks, with their things already standing."""
    from city import inside
    from pe_plots import move
    book, build = rules(), {n: a for a in planner.settings["areas"] for n in a["plots"]}
    out = {}
    for n, kind in kinds.items():
        ring, dice = [p[:2] for p in planner.plots[n]], Random(f"open {planner.settings['seed']} {n}")
        frame = Frame(ring)
        slope = grade(ring, planner.height, frame)
        look, flat = looks(planner, build[n]), slope < .05
        if kind == "airfield":
            look = {**look, **book["airfield"]["surfaces"]}
        elif kind == "car park" and not look["bays"] or kind != "car park" and not (look["path"] and look["paving"] and look["grass"]):
            print("no ground for a", kind, "in block", n)
            continue
        mine = [r for r in planner.lots if r["plot"] == n]
        def built(x, y):
            """Whether a building of this block stands here, with the ground it was levelled on."""
            from pe_house_plots import Plot
            return any(Plot(r).holds(x, y, more=2.) for r in mine)
        if kind == "airfield":
            shapes, things = airfield(frame, planner.masks[n].free, look)
        elif kind == "slope park":
            shapes, things = slope_park(walks[n], look, planner.height) if walks[n][0] else ([], [])
        else:
            shapes, things = car_park(ring, frame, look, dice, flat, book["bay"], built) if kind == "car park" else (park if kind == "park" else square)(ring, frame, look, dice, flat)
        put = Counter()
        for thing, x, y, turn in things:
            m, z = book["things"][thing], planner.height(x, y)
            if z is None or not inside(x, y, ring) or rim(ring, x, y) < 1 or built(x, y):
                continue
            if (hit := planner.street(x, y)) and hit[1] != "pave":  # an original street can reach into the outline of a block
                continue
            model = planner.models[str(m["model"])]
            if thing in ("pavilion", "fountain"):  # its foot reaches the lowest ground below it
                half = model["high"][0]
                z = min(q for q in (planner.height(x+a, y+b) for a in (-half, 0, half) for b in (-half, 0, half)) if q is not None)
            quad = None
            if thing == "hangar":
                go = move(turn, (0, 0), (x, y))
                quad = [go(p) for p in ((model["low"][0], model["low"][1]), (model["high"][0], model["low"][1]), (model["high"][0], model["high"][1]), (model["low"][0], model["high"][1]))]
                z = min(q for q in (planner.height(*p) for p in quad) if q is not None)
            planner.builder.put(dict(id=None, model=m["model"], name=m["name"], type="building" if quad else "street object", pos=(0, 0, 0), quat=(0, 0, 0, 1)), turn, move(turn, (0, 0), (x, y)), z-model["low"][2]-.03, n, None, None, quad)
            put[thing] += not planner.taken_back()
        hard = [s for s in shapes if s["texture"] != look["grass"]] if kind in GREEN else []
        lawns = [s["ring"] for s in shapes if s["texture"] == look["grass"]]
        spots = [t[1:3] for t in things]
        def shut(x, y):
            """Where no tree grows: on paving, in the crown room of a lamp or bench, and at the edge of a lawn."""
            if any(hypot(x-a, y-b) < 3 for a, b in spots):
                return True
            return any(holds(s["ring"], x, y, 2.) for s in hard) if kind in GREEN else not any(holds(r, x, y, -1.) for r in lawns)
        planner.masks[n].close(shut)
        if kind in (*GREEN, "airfield") and look.get("grass") and (build[n].get("build", True) or planner.settings.get("lot_rise")):  # in older cities the meadow of the terrain is the lawn of open land
            shapes.append(shape(frame.box(-frame.wide, frame.wide, -frame.deep, frame.deep), look["grass"]))
        out[n] = dict(kind=kind, shapes=shapes, trees=(book["kinds"].get(kind) or book[kind])["trees"])
        print(f"{kind} in block {n} at {frame.x:.0f},{frame.y:.0f}, {size(ring):.0f} square units, slope {slope:.2f}:", dict(put))
    return out
