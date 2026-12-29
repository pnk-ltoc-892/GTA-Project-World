"""Fit a retained terrain triangulation to a quantized, connected road overlay."""
from collections import Counter, defaultdict
from fractions import Fraction
from math import atan2, hypot

from pe_terrain_engine import cross, triangulate_polygon
from pe_world_build_geometry import Spatial

SCALE = 128  # the collision grid: this many steps to a unit
SAME_HEIGHT = .06  # a difference of rounding, not of height


def edges(points):
    return zip(points,(*points[1:],points[0]))


def intersections(a,b,c,d):
    """Parameters of true segment contacts on the integer collision grid."""
    dx,dy = b[0]-a[0],b[1]-a[1]
    ux,uy = d[0]-c[0],d[1]-c[1]
    det = dx*uy-dy*ux
    if det:
        t = Fraction((c[0]-a[0])*uy-(c[1]-a[1])*ux,det)
        u = Fraction((c[0]-a[0])*dy-(c[1]-a[1])*dx,det)
        return [(t,u)] if 0<=t<=1 and 0<=u<=1 else []
    if cross(a,b,c):
        return []
    axis = 0 if dx else 1
    result = []
    for p in (a,b,c,d):
        t = Fraction(p[axis]-a[axis],b[axis]-a[axis])
        u = Fraction(p[axis]-c[axis],d[axis]-c[axis])
        if 0<=t<=1 and 0<=u<=1:
            result.append((t,u))
    return result


def perimeter(faces):
    counts = Counter(edge for f in faces for edge in edges(f))
    if any(n!=1 for n in counts.values()):
        raise ValueError("Repeated oriented mesh edge")
    return [edge for edge in counts if edge[::-1] not in counts]


def triangulate_loops(segments):
    """Fill the directed boundary of what is left of one face. A boundary may touch itself in a point."""
    segments = {(a,b) for a,b in segments if a[:2]!=b[:2] and (b,a) not in segments}
    following,arriving = defaultdict(list),Counter()
    for a,b in segments:
        following[a].append(b)
        arriving[b] += 1
    if any(len(v)!=arriving[p] for p,v in following.items()) or set(arriving)-set(following):
        raise ValueError("Clipped terrain boundary has an unpaired or branching vertex")
    faces = []
    while following:
        start = p = min(following)
        loop,came = [],None
        while True:
            loop.append(p)
            choices = following[p]
            if len(choices)>1 and came is not None:
                # Keep to the sharpest left turn, so parts that only touch here stay separate loops.
                def turning(c):
                    ux,uy,vx,vy = p[0]-came[0],p[1]-came[1],c[0]-p[0],c[1]-p[1]
                    return atan2(ux*vy-uy*vx,ux*vx+uy*vy)
                choices.sort(key=turning)
            came,after = p,choices.pop()
            if not following[p]:
                del following[p]
            p = after
            if p==start:
                break
            if p in loop:  # a part that closes on the way is its own loop
                k = loop.index(p)
                faces.extend(filled(loop[k:]))
                del loop[k:]
                came = loop[-1] if loop else None
        faces.extend(filled(loop))
    return faces


def mended(segments, near=1.5):
    """The same boundary with every corner that lies on another piece made a corner of that piece too (near: in 1/128 units)."""
    corners = {p for s in segments for p in s}
    out = set()
    for a, b in segments:
        dx, dy = b[0]-a[0], b[1]-a[1]
        size = hypot(dx, dy)
        on = []
        for p in corners:
            if p[:2] in (a[:2], b[:2]) or not size:
                continue
            t = ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/size
            if 0 < t < size and abs((p[0]-a[0])*dy-(p[1]-a[1])*dx)/size <= near:
                on.append((t, p))
        row = [a, *(p for _, p in sorted(on)), b]
        out.update(zip(row, row[1:]))
    return out


def loops(segments):
    """triangulate_loops, and once more with mended pieces where rounding made the boundary touch itself."""
    try:
        return triangulate_loops(segments)
    except ValueError:
        return triangulate_loops(mended(segments))


def refine(face, loop):
    """A road face with the points its neighbours have on its edges."""
    try:
        return [tuple(loop[k] for k in tri) for tri in triangulate_polygon(loop)]
    except ValueError:  # a sliver, where a rounded point falls outside: leave out the points it can't take (less than 1/64 unit off)
        kept = [p for p in loop if p in face]
        for p in loop:
            more = [v for v in loop if v in kept or v==p]
            if p in kept:
                continue
            try:
                triangulate_polygon(more)
                kept = more
            except ValueError:
                pass
        return [tuple(kept[k] for k in tri) for tri in triangulate_polygon(kept)] if len(kept)>3 else [face]


def filled(loop):
    area = sum(cross(loop[0],a,b) for a,b in edges(loop)) if len(loop)>2 else 0
    if area==0 and len(loop)<5:
        return []  # snapped to nothing
    if area<=0:
        raise ValueError("Clipped terrain contains an unsupported hole or collapsed ring")
    return [tuple(loop[i] for i in tri) for tri in triangulate_polygon(loop)]


def fit_terrain(parent,extension):
    """Return retained-face and overlay-face replacements in original input order."""
    def integers(faces):
        raw = [tuple(tuple(round(v*SCALE) for v in p) for p in f) for f in faces]
        if any(cross(*f)<=0 for f in raw):
            raise ValueError("Cumulative surface must use upward, nondegenerate triangles")
        return raw
    old,new = integers(parent),integers(extension)
    border = perimeter(new)
    boundary = Spatial(border,lambda e:e,size=4096)
    bodies = Spatial(new,lambda f:f,size=4096)
    new_cuts = defaultdict(dict)
    elevations = {}
    def split(p,q,params):
        return sorted({Fraction(0):p,Fraction(1):q,**params}.items())
    def intervals(p,q,params):
        cuts = split(p,q,params)
        dx,dy = q[0]-p[0],q[1]-p[1]
        length = hypot(dx,dy)
        for (a,v),(b,w) in zip(cuts,cuts[1:]):
            if v[:2]==w[:2]:
                continue
            t = float((a+b)/2)
            # Sample just inside the unsnapped directed boundary.
            probe = (p[0]+dx*t-dy/length*1e-5,p[1]+dy*t+dx/length*1e-5)
            yield v,w,probe
    def contains(f,p):
        return all(cross(a,b,p)>=0 for a,b in edges(f))
    retained = []
    for f in old:
        candidates = [e for e in boundary.query(f) if not any(
            max(p[k] for p in f)<min(p[k] for p in e) or max(p[k] for p in e)<min(p[k] for p in f)
            for k in (0,1))]
        old_cuts,local = defaultdict(dict),defaultdict(dict)
        for a,b in edges(f):
            for c,d in candidates:
                for t,u in intersections(a,b,c,d):
                    point = tuple(round(x+u*(y-x)) for x,y in zip(c,d))
                    height = elevations.setdefault(point[:2],point[2])
                    if height!=point[2]:
                        if abs(height-point[2])>SAME_HEIGHT*SCALE:
                            raise ValueError(f"Conflicting replacement heights at a snapped vertex: {point[0]/SCALE:.1f}, {point[1]/SCALE:.1f}, heights {height/SCALE:.2f} and {point[2]/SCALE:.2f}")
                        point = (*point[:2],height)  # rounding on two edges that meet here
                    old_cuts[a,b][t] = new_cuts[c,d][u] = local[c,d][u] = point
        segments = set()
        for a,b in edges(f):
            for v,w,p in intervals(a,b,old_cuts[a,b]):
                if not any(contains(q,p) for q in bodies.query([p])):
                    segments.add((v,w))
        for c,d in candidates:
            for v,w,p in intervals(d,c,{1-t:v for t,v in local[c,d].items()}):
                if contains(f,p):
                    segments.add((v,w))
        def adjusted(p):
            return (*p[:2],elevations.get(p[:2],p[2]))
        segments = {(adjusted(a),adjusted(b)) for a,b in segments}
        retained.append([f] if segments==set(edges(f)) else loops(segments))
    refined = []
    for f in new:
        loop = []
        for a,b in edges(f):
            for _,p in split(a,b,new_cuts.get((a,b),{}))[:-1]:
                if not loop or loop[-1]!=p:
                    loop.append(p)
        if loop[0]==loop[-1]:
            loop.pop()
        refined.append([f] if len(loop)==3 else refine(f,loop))
    def decoded(groups):
        return [[tuple(tuple(v/128 for v in p) for p in f) for f in group] for group in groups]
    return decoded(retained),decoded(refined)
