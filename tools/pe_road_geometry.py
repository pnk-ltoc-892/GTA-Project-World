"""Bounded road-surface checks and topology geometry in game units."""
from math import ceil, hypot, isfinite
from struct import iter_unpack, unpack_from

import pe_world_formats as fmt


def normal(a, b, c):
    u, v = [tuple(y-x for x,y in zip(a,p)) for p in (b,c)]
    return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])


def col_triangles(payload, offset, expected):
    if offset < 0 or offset + 108 > len(payload):
        raise fmt.FormatError("COL record header outside asset")
    magic, size, raw = unpack_from("<4sI22s", payload, offset)
    header = {b"COL2":108,b"COL3":120}.get(magic)
    end = offset + 8 + size
    if not header or end > len(payload) or end < offset+header or fmt.name(raw).casefold() != expected.casefold():
        raise fmt.FormatError("unsupported or mismatched COL2/COL3 record")
    count, = unpack_from("<H",payload,offset+76)
    verts, faces = (offset+4+i for i in unpack_from("<2I",payload,offset+96))
    if not count:
        return []
    if not offset+header <= verts <= faces or faces+count*8 > end:
        raise fmt.FormatError("COL face/vertex extent outside record")
    indices = list(iter_unpack("<3H2B",payload[faces:faces+count*8]))
    vertices_end = verts+6*(1+max(max(row[:3]) for row in indices))
    if vertices_end > faces:
        raise fmt.FormatError("COL vertex index outside record")
    vertices = [tuple(v/128 for v in point) for point in iter_unpack("<3h",payload[verts:vertices_end])]
    return [tuple(vertices[i] for i in row[:3]) for row in indices]


def render_triangles(payload, *, upward_only=True):
    output = []
    for frames, geos, atomics, _ in fmt.dff_clumps(payload):
        if geos and not atomics:
            raise fmt.FormatError("render mesh lacks atomic transforms")
        for frame, mesh in atomics:
            if not 0 <= mesh < len(geos):
                raise fmt.FormatError("invalid render atomic binding")
            version, geometry = geos[mesh]
            body, flags, count, _, _, start = fmt.geometry_layout(geometry,version)
            if flags & 0x01000000 or start+count*8 > len(body):
                raise fmt.FormatError("unsupported render face layout")
            points, _ = fmt.geometry(geometry,version)
            vertices = [fmt.frame_point(frames,frame if frames else -1,p) for p in points]
            for b,a,_,c in iter_unpack("<4H",body[start:start+count*8]):
                if max(a,b,c)>=len(vertices):
                    raise fmt.FormatError("render triangle index exceeds vertex count")
                p,q,r = (vertices[i] for i in (a,b,c))
                if not upward_only or (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]) > 1e-9:
                    output.append((p,q,r))
    return output


def point_heights(x, y, triangles):
    for a,b,c in triangles:
        bx,by = b[0]-a[0],b[1]-a[1]
        cx,cy = c[0]-a[0],c[1]-a[1]
        dx,dy = x-a[0],y-a[1]
        determinant = bx*cy-by*cx
        if abs(determinant) < 1e-8:
            continue
        u,v = (dx*cy-dy*cx)/determinant,(bx*dy-by*dx)/determinant
        if min(u,v,1-u-v) >= -1e-6:
            yield a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])


def sections(sockets, render, collision, max_step=2, tolerance=.45):
    """Sample the deck center and two interior wheel traces at each station."""
    a,b = (s["position"] for s in sockets)
    dx,dy,dz = (v-u for u,v in zip(a,b))
    length = hypot(dx,dy)
    if length < 1 or length > 500:
        return False,False,0
    stations = max(1,ceil(length/max_step))
    render_ok = collision_ok = True
    for n in range(stations+1):
        f = n/stations
        width = (1-f)*sockets[0]["width"] + f*sockets[1]["width"]
        z = a[2]+f*dz
        for wheel in (-.3,0,.3):
            off = wheel*width/length
            x,y = a[0]+dx*f-dy*off,a[1]+dy*f+dx*off
            hits = [value for value in point_heights(x,y,render) if abs(value-z)<=tolerance]
            if not hits:
                render_ok = collision_ok = False
            elif not any(abs(hit-value)<=tolerance for value in point_heights(x,y,collision) for hit in hits):
                collision_ok = False
    return render_ok,collision_ok,3*(stations+1)


def intersection(a,b,c,d, inclusive=False):
    """Return fractional positions at a proper interior XY intersection."""
    ux,uy = b[0]-a[0],b[1]-a[1]
    vx,vy = d[0]-c[0],d[1]-c[1]
    cross = ux*vy-uy*vx
    if abs(cross)<1e-8:
        return None
    dx,dy = c[0]-a[0],c[1]-a[1]
    t,s = (dx*vy-dy*vx)/cross,(dx*uy-dy*ux)/cross
    if inclusive:
        return (t,s) if -1e-7<=t<=1+1e-7 and -1e-7<=s<=1+1e-7 else None
    return (t,s) if 1e-7<t<1-1e-7 and 1e-7<s<1-1e-7 else None


def distance_fraction(p,a,b):
    dx,dy = b[0]-a[0],b[1]-a[1]
    norm = dx*dx+dy*dy
    t = max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/norm)) if norm else 0
    return hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy),t


def contacts(a,b,c,d):
    cross = intersection(a,b,c,d,inclusive=True)
    if cross:
        return [cross]
    hits = []
    for p,t in ((a,0),(b,1)):
        dist,s = distance_fraction(p,c,d)
        if dist<.001:
            hits.append((t,s))
    for p,s in ((c,0),(d,1)):
        dist,t = distance_fraction(p,a,b)
        if dist<.001:
            hits.append((t,s))
    unique = sorted(set(hits))
    if len(unique)>1:
        # Sample inside collinear overlap as well as at the endpoints.
        unique.append(tuple((p+q)/2 for p,q in zip(unique[0],unique[-1])))
    return unique


def inside(x,y,polygon):
    parity = False
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:
            parity = not parity
    return parity


def finite_path(points, minimum=2, maximum=4096, unknown_z=False):
    if not isinstance(points, list) or not minimum <= len(points) <= maximum:
        raise ValueError("expected a path with 2–4096 XYZ points")
    for point in points:
        if (not isinstance(point, list) or len(point)!=3 or any(
                not isinstance(value,(int,float)) or isinstance(value,bool) or not isfinite(value)
                for index,value in enumerate(point) if not (unknown_z and index==2 and value is None))):
            raise ValueError("path vertices require finite XYZ coordinates")
    if any(hypot(a[0]-b[0],a[1]-b[1])<.001 for a,b in zip(points,points[1:])):
        raise ValueError("path has a zero-length XY segment")
    return points
