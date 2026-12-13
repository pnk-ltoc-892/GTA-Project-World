"""Compare authored path nodes and directed links with installed construction surfaces."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from math import dist, isfinite
from pathlib import Path
import re
from statistics import median
from struct import unpack_from

from pe_landmass_atlas import write
from pe_prototype_site import stations
from pe_road_approach import active_package, installed_faces
from pe_road_geometry import point_heights
from pe_prototype_patch import walk_file
from pe_urban_geometry import rect
from pe_world_build import digest, encoded, file_hash, load, stage_directory
from pe_world_build_geometry import Spatial, extent
from pe_world_build_survey import extract
from pe_world_formats import fla4, fla4_node_heights, img_directory
from pe_world_index import open_index


def paired_height(x,y,spatial):
    hits = [set(point_heights(x,y,index.query([(x,y)]))) for index in spatial]
    return sorted({c for c in hits[1] if any(abs(c-r)<=.015 for r in hits[0])})


def stock_controls(root, parent, output, radius):
    """Measure FLA4 Z relative to paired stock pavement at the inventoried attachments."""
    if not isfinite(radius) or radius <= 0:
        raise ValueError("Specify a positive finite control radius")
    analysis = root/"analysis"
    target = analysis/"phase6_working_game"
    pointer = load(analysis/"active_construction_receipt.json")
    package = active_package(root,parent,pointer["manifest_sha256"])
    inventory_path = analysis/"construction_inventory.json"
    if file_hash(inventory_path) != package.manifest["coverage"]["inventory_sha256"]:
        raise ValueError("Control endpoints differ from the installed inventory")
    inventory = load(inventory_path)
    index = analysis/"project_eagle_world.sqlite"
    if file_hash(index) != inventory["index_sha256"]:
        raise ValueError("Control index changed")
    source_paths, results, tiles = {}, [], {}
    def verify_source(relative):
        if not relative.startswith("game/"):
            raise ValueError("Control requires a source game asset")
        installed = walk_file(target,relative[5:])
        if relative not in source_paths:
            source_paths[relative] = file_hash(installed)
            if source_paths[relative] != file_hash(walk_file(root,relative)):
                raise ValueError(f"Control asset changed in disposable game: {relative}")
        return installed
    with closing(open_index(index)) as db:
        for batch in inventory["batches"].values():
            for contact in batch["physical_endpoints"]:
                x,y = contact["xy"]
                box = x-radius,y-radius,x+radius,y+radius
                survey = extract(root,dict(polygons=[rect(*box)],z_range=[-4096,4096],
                    approval="Retained pavement at the inventoried route attachment",
                    surface_overrides={str(contact["placement"]):"road"}),inventory["index_sha256"])
                for dep in survey["dependencies"]:
                    verify_source(dep["path"])
                spatial = [Spatial(survey["road"][layer],lambda f:f,16) for layer in ("render","collision")]
                offsets, skipped = [], Counter()
                nodes = db.execute("""SELECT id,tile,slot,vehicle,x,y,z,flags FROM node WHERE vehicle=1
                                      AND x BETWEEN ? AND ? AND y BETWEEN ? AND ? ORDER BY id""",
                                   (box[0],box[2],box[1],box[3]))
                for n in nodes:
                    ident,tile,slot,_,px,py,z,_ = n
                    if dist((x,y),(px,py))>radius:
                        continue
                    if tile not in tiles:
                        name = f"nodes{tile}.dat"
                        sources = db.execute("SELECT path,member_index FROM asset WHERE lower(member)=?",(name,)).fetchall()
                        if len(sources)!=1:
                            raise ValueError("Ambiguous source for "+name)
                        relative,member = sources[0]
                        path = verify_source(relative)
                        with path.open("rb") as stream:
                            _,actual,offset,length = list(img_directory(stream,path.stat().st_size))[member]
                            if actual.lower()!=name:
                                raise ValueError("Unexpected navigation member")
                            stream.seek(offset)
                            raw = stream.read(length)
                        tiles[tile] = fla4(raw,tile)[0]
                    if tuple(n)!=tiles[tile][slot]:
                        raise ValueError("Installed navigation record differs from survey index")
                    levels = paired_height(px,py,spatial)
                    if not levels or levels[-1]-levels[0]>.125:
                        skipped["no_paired_pavement" if not levels else "multiple_levels"] += 1
                        continue
                    h = median(levels)
                    offsets.append(dict(node=ident,xyz=(px,py,z),surface_z=h,node_minus_surface=z-h))
                delta = sorted(n["node_minus_surface"] for n in offsets)
                center = median(delta) if delta else None
                results.append(dict(contact=contact,radius=radius,offsets=offsets,skipped=skipped,
                    stock_decode_diagnostics=survey["diagnostics"],median=center,
                    median_absolute_deviation=median(abs(d-center) for d in delta) if delta else None,
                    within_one=sum(abs(d)<=1 for d in delta),outside_one=sum(abs(d)>1 for d in delta)))
    output.mkdir(parents=True,exist_ok=True)
    write(output/"stock_navigation_controls.json",encoded(dict(manifest=package.checksum,
          index_sha256=inventory["index_sha256"],sources=source_paths,controls=results)))
    return [{k:v for k,v in r.items() if k in ("median","median_absolute_deviation","within_one","outside_one","skipped")} for r in results]


def inspect(root, parent, output, road_corridor=False):
    analysis = root/"analysis"
    target = analysis/"phase6_working_game"
    pointer = load(analysis/"active_construction_receipt.json")
    package = active_package(root,parent,pointer["manifest_sha256"])
    plan = load(parent/"plan.json")
    index = analysis/"project_eagle_world.sqlite"
    if file_hash(index)!=plan["snapshots"]["index"]:
        raise ValueError("Navigation index differs from the construction plan")
    material = next(j["material"] for j in plan["jobs"] if j["kind"]=="road")
    surfaces = installed_faces(target,package,material["texture"],include_interiors=not road_corridor)
    modes = {"vehicle":["road"],"pedestrian":["road","terrain"]}
    spatial = {mode:[Spatial([f for kind in kinds for f in surfaces[kind][layer]],lambda f:f,16)
                     for layer in ("render","collision")] for mode,kinds in modes.items()}
    x,y,u,v = extent([p for role in surfaces.values() for face in role["render"] for p in face])
    candidates,links,sources = {},set(),{}
    with closing(open_index(index)) as db:
        tiles = [r[0] for r in db.execute("SELECT DISTINCT tile FROM node WHERE x BETWEEN ? AND ? AND y BETWEEN ? AND ? ORDER BY tile",
                                           (x-1,u+1,y-1,v+1))]
        for tile in tiles:
            name = f"nodes{tile}.dat"
            rows = db.execute("SELECT path,member_index FROM asset WHERE lower(member)=?",(name,)).fetchall()
            if len(rows)!=1:
                raise ValueError("Expected one indexed path tile: "+name)
            relative,member = rows[0]
            if not relative.lower().startswith("game/"):
                raise ValueError("Unexpected navigation archive path")
            archive = target/relative[5:]
            with archive.open("rb") as stream:
                entries = list(img_directory(stream,archive.stat().st_size))
                _,actual,offset,length = entries[member]
                if actual.lower()!=name:
                    raise ValueError("Installed path archive directory changed")
                stream.seek(offset)
                raw = stream.read(length)
            nodes,directed = fla4(raw,tile)
            index_nodes = [tuple(row) for row in db.execute("SELECT * FROM node WHERE tile=? ORDER BY slot",(tile,))]
            if nodes!=index_nodes:
                raise ValueError("Installed node records differ from index for "+name)
            sources[name] = dict(archive=relative[5:],member=member,sha256=digest(raw))
            links.update(directed)
            for ident,_,_,vehicle,px,py,z,_ in nodes:
                if not x<=px<=u or not y<=py<=v:
                    continue
                mode = "vehicle" if vehicle else "pedestrian"
                levels = paired_height(px,py,spatial[mode])
                if levels:
                    candidates[ident] = dict(id=ident,tile=tile,slot=ident%65536,mode=mode,
                        xyz=(px,py,z),paired_levels=levels,min_vertical_gap=min(abs(v-z) for v in levels))
    pairs = []
    for a,b in sorted({tuple(sorted((s,t))) for s,t in links if s in candidates and t in candidates}):
        p,q = candidates[a],candidates[b]
        if p["mode"]!=q["mode"]:
            continue
        probes = stations([p["xyz"],q["xyz"]],2)
        gaps = []
        for px,py,z in probes:
            levels = paired_height(px,py,spatial[p["mode"]])
            if levels:
                gaps.append(min(abs(v-z) for v in levels))
        pairs.append(dict(nodes=[a,b],mode=p["mode"],ab=(a,b) in links,ba=(b,a) in links,
                          cross_tile=p["tile"]!=q["tile"],length_xy=dist(p["xyz"][:2],q["xyz"][:2]),
                          stations=len(probes),covered=len(gaps),max_vertical_gap=max(gaps,default=None)))
    counts = Counter(p["mode"] for p in candidates.values())
    gaps = [p["min_vertical_gap"] for p in candidates.values()]
    summary = dict(nodes_by_mode=counts,directed_links=sum(p["ab"]+p["ba"] for p in pairs),
        physical_pairs=len(pairs),cross_tile_pairs=sum(p["cross_tile"] for p in pairs),
        nodes_over_one_unit=sum(z>1 for z in gaps),max_node_gap=max(gaps,default=None))
    report = dict(manifest=package.checksum,index_sha256=plan["snapshots"]["index"],tiles=sources,
        summary=summary,nodes=list(candidates.values()),links=pairs,
        surface_scope="road decks and supporting shoulders" if road_corridor else "all generated surfaces",
        scope="Path node origins projected onto the installed generated surfaces. Heights are native FLA4 values. Lane, walkway, population and gameplay qualification pending.")
    output.mkdir(parents=True,exist_ok=True)
    write(output/"navigation_surface.json",encoded(report))
    return summary


def rehearse_heights(workspace,folder):
    report = load(folder/"navigation_surface.json")
    archives = {s["archive"] for s in report["tiles"].values()}
    if len(archives)!=1:
        raise ValueError("Expected one registered navigation archive for the surveyed route")
    relative, = archives
    installed = workspace/"analysis/phase6_working_game"/relative
    stock_digest = file_hash(workspace/"game"/relative)
    if file_hash(installed)!=stock_digest:
        raise ValueError("Navigation qualification needs the verified stock archive baseline")
    edits = defaultdict(dict)
    selected = set()
    for n in report["nodes"]:
        if n["mode"]=="vehicle" and len(n["paired_levels"])==1 and n["min_vertical_gap"]>1:
            edits[n["tile"]][n["slot"]] = (round(n["xyz"][2]*8),round(n["paired_levels"][0]*8))
            selected.add(n["id"])
    bundles,seen,external = {},set(),set()
    count = 0
    with installed.open("rb") as stream:
        for _,name,offset,size in list(img_directory(stream,installed.stat().st_size)):
            match = re.fullmatch(r"nodes(\d+)\.dat",name,re.I)
            if not match:
                continue
            tile = int(match[1])
            if tile in seen:
                raise ValueError("Duplicate stored tile")
            seen.add(tile)
            stream.seek(offset)
            raw = stream.read(size)
            nodes,links = fla4(raw,tile)
            for record in nodes:
                pos = 28+44*record[2]
                if unpack_from("<3H",raw,pos+8)!=tuple(v&65535 for v in unpack_from("<3i",raw,pos+28)):
                    raise ValueError("Compact/extended coordinate disagreement: "+name)
            count += len(nodes)
            external.update((a,b) for a,b in links if (a in selected)!=(b in selected))
            if tile not in edits:
                continue
            revised = fla4_node_heights(raw,tile,edits[tile])
            reverse = {slot:(new,old) for slot,(old,new) in edits[tile].items()}
            if fla4_node_heights(revised,tile,reverse)!=raw:
                raise ValueError("Reversing FLA4 height edits failed to restore exact tile bytes")
            bundles[name] = dict(before=digest(raw),candidate=digest(revised),offset=offset,
                                 changes_eighth_units=edits[tile])
    if seen!=set(range(4096)) or len(bundles)!=len(edits):
        raise ValueError("Navigation tile inventory does not reconcile")
    result = dict(manifest=report["manifest"],archive_sha256=stock_digest,verified_tiles=len(seen),
        verified_nodes=count,changed_nodes=len(selected),tiles=bundles,boundary_links=sorted(external),
        status="Offline reversibility qualified. Heights are deck-level calibration candidates.",
        pending=["Measure stock lane/node height offsets and lane records","Qualify boundary links and support",
                 "Verify AI spawning, directed travel and junction turns in game","Survey and construct pedestrian access separately"])
    write(folder/"navigation_height_rehearsal.json",encoded(result))
    return {k:result[k] for k in ("verified_tiles","verified_nodes","changed_nodes","status")}


def qualify_links(root,parent,folder):
    """Check every affected vehicle link against stock and installed deck faces."""
    analysis = root/"analysis"
    report = load(folder/"navigation_surface.json")
    rehearsal = load(folder/"navigation_height_rehearsal.json")
    controls = load(folder/"stock_navigation_controls.json")
    release = active_package(root,parent,report["manifest"])
    if (report.get("surface_scope")!="road decks and supporting shoulders" or
        rehearsal["manifest"]!=release.checksum or controls["manifest"]!=release.checksum):
        raise ValueError("Link qualification needs current corridor, control and rehearsal records")
    shifts = {int(name[5:-4])*65536+int(slot):(a/8,b/8)
              for name,tile in rehearsal["tiles"].items() for slot,(a,b) in tile["changes_eighth_units"].items()}
    pairs = {tuple(sorted(p)) for p in rehearsal["boundary_links"]}
    pairs.update(tuple(p["nodes"]) for p in report["links"] if shifts.keys() & set(p["nodes"]))
    nodes = {}
    index = analysis/"project_eagle_world.sqlite"
    if file_hash(index)!=report["index_sha256"]:
        raise ValueError("Installed navigation survey and index differ")
    with closing(open_index(index)) as db:
        for ident in sorted({i for p in pairs for i in p}):
            row = db.execute("SELECT x,y,z,vehicle FROM node WHERE id=?",(ident,)).fetchone()
            if row is None or not row[3] or row[2]!=shifts.get(ident,(row[2],))[0]:
                raise ValueError("Vehicle endpoint changed since height rehearsal")
            nodes[ident] = tuple(row[:3])
    x,y,u,v = extent(list(nodes.values()))
    overrides = {str(c["contact"]["placement"]):"road" for c in controls["controls"]}
    stock = extract(root,dict(polygons=[rect(x-2,y-2,u+2,v+2)],z_range=[-4096,4096],
                       surface_overrides=overrides,approval="Stock attachments and road node height rehearsal"),report["index_sha256"])
    target = analysis/"phase6_working_game"
    dependencies = {}
    for relative in sorted({dep["path"] for dep in stock["dependencies"]}):
        if not relative.startswith("game/"):
            raise ValueError("Unqualified source outside original game")
        expected = file_hash(walk_file(root,relative))
        if file_hash(walk_file(target,relative[5:]))!=expected:
            raise ValueError("Retained road geometry source differs in disposable")
        dependencies[relative] = expected
    plan = load(parent/"plan.json")
    texture = next(j["material"]["texture"] for j in plan["jobs"] if j["kind"]=="road")
    installed = installed_faces(target,release,texture,include_interiors=False)
    # Match render and collision within a provider before combining the heights.
    layers = [[Spatial(s["road"][k],lambda f:f,16) for k in ("render","collision")] for s in (stock,installed)]
    results = []
    counts = Counter()
    for a,b in sorted(pairs):
        before = [nodes[a],nodes[b]]
        after = [(*pt[:2],shifts.get(i,(pt[2],pt[2]))[1]) for i,pt in zip((a,b),before)]
        probes, bad = [], Counter()
        for px,py,z in stations(after,2):
            levels = sorted({h for indices in layers for h in paired_height(px,py,indices)})
            issue = None
            if not levels:
                issue = "no paired pavement"
            elif levels[-1]-levels[0]>.125:
                issue = "multiple pavement levels"
            elif max(abs(z-h) for h in levels)>1:
                issue = "vertical discrepancy"
            if issue:
                bad[issue]+=1
            probes.append(dict(xyz=(px,py,z),levels=levels,issue=issue))
        state = "open" if bad else "supported candidate"
        counts[state] += 1
        results.append(dict(nodes=[a,b],external=(a in shifts)!=(b in shifts),state=state,
                            before=before,after=after,issues=bad,probes=probes))
    write(folder/"navigation_link_qualification.json",encoded(dict(manifest=release.checksum,
          index_sha256=report["index_sha256"],archive_sha256=rehearsal["archive_sha256"],
          dependencies=dependencies,stock_decode_diagnostics=stock["diagnostics"],
          counts=counts,links=results,scope="Centerline surface support of candidate node heights; lane vectors and live AI pending.")))
    return counts


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--parent",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--rehearse-heights",action="store_true")
    parser.add_argument("--road-corridor",action="store_true",help="Survey the road assembly and its supporting shoulders")
    parser.add_argument("--stock-control-radius",type=float,help="Measure vehicle node heights on retained roads around each attachment")
    parser.add_argument("--qualify-links",action="store_true",help="Use current stock controls and height rehearsal to qualify affected links")
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    folder = stage_directory(workspace,args.output)
    if args.qualify_links:
        print(qualify_links(workspace,args.parent,folder))
    elif args.stock_control_radius is not None:
        if args.rehearse_heights:
            parser.error("Use the generated-surface survey for the height rehearsal")
        print(stock_controls(workspace,args.parent,folder,args.stock_control_radius))
    else:
        print(inspect(workspace,args.parent,folder,args.road_corridor))
        if args.rehearse_heights:
            print(rehearse_heights(workspace,folder))
