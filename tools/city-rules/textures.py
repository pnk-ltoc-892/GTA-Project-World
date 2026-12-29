"""Which textures are roadway and which are pavement in each finished city, read from where traffic and walkers go: textures.py

Traffic cross-sections name the roadway; walking paths on top of it name the pavement. Writes data/city-rules/textures.json.
"""
from collections import Counter, defaultdict

from base import CITIES, NAMES, TOWNS, cached, save
from classes import kind, tally
from common import network, place
import re

PARKING = re.compile(r"greyground|carpark|airpt|crackedground|concrete|_gras|grassroad|dirt")
NOT_PAVE = re.compile(r"shadow|white$|image|^plot|drain|wall|desmud|crop|sand(?!256)|dirt(?!_law|ypave)|forest|mount|bmx|roof|water|indust133|snow|road(?!side)|_rd|track|line$|curb|marb|bathtile")


def main():
    records, _, _ = cached("sections.pickle", None)
    votes = tally(records)
    nodes, _ = network()
    highway = {(r["a"], r["b"]): bool(nodes[r["a"]][4] & 8192) for r in records}
    road, walk, beyond = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    for r in records:
        if "z" not in r:
            continue
        w = place(r["x"], r["y"])
        if 13000 <= r["x"] < 15000 and 11000 <= r["y"] < 13000:
            w = "Bullworth"
        for side in (r["left"], r["right"]):
            if not side:
                continue
            road[w][side[0][0]] += r["length"]
            edge = None
            fast = highway.get((r["a"], r["b"]))
            for t, _, t0, z0, t1, z1 in side:
                a, b = abs(t0), abs(t1)
                k = kind(t, votes)
                if edge is None:
                    if k in ("road", "track", "shadow", "rail") and a < 16:
                        road[w][t] += r["length"]*min(1, (b-a)/5)
                        continue
                    edge = a, z0
                if not fast and b-edge[0] < 9 and .04 < z1-edge[1] < .7 and b-a > .8:
                    walk[w][t] += r["length"]
                else:
                    beyond[w][t] += r["length"]
                    break
    out = {}
    for slug, name in NAMES.items():
        a, b = road[name], walk[name]
        total = sum(a.values()) or 1
        roads = [t for t, n in a.most_common() if n > .0004*total and kind(t, votes) in ("road", "track") and n > .6*b[t] and not PARKING.search(t)]
        paves = [t for t, n in b.most_common() if n > .003*sum(b.values()) and t not in roads and (kind(t, votes) == "walk" or not NOT_PAVE.search(t))
                 and not re.search(r"(?<!side)grass(?!pave|256$)|lawngr|^grass", t)]
        out[slug] = dict(road=roads, pavement=paves)
    save("textures.json", out)
    return out


if __name__ == "__main__":
    import json
    from base import ROOT
    out = main()
    hand = json.loads((ROOT/"config/neighbourhoods.json").read_text("utf-8"))["cities"]
    for c in CITIES+TOWNS:
        print(c, len(out[c]["road"]), out[c]["road"][:7], "|", len(out[c]["pavement"]), out[c]["pavement"][:9])
        if c in hand:
            for k in ("road", "pavement"):
                print("   ", k, "both", len(set(hand[c][k]) & set(out[c][k])), "only by hand", sorted(set(hand[c][k])-set(out[c][k])), "only here", sorted(set(out[c][k])-set(hand[c][k])))
