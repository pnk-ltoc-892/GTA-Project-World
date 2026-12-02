"""Logical graph algorithms using authoritative FLA4 addresses."""
from collections import Counter, defaultdict
from math import acos, cos, degrees, floor, hypot, radians

from pe_road_geometry import inside, intersection


class BoundsGrid:
    def __init__(self, cell):
        self.cell = cell
        self.cells = defaultdict(list)
        self.large = []

    def bins(self, bounds):
        x0,y0,x1,y1 = (floor(value/self.cell) for value in bounds)
        if (x1-x0+1)*(y1-y0+1)>4096:
            return None
        return [(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]

    def add(self, bounds, value):
        cells = self.bins(bounds)
        if cells is None:
            self.large.append(value)
        else:
            for key in cells:
                self.cells[key].append(value)

    def query(self, bounds):
        cells = self.bins(bounds)
        values = set(self.large)
        for cell in cells if cells is not None else self.cells:
            values.update(self.cells.get(cell,()))
        return values


def extent(points, margin=0):
    xs,ys = zip(*(p[:2] for p in points))
    return min(xs)-margin,min(ys)-margin,max(xs)+margin,max(ys)+margin


def segment_index(nodes,edges):
    segments = {key:(nodes[key[0]],nodes[key[1]]) for key in sorted({tuple(sorted(e)) for e in edges})
                if nodes[key[0]][:2]!=nodes[key[1]][:2]}
    grid = BoundsGrid(48)
    for key,points in segments.items():
        grid.add(extent(points),key)
    return segments,grid


def reachable(adjacent, root):
    if root is None:
        return set()
    seen, stack = {root},[root]
    while stack:
        for node in adjacent.get(stack.pop(),()):
            if node not in seen:
                seen.add(node)
                stack.append(node)
    return seen


def components(adjacency):
    mapping, sizes = {},{}
    for root in sorted(adjacency):
        if root in mapping:
            continue
        members = reachable(adjacency,root)
        sizes[root] = len(members)
        mapping.update(dict.fromkeys(members,root))
    return mapping,sizes


def nav_key(node):
    return f"fla4:{node//65536}:{node%65536}"


def graph(world, vehicle=True):
    rows = list(world.execute("SELECT id,tile,slot,x,y,z,flags FROM node WHERE vehicle=? ORDER BY id",
                              (int(vehicle),)))
    if any(row["id"]!=row["tile"]*65536+row["slot"] for row in rows):
        raise ValueError("index contains invalid FLA4 node addresses")
    nodes = {row["id"]:(row["x"],row["y"],row["z"]) for row in rows}
    edges, invalid,duplicates = set(),0,0
    for a,b in world.execute("""
        SELECT l.source,l.destination FROM node_link l
        JOIN node a ON a.id=l.source JOIN node b ON b.id=l.destination
        WHERE a.vehicle=? AND b.vehicle=?
    """,(int(vehicle),int(vehicle))):
        if a==b:
            invalid += 1
        elif (a,b) in edges:
            duplicates += 1
        else:
            edges.add((a,b))
    metadata = {"nodes":len(nodes),"directed_edges":len(edges),"self_links":invalid,
                "duplicate_links":duplicates,
                "flags":{row["id"]:row["flags"] for row in rows}}
    return nodes,edges,metadata


def neighbors(nodes, edges):
    weak, directed, reverse = ({n:set() for n in nodes} for _ in range(3))
    for a,b in edges:
        weak[a].add(b)
        weak[b].add(a)
        directed[a].add(b)
        reverse[b].add(a)
    return weak,directed,reverse


def direction(a,b):
    dx,dy = b[0]-a[0],b[1]-a[1]
    length = hypot(dx,dy)
    return (dx/length,dy/length) if length else (0,0)


def angle(a,b):
    return degrees(acos(max(-1,min(1,a[0]*b[0]+a[1]*b[1]))))


def curve(a,b,da,db):
    arm = min(hypot(a[0]-b[0],a[1]-b[1])/3,40)
    c = [a[i]+da[i]*arm for i in range(2)]
    d = [b[i]+db[i]*arm for i in range(2)]
    points = [list(a)]
    for step in range(1,8):
        t = step/8
        s = 1-t
        points.append([s**3*a[i]+3*s*s*t*c[i]+3*s*t*t*d[i]+t**3*b[i]
                       for i in range(2)]+[a[2]+t*(b[2]-a[2])])
    return points+[list(b)]


def crossings(points, index, segments, clearance=3):
    found = []
    for a,b in zip(points,points[1:]):
        for key in sorted(index.query(extent((a,b)))):
            c,d = segments[key]
            hit = intersection(a,b,c,d)
            if hit:
                t,s = hit
                separation = abs(a[2]+t*(b[2]-a[2])-(c[2]+s*(d[2]-c[2])))
                found.append((key,round(separation,4),separation<clearance))
    return found


def proposals(nodes, weak, membership, sizes, segments, segment_grid, water, water_grid,
              min_distance=8, max_distance=180):
    by_end = BoundsGrid(max_distance)
    ends = {}
    for ident,neighbors in weak.items():
        if len(neighbors)!=1:
            continue
        upstream = next(iter(neighbors))
        p = nodes[ident]
        outward = direction(nodes[upstream],p)
        if outward==(0,0):
            continue
        ends[ident] = outward
        by_end.add(extent([p]),ident)
    for a in sorted(ends):
        p = nodes[a]
        for b in sorted(by_end.query(extent([p],max_distance))):
            if b<=a or sizes[membership[a]]<3 or sizes[membership[b]]<3:
                continue
            q = nodes[b]
            distance = hypot(p[0]-q[0],p[1]-q[1])
            if not min_distance<=distance<=max_distance:
                continue
            da,db = ends[a],ends[b]
            angles = [angle(da,direction(p,q)),angle(db,direction(q,p))]
            grade = abs(p[2]-q[2])/distance
            if max(angles)>35 or grade>.12:
                continue
            points = curve(p,q,da,db)
            hits = crossings(points,segment_grid,segments)
            same_component = membership[a]==membership[b]
            crossing = any(item[2] for item in hits)
            wet = [key for key in sorted(water_grid.query(extent(points))) if
                   any(inside(*point[:2],water[key]) for point in points) or
                   any(intersection(i,j,c,d) for i,j in zip(points,points[1:]) for c,d in
                       zip(water[key],water[key][1:]+water[key][:1]))]
            complexity = "structure survey" if wet or hits else "terrain survey"
            cost = distance+sum(angles)*2+grade*400+len(wet)*60+150*crossing+75*same_component
            evidence = {"endpoint_angles_degrees":angles,"endpoint_grade_hint":grade,
                        "score_basis":"geometric screening","distance":distance,
                        "source_components":[membership[a],membership[b]],
                        "same_component":same_component,"water_polygons":wet,
                        "crossings":[{"edge":[nav_key(n) for n in item[0]],"vertical_separation_hint":item[1],
                                      "potential_at_grade":item[2]} for item in hits],
                        "complexity":complexity,"score":round(cost,5)}
            yield a,b,points,evidence
