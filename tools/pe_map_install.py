"""Put the latest map into the working copy as the game's pause map, or take it out again.

pe_map_install.py [dry-run | install | restore] [--plain] [--no-regions]
    --plain        without the pink marks of what is still to build
    --no-regions   without the marks that tell which regions are ready to test (pe_test_marks.py)
Overwrites only the pictures of the changed tiles inside radar.img; sizes and places stay. The original comes from
game/, which is only read. The game must be closed. The latest map (pe_latest_map.py) is the same picture as in the map
viewer. Run both again after a region was built or the owner marked regions.
"""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import os
import pickle
import subprocess

from pe_baseline_verify import update_working_copy_baseline
from pe_prototype_patch import walk_file
from pe_world_formats import img_directory
from pe_world_radar import radar_texture
from pe_original import original_file
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "S&S/Cdimages/default/radar.img"
SIZE = 32768


def digest(data):
    return sha256(data).hexdigest()


def places(data):
    """{tile number: (start, size)} of the map images in the archive."""
    return {int(name[5:-4]): (start, size) for _, name, start, size in img_directory(BytesIO(data), len(data))
            if name.startswith("radar") and name.endswith(".txd") and name[5:-4].isdigit()}


def patched(data, tiles):
    """The archive with new pictures for some tiles."""
    out, where = bytearray(data), places(data)
    for number, picture in tiles.items():
        start, size = where[number]
        entry = data[start:start+size]
        old = radar_texture(entry)[1]
        at = entry.find(old)
        if len(picture) != SIZE or at < 0 or entry.find(old, at+1) >= 0:
            raise ValueError(f"Map image {number} can't be replaced safely")
        out[start+at:start+at+SIZE] = picture
    return bytes(out)


def differences(a, b):
    """Tiles whose entry differs between two archives. Refuses changes anywhere else."""
    where = places(a)
    if len(a) != len(b) or where != places(b):
        raise ValueError("The archives are laid out differently")
    changed, end = [], 0
    for number, (start, size) in sorted(where.items(), key=lambda q: q[1]):
        if a[end:start] != b[end:start]:
            raise ValueError("Something outside the map images changed")
        if a[start:start+size] != b[start:start+size]:
            changed.append(number)
        end = start+size
    if a[end:] != b[end:]:
        raise ValueError("Something outside the map images changed")
    return sorted(changed)


def pictures(corrected, own):
    """The corrected pause map with the latest map's own images over it."""
    return {**corrected, **own}


def latest_map(active, plain):
    """The latest map's own images. They are drawn on the corrected map, so that has to be installed first."""
    import pe_latest_map as latest
    if not active:
        print("Installing the corrected map only; run pe_latest_map.py and install again to add what stands today")
        return {}
    if not latest.fresh():
        raise SystemExit("The latest map is out of date; run pe_latest_map.py first")
    return latest.tiles(marks=not plain)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="dry-run", choices=("dry-run", "install", "restore"))
    parser.add_argument("--plain", action="store_true")
    parser.add_argument("--no-regions", action="store_true")
    args = parser.parse_args()
    action = args.action
    if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    copy = game_folder(ROOT)
    target, receipt = walk_file(copy, ARCHIVE), ROOT/"analysis/map_correction/receipt.json"
    original, current = original_file(ROOT, ARCHIVE).read_bytes(), target.read_bytes()
    known = json.loads(receipt.read_text()) if receipt.exists() else {}
    ours = known.get("installed")
    if digest(current) not in (digest(original), ours):
        raise SystemExit("The installed map is neither the original nor a build of this tool; nothing changed")
    tiles = pickle.loads((ROOT/"analysis/map_correction/tiles.pickle").read_bytes())
    if action != "restore":
        tiles = pictures(tiles, latest_map(known.get("active"), args.plain))
        if known.get("active") and not args.no_regions:
            import pe_test_marks
            where, before = places(original), dict(tiles)
            tiles.update(pe_test_marks.marked(lambda t: before[t] if t in before else radar_texture(original[where[t][0]:sum(where[t])])[1]))
    wanted = original if action == "restore" else patched(original, tiles)
    changed = differences(original, wanted)
    if action != "restore" and (set(changed) != set(tiles) or any(radar_texture(wanted[s:s+n])[1] != tiles[k] for k, (s, n) in places(wanted).items() if k in tiles)):
        raise SystemExit("The new archive doesn't hold exactly the corrected images; nothing changed")
    if action != "dry-run":
        if action == "install":
            receipt.write_text(json.dumps(dict(archive=ARCHIVE, original=digest(original), installed=digest(wanted), tiles=len(changed), active=True)))
        temporary = target.with_name("radar.img.new")
        temporary.write_bytes(wanted)
        os.replace(temporary, target)
        if target.read_bytes() != wanted:
            raise SystemExit("The written archive differs; run restore")
        active = json.loads((ROOT/"analysis/active_construction_receipt.json").read_text())["manifest_sha256"]
        kept = json.loads(receipt.read_text())
        receipt.write_text(json.dumps(dict(kept, active=action == "install")))  # the map tools read the picture that is installed
        update_working_copy_baseline(ROOT, copy, active, [baseline_name(copy)])
    print(json.dumps(dict(action=action, images_changed=len(changed), sha256=digest(wanted), written=action != "dry-run")))


def baseline_name(copy):
    """The archive's path as the baseline spells it."""
    rows = json.loads((ROOT/"analysis/working_copy_sha256_baseline.json").read_text("utf-8"))["files"]
    return next((r["rel_path"] for r in rows if r["rel_path"].replace("\\", "/").lower() == ARCHIVE.lower()), ARCHIVE)


if __name__ == "__main__":
    main()
