"""Print the Phase 9A inventory from local evidence. All database access is read-only."""
import hashlib
import json
import math
from pathlib import Path
import sqlite3


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "analysis"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def database(name):
    db = sqlite3.connect((DATA / name).as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def length(line):
    return sum(math.dist(a[:2], b[:2]) for a, b in zip(line, line[1:]))


def area(points):
    a = points[0]
    return abs(sum((b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
                   for b, c in zip(points[1:], points[2:]))) / 2


def snapshot(summary, directory):
    report = read(DATA / (summary + ".json"))
    stage = DATA / directory / report["manifest_sha256"]
    manifest = read(stage / "manifest.json")
    if digest(stage / "manifest.json") != stage.name:
        raise ValueError(f"Changed manifest in {stage}")
    for file, checksum in manifest.get("evidence", {}).items():
        if digest(stage / file) != checksum:
            raise ValueError(f"Changed evidence in {stage / file}")
    for file in manifest["files"]:
        if digest(stage / "payload" / file["path"]) != file["after"]:
            raise ValueError(f"Changed staged payload {file['path']}")
    return report, manifest


def scene(report, directory):
    return read(DATA / directory / report["manifest_sha256"] / "scene.json")


def build():
    world = database("project_eagle_world.sqlite")
    builder = database("world_builder.sqlite")
    assets = database("asset_registry.sqlite")
    target_path = DATA / ("road_target_" + read(ROOT / "config/urban_cottonmouth.json")["road_publication"] + ".json")
    target = read(target_path)
    proposals = read(DATA / "road_gap_report.json")
    leads = read(DATA / "road_missing_physical_report.json")
    observations = read(DATA / "road_evidence_report.json")
    if any(source["basis"] != target["basis"] for source in (proposals, leads, observations)):
        raise ValueError("Road evidence snapshots disagree")
    undirected = {}
    directed = 0
    for edge in target["edges"]:
        distance = length(edge["centerline"])
        directed += distance
        pair = tuple(sorted((edge["from"], edge["to"])))
        if pair in undirected and abs(undirected[pair]-distance) > 1e-6:
            raise ValueError("Reciprocal alignments have different lengths")
        undirected[pair] = distance
    terrain, _ = snapshot("phase7_stage_summary", "terrain_anne_argal")
    road, _ = snapshot("phase8_stage_summary", "road_anne_argal")
    urban, overlay = snapshot("phase9_cm03_field_summary", "urban_cm03_trial")
    combined, parent = snapshot("anne_argal_integrated_summary", "anne_argal_integrated")
    expected = {f["path"]: f["after"] for f in parent["files"] + overlay["files"]}
    for path, checksum in expected.items():
        if digest(DATA / "phase6_working_game" / path) != checksum:
            raise ValueError(f"Installed payload differs at {path}")
    land = scene(terrain, "terrain_anne_argal")
    block = scene(urban, "urban_cm03_trial")
    top_area = sum(area([chunk["vertices"][i] for i in tri])
                   for chunk in land["chunks"] for tri in chunk["faces"])
    zones = []
    query = """SELECT z.id,z.code,z.region,z.type,a.path AS source,z.line,
                      z.minx,z.miny,z.maxx,z.maxy,s.objects,s.vehicle_nodes,
                      s.placeholders,s.missing,s.review
               FROM zone z JOIN asset a ON a.id=z.asset_id
               LEFT JOIN region_summary s ON s.zone_id=z.id ORDER BY z.id"""
    for row in world.execute(query):
        zone = dict(row)
        zone["bounds"] = [zone.pop(k) for k in ("minx","miny","maxx","maxy")]
        map_zone = zone["source"].lower().endswith("/map.zon")
        zone["task"] = "survey-zone" if map_zone else "context"
        zone["priority"] = "P0" if map_zone else "P1"
        if map_zone:
            zone["development_status"] = "unclassified"
            if zone["review"]:
                zone["first_survey"] = zone["review"]
            if zone["code"] in SURVEY_NOTES:
                zone["first_survey"] = SURVEY_NOTES[zone["code"]]
        if zone["code"] == "BLW01":
            zone["constraint"] = "preserve isolation"
        zones.append(zone)
    map_zones = [z for z in zones if z["task"] == "survey-zone"]
    regions = []
    for key, anchor in sorted(observations["anchors"].items(), key=lambda item: int(item[0])):
        regions.append(dict(id=int(key), name=anchor["label"], zone_codes=anchor["zones"],
                            task="survey-zone", priority="P0", vehicle_nodes=anchor["nodes"],
                            primary_connection="excluded" if key == "14" else "survey"))
    def ticket(item, kind):
        points = item["points"]
        xy = list(zip(*points))
        bounds = [min(xy[0]), min(xy[1]), max(xy[0]), max(xy[1])]
        owners = [z["id"] for z in map_zones
                  if z["bounds"][0] <= bounds[2] and z["bounds"][2] >= bounds[0]
                  and z["bounds"][1] <= bounds[3] and z["bounds"][3] >= bounds[1]]
        return dict(id=item["id"], task=kind, bounds=bounds, intersecting_zone_boxes=owners, xy_length=round(length(points), 4),
                    evidence=item.get("kind",item["layer"]))

    corridors = []
    pilot_proposal = read(ROOT / "config/road_anne_argal.json")["proposal"]
    for p in proposals["proposals"]:
        record = ticket(p, "qualify-corridor")
        record.update(priority="P1", screen_score=p["score"], water=p["water_polygons"],
                      crossings=len(p["crossings"]), source_nodes=p["nodes"],
                      pilot=p["id"] == pilot_proposal)
        record["survey_sections_at_2_units"] = math.ceil(length(p["points"]) / 2) + 1
        record["construction_status"] = ("preserve installed pilot footprint and survey remaining interval"
                                         if record["pilot"] else "await physical and intent qualification")
        corridors.append(record)
    inventories = {}
    for layer in ("collision","physical","intended"):
        lines = [json.loads(r[0]) for r in builder.execute(
            "SELECT geometry FROM road_feature WHERE layer=? ORDER BY key", (layer,))]
        inventories[layer] = dict(count=len(lines), summed_xy_length=sum(map(length, lines)))
    return dict(schema=1, snapshot=target["snapshot"], publication=target["publication"],
                publication_file_sha256=digest(target_path), deployment_manifests=[
                    combined["manifest_sha256"],urban["manifest_sha256"]], verified_installed_paths=expected,
                priorities={"P0":"inventory and protect","P1":"qualify against field evidence",
                            "P2":"construct only approved deficits under the execution specification"},
                policies=POLICIES, regional_groups=regions, zones=zones, proposed_corridors=corridors,
                endpoint_leads=[ticket(e,"endpoint") for e in proposals["endpoint_leads"]],
                physical_review_leads=[ticket(e,"surface") for e in leads["findings"]],
                outside_zones=dict(task="frame",priority="P0", bounds=[-24000,-24000,24000,24000],
                                   include_indexed_outliers=True),
                unmeasured=["intended_land_xy","existing_supported_land_xy","missing_land_xy",
                            "intended_physical_road_length","existing_physical_road_length",
                            "missing_physical_road_length","completed_cities","partial_cities",
                            "undeveloped_cities","developable_urban_xy"],
                measurements=dict(target_directed_xy=directed, unique_anchor_pairs=len(undirected),
                    target_unique_xy=sum(undirected.values()), directed_edges=len(target["edges"]),
                    nodes=len(target["nodes"]), repairs=len(target["repairs"]), sampled=inventories,
                    terrain_top_xy=top_area, road_length=road["profile"]["length"],
                    parcel_xy=area(block["block"]["polygon"]), building_xy=area(block["placement"]["footprint"]),
                    building_count=urban["placements"], catalog_profiles=assets.execute(
                        "select count(*) from profile").fetchone()[0],
                    exterior_terrain_inventory=dict(world.execute(
                        "select count(*) as placements,count(mesh_hull) as mesh_hulls from placement "
                        "where interior=0 and is_lod=0 and category='terrain'").fetchone()),
                    terrain_proxy_cells=world.execute(
                        "select count(*) from coverage where size=250 and terrain>0").fetchone()[0],
                    occupied_250_cells=world.execute("select count(*) from coverage where size=250").fetchone()[0]))


# Every ticket inherits these fields from its task. Counts await qualified geometry.
SURVEY_NOTES = {
    "CM02":"Reconcile proposed land use with relief and existing roads or vegetation.",
    "CM03":"Preserve the field-trial building and surveyed sidewalk; qualify other blocks separately.",
    "CM04":"Resolve indexed water before qualifying the screened area.",
    "CM05":"Survey alternative frontage; the screened direct approach intersects water.",
    "RDREG07":"Protect the active Anne–Argal corridor, lamp and approaches; survey remaining alignments.",
    "BLW01":"Survey local needs independently; exclude connections to the primary road network."
}


POLICIES = {
    "survey-zone": dict(work="Inventory supported land, protected features, land use and required routes per level",
        reuse="zone, region_summary, road graph, surface decoders and asset catalogue", missing="world masks, intent approval and regional classifier",
        dependencies=["W1","W2"], estimate="Clip to approved missing area. Mesh and placement estimates use W3–W5 rules.", risk="overlapping zones, sparse objects and unknown layers"),
    "context": dict(work="Overlay source zone as contextual evidence during district review", reuse="zone code, source and bounds",
        missing="reviewed boundary ownership", dependencies=["W1"], estimate="zero assets for overlay; subsequent construction estimated on owner only", risk="double counting weather, radio or neighbourhood extents"),
    "qualify-corridor": dict(work="Trace both wheel tracks and centre, qualify both ends, split by layer and clearance",
        reuse="Phase 5 proposals, Phase 6 face survey, Phase 8 fitter", missing="graph-to-corridor compiler and structure design",
        dependencies=["W1","W2","W4"], estimate="Per row L=xy_length; at pitch h, at least ceil(L/h)+1 sections; measure stock fit before budgeting new meshes", risk="navigation-only gaps, water, protected overlaps"),
    "endpoint": dict(work="Classify legitimate terminal, duplicate or required connection", reuse="degree-one graph leads",
        missing="approved route intent",dependencies=["W1","W2"],estimate="zero generated assets until qualified",risk="false continuation",priority="P1"),
    "surface": dict(work="Survey the exact source interval and expected level",reuse="missing report by ID, DFF/COL decoders",
        missing="complete transformed surface search",dependencies=["W1","W2"],estimate="zero committed geometry; measure confirmed deficit interval",risk="proxy miss or unresolved collision",priority="P1"),
    "frame": dict(work="Tessellate entire published world frame including uncovered cells; register all indexed outliers",
        reuse="radar calibration and world index",missing="approved coast, outlier policy and full survey mask",
        dependencies=["W1","W2"],estimate="192 x 192 survey cells at 250 units in nominal frame; output mesh cost follows surveyed land",risk="frame includes ocean and out-of-frame assets")
}


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=True, allow_nan=False, separators=(",", ":")))
