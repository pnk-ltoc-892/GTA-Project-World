"""Join blocks that are too small for city buildings, by leaving out the street between them.

  merge_blocks.py <region> [--write]

The pause map draws a finer grid than the original cities have: their blocks measure about 107 x 70 (shops) and 139 x 86
(downtown), see config/city_rules.json. A block under LOW is joined to the neighbour that gives the most compact block of at
most HIGH. Only a street between two junctions that both keep two other arms is left out, so no dead end and no cut-off place
can come of it. Country roads, tracks, and streets a highway link or bridge starts from stay. Run it after the decisions made
by hand and before open_ends.py.
"""
import sys
from collections import defaultdict
from math import atan2, hypot, pi
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools")]
from pe_settings import save, settings  # noqa: E402

LOW, HIGH = 5000., 15000.  # block size between the pavements, square units
EDGE = 8.  # from the middle of a street to its block
SAME = 2.  # ends this close are one junction


def area(ring):
    return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(ring, ring[1:]+ring[:1]))/2


def around(ring):
    return sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(ring, ring[1:]+ring[:1]))


class Net:
    """Lines as a flat graph. Lines that go on through a junction of two arms form one chain."""
    def __init__(self, lines, fixed=()):
        self.places, self.lines = [], lines
        self.ends = {n: (self.node(l["points"][0]), self.node(l["points"][-1])) for n, l in lines.items()}
        self.fixed = {self.node(p) for p in fixed}
        self.arms = defaultdict(set)
        for n, (a, b) in self.ends.items():
            self.arms[a].add((n, 0))
            self.arms[b].add((n, 1))

    def node(self, p):
        for k, q in enumerate(self.places):
            if abs(p[0]-q[0]) < SAME and abs(p[1]-q[1]) < SAME:
                return k
        self.places.append(tuple(p[:2]))
        return len(self.places)-1

    def faces(self):
        """[(ring, [(line, end it starts from)])] of every closed block, counted leftwards."""
        turn = {}
        for k, arms in self.arms.items():
            def way(arm):
                pts = self.lines[arm[0]]["points"]
                a, b = (pts[0], pts[1]) if arm[1] == 0 else (pts[-1], pts[-2])
                return atan2(b[1]-a[1], b[0]-a[0])
            row = sorted(arms, key=way)
            for a, b in zip(row, row[-1:]+row[:-1]):  # the next arm clockwise keeps the block on the left
                turn[a] = b
        seen, out = set(), []
        for start in turn:
            if start in seen:
                continue
            arm, ring, walk = start, [], []
            while arm not in seen:
                seen.add(arm)
                walk.append(arm)
                pts = self.lines[arm[0]]["points"]
                ring += [tuple(p[:2]) for p in (pts[:-1] if arm[1] == 0 else pts[:0:-1])]
                arm = turn[arm[0], 1-arm[1]]
            if area(ring) > 0:
                out.append((ring, walk))
        return out

    def chain(self, name):
        """All lines that hang together with this one through junctions of two arms, and the two junctions at the ends."""
        found, ends = [name], []
        for k in self.ends[name]:
            last = name
            while len(self.arms[k]) == 2 and k not in self.fixed:
                n = next((n for n, _ in self.arms[k] if n != last), None)
                if n is None or n in found:
                    break
                found.append(n)
                a, b = self.ends[n]
                k, last = b if a == k else a, n
            ends.append(k)
        return found, ends

    def drop(self, names):
        for n in names:
            for e, k in enumerate(self.ends.pop(n)):
                self.arms[k].discard((n, e))
            del self.lines[n]


def size(ring):
    return area(ring)-EDGE*around(ring)


def merge(lines, fixed=()):
    """Leave out streets until every block that can be is large enough. Returns the names left out; changes `lines`."""
    net, gone, stuck = Net(lines, fixed), [], set()
    while True:
        faces = net.faces()
        side = {arm: k for k, (_, walk) in enumerate(faces) for arm in walk}
        small = sorted((size(ring), k) for k, (ring, _) in enumerate(faces) if size(ring) < LOW)
        for own, k in small:
            ring, walk = faces[k]
            mark = tuple(sorted(n for n, _ in walk))
            if mark in stuck:
                continue
            best = None
            for n, e in walk:
                other = side.get((n, 1-e))
                if other is None or other == k:
                    continue
                names, ends = net.chain(n)
                if any(lines[m]["type"] != "street" for m in names) or any(len(net.arms[q]) < 3 or q in net.fixed for q in ends) or ends[0] == ends[1]:
                    continue
                long = sum(hypot(b[0]-a[0], b[1]-a[1]) for m in names for a, b in zip(lines[m]["points"], lines[m]["points"][1:]))
                whole = area(ring)+area(faces[other][0])
                rim = around(ring)+around(faces[other][0])-2*long
                left = whole-EDGE*rim
                if left > HIGH:
                    continue
                worth = 4*pi*whole/rim**2-max(0., LOW-left)/LOW  # round blocks first, and such as become large enough
                if best is None or worth > best[0]:
                    best = worth, names
            if best is None:
                stuck.add(mark)
                continue
            net.drop(best[1])
            gone += best[1]
            break
        else:
            return gone


def main(region, write):
    area_, net = settings(ROOT, "road_areas")[region], settings(ROOT, "highways").get(region+"-highways", {"lines": {}})
    lines = area_["add"]
    fixed = [l["points"][e] for l in net["lines"].values() for e in (0, -1)]
    before = sorted(size(r) for r, _ in Net(lines).faces())
    gone = merge(lines, fixed)
    after = sorted(size(r) for r, _ in Net(lines).faces())
    middle = lambda v: round(v[len(v)//2]) if v else 0
    print(f"{len(gone)} streets left out; {len(before)} blocks of {middle(before)} (middle) became {len(after)} of {middle(after)}")
    if write:
        save(ROOT, "road_areas", region, area_)


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
