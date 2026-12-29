"""How lots sit along a street: width, setback, gaps, order of neighbours, repeats, straightness, heights, corners. lot_rules.py

Writes data/city-rules/lots.json: for every city and kind of building, and for all cities together.
"""
from collections import Counter, defaultdict
from math import atan2, cos, hypot, pi, sin
from multiprocessing import Pool
import sys

from base import CITIES, TOWNS, Grid, kept, mid, places, q, save, survey, workers
from streets import GROUPS, Streets


def one(city):
    lots, streets = kept(f"lots-{city}.pickle"), Streets(city)
    models = survey("models.json")
    by, rows = {v["id"]: v for v in lots}, []
    near = Grid(60)
    for v in lots:
        near.add(*v["line"], v)
    for v in lots:
        m, h = v["main"], v["house"]
        w = models[str(m["model"])]
        x, y = v["line"]
        hit = streets.nearest(x, y, m["level"], 40)
        r = dict(city=city, id=v["id"], use=m["use"], group=GROUPS.get(m["use"], "other"), district=m["district"], block=m["block"], model=m["model"], name=m["name"], at=m["at"],
                 front=round(h[1]-h[0], 1), depth=round(h[3]-h[2], 1), roof=w["roof"], setback=round(h[2], 1), walk=round(v["road"]-v["walk"], 1), deep=round(v["deep"], 1),
                 behind=round(v["deep"]-h[3], 1), wide=round(v["span"][1]-v["span"][0], 1), corner=v["corner"], sheds=len(v["small"]), things=len(v["with"]), parts=len(v["parts"]), slope=v["slope"], bare=v["bare"],
                 surfaces=v["surfaces"], left=v["left"], right=v["right"])
        if hit:
            t, s, row = hit
            turn = (v["out"]-atan2(row["dy"], row["dx"])) % pi
            r["askew"] = round(abs(turn-pi/2)*180/pi, 1)
            r["street_width"], r["street_z"], r["grade"], r["type"] = row["width"], row["z"], round(abs(row["rise"])/row["length"]*100, 1), row["type"]
            r["above_street"] = round(v["base"]-row["z"], 2)  # the yard's ground over the roadway
            # the building's own foot: lowest wall point
            r["foot"] = round(m["pos"][2]+w["low"][2]-row["z"], 2)
        for k in ("left", "right"):
            o = by.get(v[k])
            if o:
                gap = None
                us = [(-(p[0]-x)*sin(v["out"])+(p[1]-y)*cos(v["out"])) for p in o["main"]["ring"]]
                gap = min(us)-h[1] if k == "left" else h[0]-max(us)
                r["gap_"+k] = round(gap, 1)
                r["step_"+k] = round(o["base"]-v["base"], 2)
                r["line_"+k] = round(o["house"][2]-h[2], 1)
                r["next_"+k] = o["main"]["use"]
                r["same_"+k] = o["main"]["model"] == m["model"]
        twins = [d for d, o in near.near(x, y, 400) if o is not v and o["main"]["model"] == m["model"]]
        r["twin"] = round(min(twins)) if twins else None
        close = sorted(((d, o) for d, o in near.near(x, y, 150) if o is not v), key=lambda t: t[0])[:9]
        r["variety"] = round(len({o["main"]["model"] for _, o in close})/len(close), 2) if len(close) > 5 else None
        r["same_use_near"] = round(sum(GROUPS.get(o["main"]["use"], "other") == r["group"] for _, o in close)/len(close), 2) if len(close) > 5 else None
        rows.append(r)
    return city, rows


def table(rows):
    pick = lambda k: [r[k] for r in rows if r.get(k) is not None]
    sides = [(r[f"gap_{k}"], abs(r[f"line_{k}"]), abs(r[f"step_{k}"]), r[f"same_{k}"]) for r in rows for k in ("left", "right") if f"gap_{k}" in r]
    n = len(rows)
    return dict(lots=n, front=q(pick("front"), digits=1), depth=q(pick("depth"), digits=1), height=q(pick("roof"), digits=1), setback=q(pick("setback"), digits=1), pavement=q([v for v in pick("walk") if v > .4], digits=1), lot_width=q(pick("wide"), digits=1),
                lot_depth=q(pick("deep"), digits=1), behind=q(pick("behind"), digits=1), in_a_row=round(sum(bool(r["left"] or r["right"]) for r in rows)/n, 2), corner=round(sum(r["corner"] for r in rows)/n, 2),
                askew=q(pick("askew"), (.5, .75, .9, .95), 1), gap=q([s[0] for s in sides], digits=1), touching=round(sum(s[0] < .6 for s in sides)/max(1, len(sides)), 2), front_line_differs=q([s[1] for s in sides], (.5, .75, .9), 1),
                floor_step_to_neighbour=q([s[2] for s in sides], (.5, .75, .9)), same_model_next_door=round(sum(s[3] for s in sides)/max(1, len(sides)), 2), twin_within_100=round(sum(1 for r in rows if r["twin"] and r["twin"] < 100)/n, 2),
                variety=mid(pick("variety")), same_use_near=mid(pick("same_use_near")), yard_above_street=q(pick("above_street")), foot_above_street=q(pick("foot")), yard_slope=q([v for v in pick("slope") if v < 50]), has_shed=round(sum(r["sheds"] > 0 for r in rows)/n, 2),
                loose_things=q(pick("things"), (.25, .5, .75), 0))


if __name__ == "__main__":
    todo, rows = sys.argv[1:] or CITIES+TOWNS, []
    with Pool(min(len(todo), workers(.6, 2))) as pool:
        for city, r in pool.imap_unordered(one, todo, chunksize=1):
            rows += r
            print(city, len(r), flush=True)
    from base import keep
    keep("lot-rows.pickle", rows)
    out = {}
    for scope in ("all", *todo):
        mine = [r for r in rows if scope in ("all", r["city"]) and (scope != "all" or r["city"] in CITIES)]
        out[scope] = {g: table(s) for g in ("homes", "apartments", "shops", "downtown", "industrial", "public", "other") if len(s := [r for r in mine if r["group"] == g]) >= 8}
    nxt = defaultdict(Counter)
    for r in rows:
        if r["city"] in CITIES:
            for k in ("left", "right"):
                if r.get("next_"+k) is not None:
                    nxt[r["group"]][GROUPS.get(r["next_"+k], "other")] += 1
    out["next_door"] = {g: {k: round(n/sum(c.values()), 2) for k, n in c.most_common()} for g, c in nxt.items()}
    save("lots.json", out)
    for g, t in out["all"].items():
        print("\n", g, t)
    print(out["next_door"])
