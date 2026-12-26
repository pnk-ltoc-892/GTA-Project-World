"""Measure locked test places and score saved predictions: measure.py A."""
from collections import Counter
from math import atan2, degrees, dist, hypot, pi
from multiprocessing import Pool
import json
import sys

from classes import RAIL, TRACK, kind, tally
from common import DATA, ROOT, World, cached, index, load, network, save
from profiles import build
from sections import section, trace
from structures import water_level


def work(job):
    t, votes = job
    nodes, links = network()
    x, y, z = t["x"], t["y"], t["z"]
    reach = 60 if t["kind"] not in ("bridge", "track") else 110
    world = World((x-reach-70, y-reach-70, x+reach+70, y+reach+70))
    recs, used = [], set()
    for a, n in nodes.items():
        if n[0] != "car" or abs(n[1]-x) > reach or abs(n[2]-y) > reach or abs(n[3]-z) > 25:
            continue
        for q in links.get(a, ()):
            b = q[0]
            if b not in nodes or b == a or (b, a) in used:
                continue
            o = nodes[b]
            ln = hypot(o[1]-n[1], o[2]-n[2])
            if o[0] != "car" or not 3 < ln < 400:
                continue
            used.add((a, b))
            m = [(p+q_)/2 for p, q_ in zip(n[1:4], o[1:4])]
            s = section(world, *m, (o[1]-n[1])/ln, (o[2]-n[2])/ln)
            if s:
                recs.append(dict(a=a, b=b, x=m[0], y=m[1], dx=(o[1]-n[1])/ln, dy=(o[2]-n[2])/ln, length=ln, rise=o[3]-n[3], **s))
    rows = build(recs, world.names, votes)
    out = dict(id=t["id"], links=len(rows))
    if t["kind"] == "rail":
        p = [tuple(map(float, r.split()[:3])) for r in (ROOT/"game/data/Paths"/t["name"]).read_text().splitlines()[1:] if len(r.split()) > 2]
        k = min(range(len(p)), key=lambda i: dist(p[i], (x, y, z)))
        near = [i for i in range(max(1, k-12), min(len(p)-2, k+12)) if dist(p[i], (x, y, z)) < 90]
        w, tex, gap, cover, beside, rad = [], Counter(), [], [], [], []
        for i in near:
            a, b = p[i], p[i+1]
            ln = dist(a[:2], b[:2])
            if ln < .5:
                continue
            m = [(u+v)/2 for u, v in zip(a, b)]
            dx, dy = (b[0]-a[0])/ln, (b[1]-a[1])/ln
            cut = [q for q in world.cut(m[0], m[1], dy, -dx, 30) if abs(q[1]-m[2]) < 20]
            tr = trace(cut, m[2], 30)
            if not tr:
                continue
            gap.append(m[2]-tr[0])
            for r in (tr[1][0][:1]+tr[1][1][:1]):
                tex[r[0]] += 1
            on = [q for q in cut if q[4] == tr[1][1][0][0] and abs(q[1]-tr[0]) < .5 and q[6] and q[0] < 1 and q[2] > -1]
            if on:
                w.append(max(q[2] for q in on)-min(q[0] for q in on))
            cover.append(any(h[0] > tr[0]+3 for h in world.at(m[0], m[1])))
            for side in tr[1]:
                h = [r[3]+(r[5]-r[3])*(6-abs(r[2]))/max(abs(r[4])-abs(r[2]), .01) for r in side if abs(r[2]) <= 6 <= abs(r[4])]
                beside += [v-tr[0] for v in h]
        for a, b, c in zip(near, near[2:], near[4:]):
            u, v, q = (dist(p[i][:2], p[j][:2]) for i, j in ((a, b), (b, c), (a, c)))
            ar = abs((p[b][0]-p[a][0])*(p[c][1]-p[a][1])-(p[b][1]-p[a][1])*(p[c][0]-p[a][0]))/2
            rad.append(u*v*q/(4*ar) if ar > .02 else 9999)
        run = sum(dist(p[i][:2], p[i+1][:2]) for i in near[:-1])
        med = lambda v: sorted(v)[len(v)//2] if v else None
        out.update(track_width=med(w), surface=[q for q, _ in tex.most_common(3)], grade=abs(p[near[-1]][2]-p[near[0]][2])/max(run, 1)*100, radius=min(rad, default=None), path_minus_surface=med(gap), covered=sum(cover) > len(cover)/2, beside=med(beside))
        return out, rows
    if t["kind"] == "track":
        rows = [r for r in rows if r["type"] == "track"]
    good = [r for r in rows if "width" in r]
    if not good and t["kind"] == "track":  # a piece without traffic points: cut it along its longest edges
        from track_pieces import tile_work
        import track_pieces
        track_pieces.is_held = lambda x, y: False
        pid = index(ROOT).execute("select id from placement where is_lod=0 and abs(x-?)<.1 and abs(y-?)<.1 and abs(z-?)<.1 order by id", (x, y, z)).fetchall()
        got = [g for (q,) in pid for g in tile_work(((int(x//500), int(y//500)), [(q, t["name"])]))]
        cuts = [c for g in got for c in g["cuts"]]
        if cuts:
            main_tex = Counter()
            for c in cuts:
                main_tex[c[0]] += 1
            c0 = [c for c in cuts if c[0] == main_tex.most_common(1)[0][0]]
            med = lambda v: sorted(v)[len(v)//2] if v else None
            out.update(type="track", surface=c0[0][0], surfaces=[a for a, _ in main_tex.most_common(4)], width=med([c[1] for c in c0]), grade=med([c[2] for c in c0]), edge_step=None, walk=None, hidden_ground=False, seam=[], bank=med([abs(h[20]-h[3])/17*100 for c in c0 for h in c[3] if 20 in h and 3 in h and abs(h[20]) > 1.5]), tilt=0, cuts=len(c0))
            return out, rows
    if not good:
        return out, rows
    if t["kind"] in ("city road", "country road", "highway", "junction") and t["node"] is not None:
        good.sort(key=lambda r: dist((r["x"], r["y"]), (x, y)))
        at = [r for r in good if t["node"] in r["i"]]
        r = at[0] if at else good[0]
    else:
        good.sort(key=lambda r: dist((r["x"], r["y"]), (x, y)))
        at, r = good[:6], good[0]
    med = lambda v: sorted(v)[len(v)//2] if v else None
    same = [q for q in good if q["type"] == r["type"]][:8]
    e = [s for q in same for s in (q["L"], q["R"]) if s.get("next")]
    zs = sorted((q["x"], q["y"], q["z"]) for q in at)
    far = max(((a, b) for a in same for b in same), key=lambda q: dist((q[0]["x"], q[0]["y"]), (q[1]["x"], q[1]["y"])))
    d = dist((far[0]["x"], far[0]["y"]), (far[1]["x"], far[1]["y"]))
    out.update(type=r["type"], surface=r["surface"], surfaces=sorted({q["surface"] for q in good[:12]}), width=med([q["width"] for q in same]), widths=[q["width"] for q in same], grade=abs(far[0]["z"]-far[1]["z"])/d*100 if d > 25 else abs(r["rise"])/r["length"]*100,
               edge_step=med([s["step"] for s in e]), walk=med([s["walk"] for s in e if s["walk"] > .5 and .05 < s["step"] < .4]), hidden_ground=sum(bool(q["below"]) and q["below"][0] < 3 for q in same) > len(same)/2,
               seam=[s["seam"] for s in e if "seam" in s], bank=med([abs(s["h"][20]-s["h"][3])/17*100 for s in e if 20 in s.get("h", {}) and 3 in s["h"] and abs(s["h"][20]) > 1.5]), tilt=med([abs(q["tilt"])*100 for q in same]), next=Counter(s["next"] for s in e).most_common(2))
    if t["kind"] == "junction":
        n = nodes[t["node"]]
        ang = sorted(atan2(nodes[q[0]][2]-n[2], nodes[q[0]][1]-n[1]) for q in links[t["node"]])
        arms = []
        for a in ang:  # the two halves of a divided road are one arm, as in network.py
            if not arms or a-arms[-1] >= .45:
                arms.append(a)
        if len(arms) > 2 and arms[0]+2*pi-arms[-1] < .45:
            arms.pop()
        ang = arms
        gaps = [degrees((b-a) % (2*pi)) for a, b in zip(ang, ang[1:]+ang[:1])]
        lights = index(ROOT).execute("""select p.x,p.y from placement p join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id where p.is_lod=0 and p.interior in (0,13)
            and (lower(i.name) like '%traffic%light%' or lower(i.name) like '%trafficlight%' or lower(i.name) like 'mtraffic%') and abs(p.x-?)<32 and abs(p.y-?)<32""", (x, y)).fetchall()
        out.update(arms=len(ang), smallest_angle=min(gaps), steepest_arm=max(abs(q["rise"])/q["length"]*100 for q in at) if at else None, level_spread=max(q[2] for q in zs)-min(q[2] for q in zs) if zs else None, lights=len(lights) > 0)
    if t["kind"] == "bridge":
        name = t["name"]
        on = [q for q in rows if "width" in q and q["model"] == name] or good[:4]
        wl = water_level()
        deck = [q["z"]-h[0] for q in on for h in world.at(q["x"], q["y"]) if h[3] < 0 and .2 < q["z"]-h[0] < 6]
        clear = []
        for q in on:
            below = [q["z"]-h[0] for h in world.at(q["x"], q["y"]) if h[3] > 0 and h[0] < q["z"]-3]
            w = wl(q["x"], q["y"])
            c = min(below) if below else None
            clear.append(min(v for v in (c, q["z"]-w if w is not None and q["z"] > w else None, 999) if v is not None))
        off = [q for q in good if q not in on and any(set(q["i"]) & set(m["i"]) for m in on)]
        steps = [abs(q["z"]-m["z"])-abs(q["rise"])/2-abs(m["rise"])/2 for q in off for m in on if set(q["i"]) & set(m["i"])]
        out.update(on_model=name in {q["model"] for q in on}, deck=med(deck), clearance=max(clear), steepest=max(abs(q["rise"])/q["length"]*100 for q in on), join=max([abs(q["rise"])/q["length"]*100 for q in off] or [0]), end_step=max(steps or [0]), length=sum(q["length"] for q in on))
    return out, rows


def between(v, r):
    return v is not None and r[0] <= v <= r[1]


def score(p, m):
    """Pass or miss for every prediction that the real place can answer."""
    e, s = p["expect"], {}
    if p["kind"] == "rail":
        s["track width"] = between(m["track_width"], e["track_width"])
        s["surface"] = bool(set(m["surface"]) & set(e["surface"]))
        s["grade"] = m["grade"] <= e["grade_max"]
        s["curve"] = (m["radius"] or 9999) >= e["radius_min"]
        s["path height"] = between(m["path_minus_surface"], e["path_minus_surface"])
        s["covered"] = m["covered"] == e["covered"]
        s["ground beside"] = between(m["beside"], e["beside_level"])
        return s
    if p["kind"] == "bridge":
        s["deck thickness"] = between(m["deck"], e["deck"]) if m.get("deck") else None
        s["clearance"] = m["clearance"] >= e["clearance_min"]
        s["steepest"] = m["steepest"] <= e["steepest_max"]
        s["approach"] = m["join"] <= e["join_max"]
        s["ends level"] = m["end_step"] < .6
        return s
    s["type"] = m["type"] == e["type"]
    if "surface" in e:
        s["surface"] = m["surface"] in e["surface"]
    if "width" in e:
        s["width"] = between(m["width"], e["width"])
    if "width_choices" in e:
        s["width"] = any(abs(m["width"]-w) <= max(1.25, .1*w) for w in e["width_choices"])
    s["grade"] = m["grade"] <= e["grade_max"]
    s["edge step"] = between(m["edge_step"], e["edge_step"]) if m["edge_step"] is not None else None
    s["pavement"] = (between(m["walk"], e["walk"]) if e["walk"] else m["walk"] is None) if m["edge_step"] is not None else None
    s["no hidden ground"] = m["hidden_ground"] == e["hidden_ground"]
    s["flush seams"] = sum(abs(a) < .05 and abs(b) < .05 for a, b in m["seam"]) >= .8*len(m["seam"]) if m["seam"] else None
    s["bank"] = between(m["bank"], e["bank"]) if m["bank"] is not None else None
    s["tilt"] = m["tilt"] <= e["tilt_max"]+.5
    if p["kind"] == "junction":
        s["angle"] = m["smallest_angle"] >= e["smallest_angle_min"]
        s["arm grade"] = m["steepest_arm"] <= e["steepest_arm_max"]
        s["one level"] = m["level_spread"] < 1.5
        s["lights"] = m["lights"] == e["lights"]
    return s


def main():
    name = sys.argv[1]
    votes = tally(cached("sections.pickle", None)[0])
    tests = load("holdout.json")["sets"][name]
    with Pool(12) as pool:
        got = [g[0] for g in pool.map(work, [(t, votes) for t in tests], chunksize=1)]
    pred = {p["id"]: p for p in load(f"predictions_{name}.json")["predictions"]}
    total, hit, table = Counter(), Counter(), []
    for t, m in zip(tests, got):
        if "type" not in m and t["kind"] != "rail":
            print(t["id"], t["kind"], t["region"], t["name"], "NO MEASURABLE ROAD")
            table.append(dict(id=t["id"], measured=m, score=None))
            continue
        s = score(pred[t["id"]], m)
        for k, v in s.items():
            if v is not None:
                total[k] += 1
                hit[k] += v
        table.append(dict(id=t["id"], measured=m, score=s))
        show = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in m.items() if k not in ("seam", "id", "links", "surfaces", "widths", "next")}
        print(t["id"], t["kind"], t["region"], f"{sum(v is True for v in s.values())}/{sum(v is not None for v in s.values())}", "MISS", [k for k, v in s.items() if v is False], show)
    print("BY RULE", {k: f"{hit[k]}/{total[k]}" for k in total})
    print("TOTAL", sum(hit.values()), "/", sum(total.values()))
    save(f"results_{name}.json", dict(by_rule={k: [hit[k], total[k]] for k in total}, total=[sum(hit.values()), sum(total.values())], places=table))


if __name__ == "__main__":
    main()
