"""Build collision-supported dry interiors from the full geographical ledger."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from functools import lru_cache
from heapq import heapify, heappop, heappush
from math import ceil, floor, hypot, sin
from pathlib import Path
from statistics import median
from struct import unpack_from

from pe_construction_ledger import AREA, GRID, W, cell_xy, touched
from pe_landmass_atlas import inferred_water, write
from pe_prototype_formats import validate_buffers
from pe_road_approach import active_package, installed_models
from pe_world_build import WorldBuild, digest, encoded, file_hash, load, stage_directory
from pe_world_build_export import archive_batch, archive_size, instances, model_name, pack_model, stable_ids
from pe_world_build_geometry import Spatial, extent
from pe_world_index import open_index
from pe_world_radar import palette
from pe_where import game as game_folder


@lru_cache(maxsize=65536)
def wet_block(a,b,bits):
    colors = palette(a,b)
    return any(inferred_water(rgb) and any((bits>>(2*i))&3==k for i in range(16))
               for k,rgb in enumerate(colors))


def native_dry(raster,i,j):
    # 32 by 32 native pixels in each reporting cell, with image north at the top.
    bx,by = (i%8)*8,(7-j%8)*8
    return not any(wet_block(*unpack_from("<HHI",raster,8*((by+y)*64+bx+x)))
                   for y in range(8) for x in range(8))


def elevation_field(backlog,seed):
    # Each 500-unit reference square contributes one vote, independent of the
    # number of source pieces. This is a designed regional datum on empty land.
    groups = defaultdict(list)
    for cell,kind,_,z,_,_ in backlog["water_conflicts"]:
        if kind=="matched-ground-above-water":
            x,y,_,_ = GRID.cell(cell)
            groups[floor(x/500),floor(y/500)].append(z)
    refs = [(500*i+250,500*j+250,median(z)) for (i,j),z in sorted(groups.items())]
    if not refs:
        raise ValueError("No measured ground reference for the regional profile")
    fallback = median(z for _,_,z in refs)
    @lru_cache(maxsize=None)
    def height(x,y):
        weights = [(z,(1-d*d)**3) for a,b,z in refs if (d:=hypot(x-a,y-b)/2000)<1]
        z = (fallback+sum(h*w for h,w in weights))/(1+sum(w for _,w in weights))
        z += .25*sin(x/80+seed)*sin(y/80+seed)
        return round(z*4)  # quarter-units, exactly representable in DFF and COL
    return height,refs


def ledger_cells(path):
    labels,owners = {},{}
    for feature in load(path)["features"]:
        p = feature["properties"]
        if p["class"] not in ("missing","corridor","design"):
            continue
        x,y,u,v = extent(feature["geometry"]["coordinates"][0])
        i,j = cell_xy(x,y)
        if v-y!=GRID.step or abs((u-x)/GRID.step-round((u-x)/GRID.step))>1e-8:
            raise ValueError("Terrain ledger run differs from the spatial reporting grid")
        for col in range(i,i+round((u-x)/GRID.step)):
            k = j*W+col
            if k in labels:
                raise ValueError("Duplicate cell in the missing-land denominator")
            labels[k],owners[k] = p["class"],p["region"]
    return labels,owners


def grade_vertices(labels,design):
    # Every vertex in this set belongs to the screened unbuilt domain. Lower
    # excessive designed grades before tiling, including across region edges.
    levels = {}
    for k in labels:
        x,y,u,v = GRID.cell(k)
        for p in ((x,y),(u,y),(u,v),(x,v)):
            if p not in levels:
                levels[p] = design(*p)
    queue = [(z,p) for p,z in levels.items()]
    heapify(queue)
    max_step = floor(.08*GRID.step*4/2**.5)
    while queue:
        z,(x,y) = heappop(queue)
        if z!=levels[x,y]:
            continue
        for q in ((x+GRID.step,y),(x-GRID.step,y),(x,y+GRID.step),(x,y-GRID.step)):
            if q in levels and levels[q]>z+max_step:
                levels[q] = z+max_step
                heappush(queue,(levels[q],q))
    return levels


class BoundarySurvey:
    """Screen an empty edge cell and two native radar-block rings around it."""
    def __init__(self, db, graph, locks):
        self.db = db
        self.locks = locks
        self.raster = lru_cache(maxsize=32)(self.load_raster)
        # Include one-way records regardless of the order of their node IDs.
        segments = set()
        for edge in graph["edges"]:
            line = edge["centerline"]
            for a,b in zip(line,line[1:]):
                segments.add(tuple(sorted((tuple(a[:2]),tuple(b[:2])))))
        self.roads = Spatial(sorted(segments),lambda s:s,128)
        largest = db.execute("""SELECT max(max(abs(s.minx-p.x),abs(s.maxx-p.x),abs(s.miny-p.y),
                abs(s.maxy-p.y))) FROM placement p JOIN placement_spatial s USING(id)
                WHERE p.interior=0 AND p.is_lod=1""").fetchone()[0]
        radius = ceil(largest/GRID.step)*GRID.step
        self.lod = Spatial([((x-radius,y-radius),(x+radius,y+radius)) for x,y in db.execute(
            "SELECT x,y FROM placement WHERE interior=0 AND is_lod=1 AND mesh_bounds IS NULL AND col_bounds IS NULL")],lambda b:b,256)

    def load_raster(self,tile):
        return self.db.execute("SELECT payload FROM radar_tile JOIN radar_raster USING(digest) WHERE tile=?",(tile,)).fetchone()[0]

    def clear(self,k,slot=None):
        x,y,u,v = piece_bounds(k,slot)
        margin = GRID.step/4
        x,y,u,v = x-margin,y-margin,u+margin,v+margin
        box = ((x,y),(u,v))
        def touches(bounds):
            a,b,c,d = bounds
            return a<=u and b<=v and c>=x and d>=y
        if (any(touches(b) for b in self.locks) or any(touches(extent(b)) for b in self.lod.query(box))
            or any(touches(extent(s)) for s in self.roads.query(box))):
            return False
        if self.db.execute("""SELECT 1 FROM placement_spatial s JOIN placement p USING(id)
            WHERE minx<=? AND miny<=? AND maxx>=? AND maxy>=? AND p.interior=0 LIMIT 1""",(u,v,x,y)).fetchone():
            return False
        if self.db.execute("SELECT 1 FROM water WHERE minx<=? AND miny<=? AND maxx>=? AND maxy>=? LIMIT 1",(u,v,x,y)).fetchone():
            return False
        j,i = divmod(k,W)
        size = 8 if slot is None else 4
        first_x = i*8+(slot%2*4 if slot is not None else 0)
        first_y = j*8+(slot//2*4 if slot is not None else 0)
        for block_y in range(first_y-2,first_y+size+2):
            for block_x in range(first_x-2,first_x+size+2):
                if not (0<=block_x<W*8 and 0<=block_y<W*8):
                    return False
                tile = (W//8-1-block_y//64)*(W//8)+block_x//64
                offset = ((63-block_y%64)*64+block_x%64)*8
                if wet_block(*unpack_from("<HHI",self.raster(tile),offset)):
                    return False
        return True


def piece_bounds(cell,slot=None):
    x,y,u,v = GRID.cell(cell)
    if slot is None:
        return x,y,u,v
    if slot not in range(4):
        raise ValueError("Invalid terrain quarter")
    h = GRID.step/2
    x,y = x+(slot%2)*h,y+(slot//2)*h
    return x,y,x+h,y+h


def piece_key(key):
    if isinstance(key,int):
        return key,None
    cell,slot = map(int,key.split("/"))
    if slot not in range(4) or str(cell)+"/"+str(slot)!=key:
        raise ValueError("Invalid terrain piece key")
    return cell,slot


def placement_key(x,y):
    i,j = cell_xy(x,y)
    cell = j*W+i
    for slot in (None,0,1,2,3):
        a,b,c,d = piece_bounds(cell,slot)
        if ((a+c)/2,(b+d)/2)==(x,y):
            return cell if slot is None else f"{cell}/{slot}"
    raise ValueError("Terrain placement is outside its registered grid")


def quarter_heights(z,slot):
    # Evaluate the two original triangular planes. Bilinear interpolation would
    # change the interior diagonal and the slope of a retained contact.
    a,b,c,d = z
    x,y = slot%2/2,slot//2/2
    return [a+(b-a)*u+(c-b)*v if u>=v else a+(c-d)*u+(d-a)*v
            for u,v in ((x,y),(x+.5,y),(x+.5,y+.5),(x,y+.5))]


def classify_tile(tile,cells,labels,owners,occupied,raster,height,boundary=None):
    records = []
    for k in cells:
        j,i = divmod(k,W)
        heights = None
        if k in occupied:
            status = "installed footprint or attachment"
        elif labels[k]!="missing":
            status = "road and support job"
        elif not native_dry(raster,i,j):
            status = "native shoreline refinement"
        elif (not (0<i<W-1 and 0<j<W-1 and all(labels.get(k+dy*W+dx)=="missing"
                  for dx in (-1,0,1) for dy in (-1,0,1))) and not (boundary and boundary.clear(k))):
            status = "edge, route or protected transition"
        else:
            x,y,u,v = GRID.cell(k)
            heights = [height[p] for p in ((x,y),(u,y),(u,v),(x,v))]
            a,b,c,d = heights
            grade = max(hypot(b-a,c-b),hypot(c-d,d-a))/(4*GRID.step)
            status = "generated" if grade<=.08 else "grade requires local design"
            if status!="generated":
                heights = None
        records.append([k,owners[k],status,heights])
        if heights is None and boundary and labels[k] in ("missing","corridor"):
            x,y,u,v = GRID.cell(k)
            z = [height[p] for p in ((x,y),(u,y),(u,v),(x,v))]
            for slot in range(4):
                if boundary.clear(k,slot):
                    records.append([f"{k}/{slot}",owners[k],"generated",quarter_heights(z,slot)])
    return records


def cell_geometry(shape,width=GRID.step):
    h = width/2
    corners = [(x,y,z/4) for (x,y),z in zip(((-h,-h),(h,-h),(h,h),(-h,h)),shape)]
    return [(corners[0],corners[1],corners[2]),(corners[0],corners[2],corners[3])]


def export(world,folder,records,material,revision):
    # Share stock material and translated terrain shapes across distant cells.
    placements,shapes,heights = defaultdict(list),{},{}
    regions = defaultdict(Counter)
    for key,region,status,z in records:
        regions[region][status]+=1
        if z is None:
            continue
        cell,slot = piece_key(key)
        j,i = divmod(cell,W)
        x,y,u,v = piece_bounds(cell,slot)
        for vertex,value in zip(((x,y),(u,y),(u,v),(x,v)),z):
            if heights.setdefault(vertex,value)!=value:
                raise ValueError(f"Neighbor elevation mismatch at {vertex}")
        shape = tuple(h-z[0] for h in z)
        name = model_name("dry-interior-v1" if slot is None else "dry-quarter-v1",[material,shape])
        shapes[name] = shape,u-x
        # One geographical batch fits the existing 64-instance IPL budget.
        placements[region,(W//8-1-j//8)*(W//8)+i//8].append(
            dict(cell=key,name=name,position=((x+u)/2,(y+v)/2,z[0]/4),quaternion=(0,0,0,1)))
    if not shapes:
        raise ValueError("No qualified interior terrain in this revision")
    with world.db:
        world.db.execute("BEGIN IMMEDIATE")
        ids = stable_ids(world,shapes)
        world.materials(material)
        assets = []
        for name,(shape,width) in sorted(shapes.items()):
            origin = (0,0,0) if width==GRID.step else (width/2,width/2,0)
            faces = [tuple(tuple(v+d for v,d in zip(pt,origin)) for pt in face)
                     for face in cell_geometry(shape,width)]
            assets.append(pack_model(name,ids[name],origin,faces,material,uv_scale=GRID.step/6))
    prefix = "data/pew_"+revision[:12]
    files = {}
    member_groups = []
    def flush(batch):
        n = len(member_groups)
        member = f"pe{revision[:10]}{n:03}.col"
        if world._world.execute("SELECT 1 FROM asset WHERE lower(stem)=? LIMIT 1",(member[:-4],)).fetchone():
            raise ValueError("Terrain collision member conflicts with installed name")
        img = archive_batch(batch,member)
        models = [m for m,_,_ in batch]
        validate_buffers(img,models,member)
        stem = f"{prefix}/batch{n:05}"
        files[stem+".img"] = img
        files[stem+".ide"] = ("\r\n".join(["objs",*(f"{m['id']}, {m['name']}, {m['dictionary']}, {m['draw']}, 0"
                                    for m in models),"end",""])).encode("ascii")
        member_groups.append(dict(stem=stem,col=member,models=[m["name"] for m in models]))
    batch = []
    for item in assets:
        if batch and (len(batch)>=world.budget["models_per_archive"] or archive_size([*batch,item])>world.budget["archive_bytes"]):
            flush(batch)
            batch = []
        batch.append(item)
    if batch:
        flush(batch)
    batches = []
    for (region,tile),items in sorted(placements.items()):
        for start in range(0,len(items),world.budget["instances_per_ipl"]):
            group = items[start:start+world.budget["instances_per_ipl"]]
            path = f"{prefix}/place{len(batches):05}.ipl"
            files[path] = instances([dict(id=ids[item["name"]],**item) for item in group])
            batches.append(dict(region=region,tile=tile,path=path,cells=[i["cell"] for i in group],
                                models=sorted({i["name"] for i in group})))
    for name,data in files.items():
        dest = folder/"payload"/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists() or file_hash(dest)!=digest(data):
            write(dest,data)
    return dict(files={p:digest(v) for p,v in files.items()},model_ids=ids,archives=member_groups,
                batches=batches,regions=regions,unique_boundary_vertices=len(heights))


def run(root,parent,output):
    analysis = root/"analysis"
    source = analysis/"regional_terrain_ledger.geojson"
    inventory = load(analysis/"construction_inventory.json")
    backlog = load(analysis/"construction_backlog.json")
    plan = load(parent/"plan.json")
    if (file_hash(source)!=inventory["ledger_sha256"] or file_hash(analysis/"project_eagle_world.sqlite")!=inventory["index_sha256"]
        or file_hash(analysis/"construction_inventory.json")!=backlog["inventory_sha256"]):
        raise ValueError("The terrain ledger or source index changed")
    occupied = set()
    current = load(analysis/"active_construction_receipt.json")
    active = active_package(root,parent,current["manifest_sha256"])
    road = next(j for j in plan["jobs"] if j["kind"]=="road")
    target = game_folder(analysis.parent)
    locks = [tuple(load(root/"config/urban_cm03_trial.json")["halo"]), (10090,2570,10225,2650)]
    for model in installed_models(target,active,road["material"]["texture"],include_interiors=False).values():
        box = extent([p for face in model["render"] for p in face])
        locks.append(box)
        occupied.update(touched((box[0]-1,box[1]-1,box[2]+1,box[3]+1)))
    material = next(j["material"] for j in plan["jobs"] if j["kind"]=="terrain")
    labels,owners = ledger_cells(source)
    if len(labels)*AREA!=sum(r["confirmed_missing_in_index_xy"] for r in backlog["regions"]):
        raise ValueError("Missing terrain denominator differs from region totals")
    seed = load(root/"config/construction_batch.json")["design"]["seed"]
    design,refs = elevation_field(backlog,seed)
    height = grade_vertices(labels,design)
    inputs = dict(inventory=backlog["inventory_sha256"],parent=active.checksum,seed=seed,elevation_reference=refs,
                  implementation=file_hash(Path(__file__)),material=material)
    revision = digest(encoded(inputs))
    folder = output/revision
    checkpoints = folder/"checkpoints"
    checkpoints.mkdir(parents=True,exist_ok=True)
    tiles = defaultdict(list)
    for k in sorted(labels):
        j,i = divmod(k,W)
        tiles[(W//8-1-j//8)*(W//8)+i//8].append(k)
    records = []
    with closing(open_index(analysis/"project_eagle_world.sqlite")) as db:
        graph = parent/plan["graph"]["path"]
        if file_hash(graph)!=inventory["graph_sha256"]:
            raise ValueError("Road reservation graph changed")
        boundary = BoundarySurvey(db,load(graph),locks)
        for tile,cells in sorted(tiles.items()):
            path = checkpoints/f"{tile}.json"
            if path.exists():
                saved = load(path)
                rows = saved["rows"]
                if saved["digest"]!=digest(encoded([revision,tile,rows])) or [r[0] for r in rows if isinstance(r[0],int)]!=cells:
                    raise ValueError(f"Invalid terrain checkpoint {tile}")
            else:
                raster = db.execute("SELECT payload FROM radar_tile JOIN radar_raster USING(digest) WHERE tile=?",(tile,)).fetchone()[0]
                rows = classify_tile(tile,cells,labels,owners,occupied,raster,height,boundary)
                write(path,encoded(dict(rows=rows,digest=digest(encoded([revision,tile,rows])))))
            records.extend(rows)
    with ExitStack() as stack:
        world = WorldBuild(root,parent/"plan.json",parent/"state",stack)
        package = export(world,folder,records,material,revision)
    n = sum(len(b["cells"]) for b in package["batches"])
    quarters = sum(isinstance(k,str) for b in package["batches"] for k in b["cells"])
    total_area = (n-quarters+quarters/4)*AREA
    manifest = dict(revision=revision,inputs=inputs,**package,screened_cells=len(labels),generated_cells=n-quarters,
        generated_placements=n,quarter_placements=quarters,area_xy=total_area,collision_area_xy=total_area,triangles=n*2,target_complete=False,
        status="staged offline terrain resources; incremental installation pending")
    write(folder/"terrain_manifest.json",encoded(manifest))
    write(output/"latest.json",encoded(dict(revision=revision,manifest_sha256=file_hash(folder/"terrain_manifest.json"))))
    return dict(revision=revision,screened=len(labels),full_cells=n-quarters,quarters=quarters,area=total_area,models=len(package["model_ids"]),
                archives=len(package["archives"]),batches=len(package["batches"]))


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--parent",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    print(run(root,args.parent,stage_directory(root,args.output)))
