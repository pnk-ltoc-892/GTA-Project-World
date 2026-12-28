"""How the original game lays out the plot around its houses: pe_house_study.py <city>

For each kind of neighbourhood: room in front, beside and behind the house, paths and drives through the front yard, which
sides have a fence, wall or hedge, and with which texture and height. Writes data/city-survey/<city>/house_plots.json.
Fences belong to the original ground models there, so they can't be copied as objects; they are drawn along the plot.
"""
from collections import Counter, defaultdict
from math import cos, floor, hypot, sin, sqrt
import json
import pickle
import sys

import pe_neighbourhoods as N
import pe_world_formats as fmt

PAVED = ("conc", "drive", "path", "pave", "slab", "crazy", "ground256", "side", "stones", "brick", "block")
FENCE = ("fence", "fen", "hedge", "wall", "rail", "boardgate", "stonclad", "stoneclad")
NOT = ("window", "door", "sanpednhus", "firewall", "kerb")


def middle(values):
    values = sorted(values)
    return round(values[len(values)//2], 1) if values else None


def front(lot, ground):
    """Strips through the front yard: (from, to, texture) in places along the street, for paved ground from pavement to house."""
    c, s, (a, b), deep = cos(lot["out"]), sin(lot["out"]), lot["span"], lot["house"][2]
    runs, now = [], None
    for k in range(int((b-a)*2)):
        u, names = a+k/2+.25, []
        for t in (.25, .5, .75):
            hit = ground.at(lot["line"][0]-s*u-c*deep*t, lot["line"][1]+c*u-s*deep*t, lot["base"]+3, lot["base"]-3)
            names.append(ground.faces[hit[1]][2] if hit else "")
        paved = all(any(w in n for w in PAVED) and "grass" not in n for n in names)
        if paved and now:
            now[1] = u+.25
        elif paved:
            now = [u-.25, u+.25, names[1]]
            runs.append(now)
        else:
            now = None
    return runs


def fences(lots, places):
    """{lot: {side: Counter of (texture, height) by area}} from the upright faces of the original ground."""
    cells, out = defaultdict(list), defaultdict(lambda: defaultdict(Counter))
    for v in lots:
        cells[floor(v["line"][0]/60), floor(v["line"][1]/60)].append(v)
    rows = [p for p in places if p["type"] not in N.HOUSES and p["type"] not in ("plant", "street object", "interior", "water")]
    shapes = N.meshes(sorted({p["model"] for p in rows}))
    for p in rows:
        for corners, texture in shapes.get(p["model"], ((), ""))[0]:
            if not any(w in texture for w in FENCE) or any(w in texture for w in NOT):
                continue
            q = [fmt.transform(x[:3], p["pos"], p["quat"]) for x in corners]
            u, w = ([q[k][i]-q[0][i] for i in (0, 1, 2)] for k in (1, 2))
            n = u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]
            size = sqrt(sum(i*i for i in n))/2
            tall = max(x[2] for x in q)-min(x[2] for x in q)
            if size < .05 or abs(n[2])/2/size > .2 or not .4 < tall < 3.5:
                continue
            m = [sum(x[i] for x in q)/3 for i in (0, 1, 2)]
            for v in (v for a in (-1, 0, 1) for b in (-1, 0, 1) for v in cells.get((floor(m[0]/60)+a, floor(m[1]/60)+b), ())):
                a, b = N.Lots.local(None, v, m)
                if v["span"][0]-1.5 <= a <= v["span"][1]+1.5 and -1.5 < b < v["deep"]+1.5 and abs(m[2]-v["main"]["level"]) < 4:
                    side = "front" if b < v["house"][2]-1 and v["span"][0]+1.5 < a < v["span"][1]-1.5 else "back" if b > v["house"][3]+1 and v["span"][0]+1.5 < a < v["span"][1]-1.5 else "side"
                    out[v["id"]][side][texture, round(tall, 1)] += size/tall/2
    return out


def main(city):
    data = pickle.loads((N.ROOT/f"analysis/neighbourhoods/{city}.pickle").read_bytes())
    places = json.loads((N.ROOT/f"data/city-survey/{city}/places.json").read_text("utf-8"))
    ground, by, result = N.Ground(data["ground"]), defaultdict(list), {}
    found = fences(data["lots"], places)
    for v in data["lots"]:
        if v["main"]["use"] == "house":
            by[v["main"]["district"]].append(v)
    for district, lots in sorted(by.items(), key=lambda t: -len(t[1])):
        if len(lots) < 5:
            continue
        strips = {v["id"]: front(v, ground) for v in lots}
        paths = [r for rows in strips.values() for r in rows if .5 < r[1]-r[0] <= 2.6]
        drives = [r for rows in strips.values() for r in rows if 2.6 < r[1]-r[0] <= 8]
        sides = {}
        for side in ("front", "side", "back"):
            kinds, have = Counter(), 0
            for v in lots:
                mine = found.get(v["id"], {}).get(side, Counter())
                have += sum(mine.values()) > 4
                kinds.update(mine)
            sides[side] = dict(share=round(have/len(lots), 2), kinds=[[*k, round(n)] for k, n in kinds.most_common(4)])
        yard = Counter()
        for v in lots:
            yard.update(dict(v["surfaces"]))
        result[district] = dict(
            houses=len(lots), setback=middle([v["house"][2] for v in lots]), beside=middle([x for v in lots for x in (v["house"][0]-v["span"][0], v["span"][1]-v["house"][1])]),
            behind=middle([v["deep"]-v["house"][3] for v in lots]),
            path=dict(share=round(sum(any(r in paths for r in rows) for rows in strips.values())/len(lots), 2), width=middle([r[1]-r[0] for r in paths]), textures=Counter(r[2] for r in paths).most_common(3)),
            drive=dict(share=round(sum(any(r in drives for r in rows) for rows in strips.values())/len(lots), 2), width=middle([r[1]-r[0] for r in drives]), textures=Counter(r[2] for r in drives).most_common(3)),
            fences=sides, yard=yard.most_common(4))
    (N.ROOT/f"data/city-survey/{city}/house_plots.json").write_text(json.dumps(result, indent=1), "utf-8", newline="\n")
    return result


if __name__ == "__main__":
    for name, r in main(sys.argv[1]).items():
        print(name, {k: v for k, v in r.items()})
