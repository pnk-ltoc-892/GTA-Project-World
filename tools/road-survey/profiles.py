"""Turn stored sections into measured edges, widths, banks and joins. Writes cache/profiles.pickle."""
from collections import Counter
from functools import lru_cache

from classes import kind, tally
from common import CITIES, cached, network, place


def side(runs, k):
    """Measure one side: road edge, kerb, walk, and the ground beyond."""
    edge, z = 0., None
    i = 0
    tex = Counter()
    while i < len(runs):
        t, own, t0, z0, t1, z1 = runs[i]
        what = k(t)
        ahead = next((j for j in range(i, min(i+3, len(runs))) if k(runs[j][0]) in ("road", "track")), None)
        if what in ("road", "track") or what in ("shadow", "rail") or ahead is not None and abs(runs[ahead][2]-edge) < 1.2 and i:
            edge, z = abs(t1), z1
            tex[t] += abs(t1-t0)
            i += 1
            continue
        break
    if z is None:
        return None
    out = dict(edge=edge, z=z, tex=dict(tex), drawn=[r[1] for r in runs[:i]])
    if i == len(runs):
        return {**out, "next": None}
    n = runs[i]
    out.update(next=k(n[0]), next_tex=n[0], step=round(n[3]-z, 3), gap=round(abs(n[2])-edge, 3), same=n[1] == runs[i-1][1])
    # Paved walk or kerb strip
    j, walk = i, 0.
    while j < len(runs) and k(runs[j][0]) in ("walk", "hard", "other") and abs(runs[j][4])-edge < 14:
        walk = abs(runs[j][4])-edge
        j += 1
    out["walk"] = round(walk, 2)
    # Height of the ground at fixed distances from the road edge
    h = {}
    for d in (1, 2, 3, 5, 8, 12, 20, 30, 40):
        at = edge+d
        for r in runs[i:]:
            a, b = abs(r[2]), abs(r[4])
            if a <= at <= b and b > a:
                h[d] = round(r[3]+(r[5]-r[3])*(at-a)/(b-a)-z, 2)
                break
    out["h"] = h
    # Where the road model ends and other ground takes over
    first = runs[i-1][1]
    for a, b in zip(runs[i-1:], runs[i:]):
        if a[1] == first and b[1] != first:
            out["owner_ends"] = round(abs(a[4])-edge, 2)
            out["seam"] = (round(b[3]-a[5], 3), round(abs(b[2])-abs(a[4]), 3))
            break
    # Slopes of the strips leaving the edge
    out["strips"] = [(k(r[0]), r[0], round(abs(r[4])-abs(r[2]), 2), round((r[5]-r[3])/max(abs(r[4])-abs(r[2]), .02), 3)) for r in runs[i:i+4]]
    out["reach"] = round(abs(runs[-1][4])-edge, 1)
    return out


def make():
    records, names, _ = cached("sections.pickle", None)
    return build(records, names, tally(records))


def build(records, names, votes):
    nodes, links = network()
    k = lru_cache(None)(lambda t: kind(t, votes))
    out = []
    for r in records:
        if "z" not in r or not r["right"] or not r["left"]:
            continue
        a, b = side(r["left"], k), side(r["right"], k)
        lane = next((q for q in links[r["a"]] if q[0] == r["b"]), None)
        mid = r["right"][0][0]
        m = k(mid) if k(mid) != "shadow" else (k(max(b["tex"], key=b["tex"].get)) if b and b["tex"] else "shadow")
        w = place(r["x"], r["y"])
        flags = nodes[r["a"]][4]
        q = dict(i=(r["a"], r["b"]), x=r["x"], y=r["y"], z=r["z"], dx=r["dx"], dy=r["dy"], length=r["length"], rise=r["rise"], place=w,
                 city=w in CITIES, hw=bool(flags & 8192), lanes=lane[1:3] if lane else None, surface=mid, kind=m, below=r["below"], above=r["above"],
                 L=a, R=b, ends=r["ends"], model=names[r["right"][0][1]][0])
        if a and b:
            q["width"] = round(a["edge"]+b["edge"], 2)
            q["tilt"] = round((b["z"]-a["z"])/max(q["width"], .5), 3)
            walks = sum(s.get("walk", 0) > 1 and .02 < s.get("step", 0) < .6 for s in (a, b))
            q["type"] = "track" if m == "track" else "highway" if q["hw"] and m == "road" else "street" if m == "road" and walks else "road" if m == "road" else "off surface"
        else:
            q["type"] = "track" if m == "track" else "off surface"
        out.append(q)
    return out


def profiles():
    return cached("profiles.pickle", make)


if __name__ == "__main__":
    from common import quantiles as Q
    rows = profiles()
    records, _, _ = cached("sections.pickle", None)
    votes = tally(records)
    print(Counter(kind(t, votes) for t in votes))
    print("road-like by votes only:", [t for t in votes if votes[t] > 900 and kind(t, votes) == "road" and kind(t, {}) != "road"][:60])
    off = Counter()
    for r in rows:
        if r["type"] == "off surface":
            off[r["surface"]] += r["length"]
    print("off surface", [(t, round(v)) for t, v in off.most_common(40)])
    for t in ("street", "road", "highway", "track"):
        s = [r for r in rows if r["type"] == t]
        print(t, len(s), f"{sum(r['length'] for r in s)/1000:.0f} km")
        print("  width", Q([r["width"] for r in s if "width" in r]), "lanes", Counter(r["lanes"] for r in s).most_common(6))
        print("  grade %", Q([abs(r["rise"])/r["length"]*100 for r in s], (.5, .75, .9, .95, .99)), "tilt %", Q([abs(r.get("tilt", 0))*100 for r in s], (.5, .9, .95)))
        e = [x for r in s for x in (r["L"], r["R"]) if x and x.get("next")]
        print("  next to edge", Counter(x["next"] for x in e).most_common(6), "step", Q([x["step"] for x in e]), "walk", Q([x["walk"] for x in e if x["walk"] > .5]))
        for d in (1, 2, 3, 5, 8, 12, 20, 30, 40):
            print("   h@", d, Q([x["h"][d] for x in e if d in x["h"]]), end=";")
        print("\n  same model beyond edge", f"{sum(x['same'] for x in e)/max(1, len(e)):.0%}", "model ends after", Q([x["owner_ends"] for x in e if "owner_ends" in x]),
              "seam step", Q([x["seam"][0] for x in e if "seam" in x]), "seam gap", Q([x["seam"][1] for x in e if "seam" in x]))
        print("  hidden ground under centre", f"{sum(bool(r['below']) and r['below'][0] < 3 for r in s)/len(s):.0%}", "elevated >4", f"{sum(bool(r['below']) and r['below'][0] > 4 for r in s)/len(s):.0%}")
