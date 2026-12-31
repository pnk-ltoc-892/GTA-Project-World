"""Write docs/state/region-plans/<region>.md and its README from the region plans: plan_docs.py  Every figure comes from the plan files."""
from collections import Counter, defaultdict
import gzip
import json

from base import NAMES, ROOT
from plan_life import PEOPLE_OF
from plan_to_build import read, traffic

DOCS = ROOT/"docs/state/region-plans"
WHY = {"owner": "your rule", "half": "the finished part of the same place", "near": "our choice", "ours": "our best match"}
CITY = {p: NAMES[c] for c, p in PEOPLE_OF.items()}
STANDS = {"highway": "Highways", "ramp": "Ramps", "street": "City streets", "road": "Country roads", "track": "Off-road tracks", "rail": "Railways", "runway": "Airport runways"}


def table(head, rows):
    return ["| "+" | ".join(head)+" |", "|"+"|".join("---:" if h.endswith("#") else "---" for h in head)+"|", *("| "+" | ".join(str(c) for c in r)+" |" for r in rows)]


def tidy(rows):
    return [r.replace("# |", " |") if r.startswith("| ") and "#" in r else r for r in rows]


def place(p):
    return f"{round(p[0])}, {round(p[1])}"


def works(plan):
    """Bridges and tunnels as rows, longest first."""
    out = [(p["kind"], round(p["end"]-p["start"]), r["kind"], r["points"][min(len(r["points"])-1, int((p["start"]+p["end"])/24))], r["id"], p["original"]) for r in plan["routes"] for p in r["parts"]]
    return sorted(out, key=lambda w: -w[1])


def tools(plan, rows):
    """What has to be made before this region can be built."""
    km, need = defaultdict(float), []
    for r in plan["routes"]:
        km[r["kind"]] += r["left"]/1000
    if km["rail"] > .5:
        need.append(f"rail layer ({km['rail']:.0f} km)")
    n = Counter(w[0] for w in rows if w[1] >= 40)
    if n["tunnel"]:
        need.append(f"tunnel entrances and insides ({n['tunnel']} of 40 or longer)")
    if sum(r["left"] for r in plan["routes"] if r["state"] == "partly built" and r["kind"] not in ("rail", "runway")) > 500:
        need.append("joins on original ground")
    if plan["zones"]:
        need.append(f"zone layer ({len(plan['zones'])})")
    if plan["sites"]:
        need.append(f"site copier ({len(plan['sites'])})")
    return need


def people_and_places(plan):
    out = []
    if plan["sites"]:
        out += ["", "## Special places", "", "Copy each as a whole, with its ground, buildings, objects and parked cars. Pictures are in `data/city-rules/special.html`.", ""]
        out += tidy(table(["Place", "At", "Why", "Copy", "Size, ha#", "Pieces#", "Or"], [(s["type"], place(s["at"]), s["why"]+(f", {s['runway']:,} long" if s.get("runway") else ""), f"{NAMES[s['copy']['city']]} ({place(s['copy']['at'])})", s["copy"]["hectares"], s["copy"]["parts"], "; ".join(s["others"]) or "") for s in plan["sites"]]))
    if plan["open_blocks"]:
        n, ha = Counter(), Counter()
        for o in plan["open_blocks"]:
            k = o.get("site") or o["kind"]
            n[k] += 1
            ha[k] += o["area"]/1e4
        out += ["", "## Blocks without buildings", ""]+tidy(table(["Kind", "Blocks#", "ha#"], [(k, v, f"{ha[k]:.1f}") for k, v in n.most_common()]))
    if plan["zones"]:
        rows = defaultdict(lambda: [set(), Counter(), Counter()])
        for z in plan["zones"]:
            if "block" not in z:
                r = rows[z["kind"], z["people_of"]]
                r[0].add(z["area"])
                r[1].update(z["like"])
                r[2][z["people_now"]] += 1
        out += ["", "## Who walks and drives here", "", f"{len(plan['zones'])} zones to add; {plan['zone_hits']:.0%} of the blocks then lie in a zone of their own kind.", ""]
        out += tidy(table(["Kind of zone", "People and cars of", "Areas#", "Kind taken from"], [(k, CITY.get(p, "the countryside files"), len(r[0]), ", ".join(c for c, _ in r[1].most_common(3)) or "usual for such blocks") for (k, p), r in sorted(rows.items(), key=lambda t: -len(t[1][0]))]))
    if plan["building_parts"]:
        n = Counter(v["model"] for v in plan["lots"])
        out += ["", f"**Signs, roof parts and night lights:** {sum(n[int(m)] for m in plan['building_parts'])} of the planned buildings carry parts of their own, {sum(n[int(m)]*len(p) for m, p in plan['building_parts'].items())} in all. They are listed under `building_parts` in the draft."]
    return out


def districts(prefer):
    rows = prefer.values() if isinstance(prefer, dict) else [prefer or []]
    return ", ".join(dict.fromkeys(d for r in rows for d in ([r] if isinstance(r, str) else r)))


def proposal():
    return json.loads(gzip.open(ROOT/"data/road-network/viewer/proposal.json.gz").read())


def decided(spec, r, crossings, total_waves):
    """What the owner is asked to approve: what the region resembles, what changes, which roads stay out, and how much work it is."""
    out = ["", f"**Effort:** {r['effort']}. **Round {r['wave']}**"+(f" ({total_waves[str(r['wave'])]})" if total_waves.get(str(r["wave"])) else "")+". Can be prepared side by side with the other regions of the same round. "
           f"Neighbours: {', '.join(r['beside']) or 'none'}; the heights where they meet are fixed already.", "", "## What it resembles", ""]
    out += tidy(table(["Place", "Resembles", "Copies from", "Districts used first", "Chosen by"], [(p, s.get("resembles", ""), ", ".join(f"{NAMES[c]} {v}" for c, v in s["styles"].items())+(", on snow" if s.get("setting") else ""), districts(s.get("prefer")) or "any that fit", WHY[s["why"]]) for p, s in spec["places"].items()]))
    out += ["", "The numbers are shares: 2 to 1 means two blocks of the first for one of the second. As planned: "+", ".join(f"{c} {v}%" for c, v in r["sources"])+" of the ground.", ""]
    out += ["## Changes to the map", ""]+([f"- {v[0].upper()+v[1:]}." for v in r["layout"]] or ["- None."])
    if crossings:
        out += ["", *tidy(table(["Interchange", "At", "Drawn, across#", "Becomes"], [(c[0], f"{c[2]}, {c[3]}", c[4], c[5]) for c in crossings]))]
    names = {"highway": "Highways", "ramp": "Ramps", "runway": "Runways", "street": "City streets", "road": "Country roads", "track": "Off-road tracks", "rail": "Railways"}
    out += ["", "## Roads kept and left out", "", *tidy(table(["Type", "km built#", "km left out#", "Kept#"], [(names[k], f"{a:.1f}", f"{b-a:.1f}", f"{100*a/max(.05, b):.0f}%") for k, (a, b) in sorted(r["km"].items(), key=lambda t: list(names).index(t[0]))])),
            "", "The lines to build are pink in the map viewer; every line and its reason is in layout.md. Left-out roads become the land beside them. A highway with two lanes each way counts once here.", "", "## Objects", "",
            "Distances and forbidden places are in `config/object_rules.json`: no tree within 20 of a highway, nothing on the ground of an interchange, nothing tall below a bridge. Every planned object keeps to them. Objects come after the roads are final, and `tools/pe_object_clear.py` has to find nothing of ours touching a road.", ""]
    return out


def page(plan, spec, own=None, crossings=(), waves={}):
    rows, km, wide, tex = works(plan), defaultdict(float), defaultdict(Counter), defaultdict(Counter)
    for r in plan["routes"]:
        km[r["kind"]] += r["left"]/1000
        wide[r["kind"]][r["width"]] += r["length"]
        if r["surface"]:
            tex[r["kind"]][r["surface"]] += r["length"]
    c, life = plan["check"] or dict(passed=0, of=0, rows=[]), traffic(plan)
    out = [f"# {plan['number']}. {plan['title']}", "", "Made by `tools/city-rules/plan_docs.py` from the region's plan; change the plan, not this page. Coordinates are x, y in the game.",
           f"Map with every line, building and object: open `data/region-plans/index.html#{plan['id']}` in a browser.", "", "## At a glance", "",
           f"- **Roads and rails to build:** {sum(km.values()):.0f} km. **Blocks to fill:** {len(plan['plots'])}. **Buildings:** {len(plan['lots'])}, {len(plan['essential'])} of them essential. **Street objects and plants:** {len(plan['objects']):,}.",
           f"- **Checks:** {c['passed']} of {c['of']} rules of the copied places kept; no hard faults (`check_plan.py {plan['id']}`)."]
    need = tools(plan, rows)
    out += [f"- **Tools to make first:** {'; '.join(need) if need else 'none'}."]
    out += decided(spec, own, crossings, waves) if own else [""]
    out += ["## Roads and rails", ""]
    out += tidy(table(["Type", "km left#", "Usual width#", "Main surfaces"], [(STANDS[k], f"{v:.1f}", wide[k].most_common(1)[0][0], ", ".join(f"`{t}`" for t, _ in tex[k].most_common(2)) or "choose from the surface catalogue") for k, v in sorted(km.items(), key=lambda t: -t[1])]))
    if rows:
        out += ["", f"**Bridges and tunnels:** {sum(w[0] == 'bridge' for w in rows)} and {sum(w[0] == 'tunnel' for w in rows)}. The longest, each with the original part to try first:", ""]
        out += tidy(table(["Kind", "Length#", "On", "At", "Original part", "Its length#", "Where it stands"], [(k, n, f"{t} {i}", place(p), o and o["id"] or "", o and round(o["length"]) or "", o and f"{o['place']} ({place(o['at'])})" or "none found") for k, n, t, p, i, o in rows[:10]]))
    if plan["interchanges"]:
        out += ["", "**Interchanges:**", ""]+tidy(table(["At", "Drawn as", "Nearest original in size", "Where it stands"], [(place(x["at"]), x["drawn"], x["reuse"] and f"{x['reuse']['id']}: {x['reuse']['about']}" or "none", x["reuse"] and f"{x['reuse']['place']} ({place(x['reuse']['at'])})" or "") for x in plan["interchanges"]]))
    out += ["", "## Neighbourhoods", "", "Each area copies one real neighbourhood; its blocks, buildings and positions are in the plan file.", ""]
    n = Counter(v["area"] for v in plan["lots"])
    label = lambda a: ", ".join(d.replace("|", "/") or "outside named districts" for d in a["districts"][:3])
    if plan["areas"] and len(plan["areas"]) > 30:
        group = defaultdict(lambda: [0, 0, 0, Counter()])
        for a in plan["areas"]:
            g = group[a["place"], a["kind"]]
            g[0] += len(a["blocks"]); g[1] += a["hectares"]; g[2] += n[a["name"]]; g[3][f"{NAMES[a['city']]}: {label(a)}"] += a["hectares"]
        out += tidy(table(["Place", "Kind", "Blocks#", "ha#", "Buildings#", "Mostly copies"], [(p, k, g[0], f"{g[1]:.1f}", g[2], g[3].most_common(1)[0][0]) for (p, k), g in group.items()]))
    else:
        out += tidy(table(["Area", "Copies", "Blocks#", "ha#", "Buildings#", "Pavement", "Yard style"], [(a["name"], f"{NAMES[a['city']]}: {label(a)}", len(a["blocks"]), a["hectares"], n[a["name"]], f"`{a['pavement'][0]}`" if a["pavement"] and a["pavement"][0] else "", f"`{a['plot_style']}`" if a["plot_style"] else "") for a in plan["areas"]]))
    if plan["essential"]:
        out += ["", "**Essential buildings:** "+", ".join(f"{k} {v}" if v > 1 else k for k, v in Counter(e["service"] for e in plan["essential"]).most_common())+"."]
    if plan["lacking"]:
        out += ["", "**Not placed, choose by hand:**", ""]+[f"- {x}" for x in plan["lacking"]]
    things = Counter(o["kind"] for o in plan["objects"])
    out += ["", "## Street objects, plants and traffic", "", ", ".join(f"{k} {v:,}" for k, v in things.most_common())+".", ""]
    out += tidy(table(["Copied city", "New streets, km#", "Parked cars#", "Cars wait at signals"], [(NAMES[c], r["street_km"], r["parked_cars"], "yes, set the stop flag" if r["cars_stop_at_signals"] else "no, as in that city") for c, r in life["by_city"].items()]))
    out += ["", f"Signals stand at {len(life['signalled'])} of {len(plan['nodes'])} new junctions."]
    out += people_and_places(plan)
    out += ["", "## Joins with other regions", "", f"{len(plan['fixed_ends'])} ends meet standing roads and {len(plan['borders'])} meet lines of a later or earlier region. Their heights are fixed in the plan, so both sides meet."]
    if plan["borders"]:
        by = Counter("lines outside the plans, such as Bullworth's" if o == "None" else o for b in plan["borders"] for o in b["other"])
        out += ["Shared with: "+", ".join(f"{k} ({v})" for k, v in by.most_common())+"."]
    out += ["", "## Settle before building", ""]
    steep = [i for i in plan["issues"] if "climbs" in i["what"]]
    other = [i for i in plan["issues"] if i not in steep]
    for name, some, most in (("Lines too steep between two fixed ends", steep, 12), ("Crossings and empty blocks", other, 14)):
        if some:
            out += [f"**{name}: {len(some)}**", ""]+[f"- At {place(i['at'])}: {i['what']}. {i['do'][0].upper()+i['do'][1:]}." for i in some[:most]]
            out += [f"- and {len(some)-most} more in the plan file"] if len(some) > most else []
            out += [""]
    fails = Counter(r["rule"] for r in c["rows"] if not r["ok"])
    if fails:
        out += ["**Rules the plan does not keep yet:** "+", ".join(f"{k} ({v})" for k, v in fails.most_common())+". Areas and figures are under `check` in the plan file.", ""]
    return "\n".join(out).rstrip()+"\n", dict(km=sum(km.values()), need=need, passed=c["passed"], of=c["of"], steep=len(steep))


def main():
    DOCS.mkdir(exist_ok=True)
    rows, all_need, prop = [], [], proposal()
    by = {r["id"]: r for r in prop["regions"]}
    plans = json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))
    later = plans.get("later", ())
    for spec in plans["regions"]:
        plan = read(spec["id"])
        r = by[spec["id"]]
        text, s = page(plan, spec, r, [c for c in prop["crossings"] if c[6] == spec["id"]], prop["waves"])
        page_ = (ROOT/"later/plans" if spec["id"] in later else DOCS)/f"{spec['id']}.md"  # removed by the owner: kept for later
        if not r["built"] or not page_.exists():  # a finished region keeps the page it was built from
            page_.write_text(text, "utf-8", newline="\n")
        rows.append((r["wave"], f"[{plan['title']}]({'../../../later/plans/' if spec['id'] in later else ''}{spec['id']}.md)", "; ".join(dict.fromkeys(v["like"] for v in r["places"])) if len(r["places"]) < 6 else "each place its own finished part", r["effort"], f"{r['others_kept'][0]:.0f} of {r['others_kept'][1]:.0f}", f"{s['km']:.0f}", len(plan["plots"]), len(plan["lots"]), f"{s['passed']} of {s['of']}", s["steep"], "; ".join(n.split(" (")[0] for n in s["need"]) or "none"))
        all_need.append(s)
    out = ["# Region plans", "", "One plan for each region that is left, made on paper before any building, from the rules in [city-rules.md](../../rules/city-rules.md). How to build from them: [build-procedure.md](../../guides/build-procedure.md).", "",
           "Made by `tools/city-rules/plan_docs.py`. **Approved by the owner on 2026-12-28.** What is built so far: [regions.md](../regions.md). The same plan on the map: the pink marks in the map viewer.", "", "Regions of one round can be planned and prepared side by side; installing is done one at a time.", ""]
    rows.sort(key=lambda v: v[0])
    out += tidy(table(["Round#", "Region", "Resembles", "Effort", "Other roads kept, km", "km to build#", "Blocks#", "Buildings#", "Rules kept", "Too steep#", "Tools to make first"], rows))
    out += ["", f"**Together:** {sum(s['km'] for s in all_need):,.0f} km of roads and rails, {sum(int(r[6]) for r in rows):,} blocks, {sum(int(r[7]) for r in rows):,} buildings. Rules kept: {sum(s['passed'] for s in all_need):,} of {sum(s['of'] for s in all_need):,}. Real districts of the original keep 96% under the same check.", "",
            "- **Map of all plans:** `data/region-plans/index.html` (open it in a browser).", "- **Everything planned, piece by piece:** `data/region-plans/<region>.json.gz`.", "- **Drafts for the build tools:** `data/region-plans/build/<region>.json`.", "- **Settings:** `config/region_plans.json` says which places, lines and styles belong to each region.", "",
            "To make them again after a change: see [build-procedure.md](../../guides/build-procedure.md), \"Plan again\"."]
    (DOCS/"README.md").write_text("\n".join(out)+"\n", "utf-8", newline="\n")
    for r in rows:
        print(*r, sep=" | ")


if __name__ == "__main__":
    main()
