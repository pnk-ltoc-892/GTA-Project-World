"""Inventory Project Eagle from read-only file handles. Requires Python 3.12+."""
import argparse
import csv
import hashlib
import json
import math
import re
import struct
from collections import Counter, defaultdict
from pathlib import Path

MANIFESTS = (
    "game/data/default.dat", "game/data/gta.dat",
    "game/data/gta_quick.dat", "game/data/gta4.dat",
)
DIRECTIVE = re.compile(r"^(IMG|IMGLIST|IDE|IPL|COLFILE|TEXDICTION|MODELFILE|HIERFILE|SPLASH)\s+(.+)$", re.I)
SECTOR = 2048
IMG_ENTRY = struct.Struct("<IHH24s")
NODE = re.compile(r"(?:^|/)nodes(\d+)\.dat$", re.I)
RADAR = re.compile(r"(?:^|/)radar(\d+)\.txd$", re.I)
MAP_EXTENSIONS = set(".ide .ipl .img .dff .txd .col .dat .zon .bmp .pegg .pewg .ard .rrr .scm .sc .ifp .gxt .fxt .cs .cleo .lua .asi .off .ini .cfg".split())
FIELDS = """scope path member extension role observed_manifest_refs archive_index byte_offset
streaming_sectors archive_sectors stored_bytes signature_hex layout payload_status
inst_count cars_count min_x max_x min_y max_y min_z max_z""".split()


def inventory_files(workspace):
    game = workspace / "game"
    if not game.is_dir() or game.is_symlink():
        raise SystemExit("Expected a real game directory")
    for directory, folders, names in game.walk(follow_symlinks=False):
        for name in sorted(folders + names, key=str.casefold):
            item = directory / name
            if getattr(item.lstat(), "st_file_attributes", 0) & 0x400 or item.is_symlink():
                raise ValueError(f"Manual review required for reparse point {item}")
        for name in names:
            item = directory / name
            stat = item.stat()
            yield {"path": item.relative_to(workspace).as_posix(), "extension": item.suffix.lower(),
                   "bytes": stat.st_size, "mtime_ns": stat.st_mtime_ns}


def inventory_manifests(workspace, names):
    directives = []
    historical = defaultdict(list)
    for index, manifest in enumerate(MANIFESTS):
        for line_no, raw in enumerate((workspace / manifest).read_text(encoding="latin-1").splitlines(), 1):
            line = raw.strip()
            commented = line.startswith("#")
            match = DIRECTIVE.fullmatch(line.lstrip("#").strip())
            if not match:
                continue
            command, argument = match.groups()
            command = command.upper()
            requested = argument.split("#", 1)[0].strip()
            if command == "COLFILE":
                fields = requested.split(maxsplit=1)
                requested = fields[-1]
            key = "game/" + requested.replace("\\", "/")
            target = names.get(key.casefold())
            directives.append(dict(manifest=manifest, line=line_no, command=command, argument=argument,
                                   target=target, requested=key, commented=commented,
                                   manifest_observed_in_log=index < 2))
            if index < 2 and not commented and target:
                historical[target].append(f"{manifest}:{line_no}")
    return directives, historical


def read_at(handle, offset, length):
    handle.seek(offset)
    return handle.read(length)


def xyz_bounds(row, points):
    lower = [math.inf] * 3
    upper = [-math.inf] * 3
    for point in points:
        if not all(map(math.isfinite, point)):
            row["payload_status"] = "non-finite INST coordinates"
            continue
        for axis, coordinate in enumerate(point):
            lower[axis] = min(lower[axis], coordinate)
            upper[axis] = max(upper[axis], coordinate)
    if lower[0] < math.inf:
        for axis, minimum, maximum in zip("xyz", lower, upper):
            row[f"min_{axis}"], row[f"max_{axis}"] = minimum, maximum


def sections(text):
    section = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith((";", "//")):
            continue
        token = line.lower()
        if token == "end":
            section = None
        elif section is None and re.fullmatch(r"[a-z][a-z0-9_]*", token):
            section = token
        elif section:
            yield section, line


def text_points(rows, result):
    for data in rows:
        fields = re.split(r"[,\s]+", data)
        if len(fields) != 11:
            result["payload_status"] = "unparsed text INST row"
            continue
        try:
            int(fields[0])
            int(fields[2])
            yield tuple(map(float, fields[3:6]))
        except ValueError:
            result["payload_status"] = "unparsed text INST row"


def inspect_ipl(handle, offset, size, row, header, loose):
    if header[:4] == b"bnry":
        row["layout"] = "bnry"
        if len(header) < 76:
            row["payload_status"] = "short bnry header"
            return
        ints = struct.unpack_from("<18I", header, 4)
        inst, cars = ints[0], ints[4]
        inst_start, cars_start = ints[6], ints[14]
        row.update(inst_count=inst, cars_count=cars)
        if ((inst and not 76 <= inst_start <= size - 40 * inst) or
                (cars and not 76 <= cars_start <= size - 48 * cars)):
            row["payload_status"] = "bnry section outside extent"
            return
        if any(ints[i] for i in (1, 2, 3, 5)):
            row["payload_status"] = "nonzero additional bnry section count"
        records = read_at(handle, offset + inst_start, 40 * inst)
        xyz_bounds(row, (struct.unpack_from("<3f", records, i) for i in range(0, len(records), 40)))
    elif loose and b"\0" not in header:
        row["layout"] = "text"
        counts = Counter()
        rows = []
        for section, data in sections(read_at(handle, offset, size).decode("latin-1")):
            counts[section] += 1
            if section == "inst":
                rows.append(data)
        row.update(inst_count=counts["inst"], cars_count=counts["cars"])
        xyz_bounds(row, text_points(rows, row))
        return counts
    else:
        row["layout"] = "unclassified IPL"


def asset_role(name):
    if NODE.search(name):
        return "navigation tile"
    if "radar" in name.lower():
        return "radar-named resource"
    if name.lower().endswith(".pegg"):
        return "PECore GPS graph"
    if name.lower().endswith(".pewg"):
        return "PECore weather grid"
    return {
        ".img": "archive", ".ipl": "placement", ".ide": "definition", ".txd": "texture dictionary",
        ".dff": "model", ".col": "collision", ".zon": "zone", ".dat": "data", ".rrr": "recording",
        ".asi": "ASI module", ".cleo": "CLEO module", ".cs": "script candidate", ".lua": "script",
        ".off": "disabled-name candidate",
    }.get(Path(name).suffix.lower(), "related resource")


def asset(path, size, refs, member=None):
    name = member if member is not None else path
    extension = Path(name).suffix.lower()
    return dict(scope="img_member" if member is not None else "loose", path=path, member=member,
                extension=extension, role=asset_role(name), stored_bytes=size,
                observed_manifest_refs=";".join(refs))


def scan_img(handle, header, loose, assets, path, refs, size):
    result = dict(path=path, bytes=size, signature_hex=header[:4].hex().upper(),
                  layout="unclassified", directory_count=None, extension_counts={})
    if len(header) < 8 or header[:4] != b"VER2":
        return result
    result["layout"] = loose["layout"] = "VER2"
    count = struct.unpack_from("<I", header, 4)[0]
    table_end = 8 + IMG_ENTRY.size * count
    if table_end > size:
        result["warning"] = "directory extends beyond archive"
        return result
    result["directory_count"] = count
    table = read_at(handle, 8, table_end - 8)
    extension_counts = Counter()
    warnings = Counter()
    nodes, radar = [], []
    fla4_counts = [0] * 5
    fla4_footer_ok = 0
    fla4_ids = []
    name_counts = Counter()
    extents = []
    for index, (sector, streaming, archive, raw) in enumerate(IMG_ENTRY.iter_unpack(table)):
        name = raw.split(b"\0", 1)[0].decode("latin-1")
        offset = sector * SECTOR
        capacity = (archive or streaming) * SECTOR
        row = asset(path, capacity, refs, name)
        name_counts[name.casefold()] += 1
        extension_counts[row["extension"] or "(none)"] += 1
        row.update(archive_index=index, byte_offset=offset, streaming_sectors=streaming, archive_sectors=archive)
        assets.append(row)
        if offset > size or offset + capacity > size:
            row["payload_status"] = "extent outside archive"
        elif capacity and offset < table_end:
            row["payload_status"] = "extent overlaps directory"
        elif not capacity:
            row["payload_status"] = "zero-sector member"
        if "payload_status" in row:
            warnings[row["payload_status"]] += 1
            continue
        extents.append((offset, offset + capacity))
        node_id = NODE.search(name)
        tile = RADAR.search(name)
        if tile:
            radar.append(int(tile[1]))
        if node_id:
            nodes.append(int(node_id[1]))
        length = 76 if row["extension"] == ".ipl" else 28 if node_id else 4
        prefix = read_at(handle, offset, min(capacity, length))
        row["signature_hex"] = prefix[:4].hex().upper()
        if row["extension"] == ".ipl":
            inspect_ipl(handle, offset, capacity, row, prefix, False)
        elif node_id and prefix[:8] == b"\xff\xff\xff\xffFLA4" and len(prefix) == 28:
            row["layout"] = "FLA4"
            fla4_ids.append(int(node_id[1]))
            counts = struct.unpack_from("<5I", prefix, 8)
            fla4_counts = [a + b for a, b in zip(fla4_counts, counts)]
            total, vehicles, pedestrians, links, adjacent = counts
            footer = 28 + 44 * total + 24 * links + (10 * adjacent + 1152 if adjacent else 0)
            if total == vehicles + pedestrians and footer + 4 <= capacity and read_at(handle, offset+footer, 4) == b"EOF\0":
                fla4_footer_ok += 1
            else:
                row["payload_status"] = "unexpected FLA4 extent or counts"
    prior_end = 0
    for start, end in sorted(extents):
        if start < prior_end:
            warnings["member extent overlaps prior member"] += 1
        prior_end = max(prior_end, end)
    result.update(extension_counts=dict(extension_counts), warnings=dict(warnings),
                  duplicate_names={name: n for name, n in name_counts.items() if n > 1})
    for label, indices in (("node_indices", nodes), ("radar_indices", radar)):
        if indices:
            result[label] = dict(total=len(indices), unique=len(set(indices)), min=min(indices),
                                 max=max(indices), contiguous=len(set(indices)) == max(indices)-min(indices)+1)
    if fla4_ids:
        result["fla4"] = dict(tile_count=len(fla4_ids), section_counts=fla4_counts, matching_eof=fla4_footer_ok)
    return result


def build(workspace):
    files = sorted(inventory_files(workspace), key=lambda item: item["path"].casefold())
    path_names = {f["path"].casefold(): f["path"] for f in files}
    if len(path_names) != len(files):
        raise ValueError("Case-insensitive file path collision")
    manifests, refs = inventory_manifests(workspace, path_names)
    archives, assets = [], []
    loose_sections = {}
    loose_signatures = {".img", ".ipl", ".ide", ".zon", ".dff", ".txd", ".col", ".dat", ".pegg", ".pewg", ".ard"}
    for record in files:
        path, extension, size = record["path"], record["extension"], record["bytes"]
        if extension not in MAP_EXTENSIONS and "radar" not in path.lower():
            continue
        row = asset(path, size, refs[path])
        assets.append(row)
        if extension not in loose_signatures:
            continue
        with (workspace / path).open("rb") as handle:
            header = handle.read(76)
            row["signature_hex"] = header[:4].hex().upper()
            if extension == ".img":
                archives.append(scan_img(handle, header, row, assets, path, refs[path], size))
            elif extension == ".ipl":
                counts = inspect_ipl(handle, 0, size, row, header, True)
                if counts:
                    loose_sections[path] = counts
            elif extension in {".ide", ".zon"} and b"\0" not in header:
                loose_sections[path] = Counter(s for s, _ in sections(read_at(handle, 0, size).decode("latin-1")))
    members = [r for r in assets if r["scope"] == "img_member"]
    placement = [r for r in assets if r["extension"] == ".ipl"]
    observed_assets = [r for r in assets if r["observed_manifest_refs"]]
    stats = dict(loose_file_count=len(files), total_loose_bytes=sum(f["bytes"] for f in files),
                 loose_extension_counts=Counter(f["extension"] for f in files),
                 loose_top_directory_counts=Counter(f["path"].split("/")[1] if f["path"].count("/") > 1 else "(root)" for f in files),
                 map_inventory_row_count=len(assets), all_archive_members=len(members),
                 archive_count=len(archives), archive_layout_counts=Counter(a["layout"] for a in archives),
                 archive_member_extensions=Counter(r["extension"] or "(none)" for r in members),
                 observed_archive_count=sum(bool(refs[a["path"]]) for a in archives),
                 observed_archive_members=sum(r["scope"] == "img_member" for r in observed_assets),
                 ipl_layout_counts={scope: Counter(r.get("layout", "") for r in placement if r["scope"] == scope)
                                    for scope in ("loose", "img_member")},
                 observed_ipl_layout_counts=Counter(r.get("layout", "") for r in observed_assets if r["extension"] == ".ipl"),
                 placement_warnings=Counter(r["payload_status"] for r in placement if r.get("payload_status")))
    hashes = {}
    for name in ("game/gta_sa.exe", "game/gta_pe.exe"):
        if name in path_names:
            with (workspace / name).open("rb") as handle:
                hashes[name] = hashlib.file_digest(handle, "sha256").hexdigest()
    return dict(schema_version=1, game_root="game", summary=stats, files=files, manifests=manifests,
                archive_inventory=archives, loose_text_section_counts=loose_sections, sha256=hashes), assets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path(__file__).absolute().parent.parent)
    parser.add_argument("--no-write", action="store_true")
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    result, rows = build(workspace)
    current = sorted(inventory_files(workspace), key=lambda item: item["path"].casefold())
    if current != result["files"]:
        raise SystemExit("Game file paths, sizes or modification times changed during scan")
    if not args.no_write:
        output = workspace / "analysis"
        if output.exists() and (output.is_symlink() or getattr(output.lstat(), "st_file_attributes", 0) & 0x400):
            raise SystemExit("Refusing an analysis directory that redirects writes")
        output.mkdir(exist_ok=True)
        json_path, csv_path = output / "file_inventory.json", output / "map_asset_inventory.csv"
        for path in (json_path, csv_path):
            if path.exists() and (path.is_symlink() or path.stat().st_nlink > 1 or getattr(path.lstat(), "st_file_attributes", 0) & 0x400):
                raise SystemExit(f"Refusing output that redirects writes: {path}")
        with json_path.open("w", encoding="utf-8", newline="\n") as out:
            json.dump(result, out, indent=2, ensure_ascii=False)
            out.write("\n")
        with csv_path.open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.DictWriter(out, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        with json_path.open(encoding="utf-8") as handle:
            assert len(json.load(handle)["files"]) == len(current)
        with csv_path.open(encoding="utf-8-sig", newline="") as handle:
            assert sum(1 for _ in csv.DictReader(handle)) == len(rows)
    print(json.dumps(result["summary"], indent=2))
    print(json.dumps({"archive_warnings": [a for a in result["archive_inventory"]
                     if a.get("warnings") or a.get("duplicate_names") or a.get("warning") or a["layout"] != "VER2"],
          "placement_examples": [r for r in rows if r["extension"] == ".ipl" and (r.get("payload_status") or r.get("layout") == "unclassified IPL")][:20],
          "navigation_and_radar": [a for a in result["archive_inventory"] if "node_indices" in a or "radar_indices" in a]}, indent=2))


if __name__ == "__main__":
    main()

