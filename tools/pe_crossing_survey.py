"""Measure water, mapped banks and retained pavement along a published approach."""
from argparse import ArgumentParser
from contextlib import ExitStack, closing
from itertools import groupby
import json
from math import dist, hypot
from pathlib import Path

from pe_landmass_atlas import inferred_water, write
from pe_road_approach import active_package, stock_attachment
from pe_road_geometry import inside
from pe_urban import InstalledAssets
from pe_urban_field import local_placements, survey_faces
from pe_world_build import encoded, file_hash, load, stage_directory
from pe_world_index import open_index
from pe_world_radar import RadarGrid, sample


def survey(root,parent,probe_path):
    analysis = root/"analysis"
    pointer = load(analysis/"active_construction_receipt.json")
    release = active_package(root,parent,pointer["manifest_sha256"])
    probe = load(probe_path)
    graph = load(parent/"plan.json")["graph"]
    index = analysis/"project_eagle_world.sqlite"
    if file_hash(index)!=probe["index_sha256"] or file_hash(parent/graph["path"])!=probe["graph_sha256"]:
        raise ValueError("Stale crossing survey inputs")
    route = {p["id"]:p["xyz"] for p in load(parent/graph["path"])["nodes"]}
    tip = release.manifest["coverage"]["nodes"][-1]
    if tip not in probe["nodes"][:-1]:
        raise ValueError("The installed endpoint is outside this approach")
    start = next(i["start"] for i in probe["intervals"] if i["nodes"][0]==tip)
    contact = probe["stock_contact"]
    x,y = contact["xy"]
    width = next(j["width"] for j in load(parent/"plan.json")["jobs"] if j["kind"]=="road")
    grid = RadarGrid(48000,96)
    pitch = grid.tile_size/256
    with ExitStack() as ctx:
        db = ctx.enter_context(closing(open_index(index)))
        assets = InstalledAssets(root,db,ctx)
        row = next(p for p in local_placements(db,(x-width,y-width,x+width,y+width)) if p["id"]==contact["placement"])
        layers = dict(zip(("render","collision"),survey_faces(assets,row)))
        rail,end = stock_attachment(layers,(*contact["xy"],contact["collision_z"]),route[probe["nodes"][-2]][:2],width)
        assets.source.verify()
        a,b,c,d = probe["bounds"]
        water = [(i,json.loads(poly)) for i,poly in db.execute(
            "SELECT id,polygon FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=? ORDER BY id",(a,c,b,d))]
        raster = {}
        def wet(pt):
            tile,u,v = grid.world_to_tile(*pt)
            if tile not in raster:
                raster[tile] = db.execute("SELECT payload FROM radar_tile JOIN radar_raster USING(digest) WHERE tile=?",(tile,)).fetchone()[0]
            return inferred_water(sample(raster[tile],int(u*256),int(v*256)))
        sections = []
        distance = 0.
        previous = probe["stations"][0][2]["xy"]
        for traces in probe["stations"]:
            xy = traces[2]["xy"]
            distance += dist(previous,xy)
            previous = xy
            if distance<start-1e-5:
                continue
            dx,dy = (v-u for u,v in zip(traces[0]["xy"],traces[-1]["xy"]))
            length = hypot(dx,dy)
            near = []
            for sign in (-1,1):
                near.append(next((i*pitch for i in range(1,21)
                                 if wet((xy[0]+sign*i*pitch*dx/length,xy[1]+sign*i*pitch*dy/length))),None))
            below = [i for i,poly in water if inside(*xy,poly)]
            state = ("outside indexed water" if not below else "mapped water on center" if wet(xy)
                     else "mapped water on both sides" if all(v is not None for v in near)
                     else "mapped water on one side" if any(v is not None for v in near)
                     else "land-like across sampled transect")
            sections.append(dict(station=distance,xy=xy,water_ids=below,nearest_water_xy=near,
                                 radar=state,paired=traces[2]["paired"]))
    if abs(distance-probe["length_xy"])>.01:
        raise ValueError("Station chain length differs from the published route")
    runs = []
    for state,group in groupby(sections,key=lambda rec:rec["radar"]):
        rows = list(group)
        runs.append(dict(first_station=rows[0]["station"],last_station=rows[-1]["station"],state=state,count=len(rows)))
    return dict(manifest=release.checksum,source_probe=file_hash(probe_path),graph=probe["graph_sha256"],
                index=probe["index_sha256"],tip=tip,contact=contact,rail=rail,rail_evidence=end,
                water_polygons={i:poly for i,poly in water if any(i in s["water_ids"] for s in sections)},
                spacing_across=pitch,half_transect=20*pitch,sections=sections,runs=runs,
                interpretation="Radar classifies mapped intent. Indexed water has its own level. Bed and support geometry require separate evidence.")


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--parent",type=Path,required=True)
    parser.add_argument("--probe",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    report = survey(root,args.parent,args.probe)
    folder = stage_directory(root,args.output)
    folder.mkdir(parents=True,exist_ok=True)
    write(folder/"crossing_survey.json",encoded(report))
    print(dict(tip=report["tip"],stations=len(report["sections"]),rail=report["rail"],runs=len(report["runs"])))
