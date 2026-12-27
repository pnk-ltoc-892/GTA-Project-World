"""Trace every line on the pause map into centre lines. Writes cache/map_lines.pickle: list of (class, [(x, y)...], line width).

Classes: road, rail, track (brown), snow (pale grey in the snowfield), tunnel (mid grey). Highways are found afterwards as pairs.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import dist, hypot
from multiprocessing import Pool

from common import cached
from mapcrop import PX, tile

M = 44  # margin around a tile, in map pixels
AREA = (-5200, -11200, 18500, 15500)
WIDE = dict(road=16, rail=5, track=9, snow=5, tunnel=14)  # anything wider than twice this is not a line


@lru_cache(None)
def sort(c):
    r, g, b = c
    hi, lo = max(c), min(c)
    if r > 1.8*max(g, b, 1) and 40 < r < 130:
        return "rail"
    if hi < 64 and hi-lo < 24:
        return "road"
    if abs(r-105) < 14 and hi-lo < 12:
        return "tunnel"
    if 98 <= r <= 126 and 86 <= g <= 116 and 66 <= b <= 108 and 4 <= r-g <= 22 and 6 <= g-b <= 30 and r-b >= 14:  # paler over grey rock
        return "track"
    if 84 <= r <= 106 and 102 <= g <= 116 and 60 <= b <= 82 and 4 <= g-r <= 20 and 26 <= g-b <= 42:  # trail drawn faintly over green
        return "faint"
    if 140 <= r <= 172 and 168 <= g <= 192 and 8 < g-r < 34 and abs(g-b) < 14:
        return "snow"
    return None


def wood(c):
    """The darker brown of bridge strips, and of some dirt areas."""
    r, g, b = c
    return 70 <= r <= 116 and 52 <= g <= 88 and 8 <= b <= 64 and 11 <= r-g <= 48 and 13 <= g-b <= 62


def dusk(c):
    """The darkest brown, of a few trails and dirt areas."""
    r, g, b = c
    return 66 <= r <= 100 and 60 <= g <= 92 and 36 <= b <= 64 and -2 <= r-g <= 22 and g-b >= 12 and r-b >= 22


def olive(c):
    """The greyish brown of trails and dirt areas drawn over green."""
    r, g, b = c
    return 92 <= r <= 124 and 92 <= g <= 115 and 54 <= b <= 88 and -4 <= r-g <= 12 and 18 <= g-b <= 46


TRAIL = (115, 100, 78)  # what trails are painted with; picture compression and thin paint shift it towards the ground
off = lambda a, b: ((a[0]-b[0])**2+(a[1]-b[1])**2+(a[2]-b[2])**2)**.5


def warm(c):
    r, g, b = c
    return 84 <= r <= 136 and r-g >= -8 and r-b >= 8 and off(c, TRAIL) < 46


def ridges(i, j, px):
    """Pixels that are clearly nearer to trail brown than the ground on both sides, which must be alike."""
    out = set()
    sheet = {(a, b): tile(i+a, j+b) for a in (-1, 0, 1) for b in (-1, 0, 1)}

    def at(u, v):
        t = sheet.get((u >> 8, v >> 8))
        return t[v & 255][u & 255] if t else (0, 0, 0)
    for u, v in px:
        d = off(at(u, v), TRAIL)
        for dx, dy in ((8, 0), (0, 8), (6, 6), (6, -6)):
            a, b = at(u+dx, v+dy), at(u-dx, v-dy)
            if off(a, b) < 26 and d < .62*min(off(a, TRAIL), off(b, TRAIL)):
                out.add((u, v))
                break
    return out


def thin(s):
    """Zhang-Suen thinning of a pixel set."""
    s = set(s)
    around = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))
    look = s
    while look:
        changed = set()
        for step in (0, 1):
            drop = []
            for x, y in look:
                if (x, y) not in s:
                    continue
                p = [(x+a, y+b) in s for a, b in around]
                n = sum(p)
                if 2 <= n <= 6 and sum(not p[i] and p[(i+1) % 8] for i in range(8)) == 1:
                    if step == 0 and not (p[0] and p[2] and p[4]) and not (p[2] and p[4] and p[6]) or step == 1 and not (p[0] and p[2] and p[6]) and not (p[0] and p[4] and p[6]):
                        drop.append((x, y))
            s.difference_update(drop)
            changed.update(drop)
        look = {(x+a, y+b) for x, y in changed for a, b in around if (x+a, y+b) in s}
    return s


def slim(s, r):
    """Remove blobs wider than 2r+1, with their rims."""
    if not s:
        return s
    run = {}
    for x, y in sorted(s):  # largest square ending at each pixel
        run[x, y] = 1+min(run.get((x-1, y), 0), run.get((x, y-1), 0), run.get((x-1, y-1), 0))
    n = 2*r+1
    core = {(x-r, y-r) for (x, y), v in run.items() if v >= n}
    blob = {(x+a, y+b) for x, y in core for a in range(-r-1, r+2) for b in range(-r-1, r+2)}
    return s-blob


def work(t):
    i, j = t
    sets = defaultdict(set)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            rows = tile(i+a, j+b)
            for v in range(256 if b == 0 else M):
                vv = v if b <= 0 and b == 0 else 256-M+v if b < 0 else v
                for u in (range(256) if a == 0 else range(256-M, 256) if a < 0 else range(M)):
                    k = sort(rows[vv][u]) or ("dark" if wood(rows[vv][u]) or dusk(rows[vv][u]) else "olive" if olive(rows[vv][u]) else "maybe" if warm(rows[vv][u]) else None)
                    if k:
                        sets[k].add((u+256*a, vv+256*b))
    out = {}
    # every brown is one layer, or a trail breaks up wherever its shade changes
    brown = sets["track"] | sets.pop("dark", set()) | sets.pop("olive", set()) | sets.pop("faint", set()) | ridges(i, j, sets.pop("maybe", set()))
    black = {(x+a, y+b) for x, y in sets["road"] | sets["rail"] for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2)}
    sets["track"] = brown-black  # the blurred edge of black on pale ground is brown too
    for k, s in sets.items():
        # close pin holes left by picture compression
        s |= {(x+a, y+b) for x, y in s for a, b in ((1, 0), (0, 1)) if (x+a, y+b) not in s and (x+2*a, y+2*b) in s and (x+a+b, y+b+a) in s}
        out[k] = [(x+256*i, y+256*j) for x, y in thin(slim(s, WIDE[k])) if 0 <= x < 256 and 0 <= y < 256]
    return out


def chains(px):
    """Split a skeleton into lines between ends and forks. Returns pixel paths."""
    px = set(px)

    def near(p):
        x, y = p
        four = [q for q in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)) if q in px]
        # a diagonal step counts only if no straight step leads there
        return four+[(x+a, y+b) for a in (-1, 1) for b in (-1, 1) if (x+a, y+b) in px and (x+a, y) not in px and (x, y+b) not in px]
    links = {p: near(p) for p in px}
    forks = {p for p, n in links.items() if len(n) != 2}
    seen, out = set(), []
    for f in sorted(forks):
        for q in links[f]:
            if (f, q) in seen:
                continue
            path, a, b = [f, q], f, q
            while b not in forks:
                a, b = b, next(n for n in links[b] if n != a)
                path.append(b)
            seen.add((f, q))
            seen.add((path[-1], path[-2]))
            out.append(path)
    left = px-forks-{p for c in out for p in c}
    while left:  # closed loops
        a = min(left)
        path = [a]
        left.discard(a)
        while True:
            n = [q for q in links[path[-1]] if q in left]
            if not n:
                break
            path.append(n[0])
            left.discard(n[0])
        out.append(path+[a])
    return out


def clean(paths, spur):
    """Drop short dead-end twigs and join lines that no longer fork."""
    for _ in range(3):
        ends = Counter(p for c in paths for p in (c[0], c[-1]))
        paths = [c for c in paths if len(c) > spur or ends[c[0]] > 1 and ends[c[-1]] > 1 or ends[c[0]] == 1 and ends[c[-1]] == 1 and len(c) > spur]
        at = defaultdict(list)
        for n, c in enumerate(paths):
            at[c[0]].append(n)
            at[c[-1]].append(n)
        alive = {n: c for n, c in enumerate(paths)}
        for p, ns in at.items():
            if len(ns) == 2 and ns[0] != ns[1]:
                a, b = alive.get(ns[0]), alive.get(ns[1])
                if not a or not b or a is b:
                    continue
                a = a if a[-1] == p else a[::-1]
                b = b if b[0] == p else b[::-1]
                if a[-1] != p or b[0] != p:
                    continue
                new = a+b[1:]
                for n, c in list(alive.items()):
                    if n == ns[0]:
                        alive[n] = new
                del alive[ns[1]]
                for q in (new[0], new[-1]):
                    at[q] = [ns[0] if n == ns[1] else n for n in at[q]]
        paths = list(alive.values())
    return paths


def simple(p, tol):
    """Smooth, then keep only the points that shape the line."""
    s = [p[0]]+[tuple(sum(q[c] for q in p[max(0, i-3):i+4])/len(p[max(0, i-3):i+4]) for c in (0, 1)) for i in range(1, len(p)-1)]+[p[-1]]
    keep, stack = {0, len(s)-1}, [(0, len(s)-1)]
    while stack:
        a, b = stack.pop()
        (x0, y0), (x1, y1) = s[a], s[b]
        ln = hypot(x1-x0, y1-y0)
        best, at = tol, None
        for i in range(a+1, b):
            x, y = s[i]
            d = abs((x-x0)*(y1-y0)-(y-y0)*(x1-x0))/ln if ln > 1e-6 else hypot(x-x0, y-y0)
            if d > best:
                best, at = d, i
        if at:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [s[i] for i in sorted(keep)]


def make():
    x0, y0, x1, y1 = AREA
    jobs = [(i, j) for i in range(int((x0+24000)//500), int((x1+24000)//500)+1) for j in range(int((24000-y1)//500), int((24000-y0)//500)+1)]
    skeleton = defaultdict(set)
    with Pool(14) as pool:
        for part in pool.imap_unordered(work, jobs, chunksize=12):
            for k, px in part.items():
                skeleton[k].update(px)
    out = []
    for k, px in sorted(skeleton.items()):
        for c in clean(chains(px), 7 if k in ("road", "rail") else 12):
            pts = [((u+.5)/PX-24000, 24000-(v+.5)/PX) for u, v in simple(c, .7)]
            if k == "track" and sum(dist(a, b) for a, b in zip(pts, pts[1:])) < 260 and over_water(pts):
                continue  # a bridge strip: patches.py finds those
            out.append((k, pts))
    return sorted(out)


def over_water(p):
    """Whether a strip has water on both sides for much of its length."""
    from mapcrop import pixel
    wet = lambda x, y: (c := pixel(int((x+24000)*PX), int((24000-y)*PX)))[2] > c[0]+30 and c[2] > 120
    n = hit = 0
    for a, b in zip(p, p[1:]):
        d = dist(a, b)
        for i in range(max(1, int(d/6))):
            t = (i+.5)/max(1, int(d/6))
            x, y, dx, dy = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, (b[0]-a[0])/(d or 1), (b[1]-a[1])/(d or 1)
            n += 1
            hit += all(any(wet(x-dy*o*s, y+dx*o*s) for o in (10, 16, 24)) for s in (1, -1))
    return hit > .3*max(1, n)


def lines():
    return cached("map_lines.pickle", make)


if __name__ == "__main__":
    km = Counter()
    ls = lines()
    for k, p in ls:
        km[k] += sum(dist(a, b) for a, b in zip(p, p[1:]))/1000
    print(len(ls), "lines, km:", {k: round(v, 1) for k, v in km.items()}, Counter(k for k, _ in ls))
