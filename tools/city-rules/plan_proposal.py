"""The whole plan in one file for the map viewer's "New map" view: plan_proposal.py   Writes data/road-network/viewer/proposal.json.gz.

Run it after plan_choice.py, plan_raised.py and plan_region.py. It also sums up every region: what it resembles, roads kept
and dropped, layout changes, effort, and which regions can be built side by side.
"""
from collections import Counter, defaultdict
from math import dist
import gzip
import json
import pickle
import time

from base import NAMES, ROOT
import plan_routes as R

OUT = R.OUT
KINDS = ("highway", "ramp", "runway", "street", "road", "track", "rail")  # the order of the viewer's line types
STATES = ("stands", "kept", "dropped", "highway link")
FORMS = {"diamond": "crossing with four close ramps, about 50 by 280", "road diamond": "the road passes below the highway, with four close ramps, about 50 by 280", "fork": "fork on the level with two slip lanes, about 100 across", "end": "the highway narrows into the main street"}
AREAS = ("los-santos-coast", "vice-highways")


def thin(line, off=3.):
    """The line with fewer points, nowhere more than `off` away."""
    if len(line) < 3:
        return line
    a, b, best = line[0], line[-1], (0, 0)
    d = dist(a, b)
    for k in range(1, len(line)-1):
        p = line[k]
        away = abs((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))/d if d > 1 else dist(a, p)
        best = max(best, (away, k))
    if best[0] <= off:
        return [a, b]
    return thin(line[:best[1]+1], off)[:-1]+thin(line[best[1]:], off)


def effort(plan, km):
    work = sum(km.values())+len(plan["plots"])*.6+sum(len(r["parts"]) for r in plan["routes"])*.4
    return ("small" if work < 75 else "medium" if work < 150 else "large"), round(work)


def main():
    cfg, choice = R.settings(), json.loads((OUT/"choice.json").read_text("utf-8"))
    raised, survey = json.loads((OUT/"raised.json").read_text("utf-8")), json.loads((ROOT/"config/city_survey.json").read_text("utf-8"))["fill_areas"]
    routes = [r for r in pickle.loads((OUT/"cache/routes.pickle").read_bytes())["routes"] if r["region"]]
    lines, link = [], {i for l in choice["highways"]["links"] if l["length"] > 250 for i in l["ours"]}
    flat = lambda p: [round(v) for q in thin([tuple(a[:2]) for a in p]) for v in q]
    types, shapes, planned = R.read("meta")["types"], R.shapes(), {r["id"] for r in routes}
    for k, s in enumerate(R.read("segments")):
        if s[0] not in planned and (s[2] in (0, 3, 4) or s[7] in cfg["built_route_areas"]):
            lines.append([KINDS.index(R.KIND[types[s[1]]]), 0, s[0], "", flat(shapes.get(k) or s[11])])
    built = set(cfg.get("built_regions", ()))  # finished in the game: only their rails are still to come
    sums = defaultdict(lambda: defaultdict(lambda: [0., 0.]))
    for r in routes:
        keep, why = choice["choice"].get(r["id"], [True, "railways and runways are all kept"])
        if r["kind"] not in ("highway", "ramp") or r["id"] in link:
            lines.append([KINDS.index(r["kind"]), 2 if not keep else 0 if r["region"] in built and r["kind"] != "rail" else 3 if r["id"] in link else 1, r["id"], why, flat(r["points"])])
        sums[r["region"]][r["kind"]][0] += r["length"]*keep/1000*(.5 if r["double"] else 1)
        sums[r["region"]][r["kind"]][1] += r["length"]/1000*(.5 if r["double"] else 1)
    crossings, regions = [], []
    for name, job in raised.items():
        for n, l in job["lines"].items():
            if n.startswith("hw"):
                lines.append([0, 0 if name in built else 1, f"{name}/{n}", "one highway with a middle strip" if l["profile"] == "twin" else "single carriageway", flat(l["points"])])
        for j in job["interchanges"]:
            crossings.append([j["name"].upper(), j["form"], *[round(v) for v in j["at"]], j["wide"], FORMS[j["form"]], name, bool(j.get("upper") or j.get("stem") or j.get("through"))])
    for spec in cfg["regions"]:
        plan = json.loads(gzip.open(OUT/f"{spec['id']}.json.gz").read())
        km = {k: [round(a, 1), round(b, 1)] for k, (a, b) in sums[spec["id"]].items() if b >= .05}
        size, work = effort(plan, {k: v[0] for k, v in km.items()})
        other = [sum(km[k][c] for k in ("street", "road", "track") if k in km) for c in (0, 1)]
        copied = Counter()
        for a in plan["areas"]:
            copied[a["city"]] += a["hectares"]
        all_ = sum(copied.values()) or 1
        lone = sum(o.get("why", "").startswith("outside") for o in plan["open_blocks"])
        forms = Counter(j["form"] for j in raised.get(spec["id"], {}).get("interchanges", ()))
        layout = [*spec.get("layout", ()), *([f"{lone} blocks outside the city stay land"] if lone else []), *([f"{sum(forms.values())} drawn interchange{'s' if sum(forms.values()) > 1 else ''} become compact: "+", ".join(f"{n} {f}" for f, n in forms.items())] if forms else []),
                  *(["the two drawn lines of each highway become one highway with a middle strip"] if km.get("highway", [0])[0] > 1 else [])]
        regions.append(dict(id=spec["id"], number=spec["number"], title=spec["title"], wave=spec["wave"], built=spec["id"] in built, effort="finished" if spec["id"] in built else size, work=work, box=plan["box"], places=[dict(name=p, box=survey.get(p), like=" + ".join(NAMES[c] for c in v["styles"])+(" in snow" if v.get("setting") else ""), resembles=v["resembles"], why=v["why"]) for p, v in spec["places"].items() if p in survey or spec["id"] != "10-redland-and-leftovers" or v["why"] == "owner"],
                            sources=[[NAMES[c], round(100*v/all_)] for c, v in copied.most_common(5)], km=km, others_kept=[round(v, 1) for v in other], blocks=len(plan["plots"]), buildings=len(plan["lots"]), objects=len(plan["objects"]), layout=layout, beside=sorted({o for b in plan["borders"] for o in b["other"] if o != "None"})))
    hits = []
    for area in AREAS:
        file = ROOT/f"analysis/regions/{area}/object_clear.json"
        for f in (json.loads(file.read_text("utf-8"))["found"] if file.exists() else ()):
            if f["touch"]:
                hits.append([round(f["at"][0]), round(f["at"][1]), f["name"], f"touches {f['touch'][0]}, {f['touch'][3]} above its surface", bool(f["ours"]), *f["touch"][1:3]])
    total = {k: [round(sum(r["km"].get(k, [0, 0])[c] for r in regions if k == "rail" or not r["built"]), 1) for c in (0, 1)] for k in KINDS}
    data = dict(version=int(time.time()), approved=bool(cfg.get("approved")), kinds=KINDS, states=STATES, lines=lines, crossings=crossings, regions=regions, hits=hits, total=total, others=round(choice["others"], 3), waves=cfg["waves"], repairs=[["Vice City crossing", 13326, -6840, "the 359 by 359 star becomes a crossing with four close ramps, 46 by 278"]])
    with gzip.open(ROOT/"data/road-network/viewer/proposal.json.gz", "wt", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(len(lines), "lines", Counter(STATES[l[1]] for l in lines), "crossings", len(crossings), "objects on roads", len(hits), "others kept", data["others"])
    for r in sorted(regions, key=lambda r: (r["wave"], -r["work"])):
        print(r["wave"], r["id"], r["effort"], r["work"], "km", {k: v[0] for k, v in r["km"].items()}, "others", r["others_kept"], r["blocks"], "blocks", r["buildings"], "buildings", r["sources"][:4], "beside", r["beside"])


if __name__ == "__main__":
    main()
