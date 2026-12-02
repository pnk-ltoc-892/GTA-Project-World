"""District allocation and geometry-qualified building placements."""
from collections import Counter
from hashlib import sha256
from math import atan2, cos, dist, isfinite, pi, sin

import pe_world_formats as fmt
from pe_asset_registry import dump, style_reports
from pe_road_geometry import point_heights
from pe_terrain_engine import area, cross, height_at
from pe_urban_geometry import EPS, clip, contained, covered_frontage, intersect_convex, overlaps, pieces


def key(*parts):
    return sha256(dump(parts).encode("ascii")).hexdigest()[:20]


def seeded(seed,*parts):
    return int(key(seed,*parts),16)/16**20


class CityStyleManager:
    def __init__(self, data, registry):
        self.data = data
        self.registry = registry

    def get(self, name):
        if name not in self.data["styles"]:
            raise ValueError(f"Unknown city style {name}")
        fields = {**self.data["parcel_defaults"],**self.data["styles"][name]}
        if not (0<fields["min_width"]<=fields["plot_width"]<=fields["max_width"] and
                0<fields["min_depth"]<=fields["max_depth"] and
                0<=fields["density"]<=1 and fields["max_height"]>0 and fields["max_repeat"]>=1):
            raise ValueError("Invalid city style distribution or limits")
        measured = style_reports(self.registry, fields["reference"])
        return {**fields,"id":name,"observed":measured["measured"],
                "observation_method": measured["method"],
                "design_note":"Setbacks, use, density and frontage orientation are design choices."}


class DistrictGenerator:
    def assign(self, block, context, available, override=None):
        if override is not None:
            if override not in available:
                raise ValueError("Manual district style is unavailable")
            return override
        # Candidate scores stay separate from measured site facts.
        scores = {"downtown":2*context["existing_density"]+context["major_road"],
                  "low-rise":1.2+context["existing_density"]-context["slope"],
                  "suburban":1.15-context["existing_density"]-context["major_road"]*.5,
                  "commercial":context["major_road"]+context["entrance"],
                  "industrial":context["major_road"]+context["freight"]-2*context["slope"],
                  "coastal":2*context["coast"]-context["slope"],
                  "rural-town":1.1-context["existing_density"]-context["major_road"],
                  "warehouse":1.6*context["freight"]+context["major_road"]-context["slope"],
                  "mixed-use":context["major_road"]+context["existing_density"]}
        return min(available,key=lambda k:(-scores[k],k))


class GroundSurface:
    def __init__(self, render, collision, tolerance=.06):
        self.render,self.collision = render,collision
        self.tolerance = tolerance

    def height(self, p):
        visible = list(point_heights(*p,self.render))
        contacts = list(point_heights(*p,self.collision))
        if not visible or not contacts or max(visible)-min(visible)>self.tolerance:
            raise ValueError("ground is absent or has multiple surface levels")
        z = max(visible)
        options = [h for h in contacts if abs(h-z)<=self.tolerance]
        if not options or max(contacts)-z>self.tolerance:
            raise ValueError("ground render and collision disagree")
        return min(options,key=lambda h:abs(h-z))

    def support(self, footprint):
        layers = []
        for surfaces in (self.render,self.collision):
            covered = []
            for tri in surfaces:
                winding = cross(*tri)
                if abs(winding)<=EPS:
                    continue
                face = tuple(p[:2] for p in (tri if winding>0 else tri[::-1]))
                clipped = intersect_convex(footprint,face)
                if clipped:
                    covered.append((clipped,tri))
            if (abs(sum(area(p) for p,_ in covered)-area(footprint))>1e-5 or
                    any(intersect_convex(a,b) for i,(a,_) in enumerate(covered) for b,_ in covered[:i])):
                raise ValueError("ground surface leaves a hole or overlapping foundation coverage")
            layers.append(covered)
        support = {}
        for rendered,render_tri in layers[0]:
            for collidable,col_tri in layers[1]:
                for p in intersect_convex(rendered,collidable):
                    visual,contact = height_at(p,render_tri),height_at(p,col_tri)
                    if abs(visual-contact)>self.tolerance:
                        raise ValueError(f"ground render and collision disagree at {p}")
                    if p in support and abs(support[p]-contact)>self.tolerance:
                        raise ValueError(f"ground has inconsistent levels at {p}")
                    support[p] = contact
        if not support:
            raise ValueError("ground has no shared render and collision coverage")
        return list(support.values())


class UrbanPatternLibrary:
    # These are reservable land-use patterns. Furniture and detail ownership carry to Phase 10.
    PATTERNS = {
        "downtown":("apartment and civic frontage",("public forecourt","service access")),
        "low-rise":("house and garden",("front approach","back garden","fence line")),
        "suburban":("house and driveway",("pedestrian approach","front garden","parking")),
        "commercial":("shop and parking",("pedestrian frontage","parking and deliveries")),
        "industrial":("industrial yard",("loading","service access")),
        "coastal":("coastal frontage",("public access","shore setback")),
        "rural-town":("small-town housing",("front yard","shared green")),
        "warehouse":("warehouse and loading",("truck apron","parking")),
        "mixed-use":("mixed-use frontage",("shared open space","pedestrian approach")),
    }

    def describe(self, style):
        title,reservations = self.PATTERNS[style["id"]]
        return {"pattern":title,"reservations":reservations,
                "observed_co_occurrences":style["observed"]["neighbor_combinations"][:3],
                "provenance":"Reservation pattern is a design. Co-occurrences are measured in Phase 4 cells."}

    def reserve(self, parcel, placement, style):
        if placement is None:
            return []
        a,b = parcel["frontage"]
        depth = parcel["inward"]
        span = (depth[1],-depth[0])
        middle = tuple((x+y)/2 for x,y in zip(a,b))
        def coordinate(p,axis):
            return sum((x-y)*v for x,y,v in zip(p,middle,axis))
        front = min(coordinate(p,depth) for p in placement["footprint"])
        rear = max(coordinate(p,depth) for p in placement["footprint"])
        access = clip(parcel["polygon"],lambda p:front-coordinate(p,depth))
        for sign in (-1,1):
            access = clip(access,lambda p:1.5+sign*coordinate(p,span))
        open_land = clip(parcel["polygon"],lambda p:coordinate(p,depth)-rear)
        uses = self.PATTERNS[style["id"]][1]
        return [{"role":name,"polygon":poly} for name,poly in zip(uses,(access,open_land)) if poly]


class BuildingPlacementEngine:
    def place(self, parcel, asset, ground, max_relief):
        f = parcel["frontage"]
        inward = parcel["inward"]
        along = (inward[1],-inward[0])
        base_angle = atan2(along[1],along[0])
        midpoint = tuple((a+b)/2 for a,b in zip(*f))
        intended = parcel["buildable"]
        reasons = []
        options = []
        # Rotations preserve collision and model pivot. The catalogue does not verify door orientation.
        for quarter in asset.get("front_quarters",(0,1,2,3)):
            yaw = base_angle+quarter*pi/2
            c,s = cos(yaw),sin(yaw)
            rotated = [(c*x-s*y,s*x+c*y) for x,y in asset["footprint"]]
            basis = lambda p,v:sum(a*b for a,b in zip(p,v))
            # Find center on street and minimum depth after geometric setbacks.
            shift_x = basis(midpoint,along)-(min(basis(p,along) for p in rotated)+
                      max(basis(p,along) for p in rotated))/2
            near = min(basis(p,inward) for p in intended)
            shift_y = near-min(basis(p,inward) for p in rotated)
            for inset in (0.,1.,2.5):
                x = shift_x*along[0]+(shift_y+inset)*inward[0]
                y = shift_x*along[1]+(shift_y+inset)*inward[1]
                poly = tuple((p+x,q+y) for p,q in rotated)
                if not contained(poly,intended):
                    reasons.append("rotated DFF/COL footprint misses the setback envelope")
                    continue
                try:
                    heights = ground.support(poly)
                except ValueError as error:
                    reasons.append(str(error))
                    continue
                relief = max(heights)-min(heights)
                if relief>max_relief:
                    reasons.append("foundation relief exceeds rigid-placement limit")
                    continue
                z = (max(heights)+min(heights))/2-asset["base"]
                options.append({"name":asset["name"],"id":asset["id"],"asset":asset["key"],
                                "parcel":parcel["key"],"position":(x,y,z),"yaw":yaw,
                                "quaternion":(0.,0.,-sin(yaw/2),cos(yaw/2)),"footprint":poly,
                                "ground_relief":relief,"ground_samples":len(heights),
                                "fit":area(poly)/area(intended),
                                "setback":min(basis(p,inward)-basis(midpoint,inward) for p in poly),
                                "lod":None,"facade_verified":asset.get("facade_verified",False)})
                break
        if not options:
            raise ValueError("; ".join(sorted(set(reasons))) or "no supported orientation")
        return min(options,key=lambda p:(p["ground_relief"],p["setback"],p["yaw"]))


class BuildingSelector:
    def select(self, parcel, candidates, ground, style, seed, usage, locked, weights):
        options, rejects = [], []
        for asset in candidates:
            if asset["height"]>style["max_height"] or asset["height"]<style["min_height"]:
                rejects.append((asset["name"],"height outside district limit"))
                continue
            if usage[asset["key"]]>=style["max_repeat"]:
                rejects.append((asset["name"],"district repetition cap reached"))
                continue
            try:
                place = BuildingPlacementEngine().place(parcel,asset,ground,style["max_ground_relief"])
                if any(overlaps(place["footprint"],p["footprint"]) for p in locked):
                    raise ValueError("building overlaps a retained placement")
            except ValueError as error:
                rejects.append((asset["name"],str(error)))
                continue
            score = (weights["fit"]*place["fit"]+
                     weights["style"]*min(1.,asset["style_usage"]/8)-
                     weights["repeat"]*usage[asset["key"]]+
                     weights["variation"]*seeded(seed,parcel["key"],asset["key"]))
            options.append((round(score,9),asset["key"],place))
        if not options:
            return None,rejects
        score,_,place = min(options,key=lambda p:(-p[0],p[1]))
        return {**place,"score":score},rejects


class CityValidator:
    def validate(self, blocks, placements, exclusions, style, budget, ground, assets):
        parcels = {p["key"]:p for b in blocks for p in b["parcels"]}
        if len(parcels)!=sum(len(b["parcels"]) for b in blocks):
            raise ValueError("City has duplicate parcel keys")
        models = {a["key"]:a for a in assets}
        if len(placements)>budget or len({p["parcel"] for p in placements})!=len(placements):
            raise ValueError("City exceeds budget or allocates a parcel twice")
        if any(n>style["max_repeat"] for n in Counter(p["asset"] for p in placements).values()):
            raise ValueError("City exceeds its building repetition cap")
        residuals = []
        for block in blocks:
            buildable = [p["polygon"] for p in block["parcels"]]
            open_land = [p["polygon"] for p in block["residual"]]
            partition = buildable+open_land
            original = sum(area(v) for v in block["available"])
            delta = abs(original-sum(map(area,partition)))
            if (delta>1e-4 or any(overlaps(a,b) for i,a in enumerate(partition) for b in partition[:i]) or
                    any(overlaps(a,b) for i,a in enumerate(block["available"]) for b in block["available"][:i])):
                raise ValueError("Parcel boundaries overlap or omit buildable area")
            cells = [p for polygon in partition for p in pieces(polygon)]
            covered = sum(area(intersect_convex(p,q)) for p in cells for q in block["available"])
            if abs(covered-original)>1e-4:
                raise ValueError("Parcel coverage leaves the available land boundary")
            for parcel in block["parcels"]:
                if (not contained(parcel["buildable"],parcel["polygon"]) or
                        dist(*parcel["frontage"])<style["min_width"]-EPS or
                        not covered_frontage(parcel,block["frontages"])):
                    raise ValueError(f"Parcel {parcel['key']} has invalid frontage or setbacks")
            residuals.append(delta)
        for i,p in enumerate(placements):
            parcel = parcels[p["parcel"]]
            asset = models[p["asset"]]
            if not style["min_height"]<=asset["height"]<=style["max_height"]:
                raise ValueError(f"Building {asset['name']} exceeds the selected height limits")
            q = p["quaternion"]
            if (len(q)!=4 or len(p["position"])!=3 or not all(map(isfinite,(*q,*p["position"]))) or
                    abs(sum(x*x for x in q)-1)>1e-7 or abs(q[0])+abs(q[1])>1e-8):
                raise ValueError(f"Building {asset['name']} has an invalid placement transform")
            transform = fmt.instance_rotation(p["quaternion"],0)
            actual = [fmt.transform((*v,0),p["position"],transform)[:2] for v in asset["footprint"]]
            ground_levels = ground.support(p["footprint"])
            residual = max(abs(p["position"][2]+asset["base"]-z) for z in ground_levels)
            if (dist(*parcel["frontage"])<style["min_width"]-EPS or
                    not contained(p["footprint"],parcel["buildable"]) or
                    p["name"]!=asset["name"] or p["id"]!=asset["id"] or
                    max(dist(a,b) for a,b in zip(actual,p["footprint"],strict=True))>1e-5 or
                    residual>style["max_ground_relief"]/2+1e-5 or
                    p["ground_relief"]>style["max_ground_relief"] or
                    any(overlaps(p["footprint"],e["polygon"]) for e in exclusions) or
                    any(overlaps(p["footprint"],q["footprint"]) for q in placements[:i])):
                raise ValueError("Building overlaps an exclusion or fails frontage, setbacks or support")
            if any(not contained(r["polygon"],parcel["polygon"]) or overlaps(r["polygon"],p["footprint"])
                   for r in parcel["reservations"]):
                raise ValueError("Building pattern reserves incompatible access or open land")
        return {"blocks":len(blocks),"parcels":len(parcels),"placements":len(placements),
                "distinct_assets":len({p["asset"] for p in placements}),"max_area_delta":max(residuals,default=0),
                "unapproved_overlaps":0,"max_contact_relief":max((p["ground_relief"] for p in placements),default=0)}
