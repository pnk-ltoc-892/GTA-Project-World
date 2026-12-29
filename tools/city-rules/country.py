"""Open country: how houses group along roads, and how thickly trees and bushes stand on each kind of ground. country.py  Writes data/city-rules/country.json."""
from collections import Counter, defaultdict
from math import floor, hypot
from multiprocessing import Pool
import pickle

from base import ROOT, TOWNS, Grid, kept, mid, places, q, save, workers
from streets import Streets


def one(city):
    import pe_neighbourhoods as N
    s, rows = Streets(city), places(city)
    houses = [p for p in rows if p["type"] in N.HOUSES and not p.get("part_of")]
    g = Grid(60)
    for h in houses:
        g.add(*h["at"], h)
    seen, groups = set(), []
    for h in houses:
        if h["id"] in seen:
            continue
        todo, group = [h], []
        seen.add(h["id"])
        while todo:
            a = todo.pop()
            group.append(a)
            for _, b in g.near(*a["at"], 60):
                if b["id"] not in seen:
                    seen.add(b["id"])
                    todo.append(b)
        groups.append(group)
    size = Counter("1" if len(x) == 1 else "2 to 4" if len(x) < 5 else "5 to 14" if len(x) < 15 else "15 and more" for x in groups)
    far, kinds = [], defaultdict(Counter)
    for x in groups:
        cx, cy = mid([h["at"][0] for h in x]), mid([h["at"][1] for h in x])
        hit = s.nearest(cx, cy, None, 90)
        if hit:
            far.append(abs(hit[0])-hit[2]["width"]/2)
        for h in x:
            kinds["alone or few" if len(x) < 5 else "hamlet or town"][h["use"] or "other"] += 1
    # plants on each kind of ground, by hectare squares
    ground = N.Ground(pickle.loads((ROOT/f"analysis/neighbourhoods/{city}.pickle").read_bytes())["ground"])
    plants, land = defaultdict(list), defaultdict(int)
    for p in rows:
        if p["type"] == "plant" and "hydrant" not in p["name"]:
            plants[floor(p["pos"][0]/50), floor(p["pos"][1]/50)].append(p["name"].lower())
    tone = {}
    for (i, j) in {(floor(x/5), floor(y/5)) for x, y in ground.cells}:
        hits = [ground.at(i*50+a, j*50+b) for a in (12, 38) for b in (12, 38)]
        t = Counter(ground.faces[h[1]][2] for h in hits if h)
        if t:
            tone[i, j] = t.most_common(1)[0][0]
    per = defaultdict(lambda: [0, 0, Counter(), 0])
    for c, t in tone.items():
        r = per[t]
        r[0] += 1
        r[1] += len(plants.get(c, ()))
        r[2].update(plants.get(c, ()))
        r[3] += bool(plants.get(c))
    top = {t: dict(hectares=round(r[0]*.25), plants_per_hectare=round(r[1]/(r[0]*.25), 1), squares_with_plants=round(r[3]/r[0], 2), species=[n for n, _ in r[2].most_common(4)]) for t, r in sorted(per.items(), key=lambda v: -v[1][0])[:14] if r[0] >= 12}
    return city, dict(groups=len(groups), group_size=size, middle_of_group_from_road=q(far, digits=0), uses={k: v.most_common(6) for k, v in kinds.items()}, ground=top)


if __name__ == "__main__":
    out = {}
    with Pool(min(10, workers(1., 2))) as pool:
        for c, v in pool.imap_unordered(one, TOWNS, chunksize=1):
            out[c] = v
            print(c, v["groups"], dict(v["group_size"]), v["middle_of_group_from_road"], v["uses"])
            for t, r in v["ground"].items():
                print("    ", t, r)
    save("country.json", out)
