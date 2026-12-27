"""Figures for the road and rail plan, per work area. Writes plan_numbers.json."""
from collections import Counter, defaultdict
from math import dist, floor
import json

from common import ROOT, load, place, save
from mapcrop import PX, pixel
from missing import EVERY, final, share
from profiles import profiles
from trace_map import lines

LIMIT = dict(rail=.05, highway=.07, road=.12, tunnel=.07)


def regions():
    """Work area of a point: the smallest built region whose box holds it, else the original map region."""
    cfg = json.loads((ROOT/"config/regions.json").read_text("utf-8"))
    boxes = sorted(((b[2]-b[0])*(b[3]-b[1]), k, b) for k, v in cfg.items() if (b := v.get("box")) and k not in ("sea-floor", "south-seams"))
    return lambda x, y: next((k for _, k, b in boxes if b[0] <= x <= b[2] and b[1] <= y <= b[3]), None)


def edged(r):
    """Pale edging on both sides marks the line that passes over."""
    def tint(o):
        c = pixel(int((r["x"]-r["dy"]*o+24000)*PX), int((24000-r["y"]-r["dx"]*o)*PX))
        return 138 <= c[0] <= 185 and c[0]-c[1] >= 5 and 3 <= c[2]-c[1] <= 24 and c[1] > 125
    return any(tint(o) for o in (9, 11, 13)) and any(tint(-o) for o in (9, 11, 13))


def main():
    t, area = final(), regions()
    gone = [r for r in t if r["state"] == "missing"]
    # streets: more than 700 units of road line within 125 units
    grid = defaultdict(float)
    for r in t:
        if r["kind"] in ("road", "highway"):
            grid[floor(r["x"]/125), floor(r["y"]/125)] += EVERY
    town = lambda r: sum(grid.get((floor(r["x"]/125)+a, floor(r["y"]/125)+b), 0) for a in (-1, 0, 1) for b in (-1, 0, 1))/9 > 190
    by = defaultdict(Counter)
    for r in gone:
        k = "street" if r["kind"] == "road" and town(r) else r["kind"]
        a = area(r["x"], r["y"]) if r["land"] != "old" else None
        by[a or "original: "+place(r["x"], r["y"])][k] += share(r)
    # slope: how far the line must leave today's ground to stay inside the limit
    runs = defaultdict(list)
    for n, r in enumerate(gone):
        runs[r["line"]].append(r)
    need = defaultdict(list)
    for rs in runs.values():
        k = max({r["kind"] for r in rs}, key=[r["kind"] for r in rs].count)
        rs = [r for r in rs if r["z"] is not None]
        if k not in LIMIT or len(rs) < 12:
            continue
        s = [0.]
        for a, b in zip(rs, rs[1:]):
            s.append(s[-1]+dist((a["x"], a["y"]), (b["x"], b["y"])))
        z = [max(r["z"], 5.) for r in rs]  # over water a deck stands above the sea
        up = [max(z[j]-LIMIT[k]*abs(s[i]-s[j]) for j in range(len(z))) for i in range(len(z))]
        lo = [min(z[j]+LIMIT[k]*abs(s[i]-s[j]) for j in range(len(z))) for i in range(len(z))]
        for r, u, l, h in zip(rs, up, lo, z):
            need[k].append((abs((u+l)/2-h), r))
    shape = {}
    for k, v in need.items():
        d = sorted(q[0] for q in v)
        worst = []
        for e, r in sorted(v, key=lambda q: -q[0]):
            if all(dist((r["x"], r["y"]), w[:2]) > 900 for w in worst):
                worst.append((round(r["x"]), round(r["y"]), round(e)))
            if len(worst) == 8:
                break
        shape[k] = dict(km=round(len(d)*EVERY/1000, 1), median=round(d[len(d)//2], 1), p90=round(d[int(.9*len(d))], 1), over_6=round(sum(q > 6 for q in d)/len(d), 3), over_12=round(sum(q > 12 for q in d)/len(d), 3), worst=worst)
    # joins: where a missing run touches an existing one
    ls = lines()
    here = defaultdict(list)
    for r in t:
        if r["state"] == "there":
            here[r["kind"] in ("rail",), floor(r["x"]/30), floor(r["y"]/30)].append(r)
    near = defaultdict(list)
    for r in profiles():
        if "width" in r and r["type"] != "off surface":
            near[floor(r["x"]/40), floor(r["y"]/40)].append(r)
    joins, surf = defaultdict(list), Counter()
    order = defaultdict(list)
    for r in t:
        order[r["line"]].append(r)
    for rs in order.values():
        for i, r in enumerate(rs):
            if r["state"] != "missing" or r["runway"]:
                continue
            edge = i and rs[i-1]["state"] == "there" or i+1 < len(rs) and rs[i+1]["state"] == "there"
            if not edge and i in (0, len(rs)-1):
                c = [q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in here.get((r["kind"] == "rail", floor(r["x"]/30)+a, floor(r["y"]/30)+b), ()) if q["line"] != r["line"] and dist((q["x"], q["y"]), (r["x"], r["y"])) < 30]
                edge = bool(c)
            k = "road" if r["kind"] in ("road", "highway", "tunnel") else r["kind"]
            if edge and all(dist((r["x"], r["y"]), q) > 40 for q in joins[k]):
                joins[k].append((r["x"], r["y"]))
                if k == "road":
                    c = [(dist((q["x"], q["y"]), (r["x"], r["y"])), q["surface"]) for a in (-1, 0, 1) for b in (-1, 0, 1) for q in near.get((floor(r["x"]/40)+a, floor(r["y"]/40)+b), ())]
                    if c:
                        surf[min(c)[1]] += 1
    # over-passes among missing lines
    bridge = Counter()
    for rs in order.values():
        inside = False
        for r in rs:
            e = r["state"] == "missing" and r["kind"] in ("road", "highway", "rail") and edged(r)
            if e and not inside:
                bridge[r["kind"], "over water" if r["z"] is not None and r["z"] < .5 or r["land"] == "water" else "over land"] += 1
            inside = e
    out = dict(areas={k: {a: round(b, 1) for a, b in v.items()} for k, v in sorted(by.items(), key=lambda q: -sum(q[1].values()))}, shaping=shape, joins={k: len(v) for k, v in joins.items()}, join_places={k: [[round(a), round(b)] for a, b in v] for k, v in joins.items()},
               join_surfaces=surf.most_common(25), edged={f"{a} {b}": n for (a, b), n in bridge.items()})
    save("plan_numbers.json", out)
    tot = Counter()
    for k, v in out["areas"].items():
        print(k, v)
        tot.update(v)
    print("TOTAL", {a: round(b, 1) for a, b in tot.items()})
    for k in ("shaping", "joins", "join_surfaces", "edged"):
        print(k, out[k])


if __name__ == "__main__":
    main()
