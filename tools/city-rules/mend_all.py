"""Close the small holes of all finished regions, and give blank road textures a stand-in, as one small release: mend_all.py settings | look | install

settings  Reads the holes that gap_survey.py found (kept regions only, locked pieces left out by pe_mend_ground.py) into the part 19-mended-ground.
look      Makes the plates in memory and names what stays open (pe_mend_ground.py). Nothing is written to the game.
install   Installs the plates and textures. The game must be closed.
Works on the finished map only: after houses and parks, which close some holes themselves.
"""
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
PART, IDS, STREETS = "19-mended-ground", [121000, 121399], [120870, 120879]
BLANK = [5400, -900, 8300, 2300]  # Jackalope city: 32 original street models without their texture (NR20)
ROUND, MOST = 12, 9000.


def together(boxes):
    """Boxes that touch become one, so that no hole is closed twice."""
    out = []
    for b in boxes:
        while (hit := next((o for o in out if o[0] <= b[2] and b[0] <= o[2] and o[1] <= b[3] and b[1] <= o[3]), None)):
            out.remove(hit)
            b = [min(b[0], hit[0]), min(b[1], hit[1]), max(b[2], hit[2]), max(b[3], hit[3])]
        out.append(b)
    return out


def settings():
    import pe_map_regions as regions
    gone = {int(k) for k, v in regions.choice().items() if v == "remove"}
    holes = [h for h in json.loads((ROOT/"data/region-plans/gaps.json").read_text("utf-8"))["holes"] if h["size"] < MOST and regions.region_at(*h["at"]) not in gone]
    boxes = together([[h["box"][0]-ROUND, h["box"][1]-ROUND, h["box"][2]+ROUND, h["box"][3]+ROUND] for h in holes])
    inside = [b for b in boxes if BLANK[0] <= b[0] and b[2] <= BLANK[2] and BLANK[1] <= b[1] and b[3] <= BLANK[3]]
    file = ROOT/f"config/region_settings/{PART}.json"
    old = json.loads(file.read_text("utf-8"))["highways"][PART+"-highways"]["mend"] if file.exists() else {}
    mend = dict(box=BLANK, also=[b for b in boxes if b not in inside], leave=old.get("leave", []))
    area = dict(title="Mended ground: streets", plan=[], box=[0, 0, 1, 1], add={}, leads={}, stem="mendst", model_ids=STREETS, network=PART+"-highways", looks={}, light={}, meets=True)
    net = dict(title="Mended ground", lines={}, looks={}, light={}, trim=dict(parts={}), interchanges=[], ground=[], streets=PART, stem="mendgr", model_ids=IDS, mend=mend)
    file.write_text(json.dumps(dict(road_areas={PART: area}, highways={PART+"-highways": net}, region_builds={}, paths=dict(areas=[])), indent=1)+"\n", "utf-8", newline="\n")
    print(len(holes), "holes in", len(boxes), "places")


def step(*args):
    print("--", *args, flush=True)
    return subprocess.run([sys.executable, "-B", str(ROOT/args[0]), *args[1:]], cwd=ROOT).returncode == 0


def no_roads():
    """This part has no roads of its own and trims nothing; pe_road_cut.py still asks for both files."""
    import pickle
    folder = ROOT/f"analysis/regions/{PART}-highways"
    folder.mkdir(parents=True, exist_ok=True)
    area = json.loads((ROOT/f"config/region_settings/{PART}.json").read_text("utf-8"))["highways"][PART+"-highways"]
    for name, empty in (("highway.pickle", dict(area=area, faces=[], lines={})), ("trim.pickle", [])):
        if not (folder/name).exists():
            (folder/name).write_bytes(pickle.dumps(empty, 4))


def stage():
    """Pack plates and copies with other textures as one release. No road is cut, so pe_road_cut.py's own way, which wants a road plan, is not needed."""
    sys.path.insert(0, str(ROOT/"tools"))
    import pe_road_cut as cut
    import pe_tile_release as release
    no_roads()
    loaded = release.parent_of(ROOT)
    built, extra, unlisted, further = cut.network(ROOT, PART+"-highways", loaded[1].payloads)
    record = dict(title="Mended ground", roads=0, model_ids=[built[0]["id"], built[-1]["lod_id"]])
    package = release.stage(ROOT, PART, {}, {k.removeprefix("h"): v for k, v in extra.items()}, record, loaded, unlisted, further)
    print("staged", package.name[:12], len(built), "models", built[0]["id"], "to", built[-1]["lod_id"], ";", len(unlisted), "original lists replaced,", len(further), "lists of earlier releases")


def install():
    if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    good = step("tools/pe_engine_limits.py", "restore")
    try:
        good = good and step("tools/city-rules/mend_all.py", "stage") and step("tools/pe_region_install.py", "install", PART)
    finally:
        limits = step("tools/pe_engine_limits.py", "install")
    return good and limits


if __name__ == "__main__":
    raise SystemExit(0 if dict(settings=settings, stage=stage, look=lambda: step("tools/pe_mend_ground.py", PART), install=install)[sys.argv[1]]() in (None, True) else 1)
