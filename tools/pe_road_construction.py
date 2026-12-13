"""Station-based road geometry, rigid asset placement and infrastructure checks."""
from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass
from math import atan2, cos, degrees, dist, hypot, isfinite, pi, sin

from pe_prototype_site import local_frames, stations
from pe_road_geometry import contacts, point_heights
from pe_terrain_engine import area, cross, height_at, interpolate, smooth, triangle_overlap, triangulate_polygon


@dataclass(frozen=True)
class RoadMesh:
    vertices: tuple
    faces: tuple
    uv: tuple
    kinds: tuple

    def triangles(self):
        return [tuple(self.vertices[i] for i in face) for face in self.faces]


def finite(points):
    return all(len(p)==3 and all(map(isfinite,p)) for p in points)


def pavement_edge(faces, anchor, direction, *, half_width, search_depth=2, vertical_band=.5):
    """Find one continuous, transverse exterior mesh edge chain at a road endpoint."""
    span = hypot(*direction)
    if span<=0 or half_width<=0 or search_depth<=0 or vertical_band<=0:
        raise ValueError("Invalid pavement socket search")
    dx,dy = (v/span for v in direction)
    edges = Counter()
    for face in faces:
        pts = [tuple(p) for p in face]
        edges.update(tuple(sorted((a,b))) for a,b in zip(pts,(*pts[1:],pts[0])))
    selected = []
    def lateral(p):
        return -(p[0]-anchor[0])*dy+(p[1]-anchor[1])*dx
    for (a,b),count in edges.items():
        if count!=1 or any(abs((p[0]-anchor[0])*dx+(p[1]-anchor[1])*dy)>search_depth or
                           abs(lateral(p))>half_width or abs(p[2]-anchor[2])>vertical_band for p in (a,b)):
            continue
        if abs(lateral(a)-lateral(b))>=.90*dist(a[:2],b[:2]) and a[:2]!=b[:2]:
            selected.append(tuple(sorted((a,b),key=lateral)))
    selected.sort(key=lambda edge:lateral(edge[0]))
    if not selected or any(a[1]!=b[0] for a,b in zip(selected,selected[1:])):
        raise ValueError("Pavement socket lacks a single continuous transverse boundary")
    rail = [selected[0][0],*(e[1] for e in selected)]
    if not lateral(rail[0])<0<lateral(rail[-1]):
        raise ValueError("Pavement boundary does not span the target alignment")
    return rail


def fit_road_rails(rows, start, end, blend):
    """Blend the two measured end sections into the interior road stations."""
    if (len(rows)<2 or any(len(row)!=len(rows[0]) for row in (*rows,start,end)) or
            not finite(start) or not finite(end) or not isfinite(blend) or blend<=0):
        raise ValueError("Road attachments must match the lane topology and blend length")
    mid = len(start)//2
    chain = [0.]
    for a,b in zip(rows,rows[1:]):
        chain.append(chain[-1]+dist(a[mid][:2],b[mid][:2]))
    if chain[-1]<2*blend:
        raise ValueError("Road attachment transition bands overlap")
    result = []
    for s,row in zip(chain,rows):
        near = 1-smooth(min(1,s/blend))
        far = 1-smooth(min(1,(chain[-1]-s)/blend))
        result.append(tuple(tuple(v+near*(a-u)+far*(b-w) for v,a,u,b,w in
                            zip(p,start[i],rows[0][i],end[i],rows[-1][i])) for i,p in enumerate(row)))
    result[0],result[-1] = tuple(map(tuple,start)),tuple(map(tuple,end))
    return result


def angular(a,b):
    return abs(degrees((a-b+pi)%(2*pi)-pi))


def heading(a,b):
    return atan2(b[1]-a[1],b[0]-a[0])


class RoadMeshGenerator:
    def sections(self, centerline, width_start, width_end, *, max_step=2, elevation=None,
                 max_grade=.10, lanes=2):
        """Resample an ordered target and supply cross-sections for the terrain solver."""
        if (len(centerline)<2 or not finite(centerline) or
                not all(isfinite(n) and n>0 for n in (width_start,width_end,max_step,max_grade))
                or type(lanes) is not int or not 1<=lanes<=12):
            raise ValueError("Invalid road centerline, width, lanes or station interval")
        points = stations(centerline,max_step)
        lengths = [0.]
        for a,b in zip(points,points[1:]):
            step = dist(a[:2],b[:2])
            if step<1e-7:
                raise ValueError("Road centerline contains a zero length station")
            lengths.append(lengths[-1]+step)
        if elevation is not None:
            pins = list(elevation)
            if (len(pins)<2 or pins[0][0]!=0 or pins[-1][0]!=1 or
                    any(len(p)!=2 or not all(map(isfinite,p)) for p in pins) or
                    any(a[0]>=b[0] for a,b in zip(pins,pins[1:]))):
                raise ValueError("Road elevation pins must span fractions 0 to 1 in order")
            # Insert any anchor that falls between regular stations before solving heights.
            for x,_ in pins[1:-1]:
                s = x*lengths[-1]
                k = bisect_left(lengths,s)
                if min(s-lengths[k-1],lengths[k]-s)<1e-7:
                    continue
                t = (s-lengths[k-1])/(lengths[k]-lengths[k-1])
                points.insert(k,tuple(interpolate(u,v,t) for u,v in zip(points[k-1],points[k])))
                lengths.insert(k,s)
            updated = []
            j = 0
            for p,s in zip(points,lengths):
                t = s/lengths[-1]
                while t>pins[j+1][0]:
                    j += 1
                a,b = pins[j:j+2]
                updated.append((*p[:2],interpolate(a[1],b[1],smooth((t-a[0])/(b[0]-a[0])))))
            points = updated
        if any(abs(a[2]-b[2])/(v-u)>max_grade for a,b,u,v in zip(points,points[1:],lengths,lengths[1:])):
            raise ValueError("Road centerline grade exceeds its design limit")
        bearings = [heading(a,b) for a,b in zip(points,points[1:])]
        normals = [(-sin(d),cos(d)) for d in bearings]
        rows = []
        for i,(p,s) in enumerate(zip(points,lengths)):
            a,b = normals[max(0,i-1)], normals[min(i,len(normals)-1)]
            denom = 1+sum(u*v for u,v in zip(a,b))
            if denom<.25:
                raise ValueError("Centerline turn needs a separately designed junction")
            # The miter keeps the neighboring straight segments on their offset lines.
            n = tuple((u+v)/denom for u,v in zip(a,b))
            width = interpolate(width_start,width_end,smooth(s/lengths[-1]))
            fractions = [k/(lanes*2)-.5 for k in range(2*lanes+1)]
            rows.append(tuple((p[0]+n[0]*width*t,p[1]+n[1]*width*t,p[2]) for t in fractions))
        return tuple(rows)

    def build(self, rows, *, crown=0., fade=12., uv_scale=10., uv_mode="station"):
        if (len(rows)<2 or len(rows[0])<3 or len(rows[0])%2==0 or
                any(len(r)!=len(rows[0]) or not finite(r) for r in rows) or
                not all(isfinite(n) for n in (crown,fade,uv_scale)) or
                min(fade,uv_scale)<=0 or uv_mode not in ("station","world")):
            raise ValueError("Invalid road station grid, crown or UV parameters")
        count = len(rows[0])
        center = count//2
        lengths = [0.]
        for a,b in zip(rows,rows[1:]):
            segment = dist(a[center][:2],b[center][:2])
            if segment<=1e-7:
                raise ValueError("Road centerline has a repeated point")
            lengths.append(lengths[-1]+segment)
        vertices, uv, faces = [],[],[]
        for i,(row,s) in enumerate(zip(rows,lengths)):
            ramp = smooth(min(1,s/fade,(lengths[-1]-s)/fade))
            for j,(x,y,z) in enumerate(row):
                lateral = (j-center)/center
                vertices.append((x,y,z+crown*ramp*(1-lateral*lateral)))
                values = ((x,y) if uv_mode=="world" else
                          (s,dist(row[0][:2],(x,y))))
                uv.append(tuple(v/uv_scale for v in values))
            if i:
                for j in range(count-1):
                    a = (i-1)*count+j
                    faces.extend(((a,a+count,a+count+1),(a,a+count+1,a+1)))
        if any(cross(*(vertices[i] for i in f))<=1e-8 for f in faces):
            raise ValueError("Road strip folds or contains a degenerate face")
        return RoadMesh(tuple(vertices),tuple(faces),tuple(uv),("deck",)*len(faces))

    def roadside(self, rows, width, rise, kind):
        """Create two separately owned roadside strips with exact inner rails."""
        if kind not in ("shoulder","sidewalk") or not isfinite(rise) or not isfinite(width) or width<=0:
            raise ValueError("Invalid shoulder or sidewalk cross section")
        strips = []
        for index in (0,-1):
            band = []
            for row in rows:
                a,b = row[index],row[-index-1]
                span = dist(a[:2],b[:2])
                if span<1e-7:
                    raise ValueError("Road edge has no cross-section width")
                outer = (a[0]+width*(a[0]-b[0])/span,a[1]+width*(a[1]-b[1])/span,a[2]+rise)
                left,right = (outer,a) if index==0 else (a,outer)
                middle = tuple(interpolate(u,v,.5) for u,v in zip(left,right))
                band.append((left,middle,right))
            mesh = self.build(band)
            strips.append(RoadMesh(mesh.vertices,mesh.faces,mesh.uv,(kind,)*len(mesh.faces)))
        return tuple(strips)


class RoadSegmentPlacer:
    def align(self, sockets, rows, **limits):
        return next(self.alignments(sockets,rows,**limits),None)

    def alignments(self, sockets, rows, *, xy=.15, z=.025, angle=8, width=.10):
        """Find the unscaled yaw and translation that fit two surveyed end sections."""
        if len(sockets)!=2 or len(rows)<2:
            return
        middle = len(rows[0])//2
        a,b = rows[0][middle],rows[-1][middle]
        tangent = [heading(rows[1][middle],a),heading(rows[-2][middle],b)]
        targets = [abs((r[-1][1]-r[0][1])*cos(t)-(r[-1][0]-r[0][0])*sin(t))
                   for r,t in zip((rows[0],rows[-1]),tangent)]
        for order in (sockets,sockets[::-1]):
            start,end = [k["position"] for k in order]
            if dist(start[:2],end[:2])<1e-7:
                continue
            yaw = heading(a,b)-heading(start,end)
            c,s = cos(yaw),sin(yaw)
            origin = (a[0]-(c*start[0]-s*start[1]),a[1]-(s*start[0]+c*start[1]),a[2]-start[2])
            px,py,pz = self.transform(end,origin,yaw)
            errors = [angular(yaw+atan2(k["direction"][1],k["direction"][0]),t)
                      for k,t in zip(order,tangent)]
            if (hypot(px-b[0],py-b[1])<=xy and abs(pz-b[2])<=z and max(errors)<=angle and
                    all(abs(k["width"]-want)<=width*want for k,want in zip(order,targets))):
                yield {"position":origin,"yaw":yaw,"quaternion":(0.,0.,-sin(yaw/2),cos(yaw/2)),
                       "max_angle_error":max(errors),"end_xy_error":hypot(px-b[0],py-b[1]),
                       "end_z_error":abs(pz-b[2])}

    @staticmethod
    def transform(p,origin,yaw):
        c,s = cos(yaw),sin(yaw)
        return origin[0]+c*p[0]-s*p[1],origin[1]+s*p[0]+c*p[1],origin[2]+p[2]

    def assemble(self, rows, assets, *, site_check=None):
        """Find a deterministic sequence whose measured decks cover successive stations."""
        ordered = sorted((a for a in assets if a.get("eligible")),key=lambda a:a["key"])
        paths = {len(rows)-1: [([],None)]}
        validator = RoadCollisionValidator()
        order = lambda chain:(len(chain),[i["key"] for i in chain])
        for first in range(len(rows)-2,-1,-1):
            options = []
            for last in sorted(paths):
                if last<=first:
                    continue
                span = rows[first:last+1]
                intended = None
                for asset in ordered:
                    for fit in self.alignments(asset["sockets"],span):
                        if intended is None:
                            intended = RoadMeshGenerator().build(span)
                        surfaces = [[tuple(self.transform(p,fit["position"],fit["yaw"]) for p in f)
                                     for f in asset[layer] if abs(cross(*f))>1e-8]
                                    for layer in ("render","collision")]
                        try:
                            validator.coverage(intended,surfaces)
                            if site_check:
                                site_check(surfaces)
                        except ValueError:
                            continue
                        compatible = [tail for tail,next_faces in paths[last] if next_faces is None or
                                      validator.seam_matches(rows[last],surfaces,next_faces)]
                        if compatible:
                            placement = {"key":asset["key"],"id":asset["id"],"name":asset["name"],
                                         "first":first,"last":last,**fit}
                            options.append(([placement,*min(compatible,key=order)],surfaces))
            if options:
                paths[first] = options
        return min((chain for chain,_ in paths.get(0,())),key=order,default=None)


class JunctionGenerator:
    def build(self, boundary, *, max_grade=.10):
        """Fill a surveyed, cyclic simple junction ring. Adjacent roads share its sockets."""
        points = tuple(tuple(p) for p in boundary)
        if not finite(points):
            raise ValueError("Junction requires finite XYZ boundary vertices")
        return self.surface(points,triangulate_polygon(points),max_grade)

    def ring(self, outer, island, *, max_grade=.10):
        if len(outer)!=len(island) or len(island)<4 or not finite((*outer,*island)):
            raise ValueError("Roundabout needs paired outer and island rings")
        n = len(outer)
        points = tuple(outer)+tuple(island)
        faces = []
        for a in range(n):
            b = (a+1)%n
            faces.extend(((a,b,b+n),(a,b+n,a+n)))
        result = self.surface(points,faces,max_grade)
        RoadCollisionValidator().no_overlaps(result.triangles())
        return result

    @staticmethod
    def surface(points,faces,max_grade):
        for f in faces:
            a,b,c = (points[i] for i in f)
            span = cross(a,b,c)
            if span<=1e-8:
                raise ValueError("Junction face is inverted or degenerate")
            slope = hypot((b[2]-a[2])*(c[1]-a[1])-(c[2]-a[2])*(b[1]-a[1]),
                          (b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2]))/span
            if slope>max_grade:
                raise ValueError("Junction sockets require incompatible grades or levels")
        return RoadMesh(tuple(points),tuple(faces),tuple((x/10,y/10) for x,y,z in points),
                        ("junction",)*len(faces))


class BridgeGenerator:
    def build(self, rows, *, envelope, span_limit, clearance, depth, max_grade=.08):
        """Design a bounded single-span deck over a surveyed exclusion or lower structure."""
        if not envelope or not all(isfinite(n) and n>0 for n in (span_limit,clearance,depth,max_grade)):
            raise ValueError("Bridge needs surveyed clearance, a span budget and a deck depth")
        mesh = RoadMeshGenerator().build(rows)
        info = RoadCollisionValidator().profile(rows,max_grade=max_grade,max_turn=20)
        if info["length"]>span_limit:
            raise ValueError("Bridge exceeds its single-span budget")
        minimum = RoadTerrainIntegrator().clearance(mesh,envelope,depth,clearance)
        if minimum is None:
            raise ValueError("Proposed bridge deck misses its surveyed lower envelope")
        return mesh,{"length":info["length"],"min_clearance":minimum,"deck_depth_for_clearance":depth,
                     "status":"design only; structural members and runtime qualification required"}


class RoadTerrainIntegrator:
    def join(self, rows, terrain_rows, *, tolerance=.00001):
        if (not rows or len(rows)!=len(terrain_rows) or
                any(len(r)<2 or len(t)!=2 or not finite((r[0],r[-1],*t))
                    for r,t in zip(rows,terrain_rows))):
            raise ValueError("Road and terrain station grids differ")
        residual = max(dist(a,b) for road,terrain in zip(rows,terrain_rows)
                       for a,b in zip((road[0],road[-1]),terrain))
        if residual>tolerance:
            raise ValueError("Road and terrain boundary rails disagree")
        return {"stations":len(rows),"max_boundary_delta":residual}

    def clearance(self, deck, obstacles, depth, required):
        values = [height_at(p,top)-height_at(p,obstacle)-depth
                  for top in deck.triangles() for obstacle in obstacles if abs(cross(*obstacle))>1e-8
                  for overlap in [triangle_overlap(top,obstacle)] if area(overlap)>1e-8 for p in overlap]
        lowest = min(values,default=None)
        if lowest is not None and lowest<required:
            raise ValueError("Road deck violates the lower-level clearance")
        return lowest


class RoadCollisionValidator:
    def seam_matches(self, row, previous, following, tolerance=.025):
        surfaces = [*previous,*following]
        for a,b in zip(row,row[1:]):
            cuts = {0.,1.}
            for surface in surfaces:
                for face in surface:
                    for u,v in zip(face,(*face[1:],face[0])):
                        cuts.update(t for t,_ in contacts(a,b,u,v))
            ordered = sorted(cuts)
            probes = ordered+[(u+v)/2 for u,v in zip(ordered,ordered[1:])]
            for t in probes:
                x,y = (interpolate(u,v,t) for u,v in zip(a[:2],b[:2]))
                heights = [list(point_heights(x,y,surface)) for surface in surfaces]
                if any(not values for values in heights):
                    return False
                if max(map(max,heights))-min(map(min,heights))>tolerance:
                    return False
        return True

    def profile(self, rows, *, max_grade, max_turn, max_crossfall=.08):
        if len(rows)<2 or any(len(r)!=len(rows[0]) or len(r)<3 or not finite(r) for r in rows):
            raise ValueError("Invalid road station profile")
        middle = len(rows[0])//2
        center = [r[middle] for r in rows]
        lengths = [dist(a[:2],b[:2]) for a,b in zip(center,center[1:])]
        headings = [heading(a,b) for a,b in zip(center,center[1:])]
        turns = [angular(a,b) for a,b in zip(headings,headings[1:])]
        tracks = [(abs(p[2]-q[2]),dist(p[:2],q[:2])) for a,b in zip(rows,rows[1:]) for p,q in zip(a,b)]
        if min(lengths)<1e-7 or min(d for _,d in tracks)<1e-7:
            raise ValueError("Road profile has duplicate stations or wheel-track samples")
        grades = [abs(a[2]-b[2])/d for a,b,d in zip(center,center[1:],lengths)]
        max_deck_grade = max(z/d for z,d in tracks)
        if max_deck_grade>max_grade or max(turns,default=0)>max_turn:
            raise ValueError("Road exceeds the longitudinal grade or station turn limit")
        if not isfinite(max_crossfall) or max_crossfall<0:
            raise ValueError("Road crossfall limit must be finite and nonnegative")
        lateral = [(abs(a[2]-b[2]),dist(a[:2],b[:2])) for row in rows for a,b in zip(row,row[1:])]
        if min(d for _,d in lateral)<1e-7:
            raise ValueError("Road profile has duplicate lateral samples")
        crossfall = max(z/d for z,d in lateral)
        if crossfall>max_crossfall:
            raise ValueError(f"Road crossfall {crossfall:.4f} exceeds {max_crossfall:.4f}")
        widths = [abs(sum((b-a)*k for a,b,k in zip(r[0],r[-1],n)))
                  for r,(_,n) in zip(rows,local_frames(center))]
        return {"length":sum(lengths),"max_center_grade":max(grades),"max_wheel_track_grade":max_deck_grade,
                "max_station_turn_degrees":max(turns,default=0),"width_range":[min(widths),max(widths)],
                "max_crossfall":crossfall,"crossfall_limit":max_crossfall}

    def no_overlaps(self,triangles):
        for i,face in enumerate(triangles):
            if any(area(triangle_overlap(face,prior))>1e-7 for prior in triangles[:i]):
                raise ValueError("Generated road faces overlap in plan")

    def coverage(self, intended, surfaces, tolerance=.025):
        """Compare whole projected triangles instead of assuming bounds imply support."""
        target = intended.triangles()
        for surface in surfaces:
            self.no_overlaps(surface)
            covered = [0.]*len(target)
            for face in surface:
                size = 0.
                for n,required in enumerate(target):
                    poly = triangle_overlap(required,face)
                    overlap = area(poly)
                    if overlap<=1e-8:
                        continue
                    if any(abs(height_at(p,face)-height_at(p,required))>tolerance for p in poly):
                        raise ValueError("Road module support deviates from design elevation")
                    covered[n] += overlap
                    size += overlap
                if abs(size-area(face))>1e-5:
                    raise ValueError("Road module spills outside the surveyed corridor")
            if any(abs(a-area(f))>1e-5 for a,f in zip(covered,target)):
                raise ValueError("Road module leaves an unsupported gap")
