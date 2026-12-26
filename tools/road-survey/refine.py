"""Follow-up questions raised by test set A. Writes refine.json."""
from collections import Counter, defaultdict
from math import dist

from common import load, quantiles as Q, save
from network import by, chains, near, nodes
from profiles import profiles


def main():
    out = {}
    rows = [r for r in profiles() if "width" in r and r["type"] != "off surface"]
    # 1. How often does the width change along one route?
    change, change_at, ratio = defaultdict(list), Counter(), defaultdict(list)
    bank = defaultdict(list)
    for p in chains():
        rs = [by.get((a, b)) for a, b in zip(p, p[1:])]
        at = 0.
        seq = []
        for r in rs:
            if r and "width" in r and r["type"] != "off surface":
                at += r["length"]
                seq.append((at, r))
        for i, (s, r) in enumerate(seq):
            far = next((q for t, q in seq[i:] if t-s > 100), None)
            if far:
                change[r["type"]].append(abs(far["width"]-r["width"])/r["width"] > .15)
        end = seq[-1][0] if seq else 0
        for s, r in seq:  # width near junctions against mid-route
            if end > 160:
                ratio[r["type"], "near" if min(s, end-s) < 25 else "mid"].append(r["width"])
        # 2. Is the outer edge of a curve raised?
        for (_, a), (_, b), (_, c) in zip(seq, seq[1:], seq[2:]):
            u, v, w = dist((a["x"], a["y"]), (b["x"], b["y"])), dist((b["x"], b["y"]), (c["x"], c["y"])), dist((a["x"], a["y"]), (c["x"], c["y"]))
            turn = (b["x"]-a["x"])*(c["y"]-b["y"])-(b["y"]-a["y"])*(c["x"]-b["x"])
            if abs(turn) > .02 and u+v > 12:
                rad = u*v*w/(2*abs(turn))
                forward = 1 if (c["x"]-a["x"])*b["dx"]+(c["y"]-a["y"])*b["dy"] > 0 else -1
                # tilt is right minus left; a left turn has its outer edge on the right
                bank[b["type"], "tight" if rad < 80 else "medium" if rad < 250 else "wide"].append(b["tilt"]*forward*(1 if turn > 0 else -1)*100)
    out["width_changes_within_100"] = {t: round(sum(v)/len(v), 2) for t, v in change.items()}
    out["width_near_and_mid_route"] = {f"{t}, {k}": Q(v, (.25, .5, .75)) for (t, k), v in ratio.items()}
    out["outer_edge_raised_percent"] = {f"{t}, {k}": dict(count=len(v), tilt=Q(v, (.05, .25, .5, .75, .95)), raised=round(sum(q > 1 for q in v)/len(v), 2), lowered=round(sum(q < -1 for q in v)/len(v), 2)) for (t, k), v in sorted(bank.items()) if len(v) > 60}
    # 3. Kerbs in and out of cities
    kerb = defaultdict(Counter)
    steps = defaultdict(list)
    for r in rows:
        for s in (r["L"], r["R"]):
            if s.get("next"):
                k = "kerb" if .08 <= s["step"] <= .26 else "flush" if abs(s["step"]) < .06 else "wall or barrier" if s["step"] > .26 else "other"
                kerb[f"{r['type']}, {'city' if r['city'] else 'country'}"][k] += 1
                steps[s["next"], k][:0] = []
    out["edges"] = {k: {a: round(b/sum(v.values()), 2) for a, b in v.most_common()} for k, v in kerb.items()}
    # 4. What is under highways with hidden ground?
    hid = [r for r in rows if r["type"] == "highway" and r["below"] and r["below"][0] < 3]
    out["highway_hidden_ground"] = dict(places=Counter(r["place"] for r in hid).most_common(6), surfaces=Counter(r["surface"] for r in hid).most_common(5), depth=Counter(round(r["below"][0], 1) for r in hid).most_common(5), examples=[(round(r["x"]), round(r["y"])) for r in hid[::max(1, len(hid)//6)]])
    # 5. Width choices of each surface: share of length at each rounded width
    ws = defaultdict(Counter)
    for r in rows:
        ws[r["surface"], r["type"]][round(r["width"]/2.5)*2.5] += r["length"]
    out["width_choices"] = {f"{k[0]} / {k[1]}": [(w, round(v/sum(c.values()), 2)) for w, v in c.most_common(4)] for k, c in sorted(ws.items(), key=lambda q: -sum(q[1].values()))[:80]}
    lane = Counter(round(r["width"]/5, 1) == round(r["width"]/5) for r in rows)
    out["width_is_multiple_of_5"] = round(lane[True]/sum(lane.values()), 2)
    for k, v in out.items():
        print(k, v if k != "width_choices" else dict(list(v.items())[:14]))
    save("refine.json", out)


if __name__ == "__main__":
    main()
