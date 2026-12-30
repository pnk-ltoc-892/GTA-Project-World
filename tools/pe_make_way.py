"""Take away what earlier regions placed where a new road or highway of this region now runs: pe_make_way.py <region>

Runs once the region's roads and city are installed. pe_object_clear.py says what touches a road or bridge; buildings, trees and
bushes of ours among it are taken off their placement lists in the small release <region>-way. Trees that only stand too close go too.
Originals are never touched. More than MOST buildings means that the road runs through a place that is built: move the road then.
"""
from math import hypot
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]

MOST = 3
PLANTS = {"tree", "bush"}


def unwanted(found):
    """The objects to take away, from the report of pe_object_clear.py."""
    return [f for f in found if f["ours"] and (f["touch"] and f["kind"] in PLANTS | {"building"} or f["near"] and f["kind"] in PLANTS)]


def without(raw, gone):
    """A placement list without the rows of `gone` [(name, x, y)] and of their distant copies. Returns (new bytes, rows taken)."""
    lines = raw.decode("ascii").split("\r\n")
    rows = [k for k, line in enumerate(lines) if line.count(",") >= 10]
    parts = {k: [v.strip() for v in lines[k].split(",")] for k in rows}
    out = set()
    for name, x, y in gone:
        near = [(hypot(float(p[3])-x, float(p[4])-y), k) for k, p in parts.items() if p[1].lower() == name.lower() and k not in out]
        if near and min(near)[0] < 6:
            k = min(near)[1]
            out.add(k)
            if int(parts[k][10]) >= 0:
                out.add(rows[int(parts[k][10])])
    if not out:
        return raw, []
    left = [k for k in rows if k not in out]
    place = {k: n for n, k in enumerate(left)}  # a row names its distant copy by its place among the rows
    for k in left:
        if int(parts[k][10]) >= 0:
            head = lines[k].rsplit(",", 1)[0]
            lines[k] = f"{head}, {place[rows[int(parts[k][10])]]}"
    return "\r\n".join(line for k, line in enumerate(lines) if k not in out).encode("ascii"), [parts[k] for k in sorted(out)]


def main(region):
    from pe_tile_release import parent_of, stage
    areas = [region+"-highways", region]
    subprocess.run([sys.executable, "-B", str(ROOT/"tools/pe_object_clear.py"), *areas], stdout=subprocess.DEVNULL)
    todo = unwanted(json.loads((ROOT/"analysis/regions"/areas[0]/"object_clear.json").read_text("utf-8"))["found"])
    folder = ROOT/"analysis/regions"/f"{region}-way"
    (folder/"staged.json").unlink(missing_ok=True)
    if not todo:
        print("nothing stands in the way")
        return True
    buildings = [f["name"] for f in todo if f["kind"] == "building"]
    if len(buildings) > MOST:
        print("FAIL", len(buildings), "buildings stand in the way, move the road:", buildings)
        return False
    loaded, lists, taken = parent_of(ROOT), {}, []
    for path in loaded[1].manifest["coverage"]["regions"]["files"]:
        if path.endswith(".ipl"):
            new, rows = without(loaded[1].payloads[path], [(f["name"], *f["at"][:2]) for f in todo if f["ours"] in path])
            if rows:
                lists[path], taken = new, taken+rows
    package = stage(ROOT, f"{region}-way", {}, None, dict(title="Objects taken off new roads", taken=[[p[1], *map(float, p[3:6])] for p in taken]), loaded, lists=lists)
    for book in (ROOT/"analysis/regions").glob("*-city/city.json"):  # what is known to stand there
        city = json.loads(book.read_text("utf-8"))
        kept = [o for o in city.get("objects", []) if not any(o["name"].lower() == p[1].lower() and hypot(o["at"][0]-float(p[3]), o["at"][1]-float(p[4])) < .1 for p in taken)]
        if len(kept) < len(city.get("objects", [])):
            book.write_text(json.dumps(dict(city, objects=kept)), "utf-8")
    print("PASS" if len(taken) >= len(todo) else "FAIL", "staged", package.name[:12], len(todo), "objects in the way,", len(taken), "rows taken:", ", ".join(sorted({p[1] for p in taken})))
    return len(taken) >= len(todo)


if __name__ == "__main__":
    raise SystemExit(0 if main(sys.argv[1]) else 1)
