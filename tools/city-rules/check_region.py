"""Hold a city against the rules of the place it copies: check_region.py <built region> <its roads> | --original <city> <district> | --plan <file>

Every area is compared with its own source neighbourhood in the original game. Writes data/city-rules/checks/<name>.json.
"""
from collections import Counter, defaultdict
import json
import re
import sys

from base import OUT, Grid, kept, load, mid, q
import layout as L

# How common a kind of object must be in the source city's streets before a region needs it too (per km).
NEEDED = .8
STREET_THINGS = ("lamp", "signal", "hydrant", "wire pole", "news stand", "street bin", "bus stop", "phone", "road sign", "bench or table", "skip or dumpster", "post box", "letter box at a house", "billboard", "rubbish")


def reference(area):
    """What the source neighbourhood shows, or its whole city where the neighbourhood is small."""
    lots = [r for r in kept("lot-rows.pickle") if r["city"] == area["city"]]
    near = [r for r in lots if r["district"] in area["districts"]]
    same = lambda rows: [r for r in rows if r["group"] == area["group"]]
    rows = next((r for r in (same(near), near, same(lots), lots) if len(r) >= 12), lots)
    blocks = [r for r in kept("block-rows.pickle") if r["city"] == area["city"]]
    mine = [r for r in blocks if r["district"] in area["districts"]]
    kinds = [r for r in blocks if r["kind"] == area["group"]]
    blocks = next((b for b in (mine, kinds, blocks) if len(b) >= 5), blocks)
    sides = [(r[f"gap_{k}"], abs(r[f"line_{k}"]), r[f"same_{k}"]) for r in rows for k in ("left", "right") if f"gap_{k}" in r]
    return dict(setback=[r["setback"] for r in rows], front=[r["front"] for r in rows], height=[r["roof"] for r in rows], gap=[s[0] for s in sides], line=[s[1] for s in sides],
                same=sum(s[2] for s in sides)/max(1, len(sides)), twins=sum(1 for r in rows if r["twin"] and r["twin"] < 100)/len(rows), covered=[b["covered"] for b in blocks], rim=[b["rim"] for b in blocks if b["rim"] is not None], lots=len(rows))


SIZES = (3000, 6000, 12000, 25000, 50000, 1e12)


def size(area):
    return next(i for i, m in enumerate(SIZES) if area < m)


def filling(kind, area):
    """(10%, middle, 90%) of the share under buildings and of the built street front, for original blocks of this kind and size: big blocks are emptier."""
    k = size(area)
    for near in (0, 1, 2):
        rows = [b for b in kept("block-rows.pickle") if b["kind"] == kind and abs(size(b["area"])-k) <= near]
        if len(rows) >= 10:
            return q([b["covered"] for b in rows], (.1, .5, .9)), q([b["rim"] for b in rows if b["rim"] is not None], (.1, .5, .9))
    return None


def area_of(ring):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(ring, ring[1:]+ring[:1])))/2


def per_km(city, district):
    """Street objects per km around the buildings of one original neighbourhood."""
    return load("district_things.json")[city].get(district, {}).get("per_km", {})


def within(ours, theirs, least=8):
    """Share of our values inside the middle 90% of theirs, with both middles. None where either is too few."""
    if len(ours) < 5 or len(theirs) < least:
        return None
    lo, m, hi = q(theirs, (.05, .5, .95), 3)
    return dict(inside=round(sum(lo-.3 <= v <= hi+.3 for v in ours)/len(ours), 2), ours=mid(ours), theirs=m, range=[lo, hi])


def check(city):
    rows, bad = [], []
    def note(area, rule, good, told):
        rows.append(dict(area=area, rule=rule, ok=bool(good), told=told))
    quads = defaultdict(list)
    for v in city["lots"]:
        quads[v["plot"]].append(L.quad(v))
    groups = defaultdict(list)
    for name, a in city["areas"].items():
        if a["build"]:
            groups[name] = [v for v in city["lots"] if v["area"] == name]
    for name, lots in groups.items():
        a = city["areas"][name]
        if len(lots) < 4:
            continue
        ref, pairs = reference(a), L.neighbours(lots)
        for key, ours, words in (("setback", [v["house"][2] for v in lots], "distance from the pavement"), ("front", [v["house"][1]-v["house"][0] for v in lots], "building width"), ("height", [v["roof"] for v in lots if v["roof"]], "building height"),
                                 ("gap", [p[2] for p in pairs], "gap between neighbours"), ("line", [p[3] for p in pairs], "straight row of fronts")):
            r = within(ours, ref[key])
            if r:
                note(name, words, r["inside"] >= .7, r)
        if len(pairs) >= 5:
            same = sum(p[0]["model"] == p[1]["model"] for p in pairs)/len(pairs)
            note(name, "same building next door", same <= ref["same"]+.1, dict(ours=round(same, 2), theirs=round(ref["same"], 2)))
        t = L.twins(lots)/len(lots)
        note(name, "same building within 100", t <= ref["twins"]+.15, dict(ours=round(t, 2), theirs=round(ref["twins"], 2)))
        mine = [p for p in city["plots"] if p["area"] == name]
        filled = [L.on_block([tuple(p[:2]) for p in p["ring"]], quads[p["id"]]+p.get("standing", [])) for p in mine]
        usual = mine and filling(a["group"], mid([area_of(p["ring"]) for p in mine]))
        for k, key, words in ((0, "covered", "share of the block under buildings"), (1, "rim", "street front that is built")):
            if filled and (usual or len(ref[key]) >= 5):
                # its own neighbourhood and blocks of its own size: either may set the range
                sets = [r for r in (usual and usual[k], len(ref[key]) >= 5 and q(ref[key], (.1, .5, .9))) if r]
                lo, m, hi = min(r[0] for r in sets), sets[0][1], max(r[2] for r in sets)
                ours = mid([f[k] for f in filled])
                note(name, words, lo-.05 <= ours <= hi+.1, dict(ours=ours, theirs=m, range=[lo, hi]))
    # streets: every object against the streets of the very neighbourhoods that are copied
    km = sum(L.length(s["points"]) for s in city["streets"] if s["kind"] in L.STREET_TYPES)/1000
    source = Counter(city["areas"][v["area"]]["city"] for v in city["lots"]).most_common(1)[0][0]
    group = Counter(v["group"] for v in city["lots"]).most_common(1)[0][0]
    share, table = Counter(), Counter()
    for v in city["lots"]:
        a = city["areas"][v["area"]]
        share[a["city"], a["districts"][0]] += 1
    for (c, d), n in share.items():
        for kind, v in per_km(c, d).items():
            table[kind] += v*n/len(city["lots"])
    ours = Counter(o["kind"] for o in city["objects"])
    for kind in STREET_THINGS:
        theirs = round(table[kind], 1)
        if theirs >= NEEDED:
            v = round(ours[kind]/max(.1, km), 1)
            note("streets", kind, theirs*.4 <= v <= theirs*2.5, dict(ours=v, theirs=theirs, unit="per km"))
    signs = Grid(40)
    for o in city["objects"]:
        if o["kind"] == "signal":
            signs.add(o["x"], o["y"], 1)
    rule = load("junctions.json")
    rule = rule.get(source) or rule["all"]
    want = [r["with_signals"] for k, r in rule.items() if "open" not in k]
    if want and len(city["nodes"]) > 4:
        v = sum(any(True for _ in signs.near(n["x"], n["y"], 26)) for n in city["nodes"])/len(city["nodes"])
        note("streets", "junctions with signals", v >= .5*sum(want)/len(want), dict(ours=round(v, 2), theirs=round(sum(want)/len(want), 2)))
    return dict(name=city["name"], source=source, group=group, lots=len(city["lots"]), street_km=round(km, 1), passed=sum(r["ok"] for r in rows), of=len(rows), rows=rows)


def show(r, every=False):
    print(f"\n{r['name']}: {r['passed']} of {r['of']} rules kept, {r['lots']} buildings, {r['street_km']} km of streets")
    for x in r["rows"]:
        if every or not x["ok"]:
            t = x["told"]
            print(f"  {'ok ' if x['ok'] else 'NO '} {x['area'][:22]:22} {x['rule'][:36]:36} ours {t['ours']}  original {t['theirs']}" + (f"  inside {t['inside']}" if "inside" in t else "") + (f"  range {t['range']}" if "range" in t else ""))


if __name__ == "__main__":
    a = sys.argv[1:]
    city = L.original(a[1], a[2]) if a[0] == "--original" else json.loads(open(a[1], encoding="utf-8").read()) if a[0] == "--plan" else L.built(a[0], a[1])
    r = check(city)
    (OUT/"checks").mkdir(exist_ok=True)
    (OUT/"checks"/(re.sub(r"\W+", "-", r["name"]).strip("-").lower()+".json")).write_text(json.dumps(r, indent=1), "utf-8")
    show(r, True)
