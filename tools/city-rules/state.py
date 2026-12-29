"""What is done, partly done and missing on the whole map: state.py   Writes data/region-plans/state.json and docs/whole-map-state.md.

Reads the map viewer's fresh data (pe_map_build.py), the city survey and the region plans. Run it after every region.
"""
from collections import Counter, defaultdict
import gzip
import json

from base import ROOT, survey
import plan_routes as R

KINDS = ("highway", "road", "street", "track", "rail", "runway")
DOCS = ROOT/"docs"


def lines():
    """Kilometres by place, kind and state. Lines inside areas we built count as built."""
    boxes = json.loads((ROOT/"config/city_survey.json").read_text("utf-8"))["fill_areas"]
    ours = R.settings()["built_route_areas"]
    types, regions = R.read("meta")["types"], R.read("meta")["regions"]
    out = defaultdict(lambda: defaultdict(lambda: [0., 0.]))
    for s in R.read("segments"):
        x, y = s[11][1] if len(s[11]) > 1 else s[11][0]
        place = next((p for p, (a, b, c, d) in boxes.items() if a <= x <= c and b <= y <= d), None) or (s[6] if isinstance(s[6], str) else regions[s[6]])
        kind = {"ramp": "highway"}.get(R.KIND[types[s[1]]], R.KIND[types[s[1]]])
        row = out[place][kind]
        done = s[3] if s[2] in (0, 3) or s[7] in ours else s[4] if s[2] == 2 else 0
        row[0] += done/1000
        row[1] += s[3]/1000
    return out


def main():
    km, blocks = lines(), defaultdict(Counter)
    for b in survey("blocks.json"):
        blocks[b["place"]][b["state"]] += 1
    edges = Counter()
    for u in R.read("unfinished"):
        edges[u[2] if isinstance(u, list) and len(u) > 2 and isinstance(u[2], str) else "all"] += 1
    built = set(R.settings()["built_already"])
    planned = {p: r["id"] for r in R.settings()["regions"] for p in r["places"]}
    rows = []
    for place in sorted({*km, *blocks}):
        k, b = km.get(place, {}), blocks.get(place, Counter())
        have, all_ = sum(v[0] for v in k.values()), sum(v[1] for v in k.values())
        empty = b["empty"]+b["blank"]+b["partly built"]*.5
        full = sum(b.values())-b["no buildings drawn"]
        roads, homes = have/all_ if all_ else 1, 1-empty/full if full else 1
        state = "done" if place in built or roads > .97 and homes > .97 else "missing" if roads < .25 and homes < .25 else "partial"
        rows.append(dict(place=place, state=state, plan=planned.get(place, ""), roads=round(roads, 3), km={n: [round(v, 1) for v in k[n]] for n in KINDS if n in k and k[n][1] > .05}, blocks=dict(b), built_blocks=round(homes, 2)))
    total = {n: [round(sum(r["km"].get(n, [0, 0])[c] for r in rows), 1) for c in (0, 1)] for n in KINDS}
    (R.OUT/"state.json").write_text(json.dumps(dict(places=rows, total=total, unfinished_edges=sum(edges.values())), indent=1), "utf-8")
    order = {"missing": 0, "partial": 1, "done": 2}
    text = ["# State of the whole map", "", "Written by `tools/city-rules/state.py` from the map viewer's data. Run it again after every region.", "",
            "Terrain is finished everywhere. Kilometres are built / drawn on the pause map; blocks are those where the map draws buildings.", "",
            "| Kind | Built km | Drawn km | Built |", "|---|---|---|---|", *(f"| {n} | {a:.0f} | {b:.0f} | {a/b:.0%} |" for n, (a, b) in total.items()), "",
            "| Place | State | Roads, tracks and rails | Highway | Street | Road | Track | Rail | Blocks with buildings | Plan |", "|---|---|---|---|---|---|---|---|---|---|"]
    cell = lambda r, n: "{:.0f} / {:.0f}".format(*r["km"][n]) if n in r["km"] and r["km"][n][1] >= .5 else ""
    for r in sorted(rows, key=lambda r: (order[r["state"]], r["roads"])):
        b = r["blocks"]
        full = sum(b.values())-b.get("no buildings drawn", 0)
        text.append(f"| {r['place']} | {r['state']} | {r['roads']:.0%} | {cell(r, 'highway')} | {cell(r, 'street')} | {cell(r, 'road')} | {cell(r, 'track')} | {cell(r, 'rail')} | {f'{round(r['built_blocks']*full)} of {full}' if full else ''} | {f'[{r['plan']}](region-plans/{r['plan']}.md)' if r['plan'] else ''} |")
    (DOCS/"whole-map-state.md").write_text("\n".join(text)+"\n", "utf-8", newline="\n")
    print("\n".join(text[6:]))
    print("open edges and other unfinished places on built roads:", sum(edges.values()))


if __name__ == "__main__":
    main()
