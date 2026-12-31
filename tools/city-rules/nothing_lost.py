"""Is everything of a region's plan built, or is there a reason why not?   nothing_lost.py <region> [package]

Goes through every planned road, block, service, roadside stop, place name and special place, and looks for it in what the build
tools worked out (analysis/regions/<region>...). What isn't there needs a reason that is written down somewhere: the layout, the
trimming to the kept regions, the half-built roads, or "without" in the region's build settings, {"clothes shop": "why"}.
Everything else is lost, and the step fails: build it, or write down why not. Writes analysis/regions/<region>/lost.json.

"package": is every house and object of the city in the staged release, at its place? Runs after the city is staged.
"""
from collections import Counter, defaultdict
from math import hypot
import gzip
import json
import pickle
import sys

from base import ROOT, inside
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
from pe_history import need  # noqa: E402
TWIN = 45.  # the same for a highway: the map draws its two carriageways, one of ours lies between them
NEAR, MOST, STANDS = 30., .5, .6  # a road counts as built where one of ours runs this close along half of it; share that has to stand
REGIONS = ROOT/"analysis/regions"
FINE = ("stands", "nowhere", "open", "block", "steep", "in the way")  # verdicts of half_built.py that need nothing built


def belongs(name, road):
    """Whether a built line is (a part of) a planned road."""
    n, i = name.upper(), road.upper()
    return n == i or n.startswith((i+"-", i+"#", i+" ", "FIX-"+i+"-", "STUB-"+i))


def covered(points, lines, near=NEAR):
    """Share of a road's points with a built line beside them. lines: [[(x, y), ...]]"""
    def close(p):
        for l in lines:
            for a, b in zip(l, l[1:]):
                dx, dy = b[0]-a[0], b[1]-a[1]
                t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy or 1)))
                if hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy) < near:
                    return True
        return False
    return sum(map(close, points))/len(points)


def road(r, built, half, verdict, trimmed, stands):
    """(state, reason) of one planned road: "built", "reason" or "lost". built: {name: points}; stands(points): share on a standing road."""
    if r["kind"] == "rail":
        return "reason", "railways are the last round"
    if r["kind"] == "runway":
        return "reason", "part of the airport, see the special places"
    if r["id"] in half:
        lost = [q for q in half[r["id"]] if not (q["verdict"] in FINE or q.get("name") in built or q["verdict"] == "by hand" and (covered([q["at"]], built.values()) or any(belongs(n, r["id"]) for n in built)))]
        if lost:
            return "lost", "; ".join(f"{q['long']} at {q['at'][0]}, {q['at'][1]}: {q['verdict']} {q['why']}" for q in lost)
        done = [q for q in half[r["id"]] if q["verdict"] not in FINE]
        return ("built", "finished") if done else ("reason", "; ".join(sorted({f"{q['verdict']}: {q['why']}" for q in half[r["id"]]})))
    if any(belongs(n, r["id"]) for n in built):
        return "built", ""
    said = verdict.get(r["id"], ["", ""])
    if said[0] in ("leave out", "stands", "beside", "look"):
        return "reason", f"{said[0]}: {said[1]}"
    if r["id"] in trimmed:
        return "reason", "leads nowhere since the map ends at the kept regions"
    if covered([p[:2] for p in r["points"]], built.values(), TWIN if r["kind"] == "highway" else NEAR) >= MOST:
        return "built", "one road with another"
    if (share := stands(r)) >= STANDS:
        return "reason", f"a road stands there along {100*share:.0f}% of it"
    return "lost", f"{r['kind']}, {r['length']:.0f} long at {r['points'][0][0]:.0f}, {r['points'][0][1]:.0f}"


def elsewhere(points, edge, region_at, left, only=None):
    """Why a road is no work of this part, or None. edge: y where the next part of the region begins; left: regions the owner removed;
    only: the map regions this part consists of ("in:21" in config/region_plans.json)."""
    x, y = (sum(p[k] for p in points)/len(points) for k in (0, 1))
    if edge is not None and y >= edge:
        return "north of this part: built with 10b-rest"
    if only and region_at(x, y) not in only:
        return "in another map region than this part"
    return "in a region the owner removed" if region_at(x, y) in left else None


def block(b, city, advice, taken=lambda ring: False, ground=lambda ring: None):
    """(state, reason) of one planned block."""
    ring, middle = [tuple(p) for p in b["ring"]], lambda r: (sum(p[0] for p in r)/len(r), sum(p[1] for p in r)/len(r))
    hits = [n for n, r in enumerate(city["plots"]) if inside(*middle(ring), [tuple(p[:2]) for p in r]) or inside(*middle(r), ring)]
    houses = {l["plot"] for l in city["lots"]}
    if any(n in houses for n in hits):
        return "built", "houses"
    for n in hits:
        if str(n) in city.get("grounds", {}):
            return "built", city["grounds"][str(n)]["kind"]
    if advice == "join with its neighbour":
        return "reason", "too small: joined with its neighbour"
    if taken(ring):
        return "reason", "buildings of the original stand on it"
    if not hits and (what := ground(ring)):
        return "waits", what
    if advice == "slope park":
        return "lost", "steep: becomes a slope park"
    return "lost", "no houses, park or square on it" if hits else "no outline of ours there"


def services(planned, there, without):
    """[(state, what, reason)]: each kind as often as planned."""
    out, have = [], Counter(there)
    for kind, n in sorted(Counter(planned).items()):
        out += [("built", kind, "")]*min(n, have[kind])
        for _ in range(n-have[kind]):
            out.append(("reason", kind, without[kind]) if kind in without else ("lost", kind, "no place found"))
    return out


def check(region):
    from half_built import Land
    from pe_settings import settings
    import pe_map_regions as kept
    parts = {r["id"]: r for r in json.loads((ROOT/"config/region_plans.json").read_text("utf-8")).get("parts", ())}
    plans, edge = {k: r.get("of") or k for k, r in parts.items()}, parts.get(region, {}).get("edge")
    left = {int(k) for k, v in kept.choice().items() if v == "remove"}
    words = str(parts.get(region, {}).get("part", ""))
    only = {int(v) for v in words[3:].split(",")} if words.startswith("in:") else None
    here = lambda row: not (only and row.get("at")) or kept.region_at(*row["at"][:2]) in only
    path = ROOT/f"data/region-plans/{region}.json.gz"
    plan = json.loads(gzip.open(path if path.exists() else ROOT/f"data/region-plans/{plans[region]}.json.gz").read())
    layout = json.loads((ROOT/"data/region-plans/layout.json").read_text("utf-8"))
    trim = json.loads((ROOT/"analysis/latest_map/trim.json").read_text("utf-8"))
    trimmed = {q[1] for q in trim["go"]+trim["later"]}-{q[1] for q in trim["stay"]}
    build = settings(ROOT, "region_builds")[region+"-city"]
    read = lambda p, none: json.loads(p.read_text("utf-8")) if p.exists() else none
    city = read(REGIONS/f"{region}-city/city.json", None)
    if city is None:
        raise SystemExit("Plan the houses first: build_region.py "+region+" city")
    ours = {n: [p[:2] for p in e["points"]] for n, e in pickle.loads((REGIONS/region/"roads.pickle").read_bytes())["edges"].items()}
    laid = REGIONS/region/"draped.pickle"
    ours |= {n: [p[:2] for p in l] for n, l in pickle.loads(laid.read_bytes())["lines"].items()} if laid.exists() else {}
    raised = REGIONS/f"{region}-highways/highway.pickle"
    ours |= {n: [p[:2] for p in l["points"]] for n, l in pickle.loads(raised.read_bytes())["lines"].items()} if raised.exists() else {}
    def stands(r):
        land, pts = Land(r["points"], []), [p[:2] for p in r["points"]]
        return sum(any(land.road(x+a, y+b) for a in (-14, -7, 0, 7, 14) for b in (-14, -7, 0, 7, 14)) for x, y in pts)/len(pts)
    def taken(ring):
        land, spots = Land([(*p, 0) for p in ring], []), []
        x0, y0, x1, y1 = (f(p[k] for p in ring) for f, k in ((min, 0), (min, 1), (max, 0), (max, 1)))
        spots = [(x, y) for i in range(12) for j in range(12) if inside(x := x0+(x1-x0)*(i+.5)/12, y := y0+(y1-y0)*(j+.5)/12, ring)]
        return sum(any("building" in str(land.world.names[h[2]][1]) for h in land.world.at(x, y)) for x, y in spots) >= .25*len(spots) > 0
    def ground(ring):
        """Why no block of ours is there: whose land it is."""
        from pe_draped_tracks import Ground
        land, xs, ys = Ground(ring), [p[0] for p in ring], [p[1] for p in ring]
        spots = [(x, y) for i in range(12) for j in range(12) if inside(x := min(xs)+(max(xs)-min(xs))*(i+.5)/12, y := min(ys)+(max(ys)-min(ys))*(j+.5)/12, ring)]
        own = sum(any(h[1] == "own" for h in land.heights(x, y)) for x, y in spots)
        return "no streets close round it: open land" if own >= .5*len(spots) else "the original's own land: houses there need a thin plate (land in pe_yard_ground.py)"
    rows = defaultdict(list)
    half = read(REGIONS/region/"half-built.json", {})
    chosen = read(ROOT/"config/layout_choices.json", {}).get("regions", {}).get(region, {})  # what was decided since the layout was worked out
    chosen = {i: [v[0], v[2]] for i, v in chosen.items() if v[0] == "leave out"}
    for r in plan["routes"]:
        if r["state"] in ("missing", "partly built"):
            state, why = road(r, ours, half, {**layout["verdict"], **chosen}, trimmed, stands)
            if state == "lost" and (other := elsewhere(r["points"], edge, kept.region_at, left, only)):
                state, why = "reason", other
            rows["roads"].append((state, why, r["id"]))
    advice = {q["id"]: q["advice"] for q in layout["land"]}
    for b in plan["plots"]:
        middle = [round(sum(p[k] for p in b["ring"])/len(b["ring"])) for k in (0, 1)]
        rows["blocks"].append((*block(b, city, advice.get(b["id"]), taken, ground), f"{b['id']} at {middle[0]}, {middle[1]}"))
    without = build.get("without", {})
    town = [e for e in build["essential"] if not e.get("alone")]
    alone = [e for e in build["essential"] if e.get("alone")]
    there = [s["service"] for s in city["services"]]
    wanted = Counter(e["service"] for e in plan["essential"] if here(e)) | Counter(e["service"] for e in town)  # as often as the plan, or the settings if they ask for more
    rows["services"] += [(a, c, b) for a, b, c in services((wanted+Counter(e["service"] for e in alone)).elements(), [*there, *build.get("stands", ())], without)]
    zones = read(REGIONS/region/"zones.json", {})
    def people(z):  # pe_zones.py
        if z["code"] in zones.get("codes", {}):
            return "built", "", z["code"]
        if z["code"] in zones.get("bare", ()):
            return "reason", "the game has no zone for people there", z["code"]
        return ("reason", "none of its blocks is built", z["code"]) if z["code"] in zones.get("empty", ()) else ("lost", f"zone of {z['area']}", z["code"])
    rows["place names"] = list(map(people, plan["zones"]))
    sites = {"airport" for g in city.get("grounds", {}).values() if g["kind"] == "airfield"} | {"station" for v in there if v == "railway station"}
    for s in filter(here, plan["sites"]):
        near = [k for k in build.get("stands", ()) if s["type"] in k]
        rows["special places"].append(("built", "", s["type"]) if s["type"] in sites else ("reason", "the original has one there", s["type"]) if near else ("reason", without[s["type"]], s["type"]) if s["type"] in without else ("lost", f"at {s['at'][0]}, {s['at'][1]}", s["type"]))
    lost = 0
    for part, all_ in rows.items():
        count = Counter(r[0] for r in all_)
        lost += count["lost"]
        print(f"{part}: {len(all_)} planned, {count['built']} built, {count['reason']} with a reason, {str(count['waits'])+' wait, ' if count['waits'] else ''}lost: {count['lost']}")
        for why in sorted({r[1] for r in all_ if r[0] == "waits"}):
            print(f"  waits: {why}: {', '.join(r[2] for r in all_ if r[0] == 'waits' and r[1] == why)}")
        for why, names in sorted(((w, [r[2] for r in all_ if r[0] == "lost" and r[1] == w]) for w in {r[1] for r in all_ if r[0] == "lost"}), key=lambda t: -len(t[1])):
            print(f"  LOST {len(names)} x {why}: {', '.join(map(str, names[:12]))}{' ...' if len(names) > 12 else ''}")
    (REGIONS/region/"lost.json").write_text(json.dumps(rows, indent=0, ensure_ascii=False), "utf-8")
    print("lost:", lost)
    return lost


def placed(lines):
    """{(model, x, y, z)} of placement lines."""
    out = set()
    for l in lines:
        v = l.split(",")
        if len(v) > 9 and v[0].strip().isdigit():
            out.add((int(v[0]), *(round(float(q), 1) for q in v[3:6])))
    return out


def absent(objects, spots):
    """Objects without a placement at their place."""
    close = lambda o: any((o["model"], *(round(c+d, 1) for c, d in zip(o["at"], shift))) in spots for shift in ((0, 0, 0), *((a, b, c) for a in (-.04, .04) for b in (-.04, .04) for c in (-.04, .04))))
    return [o for o in objects if not close(o)]


def package(region):
    folder = REGIONS/f"{region}-city"
    city, staged = json.loads((folder/"city.json").read_text("utf-8")), json.loads((folder/"staged.json").read_text("utf-8"))
    spots = placed(l for f in need(ROOT/staged["package"], ROOT).rglob("*.ipl") if (b := f.read_bytes())[:4] != b"bnry" for l in b.decode("latin-1").splitlines())
    gone = absent(city["objects"], spots)
    print(len(city["objects"]), "houses and objects planned, lost:", len(gone))
    for o in gone[:12]:
        print("  LOST", o["type"], o["name"], o["at"])
    return len(gone)


if __name__ == "__main__":
    raise SystemExit(bool((package if "package" in sys.argv[2:] else check)(sys.argv[1])))
