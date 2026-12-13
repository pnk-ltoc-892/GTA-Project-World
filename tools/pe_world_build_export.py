"""Validate and stage a combined, checksummed world overlay without writing to game."""
from collections import Counter, defaultdict
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory
import re

import pe_world_formats as fmt
from pe_prototype_formats import bounds, col3, dff, img, validate_buffers
from pe_terrain_engine import area, cross, height_at, triangle_overlap
from pe_urban_geometry import intersect_convex, pieces, ring
from pe_world_build import digest, encoded, file_hash, load
from pe_world_build_geometry import EPS, Spatial


def construction_scope(world):
    """Bind a construction stage to the independent, installed-map inventory."""
    request = world.plan.get("coverage_release")
    if request is None:
        return {"kind":"offline-preview","full_world_complete":False}, []
    if request.get("kind")!="construction-batch":
        return {}, ["A full-world release needs a reconciled world ledger and explicit exclusions"]
    root = world.workspace/"analysis"
    path = root/"construction_inventory.json"
    data = load(path)
    if (file_hash(path)!=request["inventory_sha256"] or
            file_hash(root/"regional_terrain_ledger.geojson")!=data["ledger_sha256"] or
            data["index_sha256"]!=world.plan["snapshots"]["index"] or
            data["graph_sha256"]!=world.plan["graph"]["sha256"]):
        return {}, ["Construction inventory or source revision differs from the submitted plan"]
    if request["id"] not in data["batches"]:
        return {}, ["Unknown batch in construction inventory"]
    batch = data["batches"][request["id"]]
    region = str(batch["region"])
    roads = [j for j in world.jobs.values() if j["kind"]=="road"]
    lands = [j for j in world.jobs.values() if j["kind"]=="terrain"]
    box = batch["bounds"]
    from pe_urban_geometry import rect
    expected = [list(p) for p in rect(*box)]
    if (request["id"]!=batch["id"] or set(world.plan["regions"])!={region} or
        len(world.jobs)!=2 or len(roads)!=1 or len(lands)!=1 or roads[0].get("nodes")!=batch["route_nodes"]
        or lands[0]["polygons"]!=[expected] or lands[0].get("depends")!=[roads[0]["id"]]
        or any(job["region"]!=region for job in world.jobs.values())):
        return {}, ["Submitted construction scope differs from the terrain and road ledger"]
    total = 0.
    edges = Counter()
    for job in (roads[0],lands[0]):
        status,result,_ = world.result(job["id"])
        if status!="done" or not result.get("meshes"):
            return {}, [f"{job['id']} has no validated generated surface"]
        for _,_,faces in result["meshes"]:
            for face in faces:
                if any(not (box[0]<=x<=box[2] and box[1]<=y<=box[3]) for x,y,_ in face):
                    return {}, ["Generated surface extends beyond the ledger polygon"]
                total += area(face)
                vertices = list(map(tuple,face))
                edges.update(zip(vertices,vertices[1:]+vertices[:1]))
    for (a,b),count in edges.items():
        outer = (a[0]==b[0] and a[0] in (box[0],box[2]) or a[1]==b[1] and a[1] in (box[1],box[3]))
        if count!=1 or edges[b,a]!=int(not outer):
            return {}, ["Serialized batch has an open, repeated or mismatched edge"]
    if abs(total-batch["area_xy"])>0.05:
        return {}, ["Serialized surface area differs from the selected ledger polygon"]
    return dict(kind=request["kind"],batch=batch["id"],inventory_sha256=request["inventory_sha256"],
                footprint_xy=batch["area_xy"],serialized_xy=total,road_xy=batch["road_length_xy"],
                world_anchor_pairs=data["road_pairs"],region_owners=data["region_owners"],
                full_world_complete=False), []


def validate(world):
    info = world.report()
    scope,findings = construction_scope(world)
    if info["unassigned_edges"] and scope.get("kind")!="construction-batch":
        findings.append(f"{info['unassigned_edges']} target edge pairs require disposition")
    if info["unfinished_regions"]:
        findings.append("Unfinished regions: "+", ".join(info["unfinished_regions"]))
    meshes,buildings = [],[]
    sockets = {}
    terrain_edges = defaultdict(set)
    for ident in world.order:
        status,result,_ = world.result(ident)
        if status!="done":
            findings.append(f"{ident}: {status}")
            continue
        for _,_,faces in result.get("meshes",[]):
            meshes.extend((ident,f) for f in faces)
            survey = world.surveys[world.jobs[ident]["region"]]
            for face in faces:
                profile = ring(face)
                if any(intersect_convex(profile,p) for spatial in (survey.protected,survey.water,survey.unknown)
                       for p in spatial.query(profile)):
                    findings.append(f"{ident}: serialized mesh touches excluded space")
                    break
            if result["kind"]=="terrain":
                for face in faces:
                    for a,b in zip(face,(*face[1:],face[0])):
                        a,b = sorted((a,b))
                        terrain_edges[result.get("level",0),tuple(a[:2]),tuple(b[:2])].add((a[2],b[2]))
        meshes.extend((ident,f) for f in result.get("stock_surfaces",{}).get("render",[]) if abs(cross(*f))>EPS)
        buildings.extend((ident,p["footprint"]) for p in result.get("placements",[]))
        sockets[ident] = result.get("sockets",{})
    def positions(job,name):
        return sorted(tuple(round(v*128) for v in p) for p in sockets.get(job,{}).get(name,[]))

    for a,side,b,other in world.plan.get("connections",[]):
        first,second = positions(a,side),positions(b,other)
        if not first or first!=second:
            findings.append(f"Road socket mismatch between {a}/{side} and {b}/{other}")
    bad_seams = sum(len(levels)>1 for levels in terrain_edges.values())
    if bad_seams:
        findings.append(f"{bad_seams} matching XY terrain edges have unequal quantized elevations")
    spatial = Spatial(list(enumerate(meshes)),lambda x:x[1][1])
    conflicts = set()
    for i,(job,face) in enumerate(meshes):
        for j,(other,candidate) in spatial.query(face):
            if j>=i:
                break
            if max(p[2] for p in face)<min(p[2] for p in candidate)-.05 or max(
                    p[2] for p in candidate)<min(p[2] for p in face)-.05:
                continue
            shared = triangle_overlap(face,candidate)
            if area(shared)>EPS:
                delta = [height_at(p,face)-height_at(p,candidate) for p in shared]
                if min(delta)<=.05 and max(delta)>=-.05:
                    conflicts.add(tuple(sorted((job,other))))
    building_spatial = Spatial(list(enumerate(buildings)),lambda x:x[1][1])
    for i,(job,poly) in enumerate(buildings):
        for j,(other,candidate) in building_spatial.query(poly):
            if j>=i:
                break
            if any(intersect_convex(a,b) for a in pieces(poly) for b in pieces(candidate)):
                conflicts.add(tuple(sorted((job,other))))
    findings.extend(f"Conflicting generated footprints: {a}, {b}" for a,b in sorted(conflicts))
    info.update(findings=findings,valid=not findings,mesh_faces=len(meshes),buildings=len(buildings),coverage=scope)
    return info


def archive_batch(models, member):
    return img([(m["name"]+".dff",r) for m,r,_ in models]+[(member,b"".join(c for _,_,c in models))])


def archive_size(models):
    sizes = [len(r) for _,r,_ in models]+[sum(len(c) for _,_,c in models),8+32*(len(models)+1)]
    return sum(((n+2047)//2048)*2048 for n in sizes)


def model_ranges(budget):
    lo,hi=budget['model_id_range']
    if not 0<=lo<=hi<=65535:
        raise ValueError("Generated model range must fit the validated COL3 ID field")
    ranges=[range(lo,hi+1)]
    if 'supplemental_model_ids' in budget:
        a,b=budget['supplemental_model_ids']
        if not 0<=a<=b<lo:
            raise ValueError('Supplemental model range must precede the existing pool')
        ranges.append(range(a,b+1))
    return ranges


def stable_ids(world, identities):
    ranges=model_ranges(world.budget)
    world.stock  # Open the source index before reserving IDs.
    ids = set()
    ids.update(r[0] for r in world._world.execute("SELECT DISTINCT model_id FROM ide"))
    ids.update(r[0] for r in world._world.execute("SELECT DISTINCT model_id FROM placement"))
    ids.update(world.budget.get("reserved_model_ids",[]))
    world.db.execute("""CREATE TABLE IF NOT EXISTS model_ids (
                     name TEXT PRIMARY KEY,id INTEGER NOT NULL UNIQUE)""")
    existing = dict(world.db.execute("SELECT name,id FROM model_ids"))
    allocated = set(existing.values())
    free = (i for pool in ranges for i in pool if i not in ids and i not in allocated)
    output = {}
    for name in sorted(identities):
        ident = existing.get(name)
        if ident is None:
            ident = next(free,None)
            if ident is None:
                raise ValueError("Approved model ID pool exhausted")
            world.db.execute("INSERT INTO model_ids VALUES(?,?)",(name,ident))
        elif ident in ids or not any(ident in pool for pool in ranges):
            raise ValueError(f"Stable model ID {ident} conflicts with this source or budget")
        output[name] = ident
    return output


def model_name(job,local):
    return "pe"+digest(encoded((job,local)))[:17]


def pack_model(name,ident,origin,triangles,material,uv_scale=10,*,uv_transform=None):
    safe = r"[A-Za-z0-9_.-]+"
    if not all(re.fullmatch(safe,material[k]) for k in ("texture","dictionary")):
        raise ValueError("Invalid stock texture or dictionary name")
    if not 0<material["draw_distance"]<=material.get("measured_draw_limit",180):
        raise ValueError("Requested draw distance exceeds the material budget")
    if uv_transform is not None and (len(uv_transform)!=2 or any(len(axis)!=3 for axis in uv_transform)):
        raise ValueError("Stock UV projection requires two affine XY axes")
    lookup,vertices,faces = {},[],[]
    uv = []
    for triangle in triangles:
        face = []
        for point in triangle:
            p = tuple(point)
            if p not in lookup:
                lookup[p] = len(vertices)
                vertices.append(tuple(a-b for a,b in zip(p,origin)))
                uv.append((p[0]/uv_scale,p[1]/uv_scale) if uv_transform is None else
                          tuple(dx*p[0]+dy*p[1]+offset for dx,dy,offset in uv_transform))
            face.append(lookup[p])
        faces.append(tuple(face))
    sums = [[0.,0.,0.] for _ in vertices]
    for face in faces:
        a,b,c = [vertices[i] for i in face]
        u,v = [tuple(x-y for x,y in zip(p,a)) for p in (b,c)]
        normal = [u[(i+1)%3]*v[(i+2)%3]-u[(i+2)%3]*v[(i+1)%3] for i in range(3)]
        for index in face:
            for i in range(3):
                sums[index][i] += normal[i]
    normals = [tuple(x/hypot(*normal) for x in normal) for normal in sums]
    render = dff(vertices,faces,uv,material["texture"],name,normals=normals)
    collision = col3(vertices,faces,name,ident,material["surface"])
    model = dict(id=ident,name=name,position=origin,bounds=bounds(vertices),surface=material["surface"],
                 vertices=len(vertices),faces=len(faces),upper_faces=len(faces),texture=material["texture"],
                 dictionary=material["dictionary"],draw=material["draw_distance"],matched_faces=True)
    return model,render,collision


def registration(before, files):
    lines = before.splitlines(keepends=True)
    end = b"\r\n" if b"\r\n" in before else b"\n"
    for suffix in ("img","ide","ipl"):
        paths = sorted(p for p in files if p.endswith("."+suffix))
        if not paths:
            continue
        keyword = suffix.upper().encode("ascii")+b" "
        options = [i for i,line in enumerate(lines) if line.strip().upper().startswith(keyword)]
        if not options:
            raise ValueError(f"Baseline registration has no {suffix} insertion anchor")
        i = options[-1]
        if not lines[i].endswith((b"\n",b"\r")):
            lines[i] += end
        lines[i+1:i+1] = [keyword+p.replace("/","\\").encode("ascii")+end for p in paths]
    return b"".join(lines)


def instances(placements):
    lines = ["inst"]
    for p in placements:
        values = ", ".join(f"{v:.9f}" for v in (*p["position"],*p["quaternion"]))
        lines.append(f"{p['id']}, {p['name']}, 0, {values}, -1")
    data = ("\r\n".join([*lines,"end",""])).encode("ascii")
    errors = []
    parsed = list(fmt.ipl(data,lambda *args:errors.append(args)))
    if errors or len(parsed)!=len(placements) or any(
            x.model!=p["id"] or x.lod!=-1 or max(abs(a-b) for a,b in zip(x.position,p["position"]))>1e-8
            for x,p in zip(parsed,placements)):
        raise ValueError("Bulk text IPL failed round-trip")
    return data


def export(world, destination):
    report = validate(world)
    if not report["valid"]:
        raise ValueError("; ".join(report["findings"][:8]))
    prefix = "data/pew_"+world.revision[:12]
    names, placements, dependencies = [],[],{}
    for ident in world.order:
        _,job,_ = world.result(ident)
        names.extend(model_name(ident,index) for index,_,_ in job.get("meshes",[]))
        placements.extend(job.get("placements",[]))
        placements.extend(job.get("stock_placements",[]))
        for dependency in job.get("assets",[]):
            token = tuple(dependency["source"][:3])
            if dependencies.setdefault(token,dependency)!=dependency:
                raise ValueError("Conflicting fingerprints for a shared source")
    if len(names)!=len(set(names)) or len(names)>world.budget["generated_models"]:
        raise ValueError("Combined world has duplicate names or exceeds the model budget")
    if len(names)+len(placements)>world.budget["generated_instances"]:
        raise ValueError("Combined world exceeds the placement budget")
    current = world.source_dependencies([d["source"] for d in dependencies.values()])
    if list(dependencies.values())!=current:
        raise ValueError("A staged dependency differs from the approved source")
    world.stock.source.verify()
    before = (world.workspace/"game/data/gta.dat").read_bytes()
    if world.strict_sources and digest(before)!=world.plan["snapshots"]["registration"]:
        raise ValueError("Registration changed after source verification")
    baseline = world.workspace/"game"
    destination.mkdir(parents=True,exist_ok=True)
    with world.db, TemporaryDirectory(dir=destination) as scratch:
        world.db.execute("BEGIN IMMEDIATE")
        temp = Path(scratch)
        files = {}

        def put(path,data):
            if (baseline/path).exists() and path!="data/gta.dat":
                raise ValueError(f"Staged resource conflicts with the source installation: {path}")
            root = temp/"payload"/path
            root.parent.mkdir(parents=True,exist_ok=True)
            root.write_bytes(data)
            files[path] = dict(path=path,after=digest(data),bytes=len(data),
                               before=digest(before) if path=="data/gta.dat" else None)

        assigned = stable_ids(world,names)
        present = {r[0].lower() for r in world._world.execute("SELECT DISTINCT stem FROM asset") if r[0]}
        if present.intersection(names):
            raise ValueError("Generated archive member conflicts with an indexed asset name")
        n = 0
        batch = []

        def flush():
            nonlocal n
            if not batch:
                return
            if n>=world.budget["img_slots"]:
                raise ValueError("Combined world exhausts measured free IMG slots")
            member = f"pew{n:05}.col"
            if member[:-4] in present:
                raise ValueError(f"Archive collision member already exists: {member}")
            archive = archive_batch(batch,member)
            models = [m for m,_,_ in batch]
            validate_buffers(archive,models,member)
            put(f"{prefix}/batch{n:05}.img",archive)
            ide = ("\r\n".join(["objs",*(f"{m['id']}, {m['name']}, {m['dictionary']}, {m['draw']}, 0"
                                           for m in models),"end",""])).encode("ascii")
            errors = []
            if [r[2] for r in fmt.ide(ide,lambda *a:errors.append(a))]!=[m["id"] for m in models] or errors:
                raise ValueError("Bulk IDE failed round-trip")
            put(f"{prefix}/batch{n:05}.ide",ide)
            n += 1
            batch.clear()

        for ident in world.order:
            _,job,_ = world.result(ident)
            for index,origin,triangles in job.get("meshes",[]):
                name = model_name(ident,index)
                item = pack_model(name,assigned[name],origin,triangles,job["material"])
                if batch and (len(batch)>=world.budget["models_per_archive"] or
                              archive_size([*batch,item])>world.budget["archive_bytes"]):
                    flush()
                if archive_size([item])>world.budget["archive_bytes"]:
                    raise ValueError("Generated mesh cannot fit into an archive batch")
                batch.append(item)
                placements.append(dict(job=ident,name=name,id=assigned[name],position=origin,quaternion=(0,0,0,1)))
        flush()
        size = world.budget["instances_per_ipl"]
        for i,offset in enumerate(range(0,len(placements),size)):
            if i>=world.budget["ipl_slots"]:
                raise ValueError("Combined world exhausts measured free IPL slots")
            put(f"{prefix}/place{i:05}.ipl",instances(placements[offset:offset+size]))
        put("data/gta.dat",registration(before,files))
        backup = temp/"backup/data"
        backup.mkdir(parents=True)
        (backup/"gta.dat").write_bytes(before)
        manifest = dict(schema=1,kind="world-overlay",revision=world.revision,approval=world.plan["approval"],
                        files=list(files.values()),dependencies=list(dependencies.values()),model_ids=assigned,
                        budget=world.budget,restore="Restore approved baseline registration and remove only hash-matched, unreferenced overlay files",
                        coverage=report["coverage"],runtime_status="staged, runtime validation pending")
        data = encoded(manifest)
        checksum = digest(data)
        (temp/"manifest.json").write_bytes(data)
        target = destination/checksum
        if target.exists():
            if (target/"manifest.json").read_bytes()!=data or any(
                    digest((target/"payload"/p).read_bytes())!=f["after"] for p,f in files.items()) or digest(
                    (target/"backup/data/gta.dat").read_bytes())!=digest(before):
                raise ValueError("Existing content-addressed export is inconsistent")
        else:
            temp.rename(target)
    return dict(manifest=checksum,stage=str(target),models=len(names),placements=len(placements),
                files=len(files),valid=True)
