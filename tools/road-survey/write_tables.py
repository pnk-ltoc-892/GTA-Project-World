"""Write the skill's surface tables from measured data."""
from collections import Counter, defaultdict

from common import ROOT, load

OUT = ROOT/".claude/skills/world-connectivity/surfaces.md"


def main():
    s, net, ref, pieces, rail = load("surfaces.json"), load("network_stats.json"), load("refine.json"), load("track_pieces.json"), load("rail_classes.json")
    best = {}
    for r in s:
        if r["texture"] not in best or r["km"] > best[r["texture"]]["km"]:
            best[r["texture"]] = r
    total = Counter()
    for r in s:
        total[r["texture"]] += r["km"]
    lines = ["# Surfaces", "", "Written by `tools/road-survey/write_tables.py` from measured data; don't edit the tables by hand. All figures are measured [M]. Texture names are lower case; look the piece up by its model.", "",
             "## Continuing an existing surface", "",
             "1. Take the **end edge** of the existing road: its exact points, not only its centre and width. New points must equal the old ones.",
             "2. Take over the texture, the texture dictionary of the model, the number of texture strips across, and the texture position at the edge, so markings run on.",
             "3. Repeat the texture at the lengths below. Half of the road is usually one strip 5 wide, mirrored for the other half.",
             "4. Take over direction and slope at the end, then change them gradually (limits in SKILL.md).",
             "5. Take over kerb, pavement and verge. End them only as described in connections.md.",
             "6. Prefer a width the surface already has (table). Taper between widths over one or two pieces [I].", "",
             "## Road, street and highway surfaces", "", "`Along` and `across` are the length one texture repeat covers. `Widths` are the usual choices with their share of length.", "",
             "| Texture | Main use | km | Widths | Along | Across | Ground or pavement beside it | Main places | Example |", "|---|---|---:|---|---:|---:|---|---|---|"]
    n = 0
    for t, r in sorted(best.items(), key=lambda q: -total[q[0]]):
        if r["type"] == "track" or total[t] < 2 or "crossing" in t or "crosswalk" in t:
            continue
        n += 1
        w = ref["width_choices"].get(f"{t} / {r['type']}")
        ws = ", ".join(f"{a:g} ({b:.0%})" for a, b in w if b >= .05) if w else f"{r['width'][1]:g}"
        x, y = r["example"][0]
        lines.append(f"| `{t}` | {r['type']} | {total[t]:.0f} | {ws} | {r['along'][1] if r['along'] else ''} | {r['across'][1] if r['across'] else ''} | {', '.join('`'+e[0]+'`' for e in r['edge'][:2])} | {', '.join(p[0] for p in r['places'][:2])} | ({x}, {y}) |")
    lines += ["", "## Off-road surfaces", "", "Width is the middle half. `Traffic` is the share laid near traffic points; low means scenery tracks.", "", "| Texture | Width | Slope, middle / 90% | Traffic | Main places | Example |", "|---|---|---|---:|---|---|"]
    seen = set()
    for t, v in pieces.items():
        if v["cuts"] < 30 or t in ("rcstones1", "roadtotowerargalt"):
            continue
        seen.add(t)
        x, y, _ = v["example"]
        lines.append(f"| `{t}` | {v['width'][1]:.0f} to {v['width'][3]:.0f} | {v['slope'][0]:.0f} / {v['slope'][1]:.0f}% | {v['near_traffic']:.0%} | {', '.join(p[0] for p in v['places'][:2])} | ({x}, {y}) |")
    for r in s:
        if r["type"] == "track" and r["km"] > .3 and r["texture"] not in seen:
            x, y = r["example"][0]
            lines.append(f"| `{r['texture']}` | {r['width'][0]:.0f} to {r['width'][2]:.0f} | - | 100% | {', '.join(p[0] for p in r['places'][:2])} | ({x}, {y}) |")
    lines += ["", "## Rail surfaces", "", "`Strip` is the width of the texture strip under the path point; a main-line track is several strips, 7 wide in all.", "", "| Class | Surfaces | Strip | Ceiling | Curve radius, tight 5% / middle |", "|---|---|---|---|---|"]
    for c, v in rail.items():
        lines.append(f"| {c} | {', '.join('`'+t+'`' for t in v['surfaces'])} | {', '.join(str(w[2]) for w in v['strip_width'].values())} | {v['headroom'][0] or 'open'} | {v['radius'][1]:.0f} / {v['radius'][3]:.0f} |")
    lines += ["", "Ballast beside main-line track: `ws_traingravel`, `ws_traingravelblend`, `sw_traingravelb1`, `traingravel`.", "",
              "## Surfaces that meet along one route", "", "Only pairs of different road surfaces seen meeting at three places or more, with both used for over 1.5 km. Use these for standalone networks. `New model` is the share where the change falls on a model boundary; a low share means the change is drawn inside one piece.", "",
              "| First | Second | Places | New model | Example |", "|---|---|---:|---:|---|"]
    for p in net["surface_pairs"]:
        a, b = p["pair"]
        if total[a] > 1.5 and total[b] > 1.5 and "shadow" not in a+b:
            e = p["examples"][0]
            lines.append(f"| `{a}` ({best[a]['type']}) | `{b}` ({best[b]['type']}) | {p['count']} | {p['at_model_change']:.0%} | ({e[0]}, {e[1]}) |")
    lines += ["", "**Textures made for a change of surface:** `tar_1line256hvtodirt` and `des_roadedge1` (tar to dirt), `tar_1line256hvblenddrt` (tar with dirt edges), `roadyellowgrassblend` and `roadnjgrassblend` (road to grass), `road_blanktrans128hv`, `rcroadtrans`, `vegasroad2totar`, `hiwayend_256`, `dirttracksgrass256tosnow` (dirt to snow). Repeat none of these along a road: they are for one piece only.", ""]
    OUT.write_text("\n".join(lines), "utf-8", newline="\n")
    print("road surfaces", n, "lines", len(lines))


if __name__ == "__main__":
    main()
