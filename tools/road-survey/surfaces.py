"""Surface catalogue: how each road texture is laid (scale, width, mirrored halves) and where. Writes surfaces.json."""
from collections import Counter, defaultdict
from math import dist, floor, hypot
from multiprocessing import Pool
import random

from common import World, quantiles as Q, save
from profiles import profiles


def tile_work(job):
    (i, j), rows = job
    world = World((i*500-20, j*500-20, i*500+520, j*500+520), uv=True)
    out = []
    for x, y, z, dx, dy, kind, width in rows:
        best = None
        for off in (1.3, -1.3):
            for h in world.at(x+dy*off, y-dx*off):
                if abs(h[0]-z) < .6 and h[3] > 0:
                    best = (h[4], h[1])
                    break
            if not best:
                continue
            f, tex = best
            (a, b, c), (p, q, r) = f[:3], f[5:8]
            m = [(b[0]-a[0], b[1]-a[1]), (c[0]-a[0], c[1]-a[1])]
            det = m[0][0]*m[1][1]-m[0][1]*m[1][0]
            if abs(det) < 1e-3:
                continue
            grads = []
            for k in (0, 1):
                u, v = q[k]-p[k], r[k]-p[k]
                grads.append(((u*m[1][1]-v*m[0][1])/det, (v*m[0][0]-u*m[1][0])/det))
            along = [g[0]*dx+g[1]*dy for g in grads]
            across = [g[0]*dy-g[1]*dx for g in grads]
            axis = 0 if abs(along[0]) > abs(along[1]) else 1
            edges = [dist(s[:2], t[:2]) for s, t in zip((a, b, c), (b, c, a)) if abs(((t[0]-s[0])*dx+(t[1]-s[1])*dy)) > .8*dist(s[:2], t[:2])]
            out.append((tex, kind, width, "uv"[axis], abs(along[axis]), across[1-axis]*(1 if off > 0 else -1), max(edges) if edges else None))
    return out


def main():
    rng = random.Random(5)
    pool_ = defaultdict(list)
    rows = [r for r in profiles() if "width" in r and r["type"] != "off surface" and r["length"] > 8]
    for r in rows:
        pool_[r["surface"], r["type"]].append(r)
    jobs = defaultdict(list)
    for key, rs in sorted(pool_.items()):
        for r in rng.sample(rs, min(50, len(rs))):
            jobs[floor(r["x"]/500), floor(r["y"]/500)].append((r["x"], r["y"], r["z"], r["dx"], r["dy"], r["type"], r["width"]))
    with Pool() as pool:
        got = [q for part in pool.imap(tile_work, sorted(jobs.items(), key=lambda q: q[0]), chunksize=1) for q in part]
    lay = defaultdict(list)
    for q in got:
        lay[q[0], q[1]].append(q[2:])
    table = []
    use = defaultdict(list)
    for r in rows:
        use[r["surface"], r["type"]].append(r)
    for key, rs in use.items():
        km = sum(r["length"] for r in rs)/1000
        qs = lay.get(key, [])
        edge = Counter(s["next_tex"] for r in rs for s in (r["L"], r["R"]) if s.get("next"))
        widths = [r["width"] for r in rs]
        table.append(dict(texture=key[0], type=key[1], km=round(km, 2), width=Q(widths, (.1, .5, .9)), places=Counter(r["place"] for r in rs).most_common(4), edge=edge.most_common(4),
                          along=Q([1/q[2] for q in qs if q[2] > .004], (.25, .5, .75)) if qs else None, across=Q([1/abs(q[3]) for q in qs if abs(q[3]) > .004], (.25, .5, .75)) if qs else None,
                          axis=Counter(q[1] for q in qs).most_common(1)[0][0] if qs else None, segment=Q([q[4] for q in qs if q[4]], (.25, .5, .75)) if any(q[4] for q in qs) else None,
                          example=[(round(r["x"]), round(r["y"])) for r in rs[::max(1, len(rs)//3)]][:3], models=[m for m, _ in Counter(r["model"] for r in rs).most_common(4)]))
    table.sort(key=lambda r: (-r["km"], r["texture"], r["type"]))
    save("surfaces.json", table)
    print("textures", len(table), "over 1 km", sum(r["km"] > 1 for r in table))
    for r in table[:45]:
        print(r["texture"], r["type"], r["km"], "w", r["width"], "along", r["along"], "across", r["across"], r["axis"], "seg", r["segment"], r["places"][0][0], "edge", [e[0] for e in r["edge"][:2]])
    for t in ("street", "road", "highway", "track"):
        seg = [q[4] for k, v in lay.items() if k[1] == t for q in v if q[4]]
        print(t, "mesh length along the road", Q(seg), "texture length", Q([1/q[2] for k, v in lay.items() if k[1] == t for q in v if q[2] > .004]))


if __name__ == "__main__":
    main()
