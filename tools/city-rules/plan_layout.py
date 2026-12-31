"""The safest layout for the regions still to build: plan_layout.py              Writes config/layout_choices.json, data/region-plans/layout.json and docs/state/region-plans/layout.md
                                                    plan_layout.py apply <region>  takes the left-out roads from the region's settings (a step of "fresh")

Owner, 2026-12-30: layouts and road links may change so that later cities go in with the fewest mistakes. The approved plan is only
thinned out, never extended: what a trial run or a hand decision has solved stays as it is. Every line gets one verdict:
  build      as planned
  finish     the original road is half built: only its missing part is made
  stands     the line lies on a road that is there; building it would lay one road on another
  beside     a road that is there runs along it, 12 to 28 away: one of the two is enough
  leave out  causes trouble (tunnel, steep, many bridges, deep ground), and there is a way round
  change     causes trouble and nothing else goes there: named with what to do before the first "roads"
  look       a short piece inside a finished original city: nothing is cut there before the gap was seen in the game
  site       runway: comes with its airport
  last       railway: last round of the whole map
Trouble is weighed by what went wrong in the finished regions. All highways stay. No place loses its second way out, and at least FLOOR
of the missing paved roads are built. Off-road tracks that need a bridge go where another way leads there: the builder never made them.
Also measures where every half-built road breaks off (data/region-plans/breaks.json).  Run after gap_survey.py.
"""
from collections import Counter, defaultdict
import gzip
import json
import pickle
import sys

from base import ROOT
import plan_choice as C
import plan_routes as R

FILE, OUT = ROOT/"config/layout_choices.json", R.OUT
FLOOR = .70  # the owner's lowest share of roads that are not highways, held for paved ones
PARTS = {  # large regions are built in rounds, each small enough to check whole: [(name, x0, y0, x1, y1)], the first box that holds a place counts
    "06-central-city": [("Central city, south", 4700, 7400, 8000, 9700), ("Central city, north", 4700, 9700, 8000, 11950), ("Farm belt", -9e9, -9e9, 4700, 9e9), ("Bay peninsula and the roads around", -9e9, -9e9, 9e9, 9e9)],
    "07-basin-port-shore": [("Basin town", -9e9, -9e9, 6000, 9e9), ("Upstate east shore", 6000, -9e9, 9e9, 10700), ("North-east port", -9e9, -9e9, 9e9, 9e9)],
    "09a-west-city": [("West city", -9e9, -9e9, -1300, 9e9), ("Green hills", -9e9, -9e9, 9e9, 9e9)],
    "09b-northern-towns": [("Cape town", 5000, -9e9, 9e9, 9e9), ("High town and Highway town", 1000, -9e9, 5000, 9e9), ("Runway mountain and the west coast", -9e9, -9e9, 9e9, 9e9)],
    "10-redland-and-leftovers": [("The south, below Anywhere City", -9e9, -9e9, 9e9, 4200), ("The rest of Redland and Upstate", -9e9, -9e9, 9e9, 9e9)],
}
FINISHED = {"Los Santos", "San Fierro", "Las Venturas", "SA countryside", "SA desert", "Vice City", "Liberty City", "Carcer City", "Rose City", "Independence", "Cottonmouth", "Bullworth"}
LIMIT = dict(street=15., road=13., track=20., highway=7.5, ramp=9., rail=4., runway=2.)  # steepest that was built without trouble, percent
OTHER = C.OTHER


def settings_of(region):
    """Names of all lines in a region's settings, in capitals, and the slopes the last cut found too steep."""
    names, steep, parts = set(), {}, [region]
    if region == "10-redland-and-leftovers":
        parts.append("10a-redland-south")
    for part in parts:
        file = ROOT/f"config/region_settings/{part}.json"
        if file.exists():
            data = json.loads(file.read_text("utf-8"))
            names |= {n.upper() for a in data["road_areas"].values() for n in a["add"]} | {n.upper() for a in data["highways"].values() for n in a["lines"]}
        log = ROOT/f"analysis/regions/{part}/build-roads-cut.log"
        if log.exists() and '"steep": [' in (text := log.read_text("utf-8", errors="replace")):
            try:
                steep.update({n: v*100 for n, v in json.loads(text[text.index("{"):text.rindex("}")+1].split("\n")[0])["steep"]})
            except ValueError:
                pass
    return names, steep


def on_road(points, mask, walk):
    """Share of a line with a road or track that is there right under it (within 12)."""
    spots = list(walk([p[:2] for p in points], 8.))
    return sum(bool(mask.beside(x, y, dx, dy, 12) & {1, 2}) for x, y, dx, dy, _ in spots)/max(1, len(spots))


def part(region, at):
    return next((n for n, x0, y0, x1, y1 in PARTS.get(region, ()) if x0 <= at[0] <= x1 and y0 <= at[1] <= y1), region)


def trouble(r, proved, steep):
    """(weight, reasons) of one planned line."""
    told, weight, kind = [], 0., r["kind"]
    parts = Counter(p["kind"] for p in r["parts"])
    long = sum(p["end"]-p["start"] for p in r["parts"] if p["kind"] == "bridge")
    slope = max(r["steepest"] or 0, steep.get(r["id"], 0))
    if parts["tunnel"]:
        weight += 5*parts["tunnel"]
        told.append(f"{parts['tunnel']} tunnel{'s' if parts['tunnel'] > 1 else ''}")
    if slope > LIMIT[kind]:
        weight += 4*slope/LIMIT[kind]
        told.append(f"climbs {slope:.0f}%")
    if parts["bridge"]:
        weight += (4+long/60) if kind == "track" else .5*parts["bridge"]+long/100
        told.append(f"{parts['bridge']} bridge{'s' if parts['bridge'] > 1 else ''}, {long:.0f} long")
    deep = sum(w[0] in ("cut", "fill") and abs(w[3]) > 6 for w in r["works"])
    if deep:
        weight += 2*deep
        told.append("ground moved over 6")
    return weight*(.5 if proved and r["id"] not in steep else 1), told


def decide():
    from gap_survey import walk
    from pe_map_build import Mask
    cfg, mask = R.settings(), Mask()
    built = set(cfg["built_regions"])
    before = json.loads((OUT/"choice.json").read_text("utf-8"))["choice"]
    found = {q["id"]: q for q in json.loads((OUT/"gaps.json").read_text("utf-8"))["lines"]}
    data = pickle.loads((OUT/"cache/routes.pickle").read_bytes())
    plans = {s["id"]: json.loads(gzip.open(OUT/f"{s['id']}.json.gz").read()) for s in cfg["regions"] if s["id"] not in built}
    rich = {r["id"]: r for p in plans.values() for r in p["routes"]}
    of, spots = C.joints()
    graph, known = C.Graph(), {}
    for kind, name, line, length in C.standing():
        a, b = of(line[0]), of(line[-1])
        if a != b:
            graph.add(a, b, length/C.SPEED[kind], None)
    verdict, routes, weights = {}, [], {}
    names = {p: settings_of(p) for p in plans}
    for r in data["routes"]:
        q, region = found.get(r["id"], {}), r["region"]
        if region == "10-redland-and-leftovers" and r["place"] in FINISHED and r["kind"] in ("highway", "ramp", "road", "street") and r["length"]*(1-r["share"]) < 350 and before.get(r["id"], [False])[0]:
            verdict[r["id"]] = ["look", f"inside {r['place']}, which is finished"]
            continue
        a, b = of(r["points"][0]), of(r["points"][-1])
        if region in built:
            if q.get("there", 0) >= .4 and a != b and r["kind"] in C.SPEED:
                graph.add(a, b, r["length"]/C.SPEED[r["kind"]], None)
            continue
        if region not in plans or r["kind"] in ("rail", "runway") or not before.get(r["id"], [False])[0]:
            if region in plans and r["kind"] in ("rail", "runway"):
                verdict[r["id"]] = ["last" if r["kind"] == "rail" else "site", ""]
            continue
        p = rich.get(r["id"])
        if p is None:
            continue
        if q.get("there", 0) >= .85 and q.get("long", 0) > 60:
            verdict[r["id"]] = ["stands", "lies on a road that is there"] if on_road(r["points"], mask, walk) >= .6 else ["beside", "a road that is there runs along it, less than 28 away"]
            if a != b:
                graph.add(a, b, r["length"]/C.SPEED[r["kind"]], None)
            continue
        routes.append(r)
        mine, steep = names[region]
        proved = any(n == r["id"] or n.startswith(r["id"]+"-") for n in mine)
        weights[r["id"]] = (*trouble(p, proved, steep), proved, p["state"] == "partly built", p["left"])
    rows = C.chains(routes, of, set(graph.near))
    for n, c in enumerate(rows):
        c["name"] = n
        c["trouble"] = sum(weights[i][0] for i in c["ids"])
        c["half"] = any(weights[i][3] for i in c["ids"])
        if c["a"] != c["b"]:
            graph.add(c["a"], c["b"], c["length"]/C.SPEED[c["kind"]], n)
    boxes = C.survey_boxes()
    ways = {p: C.ways_out(graph, spots, b) for p, b in boxes.items()}
    total, left = Counter(), Counter()
    for r in data["routes"]:
        if r["kind"] in OTHER and r["region"] in plans:
            total[r["kind"] == "track"] += r["length"]
            left[r["kind"] == "track"] += r["length"]*(verdict.get(r["id"], [""])[0] in ("stands", "beside"))
    for c in rows:
        if c["kind"] in OTHER:
            left[c["kind"] == "track"] += c["length"]
    share = lambda: {"paved": round(left[False]/total[False], 3), "tracks": round(left[True]/total[True], 3), "together": round(sum(left.values())/sum(total.values()), 3)}
    start, out = share(), {}
    def near(box, c):
        return any(box[0]-900 <= p[0] <= box[2]+900 and box[1]-900 <= p[1] <= box[3]+900 for p in c["points"])
    def take(c, why):
        graph.drop(c["a"], c["b"], c["name"])
        left[c["kind"] == "track"] -= c["length"]
        out[c["name"]] = why
    for c in sorted((c for c in rows if c["kind"] in OTHER and c["trouble"] >= 3), key=lambda c: -c["trouble"]/max(200, c["length"])**.3):
        if c["kind"] != "track" and left[False]-c["length"] < FLOOR*total[False]:
            continue
        own = c["length"]/C.SPEED[c["kind"]]
        if c["a"] == c["b"]:
            take(c, "a loop back to the same place")
            continue
        most = own*({"track": 14., "road": 4., "street": 4.}[c["kind"]] if c["trouble"] >= 6 else {"track": 9., "road": 2.6, "street": 2.6}[c["kind"]])+500
        graph.drop(c["a"], c["b"], c["name"])
        ends = [n for n in (c["a"], c["b"]) if not graph.near[n]]  # a dead end of nothing else: only this line goes there
        round_ = graph.way(c["a"], c["b"], most) if not ends else 0 if c["kind"] == "track" else None
        lost = round_ is not None and any(C.ways_out(graph, spots, b) < min(2, ways[p]) for p, b in boxes.items() if near(b, c))
        graph.add(c["a"], c["b"], own, c["name"])
        if round_ is not None and not lost:
            take(c, "leads only to open land" if ends else f"the way round is {max(1., round_/own):.1f} times as long")
    opened = {n for c in rows if c["name"] in out for n in (c["a"], c["b"])}
    while True:  # ends that now lead nowhere
        gone = [c for c in rows if c["name"] not in out and c["kind"] in OTHER and c["a"] != c["b"] and any(len(graph.near[n]) == 1 and n in opened for n in (c["a"], c["b"])) and not C.worth_going(c)]
        if not gone:
            break
        for c in gone:
            opened |= {c["a"], c["b"]}
            take(c, "leads nowhere any more")
    after = {p: C.ways_out(graph, spots, b) for p, b in boxes.items()}
    for c in rows:
        for i in c["ids"]:
            weight, told, proved, half, rest = weights[i]
            text = ", ".join(told)
            if c["name"] in out:
                verdict[i] = ["leave out", (text or "part of a road with trouble")+"; "+out[c["name"]]]
            elif half and c["kind"] in OTHER:
                verdict[i] = ["finish", f"{rest} missing"+(f"; {text}" if text else "")]
            elif c["kind"] in ("highway", "ramp"):
                verdict[i] = ["change" if any("tunnel" in t or "climbs" in t for t in told) else "build", text]
            elif any("tunnel" in t or "climbs" in t for t in told) or c["kind"] == "track" and any("bridge" in t for t in told):
                verdict[i] = ["change", text+"; no good way round"]
            else:
                verdict[i] = ["build", text]
    return dict(verdict=verdict, rich=rich, region={r["id"]: r["region"] for r in data["routes"]}, share=[start, share()], ways={p: [ways[p], after[p]] for p in ways}, proved={i: w[2] for i, w in weights.items()})


def breaks(job):
    """[(missing length, middle)] along a half-built road: where neither the original nor we have a surface, whichever way its faces point."""
    from gap_survey import walk
    from common import World
    name, points = job
    from pe_map_build import Mask
    mask, spots = Mask(), list(walk([p[:2] for p in points], 6.))
    world = World((min(q[0] for q in spots)-20, min(q[1] for q in spots)-20, max(q[0] for q in spots)+20, max(q[1] for q in spots)+20))
    road = lambda x, y: any(world.names[h[2]][1] == "road" for h in world.at(x, y))
    flags = [any(road(x-dy*o, y+dx*o) for o in (0, -5, 5, -10, 10)) or bool(mask.beside(x, y, dx, dy, 12) & {1, 2}) for x, y, dx, dy, _ in spots]
    out, run = [], []
    for f, q in zip([*flags, True], [*spots, None]):
        if not f:
            run.append(q)
        elif run:
            long = sum(q[4] for q in run)
            if long >= 9:
                out.append([round(long), *[round(v) for v in run[len(run)//2][:2]]])
            run = []
    return name, out


def ground(plans):
    """Blocks by what their ground allows: [{region, id, area, range, lots, advice}]."""
    out = []
    for name, p in plans.items():
        lots = Counter(l["plot"] for l in p["lots"])
        for b in p["plots"]:
            r = b["ring"]
            size = abs(sum(a[0]*c[1]-c[0]*a[1] for a, c in zip(r, r[1:]+r[:1])))/2
            steep = (b["range"] or 0)/max(1, size**.5)
            out.append(dict(region=name, id=b["id"], size=round(size), range=b["range"], lots=lots[b["id"]], at=[round(sum(q[k] for q in r)/len(r)) for k in (0, 1)],
                            advice="slope park" if steep > .13 and (b["range"] or 0) > 8 else "join with its neighbour" if size < 3500 else "houses"))
    return out


def main():
    d = decide()
    verdict, rich, region = d["verdict"], d["rich"], d["region"]
    km, count, rows = defaultdict(lambda: defaultdict(float)), defaultdict(Counter), defaultdict(dict)
    risk = defaultdict(lambda: [Counter(), Counter()])
    for i, (what, why) in verdict.items():
        r = rich.get(i)
        if r is None:
            continue
        km[region[i]][what] += r["length"]/1000
        count[region[i]][what] += 1
        if what in ("leave out", "finish", "change", "stands", "beside", "look"):
            rows[region[i]][i] = [what, r["kind"], why, [round(v) for v in r["points"][len(r["points"])//2][:2]]]
        if what not in ("last", "site"):
            n = Counter(p["kind"] for p in r["parts"])
            for k in (0, 1):
                if k == 0 or what in ("build", "finish", "change"):
                    risk[region[i]][k].update(dict(bridges=n["bridge"], tunnels=n["tunnel"], steep=(r["steepest"] or 0) > LIMIT[r["kind"]], deep=sum(w[0] in ("cut", "fill") and abs(w[3]) > 6 for w in r["works"])))
    plans = {s: json.loads(gzip.open(OUT/f"{s}.json.gz").read()) for s in km}
    land = ground(plans)
    FILE.write_text(json.dumps(dict(about="Layout decisions of 2026-12-30 for the regions still to build, made by tools/city-rules/plan_layout.py: {region: {line: [verdict, kind, reason, middle]}}. build_region.py applies them in 'fresh'.",
                                    regions={k: dict(sorted(v.items())) for k, v in sorted(rows.items())}), ensure_ascii=False, indent=0), "utf-8", newline="\n")
    (OUT/"layout.json").write_text(json.dumps(dict(verdict=verdict, share=d["share"], ways=d["ways"], land=land), ensure_ascii=False), "utf-8")
    from multiprocessing import Pool
    with Pool(8) as pool:
        gaps = dict(pool.map(breaks, [(i, rich[i]["points"]) for i, v in verdict.items() if v[0] == "finish"], chunksize=6))
    (OUT/"breaks.json").write_text(json.dumps({i: dict(region=region[i], kind=rich[i]["kind"], gaps=g) for i, g in gaps.items()}), "utf-8")
    for k in sorted({region[i] for i in gaps}):
        g = [q for i in gaps if region[i] == k for q in gaps[i]]
        print("breaks in", k, len(g), "places on", sum(region[i] == k for i in gaps), "roads, usual length", sorted(q[0] for q in g)[len(g)//2] if g else 0, "all", sum(q[0] for q in g), "| whole after all:", sum(region[i] == k and not gaps[i] for i in gaps))
    page(d, rows, gaps, land, risk, count)
    print("share of other roads, regions still to build:", d["share"][0], ">", d["share"][1])
    print("ways out that changed:", {p: v for p, v in d["ways"].items() if v[0] != v[1]}, "lowest", min(v[1] for v in d["ways"].values()))
    for k in sorted(km):
        print(k, {a: f"{count[k][a]} ({b:.1f} km)" for a, b in km[k].items()})
        print("    before > after:", {a: f"{risk[k][0][a]} > {risk[k][1][a]}" for a in ("bridges", "tunnels", "steep", "deep")}, "| blocks", dict(Counter(b["advice"] for b in land if b["region"] == k)), "lots on slope parks", sum(b["lots"] for b in land if b["region"] == k and b["advice"] == "slope park"))


def page(d, rows, gaps, land, risk, count):
    """docs/state/region-plans/layout.md: every decision, by region and round."""
    a, b = d["share"]
    text = ["# Layout decisions for the regions still to build", "",
            "Written by `tools/city-rules/plan_layout.py`; run it again instead of editing this page. What it is for: [FINDINGS.md](../../FINDINGS.md).", "",
            f"Paved roads that are not highways: {b['paved']:.0%} of the missing ones are built (before {a['paved']:.0%}); off-road tracks {b['tracks']:.0%} (before {a['tracks']:.0%}); together {b['together']:.0%} (before {a['together']:.0%}). All highways stay. No place loses a way out.", "",
            "| Region | Build | Finish a half-built road | Settle first | Left out | There already | Beside a road that is there | Look in the game first | Bridges | Tunnels | Too steep |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in sorted(count):
        c, (x, y) = count[k], risk[k]
        text.append(f"| {k} | {c['build']} | {c['finish']} | {c['change']} | {c['leave out']} | {c['stands']} | {c['beside']} | {c['look']} | {x['bridges']} > {y['bridges']} | {x['tunnels']} > {y['tunnels']} | {x['steep']} > {y['steep']} |")
    titles = dict(change="Settle before the first `roads`", **{"leave out": "Left out"}, stands="There already", beside="Beside a road that is there (look at the picture, one of the two is enough)", look="Look in the game first: inside a finished city")
    for k in sorted(rows):
        text += ["", f"## {k}"]
        names = [p[0] for p in PARTS.get(k, ())] or [k]
        for name in names:
            mine = {i: v for i, v in rows[k].items() if part(k, v[3]) == name}
            blocks = Counter(b["advice"] for b in land if b["region"] == k and part(k, b["at"]) == name)
            if not mine and not blocks:
                continue
            text += ["", f"### {name}"] if len(names) > 1 else []
            if blocks:
                text += ["", "Blocks: "+", ".join(f"{n} {'for houses' if w == 'houses' else 'steep, a slope park behind one row of houses' if w == 'slope park' else 'small, joined with a neighbour'}" for w, n in blocks.most_common())+"."]
            for what, title in titles.items():
                one = [f"{i} {v[1]} ({v[3][0]}, {v[3][1]})"+(f" {v[2]}" if what in ("change", "leave out") else "") for i, v in sorted(mine.items(), key=lambda t: (t[1][1], t[0])) if v[0] == what]
                if one:
                    text += ["", f"**{title}** ({len(one)}): "+"; ".join(one)+"."]
            holes = sorted(((g[0], i, g[1], g[2]) for i in mine for g in gaps.get(i, ())), reverse=True)
            if holes:
                text += ["", f"**Missing pieces of half-built roads** ({len(holes)}, {sum(h[0] for h in holes)} units in all; length, road, place): "+"; ".join(f"{n} {i} ({x}, {y})" for n, i, x, y in holes[:30])+(f"; and {len(holes)-30} shorter ones" if len(holes) > 30 else "")+"."]
    (ROOT/"docs/state/region-plans/layout.md").write_text("\n".join(text)+"\n", "utf-8", newline="\n")


def apply(name):
    """Takes the lines that are left out, or stand already, from the settings of a region."""
    from pe_settings import save, settings
    whole = "10-redland-and-leftovers" if name == "10a-redland-south" else name
    out = {i for i, v in json.loads(FILE.read_text("utf-8"))["regions"].get(whole, {}).items() if v[0] == "look" or v[0] in ("leave out", "stands", "beside") and v[1] not in ("highway", "ramp")}
    trimmed = ROOT/"analysis/latest_map/trim.json"  # planned lines that lead nowhere since the map was cut down to the kept regions
    if trimmed.exists():
        t = json.loads(trimmed.read_text("utf-8"))
        kept_ = {q[1] for q in t["stay"]}
        out |= {q[1] for q in t["go"]+t["later"] if q[1] not in kept_}
    of = lambda n: any(n.upper() == i or n.upper().startswith((i+"-", "STUB-"+i, "LINK-"+i, "OLD-"+i)) for i in out)
    area, net = settings(ROOT, "road_areas")[name], settings(ROOT, "highways")[name+"-highways"]
    gone = [n for n in area["add"] if of(n)]+[n for n in net["lines"] if of(n)]
    for table in (area["add"], net["lines"], area.get("leads", {})):
        for n in [n for n in table if of(n)]:
            del table[n]
    lost = {n: [k for k in ("from", "to") if str(l.get(k)) in gone] for n, l in net["lines"].items() if any(str(l.get(k)) in gone for k in ("from", "to"))}
    save(ROOT, "road_areas", name, area)
    save(ROOT, "highways", name+"-highways", net)
    print(len(gone), "lines taken out by the layout:", *gone[:40], "| lines that ended on one of them:", lost)


if __name__ == "__main__":
    apply(sys.argv[2]) if sys.argv[1:2] == ["apply"] else main()
