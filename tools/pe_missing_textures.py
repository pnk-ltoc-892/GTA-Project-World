"""Bring back original models that never draw because their texture dictionary does not exist.

An archive entry holds 23 characters, and some dictionaries of the Anneland maps have longer names, so the maps
were shipped without them: an airport's runway, sea walls, dirt tracks and town squares are solid but invisible.
This stages drawable copies of those models under new numbers, with dictionaries packed from textures the game
already has (config/missing_textures.json names a stand-in where a texture is gone for good). The originals stay in
place and keep supplying the collision. Install with pe_region_install.py install missing-textures.
"""
from collections import defaultdict
from pathlib import Path
from struct import iter_unpack, pack, unpack_from
import json
import re

import pe_world_formats as fmt
from pe_landmass_atlas import write
from pe_prototype_formats import img
from pe_region_surfaces import index
from pe_road_approach import active_package
from pe_stock_junction_release import publish
from pe_world_build import digest, encoded, load

NAME = "missing-textures"
CONTAINERS = {0x10, 0x1a, 0x0f, 8, 7}  # clump, geometry list, geometry, material list, material


def spans(data, start, end):
    while start+12 <= end:
        tag, size, version = unpack_from("<III", data, start)
        yield tag, start, start+12, min(start+12+size, end), version
        start += 12+size


def material_textures(data):
    """Texture names a model asks for."""
    found = set()
    def walk(start, end):
        for tag, _, a, b, _ in spans(data, start, end):
            if tag == 6:
                found.update([data[p:q].split(b"\0")[0].decode("latin-1").lower() for t, _, p, q, _ in spans(data, a, b) if t == 2][:1])
            elif tag in CONTAINERS:
                walk(a, b)
    walk(0, len(data))
    return found-{""}


def textures(data):
    """{texture name: its whole chunk} and the version of a dictionary."""
    found, version = {}, 0
    for tag, _, a, b, version in spans(data, 0, len(data)):
        if tag == 0x16:
            for t, whole, p, q, _ in spans(data, a, b):
                if t == 0x15:
                    first = next((x for k, _, x, _, _ in spans(data, p, q) if k == 1), None)
                    if first and unpack_from("<I", data, first)[0] in (8, 9):
                        found[data[first+8:first+40].split(b"\0")[0].decode("latin-1").lower()] = data[whole:q]
            break
    return found, version


def renamed(chunk, name):
    """The same texture under another name (32 bytes at a fixed place in its first block)."""
    return chunk[:32]+name.encode("latin-1").ljust(32, b"\0")+chunk[64:]


def dictionary(chunks, version):
    body = pack("<IIIHH", 1, 4, version, len(chunks), 2)+b"".join(chunks)+pack("<III", 3, 0, version)
    return pack("<III", 0x16, len(body), version)+body


def shell(data, name, ident):
    """Collision with bounds and nothing solid: the invisible original already supplies the solid part."""
    points = [p for _, geos, _, _ in fmt.dff_clumps(data) for v, g in geos for p in vertices(g, v)]
    low, high = [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]
    center = [(a+b)/2 for a, b in zip(low, high)]
    radius = max(sum((a-b)**2 for a, b in zip(p, center))**.5 for p in points)
    return pack("<4sI22sH10f", b"COL3", 112, name.encode("ascii"), ident & 0xffff, *low, *high, *center, radius)+bytes(48)


def vertices(geometry, version):
    body, flags, faces, count, _, start = fmt.geometry_layout(geometry, version)
    start += (0 if flags & 0x01000000 else 8*faces)+24
    return list(iter_unpack("<3f", body[start:start+12*count]))


def build(root):
    """The archive, definitions and placements of every invisible model of the area."""
    config, db = json.loads((root/"config/missing_textures.json").read_text("utf-8")), index(root)
    def read(path, offset, size):
        with (root/path).open("rb") as handle:
            handle.seek(offset or 0)
            return handle.read(size)
    rows = db.execute("""select p.id,p.model_id,p.is_lod,p.lod_target,lower(b.texture_name),p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,a.path,a.byte_offset,a.stored_bytes
        from placement p join model_binding b on b.id=p.binding_id join asset a on a.id=b.dff_id
        where p.interior=0 and b.txd_id is null and a.path like ? order by p.is_lod,p.id""", (f"%{config['area']}%",)).fetchall()
    draw = {}
    for path in (root/"game/S&S/Cdimages"/config["area"]).glob("*.ide"):
        for line in path.read_text("latin-1").splitlines():
            if m := re.match(r"\s*(\d+)\s*,[^,]+,[^,]+,\s*([\d.]+)\s*,\s*(\d+)\s*$", line):
                draw[int(m[1])] = m[2], m[3]
    models = {ident: read(*where) for _, ident, *_, a, b, c in rows for where in [(a, b, c)]}
    needs = defaultdict(set)
    for _, ident, _, _, stem, *_ in rows:
        needs[stem] |= material_textures(models[ident])
    wanted = set().union(*needs.values())
    wanted |= {config["stand_ins"][n] for n in wanted if n in config["stand_ins"]}
    pool = {}
    for where in db.execute("""select path,byte_offset,stored_bytes from asset where lower(member) like '%.txd'
            order by (path like ?) desc,priority desc,id""", (f"%{config['area']}%",)).fetchall():
        if wanted <= pool.keys():
            break
        try:
            found, version = textures(read(*where))
        except (IndexError, ValueError):
            continue
        for name in found.keys() & wanted:
            pool.setdefault(name, (found[name], version))
    entries, stems, stood = [], {}, set()
    for n, (stem, names) in enumerate(sorted(needs.items())):
        chunks = []
        for name in sorted(names):
            source = name if name in pool else config["stand_ins"].get(name)
            if source not in pool:
                raise ValueError(f"No texture and no stand-in for {name}")
            chunks.append(pool[name][0] if source == name else renamed(pool[source][0], name))
            stood |= {name} if source != name else set()
        stems[stem] = f"pemiss{n:02}"
        entries.append((stems[stem]+".txd", dictionary(chunks, pool[source][1])))
    numbers, ide, shells = {}, [], []
    for _, ident, far, _, stem, *_ in rows:
        if ident not in numbers:
            numbers[ident] = config["first_model"]+len(numbers), f"{'lod' if far else ''}pemiss{len(numbers):03}"
            number, name = numbers[ident]
            if number > config["last_model"]:
                raise ValueError("Out of model numbers")
            ide.append(f"{number}, {name}, {stems[stem]}, {draw[ident][0]}, {draw[ident][1]}")
            entries.append((name+".dff", models[ident]))
            if not far:
                shells.append(shell(models[ident], name, number))
    entries.append(("pemiss.col", b"".join(shells)))
    place = {pid: n for n, (pid, *_) in enumerate(rows)}
    ipl = [f"{numbers[ident][0]}, {numbers[ident][1]}, 0, "+", ".join(f"{v:.6f}" for v in at[:7])+f", {place.get(target, -1) if not far else -1}"
           for _, ident, far, target, _, *at in rows]
    text = lambda head, lines: "\r\n".join([head, *lines, "end", ""]).encode("ascii")
    return {"r.img": img(entries), "r.ide": text("objs", ide), "r.ipl": text("inst", ipl)}, dict(
        title="Models without textures", placements=len(rows), models=len(numbers), dictionaries=len(stems), textures=len(wanted), stand_ins=len(stood),
        model_ids=[config["first_model"], config["first_model"]+len(numbers)-1])


def stage(root):
    analysis = root/"analysis"
    pointer = load(analysis/"active_construction_receipt.json")
    parent = active_package(root, analysis/"phase9c_construction_batch", pointer["manifest_sha256"])
    if NAME in parent.manifest["coverage"].get("regions", {}).get("built", {}):
        raise ValueError("Already installed; roll it back before staging it again")
    files, record = build(root)
    revision = digest(encoded([parent.checksum, NAME, [digest(files[k]) for k in sorted(files)]]))
    folder = analysis/"regions"/NAME
    grown = parent.manifest["coverage"]["regions"]
    package = publish(root, parent, pointer, folder/"release"/revision[:12], revision, [], files, set(), NAME)
    write(folder/"staged.json", encoded(dict(package=package.relative_to(root).as_posix(), manifest=package.name, parent=parent.checksum, **record)))
    print(json.dumps(dict(record, archive_mb=round(len(files["r.img"])/2**20, 1), regions=len(grown["built"]))))
    return package


if __name__ == "__main__":
    print(stage(Path(__file__).resolve().parents[1]))
