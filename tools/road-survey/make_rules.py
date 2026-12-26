"""Condense the measurements into the ranges the skill uses. Writes the skill's rules.json."""
from collections import Counter, defaultdict
import json

from common import ROOT, load, quantiles as Q
from profiles import profiles

OUT = ROOT/".claude/skills/world-connectivity/rules.json"


def main():
    rows = [r for r in profiles() if "width" in r and r["type"] != "off surface"]
    net, rail, pieces, struct = (load(n) for n in ("network_stats.json", "rail_stats.json", "rail_pieces.json", "structures.json"))
    along, cross = load("along_stats.json"), load("crossings.json")
    rules = dict(source="original game, measured by tools/road-survey; test places left out", quantiles="lists are 5, 25, 50, 75 and 95% unless named", types={})
    for t in ("highway", "road", "street", "track"):
        rs = [r for r in rows if r["type"] == t]
        ground = [r for r in rs if not (r["below"] and r["below"][0] > 3)]
        e = [s for r in ground for s in (r["L"], r["R"]) if s.get("next")]
        bank = [abs(s["h"][20]-s["h"][3])/17*100 for s in e if 20 in s.get("h", {}) and 3 in s["h"] and abs(s["h"][20]) > 1.5]
        walk = [s["walk"] for s in e if s.get("walk", 0) > 1 and .05 < s["step"] < .4]
        n = net[t]
        rules["types"][t] = dict(
            sections=len(rs), km=round(sum(r["length"] for r in rs)/1000), width=Q([r["width"] for r in rs]),
            common_widths=[w for w, _ in Counter(round(r["width"]) for r in rs).most_common(6)],
            grade_percent=dict(zip(("50", "75", "90", "95", "99"), n["grade_percent"])), grade_change_over_50=dict(zip(("50", "75", "90", "95", "99"), n["grade_change_over_50"])),
            radius=dict(zip(("1", "5", "25", "50", "75"), n["radius_where_turning"])), cross_tilt_percent=Q([abs(r["tilt"])*100 for r in rs], (.5, .9, .95)),
            edge_step=Q([s["step"] for s in e]), walk_share=round(len(walk)/max(1, len(e)), 2), walk_width=Q(walk) if len(walk) > 50 else None,
            bank_percent_3_to_20=Q(bank, (.05, .25, .5, .75, .95)), bank_with_relief=round(len(bank)/len(e), 2),
            hidden_ground=round(sum(bool(r["below"]) and r["below"][0] < 3 for r in ground)/len(ground), 3),
            flush_seams=load("terrain_stats.json")[t]["seams"]["flush"], unevenness_over_20=dict(zip(("50", "75", "90", "95", "99"), along[t]["unevenness_over_20"])),
            between_junctions=n["length_between_junctions"])
    rules["regions"] = net["regions"]
    j = load("junctions.json")
    a = [q for q in j if q["arms"] in (3, 4)]
    rules["junctions"] = dict(count=len(a), arms=Counter(q["arms"] for q in j), smallest_angle={str(k): Q([min(q["gaps"]) for q in a if q["arms"] == k]) for k in (3, 4)}, steepest_arm=Q([q["grade"] for q in a if q["grade"] is not None], (.5, .75, .9, .95)),
                              lights={k: round(sum(q["lights"] > 0 for q in s)/max(1, len(s)), 2) for k, s in {f"{n} arms, {c}": [q for q in a if q["arms"] == n and (q["kinds"].count("street") >= 2) == (c == "city streets")] for n in (3, 4) for c in ("city streets", "other")}.items()})
    main_ = [rail["lines"][k] for k in ("tracks.dat", "tracks4.dat")]
    rules["rail"] = dict(track_width=pieces["widths_by_texture"]["ws_traintrax1"], single_track=7.04, main_line_grade=dict(zip(("50", "90", "95", "100"), main_[0]["grade_over_60"])), main_line_radius=dict(zip(("1", "5", "25", "50"), main_[0]["radius"])),
                         path_point_spacing=main_[0]["spacing"], path_minus_surface=main_[0]["surface_minus_path"], ground_beside=pieces["ground"], headroom=main_[0]["headroom"], platforms=rail["platforms"])
    b = [r for r in struct["raised"] if r["length"] > 25]
    rules["bridges"] = {t: dict(count=len(s), length=Q([r["length"] for r in s]), height=Q([r["height"][1] for r in s]), deck=Q([r["deck"] for r in s if r["deck"]] or [0]), piers_per_100=Q([r["piers"] for r in s if r["piers"]] or [0]), without_piers=round(sum(not r["piers"] for r in s)/len(s), 2),
                               steepest=Q([r["grade"][1] for r in s]), join=Q([r["join_grade"][1] for r in s])) for t in ("highway", "road", "street") if (s := [r for r in b if r["type"] == t])}
    k = struct["tunnel"]
    rules["tunnels"] = dict(count=len(k), length=Q([r["length"] for r in k]), headroom=Q([r["headroom"][1] for r in k if r["headroom"][1]]), steepest=Q([r["grade"][1] for r in k]))
    rules["ramps"] = {q: cross["ramps"][q] for q in ("count", "length", "climb", "width", "steepest", "tightest")}
    rules["clearance_over_road"] = {k: v["height"] for k, v in cross["separated"].items()}
    rules["rail_classes"] = load("rail_classes.json")
    ref = load("refine.json")
    rules["width_choices"], rules["edges"], rules["banking"] = ref["width_choices"], ref["edges"], ref["outer_edge_raised_percent"]
    rules["width_changes_within_100"] = ref["width_changes_within_100"]
    rules["track_surfaces"] = {k: {q: v[q] for q in ("width", "slope", "beside", "near_traffic", "places")} for k, v in load("track_pieces.json").items()}
    OUT.write_text(json.dumps(rules, indent=1), "utf-8", newline="\n")
    print(json.dumps(rules["types"], indent=None)[:6000])
    print({k: v for k, v in rules.items() if k not in ("types", "regions")})


if __name__ == "__main__":
    main()
