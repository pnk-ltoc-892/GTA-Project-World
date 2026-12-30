"""Decisions made by hand for 11-anywhere-city: applied to its settings by build_region.py 11-anywhere-city fresh, or by running this file. Run from the project root.

Highways the plan adds and the place doesn't need (looked at from above and measured, 2026-12-30):
  hw1, hw3, hw5  the highway from the west isn't cut off: it comes down to 11.5 and meets the shore road level. The shore road and the loop
                 street at 6208, 4419 lead on to the big highway
  hw4            lies on grass beside the original highway, which stands
The road over the river (OR-8E1PD): the original has a bridge there that climbs to 47 and ends in the air. Ours leaves the western road before
it, where that road is nearly level, keeps south of it and ends at 7206, 5532, the only level place of the eastern road (it climbs 25% further south).
The release also closes the one crack left in Argal town, a seam 150 long at 12405, 2869, so that the finished town needs no release of its own.
"""
import json
import sys
from math import hypot
sys.path.insert(0, "tools")
from pe_road_net import smooth
p = "config/region_settings/11-anywhere-city.json"
s = json.load(open(p, encoding="utf-8"))
high = s["highways"]["11-anywhere-city-highways"]
high["mend"] = {"box": [5000, 3400, 8300, 6000], "also": [[12340, 2780, 12480, 2960]]}
for name in ("hw1", "hw3", "hw4", "hw5"):
    high["lines"].pop(name, None)
line = smooth([(6989, 5643), (6992.5, 5633.5), (7001, 5622), (7016, 5612), (7050, 5597), (7100, 5577), (7150, 5558), (7188, 5541), (7206, 5532)], 2, 8.)
run = [0.]
for a, b in zip(line, line[1:]):
    run.append(run[-1]+hypot(b[0]-a[0], b[1]-a[1]))
pins = [(0., 26.8), (6., 27.1), (24., 28.3), (42., 28.2), (run[-1]-14, 24.5), (run[-1], 24.3)]
def height(v):
    for (a, y), (b, z) in zip(pins, pins[1:]):
        if v <= b:
            return y+(z-y)*(v-a)/(b-a)
    return pins[-1][1]
high["lines"]["or-8e1pd-b1"] = dict(profile="road", points=[[round(c, 2) for c in q[:2]] for q in line], heights=[round(height(v), 2) for v in run], curved=True, **{"from": 26.8, "to": 24.3})
high["trim"]["leave"] = {
    "smwbuild238": "the foot of the mansion's gate stands beside the end of the link, on its edge",
    "smwtree135": "a tree at the very edge of a link 3 long",
    "chettest007": "the original road that the river road leaves from",
    "smwroad212": "the original road that the river road ends on"}
road = s["road_areas"]["11-anywhere-city"]
road["add"].pop("fix-cr-awwh4-1", None)  # left out: the western street climbs 16% there (config/layout_choices.json)
road["leads"] = {k: v for k, v in road["leads"].items() if not k.startswith("fix-cr-awwh4-1")}
short = road["add"]["fix-cr-6kx5y-1"]  # from pavement to pavement: begun in the middle of the two streets it stood .4 above their lanes
short.update(points=[[6424.5, 4985.1], [6476.0, 4984.95]], heights=[27.45, 26.98, 26.5, 26.02, 25.55])
road["leads"].update({"fix-cr-6kx5y-1 a": [6424.5, 4985.1, 27.45], "fix-cr-6kx5y-1 b": [6476.0, 4984.95, 25.55]})
city = s["region_builds"]["11-anywhere-city-city"]
city.update(wall_height=2.2, lot_rise=3.0, original_things=True, stands=["airport"])  # the airport is complete: runway, taxiways, helipad and terminals are the original's own
open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(s, indent=1, ensure_ascii=False)+"\n")
