"""Planar urban block and parcel geometry in Project Eagle world units."""
from collections import defaultdict
from math import atan2, ceil, dist, floor, isfinite

from pe_road_construction import JunctionGenerator, RoadMeshGenerator
from pe_road_geometry import distance_fraction, inside, intersection
from pe_terrain_engine import area, cross

EPS = 1e-7


def edges(poly):
    return zip(poly,(*poly[1:],poly[0]))


def signed(poly):
    return sum(cross(poly[0],a,b) for a,b in zip(poly[1:],poly[2:]))/2


def clean(points, tolerance=EPS):
    output = []
    for p in points:
        p = tuple(p[:2])
        if not output or dist(output[-1],p)>tolerance:
            output.append(p)
    if len(output)>1 and dist(output[0],output[-1])<=tolerance:
        output.pop()
    return tuple(output)


def ring(points):
    # Render and collision bounds can supply nearly coincident corners inside
    # the world-space tolerance of the segment intersection predicate.
    poly = clean(points,1e-5)
    if (len(poly)<3 or not all(isfinite(v) for p in poly for v in p) or
            len(set(poly))!=len(poly) or abs(signed(poly))<=EPS):
        raise ValueError("Invalid urban polygon")
    es = list(edges(poly))
    if any(intersection(a,b,c,d,inclusive=True) for i,(a,b) in enumerate(es)
           for j,(c,d) in enumerate(es) if i+1<j and (i,j)!=(0,len(es)-1)):
        raise ValueError("Urban polygon crosses itself")
    return poly if signed(poly)>0 else poly[::-1]


def disjoint(a,b):
    return any(max(p[i] for p in a)<min(p[i] for p in b)-EPS or
               max(p[i] for p in b)<min(p[i] for p in a)-EPS for i in (0,1))


def clip(poly, fn):
    if not poly:
        return ()
    output = []
    for a,b in edges(poly):
        x,y = fn(a),fn(b)
        if (x>=-EPS)!=(y>=-EPS) and abs(x-y)>EPS:
            output.append(tuple(u+(v-u)*min(1,max(0,x/(x-y))) for u,v in zip(a,b)))
        if y>=-EPS:
            output.append(b)
    result = clean(output)
    return result if len(result)>=3 and area(result)>EPS else ()


def intersect_convex(a,b):
    if not a or not b or disjoint(a,b):
        return ()
    for p,q in edges(b):
        a = clip(a,lambda u:cross(p,q,u))
    return a


def pieces(poly):
    p = ring(poly)
    if all(cross(p[i-1],v,p[(i+1)%len(p)])>=-EPS for i,v in enumerate(p)):
        return [p]
    mesh = JunctionGenerator().build([(*v,0.) for v in p])
    return [tuple(p[i] for i in f) for f in mesh.faces]


def overlaps(a,b):
    if disjoint(a,b):
        return False
    return any(intersect_convex(p,q) for p in pieces(a) for q in pieces(b))


def subtract(regions, obstacle):
    """Subtract one possibly concave footprint from a disjoint set of convex cells."""
    for cutter in pieces(obstacle):
        rest = []
        for original in regions:
            if not intersect_convex(original,cutter):
                rest.append(original)
                continue
            still = original
            for a,b in edges(cutter):
                out = clip(still,lambda p:-cross(a,b,p))
                if out:
                    rest.append(out)
                still = clip(still,lambda p:cross(a,b,p))
        regions = rest
    return regions


def rect(a,b,c,d):
    return ((a,b),(c,b),(c,d),(a,d))


def contained(poly, container):
    return sum(area(intersect_convex(poly,p)) for p in pieces(container))>=area(poly)-EPS*10


def covered_frontage(parcel, frontages):
    a,b = parcel["frontage"]
    length = dist(a,b)
    if length<=EPS:
        return False
    intervals = []
    for u,v in edges(parcel["polygon"]):
        if any(abs(cross(a,b,p))>EPS*length for p in (u,v)):
            continue
        start,end = sorted(sum((p[i]-a[i])*(b[i]-a[i]) for i in (0,1))/length**2 for p in (u,v))
        if end>0 and start<1:
            intervals.append((max(0.,start),min(1.,end)))
    endpoint = 0.
    for start,end in sorted(intervals):
        if start>endpoint+EPS:
            return False
        endpoint = max(endpoint,end)
    if endpoint<1-EPS:
        return False
    for f in frontages:
        if f["edge"]!=parcel["street"]:
            continue
        u,v = f["points"]
        span = dist(u,v)
        offset = (-(v[1]-u[1])*f["offset"]/span,(v[0]-u[0])*f["offset"]/span)
        p,q = (tuple(x+y for x,y in zip(p,offset)) for p in (u,v))
        if all(distance_fraction(e,p,q)[0]<EPS for e in (a,b)):
            return True
    return False


class LocalStreetPlanner:
    """Use supplied street paths and the Phase 8 cross-section generator for right-of-way."""
    def import_layout(self, streets):
        output = []
        names = set()
        for road in streets:
            if road["id"] in names or road["width"]<=0 or road["sidewalk"]<0:
                raise ValueError("Invalid street reference or right-of-way")
            names.add(road["id"])
            width = road["width"]+2*road["sidewalk"]
            generator = RoadMeshGenerator()
            routes = [tuple(p) for p in road["points"]]
            if len(routes)<2:
                raise ValueError("Street needs at least two stations")
            step = max(1,*(dist(a[:2],b[:2]) for a,b in zip(routes,routes[1:])))
            rows = generator.sections(routes,width,width,max_step=step)
            generator.build(rows)  # Reject folded right-of-way sections before allocating land.
            polygons = [ring((a[0],b[0],b[-1],a[-1])) for a,b in zip(rows,rows[1:])]
            output.append({**road,"points":routes,"reserved":polygons,"half_width":width/2})
        return output

    def propose(self, bounds, pattern, spacing, anchor, *, z, width, sidewalk, level=0):
        """Produce preview-only local centerlines from an explicit city access anchor."""
        if pattern not in ("grid","irregular","suburban","industrial","mixed") or spacing<=0:
            raise ValueError("Invalid local street pattern")
        x,y,u,v = bounds
        if not (x<anchor[0]<u and abs(anchor[1]-y)<=EPS and u-x>=spacing and v-y>=spacing):
            raise ValueError("Local street plan needs a reviewed entrance on its south boundary")
        roads = [{"id":"entrance","points":[(*anchor[:2],z),(anchor[0],v,z)],
                  "level":level,"width":width,"sidewalk":sidewalk}]
        spacing *= 1.35 if pattern=="industrial" else 1
        for i in range(1,floor((v-y)/spacing)+1):
            row = y+i*spacing
            if row>=v-EPS:
                break
            offset = spacing*.15 if (pattern=="irregular" and i%2 or pattern=="mixed" and i%3==2) else 0
            left = anchor[0] if pattern=="suburban" and i%2 else x
            branches = [(left,row+offset,z),(anchor[0],row,z),(u,row-offset,z)]
            points = branches if left!=anchor[0] else branches[1:]
            roads.append({"id":f"local-{i}","points":points,"level":level,"width":width,"sidewalk":sidewalk})
            roads[0]["points"].insert(-1,(anchor[0],row,z))
        return self.import_layout(roads)


class CityBlockExtractor:
    def extract(self, streets, boundary, *, eligible_level=None):
        adjacent, source, elevations, segments = defaultdict(set), {}, {}, []
        for street in streets:
            level = street["level"]
            for a,b in zip(street["points"],street["points"][1:]):
                u,v = [(level,*p[:2]) for p in (a,b)]
                if u==v or (u,v) in source:
                    raise ValueError("Street network contains a repeated edge")
                for p,node in ((a,u),(b,v)):
                    if abs(elevations.setdefault(node,p[2])-p[2])>.04:
                        raise ValueError("Street junction disagrees in height at a shared node")
                adjacent[u].add(v)
                adjacent[v].add(u)
                source[u,v] = source[v,u] = street
                segments.append((u,v))
        for i,(a,b) in enumerate(segments):
            for c,d in segments[:i]:
                if a[0]!=c[0] or {a,b}&{c,d}:
                    continue
                if intersection(a[1:],b[1:],c[1:],d[1:],inclusive=True) or any(
                        distance_fraction(p[1:],u[1:],v[1:])[0]<=EPS
                        for p,u,v in ((a,c,d),(b,c,d),(c,a,b),(d,a,b))):
                    raise ValueError("At-grade street crossing lacks a shared node")
        ordered = {u:sorted(neighbors,key=lambda v:atan2(v[2]-u[2],v[1]-u[1]))
                   for u,neighbors in adjacent.items()}
        unseen = set(source)
        blocks = []
        while unseen:
            start = min(unseen)
            walk = []
            u,v = start
            while (u,v) in unseen:
                unseen.remove((u,v))
                walk.append((u,v))
                around = ordered[v]
                u,v = v,around[(around.index(u)-1)%len(around)]
            if (u,v)!=start or len(walk)<3:
                continue
            # Dead-end spurs repeat the same undirected edge in a face walk. Their land is
            # still excluded by the road right-of-way, while the perimeter stays simple.
            pairset = set(walk)
            walk = [(a,b) for a,b in walk if (b,a) not in pairset]
            poly = tuple(u[1:] for u,v in walk)
            if len(poly)<3 or signed(poly)<=EPS or not all(
                    inside(*p,boundary) or any(distance_fraction(p,a,b)[0]<=EPS for a,b in edges(boundary))
                    for p in poly):
                continue
            poly = ring(poly)
            if sum(area(intersect_convex(p,q)) for p in pieces(poly) for q in pieces(boundary)) < area(poly)-EPS*10:
                continue
            frontages = [{"edge":source[a,b]["id"],"points":[a[1:],b[1:]],
                          "offset":source[a,b]["half_width"]} for a,b in walk]
            blocks.append({"level":start[0][0],"polygon":poly,"frontages":frontages})
        blocks = [b for b in blocks if eligible_level is None or b["level"]==eligible_level]
        for i,block in enumerate(blocks):
            if any(other["level"]==block["level"] and overlaps(other["polygon"],block["polygon"])
                   for other in blocks[:i]):
                raise ValueError("Street faces overlap on the same level; review nested block boundaries")
        return sorted(blocks,key=lambda b:(b["level"],b["polygon"]))


class ParcelGenerator:
    def subdivide(self, block, exclusions, style, preferred_edge=None):
        faces = pieces(block["polygon"])
        for exclusion in exclusions:
            faces = subtract(faces,exclusion["polygon"])
        fronts = sorted(block["frontages"],key=lambda f:
                        (f["edge"]!=preferred_edge,-dist(*f["points"]),f["edge"],f["points"]))
        residual = []
        result = []
        for face in faces:
            candidates = []
            for f in fronts:
                a,b = f["points"]
                length = dist(a,b)
                dx,dy = ((b[i]-a[i])/length for i in (0,1))
                origin = (a[0]-dy*f["offset"],a[1]+dx*f["offset"])
                local = lambda p: ((p[0]-origin[0])*dx+(p[1]-origin[1])*dy,
                                   -(p[0]-origin[0])*dy+(p[1]-origin[1])*dx)
                corners = clean([local(p) for p in face])
                near = [x for x,y in corners if abs(y)<=EPS*10]
                if len(near)<2 or min(y for x,y in corners)<-EPS*10:
                    continue
                start,end = min(near),max(near)
                if start>=-EPS and end<=length+EPS and end-start>=style["min_width"]-EPS:
                    candidates.append((f,origin,(dx,dy),corners,start,end))
            if not candidates:
                residual.append({"polygon":face,"reason":"no usable street frontage"})
                continue
            f,origin,(dx,dy),corners,start,end = candidates[0]
            world = lambda p: (origin[0]+dx*p[0]-dy*p[1],origin[1]+dy*p[0]+dx*p[1])
            available = end-start
            low = ceil(available/style["max_width"]-EPS)
            high = floor(available/style["min_width"]+EPS)
            if low>high:
                residual.append({"polygon":face,"reason":"frontage cannot be divided within the plot-width limits"})
                continue
            n = max(low,min(high,round(available/style["plot_width"])))
            y0 = min(p[1] for p in corners)-1
            y1 = max(p[1] for p in corners)+1
            # Book-end pieces stay protected as residuals if they overhang the usable frontage.
            for p in (clip(corners,lambda p:start-p[0]),clip(corners,lambda p:p[0]-end)):
                if p:
                    residual.append({"polygon":[world(v) for v in p],"reason":"no continuous frontage"})
            for i in range(n):
                x0,x1 = start+available*i/n,start+available*(i+1)/n
                strip = intersect_convex(corners,rect(x0,y0,x1,y1))
                used = clip(strip,lambda p:style["max_depth"]-p[1])
                reserve = clip(strip,lambda p:p[1]-style["max_depth"])
                if reserve:
                    residual.append({"polygon":[world(v) for v in reserve],"reason":"beyond maximum plot depth"})
                if not used:
                    continue
                side = style["side_setback"]
                depth = max(p[1] for p in used)
                buildable = intersect_convex(used,rect(x0+side,style["front_setback"],
                    x1-side,depth-style["rear_setback"])) if x1-x0>2*side and depth>style["front_setback"]+style["rear_setback"] else ()
                if not buildable or depth<style["min_depth"]:
                    residual.append({"polygon":[world(v) for v in used],"reason":"parcel is too shallow after setbacks"})
                    continue
                result.append({"polygon":[world(v) for v in used],"buildable":[world(v) for v in buildable],
                               "frontage":[world((x0,0)),world((x1,0))],"street":f["edge"],
                               "width":x1-x0,"depth":depth,"inward":(-dy,dx)})
        return result,residual,faces
