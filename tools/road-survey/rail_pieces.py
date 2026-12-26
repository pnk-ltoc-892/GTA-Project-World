"""Track surfaces anywhere in the world, with and without a train path. Writes rail_pieces.json."""
from collections import Counter, defaultdict
from math import atan2, cos, dist, floor, hypot, sin
from multiprocessing import Pool

from classes import RAIL
from common import ROOT, World, index, is_held, place, quantiles as Q, save
from rail import lines
from sections import trace


def tile_work(cell):
    i, j = cell
    world = World((i*500-30, j*500-30, i*500+530, j*500+530))
    seen, spots = set(), defaultdict(list)
    for faces in world.cells.values():
        for f in faces:
            if id(f) in seen or not RAIL.search(f[3]):
                continue
            seen.add(id(f))
            a, b, c = f[:3]
            up = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            x, y, z = (sum(p[k] for p in f[:3])/3 for k in range(3))
            if up > .5 and floor(x/500) == i and floor(y/500) == j:
                spots[floor(x/20), floor(y/20), floor(z/4)].append((up/2, x, y, z, f))
    out = []
    for key, fs in spots.items():
        area = sum(f[0] for f in fs)
        # direction of the longest edge, which runs along the track
        e = max((((p, q) for f in fs for p, q in zip(f[4][:3], (*f[4][1:3], f[4][0])))), key=lambda s: dist(s[0][:2], s[1][:2]))
        ln = dist(e[0][:2], e[1][:2])
        big = max(fs, key=lambda f: f[0])
        rec = dict(x=big[1], y=big[2], z=big[3], area=area, tex=big[4][3], model=world.names[big[4][4]][0], place=place(big[1], big[2]))
        if ln > 4 and not is_held(big[1], big[2]):
            dx, dy = (e[1][0]-e[0][0])/ln, (e[1][1]-e[0][1])/ln
            t = trace([p for p in world.cut(big[1], big[2], dy, -dx, 40) if abs(p[1]-big[3]) < 30], big[3], 40)
            if t:
                runs = t[1]
                edge = []
                for side in runs:
                    q = [abs(r[4]) for r in side if RAIL.search(r[0])]
                    edge.append(max(q) if q and max(q) < 30 else 0)
                rec["width"] = sum(edge)
                rec["ground"] = []
                for side, ed in zip(runs, edge):
                    h = {}
                    for d in (2, 5, 10, 20):
                        for r in side:
                            if abs(r[2]) <= ed+d <= abs(r[4]) and r[4] != r[2]:
                                h[d] = round(r[3]+(r[5]-r[3])*(ed+d-abs(r[2]))/(abs(r[4])-abs(r[2]))-t[0], 2)
                                break
                    rec["ground"].append(h)
                    n = next((r for r in side if abs(r[2]) >= ed-.05), None)
                    if n:
                        rec.setdefault("beside", []).append(n[0])
                rec["grade"] = abs(e[1][2]-e[0][2])/ln*100
                rec["step"] = ln
        out.append(rec)
    return out


def main():
    cells = sorted({(floor(x/500), floor(y/500)) for x, y in index(ROOT).execute("select x,y from placement where is_lod=0 and interior in (0,13) and category in ('road','bridge','terrain')")})
    with Pool() as pool:
        rows = [r for part in pool.imap_unordered(tile_work, cells, chunksize=2) for r in part]
    rows.sort(key=lambda r: (r["x"], r["y"], r["z"]))
    path = defaultdict(list)
    for name, p in lines().items():
        for q in p:
            path[floor(q[0]/30), floor(q[1]/30)].append(q)
    for r in rows:
        i, j = floor(r["x"]/30), floor(r["y"]/30)
        r["path"] = any(dist(q[:2], (r["x"], r["y"])) < 25 and abs(q[2]-r["z"]) < 6 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in path.get((i+a, j+b), ()))
    area, free = Counter(), Counter()
    for r in rows:
        area[r["place"]] += r["area"]
        free[r["place"]] += 0 if r["path"] else r["area"]
    print("track surface by place (area/1000, share without a train path)", [(p, round(a/1000, 1), round(free[p]/a, 2)) for p, a in area.most_common()])
    print("textures", Counter(r["tex"] for r in rows).most_common(15))
    ok = [r for r in rows if r.get("width", 0) > 2]
    print("width", Q([r["width"] for r in ok]), "grade", Q([r["grade"] for r in ok], (.5, .75, .9, .95)), "piece length", Q([r["step"] for r in ok]))
    for d in (2, 5, 10, 20):
        print("ground", d, Q([h[d] for r in ok for h in r["ground"] if d in h]))
    print("beside", Counter(b for r in ok for b in r.get("beside", ())).most_common(15))
    save("rail_pieces.json", dict(area={p: [round(a), round(free[p])] for p, a in area.items()}, textures=Counter(r["tex"] for r in rows).most_common(), width=Q([r["width"] for r in ok]), widths_by_texture={t: Q([r["width"] for r in ok if r["tex"] == t]) for t in sorted({r["tex"] for r in ok})},
                                  ground={d: Q([h[d] for r in ok for h in r["ground"] if d in h]) for d in (2, 5, 10, 20)}, beside=Counter(b for r in ok for b in r.get("beside", ())).most_common(30),
                                  examples=[(round(r["x"]), round(r["y"]), r["place"], r["tex"], r["model"]) for r in ok if not r["path"]][::40]))


if __name__ == "__main__":
    main()
