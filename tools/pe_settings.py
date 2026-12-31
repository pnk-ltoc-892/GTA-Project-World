"""Build settings of every region: settings(root, "road_areas" | "highways" | "region_builds" | "paths").

The finished regions stand in config/<name>.json. A new region has one file of its own, config/region_settings/<region>.json, with a part
for each of these names, so regions built side by side never change the same file.
"""
from pathlib import Path
import json
import time


def whole(path):
    """The file's contents; waits a moment if another region's build is just writing it."""
    for _ in range(20):
        try:
            return json.loads(path.read_text("utf-8"))
        except json.JSONDecodeError:
            time.sleep(.1)
    return json.loads(path.read_text("utf-8"))


def settings(root, name):
    root = Path(root)
    out = json.loads((root/f"config/{name}.json").read_text("utf-8"))
    for path in sorted((root/"config/region_settings").glob("*.json")):
        more = whole(path).get(name)
        if not more:
            continue
        if name == "paths":
            out["areas"] += more["areas"]
            continue
        twice = out.keys() & more.keys()
        if twice:
            raise ValueError(f"{path.name} names {sorted(twice)} again, already in the {name} settings")
        out.update(more)
    return out


def traffic_areas(root, also=None):
    """The areas that get traffic points: the finished ones, and of the regions with a file of their own only those that stand in the game.
    also: a region that is tried before it is installed."""
    root = Path(root)
    done = {r["area"] for r in json.loads((root/"config/paths.json").read_text("utf-8"))["areas"]}
    return [r for r in settings(root, "paths")["areas"] if r["area"] in done or r["area"] == also or (root/"analysis/regions"/r["area"]/"installed.json").exists()]


def save(root, name, entry, value):
    """Write one entry back into the file that holds it."""
    root = Path(root)
    for path in [root/f"config/{name}.json", *sorted((root/"config/region_settings").glob("*.json"))]:
        data = json.loads(path.read_text("utf-8"))
        part = data if path.stem == name else data.get(name, {})
        if entry in part:
            part[entry] = value
            path.write_text(json.dumps(data, indent=1, ensure_ascii=False)+"\n", "utf-8", newline="\n")
            return path
    raise KeyError(f"No {name} settings named {entry}")
