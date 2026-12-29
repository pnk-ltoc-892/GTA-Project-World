"""The street frame every measurement uses: which street a place belongs to, how far from its kerb and from the next junction, and what kind of street it is."""
from collections import Counter, defaultdict
from functools import lru_cache
from math import atan2, floor, hypot

from base import NAMES, Grid, cached, kept, network, places

GROUPS = {"house": "homes", "apartments": "apartments", "shop": "shops", "hotel": "shops", "garage or fuel": "shops", "office": "downtown", "high-rise": "downtown", "industrial": "industrial", "public": "public"}


def span(city):
    """Where a city's buildings stand, with a margin."""
    at = [p["at"] for p in places(city)]
    xs, ys = sorted(a[0] for a in at), sorted(a[1] for a in at)
    return xs[0]-60, ys[0]-60, xs[-1]+60, ys[-1]+60


@lru_cache(None)
def junctions():
    """Places where three or more road arms meet: (x, y, arms, has signals)."""
    nodes, links = network()
    out = []
    for a, row in links.items():
        n = nodes[a]
        if n[0] == "car" and len({r[0] for r in row}) >= 3:
            out.append((n[1], n[2], len({r[0] for r in row}), any(r[4] for r in row)))
    return out


class Streets:
    def __init__(self, city):
        self.city, box = city, span(city)
        name = NAMES[city]
        inside = lambda r: box[0] <= r["x"] <= box[2] and box[1] <= r["y"] <= box[3]
        rows = [r for r in cached("profiles.pickle", None) if inside(r) and "width" in r and r["type"] != "off surface" and r["width"] < 60]
        bull = lambda r: 13000 <= r["x"] < 15000 and 11000 <= r["y"] < 13000
        self.rows = [r for r in rows if (bull(r) if city == "bullworth" else r["place"] == name)]
        self.cells = defaultdict(list)
        for r in self.rows:
            self.cells[floor(r["x"]/40), floor(r["y"]/40)].append(r)
        self.joints = Grid(60)
        for x, y, arms, light in junctions():
            if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
                self.joints.add(x, y, (arms, light))
        self.kinds()

    def kinds(self):
        """What a street is lined with, from the lots along it."""
        lots = Grid(50)
        for v in kept(f"lots-{self.city}.pickle"):
            g = GROUPS.get(v["main"]["use"])
            if g:
                lots.add(*v["line"], g)
        for r in self.rows:
            c = Counter()
            for d, g in lots.near(r["x"], r["y"], 70):
                c[g] += 1 if d < 45 else .4
            r["lined"] = c.most_common(1)[0][0] if c else "open"
            r["class"] = r["lined"] if r["type"] in ("street", "road") else r["type"]

    def nearest(self, x, y, z=None, reach=45):
        """(offset from the middle, positive to the right; distance along; row) of the nearest street."""
        best = None
        i, j = floor(x/40), floor(y/40)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for r in self.cells.get((i+a, j+b), ()):
                    if z is not None and abs(r["z"]-z) > 7:
                        continue
                    t, s = (x-r["x"])*r["dy"]-(y-r["y"])*r["dx"], (x-r["x"])*r["dx"]+(y-r["y"])*r["dy"]
                    over = max(0, abs(s)-r["length"]/2)
                    d = hypot(t, over)
                    if over < 8 and d < reach and (best is None or d < best[0]):
                        best = d, t, s, r
        return best and best[1:]

    def kerb(self, t, r):
        side = r["R" if t > 0 else "L"]
        return side["edge"], side.get("walk") or 0, side.get("step") or 0

    def junction(self, x, y, reach=150):
        return min(self.joints.near(x, y, reach), default=(None, None), key=lambda v: v[0])


def heading(r):
    return atan2(r["dy"], r["dx"])
