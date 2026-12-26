"""Main line, tram, subway and elevated rail described separately. Writes rail_classes.json."""
from collections import Counter, defaultdict
from math import dist, floor
from multiprocessing import Pool

from common import World, is_held, quantiles as Q, save
from rail import lines
from sections import trace

CLASS = {"tracks.dat": "main line", "tracks2.dat": "main line", "tracks4.dat": "main line", "tracks3.dat": "tram", "trackscm1.dat": "tram", "tracks_lc_subway.dat": "subway", "trackscc1.dat": "subway", "trackslc.dat": "elevated", "trackscc2.dat": "elevated"}


def work(job):
    (i, j), pts = job
    world = World((i*500-35, j*500-35, i*500+535, j*500+535))
    out = []
    for name, x, y, z, dx, dy in pts:
        cut = [q for q in world.cut(x, y, dy, -dx, 30) if abs(q[1]-z) < 20]
        t = trace(cut, z, 30)
        if not t or not t[1][1]:
            continue
        c = t[1][1][0][0]
        on = [q for q in cut if q[4] == c and abs(q[1]-t[0]) < .5 and q[6] and q[0] < 1 and q[2] > -1]
        side = [r[3]+(r[5]-r[3])*(6-abs(r[2]))/max(abs(r[4])-abs(r[2]), .01)-t[0] for s in t[1] for r in s if abs(r[2]) <= 6 <= abs(r[4])]
        ab = [h[0]-t[0] for h in world.at(x, y) if h[0] > t[0]+3]
        out.append((name, c, max(q[2] for q in on)-min(q[0] for q in on) if on else None, z-t[0], min(ab) if ab else None, side))
    return out


def main():
    jobs, rad, gr = defaultdict(list), defaultdict(list), defaultdict(list)
    for name, p in lines().items():
        c = CLASS.get(name)
        if not c:
            continue
        for k, (a, b) in enumerate(zip(p, p[1:])):
            ln = dist(a[:2], b[:2])
            m = [(u+v)/2 for u, v in zip(a[:3], b[:3])]
            if ln > .5 and not is_held(*m[:2]) and k % 2 == 0:
                jobs[floor(m[0]/500), floor(m[1]/500)].append((name, *m, (b[0]-a[0])/ln, (b[1]-a[1])/ln))
        for a, b, d in zip(p, p[2:], p[4:]):
            u, v, w = dist(a[:2], b[:2]), dist(b[:2], d[:2]), dist(a[:2], d[:2])
            ar = abs((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
            if ar > .02 and u+v > 20 and not is_held(*b[:2]):
                rad[c].append(u*v*w/(4*ar))
        for k in range(0, len(p)-20, 5):
            q = p[k:k+20]
            run = sum(dist(a[:2], b[:2]) for a, b in zip(q, q[1:]))
            if run > 40 and not is_held(*q[10][:2]):
                gr[c].append(abs(q[-1][2]-q[0][2])/run*100)
    with Pool(10) as pool:
        rows = [r for part in pool.imap(work, sorted(jobs.items(), key=lambda q: q[0])) for r in part]
    out = {}
    for c in ("main line", "tram", "subway", "elevated"):
        s = [r for r in rows if CLASS[r[0]] == c]
        tex = Counter(r[1] for r in s)
        out[c] = dict(cuts=len(s), surfaces=[t for t, n in tex.most_common(5) if n > .04*len(s)], strip_width={t: Q([r[2] for r in s if r[1] == t and r[2]]) for t, n in tex.most_common(4) if n > .04*len(s)}, path_minus_surface=Q([r[3] for r in s]),
                      covered=round(sum(r[4] is not None for r in s)/len(s), 2), headroom=Q([r[4] for r in s if r[4]] or [0]), beside_6=Q([h for r in s for h in r[5]] or [0]), radius=Q([r for r in rad[c] if r < 1000], (.01, .05, .25, .5)), grade=Q(gr[c], (.5, .9, .95, .99)))
        print(c, out[c])
    save("rail_classes.json", out)


if __name__ == "__main__":
    main()
