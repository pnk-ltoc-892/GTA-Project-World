"""How two kinds of road meet in the original game: transitions.py   Writes data/city-rules/transitions.json and config/road_transitions.json.

Two ways of meeting are measured from the checked road sections (data/road-network/cache/profiles.pickle):
  goes on   one road becomes another on the same line: over what length width, pavement, kerb and surface change
  joins     a side road meets a road that runs through: angle, mouth, slope of the last stretch, whose surface lies in the middle
The settings file holds the middle values the road builder uses; the data file holds the ranges and real places to look at.
"""
from collections import Counter, defaultdict
from math import atan2, degrees, dist, pi
import json

from base import ROOT, cached, mid, q, save

TYPES = ("highway", "road", "street", "track")
RANK = {t: n for n, t in enumerate(TYPES)}
FAR = 90  # how far from the meeting point each road is followed


def network():
    """Sections by path point; each as seen going away from that point: (other end, section, +1 or -1)."""
    near = defaultdict(list)
    for r in cached("profiles.pickle", None):
        if r["type"] in TYPES and "width" in r and r["L"] and r["R"]:
            a, b = r["i"]
            near[a].append((b, r))
            near[b].append((a, r))
    return near


def follow(near, node, first):
    """Sections of one road away from a point: [(distance of the section's middle, section)] up to FAR."""
    out, s, here, (nxt, r) = [], 0., node, first
    seen = {node}
    while s < FAR:
        out.append((s+r["length"]/2, r))
        s += r["length"]
        if nxt in seen:
            break
        seen.add(nxt)
        on = [(b, o) for b, o in near[nxt] if b != here and o is not r]
        if len(on) != 1 or on[0][1]["type"] != r["type"]:
            break
        here, (nxt, r) = nxt, on[0]
    return out


walked = lambda r: sum((r[k].get("walk") or 0) > 1.5 and .05 < (r[k].get("step") or 0) < .6 for k in "LR")
kerbed = lambda r: sum(.05 < (r[k].get("step") or 0) < .6 for k in "LR")


def usual(rows, get):
    v = [get(r) for d, r in rows if d > 25] or [get(rows[-1][1])]
    return sorted(v)[len(v)//2]


def change(a, b, get, slack):
    """Length around the meeting point in which a value is neither road's own: how far it stays away from each road's usual."""
    out = 0.
    for rows in (a, b):
        own = usual(rows, get)
        for d, r in rows:
            if abs(get(r)-own) <= slack:
                out += max(0, d-r["length"]/2)
                break
    return out


def measure():
    near = network()
    goes, joins = defaultdict(list), defaultdict(list)
    for n, ways in near.items():
        one = {tuple(sorted(r["i"])): (b, r) for b, r in ways}
        ways = list(one.values())
        kinds = [r["type"] for _, r in ways]
        if len(ways) == 2 and kinds[0] != kinds[1]:
            ways.sort(key=lambda w: RANK[w[1]["type"]])
            a, b = (follow(near, n, w) for w in ways)
            la, lb = sum(r["length"] for _, r in a), sum(r["length"] for _, r in b)
            if min(la, lb) < 30 or max(r["width"] for _, r in a+b) > 46:
                continue
            ra, rb = a[0][1], b[0][1]
            surf = [r["surface"] for _, r in a+b]
            ends = {usual_surface(a), usual_surface(b)}
            only = [t for d, r in a+b if d < 30 for t in {r["surface"], *r["L"]["tex"], *r["R"]["tex"]} if t not in ends]
            goes[ra["type"], rb["type"]].append(dict(at=[round(ra["x"]), round(ra["y"])], place=ra["place"], widths=(usual(a, lambda r: r["width"]), usual(b, lambda r: r["width"])), taper=change(a, b, lambda r: r["width"], 1.), walk=(usual(a, walked), usual(b, walked)),
                                                  walk_taper=change(a, b, walked, 0), step=abs(ra["z"]-rb["z"])-(abs(ra["rise"])+abs(rb["rise"]))/2, grades=(abs(ra["rise"])/ra["length"]*100, abs(rb["rise"])/rb["length"]*100), surfaces=(usual_surface(a), usual_surface(b)), between=sorted(set(only)), same=len(ends) == 1))
        elif len(ways) in (3, 4):
            ang = [(atan2(*((lambda d: (d[1], d[0]))(away(r, n)))), r, b) for b, r in ways]
            best = max(((abs(turn(p[0], o[0])), RANK_OF(p[1])+RANK_OF(o[1]), i, j) for i, p in enumerate(ang) for j, o in enumerate(ang) if i < j), key=lambda t: (t[0] > 2.7, -t[1], t[0]))
            if best[0] < 2.6:
                continue
            _, _, i, j = best
            main = ang[i], ang[j]
            if main[0][1]["type"] != main[1][1]["type"]:
                continue
            for k, (a, r, b) in enumerate(ang):
                if k in (i, j):
                    continue
                rows = follow(near, n, (b, r))
                if sum(o["length"] for _, o in rows) < 40:
                    continue
                slant = min(abs(turn(a, main[0][0])), abs(turn(a, main[1][0])))
                firsts = [o for d, o in rows if d < 20] or [r]
                joins[main[0][1]["type"], r["type"]].append(dict(at=[round(r["x"]), round(r["y"])], place=r["place"], angle=degrees(slant), mouth=max(o["width"] for d, o in rows if d < 22) if any(d < 22 for d, _ in rows) else r["width"], own=usual(rows, lambda o: o["width"]), through=main[0][1]["width"], grade=max(abs(o["rise"])/o["length"]*100 for o in firsts), walk=(walked(main[0][1]), usual(rows, walked)),
                                                              same=usual_surface(rows) == main[0][1]["surface"], surfaces=(main[0][1]["surface"], usual_surface(rows))))
    return goes, joins


RANK_OF = lambda r: RANK[r["type"]]


def usual_surface(rows):
    n = Counter()
    for _, r in rows:
        n[r["surface"]] += r["length"]
    return n.most_common(1)[0][0]


def away(r, n):
    s = 1 if r["i"][0] == n else -1
    return r["dx"]*s, r["dy"]*s


def turn(a, b):
    return (b-a+pi) % (2*pi)-pi


def spread(rows, get, digits=1):
    v = [get(r) for r in rows]
    return q([x for x in v if x is not None], (.1, .25, .5, .75, .9), digits)


def some(rows, n=6):
    """A few places, spread over regions."""
    by, out = defaultdict(list), []
    for r in rows:
        by[r["place"]].append(r)
    for k in range(n):
        for p in sorted(by, key=lambda p: -len(by[p])):
            if len(by[p]) > k and len(out) < n:
                out.append([*by[p][len(by[p])*k//n]["at"], p])
    return out


def main():
    goes, joins = measure()
    data = {"goes_on": {}, "joins": {}}
    for (a, b), rows in sorted(goes.items(), key=lambda t: -len(t[1])):
        data["goes_on"][f"{a} to {b}"] = dict(count=len(rows), widths=[spread(rows, lambda r, k=k: r["widths"][k]) for k in (0, 1)], width_differs=round(sum(abs(r["widths"][0]-r["widths"][1]) > 1 for r in rows)/len(rows), 2), taper=spread([r for r in rows if abs(r["widths"][0]-r["widths"][1]) > 1] or rows, lambda r: r["taper"]),
                                              pavement_sides=[round(sum(r["walk"][k] for r in rows)/len(rows), 2) for k in (0, 1)], pavement_ends_over=spread(rows, lambda r: r["walk_taper"]), height_step=spread(rows, lambda r: max(0, r["step"]), 2), grade=spread(rows, lambda r: max(r["grades"])),
                                              same_surface=round(sum(r["same"] for r in rows)/len(rows), 2), surfaces=Counter(" > ".join(r["surfaces"]) for r in rows if not r["same"]).most_common(12), only_there=Counter(t for r in rows for t in r["between"]).most_common(12), places=some(rows))
    for (a, b), rows in sorted(joins.items(), key=lambda t: -len(t[1])):
        data["joins"][f"{b} into {a}"] = dict(count=len(rows), angle=spread(rows, lambda r: r["angle"]), mouth=spread(rows, lambda r: r["mouth"]), own_width=spread(rows, lambda r: r["own"]), wider_at_mouth=spread(rows, lambda r: r["mouth"]-r["own"]), last_20_grade=spread(rows, lambda r: r["grade"]), same_surface=round(sum(r["same"] for r in rows)/len(rows), 2),
                                             surfaces=Counter(" < ".join(r["surfaces"]) for r in rows if not r["same"]).most_common(10), places=some(rows))
    save("transitions.json", data)
    for part, table in data.items():
        for k, v in table.items():
            if v["count"] >= 12:
                print(part, k, {a: b for a, b in v.items() if a not in ("surfaces", "only_there", "places")})
                print("      ", v["surfaces"][:4], v.get("only_there", [])[:5], v["places"][:3])
    return data


if __name__ == "__main__":
    main()
