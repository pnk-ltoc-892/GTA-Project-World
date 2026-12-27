"""Decide what each place still needs and suggest a building for every gap: plan.py

Reads the graded survey and writes plan.json: how often each essential service appears in the finished cities, what every place to
fill needs, ranked buildings for each drawn shape, a mix for blocks with nothing drawn, and the objects that belong on each kind of
block. Suggestions only; nothing is placed.
"""
from collections import Counter, defaultdict
from math import ceil, hypot
import re

from city import ROOT, area_of, load, save, settings, slug

DOORS = [  # the original game's entrance markers, by name
    ("weapon shop", r"AMMUN"), ("clothes shop", r"CLOTHGP|CSCHP|CSDESGN|CSEXL|CSSPRT|LACS1"), ("barber or tattoo", r"BARBER|TATT"),
    ("restaurant or fast food", r"FDBURG|FDCHICK|FDPIZA|FDREST|DINER|REST2"), ("bar or club", r"^BAR\d|STRIP|PDOMES|UFOBAR|GENOTB"),
    ("casino", r"CASINO|TRICAS|MAFCAS"), ("gym", r"^GYM"), ("police station", r"^POLICE"), ("grocery shop", r"^X7|^X711"), ("hotel or motel", r"MOTEL|SVHOT")]
NAMES = [  # models whose name says what they are
    ("fuel station", r"petrol|gas_?stat|fuel_?st|gasstn|_gas01|ngassta"), ("weapon shop", r"ammu"), ("restaurant or fast food", r"burger|pizza|cluck|donut|diner|cafe|restau"),
    ("grocery shop", r"market|grocer|liquor|superm|7_11|walgr"), ("car repair or spray shop", r"spray|modshop|autosh|mechanic"),
    ("car park", r"car_?park(?!_?sign)|multist|cpark"), ("hotel or motel", r"hotel|motel|\bhtl"), ("casino", r"casino")]
CITIES = ["Los Santos", "San Fierro", "Las Venturas", "Liberty City", "Vice City", "Carcer City", "Cottonmouth", "Bullworth", "Rose City", "Independence"]
MARKED = CITIES[:3]  # only these have entrance markers, so only these count shops fully
NEAR = 160  # pieces of one service closer than this are one place
# Smallest number for a place, by size: below 12 hectares, below 60, and larger. A service missing here follows only its rate.
LEAST = {"police station": (0, 1, 1), "fire station": (0, 1, 1), "hospital or clinic": (0, 1, 1), "church": (1, 1, 2), "fuel station": (1, 1, 2),
         "school or college": (0, 1, 1), "town hall or court": (0, 1, 1), "bank": (0, 1, 1), "grocery shop": (1, 1, 2), "restaurant or fast food": (1, 2, 4),
         "bar or club": (0, 1, 2), "weapon shop": (0, 1, 1), "clothes shop": (0, 1, 1), "barber or tattoo": (0, 1, 1), "gym": (0, 0, 1), "hotel or motel": (0, 1, 1),
         "car repair or spray shop": (0, 1, 1), "car park": (0, 0, 1), "power substation": (0, 0, 1), "museum, theatre or gallery": (0, 0, 1), "cinema": (0, 0, 1),
         "railway station": (0, 0, 1), "stadium or arena": (0, 0, 1), "airport terminal": (0, 0, 0), "prison": (0, 0, 0), "casino": (0, 0, 0)}
PER_CITY = {"school or college", "town hall or court", "museum, theatre or gallery", "cinema", "railway station", "stadium or arena", "airport terminal", "prison", "power substation", "casino"}  # counted by city, not by area
SUITS = {"police station": "downtown shops", "fire station": "shops industrial", "hospital or clinic": "downtown shops", "church": "homes shops", "school or college": "homes shops",
         "town hall or court": "downtown", "bank": "downtown shops", "museum, theatre or gallery": "downtown shops", "cinema": "shops downtown", "power substation": "industrial",
         "hotel or motel": "downtown shops", "car park": "downtown shops", "casino": "downtown", "gym": "shops homes"}
KIND = {"mixed shops": "shops", "homes": "homes", "downtown": "downtown", "industrial": "industrial"}
WANTED = {  # share of the score each use earns on each kind of block
    "homes": {"house": 1, "apartments": .7, "small building": .5, "shop": .35, "garage or fuel": .3},
    "shops": {"shop": 1, "garage or fuel": .6, "apartments": .6, "hotel": .6, "mid-height building": .6, "office": .6, "small building": .6, "low building": .5, "large low building": .4},
    "downtown": {"high-rise": 1, "office": 1, "hotel": .8, "mid-height building": .7, "shop": .6, "apartments": .6, "low building": .2, "large low building": .3},
    "industrial": {"industrial": 1, "large low building": .7, "low building": .6, "garage or fuel": .5, "mid-height building": .4, "small building": .5}}
HEIGHT = {"homes": (3, 15), "shops": (3.5, 28), "downtown": (9, 110), "industrial": (3.5, 28)}
THINGS = [("bin", r"bin\d?|trash|dump|garbage|rubbish|cj_dump|skip"), ("lamp or signal", r"lamp|light|traf|lite"), ("tree", r"(?<!s)(?<!peach)tree|palm|elm|oak|ash|pine|cedar|hazel|locust|fir_|redwood|cypress|euc"), ("bush or plant", r"bush|veg|plant|hedge|flower|grass|cactus|weed|fern|pot_|ivy"),
          ("fence or wall", r"fence|fnce|rail|barrier|gate|bollard|mesh"), ("bench or seat", r"bench|seat|chair"),
          ("post, phone or hydrant", r"hydrant|phone|mail|postbox|parkingm|meter|news|vend"), ("sign", r"sign|bill|_ad"), ("pole or wires", r"tele|pole|wire|pylon")]


def merge(points):
    """Points closer than NEAR joined into places: [(x, y, indexes)]."""
    left, out = list(range(len(points))), []
    while left:
        group = [left.pop()]
        for i in group:
            near = [j for j in left if hypot(points[i][0]-points[j][0], points[i][1]-points[j][1]) < NEAR]
            group += near
            left = [j for j in left if j not in near]
        out.append((sum(points[i][0] for i in group)/len(group), sum(points[i][1] for i in group)/len(group), group))
    return out


def doors():
    """The original game's entrances outdoors: (service, x, y)."""
    out = []
    for path in sorted((ROOT/"game/data/maps").rglob("*")):
        if path.suffix.lower() != ".ipl":
            continue
        inside = False
        for line in path.read_text("latin-1").splitlines():
            line = line.strip()
            if line.lower() == "enex":
                inside = True
            elif line.lower() == "end":
                inside = False
            elif inside and line.count(",") > 12:
                f = [q.strip(' "') for q in line.split(",")]
                if float(f[2]) < 700:  # interiors sit high above the map
                    out += [(s, float(f[0]), float(f[1])) for s, p in DOORS if re.search(p, f[13])][:1]
    return out


def named(models):
    """{model: service}, from the hand-checked list first and names second."""
    listed = {n: s for s, text in settings()["services"].items() for n in text.split()}
    out = {}
    for m, v in models.items():
        s = listed.get(v["name"])
        if not s and v.get("type") in ("building", "building with ground", "small structure"):
            s = next((s for s, p in NAMES if re.search(p, v["name"])), None)
        if s:
            out[m] = s
    return out


def need(rate, hectares, service, there, joined=False):
    """How many of a service a place still needs. One joined to a finished city shares its services, so only the rate counts."""
    size = 0 if hectares < 12 else 1 if hectares < 60 else 2
    wanted = 0 if service in PER_CITY else round(rate*hectares/100)
    return max(0, max(0 if joined else LEAST[service][size], wanted)-there)


def rank(shape, kind, models, near, used, skip=()):
    """Catalogue buildings for a drawn shape, best first: [(score, model)]."""
    w, s = shape["rect"][2:4]
    low, high = HEIGHT[kind]
    out = []
    for m in shape["fits"]:
        if m in skip:
            continue
        v = models[m]
        x, y = sorted((v["box"][2]-v["box"][0], v["box"][3]-v["box"][1]), reverse=True)
        size = 1-min(1, (abs(x-w)/w+abs(y-s)/s+abs(v["tall"]-shape["fill"]))/.45)
        use = WANTED[kind].get(v["use"], 0)
        tall = 1 if low <= v["roof"] <= high else 0
        style = 1 if near[0] in v["areas"] else .6 if near[1] in v["areas"] else 0
        front = {"sure": 1, "likely": .7}.get(v.get("front_sure"), .2)
        if not use or not tall or not sum(v["fronts"]):
            continue  # wrong for this kind of block, or no door or window to be seen
        out.append((round(.3*size+.8*use+.2*style+.2*front-.1*min(used[m], 8), 3), m))
    return sorted(out, reverse=True)


def main():
    models, blocks, sites = load("models.json"), load("blocks.json"), load("sites.json")
    service = named(models)
    never = set(settings()["not_for_filling"].split())
    public = {n for text in settings()["services"].values() for n in text.split()}
    skip = {m for m, v in models.items() if v["name"] in never | public}  # public buildings are only given as services
    fill = settings()["fill_areas"]
    entrances, holds, best = doors(), {}, {}  # holds: {model: service} of the building behind each door
    where = defaultdict(list)  # service: [(x, y, model or None)]
    things = defaultdict(Counter)  # block kind: how often each loose object stands there
    kinds = {b["id"]: b["kind"] for b in blocks if b.get("kind") and b["state"] == "built"}
    area = Counter()
    for a in {a for v in models.values() for a in v["areas"]}:
        for p in load(f"{slug(a)}/places.json"):
            m = str(p["model"])
            if m in service:
                where[service[m]].append((*p["at"], m))
            if p["type"] in ("building", "building with ground") and models[m]["gap"] < .25:
                x0, y0, x1, y1 = p["span"]
                for k, (s, x, y) in enumerate(entrances):
                    if x0-3 < x < x1+3 and y0-3 < y < y1+3 and (x1-x0)*(y1-y0) < best.get(k, (6000,))[0]:
                        best[k] = (x1-x0)*(y1-y0), m, s
            if p["block"] in kinds and p["type"] in ("street object", "plant", "fence or wall", "sign"):
                things[kinds[p["block"]]][m] += 1
    for _, m, s in best.values():
        holds.setdefault(m, s)
    for s, x, y in entrances:
        where[s].append((x, y, None))
    # What finished cities are made of.
    land = defaultdict(Counter)
    for b in blocks:
        if b["id"] in kinds and b["place"] not in fill:
            land[area_of(*b["at"])][b["kind"]] += b["area"]/1e4
            area[b["kind"]] += b["area"]/1e4
    count = {c: {} for c in CITIES}
    spots = {}
    for s in LEAST:
        spots[s] = merge(where[s])
        for x, y, _ in spots[s]:
            c = area_of(x, y)
            if c in count and not any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in fill.values()):
                count[c][s] = count[c].get(s, 0)+1
    rate = {}
    shops = {s for s, _ in DOORS if s != "police station"}
    for s in LEAST:
        cities = MARKED if s in shops else CITIES
        # A city without one may only lack a telling name. Counting it gives the low figure, leaving it out the high one.
        found = sum(count[c].get(s, 0) for c in cities)
        every, some = (sum(sum(land[c].values()) for c in cities if any_ or count[c].get(s)) for any_ in (True, False))
        rate[s] = [round(100*found/every, 2), round(100*found/some, 2)] if found else [0, 0]
    offered = defaultdict(list)
    for m, s in [*service.items(), *((m, s) for m, s in holds.items() if m not in service)]:
        v = models[m]
        if v["type"] == "building" and v["gap"] < .25 and v["uses"] and v["name"] not in never and s != "airport terminal":
            offered[s].append(m)
    centre = {c: tuple(sum(b["at"][i]*b["area"] for b in rows)/sum(b["area"] for b in rows) for i in (0, 1))
              for c in CITIES if (rows := [b for b in blocks if b["id"] in kinds and area_of(*b["at"]) == c and b["place"] not in fill])}
    # Kind of every block still to fill; blank ones take after their neighbours.
    todo = [b for b in blocks if b["state"] in ("empty", "partly built", "blank")]
    sure = [(b["at"], b["area"], b["kind"] if b["kind"] in WANTED else KIND.get(b["guess"])) for b in blocks if b["state"] in ("empty", "partly built", "built")]
    sure = [q for q in sure if q[2]]
    recipe = load("recipes.json")
    places, picks, used = {}, {}, defaultdict(Counter)
    by = defaultdict(list)
    for b in todo:
        by[b["place"]].append(b)
    for s in sites:
        by[s["place"]].append(s)
    for place, rows in by.items():
        mid = tuple(sum(b["at"][i] for b in rows)/len(rows) for i in (0, 1))
        near = sorted(centre, key=lambda c: hypot(centre[c][0]-mid[0], centre[c][1]-mid[1]))[:2]
        if place in centre:
            near = [place]+[c for c in near if c != place][:1]
        hectares = sum(b.get("area", 0) for b in rows)/1e4
        standing = 0
        if place in fill:
            standing = sum(b["area"] for b in blocks if b["place"] == place and b["id"] in kinds)/1e4
        q = fill.get(place)
        there = Counter()
        for s in LEAST:
            there[s] = sum(q[0] <= x <= q[2] and q[1] <= y <= q[3] for x, y, _ in spots[s]) if q else 0
        kind_of = {}
        for b in rows:
            k = KIND.get(b.get("guess"))
            if not k:
                votes = Counter()
                for at, size, other in sure:
                    d = hypot(at[0]-b["at"][0], at[1]-b["at"][1])
                    if d < 400:
                        votes[other] += 1/(60+d)
                k = votes.most_common(1)[0][0] if votes else "homes" if "state" not in b or b["area"] < 6000 else "shops"
            kind_of[b["id"]] = k
        # Services first: the best fitting free shape, away from others of the same kind.
        # The far edges of finished cities only have scattered gaps; their services stand already.
        wants = {s: need(sum(rate[s])/2, hectares+standing, s, there[s], place in settings()["joined"]) for s in LEAST} if q else {}
        given, taken = defaultdict(list), {}
        shapes = [(b, i, d) for b in rows for i, d in enumerate(b["drawn"]) if d.get("built", 0) < .4]
        for s in sorted(wants, key=lambda s: (len(offered[s]), s)):
            options = []
            for b, i, d in shapes:
                w, h = d["rect"][2:4]
                for m in offered[s]:
                    v = models[m]
                    x, y = sorted((v["box"][2]-v["box"][0], v["box"][3]-v["box"][1]), reverse=True)
                    # A service may stand smaller than the drawing, never much larger.
                    if .5*w <= x <= w+4 and .5*h <= y <= h+4:
                        good = kind_of[b["id"]] in SUITS.get(s, "shops downtown homes industrial").split()
                        options.append((.6*(x*y)/(w*h)+.5*good+.2*(near[0] in v["areas"])+.1*("state" in b), b["id"], i, m, d["rect"][:2]))
            options.sort(key=lambda q: (-q[0], q[1:4]))
            for _, b, i, m, at in options:
                if len(given[s]) >= wants[s]:
                    break
                if (b, i) in taken or any(hypot(at[0]-g["at"][0], at[1]-g["at"][1]) < 250 for g in given[s]) or used[place][m] and len(offered[s]) > wants[s]:
                    continue
                taken[b, i] = m
                used[place][m] += 1
                given[s].append({"block": b, "shape": i, "model": m, "at": [round(z) for z in at]})
        # What found no drawn shape goes on a block with nothing drawn.
        hosts = defaultdict(list)
        for s in sorted(wants, key=lambda s: (len(offered[s]), s)):
            for b in sorted((b for b in rows if b.get("state") == "blank"), key=lambda b: (len(hosts[b["id"]]), kind_of[b["id"]] not in SUITS.get(s, "shops downtown").split(), b["id"])):
                if len(given[s]) >= wants[s]:
                    break
                if any(hypot(b["at"][0]-g["at"][0], b["at"][1]-g["at"][1]) < 250 for g in given[s]) or len(hosts[b["id"]]) > 1:
                    continue
                w, h = b["rect"][2:4]
                fit = []
                for m in offered[s]:
                    v = models[m]
                    x, y = sorted((v["box"][2]-v["box"][0], v["box"][3]-v["box"][1]), reverse=True)
                    if x < .8*w and y < .8*h and x*y < .45*b["area"]:
                        fit.append((used[place][m], near[0] not in v["areas"], -x*y, m))
                if fit:
                    m = min(fit)[3]
                    used[place][m] += 1
                    hosts[b["id"]].append((s, m))
                    given[s].append({"block": b["id"], "shape": None, "model": m, "at": b["at"]})
        done = Counter()
        for b in rows:
            k, out = kind_of[b["id"]], {"kind": kind_of[b["id"]]}
            out["shapes"] = {}
            local = Counter()
            for i, d in enumerate(b["drawn"]):
                if d.get("built", 0) >= .4 or "fits" not in d:
                    continue
                best = rank(d, k, models, near, used[place]+local+local, skip)
                first = taken.get((b["id"], i))
                if first:
                    done["service"] += 1
                elif best:
                    done["matched"] += 1
                    local[best[0][1]] += 1
                else:
                    done["none"] += 1
                out["shapes"][i] = {"service": (service.get(first) or holds.get(first)) if first else None, "pick": first or (best[0][1] if best else None), "others": [m for _, m in best if m != first][:6]}
            used[place].update(local)
            if b.get("state") == "blank":
                r = recipe[k]
                n = max(1, round(r["buildings_per_hectare"]*b["area"]/1e4))
                mix = Counter({u: c for u, c in r["uses"].items() if u in WANTED[k]})
                total = sum(mix.values())
                small = sorted((q for q in b["rect"][2:4]))[0]
                stock = [m for m, v in models.items() if v["type"] == "building" and m not in skip and not v["special"] and v["gap"] < .15 and near[0] in v["areas"] and WANTED[k].get(v["use"], 0) >= .6
                         and HEIGHT[k][0] <= v["roof"] <= HEIGHT[k][1] and sum(v["fronts"]) and v.get("front_sure") in ("sure", "likely")
                         and min(v["box"][2]-v["box"][0], v["box"][3]-v["box"][1]) < .6*small and max(v["box"][2]-v["box"][0], v["box"][3]-v["box"][1]) < .9*max(b["rect"][2:4])
                         and (v["box"][2]-v["box"][0])*(v["box"][3]-v["box"][1]) < .5*b["area"]]
                stock.sort(key=lambda m: (used[place][m], -WANTED[k][models[m]["use"]], models[m]["front_sure"] != "sure", m))
                out["mix"] = {"count": n, "uses": {u: ceil(n*c/total) for u, c in mix.most_common(4) if n*c/total > .4}, "models": stock[:max(6, min(n, 12))], "services": hosts[b["id"]]}
                used[place].update(stock[:min(n, 12)])
            picks[b["id"]] = out
        places[place] = {"hectares": round(hectares, 1), "standing": round(standing, 1), "style": near, "need": {s: n for s, n in wants.items() if n},
                         "there": {s: n for s, n in there.items() if n}, "given": {s: g for s, g in given.items() if g}, "shapes": dict(done)}
    # The commonest loose objects of each kind of block, by what they are.
    objects = {}
    for k in WANTED:
        groups = defaultdict(Counter)
        for m, n in things[k].items():
            v = models[m]
            name = next((g for g, p in THINGS if re.search(p, v["name"])), {"plant": "bush or plant", "sign": "sign", "fence or wall": "fence or wall"}.get(v["type"], "other"))
            groups[name][m] += n
        objects[k] = {g: {"per_hectare": round(sum(c.values())/area[k], 2), "models": [m for m, _ in c.most_common(6)]} for g, c in sorted(groups.items(), key=lambda q: -sum(q[1].values())) if g != "other"}
    save("plan.json", {"cities": {c: {"hectares": round(sum(land[c].values()), 1), "land": {k: round(n/sum(land[c].values()), 3) for k, n in land[c].most_common()}, "services": count[c]} for c in CITIES if land[c]},
                       "land": {k: round(n/sum(area.values()), 3) for k, n in area.most_common()}, "rate": rate, "offered": offered, "places": places, "blocks": picks, "objects": objects})
    print("services per 100 hectares", rate)
    for c in CITIES:
        print(f"  {c:14} {sum(land[c].values()):6.0f} ha", count[c])
    for p, v in sorted(places.items(), key=lambda q: -q[1]["hectares"])[:14]:
        lack = {s: n-len(v["given"].get(s, [])) for s, n in v["need"].items() if n > len(v["given"].get(s, []))}
        print(f"  {p:30}", v["style"], "needs", sum(v["need"].values()), "without a spot", lack, v["shapes"])
    print("all shapes", sum((Counter(v["shapes"]) for v in places.values()), Counter()))


if __name__ == "__main__":
    main()
