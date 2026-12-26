"""Predict how a locked test place is built: predict.py A. Uses rules.json, surfaces measured elsewhere and basic facts only.

Facts used: kind, place, path points, and the nearest measured road beyond the margin.
Refuses to overwrite saved predictions.
"""
from collections import deque
from math import dist
import hashlib
import json
import sys

from common import CITIES, DATA, ROOT, World, load, network, save
from profiles import profiles

RULES = json.loads((ROOT/".claude/skills/world-connectivity/rules.json").read_text("utf-8"))


def continued(node, rows, nodes, links):
    """The nearest measured links reached along the route from a node."""
    by = {}
    for r in rows:
        for n in r["i"]:
            by.setdefault(n, []).append(r)
    seen, todo, found = {node}, deque([node]), []
    while todo and len(seen) < 3000:
        n = todo.popleft()
        for r in by.get(n, ()):
            if "width" in r and r["type"] != "off surface":
                found.append(r)
        if len(found) >= 6:
            break
        for q in links.get(n, ()):
            if q[0] not in seen:
                seen.add(q[0])
                todo.append(q[0])
    return found


def main():
    name = sys.argv[1]
    out = DATA/f"predictions_{name}.json"
    if out.exists():
        raise SystemExit(f"{out.name} exists; predictions are locked")
    nodes, links = network()
    rows = profiles()
    surfaces = load("surfaces.json")
    tests = load("holdout.json")["sets"][name]
    result = []
    for t in tests:
        p = dict(id=t["id"], kind=t["kind"], place=t["region"], x=t["x"], y=t["y"], expect={})
        e = p["expect"]
        k = t["kind"]
        if k in ("city road", "country road", "highway", "junction"):
            near = continued(t["node"], rows, nodes, links)
            types = [r["type"] for r in near]
            kind = max(sorted(set(types)), key=types.count) if types else ("highway" if k == "highway" else "street" if t["region"] in CITIES else "road")
            r = min((q for q in near if q["type"] == kind), key=lambda q: dist((q["x"], q["y"]), (t["x"], t["y"])), default=None)
            rule = RULES["types"][kind]
            reg = RULES["regions"].get(f"{t['region']} / {kind}")
            e["type"] = kind
            if r:
                same = [q for q in near if q["type"] == kind]
                e["surface"] = sorted({q["surface"] for q in same})
                if k == "junction":  # junction mouths use their own crossing texture beside the road's
                    e["surface"] = sorted({*e["surface"], *(b for q in load("network_stats.json")["surface_pairs"] for a, b in (q["pair"], q["pair"][::-1]) if a in e["surface"] and q["count"] > 10)})
                ws = {round(q["width"], 1) for q in same}
                for s in {q["surface"] for q in same}:
                    ws |= {w for w, share in RULES["width_choices"].get(f"{s} / {kind}", []) if share >= .04}
                e["width_choices"] = sorted(ws)
                p["continues"] = [round(r["x"]), round(r["y"]), r["surface"], r["width"]]
            e["grade_max"] = reg["grade"][2] if reg else rule["grade_percent"]["99"]
            kerbs = [.08 <= s["step"] <= .26 for q in near if q["type"] == kind for s in (q["L"], q["R"]) if s and s.get("next")]
            e["edge_step"] = [.08, .26] if kind == "street" or sum(kerbs) > len(kerbs)/2 else [-.06, .06]
            e["walk"] = [3.5, 10.5] if kind == "street" else None
            e["hidden_ground"] = sum(bool(q["below"]) and q["below"][0] < 3 for q in near) > len(near)/2
            e["seam_flush"] = True
            b = rule["bank_percent_3_to_20"]
            e["bank"] = [b[0], b[4]]
            e["tilt_max"] = rule["cross_tilt_percent"][2]
            if k == "junction":
                arms = t["arms"] if "arms" in t else len({q[0] for q in links.get(t["node"], ())})
                e["smallest_angle_min"] = RULES["junctions"]["smallest_angle"].get(str(arms), [33])[0]
                e["steepest_arm_max"] = RULES["junctions"]["steepest_arm"][3]
                e["one_level"] = True
                e["lights"] = RULES["junctions"]["lights"].get(f"{arms} arms, {'city streets' if kind == 'street' else 'other'}", 0) > .5
        elif k == "track":
            rule = RULES["types"]["track"]
            pieces = [(n, d["near_traffic"], v) for n, v in RULES["track_surfaces"].items() for q, d in [(v["places"], v)] if any(w[0] == t["region"] for w in q)]
            local = [n for n, _, _ in pieces]+[s["texture"] for s in surfaces if s["type"] == "track" and any(q[0] == t["region"] for q in s["places"])]
            e.update(type="track", surface=local or ["des_dirttrack1", "dirttracksgrass256"], width=[rule["width"][0], rule["width"][4]], grade_max=rule["grade_percent"]["99"], edge_step=[-.06, .06], walk=None,
                     hidden_ground=False, seam_flush=True, bank=[rule["bank_percent_3_to_20"][0], rule["bank_percent_3_to_20"][4]], tilt_max=rule["cross_tilt_percent"][2])
        elif k == "rail":
            from rail_classes import CLASS
            c = CLASS[t["name"]]
            q = RULES["rail_classes"][c]
            ws = list(q["strip_width"].values())
            e.update(track_width=[round(min(w[0] for w in ws)*.95, 2), round(max(w[4] for w in ws)*1.05, 2)], surface=q["surfaces"], grade_max=q["grade"][3], radius_min=q["radius"][0], path_minus_surface=[-.25, .25], covered=q["covered"] > .5 if c != "main line" else t["z"] < 0,
                     beside_level=[q["beside_6"][0]-.1, q["beside_6"][4]+.1])
            p["fact"] = c
        elif k == "bridge":
            q = RULES["bridges"]["road"]
            e.update(deck=[.25, 5.0], clearance_min=4.0, steepest_max=q["steepest"][4], join_max=q["join"][4], piers_per_100_max=q["piers_per_100"][4], ends_level=True)
        result.append(p)
    text = json.dumps(result, sort_keys=True)
    save(out.name, dict(rules_sha256=hashlib.sha256(json.dumps(RULES, sort_keys=True).encode()).hexdigest(), sha256=hashlib.sha256(text.encode()).hexdigest(), predictions=result))
    for p in result:
        print(p["id"], p["kind"], p["place"], p["expect"], p.get("continues"))


if __name__ == "__main__":
    main()
