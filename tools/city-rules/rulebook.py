"""Turn the measurements into rules and test each on a city it was not made from: rulebook.py  Writes config/city_rules.json.

A range is the middle 80% of the other cities, each city counting the same. The test: how much of the left-out city falls inside.
"everywhere": holds in every city, so it may be used anywhere. "by city": cities differ, so take the source neighbourhood's own value.
"""
from collections import Counter, defaultdict
import json

from base import CITIES, ROOT, kept, load, mid, q
from check_region import SIZES

LEAST, HOLDS = 20, .7
LOT = {  # measure: (words, digits)
    "front": ("width of the building along the street", 1), "depth": ("depth of the building", 1), "roof": ("height of the building", 1), "setback": ("from the back of the pavement to the building", 1), "walk": ("pavement width", 1),
    "behind": ("open ground behind the building", 1), "wide": ("lot width", 1), "deep": ("lot depth", 1), "askew": ("degrees off square to the street", 1), "above_street": ("yard above the roadway", 2), "slope": ("percent slope of the yard", 1),
    "gap": ("gap to the next building", 1), "line": ("difference in setback from the next building", 1), "step": ("difference in yard height to the next lot", 2), "variety": ("different models among the nearest nine", 2)}
BLOCK = {"long": ("block length", 0), "short": ("block width", 0), "covered": ("share of the block under buildings", 2), "rim": ("share of the street front that is built", 2), "density": ("buildings per hectare", 1), "lift": ("block ground above the street", 2), "around": ("height difference of the streets round a block", 1), "inside": ("height difference inside a block", 1)}
THING = {"off": ("from the kerb, positive away from the road", 1), "next": ("to the next one on the same side", 0), "junction": ("to the middle of the nearest junction", 0)}


def ranged(by, digits):
    """One rule from {city: values}: pooled range, how the left-out cities do, and each city's own range."""
    by = {c: v for c, v in by.items() if len(v) >= LEAST}
    if len(by) < 3:
        return None
    def pooled(names):
        rows = []
        for c in names:
            v = sorted(by[c])
            rows += [v[int((k+.5)/200*len(v))] for k in range(200)]
        return q(rows, (.1, .5, .9), 4)
    held = {}
    for c in by:
        lo, _, hi = pooled([o for o in by if o != c])
        held[c] = round(sum(lo-1e-3 <= v <= hi+1e-3 for v in by[c])/len(by[c]), 2)
    lo, m, hi = pooled(by)
    return dict(low=round(lo, digits), middle=round(m, digits), high=round(hi, digits), test=dict(middle=mid(list(held.values())), worst=min(held.values()), worst_city=min(held, key=held.get)),
                use="everywhere" if min(held.values()) >= HOLDS else "by city", cities={c: [round(x, digits) for x in q(v, (.1, .5, .9), 4)] for c, v in by.items()}, seen=sum(map(len, by.values())))


def collect():
    rules = {}
    def add(key, by, words, digits):
        r = ranged(by, digits)
        if r:
            rules[key] = dict(what=words, **r)
    lots = [r for r in kept("lot-rows.pickle") if r["city"] in CITIES]
    for g in ("homes", "apartments", "shops", "downtown", "industrial", "public"):
        for k, (words, digits) in LOT.items():
            by = defaultdict(list)
            for r in lots:
                if r["group"] != g or k == "slope" and r["slope"] >= 50:
                    continue
                if k in ("gap", "line", "step"):
                    by[r["city"]] += [r[f"{k}_{s}"] if k == "gap" else abs(r[f"{k}_{s}"]) for s in ("left", "right") if f"{k}_{s}" in r]
                elif r.get(k) is not None and not (k == "walk" and r[k] < .5):
                    by[r["city"]].append(r[k])
            add(f"lot/{g}/{k}", by, words, digits)
    blocks = [dict(r, density=r["houses"]/r["area"]*1e4) for r in kept("block-rows.pickle") if r["city"] in CITIES]
    for g in ("homes", "apartments", "shops", "mixed", "downtown", "industrial"):
        for k, (words, digits) in BLOCK.items():
            by = defaultdict(list)
            for r in blocks:
                if r["kind"] == g and r[k] is not None:
                    by[r["city"]].append(r[k])
            add(f"block/{g}/{k}", {c: v for c, v in by.items()}, words, digits)
    things = defaultdict(lambda: defaultdict(list))
    for c in CITIES:
        for r in kept(f"objects-{c}.pickle"):
            if r.get("off") is None or r.get("street") is None:
                continue
            for k in THING:
                if r.get(k) is not None and not (k == "off" and not -1 <= r["off"] <= 9):
                    things[r["kind"], k][c].append(r[k])
    for (kind, k), by in things.items():
        add(f"object/{kind}/{k}", by, THING[k][0], THING[k][1])
    return rules


def shares():
    """Facts that are shares rather than ranges, by city."""
    lots, out = [r for r in kept("lot-rows.pickle") if r["city"] in CITIES], {}
    for g in ("homes", "apartments", "shops", "downtown", "industrial", "public"):
        row = {}
        for c in CITIES:
            m = [r for r in lots if r["city"] == c and r["group"] == g]
            sides = [(r[f"gap_{k}"], r[f"same_{k}"]) for r in m for k in ("left", "right") if f"gap_{k}" in r]
            if len(m) >= LEAST and len(sides) >= 10:
                row[c] = dict(lots=len(m), touching=round(sum(s[0] < .6 for s in sides)/len(sides), 2), same_next_door=round(sum(s[1] for s in sides)/len(sides), 2), corner=round(sum(r["corner"] for r in m)/len(m), 2), in_a_row=round(sum(bool(r["left"] or r["right"]) for r in m)/len(m), 2))
        out[g] = row
    return out


def life():
    """The later surveys: ground, open blocks, special places, people, light and parts."""
    looks, people, blocks, under = load("looks.json"), load("people.json"), load("open_blocks.json"), load("under.json")
    short = lambda h: dict(people=h["people"], cars=h["cars"], mostly=list(h["who"])[:3])
    return dict(
        surfaces={c: dict(open_land=r["open_land"], **{k: dict(texture=v[0]["texture"], book=v[0]["book"], width=v[0].get("width")) for k, v in r["roads"].items() if v}) for c, r in load("surfaces.json").items()},
        open_blocks={k: {f: v[f] for f in ("blocks", "area", "ground", "per_hectare", "rise")} for k, v in blocks["open"]["all"].items()}, share_of_blocks_left_open=blocks["share_open"], ground_of_built_blocks=blocks["built"]["all"],
        special_places=[{k: s[k] for k in ("type", "city", "at", "half", "hectares", "ground", "built", "parts", "ways_in", "parked")} for s in load("special.json")],
        zone_kinds={k: dict(zones=v["zones"], buildings=v["buildings"], noon=short(v["noon"]), night=short(v["night"]), chance={w: r["chance"] for w, r in v["points"].items()}) for k, v in people["kinds"].items()},
        light={c: dict(ground={k: [g["day"], g["night"]] for k, g in r["ground"].items()}, under_lamps=r["under_lamps"], buildings_with_parts=r["parts"]["with_parts"], same_model_next_door=r["neighbours"]["same_model"], colour_gap_next_door=r["neighbours"]["colour_gap"], colour_gap_in_district=r["neighbours"]["colour_gap_in_district"]) for c, r in looks["cities"].items()},
        night_objects_shown=looks["timed"][:6], zones_for_speed={k: looks["zones"][k] for k in ("cull", "occl")}, collision_surface=under["ground"], back_alleys=under["alleys"])


def main():
    rules, objects, junction = collect(), load("objects.json"), load("junctions.json")
    per_km = defaultdict(dict)
    for c in CITIES:
        for g, t in objects[c]["streets"].items():
            if t["km"] >= 2:
                for kind, r in t["things"].items():
                    if r["count"] >= 4:
                        per_km[f"{g}/{kind}"][c] = r["per_km"]
    table = {k: dict(cities=len(v), low=min(v.values()), middle=mid(list(v.values())), high=max(v.values()), by_city=v) for k, v in per_km.items() if len(v) >= 2}
    models = {c: {kind: [m for m, _ in Counter({m: n for g in objects[c]["streets"].values() for m, n in g["things"].get(kind, {}).get("models", ())}).most_common(4)] for kind in {k for g in objects[c]["streets"].values() for k in g["things"]}} for c in CITIES}
    out = dict(about="Measured from the original game by tools/city-rules. Units are game units. Read docs/rules/city-rules.md first.", ranges=rules, shares=shares(), objects_per_km=table, object_models=models, junctions=junction["all"],
               junctions_by_city={c: junction[c] for c in junction if c != "all"}, next_door=load("lots.json")["next_door"], city_form={c: {k: v[k] for k in ("street_km_per_km2", "streets_on_main_grid", "grade", "rings", "mix")} for c, v in load("form.json").items() if c != "slopes"}, slopes=load("form.json")["slopes"])
    names = ("under 0.3 ha", "0.3 to 0.6 ha", "0.6 to 1.2 ha", "1.2 to 2.5 ha", "2.5 to 5 ha", "over 5 ha")
    out["filling_by_block_size"] = {}
    for kind in ("homes", "apartments", "shops", "downtown", "industrial"):
        for n, low, high in zip(names, (0, *SIZES), SIZES):
            rows = [b for b in kept("block-rows.pickle") if b["kind"] == kind and low <= b["area"] < high]
            if len(rows) >= 9:
                out["filling_by_block_size"][f"{kind}/{n}"] = dict(blocks=len(rows), under_buildings=q([b["covered"] for b in rows], (.1, .5, .9)), street_front_built=q([b["rim"] for b in rows if b["rim"] is not None], (.1, .5, .9)))
    out |= life()
    path = ROOT/"config/city_rules.json"
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace('},"', '},\n"'), "utf-8", newline="\n")
    n = Counter(r["use"] for r in rules.values())
    print(len(rules), "ranges;", dict(n), path.stat().st_size//1024, "KB")
    for k, r in rules.items():
        if not k.startswith("object") or k.split("/")[1] in ("lamp", "signal", "hydrant", "wire pole", "palm", "tree", "bush or hedge", "loose fence", "news stand", "street bin", "bus stop", "phone", "road sign", "post box", "bench or table"):
            print(f"{k:32} {r['low']:>7} {r['middle']:>7} {r['high']:>7}  test {r['test']['middle']} worst {r['test']['worst']} {r['test']['worst_city'][:12]:12} {r['use']}  n={r['seen']}")


if __name__ == "__main__":
    main()
