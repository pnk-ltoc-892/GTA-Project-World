"""Regional survey, land, road and district jobs for the world builder."""
from collections import Counter, defaultdict
from math import ceil, dist, floor, isfinite, sin

from pe_road_construction import BridgeGenerator, JunctionGenerator, RoadCollisionValidator, RoadMeshGenerator, RoadSegmentPlacer, fit_road_rails
from pe_terrain_engine import area, cross, height_at, mesh_slopes, triangulate_polygon
from pe_urban_engine import BuildingSelector, CityValidator, GroundSurface, UrbanPatternLibrary, key, seeded
from pe_urban_geometry import CityBlockExtractor, LocalStreetPlanner, ParcelGenerator, clip, intersect_convex, pieces, rect, ring, subtract

EPS = 1e-6


def extent(poly):
    return tuple(min(p[i] for p in poly) for i in (0, 1)) + tuple(max(p[i] for p in poly) for i in (0, 1))


class Spatial:
    def __init__(self, values, geometry, size=128):
        self.values, self.geometry, self.size = list(values), geometry, size
        self.bins = defaultdict(list)
        for i, value in enumerate(self.values):
            for cell in self.cells(geometry(value)):
                self.bins[cell].append(i)

    def cells(self, polygon):
        x, y, u, v = extent(polygon)
        for i in range(floor(x/self.size), floor(u/self.size)+1):
            for j in range(floor(y/self.size), floor(v/self.size)+1):
                yield i, j

    def query(self, polygon):
        return (self.values[i] for i in sorted({i for c in self.cells(polygon) for i in self.bins[c]}))


def polygons(values):
    return [p for polygon in values for p in pieces(polygon)]


def remove(poly, cutters):
    remaining = [poly]
    for cutter in cutters:
        remaining = subtract(remaining, cutter)
        if not remaining:
            break
    return remaining


def xyz(values):
    result = [tuple(v) for v in values]
    if any(len(p) != 3 or not all(map(isfinite, p)) for p in result):
        raise ValueError("Expected finite XYZ coordinates")
    return result


class Survey:
    """The approved survey records surfaces, uncertainty and surveyed absence separately."""
    def __init__(self, data):
        self.approval = data.get("approval")
        if not self.approval:
            raise ValueError("A scoped surface survey approval is required")
        self.domain = polygons(data.get("complete", []))
        self.unknown = Spatial(polygons(data.get("unknown", [])), lambda p: p)
        self.protected = Spatial(polygons(data.get("protected", [])), lambda p: p)
        self.water = Spatial(polygons(data.get("water", [])), lambda p: p)
        self.isolation = polygons(data.get("isolation", []))
        self.attachment_rails = data.get("attachment_rails", {})
        self.layers = {}
        for kind in ("terrain", "road"):
            for layer in ("render", "collision"):
                faces = [tuple(xyz(face)) for face in data.get(kind, {}).get(layer, [])]
                if any(len(f) != 3 or abs(cross(*f)) < EPS for f in faces):
                    raise ValueError("Survey must supply nondegenerate terrain or road top triangles")
                self.layers[kind, layer] = Spatial(faces, lambda p: p)

    def qualified(self, poly):
        return (not remove(poly, self.domain) and
                not any(intersect_convex(poly, q) for q in self.unknown.query(poly)))

    def faces(self, poly, kind, layer):
        return list(self.layers[kind, layer].query(poly))

    def support(self, poly, kind, height, tolerance):
        """Partition a convex cell by matched render and collision at the design level."""
        parts = []
        for layer in ("render", "collision"):
            occupied = []
            for triangle in self.faces(poly, kind, layer):
                projected = ring(triangle)
                overlap = intersect_convex(poly, projected)
                if overlap:
                    if any(abs(height_at(p, triangle)-height(p)) > tolerance for p in overlap):
                        return "uncertain", []
                    occupied.append(projected)
            parts.append(remove(poly, occupied))
        a, b = parts
        missing = [v for p in a for q in b if (v := intersect_convex(p, q))]
        if abs(sum(map(area, a))+sum(map(area, b))-2*sum(map(area, missing))) > 1e-5:
            return "uncertain", []
        return ("missing" if missing else "retained"), missing


def mesh_chunks(triangles, tile, maximum, offset=(0,0)):
    """Group faces by tile and split payloads while retaining shared coordinates."""
    bins = defaultdict(list)
    maximum = min(maximum,65535//3)
    for f in triangles:
        # Use the same binary grid as COL3 for world-space seam vertices.
        points = tuple(tuple(round(v*128)/128 for v in p) for p in f)
        if cross(*points) <= EPS:
            raise ValueError("Collision quantization collapses or reverses a generated face")
        cell = tuple(floor((sum(p[k] for p in points)/3+shift)/tile) for k,shift in enumerate((*offset,0)))
        bins[cell].append(points)
    for (i,j,h), faces in sorted(bins.items()):
        for start in range(0, len(faces), maximum):
            # A common per-tile origin preserves exact quantized contacts across groups.
            subset = faces[start:start+maximum]
            all_points = [p for f in subset for p in f]
            origin = tuple(floor((min(p[k] for p in all_points)+max(p[k] for p in all_points))/2)
                           for k in range(3))
            yield f"{i}.{j}.{h}.{start//maximum}", origin, subset


def surround_road(domain, dependencies, survey, height):
    """Tessellate one surveyed convex clearing against its serialized road perimeter."""
    if len(domain)!=1 or len(dependencies)!=1:
        raise ValueError("Road surround needs one convex clearing and one road")
    boundary = domain[0]
    if (not survey.qualified(boundary) or
        any(intersect_convex(boundary,q) for s in (survey.unknown,survey.protected,survey.water)
            for q in s.query(boundary)) or any(intersect_convex(boundary,ring(f))
            for kind,layer in survey.layers for f in survey.faces(boundary,kind,layer))):
        raise ValueError("Road surround requires a surveyed clearing free of existing geometry and water")
    perimeter = set()
    for _,_,faces in dependencies[0]["meshes"]:
        for face in faces:
            for a,b in zip(face,(*face[1:],face[0])):
                edge = tuple(a),tuple(b)
                if edge[::-1] in perimeter:
                    perimeter.remove(edge[::-1])
                elif edge in perimeter:
                    raise ValueError("Overlapping road triangles")
                else:
                    perimeter.add(edge)
    next_vertex = dict(perimeter)
    if not perimeter or len(next_vertex)!=len(perimeter):
        raise ValueError("Road needs a single simple exterior rail")
    first = current = min(next_vertex)
    rail = []
    while current in next_vertex:
        rail.append(current)
        current = next_vertex.pop(current)
    if next_vertex or current!=first:
        raise ValueError("Road surround cannot cover multiple boundaries")
    # Rays from the visibility kernel partition the annulus without cutting
    # any serialized road edge. This avoids independent rounding on either side.
    kernel = boundary
    for a,b in zip(rail,(*rail[1:],rail[0])):
        kernel = clip(kernel,lambda p:cross(a,b,p))
        if not kernel:
            raise ValueError("Split the road clearing at a bend without a visibility kernel")
    center = tuple(sum(p[k] for p in kernel)/len(kernel) for k in (0,1))
    outer = []
    for p in rail:
        hits = []
        for i,(a,b) in enumerate(zip(boundary,(*boundary[1:],boundary[0]))):
            start,end = cross(a,b,center),cross(a,b,p)
            if end<=0:
                raise ValueError("Road rail must lie strictly inside the clearing")
            if start>end:
                t = start/(start-end)
                hits.append((t,i,tuple(center[k]+t*(p[k]-center[k]) for k in (0,1))))
        t,i,xy = min(hits)
        outer.append((i,tuple(round(v*128)/128 for v in xy)))
    faces = []
    for i,a in enumerate(rail):
        j = (i+1)%len(rail)
        b = rail[j]
        side,p = outer[i]
        end,q = outer[j]
        arc = [p]
        while side!=end:
            side = (side+1)%len(boundary)
            arc.append(boundary[side])
        arc.append(q)
        upper = [(*v,height(v)) for v in arc]
        for tri in [*( (a,s,t) for s,t in zip(upper,upper[1:])),(a,upper[-1],b)]:
            if cross(*tri)<-EPS:
                raise ValueError("Serialized clearing rail reverses orientation")
            if cross(*tri)>EPS:
                faces.append(tri)
    return faces


def terrain_job(spec, survey, dependencies, budget):
    profile = spec["profile"]
    z, sx, sy = profile["plane"]
    datum = profile["datum"]
    pitch, tile = spec["spacing"], budget["tile"]
    amplitude, wave = profile.get("amplitude", 0), profile.get("wavelength", 1)
    if not all(map(isfinite, (z,sx,sy,pitch,amplitude,wave,*datum))) or not 0 < pitch <= tile or wave <= 0:
        raise ValueError("Invalid terrain profile or cell size")
    phase = seeded(spec.get("seed",0), "terrain") * 6.283185307
    road_faces = [f for result in dependencies for f in result.get("design_road", [])]
    roads = Spatial(road_faces, lambda f: f)
    blend = profile.get("road_grade_distance", spec.get("attachment_distance", 0))
    if not isfinite(blend) or blend < 0:
        raise ValueError("Invalid terrain attachment distance")

    def design(p):
        x, y = p[0]-datum[0], p[1]-datum[1]
        return z + sx*x + sy*y + amplitude*sin(x/wave+phase)*sin(y/wave+phase)

    def height(p):
        query = rect(p[0]-blend-EPS, p[1]-blend-EPS, p[0]+blend+EPS, p[1]+blend+EPS)
        candidates = []
        for face in (*roads.query(query), *survey.faces(query, "terrain", "collision")):
            for a, b in zip(face, (*face[1:], face[0])):
                dx,dy = b[0]-a[0],b[1]-a[1]
                scale = max(0., min(1., ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
                d = dist(p[:2], (a[0]+scale*dx,a[1]+scale*dy))
                candidates.append((d,a[2]+scale*(b[2]-a[2])))
        d,h = min(candidates,default=(float("inf"), 0.))
        weight = 1. if d <= EPS else max(0.,1-d/blend) if blend else 0.
        return h*weight+design(p)*(1-weight)

    areas = Counter()
    triangles = []
    domain = polygons(spec["polygons"])
    if spec.get("fit_serialized_road"):
        triangles = surround_road(domain,dependencies,survey,height)
        areas["generated"] = sum(area(f) for f in triangles)
        areas["excluded"] = sum(map(area,domain))-areas["generated"]
        domain = []
    for index, poly in enumerate(domain):
        if any(intersect_convex(poly, prior) for prior in domain[:index]):
            raise ValueError("Land polygons have overlapping ownership")
        x,y,u,v = extent(poly)
        for i in range(floor(x/pitch),ceil(u/pitch)):
            for j in range(floor(y/pitch),ceil(v/pitch)):
                cell = intersect_convex(poly, rect(i*pitch,j*pitch,(i+1)*pitch,(j+1)*pitch))
                if not cell:
                    continue
                cuts = [*survey.water.query(cell), *survey.protected.query(cell),
                        *(ring(f) for f in roads.query(cell))]
                cells = remove(cell,cuts)
                areas["excluded"] += area(cell) - sum(map(area,cells))
                for remaining in cells:
                    status, missing = survey.support(remaining,"terrain",height,spec.get("tolerance", .10))
                    if status == "uncertain" or (missing and not survey.qualified(remaining)):
                        areas["unresolved"] += area(remaining)
                        continue
                    lost = sum(map(area,missing))
                    areas["retained"] += area(remaining)-lost
                    areas["generated"] += lost
                    for polygon in missing:
                        vertices = [(*p,height(p)) for p in polygon]
                        triangles.extend(tuple(vertices[k] for k in f) for f in triangulate_polygon(vertices))
    meshes = list(mesh_chunks(triangles, tile, budget["faces_per_model"]))
    for _,_,faces in meshes:
        vertices = [p for f in faces for p in f]
        slopes = mesh_slopes(vertices, [(i,i+1,i+2) for i in range(0,len(vertices),3)])
        if max(slopes, default=0) > profile["max_slope"]:
            raise ValueError("Generated terrain exceeds the profile slope limit")
    return {"meshes": meshes,"material":spec["material"],"area":dict(areas),
            "unresolved":areas["unresolved"]>EPS}


def road_rows(spec, survey):
    rows = RoadMeshGenerator().sections(xyz(spec["centerline"]),spec["width"],spec.get("end_width",spec["width"]),
        max_step=min(2,spec.get("spacing",2)),elevation=spec.get("elevation"),
        max_grade=spec.get("max_grade",.08),lanes=spec.get("lanes",2))
    if "attachment_rails" in spec:
        start,end = (survey.attachment_rails[key] for key in spec["attachment_rails"])
        rows = fit_road_rails(rows,xyz(start),xyz(end),spec["attachment_blend"])
    RoadCollisionValidator().profile(rows,max_grade=spec.get("max_grade",.08),max_turn=spec.get("max_turn",30))
    return rows


def road_job(spec, survey, budget, stock_modules=()):
    material = spec["material"]
    design = RoadMeshGenerator()
    validator = RoadCollisionValidator()
    if spec.get("junction"):
        mesh = JunctionGenerator().build(xyz(spec["junction"]),max_grade=spec.get("max_grade",.08))
        patches = [mesh.triangles()]
        rows = None
    else:
        rows = road_rows(spec,survey)
        mesh = design.build(rows)
        count = 2*(len(rows[0])-1)
        faces = mesh.triangles()
        patches = [faces[i:i+count] for i in range(0,len(faces),count)]
    verdicts = []
    selected = []
    if survey.isolation:
        deck = [ring(face) for patch in patches for face in patch]
        intersects = any(intersect_convex(face,p) for face in deck for p in survey.isolation)
        if intersects and (not spec.get("local_only") or any(remove(f,survey.isolation) for f in deck)):
            raise ValueError("Road would enter or leave an intentionally isolated region")
    for faces in patches:
        statuses = set()
        additions = []
        for face in faces:
            poly = ring(face)
            if any(intersect_convex(poly,q) for q in survey.protected.query(poly)):
                statuses.add("uncertain")
                continue
            water = any(intersect_convex(poly,q) for q in survey.water.query(poly))
            status, missing = survey.support(poly,"road",lambda p:height_at(p,face),spec.get("tolerance",.05))
            if status == "missing" and (not survey.qualified(poly) or water and not spec.get("bridge")):
                status = "uncertain"
            if status == "missing":
                if abs(sum(map(area,missing))-area(poly)) > 1e-5:
                    statuses.add("retained")
                for polygon in missing:
                    vertices = [(*p,height_at(p,face)) for p in polygon]
                    additions.extend(tuple(vertices[k] for k in f) for f in triangulate_polygon(vertices))
            statuses.add(status)
        status = next(iter(statuses)) if len(statuses)==1 else (
            "uncertain" if "uncertain" in statuses else "partial")
        verdicts.append(status)
        if status != "uncertain":
            selected.extend(additions)
    if rows:
        for i, (a,b) in enumerate(zip(verdicts,verdicts[1:]),1):
            if {a,b} == {"missing","retained"}:
                row = rows[i]
                footprint = row
                measured = [survey.faces(footprint,"road",layer) for layer in ("render","collision")]
                if not validator.seam_matches(row,measured,[patches[i-1] if a=="missing" else patches[i]]):
                    raise ValueError("Generated road cannot attach to the existing road at the surveyed seam")
    structure = None
    if spec.get("bridge") and selected:
        if rows is None or set(verdicts)!={"missing"}:
            raise ValueError("Bridge requires a separately bounded missing span")
        bridge = spec["bridge"]
        lower = xyz([p for f in bridge["lower_faces"] for p in f])
        _, structure = BridgeGenerator().build(rows,envelope=[lower[i:i+3] for i in range(0,len(lower),3)],
                        span_limit=bridge["span_limit"],clearance=bridge["clearance"],depth=bridge["depth"])
        # The bounded kernel checks clearance only. Structural and engine qualification are separate.
    modular = []
    stock_surfaces = {}
    if stock_modules and rows and len(rows)<=100 and set(verdicts)=={"missing"} and structure is None:
        modular = RoadSegmentPlacer().assemble(rows,stock_modules) or []
        if modular:
            by_key = {m["key"]:m for m in stock_modules}
            stock_surfaces = {layer:[tuple(RoadSegmentPlacer.transform(p,fit["position"],fit["yaw"])
                                         for p in face) for fit in modular for face in by_key[fit["key"]][layer]]
                              for layer in ("render","collision")}
            selected = []
    sockets = {}
    if rows:
        sockets = {"start":[rows[0][0],rows[0][-1]],"end":[rows[-1][0],rows[-1][-1]]}
        for side in spec.get("retained_ends",[]):
            row = rows[0 if side=="start" else -1]
            if side not in sockets or not validator.seam_matches(
                row,[survey.faces(row,"road",layer) for layer in ("render","collision")],[]):
                raise ValueError(f"No retained render and collision at the {side} endpoint")
    elif spec.get("sockets"):
        vertices = [tuple(p) for p in spec["junction"]]
        for name,index in spec["sockets"].items():
            if type(index) is not int or not 0<=index<len(vertices):
                raise ValueError("Junction socket must identify a boundary edge")
            sockets[name] = [vertices[index],vertices[(index+1)%len(vertices)]]
    return {"meshes":list(mesh_chunks(selected,budget["tile"],budget["faces_per_model"])),
            "design_road":[f for status,patch in zip(verdicts,patches) if status!="uncertain" for f in patch],
            "material":material,"intervals":dict(Counter(verdicts)),"structure":structure,"sockets":sockets,
            "stock_placements":modular,
            "stock_surfaces":stock_surfaces,
            "unresolved":"uncertain" in verdicts or structure is not None}


class LocalGround:
    def __init__(self, render, collision):
        self.render = Spatial(render,lambda p:p)
        self.collision = Spatial(collision,lambda p:p)

    def support(self, polygon):
        return GroundSurface(list(self.render.query(polygon)),list(self.collision.query(polygon))).support(polygon)


def city_job(spec, survey, dependencies, style, candidates):
    street_input = spec["streets"]
    streets = LocalStreetPlanner().import_layout(street_input)
    roads = [f for job in dependencies if job["kind"]=="road" for _,_,faces in job.get("meshes",[]) for f in faces]
    layers = [[*survey.layers["road",layer].values,*roads,
               *(f for j in dependencies if j["kind"]=="road" for f in j.get("stock_surfaces",{}).get(layer,[]))]
              for layer in ("render","collision")]
    road_surface = LocalGround(*layers)
    for street in streets:
        mesh_builder = RoadMeshGenerator()
        rows = mesh_builder.sections(street["points"],street["width"],street["width"],max_step=2)
        for face in mesh_builder.build(rows).triangles():
            polygon = ring(face)
            try:
                heights = road_surface.support(polygon)
            except ValueError as exc:
                raise ValueError(f"Street {street['id']} lacks continuous road support: {exc}") from exc
            if max(heights)>max(p[2] for p in face)+.06 or min(heights)<min(p[2] for p in face)-.06:
                raise ValueError(f"Street {street['id']} support is at another level")
    blocks = CityBlockExtractor().extract(streets,ring(spec["boundary"]),eligible_level=spec.get("level",0))
    exclusions = [{"polygon":p} for s in streets for p in s["reserved"]]
    for source in (survey.unknown,survey.protected,survey.water):
        exclusions.extend({"polygon":p} for p in source.values)
    exclusions.extend({"polygon":p} for p in spec.get("exclusions",[]))
    ground_faces = [f for job in dependencies for _,_,faces in job.get("meshes",[]) for f in faces
                    if job["kind"]=="terrain"]
    if "developable" in spec:
        # Approved land-use polygons are additive; all other parts of the district are reserved.
        reserve = remove_polygons(spec["boundary"],polygons(spec["developable"]))
        exclusions.extend({"polygon":p} for p in reserve)
    ground = LocalGround([*survey.layers["terrain","render"].values,*ground_faces],
                         [*survey.layers["terrain","collision"].values,*ground_faces])
    locks = {p["parcel"]:p for p in spec.get("locked_placements",[])}
    if len(locks)!=len(spec.get("locked_placements",[])):
        raise ValueError("A city parcel is locked more than once")
    if {p["asset"] for p in locks.values()}-{a["key"] for a in candidates}:
        raise ValueError("A locked placement no longer resolves to a qualified building")
    usage = Counter(p["asset"] for p in locks.values())
    placements, unresolved, planned = list(locks.values()), [], []
    for b in blocks:
        b["key"] = key(spec["id"],b["level"],b["polygon"])
        if spec.get("blocks") and b["key"] not in spec["blocks"]:
            continue
        parcels,residual,available = ParcelGenerator().subdivide(b,exclusions,style)
        for p in parcels:
            p["key"] = key(b["key"],p["street"],p["frontage"],p["polygon"])
        b.update(parcels=parcels,residual=residual,available=available)
        planned.append(b)
        selected = sorted(parcels,key=lambda p:(seeded(spec.get("seed",0),p["key"]),p["key"]))
        targets = {p["key"] for p in selected[:round(len(parcels)*style["density"])]}
        for p in parcels:
            placed = locks.get(p["key"])
            if placed is None and p["key"] in targets:
                eligible = survey.qualified(p["buildable"])
                if eligible:
                    placed, _ = BuildingSelector().select(p,candidates,ground,style,spec.get("seed",0),
                                                            usage,placements,spec["scoring"])
                if placed:
                    usage[placed["asset"]] += 1
                    placements.append(placed)
                else:
                    unresolved.append(p["key"])
            p["reservations"] = UrbanPatternLibrary().reserve(p,placed,style)
    if set(locks)-{p["key"] for b in planned for p in b["parcels"]}:
        raise ValueError("A locked building no longer has its original parcel")
    metrics = CityValidator().validate(planned,placements,exclusions,style,spec["max_instances"],ground,candidates)
    if spec.get("blocks") and set(spec["blocks"]) != {b["key"] for b in planned}:
        raise ValueError("Requested block keys do not match this district revision")
    return {"blocks":planned,"placements":placements,"unresolved_parcels":unresolved,
            "metrics":metrics,"unresolved":bool(unresolved) or not planned or not any(b["parcels"] for b in planned)}


def remove_polygons(boundary, cutters):
    return [q for p in pieces(boundary) for q in remove(p, cutters)]


