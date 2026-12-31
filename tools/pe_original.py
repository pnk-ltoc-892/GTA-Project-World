"""The unchanged original game in game/, made from our game: pe_original.py check | fill | empty | keep <file>

Many tools read the original in game/: the traffic file and the pause map are always built from it, and surveys and indexes read it.
It need not lie there all the time. Our game holds every original file unchanged, except a few that we replaced; the
originals of those lie in the game's folder pe_originals. config/original_files.json names every original file with its size and SHA-256.

check   can game/ be made whole? Compares every file by SHA-256. Changes nothing.
fill    writes the files that are missing from game/ (11 GB). Files that are there already are compared, never replaced.
empty   removes the original's files from game/ again, only after "check" has passed. Any other file in game/ stays, such as mods.
keep    saves the original of one more file into pe_originals. Do this before a tool changes a file of the original for the first time.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
import json
import shutil
import sys

from pe_where import game as game_folder

ROOT = Path(__file__).resolve().parents[1]
LIST, KEPT = "config/original_files.json", "pe_originals"


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def listed(root):
    return json.loads((Path(root)/LIST).read_text("utf-8"))


def is_original(path, size, sha):
    return path.is_file() and path.stat().st_size == size and digest(path) == sha


def sources(root):
    """{file: where its original lies in our game}, and the files that are nowhere."""
    ours = game_folder(root)
    def find(row):
        name, (size, sha) = row
        return name, next((p for p in (ours/KEPT/name, ours/name) if is_original(p, size, sha)), None)
    with ThreadPoolExecutor(8) as pool:
        found = dict(pool.map(find, listed(root).items()))
    return {n: p for n, p in found.items() if p}, sorted(n for n, p in found.items() if not p)


def original_file(root, name):
    """One file of the original, wherever it lies: in game/, among the saved ones, or unchanged in our game."""
    size, sha = listed(root)[name]
    ours = game_folder(root)
    for path in (Path(root)/"game"/name, ours/KEPT/name, ours/name):
        if is_original(path, size, sha):
            return path
    raise ValueError(f"The original of {name} is nowhere")


def whole(root):
    """Stops a tool that reads the original all over when game/ is empty."""
    missing = sum(not (Path(root)/"game"/n).is_file() for n in listed(root))
    if missing:
        raise SystemExit(f"{missing} files of the original game are missing in game/. Run: pe_original.py fill (11 GB; afterwards pe_original.py empty)")


def fill(root):
    """Makes game/ whole; returns how many files were written."""
    names, target = listed(root), Path(root)/"game"
    there = {n for n in names if (target/n).exists()}
    with ThreadPoolExecutor(8) as pool:
        wrong = [n for n, good in zip(sorted(there), pool.map(lambda n: is_original(target/n, *names[n]), sorted(there))) if not good]
    if wrong:
        raise ValueError(f"game/ holds other files under names of the original: {wrong[:5]}. Move them away first")
    have, missing = sources(root)
    if missing:
        raise ValueError(f"No original found of {len(missing)} files: {missing[:5]}")
    def copy(name):
        path = target/name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(have[name], path)
        if digest(path) != names[name][1]:
            raise ValueError(f"{name} was not copied whole")
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(copy, sorted(names.keys()-there)))
    return len(names)-len(there)


def empty(root):
    """Removes the original's files from game/; returns how many went and which other files stayed."""
    _, missing = sources(root)
    if missing:
        raise ValueError(f"game/ stays: it holds the only original of {missing[:5]}")
    names, target, gone = listed(root), Path(root)/"game", 0
    for name, (size, sha) in names.items():
        path = target/name
        if is_original(path, size, sha):
            path.unlink()
            gone += 1
    for folder in sorted((p for p in target.rglob("*") if p.is_dir()), reverse=True):
        if not any(folder.iterdir()):
            folder.rmdir()
    return gone, sorted(p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file())


def keep(root, name):
    size, sha = listed(root)[name]
    source, target = game_folder(root)/name, game_folder(root)/KEPT/name
    if is_original(target, size, sha):
        return False
    if not is_original(source, size, sha):
        raise ValueError(f"{name} is changed already; its original is not here")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    return True


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "check":
        have, missing = sources(ROOT)
        print("FAIL" if missing else "PASS", len(have), "original files found,", len(missing), "missing", missing[:10])
        raise SystemExit(1 if missing else 0)
    elif what == "fill":
        print(fill(ROOT), "files written; game/ is whole")
    elif what == "empty":
        gone, stay = empty(ROOT)
        print(gone, "files removed from game/;", len(stay), "other files stay", stay[:8])
    elif what == "keep" and len(sys.argv) == 3:
        print("saved" if keep(ROOT, sys.argv[2]) else "was saved already")
    else:
        raise SystemExit(__doc__)
