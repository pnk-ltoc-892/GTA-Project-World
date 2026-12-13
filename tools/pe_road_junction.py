"""Build the next published at-grade junction from an installed approach socket."""
from argparse import ArgumentParser
from contextlib import ExitStack, closing
from math import atan2, dist, floor, hypot
from pathlib import Path

from pe_landmass_atlas import write
from pe_road_approach import active_package, check_occupied, installed_faces, paired_rail, radar_check, road_release, stage_geometry
from pe_road_construction import JunctionGenerator, RoadCollisionValidator
from pe_terrain_engine import area, cross, triangle_overlap
from pe_urban import InstalledAssets
from pe_urban_field import local_placements
from pe_world_build import digest, encoded, file_hash, load, stage_directory
from pe_world_build_geometry import Spatial, extent
from pe_world_index import open_index


def build(root,parent,incoming,node,output):
    analysis = root/"analysis"
    current = load(analysis/"active_construction_receipt.json")
    release = active_package(root,parent,current["manifest_sha256"])
    road_coverage = road_release(root,release).manifest["coverage"]
    prior_fit = load(incoming/"fit_report.json")
    previous = prior_fit["end"]
    if (prior_fit["parent_install"]!=road_coverage["previous"] or
        prior_fit["nodes"]!=road_coverage["nodes"] or previous.get("kind")!="designed socket for adjacent construction"):
        raise ValueError("Junction needs the frozen socket of the installed approach")
    plan = load(parent/"plan.json")
    road = next(j for j in plan["jobs"] if j["kind"]=="road")
    terrain = next(j for j in plan["jobs"] if j["kind"]=="terrain")
    graph = parent/plan["graph"]["path"]
    index = analysis/"project_eagle_world.sqlite"
    if file_hash(graph)!=prior_fit["graph_sha256"] or file_hash(index)!=prior_fit["index_sha256"]:
        raise ValueError("Junction input snapshot changed")
    data = load(graph)
    points = {n["id"]:n["xyz"] for n in data["nodes"]}
    neighbors = {e["to"] for e in data["edges"] if e["from"]==node} | {e["from"] for e in data["edges"] if e["to"]==node}
    if len(neighbors)<3 or previous["node"] not in neighbors:
        raise ValueError("Incoming socket must connect to a published junction")
    center = points[node]
    z = previous["xyz"][len(previous["xyz"])//2][2]
    live = installed_faces(analysis/"phase6_working_game",release,road["material"]["texture"])
    rails = {}
    lengths = {}
    for branch in sorted(neighbors,key=lambda n:atan2(points[n][1]-center[1],points[n][0]-center[0])):
        x,y,nav_z = points[branch]
        dx,dy = x-center[0],y-center[1]
        length = lengths[branch] = hypot(dx,dy)
        if not road["width"]*.75<=length<=road["width"]*2 or abs(nav_z-center[2])>.5:
            raise ValueError("Junction arm needs independent level or cut-distance design")
        if branch==previous["node"]:
            rail,_ = paired_rail(live["road"],(x,y,z),(dx,dy),road["width"]*.75)
            if set(rail)!=set(map(tuple,previous["xyz"])):
                raise ValueError("Installed junction attachment differs from the frozen socket")
        else:
            offsets = [road["width"]*(i/(2*road["lanes"])-.5) for i in range(2*road["lanes"]+1)]
            rail = [(round((x-dy*t/length)*128)/128,round((y+dx*t/length)*128)/128,z) for t in offsets]
        rails[branch] = rail
    boundary = [v for rail in rails.values() for v in rail]
    deck = JunctionGenerator().build(boundary,max_grade=road["max_grade"]).triangles()
    # Each connector between adjacent sockets gets an exterior shoulder.
    # Keeping socket vertices fixed reserves all arms for adjacent road jobs.
    sections = list(rails.values())
    banks = []
    for a,b in zip(sections,sections[1:]+sections[:1]):
        p,q = a[-1],b[0]
        dx,dy = q[0]-p[0],q[1]-p[1]
        length = hypot(dx,dy)
        outer = (round(((p[0]+q[0])/2+2*dy/length)*128)/128,round(((p[1]+q[1])/2-2*dx/length)*128)/128,z)
        face = (q,p,outer)
        if cross(*face)<=0:
            raise ValueError("Inverted junction shoulder")
        banks.append(face)
    surfaces = deck+banks
    RoadCollisionValidator().no_overlaps(surfaces)
    bounds = extent(boundary+[p for f in banks for p in f])
    with ExitStack() as stack:
        db = stack.enter_context(closing(open_index(index)))
        stock = InstalledAssets(root,db,stack)
        occupied = check_occupied(stock,local_placements(db,bounds),surfaces)
        radar = radar_check(db,surfaces)
        x,y,u,v = bounds
        water = [r[0] for r in db.execute("SELECT id FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=?",(x,u,y,v))]
        stock.source.verify()
        dependencies = list(stock.dependencies.values())
    origin = tuple(map(floor,(*center[:2],z)))
    if max(u-x,v-y)>plan["budget"]["tile"]:
        raise ValueError("Junction exceeds one measured streaming tile")
    meshes,shoulders = [("junction",origin,deck)],[("junction",origin,banks)]
    nodes = [node,*sorted(neighbors)]
    output.mkdir(parents=True,exist_ok=True)
    archive = stage_geometry(root,parent,output,nodes,[("road",meshes,road["material"]),("shoulder",shoulders,terrain["material"])])
    def overlaps(faces):
        result = {"stock_road":0.}
        for role in ("road","terrain"):
            source = Spatial(live[role]["render"],lambda f:f,16)
            result["parent_"+role] = sum(area(triangle_overlap(f,q)) for f in faces for q in source.query(f))
        return result
    fitted = encoded(dict(meshes=meshes,shoulders=shoulders,sockets=rails,center=node,arm_length_xy=lengths))
    report = dict(status="junction component staged",parent_install=release.checksum,index_sha256=prior_fit["index_sha256"],
        graph_sha256=prior_fit["graph_sha256"],nodes=nodes,graph_pairs=[[node,b] for b in sorted(neighbors)],
        profile=dict(length=sum(lengths.values()),designed_level=z,arm_length_xy=lengths),sockets=rails,
        serialized_deck_xy=sum(map(area,deck)),shoulder_xy=sum(map(area,banks)),existing_overlap_xy=overlaps(deck),
        shoulder_overlap_xy=overlaps(banks),protected_placements=occupied,radar=radar,indexed_water_candidates=water,
        dependencies=dependencies,archive=archive,fitted_sha256=digest(fitted))
    write(output/"fitted_road.json",fitted)
    write(output/"fit_report.json",encoded(report))
    return report


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--parent",type=Path,required=True)
    parser.add_argument("--incoming",type=Path,required=True)
    parser.add_argument("--node",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    report = build(root,args.parent,args.incoming,args.node,stage_directory(root,args.output))
    print({k:report[k] for k in ("graph_pairs","profile","existing_overlap_xy","radar","indexed_water_candidates")})
