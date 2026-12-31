"""Which mapped routes exist and which are missing. Writes missing_routes.json and data/road-network/pictures/survey_map.png."""
from collections import Counter, defaultdict
from math import dist, floor, hypot
import pickle
import re

from common import ROOT, cached, place, save
from compare_map import EVERY, samples
from mapcrop import PX, pixel
from trace_map import lines
from pe_simple_png import png

TITLE = (-10000, -7800, 4700, -6200)  # the map's printed name
SCALE = 8


def ground():
    return pickle.loads((ROOT/"analysis/regions/sea-floor/survey.pickle").read_bytes())[0]


def pale(x, y):
    c = pixel(int((x+24000)*PX), int((24000-y)*PX))
    return min(c) > 135 and max(c)-min(c) < 18


def snow_rim(ss):
    """Whether a pale line is only the shading between snow and bare rock."""
    def at(x, y):
        c = pixel(int((x+24000)*PX), int((24000-y)*PX))
        return "snow" if min(c) > 200 else "rock" if min(c) > 135 and max(c) < 185 and max(c)-min(c) < 18 else ""
    return sum({at(s[0]-s[3]*o, s[1]+s[2]*o) for o in (-14, 14)} == {"snow", "rock"} for s in ss) > .4*len(ss)


def heads_on(ls, rows):
    """Grey lines that run straight on from the end of a road or railway: tunnels, however wide they are drawn."""
    tips = defaultdict(list)

    def lead(p):
        far = next((q for q in p[1:] if dist(q, p[0]) > 20), p[-1])
        d = dist(far, p[0]) or 1
        return (p[0][0]-far[0])/d, (p[0][1]-far[1])/d
    for k, p in ls:
        if k in ("road", "rail"):
            for q in (p, p[::-1]):
                tips[floor(q[0][0]/40), floor(q[0][1]/40)].append((q[0], lead(q)))
    out = {}
    for n, (k, p) in enumerate(ls):
        if k != "tunnel" or not rows[n]:
            continue
        ws = sorted(s[5] for s in rows[n])
        if not 5 <= ws[len(ws)//2] <= 60 or dist(p[0], p[-1]) < 25:
            continue
        met = 0
        for q in (p, p[::-1]):
            (x, y), (hx, hy) = q[0], lead(q)
            met += any(dist(a, (x, y)) < 34 and hx*gx+hy*gy < -.9 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, (gx, gy) in tips.get((floor(x/40)+i, floor(y/40)+j), ()))
        out[n] = met
    return out


def groups_of(ends, gap=26):
    """Join lines whose ends come close to each other or to another line."""
    parent = {}

    def root(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    grid = defaultdict(list)
    for n, pts in ends.items():
        for p in pts:
            grid[floor(p[0]/gap), floor(p[1]/gap)].append((n, p))
    for n, pts in ends.items():
        for p in (pts[0], pts[-1]):
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    for m, q in grid.get((floor(p[0]/gap)+a, floor(p[1]/gap)+b), ()):
                        if m != n and dist(p, q) < gap:
                            parent[root(m)] = root(n)
    out = defaultdict(list)
    for n in ends:
        out[root(n)].append(n)
    return out


def make():
    rows, ls = samples(), lines()
    keep, spare, grey = {}, {}, heads_on(ls, rows)
    for n, ((k, p), ss) in enumerate(zip(ls, rows)):
        if not ss or TITLE[0] < p[0][0] < TITLE[2] and TITLE[1] < p[0][1] < TITLE[3]:
            continue
        ws = sorted(s[5] for s in ss)
        w = ws[len(ws)//2]
        side = sum(pale(s[0]-s[3]*o, s[1]+s[2]*o) for s in ss for o in (-15, 15))/len(ss)/2
        # the brown rim of a grey area has grey on one side only; a track over rock or snow has it on both
        rim = sum(pale(s[0]-s[3]*15, s[1]+s[2]*15) != pale(s[0]+s[3]*15, s[1]-s[2]*15) for s in ss)/len(ss)
        ln = sum(dist(a, b) for a, b in zip(p, p[1:]))
        # a trail keeps its width; shading tapers
        even = ln >= (60 if k == "track" else 120) and w >= 2.8 and ws[int(len(ws)*.9)] <= 2*w
        if k == "tunnel" and not (grey.get(n, 0) == 2 or grey.get(n) and 9 <= w and side <= .3 and ln >= 40) or k == "track" and (w < 5 and not even or w > 38 or w > 17 and ln < 3*w or rim > (.65 if ln >= 250 else .55 if ln >= 80 else .4)) or k == "snow" and (w < 5 and not even or snow_rim(ss)) or k == "rail" and w < 5:
            if k == "track" and ln >= 40 and 2.8 <= w <= 14 and ws[int(len(ws)*.9)] <= 1.8*w:
                spare[n] = (k, w, ln, rim)
            continue
        keep[n] = (k, w, ln)
    # an evenly wide piece that continues a trail belongs to it, however short
    for _ in range(5):
        tips = defaultdict(list)
        for n, v in keep.items():
            if v[0] == "track":
                for q in (ls[n][1][0], ls[n][1][-1]):
                    tips[floor(q[0]/26), floor(q[1]/26)].append(q)
        found = []
        for n, (k, w, ln, rim) in spare.items():
            p = ls[n][1]
            joins = sum(any(dist(q, e) < 26 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in tips.get((floor(e[0]/26)+a, floor(e[1]/26)+b), ())) for e in (p[0], p[-1]))
            if joins == 2 or joins and rim <= .4 and ln >= 60:
                found.append(n)
        for n in found:
            keep[n] = spare.pop(n)[:3]
        if not found:
            break
    # loose pieces: runways, building outlines and specks don't join anything
    loose = set()
    for kinds, least in ((("road", "tunnel"), 700), (("rail", "tunnel"), 55), (("track", "road", "snow"), 60)):
        ends = {n: [p for i, p in enumerate([(s[0], s[1]) for s in rows[n]])] for n, v in keep.items() if v[0] in kinds}
        for g in groups_of(ends).values():
            if sum(keep[n][2] for n in g) < least:
                # a road that something crosses at both ends stands alone but is still a road
                loose |= {n for n in g if keep[n][0] == kinds[0] and not grey.get(n) and not (kinds[0] == "road" and keep[n][2] >= 150 and keep[n][1] < 24)}
    out = []
    z = ground()
    for n, (k, w, ln) in keep.items():
        if n in loose:
            continue
        ss = rows[n]
        need = {"road": "road", "rail": "rail", "track": "track", "snow": "track", "tunnel": "road"}[k]
        have = [need in s[4] or (k in ("road", "tunnel") and s[7]) or k in ("track", "snow") and "road" in s[4] for s in ss]
        for m, s in enumerate(ss):
            part = have[max(0, m-3):m+4]
            old = sum(part) > len(part)/2
            twin = [q[6] for q in ss[max(0, m-4):m+5]]
            hw = k == "road" and sum(q is not None and 9 <= q <= 26 for q in twin) > len(twin)/2
            cell = z.get((floor(s[0]/25), floor(s[1]/25)))
            top = cell[-1][0] if cell else None
            out.append(dict(line=n, kind="highway" if hw else k, x=s[0], y=s[1], dx=s[2], dy=s[3], width=s[5], old=old, original_ground="ground" in s[4] or "hard" in s[4], z=top))
    return out


def table():
    return cached("missing.pickle", make)


RAILS = re.compile(r"train|rail|trax|trnyrd|trntrx|tramline|subway|monorail|sub_track")
DIRT = re.compile(r"drttrx|dirttrx|dirttrack|diroad|dirtroad|earoad|mudtrail|[a-z]dirt\d")
RUNWAY = re.compile(r"runway|rnway")


def runways():
    """Lines that are straight, long and drawn double from end to end without joining anything."""
    ls, rows, ends = lines(), samples(), defaultdict(list)
    for n, (k, p) in enumerate(ls):
        if k == "road":
            for q in (p[0], p[-1]):
                ends[floor(q[0]/20), floor(q[1]/20)].append((n, q))
    out = set()
    for n, (k, p) in enumerate(ls):
        ln = sum(dist(a, b) for a, b in zip(p, p[1:]))
        if k != "road" or ln < 330 or dist(p[0], p[-1]) < .995*ln:
            continue
        free = sum(not any(m != n and dist(p[e], q) < 20 for a in (-1, 0, 1) for b in (-1, 0, 1) for m, q in ends.get((floor(p[e][0]/20)+a, floor(p[e][1]/20)+b), ())) for e in (0, -1))
        twin = sum(s[6] is not None and s[6] < 26 for s in rows[n])/max(1, len(rows[n]))
        if free == 2 and twin > .75:
            out.add(n)
    return out


def final():
    """The table with false alarms settled. state: there, missing, unknown (our reader can't open the model there)."""
    from rail import lines as rail_paths
    from trails import in_sa, trails
    from under_missing import under
    t, u, air, hits = table(), under(), runways(), trails()[0]
    near = {(floor(q[0]/10)+a, floor(q[1]/10)+b) for p in rail_paths().values() for q in p for a in (-1, 0, 1) for b in (-1, 0, 1)}
    out = []
    for n, r in enumerate(t):
        r = dict(r, state="there" if r["old"] else "missing", land="old" if r["original_ground"] else "new")
        road = r["kind"] in ("road", "highway")
        r["runway"] = road and (r["line"] in air or hits.get(n, False))
        if hits.get(n) or r["kind"] in ("track", "snow") and in_sa(r["x"], r["y"]):
            r["told"] = not r["old"] and not hits.get(n)  # built because the owner says so, not because we found it
            r["state"] = "there"
        elif not r["old"]:
            tex, blind = u[n]
            names = " ".join(q[1] for q in tex)
            if road and any(RUNWAY.search(" ".join(q)) for q in tex):
                r["runway"], r["state"] = True, "there"
            elif r["kind"] == "rail" and (RAILS.search(names) or (floor(r["x"]/10), floor(r["y"]/10)) in near) or r["kind"] in ("track", "snow") and DIRT.search(names):
                r["state"] = "there"
            elif blind and not tex:
                r["state"] = "unknown"
            if any("seabed" in q[1] for q in tex):
                r["land"] = "water"
        out.append(r)
    return out


def share(r):
    """Length a sample stands for: a highway is drawn as two lines."""
    return EVERY/(2 if r["kind"] == "highway" else 1)/1000


COLOURS = dict(highway=(225, 30, 40), road=(255, 140, 0), rail=(20, 20, 20), track=(150, 80, 30), snow=(0, 170, 190), tunnel=(150, 60, 200))


def draw(out, box=(-5000, -10000, 18500, 15500), scale=SCALE):
    x0, y0, x1, y1 = box
    w, h = int((x1-x0)/scale), int((y1-y0)/scale)
    img = [bytearray(3*w) for _ in range(h)]
    for v in range(h):
        for u in range(w):
            c = pixel(int((x0+u*scale+24000)*PX), int((24000-y1+v*scale)*PX))
            wet = c[2] > c[0]+30 and c[2] > 120
            img[v][3*u:3*u+3] = bytes((205, 222, 238)) if wet else bytes(240-(255-q)//9 for q in c)
    for r in sorted(final(), key=lambda r: r["state"] == "missing"):
        if r["kind"] == "runway":
            continue
        gone = r["state"] == "missing"
        c = COLOURS[r["kind"]] if gone else (165, 165, 165) if r["state"] == "there" else (230, 80, 200)
        t = int(gone)
        for d in range(-6, 7, 3):
            u, v = int((r["x"]+r["dx"]*d-x0)/scale), int((y1-r["y"]-r["dy"]*d)/scale)
            for a in range(0, t+1):
                for b in range(0, t+1):
                    if 0 <= u+a < w and 0 <= v+b < h:
                        img[v+b][3*(u+a):3*(u+a)+3] = bytes(c)
    png(ROOT/"data/road-network/pictures"/out, [bytes(q) for q in img])


def main():
    c = defaultdict(Counter)
    for r in final():
        c[r["kind"]][r["state"] if r["state"] != "missing" else "missing, "+r["land"]+(" land" if r["land"] != "water" else "")] += share(r)
    for k, v in c.items():
        print(k, {a: round(b, 1) for a, b in v.items()})
    save("missing_routes.json", dict(km={k: {a: round(b, 1) for a, b in v.items()} for k, v in c.items()}))
    draw("survey_map.png")


if __name__ == "__main__":
    main()
