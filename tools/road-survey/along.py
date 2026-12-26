"""Height along the road every 2 units: roughness, crests and dips. Writes along_stats.json."""
from collections import defaultdict
from math import dist, floor
from multiprocessing import Pool
import random

from common import World, network, place, quantiles as Q, save


def tile_work(job):
    (i, j), paths = job
    world = World((i*500-260, j*500-260, i*500+760, j*500+760))
    out = []
    for kind, pts in paths:
        zs, s = [], []
        carry, total, last = 0., 0., None
        for a, b in zip(pts, pts[1:]):
            ln = dist(a[:2], b[:2])
            t = carry
            while t < ln:
                x, y = a[0]+(b[0]-a[0])*t/ln, a[1]+(b[1]-a[1])*t/ln
                want = last if last is not None else a[2]
                hits = [h[0] for h in world.at(x, y) if h[3] > 0 and abs(h[0]-want) < 1.6]
                if hits:
                    last = min(hits, key=lambda z: abs(z-want))
                    zs.append(last)
                else:
                    zs.append(None)
                    last = None
                t += 2
            carry = t-ln
        rough, bend, slope = [], [], []
        for k in range(5, len(zs)-5):
            w = zs[k-5:k+6]
            if None in w:
                continue
            m = [(-5+q, v) for q, v in enumerate(w)]
            avg = sum(w)/11
            g = sum(q*v for q, v in m)/110
            rough.append((sum((v-avg-g*q)**2 for q, v in m)/11)**.5)
            bend.append(abs(w[8]-2*w[5]+w[2])/6*100)
            slope.append(abs(w[10]-w[0])/20*100)
        if rough:
            out.append((kind, pts[0][:2], rough, bend, slope))
    return out


def main():
    from network import chains, major
    nodes, _ = network()
    rng = random.Random(9)
    pools = defaultdict(list)
    for p in chains():
        t = major(p)
        if t and len(p) > 4:
            pts = [nodes[n][1:4] for n in p]
            total, cut = 0, 1
            for a, b in zip(pts, pts[1:]):
                total += dist(a[:2], b[:2])
                if total > 240:
                    break
                cut += 1
            if total > 60:
                pools[t].append(pts[:cut])
    jobs = defaultdict(list)
    for t, ps in pools.items():
        for p in rng.sample(ps, min(150, len(ps))):
            jobs[floor(p[0][0]/500), floor(p[0][1]/500)].append((t, p))
    with Pool(12) as pool:
        got = [q for part in pool.imap(tile_work, sorted(jobs.items(), key=lambda q: q[0]), chunksize=1) for q in part]
    out = {}
    for t in ("street", "road", "highway", "track"):
        g = [q for q in got if q[0] == t]
        out[t] = dict(routes=len(g), unevenness_over_20=Q([v for q in g for v in q[2]], (.5, .75, .9, .95, .99)), slope_change_over_6=Q([v for q in g for v in q[3]], (.5, .75, .9, .95, .99)), slope_over_20=Q([v for q in g for v in q[4]], (.5, .75, .9, .95, .99)))
        out[t]["roughest"] = [(round(q[1][0]), round(q[1][1]), place(*q[1]), round(sum(q[2])/len(q[2]), 2)) for q in sorted(g, key=lambda q: -sum(q[2])/len(q[2]))[:4]]
        print(t, out[t])
    save("along_stats.json", out)


if __name__ == "__main__":
    main()
