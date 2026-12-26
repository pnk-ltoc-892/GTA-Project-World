"""Routes, curves, slopes, junctions, ends and surface changes from traffic links. Writes network_stats.json."""
from collections import Counter, defaultdict
from math import atan2, degrees, dist, hypot, pi

from common import index, ROOT, is_held, network, place, quantiles as Q, save
from profiles import profiles

nodes, links = network()
rows = profiles()
by = {}
for r in rows:
    by[r["i"]] = r
    by[r["i"][::-1]] = r


def neighbours(n):
    return {q[0] for q in links.get(n, ()) if q[0] in nodes and nodes[q[0]][0] == "car" and q[0] != n}


near = defaultdict(set)
for n, v in nodes.items():
    if v[0] == "car":
        for m in neighbours(n):
            near[n].add(m)
            near[m].add(n)


def chains():
    """Runs of links between junctions and ends."""
    seen, out = set(), []
    heads = [n for n in sorted(near) if len(near[n]) != 2]
    for n in heads:
        for m in sorted(near[n]):
            if (n, m) in seen:
                continue
            path = [n, m]
            seen |= {(n, m), (m, n)}
            while len(near[path[-1]]) == 2:
                q = next(iter(near[path[-1]]-{path[-2]}), None)
                if q is None or (path[-1], q) in seen:
                    break
                seen |= {(path[-1], q), (q, path[-1])}
                path.append(q)
            out.append(path)
    return out


def major(path):
    c = Counter()
    for a, b in zip(path, path[1:]):
        r = by.get((a, b))
        if r and r["type"] != "off surface":
            c[r["type"]] += r["length"]
    return c.most_common(1)[0][0] if c else None


def points(path):
    """Mid-link points with true surface height."""
    out = []
    for a, b in zip(path, path[1:]):
        r = by.get((a, b))
        if r and not is_held(r["x"], r["y"]):
            out.append((r["x"], r["y"], r["z"]))
        else:
            out.append(None)
    return out


def measures(path):
    """Grades over 40+ units and curve radii over about 40 units."""
    grades, radii, brows = [], [], []
    p = points(path)
    at, s = [], 0.
    prev = None
    for q in p:
        if q is None:
            at.append(None)
            prev = None
            continue
        s += dist(prev[:2], q[:2]) if prev else 0
        at.append((s, *q))
        prev = q
    run = []
    for q in at+[None]:
        if q is not None:
            run.append(q)
            continue
        i = 0
        local = []
        for j, v in enumerate(run):
            while run[i+1][0] <= v[0]-40 if i+1 < j else False:
                i += 1
            if v[0]-run[i][0] >= 40:
                g = (v[3]-run[i][3])/(v[0]-run[i][0])*100
                grades.append(abs(g))
                local.append((v[0], g))
        k = 0
        for s1, g1 in local:
            while local[k][0] < s1-50:
                k += 1
            if s1-local[k][0] > 25:
                brows.append(abs(g1-local[k][1]))
        for a, b, c in zip(run, run[1:], run[2:]):
            u, v, w = dist(a[1:3], b[1:3]), dist(b[1:3], c[1:3]), dist(a[1:3], c[1:3])
            area = abs((b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1]))/2
            if u+v > 12 and w > 1:
                radii.append((u*v*w/(4*area) if area > 1e-3 else 9999, (u+v)/2))
        run = []
    return grades, radii, brows


def wquant(pairs, qs):
    pairs = sorted(pairs)
    total, out = sum(w for _, w in pairs), []
    for q in qs:
        s = 0
        for v, w in pairs:
            s += w
            if s >= q*total:
                out.append(round(v))
                break
    return out


def main():
    result = {}
    found = chains()
    groups = defaultdict(list)
    for path in found:
        t = major(path)
        if t:
            groups[t].append(path)
    for t, paths in groups.items():
        g, rad, br, lengths, bend = [], [], [], [], []
        for p in paths:
            a, b, c = measures(p)
            g += a
            rad += b
            br += c
            ln = sum(dist(nodes[m][1:3], nodes[n][1:3]) for m, n in zip(p, p[1:]))
            lengths.append(ln)
            if ln > 150:
                bend.append(ln/max(dist(nodes[p[0]][1:3], nodes[p[-1]][1:3]), 1))
        turning = [r for r in rad if r[0] < 600]
        result[t] = dict(routes=len(paths), length_between_junctions=Q(lengths), grade_percent=Q(g, (.5, .75, .9, .95, .99)),
                         grade_change_over_50=Q(br, (.5, .75, .9, .95, .99)), radius_where_turning=wquant(turning, (.01, .05, .25, .5, .75)),
                         share_turning=round(sum(w for _, w in turning)/max(1, sum(w for _, w in rad)), 2), winding=Q(bend, (.5, .75, .9)))
        print(t, result[t])
    # by region
    region = defaultdict(lambda: defaultdict(list))
    for t, paths in groups.items():
        for p in paths:
            region[place(*nodes[p[0]][1:3])][t].append(p)
    table = {}
    for w, ts in sorted(region.items()):
        for t, ps in ts.items():
            g = [v for p in ps for v in measures(p)[0]]
            rad = [r for p in ps for r in measures(p)[1] if r[0] < 600]
            if len(g) > 100 and len(rad) > 20:
                table[f"{w} / {t}"] = dict(grade=Q(g, (.5, .9, .99)), radius=wquant(rad, (.05, .5)), between=Q([sum(dist(nodes[a][1:3], nodes[b][1:3]) for a, b in zip(p, p[1:])) for p in ps], (.25, .5, .75)))
    result["regions"] = table
    # junctions
    heads = {n for n in near if len(near[n]) > 2}
    done, juncs = set(), []
    for n in sorted(heads):
        if n in done:
            continue
        group, todo = {n}, [n]
        while todo:
            a = todo.pop()
            for b in near[a]:
                if b in heads and b not in group and dist(nodes[a][1:3], nodes[b][1:3]) < 24 and abs(nodes[a][3]-nodes[b][3]) < 3:
                    group.add(b)
                    todo.append(b)
        done |= group
        x, y, z = (sum(nodes[a][k] for a in group)/len(group) for k in (1, 2, 3))
        if is_held(x, y) or len(group) > 12:
            continue
        arms = []
        for a in group:
            for b in near[a]-group:
                r = by.get((a, b))
                far = nodes[b]
                arms.append((atan2(far[2]-y, far[1]-x), r, b))
        arms.sort(key=lambda q: q[0])
        merged = []
        for ang, r, b in arms:  # two carriageways of one road count as one arm
            if merged and abs(ang-merged[-1][0]) < .45:
                merged[-1][1].append(r)
                continue
            merged.append([ang, [r], b])
        if len(merged) > 2 and merged[0][0]+2*pi-merged[-1][0] < .45:
            merged[0][1] += merged.pop()[1]
        kinds = [next((q["type"] for q in m[1] if q), None) for m in merged]
        gaps = [degrees((b[0]-a[0]) % (2*pi)) for a, b in zip(merged, merged[1:]+merged[:1])]
        gr = [abs(q["rise"])/q["length"]*100 for m in merged for q in m[1] if q and q["length"] > 8]
        juncs.append(dict(x=round(x, 1), y=round(y, 1), z=round(z, 1), arms=len(merged), kinds=sorted(str(k) for k in kinds), gaps=[round(g) for g in gaps], grade=round(max(gr), 1) if gr else None,
                          textures=sorted({q["surface"] for m in merged for q in m[1] if q}), place=place(x, y), nodes=len(group)))
    lights = index(ROOT).execute("""select p.x,p.y from placement p join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id
        where p.is_lod=0 and p.interior in (0,13) and (lower(i.name) like '%traffic%' or lower(i.name) like '%trafic%')""").fetchall()
    grid = defaultdict(list)
    for a, b in lights:
        grid[int(a//40), int(b//40)].append((a, b))
    for j in juncs:
        i, k = int(j["x"]//40), int(j["y"]//40)
        j["lights"] = sum(dist((j["x"], j["y"]), q) < 32 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in grid.get((i+a, k+b), ()))
    result["junction_counts"] = Counter(j["arms"] for j in juncs)
    print("junctions", len(juncs), sorted(result["junction_counts"].items()))
    mix = defaultdict(list)
    for j in juncs:
        if j["arms"] in (3, 4) and "None" not in j["kinds"] and "off surface" not in j["kinds"]:
            mix[f"{j['arms']}: "+" + ".join(j["kinds"])].append(j)
    result["junction_mixes"] = {}
    for m, js in sorted(mix.items(), key=lambda q: -len(q[1]))[:26]:
        side = [min(j["gaps"]) for j in js]
        result["junction_mixes"][m] = dict(count=len(js), smallest_angle=Q(side, (.05, .25, .5)), steepest_arm=Q([j["grade"] for j in js if j["grade"] is not None], (.5, .9)), with_lights=round(sum(j["lights"] > 0 for j in js)/len(js), 2),
                                           examples=[(j["x"], j["y"], j["place"]) for j in js[::max(1, len(js)//5)]][:5])
        print(" ", m, {k: v for k, v in result["junction_mixes"][m].items() if k != "examples"})
    # ends
    ends = defaultdict(list)
    for n in near:
        if len(near[n]) == 1 and not is_held(*nodes[n][1:3]):
            r = by.get((n, next(iter(near[n]))))
            ends[r["type"] if r else "no surface"].append((round(nodes[n][1]), round(nodes[n][2]), r["surface"] if r else None))
    result["ends"] = {t: dict(count=len(v), surfaces=Counter(q[2] for q in v).most_common(6), examples=v[::max(1, len(v)//5)][:5]) for t, v in ends.items()}
    print("ends", {t: (len(v), Counter(q[2] for q in v).most_common(4)) for t, v in ends.items()})
    # changes of surface along a route
    change, kinds = defaultdict(list), defaultdict(list)
    for n in near:
        ns = sorted(near[n])
        for i, a in enumerate(ns):
            for b in ns[i+1:]:
                p, q = by.get((a, n)), by.get((n, b))
                if p and q and "width" in p and "width" in q and p["surface"] != q["surface"] and "off surface" not in (p["type"], q["type"]):
                    if abs((p["dx"]*q["dx"]+p["dy"]*q["dy"])) < .8 or is_held(*nodes[n][1:3]):
                        continue
                    if p["surface"] > q["surface"]:
                        p, q = q, p
                    e = (round(nodes[n][1]), round(nodes[n][2]), place(*nodes[n][1:3]), round(p["width"], 1), round(q["width"], 1), p["model"] != q["model"])
                    change[p["surface"], q["surface"]].append(e)
                    if p["type"] != q["type"]:
                        kinds[tuple(sorted((p["type"], q["type"])))].append(e)
    result["surface_pairs"] = [dict(pair=k, count=len(v), widths=[Q([e[3] for e in v], (.5,)), Q([e[4] for e in v], (.5,))], at_model_change=round(sum(e[5] for e in v)/len(v), 2), examples=[e[:3] for e in v[::max(1, len(v)//3)]][:3])
                               for k, v in sorted(change.items(), key=lambda q: (-len(q[1]), q[0])) if len(v) > 2]
    print("surface pairs", len(change), "seen more than twice", len(result["surface_pairs"]))
    print([(r["pair"], r["count"], r["at_model_change"]) for r in result["surface_pairs"][:40]])
    result["type_changes"] = {" / ".join(k): dict(count=len(v), examples=[e[:5] for e in v[::max(1, len(v)//6)]][:6]) for k, v in kinds.items()}
    print({k: v["count"] for k, v in result["type_changes"].items()})
    save("network_stats.json", result)
    save("junctions.json", juncs)


if __name__ == "__main__":
    main()
