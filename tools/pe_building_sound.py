"""Whether original buildings look right where they are placed: closed on every side, standing on the ground, square to the street.

The game doesn't draw the back of a wall. A building that leaned on a neighbour or on a second piece has an open side: from
there you look through it. Rays from all four sides find that, and walls that end above the ground.
"""
from collections import defaultdict
from functools import lru_cache
from math import atan2, cos, floor, hypot, pi, sin

SPOTS = [(k+.5)/14 for k in range(14)]


@lru_cache(None)
def shape(model):
    from pe_neighbourhoods import meshes
    return [tuple(tuple(c[:3]) for c in corners) for corners, _ in meshes([model]).get(model, ((), ""))[0]]


def moved(model, at, quat):
    import pe_world_formats as fmt
    return [tuple(tuple(fmt.transform(p, at, quat)) for p in t) for t in shape(model)]


TWIN = .002  # two faces closer than this lie at one place


class Side:
    """A building seen level from one direction: triangles by their place across the view."""
    def __init__(self, faces, ring, way):
        self.c, self.s = cos(way), sin(way)  # the way we look
        across = [-p[0]*self.s+p[1]*self.c for p in ring]
        self.low, self.wide = min(across), max(across)-min(across)
        self.start = min(p[0]*self.c+p[1]*self.s for p in ring)-3
        self.bins = defaultdict(list)
        for t in faces:
            q = [(-p[0]*self.s+p[1]*self.c, p[2], p[0]*self.c+p[1]*self.s) for p in t]
            for k in range(floor(min(p[0] for p in q)), floor(max(p[0] for p in q))+1):
                self.bins[k].append(q)

    def spot(self, share):
        """World place just outside the building at a share of its width."""
        u = self.low+self.wide*share
        return self.start*self.c-u*self.s, self.start*self.s+u*self.c

    def hit(self, share, z):
        """(distance, whether we see the face's front) of the first face in view, or None. Of two faces back to back, such as planks, the game shows the front."""
        u, best = self.low+self.wide*share, None
        for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in self.bins.get(floor(u), ()):
            d = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
            if abs(d) < 1e-9:
                continue
            v, w = ((u-ax)*(cy-ay)-(z-ay)*(cx-ax))/d, ((bx-ax)*(z-ay)-(by-ay)*(u-ax))/d
            if v < 0 or w < 0 or v+w > 1:
                continue
            deep = az+v*(bz-az)+w*(cz-az)
            if best is None or deep < best[0]-TWIN or d < 0 and deep < best[0]+TWIN:
                best = deep, d < 0
        return best


def sides(ring):
    mx, my = sum(p[0] for p in ring)/4, sum(p[1] for p in ring)/4
    for a, b in zip(ring, list(ring[1:])+[ring[0]]):
        yield atan2(my-(a[1]+b[1])/2, mx-(a[0]+b[0])/2)


def looks(faces, ring, ground):
    """(share seen through on the worst side, share of the worst side whose wall ends above the ground)."""
    worst, air = 0., 0.
    for way in sides(ring):
        view, through, hang, seen = Side(faces, ring, way), 0, 0, 0
        for share in SPOTS:
            z = ground(*view.spot(share))
            if z is None:
                continue
            upper = [view.hit(share, z+h) for h in (1.6, 2.4)]
            if not any(upper):
                continue
            seen += 1
            through += any(h and not h[1] for h in upper)
            deep = min(h[0] for h in upper if h)
            x, y = view.spot(share)
            under = ground(x+view.c*(deep-view.start-.3), y+view.s*(deep-view.start-.3))  # the ground at the wall itself
            foot = view.hit(share, (z if under is None else under)+.25)
            hang += foot is None or not foot[1] or foot[0] > deep+2.5
        if seen > 3:
            worst, air = max(worst, through/seen), max(air, hang/seen)
    return worst, air


def askew(a, b):
    """The angle between two directions, taking right angles as straight."""
    d = (a-b) % (pi/2)
    return min(d, pi/2-d)
