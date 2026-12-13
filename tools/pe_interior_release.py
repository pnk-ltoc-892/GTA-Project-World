"""Verify staged interior terrain and compose a reversible cumulative deployment."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from io import BytesIO
import json
from math import hypot
from pathlib import Path
from struct import unpack_from

from pe_construction_ledger import AREA, GRID
from pe_cumulative_construction import append_resources, stage_release, supersede
from pe_interior_terrain import cell_geometry, piece_bounds, piece_key
from pe_prototype_formats import bounds, validate_buffers
from pe_road_approach import active_package
from pe_road_geometry import col_triangles, render_triangles
from pe_world_build import digest, encoded, file_hash, load, stage_directory
from pe_world_build_export import archive_batch, archive_size
from pe_world_formats import col, ide, img_directory, ipl


def invalid(*message):
    raise ValueError(str(message))


def validated_resources(folder,manifest):
    """Decode the written assets and compare every placed face with its survey cell."""
    resources = {}
    for path,expected in manifest["files"].items():
        data = (folder/"payload"/path).read_bytes()
        if digest(data)!=expected:
            raise ValueError("Terrain payload changed: "+path)
        resources[path] = data
    models = {}
    material = manifest["inputs"]["material"]
    for group in manifest["archives"]:
        data = resources[group["stem"]+".img"]
        parts = {n:data[a:a+b] for _,n,a,b in img_directory(BytesIO(data),len(data))}
        raw = parts.pop(group["col"])
        rows = list(ide(resources[group["stem"]+".ide"],invalid))
        if len(rows)!=len(group["models"]) or [r[3] for r in rows]!=group["models"]:
            raise ValueError("Terrain IDE does not match its model roster")
        for (name,ident,_,start,_),row in zip(col(raw),rows,strict=True):
            if ident!=row[2] or name!=row[3] or row[4]!=material["dictionary"] or ident!=manifest["model_ids"][name] or name in models:
                raise ValueError("Conflicting terrain definition or dictionary")
            dff = parts.pop(name+".dff")
            faces = render_triangles(dff)
            collision = col_triangles(raw,start,name)
            canonical = lambda fs:sorted(tuple(sorted(f)) for f in fs)
            if canonical(faces)!=canonical(collision) or len(faces)!=2:
                raise ValueError("Serialized terrain lacks matching collision")
            size = unpack_from("<I",raw,start+4)[0]+8
            definition = dict(name=name,id=ident,upper_faces=2,faces=2,vertices=4,texture=material["texture"],
                              matched_faces=True,surface=material["surface"],bounds=bounds([p for f in faces for p in f]))
            models[name] = (definition,dff,raw[start:start+size],canonical(faces))
        if parts:
            raise ValueError("Unbound DFF in terrain archive")
    expected = {}
    for checkpoint in sorted((folder/"checkpoints").glob("*.json")):
        saved = load(checkpoint)
        rows = saved["rows"]
        if digest(encoded([manifest["revision"],int(checkpoint.stem),rows]))!=saved["digest"]:
            raise ValueError("Changed terrain checkpoint")
        for k,region,status,z in rows:
            if status=="generated":
                if k in expected:
                    raise ValueError("Duplicate checkpoint cell")
                expected[k] = (region,z)
    seams = {}
    for key,(_,heights) in expected.items():
        cell,slot = piece_key(key)
        if slot is not None and cell in expected:
            raise ValueError("Quarter overlaps a complete terrain cell")
        x,y,u,v = piece_bounds(cell,slot)
        a,b,c,d = heights
        if max(hypot(b-a,c-b),hypot(c-d,d-a))/(4*(u-x))>.08:
            raise ValueError(f"Terrain exceeds its grade budget at {key}")
        points = ((x,y,a),(u,y,b),(u,v,c),(x,v,d))
        for first,last in zip(points,points[1:]+points[:1]):
            samples = (first,tuple((left+right)/2 for left,right in zip(first,last)))
            for px,py,h in samples:
                if seams.setdefault((px,py),h)!=h:
                    raise ValueError(f"Decoded terrain boundary elevations differ at {px},{py}")
    total_area = sum(AREA if isinstance(k,int) else AREA/4 for k in expected)
    if total_area!=manifest["area_xy"] or total_area!=manifest["collision_area_xy"]:
        raise ValueError("Terrain area differs from independently counted pieces")
    for batch in manifest["batches"]:
        rows = list(ipl(resources[batch["path"]],invalid))
        for k,row in zip(batch["cells"],rows,strict=True):
            region,z = expected.pop(k)
            x,y,u,v = piece_bounds(*piece_key(k))
            name = row.authored_name
            if (row.position!=((x+u)/2,(y+v)/2,z[0]/4) or row.rotation!=(0,0,0,1)
                or row.model!=manifest["model_ids"][name] or region!=batch["region"]
                or models[name][3]!=sorted(tuple(sorted(f)) for f in cell_geometry([h-z[0] for h in z],u-x))):
                raise ValueError(f"Installed-form terrain or placement differs from cell {k}")
        if set(batch["models"])!={r.authored_name for r in rows}:
            raise ValueError("IPL depends on a different set of models")
    if expected or sum(len(b["cells"]) for b in manifest["batches"])!=manifest.get("generated_placements",manifest["generated_cells"]):
        raise ValueError("Staged cells and geographical inventory differ")
    return models,resources


def terrain_identities(resources):
    """Compare the content bound by each placement independently of archive grouping."""
    records = Counter()
    for path,data in resources.items():
        if path.endswith(".ipl"):
            for row in ipl(data,invalid):
                records["placement",row.position,row.rotation,row.model,row.authored_name,row.flags,row.lod]+=1
        elif path.endswith(".ide"):
            records.update(("ide",*row[1:]) for row in ide(data,invalid))
        elif path.endswith(".img"):
            for _,name,offset,length in img_directory(BytesIO(data),len(data)):
                raw = data[offset:offset+length]
                if name.endswith(".dff"):
                    records["dff",name,digest(raw)]+=1
                elif name.endswith(".col"):
                    for model,_,_,start,_ in col(raw):
                        size = unpack_from("<I",raw,start+4)[0]+8
                        records["col",model,digest(raw[start:start+size])]+=1
                else:
                    raise ValueError("Unexpected terrain archive member: "+name)
        else:
            raise ValueError("Unexpected terrain resource: "+path)
    return records


def build(root,parent,source,count):
    latest = load(source/"latest.json")
    folder = source/latest["revision"]
    manifest = load(folder/"terrain_manifest.json")
    if file_hash(folder/"terrain_manifest.json")!=latest["manifest_sha256"]:
        raise ValueError("Interior stage manifest changed")
    models,resources = validated_resources(folder,manifest)
    analysis = root/"analysis"
    pointer = load(analysis/"active_construction_receipt.json")
    active = active_package(root,parent,pointer["manifest_sha256"])
    previous = active.manifest["coverage"]
    layer = previous.get("interiors",{})
    rebased = bool(layer and layer["source"]!=latest["manifest_sha256"])
    expected_parent = active.checksum if rebased else layer.get("road_parent",active.checksum)
    if manifest["inputs"]["parent"]!=expected_parent:
        raise ValueError("Staged terrain must be rebased against the current map")
    ranked = sorted(manifest["batches"],key=lambda b:(-len(b["cells"]),len(b["models"]),b["region"],b["tile"]))
    count = len(ranked) if count=="all" else int(count)
    if not 0<count<=len(ranked) or (not rebased and count<=layer.get("batches",0)):
        raise ValueError("Select an increasing number of available terrain batches")
    selected = ranked[:count]
    used = sorted({name for b in selected for name in b["models"]})
    if set(used)&previous["model_ids"].keys() or {models[n][0]["id"] for n in used}&set(previous["model_ids"].values()):
        raise ValueError("Road/terrain model identity collision")
    revision = digest(encoded([active.checksum,latest["manifest_sha256"],count]))
    files = {}
    parent_assets = {p:digest(v) for p,v in active.payloads.items() if p!="data/gta.dat"}
    road_resources = {p:active.payloads[p] for p in parent_assets if p not in layer.get("files",[])}
    append_resources(files,road_resources,revision)
    interior = {}
    budget = load(parent/"plan.json")["budget"]
    material = manifest["inputs"]["material"]
    grouped = []
    for n in used:
        item = models[n][:3]
        if not grouped or len(grouped[-1])==budget["models_per_archive"] or archive_size([*grouped[-1],item])>budget["archive_bytes"]:
            grouped.append([])
        grouped[-1].append(item)
    for seq,items in enumerate(grouped):
        member = f"pe{revision[:10]}{seq:03}.col"
        img = archive_batch(items,member)
        definitions = [d for d,_,_ in items]
        # Source faces and vertex positions were independently checked above.
        validate_buffers(img,definitions,member)
        stem = f"batch{seq:05}"
        interior[stem+".img"] = img
        interior[stem+".ide"] = ("\r\n".join(["objs",*(f"{d['id']}, {d['name']}, {material['dictionary']}, {material['draw_distance']}, 0"
                                            for d in definitions),"end",""])).encode("ascii")
    totals = Counter()
    quarters = Counter()
    for i,b in enumerate(selected):
        interior[f"place{i:05}.ipl"] = resources[b["path"]]
        totals[b["region"]]+=sum(isinstance(k,int) for k in b["cells"])
        quarters[b["region"]]+=sum(isinstance(k,str) for k in b["cells"])
    placements = sum(totals.values())+sum(quarters.values())
    area_xy = (sum(totals.values())+sum(quarters.values())/4)*AREA
    styles = layer.get("styles",[])
    if styles:
        from pe_terrain_material_release import add_style_resources
        add_style_resources(interior,styles,analysis)
    boundaries=layer.get("boundaries",[])
    boundary_models=0
    instance_count=placements
    for reference in boundaries:
        from pe_terrain_boundary_layout import apply_bindings
        path=analysis/reference["path"]
        if file_hash(path)!=reference["sha256"]:
            raise ValueError("Saved boundary definition changed")
        instance_count,added=apply_bindings(interior,path.parent,load(path),budget)
        boundary_models+=added
    if layer:
        old = {path:active.payloads[path] for path in layer["files"]}
        if terrain_identities(old)-terrain_identities(interior):
            raise ValueError("Successor changes installed terrain placements, definitions or geometry")
        if area_xy<=layer["area_xy"]:
            raise ValueError("Successor must expand installed geographical coverage")
    paths = append_resources(files,interior,revision)
    before = active.payloads["data/gta.dat"]
    files["data/gta.dat"] = supersede(before,parent_assets,files)
    base = json.loads(active.baseline)
    base["parent_release"] = dict(manifest=active.checksum,revision=active.manifest["world_revision"],resources=parent_assets)
    coverage = dict(previous,previous=active.checksum,parent_receipt=pointer["receipt"],batch="interiors-"+revision[:12],
                    interiors=dict(road_parent=manifest["inputs"]["parent"],source=latest["manifest_sha256"],
                        terrain_manifest=(folder/"terrain_manifest.json").relative_to(analysis).as_posix(),
                        batches=count,files=paths,cells_by_region=totals,quarter_pieces_by_region=quarters,
                        models=len(used)+sum(len(load(analysis/s["fit"])["roster"]) for s in styles),placements=placements,area_xy=area_xy))
    if boundaries:
        coverage["interiors"].update(boundaries=boundaries,instance_count=instance_count)
        coverage["interiors"]["models"]+=boundary_models
    if styles:
        coverage["interiors"]["styles"]=styles
    destination = folder/"releases"/str(count)
    old_receipt = destination/"stage_receipt.json"
    if old_receipt.exists() and load(old_receipt)["coverage"]["previous"] != active.checksum:
        destination = destination/active.checksum
    return stage_release(root,stage_directory(root,destination),analysis/"phase6_working_game",
                         revision,coverage,encoded(base),before,files)


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--parent",type=Path,required=True)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--batches",required=True,help="Number of geographical batches, or all")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    print(build(root,args.parent,stage_directory(root,args.source),args.batches))
