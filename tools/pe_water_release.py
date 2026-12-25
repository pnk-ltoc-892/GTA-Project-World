"""Add a region's missing water rectangles to the installed water file, as a reversible release.

The rectangles come from "water" in config/regions.json. Existing water is left as it is.
Only stages a package; pe_construction_trial.py rehearses, applies and rolls back.
"""
from argparse import ArgumentParser
from pathlib import Path
import json

from pe_landmass_atlas import write
from pe_region_terrain import region_config
from pe_road_approach import active_package
from pe_stock_junction_release import publish
from pe_world_build import digest, encoded, load


def rectangles(data):
    """Bounds (x0, y0, x1, y1) of the axis-aligned four-corner pieces."""
    found = []
    for line in data.decode("ascii").splitlines()[1:]:
        row = [float(v) for v in line.split()]
        if len(row) == 29:
            xs, ys = row[0:28:7], row[1:28:7]
            if len(set(xs)) == len(set(ys)) == 2:
                found.append((min(xs), min(ys), max(xs), max(ys)))
    return found


def extended(data, boxes):
    """The water file with calm sea-level rectangles added at the end."""
    if not data.startswith(b"processed"):
        raise ValueError("Unexpected water file")
    present = rectangles(data)
    lines = []
    for box in boxes:
        x0, y0, x1, y1 = box
        if any(v != int(v) or v % 4 for v in box) or x0 >= x1 or y0 >= y1:
            raise ValueError(f"Water corners must be ordered multiples of 4: {box}")
        if any(x0 < c and a < x1 and y0 < d and b < y1 for a, b, c, d in present):
            raise ValueError(f"Water would be doubled: {box}")
        present.append(tuple(box))
        lines.append("    ".join(f"{x:.1f} {y:.1f} 0.0 0.0 0.0 0.0 0.0" for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)))+"  1")
    return data.rstrip(b"\r\n")+b"\r\n"+"\r\n".join(lines).encode("ascii")+(b"\r\n" if data.endswith(b"\n") else b"")


def stage(root, name):
    analysis = root/"analysis"
    boxes = region_config(root, name)[0]["water"]
    pointer = load(analysis/"active_construction_receipt.json")
    parent = active_package(root, analysis/"phase9c_construction_batch", pointer["manifest_sha256"])
    before = (analysis/"phase6_working_game/data/water.dat").read_bytes()
    after = extended(before, boxes)
    revision = digest(encoded([parent.checksum, name, digest(after)]))
    record = {**parent.manifest["coverage"].get("water_added", {}), name: boxes}
    folder = analysis/"regions"/name
    package = publish(root, parent, pointer, folder/"water"/revision[:12], revision, [], {}, set(), "water", water=(before, after), water_added=record)
    write(folder/"water_staged.json", encoded(dict(package=package.relative_to(root).as_posix(), parent=parent.checksum)))
    print(json.dumps(dict(added=len(boxes), area=sum((c-a)*(d-b) for a, b, c, d in boxes), pieces=len(after.splitlines())-1)))
    return package


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("region")
    print(stage(Path(__file__).resolve().parents[1], parser.parse_args().region))
