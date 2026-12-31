"""Decisions made by hand for 10a-redland-south: applied to its settings by build_region.py 10a-redland-south fresh, or by running this file. Run from the project root.

Stops beside the original's own country roads (tools/pe_old_roadside.py), in the regions of the south that aren't cities:
  28 Orange desert, 29 Jackalope desert, 30 Fields east of Anywhere City, 31 Redland river valley, 36 Yellow hills, 37 East coast hills,
  41 Middle hills, 43 River plain west of Half-built city
The shops of the small town at 9738, 1609 stand on countryside ground: the paving of Independence City is a white tile that looks wrong there.
Roads: the approved map (data/region-plans/layout.json, "build" or "change") wants more tracks and country roads up to y 4200 than the
part got when it was split off at y 2600. They come from the settings of the whole region, with their bridges.
"""
import gzip
import json
import re
import sys
sys.path.insert(0, "tools")
import pe_map_regions as regions
p = "config/region_settings/10a-redland-south.json"
s = json.load(open(p, encoding="utf-8"))
city = s["region_builds"]["10a-redland-south-city"]
city["old_roads"] = {"regions": [28, 29, 30, 31, 36, 37, 41, 43], "below": 4200, "every": 1400, "empty": 350, "most": 30}
# Open places inside San Fierro and Las Venturas, finished cities of the original; three hills at 14400, -800 that no street reaches
city["leave_blocks"] = ["B230_146", "B-265_-1", "B1433_-106", "B1440_-54", "B1456_-79"]
city["without"] = {"airstrip": "the runway of the map at 14780, -3993 lies in the sea, 5 to 60 below the water"}
for area in city["areas"]:
    if area["name"].startswith("Redland 07 shops"):
        area.update(plot_style="sa-countryside/shops", ground="country")
whole, name = json.load(open("config/region_settings/10-redland-and-leftovers.json", encoding="utf-8")), "10-redland-and-leftovers"
verdict = json.load(open("data/region-plans/layout.json", encoding="utf-8"))["verdict"]
for part in (name, "10a-redland-south"):
    verdict |= json.load(open("config/layout_choices.json", encoding="utf-8"))["regions"].get(part, {})
left = {int(k) for k, v in regions.choice().items() if v == "remove"}
base = lambda n: re.sub(r"-(b?\d+)$", "", n).upper()
def wanted(n, e):
    x, y = (sum(q[k] for q in e["points"])/len(e["points"]) for k in (0, 1))
    return base(n).startswith(("TR-", "OR-")) and y < 4200 and regions.region_at(x, y) not in left and verdict.get(base(n), ["?"])[0] in ("build", "change")
road, own = whole["road_areas"][name], s["road_areas"]["10a-redland-south"]
more = {n: e for n, e in road["add"].items() if n not in own["add"] and n not in own.get("draped", {}) and wanted(n, e)}
own["add"].update(more)
own["leads"].update({n: v for n, v in road.get("leads", {}).items() if n in more})
laid = own.get("draped", {})  # tracks that pe_draped_tracks.py has laid onto the ground already
for have in (own["add"], laid):
    for n in [n for n in have if verdict.get(base(n), ["?"])[0] == "leave out"]:
        del have[n]
lines = s["highways"]["10a-redland-south-highways"]["lines"]
for n in [n for n in lines if n.startswith("fix-")]:  # half_built.py works them out again
    del lines[n]
for n in [n for n in own["add"] if n.startswith("fix-")]:
    del own["add"][n]
high = {n: e for n, e in whole["highways"][name+"-highways"]["lines"].items() if n not in lines and wanted(n, e)}
lines.update(high)
# Tracks the plan calls partly built, but whose map line has nothing under it but open land: laid onto that land as well
plan = {r["id"]: r for r in json.loads(gzip.open("data/region-plans/10a-redland-south.json.gz").read())["routes"]}
for n in ("TR-6NS0H", "TR-9MV9A", "TR-17172", "TR-0FKRA", "TR-9X639", "TR-S85S8", "TR-Q1W5Q", "TR-R83C4", "TR-108Q8", "TR-K1EFQ", "TR-VYQZG"):
    if n not in own["add"] and n not in own.get("draped", {}):
        more[n] = own["add"][n] = dict(type="track", points=[q[:2] for q in plan[n]["points"]], heights=[q[2] for q in plan[n]["points"]])
def open_to_both_carriageways(high):
    """The old highway at 9661, -2592 has two carriageways, 39 wide together: the end of our bridge opens to both of them, in one
    gentle bend of radius 200 that meets the old edge squarely."""
    if "hw2" in high["lines"]:
        return
    line = high["lines"]["hw1"]
    at = next(k for k, p in enumerate(line["points"]) if p[0] > 9490)
    unit = lambda x, y: (x/(x*x+y*y)**.5, y/(x*x+y*y)**.5)
    p, q = line["points"][at], line["points"][-1]
    u, v = unit(p[0]-line["points"][at-1][0], p[1]-line["points"][at-1][1]), unit(*line["tail"])
    m = 1.2*((p[0]-q[0])**2+(p[1]-q[1])**2)**.5
    bend = [[round((2*t**3-3*t*t+1)*p[k]+(t**3-2*t*t+t)*m*u[k]+(3*t*t-2*t**3)*q[k]+(t**3-t*t)*m*v[k], 2) for k in (0, 1)] for t in (n/16 for n in range(17))]
    z, way = line["heights"][at], [round(c, 4) for c in u]
    high["lines"]["hw2"] = dict(profile="twin", points=bend, head=way, half_from=5., tail=line["tail"], half_to=19.6, curved=True, **{"from": "hw1", "to": line["to"]})
    line.update(points=line["points"][:at+1], heights=line["heights"][:at+1], to=z, tail=way)


open_to_both_carriageways(s["highways"]["10a-redland-south-highways"])
print(len(more), "tracks and roads,", len(high), "bridges:", *sorted({base(n) for n in (*more, *high)}))
open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(s, indent=1, ensure_ascii=False)+"\n")
