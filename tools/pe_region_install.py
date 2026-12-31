"""Install or undo a staged region (terrain, then water) in the working copy.

install: applies the staged terrain, packages the water on top of it and applies that.
rollback: undoes the water, then the terrain. A region without "water" in its settings has terrain only. Only the newest region can be rolled back.
The game must be closed. Run pe_region_release.py and pe_region_check.py first.
"""
from argparse import ArgumentParser
from pathlib import Path
import json
import shutil
import subprocess
import sys

from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
TARGET = str(game_folder(ROOT))


def run(*args):
    done = subprocess.run([sys.executable, "-B", *args], cwd=ROOT, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{' '.join(args[:2])} failed; stopping\n{done.stdout[-1500:]}{done.stderr[-1500:]}")
    return done.stdout


def package(folder, name):
    return json.loads((folder/name).read_text())["package"]


def trial(action, path, label):
    if action == "apply":
        run("tools/pe_construction_trial.py", "rehearse", "--package", path, "--target", TARGET)
    run("tools/pe_construction_trial.py", action, "--package", path, "--target", TARGET, "--approved-target", TARGET, "--approval", Path(path).name)
    print(action, label, "done; every file verified", flush=True)  # the trial ends with the check of all files, and fails if one differs


def main(action, region, if_staged=False):
    if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    folder = ROOT/"analysis/regions"/region
    water = bool(json.loads((ROOT/"config/regions.json").read_text("utf-8")).get(region, {}).get("water"))  # tile releases have no region settings
    if action == "install" and if_staged and not (folder/"staged.json").exists():
        print("nothing staged for", region, "- nothing to install")
        return
    if action == "install":
        shutil.copy(ROOT/"analysis/working_copy_sha256_baseline.json", folder/"baseline_before_install.json")
        trial("apply", package(folder, "staged.json"), "terrain")
        if water:
            run("tools/pe_water_release.py", region)
            trial("apply", package(folder, "water_staged.json"), "water")
        (folder/"installed.json").write_text(json.dumps(dict(package=Path(package(folder, "staged.json")).name)))  # the region stands: traffic may use it
    else:
        (folder/"installed.json").unlink(missing_ok=True)
        if water:
            trial("rollback", package(folder, "water_staged.json"), "water")
        trial("rollback", package(folder, "staged.json"), "terrain")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "rollback"))
    parser.add_argument("region")
    parser.add_argument("--if-staged", action="store_true", help="pass over a step that had nothing to change")
    args = parser.parse_args()
    main(args.action, args.region, args.if_staged)
