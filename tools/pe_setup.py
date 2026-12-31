"""Make a fresh clone ready to work: pe_setup.py [work pack.zip] [--index]

Checks the Python version and that root/ holds Version 1 of the game, unpacks the work pack into analysis/ and data/ (never over a file
that is there), and says what is missing. It never changes the game.
--index makes the world index (analysis/project_eagle_world.sqlite), which most tools read. It needs the original game in game/ for that:
fills it from root/ (11 GB), builds the index (3 minutes) and empties game/ again if it was empty before.
"""
from pathlib import Path
from zipfile import ZipFile
import subprocess
import sys

import pe_original
import pe_v1
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
INDEX = "analysis/project_eagle_world.sqlite"
NEEDED = "analysis/active_construction_receipt.json", "analysis/working_copy_sha256_baseline.json", "analysis/history/index.json.zst", "data/city-rules/curves.json"


def unpack(pack, root):
    """Returns how many files were written and how many were there already."""
    root, wrote, there = Path(root).resolve(), 0, 0
    with ZipFile(pack) as z:
        for item in z.infolist():
            target = (root/item.filename).resolve()
            if target.relative_to(root).parts[0] not in pe_v1.WORK:
                raise ValueError(f"This is not a work pack: {item.filename}")
            if item.is_dir():
                continue
            if target.exists():
                there += 1
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(item))
            wrote += 1
    return wrote, there


def index(root):
    game, was_empty = Path(root)/"game", not (Path(root)/"game/gta_sa.exe").exists()
    print(pe_original.fill(root), "files put into game/", flush=True)
    subprocess.run([sys.executable, "-B", "tools/world_inspector.py", "build"], cwd=root, check=True, stdout=subprocess.DEVNULL)
    if was_empty:
        print(pe_original.empty(root)[0], "files taken out of", game.name)


def main(pack, with_index):
    good = True
    def say(ok, text):
        nonlocal good
        good &= ok
        print("ok     " if ok else "MISSING", text, flush=True)
    say(sys.version_info >= (3, 14), f"Python 3.14 or later (this is {sys.version.split()[0]})")
    if pack:
        print("work pack: %d files written, %d were there" % unpack(pack, ROOT))
    if (game_folder(ROOT)/"gta_sa.exe").is_file():
        changed, missing, _ = pe_v1.check(ROOT)
        say(not missing, f"the game in root/: {len(changed)} files differ from Version 1, {len(missing)} missing {missing[:3]}")
    else:
        say(False, "the game: unpack Version 1 into root/, so that root/gta_sa.exe exists (root/README.md)")
    for name in NEEDED:
        say((ROOT/name).is_file(), f"{name} (from the work pack)")
    if with_index and good and not (ROOT/INDEX).is_file():
        index(ROOT)
    say((ROOT/INDEX).is_file(), f"{INDEX} (pe_setup.py --index)")
    print("Ready" if good else "Not ready yet")
    return 0 if good else 1


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--index"]
    if len(args) > 1 or args[:1] in (["-h"], ["--help"]):
        raise SystemExit(__doc__)
    raise SystemExit(main(args[0] if args else None, "--index" in sys.argv))
