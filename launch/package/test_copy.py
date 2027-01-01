"""Makes the separate test copy of the original game: test_copy.py <new folder>

It takes the unchanged originals out of root/ (and pe_originals) as real copies, never links, and checks each by SHA-256. root/ is only read.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools"))
from pe_original import digest, listed, sources  # noqa: E402

if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve()
    if target.exists():
        raise SystemExit(f"{target} exists already")
    names, (have, missing) = listed(ROOT), sources(ROOT)
    if missing:
        raise SystemExit(f"No original of {missing[:5]}")

    def copy(name):
        path = target/name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(have[name], path)
        return digest(path) == names[name][1]
    with ThreadPoolExecutor(4) as pool:
        good = list(pool.map(copy, names))
    print(sum(good), "of", len(good), "files copied and checked")
