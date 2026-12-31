"""Correct an installed region only where it changed: pe_patch.py <region> roads|city|grass ... [--remove name,x,y] [--install]

The owner's rule of 2026-12-31: no rollback and no full reinstall for an error or conflict. This makes the asked layers anew in memory,
as they would be made on the state before each of them, compares them with what those layers installed, and puts only the
differences into a small release <region>-fix<n> on top of the current game. Without --install it only says what would change.

1. Correct the settings and run the steps that make the layer (build_region.py <region> roads, or city), as always.
2. pe_patch.py <region> roads            what differs. Nothing differs right after an install; anything else is a fault of this tool.
3. pe_patch.py <region> roads --install  puts it into the game; then pe_paths.py install, and the maps.

A tile that a later layer has changed too is a conflict: name that layer as well (roads city). It never overwrites it in silence.
"""
from argparse import ArgumentParser
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from types import MappingProxyType
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
import pe_history
import pe_tile_release as tiles_in
import pe_world_formats as fmt
from pe_original import whole
from pe_prototype_formats import img
from pe_prototype_patch import verified_package
from pe_world_build import digest

ORDER = "roads", "city", "grass"


class Conflict(ValueError):
    """Something later has changed the same piece."""


def release_name(region, layer):
    from build_region import names
    n = names(region)
    return {"roads": n["roads"], "city": n["city"], "grass": n["high"]+"-grass"}[layer]


def kept(checksum):
    """A state of the game that is still kept beside its release."""
    path = pe_history.package(checksum, ROOT)
    if path:
        return verified_package(path)
    raise SystemExit(f"The state {checksum[:12]} is no longer kept: this layer can't be compared")


def files_of(package):
    return package.manifest["coverage"]["regions"]["files"]


def places(paths):
    """{(type, number within the type): path}. A release gives its files new names but keeps the order within each type and adds
    new ones at its end, so this place stays the same in all later states."""
    out, count = {}, {}
    for p in sorted(paths):
        t = Path(p).suffix
        out[t, count.setdefault(t, 0)] = p
        count[t] += 1
    return out


def content(path, raw):
    """A file in its parts: {name: bytes} of an archive, with collision records one by one; other files are one part."""
    if not path.endswith(".img"):
        return {"": raw}
    out = {}
    for name, data in tiles_in.members(raw).items():
        if name.endswith(".col"):
            out.update({("*.col", n): r for n, r in tiles_in.records(data)})  # by model, not by file: pe_fewer_collisions.py regroups the files
        else:
            out[name] = data.rstrip(b"\0")
    return out


def merge(path, old, new, now):
    """The bytes of a file now, with the parts that differ between old and new put in. Returns (bytes or None, names of the parts)."""
    if old == new:
        return None, []
    a, b, c = (content(path, v) for v in (old, new, now))
    differ = [k for k in {**a, **b} if a.get(k) != b.get(k)]
    if not differ:
        return None, []
    later = [k for k in differ if c.get(k) != a.get(k) and c.get(k) != b.get(k)]
    if later:
        raise Conflict(f"{path}: changed by a later layer too: {[k if isinstance(k, str) else k[1] for k in later][:5]}")
    if not path.endswith(".img"):
        return new, [path]
    rows, fresh = [], tiles_in.members(new)
    ours = {k[1]: b.get(k) for k in differ if not isinstance(k, str)}
    whole, placed = {k for k in differ if isinstance(k, str)}, set()
    current = tiles_in.members(now)
    for name, data in current.items():
        if name.endswith(".col"):
            have = dict(tiles_in.records(data))
            if have.keys() & ours.keys():
                data = b"".join(r for n, r in ((n, ours.get(n, r)) for n, r in have.items()) if r is not None)
                placed |= have.keys() & ours.keys()
                if not data:
                    continue
        elif name in whole:
            if name not in fresh:
                continue
            data = fresh[name]
        rows.append((name, data))
    rows += [(n, fresh[n]) for n in fresh if n not in current and n in whole]
    more = [r for n, r in ours.items() if r is not None and n not in placed]  # shapes of new models: into the last collision file, or one of their own
    if more:
        last = next((i for i in range(len(rows)-1, -1, -1) if rows[i][0].endswith(".col")), None)
        if last is None:
            rows.append((next(n for n in fresh if n.endswith(".col")), b"".join(more)))
        else:
            rows[last] = rows[last][0], b"".join([*(r for _, r in tiles_in.records(rows[last][1])), *more])
    return img(rows), sorted({k if isinstance(k, str) else k[1] for k in differ})


def own_numbers(before, after):
    """The model numbers a layer brought into the game: they are its own again when it is made anew."""
    old = places(files_of(before))
    return {r[2] for k, p in places(files_of(after)).items() if k[0] == ".ide" and k not in old for r in fmt.ide(after.payloads[p], lambda *a: None)}


def with_own(free, mine):
    """free_numbers of pe_road_cut.py, which passes over every number in the game, with the layer's own numbers free."""
    return lambda root, low, high: iter(sorted({*free(root, low, high), *(i for i in mine if low <= i <= high)}))


def made(region, layer, before, mine=frozenset()):
    """What a layer would publish on the state `before`: the arguments its own step hands to pe_tile_release.stage."""
    import pe_road_cut as cut
    caught, name = {}, release_name(region, layer)
    def stage(root, title, models, extra=None, record=None, loaded=None, unlisted=(), lists=None):
        caught.update(models=models, extra=extra or {}, record=record or {}, unlisted=sorted(unlisted), lists=lists or {})
        return Path("in-memory-only")
    was, numbers = (tiles_in.stage, tiles_in.parent_of), cut.free_numbers
    cut.free_numbers = with_own(numbers, mine)
    tiles_in.stage, tiles_in.parent_of = stage, lambda root: ({}, before)
    try:
        if layer == "roads":
            cut.stage(ROOT, name, cut.build(ROOT, name))
        elif layer == "city":
            import pe_region_complete as complete
            wear, complete.cut.wear = complete.cut.wear, lambda *a, **k: caught.update(wear=(a, k))
            try:
                complete.stage(ROOT, name)
            finally:
                complete.cut.wear = wear
        else:
            import pe_road_grass as grass
            grass.main(name.removesuffix("-grass"), True)
    finally:
        tiles_in.stage, tiles_in.parent_of = was
        cut.free_numbers = numbers
    return caught


def state(before, after, name, caught):
    """The files the layer's release would have now: {place: bytes}."""
    where, groups, out = tiles_in.installed_tiles(before, alone=caught["models"]), {}, {}
    for n, m in caught["models"].items():
        groups.setdefault(where[n]["archive"], {})[n] = m
    old, new = places(files_of(before)), places(files_of(after))
    for at, path in old.items():
        raw = before.payloads[path]
        out[at] = tiles_in.swap(raw, groups[path]) if path in groups else caught["lists"].get(path, raw)
    for (t, n), key in places(caught["extra"]).items():
        out[t, n+sum(k[0] == t for k in old)] = caught["extra"][key]
    if set(out) != set(new):
        raise SystemExit(f"{name} would now have other files than installed ({sorted(set(out) ^ set(new))}): this needs more than a patch")
    return out


def onto(package, fresh):
    """A state with the corrections of the layers before it."""
    stood = {k: p for k, p in places(files_of(package)).items() if k in fresh}
    put = {p: merge(p, *fresh[k], package.payloads[p])[0] or package.payloads[p] for k, p in stood.items()}
    return replace(package, payloads=MappingProxyType({**package.payloads, **put}))


def differences(package, new):
    """{place: (bytes installed, bytes corrected)} of a layer, and the names of the parts."""
    out, parts = {}, []
    for k, path in places(files_of(package)).items():
        names = merge(path, package.payloads[path], new[k], package.payloads[path])[1]
        if names:
            out[k], parts = (package.payloads[path], new[k]), parts+names
    return out, parts


def work(region, layers):
    """(current state, {file: new bytes}, what the city's step leaves for later regions).

    Each layer is made on the corrected layers before it, so the last one holds all corrections. Only that one is put on the game:
    what a layer after it changed as well is a conflict."""
    pointer, top = tiles_in.parent_of(ROOT)
    fresh, worn = {}, None
    for layer in [v for v in ORDER if v in layers]:
        name = release_name(region, layer)
        if name not in top.manifest["coverage"]["regions"]["built"]:
            raise SystemExit(f"{name} is not installed: use its own install step")
        book = json.loads((ROOT/"analysis/regions"/name/"staged.json").read_text("utf-8"))
        after, before = kept(book["manifest"]), onto(kept(book["parent"]), fresh)
        caught = made(region, layer, before, own_numbers(before, after)) or dict(models={}, extra={}, lists={})
        worn = caught.get("wear", worn)
        fresh, parts = differences(after, state(before, after, name, caught))
        print(f"{layer}: {len(parts)} parts differ from the installed ones", parts[:12])
    now = onto(top, fresh)
    return (pointer, top), {p: v for p, v in now.payloads.items() if v != top.payloads[p]}, worn


def taken_away(top, changed, spots):
    """The placement lists without single objects: spots [(name, x, y)]. Each has to stand there once, in one of our own lists."""
    from pe_make_way import without
    for name, x, y in spots:
        hits = [(p, new, rows) for p in files_of(top) if p.endswith(".ipl") for new, rows in [without(changed.get(p, top.payloads[p]), [(name, x, y)])] if rows]
        if len(hits) != 1:
            raise SystemExit(f"{name} at {x}, {y} stands in {len(hits)} lists; nothing changed")
        path, new, rows = hits[0]
        changed[path] = new
        print("taken away:", ", ".join(f"{r[1]} at {float(r[3]):.0f}, {float(r[4]):.0f}, {float(r[5]):.0f}" for r in rows))
    return changed


def main(region, layers, staging, spots=()):
    loaded, changed, worn = work(region, layers)
    changed = taken_away(loaded[1], changed, spots)
    if not changed:
        print("PASS nothing differs from the game")
        return 0
    print(len(changed), "of", len(files_of(loaded[1])), "files get other content")
    if not staging:
        return 0
    built, n = loaded[1].manifest["coverage"]["regions"]["built"], 1
    while f"{region}-fix{n}" in built:
        n += 1
    name = f"{region}-fix{n}"
    package = tiles_in.stage(ROOT, name, {}, None, dict(title="Correction", layers=list(layers), files={p: digest(v)[:12] for p, v in changed.items()}), loaded, lists=changed)
    if worn:  # the ground this region leaves for later ones
        import pe_road_cut as cut
        cut.wear(*worn[0], **worn[1])
    print("staged", name, package.name[:12], flush=True)
    return 0 if step("pe_region_install.py", "install", name) else 1


def step(tool, *args):
    """Run one of the other tools; whether it went well."""
    import subprocess
    out = subprocess.run([sys.executable, "-B", str(ROOT/"tools"/tool), *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(tool, *args, "ok" if out.returncode == 0 else "FAILED", (out.stdout+out.stderr).strip().splitlines()[-1:], flush=True)
    return out.returncode == 0


def install(region, layers, spots):
    """The whole patch: the engine's own limits back (a release is only packed on them), pack and install the differences, our limits again."""
    if "gta_sa.exe" in __import__("subprocess").run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    step("pe_engine_limits.py", "restore")
    try:
        failed = main(region, layers, True, spots)
    finally:
        limits = step("pe_engine_limits.py", "install")  # whatever happened: without them the game stops while loading
    return failed or not limits


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("region")
    parser.add_argument("layers", nargs="*", help="roads, city, grass")
    parser.add_argument("--remove", action="append", default=[], metavar="name,x,y", help="take away one object that stands there")
    parser.add_argument("--stage", action="store_true", help="old name of --install")
    parser.add_argument("--install", action="store_true", help="pack the differences and put them into the game")
    args = parser.parse_args()
    if set(args.layers)-set(ORDER) or not args.layers and not args.remove:
        parser.error("name layers (roads, city, grass) or objects to remove")
    spots = [(n, float(x), float(y)) for n, x, y in (v.split(",") for v in args.remove)]
    whole(ROOT)
    raise SystemExit(install(args.region, args.layers, spots) if args.install or args.stage else main(args.region, args.layers, False, spots))
