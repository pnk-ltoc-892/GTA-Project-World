"""Prepare and rehearse a construction batch on the recorded CM03 trial baseline."""
from argparse import ArgumentParser
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil

from pe_landmass_atlas import write
from pe_prototype_patch import execute, verified_package, walk_file
from pe_world_build import digest, encoded, file_hash, load, stage_directory
from pe_world_build_export import registration
from pe_world_formats import img_directory
from pe_where import game as game_folder, recorded


def prepare(workspace, target):
    a = workspace/"analysis"
    folder = a/"phase9c_construction_batch"
    receipt = load(folder/"stage_receipt.json")
    manifest = a/receipt["manifest_path"]
    if file_hash(manifest)!=receipt["manifest_sha256"]:
        raise ValueError("Changed construction export")
    world = load(manifest)
    if world["coverage"]["inventory_sha256"]!=file_hash(a/"construction_inventory.json"):
        raise ValueError("Construction scope has changed")
    pilot_ref = load(a/"phase9_cm03_field_apply_receipt.json")["applied"]["manifest_sha256"]
    pilot = verified_package(a/"urban_cm03_trial"/pilot_ref)
    before = pilot.payloads["data/gta.dat"]
    if pilot.checksum!=pilot_ref or walk_file(target,"data/gta.dat").read_bytes()!=before:
        raise ValueError("Expected the exact existing Cottonmouth and Anne–Argal registration")
    payload = {}
    for item in world["files"]:
        path = item["path"]
        data = walk_file(manifest.parent,"payload/"+path).read_bytes()
        if digest(data)!=item["after"]:
            raise ValueError("Construction payload checksum changed")
        if path!="data/gta.dat":
            payload[path] = data
    payload["data/gta.dat"] = registration(before,payload)
    prior = json.loads(pilot.baseline)
    checks = {**prior["checksums"],**{r["path"]:r["after"] for r in pilot.manifest["files"] if r["before"] is None}}
    new_ids = set(world["model_ids"].values())
    for path,h in checks.items():
        f = walk_file(target,path)
        if file_hash(f)!=h:
            raise ValueError("An installed pilot resource differs from its approved baseline")
        if path.endswith(".ide"):
            from pe_world_formats import ide
            errors = []
            ids = {row[2] for row in ide(f.read_bytes(),lambda *v:errors.append(v))}
            if errors or ids & new_ids:
                raise ValueError("Pilot model conflicts with the construction ID allocation")
    baseline = encoded(dict(engine=prior["engine"],dependencies=world["dependencies"],checksums=checks,
                            source_export=receipt["manifest_sha256"],parent_pilot=pilot_ref))
    rows = [dict(path=p,after=digest(b),bytes=len(b),before=digest(before) if p=="data/gta.dat" else None)
            for p,b in sorted(payload.items())]
    raw = encoded(dict(schema=8,world_revision=world["revision"],files=rows,coverage=world["coverage"],
                       evidence={"baseline.json":digest(baseline)}))
    path = stage_directory(workspace,folder/"trial_packages"/digest(raw))
    bundle = {"baseline.json":baseline,"manifest.json":raw,"backup/data/gta.dat":before,
              **{"payload/"+p:b for p,b in payload.items()}}
    if path.exists():
        if any(walk_file(path,k).read_bytes()!=v for k,v in bundle.items()):
            raise ValueError("Existing trial stage is inconsistent")
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=path.parent) as tmp:
            scratch = Path(tmp)/"bundle"
            for k,v in bundle.items():
                file = scratch/k
                file.parent.mkdir(parents=True,exist_ok=True)
                file.write_bytes(v)
            scratch.rename(path)
    execute(path,target,workspace/"game",construction=True)
    return path


def rehearse(workspace,package,target):
    verified = verified_package(package)
    baseline = json.loads(verified.baseline)
    relatives = set(baseline["checksums"]) | set(baseline["engine"]["source_checksums"]) | {"data/gta.dat"}
    relatives.update(baseline.get("parent_release",{}).get("resources",{}))
    relatives.update(r["path"] for r in verified.manifest["files"] if r["before"] is not None)
    relatives.update(r["path"][5:] for r in baseline["dependencies"])
    folder = workspace/"analysis/phase9c_construction_batch"
    with TemporaryDirectory(dir=folder) as tmp:
        scratch = Path(tmp)
        for name in relatives:
            dest = scratch/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(walk_file(target,name),dest)
        prefix = [package,scratch,workspace/"game"]
        steps = [execute(*prefix,"dry-run",construction=True)]
        for action in ("apply","apply","rollback","rollback"):
            steps.append(execute(*prefix,action,verified.checksum,approved_target=scratch,construction=True))
        actual = {p.relative_to(scratch).as_posix() for p in scratch.rglob("*") if p.is_file()}
        if actual!=relatives or any(file_hash(scratch/n)!=file_hash(walk_file(target,n)) for n in relatives):
            raise ValueError("Scratch rollback did not restore original file set and bytes")
    result = dict(manifest=verified.checksum,package=package.relative_to(workspace).as_posix(),
                  disposable_dry_run=execute(package,target,workspace/"game",construction=True),
                  scratch_steps=steps,restored_files=len(relatives),gameplay="pending")
    destination = package.parent.parent if baseline.get("parent_release") else folder
    write(destination/"deployment_rehearsal.json",encoded(result))
    return result


def refresh_baseline(workspace,target,package,manifest_sha256,baseline_path=None):
    """Record the installed files again so the next install compares against this release."""
    from pe_baseline_verify import BASELINE_REL, update_working_copy_baseline, verify_working_copy_baseline
    checked = verified_package(package)
    if checked.checksum!=manifest_sha256:
        raise ValueError("Baseline refresh needs the package that was just applied or rolled back")
    path = baseline_path or workspace/BASELINE_REL
    # Only this package's files are hashed again. An unrelated change still fails the check below.
    paths = sorted(r["path"] for r in checked.manifest["files"])
    update_working_copy_baseline(workspace,target,manifest_sha256,paths,path)
    return verify_working_copy_baseline(workspace,target,path)


def observe(workspace,package,target,started):
    """Archive the live run's own loader lines after the game initializes."""
    target = target.resolve()
    if target!=(game_folder(workspace)).resolve():
        raise ValueError("Runtime observations require the designated disposable copy")
    start = datetime.fromisoformat(started)
    if start.tzinfo is None:
        raise ValueError("Specify the verified game process start with a timezone")
    checked = verified_package(package)
    receipt = load(workspace/"analysis/active_construction_receipt.json")
    if receipt["action"]!="apply" or checked.checksum!=receipt["manifest_sha256"]:
        raise ValueError("Game run must match the active installation")
    state = execute(package,target,workspace/"game",construction=True)
    if set(state["files"].values())!={"prototype"}:
        raise ValueError("Game run has an incomplete installation")
    patterns = {"modloader/modloader.log":[],"fastman92limitAdjuster.log":[],"PECore.log":["repainted after world init"]}
    for path in state["files"]:
        if path.endswith((".ide",".ipl")):
            patterns["modloader/modloader.log"].append(path.replace("/","\\"))
        if path.endswith(".img"):
            img = walk_file(target,path)
            with img.open("rb") as handle:
                patterns["fastman92limitAdjuster.log"].extend(name for _,name,_,_ in
                    img_directory(handle,img.stat().st_size) if name.endswith(".col"))
    folder = checked.path.parent.parent/"runtime"
    folder.mkdir(exist_ok=True)
    records = {}
    for log,expected in patterns.items():
        path = walk_file(target,log)
        if path.stat().st_mtime+1<start.timestamp():
            raise ValueError("Stale runtime log: "+log)
        raw = path.read_bytes()
        lines = raw.decode("utf-8",errors="replace").splitlines()
        matches = [(i,line) for i,line in enumerate(lines,1) if any(word in line for word in expected)]
        if not expected or not all(any(word in text for _,text in matches) for word in expected):
            raise ValueError("Waiting for package registrations or world init in "+log)
        records[log] = dict(sha256=digest(raw),matches=matches)
        write(folder/(digest(raw)[:12]+"-"+path.name),raw)
    result = dict(manifest=checked.checksum,target=str(target),started=started,logs=records,
        engine=file_hash(target/"gta_sa.exe"),result="world initialized; route traversal and behaviors pending")
    write(folder/"loader_receipt.json",encoded(result))
    return result


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("prepare","rehearse","dry-run","apply","rollback","observe"))
    parser.add_argument("--package",type=Path)
    parser.add_argument("--target",type=Path,required=True)
    parser.add_argument("--approval")
    parser.add_argument("--approved-target",type=Path)
    parser.add_argument("--started-at",help="Verified game process start in ISO 8601 with timezone")
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    if args.action=="prepare":
        print(prepare(workspace,args.target.resolve()))
    elif not args.package:
        parser.error("Specify the exact reviewed trial package directory")
    elif args.action=="rehearse":
        print(json.dumps(rehearse(workspace,args.package.resolve(),args.target.resolve()),indent=2))
    elif args.action=="observe":
        if not args.started_at:
            parser.error("Runtime observations need --started-at")
        print(json.dumps(observe(workspace,args.package,args.target,args.started_at),indent=2))
    else:
        analysis = workspace/"analysis"
        designated = args.target.resolve()==(game_folder(analysis.parent)).resolve()
        restore = None
        if args.action=="rollback" and designated:
            coverage = verified_package(args.package).manifest["coverage"]
            if coverage["kind"]=="cumulative-construction-batch":
                relative = coverage.get("parent_receipt","phase9c_construction_batch/installation_receipt.json")
                previous = load(walk_file(analysis,relative))
                if (previous["action"]!="apply" or previous["manifest_sha256"]!=coverage["previous"]
                    or (workspace/previous["target"]).resolve()!=args.target.resolve()):
                    raise ValueError("Expected a matching installed-parent receipt before rollback")
                restore = dict(action="apply",manifest_sha256=coverage["previous"],receipt=relative)
        result = execute(args.package,args.target,workspace/"game",args.action,args.approval,
                         approved_target=args.approved_target,construction=True)
        if args.action in ("apply","rollback") and args.target.resolve()==(game_folder(workspace)).resolve():
            from pe_construction_batch import merge_receipt
            analysis = workspace/"analysis"
            coverage = verified_package(args.package).manifest["coverage"]
            receipt = dict(**result,inventory_sha256=coverage["inventory_sha256"],batch=coverage["batch"],
                           target=recorded(workspace,args.target))
            if coverage["kind"]=="cumulative-construction-batch":
                path = args.package.resolve().parent.parent/"installation_receipt.json"
                write(path,encoded(dict(**receipt,coverage=coverage)))
                write(analysis/"active_construction_receipt.json",encoded(restore or dict(
                      action=args.action,manifest_sha256=result["manifest_sha256"],receipt=path.relative_to(analysis).as_posix())))
            else:
                write(analysis/"phase9c_construction_batch/installation_receipt.json",encoded(receipt))
            backlog = load(analysis/"construction_backlog.json")
            merge_receipt(analysis,backlog)
            write(analysis/"construction_backlog.json",encoded(backlog))
            refresh_baseline(workspace,args.target.resolve(),args.package,result["manifest_sha256"])
        print(json.dumps(result,indent=2))
