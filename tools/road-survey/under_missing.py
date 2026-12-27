"""What lies under mapped routes that look missing on original land. Writes cache/under.pickle: sample number -> (textures, unreadable)."""
from collections import Counter, defaultdict
from math import floor
from multiprocessing import Pool

from common import ROOT, World, cached, index, place
from missing import EVERY, table


def work(job):
    (i, j), pts = job
    w = World((i*500-20, j*500-20, i*500+520, j*500+520))
    db = index(ROOT)
    boxes = [db.execute("select minx,miny,maxx,maxy from placement_spatial where id=?", (p,)).fetchone() for p, _, _ in w.failed]
    out = []
    for n, x, y, dx, dy in pts:
        tex = []
        for o in (0, 7, -7):
            hs = [h for h in w.at(x-dy*o, y+dx*o) if h[3] > 0]
            if hs:
                h = max(hs, key=lambda q: q[0])
                tex.append((h[1], w.names[h[2]][0]))
        out.append((n, tex, any(b and b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)))
    return out


def make():
    jobs = defaultdict(list)
    for n, r in enumerate(table()):
        if not r["old"]:
            jobs[floor(r["x"]/500), floor(r["y"]/500)].append((n, r["x"], r["y"], r["dx"], r["dy"]))
    with Pool(14) as pool:
        return {q[0]: q[1:] for part in pool.imap_unordered(work, sorted(jobs.items(), key=lambda q: -len(q[1])), chunksize=2) for q in part}


def under():
    return cached("under.pickle", make)


if __name__ == "__main__":
    t, u = table(), under()
    for k in ("road", "highway", "rail", "track"):
        c, m, pl = Counter(), defaultdict(Counter), Counter()
        blind = 0
        for n, (tex, bad) in u.items():
            if t[n]["kind"] == k:
                blind += bad and not tex
                if tex:
                    c[tex[0][0]] += EVERY/1000
                    m[tex[0][0]][tex[0][1]] += 1
                    pl[place(t[n]["x"], t[n]["y"])] += EVERY/1000
        print(k, "unreadable km", round(blind*EVERY/1000, 1), {a: round(b, 1) for a, b in pl.most_common(14)})
        for a, b in c.most_common(28):
            print("   ", a, round(b, 1), m[a].most_common(2))
