"""Dirt trails, runways and unreadable models under the traced lines and patches. Writes cache/trails.pickle.

The trail textures were learned from San Andreas, whose off-road network is complete. On 13,000 samples of our own
terrain, where no trail has been built, this rule finds nothing, so a find is reliable. A miss is not: some original
trails use plain dirt.
"""
from collections import defaultdict
from functools import lru_cache
from math import floor
from multiprocessing import Pool
import re

from classes import kind, tally
from common import ROOT, World, cached, index
from missing import RUNWAY, table
from patches import patches

TRAIL = re.compile(r"farmroad|weeroad|mountroad|mountdirt2|grassdirtblend|mudblend|dirt64|rocky1_dirt|grasstype5_4|dirtgravel|dirtblend|roadblend|mudpath|dirtpath|track(?!.*rail)")
ROADS = re.compile(r"road|dirt|track|trail")
BARE = re.compile(r"dirt|mud|sand|soil|stones|gravel|rock|desert|des_|crops|farmland|plough|scree|earth|clay")
OFFSETS = (0, 5, -5, 10, -10, 15, -15, 20, -20, 25, -25)
SA = (-3000, -3000, 3000, 3000)  # the state of San Andreas: finished, including its off-road network (owner)
in_sa = lambda x, y: SA[0] < x < SA[2] and SA[1] < y < SA[3]


def work(job):
    (i, j), lines, spots, votes = job
    w = World((i*500-50, j*500-50, i*500+550, j*500+550))
    db = index(ROOT)
    k = lru_cache(None)(lambda t: kind(t, votes))

    def top(x, y):
        h = [q for q in w.at(x, y) if q[3] > 0 and "seabed" not in w.names[q[2]][0]]  # the sea floor lies under our own land too
        return max(h)[1:3] if h else None
    # models our reader can't open still have a name and a place
    shut = [(q[1], db.execute("select minx,miny,maxx,maxy from placement_spatial where id=?", (q[0],)).fetchone()) for q in w.failed if ROADS.search(q[1])]
    a, b = [], []
    for n, what, x, y, dx, dy in lines:
        hit = False
        for o in OFFSETS if what != "road" else (0, 7, -7):
            t, m = top(x-dy*o, y+dx*o) or (None, None)
            if t and what == "road" and RUNWAY.search(w.names[m][0]):
                hit = True
                break
            if t and (k(t) in ("track", "road") or TRAIL.search(t) if what != "road" else RUNWAY.search(t)):
                hit = True
                break
        if not hit and what != "road" and any(b and b[0] <= x <= b[2] and b[1] <= y <= b[3] for _, b in shut):
            hit = True
        a.append((n, hit))
    for n, x, y in spots:
        t = (top(x, y) or (None,))[0]
        b.append((n, None if t is None else bool(BARE.search(t) or TRAIL.search(t) or k(t) == "track")))
    return a, b


def make():
    """(hits by row of missing.table(), [ground found, bare ground] by patch)"""
    votes = {a: b for a, b in tally(cached("sections.pickle", None)[0]).items() if b > 900}
    jobs = defaultdict(lambda: ([], []))
    for n, r in enumerate(table()):
        if r["kind"] in ("track", "snow") or r["kind"] in ("road", "highway") and (r["width"] >= 18 or r["kind"] == "highway"):
            jobs[floor(r["x"]/500), floor(r["y"]/500)][0].append((n, "road" if r["kind"] in ("road", "highway") else "track", r["x"], r["y"], r["dx"], r["dy"]))
    for n, p in enumerate(patches()):
        for x, y in p["points"]:
            jobs[floor(x/500), floor(y/500)][1].append((n, x, y))
    hits, ground = {}, defaultdict(lambda: [0, 0])
    with Pool(13) as pool:
        for a, b in pool.imap_unordered(work, sorted(((t, *v, votes) for t, v in jobs.items()), key=lambda q: -len(q[1])-len(q[2])), chunksize=2):
            hits.update(a)
            for n, s in b:
                if s is not None:
                    ground[n][0] += 1
                    ground[n][1] += s
    return hits, dict(ground)


def trails():
    return cached("trails.pickle", make)


if __name__ == "__main__":
    from collections import Counter
    hits, ground = trails()
    c = Counter()
    for n, r in enumerate(table()):
        if n in hits:
            c[r["kind"], "SA" if in_sa(r["x"], r["y"]) else "elsewhere", hits[n]] += 1
    print(dict(c))
    c = Counter()
    for n, p in enumerate(patches()):
        g = ground.get(n, (0, 0))
        c["SA" if in_sa(*p["at"]) else "elsewhere", "no ground" if g[0] < len(p["points"])/2 else "bare ground" if g[1] > g[0]/2 else "other ground"] += 1
    print(dict(c))
