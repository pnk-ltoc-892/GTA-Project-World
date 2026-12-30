"""Takes planned lines out of the layout that lead nowhere, and cuts the rest back to their last junction (the owner, 2026-12-30).

A line leads nowhere when one of its ends meets no other road, building or special place. That happens where a neighbouring region was
removed, and at tracks that end in open land. What hangs on such a line goes with it, step by step, until every end that is left meets
something. Roads that stand in the game count for this too: closing a gap in front of an old dead end helps nobody. They are only
listed, never taken away. Railways are looked at by themselves.

tools/pe_latest_map.py uses trim() for the map viewer and the pause menu.
"""
from collections import defaultdict
from math import floor, hypot

RAIL, RUNWAY, HIGHWAY = 6, 2, 0
ADDED = [(4, "OR-VCNORTH", [(14337, -5757), (14357, -5843), (14378, -5920), (14397, -5991)])]  # a bridge: without it no road reaches Vice City
MEET, WIDE = 45., 60.  # two ends within this distance meet; a highway's middle line lies further from its ramps
# highways that only led to a city that was removed; seen on the draft of 2026-12-30. They come back with that city (later/README.md)
LEFT = {"09a-west-city/hw1", "09b-northern-towns/hw1", "09b-northern-towns/hw33", "09b-northern-towns/hw36", "07-basin-port-shore/hw4", "06-central-city/hw25", "06-central-city/hw26",
        "RW-4X5E0", "RW-VCJWD", "RW-K8DXF", "RW-ZWCES", "RW-G0ZA6", "RW-3GHC6", "RW-H9GBG", "RW-R8VFV",  # strips under 160 long inside towns: too short for any aeroplane
        "CR-J3DQ0", "TR-7PQW4", "CR-N0WC5", "CR-PMSNN"}  # short pieces on which a house of the design stands
HOME, PLACE = 95., 260.  # a building or special place this near is a reason for a road to end


class Near:
    def __init__(self, size):
        self.size, self.at = size, defaultdict(list)

    def add(self, x, y, what):
        self.at[floor(x/self.size), floor(y/self.size)].append((x, y, what))

    def find(self, x, y, reach):
        i, j, n = floor(x/self.size), floor(y/self.size), 1+int(reach//self.size)
        return [w for a in range(i-n, i+n+1) for b in range(j-n, j+n+1) for u, v, w in self.at.get((a, b), ()) if hypot(u-x, v-y) <= reach]


def long(p):
    return sum(hypot(c-a, d-b) for (a, b), (c, d) in zip(p, p[1:]))


def cut(p, ends, reach):
    """A line in pieces, cut where the end of another line comes near it."""
    best, done = {}, 0.  # {end: (how near, how far along, place)}
    total = long(p)
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        d = hypot(bx-ax, by-ay)
        n = max(1, round(d/20))
        for k in range(n+1):
            q = (ax+(bx-ax)*k/n, ay+(by-ay)*k/n)
            for e in ends.find(*q, reach):
                far = hypot(e[0]-q[0], e[1]-q[1])
                if far < best.get(e, (1e9,))[0]:
                    best[e] = (far, done+d*k/n, q)
        done += d
    stops = []
    for far, s, q in sorted(best.values(), key=lambda v: v[1]):
        if reach < s < total-reach and (not stops or s-stops[-1][0] > reach):
            stops.append((s, q))
    out, now, done = [], [p[0]], 0.
    for a, b in zip(p, p[1:]):
        d = hypot(b[0]-a[0], b[1]-a[1])
        while stops and stops[0][0] <= done+d:
            q = stops.pop(0)[1]
            out.append(now+[q])
            now = [q]
        now.append(b)
        done += d
    return out+[now]


def crossings(lines):
    """Where a planned road crosses another road on the level: a junction, though no line ends there. Highways pass over or under."""
    level = [(n, p, planned is not None) for n, (kind, _, p, planned) in enumerate(lines) if kind in (3, 4, 5)]
    cells = defaultdict(set)
    for n, p, _ in level:
        for a, b in zip(p, p[1:]):
            for i in range(floor(min(a[0], b[0])/100), floor(max(a[0], b[0])/100)+1):
                for j in range(floor(min(a[1], b[1])/100), floor(max(a[1], b[1])/100)+1):
                    cells[i, j].add((n, tuple(a), tuple(b)))
    new, out = {n for n, _, planned in level if planned}, set()
    for part in cells.values():
        for n, a, b in part:
            if n in new:
                for m, c, d in part:
                    if m != n:
                        ux, uy, vx, vy = b[0]-a[0], b[1]-a[1], d[0]-c[0], d[1]-c[1]
                        turn = ux*vy-uy*vx
                        if turn:
                            s, r = ((c[0]-a[0])*vy-(c[1]-a[1])*vx)/turn, ((c[0]-a[0])*uy-(c[1]-a[1])*ux)/turn
                            if 0 <= s <= 1 and 0 <= r <= 1:
                                out.add((round(a[0]+s*ux, 1), round(a[1]+s*uy, 1)))
    return out


def trim(stand, build, homes, places, later=()):
    """(planned lines that stay, planned lines that go, standing lines that lead nowhere, the network each place hangs on).

    stand: [kind, name, points]; build: [kind, name, points, region]; homes and places: (x, y); later: the removed regions."""
    keep, gone, dead, nets = [], [q for q in build if q[1] in LEFT and q[3] not in later], [], {}
    build = [q for q in build if q[3] not in later and q[1] not in LEFT]
    reasons = Near(100)
    for x, y in homes:
        reasons.add(x, y, HOME)
    for x, y in places:
        reasons.add(x, y, PLACE)
    for rail in (False, True):
        lines = [(q[0], q[1], q[2], None) for q in stand if (q[0] == RAIL) == rail and len(q[2]) > 1]+[tuple(q) for q in build if (q[0] == RAIL) == rail]
        ends = Near(50)
        for _, _, p, _ in lines:
            ends.add(*p[0], tuple(p[0]))
            ends.add(*p[-1], tuple(p[-1]))
        for q in crossings(lines):
            ends.add(*q, q)
        edges = [(kind, name, q, region) for kind, name, p, region in lines for q in (cut(p, ends, WIDE if kind == HIGHWAY else MEET) if kind != RUNWAY else [p])]
        tips, root = Near(50), list(range(2*len(edges)))

        def top(a):
            while root[a] != a:
                root[a] = root[root[a]]
                a = root[a]
            return a
        for n, (kind, _, p, _) in enumerate(edges):
            for side in (0, 1):
                tips.add(*p[-side], (2*n+side, kind))
        for n, (kind, _, p, _) in enumerate(edges):
            for side in (0, 1):
                for m, other in tips.find(*p[-side], WIDE):
                    if m//2 != n and hypot(edges[m//2][2][-(m % 2)][0]-p[-side][0], edges[m//2][2][-(m % 2)][1]-p[-side][1]) <= (WIDE if HIGHWAY in (kind, other) else MEET):
                        root[top(2*n+side)] = top(m)
        node, at = [(top(2*n), top(2*n+1)) for n in range(len(edges))], defaultdict(set)
        good = set()
        for n, (a, b) in enumerate(node):
            for v, q in ((a, edges[n][2][0]), (b, edges[n][2][-1])):
                at[v].add(n)
                if any(hypot(x-q[0], y-q[1]) <= r for i in range(-3, 4) for j in range(-3, 4) for x, y, r in reasons.at.get((floor(q[0]/100)+i, floor(q[1]/100)+j), ())):
                    good.add(v)
        alive, todo = set(range(len(edges))), list(at)
        while todo:
            v = todo.pop()
            left = at[v] & alive
            if len(left) != 1 or v in good:
                continue
            n = next(iter(left))
            if edges[n][0] == RUNWAY or node[n][0] == node[n][1]:
                continue
            alive.discard(n)
            todo += [w for w in node[n] if w != v]
        group = list(range(len(root)))  # which edges hang together

        def head(a):
            while group[a] != a:
                group[a] = group[group[a]]
                a = group[a]
            return a
        for n in alive:
            group[head(node[n][0])] = head(node[n][1])
        size, stands = defaultdict(float), set()
        for n in alive:
            g = head(node[n][0])
            size[g] += long(edges[n][2])
            if edges[n][3] is None:
                stands.add(g)
        for n, e in enumerate(edges):
            g = head(node[n][0])
            if e[3] is None:
                if n not in alive:
                    dead.append(list(e[:3]))
            elif n in alive and (g in stands or e[0] == RUNWAY):
                keep.append(list(e))
            else:
                gone.append(list(e))
        if not rail:
            nets = dict(size=dict(size), edges=[(e[2], head(node[n][0])) for n, e in enumerate(edges) if n in alive])
    return keep, gone, dead, nets
