"""Build, inspect and validate the local Project Eagle world."""
import argparse
from contextlib import closing
import json
from math import isclose
from pathlib import Path
import sqlite3
import sys

from pe_world_index import build, open_index
from pe_world_radar import RadarGrid


def verify(db):
    checks = {}
    bridge = db.execute("""
        SELECT p.*, b.dff_id,b.txd_id,b.col_id,z.code AS zone_code
        FROM placement p JOIN model_binding b ON p.binding_id=b.id
        JOIN zone z ON z.code='LC01' AND p.x BETWEEN z.minx AND z.maxx AND p.y BETWEEN z.miny AND z.maxy
        WHERE p.model_id=21556 AND p.authored_name='arc_bridge' AND p.interior=0
    """).fetchone()
    if bridge:
        lod = db.execute("SELECT model_id FROM placement WHERE id=?",(bridge["lod_target"],)).fetchone()
        checks["Liberty City bridge"] = {
            "passed": (abs(bridge["x"]-14790.226563)<.01 and abs(bridge["y"]-7977.443848)<.01
                       and abs(bridge["z"]-10.922)<.01 and lod is not None and lod[0]==21629
                       and all(bridge[k] for k in ("dff_id","txd_id","col_id","mesh_bounds","col_bounds"))
                       and bridge["issues"]&7 == 0),
            "placement":bridge["id"],"model":bridge["model_id"],"zone":bridge["zone_code"],
            "position":[bridge[k] for k in "xyz"],
            "lod_model":lod[0] if lod else None,
        }
    else:
        checks["Liberty City bridge"]={"passed":False}
    airport = db.execute("""
        SELECT p.*,i.name,a.path,a.member,z.code FROM placement p JOIN asset a ON a.id=p.asset_id
        JOIN model_binding b ON b.id=p.binding_id JOIN ide i ON i.id=b.ide_id
        JOIN zone z ON z.code='VC01' AND p.x BETWEEN z.minx AND z.maxx AND p.y BETWEEN z.miny AND z.maxy
        WHERE a.member='airport_stream0.ipl' AND lower(a.path) LIKE '%/vice/game_binvc.img' AND p.source_slot=1
    """).fetchone()
    checks["Vice City airport tower"] = {
        "passed":bool(airport and airport["name"]=="ap_tower" and airport["model_id"]==25156
                      and isclose(airport["x"],13404.821289,abs_tol=.01) and
                      isclose(airport["y"],-8403.364258,abs_tol=.01) and airport["mesh_bounds"]),
        "source": f"{airport['path']} :: {airport['member']}" if airport else None,
        "position":[airport[k] for k in "xyz"] if airport else None,
        "zone":airport["code"] if airport else None,
    }
    n = db.execute("SELECT count(*),sum(vehicle),count(DISTINCT tile) FROM node").fetchone()
    edges = db.execute("SELECT count(*) FROM node_link").fetchone()[0]
    invalid = db.execute("""
        SELECT count(*) FROM node_link l LEFT JOIN node a ON l.source=a.id
        LEFT JOIN node b ON l.destination=b.id WHERE a.id IS NULL OR b.id IS NULL
    """).fetchone()[0]
    checks["FLA4 graph"] = {"passed":tuple(n)==(288609,147175,508) and edges==597134 and not invalid,
                            "nodes":n[0],"vehicle_nodes":n[1],"populated_tiles":n[2],
                            "links":edges,"dangling_links":invalid}
    raw = db.execute("SELECT value FROM meta WHERE key='radar'").fetchone()
    radar = json.loads(raw[0]) if raw else None
    if radar:
        grid=RadarGrid(radar["size"],radar["columns"])
        for label,row in (("Liberty City bridge",bridge),("Vice City airport tower",airport)):
            if row is not None:
                tile,u,v = grid.world_to_tile(row["x"],row["y"])
                checks[label]["radar_tile"]=tile
                checks[label]["radar_pixel"]=[round(u*256,2),round(v*256,2)]
        checks["Radar calibration"] = {"passed":(grid.size,grid.columns)==(48000,96) and
                                        radar["calibration"]["orientation_validated"] and
                                        db.execute("SELECT count(*) FROM radar_tile").fetchone()[0]==9216,
                                        **radar}
    else:
        checks["Radar calibration"]={"passed":False}
    checks["SQLite integrity"]={"passed":db.execute("PRAGMA quick_check").fetchone()[0]=="ok"}
    return checks


def main(argv=None):
    import sys
    import pe_road_cli

    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["world-generate"]:
        from pe_world_build import main as world_build
        return world_build(argv[1:])

    if argv[:1] == ["serve"]:
        from pe_map_server import main as map_server
        return map_server(argv[1:])

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace",type=Path,default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--database",type=Path,help="defaults to analysis/project_eagle_world.sqlite under workspace")
    commands = parser.add_subparsers(dest="command",required=True)
    commands.add_parser("build",help="generate the SQLite index")
    view = commands.add_parser("view",help="open the desktop inspector")
    view.add_argument("--smoke",action="store_true",help="render and exercise map controls before closing")
    commands.add_parser("serve",help="open the road and rail map in the browser (local only)")
    commands.add_parser("validate",help="check installed landmark and graph fixtures")
    item = commands.add_parser("object",help="return placement and resolution metadata")
    item.add_argument("id",type=int,help="placement ID")
    commands.add_parser("regions",help="list zone bounds and review indicators")
    commands.add_parser("assets-build", help="refresh the cached asset catalogue")
    assets = commands.add_parser("assets", help="find reusable asset candidates")
    assets.add_argument("term", nargs="?", default="")
    assets.add_argument("--category")
    assets.add_argument("--subtype")
    assets.add_argument("--plot", nargs=2, type=float, metavar=("WIDTH", "DEPTH"))
    assets.add_argument("--road-width", type=float)
    assets.add_argument("--heading", type=float, help="required model-local axis in degrees from +X")
    assets.add_argument("--span", type=float)
    assets.add_argument("--terrain-extent", nargs=2, type=float, metavar=("WIDTH","DEPTH"))
    assets.add_argument("--max-relief", type=float)
    assets.add_argument("--style")
    assets.add_argument("--limit", type=int, default=50)
    assets.add_argument("--include-rejected", action="store_true")
    detail = commands.add_parser("asset", help="inspect an asset profile and its dependencies")
    detail.add_argument("key")
    mates = commands.add_parser("asset-mates", help="find render end sections for a road socket")
    mates.add_argument("key")
    mates.add_argument("--end", type=int, choices=(0,1), required=True)
    mates.add_argument("--limit", type=int, default=20)
    styles = commands.add_parser("styles", help="list or inspect measured zone profiles")
    styles.add_argument("key", nargs="?")
    correction = commands.add_parser("asset-correct", help="record a local classification or socket correction")
    correction.add_argument("key")
    correction.add_argument("--category")
    correction.add_argument("--subtype")
    correction.add_argument("--sockets", help="JSON array of two {position,direction,width} objects")
    correction.add_argument("--note", required=True)
    view.add_argument("--asset-smoke", action="store_true", help="exercise the asset browser before closing")
    view.add_argument("--road-smoke", action="store_true", help="exercise the road editor before closing")
    view.add_argument("--prototype-smoke", action="store_true", help="exercise the prototype preview before closing")
    view.add_argument("--terrain-smoke", action="store_true", help="exercise the terrain preview before closing")
    view.add_argument("--construction-smoke", action="store_true", help="exercise the physical road preview")
    view.add_argument("--urban-smoke", action="store_true", help="exercise the city generation preview")
    prototype = commands.add_parser("prototype-stage",help="validate and stage the approved Anne–Argal prototype")
    prototype.add_argument("--dry-run",action="store_true",help="build and validate in memory only")
    patch = commands.add_parser("prototype-patch",help="check, apply or restore a prototype working copy")
    patch.add_argument("action",choices=("dry-run","apply","rollback"))
    patch.add_argument("--package",type=Path,required=True)
    patch.add_argument("--target",type=Path,required=True)
    patch.add_argument("--approval",help="explicitly approved manifest SHA-256 for mutation")
    patch.add_argument("--approved-target",type=Path,help="exact working copy named in the approval")
    terrain = commands.add_parser("terrain-stage",help="build and validate the Anne–Argal terrain pilot")
    terrain.add_argument("--seed",type=int)
    terrain.add_argument("--profile")
    terrain.add_argument("--config",type=Path)
    terrain.add_argument("--dry-run",action="store_true")
    patch = commands.add_parser("terrain-patch",help="check, apply or roll back a Phase 7 terrain package")
    patch.add_argument("action",choices=("dry-run","apply","rollback"))
    patch.add_argument("--package",type=Path,required=True)
    patch.add_argument("--target",type=Path,required=True)
    patch.add_argument("--approval",help="explicitly approved manifest SHA-256 for mutation")
    patch.add_argument("--approved-target",type=Path,help="exact working copy named in the approval")
    construction = commands.add_parser("construction-stage",help="build and validate the physical road pilot")
    construction.add_argument("--mode",choices=("auto","modular","procedural"),default="auto")
    construction.add_argument("--crown",type=float)
    construction.add_argument("--dry-run",action="store_true")
    integrated = commands.add_parser("integrated-stage",help="stage the combined Anne–Argal terrain and road trial")
    integrated.add_argument("--dry-run",action="store_true")
    patch = commands.add_parser("integrated-patch",help="check, apply or restore the combined Anne–Argal trial")
    patch.add_argument("action",choices=("dry-run","apply","rollback"))
    patch.add_argument("--package",type=Path,required=True)
    patch.add_argument("--target",type=Path,required=True)
    patch.add_argument("--approval",help="explicitly approved manifest SHA-256 for mutation")
    patch.add_argument("--approved-target",type=Path,help="exact working copy named in the approval")
    patch = commands.add_parser("construction-patch",help="check, apply or restore a Phase 8 road package")
    patch.add_argument("action",choices=("dry-run","apply","rollback"))
    patch.add_argument("--package",type=Path,required=True)
    patch.add_argument("--target",type=Path,required=True)
    patch.add_argument("--approval",help="explicitly approved manifest SHA-256 for mutation")
    patch.add_argument("--approved-target",type=Path,help="exact working copy named in the approval")
    survey = commands.add_parser("urban-survey",help="inspect authored city boundaries and indexed coverage")
    survey.add_argument("city",nargs="?")
    urban = commands.add_parser("urban-preview",help="validate and stage the bounded city calibration preview")
    urban.add_argument("--style")
    urban.add_argument("--seed",type=int)
    urban.add_argument("--density",type=float)
    urban.add_argument("--height",type=float)
    urban.add_argument("--max-repeat",type=int)
    urban.add_argument("--previous",type=Path,help="prior staged scene.json for parcel locks")
    urban.add_argument("--lock",action="append",default=[])
    urban.add_argument("--dry-run",action="store_true")
    urban_field = commands.add_parser("urban-field-stage",help="stage the surveyed CM03 stock-building trial")
    urban_field.add_argument("--dry-run",action="store_true")
    patch = commands.add_parser("urban-field-patch",help="check, apply or restore the CM03 field trial")
    patch.add_argument("action",choices=("dry-run","apply","rollback"))
    patch.add_argument("--package",type=Path,required=True)
    patch.add_argument("--target",type=Path,required=True)
    patch.add_argument("--approval",help="explicitly approved manifest SHA-256 for mutation")
    patch.add_argument("--approved-target",type=Path,help="exact working copy named in the approval")
    pe_road_cli.add_commands(commands)
    args = parser.parse_args(argv)
    workspace = args.workspace.resolve()
    output = (args.database or workspace/"analysis/project_eagle_world.sqlite").absolute()
    try:
        if args.command=="prototype-stage":
            from pe_prototype import stage
            print(json.dumps(stage(workspace,output,args.dry_run),indent=2,allow_nan=False))
            return 0
        if args.command=="terrain-stage":
            from pe_terrain import stage
            print(json.dumps(stage(workspace,output,dry_run=args.dry_run,seed=args.seed,
                                   profile=args.profile,config_path=args.config),indent=2,allow_nan=False))
            return 0
        if args.command=="construction-stage":
            from pe_road_build import stage
            print(json.dumps(stage(workspace,output,dry_run=args.dry_run,mode=args.mode,crown=args.crown),
                             indent=2,allow_nan=False))
            return 0
        if args.command=="integrated-stage":
            from pe_anne_argal_trial import stage
            print(json.dumps(stage(workspace,output,dry_run=args.dry_run),indent=2,allow_nan=False))
            return 0
        if args.command=="urban-survey":
            from pe_urban import survey
            print(json.dumps(survey(workspace,output,args.city),indent=2,allow_nan=False))
            return 0
        if args.command=="urban-preview":
            from pe_urban import read_preview_revision, stage
            result = stage(workspace,output,dry_run=args.dry_run,style_name=args.style,seed=args.seed,
                           density=args.density,height=args.height,diversity=args.max_repeat,
                           revision=read_preview_revision(args.previous) if args.previous is not None else None,
                           lock=args.lock)
            print(json.dumps(result,indent=2,allow_nan=False))
            return 0
        if args.command=="urban-field-stage":
            from pe_urban_field import stage
            print(json.dumps(stage(workspace,output,dry_run=args.dry_run),indent=2,allow_nan=False))
            return 0
        if args.command in ("prototype-patch","terrain-patch","construction-patch","integrated-patch","urban-field-patch"):
            from pe_prototype_patch import execute
            print(json.dumps(execute(args.package,args.target,workspace/"game",args.action,args.approval,
                                     terrain=args.command=="terrain-patch",
                                     road=args.command=="construction-patch",
                                     integrated=args.command=="integrated-patch",
                                     urban=args.command=="urban-field-patch",
                                     approved_target=args.approved_target),indent=2))
            return 0
        if args.command in pe_road_cli.COMMANDS:
            result = pe_road_cli.run(args,workspace,output)
            print(json.dumps(result,indent=None if args.command=="roads-export" else 2,allow_nan=False))
            return 0
        if args.command=="build":
            counts=build(workspace,output,lambda label:print(label,flush=True))
            print(json.dumps(counts,indent=2))
            print(output)
            return 0
        if args.command in {"assets-build", "assets", "asset", "asset-mates", "styles", "asset-correct"}:
            from pe_asset_registry import (adjacent_modules, build_registry, catalogue_path, inspect_profile,
                                           open_registry, save_correction, search_assets, style_reports)
            if args.command == "assets-build":
                result = build_registry(workspace, output)
            else:
                path = catalogue_path(workspace, output)
                if args.command == "asset-correct":
                    sockets = json.loads(args.sockets) if args.sockets is not None else None
                    save_correction(path, output, args.key, args.category, args.subtype, sockets, args.note)
                with closing(open_registry(path, output)) as registry:
                    if args.command == "assets":
                        result = search_assets(registry, args.term, args.category, args.subtype, args.plot,
                                               args.road_width, args.heading, args.span, args.style,
                                               args.limit, args.include_rejected, args.terrain_extent,
                                               args.max_relief)
                    elif args.command == "styles":
                        result = style_reports(registry, args.key)
                    elif args.command == "asset-mates":
                        result = adjacent_modules(registry,args.key,args.end,args.limit)
                    else:
                        result = inspect_profile(registry, args.key)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 0
        with closing(open_index(output)) as db:
            if args.command=="validate":
                checks=verify(db)
                print(json.dumps(checks,indent=2))
                return int(not all(check["passed"] for check in checks.values()))
            if args.command=="regions":
                rows=db.execute("SELECT z.code,z.region,z.minx,z.miny,z.maxx,z.maxy,r.* FROM zone z "
                                "JOIN region_summary r ON r.zone_id=z.id ORDER BY z.region,z.id")
                print(json.dumps([dict(row) for row in rows],indent=2))
                return 0
            from pe_world_view import WorldWindow, object_details
            if args.command=="object":
                row=object_details(db,args.id)
                if row is None:
                    parser.error(f"placement ID {args.id} is not indexed")
                print(json.dumps(row,indent=2))
                return 0
            import tkinter as tk
            root=tk.Tk()
            try:
                root.report_callback_exception=lambda exc,value,traceback: sys.excepthook(exc,value,traceback)
                window=WorldWindow(root,db,workspace,output)
                if args.urban_smoke:
                    editor = window.show_urban()
                    if editor is None:
                        raise ValueError("urban preview could not open")
                    editor.smoke()
                    print("City generation preview smoke passed")
                elif args.construction_smoke:
                    editor = window.show_construction()
                    if editor is None:
                        raise ValueError("physical road preview could not open")
                    editor.smoke()
                    print("Road construction preview smoke passed")
                elif args.terrain_smoke:
                    editor = window.show_terrain()
                    if editor is None:
                        raise ValueError("terrain preview could not open")
                    editor.smoke()
                    print("Terrain preview smoke passed")
                elif args.prototype_smoke:
                    editor = window.show_prototype()
                    if editor is None:
                        raise ValueError("prototype preview could not open")
                    editor.smoke()
                    print("Prototype preview smoke passed")
                elif args.road_smoke:
                    editor = window.show_roads()
                    if editor is None:
                        raise ValueError("road editor requires a current road database")
                    editor.smoke()
                    print("Road reconstruction editor smoke passed")
                elif args.asset_smoke:
                    browser = window.show_assets()
                    if browser is None:
                        raise ValueError("asset browser requires a current catalogue")
                    browser.smoke()
                    print("Asset browser smoke passed")
                elif args.smoke:
                    smoke(root,window)
                    print("Viewer smoke passed")
                else:
                    root.mainloop()
            finally:
                if root.winfo_exists():
                    root.destroy()
            return 0
    except (OSError,ValueError,sqlite3.Error) as error:
        print(f"World Inspector: {error}",file=sys.stderr)
        return 1


def smoke(root,window):
    from types import SimpleNamespace
    root.update()
    window.world_view()
    window.redraw()
    assert len(window.canvas.find_all())>2
    window.bridge_view()
    window.layers["Radar tiles"].set(True)
    window.layers["Collision coverage"].set(True)
    window.redraw()
    assert window.selected and window.radar_image.width()>1
    assert "arc_bridge" in window.selection.cget("text")
    x,y=window.screen(14790.226563,7977.443848)
    before=window.world(x,y)
    window.zoom(x,y,1.3)
    assert all(abs(a-b)<1e-6 for a,b in zip(before,window.world(x,y)))
    event=SimpleNamespace(x=200,y=170)
    old=window.cx
    window.press(event)
    moved=SimpleNamespace(x=240,y=180)
    window.pan(moved)
    window.release(moved)
    assert window.cx<old
    window.search.insert(0,"ap_tower")
    window.find()
    assert window.search_ids
    window.region_view(next(key for key in window.regions if "Vice City" in key))
    window.redraw()
    assert "Vice City" in window.selection.cget("text")


if __name__=="__main__":
    raise SystemExit(main())

