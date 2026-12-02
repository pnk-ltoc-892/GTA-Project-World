"""Read-only city surveys and reproducible stock-asset urban previews."""
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import file_digest
import json
from math import isfinite

import pe_world_formats as fmt
from pe_asset_registry import (MeshCache, catalogue_path, inspect_profile, locator, open_registry, search_assets,
                               signature)
from pe_prototype_formats import raster_names
from pe_prototype_patch import walk_file
from pe_road_geometry import col_triangles, inside, point_heights, render_triangles
from pe_road_network import open_roads
from pe_terrain import encoded, hash_bytes, publish, read_json
from pe_terrain_engine import ElevationSolver, Landmass, TerrainGenerator, TerrainProfile
from pe_urban_engine import (BuildingSelector, CityStyleManager, CityValidator, DistrictGenerator,
                             GroundSurface, UrbanPatternLibrary, key, seeded)
from pe_urban_geometry import CityBlockExtractor, LocalStreetPlanner, ParcelGenerator, rect
from pe_world_index import open_index

DIRECTORY = "urban_cottonmouth"


def city_regions(world):
    return [dict(r) for r in world.execute("""
        SELECT z.code,z.region,z.line,z.minx,z.miny,z.maxx,z.maxy,
               r.objects,r.vehicle_nodes,r.placeholders,r.missing
        FROM zone z JOIN region_summary r ON r.zone_id=z.id
        WHERE z.type=3 ORDER BY z.region,z.code,z.line
        """)]


class InstalledAssets:
    def __init__(self, workspace, world, stack):
        self.rows = {r["id"]:r for r in world.execute("SELECT * FROM asset")}
        self.urls = {tuple(locator(r,r["kind"].lstrip("."))[:3]):i for i,r in self.rows.items()}
        self.source = MeshCache(workspace,None,self.rows,stack)
        self.dependencies = {}
        self.rasters = {}

    def read(self, ref):
        key = tuple(ref[:3])
        ident = self.urls[key]
        row = self.rows[ident]
        payload = self.source.read(row)
        if key not in self.dependencies:
            self.dependencies[key] = {"source":locator(row,row["kind"].lstrip(".")),
                                      "path":row["path"],"sha256":hash_bytes(payload),"bytes":len(payload)}
        return payload

    def qualify(self, profile, style_usage):
        if profile["eligibility"]!="candidate" or profile["issues"] or profile["lod_dependencies"] or profile["lod"]:
            raise ValueError("binding or LOD assembly needs review")
        if profile["alternatives"]["txd_parents"]:
            raise ValueError("dictionary inheritance needs qualification")
        sources = profile["sources"]
        self.read(sources["ide"])
        model = self.read(sources["model"]["source"])
        if not render_triangles(model):
            raise ValueError("DFF has no measurable surface")
        txd = tuple(sources["txd"]["source"])
        if txd not in self.rasters:
            self.rasters[txd] = raster_names(self.read(txd))
        required = {name.casefold() for name in profile["geometry"]["textures"]}
        if not required or required-self.rasters[txd]:
            raise ValueError("model raster bindings do not resolve directly")
        cref = profile["collision"]["source"]
        raw = self.read(cref)
        triangles = col_triangles(raw,cref[4],profile["name"])
        if not triangles:
            raise ValueError("building collision has no sampled faces")
        bounds = profile["bounds"]
        collision_bounds = profile["collision"]["bounds"]
        low = min(p[2] for f in triangles for p in f)
        if abs(low-collision_bounds[2])>.04 or abs(low-bounds[2])>.22:
            raise ValueError("visual and collision foundation levels disagree")
        supports = {p[:2] for t in triangles for p in t if abs(p[2]-low)<.075}
        if len(supports)<3 or len(fmt.convex_hull(supports))<3:
            raise ValueError("collision foundation is not a stable contact plane")
        cb = collision_bounds
        # Include collision bounds even when primitives extend past the decoded triangle shell.
        footprint = fmt.convex_hull([*(tuple(p) for p in profile["footprint_hull"]),*rect(cb[0],cb[1],cb[3],cb[4])])
        observed = profile["usage"]["exterior_non_lod"]
        if not observed or len(footprint)<3:
            raise ValueError("missing exterior usage or building envelope")
        return {"key":profile["key"],"id":profile["model_id"],"name":profile["name"],
                "height":max(bounds[5],cb[5])-low,"footprint":footprint,"base":low,
                "style_usage":style_usage or 0,"model_foundation_samples":len(supports),
                "source":sources["ide"],"collision":cref}

    def candidates(self, registry, style, limit=22):
        eligible, rejected = [], []
        for subtype in style["subtypes"]:
            leads = search_assets(registry,category="building",subtype=subtype,style=style["reference"],
                                  plot=(style["max_width"],style["max_depth"]),limit=limit)
            for lead in leads:
                if lead["eligibility"]!="candidate" or not style["min_height"]<=lead["dimensions"][2]<=style["max_height"]:
                    rejected.append((lead["name"],"catalogue status or height outside the selected style"))
                    continue
                try:
                    profile = inspect_profile(registry,lead["key"])
                    eligible.append(self.qualify(profile,lead["style_occurrences"]))
                except (KeyError,TypeError,ValueError,OSError) as err:
                    rejected.append((lead["name"],str(err)))
        return eligible,rejected


def site_surfaces(workspace, db, geometry, bounds, *, known_ground, water=()):
    """Screen surveyed ground selections without treating them as developable land."""
    measured, issues = [], []
    with ExitStack() as stack:
        stock = InstalledAssets(workspace,db,stack)
        for part in geometry:
            if part["name"] not in known_ground and part["role"]!="road":
                continue
            row = db.execute("""SELECT p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,b.dff_id,
                c.asset_id,c.name,c.record_offset,c.embedded FROM placement p
                JOIN model_binding b ON b.id=p.binding_id JOIN collider c ON c.id=b.col_id WHERE p.id=?
                """,(part["id"],)).fetchone()
            try:
                if row is None or part["issues"] or row["embedded"]:
                    raise ValueError("local DFF/COL binding needs review")
                refs = [stock.rows[row[k]] for k in ("dff_id","asset_id")]
                raw_model,raw_col = (stock.read(locator(a,a["kind"].lstrip("."))) for a in refs)
                author = tuple(row[k] for k in ("qx","qy","qz","qw"))
                q = fmt.instance_rotation(author,row["flags"])
                origin = tuple(row[k] for k in "xyz")
                render = render_triangles(raw_model)
                collision = col_triangles(raw_col,row["record_offset"],row["name"])
                transformed = [[tuple(fmt.transform(p,origin,q) for p in f) for f in items]
                               for items in (render,collision)]
                if not all(transformed):
                    raise ValueError("required local surface has no decoded faces")
                measured.append((part["name"],part["role"],*transformed))
            except (KeyError,TypeError,ValueError,OSError) as error:
                issues.append({"name":part["name"],"issue":str(error)})
        obstacles = []
        unresolved_roads = {i["name"] for i in issues}
        for item in geometry:
            if item["name"] in known_ground or (item["role"]=="road" and item["name"] not in unresolved_roads):
                continue
            if item["polygon"]:
                obstacles.append(item["polygon"])
            elif item["bounds"]:
                a,b,_,c,d,_ = item["bounds"]
                obstacles.append(rect(a,b,c,d))
        x,y,u,v = bounds
        grounds = [[f for name,_,a,b in measured if name in known_ground for f in (a,b)[i]]
                   for i in (0,1)]
        surface = GroundSurface(*grounds,tolerance=.09)
        roads = [f for _,role,r,c in measured if role=="road" for f in c]
        samples = []
        for xx in range(x,u+1,5):
            for yy in range(y,v+1,5):
                if any(inside(xx,yy,p) for p in water):
                    samples.append({"xy":[xx,yy],"status":"indexed water"})
                    continue
                hit = list(point_heights(xx,yy,roads))
                if hit:
                    samples.append({"xy":[xx,yy],"status":"protected road","z":max(hit)})
                elif any(inside(xx,yy,p) for p in obstacles):
                    samples.append({"xy":[xx,yy],"status":"protected placement"})
                else:
                    try:
                        h = surface.height((xx,yy))
                    except ValueError:
                        samples.append({"xy":[xx,yy],"status":"unknown ground"})
                    else:
                        samples.append({"xy":[xx,yy],"status":"ground contact","z":h})
        stock.source.verify()
    heights = {tuple(p["xy"]):p["z"] for p in samples if p["status"]=="ground contact"}
    # A small, conservative screening dimension for the lowest-density pilot.
    rectangles = []
    for xx in range(x,u-19,5):
        for yy in range(y,v-19,5):
            values = [heights.get((i,j)) for i in range(xx,xx+21,5) for j in range(yy,yy+21,5)]
            if None not in values and max(values)-min(values)<=.16:
                rectangles.append(rect(xx,yy,xx+20,yy+20))
    return {"spacing":5,"samples":samples,"counts":dict(Counter(p["status"] for p in samples)),
            "ground_windows":{"size":20,"max_relief":.16,"screened_matches":rectangles},
            "asset_issues":issues,"source":"DFF render and COL triangle contact; dry-land intent unreviewed"}


def survey(workspace,index,code=None):
    config = read_json(workspace/"config/urban_cottonmouth.json")
    selected = code or config["survey"]
    with closing(open_index(index)) as db:
        zones = city_regions(db)
        choices = [z for z in zones if z["code"]==selected]
        if len(choices)!=1:
            raise ValueError("Select a unique authored city zone code")
        zone = choices[0]
        bounds = config["survey_bounds"] if selected==config["survey"] else [
            zone[k] for k in ("minx","miny","maxx","maxy")]
        a,b,c,d = bounds
        clause = "s.minx<=? AND s.maxx>=? AND s.miny<=? AND s.maxy>=?"
        exact = len(choices)==1 and selected==config["survey"]
        source = db.execute(f"""SELECT p.id,p.category,coalesce(p.authored_name,i.name) AS name,
            p.mesh_hull,p.mesh_bounds,p.col_bounds,p.issues,i.model_id
            FROM placement_spatial s JOIN placement p USING(id)
            LEFT JOIN model_binding m ON m.id=p.binding_id LEFT JOIN ide i ON i.id=m.ide_id
            WHERE {clause} AND p.interior=0 AND p.is_lod=0 ORDER BY p.id""",(c,a,d,b))
        categories,geometry = Counter(),[]
        for row in source:
            categories[row["category"]]+=1
            if exact or len(geometry)<350:
                poly = json.loads(row["mesh_hull"] or "null")
                summary = json.loads(row["mesh_bounds"] or row["col_bounds"] or "null")
                geometry.append({"id":row["id"],"role":row["category"],"name":row["name"],
                                 "polygon":poly,"bounds":summary,"issues":row["issues"]})
        water = []
        for r in db.execute("""SELECT id,polygon FROM water WHERE minx<=? AND maxx>=? AND
                              miny<=? AND maxy>=? ORDER BY id""",(c,a,d,b)):
            water.append({"id":r["id"],"polygon":json.loads(r["polygon"])})
        links = db.execute(f"""SELECT count(*) FROM road_spatial s WHERE {clause}""",(c,a,d,b)).fetchone()[0]
        surfaces = site_surfaces(workspace,db,geometry,bounds,known_ground={"redl_fgrass2"},
                                 water=[item["polygon"] for item in water]) if exact else None
        return {"zone":zone,"bounds":bounds,"city_options":[z["code"] for z in zones],
                "coverage":dict(categories),"observed_geometry":geometry,"indexed_water":water,
                "path_segments":links,"developable_polygons":[],
                "surface_samples":surfaces,
                "survey_status":"review lead; no approved development boundary or qualified local frontage",
                "source":"authored zone, indexed exterior footprints, water and existing vehicle links"}


def fixture(config):
    path = config["fixture_street"]
    roads = LocalStreetPlanner().import_layout([
        {"id":k,"points":[a,b],"width":8,"sidewalk":2,"level":0,"source":"calibration geometry"}
        for k,a,b in zip(("south","east","north","west"),path,path[1:])])
    a,b,c,d = config["fixture_bounds"]
    z = lambda x,y:12+.0025*x+.001*y
    grids = [[(x,y,z(x,y)) for y in (b,d)] for x in (a,c)]
    solver = ElevationSolver(grids,[1],0,TerrainProfile(0,10,.05,None))
    ground = TerrainGenerator(solver,Landmass((("missing",),),())).chunk(0,1)
    triangles = [tuple(ground.vertices[i] for i in f) for f in ground.faces]
    return roads,GroundSurface(triangles,triangles),rect(a,b,c,d)


class CityExporter:
    def preview(self, config, scene, report, dependencies):
        rows = ["# PHASE 9 CALIBRATION PREVIEW - SYNTHETIC COORDINATES - DO NOT REGISTER","inst"]
        placements = sorted(scene["placements"],key=lambda p:p["parcel"])
        for p in placements:
            values = ", ".join(f"{v:.9f}" for v in (*p["position"],*p["quaternion"]))
            rows.append(f"{p['id']}, {p['name']}, 0, {values}, -1")
        ipl = "\r\n".join([*rows,"end",""]).encode("ascii")
        warnings = []
        result = list(fmt.ipl(ipl,lambda *items:warnings.append(items)))
        if warnings or len(result)!=len(placements) or any(
                p.model!=s["id"] or p.authored_name.casefold()!=s["name"].casefold() or p.lod!=-1 or
                any(abs(x-y)>1e-8 for x,y in zip((*p.position,*p.rotation),(*s["position"],*s["quaternion"])))
                for p,s in zip(result,placements)):
            raise ValueError("Preview IPL round trip changed stock placements")
        assets = sorted(dependencies.values(),key=lambda d:encoded(d["source"]))
        style = scene["style"]
        resolved = {"style":style["id"],"seed":scene["seed"],"locked_parcels":scene["locks"],
                    **{name:style[name] for name in ("density","max_height","max_repeat")}}
        bundle = {"scene.json":encoded(scene),"validation.json":encoded(report),
                  "config.json":encoded({**config,"resolved":resolved}),
                  "dependencies.json":encoded(assets),"placements.preview.ipl":ipl}
        manifest = {"schema":"phase9-preview-1","site":config["fixture"],"deployable":False,
                    "index_sha256":report["index_sha256"],"road_publication":config["road_publication"],
                    "files":{name:hash_bytes(data) for name,data in sorted(bundle.items())}}
        bundle["manifest.json"] = encoded(manifest)
        report["manifest_sha256"] = hash_bytes(bundle["manifest.json"])
        return bundle


def locked_from(revision,index_hash,block_id,parcel_ids,chosen):
    if not chosen:
        return []
    if (not isinstance(revision,dict) or revision.get("index_sha256")!=index_hash or
            revision.get("fixture_space") is not True or not isinstance(revision.get("blocks"),list) or
            not isinstance(revision.get("placements"),list) or
            block_id not in {b.get("key") for b in revision["blocks"] if isinstance(b,dict)}):
        raise ValueError("A usable prior preview with matching source is required to lock parcels")
    old = {p["parcel"]:p for p in revision["placements"] if isinstance(p,dict) and isinstance(p.get("parcel"),str)}
    if len(old)!=len(revision["placements"]):
        raise ValueError("Prior preview contains invalid or duplicate placements")
    if not set(chosen)<=(set(old)&parcel_ids):
        raise ValueError("An approved lock no longer matches the current block and parcel geometry")
    return [old[p] for p in sorted(set(chosen))]


def read_preview_revision(path):
    if path.name!="scene.json":
        raise ValueError("Previous city preview must be a staged scene.json")
    manifest = walk_file(path.parent,"manifest.json").read_bytes()
    body = json.loads(manifest)
    if (not isinstance(body,dict) or body.get("schema")!="phase9-preview-1" or
            path.parent.name!=hash_bytes(manifest) or body.get("deployable") is not False):
        raise ValueError("Previous city preview has an invalid content-addressed manifest")
    files = body.get("files")
    expected = {"scene.json","validation.json","config.json","dependencies.json","placements.preview.ipl"}
    if not isinstance(files,dict) or set(files)!=expected:
        raise ValueError("Previous city preview has an invalid file inventory")
    data = {}
    for name,checksum in files.items():
        data[name] = walk_file(path.parent,name).read_bytes()
        if hash_bytes(data[name])!=checksum:
            raise ValueError(f"Previous city preview hash differs: {name}")
    previous = json.loads(data["scene.json"])
    if (not isinstance(previous,dict) or previous.get("fixture")!=body.get("site") or
            previous.get("index_sha256")!=body.get("index_sha256")):
        raise ValueError("Previous scene does not match its manifest")
    return {**previous,"verified_parent_manifest":hash_bytes(manifest)}


def build(workspace,index,*,style_name=None,seed=None,density=None,height=None,diversity=None,
          revision=None,lock=()):
    config = read_json(workspace/"config/urban_cottonmouth.json")
    if config["schema"]!=1:
        raise ValueError("Unsupported urban calibration configuration")
    seed = config["seed"] if seed is None else seed
    if type(seed) is not int or not -(2**63)<=seed<2**63:
        raise ValueError("Urban seed must be a signed 64-bit integer")
    source_signature = signature(index.stat())
    with index.open("rb") as handle:
        index_hash = file_digest(handle,"sha256").hexdigest()
    with open_roads(workspace,index) as roads_db:
        row = roads_db.execute("SELECT report FROM road_publication WHERE digest=?",
                               (config["road_publication"],)).fetchone()
        if not row or "14" not in json.loads(row[0])["intentional_isolation"]:
            raise ValueError("Urban planning requires the published Phase 5 target with Bullworth isolation")
    observed = survey(workspace,index)
    with ExitStack() as stack:
        world = stack.enter_context(closing(open_index(index)))
        registry = stack.enter_context(closing(open_registry(catalogue_path(workspace,index),index)))
        stock = InstalledAssets(workspace,world,stack)
        streets,ground,extent = fixture(config)
        blocks = CityBlockExtractor().extract(streets,extent,eligible_level=0)
        if len(blocks)!=1:
            raise ValueError("Urban calibration needs exactly one ground-level block")
        block = blocks[0]
        block["key"] = key(config["fixture"],block["level"],block["polygon"])
        context = {"existing_density":.2,"major_road":.24,"entrance":.6,"coast":.1,"freight":0,"slope":.05}
        zoning = DistrictGenerator().assign(block,context,config["styles"],style_name or config["default_style"])
        style = CityStyleManager(config,registry).get(zoning)
        if density is not None:
            if not isfinite(density) or not 0<=density<=1:
                raise ValueError("Urban density must be between 0 and 1")
            style["density"] = density
        if height is not None:
            if not isfinite(height) or not style["min_height"]<=height<=150:
                raise ValueError("Building height is outside the selected style limits")
            style["max_height"] = height
        if diversity is not None:
            if type(diversity) is not int or not 1<=diversity<=5:
                raise ValueError("Maximum model repetition must be between 1 and 5")
            style["max_repeat"] = diversity
        exclusions = [{"role":"street","polygon":p,"source":s["id"]} for s in streets for p in s["reserved"]]
        exclusions.append({"role":"intentional open space","polygon":config["open_space"],"source":"fixture reserve"})
        parcels,residual,available = ParcelGenerator().subdivide(block,exclusions,style,"south")
        for parcel in parcels:
            parcel["key"] = key(block["key"],parcel["street"],parcel["frontage"],
                                [[round(v,7) for v in p] for p in parcel["polygon"]])
        block.update(parcels=parcels,residual=residual,available=available,style=zoning)
        candidates,qualification = stock.candidates(registry,style)
        locked = locked_from(revision,index_hash,block["key"],{p["key"] for p in parcels},lock)
        if locked:
            # Reconfirm on changed settings. A lock is never silently removed or moved.
            keys = {a["key"] for a in candidates}
            if any(p["asset"] not in keys for p in locked):
                raise ValueError("A locked building is no longer qualified under the selected style")
        locked_ids = {p["parcel"] for p in locked}
        selected = sorted(parcels,key=lambda p:(seeded(seed,p["key"],"density"),p["key"]))
        count = max(len(locked),round(style["density"]*len(parcels)))
        targets = locked_ids | {p["key"] for p in [p for p in selected if p["key"] not in locked_ids][:count-len(locked)]}
        placements = list(locked)
        usage = Counter(p["asset"] for p in locked)
        rejected = {}
        for parcel in parcels:
            ident = parcel["key"]
            if ident in locked_ids:
                continue
            if ident not in targets:
                rejected[ident] = {"status":"reserved by density","alternatives":[]}
                continue
            result,alternatives = BuildingSelector().select(parcel,candidates,ground,style,seed,usage,
                                                           placements,config["scoring"])
            if result:
                usage[result["asset"]]+=1
                placements.append(result)
            rejected[ident] = {"status":"placed" if result else "unresolved","alternatives":alternatives}
        patterns = UrbanPatternLibrary()
        by_parcel = {p["parcel"]:p for p in placements}
        for parcel in parcels:
            parcel["reservations"] = patterns.reserve(parcel,by_parcel.get(parcel["key"]),style)
        measures = CityValidator().validate(blocks,placements,exclusions,style,config["max_instances"],
                                            ground,candidates)
        stock.source.verify()
        if signature(index.stat())!=source_signature:
            raise ValueError("World index changed while generating the city preview")
        report = {**measures,"index_sha256":index_hash,"candidate_assets":len(candidates),
                  "asset_rejections":qualification,"parcel_decisions":rejected,"style":zoning,"seed":seed,
                  "ground":"matched intersecting render and collision faces on synthetic terrain",
                  "site":"CM02 survey lead; no real-world placements",
                  "street_authority":"Phase 8 right-of-way geometry on local fixture paths",
                  "runtime":"pending an approved in-world block, runtime approval and validation"}
        scene = {"fixture":config["fixture"],"fixture_space":True,"index_sha256":index_hash,
                 "bounds":config["fixture_bounds"],"blocks":blocks,"streets":streets,"exclusions":exclusions,
                 "placements":placements,"locks":sorted(locked_ids),"style":style,"seed":seed,
                 "pattern":patterns.describe(style),"candidates":candidates,"survey":observed}
        if locked:
            parent = revision.get("verified_parent_manifest")
            scene["lock_provenance"] = {"status":"provisional preview","parent_manifest":parent}
        bundle = CityExporter().preview(config,scene,report,stock.dependencies)
        return report,scene,bundle


def stage(workspace,index,*,dry_run=False,**options):
    report,_,bundle = build(workspace,index,**options)
    return report if dry_run else publish(workspace,report,bundle,DIRECTORY)
