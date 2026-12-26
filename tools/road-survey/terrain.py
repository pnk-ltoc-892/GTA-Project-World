"""How the ground is shaped beside each road type. Writes terrain_stats.json."""
from collections import Counter, defaultdict

from common import quantiles as Q, save
from profiles import profiles

FAR = 20


def shape(r):
    a, b = r["L"].get("h", {}), r["R"].get("h", {})
    if FAR not in a or FAR not in b:
        return "open edge"
    p, q = a[FAR], b[FAR]
    t = 1.5
    if abs(p) < t and abs(q) < t:
        return "level"
    if p > t and q > t:
        return "cut"
    if p < -t and q < -t:
        return "fill"
    if p > t and q < -t or q > t and p < -t:
        return "sidehill"
    return "one side up" if max(p, q) > t else "one side down"


def main():
    groups = defaultdict(list)
    for r in profiles():
        if r["type"] in ("street", "road", "highway", "track") and r["L"] and r["R"] and not (r["below"] and r["below"][0] > 3):
            groups[r["type"]].append(r)
    out = {}
    for t, rows in groups.items():
        total = sum(r["length"] for r in rows)
        c = defaultdict(list)
        for r in rows:
            c[shape(r)].append(r)
        print(f"== {t}: {total/1000:.0f} km at ground level")
        out[t] = {}
        for s, rs in sorted(c.items(), key=lambda q: -sum(r["length"] for r in q[1])):
            ups, downs = [], []
            for r in rs:
                for e in (r["L"], r["R"]):
                    h = e.get("h", {})
                    if FAR in h and 3 in h:
                        (ups if h[FAR] > 0 else downs).append(h)
            ex = sorted(rs, key=lambda r: -r["length"])[::max(1, len(rs)//4)][:4]
            d = dict(share=round(sum(r["length"] for r in rs)/total, 3), places=Counter(r["place"] for r in rs).most_common(4), examples=[(round(r["x"]), round(r["y"]), r["place"]) for r in ex])
            for label, hs in (("up", ups), ("down", downs)):
                if len(hs) > 30 and s not in ("level", "open edge"):
                    d[label] = {f"slope_{a}_{b}": Q([abs(h[b]-(h[a] if a else 0))/(b-a)*100 for h in hs if b in h and (a in h or not a)], (.25, .5, .75, .95))
                                for a, b in ((0, 1), (1, 3), (3, 8), (8, 20), (20, 40))}
            out[t][s] = d
            print(s, d["share"], {k: v for k, v in d.items() if k in ("up", "down")}, d["places"][:3])
        # verge strips by texture
        strips = Counter()
        for r in rows:
            for e in (r["L"], r["R"]):
                if e.get("strips"):
                    strips[r["surface"], e["strips"][0][1]] += 1
        out[t]["edge_textures"] = [(*k, v) for k, v in strips.most_common(60)]
        # ends of the walkable surface
        stop = Counter(e if isinstance(e, str) else e[0] for r in rows for e in r["ends"])
        out[t]["profile_stops"] = stop
        steps = [abs(e["seam"][0]) for r in rows for e in (r["L"], r["R"]) if "seam" in e]
        gaps = [e["seam"][1] for r in rows for e in (r["L"], r["R"]) if "seam" in e]
        out[t]["seams"] = dict(count=len(steps), flush=round(sum(s < .05 and abs(g) < .05 for s, g in zip(steps, gaps))/max(1, len(steps)), 3), step=Q(steps, (.5, .9, .95, .99)), gap=Q(gaps, (.5, .9, .95, .99)))
        print("stops", dict(stop), "seams", out[t]["seams"])
        under = [r["below"][0] for r in rows if r["below"]]
        out[t]["hidden_ground"] = dict(share=round(len(under)/len(rows), 3), depth=Q(under))
        print("hidden ground under centre", out[t]["hidden_ground"])
    save("terrain_stats.json", out)


main()
