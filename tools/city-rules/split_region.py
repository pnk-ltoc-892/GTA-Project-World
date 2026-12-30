"""Take a part of a region out as a region of its own, so that it can be built earlier: split_region.py <region> <new region> <part> <title>

part: a number: all south of that y. "north:4200": what lies north of it in the regions that stay (config/region_choice.json).
"in:21": what lies in those regions of the viewer (config/map_regions.json).

Writes the settings, the plan and the draft of the new region. Those of the whole region stay as they are, but for its model
numbers, of which the new region takes the last half; what the new one has built is left out there when its turn comes
(standing_streets.py finds it). Solve the raised lines once with pe_highway.py before the first "roads".
"""
from pathlib import Path
import copy
import gzip
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools"))


def middle(points):
    return sum(p[0] for p in points)/len(points), sum(p[1] for p in points)/len(points)


def part(text):
    """Whether a place belongs to the new region, by the words of the command line."""
    if not str(text).startswith(("in:", "north:")):
        return lambda x, y: y < float(text)
    import pe_map_regions as regions
    kind, value = text.split(":")
    if kind == "in":
        return lambda x, y: regions.region_at(x, y) in {int(v) for v in value.split(",")}
    left = {int(k) for k, v in regions.choice().items() if v == "remove"}
    return lambda x, y: y >= float(value) and regions.region_at(x, y) not in left


def half(ids):
    """The last half of a range of model numbers."""
    return [(ids[0]+ids[1])//2+1, ids[1]]


def settings_of(whole, old, new, edge, title, letter="0"):
    """The settings of the new region: every line whose middle lies in it."""
    inside = edge if callable(edge) else part(edge)
    def named(v):
        return json.loads(json.dumps(v).replace(old, new))
    s = named(copy.deepcopy(whole))
    area, net, city = s["road_areas"][new], s["highways"][new+"-highways"], s["region_builds"][new+"-city"]
    area["add"] = {n: e for n, e in area["add"].items() if inside(*middle(e["points"]))}
    area["leads"] = {n: v for n, v in area.get("leads", {}).items() if n in area["add"]}
    net["lines"] = {n: e for n, e in net["lines"].items() if inside(*middle(e["points"]))}
    if "interchanges" in net:  # only those whose roads came along
        net["interchanges"] = [j for j in net["interchanges"] if all(j[k] in net["lines"] for k in ("stem", "through", "over", "under") if k in j)]
    for row, name in ((area, "roads"), (net, "highways and bridges"), (city, "")):
        row["title"] = title+(": "+name if name else "")
        row["stem"], row["model_ids"] = row["stem"][:-1]+letter, half(row["model_ids"])
    city["place"], city["seed"] = title, city["seed"]+50
    if any(e.get("at") for e in city.get("essential") or ()):
        city["essential"] = [e for e in city["essential"] if e.get("at") and inside(*e["at"])]
    return s


def plan_of(plan, new, inside, title):
    """The plan of the new region: its blocks, areas and special places."""
    p = dict(plan, id=new, title=title)
    p["plots"] = [r for r in p["plots"] if inside(*middle(r["ring"]))]
    p["streets"] = [r for r in p.get("streets", ()) if inside(*middle(r["points"]))]
    p["sites"] = [r for r in p.get("sites", ()) if inside(*r["at"][:2])]
    return p


def main(old, new, edge, title, letter="0"):
    own = ROOT/"config/region_settings"
    if (own/f"{new}.json").exists():
        raise SystemExit(f"{new} has settings already")
    whole = json.loads((own/f"{old}.json").read_text("utf-8"))
    inside = part(edge)
    s = settings_of(whole, old, new, inside, title, letter)
    (own/f"{new}.json").write_text(json.dumps(s, indent=1), "utf-8", newline="\n")
    for row in (whole["road_areas"][old], whole["highways"][old+"-highways"], whole["region_builds"][old+"-city"]):
        row["model_ids"] = [row["model_ids"][0], half(row["model_ids"])[0]-1]
    (own/f"{old}.json").write_text(json.dumps(whole, indent=1), "utf-8", newline="\n")
    folder = ROOT/"data/region-plans"
    plan = plan_of(json.loads(gzip.decompress((folder/f"{old}.json.gz").read_bytes())), new, inside, title)
    (folder/f"{new}.json.gz").write_bytes(gzip.compress(json.dumps(plan).encode()))
    (folder/f"build/{new}.json").write_text((folder/f"build/{old}.json").read_text("utf-8").replace(old, new), "utf-8")
    print(len(s["road_areas"][new]["add"]), "streets and tracks,", len(s["highways"][new+"-highways"]["lines"]), "highways and bridges,", len(plan["plots"]), "blocks")


if __name__ == "__main__":
    main(*sys.argv[1:])
