"""Measure an approach from an installed construction batch to its stock road contact."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from math import dist
from pathlib import Path

from pe_landmass_atlas import inferred_water, write
from pe_prototype_patch import verified_package
from pe_prototype_site import local_frames, stations
from pe_road_approach import installed_faces
from pe_road_geometry import inside, point_heights
from pe_urban_geometry import rect
from pe_world_build import encoded, file_hash, load, stage_directory
from pe_world_build_geometry import Spatial, extent
from pe_world_build_survey import extract
from pe_world_index import open_index
from pe_world_radar import RadarGrid, sample


def survey(root, parent, endpoint, output):
    analysis = root/"analysis"
    plan = load(parent/"plan.json")
    inventory_path = analysis/"construction_inventory.json"
    inventory = load(inventory_path)
    parent_receipt = load(parent/"installation_receipt.json")
    batch = inventory["batches"][parent_receipt["batch"]]
    target = analysis/"phase6_working_game"
    pointer = load(analysis/"active_construction_receipt.json")
    receipt_path = analysis/pointer["receipt"]
    live = load(receipt_path)
    if (pointer["action"]!="apply" or live["action"]!="apply" or
        live["manifest_sha256"]!=pointer["manifest_sha256"] or Path(live["target"]).resolve()!=target.resolve()
        or live["inventory_sha256"]!=file_hash(inventory_path)):
        raise ValueError("Survey needs a verified active installation and matching inventory")
    release = verified_package(receipt_path.parent/"trial_packages"/live["manifest_sha256"])
    if release.checksum!=live["manifest_sha256"]:
        raise ValueError("Installed manifest differs from receipt")
    road = next(j for j in plan["jobs"] if j["kind"]=="road")
    overlay = installed_faces(target,release,road["material"]["texture"])
    contact = next((p for p in batch["physical_endpoints"] if p["node"]==endpoint),None)
    if not contact:
        raise ValueError("Endpoint must be an inventoried stock contact")
    chain = batch["parent_nodes"]
    if chain[0]==endpoint:
        chain = chain[:chain.index(road["nodes"][0])+1][::-1]
    elif chain[-1]==endpoint:
        chain = chain[chain.index(road["nodes"][-1]):]
    else:
        raise ValueError("Contact is not an end of this inventoried route")
    graph_path = parent/plan["graph"]["path"]
    index_path = analysis/"project_eagle_world.sqlite"
    if file_hash(graph_path)!=inventory["graph_sha256"] or file_hash(index_path)!=inventory["index_sha256"]:
        raise ValueError("Published graph or source index changed")
    graph = load(graph_path)
    xy = {n["id"]:n["xyz"][:2] for n in graph["nodes"]}
    neighbours = defaultdict(set)
    for edge in graph["edges"]:
        a,b = edge["from"],edge["to"]
        neighbours[a].add(b)
        neighbours[b].add(a)
    if any(b not in neighbours[a] for a,b in zip(chain,chain[1:])):
        raise ValueError("Route contains an unpublished interval")
    points = [xy[n] for n in chain]
    x,y,u,v = extent(points)
    margin = road["width"]/2+7
    bounds = [x-margin,y-margin,u+margin,v+margin]
    request = dict(polygons=[rect(*bounds)],z_range=[-4096,4096],
                   approval="Survey of inventoried stock contact and installed road",
                   surface_overrides={str(contact["placement"]):"road"})
    stock = extract(root,request,inventory["index_sha256"])
    layers = {(provider,kind,layer):Spatial(faces,lambda face:face,32)
              for provider,data in (("stock",stock),("installed",overlay))
              for kind in ("terrain","road") for layer,faces in data[kind].items()}
    masks = {key:Spatial(stock[key],lambda poly:poly,64) for key in ("water","protected","unknown")}
    frames = local_frames(stations(points,2))
    grid = RadarGrid(48000,96)
    rasters = {}
    samples,counts = [],Counter()
    with closing(open_index(index_path)) as db:
        for center,normal in frames:
            row = []
            for fraction in (-.5,-.25,0,.25,.5):
                px,py = pt = tuple(p+fraction*road["width"]*n for p,n in zip(center,normal))
                mask = [key for key,index in masks.items() if any(inside(px,py,poly) for poly in index.query([pt]))]
                tile,tx,ty = grid.world_to_tile(px,py)
                if tile not in rasters:
                    rasters[tile] = db.execute("SELECT payload FROM radar_tile JOIN radar_raster USING(digest) WHERE tile=?",(tile,)).fetchone()[0]
                if inferred_water(sample(rasters[tile],int(tx*256),int(ty*256))):
                    mask.append("radar_water")
                hits = {key:sorted(set(point_heights(px,py,index.query([pt])))) for key,index in layers.items()}
                paired = {}
                for provider in ("stock","installed"):
                    for kind in ("road","terrain"):
                        render,collision = (hits[provider,kind,key] for key in ("render","collision"))
                        heights = sorted({round(c,5) for c in collision if any(abs(c-r)<=.15 for r in render)})
                        if heights:
                            paired[provider+"_"+kind] = heights
                        if (render or collision) and not heights:
                            mask.append(provider+"_"+kind+"_unpaired")
                row.append(dict(xy=pt,paired=paired,masks=mask))
            for key in sorted({key for p in row for key in (*p["masks"],*p["paired"])}):
                counts[key]+=1
            samples.append(row)
    cumulative = 0.
    intervals = []
    for a,b in zip(chain,chain[1:]):
        length = dist(xy[a],xy[b])
        intervals.append(dict(nodes=[a,b],start=cumulative,end=cumulative+length,
                              side_branches=sorted(neighbours[b]-set(chain))))
        cumulative += length
    result = dict(status="sampled corridor; complete footprint and crossing clearance pending",
                  parent_install=release.checksum,index_sha256=inventory["index_sha256"],
                  graph_sha256=inventory["graph_sha256"],bounds=bounds,nodes=chain,
                  stock_contact=contact,length_xy=cumulative,stations=samples,station_counts=counts,
                  intervals=intervals,unbounded=stock["unbounded_candidates"],diagnostics=stock["diagnostics"])
    output.mkdir(parents=True,exist_ok=True)
    for name,data in (("survey_request",request),("survey",stock),("road_probe",result)):
        write(output/(name+".json"),encoded(data))
    return result


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--parent",type=Path,required=True)
    parser.add_argument("--endpoint",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    result = survey(root,args.parent,args.endpoint,stage_directory(root,args.output))
    print(dict(length=result["length_xy"],stations=len(result["stations"]),counts=result["station_counts"]))
