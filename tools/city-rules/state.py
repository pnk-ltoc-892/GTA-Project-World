"""What is done, partly done and missing on the whole map: state.py   Writes data/region-plans/state.json and docs/state/whole-map-state.md.

Reads what gap_survey.py found in the game, compared with the plan (not with the pause map: roads that the plan leaves out don't
count as missing). Run gap_survey.py first, both after every region.
"""
from collections import Counter, defaultdict
import gzip
import json

from base import ROOT, survey
import plan_routes as R

KINDS = ("highway", "road", "street", "track", "rail", "runway")
DOCS = ROOT/"docs/state"


def link(plan):
    """The page of a region's plan; those of removed regions lie in later/, those of built ones are only named."""
    folder = next((f for f in ("region-plans", "../../later/plans") if plan and (DOCS/f/f"{plan}.md").exists()), None)
    return f"[{plan}]({folder}/{plan}.md)" if folder else plan or ""


def lines(found):
    """Kilometres by place, kind and state: [standing, standing and still to build]."""
    out = defaultdict(lambda: defaultdict(lambda: [0., 0.]))
    for q in found:
        row = out[q["place"]][{"ramp": "highway"}.get(q["kind"], q["kind"])]
        row[0] += q["long"]/1000*(q["state"] == 0)
        row[1] += q["long"]/1000
    return out


def main():
    found = json.loads((R.OUT/"gaps.json").read_text("utf-8"))
    km, blocks = lines(found["lines"]), defaultdict(Counter)
    now = {b["id"]: b for b in found["blocks"]}
    for b in survey("blocks.json"):
        g = now.get(b["id"])
        blocks[b["place"]]["built" if g and (g["buildings"] or g["ours"] and g["ours"][0]) else "no buildings drawn" if g and ("purpose" in g["plan"] or g["ours"]) else b["state"]] += 1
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
            "Terrain is finished everywhere. Kilometres are standing / planned in all (what the plan leaves out does not count); blocks are those meant to have buildings.", "",
            "| Kind | Standing km | Planned km | Done |", "|---|---|---|---|", *(f"| {n} | {a:.0f} | {b:.0f} | {a/b:.0%} |" for n, (a, b) in total.items()), "",
            "| Place | State | Roads, tracks and rails | Highway | Street | Road | Track | Rail | Blocks with buildings | Plan |", "|---|---|---|---|---|---|---|---|---|---|"]
    cell = lambda r, n: "{:.0f} / {:.0f}".format(*r["km"][n]) if n in r["km"] and r["km"][n][1] >= .5 else ""
    for r in sorted(rows, key=lambda r: (order[r["state"]], r["roads"])):
        b = r["blocks"]
        full = sum(b.values())-b.get("no buildings drawn", 0)
        text.append(f"| {r['place']} | {r['state']} | {r['roads']:.0%} | {cell(r, 'highway')} | {cell(r, 'street')} | {cell(r, 'road')} | {cell(r, 'track')} | {cell(r, 'rail')} | {f'{round(r['built_blocks']*full)} of {full}' if full else ''} | {link(r['plan'])} |")
    (DOCS/"whole-map-state.md").write_text("\n".join(text)+"\n", "utf-8", newline="\n")
    print("\n".join(text[6:]))
    print("open edges and other unfinished places on built roads:", sum(edges.values()))


if __name__ == "__main__":
    main()
