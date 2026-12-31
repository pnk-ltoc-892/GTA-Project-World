"""The regions the owner removed on 2026-12-30: their plans, settings and tools wait here, apart from the work on the kept regions.

later.py write             make later/README.md again: what each removed region still needs
later.py back <region>     put the plan, settings and hand decisions of a region back in place, so that build_region.py builds it
later.py away <region>     take them out again

Nothing here is read while a kept region is built. config/region_plans.json names the regions under "later".
"""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
import pe_map_regions as areas  # noqa: E402
KINDS = ("highway", "ramp", "runway", "street", "road", "track", "rail")
PLANS = {1: ["07-basin-port-shore"], 2: ["09a-west-city"], 3: ["09a-west-city", "09b-northern-towns"], 4: ["09b-northern-towns"], 5: ["06-central-city", "09b-northern-towns"], 9: ["07-basin-port-shore", "06-central-city"], 10: ["07-basin-port-shore"], 14: ["06-central-city"], 15: ["06-central-city", "07-basin-port-shore"], 8: ["07-basin-port-shore", "06-central-city"], 12: ["09b-northern-towns"], 13: ["06-central-city"]}
OWN = {"06-central-city", "09a-west-city", "09b-northern-towns"}  # 07 also holds Basin town, which is kept, so it stays in place


def places(region):
    """[(where it lies when built, where it waits)]"""
    out = [(ROOT/f"docs/state/region-plans/{region}.md", ROOT/f"later/plans/{region}.md"), (ROOT/f"config/region_settings/{region}.json", ROOT/f"later/settings/{region}.json"), (ROOT/f"tools/city-rules/by_hand/{region}.py", ROOT/f"later/tools/by_hand/{region}.py")]
    if region == "09a-west-city":
        out.append((ROOT/"tools/city-rules/by_hand/north-hw1.json", ROOT/"later/tools/by_hand/north-hw1.json"))
    return out


def move(region, back):
    if region not in OWN:
        raise SystemExit(f"{region} does not wait here; one of {sorted(OWN)}")
    pairs = [(b, a) if back else (a, b) for a, b in places(region)]
    if clash := [str(b) for a, b in pairs if a.exists() and b.exists()]:
        raise SystemExit(f"Already there, nothing moved: {clash}")
    for a, b in pairs:
        if a.exists():
            b.parent.mkdir(parents=True, exist_ok=True)
            a.rename(b)
            print(a.relative_to(ROOT), "->", b.relative_to(ROOT))
    file = ROOT/"config/region_plans.json"
    plans = json.loads(file.read_text("utf-8"))
    now = [r for r in plans["later"] if r != region]+([] if back else [region])
    text = file.read_text("utf-8")
    start = text.index('"later": ')
    end = text.index("]", start)+1
    file.write_text(text[:start]+'"later": '+json.dumps(sorted(now))+text[end:], "utf-8", newline="\n")


def table(head, rows):
    return ["| "+" | ".join(head)+" |", "|"+"---|"*len(head), *("| "+" | ".join(str(c) for c in r)+" |" for r in rows), ""]


def write():
    plans = {p: json.loads(gzip.open(ROOT/f"data/region-plans/{p}.json.gz").read()) for p in sorted({q for v in PLANS.values() for q in v})}
    trim = json.loads((ROOT/"analysis/latest_map/trim.json").read_text("utf-8"))
    spec = {n: q for r in json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))["regions"] for n, q in r["places"].items()}
    shown = json.loads(gzip.open(ROOT/"data/road-network/viewer/latest.json.gz").read())
    facts, held = shown["facts"], {n: defaultdict(list) for n in PLANS}
    def put(x, y, what, value):
        n = areas.region_at(x, y)
        if n in held:
            held[n][what].append(value)
    for plan in plans.values():
        for r in plan["routes"]:
            m = r["points"][len(r["points"])//2]
            for w in r["works"]:
                put(m[0], m[1], w[0], abs(w[2]-w[1]))
        for p in plan["plots"]:
            put(*p["ring"][0], "plots", p["id"])
        for q in plan["lots"]:
            put(q["front"][0], q["front"][1], "uses", q["use"])
        for q in plan["essential"]:
            put(*q["at"], "services", q["service"])
        for q in plan["sites"]:
            put(*q["at"], "sites", f"{q['type']} at {q['at'][0]:.0f}, {q['at'][1]:.0f}")
        for q in plan["interchanges"]:
            put(*q["at"], "crossings", f"{q['at'][0]:.0f}, {q['at'][1]:.0f}: {q['drawn']}")
        for q in plan["issues"]:
            put(*q["at"], "issues", (q["at"], q["what"], q["do"]))
        for q in plan["areas"]:
            blocks = {p["id"]: p["ring"][0] for p in plan["plots"]}
            if q["blocks"] and q["blocks"][0] in blocks:
                put(*blocks[q["blocks"][0]], "places", q["place"])
    out = ["# Regions kept for later", "", "The owner removed these regions on 2026-12-30 to finish a smaller world first. **Only the area was cut, not what the world needs.** All rules hold for them as for every other region, and nothing of them was deleted: the terrain and everything built there stays in the game.", "",
           "Made by `later/tools/later.py write` from the region plans. The regions and their numbers are those of the map viewer.", "", "## Rules that hold here too", "",
           "Read them when a region comes back: [direction.md](../docs/rules/direction.md), [city-rules.md](../docs/rules/city-rules.md), [build-procedure.md](../docs/guides/build-procedure.md), [LEARNINGS.md](../docs/LEARNINGS.md). In short:", "",
           "- Highways connected; joints, bends and compact interchanges copied from real ones; stripes along the road; trucks fit below every bridge.", "- No plants or objects on or close to highways, bridges and intersections (`config/object_rules.json`).", "- Houses by neighbourhood, facing their road, with mixed ground around them, and no gaps at plot edges.",
           "- Complete cities: parks, malls, parking, fuel, food, activity areas in proportion to their size.", "- Countryside: fuel, grocery, food, beach stops and farms every few road segments, first at the borders of finished regions.", "- Traffic and walkers everywhere. Bullworth gets no road link; the islands west of West city are off-road only.", "",
           "## Bring a region back", "", "1. Mark it as Retain in the map viewer.", "2. `later/tools/later.py back <plan>` for the plans 06, 09a and 09b. Plan 07 is still in place, because Basin town is kept and belongs to it.", "3. The sea lies between it and the rest: plan a bridge, or move the channel (`EDGE` in `tools/pe_map_regions.py`, `tools/pe_sea_border.py`).", "4. Take its highways out of `LEFT` in `tools/pe_layout_trim.py`, and the region out of `NORTH` or `QUIET` in `tools/pe_map_regions.py`.", "5. Give it a round (`wave`) in `config/region_plans.json`, then run `pe_map_build.py` and go on with [build-procedure.md](../docs/guides/build-procedure.md).", ""]
    names = {r["id"]: r for r in areas.regions()}
    away = Counter()
    for kind, _, p, n in trim["later"]:
        away[n, KINDS[kind]] += sum(((a[0]-b[0])**2+(a[1]-b[1])**2)**.5 for a, b in zip(p, p[1:]))/1000
    built = lambda n: facts[str(n)]
    out += ["## At a glance", ""]+table(["Region", "Highways and ramps, km", "Streets and roads, km", "Tracks, km", "Rails, km", "Buildings to build", "Stands already"], [[f"{n}. {names[n]['name']}", round(away[n, 'highway']+away[n, 'ramp'], 1), round(away[n, 'street']+away[n, 'road'], 1), round(away[n, 'track'], 1), round(away[n, 'rail'], 1), built(n)["buildings"][1], f"{built(n)['stands'][0]} km of roads, {built(n)['buildings'][0]} buildings"] for n in sorted(areas.NORTH)])
    out += ["Highways drawn as two lines count twice.", ""]
    tell = lambda q: ", ".join(f"{k} {v}" if v > 1 else k for k, v in Counter(q).most_common())
    for n in sorted(areas.NORTH):
        h, r = held[n], names[n]
        out += [f"## {n}. {r['name']}", "", f"{r['look'].capitalize()}, {r['km2']} km² of land, middle at {r['at'][0]}, {r['at'][1]}. Plans: "+", ".join(f"[{p}]({'plans' if p in OWN else '../docs/state/region-plans'}/{p}.md)" for p in PLANS[n])+".", ""]
        for place in dict.fromkeys(h["places"]):
            if place in spec:
                out.append(f"- **{place}** resembles {spec[place]['resembles']}.")
        if h["plots"]:
            out.append(f"- **Blocks:** {len(h['plots'])}. **Buildings:** {len(h['uses'])}: {tell(h['uses'])}.")
        if h["services"]:
            out.append(f"- **Services:** {tell(h['services'])}.")
        marks = [f"{q[2]} at {q[0]:.0f}, {q[1]:.0f}" for q in shown["places"] if q[3] == n]
        for text, rows in (("Special places", list(dict.fromkeys([*h["sites"], *marks]))), ("Interchanges, to be made compact", h["crossings"])):
            if rows:
                out.append(f"- **{text}:** {'; '.join(rows)}.")
        if h["bridge"] or h["tunnel"]:
            out.append(f"- **Bridges:** {len(h['bridge'])}, {sum(h['bridge'])/1000:.1f} km. **Tunnels:** {len(h['tunnel'])}, {sum(h['tunnel'])/1000:.1f} km, before the layout rules shorten them.")
        if h["issues"]:
            out.append(f"- **Solve first:** {len(h['issues'])} places, for example "+"; ".join(f"{q[0][0]:.0f}, {q[0][1]:.0f}: {q[1]} ({q[2]})" for q in h["issues"][:4])+". All are in the plan.")
        out.append("")
    out += ["## Open land on the kept side", "", "The edge follows the rivers, so these regions stay in the kept world as open land. Half-built roads are finished there; the new lines and buildings of the plan wait here.", ""]
    cut = defaultdict(Counter)
    for plan in plans.values():
        for r in plan["routes"]:
            m = r["points"][len(r["points"])//2]
            n = areas.region_at(m[0], m[1])
            if n in areas.QUIET:
                cut[n][r["kind"]] += r["left"]/1000
    out += table(["Region", "Planned lines, km", "Blocks", "Buildings", "Special places"], [[f"{n}. {names[n]['name']}", ", ".join(f"{k} {v:.1f}" for k, v in cut[n].most_common()), len(held[n]["plots"]), len(held[n]["uses"]), "; ".join(held[n]["sites"]) or "none"] for n in sorted(areas.QUIET)])
    out += ["## Where the roads go on", "", "Planned lines of the kept world that were cut back or left out because they lead into a removed region or to open land. Paved ones and rails; tracks are in `analysis/latest_map/trim.json`.", ""]
    ends = defaultdict(list)
    for kind, name, p, n in trim["go"]:
        if kind != 5:
            ends[KINDS[kind], name].append((n, p))
    out += table(["Line", "Type", "Region", "From", "To"], [[name, kind, ", ".join(str(q) for q in dict.fromkeys(q[0] for q in v)), "{:.0f}, {:.0f}".format(*v[0][1][0]), "{:.0f}, {:.0f}".format(*v[-1][1][-1])] for (kind, name), v in sorted(ends.items(), key=lambda q: (KINDS.index(q[0][0]), q[0][1]))])
    out += ["## Tools only these regions need", "", "None of them is needed for the kept world, so they are not made now. They belong into `later/tools/`.", ""]
    out += table(["Tool", "For", "State"], [["Hand decisions `by_hand/06`, `09a`, `09b` and `north-hw1.json`", "Central city, West city, the northern towns", "Made, in `later/tools/by_hand/`"],
        ["Settings of their trial runs", "The same three", "Made, in `later/settings/`. West city's trial was solved up to installing"],
        ["Path finder for highways: the gentlest line between two fixed ends", "Upstate east shore and Bay peninsula. 22 of the shore's 45 highway pieces climb too steeply on the drawn line", "To make"],
        ["Tunnel entrances and insides of 40 and longer", "Central city's plan, Bay peninsula", "To make"], ["Copier for a harbour with its ships' basin", "North-east port, West city", "To make"],
        ["Snow setting around desert towns", "High town and Highway town", "To make"], ["Halves of a large city: cut at y 9700", "Central city, 150 blocks", "`tools/city-rules/split_region.py` does it"]])
    out += ["## Notes from the earlier plan", "", "- **High town, Highway town, Cape town:** a trial of roads and city has run through. 8 of 14 blocks are small and get joined.", "- **North-east port:** two interchanges: 15776, 12169 is 71% built and only finished; 14453, 11295 is new and gets the compact form.",
            "- **Central city:** the trial showed a downtown that is too low and too few lamps; see [its trial](plans/06-central-city-trial.md).", "- **Upstate east shore:** the hardest place of the map. Tunnels stay only where the path finder finds no gentle line.", "- **Airports:** one for Central city and one for West city (-1701, 9478), each copied whole from an original."]
    (ROOT/"later/README.md").write_text("\n".join(out)+"\n", "utf-8", newline="\n")
    print("later/README.md", len(out), "lines")


if __name__ == "__main__":
    if sys.argv[1:] == ["write"]:
        write()
    elif len(sys.argv) == 3 and sys.argv[1] in ("back", "away"):
        move(sys.argv[2], sys.argv[1] == "back")
    else:
        raise SystemExit(__doc__)
