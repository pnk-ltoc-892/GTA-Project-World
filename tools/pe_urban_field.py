"""Qualify and stage one world-space Cottonmouth parcel on the combined trial copy."""
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import file_digest
import json
from math import dist

import pe_world_formats as fmt
from pe_anne_argal_trial import source_package
from pe_asset_registry import catalogue_path, locator, open_registry, signature
from pe_prototype_patch import INTEGRATED_ROOT, URBAN_ROOT, walk_file
from pe_road_geometry import col_triangles, distance_fraction, point_heights, render_triangles
from pe_road_network import open_roads
from pe_road_topology import nav_key
from pe_terrain import encoded, hash_bytes, publish, read_json
from pe_terrain_engine import cross, height_at
from pe_urban import InstalledAssets
from pe_urban_engine import (BuildingSelector, CityStyleManager, CityValidator, GroundSurface,
                             UrbanPatternLibrary, key)
from pe_urban_geometry import ParcelGenerator, overlaps, rect
from pe_world_index import open_index

DIRECTORY = "urban_cm03_trial"


def append_ipl(before):
    rows = before.splitlines(keepends=True)
    lines = [row.strip().lower().replace(b"\\",b"/") for row in rows]
    target = f"ipl {INTEGRATED_ROOT}/corridor.ipl".encode("ascii")
    new = f"IPL {URBAN_ROOT}/block.ipl".replace("/","\\").encode("ascii")
    if lines.count(target)!=1 or any(URBAN_ROOT.encode("ascii") in row for row in lines):
        raise ValueError("Expected one exact combined-corridor IPL and unused urban paths")
    separator = b"\r\n" if b"\r\n" in before else b"\n"
    rows.insert(lines.index(target)+1,new+separator)
    return b"".join(rows)


def local_placements(db,halo):
    x,y,u,v = halo
    return [dict(r) for r in db.execute("""SELECT p.*,coalesce(p.authored_name,i.name) AS label,
        b.dff_id,c.asset_id AS col_asset,c.name AS col_name,c.record_offset,c.embedded
        FROM placement_spatial s JOIN placement p USING(id)
        LEFT JOIN model_binding b ON b.id=p.binding_id LEFT JOIN ide i ON i.id=b.ide_id
        LEFT JOIN collider c ON c.id=b.col_id
        WHERE s.maxx>=? AND s.minx<=? AND s.maxy>=? AND s.miny<=?
        AND p.interior=0 AND p.is_lod=0 ORDER BY p.id""",(x,u,y,v))]


def survey_faces(stock,row,*,include_undersides=False):
    if row["issues"] or row["embedded"] or row["dff_id"] is None or row["col_asset"] is None:
        raise ValueError(f"Unresolved survey geometry for {row['label']}")
    def load(ident):
        asset = stock.rows[ident]
        return stock.read(locator(asset,asset["kind"].lstrip(".")))
    model = load(row["dff_id"])
    collision = load(row["col_asset"])
    load(row["asset_id"])
    origin = tuple(row[k] for k in "xyz")
    rotation = fmt.instance_rotation(tuple(row[k] for k in ("qx","qy","qz","qw")),row["flags"])
    pair = []
    for layer in (render_triangles(model,upward_only=not include_undersides),
                  col_triangles(collision,row["record_offset"],row["col_name"])):
        faces = [tuple(fmt.transform(v,origin,rotation) for v in f) for f in layer]
        pair.append([face for face in faces if abs(cross(*face))>1e-8])
    if not all(pair):
        raise ValueError(f"No usable render and collision for {row['label']}")
    return pair


def face_interval(a,b,triangle):
    orientation = 1 if cross(*triangle)>0 else -1
    lo,hi = 0.,1.
    for u,v in zip(triangle,(*triangle[1:],triangle[0])):
        first,last = orientation*cross(u,v,a),orientation*cross(u,v,b)
        if first < -1e-10 and last < -1e-10:
            return None
        if first<0<=last:
            lo = max(lo,first/(first-last))
        elif last<0<=first:
            hi = min(hi,first/(first-last))
    return (lo,hi,triangle) if hi-lo>1e-10 else None


def walk_report(a,b,layers,*,max_gap,max_curb):
    """Measure projected gaps and height at all face crossings on a survey trace."""
    length = dist(a,b)
    intervals = [[span for face in layer if (span:=face_interval(a,b,face))] for layer in layers]
    cuts = sorted({0.,1.,*(point for layer in intervals for lo,hi,_ in layer for point in (lo,hi))})
    max_gap_seen,missing,curb,residual = 0.,0.,0.,0.
    previous = None
    for left,right in zip(cuts,cuts[1:]):
        middle = (left+right)/2
        active = [[tri for lo,hi,tri in layer if lo<=middle<=hi] for layer in intervals]
        if not all(active):
            missing += (right-left)*length
            max_gap_seen = max(max_gap_seen,missing)
            continue
        missing = 0.
        values = []
        for t in (left,right):
            p = tuple(x+t*(y-x) for x,y in zip(a,b))
            z = [max(height_at(p,tri) for tri in faces) for faces in active]
            residual = max(residual,abs(z[0]-z[1]))
            values.append(z[1])
        if previous is not None:
            curb = max(curb,abs(values[0]-previous))
        previous = values[1]
    if previous is None or max_gap_seen>max_gap or curb>max_curb or residual>.06:
        raise ValueError(f"Existing access trace failed at {a}: gap {max_gap_seen:.3f}, curb {curb:.3f}, residual {residual:.3f}")
    return {"start":a,"end":b,"gap":max_gap_seen,"curb":curb,"render_col_delta":residual}


def qualify_site(workspace,db,stock,config,parent):
    x,y,u,v = config["bounds"]
    a,b,c,d = config["halo"]
    zone = db.execute("SELECT * FROM zone WHERE code=? AND type=3",(config["zone"],)).fetchone()
    if (not zone or not (zone["minx"]<=x<u<=zone["maxx"] and zone["miny"]<=y<v<=zone["maxy"]) or
            not (a<x<u<c and b<y<v<d)):
        raise ValueError("Urban parcel is outside the selected authored zone or survey halo")
    found = {row["id"]:row for row in local_placements(db,config["halo"])}
    grass,street = (found.get(config[k+"_placement"]) for k in ("ground","road"))
    if (not grass or not street or grass["label"]!=config["ground_name"] or
            street["label"]!=config["road_name"] or street["category"]!="road"):
        raise ValueError("Urban survey source placements do not match the selected parcel")
    terrain,road = (survey_faces(stock,row) for row in (grass,street))
    lot = rect(x,y,u,v)
    ground = GroundSurface(*terrain)
    support = ground.support(lot)
    if max(support)-min(support)>.16:
        raise ValueError("Urban trial parcel exceeds the measured foundation relief limit")
    road_link = db.execute("SELECT * FROM road WHERE id=?",(config["vehicle_link"],)).fetchone()
    if not road_link:
        raise ValueError("Urban trial lost its existing vehicle link")
    sa,sb = ((road_link["x"+n],road_link["y"+n]) for n in ("1","2"))
    sidewalk = tuple(config["sidewalk"])
    distance,t = distance_fraction(sidewalk,sa,sb)
    vehicle = tuple(i+t*(j-i) for i,j in zip(sa,sb))
    if distance>8 or not all(list(point_heights(*vehicle,layer)) for layer in road):
        raise ValueError("The indexed link is outside the measured road surface")
    sidewalk_hits = [list(point_heights(*sidewalk,layer)) for layer in road]
    if not all(sidewalk_hits):
        raise ValueError("The surveyed approach does not reach the existing sidewalk")
    existing_curb = abs(max(sidewalk_hits[1])-max(point_heights(*vehicle,road[1])))
    if existing_curb>config["maximum_existing_curb"]:
        raise ValueError("Existing curb and pavement differ by more than the pilot accessibility limit")
    published = parent.manifest["road_publication"]
    graph = workspace/"analysis"/f"road_target_{published}.json"
    with graph.open("rb") as handle:
        if file_digest(handle,"sha256").hexdigest()!=json.loads(parent.baseline)["target_sha256"]:
            raise ValueError("Published target bytes differ from the Anne–Argal baseline")
        handle.seek(0)
        target = json.load(handle)
    ends = {nav_key(road_link["src"]),nav_key(road_link["dst"])}
    if not any({e["from"],e["to"]}==ends for e in target["edges"] if e["source"]=="FLA4 vehicle navigation"):
        raise ValueError("The local road link is absent from the published observed target")
    turn = (y+v)/2
    if abs(sidewalk[1]-turn)>1e-7 or not u<sidewalk[0]<vehicle[0]<c:
        raise ValueError("The pilot requires an east frontage facing its existing street")
    half = config["walk_half_width"]
    apron = rect(u,turn-half,sidewalk[0],turn+half)
    for record in db.execute("""SELECT id,polygon FROM water WHERE minx<=? AND maxx>=?
                              AND miny<=? AND maxy>=?""",(c,a,d,b)):
        polygon = json.loads(record["polygon"])
        if overlaps(lot,polygon) or overlaps(apron,polygon):
            raise ValueError(f"Indexed water intersects the parcel or approach: {record['id']}")
    protected = []
    for row in found.values():
        if row["id"] in (grass["id"],street["id"]):
            continue
        for field in ("mesh_bounds","col_bounds"):
            item = json.loads(row[field] or "null")
            if item is None:
                continue
            box = rect(item[0],item[1],item[3],item[4])
            if overlaps(lot,box) or overlaps(apron,box):
                raise ValueError(f"Protected placement intersects parcel or approach: {row['label']}")
        if not (row["mesh_bounds"] or row["col_bounds"]):
            raise ValueError(f"Protected placement has unresolved bounds: {row['label']}")
        protected.append(row["id"])
    if any(overlaps(lot,[v[:2] for v in f]) for layer in road for f in layer):
        raise ValueError("Urban parcel intersects the surveyed street geometry")
    layers = [terrain[n]+road[n] for n in (0,1)]
    traces = [walk_report((u,turn+offset),(sidewalk[0],turn+offset),layers,
                          max_gap=config["maximum_access_gap"],max_curb=config["maximum_existing_curb"])
              for offset in (-half,-half/2,0,half/2,half)]
    return lot,ground,{"ground_relief":max(support)-min(support),"protected_placements":protected,
                      "vehicle_link":sorted(ends),"vehicle_point":vehicle,"sidewalk":sidewalk,
                      "sampled_existing_curb":existing_curb,"traces":traces}


def stock_ipl(placement):
    numbers = ", ".join(f"{v:.9f}" for v in (*placement["position"],*placement["quaternion"]))
    result = f"inst\r\n{placement['id']}, {placement['name']}, 0, {numbers}, -1\r\nend\r\n".encode("ascii")
    warnings = []
    parsed = list(fmt.ipl(result,lambda *args:warnings.append(args)))
    if (warnings or len(parsed)!=1 or parsed[0].model!=placement["id"] or parsed[0].flags or parsed[0].lod!=-1 or
            parsed[0].authored_name!=placement["name"] or
            dist(parsed[0].position,placement["position"])>1e-8 or
            dist(parsed[0].rotation,placement["quaternion"])>1e-8):
        raise ValueError("Urban stock placement failed IPL round trip")
    return result


def build(workspace,index):
    analysis = workspace/"analysis"
    config = read_json(workspace/"config/urban_cm03_trial.json")
    settings = read_json(workspace/"config/urban_cottonmouth.json")
    if config["schema"]!=1:
        raise ValueError("Unsupported urban field-trial schema")
    parent = source_package(analysis,"anne_argal_integrated",config["combined_manifest"],6)
    source = source_package(analysis,"prototype_anne_argal",parent.manifest["phase6"],2)
    start = signature(index.stat())
    with index.open("rb") as handle:
        snapshot = file_digest(handle,"sha256").hexdigest()
    if snapshot!=parent.manifest["snapshot"]:
        raise ValueError("Urban field trial requires the combined package's exact world index")
    with open_roads(workspace,index) as graph:
        row = graph.execute("SELECT report FROM road_publication WHERE digest=?",
                            (parent.manifest["road_publication"],)).fetchone()
        if not row or "14" not in json.loads(row[0])["intentional_isolation"]:
            raise ValueError("The required Phase 5 publication or isolation exception is missing")
    with ExitStack() as stack:
        world = stack.enter_context(closing(open_index(index)))
        registry = stack.enter_context(closing(open_registry(catalogue_path(workspace,index),index)))
        stock = InstalledAssets(workspace,world,stack)
        ground_lot,ground,survey = qualify_site(workspace,world,stock,config,parent)
        style = CityStyleManager(settings,registry).get(config["style"])
        block = {"key":key(config["site"],ground_lot),"level":0,"polygon":ground_lot,
                 "frontages":[{"edge":config["road_name"],"points":ground_lot[1:3],"offset":0}]}
        parcels,residual,available = ParcelGenerator().subdivide(block,[],style,config["road_name"])
        if len(parcels)!=1:
            raise ValueError("World-space pilot must qualify exactly one parcel")
        plot = parcels[0]
        plot["key"] = key(block["key"],plot["polygon"],plot["frontage"])
        candidates,rejections = stock.candidates(registry,style)
        placement,alternatives = BuildingSelector().select(plot,candidates,ground,style,config["seed"],Counter(),
                                                            [],settings["scoring"])
        if placement is None:
            raise ValueError("No qualified stock building fits the surveyed CM03 parcel")
        plot["reservations"] = UrbanPatternLibrary().reserve(plot,placement,style)
        block.update(parcels=parcels,residual=residual,available=available)
        metrics = CityValidator().validate([block],[placement],[],style,1,ground,candidates)
        stock.source.verify()
        if signature(index.stat())!=start:
            raise ValueError("World index changed while qualifying the urban parcel")
        baseline = json.loads(parent.baseline)
        dependencies = {tuple(d["source"]):d for d in baseline["dependencies"]}
        for dependency in stock.dependencies.values():
            source_key = tuple(dependency["source"])
            if dependencies.setdefault(source_key,dependency)!=dependency:
                raise ValueError("Urban and corridor packages disagree on a dependency")
        baseline["dependencies"] = sorted(dependencies.values(),key=lambda d:encoded(d["source"]))
        baseline["checksums"] = {p:hash_bytes(data) for package in (source,parent)
                                 for p,data in package.payloads.items() if p!="data/gta.dat"}
        before = parent.payloads["data/gta.dat"]
        relative = f"{URBAN_ROOT}/block.ipl"
        if walk_file(workspace/"game",relative).exists():
            raise ValueError("The urban trial path already exists in the original installation")
        payload = {"data/gta.dat":append_ipl(before),relative:stock_ipl(placement)}
        report = {**metrics,"site":config["site"],"zone":config["zone"],"bounds":config["bounds"],
                  "placement":{"model":placement["id"],"name":placement["name"],"position":placement["position"],
                               "facade_verified":False},
                  "survey":survey,"combined_manifest":parent.checksum,
                  "runtime":"pending explicit site, manifest and copy approval and game trial"}
        docs = {name:encoded(data) for name,data in (("baseline.json",baseline),("config.json",config),
                    ("validation.json",report),("scene.json",{"world_space":True,"block":block,"placement":placement,
                                                             "rejected_assets":rejections,
                                                             "rejected_fits":alternatives}))}
        manifest = {"schema":7,"site":config["site"],"combined":parent.checksum,"snapshot":snapshot,
                    "files":[{"path":p,"before":hash_bytes(before) if p=="data/gta.dat" else None,
                              "after":hash_bytes(b),"bytes":len(b)} for p,b in sorted(payload.items())],
                    "evidence":{p:hash_bytes(b) for p,b in docs.items()}}
        raw = encoded(manifest)
        bundle = {**docs,**{"payload/"+p:b for p,b in payload.items()},"backup/data/gta.dat":before,"manifest.json":raw}
        return {**report,"manifest_sha256":hash_bytes(raw)},bundle


def stage(workspace,index,*,dry_run=False):
    report,bundle = build(workspace,index)
    return report if dry_run else publish(workspace,report,bundle,DIRECTORY)
