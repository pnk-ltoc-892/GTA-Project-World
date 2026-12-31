"""Apply or restore the approved prototype package on a verified working copy."""
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from types import MappingProxyType
import json
import os
import re

from pe_world_formats import img_directory
from pe_world_index import redirected
from pe_where import game as game_folder
from pe_history import need

FILES = {"data/gta.dat",*(f"data/pe_phase6/corridor.{suffix}"
                         for suffix in ("img","ide","ipl"))}
LEGACY_FILES = FILES | {"data/pe_phase6/corridor.col"}
TERRAIN_FILES = {"data/gta.dat",*(f"data/pe_phase7/terrain.{suffix}"
                                for suffix in ("img","ide","ipl"))}
ROAD_FILES = {"data/gta.dat",*(f"data/pe_phase8/road.{suffix}"
                              for suffix in ("img","ide","ipl"))}
MODULAR_ROAD_FILES = {"data/gta.dat","data/pe_phase8/road.ipl"}
INTEGRATED_ROOT = "data/pe_anne_argal_trial"
INTEGRATED_FILES = {"data/gta.dat",*(f"{INTEGRATED_ROOT}/{name}" for name in
                    ("corridor.ipl","terrain.img","terrain.ide","road.img","road.ide"))}
URBAN_ROOT = "data/pe_cm03_trial"
URBAN_FILES = {"data/gta.dat",f"{URBAN_ROOT}/block.ipl"}
WATER = "data/water.dat"  # the one other installed file a construction release may replace
SCHEMAS = {
    1: (LEGACY_FILES, "data/pe_phase6", ".pe_phase6_journal.json"),
    2: (FILES, "data/pe_phase6", ".pe_phase6_journal.json"),
    3: (TERRAIN_FILES, "data/pe_phase7", ".pe_phase7_journal.json"),
    4: (ROAD_FILES, "data/pe_phase8", ".pe_phase8_journal.json"),
    5: (MODULAR_ROAD_FILES, "data/pe_phase8", ".pe_phase8_journal.json"),
    6: (INTEGRATED_FILES, INTEGRATED_ROOT, ".pe_anne_argal_trial_journal.json"),
    7: (URBAN_FILES, URBAN_ROOT, ".pe_cm03_trial_journal.json"),
}


def digest(data):
    return sha256(data).hexdigest()


def walk_file(root,relative):
    parts = relative.split("/")
    if any(not name or name in (".","..") or "\\" in name or ":" in name for name in parts):
        raise ValueError("invalid package path")
    current = root
    for name in parts:
        current = current/name
        if current.is_symlink() or (current.exists() and redirected(current)):
            raise ValueError(f"redirected path: {relative}")
    if current.exists() and (not current.is_file() or current.stat().st_nlink!=1):
        raise ValueError(f"expected regular unaliased file: {relative}")
    return current


@dataclass(frozen=True)
class VerifiedPackage:
    path: Path
    manifest: dict
    checksum: str
    payloads: MappingProxyType
    backup: bytes
    baseline: bytes
    backups: MappingProxyType


def package_layout(manifest):
    if manifest["schema"]!=8:
        return SCHEMAS.get(manifest["schema"])
    revision = manifest.get("world_revision","")
    if not re.fullmatch("[0-9a-f]{64}",revision):
        raise ValueError("Invalid construction revision")
    directory = "data/pew_"+revision[:12]
    paths = {r["path"] for r in manifest["files"]}
    added = paths-{"data/gta.dat",WATER}
    if ("data/gta.dat" not in paths or not added or any(not re.fullmatch(
            directory+r"/(?:batch[0-9]{5}\.(?:img|ide)|place[0-9]{5}\.ipl)",p) for p in added)):
        raise ValueError("Construction patch has unexpected resource paths")
    return paths,directory,".pe_world_"+revision[:12]+"_journal.json"


def verified_package(path):
    directory = need(Path(path).absolute())  # an older release comes back from analysis/history
    if not directory.is_dir() or redirected(directory):
        raise ValueError("expected regular package directory")
    path = directory.resolve()
    raw = walk_file(path,"manifest.json").read_bytes()
    result = json.loads(raw)
    files = result["files"]
    schema = package_layout(result)
    if schema is None or {r["path"] for r in files}!=schema[0] or len(files)!=len(schema[0]):
        raise ValueError("unexpected prototype manifest files or schema")
    payloads = {}
    backups = {}
    for row in files:
        relative = row["path"]
        payload = walk_file(path,"payload/"+relative).read_bytes()
        if len(payload)!=row["bytes"] or digest(payload)!=row["after"]:
            raise ValueError(f"payload checksum differs: {relative}")
        payloads[relative] = payload
        if relative in ("data/gta.dat",WATER):
            backups[relative] = walk_file(path,"backup/"+relative).read_bytes()
            if digest(backups[relative])!=row["before"]:
                raise ValueError("source manifest backup checksum differs")
        elif row["before"] is not None:
            raise ValueError("prototype archive and assets must use new paths")
    baseline = None
    for filename,checksum in result["evidence"].items():
        evidence = walk_file(path,filename).read_bytes()
        if digest(evidence)!=checksum:
            raise ValueError(f"evidence checksum differs: {filename}")
        if filename=="baseline.json":
            baseline = evidence
    if baseline is None:
        raise ValueError("package lacks verified baseline evidence")
    return VerifiedPackage(path,result,digest(raw),MappingProxyType(payloads),backups["data/gta.dat"],baseline,
                           MappingProxyType(backups))


def package(path):
    checked = verified_package(path)
    return checked.path,checked.manifest,checked.checksum


def target_root(target, original):
    raw = Path(target).absolute()
    if not raw.is_dir() or redirected(raw):
        raise ValueError("working copy must be a regular directory")
    root = raw.resolve()
    original = Path(original).resolve()
    if root.is_relative_to(original) or original.is_relative_to(root):
        raise ValueError("prototype mutation requires a distinct working copy")
    walk_file(root,"data/gta.dat")
    return root


def state(root,files):
    current = {}
    for item in files:
        relative = item["path"]
        path = walk_file(root,relative)
        if path.exists():
            with path.open("rb") as f:
                checksum = file_digest(f,"sha256").hexdigest()
        else:
            checksum = None
        if checksum==item["before"]:
            current[relative] = "original"
        elif checksum==item["after"]:
            current[relative] = "prototype"
        else:
            raise ValueError(f"working copy file differs from both known states: {relative}")
    return current


def check_parent_resources(root,baseline):
    parent = baseline.get("parent_release")
    if not parent:
        return
    revision = parent["revision"]
    if not re.fullmatch("[0-9a-f]{64}",revision) or not parent["resources"]:
        raise ValueError("Invalid cumulative parent release")
    for name,expected in parent["resources"].items():
        if not re.fullmatch("data/pew_"+revision[:12]+r"/(?:batch[0-9]{5}\.(?:img|ide)|place[0-9]{5}\.ipl)",name):
            raise ValueError("Invalid cumulative parent resource")
        with walk_file(root,name).open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=expected:
                raise ValueError(f"Cumulative parent resource changed: {name}")


def check_dependencies(root,baseline,schema=2):
    baseline = json.loads(baseline)
    check_parent_resources(root,baseline)
    for item in baseline["dependencies"]:
        relative = item["path"]
        if not relative.lower().startswith("game/"):
            raise ValueError("dependency outside game namespace")
        path = walk_file(root,relative[5:])
        _,member_index,member,_,_ = item["source"]
        with path.open("rb") as f:
            if member is None:
                payload = f.read()
            else:
                directory = list(img_directory(f,path.stat().st_size))
                if member_index is None or not 0<=member_index<len(directory):
                    raise ValueError(f"missing archive member slot in {relative}")
                _,identified,start,size = directory[member_index]
                if identified!=member or size!=item["bytes"]:
                    raise ValueError(f"working copy has different archive entry: {relative} / {member}")
                f.seek(start)
                payload = f.read(size)
        if digest(payload)!=item["sha256"]:
            raise ValueError(f"working copy dependency checksum differs: {relative} / {member}")
    for relative,expected in baseline.get("engine",{}).get("source_checksums",{}).items():
        with walk_file(root,relative).open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=expected:
                raise ValueError(f"working copy engine input differs: {relative}")
    if schema in (3, 4, 5, 6, 7, 8):
        expected = {p for p in FILES if p!="data/gta.dat"}
        if schema in (7,8):
            expected |= INTEGRATED_FILES-{"data/gta.dat"}
        if schema==8:
            expected |= URBAN_FILES-{"data/gta.dat"}
        if set(baseline.get("checksums",{}))!=expected:
            raise ValueError("package lacks exact prerequisite resource dependencies")
        for relative,checksum in baseline["checksums"].items():
            with walk_file(root,relative).open("rb") as f:
                if file_digest(f,"sha256").hexdigest()!=checksum:
                    label = "prerequisite" if schema==7 else "Phase 6"
                    raise ValueError(f"working copy has different {label} files: {relative}")


@contextmanager
def locked(root,original):
    analysis = Path(original).resolve().parent/"analysis"
    if not analysis.is_dir() or redirected(analysis):
        raise ValueError("transaction lock requires a real workspace analysis directory")
    identity = digest(str(root).casefold().encode("utf-8"))
    path = walk_file(analysis,f".pe6-lock-{identity}")
    with path.open("a+b") as lock:
        if lock.tell()==0:
            lock.write(b"\0")
            lock.flush()
        lock.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def atomic_write(path,data,new=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=path.parent,prefix=".pe6-",delete=False) as f:
        temporary = Path(f.name)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        if new:
            if os.name=="nt":
                temporary.rename(path)
            else:
                os.link(temporary,path)
        else:
            temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def execute(stage_path,target,original,action="dry-run",approval=None,*,terrain=False,road=False,
            integrated=False,urban=False,construction=False,approved_target=None):
    checked = verified_package(stage_path)
    stage,manifest,checksum = checked.path,checked.manifest,checked.checksum
    schema = manifest["schema"]
    if (terrain,road,integrated,urban,construction)!=(schema==3,schema in (4,5),schema==6,schema==7,schema==8):
        raise ValueError("Patch command and package phase do not match")
    _,directory_name,journal_name = package_layout(manifest)
    root = target_root(target,original)
    if stage.is_relative_to(root) or root.is_relative_to(stage):
        raise ValueError("stage and working copy must be separate directories")
    files = manifest["files"]
    if action=="dry-run":
        current = state(root,files)
        check_dependencies(root,checked.baseline,schema)
        return {"dry_run":True,"manifest_sha256":checksum,"files":current}
    if action not in ("apply","rollback") or checksum!=approval:
        raise ValueError("apply or rollback requires the explicitly approved manifest SHA-256")
    if approved_target is None or target_root(approved_target,original)!=root:
        raise ValueError("apply or rollback requires the explicitly approved target copy")
    with locked(root,original):
        current = state(root,files)
        journal_path = walk_file(root,journal_name)
        journal = json.loads(journal_path.read_bytes()) if journal_path.exists() else None
        if journal and journal["manifest"]!=checksum:
            raise ValueError("working copy has a different prototype journal")
        if journal and journal.get("target",str(root))!=str(root):
            raise ValueError("working copy journal belongs to a different target copy")
        if not journal and "prototype" in current.values():
            raise ValueError("existing prototype files do not belong to this transaction")
        if action=="apply":
            ws_root = Path(original).resolve().parent
            if construction and root == (game_folder(ws_root)).resolve():
                baseline_file = ws_root / "analysis/working_copy_sha256_baseline.json"
                if baseline_file.is_file():
                    from pe_baseline_verify import verify_working_copy_baseline
                    verify_working_copy_baseline(ws_root, root, baseline_file)
            check_dependencies(root,checked.baseline,schema)
            if not journal:
                journal = {"manifest":checksum,"target":str(root),
                           "directory_existed":(root/directory_name).exists()}
                atomic_write(journal_path,json.dumps(journal,sort_keys=True).encode("ascii"),new=True)
            for item in files:
                relative = item["path"]
                if relative!="data/gta.dat" and current[relative]=="original":
                    target_file = walk_file(root,relative)
                    current_hash = digest(target_file.read_bytes()) if target_file.exists() else None
                    if current_hash!=item["before"]:
                        raise ValueError(f"working copy changed during apply: {relative}")
                    atomic_write(target_file,checked.payloads[relative],new=item["before"] is None)
            ready = state(root,files)
            if (ready["data/gta.dat"]!=current["data/gta.dat"] or
                    any(value!="prototype" for name,value in ready.items() if name!="data/gta.dat")):
                raise ValueError("working copy changed before publishing registration")
            if ready["data/gta.dat"]=="original":
                atomic_write(walk_file(root,"data/gta.dat"),checked.payloads["data/gta.dat"])
            status = state(root,files)
            if set(status.values())!={"prototype"}:
                raise ValueError("prototype apply verification did not match staged hashes")
        else:
            if journal:
                check_parent_resources(root,json.loads(checked.baseline))
                # Deactivate registration before removing package-created assets.
                for item in sorted(files,key=lambda f:f["path"]!="data/gta.dat"):
                    relative = item["path"]
                    if current[relative]=="prototype":
                        path = walk_file(root,relative)
                        if digest(path.read_bytes())!=item["after"]:
                            raise ValueError(f"refuse rollback after external change: {relative}")
                        if item["before"] is None:
                            path.unlink()
                        else:
                            atomic_write(path,checked.backups[relative])
                directory = root/directory_name
                if not journal["directory_existed"] and directory.is_dir() and not any(directory.iterdir()):
                    directory.rmdir()
            status = state(root,files)
            if set(status.values())!={"original"}:
                raise ValueError("rollback verification did not match original hashes")
            if journal:
                journal_path.unlink()
        return {"action":action,"manifest_sha256":checksum,"files":status}
