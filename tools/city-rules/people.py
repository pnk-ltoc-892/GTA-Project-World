"""Who walks and drives where: the kind of every named zone, how busy it is through the day, which people and cars it gets. people.py

The game picks walkers and cars from the zone they stand in. The zone's kind (one of 20, such as "beach" or "poor homes") is set by
the main script, its figures come from popcycle.dat, the models from pedgrp*.dat and cargrp*.dat, one file for each city that has its own.
Also measured: how the kind follows from the buildings around, and how likely the traffic points let people and cars appear.
Writes data/city-rules/people.json.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import sqrt
from multiprocessing import Pool
import re

from base import CITIES, NAMES, ROOT, TOWNS, Grid, load, mid, places, save, survey, workers
from pe_region_surfaces import index
from streets import GROUPS

KINDS = ("business", "desert", "entertainment", "countryside", "rich homes", "average homes", "poor homes", "gangland", "beach", "shopping", "park", "industry", "busy entertainment", "busy shopping", "posh shopping",
         "secluded rich homes", "airport", "golf club", "factory out of town", "airport runway")  # the order of popcycle.dat, which is the number the script gives
PEOPLE = ("workers", "business", "clubbers", "farmers", "beach folk", "park folk", "rich", "average", "poor", "prostitutes", "criminals", "golfers", "servants", "aircrew", "entertainers", "factory workers", "desert folk", "runway crew")
LEVELS = {0: "CS", 1: "LS", 2: "SF", 3: "LV", 4: "DST", 5: "LC", 6: "VC", 7: "RC", 8: "CC", 9: "FW", 10: "IC", 11: "JP", 12: "CM", 13: "UPS", 14: "BW", 15: "RC_CS"}  # the names PECore uses for its files
SET = {0x0767: "kind", 0x0874: "race", 0x076C: "gang", 0x076A: "dealers"}


def script():
    """What the main script sets for each zone at the start: {zone: {kind, race, gang, dealers}}."""
    data, out = (ROOT/"game/data/script/main.scm").read_bytes(), defaultdict(dict)
    known = {r[0].upper() for r in index(ROOT).execute("select code from zone")}
    for m in re.finditer(rb"([\x67\x6c\x6a]\x07|\x74\x08)\x09(.{8})", data, re.S):
        zone, at, values = m[2].split(b"\0")[0].decode("latin1").upper(), m.end(), []
        while data[at] == 4 and len(values) < 2:
            values.append(int.from_bytes(data[at+1:at+2], "little", signed=True))
            at += 2
        if zone in known and values:
            what = SET[int.from_bytes(m[1], "little")]
            if what == "gang":
                if len(values) == 2 and values[1] > 0:
                    out[zone].setdefault("gang", {}).setdefault(values[0], values[1])
            else:
                out[zone].setdefault(what, values[0])
    return dict(out)


def day():
    """{kind: {weekday/weekend: 12 rows of (people, cars, dealers, gang, police, others, 18 shares)}}, a row for every two hours from midnight."""
    rows = []
    for line in (ROOT/"game/data/popcycle.dat").read_text("latin1").splitlines():
        n = line.split("//")[0].split()
        if len(n) >= 23 and all(v.lstrip("-").isdigit() for v in n):
            rows.append([int(v) for v in n]+[0]*(24-len(n)))
    if len(rows) != 480:
        raise SystemExit(f"popcycle.dat has {len(rows)} rows, expected 480")
    return {k: dict(weekday=rows[24*i:24*i+12], weekend=rows[24*i+12:24*i+24]) for i, k in enumerate(KINDS)}


def groups(path):
    """{group: [models]} of a pedgrp or cargrp file, by the comment behind each line; the second and third of a name are San Fierro's and Las Venturas'."""
    out, last = {}, None
    for line in path.read_text("latin1").splitlines():
        body, _, note = line.partition("#")
        names = [n.strip().lower() for n in body.split(",") if n.strip()]
        if not names:
            continue
        name = re.sub(r"POPCYCLE_GROUP_|\(.*", "", note).strip().lower().replace("_", " ") or last or "?"
        last, key, n = name, name, 1
        while key in out:
            n += 1
            key = f"{name} {n}"
        out[key] = names
    return out


@lru_cache(None)
def zones():
    """Named zones, smallest first, as the game looks them up."""
    rows = {}
    for code, x, y, u, v, z, w in index(ROOT).execute("select code,minx,miny,maxx,maxy,minz,maxz from zone where type=0"):
        if w > -200 and z < 700:
            rows[code.upper(), x, y] = (code.upper(), min(x, u), min(y, v), max(x, u), max(y, v))
    return sorted(rows.values(), key=lambda r: (r[3]-r[1])*(r[4]-r[2]))


@lru_cache(None)
def raster():
    g = defaultdict(list)
    for r in zones():
        if (r[3]-r[1])*(r[4]-r[2]) < 2.5e7:
            for i in range(int(r[1]//200), int(r[3]//200)+1):
                for j in range(int(r[2]//200), int(r[4]//200)+1):
                    g[i, j].append(r)
    return g


def zone_at(x, y):
    return next((r[0] for r in raster().get((int(x//200), int(y//200)), ()) if r[1] <= x <= r[3] and r[2] <= y <= r[4]), None)


@lru_cache(None)
def level_boxes():
    return [(r[0], min(r[1], r[3]), min(r[2], r[4]), max(r[1], r[3]), max(r[2], r[4])) for r in index(ROOT).execute("select region,minx,miny,maxx,maxy from zone where type=3 and code not like 'WTH%'")]


def level_at(x, y):
    """The city that map.zon says a place belongs to; it decides which people and cars are used."""
    return LEVELS.get(next((r[0] for r in level_boxes() if r[1] <= x <= r[3] and r[2] <= y <= r[4]), 0), "CS")


def mix(rows):
    """Shares of building kinds by ground covered."""
    n = Counter()
    for kind, size in rows:
        n[kind] += size
    return {k: v/max(1, sum(n.values())) for k, v in n.items()}


def one(city):
    out = []
    for p in places(city):
        if p["type"] in ("building", "building with ground") and "span" in p:
            a, b, c, d = p["span"]
            z = zone_at(*p["at"])
            if z:
                out.append((z, GROUPS.get(p["use"], "other"), min(6000, abs((c-a)*(d-b))), p["district"]))
    return city, out


def guess(m, examples, leave=None, most=5):
    """The kind of zone whose original examples have the most similar buildings."""
    near = sorted((sqrt(sum((m.get(k, 0)-e.get(k, 0))**2 for k in {*m, *e})), kind) for code, kind, e in examples if code != leave)[:most]
    vote = Counter()
    for d, kind in near:
        vote[kind] += 1/(d+.05)
    return vote.most_common(1)[0][0] if vote else None


def main():
    known, table = script(), day()
    by, cities, names = defaultdict(list), defaultdict(Counter), defaultdict(set)
    with Pool(workers(.5, 2)) as pool:
        for city, rows in pool.imap_unordered(one, CITIES+TOWNS):
            for z, group, size, district in rows:
                by[z].append((group, size))
                cities[z][city] += 1
                names[z].add(district)
    out = {}
    for code, *box in zones():
        s = known.get(code, {})
        if code in by or s:
            x, y = (box[0]+box[2])/2, (box[1]+box[3])/2
            city = cities[code].most_common(1)[0][0] if cities[code] else None
            out.setdefault(code, dict(box=[round(v) for v in box], city=city, people_of=level_at(x, y), kind=KINDS[s["kind"]] if "kind" in s and 0 <= s["kind"] < 20 else None, race=s.get("race"), gang=s.get("gang"), dealers=s.get("dealers"), buildings=len(by[code]), mix={k: round(v, 2) for k, v in mix(by[code]).items()}, districts=sorted(d for d in names[code] if d)))
    examples = [(c, z["kind"], z["mix"]) for c, z in out.items() if z["kind"] and z["buildings"] >= 6]
    right = sum(guess(m, examples, c) == k for c, k, m in examples)
    # how likely people and cars appear at traffic points, by kind of zone
    point = defaultdict(lambda: [0, 0, 0, Counter()])
    for x, y, vehicle, flags in index(ROOT).execute("select x,y,vehicle,flags from node"):
        z = zone_at(x, y)
        kind = out.get(z, {}).get("kind")
        r = point[(kind or "not set"), "cars" if vehicle else "walkers"]
        r[0] += 1
        r[1] += flags >> 16 & 15
        r[2] += (flags >> 16 & 15) == 15
        r[3][flags >> 4 & 3] += 1
    kinds = {}
    for k in KINDS:
        rows = [z for z in out.values() if z["kind"] == k]
        full = [z["mix"] for z in rows if z["buildings"] >= 6]
        w = table[k]["weekday"]
        hour = lambda i: dict(people=w[i][0], cars=w[i][1], who={PEOPLE[j]: v for j, v in sorted(enumerate(w[i][6:]), key=lambda t: -t[1])[:4] if v})
        pt = {what: dict(points=r[0], chance=round(r[1]/r[0]/15, 2), full=round(r[2]/r[0], 2), level=dict(sorted(r[3].items()))) for (kk, what), r in point.items() if kk == k}
        kinds[k] = dict(zones=len(rows), cities=dict(Counter(NAMES[z["city"]] for z in rows if z["city"]).most_common(6)), buildings={g: round(mid([m.get(g, 0) for m in full], 2), 2) for g in sorted({g for m in full for g in m}) if mid([m.get(g, 0) for m in full], 2)} if full else {}, night=hour(0), morning=hour(4), noon=hour(6), evening=hour(9), busiest=max(r[0] for r in w), points=pt)
    files = {p.stem.split("_", 1)[1].upper(): p.stem.split("_")[0] for p in sorted((ROOT/"game/data").glob("pedgrp_*.dat"))}
    models = {("CS" if p.stem == what else p.stem.split("_", 1)[1].upper()): groups(p) for what in ("pedgrp",) for p in sorted((ROOT/"game/data").glob("pedgrp*.dat"))}
    cars = {("CS" if p.stem == "cargrp" else p.stem.split("_", 1)[1].upper()): groups(p) for p in sorted((ROOT/"game/data").glob("cargrp*.dat"))}
    share = defaultdict(Counter)
    for z in out.values():
        if z["city"]:
            share[z["city"]][z["kind"] or "not set"] += 1
    save("people.json", dict(kinds=kinds, zones=out, by_city={c: dict(v.most_common()) for c, v in share.items()}, guess_right=[right, len(examples)], day=table, own_people=sorted(files), own_cars=sorted(c for c in cars if c != "CS"), people=models, cars=cars,
         points_not_set={w: dict(points=r[0], chance=round(r[1]/r[0]/15, 2)) for (k, w), r in point.items() if k == "not set"}))
    print("zones", len(out), "with a kind", sum(z["kind"] is not None for z in out.values()), "guess from buildings right", right, "of", len(examples))
    for k, v in kinds.items():
        print(k, v["zones"], v["cities"], v["buildings"], "noon", v["noon"], "night", (v["night"]["people"], v["night"]["cars"]), {w: (p["chance"], p["level"]) for w, p in v["points"].items()})
    print("own people", sorted(files), "own cars", [c for c in cars if c != "CS"], {c: dict(v.most_common(4)) for c, v in share.items()})


if __name__ == "__main__":
    main()
