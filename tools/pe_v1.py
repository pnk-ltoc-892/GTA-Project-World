"""Version 1 of the game: pe_v1.py check | record | pack <folder>

check   compares the game in root/ with Version 1, file by file (SHA-256, about 10 seconds). Changes nothing.
        "changed" files are normal once something was installed after V1; "missing" ones are not.
record  writes config/v1_files.json anew from the game in root/. Only for a new version that the owner approved.
pack    makes the two downloads for another computer in <folder>: a new one under archive/, or one outside the project:
        project-eagle-v1.zip         the game, to be unpacked into root/. It holds the whole game: keep its link private.
        project-eagle-work-pack.zip  what the tools worked out so far, to be unpacked into the project folder.

config/original_files.json names the files of the original game; config/v1_files.json only what V1 changed, added or took away.
Logs, crash reports, script saves and secrets.local.json belong to no version and are left out everywhere.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import json
import sys

from pe_original import LIST, digest
from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
OURS = "config/v1_files.json"
WORK = "analysis", "data"
NAMES = "project-eagle-v1.zip", "project-eagle-work-pack.zip"
CACHES = "analysis/project_eagle_world.sqlite", "analysis/asset_registry.sqlite"  # pe_setup.py makes the index again


def own(name):
    """False for what the game writes while it runs, and for private files."""
    low = name.lower()
    return not (low.endswith(".log") or low == "secrets.local.json" or low == "readme.md" or low.startswith(("projecteagle_crashes/", "cleo/cleo_saves/")))


def files(folder):
    return {p.relative_to(folder).as_posix().replace("\\", "/"): p for p in Path(folder).rglob("*") if p.is_file()}


def expected(root):
    """{file: [size, sha]} of Version 1."""
    root = Path(root)
    both = {**json.loads((root/LIST).read_text("utf-8")), **json.loads((root/OURS).read_text("utf-8"))}
    return {n: v for n, v in both.items() if v}  # null: V1 takes this file of the original away


def check(root):
    """Returns the files of V1 that are changed, those that are missing, and files that V1 doesn't have."""
    want, have = expected(root), files(game_folder(root))
    def differs(name):
        size, sha = want[name]
        return have[name].stat().st_size != size or digest(have[name]) != sha
    there = sorted(want.keys() & have.keys())
    with ThreadPoolExecutor(8) as pool:
        changed = [n for n, d in zip(there, pool.map(differs, there)) if d]
    return changed, sorted(want.keys()-have.keys()), sorted(n for n in have.keys()-want.keys() if own(n))


def record(root):
    root = Path(root)
    original, have = json.loads((root/LIST).read_text("utf-8")), {n: p for n, p in files(game_folder(root)).items() if own(n)}
    with ThreadPoolExecutor(8) as pool:
        now = dict(pool.map(lambda n: (n, [have[n].stat().st_size, digest(have[n])]), sorted(have)))
    ours = {n: v for n, v in now.items() if original.get(n) != v}
    ours.update(dict.fromkeys(sorted(original.keys()-have.keys())))
    (root/OURS).write_text(json.dumps(ours, indent=0), "utf-8", newline="\n")
    return len(ours), len(now)


def pack(rows, out):
    with ZipFile(out, "w", ZIP_DEFLATED, compresslevel=1) as z:
        for name, path in rows:
            z.write(path, name)
    return out.stat().st_size


def packs(root, folder):
    root, folder = Path(root).resolve(), Path(folder).resolve()
    if folder.is_relative_to(root) and root/"archive" not in folder.parents:  # elsewhere in the project they could end up in Git or in the pack itself
        raise SystemExit("Choose a new folder under archive/, such as archive/v1.1, or one outside the project")
    if old := [n for n in NAMES if (folder/n).exists()]:
        raise SystemExit(f"{folder.name} already holds {', '.join(old)}. Choose a new folder")
    changed, missing, extra = check(root)
    if changed or missing or extra:
        raise SystemExit(f"root/ isn't Version 1: {len(changed)} changed, {len(missing)} missing, {len(extra)} more: {(changed+missing+extra)[:5]}")
    folder.mkdir(parents=True, exist_ok=True)
    ours = files(game_folder(root))
    game = [(n, ours[n]) for n in sorted(expected(root))]
    # Packages lie in analysis/history as well, without repeats; the tools fetch them from there.
    work = [(f"{top}/{n}", p) for top in WORK for n, p in sorted(files(root/top).items())
            if "trial_packages" not in p.parts and f"{top}/{n}" not in CACHES and p.suffix != ".log"]
    with ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(pack, rows, folder/name) for rows, name in zip((game, work), NAMES)]
        return [j.result() for j in jobs]


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "check":
        changed, missing, extra = check(ROOT)
        for word, names in (("changed", changed), ("missing", missing), ("not in V1", extra)):
            print(f"{word}: {len(names)}", *names[:12])
        print("PASS: root/ is Version 1" if not (changed or missing or extra) else "root/ differs from Version 1")
        raise SystemExit(1 if missing else 0)
    elif what == "record":
        print("%d changed or added files recorded, %d files in all" % record(ROOT))
    elif what == "pack" and len(sys.argv) == 3:
        print("V1 %d bytes, work pack %d bytes" % tuple(packs(ROOT, sys.argv[2])))
    else:
        raise SystemExit(__doc__)
