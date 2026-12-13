"""Prepare the first ledger-selected terrain and primary road batch for World Inspector."""
from argparse import ArgumentParser
from contextlib import ExitStack, closing
from pathlib import Path

from pe_asset_registry import locator
from pe_landmass_atlas import SurveyGrid, inferred_water, write
from pe_urban_geometry import rect
from pe_world_build import WorldBuild, encoded, file_hash, load, stage_directory
from pe_world_build_survey import extract
from pe_world_index import open_index
from pe_world_radar import RadarGrid, sample


def merge_receipt(analysis, ledger):
    path = analysis/"phase9c_construction_batch/stage_receipt.json"
    if not path.exists():
        return
    receipt = load(path)
    if receipt["inventory_sha256"]!=ledger["inventory_sha256"]:
        return
    batch = ledger["first_batch"]
    if receipt["batch"]!=batch["id"]:
        return
    ledger["stage_receipt"] = str(path.relative_to(analysis).as_posix())
    ledger["phase"] = "first construction batch staged; world execution partial"
    installed = False
    live_record = path.with_name("installation_receipt.json")
    if live_record.exists():
        trial = load(live_record)
        installed = (trial["inventory_sha256"]==receipt["inventory_sha256"]
                     and trial["action"]=="apply" and trial["batch"]==batch["id"])
    for r in ledger["regions"]:
        if r["region"]==batch["region"]:
            r.update(generated_assets=receipt["models"],validated_assets=receipt["models"],
                     exported_assets=receipt["models"],generated_chunks=receipt["chunks"],
                     generated_terrain_xy=receipt["terrain_xy"],generated_road_xy=batch["road_length_xy"],
                     serialized_footprint_xy=batch["area_xy"],
                     installed_assets=receipt["models"] if installed else 0,
                     remaining_missing_xy=r["confirmed_missing_in_index_xy"]-batch["area_xy"])
    active = analysis/"active_construction_receipt.json"
    if active.exists():
        pointer = load(active)
        if pointer["receipt"]==live_record.relative_to(analysis).as_posix():
            if installed:
                ledger["active_installation_receipt"] = pointer["receipt"]
                ledger["phase"] = "first construction batch installed; world execution partial"
            return
        record = load(analysis/pointer["receipt"])
        if record["inventory_sha256"]==ledger["inventory_sha256"] and record["manifest_sha256"]==pointer["manifest_sha256"]:
            cover = record["coverage"]
            live = pointer["action"]=="apply"
            ledger["active_installation_receipt"] = pointer["receipt"] if live else str(live_record.relative_to(analysis).as_posix())
            ledger["installed_stock_junctions"]=cover.get("stock_junctions",{}) if live else {}
            ledger["installed_block_ground"]=cover.get("block_ground",{}) if live else {}
            for region in ledger["regions"]:
                region["installed_block_ground_xy"]=sum(
                    sum(r["regions"].get(str(region["region"]),{}).values())
                    for r in ledger["installed_block_ground"].values())
                interior = cover.get("interiors",{}).get("cells_by_region",{}).get(str(region["region"]),0)
                quarters = cover.get("interiors",{}).get("quarter_pieces_by_region",{}).get(str(region["region"]),0)
                interior_xy = (interior+quarters/4)*3906.25
                delta = cover["additional_xy_by_region_class"].get(str(region["region"]),{})
                missing = sum(delta.get(k,0) for k in ("missing","corridor","design"))
                baseline = batch["area_xy"] if batch["region"]==region["region"] else 0
                region["remaining_missing_xy"] = region["confirmed_missing_in_index_xy"]-baseline-missing-interior_xy
                region["installed_interior_cells"] = interior if live else 0
                region["installed_quarter_terrain_pieces"] = quarters if live else 0
                region["installed_interior_terrain_xy"] = interior_xy if live else 0
                # Restore the generated totals for unrelated regions on rollback as well.
                if str(region["region"])!=cover["region"]:
                    region["generated_terrain_xy"] = 0
                    region["serialized_footprint_xy"] = 0
                region["additional_generated_xy_by_class"] = delta
                if str(region["region"])==cover["region"]:
                    region.update(generated_assets=cover["models"],validated_assets=cover["models"],
                                  exported_assets=cover["models"],installed_assets=cover["models"] if live else region["installed_assets"],
                                  generated_chunks=cover["chunks"],generated_terrain_xy=cover["terrain_xy"],
                                  generated_road_xy=cover.get("total_road_xy",batch["road_length_xy"]+cover["added_road_xy"]),
                                  serialized_footprint_xy=cover["union_xy"])
                region["generated_terrain_xy"] += interior_xy
                region["serialized_footprint_xy"] += interior_xy
            ledger["phase"] = "cumulative road and terrain installed; world execution partial" if live else "cumulative extension staged; parent restored"


def record(workspace,manifest):
    from pe_world_build_export import validate
    a = workspace/"analysis"
    folder = a/"phase9c_construction_batch"
    with ExitStack() as stack:
        world = WorldBuild(workspace,folder/"plan.json",folder/"state",stack)
        result = validate(world)
        package = load(manifest)
        scope = result["coverage"]
        if (not result["valid"] or package["revision"]!=world.revision or scope!=package["coverage"]
                or manifest.parent.name!=file_hash(manifest)):
            raise ValueError("Package and current ledger validation differ")
        for f in package["files"]:
            if file_hash(manifest.parent/"payload"/f["path"])!=f["after"]:
                raise ValueError("Staged payload changed")
        if file_hash(manifest.parent/"backup/data/gta.dat")!=world.plan["snapshots"]["registration"]:
            raise ValueError("Staged rollback baseline changed")
        chunks,faces,terrain_xy = {},{},0
        for job in world.order:
            _,body,_ = world.result(job)
            kind = body["kind"]
            chunks[kind] = len(body["meshes"])
            faces[kind] = sum(len(fs) for _,_,fs in body["meshes"])
            if kind=="terrain":
                terrain_xy += body["area"]["generated"]
    report = dict(**scope,models=len(package["model_ids"]),chunks=chunks,faces=faces,terrain_xy=terrain_xy,
        manifest_sha256=file_hash(manifest),manifest_path=manifest.relative_to(a).as_posix(),
        deployment="staging only",runtime="pending",files=package["files"])
    write(folder/"stage_receipt.json",encoded(report))
    backlog = load(a/"construction_backlog.json")
    merge_receipt(a,backlog)
    write(a/"construction_backlog.json",encoded(backlog))
    return folder/"stage_receipt.json"


def prepare(workspace):
    analysis = workspace/"analysis"
    backlog = analysis/"construction_backlog.json"
    ledger = load(backlog)
    batch = ledger["first_batch"]
    output = stage_directory(workspace,analysis/"phase9c_construction_batch")
    output.mkdir(parents=True,exist_ok=True)
    settings = load(workspace/"config/construction_batch.json")
    design = settings["design"]
    index = analysis/"project_eagle_world.sqlite"
    if file_hash(index)!=ledger["index_sha256"]:
        raise ValueError("Refresh the construction ledger for this world index")
    region,box = str(batch["region"]),batch["bounds"]
    footprint = rect(*box)
    source = "Installed-map ledger for offline construction staging: "+batch["id"]
    request = dict(polygons=[footprint],z_range=[-4096,4096],reviewed_complete=[footprint],approval=source)
    survey = extract(workspace,request,ledger["index_sha256"])
    if (survey["unbounded_candidates"] or survey["unknown"] or survey["protected"] or survey["water"] or
            any(f for kind in ("road","terrain") for f in survey[kind].values())):
        raise ValueError("Selected batch is no longer a clear dry footprint")
    survey_path = output/"survey.json"
    write(survey_path,encoded(survey))
    with closing(open_index(index)) as db:
        grid,radar = SurveyGrid(8),RadarGrid(48000,96)
        for cell in batch["cells"]:
            x,y,u,v = grid.cell(cell)
            tile,tx,ty = radar.world_to_tile((x+u)/2,(y+v)/2)
            raster = db.execute("SELECT payload FROM radar_tile JOIN radar_raster USING(digest) WHERE tile=?",
                                (tile,)).fetchone()[0]
            cx,cy = int(tx*256),int(ty*256)
            if any(inferred_water(sample(raster,i,j)) for i in range(cx-16,cx+16) for j in range(cy-16,cy+16)):
                raise ValueError("Native shoreline enters the proposed batch; refine the footprint")
        records = list(db.execute("SELECT * FROM asset WHERE lower(stem)=? AND kind='.txd'",
                                  (design["stock_dictionary"].lower(),)))
        if len(records)!=1:
            raise ValueError("Select an unambiguous installed material dictionary")
        txd = locator(records[0],"txd")
    def material(name):
        return dict(dictionary=design["stock_dictionary"],texture=design[name],source=txd,
                    draw_distance=design["draw_distance"],surface=design["surface"])

    anchors = batch["physical_endpoints"]
    z0,z1 = (e["collision_z"] for e in anchors)
    grade = (z1-z0)/batch["parent_length_xy"]
    z = z0+grade*anchors[0]["approach_length_xy"]
    # Reserve a level crest within this undeveloped batch. Future approach
    # profiles interpolate to the measured physical contacts on either side.
    z = round((z+grade*batch["road_length_xy"]/2)*128)/128
    road_id = batch["id"]+"-road"
    road = dict(id=road_id,kind="road",region=region,approval=source,nodes=batch["route_nodes"],
        elevation=[[0,z],[1,z]],max_grade=design["max_grade"],width=design["width"],
        lanes=design["lanes"],material=material("road_texture"))
    p = batch["road_xy"][0]
    terrain = dict(id=batch["id"]+"-land",kind="terrain",region=region,approval=source,
        polygons=[footprint],depends=[road_id],spacing=design["spacing"],seed=design["seed"],fit_serialized_road=True,
        material=material("terrain_texture"),profile=dict(datum=p,plane=[z,0,0],
        max_slope=.08,road_grade_distance=16,amplitude=0))
    graph = load(analysis/"world_generation_backlog.json")["publication"]
    plan = dict(schema=1,approval=source,coverage_release=dict(kind="construction-batch",id=batch["id"],
        inventory_sha256=ledger["inventory_sha256"]),budget=settings["budget"],
        graph=dict(path="../road_target_"+graph+".json",sha256=ledger["graph_sha256"]),
        snapshots=dict(index=ledger["index_sha256"],catalogue=file_hash(analysis/"asset_registry.sqlite"),
                       registration=file_hash(workspace/"game/data/gta.dat")),
        regions={region:dict(survey=survey_path.name,sha256=file_hash(survey_path))},jobs=[road,terrain])
    write(output/"plan.json",encoded(plan))
    return output/"plan.json"


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record-stage",type=Path,metavar="MANIFEST")
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    print(record(workspace,args.record_stage.resolve()) if args.record_stage else prepare(workspace))
