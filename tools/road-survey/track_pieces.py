"""Off-road pieces named dirt road, with or without traffic links. Writes track_pieces.json."""
from collections import Counter, defaultdict
from math import dist, floor
from multiprocessing import Pool

from common import ROOT, World, index, is_held, place, quantiles as Q, save
from sections import trace


def tile_work(job):
    (i, j), items = job
    world = World((i*500-110, j*500-110, i*500+610, j*500+610))
    faces = defaultdict(list)
    seen = set()
    for cell in world.cells.values():
        for f in cell:
            if id(f) not in seen:
                seen.add(id(f))
                faces[f[4]].append(f)
    out = []
    for pid, name in items:
        fs = faces.get(pid, ())
        area = Counter()
        ups = []
        for f in fs:
            a, b, c = f[:3]
            u = ((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
            if u > .05:
                area[f[3]] += u
                ups.append((u, f))
        if not ups:
            continue
        # The most common ground material is the verge if it also lies beside other pieces; the driven strip is the narrower one.
        cuts = []
        for u, f in sorted(ups, key=lambda q: -q[0])[:40]:
            e = max(((p, q) for p, q in zip(f[:3], (*f[1:3], f[0]))), key=lambda s: dist(s[0][:2], s[1][:2]))
            ln = dist(e[0][:2], e[1][:2])
            x, y, z = (sum(p[k] for p in f[:3])/3 for k in range(3))
            if ln < 3 or is_held(x, y):
                continue
            dx, dy = (e[1][0]-e[0][0])/ln, (e[1][1]-e[0][1])/ln
            t = trace([p for p in world.cut(x, y, dy, -dx, 45) if abs(p[1]-z) < 40], z, 45)
            if not t:
                continue
            l = r = 0.
            for r0 in t[1][0]:
                if r0[0] != f[3]:
                    break
                l = abs(r0[4])
            for r0 in t[1][1]:
                if r0[0] != f[3]:
                    break
                r = abs(r0[4])
            if l+r > 25:
                continue
            h = []
            for side, ed in ((t[1][0], l), (t[1][1], r)):
                g = {}
                for d in (1, 3, 8, 20):
                    for q in side:
                        if abs(q[2]) <= ed+d <= abs(q[4]) and q[4] != q[2]:
                            g[d] = round(q[3]+(q[5]-q[3])*(ed+d-abs(q[2]))/(abs(q[4])-abs(q[2]))-t[0], 2)
                            break
                h.append(g)
            cuts.append((f[3], l+r, abs(e[1][2]-e[0][2])/ln*100, h, x, y, z))
        out.append(dict(name=name, textures=area.most_common(3), cuts=cuts))
    return out


def main():
    rows = index(ROOT).execute("""select p.id,lower(i.name),p.x,p.y from placement p join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id where p.is_lod=0 and p.interior in (0,13)
        and (lower(i.name) like '%dirtroad%' or lower(i.name) like '%diroad%' or lower(i.name) like '%dirt_road%') and lower(i.name) not like 'lod%'""").fetchall()
    jobs = defaultdict(list)
    for pid, name, x, y in rows:
        if not is_held(x, y):
            jobs[floor(x/500), floor(y/500)].append((pid, name))
    with Pool(14) as pool:
        got = [q for part in pool.imap(tile_work, sorted(jobs.items()), chunksize=1) for q in part]
    links = {(floor(r[0]/30), floor(r[1]/30)) for r in index(ROOT).execute("select (x1+x2)/2,(y1+y2)/2 from road")}
    tex = defaultdict(lambda: dict(area=0, cuts=[]))
    for g in got:
        for t, a in g["textures"]:
            tex[t]["area"] += a
        for c in g["cuts"]:
            tex[c[0]]["cuts"].append(c)
    out = {}
    print("pieces", len(rows), "measured", len(got), "families", Counter(g["name"].rstrip("0123456789abcdefghijklmnopqrstuvwxyz_"[:10]) for g in got).most_common(12))
    for t, d in sorted(tex.items(), key=lambda q: -q[1]["area"])[:30]:
        c = d["cuts"]
        if len(c) < 15:
            continue
        path = sum(any((floor(q[4]/30)+a, floor(q[5]/30)+b) in links for a in (-1, 0, 1) for b in (-1, 0, 1)) for q in c)/len(c)
        out[t] = dict(area=round(d["area"]), cuts=len(c), width=Q([q[1] for q in c]), slope=Q([q[2] for q in c], (.5, .9, .95)), beside={k: Q([h[k] for q in c for h in q[3] if k in h]) for k in (1, 3, 8, 20)}, near_traffic=round(path, 2),
                      places=Counter(place(q[4], q[5]) for q in c).most_common(4), example=[round(v) for v in c[len(c)//2][4:7]])
        print(t, out[t])
    save("track_pieces.json", out)


if __name__ == "__main__":
    main()
