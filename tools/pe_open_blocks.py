"""Parks, squares and car parks on the empty blocks inside a town, so that it isn't only houses and bare grass.

Owner's rule of 2026-12-29: a complete city has parks, parking and places to be, in proportion. config/open_blocks.json holds the
proportions, measured in the original cities. Paths, paving and bays are flat shapes that pe_yard_ground.py cuts into the finished
ground, so nothing floats or sinks; benches, lamps and trees stand on the same ground. reserve(planner) takes the blocks once the
services of the town stand and before its houses; lay(planner) builds them when all houses stand.
"""
from collections import Counter
from math import atan2, ceil, cos, hypot, pi, sin
from pathlib import Path
from random import Random
import json

BOOK = Path(__file__).resolve().parents[1]/"config/open_blocks.json"
WAY = 3.  # width of a park path
COURT = 26., 15.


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


def lay(planner, kinds):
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
        if kind == "car park" and not look["bays"] or kind != "car park" and not (look["path"] and look["paving"] and look["grass"]):
            print("no ground for a", kind, "in block", n)
            continue
        mine = [r for r in planner.lots if r["plot"] == n]
        def built(x, y):
            """Whether a building of this block stands here, with the ground it was levelled on."""
            from pe_house_plots import Plot
            return any(Plot(r).holds(x, y, more=2.) for r in mine)
        shapes, things = car_park(ring, frame, look, dice, flat, book["bay"], built) if kind == "car park" else (park if kind == "park" else square)(ring, frame, look, dice, flat)
        put = Counter()
        for thing, x, y, turn in things:
            m, z = book["things"][thing], planner.height(x, y)
            if z is None or not inside(x, y, ring) or rim(ring, x, y) < 1 or built(x, y):
                continue
            model = planner.models[str(m["model"])]
            if thing in ("pavilion", "fountain"):  # its foot reaches the lowest ground below it
                half = model["high"][0]
                z = min(q for q in (planner.height(x+a, y+b) for a in (-half, 0, half) for b in (-half, 0, half)) if q is not None)
            planner.builder.put(dict(id=None, model=m["model"], name=m["name"], type="street object", pos=(0, 0, 0), quat=(0, 0, 0, 1)), turn, move(turn, (0, 0), (x, y)), z-model["low"][2]-.03, n, None)
            put[thing] += not planner.taken_back()
        hard = [s for s in shapes if s["texture"] != look["grass"]] if kind == "park" else []
        lawns = [s["ring"] for s in shapes if s["texture"] == look["grass"]]
        spots = [t[1:3] for t in things]
        def shut(x, y):
            """Where no tree grows: on paving, in the crown room of a lamp or bench, and at the edge of a lawn."""
            if any(hypot(x-a, y-b) < 3 for a, b in spots):
                return True
            return any(holds(s["ring"], x, y, 2.) for s in hard) if kind == "park" else not any(holds(r, x, y, -1.) for r in lawns)
        planner.masks[n].close(shut)
        if kind == "park" and build[n].get("build", True):  # elsewhere the meadow of the terrain is its lawn
            shapes.append(shape(frame.box(-frame.wide, frame.wide, -frame.deep, frame.deep), look["grass"]))
        out[n] = dict(kind=kind, shapes=shapes, trees=book["kinds"][kind]["trees"])
        print(f"{kind} in block {n} at {frame.x:.0f},{frame.y:.0f}, {size(ring):.0f} square units, slope {slope:.2f}:", dict(put))
    return out
