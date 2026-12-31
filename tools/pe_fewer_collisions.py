"""Pack our collision shapes into fewer files: pe_fewer_collisions.py look | stage | install

The game stops while loading when its archives hold too many .col files, however small (measured 2026-12-31: 2,528 files load, 2,546 do
not; 120 shapes in one file load, 36 empty files do not). No setting of the limit adjuster covers it. Every part we install brings
one .col file for each few tiles. This joins files whose models stand near each other, archive by archive, as a small release on top:
no shape, model, definition or placement changes. pe_engine_limits.py check counts the files.
"""
from collections import defaultdict
from math import floor
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
import pe_world_formats as fmt  # noqa: E402
from pe_prototype_formats import img  # noqa: E402
from pe_tile_release import members, parent_of, records, stage  # noqa: E402

NEAR, LARGEST = 1500., 2_000_000  # files whose models stand in one square of this size become one, up to this many bytes. The original has files of 5.8 MB


def joined(data, spots, near=NEAR, largest=LARGEST):
    """The archive with fewer .col files. spots: {model: (x, y)}. A joined file keeps the name of its first one."""
    entries, open_ = [], {}
    for name, raw in members(data).items():
        if not name.endswith(".col"):
            entries.append([name, raw])
            continue
        shapes = records(raw)
        raw = b"".join(r for _, r in shapes)  # without the empty rest of the last sector
        at = [spots[n] for n, _ in shapes if n in spots]
        if not at:
            entries.append([name, raw])
            continue
        square = tuple(floor(sum(p[k] for p in at)/len(at)/near) for k in (0, 1))
        home = open_.get(square)
        if home is None or len(home[1])+len(raw) > largest:
            home = open_[square] = [name, b""]
            entries.append(home)
        home[1] += raw
    return img([tuple(e) for e in entries])


def shapes_of(data):
    return sorted(r for name, raw in members(data).items() if name.endswith(".col") for r in records(raw))


def rest_of(data):
    return [(name, raw) for name, raw in members(data).items() if not name.endswith(".col")]


def new_archives(parent):
    """({path: new bytes}, files before, files after) of the archives of our regions."""
    paths = parent.manifest["coverage"]["regions"]["files"]
    spots = {}
    for p in parent.payloads:
        if p.endswith(".ipl"):
            for r in fmt.ipl(parent.payloads[p], lambda *a: None):
                spots.setdefault(r.authored_name.lower(), r.position[:2])
    out, before, after = {}, 0, 0
    count = lambda raw: sum(n.endswith(".col") for n in members(raw))
    for p in paths:
        if p.endswith(".img"):
            old = parent.payloads[p]
            new = joined(old, spots)
            a, b = count(old), count(new)
            before, after = before+a, after+(b if b < a else a)
            if b < a:
                if shapes_of(old) != shapes_of(new) or rest_of(old) != rest_of(new):
                    raise ValueError(f"{p}: something else than the grouping changed")
                out[p] = new
    return out, before, after


def main(action):
    if action == "install":
        if "gta_sa.exe" in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower():
            raise SystemExit("Close the game first")
        step = lambda *a: (print("--", *a, flush=True), subprocess.run([sys.executable, "-B", str(ROOT/a[0]), *a[1:]], cwd=ROOT).returncode == 0)[1]
        name = next_name(parent_of(ROOT)[1])
        good = step("tools/pe_engine_limits.py", "restore")
        try:
            good = good and step("tools/pe_fewer_collisions.py", "stage") and step("tools/pe_region_install.py", "install", name)
        finally:
            limits = step("tools/pe_engine_limits.py", "install")
        return 0 if good and limits else 1
    loaded = parent_of(ROOT)
    out, before, after = new_archives(loaded[1])
    print(before, "collision files of our regions become", after, "in", len(out), "archives; every shape is the same")
    if action == "stage" and out:
        package = stage(ROOT, next_name(loaded[1]), {}, None, dict(title="Collision shapes in fewer files", files=[before, after]), loaded, (), out)
        print("staged", package.name[:12])
    return 0


def next_name(parent):
    built = parent.manifest["coverage"]["regions"]["built"]
    return next(f"fewer-collisions-{n}" for n in range(1, 100) if f"fewer-collisions-{n}" not in built)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
