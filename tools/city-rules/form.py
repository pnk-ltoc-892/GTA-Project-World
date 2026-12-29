"""The shape of a whole city, and how streets and houses take a slope: form.py  Writes data/city-rules/form.json."""
from collections import Counter, defaultdict
from math import atan2, hypot, pi

from base import CITIES, Grid, inside, kept, mid, q, save, survey
from streets import Streets


def main():
    out, blocks = {}, survey("blocks.json")
    lots = kept("lot-rows.pickle")
    for city in CITIES:
        s = Streets(city)
        mine = [r for r in lots if r["city"] == city]
        tall = sorted(mine, key=lambda r: -r["roof"])[:max(6, len(mine)//20)]
        cx, cy = mid([r["at"][0] for r in tall]), mid([r["at"][1] for r in tall])
        rings = []
        for a, b in ((0, 200), (200, 400), (400, 700), (700, 1100), (1100, 1600)):
            t = [r for r in mine if a <= hypot(r["at"][0]-cx, r["at"][1]-cy) < b]
            if len(t) >= 8:
                c = Counter(r["group"] for r in t)
                rings.append(dict(from_centre=[a, b], buildings=len(t), height=q([r["roof"] for r in t], (.25, .5, .9), 0), mix={k: round(n/len(t), 2) for k, n in c.most_common(4)}))
        streets = [r for r in s.rows if r["type"] in ("street", "road") and r["lined"] != "open"]
        length = lambda rows: sum(r["length"] for r in rows)/1000
        cells = {(int(r["x"]//100), int(r["y"]//100)) for r in streets}
        dirs = Counter()
        for r in streets:
            dirs[round((atan2(r["dy"], r["dx"]) % (pi/2))/(pi/2)*18) % 18] += r["length"]
        total = sum(dirs.values()) or 1
        wide = Counter()
        for r in streets:
            wide[5*round(r["width"]/5)] += r["length"]
        lanes = defaultdict(Counter)
        for r in s.rows:
            if r["lanes"]:
                lanes[r["type"]][f"{5*round(r['width']/5)} wide: {min(r['lanes'])}+{max(r['lanes'])}"] += r["length"]
        z = [r["z"] for r in streets]
        out[city] = dict(centre=[round(cx), round(cy)], rings=rings, street_km_per_km2=round(length(streets)/(len(cells)*.01), 1), built_km2=round(len(cells)*.01, 2), highway_km=round(length([r for r in s.rows if r["type"] == "highway"]), 1),
                         streets_on_main_grid=round(sum(n for _, n in dirs.most_common(2))/total, 2), width={k: round(v/total, 2) for k, v in wide.most_common(5)}, lanes={t: {k: round(v/sum(c.values()), 2) for k, v in c.most_common(4)} for t, c in lanes.items()},
                         height_above_sea=q(z, digits=0), grade=q([abs(r["rise"])/r["length"]*100 for r in streets], (.5, .75, .9, .95), 1), mix={k: round(n/len(mine), 2) for k, n in Counter(r["group"] for r in mine).most_common()})
        w = [b for b in blocks if b["state"] == "built" and b["district"] and b["water_side"] > 60 and any(r["block"] == b["id"] for r in mine)]
        out[city]["waterfront_blocks"] = dict(Counter(b["kind"] or b["guess"] for b in w).most_common(5))
    # slopes
    steep = {}
    for lo, hi in ((0, 1), (1, 4), (4, 8), (8, 15), (15, 40)):
        t = [r for r in lots if "grade" in r and lo <= r["grade"] < hi and r["city"] in CITIES+("sa-countryside", "upstate-liberty")]
        steps = [(abs(r[f"step_{k}"]), r["grade"]/100*(r["wide"])) for r in t for k in ("left", "right") if f"step_{k}" in r]
        steep[f"{lo} to {hi}%"] = dict(lots=len(t), kinds=dict(Counter(r["group"] for r in t).most_common(4)), step_to_neighbour=q([a for a, _ in steps]), step_expected_from_street=q([b for _, b in steps]), yard_slope=q([r["slope"] for r in t if r["slope"] < 50]),
                                       yard_above_street=q([r["above_street"] for r in t]), foot_below_street=q([-r["foot"] for r in t if "foot" in r]), setback=q([r["setback"] for r in t], digits=1), gap=q([r[f"gap_{k}"] for r in t for k in ("left", "right") if f"gap_{k}" in r], digits=1))
    out["slopes"] = steep
    save("form.json", out)
    for c, v in out.items():
        print(c, v)


if __name__ == "__main__":
    main()
