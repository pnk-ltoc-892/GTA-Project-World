"""Fit a published road approach between an installed batch and a stock pavement edge."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack, closing
import json
from math import ceil, dist, floor
from pathlib import Path
from struct import unpack_from

import pe_world_formats as fmt
from pe_asset_geometry import mesh_metadata
from pe_asset_registry import locator
from pe_landmass_atlas import inferred_water, write
from pe_prototype_formats import validate_buffers
from pe_prototype_patch import verified_package, walk_file
from pe_road_construction import RoadCollisionValidator, RoadMeshGenerator, pavement_edge
from pe_road_geometry import col_triangles, intersection, render_triangles
from pe_terrain_engine import area, cross, height_at, triangle_overlap
from pe_urban import InstalledAssets
from pe_urban_field import local_placements, survey_faces
from pe_urban_geometry import rect
from pe_world_build import WorldBuild, digest, encoded, file_hash, load, stage_directory
from pe_world_build_export import archive_batch, model_name, pack_model, stable_ids
from pe_world_build_geometry import Spatial, Survey, extent, mesh_chunks, road_rows
from pe_world_index import open_index
from pe_world_radar import RadarGrid, sample
from pe_history import need
from pe_where import game as game_folder, same_game


def installed_models(target, package, road_texture, include_interiors=True):
    """Decode the live overlay registered by this verified package, including collision."""
    placements,render,collision = {},{},{}
    roads = {j["model"] for j in package.manifest["coverage"].get("stock_junctions",{}).values()}
    interior_files = set(package.manifest["coverage"].get("interiors",{}).get("files",[]))
    region_files = set(package.manifest["coverage"].get("regions",{}).get("files",[]))
    def invalid(*reason):
        raise ValueError(str(reason))
    for f in package.manifest["files"]:
        path = walk_file(target,f["path"])
        if file_hash(path)!=f["after"]:
            raise ValueError(f"Installed batch differs at {path}")
        if f["path"] in region_files or not include_interiors and f["path"] in interior_files:
            continue
        if path.suffix==".ipl":
            for p in fmt.ipl(path.read_bytes(),invalid):
                positions = placements.setdefault(p.authored_name,[])
                if (p.rotation!=(0,0,0,1) or p.position in positions or
                    positions and f["path"] not in interior_files):
                    raise ValueError("Invalid or duplicate generated placement")
                positions.append(p.position)
        if path.suffix==".img":
            with path.open("rb") as h:
                members = list(fmt.img_directory(h,path.stat().st_size))
                for _,name,start,length in members:
                    h.seek(start)
                    raw = h.read(length)
                    if name.endswith(".dff"):
                        model = name[:-4]
                        render[model] = render_triangles(raw)
                        if road_texture in mesh_metadata(raw)["textures"]:
                            roads.add(model)
                    elif name.endswith(".col"):
                        for model,_,_,offset,_ in fmt.col(raw):
                            collision[model] = col_triangles(raw,offset,model)
    if not roads or set(placements)!=set(render) or set(placements)!=set(collision):
        raise ValueError("Incomplete installed road/terrain assembly")
    return {(n if i==0 else f"{n}@{i}"):dict(position=pos,definition=n,role="road" if n in roads else "terrain",
        **{layer:[tuple(tuple(x+y for x,y in zip(pt,pos)) for pt in face)
                  for face in source[n]] for layer,source in (("render",render),("collision",collision))})
            for n in sorted(placements) for i,pos in enumerate(placements[n])}


def installed_faces(target,package,road_texture,include_interiors=True):
    models = installed_models(target,package,road_texture,include_interiors=include_interiors)
    return {role:{layer:[f for m in models.values() if m["role"]==role for f in m[layer]]
                  for layer in ("render","collision")} for role in ("road","terrain")}


def paired_rail(surfaces, anchor, heading, radius):
    rails = [pavement_edge(surfaces[layer],anchor,heading,half_width=radius) for layer in ("render","collision")]
    if len(rails[0])!=len(rails[1]):
        raise ValueError("Road contact layers have different edge topology")
    snapped = [tuple(round(v*128)/128 for v in pt) for pt in rails[1]]
    deviation = max(dist(p,q) for rail in rails for p,q in zip(rail,snapped))
    if deviation>.015:
        raise ValueError(f"Serialized attachment misses measured boundary by {deviation}")
    return snapped,dict(render=rails[0],collision=rails[1],max_snap_distance=deviation)


def stock_attachment(surfaces, anchor, previous, width):
    """Fit the measured end rail when the final graph node lies inside stock pavement."""
    heading = tuple(b-a for a,b in zip(previous,anchor[:2]))
    length = dist(previous,anchor[:2])
    if length<=0:
        raise ValueError("Invalid final stock approach interval")
    direction = tuple(v/length for v in heading)
    edges = Counter(tuple(sorted((a,b))) for f in surfaces["collision"] for a,b in zip(f,(*f[1:],f[0])))
    cuts = {}
    for (a,b),count in edges.items():
        if count!=1:
            continue
        hit = intersection(previous,anchor[:2],a,b,inclusive=True)
        if hit is None:
            continue
        t = hit[1]
        point = tuple(u+t*(v-u) for u,v in zip(a,b))
        if dist(point[:2],anchor[:2])>width/2 or abs(point[2]-anchor[2])>.5:
            continue
        try:
            rail,evidence = paired_rail(surfaces,point,direction,width*1.25)
        except ValueError:
            continue
        cuts[tuple(rail)] = (rail,dict(evidence,graph_anchor=anchor,intersection=point))
    if len(cuts)==1:
        return next(iter(cuts.values()))
    if cuts:
        raise ValueError("Multiple transverse stock edges fit the final interval")
    return paired_rail(surfaces,anchor,direction,width*1.25)


def signed_clip(points, fn):
    """Clip 3D faces against an affine half-space, preserving vertical faces."""
    if not points:
        return []
    output = []
    a = points[-1]
    v = fn(a)
    for b in points:
        w = fn(b)
        if (v<0)!=(w<0):
            t = v/(v-w)
            output.append(tuple(x+t*(y-x) for x,y in zip(a,b)))
        if w>=0:
            output.append(b)
        a,v = b,w
    return output


def corridor_conflicts(faces,spatial):
    hits = set()
    for obstacle in faces:
        for i,deck in spatial.query(obstacle):
            if i in hits:
                continue
            poly = obstacle
            for a,b in zip(deck,(*deck[1:],deck[0])):
                poly = signed_clip(poly,lambda p:cross(a,b,p))
                if not poly:
                    break
            poly = signed_clip(poly,lambda p:p[2]-height_at(p,deck)+.15)
            poly = signed_clip(poly,lambda p:height_at(p,deck)+4.5-p[2])
            if poly:
                hits.add(i)
    return hits


def check_occupied(stock,placements,deck):
    spatial = Spatial(enumerate(deck),lambda row:row[1],size=16)
    diagnostics = []
    for row in placements:
        boxes = [json.loads(row[k]) for k in ("mesh_bounds","col_bounds") if row[k]]
        if boxes and not any(overlaps_bounds(box,spatial) for box in boxes):
            continue
        if row["issues"] or row["embedded"] or not row["dff_id"] or not row["col_asset"]:
            diagnostics.append(dict(placement=row["id"],model=row["label"],unresolved="geometry binding"))
            continue
        def payload(key):
            source = stock.rows[row[key]]
            return stock.read(locator(source,source["kind"].lstrip(".")))
        col = payload("col_asset")
        offset = row["record_offset"]
        spheres,boxes,_,lines = unpack_from("<HHHB",col,offset+72)
        if spheres or boxes or lines:
            diagnostics.append(dict(placement=row["id"],model=row["label"],unresolved="primitive collision"))
            continue
        origin = [row[k] for k in "xyz"]
        rotation = fmt.instance_rotation(tuple(row[k] for k in ("qx","qy","qz","qw")),row["flags"])
        hit = {}
        for key,faces in (("render",render_triangles(payload("dff_id"),upward_only=False)),
                          ("collision",col_triangles(col,offset,row["col_name"]))):
            world = (tuple(fmt.transform(p,origin,rotation) for p in f) for f in faces)
            hit[key] = sorted(corridor_conflicts(world,spatial))
        diagnostics.append(dict(placement=row["id"],model=row["label"],deck_face_hits=hit))
    return diagnostics


def overlaps_bounds(box,spatial):
    # Expand by a collision-grid unit to include line-like and edge contacts.
    a,b,c,d = rect(box[0]-.008,box[1]-.008,box[3]+.008,box[4]+.008)
    return any(area(triangle_overlap(t,f))>0 for _,f in spatial.query((a,b,c,d))
               for t in ((a,b,c),(a,c,d)))


def shoulders(rows,width,flat_distance,taper_start=False):
    center = len(rows[0])//2
    distance = [0.]
    for a,b in zip(rows,rows[1:]):
        distance.append(distance[-1]+dist(a[center][:2],b[center][:2]))
    bands = [[],[]]
    for row,station in zip(rows,distance):
        # Converge onto the stock socket without entering the retained field.
        pad = width*min(1,(distance[-1]-station)/12)
        if taper_start:
            pad = min(pad,width*station/12)
        for band,edge in zip(bands,(row[0],row[-1])):
            dx,dy = (edge[k]-row[center][k] for k in (0,1))
            scale = pad/dist(edge[:2],row[center][:2])
            fall = .02*min(1,max(0,(station-flat_distance)/12))
            outer = (edge[0]+scale*dx,edge[1]+scale*dy,edge[2]-fall*pad)
            band.append((edge,tuple(round(v*128)/128 for v in outer)))
    faces = []
    for band in bands:
        for (a,b),(c,d) in zip(band,band[1:]):
            for f in ((a,b,d),(a,d,c)):
                if len(set(f))==3:
                    faces.append(f if cross(*f)>0 else f[::-1])
    return faces


def radar_check(db,faces):
    # Visit native pixel centers inside the actual deck and shoulders.
    grid = RadarGrid(48000,96)
    pitch = grid.tile_size/256
    checked,wet,rasters = set(),[],{}
    for f in faces:
        x,y,u,v = extent(f)
        for i in range(ceil(x/pitch-.5),floor(u/pitch-.5)+1):
            for j in range(ceil(y/pitch-.5),floor(v/pitch-.5)+1):
                if (i,j) in checked:
                    continue
                pt = ((i+.5)*pitch,(j+.5)*pitch)
                if any(cross(a,b,pt)<-1e-8 for a,b in zip(f,(*f[1:],f[0]))):
                    continue
                tile,tx,ty = grid.world_to_tile(*pt)
                if tile not in rasters:
                    rasters[tile] = db.execute("""SELECT payload FROM radar_tile JOIN radar_raster
                        USING(digest) WHERE tile=?""",(tile,)).fetchone()[0]
                checked.add((i,j))
                if inferred_water(sample(rasters[tile],int(tx*256),int(ty*256))):
                    wet.append(pt)
    return dict(native_centers=len(checked),water_like=wet)


def stage_geometry(workspace,parent,output,chain,groups):
    """Exercise the production ID registry, writer and decoded collision checks."""
    key = digest(encoded(chain))[:15]
    member = "ap"+key+".col"
    with ExitStack() as stack:
        world = WorldBuild(workspace,parent/"plan.json",parent/"state",stack)
        models = [(model_name(key+kind,cell),origin,fs,mat) for kind,parts,mat in groups
                  for cell,origin,fs in parts]
        for _,_,material in groups:
            world.materials(material)
        if len(models)>min(world.budget[k] for k in ("generated_models","generated_instances","models_per_archive")):
            raise ValueError("Approach exceeds the measured single-archive batch budget")
        with world.db:
            world.db.execute("BEGIN IMMEDIATE")
            ids = stable_ids(world,[m[0] for m in models])
            indexed = {r[0].lower() for r in world._world.execute("SELECT DISTINCT stem FROM asset") if r[0]}
            if indexed.intersection(ids) or member[:-4] in indexed:
                raise ValueError("Approach member conflicts with installed stock")
            packed = [pack_model(n,ids[n],pos,fs,mat) for n,pos,fs,mat in models]
            archive = archive_batch(packed,member)
            if len(archive)>world.budget["archive_bytes"]:
                raise ValueError("Serialized approach exceeds the archive byte budget")
            definitions = [m for m,_,_ in packed]
            checks = validate_buffers(archive,definitions,member)
            write(output/"approach.img",archive)
    return dict(img_sha256=digest(archive),bytes=len(archive),col_member=member,models=definitions,
                max_decoded_contact_delta=max(c["max_contact_delta"] for c in checks))


def active_package(workspace,parent,checksum):
    analysis = workspace/"analysis"
    pointer = analysis/"active_construction_receipt.json"
    receipt_path = parent/"installation_receipt.json"
    if pointer.exists() and load(pointer)["action"]=="apply":
        receipt_path = analysis/load(pointer)["receipt"]
    receipt = load(receipt_path)
    if (receipt["action"]!="apply" or receipt["manifest_sha256"]!=checksum or
        not same_game(workspace,receipt["target"])):
        raise ValueError("Approach needs the exact active parent release")
    package = verified_package(receipt_path.parent/"trial_packages"/checksum)
    if package.checksum!=checksum:
        raise ValueError("Parent manifest bytes changed")
    return package


def junction_resources(package):
    hashes=[h for group in ("stock_junctions","block_ground")
            for record in package.manifest["coverage"].get(group,{}).values()
            for h in record["resource_hashes"]]
    paths={entry["path"] for entry in package.manifest["files"] if entry["after"] in hashes}
    if len(paths)!=len(hashes):
        raise ValueError("Junction resource inventory changed")
    return paths


def road_release(workspace,package):
    """Trace unchanged road resources through terrain-only installations."""
    seen = set()
    while package.manifest["coverage"]["batch"].startswith(("interiors-","materials-","junction-","blocks-","region-","water-")):
        cover = package.manifest["coverage"]
        if package.checksum in seen:
            raise ValueError("Cycle in terrain release history")
        seen.add(package.checksum)
        receipt_path = need(walk_file(workspace/"analysis",cover["parent_receipt"]))
        receipt = load(receipt_path)
        if (receipt["action"]!="apply" or receipt["manifest_sha256"]!=cover["previous"]
            or not same_game(workspace,receipt["target"])):
            raise ValueError("Incorrect parent of terrain-only installation")
        prior = verified_package(receipt_path.parent/"trial_packages"/receipt["manifest_sha256"])
        def road_files(p):
            interior = set(p.manifest["coverage"].get("interiors",{}).get("files",[]))
            interior.update(junction_resources(p))
            interior.update(p.manifest["coverage"].get("regions",{}).get("files",[]))
            return sorted((Path(f["path"]).suffix,f["after"]) for f in p.manifest["files"]
                          if f["path"] not in ("data/gta.dat","data/water.dat") and f["path"] not in interior)
        if prior.checksum!=cover["previous"] or road_files(package)!=road_files(prior):
            raise ValueError("Terrain-only release changed the inherited road package")
        package = prior
    return package


def build(workspace, parent, probe_file, output, stop_node=None, junction=None, incoming=None):
    analysis = workspace/"analysis"
    inventory = load(analysis/"construction_inventory.json")
    installed = load(parent/"installation_receipt.json")
    probe = load(probe_file)
    if (probe["graph_sha256"]!=inventory["graph_sha256"] or
        probe["index_sha256"]!=file_hash(analysis/"project_eagle_world.sqlite")):
        raise ValueError("Approach evidence is stale")
    target = game_folder(analysis.parent)
    current = load(analysis/"active_construction_receipt.json")
    if junction and incoming:
        raise ValueError("Choose one installed socket source")
    package = active_package(workspace,parent,current["manifest_sha256"] if junction or incoming else probe["parent_install"])
    plan = load(parent/"plan.json")
    road = next(j for j in plan["jobs"] if j["kind"]=="road")
    terrain = next(j for j in plan["jobs"] if j["kind"]=="terrain")
    live = installed_faces(target,package,road["material"]["texture"])
    batch = inventory["batches"][installed["batch"]]
    graph = parent/plan["graph"]["path"]
    if file_hash(graph)!=probe["graph_sha256"]:
        raise ValueError("Published graph bytes changed")
    data = load(graph)
    nodes = {n["id"]:n["xyz"][:2] for n in data["nodes"]}
    chain = probe["nodes"]
    endpoint = next(c for c in batch["physical_endpoints"] if c["node"]==chain[-1])
    socket = None
    previous_node = None
    if junction:
        jr = load(junction/"fit_report.json")
        saved = (junction/"fitted_road.json").read_bytes()
        if (digest(saved)!=jr["fitted_sha256"] or jr["index_sha256"]!=probe["index_sha256"] or
            jr["graph_sha256"]!=probe["graph_sha256"]):
            raise ValueError("Junction socket and route evidence differ")
        fitted = json.loads(saved)
        i = chain.index(fitted["center"])+1
        outgoing = chain[i]
        if [*sorted((fitted["center"],outgoing))] not in package.manifest["coverage"]["built_graph_pairs"]:
            raise ValueError("The requested junction arm is absent from the active road release")
        socket = fitted["sockets"][outgoing]
        previous_node = fitted["center"]
        chain = chain[i:]
    elif incoming:
        prior = load(incoming/"fit_report.json")
        saved = (incoming/"fitted_road.json").read_bytes()
        cover = road_release(workspace,package).manifest["coverage"]
        end = prior["end"]
        if (digest(saved)!=prior["fitted_sha256"] or prior["nodes"]!=cover["nodes"] or
            prior["parent_install"]!=cover["previous"] or prior["graph_sha256"]!=probe["graph_sha256"] or
            prior["index_sha256"]!=probe["index_sha256"] or end.get("kind")!="designed socket for adjacent construction"):
            raise ValueError("Incoming socket must match the active leg and survey")
        previous_node,tip = prior["nodes"][-2:]
        i = chain.index(tip)
        if (i==0 or chain[i-1]!=previous_node or end["node"]!=tip or
            sorted((previous_node,tip)) not in cover["built_graph_pairs"]):
            raise ValueError("Incoming leg belongs to a different published route")
        socket = json.loads(saved)["rows"][-1]
        if socket!=end["xyz"]:
            raise ValueError("Incoming mesh and socket boundaries disagree")
        chain = chain[i:]
    remaining_length = sum(dist(nodes[a],nodes[b]) for a,b in zip(chain,chain[1:]))
    if stop_node is not None:
        chain = chain[:chain.index(stop_node)+1]
        if len(chain)<2 or stop_node==endpoint["node"]:
            raise ValueError("A designed boundary must precede the stock contact")
    pairs = {tuple(sorted((e["from"],e["to"]))) for e in data["edges"]}
    if any(tuple(sorted(p)) not in pairs for p in zip(chain,chain[1:])):
        raise ValueError("Unpublished approach edge")
    xy = [nodes[n] for n in chain]
    start_anchor = (*xy[0],socket[len(socket)//2][2] if socket else road["elevation"][-1][1])
    end_anchor = (*endpoint["xy"],endpoint["collision_z"])
    heading = lambda p,q: tuple(b-a for a,b in zip(p,q))
    direction = heading(nodes[previous_node],xy[0]) if socket else heading(*xy[:2])
    start,start_evidence = paired_rail(live["road"],start_anchor,direction,road["width"]*.7)
    if socket and set(start)!=set(map(tuple,socket)):
        raise ValueError("Installed road faces differ from the published socket")
    with ExitStack() as stack:
        db = stack.enter_context(closing(open_index(analysis/"project_eagle_world.sqlite")))
        stock = InstalledAssets(workspace,db,stack)
        x0,y0,u0,v0 = extent(xy)
        halo = road["width"]*1.5
        placements = local_placements(db,(x0-halo,y0-halo,u0+halo,v0+halo))
        length = sum(dist(p,q) for p,q in zip(xy,xy[1:]))
        base_z = start[len(start)//2][2]
        if stop_node is None:
            retained = next(p for p in placements if p["id"]==endpoint["placement"])
            stock_road = dict(zip(("render","collision"),survey_faces(stock,retained)))
            end,end_evidence = stock_attachment(stock_road,end_anchor,xy[-2],road["width"])
            placements.remove(retained)
        else:
            stock_road = {"render":[],"collision":[]}
            fraction = length/(remaining_length if socket else endpoint["approach_length_xy"])
            if not 0<fraction<1:
                raise ValueError("Designed cut falls outside the measured route")
            z = round((base_z+(end_anchor[2]-base_z)*fraction)*128)/128
            end = RoadMeshGenerator().sections([(*p,z) for p in xy[-2:]],road["width"],road["width"],lanes=road["lanes"])[-1]
            end = [tuple(round(value*128)/128 for value in p) for p in end]
            end_evidence = dict(kind="designed socket for adjacent construction",node=stop_node,
                                xyz=end,source_contact=endpoint,interpolation_fraction=fraction)
        draft = dict(approval="installed socket and recorded end profile",attachment_rails={"installed":start,"end":end})
        spec = dict(width=road["width"],lanes=road["lanes"],material=road["material"],max_grade=road["max_grade"],
            centerline=[(*p,0) for p in xy],elevation=[[0,start[len(start)//2][2]],[1,end[len(end)//2][2]]],
            attachment_rails=["installed","end"],attachment_blend=min(40,length*.45))
        # Preserve the existing terrain profile through the whole seam halo.
        # This parent is a level clearing. A sloped parent needs its own profile.
        def near_approach(f):
            a,b,c,d = extent(f)
            return c>=x0-halo and a<=u0+halo and d>=y0-halo and b<=v0+halo
        if not socket and any(p[2]!=base_z for f in live["terrain"]["render"] if near_approach(f) for p in f):
            raise ValueError("This approach requires the measured parent terrain profile")
        x,y,u,v = batch["bounds"]
        offset = max(dist(start[0][:2],start[-1][:2]),dist(end[0][:2],end[-1][:2]))/2+3
        station = flat_distance = 0.
        for p,q in zip(xy,xy[1:]):
            station += dist(p,q)
            if max(p[0],q[0])>=x-offset and min(p[0],q[0])<=u+offset and max(p[1],q[1])>=y-offset and min(p[1],q[1])<=v+offset:
                flat_distance = station
        if socket:
            flat_distance = 0.
        else:
            if not 0<flat_distance<length-12:
                raise ValueError("Parent join leaves insufficient distance for the approach profile")
            spec["elevation"].insert(1,[flat_distance/length,base_z])
        rows = road_rows(spec,Survey(draft))
        rows = [tuple(tuple(round(x*128)/128 for x in p) for p in row) for row in rows]
        profile = RoadCollisionValidator().profile(rows,max_grade=spec["max_grade"],max_turn=30)
        deck = RoadMeshGenerator().build(rows).triangles()
        if any(cross(*f)<=0 for f in deck):
            raise ValueError("Approach contains a degenerate or inverted triangle")
        banks = shoulders(rows,2.5,flat_distance,taper_start=bool(socket))
        surfaces = deck+banks
        occupied = check_occupied(stock,placements,surfaces)
        radar = radar_check(db,surfaces)
        limits = extent([p for f in surfaces for p in f])
        water = list(db.execute("SELECT id FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=?",
                                 (limits[0],limits[2],limits[1],limits[3])))
        stock.source.verify()
        dependencies = list(stock.dependencies.values())
    # Project the serialized deck against both the installed terrain and the
    # retained pavement. These overlaps need explicit ownership for promotion.
    def projected(source,other):
        index = Spatial(other,lambda f:f,size=16)
        return sum(area(triangle_overlap(f,q)) for f in source for q in index.query(f))
    tile = plan["budget"]["tile"]
    maximum = plan["budget"]["faces_per_model"]
    offset = (0,0)
    if stop_node is not None:
        # Moving the chunk grid leaves all world vertices fixed. Minimize split
        # models at a grid boundary without expanding a model's streaming tile.
        centers = [(role,*(sum(p[k] for p in f)/3 for k in range(3)))
                   for role,faces in enumerate((deck,banks)) for f in faces]
        def chunk_count(shift):
            bins = Counter((role,floor((x+shift[0])/tile),floor((y+shift[1])/tile),floor(z/tile))
                           for role,x,y,z in centers)
            return sum(ceil(n/maximum) for n in bins.values())
        offset = min(((i*tile/4,j*tile/4) for i in range(4) for j in range(4)),key=chunk_count)
    meshes = list(mesh_chunks(deck,tile,maximum,offset))
    land_meshes = list(mesh_chunks(banks,tile,maximum,offset))
    output.mkdir(parents=True,exist_ok=True)
    payload = stage_geometry(workspace,parent,output,chain,[("road",meshes,road["material"]),
                            ("shoulder",land_meshes,terrain["material"])])
    report = dict(status="component archive staged; pending cumulative terrain integration",parent_install=package.checksum,
        index_sha256=probe["index_sha256"],graph_sha256=probe["graph_sha256"],nodes=chain,
        profile=profile,chunk_grid_offset=offset,flat_parent_transition_xy=flat_distance,stations=len(rows),road_faces=len(deck),road_chunks=len(meshes),
        serialized_deck_xy=sum(area(f) for f in deck),start=start_evidence,end=end_evidence,
        shoulder_faces=len(banks),shoulder_xy=sum(area(f) for f in banks),shoulder_chunks=len(land_meshes),
        existing_overlap_xy={kind:projected(deck,source["render"]) for kind,source in
            (("parent_terrain",live["terrain"]),("parent_road",live["road"]),("stock_road",stock_road))},
        shoulder_overlap_xy={kind:projected(banks,source["render"]) for kind,source in
            (("parent_terrain",live["terrain"]),("parent_road",live["road"]),("stock_road",stock_road))},
        radar=radar,indexed_water_candidates=[r[0] for r in water],archive=payload,
        protected_placements=occupied,dependencies=dependencies)
    fitted = encoded(dict(spec=spec,survey=draft,rows=rows,meshes=meshes,shoulders=land_meshes))
    report["fitted_sha256"] = digest(fitted)
    write(output/"fitted_road.json",fitted)
    write(output/"fit_report.json",encoded(report))
    return report


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--parent",type=Path,required=True)
    parser.add_argument("--probe",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--stop-node",help="Freeze a designed socket before a junction or crossing")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--junction",type=Path,help="Continue from the surveyed outgoing arm of an installed junction")
    source.add_argument("--incoming",type=Path,help="Continue from the measured end rail of the installed approach")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    report = build(root,args.parent,args.probe,stage_directory(root,args.output),args.stop_node,args.junction,args.incoming)
    print({k:report[k] for k in ("status","stations","road_faces","road_chunks","existing_overlap_xy")})
