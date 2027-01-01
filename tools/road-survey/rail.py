"""Train paths compared with track pieces. Writes rail_stats.json."""
from collections import Counter, defaultdict
from math import atan2, dist, floor, hypot, pi
from multiprocessing import Pool

from classes import RAIL
from common import ROOT, World, is_held, network, place, quantiles as Q, save
from pe_road_geometry import intersection
from sections import trace


def lines():
    out = {}
    for path in sorted((ROOT/"game/data/Paths").glob("tracks*.dat")):
        head, *rows = path.read_text().splitlines()
        pts = [tuple(map(float, r.split()[:4])) for r in rows if len(r.split()) > 2]
        assert int(head) == len(pts), path
        out[path.name] = [(*p, 0.) if len(p) == 3 else p for p in pts]
    if not out:  # without this every railway would count as missing
        raise SystemExit("The original's train paths are missing in game/. Run: pe_original.py fill (afterwards pe_original.py empty)")
    return out


def tile_work(job):
    (i, j), pts = job
    world = World((i*500-60, j*500-60, i*500+560, j*500+560))
    out = []
    for name, k, x, y, z, dx, dy, stop in pts:
        pieces = [p for p in world.cut(x, y, dy, -dx, 45) if abs(p[1]-z) < 40]
        near = [p for p in pieces if RAIL.search(p[4]) and abs(p[1]-z) < 3 and p[2] > -4 and p[0] < 4]
        t = trace(pieces, z-.3, 45)
        rec = dict(line=name, k=k, x=x, y=y, z=z, stop=stop, place=place(x, y))
        if near:
            rec["rail"] = (min(p[0] for p in near), max(p[2] for p in near), near[0][4])
        if t:
            rec["surface"] = round(t[0]-z, 3)
            rec["runs"] = [[(r[0], r[2], round(r[3]-t[0], 2), r[4], round(r[5]-t[0], 2)) for r in s] for s in t[1]]
            hits = world.at(x, y)
            rec["below"] = sorted(round(t[0]-h[0], 1) for h in hits if h[3] > 0 and h[0] < t[0]-.3)[:3]
            rec["above"] = sorted(round(h[0]-t[0], 1) for h in hits if h[0] > t[0]+3)[:2]
            rec["ends"] = t[2]
        out.append(rec)
    return out


def main():
    ls = lines()
    result = {"lines": {}}
    jobs = defaultdict(list)
    segs = defaultdict(list)
    for name, p in ls.items():
        d = [(dist(a[:2], b[:2]), b[2]-a[2]) for a, b in zip(p, p[1:])]
        s, at = 0, [0.]
        for q, _ in d:
            s += q
            at.append(s)
        g, rad = [], []
        i = 0
        for k in range(len(p)):
            while at[k]-at[i+1] >= 60 if i+1 < k else False:
                i += 1
            if at[k]-at[i] >= 60:
                g.append(abs(p[k][2]-p[i][2])/(at[k]-at[i])*100)
        for a, b, c in zip(p, p[2:], p[4:]):
            u, v, w = dist(a[:2], b[:2]), dist(b[:2], c[:2]), dist(a[:2], c[:2])
            ar = abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
            if ar > .02 and u+v > 20:
                rad.append(u*v*w/(4*ar))
        turning = [r for r in rad if r < 1000]
        stops = [k for k, q in enumerate(p) if q[3] > 0]
        result["lines"][name] = dict(points=len(p), km=round(s/1000, 2), spacing=Q([q[0] for q in d]), grade_over_60=Q(g, (.5, .9, .95, 1)) if g else None, radius=Q(turning, (.01, .05, .25, .5)) if turning else None,
                                     stations=[(round(p[k][0]), round(p[k][1]), round(p[k][2], 1), p[k][3], place(*p[k][:2])) for k in stops], closed=dist(p[0][:2], p[-1][:2]) < 40)
        print(name, {k: v for k, v in result["lines"][name].items()})
        for k, (a, b) in enumerate(zip(p, p[1:])):
            segs[floor(a[0]/50), floor(a[1]/50)].append((name, k, a, b))
            ln = d[k][0]
            if ln > .5 and not is_held(*a[:2]) and name != "tracksbw.dat":
                x, y, z = ((m+n)/2 for m, n in zip(a[:3], b[:3]))
                jobs[floor(x/500), floor(y/500)].append((name, k, x, y, z, (b[0]-a[0])/ln, (b[1]-a[1])/ln, k in stops))
    with Pool() as pool:
        rows = [r for part in pool.imap(tile_work, sorted(jobs.items(), key=lambda q: q[0])) for r in part]
    print("cuts", len(rows), "with track texture", sum("rail" in r for r in rows), Counter(r["rail"][2] for r in rows if "rail" in r).most_common(12))
    for name in ls:
        s = [r for r in rows if r["line"] == name and "surface" in r]
        if not s:
            continue
        hs = {d: [] for d in (4, 6, 8, 12, 20, 30)}
        next_tex = Counter()
        for r in s:
            for side in r["runs"]:
                edge = 0
                for q in side:
                    if RAIL.search(q[0]):
                        edge = abs(q[3])
                n = next((q for q in side if abs(q[1]) >= edge-.05 and not RAIL.search(q[0])), None)
                if n:
                    next_tex[n[0]] += 1
                for d in hs:
                    for q in side:
                        a, b = abs(q[1]), abs(q[3])
                        if a <= d <= b and b > a:
                            hs[d].append(q[2]+(q[4]-q[2])*(d-a)/(b-a))
                            break
        wid = [r["rail"][1]-r["rail"][0] for r in s if "rail" in r]
        result["lines"][name].update(surface_minus_path=Q([r["surface"] for r in s]), rail_width=Q(wid) if wid else None, raised=round(sum(bool(r["below"]) and r["below"][0] > 3 for r in s)/len(s), 3), covered=round(sum(bool(r["above"]) and r["above"][0] < 15 for r in s)/len(s), 3),
                                     headroom=Q([r["above"][0] for r in s if r["above"] and r["above"][0] < 15] or [0], (.05, .5)), beside=next_tex.most_common(6), ground={d: Q(v, (.05, .25, .5, .75, .95)) for d, v in hs.items() if v})
        print(name, {k: v for k, v in result["lines"][name].items() if k in ("surface_minus_path", "rail_width", "raised", "covered", "headroom", "beside", "ground")})
    # crossings with roads
    nodes, links = network()
    cross = []
    for a, row in links.items():
        n = nodes[a]
        if n[0] != "car":
            continue
        for b, *_ in row:
            if b <= a or b not in nodes:
                continue
            o = nodes[b]
            cells = {(floor((n[1]+(o[1]-n[1])*t)/50)+u, floor((n[2]+(o[2]-n[2])*t)/50)+v) for t in (0, .5, 1) for u in (-1, 0, 1) for v in (-1, 0, 1)}
            for c in cells:
                for name, k, p, q in segs.get(c, ()):
                    d1 = (o[1]-n[1])*(p[1]-n[2])-(o[2]-n[2])*(p[0]-n[1])
                    d2 = (o[1]-n[1])*(q[1]-n[2])-(o[2]-n[2])*(q[0]-n[1])
                    d3 = (q[0]-p[0])*(n[2]-p[1])-(q[1]-p[1])*(n[1]-p[0])
                    d4 = (q[0]-p[0])*(o[2]-p[1])-(q[1]-p[1])*(o[1]-p[0])
                    if d1*d2 < 0 and d3*d4 < 0:
                        t = d3/(d3-d4)
                        x, y, z = (m+(w-m)*t for m, w in zip(n[1:4], o[1:4]))
                        ang = abs(atan2(o[2]-n[2], o[1]-n[1])-atan2(q[1]-p[1], q[0]-p[0])) % pi
                        cross.append((name, round(x), round(y), place(x, y), round(z-p[2], 1), round(min(ang, pi-ang)*180/pi)))
    level = [c for c in cross if abs(c[4]) < 2]
    over = [c for c in cross if c[4] > 3]
    under = [c for c in cross if c[4] < -3]
    result["crossings"] = dict(level=level, road_over=over, road_under=under)
    print("crossings level", len(level), Counter((c[0], c[3]) for c in level).most_common(8), "angle", Q([c[5] for c in level]) if level else None)
    print("road over", len(over), Q([c[4] for c in over]) if over else None, "road under", len(under), Q([-c[4] for c in under]) if under else None)
    print("examples", level[:6], over[:4], under[:4])
    # stations: platform beside the track
    plat = []
    for r in rows:
        if any(dist((r["x"], r["y"]), s[:2]) < 25 for s in result["lines"][r["line"]]["stations"]) and "runs" in r:
            for side in r["runs"]:
                for q in side:
                    if .4 < q[2] < 2.5 and abs(q[4]-q[2]) < .2 and abs(q[3]-q[1]) > 2 and 1.5 < abs(q[1]) < 8:
                        plat.append((round(abs(q[1]), 1), round(q[2], 1), q[0]))
                        break
    result["platforms"] = dict(offset=Q([p[0] for p in plat]) if plat else None, height=Q([p[1] for p in plat]) if plat else None, textures=Counter(p[2] for p in plat).most_common(6))
    print("platforms", result["platforms"])
    save("rail_stats.json", result)


if __name__ == "__main__":
    main()
