"""Join a fitted approach to the installed batch and stage a reversible successor."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import ExitStack
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from pe_landmass_atlas import write
from pe_prototype_formats import validate_buffers
from pe_prototype_patch import WATER, execute, verified_package
from pe_road_approach import active_package, installed_models, junction_resources
from pe_terrain_engine import area, mesh_slopes, triangle_overlap
from pe_terrain_join import fit_terrain, perimeter
from pe_urban_geometry import intersect_convex
from pe_world_build import WorldBuild, digest, encoded, file_hash, load, stage_directory
from pe_world_build_export import archive_batch, archive_size, instances, model_name, pack_model, registration, stable_ids
from pe_world_build_geometry import Spatial, extent
from pe_where import game as game_folder


def validate_surface(groups,expected):
    numbered = [f for _,_,faces,_ in groups for f in faces]
    outside = perimeter(numbered)
    links = dict(outside)
    if not links or len(links)!=len(outside) or set(links)!=set(links.values()):
        raise ValueError("Unpaired cumulative mesh boundary")
    first = current = min(links)
    while current in links:
        current = links.pop(current)
    if links or first!=current:
        raise ValueError("Cumulative mesh has an internal seam, hole or disconnected boundary")
    total = sum(map(area,numbered))
    if abs(total-expected)>.025:
        raise ValueError(f"Cumulative union area differs from source footprints by {total-expected}")
    index = Spatial(enumerate(numbered),lambda item:item[1],size=16)
    for i,f in enumerate(numbered):
        if any(j<i and area(triangle_overlap(f,q))>1e-7 for j,q in index.query(f)):
            raise ValueError(f"Positive-area overlap in cumulative mesh at {i}")
    return total


def combine(models,extension,report,materials):
    old = [(n,m) for n,m in models.items() if m["role"]=="terrain"]
    parent_area = 0.
    for m in models.values():
        render = Counter(tuple(sorted(f)) for f in m["render"])
        collision = Counter(tuple(sorted(f)) for f in m["collision"])
        if render!=collision:
            raise ValueError("Installed parent render and collision geometry differ")
        parent_area += sum(map(area,m["render"]))
    key = digest(encoded(report["nodes"]))[:15]
    added = [(model_name(key+role,cell),pos,faces,materials[material])
             for field,role,material in (("meshes","road","road"),("shoulders","shoulder","terrain"))
             for cell,pos,faces in extension[field]]
    old_faces = [f for _,m in old for f in m["render"]]
    added_faces = [f for _,_,fs,_ in added for f in fs]
    kept,split = fit_terrain(old_faces,added_faces)
    groups = [(n,m["position"],m["render"],materials["road"]) for n,m in models.items() if m["role"]=="road"]
    changed = []
    for sections,by_model in ((iter(kept),[(n,m["position"],m["render"],materials["terrain"]) for n,m in old]),
                              (iter(split),added)):
        for n,pos,faces,mat in by_model:
            result = [f for _ in faces for f in next(sections)]
            if n in models and result!=faces:
                changed.append(n)
            if result:
                if max(next(mesh_slopes(f,[(0,1,2)])) for f in result)>.08:
                    raise ValueError(f"Rebased surface exceeds grade budget: {n}")
                groups.append((n,pos,result,mat))
    replaced = sum(report[k]["parent_terrain"] for k in ("existing_overlap_xy","shoulder_overlap_xy"))
    expected = parent_area+report["serialized_deck_xy"]+report["shoulder_xy"]-replaced
    total = validate_surface(groups,expected)
    return groups,dict(parent_xy=parent_area,replaced_parent_terrain_xy=replaced,union_xy=total,
                       added_footprint_xy=total-parent_area,changed_parent_models=changed)


def regional_delta(analysis,groups,parent_models):
    added = [f for _,_,fs,_ in groups for f in fs]
    x,y,u,v = extent([p for f in added for p in f])
    records = []
    for feature in load(analysis/"regional_terrain_ledger.geojson")["features"]:
        poly = feature["geometry"]["coordinates"][0][:-1]
        a,b,c,d = extent(poly)
        if c>=x and a<=u and d>=y and b<=v:
            prop = feature["properties"]
            records.append((prop["region"],prop["class"],poly))
    index = Spatial(records,lambda r:r[2],size=64)
    region = defaultdict(Counter)
    for sign,faces in ((1,added),(-1,[f for m in parent_models.values() for f in m["render"]])):
        for f in faces:
            for rid,kind,poly in index.query(f):
                region[rid][kind] += sign*area(intersect_convex(f,poly))
    return {r:{k:v for k,v in counts.items() if abs(v)>1e-6} for r,counts in region.items()}


def package_assets(world,groups,revision,materials,retained=(),prior_resources=()):
    assigned = stable_ids(world,[n for n,_,_,_ in groups])
    new_models = assigned.keys() - set(retained)
    if len(assigned)!=len(groups) or len(new_models)>min(world.budget[k] for k in ("generated_models","generated_instances")):
        raise ValueError("Cumulative model count exceeds budget or duplicates an identity")
    for mat in materials.values():
        world.materials(mat)
    prefix = "data/pew_"+revision[:12]
    files,placement,batch = {},[],[]
    archives = 0
    maximum_delta = 0.
    def flush():
        nonlocal archives,maximum_delta
        if archives>=world.budget["img_slots"]+sum(p.endswith(".img") for p in prior_resources):
            raise ValueError("Cumulative IMG slot budget exhausted")
        member = f"pe{revision[:10]}{archives:03}.col"
        if world._world.execute("SELECT 1 FROM asset WHERE lower(stem)=? LIMIT 1",(member[:-4],)).fetchone():
            raise ValueError("COL member conflicts with a stock name")
        img = archive_batch(batch,member)
        definitions = [m for m,_,_ in batch]
        checks = validate_buffers(img,definitions,member)
        maximum_delta = max(maximum_delta,*(r["max_contact_delta"] for r in checks))
        stem = f"{prefix}/batch{archives:05}"
        files[stem+".img"] = img
        files[stem+".ide"] = ("\r\n".join(["objs",*(f"{m['id']}, {m['name']}, {m['dictionary']}, {m['draw']}, 0"
                               for m in definitions),"end",""])).encode("ascii")
        archives += 1
        batch.clear()
    for name,pos,faces,material in sorted(groups):
        if len(faces)>world.budget["faces_per_model"]:
            raise ValueError("Cumulative mesh exceeds face budget")
        item = pack_model(name,assigned[name],pos,faces,material)
        if batch and (len(batch)>=world.budget["models_per_archive"] or
                      archive_size([*batch,item])>world.budget["archive_bytes"]):
            flush()
        if archive_size([item])>world.budget["archive_bytes"]:
            raise ValueError("Cumulative mesh cannot fit archive")
        batch.append(item)
        placement.append(dict(id=assigned[name],name=name,position=pos,quaternion=(0,0,0,1)))
    flush()
    capacity = world.budget["instances_per_ipl"]
    slots = world.budget["ipl_slots"]+sum(p.endswith(".ipl") for p in prior_resources)
    if len(placement)>slots*capacity:
        raise ValueError("Cumulative placement list exceeds available IPL batches")
    for seq,start in enumerate(range(0,len(placement),capacity)):
        files[f"{prefix}/place{seq:05}.ipl"] = instances(placement[start:start+capacity])
    return files,assigned,maximum_delta


def supersede(before,prior,files):
    lines,seen = [],set()
    tokens = {p.rsplit(".",1)[1].upper().encode()+b" "+p.replace("/","\\").encode():p for p in prior}
    for line in before.splitlines(keepends=True):
        key = line.strip()
        if key in tokens:
            if key in seen:
                raise ValueError("Duplicate parent registration")
            seen.add(key)
        else:
            lines.append(line)
    if seen!=set(tokens):
        raise ValueError("Active registration differs from the complete parent batch")
    return registration(b"".join(lines),files)


def build(root,parent,approach):
    target = game_folder(root)
    plan = load(parent/"plan.json")
    materials = {j["kind"]:j["material"] for j in plan["jobs"]}
    report = load(approach/"fit_report.json")
    prior = active_package(root,parent,report["parent_install"])
    previous = prior.manifest["coverage"]
    inventory_path = root/"analysis/construction_inventory.json"
    canonical_index = root/"analysis/project_eagle_world.sqlite"
    if (report["index_sha256"]!=file_hash(canonical_index) or report["graph_sha256"]!=plan["graph"]["sha256"]
        or file_hash(inventory_path)!=previous["inventory_sha256"]):
        raise ValueError("Source evidence differs from fitted approach")
    if (report["radar"]["water_like"] or not report["radar"]["native_centers"] or report["indexed_water_candidates"]
        or any(row.get("unresolved") or any(row["deck_face_hits"].values()) for row in report["protected_placements"])
        or report["existing_overlap_xy"]["parent_road"] or report["shoulder_overlap_xy"]["parent_road"]
        or report["existing_overlap_xy"]["stock_road"]+report["shoulder_overlap_xy"]["stock_road"]>.01):
        raise ValueError("Unresolved protected, water or retained-pavement intersection")
    models = installed_models(target,prior,materials["road"]["texture"],include_interiors=False)
    frozen=junction_resources(prior)
    junction_models=[models.pop(j["model"]) for group in ("stock_junctions","block_ground")
                     for j in previous.get(group,{}).values()]
    fitted_bytes = (approach/"fitted_road.json").read_bytes()
    if digest(fitted_bytes)!=report["fitted_sha256"]:
        raise ValueError("Fitted geometry differs from the surveyed and validated approach")
    fitted = json.loads(fitted_bytes)
    interior_paths = set(previous.get("interiors",{}).get("files",[]))
    if interior_paths:
        # Dry cells are shared stock-material instances. Any overlap needs its
        # own clipped terrain revision before the successor can carry them on.
        from pe_construction_ledger import GRID, cell_xy, W
        from pe_world_formats import ipl
        from pe_urban_geometry import rect
        from pe_world_build_geometry import extent as footprint
        from pe_interior_terrain import piece_bounds, piece_key, placement_key
        occupied = defaultdict(list)
        for p in interior_paths:
            if p.endswith(".ipl"):
                for row in ipl(prior.payloads[p],lambda *msg: None):
                    cell,slot = piece_key(placement_key(*row.position[:2]))
                    occupied[cell].append(rect(*piece_bounds(cell,slot)))
        for key in ("meshes","shoulders"):
            for _,_,faces in fitted[key]:
                for face in faces:
                    x,y,u,v = footprint(face)
                    a,b = cell_xy(x,y)
                    c,d = cell_xy(u,v)
                    for j in range(b,d+1):
                        for i in range(a,c+1):
                            if any(area(intersect_convex(face,q))>1e-7 for q in occupied.get(j*W+i,())):
                                raise ValueError("New road intersects installed dry terrain")
    groups,coverage = combine(models,fitted,report,materials)
    for model in junction_models:
        protected=Spatial(model["render"],lambda f:f,size=16)
        for _,_,faces,_ in groups:
            if any(area(triangle_overlap(f,q))>1e-7 for f in faces for q in protected.query(f)):
                raise ValueError("Road construction intersects an installed junction")
    coverage["additional_xy_by_region_class"] = regional_delta(root/"analysis",groups,models)
    coverage["chunks"] = {kind:sum(mat==material for _,_,_,mat in groups)
                          for kind,material in materials.items()}
    coverage["terrain_xy"] = sum(area(f) for _,_,faces,mat in groups
                                  if mat==materials["terrain"] for f in faces)
    measured = sum(sum(r.values()) for r in coverage["additional_xy_by_region_class"].values())
    if abs(measured-coverage["added_footprint_xy"])>.025:
        raise ValueError("Additional area does not reconcile to the world inventory")
    if previous.get("kind")=="cumulative-construction-batch":
        coverage["delta_xy_by_region_class"] = coverage["additional_xy_by_region_class"]
        totals = {str(r):Counter(values) for r,values in previous["additional_xy_by_region_class"].items()}
        for region,values in coverage["delta_xy_by_region_class"].items():
            totals.setdefault(str(region),Counter()).update(values)
        coverage["additional_xy_by_region_class"] = totals
    revision = digest(encoded([prior.checksum,groups,report["nodes"],materials]))
    output = stage_directory(root,approach/"cumulative")
    with ExitStack() as stack:
        world = WorldBuild(root,parent/"plan.json",parent/"state",stack)
        with world.db:
            world.db.execute("BEGIN IMMEDIATE")
            files,ids,deviation = package_assets(world,groups,revision,materials,models,
                prior.payloads.keys()-interior_paths)
    for name in models:
        # The active model definition remains bound to its original identity.
        if name not in ids:
            raise ValueError("Cumulative release dropped a parent model")
    from pe_world_formats import ide
    def invalid(*reason):
        raise ValueError(str(reason))
    for path,data in prior.payloads.items():
        if path.endswith(".ide") and path not in frozen and path not in [*previous.get("interiors",{}).get("files",[]),*previous.get("regions",{}).get("files",[])]:
            for row in ide(data,invalid):
                if ids[row[3]]!=row[2]:
                    raise ValueError("Cumulative release changed a retained model ID")
    prior_assets = {p:digest(b) for p,b in prior.payloads.items() if p not in ("data/gta.dat",WATER)}
    if frozen:
        append_resources(files,{p:prior.payloads[p] for p in frozen},revision)
        for group in ("stock_junctions","block_ground"):
            if group in previous:
                coverage[group]=previous[group]
    if "regions" in previous:
        carried = append_resources(files,{p:prior.payloads[p] for p in previous["regions"]["files"]},revision)
        coverage["regions"] = dict(previous["regions"],files=carried)
    if "interiors" in previous:
        copied = append_resources(files,{p:prior.payloads[p] for p in previous["interiors"]["files"]},revision)
        coverage["interiors"] = dict(previous["interiors"],files=copied)
    before = prior.payloads["data/gta.dat"]
    files["data/gta.dat"] = supersede(before,prior_assets,files)
    baseline = json.loads(prior.baseline)
    baseline["parent_release"] = dict(manifest=prior.checksum,revision=prior.manifest["world_revision"],resources=prior_assets)
    dependencies = {tuple(d["source"]):d for d in baseline["dependencies"]}
    for item in report["dependencies"]:
        if dependencies.setdefault(tuple(item["source"]),item)!=item:
            raise ValueError("Approach and parent source fingerprints disagree")
    baseline["dependencies"] = list(dependencies.values())
    base = encoded(baseline)
    base_receipt = load(parent/"stage_receipt.json")
    def pairs(nodes):
        return {tuple(sorted(p)) for p in zip(nodes,nodes[1:])}
    added = {tuple(sorted(p)) for p in report["graph_pairs"]} if "graph_pairs" in report else pairs(report["nodes"])
    inventory = load(inventory_path)
    built = pairs(inventory["batches"][base_receipt["batch"]]["route_nodes"])
    cursor = prior
    while cursor.manifest["coverage"]["kind"]=="cumulative-construction-batch":
        cover = cursor.manifest["coverage"]
        if "built_graph_pairs" in cover:
            built.update(map(tuple,cover["built_graph_pairs"]))
            break
        built.update(pairs(cover["nodes"]))
        reference = cover.get("parent_receipt","phase9c_construction_batch/installation_receipt.json")
        cursor = verified_package((root/"analysis"/reference).parent/"trial_packages"/cover["previous"])
        if cursor.checksum!=cover["previous"]:
            raise ValueError("Inherited road coverage refers to another package")
    if built.intersection(added):
        raise ValueError("Construction duplicates an already delivered road interval")
    inherited_length = previous.get("total_road_xy",base_receipt["road_xy"]+previous.get("added_road_xy",0))
    coverage.update(kind="cumulative-construction-batch",batch=base_receipt["batch"]+"-"+digest(encoded(report["nodes"]))[:12],
        region=next(iter(plan["regions"])),nodes=report["nodes"],inventory_sha256=prior.manifest["coverage"]["inventory_sha256"],
        parent_receipt=(prior.path.parent.parent/"installation_receipt.json").relative_to(root/"analysis").as_posix(),
        total_road_xy=inherited_length+report["profile"]["length"],
        graph_pairs=sorted(added),built_graph_pairs=sorted(built|added),
        previous=prior.checksum,added_road_xy=report["profile"]["length"],models=len(ids),model_ids=ids,
        faces=sum(len(fs) for _,_,fs,_ in groups),max_decoded_contact_delta=deviation,full_world_complete=False)
    return stage_release(root,output,target,revision,coverage,base,before,files)


def append_resources(files,resources,revision):
    """Copy frozen archive/IDE pairs and IPLs into a cumulative release namespace."""
    prefix = "data/pew_"+revision[:12]
    copied = []
    for suffix,stem in ((".img","batch"),(".ide","batch"),(".ipl","place")):
        names = sorted(p for p in resources if p.endswith(suffix))
        offset = sum(p.endswith(suffix) for p in files)
        for i,p in enumerate(names,offset):
            name = f"{prefix}/{stem}{i:05}{suffix}"
            if name in files:
                raise ValueError("Duplicate cumulative package path")
            files[name] = resources[p]
            copied.append(name)
    return copied


def stage_release(root,output,target,revision,coverage,base,before,files,water=None):
    """Stage a release; water is the installed water file when the release replaces it."""
    originals = {"data/gta.dat":before,**({WATER:water} if water is not None else {})}
    rows = [dict(path=p,before=digest(originals[p]) if p in originals else None,after=digest(b),bytes=len(b))
            for p,b in sorted(files.items())]
    manifest = encoded(dict(schema=8,world_revision=revision,coverage=coverage,files=rows,evidence={"baseline.json":digest(base)}))
    package = output/"trial_packages"/digest(manifest)
    contents = {"baseline.json":base,"manifest.json":manifest,**{"backup/"+p:b for p,b in originals.items()},
                **{"payload/"+p:b for p,b in files.items()}}
    package.parent.mkdir(parents=True,exist_ok=True)
    if not package.exists():
        with TemporaryDirectory(dir=package.parent) as tmp:
            folder = Path(tmp)/"release"
            for name,data in contents.items():
                path = folder/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(data)
            folder.rename(package)
    if verified_package(package).checksum!=package.name:
        raise ValueError("Unexpected staged cumulative release")
    check = execute(package,target,root/"game",construction=True)
    write(output/"stage_receipt.json",encoded(dict(coverage=coverage,package=package.relative_to(root).as_posix(),
        manifest=package.name,dry_run=check,status="staged")))
    return package


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--parent",type=Path,required=True)
    parser.add_argument("--approach",type=Path,required=True)
    args = parser.parse_args()
    print(build(Path(__file__).resolve().parents[1],args.parent.resolve(),args.approach.resolve()))
