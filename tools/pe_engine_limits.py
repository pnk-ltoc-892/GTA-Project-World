"""Room in the game's engine for everything we place: pe_engine_limits.py check | install | restore

The game keeps every object of the text placement files (IPL) in one list for as long as it runs. When the list is full, the game
stops while loading, inside CFileLoader::LoadObjectInstance (0x005381A5), with one of our place files as the last file.
check counts these objects in the working copy against the limit; install writes our limit into the working copy; restore puts the
original settings back. The original game folder is only read.
check also counts the collision files of all archives: too many stop the game while loading as well (pe_fewer_collisions.py joins them).
"""
from argparse import ArgumentParser
from pathlib import Path
import json
import os
import re
import subprocess
from pe_original import original_file
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
COPY = game_folder(ROOT)
SETTINGS = "fastman92limitAdjuster_GTASA.ini"
ROOM = {"Buildings": 300000,  # objects of all placement files together; 56 bytes each. The original's 100000 held its own 83000
        "Memory available": 900}  # MB the engine counts for streamed models, a cache. Each counted MB takes about 2.4 MB of the 4 GB the game can
                                  # ever have, beside 550 MB for the rest: 2048 stopped the game after 34 places (e06d7363, no crash report), 1400 leads there too
COL_FILES = 2500  # .col files in all archives together. Measured 2026-12-31: 2,528 load, 2,546 stop the game while loading; no setting raises it
SPARE = 20000  # for the placement files that are only loaded near the player


def raised(text, wanted=ROOM):
    """The settings with our limits; every other character stays."""
    for name, most in wanted.items():
        text, n = re.subn(rf"(?m)^({re.escape(name)} = )\d+", rf"\g<1>{most}", text)
        if n != 1:
            raise ValueError(f"{name} stands {n} times in the settings")
    return text


def limit(text, name="Buildings"):
    return int(re.search(rf"(?m)^{re.escape(name)} = (\d+)", text)[1])


def placed(lines):
    """How many objects a text placement file places."""
    count, inside = 0, False
    for line in lines:
        line = line.strip().lower()
        if line in ("inst", "end"):
            inside = line == "inst"
        elif inside and line and line[0] != "#":
            count += 1
    return count


def objects(copy):
    """(objects of the original's files, objects of ours) that the game loads at the start."""
    original = ours = 0
    for name in ("data/default.dat", "data/gta.dat"):
        for line in (copy/name).read_text("latin-1").splitlines():
            line = line.strip()
            if line.upper().startswith("IPL "):
                file = copy/line[4:].strip().replace("\\", "/")
                if file.exists():
                    n = placed(file.read_text("latin-1").splitlines())
                    if "\\pew_" in line.lower():
                        ours += n
                    else:
                        original += n
    return original, ours


def collision_files(copy):
    """How many .col files the archives hold that the game opens at the start."""
    count = 0
    for name in ("data/default.dat", "data/gta.dat"):
        for line in (copy/name).read_text("latin-1").splitlines():
            line = line.strip()
            file = copy/line[4:].strip().replace("\\", "/")
            if line.upper().startswith("IMG ") and file.is_file():
                with file.open("rb") as f:
                    head = f.read(8)
                    if head[:4] == b"VER2":
                        table = f.read(32*int.from_bytes(head[4:], "little"))
                        count += sum(table[i+8:i+32].split(b"\0")[0].lower().endswith(b".col") for i in range(0, len(table)-31, 32))
    return count


def write(data):
    from pe_baseline_verify import update_working_copy_baseline
    if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    target = COPY/SETTINGS
    new = target.with_name(SETTINGS+".new")
    new.write_bytes(data)
    os.replace(new, target)
    active = json.loads((ROOT/"analysis/active_construction_receipt.json").read_text("utf-8"))["manifest_sha256"]
    update_working_copy_baseline(ROOT, COPY, active, [SETTINGS])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="check", choices=("check", "install", "restore"))
    action = parser.parse_args().action
    source, current = original_file(ROOT, SETTINGS).read_bytes(), (COPY/SETTINGS).read_bytes()
    wanted = raised(source.decode("latin-1")).encode("latin-1")
    if action != "check":
        if current not in (source, wanted):
            raise SystemExit("The settings are neither the original's nor ours; nothing changed")
        write(wanted if action == "install" else source)
        current = (COPY/SETTINGS).read_bytes()
    (original, ours), most = objects(COPY), limit(current.decode("latin-1"))
    fits = original+ours+SPARE <= most
    print("PASS" if fits else "FAIL", f"{original+ours} objects stay loaded ({original} original, {ours} ours); room for {most}, {SPARE} of it kept free")
    files = collision_files(COPY)
    print("PASS" if files <= COL_FILES else "FAIL", f"{files} collision files; room for {COL_FILES}"+("" if files <= COL_FILES else ": run pe_fewer_collisions.py install, or the game stops while loading"))
    if (not fits or files > COL_FILES) and action != "restore":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
