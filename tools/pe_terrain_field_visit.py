"""Visit an installed terrain IPL or road node using a reversible disposable-game slot."""
from argparse import ArgumentParser
from contextlib import closing
from math import dist, isfinite
from pathlib import Path
import re

from pe_landmass_atlas import write
from pe_prototype_patch import walk_file
from pe_road_approach import active_package, installed_models
from pe_road_geometry import point_heights
from pe_world_build import digest, encoded, load
from pe_world_formats import ipl
from pe_world_index import open_index


def destination(data):
    def invalid(*detail):
        raise ValueError(str(detail))
    rows = list(ipl(data, invalid))
    if not rows:
        raise ValueError("Field visit needs an installed placement")
    cx = sum(row.position[0] for row in rows) / len(rows)
    cy = sum(row.position[1] for row in rows) / len(rows)
    x, y, z = min((r.position for r in rows), key=lambda p: ((p[0]-cx)**2+(p[1]-cy)**2, p))
    return x, y, z + 4


def visit(root, manifest, placement, action, road_node=None,cell=None,survey_path=None):
    analysis = root / "analysis"
    target = walk_file(root, "analysis/phase6_working_game/gta_sa.exe").parent
    package = active_package(root, analysis/"phase9c_construction_batch", manifest)
    cover = package.manifest["coverage"]
    if walk_file(target,"data/gta.dat").read_bytes() != package.payloads["data/gta.dat"]:
        raise ValueError("Active installation differs from the tested release")
    plan = load(analysis/"phase9c_construction_batch/plan.json")
    road = next(j for j in plan["jobs"] if j["kind"]=="road")
    if survey_path:
        from pe_world_build import file_hash
        survey=load(survey_path)
        clearance=load(survey_path.with_name(survey_path.stem+'-clearance.json'))
        opening_path=survey_path.with_name(survey_path.stem+'-opening.json')
        registered=cover.get('stock_junctions',{}).get(survey['node'])
        if (not registered and survey['manifest']!=manifest or clearance['parent']!=survey['manifest']
                or clearance['opening']!=file_hash(opening_path) or load(opening_path)['source']!=file_hash(survey_path)):
            raise ValueError("Stock junction survey differs from this installation")
        x,y=survey['origin'][:2]
        xyz=x,y,clearance['center_design_z']+4
        if registered:
            models=installed_models(target,package,road["material"]["texture"],include_interiors=False)
            faces=models[registered['model']]['collision']
            if not list(point_heights(x,y,faces)):
                raise ValueError('Missing junction support at field visit')
    elif road_node:
        if placement or not any(road_node in pair for pair in cover["built_graph_pairs"]):
            raise ValueError("Select a published node on the installed road")
        _,tile,slot = road_node.split(":")
        with closing(open_index(analysis/"project_eagle_world.sqlite")) as db:
            x,y = db.execute("SELECT x,y FROM node WHERE tile=? AND slot=? AND vehicle=1",(int(tile),int(slot))).fetchone()
        models = installed_models(target,package,road["material"]["texture"],include_interiors=False)
        faces = [face for m in models.values() if m["role"]=="road" for face in m["collision"]]
        levels = sorted(set(point_heights(x,y,faces)))
        if not levels or levels[-1]-levels[0]>.125:
            raise ValueError("Road test node lacks a unique supported height")
        xyz = x,y,levels[-1]+4
    else:
        blocks={h for r in cover.get('block_ground',{}).values() for h in r['resource_hashes']}
        if (not placement or not placement.endswith(".ipl") or
            (placement not in cover["interiors"]["files"] and
             (placement not in package.payloads or digest(package.payloads[placement]) not in blocks))):
            raise ValueError("Select a terrain IPL from the active manifest")
        data = walk_file(target, placement).read_bytes()
        if data != package.payloads[placement]:
            raise ValueError("Installed terrain IPL differs from the tested release")
        xyz = destination(data)
        if cell is not None:
            from pe_interior_terrain import placement_key
            rows = [row for row in ipl(data,lambda *args: None) if str(placement_key(*row.position[:2]))==cell]
            from pe_terrain_boundary_layout import installed_boundary_models
            matching=installed_boundary_models(analysis,cover["interiors"])
            parts=matching.get(placement_key(*rows[0].position[:2])) if rows else None
            if parts:
                if len({r.position for r in rows})!=1 or any(r.authored_name not in parts for r in rows):
                    raise ValueError("Installed boundary differs from the fitted terrain")
                models=installed_models(target,package,road["material"]["texture"])
                faces=[face for m in models.values() if m["definition"] in parts for face in m["collision"]]
                x,y=rows[0].position[:2]
                levels=list(point_heights(x,y,faces))
                if not levels or max(levels)-min(levels)>.125:
                    raise ValueError("Boundary test point lacks continuous physical support")
                xyz=x,y,max(levels)+4
            elif len(rows)!=1:
                raise ValueError("Requested terrain cell is absent or duplicated in the selected IPL")
            else:
                x,y,z=rows[0].position
                xyz=x,y,z+4
        if digest(data) in blocks:
            names={r.authored_name for r in ipl(data,lambda *args:None)}
            models=installed_models(target,package,road["material"]["texture"])
            faces=[f for m in models.values() if m["definition"] in names for f in m["collision"]]
            levels=list(point_heights(*xyz[:2],faces))
            if not levels or max(levels)-min(levels)>.025:
                raise ValueError("Block visit requires a single supported ground level")
            xyz=(*xyz[:2],max(levels)+4)
    relative = "CLEO/MapTeleporter.ini"
    path = walk_file(target, relative)
    source = walk_file(root/"game", relative).read_bytes()
    section = re.search(rb"(?ms)^\[Teleport 2\][^\[]*", source)
    if section is None:
        raise ValueError("Missing stock teleport slot 2")
    changed = section[0]
    for key, value in zip((b"X", b"Y", b"Z"), xyz):
        changed, count = re.subn(rb"(?m)^("+key+rb"\s*= *)0\.0(?=\r?$)",
                                 lambda m: m[1]+str(value).encode("ascii"), changed)
        if count != 1:
            raise ValueError("Slot 2 already contains a destination")
    after = source[:section.start()] + changed + source[section.end():]
    live = path.read_bytes()
    report = dict(manifest=manifest, target=str(target), file=relative, placement=placement,
                  slot=2, xyz=xyz, before=digest(source), after=digest(after), action=action)
    runtime = package.path.parent.parent/"runtime"
    if survey_path:
        report['survey_node']=survey['node']
        runtime=runtime/('stock-'+survey['node'].replace(':','-'))
    elif road_node:
        report["road_node"] = road_node
        runtime = runtime/road_node.replace(":","-")
    elif sum(p.endswith(".ipl") for p in cover["interiors"]["files"]) > 1:
        runtime = runtime/Path(placement).stem
    if cell is not None:
        if road_node:
            raise ValueError("Select an installed terrain cell or a road node")
        report["cell"]=cell
        runtime=runtime/cell.replace("/","-")
    runtime.mkdir(parents=True,exist_ok=True)
    sample = runtime/"teleport-position.json"
    if action == "observe":
        if load(runtime/"teleport-apply.json") != dict(report, xyz=list(xyz), action="apply"):
            raise ValueError("Position requires an active test slot")
        current = re.search(rb"(?ms)^\[Teleport 2\][^\[]*",live)
        if current is None or live[:current.start()] != source[:section.start()] or live[current.end():] != source[section.end():]:
            raise ValueError("Unexpected changes outside test slot")
        values = re.fullmatch(rb"\[Teleport 2\]\s+X\s*=\s*([-.\d]+)\s+Y\s*=\s*([-.\d]+)\s+Z\s*=\s*([-.\d]+)\s+Angle\s*=\s*([-.\d]+)\s*",current[0])
        if values is None or live in (source,after):
            raise ValueError("The game has not recorded a position in the test slot")
        x,y,z,heading = map(float,values.groups())
        if not all(map(isfinite,(x,y,z,heading))):
            raise ValueError("Invalid in-game position")
        if not road_node and not survey_path:
            models = installed_models(target,package,road["material"]["texture"])
            roster = {r.position for r in ipl(data,lambda *args: None)}
            faces = [f for m in models.values() if m["position"] in roster for f in m["collision"]]
        ground = [] if survey_path and not registered else sorted(set(point_heights(x,y,faces)))
        result = dict(manifest=manifest, placement=placement, config_digest=digest(live),
                      game_xyz=[x,y,z], heading=heading, distance_xy=dist(xyz[:2],(x,y)),
                      collision_heights=ground, actor_above_surface=[z-h for h in ground])
        if road_node:
            result["road_node"] = road_node
        if survey_path:
            result.update(survey_node=survey["node"],expected_road_z=clearance["center_design_z"])
        write(sample,encoded(result))
        return result
    observed = action == "rollback" and sample.is_file() and load(sample)["config_digest"] == digest(live)
    if live not in (source, after) and not observed:
        raise ValueError("Refusing to overwrite a customized teleport configuration")
    if action != "dry-run":
        rehearsal = load(runtime/"teleport-dry-run.json")
        if rehearsal != dict(report, xyz=list(xyz), action="dry-run"):
            raise ValueError("Field visit differs from its dry run")
        wanted = after if action == "apply" else source
        if wanted != live:
            write(path,wanted)
        if path.read_bytes() != wanted:
            raise ValueError("Field visit configuration verification failed")
    write(runtime/f"teleport-{action}.json",encoded(report))
    return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("dry-run","apply","observe","rollback"))
    parser.add_argument("--manifest",required=True)
    site = parser.add_mutually_exclusive_group(required=True)
    site.add_argument("--placement")
    site.add_argument("--road-node")
    site.add_argument("--survey-path",type=Path,help="Visit the center of a measured stock road opening")
    parser.add_argument("--cell",help="Use the exact installed cell in the selected terrain IPL")
    args = parser.parse_args()
    print(visit(Path(__file__).resolve().parents[1], args.manifest, args.placement, args.action, args.road_node,args.cell,args.survey_path))
