"""Decisions made by hand for 02-half-built-city: applied to its settings by build_region.py 02-half-built-city fresh, or by running this file. Run from the project root.

The open slot from the highway at 11183, -1831 to the street at 11369, -2154 is one road (OR-DDCAH and OR-RC5DE on the map). The stub of
the road from the west ends against its side: the road passes along that end, at its height, so that both surfaces meet without a joint.
"""
import json
import sys
from math import hypot
sys.path.insert(0, "tools")
from pe_road_net import smooth
p = "config/region_settings/02-half-built-city.json"
s = json.load(open(p, encoding="utf-8"))
road = s["road_areas"]["02-half-built-city"]
north, south = (11173.29, -1998.99, 34.61), (11186.37, -2010.21, 35.40)  # corners of the stub's end
long = hypot(south[0]-north[0], south[1]-north[1])
u = (south[0]-north[0])/long, (south[1]-north[1])/long
beside = lambda t, out=4.97: (north[0]+u[0]*long*t-u[1]*out, north[1]+u[1]*long*t+u[0]*out)  # the road's middle, half its width from the stub
way = [(11182.9, -1831.3), (11183.7, -1840), (11182, -1852), (11176, -1868), (11167, -1888), (11158.5, -1908), (11152, -1929), (11150, -1949), (11154.5, -1968), beside(-.7), beside(0), beside(.5), beside(1),
       beside(1.75, 6.), (11222, -2027.5), (11248, -2040), (11265, -2050), (11279, -2060), (11308, -2080), (11334, -2100), (11354, -2118), (11363.5, -2131), (11367.6, -2143), (11369.3, -2154.4)]
line = smooth(way, 2, 12.)
end = way[-1]
line = [p for p in line if hypot(p[0]-end[0], p[1]-end[1]) > 19]+[(end[0]-.13*d, end[1]+.99*d) for d in (13, 6.5, 0)]  # the last stretch runs square on to the street's end
run = [0.]
for a, b in zip(line, line[1:]):
    run.append(run[-1]+hypot(b[0]-a[0], b[1]-a[1]))
at = lambda q: run[min(range(len(line)), key=lambda i: hypot(line[i][0]-q[0], line[i][1]-q[1]))]
pins = [(0., 18.98), (8., 19.1), (at(beside(0)), north[2]), (at(beside(1)), south[2]), (at((11222, -2027.5)), 37.7), (at((11248, -2040)), 40.3), (at((11272, -2055)), 41.4), (run[-1]-14, 41.3), (run[-1], 40.92)]
def height(v):
    for (a, y), (b, z) in zip(pins, pins[1:]):
        if v <= b:
            return y+(z-y)*(v-a)/(b-a)
    return pins[-1][1]
road["add"]["fix-or-rc5de"] = dict(type="road", points=[[round(v, 2) for v in q] for q in line], heights=[round(height(v), 2) for v in run], curved=True)
road["leads"].update({"fix-or-rc5de a": [*map(lambda v: round(v, 2), line[0]), 18.98], "fix-or-rc5de b": [*map(lambda v: round(v, 2), line[-1]), 40.92]})
road.update(leads_round=True, by_hand=["OR-DDCAH", "OR-RC5DE"], least=[[*(round(v, 2) for v in beside(t)), round(north[2]+(south[2]-north[2])*t, 2)] for t in (0, .25, .5, .75, 1)])
road["plan"] = sorted({*road["plan"], "inner-gaps/gap06"})
city = s["region_builds"]["02-half-built-city-city"]
city["without"] = {"clothes shop": "none of the shops of the copied cities fits a block here; the shopping mall takes its place", "church": "one more than a city of this size has", "bar or club": "one more than a city of this size has", "car park": "laid out on open blocks (pe_open_blocks.py), so no building is needed"}
city["airfields"] = [[12000, -2600]]  # the original has terminals, a tower and a fence round this level field, but no runway
net = s["highways"]["02-half-built-city-highways"]
net["mend"] = {"box": [10300, -3900, 13400, -500]}
net["trim"] = {"parts": {}, "leave": {"red_treecm1": "its leaves hang 5 above the road, higher than a truck"}}  # nothing else is in the way: the tracks lie on the ground (pe_draped_tracks.py)
open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(s, ensure_ascii=False, separators=(",", ":")).replace('},"', '},\n"')+"\n")
print("slot road", round(run[-1]), "long, steepest", round(max(abs(height(b)-height(a))/(b-a) for a, b in zip(run, run[1:]) if b > a), 3))
