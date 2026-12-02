"""Prepare and stage the Phase 8 construction pilot from immutable survey evidence."""
from contextlib import ExitStack, closing
from math import dist, isfinite
from pathlib import Path
import re

import pe_world_formats as fmt
from pe_asset_registry import catalogue_path, inspect_profile, locator, open_registry, search_assets
from pe_prototype import ROAD_TEXTURE, hash_bytes, seam_checks, stock_material
from pe_prototype_formats import bounds, col3, dff, img, raster_names, validate_buffers
from pe_prototype_patch import package, walk_file
from pe_prototype_site import Site
from pe_road_construction import RoadCollisionValidator, RoadMeshGenerator, RoadSegmentPlacer, RoadTerrainIntegrator
from pe_road_geometry import col_triangles, distance_fraction, point_heights, render_triangles
from pe_terrain import (BASE_IPL, BASE_PATHS, SurfaceTiles, encoded, envelope, intersects, publish,
                        read_json, register_variant, reserve, scene_rails)
from pe_terrain_engine import area, cross, height_at, triangle_overlap

PACKAGE_ROOT = "data/pe_phase8"
COL_MEMBER = "pe8argal.col"
DIRECTORY = "road_anne_argal"
PRIORITIES = ("intercity road","major highway","undeveloped-city primary road","secondary intercity road",
              "urban arterial","residential or industrial street","service or local road")
MODES = ("auto","modular","procedural")


def stage_source(workspace, directory, digest, schema):
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Road source manifest must be a SHA-256 digest")
    path, manifest, actual = package(workspace/"analysis"/directory/digest)
    if actual!=digest or manifest["schema"]!=schema:
        raise ValueError("Road source package differs from its configured manifest")
    return path, manifest


def projected_distance(p,line):
    return min(distance_fraction(p,a,b)[0] for a,b in zip(line,line[1:]))


def triangles(item):
    return [tuple(tuple(item["vertices"][i]) for i in f) for f in item["faces"]]


def placed_preview(placer, assets, modules):
    by_key = {a["key"]:a for a in assets}
    vertices,faces = [],[]
    for item in modules:
        for f in by_key[item["key"]]["render"]:
            n = len(vertices)
            vertices.extend(placer.transform(p,item["position"],item["yaw"]) for p in f)
            faces.append((n,n+1,n+2))
    return {"vertices":vertices,"faces":faces}


def surveyed_corridor(site, config, base, terrain):
    reference = read_json(base/"scene.json")
    staged = read_json(terrain/"scene.json")
    rails = scene_rails(reference)
    rows = tuple(r[1:6] for r in rails)
    if staged["site"]!=config["site"] or len(staged["rows"])!=len(rows):
        raise ValueError("Road and Phase 7 terrain references differ")
    if any(staged["road"][key]!=reference["road"][key] for key in ("faces","vertices")):
        raise ValueError("Phase 7 terrain used a different road")
    join = RoadTerrainIntegrator()
    joins = {
        "tested_phase6_fill":join.join(rows,[(r[1],r[5]) for r in rails]),
        "staged_phase7_terrain":join.join(rows,[
            (r[(len(r)-5)//2],r[-(len(r)-5)//2-1]) for r in staged["rows"]]),
    }
    target = site.route["points"]
    drift = max(projected_distance(r[2],target) for r in rows)
    if drift>config["alignment_tolerance"]:
        raise ValueError(f"Road centerline departs {drift:.3f} units from its design alignment")
    survey = read_json(base/"baseline.json")
    water = [{"id":i,"polygon":p} for i,p in survey["water"]]
    deck = envelope(rows,0,-1)
    if any(intersects(deck,w["polygon"]) for w in water):
        raise ValueError("Road intersects indexed water and needs a separate bridge or clearance design")
    footprint = site.config["bounds"]
    x,y,u,v = footprint
    if any(not (x<=p[0]<=u and y<=p[1]<=v) for r in rows for p in r):
        raise ValueError("Road design exceeds the surveyed footprint")
    return rows, reference, staged, survey, joins, drift, water


def catalogue(site, config, mode):
    with closing(open_registry(catalogue_path(site.workspace,site.index),site.index)) as db:
        leads = search_assets(db,category="road",road_width=config["nominal_width"],limit=24)
        bridge = search_assets(db,category="road",subtype="bridge",limit=8)
        profiles = [inspect_profile(db,item["key"]) for item in leads]
    assets = {tuple(locator(row,row["kind"].lstrip("."))[:3]):ident for ident,row in site.assets.items()}
    accepted, findings = [], []
    for lead, profile in zip(leads,profiles):
        sockets = profile["road"]["sockets"]
        collision = profile["collision"]["source"]
        item = {**lead,"sockets":sockets,"lod":profile["lod_dependencies"],"source":profile["sources"]["ide"]}
        if (profile["eligibility"]!="candidate" or not collision or item["lod"] or
                profile["road"]["road_class"]!=config["road_class"] or
                profile["road"]["lane_count"]!=config["lanes"] or
                lead["subtype"] in ("bridge","ramp","junction","interchange")):
            item["decision"] = "class, lane count, binding, collision or LOD needs review"
        elif mode=="procedural":
            item["decision"] = "procedural preview selected"
        else:
            try:
                info = profile["sources"]
                site.read_asset(assets[tuple(info["ide"][:3])])
                model = site.read_asset(assets[tuple(info["model"]["source"][:3])])
                site.read_asset(assets[tuple(info["txd"]["source"][:3])])
                raw_col = site.read_asset(assets[tuple(collision[:3])])
                geometry = render_triangles(model)
                support = col_triangles(raw_col,collision[4],profile["name"])
                if not geometry or not support:
                    raise ValueError("asset has no measurable driving surface")
                accepted.append({"eligible":True,"key":lead["key"],"id":lead["model_id"],
                                 "name":lead["name"],"sockets":sockets,"render":geometry,
                                 "collision":support})
                item["decision"] = "eligible for exact corridor fit"
            except (KeyError,TypeError,ValueError,OSError) as error:
                item["decision"] = f"source geometry unavailable: {error}"
        findings.append(item)
    return accepted,findings,bridge


def protection_surfaces(site, reference, terrain):
    old = [(part["name"],kind,f) for part in site.parts for kind in ("render","collision")
           for f in part[kind] if abs(cross(*f))>1e-8]
    shoulders = [(name,"terrain",f) for name,part in [("tested fill",reference["terrain"]),
                 *((chunk["key"],chunk) for chunk in terrain["chunks"])]
                 for f in triangles(part) if abs(cross(*f))>1e-8]
    return SurfaceTiles(old+shoulders)


def protected_surfaces(site, deck, tiled, seams):
    contacts = []
    for face in deck:
        for name,kind,other in tiled.nearby(face):
            overlap = triangle_overlap(face,other)
            if area(overlap)<=1e-7:
                continue
            residuals = [height_at(p,face)-height_at(p,other) for p in overlap]
            if min(residuals)>.025 or max(residuals)<-.025:
                continue
            widths = [max(projected_distance(p,ring) for p in overlap)
                      for names,ring in zip(site.config["approaches"],seams) if name in names]
            width = min(widths,default=float("inf"))
            if width>.15 or max(map(abs,residuals))>.025:
                raise ValueError(f"Road intersects protected {kind} surface {name}")
            contacts.append(width)
    return {"tested_faces":len(tiled.faces),"approved_contact_pairs":len(contacts),
            "max_approach_overlap_width":max(contacts,default=0.),"unapproved_intersections":0}


class RoadExporter:
    def pack(self, site, mesh, config, base_report):
        bound = next(p for p in site.placements if p["name"]==site.config["approaches"][1][0])
        if ROAD_TEXTURE not in raster_names(site.read_asset(bound["txd_id"])):
            raise ValueError("Existing road TXD lacks the tested raster")
        origin = base_report["models"][0]["position"]
        points = [tuple(v-o for v,o in zip(p,origin)) for p in mesh.vertices]
        quantized = [tuple(round(v*128)/128 for v in p) for p in points]
        if any(cross(*(quantized[i] for i in f))<=1e-8 for f in mesh.faces):
            raise ValueError("Collision quantization reverses or collapses a road face")
        ident,name = config["id"],config["model"]
        surface = stock_material(site,bound["name"])
        uv = [(u-origin[0]/10,v-origin[1]/10) for u,v in mesh.uv]
        road = dff(points,mesh.faces,uv,ROAD_TEXTURE,name)
        collision = col3(points,mesh.faces,name,ident,surface)
        archive = img([(name+".dff",road),(COL_MEMBER,collision)])
        model = {"id":ident,"name":name,"texture":ROAD_TEXTURE,
                 "texture_dictionary":bound["txd"],"position":origin,"bounds":bounds(points),
                 "surface":surface,"vertices":len(points),"faces":len(mesh.faces),
                 "upper_faces":len(mesh.faces),"lod":None}
        checks = validate_buffers(archive,[model],COL_MEMBER)
        source = col_triangles(collision,0,name)
        rows = len(mesh.vertices)//5
        worst = 0.
        for i in range(rows-1):
            for j in (1,2,3):
                a,b = (points[5*n+j] for n in (i,i+1))
                for t in (.15,.5,.85):
                    x,y,z = (u+(v-u)*t for u,v in zip(a,b))
                    residual = min((abs(z-h) for h in point_heights(x,y,source)),default=float("inf"))
                    worst = max(worst,residual)
        if worst>.025:
            raise ValueError("Continuous exported COL wheel-track probes exceed tolerance")
        return archive, model, {"buffer_checks":checks,"track_probes":9*(rows-1),
                                "wheel_track_max_z":worst,"img_bytes":len(archive)}

    def placement(self, model, prior_ipl, modules=None):
        # Preserve retained serialized lines, including the Phase 6 fill and street lamp.
        rows = prior_ipl.decode("ascii").splitlines()
        before = [i for i,r in enumerate(rows) if r.startswith("30998, pe6argalroad,")]
        if len(before)!=1:
            raise ValueError("Missing unique tested Phase 6 road instance")
        made = modules if modules is not None else [model]
        placed = []
        for item in made:
            coords = (*item["position"],*item.get("quaternion",(0,0,0,1)))
            values = ", ".join(f"{v:.9f}" for v in coords)
            placed.append(f"{item['id']}, {item['name']}, 0, {values}, -1")
        n = before[0]
        result = "\r\n".join([*rows[:n],*placed,*rows[n+1:],""]).encode("ascii")
        warnings = []
        warn = lambda *items: warnings.append(items)
        old = list(fmt.ipl(prior_ipl,warn))
        new = list(fmt.ipl(result,warn))
        if (len(new)!=len(made)+2 or warnings or
                [(p.model,p.position,p.rotation,p.lod) for p in old[1:]]!=
                [(p.model,p.position,p.rotation,p.lod) for p in new[len(made):]] or
                any(p.model!=a["id"] or p.lod!=-1 or dist(p.position,a["position"])>1e-8 or
                    dist(p.rotation,a.get("quaternion",(0,0,0,1)))>1e-8
                    for p,a in zip(new,made))):
            raise ValueError("Road IPL round trip changed retained or generated placements")
        return result

    def stage(self, site, scene, report, mesh, config, base, prior, survey, comparison, modules):
        baseline = walk_file(base,"payload/data/gta.dat").read_bytes()
        scene_ipl = walk_file(base,"payload/"+BASE_IPL).read_bytes()
        payload = {"data/gta.dat":register_variant(baseline,PACKAGE_ROOT,"road",generated=modules is None)}
        model = None
        if modules is None:
            archive,model,export = self.pack(site,mesh,config,read_json(base/"validation.json"))
            report.update(export=export,model=model)
            ide = (f"objs\r\n{model['id']}, {model['name']}, {model['texture_dictionary']}, 180, 0\r\nend\r\n").encode("ascii")
            findings = []
            if [r[2] for r in fmt.ide(ide,lambda *info:findings.append(info))]!=[model["id"]] or findings:
                raise ValueError("Road IDE round trip differs from construction model")
            payload.update({f"{PACKAGE_ROOT}/road.ide":ide,f"{PACKAGE_ROOT}/road.img":archive})
        else:
            report["export"] = {"stock_instances":len(modules),"img_bytes":0}
        payload[f"{PACKAGE_ROOT}/road.ipl"] = self.placement(model,scene_ipl,modules)
        if any((site.workspace/"game"/p).exists() for p in payload if p!="data/gta.dat"):
            raise ValueError("Road package path already exists in the source game")
        site.verify()
        source = {**survey,"checksums":{r["path"]:r["after"] for r in prior["files"] if r["path"] in BASE_PATHS}}
        checksums = {tuple(d["source"]):d for d in source["dependencies"]}
        checksums.update(site.dependencies)
        source["dependencies"] = sorted(checksums.values(),key=lambda d:encoded(d["source"]))
        evidence = {"baseline.json":encoded(source),"scene.json":encoded(scene),
                    "validation.json":encoded(report),"config.json":encoded(config),
                    "runtime_checklist.json":encoded(runtime_checklist())}
        manifest = {"schema":4 if modules is None else 5,"site":config["site"],"phase6":config["source_phase6"],
                    "comparison_phase7":comparison,"snapshot":site.snapshot,
                    "road_publication":site.config["road_publication"],
                    "files":[{"path":p,"before":hash_bytes(baseline) if p=="data/gta.dat" else None,
                              "after":hash_bytes(data),"bytes":len(data)} for p,data in sorted(payload.items())],
                    "evidence":{p:hash_bytes(data) for p,data in sorted(evidence.items())}}
        bundle = {**evidence,**{"payload/"+p:data for p,data in payload.items()},
                  "backup/data/gta.dat":baseline,"manifest.json":encoded(manifest)}
        report["manifest_sha256"] = hash_bytes(bundle["manifest.json"])
        return bundle


def runtime_checklist():
    return {"site":"Anne-Argal South, RDREG07","status":"awaiting approval and game testing",
            "normal_speed":["drive both directions and check both approach contacts",
                            "follow the bend and crown while checking vehicle steering and collision",
                            "stop and walk across the shoulder edges at the lamp",
                            "stream out and return from each side; repeat after save/reload"],
            "evidence":["loader records for Phase 8 IDE, IPL, DFF and streamed COL",
                        "path, time and signature of any game crash",
                        "rollback and verified Phase 6 baseline route"],
            "separate_fixtures":["junction turning and collision","bridge clearance and landings",
                                 "longer route across streaming regions"]}


def build(workspace,index,*,mode="auto",crown=None):
    config = read_json(workspace/"config/road_anne_argal.json")
    if config["schema"]!=1 or mode not in MODES or config["priority"] not in PRIORITIES:
        raise ValueError("Unknown road construction schema, mode or priority")
    crown = config["crown"] if crown is None else crown
    if not isfinite(crown) or abs(crown)>config["crown_limit"]:
        raise ValueError("Road crown is outside the corridor design range")
    base,prior = stage_source(workspace,"prototype_anne_argal",config["source_phase6"],2)
    terrain,staged = stage_source(workspace,"terrain_anne_argal",config["comparison_phase7"],3)
    if (prior["site"]!=config["site"] or staged["phase6"]!=config["source_phase6"] or
            staged["snapshot"]!=prior["snapshot"] or staged["road_publication"]!=prior["road_publication"] or
            read_json(workspace/"analysis/phase6_runtime_receipt.json")["manifest_sha256"]!=config["source_phase6"]):
        raise ValueError("Road construction requires the tested Phase 6 baseline and matching Phase 7 comparison")
    with ExitStack() as stack:
        site = Site(workspace,index,stack)
        if (site.snapshot!=prior["snapshot"] or site.config["site"]!=config["site"] or
                site.config["region"]!=config["region"] or site.route["id"]!=config["proposal"]):
            raise ValueError("Road construction inputs disagree with the site survey")
        rows,reference,comparison,survey,joins,drift,water = surveyed_corridor(site,config,base,terrain)
        catalogue_assets,leads,bridge_leads = catalogue(site,config,mode)
        protected = protection_surfaces(site,reference,comparison)
        def module_clear(surfaces):
            for surface in surfaces:
                protected_surfaces(site,surface,protected,reference["seams"])
        placer = RoadSegmentPlacer()
        for lead in leads:
            lead["full_span_socket_fit"] = placer.align(lead["sockets"],rows)
        modules = placer.assemble(rows,catalogue_assets,site_check=module_clear) if catalogue_assets else None
        if mode=="modular" and modules is None:
            # Return a useful preview with evidence while preventing an empty package.
            mode_result = "blocked: no qualified rigid module chain"
        else:
            mode_result = "modular" if modules else "procedural"
        mesh = RoadMeshGenerator().build(rows,crown=0 if modules else crown,fade=config["crown_fade"],uv_mode="world")
        designed = tuple(mesh.vertices[i:i+5] for i in range(0,len(mesh.vertices),5))
        validator = RoadCollisionValidator()
        profile = validator.profile(designed,max_grade=config["max_grade"],
                                    max_turn=config["max_station_turn_degrees"],
                                    max_crossfall=config["max_crossfall"])
        validator.no_overlaps(mesh.triangles())
        if max(abs(w-config["nominal_width"]) for w in profile["width_range"])>config["dv_width_tolerance"]:
            raise ValueError("Road width transition exceeds the pilot design envelope")
        contact = protected_surfaces(site,mesh.triangles(),protected,reference["seams"])
        seams = seam_checks(site,designed)
        reserve(site,[config],COL_MEMBER,extra_ids=[c["id"] for c in comparison["chunks"]])
        report = {"site":config["site"],"priority":PRIORITIES.index(config["priority"])+1,
                  "published_target":site.target_summary,
                  "target":{"proposal":site.route["id"],"publication":site.config["road_publication"],
                            "approval":"Phase 6 site approval; candidate remains outside published repairs",
                            "direction":config["direction"],"lanes":config["lanes"],"width":config["nominal_width"],
                            "class":config["road_class"],"max_xy_residual":drift,
                            "endpoint_angles_degrees":site.route["endpoint_angles_degrees"]},
                  "profile":profile,"mode_requested":mode,"mode":mode_result,"crown":0 if modules else crown,
                  "approach_seams":seams,"terrain_joins":joins,"protection":contact,
                  "asset_candidates":leads,"modules":modules,"bridge_candidates":bridge_leads,
                  "junctions":[],"water_in_pilot":water,
                  "runtime":"pending approval and in-game validation"}
        scene = {"bounds":site.config["bounds"],"original_road":reference["road"],"rows":designed,
                 "generated":{"vertices":mesh.vertices,"faces":mesh.faces},
                 "retained":[{"name":p["name"],"role":p["role"],"polygon":p["hull"]} for p in site.parts],
                 "alignment":site.route["points"],"terrain":envelope(scene_rails(reference),0,-1),
                 "water":water,"approaches":reference["seams"],"bridge_locations":site.route["crossings"],
                 "junctions":[]}
        if modules:
            scene["generated"] = placed_preview(placer,catalogue_assets,modules)
        if mode=="modular" and modules is None:
            site.verify()
            return report,scene,None
        bundle = RoadExporter().stage(site,scene,report,mesh,config,base,prior,survey,
                                      config["comparison_phase7"],modules)
        return report,scene,bundle


def stage(workspace,index,*,dry_run=False,mode="auto",crown=None):
    report,_,bundle = build(workspace,index,mode=mode,crown=crown)
    if dry_run:
        return report
    if bundle is None:
        raise ValueError("No exportable road result for the selected construction mode")
    return publish(workspace,report,bundle,DIRECTORY)
