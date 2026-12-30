"""Take the southern part of a region out as a region of its own, so that it can be built earlier: split_region.py <region> <new region> <north edge y>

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


def middle(points):
    return sum(p[1] for p in points)/len(points)


def half(ids):
    """The last half of a range of model numbers."""
    return [(ids[0]+ids[1])//2+1, ids[1]]


def settings_of(whole, old, new, edge, title):
    """The settings of the new region: every line whose middle lies south of the edge."""
    def named(v):
        return json.loads(json.dumps(v).replace(old, new))
    s = named(copy.deepcopy(whole))
    area, net, city = s["road_areas"][new], s["highways"][new+"-highways"], s["region_builds"][new+"-city"]
    area["add"] = {n: e for n, e in area["add"].items() if middle(e["points"]) < edge}
    area["leads"] = {n: v for n, v in area.get("leads", {}).items() if n in area["add"]}
    net["lines"] = {n: e for n, e in net["lines"].items() if middle(e["points"]) < edge}
    for part, name in ((area, "roads"), (net, "highways and bridges"), (city, "")):
        part["title"] = title+(": "+name if name else "")
        part["stem"], part["model_ids"] = part["stem"][:-1]+"0", half(part["model_ids"])
    city["place"], city["seed"] = title, city["seed"]+50
    return s


def plan_of(plan, new, edge, title):
    """The plan of the new region: its blocks, areas and special places."""
    p = dict(plan, id=new, title=title)
    p["plots"] = [r for r in p["plots"] if middle(r["ring"]) < edge]
    p["sites"] = [r for r in p.get("sites", ()) if r["at"][1] < edge]
    return p


def main(old, new, edge, title):
    own = ROOT/"config/region_settings"
    if (own/f"{new}.json").exists():
        raise SystemExit(f"{new} has settings already")
    whole = json.loads((own/f"{old}.json").read_text("utf-8"))
    s = settings_of(whole, old, new, edge, title)
    (own/f"{new}.json").write_text(json.dumps(s, indent=1), "utf-8", newline="\n")
    for part in (whole["road_areas"][old], whole["highways"][old+"-highways"], whole["region_builds"][old+"-city"]):
        part["model_ids"] = [part["model_ids"][0], half(part["model_ids"])[0]-1]
    (own/f"{old}.json").write_text(json.dumps(whole, indent=1), "utf-8", newline="\n")
    folder = ROOT/"data/region-plans"
    plan = plan_of(json.loads(gzip.decompress((folder/f"{old}.json.gz").read_bytes())), new, edge, title)
    (folder/f"{new}.json.gz").write_bytes(gzip.compress(json.dumps(plan).encode()))
    (folder/f"build/{new}.json").write_text((folder/f"build/{old}.json").read_text("utf-8").replace(old, new), "utf-8")
    print(len(s["road_areas"][new]["add"]), "streets and tracks,", len(s["highways"][new+"-highways"]["lines"]), "highways and bridges,", len(plan["plots"]), "blocks")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4])
