"""Generate terrain on a surveyed station grid with immutable boundary rails."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from math import dist, floor, hypot, isfinite, sqrt

from pe_road_geometry import distance_fraction, intersection, normal


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def height_at(point, triangle):
    a, b, c = triangle
    area = cross(a, b, c)
    return sum(v[2]*cross(point, p, q) for v, p, q in
               ((a, b, c), (b, c, a), (c, a, b))) / area


def triangle_overlap(a, b):
    """Return the convex XY intersection of two nonvertical triangles."""
    if any(max(p[i] for p in a) < min(p[i] for p in b) or
           max(p[i] for p in b) < min(p[i] for p in a) for i in (0, 1)):
        return []
    polygon = list(a)
    clip = b if cross(*b) > 0 else b[::-1]
    for p, q in zip(clip, (*clip[1:], clip[0])):
        result = []
        if not polygon:
            break
        for u, v in zip(polygon, (*polygon[1:], polygon[0])):
            x, y = cross(p, q, u), cross(p, q, v)
            if (x < 0) != (y < 0):
                result.append(tuple(u[i]+(v[i]-u[i])*x/(x-y) for i in (0, 1)))
            if y >= 0:
                result.append(v)
        polygon = result
    return polygon


def area(polygon):
    return abs(sum(cross(polygon[0], a, b) for a, b in zip(polygon[1:], polygon[2:]))) / 2


def triangulate_polygon(points):
    """Triangulate a simple XY ring, preserving its vertex indices."""
    xy = [tuple(p[:2]) for p in points]
    if len(xy)<3 or len(set(xy))!=len(xy) or not all(isfinite(v) for p in xy for v in p):
        raise ValueError("Polygon requires finite, distinct XY vertices")
    edges = list(zip(xy,(*xy[1:],xy[0])))
    for i,(a,b) in enumerate(edges):
        for j,(c,d) in enumerate(edges[i+2:],i+2):
            if (i,j)==(0,len(edges)-1):
                continue
            if (intersection(a,b,c,d,inclusive=True) or
                    min(distance_fraction(p,u,v)[0] for p,u,v in ((a,c,d),(b,c,d),(c,a,b),(d,a,b)))<=1e-10):
                raise ValueError("Polygon perimeter crosses or touches itself")
    signed = sum(cross(xy[0],a,b) for a,b in zip(xy[1:],xy[2:]))
    if abs(signed)<=1e-10:
        raise ValueError("Polygon has no area")
    ring = list(range(len(xy))) if signed>0 else list(reversed(range(len(xy))))
    faces = []
    while len(ring)>3:
        for j,b in enumerate(ring):
            a,c = ring[j-1],ring[(j+1)%len(ring)]
            triangle = [xy[i] for i in (a,b,c)]
            if cross(*triangle)<=1e-10:
                continue
            if any(min(cross(u,v,xy[k]) for u,v in zip(triangle,(*triangle[1:],triangle[0])))>=-1e-10
                   for k in ring if k not in (a,b,c)):
                continue
            faces.append((a,b,c))
            del ring[j]
            break
        else:
            raise ValueError("Polygon perimeter cannot be triangulated")
    if cross(*(xy[i] for i in ring))<=1e-10:
        raise ValueError("Polygon remainder has no area")
    faces.append(tuple(ring))
    return faces


def mesh_slopes(vertices, faces):
    for face in faces:
        x, y, z = normal(*(vertices[i] for i in face))
        if z <= 1e-8:
            raise ValueError("Terrain cell has an inverted or degenerate top face")
        yield hypot(x, y)/z


def interpolate(x, y, t):
    return x+(y-x)*t


def smooth(t):
    return t*t*(3-2*t)


@dataclass(frozen=True)
class TerrainProfile:
    amplitude: float
    wavelength: float
    max_slope: float
    texture: str | None
    uv_scale: float = 10

    def __post_init__(self):
        if not all(isfinite(n) for n in (self.amplitude, self.wavelength, self.max_slope, self.uv_scale)):
            raise ValueError("Non-finite terrain profile")
        if self.amplitude < 0 or min(self.wavelength, self.max_slope, self.uv_scale) <= 0:
            raise ValueError("Invalid terrain profile limits")


@dataclass(frozen=True)
class Landmass:
    """A row-major cell mask and its separately sourced spatial features."""
    states: tuple
    features: tuple

    def validate(self, rows, columns):
        categories = {"missing", "protected", "water", "unknown"}
        if len(self.states) != rows-1 or any(len(row) != columns-1 or
                                             set(row)-categories for row in self.states):
            raise ValueError("Terrain mask does not match its station grid")

    @classmethod
    def from_polygons(cls, rows, features):
        """Classify fully resolved cells. Mixed edges wait for a snapped boundary rail."""
        features = tuple(features)
        resolved = {"intended-land", "water", "protected", "unknown"}
        def triangles(poly):
            return [tuple(poly[i] for i in face) for face in triangulate_polygon(poly)]

        rings = []
        for feature in features:
            if feature["role"] not in resolved:
                continue
            poly = [tuple(p[:2]) for p in feature["polygon"]]
            if len(poly)>1 and poly[0]==poly[-1]:
                poly.pop()
            rings.append((feature["role"],triangles(poly)))

        def classify(cell):
            cell_faces = triangles(tuple(p[:2] for p in cell))
            cell_area = sum(map(area,cell_faces))
            tolerance = min(1e-10,cell_area*1e-8)
            hits = []
            for role,faces in rings:
                covered = sum(area(triangle_overlap(a,b)) for a in cell_faces for b in faces)
                if covered>tolerance:
                    hits.append((role,abs(covered-cell_area)<=tolerance))
            if ("protected",True) in hits:
                return "protected"
            if ("water",True) in hits and all(role in ("water","intended-land") for role,_ in hits):
                return "water"
            if hits and all(k == ("intended-land",True) for k in hits):
                return "missing"
            return "unknown"

        return cls(tuple(tuple(classify((a[j], b[j], b[j+1], a[j+1])) for j in range(len(a)-1))
                         for a,b in zip(rows, rows[1:])), features)


class ElevationSolver:
    """Interpolate cross sections between fixed rails and add tapering seeded detail."""
    def __init__(self, rails, divisions, seed, profile, pinned=(), approved_heights=None):
        self.rails = tuple(tuple(tuple(p) for p in row) for row in rails)
        self.divisions = tuple(divisions)
        self.seed, self.profile, self.pinned = seed, profile, frozenset(pinned)
        self.approved_heights = dict(approved_heights or {})
        if (len(self.rails) < 2 or not self.divisions or
                any(type(n) is not int or n < 1 for n in divisions) or
                any(len(row) != len(divisions)+1 or
                    any(len(p) != 3 or not all(map(isfinite, p)) for p in row) for row in self.rails)):
            raise ValueError("Invalid terrain rails or lateral divisions")
        if any(not (0<=i<len(self.rails) and 0<=j<=sum(self.divisions) and isfinite(z))
               for (i,j),z in self.approved_heights.items()):
            raise ValueError("Invalid approved terrain height")

    def noise(self, x, y):
        x, y = x/self.profile.wavelength, y/self.profile.wavelength
        i, j = floor(x), floor(y)
        def corner(u, v):
            block = sha256(f"{self.seed}:{u}:{v}".encode("ascii")).digest()
            return 2*int.from_bytes(block[:4], "little")/0xffffffff-1
        t, s = smooth(x-i), smooth(y-j)
        return interpolate(interpolate(corner(i, j), corner(i+1, j), t),
                           interpolate(corner(i, j+1), corner(i+1, j+1), t), s)

    def row(self, station):
        row = self.rails[station]
        points = [row[0]]
        for a, b, subdivisions in zip(row, row[1:], self.divisions):
            for k in range(1, subdivisions):
                t = k/subdivisions
                x, y, z = (interpolate(u, v, t) for u, v in zip(a, b))
                if station not in self.pinned:
                    z += self.profile.amplitude*4*t*(1-t)*self.noise(x, y)
                points.append((x, y, z))
            points.append(b)
        fixed = set()
        right = 0
        for width in self.divisions:
            fixed.add(right)
            right += width
        fixed.add(right)
        for j, point in enumerate(points):
            z = self.approved_heights.get((station,j),point[2])
            if j in fixed and z!=point[2]:
                raise ValueError("Approved terrain height conflicts with an edge anchor")
            points[j] = (*point[:2], z)
        return tuple(points)


@dataclass(frozen=True)
class TerrainMesh:
    vertices: tuple
    faces: tuple
    sides: int
    max_slope: float
    edges: tuple
    cells: tuple


class TerrainMeshBuilder:
    def build(self, solver, land, first, last, cliff_toes):
        columns = sum(solver.divisions)+1
        land.validate(len(solver.rails), columns)
        if not 0 <= first < last < len(solver.rails):
            raise ValueError("Invalid chunk station range")
        rows = {n: solver.row(n) for n in range(first, last+1)}
        vertices, faces, cells, indices = [], [], [], {}
        def vertex(key, point):
            if key not in indices:
                indices[key] = len(vertices)
                vertices.append(point)
            return indices[key]
        for n in range(first, last):
            for j, state in enumerate(land.states[n]):
                if state != "missing":
                    continue
                a, b, c, d = (vertex((i, k), rows[i][k]) for i, k in
                              ((n, j), (n+1, j), (n+1, j+1), (n, j+1)))
                faces.extend(((a, b, c), (a, c, d)))
                cells.append((n, j))
        if not faces:
            raise ValueError("Chunk has no generatable land cells")
        max_slope = max(mesh_slopes(vertices, faces))
        if max_slope > solver.profile.max_slope:
            raise ValueError(f"Terrain slope {max_slope:.3f} exceeds {solver.profile.max_slope:.3f}")
        edges = {}
        for side in (first, last):
            neighbor = first if side == first else last-1
            edges[side] = tuple((j, rows[side][j], rows[side][j+1])
                                for j, state in enumerate(land.states[neighbor]) if state == "missing")
        sides = 0
        for column, toes in sorted(cliff_toes.items()):
            if column not in (0, columns-1) or len(toes) != len(solver.rails):
                raise ValueError("Cliff toe must match an outside station rail")
            cell = 0 if column == 0 else columns-2
            for n in range(first, last):
                if land.states[n][cell] != "missing":
                    continue
                a, d = indices[n, column], indices[n+1, column]
                if any(not isfinite(toes[i]) or toes[i] >= rows[i][column][2] for i in (n, n+1)):
                    raise ValueError("Cliff toe must be below the surface")
                b, c = (vertex((i, column, "toe"), (*rows[i][column][:2], toes[i])) for i in (n, n+1))
                triangles = ((a, b, c), (a, c, d))
                faces.extend(triangles if column == 0 else (p[::-1] for p in triangles))
                sides += 2
            edges[first] += (("toe", column, (*rows[first][column][:2], toes[first])),)
            edges[last] += (("toe", column, (*rows[last][column][:2], toes[last])),)
        return TerrainMesh(tuple(vertices), tuple(faces), sides, max_slope,
                           tuple(edges.items()), tuple(cells))


class TerrainSeamValidator:
    def validate(self, chunks, expected):
        counts = Counter(cell for chunk in chunks for cell in chunk.cells)
        if set(counts) != expected or any(n != 1 for n in counts.values()):
            raise ValueError("Terrain coverage contains holes or duplicate cells")
        interior = []
        for a, b in zip(chunks, chunks[1:]):
            end, start = a.edges[-1], b.edges[0]
            if end != start:
                raise ValueError(f"Terrain chunks disagree at station {end[0]}")
            interior.append({"station": end[0], "segments": len(end[1]), "delta": 0})
        return interior


class TerrainGenerator:
    def __init__(self, solver, land, cliff_toes=None):
        self.solver, self.land = solver, land
        self.cliff_toes = cliff_toes or {}

    def chunk(self, first, last):
        return TerrainMeshBuilder().build(self.solver, self.land, first, last, self.cliff_toes)

    def select_mode(self, mesh, candidates):
        for asset in candidates:
            if self.qualify_reuse(mesh, asset["render"], asset["collision"]):
                return {"mode": "asset-reuse", "placement": asset["placement"]}
        return {"mode": "procedural", "mesh": mesh}

    def qualify_reuse(self, mesh, render, collision, tolerance=.025):
        """Test a candidate already rigidly transformed to world coordinates."""
        if not render or not collision or mesh.sides:
            return False
        target = [tuple(mesh.vertices[i] for i in f) for f in mesh.faces]
        for surface in (render, collision):
            if any(abs(cross(*f)) < 1e-8 for f in surface):
                return False
            coverage = [0.] * len(target)
            for face in surface:
                covered = 0.
                for n, required in enumerate(target):
                    overlap = triangle_overlap(face, required)
                    overlap_area = area(overlap)
                    if overlap_area > 1e-8:
                        if any(abs(height_at(p, face)-height_at(p, required)) > tolerance for p in overlap):
                            return False
                        coverage[n] += overlap_area
                        covered += overlap_area
                if abs(covered-area(face)) > 1e-6:
                    return False
            if any(abs(measured-area(face)) > 1e-6 for measured, face in zip(coverage, target)):
                return False
            # With per-face containment and no overlapping candidate interiors,
            # area totals prove coverage rather than allowing overlap to mask a hole.
            if any(area(triangle_overlap(a,b))>1e-8 for i,a in enumerate(surface) for b in surface[:i]):
                return False
            # Exact boundary sockets prevent T-junctions with a generated neighbor.
            edges = Counter(tuple(sorted((a, b))) for f in surface
                            for a, b in zip(f, (*f[1:], f[0])))
            for _, row in mesh.edges:
                if any(edges[tuple(sorted((a, b)))] != 1 for _, a, b in row):
                    return False
        return True


class TerrainMaterialMapper:
    def map(self, mesh, profile, origin, wall_texture):
        if profile.texture is None:
            raise ValueError("Terrain profile needs a verified source texture before export")
        # Copy wall rim vertices so the vertical UV projection cannot change top UVs or normals.
        points, faces = [], []
        uv, materials, indices = [], [], {}
        first_wall = len(mesh.faces)-mesh.sides
        textures = tuple(dict.fromkeys((profile.texture, wall_texture)))
        for n, face in enumerate(mesh.faces):
            wall = n >= first_wall
            material = textures.index(wall_texture if wall else profile.texture)
            packed = []
            for index in face:
                key = index, wall
                if key not in indices:
                    x, y, z = mesh.vertices[index]
                    indices[key] = len(points)
                    points.append(tuple(v-o for v, o in zip((x, y, z), origin)))
                    uv.append(((x+y if wall else x)/profile.uv_scale,
                               (z if wall else y)/profile.uv_scale))
                packed.append(indices[key])
            faces.append(tuple(packed))
            materials.append(material)
        totals = [[0., 0., 0.] for _ in points]
        for face in faces:
            n = normal(*(points[i] for i in face))
            if sqrt(sum(v*v for v in n)) <= 1e-8:
                raise ValueError("Terrain contains a degenerate mesh face")
            for i in face:
                totals[i] = [a+b for a, b in zip(totals[i], n)]
        # For the top, compute normals from the shared solved grid in the export adapter.
        normals = [tuple(v/dist(n, (0, 0, 0)) for v in n) for n in totals]
        return points, faces, uv, normals, textures, materials, indices
