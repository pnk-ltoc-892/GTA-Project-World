"""The plot of a house: its bounds, its shaped ground, its path, drive and fence. Everything is planned for the place where
the house stands; nothing of it is copied from around the original house.

A plot is a rectangle in the frame of its street front: u runs along the street, v from the pavement to the back.
The house stands on a pad. From the pad the ground runs evenly to our terrain at the plot's edge.
"""
from math import cos, hypot, sin

STEP = .5
CELL = 2.5  # longest side of a piece of shaped ground
SHORT = 4.  # a fence run shorter than this looks like a leftover
WALL = 1.  # highest retaining wall beside or behind a house
WIDE, STREET_WALL = 34., .85  # in a hilly city: a building wider than this may have a wall this high at the street
FACES = 10  # triangles of one fence piece: two sides, top, two ends
THICK = {"wall": .3, "hedge": .8, "boards": .12}


PLATE = .05  # a plot on the original's own land lies this much above it


class Plot:
    def __init__(self, lot):
        self.lot, (self.x, self.y) = lot, lot["front"]
        self.c, self.s = cos(lot["out"]), sin(lot["out"])
        self.rect, self.pad, self.top = lot.get("rect"), lot["pad"], lot["top"]

    def local(self, x, y):
        dx, dy = x-self.x, y-self.y
        return -dx*self.s+dy*self.c, -(dx*self.c+dy*self.s)

    def world(self, u, v):
        return self.x-self.s*u-self.c*v, self.y+self.c*u-self.s*v

    def corners(self, rect=None):
        a, b, c, d = rect or self.rect
        return [self.world(*p) for p in ((a, c), (b, c), (b, d), (a, d))]

    def holds(self, x, y, rect=None, more=0.):
        (u, v), (a, b, c, d) = self.local(x, y), rect or self.rect
        return a-more <= u <= b+more and c-more <= v <= d+more

    def share(self, u, v):
        """1 on the pad, falling evenly to 0 at the plot's edge."""
        a, b, c, d = self.pad
        p, q, r, s = self.rect
        worst = 0.
        for past, room in ((a-u, a-p), (u-b, q-b), (c-v, c-r), (v-d, s-d)):
            if past > 1e-6 and room > .3:
                worst = max(worst, min(1., past/room))
        return 1-worst

    def height(self, x, y, land):
        """Finished height at a place of the plot, where the terrain has the height `land`.

        A plot on the original's own land ("over") is a plate on top of it: that ground stays, so the plate never goes below it."""
        k = self.share(*self.local(x, y))
        z = land+k*(self.top[0]*x+self.top[1]*y+self.top[2]-land)
        return max(z, land+PLATE) if self.lot.get("over") else z


def grow(plots, free, apart, side=8., back=14.):
    """Give every plot of a block its bounds: all grow step by step until they meet a neighbour, a street or the limit."""
    for p in plots:
        a, b, c, d = p.lot["house"]
        p.rect = [a, b, c, d]
    limit = {id(p): (p.lot["house"][0]-side, p.lot["house"][1]+side, min(0., p.lot["house"][2]), p.lot["house"][3]+back) for p in plots}
    going = [(p, k) for p in plots for k in (2, 0, 1, 3)]  # the front first
    while going:
        still = []
        for p, k in going:
            now, end = p.rect[k], limit[id(p)][k]
            if abs(end-now) < 1e-6:
                continue
            new = max(end, now-STEP) if k in (0, 2) else min(end, now+STEP)
            rect = list(p.rect)
            rect[k] = new
            a, b, c, d = rect
            n = int(max(b-a, d-c))+2
            e = .1 if k in (0, 2) else -.1  # an edge may lie on the block's own outline
            line = [(new+e, c+.1+(d-c-.2)*i/n) if k < 2 else (a+.1+(b-a-.2)*i/n, new+e) for i in range(n+1)]
            quad = p.corners(rect)
            if all(free(*p.world(*q)) for q in line) and all(q is p or apart(quad, q.corners()) for q in plots):
                p.rect = rect
                still.append((p, k))
        going = still
    for p in plots:
        p.lot["rect"] = [round(v, 3) for v in p.rect]
        p.rect = p.lot["rect"]


def steep(p, height, wall=WALL):
    """The worst (rise, run) between pad and plot edge that is neither a gentle slope nor a low garden wall, or None. No wall at the street.

    wall: the highest retaining wall; a hilly city has higher ones (setting "wall_height"), and there a wide building may have a low one at the street."""
    front = STREET_WALL if wall > WALL and p.pad[1]-p.pad[0] > WIDE else .4
    a, b, c, d = p.pad
    r, worst = p.rect, None
    for k, room in enumerate((a-r[0], r[1]-b, c-r[2], r[3]-d)):
        n = 6
        for i in range(n+1):
            q = (r[k], r[2]+(r[3]-r[2])*i/n) if k < 2 else (r[0]+(r[1]-r[0])*i/n, r[k])
            x, y = p.world(*q)
            z = height(x, y)
            if z is None:
                continue
            rise = abs(p.top[0]*x+p.top[1]*y+p.top[2]-z)
            if rise > (front if k == 2 else wall) and rise > max(room, 0) and (worst is None or rise > worst[0]):
                worst = round(rise, 2), round(room, 2)
    return worst


def arrange(p, style, door, small, dice, meets=lambda x, y: True):
    """Path and drive of a plot, as rectangles from the front edge to the house. Only where they meet the pavement."""
    lot, (a, b, c, d), (r0, r1, r2, r3) = p.lot, p.lot["house"], p.rect
    lot["path"] = lot["drive"] = None
    if style.get("paved") or c-r2 < 1.5:
        return
    for g in small:  # a drive to the garage, where nothing stands in between
        if g[2] > r2+3 and (g[1] < a+.6 or g[0] > b-.6):
            mid, half = (g[0]+g[1])/2, min(2.4, (g[1]-g[0])/2-.2)
            if half > 1.1 and mid-half > r0+.4 and mid+half < r1-.4:
                lot["drive"] = [mid-half, mid+half, r2, g[2]+.3]
                break
    if not lot["drive"] and not small and dice.random() < style["drive"]:
        room = max((a-r0, r0+.5, a-.4), (r1-b, b+.4, r1-.5))
        if room[0] > 3.8:
            mid = (room[1]+room[2])/2
            lot["drive"] = [mid-1.5, mid+1.5, r2, min(d, c+7)]
    u = min(max(door, a+.9), b-.9)
    if not style.get("no_path") and (not lot["drive"] or not lot["drive"][0]-.9 < u < lot["drive"][1]+.9):
        lot["path"] = [u-.8, u+.8, r2, c+.1]
    for name in ("path", "drive"):
        r = lot[name]
        if r and not any(meets(*p.world((r[0]+r[1])/2, r2-k)) for k in (.3, 1, 2, 3)):
            lot[name] = None


def fence(p, style, dice, houses, free, stand):
    """Fence pieces of a plot: dicts with two ends (u, v) and a kind. Only where there is room; never doubled beside a neighbour."""
    lot, (a, b, c, d), (r0, r1, r2, r3) = p.lot, p.lot["house"], p.rect
    lot["fence"] = []
    if style.get("paved") or not style.get("fences"):
        return
    gaps = sorted((g[0]-.25, g[1]+.25) for g in (lot["path"], lot["drive"]) if g)
    ahead = c-r2 > 3 and dice.random() < style["front"]
    start = r2+.4 if ahead else c+.5
    low, tall = dice.choice(style["fences"]["front"]), dice.choice(style["fences"]["back"])
    lines = []
    if ahead:
        at = r0+.4
        for g0, g1 in [*gaps, (r1-.4, r1-.4)]:
            if g0-at > .6:
                lines.append((low, (at, r2+.4), (g0, r2+.4)))
            at = max(at, g1)
    if dice.random() < style["side"]:
        for u, room in ((r0+.4, a-r0), (r1-.4, r1-b)):
            if room > 1.2:
                if ahead and c-start > 1:
                    lines.append((low, (u, start), (u, c)))
                if r3-.4-max(start, c) > 1:
                    lines.append((tall, (u, max(start, c)), (u, r3-.4)))
    if r3-d > 1.2 and dice.random() < style["back"]:
        lines.append((tall, (r0+.4, r3-.4), (r1-.4, r3-.4)))
    for kind, one, two in lines:
        long = hypot(two[0]-one[0], two[1]-one[1])
        n = max(1, round(long/2))
        ends = [tuple(one[i]+(two[i]-one[i])*k/n for i in (0, 1)) for k in range(n+1)]
        mids = [p.world((e[0]+f[0])/2, (e[1]+f[1])/2) for e, f in zip(ends, ends[1:])]
        shared = sum(any(hypot(x-i, y-j) < 1.6 and q is not p for i, j, q in stand) for x, y in mids)
        if shared*2 > n:
            continue  # this border has the neighbour's fence: one border, one fence
        good = [free(*p.world(*e)) and free(*p.world(*f)) and not any(h.holds(x, y, r, .6) for h, r in houses) for e, f, (x, y) in zip(ends, ends[1:], mids)]
        runs = "".join(".#"[g] for g in good).split(".")
        size = max(map(len, runs))  # the longest unbroken part, never scattered pieces
        first = "".join(".#"[g] for g in good).find("#"*size)
        for k in range(first, first+size):
            lot["fence"].append(dict(kind=kind, ends=[[round(v, 3) for v in ends[k]], [round(v, 3) for v in ends[k+1]]], along=round(long*k/n, 3)))
    for run in loose_runs(lot["fence"]):
        lot["fence"] = [f for f in lot["fence"] if f not in run]
    stand += [(*p.world((a[0]+b[0])/2, (a[1]+b[1])/2), p) for a, b in (f["ends"] for f in lot["fence"])]


def loose_runs(pieces):
    """Connected runs of a fence that are too short to be a fence."""
    left, out = list(pieces), []
    while left:
        run = [left.pop()]
        for f in run:
            touching = [g for g in left if min(hypot(a[0]-b[0], a[1]-b[1]) for a in f["ends"] for b in g["ends"]) < .7]
            run += touching
            left = [g for g in left if g not in touching]
        if sum(hypot(a[0]-b[0], a[1]-b[1]) for a, b in (f["ends"] for f in run)) < SHORT:
            out.append(run)
    return out


def cuts(p):
    """Lines across the plot at which its ground changes slope or surface: (u values, v values)."""
    lot, out = p.lot, []
    for i, j in ((0, 1), (2, 3)):
        marks = {p.rect[i], p.rect[j], *(min(max(q, p.rect[i]), p.rect[j]) for r in (p.pad, lot["path"], lot["drive"]) if r for q in (r[i], r[j]))}
        marks = sorted(marks)
        fine = []
        for a, b in zip(marks, marks[1:]):
            n = max(1, round((b-a)/CELL))
            fine += [a+(b-a)*k/n for k in range(n)]
        out.append(fine[1:])
    return out


def cover(p, u, v):
    """What lies at a place of the plot: drive, path, apron or lawn."""
    lot = p.lot
    for name in ("drive", "path"):
        r = lot[name]
        if r and r[0] < u < r[1] and r[2] < v < r[3]:
            return name
    a, b, c, d = p.pad
    return "apron" if a < u < b and c < v < d else "lawn"


def fence_faces(p, looks, ground):
    """Upright and top faces of a plot's fence: rows of (three points, three uv, look)."""
    out = []
    for piece in p.lot["fence"]:
        look = looks[piece["kind"]]
        (a, b), t = piece["ends"], THICK[look["shape"]]/2
        long = hypot(b[0]-a[0], b[1]-a[1])
        nu, nv = (b[1]-a[1])/long*t, -(b[0]-a[0])/long*t
        z = [ground(*p.world(*q)) for q in (a, b)]
        if None in z:
            continue
        s0, s1 = piece["along"]/look["repeat"], (piece["along"]+long)/look["repeat"]
        low, high = look["v"]
        deep = low+(low-high)*.3/look["height"]
        point = lambda e, side, up: (*p.world(e[0]+side*nu, e[1]+side*nv), z[0 if e is a else 1]+(look["height"] if up else -.3))
        def flat(q, uv):
            for i, j, k in ((0, 1, 2), (0, 2, 3)):
                out.append(((q[i], q[j], q[k]), (uv[i], uv[j], uv[k]), look))
        flat([point(a, 1, 0), point(b, 1, 0), point(b, 1, 1), point(a, 1, 1)], [(s0, deep), (s1, deep), (s1, high), (s0, high)])
        flat([point(b, -1, 0), point(a, -1, 0), point(a, -1, 1), point(b, -1, 1)], [(s1, deep), (s0, deep), (s0, high), (s1, high)])
        w = 2*t/look["repeat"]
        flat([point(a, 1, 1), point(b, 1, 1), point(b, -1, 1), point(a, -1, 1)], [(s0, high+.05), (s1, high+.05), (s1, high+.05+w), (s0, high+.05+w)])
        for e, f in ((a, 1), (b, -1)):  # the ends
            flat([point(e, -f, 0), point(e, f, 0), point(e, f, 1), point(e, -f, 1)], [(0, deep), (w, deep), (w, high), (0, high)])
    return out
