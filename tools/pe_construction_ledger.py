"""Reconcile the installed map and published target into local construction ledgers."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from heapq import heappop, heappush
from math import ceil, dist, floor
from pathlib import Path
import json
import struct

from pe_landmass_atlas import SurveyGrid, bounds, inferred_water, write
from pe_road_geometry import inside, point_heights
from pe_urban import InstalledAssets
from pe_urban_field import local_placements, survey_faces, face_interval
from pe_urban_geometry import rect
from pe_world_build import digest, encoded, file_hash, graph_pair, load
from pe_world_index import open_index
from pe_world_radar import sample


GRID = SurveyGrid(8)
W = GRID.width
AREA = GRID.step**2
FRAME = 24000
CLASSES = {
    "ground": ("confirmed existing valid ground", "paired faces cover the square", "high"),
    "repair": ("existing terrain requiring collision repair", "requires a confirmed repair polygon", "high"),
    "missing": ("high-confidence missing terrain", "dry radar interior and empty exterior index envelope", "high"),
    "corridor": ("missing road-corridor terrain", "empty dry cell crossed by a target alignment", "high for absence, inferred alignment"),
    "design": ("procedurally constructible land", "qualified missing scope selected for profile design", "design"),
    "water": ("confirmed water exclusions", "consistent radar samples and full indexed water polygon coverage", "high"),
    "protected": ("protected regions", "stock placement bounds or installed pilot envelope", "conservative"),
    "conflict": ("unresolved water or geometry conflicts", "retain until local level or boundary is resolved", "unresolved"),
    "other": ("other explicit exclusions", "water-like radar beyond the current construction target", "map inference"),
}


def cell_xy(x, y):
    return floor((x + FRAME) / GRID.step), floor((y + FRAME) / GRID.step)


def touched(box):
    a,b = cell_xy(*box[:2])
    c,d = cell_xy(*box[2:])
    for j in range(max(b,0), min(d,W-1)+1):
        for i in range(max(a,0), min(c,W-1)+1):
            yield j*W+i


def radar(db):
    land, mixed = bytearray(W*W), bytearray(W*W)
    seen = 0
    for tile, payload in db.execute("SELECT tile,payload FROM radar_tile JOIN radar_raster USING(digest) ORDER BY tile"):
        if tile != seen:
            raise ValueError("Radar tile sequence is incomplete")
        seen += 1
        row,col = divmod(tile,96)
        for v in range(8):
            for u in range(8):
                k = (W-1-row*8-v)*W + col*8+u
                x,y = u*32,v*32
                center = not inferred_water(sample(payload,x+16,y+16))
                land[k] = center
                mixed[k] = any((not inferred_water(sample(payload,x+du,y+dv))) != center
                               for dv in (1,9,23,30) for du in (1,9,23,30))
    if seen != 9216:
        raise ValueError("Incomplete radar frame")
    return land,mixed


def water_layers(db):
    full,touch = bytearray(W*W),bytearray(W*W)
    center = {}
    sizes = {}
    for wid,raw,x,y,u,v in db.execute("SELECT id,polygon,minx,miny,maxx,maxy FROM water ORDER BY id"):
        poly = json.loads(raw)
        sizes[wid] = (u-x)*(v-y)
        # Actual rectangular water faces can use interval containment. Other faces
        # retain their polygon test. Bounding-box touches only defer edge cells.
        rectangular = len(poly)==4 and {tuple(p[:2]) for p in poly}==set(rect(x,y,u,v))
        for k in touched((x,y,u,v)):
            a,b,c,d = GRID.cell(k)
            px,py = (a+c)/2,(b+d)/2
            touch[k] = 1
            centered = x<=px<u and y<=py<v if rectangular else inside(px,py,poly)
            if centered:
                center.setdefault(k,[]).append((wid,min(p[2] for p in poly),max(p[2] for p in poly)))
            if rectangular and x<=a and y<=b and c<=u and d<=v:
                full[k] = 1
            elif not rectangular and all(inside(*p,poly) for p in rect(a,b,c,d)):
                # Water source faces are triangles/quads. Do not extrapolate a concave quad.
                from pe_terrain_engine import cross
                turns = [cross(poly[i-1],p,poly[(i+1)%len(poly)]) for i,p in enumerate(poly)]
                if min(turns)>=0 or max(turns)<=0:
                    full[k] = 1
    return full,touch,center,sizes


def face_hits(faces, land):
    hits,covered = defaultdict(list),defaultdict(list)
    for triangle in faces:
        for k,x,y in GRID.points(bounds(triangle)):
            if not land[k]:
                continue
            z = next(point_heights(x,y,(triangle,)),None)
            if z is None:
                continue
            hits[k].append(z)
            corners = [next(point_heights(*p,(triangle,)),None) for p in rect(*GRID.cell(k))]
            if None not in corners:
                covered[k].append(corners)
    return hits,covered


def physical(db, workspace, stack, land):
    occupied,paired = bytearray(W*W),bytearray(W*W)
    contacts,errors = {},[]
    unknown = db.execute("""SELECT count(*) FROM placement WHERE interior=0 AND is_lod=0 AND mesh_bounds IS NULL
                            AND col_bounds IS NULL""").fetchone()[0]
    if unknown:
        raise ValueError(f"{unknown} exterior placements lack both bounds; resolve their influence first")
    for a,b,c,d,kind in db.execute("""SELECT minx,miny,maxx,maxy,category FROM placement_spatial
            JOIN placement USING(id) WHERE interior=0"""):
        for k in touched((a,b,c,d)):
            occupied[k] |= 1 if kind=="terrain" else 2
    # Preserve the linked main objects above and reserve a local LOD halo
    # rounded up from the largest measured exterior LOD offset.
    offset = db.execute("""SELECT max(max(abs(s.minx-p.x),abs(s.maxx-p.x),abs(s.miny-p.y),
        abs(s.maxy-p.y))) FROM placement p JOIN placement_spatial s USING(id)
        WHERE p.interior=0 AND p.is_lod=1""").fetchone()[0]
    halo = ceil(offset/GRID.step)*GRID.step
    for x,y in db.execute("""SELECT x,y FROM placement WHERE interior=0 AND is_lod=1
                            AND mesh_bounds IS NULL AND col_bounds IS NULL"""):
        for k in touched((x-halo,y-halo,x+halo,y+halo)):
            occupied[k] |= 2
    stock = InstalledAssets(workspace,db,stack)
    for row in local_placements(db,(-FRAME,-FRAME,FRAME,FRAME)):
        if row["category"]!="terrain":
            continue
        try:
            render,collision = survey_faces(stock,row)
        except (ValueError,KeyError,TypeError,OSError,struct.error) as exc:
            errors.append([row["id"],str(exc)])
            continue
        r,rc = face_hits(render,land)
        c,cc = face_hits(collision,land)
        for k in r.keys() & c.keys():
            levels = [z for z in r[k] if any(abs(z-h)<=.15 for h in c[k])]
            if levels:
                contacts[k] = max(contacts.get(k,float("-inf")),max(levels))
        for k in rc.keys() & cc.keys():
            if any(max(abs(a-b) for a,b in zip(v,w))<=.15 for v in rc[k] for w in cc[k]):
                paired[k] = 1
    stock.source.verify()
    return occupied,paired,contacts,errors


def group_owner(zones):
    owner = bytearray(W*W)
    # Overlapping zone envelopes are administrative labels. Smallest wins,
    # with the authored ID as tie-break; all 72 original boxes stay in backlog.
    for z in sorted(zones,key=lambda z: ((z["bounds"][2]-z["bounds"][0])*
                    (z["bounds"][3]-z["bounds"][1]),z["zone_id"]),reverse=True):
        for k,_,_ in GRID.points(z["bounds"]):
            owner[k] = z["region"]
    return owner


def road_network(graph,owner):
    edges,adj = {},defaultdict(list)
    region = graph["validation"]["region_connectivity"]
    paths = {}
    for e in graph["edges"]:
        a,b = pair = graph_pair(e["from"],e["to"])
        if pair in edges:
            continue
        line = [p[:2] for p in e["centerline"]]
        if a != e["from"]:
            line.reverse()
        length = sum(dist(x,y) for x,y in zip(line,line[1:]))
        edges[pair] = (line,length)
        adj[a].append((b,length))
        adj[b].append((a,length))
    root = region["1"]["anchor_key"]
    cost = {root:0}
    prev,queue = {},[(0,root)]
    while queue:
        d,a = heappop(queue)
        if d!=cost[a]:
            continue
        for b,length in adj[a]:
            if d+length < cost.get(b,float("inf")):
                cost[b],prev[b] = d+length,a
                heappush(queue,(d+length,b))
    primary = defaultdict(list)
    for rid,r in sorted(region.items()):
        n = r["anchor_key"]
        if rid=="14" or n not in cost:
            continue
        path = [n]
        while n!=root:
            a = prev[n]
            primary[graph_pair(n,a)].append(rid)
            n = a
            path.append(n)
        paths[rid] = path[::-1]
    road,spine = bytearray(W*W),bytearray(W*W)
    regional_length = Counter()
    inventory = []
    for (a,b),(line,length) in sorted(edges.items()):
        cells = set()
        for p,q in zip(line,line[1:]):
            # Split at grid-line crossings to retain every positive-length cell.
            cuts = {0.,1.}
            for x,y in zip(p,q):
                lo,hi = sorted((x,y))
                for i in range(floor((lo+FRAME)/GRID.step)+1,ceil((hi+FRAME)/GRID.step)):
                    cuts.add((i*GRID.step-FRAME-x)/(y-x))
            splits = sorted(cuts)
            for t,u in zip(splits,splits[1:]):
                i,j = cell_xy(*(x+(y-x)*(t+u)/2 for x,y in zip(p,q)))
                if 0<=i<W and 0<=j<W:
                    cells.add(j*W+i)
                    regional_length[owner[j*W+i]] += (u-t)*dist(p,q)
        targets = primary.get((a,b),[])
        for k in cells:
            road[k] = 1
            if targets:
                spine[k] = 1
        inventory.append([a,b,round(length,6),sorted({owner[k] for k in cells}),targets])
    return road,spine,inventory,paths,regional_length


def components(states,owner):
    visited = bytearray(W*W)
    features = []
    area_by_region = defaultdict(Counter)
    for seed,kind in enumerate(states):
        if visited[seed]:
            continue
        rid = owner[seed]
        queue = [seed]
        visited[seed] = 1
        rows = defaultdict(list)
        while queue:
            k = queue.pop()
            j,i = divmod(k,W)
            rows[j].append(i)
            neighbors = []
            if i: neighbors.append(k-1)
            if i+1<W: neighbors.append(k+1)
            if j: neighbors.append(k-W)
            if j+1<W: neighbors.append(k+W)
            for n in neighbors:
                if not visited[n] and states[n]==kind and owner[n]==rid:
                    queue.append(n)
                    visited[n] = 1
        confidence = CLASSES[kind][2]
        # Each feature is a valid simple polygon. Adjacent runs share a
        # component ID; representing touching runs as a MultiPolygon is invalid.
        for j,row in sorted(rows.items()):
            row.sort()
            start = last = row[0]
            for i in [*row[1:], W+1]:
                if i!=last+1:
                    x,y,_,v = GRID.cell(j*W+start)
                    u = GRID.cell(j*W+last)[2]
                    shape = rect(x,y,u,v)
                    area = (last-start+1)*AREA
                    area_by_region[rid][kind] += area
                    features.append({"type":"Feature","properties":{"region":rid,"component":seed,
                        "class":kind,"confidence":confidence,"area_xy":area,
                        "status":("proposed" if kind=="design" else "queued" if kind in ("missing","corridor")
                                  else "resolve locally" if kind=="conflict" else "preserve")},
                        "geometry":{"type":"Polygon","coordinates":[[*shape,shape[0]]]}})
                    start = i
                last = i
    return features,area_by_region


def run(workspace):
    a = workspace/"analysis"
    survey = a/"phase9c_landmass"
    audit = load(a/"world_generation_backlog.json")
    zones = load(survey/"coverage.json")["zones"]
    index = a/"project_eagle_world.sqlite"
    target = a/f"road_target_{audit['publication']}.json"
    if file_hash(index)!=audit["snapshot"] or file_hash(target)!=audit["publication_file_sha256"]:
        raise ValueError("Rebuild the survey for the current source snapshot")
    owner = group_owner(zones)
    graph = load(target)
    road,spine,inventory,paths,lengths = road_network(graph,owner)
    with ExitStack() as stack:
        db = stack.enter_context(closing(open_index(index)))
        land,mixed = radar(db)
        water,touch,wet,sizes = water_layers(db)
        occupied,paired,contacts,errors = physical(db,workspace,stack,land)
        # Preserve both installed pilot sites across the complete terrain ledger.
        for box in ((10090,2570,10225,2650),load(workspace/"config/urban_cm03_trial.json")["halo"]):
            for k in touched(box):
                occupied[k] |= 4
    states,conflicts = [],[]
    for k,dry in enumerate(land):
        if dry and k in wet:
            records = wet[k]
            surface = contacts.get(k)
            high = max(h for _,_,h in records)
            low = min(z for _,z,_ in records)
            cause = ("matched-ground-above-water" if surface is not None and surface>high+.15 else
                     "matched-ground-at-or-below-water" if surface is not None and surface<=low+.15 else
                     "mixed-radar-shore" if mixed[k] else "broad-water-under-radar-land"
                     if max(sizes[i] for i,_,_ in records)>=500**2 else "local-water-disagreement")
            conflicts.append([k,cause,[i for i,_,_ in records],surface,low,high])
        if occupied[k]&4:
            state = "protected"
        elif not dry and not mixed[k]:
            state = "water" if water[k] else "other"
        elif mixed[k] or touch[k]:
            state = "conflict"
        elif paired[k]:
            state = "ground"
        elif occupied[k]&2:
            state = "protected"
        elif occupied[k]:
            state = "conflict"
        else:
            state = "corridor" if road[k] else "missing"
        states.append(state)
    expected = load(survey/"atlas_report.json")["class_samples"]["water-conflict"]
    if len(conflicts)!=expected:
        raise ValueError(f"Water center census differs: {len(conflicts)} vs {expected}")
    with ExitStack() as stack:
        db = stack.enter_context(closing(open_index(index)))
        stock = InstalledAssets(workspace,db,stack)
        contact = road_contacts(db,stock)
        batch = select_batch(states,owner,spine,graph,paths,contact)
        proposals = []
        isolated = [z["bounds"] for z in zones if z["region"]==14]
        for p in load(a/"road_gap_report.json")["proposals"]:
            line = p["points"]
            x,y,u,v = bounds(line)
            exempt = any(x<=c and a0<=u and y<=d and b0<=v for a0,b0,c,d in isolated)
            endpoints = [contact(n,point[:2]) for n,point in zip(p["nodes"],(line[0],line[-1]))]
            proposals.append(dict(id=p["id"],physical_endpoints=endpoints,water_ids=p["water_polygons"],
                priority=3 if all(endpoints) else 5,isolated=exempt,published=False,
                task="isolation-exempt" if exempt else "separate crossing review" if p["water_polygons"] else
                "qualify interval, width, contacts and intent",length_xy=sum(dist(s[:2],t[:2]) for s,t in zip(line,line[1:]))))
        stock.source.verify()
    for k in batch["cells"]:
        states[k] = "design"
    features,areas = components(states,owner)
    geo = a/"regional_terrain_ledger.geojson"
    write(geo,encoded(dict(type="FeatureCollection",coordinate_frame="Project Eagle local XY",
          classes=CLASSES,features=features)))
    regions = []
    for r in [{"id":0,"name":"Unzoned frame"},*audit["regional_groups"]]:
        rid = r["id"]
        counts = {c:areas[rid][c] for c in CLASSES}
        new_scope = sum(counts[k] for k in ("missing","corridor","design"))
        regions.append(dict(region=rid,name=r["name"],scope_xy=sum(counts.values()),class_xy=counts,
            confirmed_missing_in_index_xy=new_scope,ambiguous_xy=counts["conflict"],
            retained_or_protected_xy=counts["protected"]+counts["ground"],
            proposed_construction_xy=counts["design"],approved_for_installation_xy=0,
            road_target_xy=lengths[rid],planned_batch_cells=len(batch["cells"]) if rid==batch["region"] else 0,
            generated_assets=0,validated_assets=0,exported_assets=0,installed_assets=0,runtime_tested_assets=0,
            remaining_missing_xy=new_scope,deferred_classes=["protected","conflict"],
            failed_jobs=[],zones=[z for z in zones if z["region"]==rid]))
    authority = dict(schema=1,index_sha256=audit["snapshot"],graph_sha256=audit["publication_file_sha256"],
        ledger_sha256=file_hash(geo),road_pairs=len(inventory),region_owners=len(regions),
        batches={batch["id"]:batch},world_release="pending full reconciliation")
    write(a/"construction_inventory.json",encoded(authority))
    output = dict(schema=1,index_sha256=audit["snapshot"],graph_sha256=audit["publication_file_sha256"],
        inventory_sha256=digest(encoded(authority)),
        ledger_sha256=file_hash(geo),class_definitions=CLASSES,regions=regions,
        phase="architecture and construction inventory; generation counters start at zero",
        outside_frame=load(survey/"atlas_report.json")["terrain_source_audit"]["outside_frame_exterior_placements"],
        terrain_decode_diagnostics=errors,water_conflict_fields=["cell","reason","water_ids","ground_z","water_z_min","water_z_max"],
        water_conflicts=conflicts,water_conflict_totals=dict(Counter(c[1] for c in conflicts)),
        road_fields=["from","to","xy_length","touched_regions","interregional_routes"],
        road_edges=inventory,primary_routes=paths,ranked_corridors=rank_corridors(inventory,paths),
        unpublished_proposals=audit["proposed_corridors"],
        ranked_proposal_surveys=sorted(proposals,key=lambda p:(p["isolated"],p["priority"],p["id"])),
        priority_2_published_highways=sum(e["road_class"] in ("intercity_highway","secondary_highway")
                                           for e in graph["edges"]),
        deferred_region_components=sorted({(f["properties"]["region"],f["properties"]["component"])
            for f in features if f["properties"]["class"]=="conflict"}),first_batch=batch)
    from pe_construction_batch import merge_receipt
    merge_receipt(a,output)
    write(a/"construction_backlog.json",encoded(output))
    return batch


def road_contacts(db,stock):
    cache,contacts = {},{}
    def contact(n,xy):
        key = tuple(xy)
        if key not in contacts:
            x,y = xy
            result = None
            for row in local_placements(db,(x,y,x,y)):
                if row["category"] not in ("road","bridge"):
                    continue
                if row["id"] not in cache:
                    try:
                        cache[row["id"]] = survey_faces(stock,row)
                    except (ValueError,KeyError,TypeError,struct.error):
                        cache[row["id"]] = ([],[])
                render,col = [list(point_heights(x,y,f)) for f in cache[row["id"]]]
                pair = min(((abs(z-h),z,h) for z in render for h in col),default=None)
                if pair and pair[0]<=.15:
                    result = dict(xy=[x,y],render_z=pair[1],collision_z=pair[2],
                                  placement=row["id"],model=row["label"])
                    break
            contacts[key] = result
        return dict(node=n,**contacts[key]) if contacts[key] else None
    return contact


def select_batch(states,owner,spine,graph,paths,contact):
    from pe_road_topology import BoundsGrid
    points = {n["id"]:n["xyz"][:2] for n in graph["nodes"]}
    segments = BoundsGrid(125)
    seen = set()
    degree = Counter()
    for e in graph["edges"]:
        pair = graph_pair(e["from"],e["to"])
        if pair in seen: continue
        seen.add(pair)
        segments.add(bounds(e["centerline"]),pair)
        degree.update(pair)
    routes = {r:{n:i for i,n in enumerate(path)} for r,path in paths.items()}
    candidates = []
    best = None
    for k,s in enumerate(states):
        if s not in ("missing","corridor") or owner[k]==14:
            continue
        j,i = divmod(k,W)
        for w,h in ((4,2),(2,4)):
            if i+w>W or j+h>W:
                continue
            cells = [k+dj*W+di for dj in range(h) for di in range(w)]
            if any(states[c] not in ("missing","corridor") or owner[c]!=owner[k] for c in cells):
                continue
            x,y,_,_ = GRID.cell(k)
            _,_,u,v = GRID.cell(cells[-1])
            if not any(spine[c] for c in cells): continue
            box = (x,y,u,v)
            footprint = rect(*box)
            pairs = [pair for pair in segments.query(box)
                     if any(face_interval(points[pair[0]],points[pair[1]],tri)
                            for tri in (footprint[:3],(footprint[0],*footprint[2:])))]
            nodes = {n for p in pairs for n in p}
            if not nodes or any(degree[n]!=2 for n in nodes): continue
            for rid,order in routes.items():
                if not nodes.issubset(order): continue
                chain = sorted(nodes,key=order.get)
                if len(pairs)!=len(chain)-1: continue
                # Leave room for road width and serialized terrain at both ends.
                interior = [n for n in chain if x+6<=points[n][0]<=u-6 and y+6<=points[n][1]<=v-6]
                if len(interior)<2 or interior!=paths[rid][order[interior[0]]:order[interior[-1]]+1]: continue
                length = sum(dist(points[a],points[b]) for a,b in zip(interior,interior[1:]))
                if length<140: continue
                candidates.append((rid,interior,dict(id="land-"+str(k),region=owner[k],cells=cells,
                    bounds=box,area_xy=len(cells)*AREA,road_length_xy=length,route_nodes=interior,
                    road_xy=[points[n] for n in interior],status="proposed first construction batch")))
                break
    for rid,interior,batch in candidates:
        path = paths[rid]
        ends = []
        for n,step in ((interior[0],-1),(interior[-1],1)):
            i = routes[rid][n]
            length = 0.
            while 0<=i+step<len(path) and length<5000:
                length += dist(points[path[i]],points[path[i+step]])
                i += step
                found = contact(path[i],points[path[i]])
                if found:
                    ends.append(dict(**found,approach_length_xy=length))
                    break
        if len(ends)!=2: continue
        score = (min(e["approach_length_xy"] for e in ends),-batch["road_length_xy"],batch["id"])
        if best is None or score<best[0]:
            chain = path[routes[rid][ends[0]["node"]]:routes[rid][ends[1]["node"]]+1]
            best = score,dict(**batch,route_region=int(rid),physical_endpoints=ends,parent_nodes=chain,
                              parent_length_xy=sum(dist(points[a],points[b]) for a,b in zip(chain,chain[1:])))
    if best is None:
        raise ValueError("No clear multi-chunk construction rectangle")
    return best[1]


def rank_corridors(inventory,paths):
    lengths = {(a,b):length for a,b,length,_,_ in inventory}
    routes = []
    for region,path in paths.items():
        if len(path)<2:
            continue
        length = sum(lengths[graph_pair(a,b)] for a,b in zip(path,path[1:]))
        routes.append(dict(target_region=int(region),from_anchor=path[0],to_anchor=path[-1],
                           length_xy=round(length,4),pair_count=len(path)-1,
                           priority=1 if int(region) in (2,3,5,6,7,8,10,11,12,13) else 4,
                           status="published alignment; qualify missing physical sections"))
    return sorted(routes,key=lambda r:(r["priority"],r["length_xy"],r["target_region"]))


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(run(Path(__file__).resolve().parents[1]),indent=2))
