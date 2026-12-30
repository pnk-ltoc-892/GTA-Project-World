"""Replace single ground tiles in the installed release, and add new models beside them, as one reversible release.

A release holds a full copy of every project file, so a tile is swapped inside the copied archive.
It keeps its model number, name, place and draw distance; only its shape and textures change.
Only stages a package; pe_region_install.py rehearses, applies and rolls back.
"""
from io import BytesIO
from pathlib import Path
from struct import unpack_from

import pe_world_formats as fmt
from pe_landmass_atlas import write
from pe_prototype_formats import img
from pe_road_approach import active_package
from pe_stock_junction_release import publish
from pe_world_build import digest, encoded, load


def members(data):
    return {name: data[start:start+size] for _, name, start, size in fmt.img_directory(BytesIO(data), len(data))}


def records(raw):
    """Collision records of one .col file in order: [(model name, bytes)]."""
    return [(name, raw[at:at+8+unpack_from("<I", raw, at+4)[0]]) for name, _, _, at, _ in fmt.col(raw)]


def swap(data, models):
    """The archive with new models: {tile name: dict(dff, lod_dff, col)}. Everything else keeps its bytes and order.

    A model may bring only what changes: a trimmed copy has no lod_dff, new surface types only a col.
    """
    entries, left = [], {(n, k) for n in models for k in ("dff", "lod_dff", "col") if k in models[n]}
    for name, raw in members(data).items():
        stem = name[:-4]
        if name.endswith(".dff"):
            near, key = (stem, "dff") if stem in models else (stem[3:], "lod_dff")
            if near in models and key in models[near] and (key == "dff" or stem.startswith("lod")):
                raw = models[near][key]
                left.discard((near, key))
        elif name.endswith(".col"):
            rows = records(raw)
            fresh = {n for n, _ in rows if "col" in models.get(n, ())}
            if fresh:
                for n, old in rows:
                    if n in fresh:
                        new = models[n]["col"]
                        if records(new)[0][0] != n or old[30:32] != new[30:32]:
                            raise ValueError(f"Collision of {n} has another name or model number")
                        left.discard((n, "col"))
                raw = b"".join(models[n]["col"] if n in fresh else old for n, old in rows)
        entries.append((name, raw))
    if left:
        raise ValueError(f"Tiles are not complete in this archive: {sorted(left)[:4]}")
    return img(entries)


def parent_of(root):
    analysis = root/"analysis"
    pointer = load(analysis/"active_construction_receipt.json")
    return pointer, active_package(root, analysis/"phase9c_construction_batch", pointer["manifest_sha256"])


def installed_tiles(parent, box=None, alone=()):
    """Where each installed region tile is: {name: dict(archive, id, origin, lod_id)}; box limits the origins.

    alone: names of models without a distant copy that are wanted too, such as copies of original trees."""
    paths = parent.manifest["coverage"]["regions"]["files"]
    tiles = {}
    for path in paths:
        if path.endswith(".ipl"):
            rows = list(fmt.ipl(parent.payloads[path], lambda *a: None))
            for r in rows:
                x, y, _ = r.position
                if r.lod < 0 and r.authored_name in alone:
                    tiles[r.authored_name] = dict(id=r.model, origin=r.position, ipl=path)
                elif r.lod >= 0 and (not box or box[0] <= x <= box[2] and box[1] <= y <= box[3]):
                    tiles[r.authored_name] = dict(id=r.model, lod_id=rows[r.lod].model, lod=rows[r.lod].authored_name, origin=r.position, ipl=path)
    for path in paths:
        if path.endswith(".img"):
            data = parent.payloads[path]
            for _, name, _, _ in fmt.img_directory(BytesIO(data), len(data)):
                if name.endswith(".dff") and name[:-4] in tiles:
                    tiles[name[:-4]]["archive"] = path
    return tiles


def stage(root, name, models, extra=None, record=None, loaded=None, unlisted=(), lists=None):
    """models: tiles to replace. lists: new bytes for placement lists of earlier releases. extra: new files {"r.img", "r.ide", "r.ipl"}. record: notes kept in the release."""
    pointer, parent = loaded or parent_of(root)
    if name in parent.manifest["coverage"]["regions"]["built"]:
        raise ValueError("Already installed; roll it back before staging it again")
    where = installed_tiles(parent, alone=models)
    groups = {}
    for n, m in models.items():
        groups.setdefault(where[n]["archive"], {})[n] = m
    swapped = {path: swap(parent.payloads[path], group) for path, group in groups.items()} | (lists or {})
    extra = extra or {}
    revision = digest(encoded([parent.checksum, name, {p: digest(v) for p, v in swapped.items()}, {p: digest(v) for p, v in extra.items()}, *([sorted(unlisted)] if unlisted else [])]))
    folder = root/"analysis/regions"/name
    record = dict(record or {}, replaced_tiles=sorted(models))
    package = publish(root, parent, pointer, folder/"release"/revision[:12], revision, [], {}, set(), "tiles", swapped=swapped, regional=extra, unlisted=unlisted, built={name: record})
    write(folder/"staged.json", encoded(dict(package=package.relative_to(root).as_posix(), manifest=package.name, parent=parent.checksum, **record)))
    return package
