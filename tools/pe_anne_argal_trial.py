"""Stage a single Anne–Argal trial scene from the verified Phase 6–8 packages."""
from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
from struct import pack, unpack

import pe_world_formats as fmt
from pe_prototype_patch import INTEGRATED_ROOT, verified_package, walk_file
from pe_road_geometry import col_triangles
from pe_terrain import BASE_IPL, BASE_PATHS, encoded, hash_bytes, publish, read_json, register_variant

DIRECTORY = "anne_argal_integrated"


def evidence(source, name):
    raw = walk_file(source.path,name).read_bytes()
    if hash_bytes(raw)!=source.manifest["evidence"][name]:
        raise ValueError(f"Source evidence changed during combined staging: {name}")
    return json.loads(raw)


def source_package(analysis, directory, digest, schema):
    if len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("Invalid source manifest digest")
    item = verified_package(analysis/directory/digest)
    if item.checksum!=digest or item.manifest["schema"]!=schema:
        raise ValueError("Unexpected source package digest or schema")
    return item


def merge_placements(original, terrain, road):
    def records(data):
        rows = data.decode("ascii").splitlines()
        if not rows or rows[0]!="inst" or rows[-1]!="end":
            raise ValueError("Combined trial requires a single text IPL instance section")
        warnings = []
        parsed = list(fmt.ipl(data,lambda *args:warnings.append(args)))
        if warnings or len(parsed)!=len(rows)-2 or any(p.flags or p.lod!=-1 for p in parsed):
            raise ValueError("Unexpected instance format in trial source")
        return rows[1:-1],parsed
    base,base_models = records(original)
    land,land_models = records(terrain)
    deck,deck_models = records(road)
    if ([p.model for p in base_models]!=[30998,30999,1294] or
            [p.model for p in land_models]!=[30998,30996,30997,1294] or
            [p.model for p in deck_models]!=[30995,30999,1294] or
            land[0]!=base[0] or deck[1]!=base[1] or land[-1]!=base[-1] or deck[-1]!=base[-1]):
        raise ValueError("Source IPLs do not replace only their expected Phase 6 instances")
    result = "\r\n".join(("inst",deck[0],*land[1:-1],base[-1],"end","")).encode("ascii")
    _,models = records(result)
    return result,models


def mesh_vertices(archive):
    members = {name:archive[start:start+size] for _,name,start,size in fmt.img_directory(BytesIO(archive),len(archive))}
    render,collision = {},{}
    for name,raw in members.items():
        if name.endswith(".dff"):
            clumps = list(fmt.dff_clumps(raw))
            if len(clumps)!=1 or len(clumps[0][1])!=1 or clumps[0][2]!=[(0,0)]:
                raise ValueError("Combined trial expected one static geometry per mesh")
            frames,geometries,_,_ = clumps[0]
            version,geometry = geometries[0]
            points,_ = fmt.geometry(geometry,version)
            render[name[:-4]] = {fmt.frame_point(frames,0,p) for p in points}
        elif name.endswith(".col"):
            for model,_,_,offset,_ in fmt.col(raw):
                collision[model] = {p for f in col_triangles(raw,offset,model) for p in f}
    if render.keys()!=collision.keys() or not render:
        raise ValueError("Combined trial has mismatched render and collision model IDs")
    return render,collision


def verify_seams(terrain_scene,road_scene,terrain_img,road_img,models):
    solved = terrain_scene["road_profile"]
    deck_edges = [(row[0],row[-1]) for row in road_scene["rows"]]
    if deck_edges!=list(zip(solved["left"],solved["right"],strict=True)):
        raise ValueError("Terrain and road packages disagree on the frozen lateral rails")
    renders,collision = mesh_vertices(terrain_img)
    rr,rc = mesh_vertices(road_img)
    renders.update(rr)
    collision.update(rc)
    names = tuple(p.authored_name for p in models[:-1])
    if set(names)!=renders.keys() or set(names)!=collision.keys():
        raise ValueError("Combined trial IPL and streamed model names differ")
    if (len({p.position for p in models[:-1]})!=1 or
            any(p.rotation!=(0.,0.,0.,1.) for p in models[:-1])):
        raise ValueError("Combined corridor requires a common origin and identity rotation")
    origin = models[0].position
    chunks = terrain_scene["chunks"]
    checks = 0
    for model,chunk in zip(names[1:],chunks,strict=True):
        for row in deck_edges[chunk["first"]:chunk["last"]+1]:
            for point in row:
                local = tuple(p-o for p,o in zip(point,origin))
                render = unpack("<3f",pack("<3f",*local))
                col = tuple(round(v*128)/128 for v in local)
                if (render not in renders[names[0]] or render not in renders[model] or
                        col not in collision[names[0]] or col not in collision[model]):
                    raise ValueError(f"Serialized road and shoulder edges differ at {point}")
                checks += 1
    return checks


def build(workspace,index):
    analysis = workspace/"analysis"
    receipt = read_json(analysis/"phase6_runtime_receipt.json")
    digests = {str(n):read_json(analysis/f"phase{n}_stage_summary.json")["manifest_sha256"] for n in (7,8)}
    base = source_package(analysis,"prototype_anne_argal",receipt["manifest_sha256"],2)
    land = source_package(analysis,"terrain_anne_argal",digests["7"],3)
    deck = source_package(analysis,"road_anne_argal",digests["8"],4)
    with index.open("rb") as handle:
        snapshot = file_digest(handle,"sha256").hexdigest()
    for source in (land,deck):
        if (source.manifest["phase6"]!=base.checksum or
                any(source.manifest[key]!=base.manifest[key] for key in ("site","road_publication","snapshot")) or
                source.backup!=base.payloads["data/gta.dat"]):
            raise ValueError("Source trials require the exact same Phase 6 baseline")
    if snapshot!=base.manifest["snapshot"] or deck.manifest["comparison_phase7"]!=land.checksum:
        raise ValueError("Source trials do not match the current index and exact compared terrain")
    terrain_root,road_root = "data/pe_phase7/terrain","data/pe_phase8/road"
    ipl,models = merge_placements(base.payloads[BASE_IPL],land.payloads[terrain_root+".ipl"],
                                  deck.payloads[road_root+".ipl"])
    land_scene,road_scene = evidence(land,"scene.json"),evidence(deck,"scene.json")
    checks = verify_seams(land_scene,road_scene,land.payloads[terrain_root+".img"],deck.payloads[road_root+".img"],models)
    # Both archives and both IDEs remain byte-for-byte copies. Only the IPL joins their instances.
    payloads = {}
    for source,stem in ((land,terrain_root),(deck,road_root)):
        for ext in (".img",".ide"):
            payloads[f"{INTEGRATED_ROOT}/{Path(stem).name}{ext}"] = source.payloads[stem+ext]
    warnings = []
    ids = {row[2] for name,content in payloads.items() if name.endswith(".ide")
           for row in fmt.ide(content,lambda *args:warnings.append(args))}
    if ids!={p.model for p in models[:-1]} or warnings:
        raise ValueError("Combined trial IDE definitions do not match generated placements")
    before = base.payloads["data/gta.dat"]
    payloads[f"{INTEGRATED_ROOT}/corridor.ipl"] = ipl
    payloads["data/gta.dat"] = register_variant(before,INTEGRATED_ROOT,"corridor",resources=("terrain","road"))
    if any(walk_file(workspace/"game",name).exists() for name in payloads if name!="data/gta.dat"):
        raise ValueError("Combined trial resources conflict with the original installation")
    source = json.loads(base.baseline)
    dependencies = {}
    for item in (base,land,deck):
        baseline = json.loads(item.baseline)
        if baseline["engine"]["source_checksums"]!=source["engine"]["source_checksums"]:
            raise ValueError("Source trials require different engine inputs")
        for dependency in baseline["dependencies"]:
            key = tuple(dependency["source"])
            if dependencies.setdefault(key,dependency)!=dependency:
                raise ValueError("Source trials disagree on a shared asset")
    source["checksums"] = {p:hash_bytes(base.payloads[p]) for p in BASE_PATHS}
    source["dependencies"] = sorted(dependencies.values(),key=lambda d:encoded(d["source"]))
    report = {"site":base.manifest["site"],"phases":[6,7,8],"input_manifests":{"6":base.checksum,**digests},
              "serialized_shared_rail_checks":checks,"placements":[p.model for p in models],
              "runtime":"pending approved combined gameplay trial"}
    proof = {"baseline.json":encoded(source),"validation.json":encoded(report)}
    manifest = {"schema":6,"site":base.manifest["site"],"snapshot":snapshot,
                "phase6":base.checksum,"phase7":land.checksum,"phase8":deck.checksum,
                "road_publication":base.manifest["road_publication"],
                "files":[{"path":p,"before":hash_bytes(before) if p=="data/gta.dat" else None,
                          "after":hash_bytes(b),"bytes":len(b)} for p,b in sorted(payloads.items())],
                "evidence":{p:hash_bytes(b) for p,b in proof.items()}}
    raw = encoded(manifest)
    bundle = {**proof,**{"payload/"+p:b for p,b in payloads.items()},
              "backup/data/gta.dat":before,"manifest.json":raw}
    return {**report,"manifest_sha256":hash_bytes(raw)},bundle


def stage(workspace,index,*,dry_run=False):
    report,bundle = build(workspace,index)
    return report if dry_run else publish(workspace,report,bundle,DIRECTORY)
