"""Plots between built streets, room on them, and standing original buildings on our ground. Used by pe_neighbourhood_plan.py."""
from collections import defaultdict
from math import atan2, ceil, cos, floor, hypot, pi, sin

LAMP, LAMP_BASE, LAMP_STEP = (1297, "lamppost1"), 3.39, 27.
GAP = .6  # free space kept to the pavement and between buildings of different origin


# ---- plots ----
def area(ring):
    return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(ring, ring[1:]+ring[:1]))/2


def rings(rim):
    """Closed outlines of a road network's edge."""
    after, out = defaultdict(list), []
    for a, b in rim:
        after[a].append(b)
    while after:
        start = min(after)
        ring, here, came = [], start, None
        while True:
            to = after[here]
            if came and len(to) > 1:  # outlines that touch: keep to this one
                to.sort(key=lambda q: (atan2(q[1]-here[1], q[0]-here[0])-atan2(-came[1], -came[0])) % (2*pi))
            q = to.pop(0)
            if not to:
                del after[here]
            ring.append(here)
            came, here = (q[0]-here[0], q[1]-here[1]), q
            if here == start:
                break
        out.append(ring)
    return out


class Mask:
    """The free places of a plot, one square unit each."""
    def __init__(self, ring):
        self.x, self.y = floor(min(p[0] for p in ring)), floor(min(p[1] for p in ring))
        self.w, self.h = ceil(max(p[0] for p in ring))-self.x, ceil(max(p[1] for p in ring))-self.y
        self.rows = [bytearray(self.w) for _ in range(self.h)]
        for j in range(self.h):
            y, cuts = self.y+j+.5, []
            for a, b in zip(ring, ring[1:]+ring[:1]):
                if (a[1] > y) != (b[1] > y):
                    cuts.append(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]))
            cuts.sort()
            for a, b in zip(cuts[::2], cuts[1::2]):
                for i in range(max(0, ceil(a-self.x-.5)), min(self.w, ceil(b-self.x-.5))):
                    self.rows[j][i] = 1
        self.land = sum(map(sum, self.rows))

    def close(self, blocked):
        """Take out every place for which blocked(x, y) is true."""
        for j, row in enumerate(self.rows):
            for i, v in enumerate(row):
                if v and blocked(self.x+i+.5, self.y+j+.5):
                    row[i] = 0
        self.land = sum(map(sum, self.rows))

    def free(self, x, y):
        i, j = floor(x-self.x), floor(y-self.y)
        return 0 <= i < self.w and 0 <= j < self.h and self.rows[j][i] == 1

    def take(self, quad, grow=GAP):
        for x, y in samples(quad, 1., grow):
            i, j = floor(x-self.x), floor(y-self.y)
            if 0 <= i < self.w and 0 <= j < self.h:
                self.rows[j][i] = 0


def samples(quad, step, grow=0.):
    """Points over a rectangle given by four corners, its edges included."""
    (ax, ay), (bx, by), _, (dx, dy) = quad
    w, d = hypot(bx-ax, by-ay) or .01, hypot(dx-ax, dy-ay) or .01
    ux, uy, vx, vy = (bx-ax)/w, (by-ay)/w, (dx-ax)/d, (dy-ay)/d
    n, m = max(1, ceil((w+2*grow)/step)), max(1, ceil((d+2*grow)/step))
    for i in range(n+1):
        s = -grow+(w+2*grow)*i/n
        for j in range(m+1):
            t = -grow+(d+2*grow)*j/m
            yield ax+ux*s+vx*t, ay+uy*s+vy*t


def edge(quad, step=3., grow=0.):
    cx, cy = sum(p[0] for p in quad)/4, sum(p[1] for p in quad)/4
    for a, b in zip(quad, quad[1:]+quad[:1]):
        n = max(1, ceil(hypot(b[0]-a[0], b[1]-a[1])/step))
        for k in range(n):
            x, y = a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n
            d = hypot(x-cx, y-cy) or 1
            yield x+(x-cx)/d*grow, y+(y-cy)/d*grow


def size(quad):
    return hypot(quad[1][0]-quad[0][0], quad[1][1]-quad[0][1])*hypot(quad[3][0]-quad[0][0], quad[3][1]-quad[0][1])


def fits(mask, quad):
    x, y = sum(p[0] for p in quad)/4, sum(p[1] for p in quad)/4
    return mask.free(x, y) and all(mask.free(*p) for p in edge(quad, 3., GAP))


def apart(a, b):
    """Whether two rectangles are separate."""
    for q in (a, b):
        for (ax, ay), (bx, by) in zip(q, q[1:]+q[:1]):
            nx, ny = by-ay, ax-bx
            one, two = [nx*x+ny*y for x, y in a], [nx*x+ny*y for x, y in b]
            if max(one) <= min(two)+.05*hypot(nx, ny) or max(two) <= min(one)+.05*hypot(nx, ny):
                return True
    return False


def move(turn, a, b):
    """The rigid move that turns by `turn` and takes place a to place b."""
    c, s = cos(turn), sin(turn)
    return lambda p: (b[0]+(p[0]-a[0])*c-(p[1]-a[1])*s, b[1]+(p[0]-a[0])*s+(p[1]-a[1])*c)


class Builder:
    def __init__(self, height):
        self.height, self.rows = height, []

    def ground(self, points):
        return [z for z in (self.height(x, y) for x, y in points) if z is not None]

    def house(self, h, turn, go, plot, source, lift=None):
        """Stand a building with its parts on the ground. Returns False where the ground is too uneven."""
        quad = [go(p) for p in h["ring"]]
        if lift is not None:
            for n, p in enumerate((h, *h["parts"])):
                self.put(p, turn, go, p["pos"][2]+lift, plot, source, h["id"] if n else None, quad if not n else None)
            return True
        under = self.ground(samples(quad, 4.))
        if not under or max(under)-min(under) > 1.4:
            return False
        base = h["pos"][2]+h["low"]
        foot = max(h["level"], base)  # foundations stay below ground
        lift = min(under)+.3*(max(under)-min(under))-foot
        if h["type"] == "building with ground":  # its own yard must lie on ours, not under it
            if max(under)-min(under) > 1.4:
                return False
            lift = min(under)+min(.55, .7*(max(under)-min(under))+.03)-h["level"]
        for n, p in enumerate((h, *h["parts"])):
            self.put(p, turn, go, p["pos"][2]+lift, plot, source, h["id"] if n else None, quad if not n else None)
        return True

    def put(self, p, turn, go, z, plot, source, part_of=None, quad=None):
        x, y, _, w = p["quat"][0], p["quat"][1], p["quat"][2], p["quat"][3]
        c, s = cos(turn/2), sin(turn/2)
        qz = p["quat"][2]
        quat = (x*c-y*s, y*c+x*s, qz*c+w*s, w*c-qz*s)
        at = go(p["pos"])
        self.rows.append(dict(source=p["id"], model=p["model"], name=p["name"], type=p["type"], at=[round(at[0], 3), round(at[1], 3), round(z, 3)], quat=[round(q, 6) for q in quat],
                              plot=plot, block=source, part_of=part_of, quad=quad and [[round(v, 2) for v in q] for q in quad]))


def lamps(roads, street, builder, taken=lambda x, y: None):
    """Kerb lamps on alternating sides, their arm (the model's -x side) over the road. They move along the kerb or stay away where a place is taken."""
    from pe_road_net import at
    for name, e in sorted(roads["edges"].items()):
        if e["type"] not in ("street", "highway"):
            continue
        line, (a, *_, b) = [tuple(map(float, p[:2])) for p in e["points"]], map(float, e["s"])
        count = max(1, round((b-a-6)/LAMP_STEP))
        for k in range(count):
            first = 1 if k % 2 else -1
            for side, along in ((q, d) for q in (first, -first) for d in (0, 2, -2, 4, -4, 6, -6)):  # a highway carriageway has a pavement on one side only
                (x, y), (dx, dy) = at(line, min(max(a+(b-a)*(k+.5)/count+along, a), b))
                px, py = x-dy*side*5.7, y+dx*side*5.7
                hit = street(px, py)
                if hit and hit[1] == "pave" and not taken(px, py):
                    turn = atan2(py-y, px-x)
                    lamp = dict(id=None, model=LAMP[0], name=LAMP[1], type="street object", pos=(0, 0, 0), quat=(0, 0, 0, 1))
                    builder.put(lamp, turn, move(turn, (0, 0), (px, py)), hit[0]+LAMP_BASE-.05, None, None)
                    break
