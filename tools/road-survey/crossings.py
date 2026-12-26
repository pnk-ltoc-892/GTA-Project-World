"""Grade-separated crossings, ramps, carriageways and highways through cities. Writes crossings.json."""
from collections import Counter, defaultdict
from math import atan2, dist, floor, pi

from common import CITIES, is_held, network, place, quantiles as Q, save
from network import by, chains, major, measures, near, nodes
from profiles import profiles


def main():
    rows = [r for r in profiles() if "width" in r and r["type"] != "off surface"]
    grid = defaultdict(list)
    seg = []
    for r in rows:
        a, b = nodes[r["i"][0]], nodes[r["i"][1]]
        k = len(seg)
        seg.append((a, b, r))
        for t in (0, .5, 1):
            grid[floor((a[1]+(b[1]-a[1])*t)/40), floor((a[2]+(b[2]-a[2])*t)/40)].append(k)
    found, seen = [], set()
    for ks in grid.values():
        for i, m in enumerate(ks):
            for n in ks[i+1:]:
                if (m, n) in seen or m == n:
                    continue
                seen.add((m, n))
                (a, b, r), (c, d, q) = seg[m], seg[n]
                if abs(r["z"]-q["z"]) < 3.5:
                    continue
                e = lambda p, u, v: (v[1]-u[1])*(p[2]-u[2])-(v[2]-u[2])*(p[1]-u[1])
                if e(a, c, d)*e(b, c, d) < 0 and e(c, a, b)*e(d, a, b) < 0:
                    up, low = (r, q) if r["z"] > q["z"] else (q, r)
                    ang = abs(atan2(r["dy"], r["dx"])-atan2(q["dy"], q["dx"])) % pi
                    found.append((up["type"], low["type"], round(up["z"]-low["z"], 1), round(min(ang, pi-ang)*180/pi), round(r["x"]), round(r["y"]), r["place"]))
    out = {"separated": {}}
    c = defaultdict(list)
    for f in found:
        c[f"{f[0]} over {f[1]}"].append(f)
    for k, v in sorted(c.items(), key=lambda q: -len(q[1])):
        out["separated"][k] = dict(count=len(v), height=Q([f[2] for f in v if f[2] < 60] or [0]), angle=Q([f[3] for f in v], (.1, .5)), examples=[f[4:] for f in v[::max(1, len(v)//4)]][:4])
        print(k, out["separated"][k])
    # Ramps: one-way, one-lane routes that touch a highway
    ramps = []
    for p in chains():
        rs = [by.get((a, b)) for a, b in zip(p, p[1:])]
        rs = [r for r in rs if r]
        if not rs or not all(r["lanes"] and sum(r["lanes"]) == 1 for r in rs):
            continue
        t = [{by[e, m]["type"] for m in near[e] if (e, m) in by}-{None} for e in (p[0], p[-1])]
        hw = ["highway" in q for q in t]
        ln = sum(dist(nodes[a][1:3], nodes[b][1:3]) for a, b in zip(p, p[1:]))
        if not any(hw) or ln < 40 or is_held(*nodes[p[0]][1:3]):
            continue
        g, rad, _ = measures(p)
        ramps.append(dict(length=ln, climb=abs(nodes[p[0]][3]-nodes[p[-1]][3]), width=Q([r["width"] for r in rs if "width" in r] or [0], (.5,))[0], grade=max(g) if g else None, radius=min((r[0] for r in rad), default=None), x=round(nodes[p[0]][1]), y=round(nodes[p[0]][2]), place=place(*nodes[p[0]][1:3]),
                          other=sorted(set().union(*t)-{"highway"}), raised=any(r["below"] and 3 < r["below"][0] < 60 for r in rs)))
    out["ramps"] = dict(count=len(ramps), length=Q([r["length"] for r in ramps]), climb=Q([r["climb"] for r in ramps]), width=Q([r["width"] for r in ramps]), steepest=Q([r["grade"] for r in ramps if r["grade"] is not None]), tightest=Q([r["radius"] for r in ramps if r["radius"]]),
                        joins=Counter("+".join(r["other"]) for r in ramps).most_common(6), places=Counter(r["place"] for r in ramps).most_common(12), examples=[(r["x"], r["y"], r["place"], round(r["length"])) for r in ramps[::max(1, len(ramps)//8)]])
    print("ramps", out["ramps"])
    # Parallel carriageways
    sep = []
    for r in rows:
        if r["type"] != "highway" or not r["lanes"] or 0 not in r["lanes"]:
            continue
        for k in grid.get((floor(r["x"]/40), floor(r["y"]/40)), ()):
            q = seg[k][2]
            if q is not r and q["type"] == "highway" and r["dx"]*q["dx"]+r["dy"]*q["dy"] < -.97 and abs(q["z"]-r["z"]) < 4:
                t, s = (q["x"]-r["x"])*r["dy"]-(q["y"]-r["y"])*r["dx"], (q["x"]-r["x"])*r["dx"]+(q["y"]-r["y"])*r["dy"]
                if abs(s) < 10 and 6 < abs(t) < 45:
                    sep.append((abs(t), t > 0, abs(q["z"]-r["z"])))
    out["carriageways"] = dict(count=len(sep), spacing=Q([s[0] for s in sep]), opposite_on_right=round(sum(s[1] for s in sep)/len(sep), 2), height_difference=Q([s[2] for s in sep]))
    print("carriageways", out["carriageways"])
    # Highways in and out of cities
    t = defaultdict(Counter)
    for r in rows:
        if r["type"] == "highway":
            up = r["below"] and 3 < r["below"][0] < 60
            t["city" if r["place"] in CITIES else "country"]["raised" if up else "ground"] += r["length"]/1000
    out["highway_level"] = {k: {a: round(b, 1) for a, b in v.items()} for k, v in t.items()}
    print("highways", out["highway_level"])
    w = defaultdict(list)
    for r in rows:
        if r["type"] == "highway":
            w[r["place"]].append(r["width"])
    out["highway_width_by_place"] = {k: Q(v, (.1, .5, .9)) for k, v in w.items() if len(v) > 100}
    print(out["highway_width_by_place"])
    save("crossings.json", out)


if __name__ == "__main__":
    main()
