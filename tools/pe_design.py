"""The design: where every single thing of a region still to build will stand. pe_design.py [region ...]   (all planned regions when none given)

It reads what build_region.py worked out in its stages "roads" and "city" (analysis/regions/<region>-city/city.json): exactly the
positions the builder follows when the region is installed. Nothing goes into the game. Writes
  data/road-network/viewer/design.json.gz   for the map viewer, which draws it when you zoom into a region
  data/design/<region>.csv                  every object: type, model, x, y, z, turn, block
  data/design/lines.csv                     the course of every road, track, rail and runway still to build
  data/design/<region>.md                   the services, parks and special places, and the blocks that stay open
"""
from collections import Counter, defaultdict
from math import atan2, degrees
from pathlib import Path
import csv
import gzip
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
import pe_house_plots as hp  # noqa: E402
import pe_map_regions as areas  # noqa: E402
STORE, OUT, REGIONS = ROOT/"data/road-network/viewer", ROOT/"data/design", ROOT/"analysis/regions"
GROUND = ("houses", "park", "square", "car park", "open land")
SORTS = ("building", "tree", "bush", "lamp", "street object", "wall or fence", "other")


def turn(q):
    """Degrees round the upright axis."""
    x, y, z, w = q
    return round(degrees(atan2(2*(w*z+x*y), 1-2*(y*y+z*z))) % 360, 1)


def sort_of(o):
    name = o["name"].lower()
    if o["type"] in ("building", "building with ground"):
        return 0
    if o["type"] == "plant":
        return 2 if any(w in name for w in ("bush", "hedge", "fern", "flower", "plant", "grass", "weed")) else 1
    if o["type"] in ("street object", "night light"):
        return 3 if "lamp" in name or "light" in name and "traffic" not in name else 4
    return 5 if o["type"] == "fence or wall" else 6


def rounded(ring):
    return [round(v, 1) for p in ring for v in p[:2]]


def one(region):
    file = REGIONS/f"{region}-city/city.json"
    city = json.loads(file.read_text("utf-8"))
    grounds, filled = {int(k): v for k, v in city.get("grounds", {}).items()}, Counter(l["plot"] for l in city["lots"])
    blocks = []
    for n, (ring, kind) in enumerate(zip(city["plots"], city["kinds"])):
        kind_ = grounds[n]["kind"].replace("slope park", "park") if n in grounds else None
        what = GROUND.index(kind_) if kind_ in GROUND else 0 if filled[n] else 4
        blocks.append([what, kind, rounded(ring)])
    lots, names = [], {}
    service = {tuple(s["lot"]): s["service"] for s in city.get("services", ())}
    for l in city["lots"]:
        plot = hp.Plot(l)
        ways = [rounded(plot.corners(l[k])) for k in ("path", "drive") if l.get(k)]
        fences = [rounded([plot.world(*p) for p in f["ends"]]) for f in l.get("fence") or ()]
        label = service.get((l["city"], l["source"], l["plot"]), "")
        lots.append([rounded(plot.corners()), [rounded(plot.corners(b)) for b in l["boxes"]], ways, fences, label, l["area"]])
    things = []
    for o in city["objects"]:
        k = sort_of(o)
        names.setdefault(o["name"], len(names))
        things.append([k, names[o["name"]], *(round(v, 1) for v in o["at"]), turn(o["quat"]), rounded(o["quad"]) if k == 0 and o.get("quad") else 0])
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT/f"{region}.csv", "w", encoding="utf-8", newline="") as f:
        rows = csv.writer(f)
        rows.writerow(("type", "model", "number", "x", "y", "z", "turn", "block"))
        for o in city["objects"]:
            rows.writerow((o["type"], o["name"], o["model"], *o["at"], turn(o["quat"]), o["plot"]))
    count = Counter(o["type"] for o in city["objects"])
    text = [f"# Design of {region}", "", f"Made by `tools/pe_design.py` from the builder's own result of {time.strftime('%Y-%m-%d %H:%M', time.localtime(file.stat().st_mtime))}. Every object with its position: `data/design/{region}.csv`.", "",
            f"- **Blocks:** {len(blocks)}, of them "+", ".join(f"{n} {GROUND[k]}" for k, n in sorted(Counter(b[0] for b in blocks).items()))+".", f"- **Lots with buildings:** {len(lots)}. **Fences:** {sum(len(l[3]) for l in lots)} pieces.", "- **Objects:** "+", ".join(f"{k} {v}" for k, v in count.most_common())+".", "",
            "## Services and special places", "", "| What | x | y | Model |", "|---|---|---|---|", *(f"| {s['service']} | {s['at'][0]} | {s['at'][1]} | {s['name']} |" for s in sorted(city.get("services", ()), key=lambda s: s["service"])), "",
            "## Parks, squares and car parks", "", "| What | x | y |", "|---|---|---|", *(f"| {v['kind']} | {sum(p[0] for p in city['plots'][k])/len(city['plots'][k]):.0f} | {sum(p[1] for p in city['plots'][k])/len(city['plots'][k]):.0f} |" for k, v in sorted(grounds.items())), "",
            "Still without a place: "+(", ".join(str(m) for m in city.get("missing", ())) or "nothing")+"."]
    (OUT/f"{region}.md").write_text("\n".join(text)+"\n", "utf-8", newline="\n")
    print(region, len(blocks), "blocks,", len(lots), "lots,", len(things), "objects; no place for", city.get("missing"))
    return dict(name=region, made=round(file.stat().st_mtime), blocks=blocks, lots=lots, names=list(names), things=things)


def lines():
    """data/design/lines.csv: the course of every road, track, rail and runway that is still to build (tools/pe_latest_map.py decides which)."""
    file = ROOT/"analysis/latest_map/trim.json"
    if not file.exists():
        return
    kinds = {0: "highway", 1: "ramp", 2: "runway", 3: "street", 4: "country road", 5: "off-road track", 6: "railway"}
    known = {}
    for f in (ROOT/"config/region_settings").glob("*.json"):
        s = json.loads(f.read_text("utf-8"))
        known |= {n: f.stem for part in [a["add"] for a in s["road_areas"].values()]+[a["lines"] for a in s["highways"].values()] for n in part}
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT/"lines.csv", "w", encoding="utf-8", newline="") as f:
        rows = csv.writer(f)
        rows.writerow(("type", "name", "map region", "settings", "length", "points x y"))
        for kind, name, points, region in sorted(json.loads(file.read_text("utf-8"))["stay"], key=lambda r: (r[0], r[3] or 0, r[1])):
            rows.writerow((kinds.get(kind, kind), name, region, known.get(name.split("/")[-1], ""), round(sum(((a[0]-b[0])**2+(a[1]-b[1])**2)**.5 for a, b in zip(points, points[1:]))), "; ".join(f"{x:.1f} {y:.1f}" for x, y in points)))


def main(only=()):
    lines()
    built = json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))["built_regions"]
    found = sorted(p.parent.name[:-5] for p in REGIONS.glob("*-city/city.json"))
    regions = [r for r in found if r[:2].isdigit() and r not in built and not (REGIONS/f"{r}-city/installed.json").exists() and (ROOT/f"config/region_settings/{r}.json").exists() and (not only or r in only)]
    old = json.loads(gzip.decompress((STORE/"design.json.gz").read_bytes()))["regions"] if only and (STORE/"design.json.gz").exists() else []
    rows = [r for r in old if r["name"] not in regions]+[one(r) for r in regions]
    (STORE/"design.json.gz").write_bytes(gzip.compress(json.dumps(dict(version=int(time.time()), grounds=GROUND, sorts=SORTS, regions=rows), separators=(",", ":"), ensure_ascii=False).encode(), 6, mtime=0))


if __name__ == "__main__":
    main(sys.argv[1:])
