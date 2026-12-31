"""Traffic points for raised highways (pe_highway.py), used by pe_paths.py.

A wide highway gets one line of points for each direction, driven on the right. Ramps are one-way: their direction follows
from the side of the highway they leave. Roads go both ways. Ends join what the settings name, a street of the same area,
or the nearest original point.

The original data has points along highways the game never built, in the air and over water. unbuilt() finds them inside
the outlines given in config/paths.json. They are cut off from the real roads, sunk far below the ground and get no
traffic of their own. They keep the links between themselves: no original driving point is without a link.
"""
from math import hypot
from struct import pack_into, unpack_from

DEEP = -300.
SPACE, AWAY, REACH = 16., 8., 40.  # between points; a ramp joins this far on; most to an original point
NEAR = 8.  # a street that starts this close to our end is joined to it
MEET = 14.  # ends of two regions closer than this are one highway
SIDE = 7.5  # middle of a direction from the middle of a wide highway


def inside(x, y, ring):
    hit = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:]+ring[:1]):
        if (ay > y) != (by > y) and x < ax+(bx-ax)*(y-ay)/(by-ay):
            hit = not hit
    return hit


def unbuilt(old, outlines):
    """Original driving points inside the outlines. old: {address: (x, y, z, vehicle)}"""
    return {k for k, (x, y, z, car) in old.items() if car and z < 60 and any(inside(x, y, r["ring"]) for r in outlines)}


def cut(tiles, gone):
    """Take away every link between some points and all others, and put those points out of use. Returns the cut pairs of addresses."""
    pairs = set()
    for t, tile in tiles.items():
        for n, row in enumerate(tile.links):
            away = [k for k in row if ((t, n) in gone) != (tuple(k[:2]) in gone)]
            if away:
                pairs |= {((t, n), tuple(k[:2])) for k in away}
                row[:] = [k for k in row if k not in away]
            if (t, n) in gone:
                if not row:
                    raise ValueError(f"The unbuilt point {t}, {n} would stand alone")
                tile.nodes[n] = sunk(tile.nodes[n])
    return pairs


def sunk(raw):
    """A point far below the ground where no traffic starts."""
    raw = bytearray(raw)
    pack_into("<H", raw, 12, round(DEEP*8) & 65535)
    pack_into("<i", raw, 36, round(DEEP*8))
    pack_into("<I", raw, 24, unpack_from("<I", raw, 24)[0] & ~0xF0000)
    return bytes(raw)


class Chain:
    """Points of one direction, or of a two-way road, in driving order."""
    def __init__(self, keys, rows, ways):
        self.keys, self.rows, self.ways = keys, rows, ways  # rows: (x, y, z, direction)

    def nearest(self, x, y):
        return min(range(len(self.rows)), key=lambda k: hypot(self.rows[k][0]-x, self.rows[k][1]-y))


def sampled(line, offset=0., back=False):
    """(x, y, z, (dx, dy)) about every SPACE along a line, beside its middle; back: driven from end to start."""
    pts, s = line["points"], [0.]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1]+hypot(b[0]-a[0], b[1]-a[1]))
    n, out = max(1, round(s[-1]/SPACE)), []
    for k in range(n+1):
        d = s[-1]*k/n
        i = min(range(len(s)), key=lambda i: abs(s[i]-d))
        (x, y, z), (u, v), size = pts[i], line["dirs"][i], line["halves"][i]/line["half"]
        o = offset*size
        out.append((x-v*o, y+u*o, z, (-u, -v) if back else (u, v)))
    return out[::-1] if back else out


def network(lines, rows, nodes, old, open_=None):
    """(points, links) in the form of pe_paths.network. lines: from highway.pickle; rows: the settings of each line;
    nodes: {name of a street end: (x, y)}; old: original points that may be joined."""
    points, links, chains, same, known = {}, [], {}, {}, set()
    real = lambda k: same.get(k, k)

    def chain(name, line, offset, back, ways):
        found = sampled(line, offset, back)
        keys = [("car", "raised", name, back, k) for k in range(len(found))]
        points.update({k: (*r[:3], True, 0) for k, r in zip(keys, found)})
        return Chain(keys, found, ways)

    def link(a, b, there, back):
        a, b = real(a), real(b)
        if a != b and frozenset((a, b)) not in known:
            known.add(frozenset((a, b)))
            links.append((a, b, there, back))

    def merge(a, b):
        """Two points at one place become one."""
        points.pop(a, None)
        same[a] = b

    for name, line in sorted(lines.items(), key=lambda t: t[1]["kind"] == "ramp"):  # ramps need the highways they join
        if line["kind"] == "twin":
            chains[name] = [chain(name, line, -SIDE, False, (2, 0)), chain(name, line, SIDE, True, (2, 0))]
        elif line["kind"] == "ramp":
            chains[name] = [ramp(chain, chains, name, line, rows[name])]
        else:
            chains[name] = [chain(name, line, 0., False, (1, 1))]
    for name, line in lines.items():
        if line["kind"] == "ramp":
            here = chains[name][0]
            for key, end in (("beside_from", 0), ("beside_to", -1), ("to", -1)):
                other = rows[name].get(key)
                if other is None:
                    continue
                if key == "to":  # ends square on the highway's edge: turns both ways, over the flat middle strip
                    x, y = line["points"][end][:2]
                    arrives = hypot(here.rows[-1][0]-x, here.rows[-1][1]-y) < 1
                    for c in chains[other]:
                        k = c.keys[c.nearest(x, y)]
                        link(here.keys[-1], k, 1, 0) if arrives else link(k, here.keys[0], 1, 0)
                    continue
                x, y = line["points"][end][:2]
                entry = hypot(here.rows[0][0]-x, here.rows[0][1]-y) < 1
                x, y, _, (u, v) = here.rows[0 if entry else -1]
                side = min(chains[other], key=lambda c: hypot(c.rows[c.nearest(x, y)][0]-x, c.rows[c.nearest(x, y)][1]-y))
                along = [((r[0]-x)*u+(r[1]-y)*v, k) for k, r in enumerate(side.rows) if hypot(r[0]-x, r[1]-y) < 60]
                spots = [(-a, k) for a, k in along if a < -AWAY] if entry else [(a, k) for a, k in along if a > AWAY]
                if not spots:  # the highway ends beside the slip road: its last point on that side
                    spots = [min((a if entry else -a, k) for a, k in along)]
                    print(f"{name}: joins at the end of its highway")
                at = side.keys[min(spots)[1]]
                link(at, here.keys[0], 1, 0) if entry else link(here.keys[-1], at, 1, 0)
            continue
        for key, end in (("from", 0), ("to", -1)):
            x, y = line["points"][end][:2]
            tips = [(c, c.keys[0] if (end == 0) != c.keys[0][3] else c.keys[-1]) for c in chains[name]]  # this end of each direction
            leaves = lambda c, tip: tip == c.keys[0]  # driving starts here

            def join(target, comes=True, goes=True):
                for c, tip in tips:
                    two = c.ways == (1, 1)
                    out, in_ = (two or not leaves(c, tip)) and comes, (two or leaves(c, tip)) and goes
                    if out or in_:
                        link(tip, target, int(out), int(in_))
            other = rows[name].get(key)
            street = min(((hypot(p[0]-x, p[1]-y), n) for n, p in nodes.items()), default=(99, None))
            if isinstance(other, str):
                for c in chains[other]:
                    k = c.nearest(x, y)
                    spot, tip = c.rows[k], k in (0, len(c.rows)-1)
                    if c.ways == (1, 1) and hypot(spot[0]-x, spot[1]-y) < 1 and len(tips) == 1:
                        merge(tips[0][1], c.keys[k])
                    elif tip and c.ways == (2, 0) and hypot(*(a-b for a, b in zip(lines[other]["points"][0 if (k == 0) != c.keys[0][3] else -1], (x, y)))) < 1:
                        join(c.keys[k], comes=k == 0, goes=k != 0)  # one road goes on as the other
                    else:
                        join(c.keys[k])
            elif street[0] < 1:
                if len(tips) == 1:
                    merge(tips[0][1], ("car", street[1]))
                else:  # two carriageways become one street
                    join(("car", street[1]))
            elif street[0] < NEAR:  # the street begins on the end of our road
                join(("car", street[1]))
            elif not carried_on(name, x, y, lines, rows):
                if open_ is not None and min((hypot(q[0]-x, q[1]-y) for q in old.values() if q[3]), default=99.) > REACH:
                    out = [tip for c, tip in tips if c.ways == (1, 1) or not leaves(c, tip)]  # cars arrive here
                    into = [tip for c, tip in tips if c.ways == (1, 1) or leaves(c, tip)]
                    open_.append(dict(name=name, end=key, out=out, into=into))
                    continue
                for c, tip in tips:
                    px, py = points[tip][:2]
                    far, target = min((hypot(q[0]-px, q[1]-py), k) for k, q in old.items() if q[3])
                    if far > REACH:
                        raise ValueError(f"No original road at the {key} of {name}: nearest point {far:.0f} away")
                    if far < 4:  # our road starts at that very point
                        merge(tip, target)
                        continue
                    two = c.ways == (1, 1)
                    link(tip, target, int(two or not leaves(c, tip)), int(two or leaves(c, tip)))
    for found in chains.values():
        for c in found:
            for a, b in zip(c.keys, c.keys[1:]):
                link(a, b, *c.ways)
    return points, links


def meet(ends, points):
    """Links between highways that end at one place in two regions. An end that still meets nothing gets a way to turn round.

    ends: [dict(area, name, end, out, into)] with the keys of `points`. Returns (links, [end that meets nothing]).
    """
    links, alone = [], []
    for e in ends:
        others = [k for o in ends if o["area"] != e["area"] for k in o["into"]]
        near = lambda k: min(((hypot(points[k][0]-points[q][0], points[k][1]-points[q][1]), q) for q in others), default=(99., None))
        found = [(k, near(k)) for k in e["out"]]
        if found and all(d < MEET for _, (d, _) in found):
            links += [(k, q, 1, 0) for k, (_, q) in found]
            continue
        alone.append(e)
        links += [(a, b, 1, 0) for a in e["out"] for b in e["into"] if a != b]
    return links, alone


def carried_on(name, x, y, lines, rows):
    """Whether another raised road that is joined to this one starts or ends at this place."""
    return any(row.get(key) == name and hypot(lines[n]["points"][end][0]-x, lines[n]["points"][end][1]-y) < 1
               for n, row in rows.items() for key, end in (("from", 0), ("to", -1)))


def ramp(chain, chains, name, line, row):
    """A ramp's points in driving order: as the highway runs on the side where the ramp lies beside it, at one end or both."""
    agree = []
    for key, end in (("beside_from", 0), ("beside_to", -1)):
        if key not in row:
            continue
        (x, y, _), (u, v) = line["points"][end], line["dirs"][end]
        side = min(chains[row[key]], key=lambda c: hypot(c.rows[c.nearest(x, y)][0]-x, c.rows[c.nearest(x, y)][1]-y))
        way = side.rows[side.nearest(x, y)][3]
        agree.append(u*way[0]+v*way[1] > 0)
    if len(set(agree)) > 1:
        raise ValueError(f"The ramp {name} meets one highway against its traffic")
    return chain(name, line, 0., not agree[0], (1, 0))
