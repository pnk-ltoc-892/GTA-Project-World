"""Locate stock geometry on the published primary routes and rank bounded road surveys."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from math import dist
from pathlib import Path

from pe_construction_ledger import W, cell_xy, graph_pair, road_contacts
from pe_interior_terrain import ledger_cells
from pe_landmass_atlas import write
from pe_road_approach import active_package
from pe_urban import InstalledAssets
from pe_world_build import digest, encoded, file_hash, load, stage_directory
from pe_world_index import open_index


def survey(root,output):
    analysis = root/"analysis"
    parent = analysis/"phase9c_construction_batch"
    backlog = load(analysis/"construction_backlog.json")
    ref = load(analysis/"active_construction_receipt.json")
    if ref["action"]!="apply" or backlog["active_installation_receipt"]!=ref["receipt"]:
        raise ValueError("Road survey requires the active construction ledger")
    release = active_package(root,parent,ref["manifest_sha256"])
    graph = parent/load(parent/"plan.json")["graph"]["path"]
    index = analysis/"project_eagle_world.sqlite"
    ledger = analysis/"regional_terrain_ledger.geojson"
    if any(file_hash(path)!=backlog[key] for path,key in ((index,"index_sha256"),(graph,"graph_sha256"),(ledger,"ledger_sha256"))):
        raise ValueError("Road survey source snapshot changed")
    published = load(graph)
    points = {n["id"]:n["xyz"][:2] for n in published["nodes"]}
    lines = {graph_pair(e["from"],e["to"]):e["centerline"] for e in published["edges"]}
    labels,owners = ledger_cells(ledger)
    installed = {tuple(pair) for pair in release.manifest["coverage"]["built_graph_pairs"]}
    routes = backlog["primary_routes"]
    if "14" in routes:
        raise ValueError("Primary route inventory conflicts with Bullworth isolation")
    nodes = sorted({n for route in routes.values() for n in route})
    output.mkdir(parents=True,exist_ok=True)
    snapshot = digest(encoded([backlog["index_sha256"],backlog["graph_sha256"],file_hash(Path(__file__)),
                               file_hash(Path(__file__).with_name("pe_construction_ledger.py"))]))
    checks = output/"checkpoints"/snapshot
    checks.mkdir(parents=True,exist_ok=True)
    tiles = defaultdict(set)
    for a,b in lines:
        for n in (a,b):
            tiles[n.split(":")[1]].add(n)
    contacts = {}
    with ExitStack() as stack:
        db = stack.enter_context(closing(open_index(index)))
        stock = InstalledAssets(root,db,stack)
        for tile,keys in sorted(tiles.items()):
            path = checks/(tile+".json")
            ordered = sorted(keys)
            if path.exists():
                previous = load(path)
                hits = previous["hits"]
                if previous["digest"]!=digest(encoded([snapshot,ordered,hits])) or not hits.keys()<=keys:
                    raise ValueError("Invalid road contact checkpoint "+tile)
            else:
                probe = road_contacts(db,stock)
                hits = {n:hit for n in ordered if (hit:=probe(n,points[n]))}
                write(path,encoded(dict(hits=hits,digest=digest(encoded([snapshot,ordered,hits])))))
            contacts.update(hits)
        stock.source.verify()
    pairs = {graph_pair(a,b) for path in routes.values() for a,b in zip(path,path[1:])}
    measures = {}
    for pair in sorted(pairs):
        length = 0.
        touched = set()
        for a,b in zip(lines[pair],lines[pair][1:]):
            length += dist(a[:2],b[:2])
            for x,y in (a[:2],b[:2],[(a[0]+b[0])/2,(a[1]+b[1])/2]):
                i,j = cell_xy(x,y)
                if 0<=i<W and 0<=j<W and j*W+i in labels:
                    touched.add(j*W+i)
        measures[pair] = dict(length=length,cells=sorted(touched),installed=pair in installed)
    gaps,counts = {},{}
    for region,path in sorted(routes.items(),key=lambda p:int(p[0])):
        anchors = [i for i,n in enumerate(path) if n in contacts]
        counts[region] = dict(nodes=len(path),stock_contacts=len(anchors),pairs=max(0,len(path)-1),
                              beginning_unbounded=anchors[0] if anchors else len(path)-1,
                              ending_unbounded=len(path)-1-anchors[-1] if anchors else len(path)-1)
        boundaries = sorted({0,len(path)-1,*anchors})
        for left,right in zip(boundaries,boundaries[1:]):
            if right-left<2 and path[left] in contacts and path[right] in contacts:
                continue
            chain = path[left:right+1]
            edges = [measures[graph_pair(a,b)] for a,b in zip(chain,chain[1:])]
            cells = sorted({k for edge in edges for k in edge["cells"]})
            if all(edge["installed"] for edge in edges):
                continue
            key = min(tuple(chain),tuple(reversed(chain)))
            if key not in gaps:
                gaps[key] = dict(nodes=key,route_owners=[],land_owners=sorted({owners[k] for k in cells}),
                                 stock_ends=sum(n in contacts for n in (key[0],key[-1])),
                                 screened_land_cells=cells,length_xy=sum(e["length"] for e in edges),
                                 installed_pairs=sum(e["installed"] for e in edges))
            gaps[key]["route_owners"].append(int(region))
    ranked = sorted(gaps.values(),key=lambda row:(-row["stock_ends"],bool(row["installed_pairs"]),row["length_xy"],row["nodes"]))
    network_counts = Counter(sum(n in contacts for n in pair) for pair in lines)
    result = dict(manifest=release.checksum,graph=backlog["graph_sha256"],index=backlog["index_sha256"],
                  ledger=backlog["ledger_sha256"],route_counts=counts,unique_nodes=len(nodes),
                  unique_pairs=len(pairs),unique_length_xy=sum(e["length"] for e in measures.values()),
                  installed_primary_pairs=len(pairs & installed),primary_stock_contacts=sum(n in contacts for n in nodes),
                  published_pairs=len(lines),published_nodes=sum(map(len,tiles.values())),
                  network_pairs_by_stock_ends=network_counts,stock_checkpoints=checks.relative_to(output).as_posix(),
                  stock_contacts={n:contacts[n] for n in nodes if n in contacts},leads=ranked,
                  scope="Paired geometry on road-class placements at graph nodes. Leads need pavement, clearance, water and exact footprint qualification.")
    output.mkdir(parents=True,exist_ok=True)
    write(output/"primary_road_survey.json",encoded(result))
    return {k:result[k] for k in ("manifest","unique_nodes","unique_pairs","unique_length_xy","installed_primary_pairs")} | dict(
        network_contacts=len(contacts),network_pairs=len(lines),leads=len(ranked),bounded_leads=sum(r["stock_ends"]==2 for r in ranked))


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    print(survey(root,stage_directory(root,args.output)))
