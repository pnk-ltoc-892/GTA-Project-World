"""Decisions made by hand for 07a-basin-town: applied to its settings by build_region.py 07a-basin-town fresh, or by running this file. Run from the project root.
A second run changes nothing.

hw51: its first bend past the old highway's end had a radius of 34. Now one long S-curve down to 2024.5, 5650 (tightest 128), which stays
  18 clear of the original's rock east of it (x 1950 to 2045, y 5850 to 5880) and lies just above the ground across its whole width.
hw48: narrows to the width of a road and meets CR-TQQZG squarely at 2961, 5121. Its connecting piece ran along beside that street and was left out
  as a double, so the highway ended in the grass, 14 before the street.
OR-NTKW6: comes down the slope to the original road at 3647.9, 5091.3, which is level there. On the map it ends at 3689, 5169, where that
  road climbs 17%: a raised piece of 8 lay there, 1.3 above its end, and a ledge would have stayed on one side.
OR-9ZDRJ: one ground road from OR-GCAHC to the original junction at 3212, 5382, instead of a short road and a raised piece with a corner.
OR-9AJPB, OR-EV7PP: straight on up the hill; they turned back on themselves at 3045, 5089. They meet CR-NA6J0 and OR-GCHBX at 3092, 5123.5.
CR-HW78: one street in place of hw78, 12 long between two short roads (1831, 5126 to 1837, 5179). All of it lies on our own ground.
CR-TQCV0: the original street north of the town ends at 2062, 5932; it goes on to CR-1V6H8 and CR-T7B7K, as the map shows.
TR-C1XKK, TR-0FRPP (with the missing half of TR-87961), TR-DJ7XQ: tracks of the approved design that no region's settings held. The last one only
  up to the original track at 3326, 5045: its second gap leads to open land.
No airstrip: what the survey took for a runway at 2204, 5233 is a thin green strip between two streets of the map.
fix-...: worked out again by half_built.py, which now leaves out the regions the owner removed.
"""
import json
from math import hypot
P = "config/region_settings/07a-basin-town.json"
s = json.load(open(P, encoding="utf-8"))
area, lines = s["road_areas"]["07a-basin-town"], s["highways"]["07a-basin-town-highways"]["lines"]


def s_curve(p, q, u, v, m, n, steps=18):
    """Points of a smooth line from p, heading along u, to q, heading along v. m, n: how far each heading is kept."""
    return [[round((2*t**3-3*t*t+1)*p[k]+(t**3-2*t*t+t)*m*u[k]+(3*t*t-2*t**3)*q[k]+(t**3-t*t)*n*v[k], 2) for k in (0, 1)] for t in (i/steps for i in range(steps+1))]


def gentle_highway(l):
    p, q = l["points"][0], [2024.5, 5650.]
    if q not in l["points"] or l["points"].index(q) > 8:  # done before, or another line
        return False
    at, far = l["points"].index(q), hypot(p[0]-q[0], p[1]-q[1])
    # .3 above the highest ground across the highway's width at each place, evened out
    high = [l["heights"][0], 23.7, 22.9, 22.3, 21.9, 21.7, 21.8, 22.1, 22.7, 23.8, 25.2, 26.6, 27.4, 27.6, 27.4, 27., 26.2, 25.2, 24.]
    l.update(points=s_curve(p, q, l["head"], (-.17, -.985), 1.6*far, 1.4*far)+l["points"][at+1:], heights=high+l["heights"][at+1:])
    return True


def road(name, kind, rows, start=None, end=None):
    """A road of (x, y, height). start, end: that end is held at the edge of an original road."""
    area["add"][name] = dict(type=kind, points=[[float(x), float(y)] for x, y, _ in rows], heights=[z for *_, z in rows], curved=True)
    for key, held, r in ((" a", start, rows[0]), (" b", end, rows[-1])):
        if held:
            area["leads"][name+key] = [float(v) for v in r]


area.setdefault("leads", {})
area["leads_round"] = True
for name in [n for n in area["add"] if n.startswith("fix-")]:
    del area["add"][name]
for name in [n for n in area["leads"] if n.startswith("fix-")]:
    del area["leads"][name]
for name in [n for n in lines if n.startswith("fix-")]:
    del lines[name]
for name in ("hw78", "old-or-ntkw6-b", "old-fix-or-9zdrj-1-b"):
    lines.pop(name, None)
for name in ("end-hw78-from", "end-hw78-to"):
    area["add"].pop(name, None)
print("hw51 in one long curve:", gentle_highway(lines["hw51"]))
l = lines["hw48"]
if l["points"][-1][0] > 2930:  # not done yet
    l["points"][-1], l["heights"][-1] = [2920.3, 5106.8], 37.5
    l.update(to=37.5, tail=[.931, .366], half_to=5.)
road("end-hw48-to", "road", [(2920.3, 5106.8, 37.5), (2934, 5112.1, 37.7), (2948, 5117.2, 38.), (2961.2, 5120.9, 38.3)])
old = area["add"]["OR-NTKW6"]
if old["points"][-1][0] > 3650:  # not done yet
    first = [(*q, z) for q, z in zip(old["points"], old["heights"]) if q[0] < 3480]
    road("OR-NTKW6", "road", first+[(3485.4, 5156.4, 54.4), (3505, 5157.5, 54.5), (3525, 5154.5, 54.3), (3545, 5148, 53.2), (3564, 5138.5, 51.4), (3582, 5127, 49.3), (3599, 5115.5, 47.2),
                                    (3616, 5105, 45.2), (3632, 5097, 43.5), (3641, 5093.5, 42.8), (3647.89, 5091.33, 42.54)], end=True)
road("OR-9ZDRJ", "road", [(3122.65, 5263.2, 51.63), (3144.7, 5259.7, 51.63), (3161.4, 5264.6, 52.08), (3181.6, 5274.4, 52.75), (3197.9, 5284.8, 53.75), (3209, 5293, 54.9), (3216.5, 5304, 56.2), (3220.5, 5317, 57.6),
                          (3221.5, 5331, 58.8), (3219.5, 5347, 59.8), (3215.5, 5364, 60.2), (3211.9, 5382.02, 60.46)], end=True)
area["by_hand"] = sorted({*area.get("by_hand", ()), "OR-9ZDRJ", "CR-TQCV0", "TR-87961", "TR-DJ7XQ"})  # half_built.py leaves it alone
meet = (3092., 5123.5, 40.7)
up = area["add"]["OR-9AJPB"]
if up["points"][-1][1] > 5085:
    low = [(*q, z) for q, z in zip(up["points"], up["heights"]) if q[0] < 3036]
    road("OR-9AJPB", "road", low+[(3047, 5084.5, 36.9)])
road("OR-EV7PP", "road", [(3047, 5084.5, 36.9), (3056.5, 5096, 37.8), (3066.5, 5107.5, 38.8), (3078, 5117.5, 39.9), meet])
area["add"]["CR-NA6J0"]["points"][-1], area["add"]["CR-NA6J0"]["heights"][-1] = [meet[0], meet[1]], meet[2]
road("CR-HW78", "street", [(1831, 5126, 14.6), (1823.5, 5131.5, 14.7), (1819.5, 5140, 14.6), (1819.5, 5149.5, 14.4), (1823, 5159, 14.1), (1829.5, 5169, 13.6), (1837, 5179, 13.)])
road("CR-TQCV0", "street", [(2061.59, 5931.96, 44.47), (2072, 5921, 43.5), (2084, 5906, 42.4), (2097, 5890, 41.6), (2111, 5874, 40.6), (2126, 5858, 39.8), (2142, 5841, 39.2), (2159.83, 5825.64, 38.6)], start=True)


def track(name, rows, **held):
    """The first time only: pe_curves.py then gives it the bends of real tracks."""
    if name not in area["add"] or any(held.get(k) and name+e not in area["leads"] for k, e in (("start", " a"), ("end", " b"))):
        road(name, "track", rows, **held)
        del area["add"][name]["curved"]


track("TR-C1XKK", [(2698.8, 5093.4, 31.9), (2710, 5088, 32.), (2724, 5085.5, 32.3), (2745, 5092, 33.3), (2770, 5094, 34.4), (2790, 5100, 35.4), (2800, 5116, 36.5), (2804, 5137, 37.5), (2818, 5149, 38.1),
                   (2845, 5156, 38.6), (2880, 5157, 39.2), (2905, 5158, 39.7), (2938, 5168, 40.5), (2962, 5172, 40.6), (2980.2, 5167.6, 40.5)])
track("TR-0FRPP", [(3301.4, 5292.2, 60.3), (3304.3, 5288, 60.1), (3307.5, 5281.5, 59.6), (3310, 5274, 59.1), (3312.5, 5265.5, 58.7), (3315, 5254, 58.5), (3316, 5242, 58.4), (3316, 5230, 57.8), (3319, 5216, 56.5), (3326, 5204, 55.8), (3333, 5197, 55.5), (3340, 5195, 55.7),
                   (3351, 5198, 56.8), (3364, 5206, 58.9), (3374, 5220, 60.6), (3380, 5232, 61.), (3379, 5244, 61.2), (3377, 5257, 62.1), (3382, 5266, 62.7), (3389, 5266, 62.8), (3397, 5257, 62.6), (3408, 5246, 62.8),
                   (3430, 5235, 62.7), (3452, 5226, 63.5), (3474, 5220, 65.5), (3496, 5214, 66.5), (3518, 5208, 66.6), (3541, 5206, 66.3), (3568, 5210, 66.), (3581, 5215, 66.4), (3592, 5223, 67.4), (3598, 5231, 68.6),
                   (3595, 5239, 69.7), (3585, 5245, 70.9), (3572, 5250, 72.5), (3560, 5255, 74.6), (3544.39, 5261.94, 76.65)], start=True, end=True)
track("TR-DJ7XQ", [(3387.3, 5139.6, 50.2), (3389, 5128, 48.3), (3389, 5117, 46.6), (3388.5, 5104, 44.8), (3386, 5094, 43.2), (3380, 5086, 42.), (3371, 5079, 40.9), (3361, 5074, 40.1), (3351, 5068, 39.3), (3341, 5063, 38.6),
                   (3331, 5058, 37.6), (3326.5, 5051.5, 36.9), (3325.5, 5043.2, 36.22)], end=True)
s["highways"]["07a-basin-town-highways"]["trim"]["settle"] = ["cyegrass088"]  # its grass stood 0.3 over the edge of CR-SKJY4
s["region_builds"]["07a-basin-town-city"].setdefault("without", {})["airstrip"] = "no runway on the map: the grey line at 2204, 5233 is the edge of a green strip between two streets"
open(P, "w", encoding="utf-8", newline="\n").write(json.dumps(s, ensure_ascii=False, indent=1)+"\n")
