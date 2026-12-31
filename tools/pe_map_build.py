"""Match the pause map's routes with the routes in the game and prepare the map viewer's data.

pe_map_build.py          bring everything up to date (only changed inputs are processed again)
pe_map_build.py --all    trace the pause map and compare it with the game again from the start

Intended lines come from the pause-map tiles, built lines from the game's traffic paths, train paths and drawn
surfaces. Reads game files only; writes to data/road-network. Terms are explained in docs/guides/map-viewer.md.
"""
from collections import Counter, defaultdict
from hashlib import sha1
from heapq import heappop, heappush
from math import atan2, cos, degrees, dist, floor, hypot, pi, sin
from multiprocessing import Pool
from pathlib import Path
import gzip
import json
import pickle
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
sys.path.insert(0, str(ROOT/"tools/road-survey"))
import pe_map_game as game  # noqa: E402

STORE = game.STORE
CACHE = ROOT/"data/road-network/cache"
EVERY = 12
TYPES = ["highway", "highway interchange", "airport runway", "city road", "outer road", "off-road track", "rail"]
STATUS = ["built", "missing", "partial", "extra", "uncertain"]
LETTERS = dict(zip(TYPES, ("HW", "IC", "RW", "CR", "OR", "TR", "RL")), interchange="JX", bridge="BR", tunnel="TN", area="DA")
BULLWORTH = (13380, 11350, 14450, 12950)
KEPT = {}


def length(p):
    return sum(dist(a, b) for a, b in zip(p, p[1:]))


def walk(p, every=EVERY):
    """Points at an even spacing along a line, with its direction."""
    out, left = [], every/2
    for (x0, y0), (x1, y1) in zip(p, p[1:]):
        ln = hypot(x1-x0, y1-y0)
        while ln and left <= ln:
            t = left/ln
            out.append((x0+(x1-x0)*t, y0+(y1-y0)*t, (x1-x0)/ln, (y1-y0)/ln))
            left += every
        left -= ln
    return out


def simplify(p, tol):
    keep, stack = {0, len(p)-1}, [(0, len(p)-1)]
    while stack:
        a, b = stack.pop()
        (x0, y0), (x1, y1) = p[a][:2], p[b][:2]
        ln, best, at = hypot(x1-x0, y1-y0), tol, None
        for i in range(a+1, b):
            x, y = p[i][:2]
            d = abs((x-x0)*(y1-y0)-(y-y0)*(x1-x0))/ln if ln > 1e-6 else hypot(x-x0, y-y0)
            if d > best:
                best, at = d, i
        if at:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [p[i] for i in sorted(keep)]


class Near:
    """Items by place."""
    def __init__(self, size):
        self.size, self.cells = size, defaultdict(list)

    def add(self, x, y, item):
        self.cells[floor(x/self.size), floor(y/self.size)].append((x, y, item))

    def find(self, x, y, reach):
        n = floor(reach/self.size)+1
        i, j = floor(x/self.size), floor(y/self.size)
        return [(d, q[2]) for a in range(i-n, i+n+1) for b in range(j-n, j+n+1) for q in self.cells.get((a, b), ()) if (d := hypot(q[0]-x, q[1]-y)) <= reach]


class Mask:
    """Road (1), track (2) and rail (3) surfaces of the installed game."""
    def __init__(self):
        self.tiles = {}

    def __call__(self, x, y):
        k = floor(x/500), floor(y/500)
        if k not in self.tiles:
            t = game.tile_of(*k)
            self.tiles[k] = t[1] if t else None
        m = self.tiles[k]
        return m[min(127, int(((k[1]+1)*500-y)*.256))*128+min(127, int((x-k[0]*500)*.256))] if m else 0

    def beside(self, x, y, dx, dy, reach=12):
        return {self(x-dy*o, y+dx*o) for o in range(-reach, reach+1, 4)}


# ---- what the pause map intends ------------------------------------------

def heading(p, end):
    """Direction in which a line leaves its end."""
    q = p if end == 0 else p[::-1]
    a, far = q[0], next((b for b in q[1:] if dist(q[0], b) > 25), q[-1])
    ln = dist(a, far) or 1
    return (a[0]-far[0])/ln, (a[1]-far[1])/ln


def join_gaps(parts):
    """Join lines that a bridge edge interrupts. parts: [family, points, samples]. Returns merged parts."""
    ends = Near(50)
    for n, (_, p, _) in enumerate(parts):
        for e in (0, -1):
            ends.add(*p[e], (n, e))
    options = []
    for n, (fam, p, _) in enumerate(parts):
        for e in (0, -1):
            if any(d < 5 and q != (n, e) for d, q in ends.find(*p[e], 5)):
                continue  # already joined there
            h = heading(p, e)
            for d, (m, f) in ends.find(*p[e], 62):
                if (m, f) <= (n, e) or m == n or parts[m][0] != fam or d < 1:
                    continue
                o = parts[m][1][f]
                if any(a < 5 and q != (m, f) for a, q in ends.find(*o, 5)):
                    continue
                v = (o[0]-p[e][0])/d, (o[1]-p[e][1])/d
                g = heading(parts[m][1], f)
                along, back = h[0]*v[0]+h[1]*v[1], -(g[0]*v[0]+g[1]*v[1])
                if along > .85 and back > .85:
                    options.append((d*(3-along-back), (n, e), (m, f)))
    used, link = set(), defaultdict(dict)
    for _, a, b in sorted(options):
        if a not in used and b not in used:
            used |= {a, b}
            link[a[0]][a[1]], link[b[0]][b[1]] = b, a
    out, done = [], set()
    for n in range(len(parts)):
        if n in done:
            continue
        start, e, seen = n, 0, {n}
        while e in link[start] and link[start][e][0] not in seen:  # go to one end of the row
            m, f = link[start][e]
            seen.add(m)
            start, e = m, -1 if f == 0 else 0
        first = e
        pts, ss, at, enter = [], [], start, first
        while True:
            done.add(at)
            _, p, s = parts[at]
            fwd = enter == 0
            q = p if fwd else p[::-1]
            t = s if fwd else [dict(r, dx=-r["dx"], dy=-r["dy"]) for r in s[::-1]]
            if pts:
                a, b = pts[-1], q[0]
                gap = [dict(x=x, y=y, dx=dx, dy=dy, bridge=True, filled=True) for x, y, dx, dy in walk([a, b])]
                ss += gap
            pts += q
            ss += t
            leave = -1 if fwd else 0
            if leave not in link[at] or link[at][leave][0] in done:
                break
            at, enter = link[at][leave]
        out.append([parts[start][0], pts, ss])
    return out


def carry_on(parts, mask):
    """Follow loose ends over bridge strips, gaps and grey tunnel strips to the line on the other side.

    A short gap straight ahead is joined as it is. A longer one needs a strip drawn on the map all the way: a line or
    dark brown strip, or anything that is not water with water on both sides of it. Returns the number joined.
    """
    from mapcrop import PX, pixel
    from trace_map import sort, wood
    body, tips = Near(40), Near(40)
    for n, (_, p, ss, *_) in enumerate(parts):
        for s in ss:
            body.add(s["x"], s["y"], n)
        for e in (0, -1):
            tips.add(*p[e], (n, e))
    at = lambda x, y: pixel(int((x+24000)*PX), int((24000-y)*PX))
    wet = lambda c: c[2] > c[0]+30 and c[2] > 120

    def look(a, b):
        """What the map draws along a straight link: counts of water, strip over water, line and grey, and the total."""
        d = dist(a, b)
        dx, dy = (b[0]-a[0])/d, (b[1]-a[1])/d
        c, n = Counter(), max(2, int(d/4))
        for i in range(1, n):
            x, y = a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n
            across = [at(x-dy*o, y+dx*o) for o in (0, 4, -4)]
            c["all"] += 1
            if wet(across[0]) and any(wet(q) for q in across[1:]):
                c["water"] += 1
                continue
            sides = [any(wet(at(x-dy*o*s, y+dx*o*s)) for o in (12, 18, 26)) for s in (1, -1)]
            looks = {sort(q) for q in across}
            if any(wood(q) for q in across) or all(sides):
                c["strip"] += 1
            elif looks & {"road", "rail", "track", "faint", "snow"}:
                c["line"] += 1
            elif "tunnel" in looks and not (sort(at(x-dy*24, y+dx*24)) == "tunnel" and sort(at(x+dy*24, y-dx*24)) == "tunnel"):
                c["grey"] += 1
        return c
    joined, extra = 0, []
    for n in range(len(parts)):
        fam = parts[n][0]
        if fam == "tunnel":
            continue
        for e in (0, -1):
            p = parts[n][1]
            tip = p[e]
            if any(m != n for _, m in body.find(*tip, 18)) or any(q != (n, e) for _, q in tips.find(*tip, 14)):
                continue
            h, best = heading(p, e), None
            goals = [(d, parts[m][1][f], m) for d, (m, f) in tips.find(*tip, 290) if m != n]
            goals += [(d+6, (s["x"], s["y"]), m) for m in {m for _, m in body.find(*tip, 290)} if m != n for d, s in [min(((dist(tip, (s["x"], s["y"])), s) for s in parts[m][2]), key=lambda q: q[0])]]
            for d, goal, m in sorted(goals, key=lambda q: q[0])[:14]:
                other = parts[m][0]
                if d < 1 or (fam == "rail") != (other == "rail") and other != "tunnel" or best and d > best[0]+60:
                    continue
                ahead = (h[0]*(goal[0]-tip[0])+h[1]*(goal[1]-tip[1]))/max(1, dist(tip, goal))
                c = look(tip, goal)
                marked = (c["strip"]+c["line"]+c["grey"])/max(1, c["all"])
                over = c["strip"] >= 3
                if c["water"] > .12*c["all"] or not (d <= 45 and ahead > .3 or d <= 95 and marked >= .75 and ahead > 0 or over and marked >= .7 and ahead > -.5 or c["grey"] >= .35*c["all"] and marked >= .85 and ahead > .5):
                    continue
                score = d*(1.6-.6*ahead)
                if best is None or score < best[1]:
                    best = d, score, goal, m, c, over
            if not best:
                continue
            _, _, goal, m, c, over = best
            joined += 1
            link = []
            for x, y, dx, dy in walk([tip, goal]) or [((tip[0]+goal[0])/2, (tip[1]+goal[1])/2, *h)]:
                there = mask.beside(x, y, dx, dy) & ({3} if fam == "rail" else {1, 2})
                link.append(dict(x=x, y=y, dx=dx, dy=dy, filled=over, state="there" if there else "missing"))
            if c["grey"] >= .35*c["all"] and not over and dist(tip, goal) > 60:
                near = parts[n][2][e]
                extra.append(["tunnel", [tip, goal], [dict(near, **s, bridge=False) for s in link]])
            elif e == 0:
                parts[n][1], parts[n][2] = [goal, *p], [dict(s, dx=-s["dx"], dy=-s["dy"]) for s in link[::-1]]+parts[n][2]
            else:
                parts[n][1], parts[n][2] = [*p, goal], parts[n][2]+link
            tips.add(*goal, (n, e))
            for s in link:
                body.add(s["x"], s["y"], n)
    parts += extra
    return joined


def rail_tunnels(parts, trains):
    """Join railway ends that face each other, by a smooth curve underground. The map doesn't draw these (owner's rule)."""
    from trails import in_sa
    body, tips = Near(60), []
    for n, (fam, p, ss) in enumerate(parts):
        if fam == "rail" or fam == "tunnel":
            for s in ss:
                body.add(s["x"], s["y"], n)
    for n, (fam, p, _) in enumerate(parts):
        if fam == "rail":
            tips += [(n, e, p[e], heading(p, e)) for e in (0, -1) if not any(m != n for _, m in body.find(*p[e], 22))]
    options = []
    for i, (n, e, a, h) in enumerate(tips):
        for m, f, b, g in tips[i+1:]:
            d = dist(a, b)
            if m == n or not 20 < d < 1700 or in_sa(*a) and in_sa(*b):  # San Andreas is complete
                continue
            v = (b[0]-a[0])/d, (b[1]-a[1])/d
            x, y = h[0]*v[0]+h[1]*v[1], -(g[0]*v[0]+g[1]*v[1])
            if min(x, y) > .7:  # each end points at the other within about 45 degrees
                options.append((d*(3-x-y), (n, e), (m, f), a, b, h, g))
    used, out = set(), []
    for _, i, j, a, b, h, g in sorted(options, key=lambda q: q[0]):
        if i in used or j in used:
            continue
        used |= {i, j}
        d = dist(a, b)
        pts = curve(a, h, b, g)
        ss = [dict(x=x, y=y, dx=dx, dy=dy, width=7, kind="tunnel", land="old", inferred=True, runway=False,
                   state="there" if any(abs(q[0]*dx+q[1]*dy) > .8 for _, q in trains.find(x, y, 40)) else "missing") for x, y, dx, dy in walk(pts)]
        if ss:
            out.append(["tunnel", pts, ss])
    return out


def road_tunnels(parts, have):
    """Join loose road ends along a road the game has underground and the map doesn't draw."""
    body, tips = Near(40), Near(40)
    for n, (fam, p, ss, *_) in enumerate(parts):
        if fam != "rail":
            for s in ss:
                body.add(s["x"], s["y"], n)
    rails = Near(40)
    for fam, _, ss, *_ in parts:
        if fam == "rail":
            for s in ss:
                rails.add(s["x"], s["y"], 0)
    loose = []
    for n, (fam, p, *_) in enumerate(parts):
        if fam == "road":
            for e in (0, -1):
                h = heading(p, e)
                # the other carriageway may end right beside it
                twins = {m for m in {m for _, m in body.find(*p[e], 30)} if m != n and parts[m][0] == "road" and any(dist(parts[m][1][f], p[e]) < 34 and sum(u*v for u, v in zip(heading(parts[m][1], f), h)) > .7 for f in (0, -1))}
                if not any(m != n and m not in twins for _, m in body.find(*p[e], 18)):
                    tips.add(*p[e], len(loose))
                    loose.append((n, e, p[e], h))
    near, at, starts = defaultdict(dict), {}, Near(40)
    for fam, p, _, source in have:
        if source.startswith("traffic path"):
            q = [p[0][:2], *[r[:2] for r in p[1:]]]
            for a, b in zip(q, q[1:]):
                i, j = (round(a[0]), round(a[1])), (round(b[0]), round(b[1]))
                near[i][j] = near[j][i] = dist(a, b)
                at[i], at[j] = a, b
    for i, a in at.items():
        starts.add(*a, i)
    out, done = [], set()

    def outward(i, back):
        """Along the traffic path to the first place on a drawn road."""
        path, d = [i], 0
        while d < 600:
            x, y = at[i]
            if hit := [q for q in body.find(x, y, 22) if parts[q[1]][0] == "road"]:
                s = min(((s["x"], s["y"]) for n in {n for _, n in hit} for s in parts[n][2]), key=lambda q: dist(q, (x, y)))
                return [at[j] for j in path], s
            on = [j for j in near[i] if j != back and j not in path]
            if len(on) != 1:
                return None
            d += near[i][on[0]]
            back, i = i, on[0]
            path.append(i)
        return None
    for fam, p, _, source in have:
        if "with a gap" in source:
            keys = [(round(q[0]), round(q[1])) for q in p]
            a, b = outward(keys[0], keys[1]), outward(keys[-1], keys[-2])
            if a and b:
                pts = [a[1], *a[0][::-1], *[q[:2] for q in p[1:-1]], *b[0], b[1]]
                out.append(["tunnel", pts, [dict(x=x, y=y, dx=dx, dy=dy, width=12, kind="tunnel", land="old", runway=False, unmapped=True, state="there") for x, y, dx, dy in walk(pts)]])
                done |= {q for end in (a[1], b[1]) for _, q in tips.find(*end, 40)}
    for k, (n, e, tip, h) in enumerate(loose):
        if k in done:
            continue
        heap = [(d, i, (i,)) for d, i in starts.find(*tip, 60)]
        heap.sort()
        seen, end = set(), None
        while heap:
            d, i, path = heappop(heap)
            if i in seen or d > 1800:
                continue
            seen.add(i)
            x, y = at[i]
            goal = [q for _, q in tips.find(x, y, 45) if q != k and q not in done and loose[q][0] != n and dist(loose[q][2], tip) > 90]
            goal.sort(key=lambda q: dist(loose[q][2], (x, y)))
            if goal:
                end = goal[0], path
                break
            if d > 60 and body.find(x, y, 14):  # back on a road the map draws
                continue
            for j, ln in near[i].items():
                if j not in seen and (at[j][0]-tip[0])*h[0]+(at[j][1]-tip[1])*h[1] > -30:
                    heappush(heap, (d+ln, j, (*path, j)))
        if not end:
            continue
        q, path = end
        done |= {k, q}
        inner = [at[i] for i in path if dist(at[i], tip) > 12 and dist(at[i], loose[q][2]) > 12]
        inner = [a for a in inner if (a[0]-tip[0])*h[0]+(a[1]-tip[1])*h[1] > 0 and (a[0]-loose[q][2][0])*loose[q][3][0]+(a[1]-loose[q][2][1])*loose[q][3][1] > 0]
        pts = [tip, *inner, loose[q][2]]
        if length(pts) < 200 and any(rails.find(*end, 25) for end in (tip, loose[q][2])):
            continue  # a road that only crosses a railway
        out.append(["tunnel", pts, [dict(x=x, y=y, dx=dx, dy=dy, width=12, kind="tunnel", land="old", runway=False, unmapped=True, state="there") for x, y, dx, dy in walk(pts)]])
    return [q for q in out if q[2]]


def spare_pieces(raw, by, mask):
    """Short black pieces the tracing dropped, and dark brown bridge strips. Kept only where they join two lines."""
    from compare_map import samples
    from missing import TITLE
    from patches import strips
    rows, out = samples(), []
    make = lambda p, ws: [dict(x=x, y=y, dx=dx, dy=dy, width=ws, kind="road", runway=False, land="old", state="there" if mask.beside(x, y, dx, dy) & {1, 2} else "missing") for x, y, dx, dy in walk(p, 8)]
    for n, (k, p) in enumerate(raw):
        if k == "road" and n not in by and length(p) >= 16 and rows[n] and not (TITLE[0] < p[0][0] < TITLE[2] and TITLE[1] < p[0][1] < TITLE[3]):
            out.append(["road", list(p), make(p, sorted(s[5] for s in rows[n])[len(rows[n])//2]), n])
    for p in strips():
        out.append(["road", list(p), [dict(s, bridge=True) for s in make(p, 10)], "strip"])
    return [q for q in out if q[2]]


def intended(have):
    """Every route on the pause map with samples of what the game has there. have: built()"""
    from missing import final, lines
    from plan_numbers import edged
    raw = lines()
    by = defaultdict(list)
    for r in final():
        by[r["line"]].append(r)
    from rail import lines as train_paths
    mask, trains, paths = Mask(), Near(30), Near(30)
    for fam, p, _, source in have:
        if source.startswith("traffic path"):
            for x, y, dx, dy in walk([q[:2] for q in p]):
                paths.add(x, y, (dx, dy))
    for p in train_paths().values():
        for x, y, dx, dy in walk([q[:2] for q in p], 6):
            trains.add(x, y, (dx, dy))
    parts, dropped = [], []
    for n, (k, p) in enumerate(raw):
        rs = by.get(n)
        if not rs:
            dropped.append((n, k, p))
            continue
        for r in rs:
            surface = mask.beside(r["x"], r["y"], r["dx"], r["dy"])
            want = 3 if k == "rail" else 1
            if k in ("rail", "tunnel") and any(abs(q[0]*r["dx"]+q[1]*r["dy"]) > .8 for _, q in trains.find(r["x"], r["y"], 14)):
                r["state"] = "there"
            if r["state"] == "missing" and (want in surface or k in ("track", "snow") and surface & {1, 2}):
                r["state"] = "there"
            if r["state"] == "unknown" and any(abs(q[0]*r["dx"]+q[1]*r["dy"]) > .8 for _, q in paths.find(r["x"], r["y"], 16)):
                r["state"] = "there"  # the model can't be read, but traffic drives here
            r["other"] = r["state"] == "missing" and k == "road" and 2 in surface
            r["bridge"] = k != "tunnel" and edged(r)
        if k == "road" and sum(r["other"] for r in rs) > .6*len(rs):  # drawn as a road, but the game has a dirt track
            k = "track"
            for r in rs:
                r["state"], r["dirt"] = "there" if r["other"] else r["state"], True
        parts.append([k if k in ("road", "rail", "tunnel") else "track", p, rs])
    parts = join_gaps(parts)
    parts += spare_pieces(raw, by, mask)
    for _ in range(3):  # a joined end can open the way for the next one
        if not carry_on(parts, mask):
            break
    while True:  # a spare piece stays only if both its ends reach something that stays
        body = Near(40)
        for n, q in enumerate(parts):
            for s in q[2]:
                body.add(s["x"], s["y"], n)
        drop = {n for n, q in enumerate(parts) if len(q) > 3 and any(all(m == n for _, m in body.find(*q[1][e], 20)) for e in (0, -1))}
        if not drop:
            break
        parts = [q for n, q in enumerate(parts) if n not in drop]
    back = set()
    for n, q in enumerate(parts):
        if len(q) > 3:
            back.add(q[3])
            around = Counter(parts[m][0] for e in (0, -1) for _, m in body.find(*q[1][e], 20) if m != n)
            if around["track"] > around["road"]:
                q[0] = "track"
    parts = [q[:3] for q in parts]
    from trails import in_sa
    for fam, _, ss in parts:
        for q in ss:
            if fam == "track" and q.get("state") != "there" and in_sa(q["x"], q["y"]):
                q["state"], q["told"] = "there", True
    parts += road_tunnels(parts, have)
    parts += rail_tunnels(parts, trains)
    return parts, [q for q in dropped if q[0] not in back], raw


# ---- what the game has ----------------------------------------------------

def stray(job):
    """Surfaces of a tile that no known path covers, thinned to lines."""
    from trace_map import slim, thin
    (i, j), covered = job
    out = {}
    M = 14
    for k in (1, 2, 3):
        px = set()
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                t = game.tile_of(i+a, j-b)
                if not t:
                    continue
                for v in range(128) if b == 0 else range(128-M, 128) if b < 0 else range(M):
                    row = t[1][v*128:(v+1)*128]
                    if k in row:
                        px |= {(u+128*a, v+128*b) for u in (range(128) if a == 0 else range(128-M, 128) if a < 0 else range(M)) if row[u] == k}
        left = px-covered
        if left:
            out[k] = [(u+128*i, v-128*(j+1)) for u, v in thin(slim(left, 4)) if 0 <= u < 128 and 0 <= v < 128]
    return out


def deep(job):
    """Which samples of hidden paths have a road at their own height: roads inside hills or under the sea."""
    from classes import kind
    from common import World
    (i, j), pts, votes = job
    w = World((i*500-20, j*500-20, i*500+520, j*500+520))
    return [(n, any(h[3] > 0 and abs(h[0]-z) < 4 and kind(h[1], votes) in ("road", "hard", "track") for o in (0, 4, -4) for h in w.at(x-dy*o, y+dx*o))) for n, x, y, z, dx, dy in pts]


def hidden(paths):
    """Of the traffic paths no surface shows from above, those with a road underground."""
    from classes import tally
    from common import cached
    votes = {a: b for a, b in tally(cached("sections.pickle", None)[0]).items() if b > 900}
    jobs, hits = defaultdict(list), defaultdict(list)
    for n, p in enumerate(paths):
        for a, b in zip(p, p[1:]):
            for x, y, dx, dy in walk([a[:2], b[:2]]):
                z = a[2]+(b[2]-a[2])*dist(a[:2], (x, y))/(dist(a[:2], b[:2]) or 1)
                jobs[floor(x/500), floor(y/500)].append((n, x, y, z, dx, dy))
    with Pool(12) as pool:
        for part in pool.imap_unordered(deep, [(t, q, votes) for t, q in sorted(jobs.items(), key=lambda q: -len(q[1]))], chunksize=2):
            for n, hit in part:
                hits[n].append(hit)
    return [p for n, p in enumerate(paths) if hits[n] and sum(hits[n]) >= .6*len(hits[n])]


def curve(a, h, b, g, step=40):
    """Smooth curve from a, leaving along h, to b, arriving against g."""
    d = dist(a, b)
    n = max(3, int(d/step))
    out = []
    for k in range(n+1):
        t = k/n
        w = (2*t**3-3*t*t+1, t**3-2*t*t+t, -2*t**3+3*t*t, t**3-t*t)
        out.append(tuple(w[0]*a[c]+w[1]*h[c]*d+w[2]*b[c]-w[3]*g[c]*d for c in (0, 1)))
    return out


def traffic_gaps(nodes, near):
    """Traffic paths that stop underground, facing each other, with a road surface between: the tunnel is there, its traffic path is not.

    Returns curves with height.
    """
    from classes import kind, tally
    from common import World, cached
    votes = {a: b for a, b in tally(cached("sections.pickle", None)[0]).items() if b > 900}
    ends = []
    for n, q in near.items():
        if len(q) == 1 and nodes[n][3] < -8:
            m = next(iter(q))
            d = dist(nodes[n][1:3], nodes[m][1:3])
            ends.append((nodes[n][1:4], tuple((nodes[n][c]-nodes[m][c])/d for c in (1, 2))))
    options, used, out = [], set(), []
    for i, (a, h) in enumerate(ends):
        for j in range(i+1, len(ends)):
            b, g = ends[j]
            d = dist(a[:2], b[:2])
            if 25 < d < 700 and abs(a[2]-b[2]) < 10:
                v = (b[0]-a[0])/d, (b[1]-a[1])/d
                x, y = h[0]*v[0]+h[1]*v[1], -(g[0]*v[0]+g[1]*v[1])
                if min(x, y) > .3:
                    options.append((d*(3-x-y), i, j))
    for _, i, j in sorted(options):
        if i in used or j in used:
            continue
        (a, h), (b, g) = ends[i], ends[j]
        p = curve(a[:2], h, b[:2], g)
        w = World((min(q[0] for q in p)-70, min(q[1] for q in p)-70, max(q[0] for q in p)+70, max(q[1] for q in p)+70))
        ss = walk(p)
        z = (a[2]+b[2])/2
        found = sum(any(t[3] > 0 and abs(t[0]-z) < 9 and kind(t[1], votes) == "road" for o in range(-60, 61, 6) for t in w.at(x-dy*o, y+dx*o)) for x, y, dx, dy in ss)
        if found >= .7*len(ss):
            used |= {i, j}
            out.append([(*q, z) for q in p])
    return out


def built():
    """Lines that exist in the game: [(family, points with height, highway flag share, source)]."""
    from common import network
    from rail import lines as rails
    from trace_map import chains, clean
    nodes, links = network()
    mask, out = Mask(), []
    near = defaultdict(set)
    for n, q in links.items():
        if n in nodes and nodes[n][0] == "car":
            for m in {l[0] for l in q}:
                if m in nodes and nodes[m][0] == "car" and m != n and 2 < dist(nodes[n][1:3], nodes[m][1:3]) < 600:
                    near[n].add(m)
                    near[m].add(n)
    seen = set()

    def follow(n, m):
        path = [n, m]
        seen.update({(n, m), (m, n)})
        while len(near[path[-1]]) == 2:
            q = next(iter(near[path[-1]]-{path[-2]}), None)
            if q is None or (path[-1], q) in seen:
                break
            seen.update({(path[-1], q), (q, path[-1])})
            path.append(q)
        return path
    order = sorted(near)
    paths = [follow(n, m) for n in order if len(near[n]) != 2 for m in sorted(near[n]) if (n, m) not in seen]
    paths += [follow(n, m) for n in order for m in sorted(near[n]) if (n, m) not in seen]
    for p in traffic_gaps(nodes, near):
        out.append(["road", p, False, "traffic path, underground, with a gap in the game's traffic route"])
    unseen = []
    for path in paths:
        p = [nodes[n][1:4] for n in path]
        runs, votes = [[]], Counter()
        ss = walk([q[:2] for q in p])
        if not ss:
            continue
        kinds = [mask.beside(*s, 8) for s in ss]
        solid = sum(bool(k & {1, 2}) for k in kinds)/len(kinds)
        if solid < .5:
            unseen.append((path, p))
            continue
        track = sum(1 not in k and 2 in k for k in kinds) > len(kinds)/2
        fast = sum(bool(nodes[n][4] & 0x2000) for n in path) > len(path)/2
        out.append(["track" if track else "road", p, fast, "traffic path"])
    fast = {id(p): sum(bool(nodes[n][4] & 0x2000) for n in path) > len(path)/2 for path, p in unseen}
    out += [["road", p, fast[id(p)], "traffic path, underground"] for p in hidden([p for _, p in unseen])]
    for name, p in rails().items():
        if name != "tracksbw.dat":  # a placeholder of three equal points
            out.append(["rail", [q[:3] for q in p], False, "train path "+name])
    covered = defaultdict(set)
    for fam, p, _, _ in out:
        r = 4 if fam != "rail" else 3  # tile pixels of 3.9 units
        for x, y, dx, dy in walk([q[:2] for q in p], 4):
            u, v = floor(x*.256), floor(-y*.256)
            for a in range(-r, r+1):
                for b in range(-r, r+1):
                    i, j = (u+a)//128, (v+b)//128
                    covered[i, -j-1].add((u+a-128*i, v+b-128*j))
    jobs = []
    for name in json.loads((STORE/"game.json").read_text()):
        i, j = map(int, name.split("_"))
        if game.tile_of(i, j):
            c = set()
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    c |= {(u+128*a, v+128*b) for u, v in covered.get((i+a, j-b), ())} if a or b else covered.get((i, j), set())
            jobs.append(((i, j), c))
    pixels = defaultdict(set)
    with Pool(12) as pool:
        for part in pool.imap_unordered(stray, jobs, chunksize=16):
            for k, px in part.items():
                pixels[k].update(px)
    for k, px in sorted(pixels.items()):
        for c in clean(chains(px), 8):
            p = simplify([((u+.5)/.256, -(v+.5)/.256) for u, v in c], 2.5)
            if length(p) >= (90 if k != 3 else 60):
                out.append([{1: "road", 2: "track", 3: "rail"}[k], [(*q, None) for q in p], False, "drawn surface, no path"])
    return out


# ---- matching -------------------------------------------------------------

def ident(kind, p, taken):
    """An ID that stays the same as long as the line does."""
    a, b = sorted((round(q[0]/20), round(q[1]/20)) for q in (p[0], p[-1]))
    m = p[len(p)//2]
    for salt in range(99):
        code = int(sha1(repr((kind, a, b, round(m[0]/20), round(m[1]/20), salt)).encode()).hexdigest()[:12], 16)
        text = "".join("0123456789ABCDEFGHJKMNPQRSTVWXYZ"[code >> 5*i & 31] for i in range(5))
        if (name := f"{LETTERS[kind]}-{text}") not in taken:
            taken.add(name)
            return name


def assemble():
    from common import place
    from plan_numbers import regions
    from pe_map_classify import classify
    have = built()
    parts, dropped, raw = intended(have)
    mask, area = Mask(), regions()
    ground = pickle.loads((ROOT/"analysis/regions/sea-floor/survey.pickle").read_bytes())[0]
    height = lambda x, y: (c[-1][0] if (c := ground.get((floor(x/25), floor(y/25)))) else None)
    # town or country: how much road lies around, on the map or in the game
    dense = [defaultdict(float), defaultdict(float)]
    for grid, rows in ((dense[0], (s for f, _, ss in parts if f == "road" for s in ((r["x"], r["y"]) for r in ss))), (dense[1], (s[:2] for f, p, _, _ in have if f == "road" for s in walk([q[:2] for q in p])))):
        for x, y in rows:
            grid[floor(x/125), floor(y/125)] += EVERY
    town_cell = {}

    def town(x, y):
        k = floor(x/125), floor(y/125)
        if k not in town_cell:
            town_cell[k] = max(sum(g.get((k[0]+a, k[1]+b), 0) for a in (-1, 0, 1) for b in (-1, 0, 1)) for g in dense)/9 > 190
        return town_cell[k]
    segs, taken = [], set()
    body = Near(40)
    for n, (fam, p, ss) in enumerate(parts):
        for s in ss:
            body.add(s["x"], s["y"], n)
    kinds, said, stars, _ = classify(parts, town)
    for n, (_, _, ss) in enumerate(parts):
        if ss[0].get("inferred"):
            kinds[n] = "rail"
            said[n].append("Not drawn on the map. Two railway ends face each other here, so a tunnel is taken to join them (your rule).")
        elif ss[0].get("unmapped"):
            said[n].append("Not drawn on the map. The game has this road underground, joining the two ends.")
    guessed = set()
    for _ in range(3):  # a grey line is a tunnel of the line it continues
        for n, (fam, p, ss) in enumerate(parts):
            if kinds[n] is None:
                around = Counter()
                for e in (0, -1):
                    h = heading(p, e)
                    for d, m in body.find(*p[e], 45):
                        if m != n and kinds[m]:
                            around[kinds[m]] += 50-d
                            if any(abs(h[0]*g[0]+h[1]*g[1]) > .9 for g in (heading(parts[m][1], 0), heading(parts[m][1], -1))):
                                around[kinds[m]] += 60
                if around:
                    kinds[n] = around.most_common(1)[0][0]
    for n, k in enumerate(kinds):
        if k is None:
            kinds[n] = "outer road"
            guessed.add(n)
    # joins between lines
    ends = Near(30)
    for n, (_, p, _) in enumerate(parts):
        for e in (0, -1):
            ends.add(*p[e], (n, e))
    for n, (fam, p, ss) in enumerate(parts):
        ln, k = length(p), kinds[n]
        real = [r for r in ss if "kind" in r]
        state = [r.get("state") for r in ss]
        for i, s in enumerate(state):  # a joined gap has the state of what it joins
            if s is None:
                a = next((q for q in state[:i][::-1] if q), None)
                b = next((q for q in state[i:] if q), None)
                ss[i]["state"] = state[i] = a if a == b or not b else b if not a else "missing"
        have_n, blind = state.count("there"), state.count("unknown")
        share = have_n/max(1, len(state)-blind)
        gap, at, run = 0, None, 0
        for i, s in enumerate(state+["there"]):
            run = run+1 if s == "missing" else 0
            if run > gap:
                gap, at = run, i-run//2
        linked = []
        for e in (0, -1):
            q = {(d2, m) for d2, m in body.find(*p[e], 24) if m != n}
            names = []
            for _, m in sorted(q):
                if m not in names:
                    names.append(m)
            linked.append(names[:6])
        note, status = [], None
        old = sum(r["land"] == "old" for r in real) > len(real)/2
        unread = blind > .3*len(state)
        if unread:  # original land, finished by its makers: the map's line is there unless seen otherwise
            share = (have_n+blind)/len(state)
            have_n += blind
            gap = 0
            note.append("Our reader can't open the game model here. Counted as built: the original land here is finished off-road countryside or mountain (confirmed by you).")
        if share >= .9 and gap < 4:
            status = "built"
        elif share <= .1:
            status = "missing"
        else:
            status = "partial"
            note.append(f"{share:.0%} built; longest gap {gap*EVERY} units near {ss[at]['x']:.0f}, {ss[at]['y']:.0f}." if at is not None else f"{share:.0%} built.")
        note += said.get(n, [])
        weak = k == "off-road track" and status in ("missing", "partial") and old
        if weak:
            note.append("Finished original land, but no trail surface was found. Some original trails are plain dirt, so check it before building.")
        if sum(bool(r.get("told")) for r in real) > .1*len(real):
            note.append("Counted as built because San Andreas is complete (your rule). The surface here is plain ground.")
        if any(r.get("dirt") for r in real):
            note.append("The map draws a road; the game has a dirt track.")
        if n in guessed:
            note.append("Joins no other line.")
        if fam == "tunnel" and not ss[0].get("inferred") and not ss[0].get("unmapped"):
            note.append("Drawn grey on the map: a tunnel.")
        m = ss[len(ss)//2]
        if status != "built" and any(BULLWORTH[0] < q["x"] < BULLWORTH[2] and BULLWORTH[1] < q["y"] < BULLWORTH[3] for q in (ss[0], m, ss[-1])):
            note.append("Bullworth: left out by your decision.")
        double = k in TYPES[:3] and sum(r["kind"] == "highway" for r in real) > len(real)/2
        clear = abs(share-.5)*2 if status in ("built", "missing") else .5
        conf = .55+.3*clear+(.1 if ln > 120 else 0)+(.05 if linked[0] or linked[1] else 0)
        if unread or ss[0].get("inferred"):
            conf = .5
        elif k == "off-road track":
            conf -= .35 if weak else .15
        segs.append(dict(id=ident(k, p, taken), type=k, status=status, length=round(ln), built=round(ln*share) if status != "uncertain" else round(ln*have_n/len(state)), double=double, tunnel=fam == "tunnel", conf=round(min(.99, conf), 2),
                         note=note, region=place(m["x"], m["y"]), area=area(m["x"], m["y"]) or "", links=linked, pts=[(round(x), round(y)) for x, y in p],
                         z=[None if (h := height(*q)) is None else round(h) for q in (p[0], (m["x"], m["y"]), p[-1])]))
    count = len(segs)
    for s in segs:  # there, but cut off from the rest of the network
        mates = [m for side in s["links"] for m in side]
        if s["status"] == "built" and mates and all(segs[m]["status"] == "missing" for m in mates):
            s["status"] = "partial"
            s["note"].append("Built, but everything it should join is missing.")
    # built lines: which are on the map, and which are extra
    parallel = Near(30)
    for n, (fam, p, ss) in enumerate(parts):
        for s in ss:
            parallel.add(s["x"], s["y"], (n, fam, s["dx"], s["dy"]))
    for n, k, p in dropped:
        for x, y, dx, dy in walk(p):
            parallel.add(x, y, (None, {"rail": "rail", "road": "road", "tunnel": "road"}.get(k, "track"), dx, dy))
    game_lines = []
    for fam, p, fast, source in have:
        flat = [q[:2] for q in p]
        ss = walk(flat)
        if not ss:
            continue
        hit = []
        for x, y, dx, dy in ss:
            c = [(d, q) for d, q in parallel.find(x, y, 32) if abs(q[2]*dx+q[3]*dy) > .5 and (q[1] == fam or q[1] == "tunnel" or fam != "rail" and q[1] != "rail")]
            hit.append(min(c, key=lambda q: q[0]) if c else None)
        k = "rail" if fam == "rail" else "off-road track" if fam == "track" else "highway" if fast and length(flat) > 300 else "city road" if sum(town(x, y) for x, y, *_ in ss) > len(ss)/2 else "outer road"
        # cut the line where it leaves the map's routes; ignore short interruptions
        on = [h is not None for h in hit]
        on = [sum(on[max(0, i-3):i+4])*2 >= len(on[max(0, i-3):i+4]) for i in range(len(on))]
        cuts, start = [], 0
        for i in range(1, len(on)+1):
            if i == len(on) or on[i] != on[start]:
                cuts.append((start, i, on[start]))
                start = i
        zs = {}
        for a, b, seen in cuts:
            piece = [flat[0]] if a == 0 else [ss[a][:2]]
            lo, hi = (a+.5)*EVERY if a else 0, (b+.5)*EVERY if b < len(on) else 1e9
            s = 0
            for u, v in zip(flat, flat[1:]):
                s += dist(u, v)
                if lo < s < hi:
                    piece.append(v)
            if b < len(on):
                piece.append(ss[b][:2])
            if len(piece) < 2 or length(piece) < 1:
                continue
            ln = length(piece)
            owner = Counter(h[1][0] for h in hit[a:b] if h and h[1][0] is not None)
            level = [q[2] for q in p if q[2] is not None]
            mid = ss[(a+b)//2]
            pts = [(round(x), round(y)) for x, y in simplify(piece, 1.2)]
            if not seen and ln >= 60:
                segs.append(dict(id=ident(k, piece, taken), type=k, status="extra", length=round(ln), built=round(ln), double=False, tunnel=False, conf=.85 if source != "drawn surface, no path" else .6,
                                 note=["In the game, not on the pause map. Source: "+source+"."], region=place(*mid[:2]), area=area(*mid[:2]) or "", links=[[], []], pts=pts, z=[round(level[0]) if level else None, None, round(level[-1]) if level else None]))
            else:
                game_lines.append(dict(type=k, owner=owner.most_common(1)[0][0] if owner else None, pts=pts, source=source))
    return segs, count, game_lines, parts, dropped, raw, kinds, have, stars


def shortfalls(have, segs, report):
    """Unfinished edges and ends of built lines, each tied to its segment. Adds a note to the segment."""
    from common import place
    from complete import unfinished
    found, _ = unfinished(have, report)
    group = lambda t: "rail" if t == "rail" else "track" if t == "off-road track" else "road"
    near = Near(40)
    for n, s in enumerate(segs):
        if s["status"] != "missing":
            for x, y, *_ in walk(s["pts"]):
                near.add(x, y, (n, group(s["type"])))
    out, held = [], defaultdict(list)
    for what, fam, pts, z, ln, sure, text in found:
        votes = Counter()
        for x, y in pts:
            c = [q for q in near.find(x, y, 45) if (q[1][1] == "rail") == (fam == "rail")]
            if c:
                votes[min(c)[1][0]] += 1
        owner = votes.most_common(1)[0][0] if votes else None
        m = pts[len(pts)//2]
        out.append([what, owner, ln, sure, text, round(z), place(*m), [(round(x), round(y)) for x, y in pts]])
        if owner is not None:
            held[owner].append((what, ln))
    for n, v in held.items():
        c = Counter(w for w, _ in v)
        segs[n]["note"].append("Unfinished: "+", ".join(f"{w} ({sum(a for b, a in v if b == w)} long)" if w != "open end" else w for w in c)+".")
    return sorted(out, key=lambda q: -q[2])


# ---- structures and off-road areas ----------------------------------------

def structures(segs, count, parts, kinds, have, stars, report):
    """Bridges, tunnels and interchanges, each with its own ID: on the map, in the game, or both."""
    from common import place
    from complete import structures as measured
    from mapcrop import PX, pixel
    taken, out = set(), []
    wet = lambda x, y: (c := pixel(int((x+24000)*PX), int((24000-y)*PX)))[2] > c[0]+30 and c[2] > 120

    def add(kind, status, type_, pts, long, text, owners, r=0):
        m = pts[len(pts)//2]
        out.append(dict(id=ident(kind, pts, taken), kind=kind, status=status, type=type_, length=round(long), pts=[(round(x), round(y)) for x, y in pts], text=text, owners=owners, r=round(r), region=place(*m)))
    game_ones = {"bridge": [], "tunnel": []}
    kept = Near(40)
    for kind, fam, pts, z, long, clear, bare in sorted(measured(have, report), key=lambda q: -q[4]):
        hits = sum(any(k == kind for _, k in kept.find(x, y, 34)) for x, y in pts)
        if hits > .6*len(pts):  # the other carriageway or track of the same structure
            continue
        for x, y in pts:
            kept.add(x, y, kind)
        game_ones[kind].append(dict(pts=pts, fam=fam, z=z, long=long, clear=clear, bare=bare, used=False))
    index = {k: Near(60) for k in game_ones}
    for k, v in game_ones.items():
        for g in v:
            for x, y in g["pts"]:
                index[k].add(x, y, id(g))
    by_id = {id(g): g for v in game_ones.values() for g in v}
    plan = []
    for n, (fam, p, ss) in enumerate(parts):
        if fam == "tunnel":
            plan.append(("tunnel", n, ss, "not on the map: inferred between two railway ends" if ss[0].get("inferred") else "not on the map: the game has it" if ss[0].get("unmapped") else ""))
            continue
        if kinds[n] == "airport runway":
            continue
        run = []
        for s in ss+[None]:
            over = bool(s) and all(wet(s["x"]-s["dy"]*o, s["y"]+s["dx"]*o) for o in (22, -22))
            if s and (over or s.get("bridge") or s.get("filled")):
                run.append((s, over))
                continue
            if len(run) >= 2:
                plan.append(("bridge", n, [q for q, _ in run], "over water" if sum(o for _, o in run)*2 > len(run) else "over land"))
            run = []
    drawn = Near(40)
    for kind, n, ss, text in sorted(plan, key=lambda q: -len(q[2])):
        pts = [(s["x"], s["y"]) for s in ss]
        if sum(any(k == kind for _, k in drawn.find(x, y, 34)) for x, y in pts) > .6*len(pts):
            continue
        for x, y in pts:
            drawn.add(x, y, kind)
        there = sum(s["state"] == "there" for s in ss)/len(ss)
        mates = {g for x, y in pts for _, g in index[kind].find(x, y, 45)}
        bare = 0
        note = [text] if text else []
        for g in (by_id[m] for m in mates):
            g["used"] = True
            bare += g["bare"]
        if mates:
            g = max((by_id[m] for m in mates), key=lambda q: q["long"])
            note.append(f"in the game {g['long']} long"+(f", {g['clear']:.0f} above what lies below" if g["clear"] and kind == "bridge" else ""))
        status = "missing" if there < .1 else "partial" if there < .9 else "built"
        if status == "built" and kind == "bridge" and bare >= 50:
            status = "partial"
            note.append(f"side missing for {bare}")
        if status == "built" and not mates:
            note.append("a surface is there, but it was not measured as a "+kind)
        add(kind, status, kinds[n], pts if len(pts) > 1 else [pts[0]]*2, len(ss)*EVERY, "; ".join(note), [n])
    near = Near(40)
    for n, (_, _, ss) in enumerate(parts):
        for s in ss:
            near.add(s["x"], s["y"], n)
    for kind, v in game_ones.items():
        for g in v:
            if g["used"] or g["long"] < (75 if kind == "bridge" else 100):  # short unmarked ones are often steps and overhangs
                continue
            votes = Counter(n for x, y in g["pts"] for _, n in near.find(x, y, 25) if (kinds[n] == "rail") == (g["fam"] == "rail"))
            own = [votes.most_common(1)[0][0]] if votes else []
            t = kinds[own[0]] if own else {"rail": "rail", "track": "off-road track", "highway": "highway"}.get(g["fam"], "outer road")
            note = "in the game, not marked on the pause map"+(f"; {g['clear']:.0f} above what lies below" if g["clear"] and kind == "bridge" else "")
            bad = kind == "bridge" and g["bare"] >= 50
            add(kind, "partial" if bad else "built", t, g["pts"], g["long"], note+(f"; side missing for {g['bare']}" if bad else ""), own)
    for q in stars:
        ls = sorted(q["lines"], key=lambda n: -segs[n]["length"])
        all_, done = sum(segs[n]["length"] for n in ls), sum(segs[n]["built"] for n in ls)
        status = "built" if done >= .9*all_ else "missing" if done <= .1*all_ else "partial"
        add("interchange", status, "highway interchange", [(q["x"], q["y"])]*2, all_, f"{len(ls)} pieces, {q['ramps']} curved ramps, about {2*q['r']:.0f} across, {done/max(1, all_):.0%} built", ls, q["r"])
    return sorted(out, key=lambda w: (w["kind"], -w["length"]))


def grounds():
    """Off-road areas: the brown patches of the pause map, with what the game has there."""
    from common import place
    from patches import patches
    from plan_numbers import regions
    from trails import in_sa, trails
    ground, area, taken, out = trails()[1], regions(), set(), []
    for n, p in enumerate(patches()):
        found, bare = ground.get(n, (0, 0))
        x, y = p["at"]
        note = []
        if in_sa(x, y):
            status = "built"
            if bare < .5*found:
                note.append("Counted as built because San Andreas is complete (your rule).")
        elif found < .5*len(p["points"]):
            status = "missing"
            note.append("Lies on terrain we built; no off-road ground has been made here.")
        elif bare >= .5*found:
            status = "built"
        else:
            status = "missing"
            note.append("Original land with grass or paving here, no bare ground.")
        band = p["long"] > 5*p["width"]
        loops = [[(round(a), round(b)) for a, b in simplify(q, 3)] for q in p["loops"]]
        out.append([ident("area", [(x, y)]*2, taken), STATUS.index(status), "wide dirt band" if band else "dirt patch", p["area"], round(p["width"]), place(x, y), area(x, y) or "", [round(x), round(y)], [q for q in loops if len(q) > 3], note])
    return out


# ---- icons ----------------------------------------------------------------

def icons(segs, count, parts, kinds, works, areas):
    """Places worth a symbol: [kind, x, y, built?, status, text]."""
    from common import load
    out = []
    body = Near(20)
    for n, (_, _, ss) in enumerate(parts):
        for s in ss:
            body.add(s["x"], s["y"], (n, s["state"], s["dx"], s["dy"]))

    def there(x, y, reach=40):
        s = [q[1] for _, q in body.find(x, y, reach)]
        return s.count("there")*2 > len(s) if s else False

    def once(rows, reach):
        kept, grid = [], Near(reach)
        for r in rows:
            if not grid.find(r[0], r[1], reach):
                grid.add(r[0], r[1], 1)
                kept.append(r)
        return kept
    ends = Near(20)
    for n, (_, p, _) in enumerate(parts):
        for e in (0, -1):
            ends.add(*p[e], (n, e))
    forks, dead = [], []
    for n, (fam, p, _) in enumerate(parts):
        for e in (0, -1):
            x, y = p[e]
            mates = {q for _, q in ends.find(x, y, 12)}
            through = {q[0] for d, q in body.find(x, y, 20) if q[0] != n and all(q[0] != m[0] for m in mates)}
            arms = len(mates)+2*len(through)
            if fam == "rail":
                if arms == 1 and not through:
                    dead.append((x, y, n))
            elif arms >= 3:
                forks.append((x, y, arms))
            elif arms == 1:
                dead.append((x, y, n))
    for x, y, arms in once(forks, 26):
        out.append(["intersection", x, y, there(x, y), f"{min(arms, 6)} arms"])
    dirt = Near(40)
    for a in areas:
        for q in a[8]:
            for x, y, *_ in walk([*q, q[0]], 12):
                dirt.add(x, y, 1)
    for x, y, n in once(dead, 26):
        if dirt.find(x, y, 34):  # it runs out into an off-road area
            continue
        if segs[n]["status"] != "uncertain" and segs[n]["length"] > 60:
            out.append(["dead end", x, y, there(x, y, 30), segs[n]["id"]])
    for w in works:
        x, y = w["pts"][len(w["pts"])//2]
        out.append([w["kind"], x, y, w["status"] != "missing", w["id"]])
    # ramps: short roads that leave a highway at a flat angle
    fast = Near(30)
    for n, (_, _, ss) in enumerate(parts):
        if kinds[n] in TYPES[:2]:
            for s in ss:
                fast.add(s["x"], s["y"], (s["dx"], s["dy"]))
    for n, (fam, p, ss) in enumerate(parts):
        if fam == "road" and kinds[n] not in TYPES[:3] and 50 < segs[n]["length"] < 520 and segs[n]["status"] != "uncertain":
            flat = 0
            for e in (0, -1):
                h, c = heading(p, e), fast.find(*p[e], 22)
                flat += bool(c) and max(abs(h[0]*g[0]+h[1]*g[1]) for _, g in c) > .75
            if flat:
                m = ss[len(ss)//2]
                out.append(["ramp", m["x"], m["y"], segs[n]["status"] == "built", segs[n]["id"]])
    # stations are not drawn on the pause map, so only the game's own are known
    stops = [(s[0], s[1], True, f"{name}, {s[4]}") for name, v in load("rail_stats.json")["lines"].items() if name != "tracksbw.dat" for s in v["stations"]]
    out += [["station", *s] for s in once(stops, 60)]
    # rail and road crossings
    cross = []
    rails = Near(20)
    for n, (fam, p, _) in enumerate(parts):
        if fam == "rail":
            for x, y, dx, dy in walk(p, 6):
                rails.add(x, y, (n, dx, dy))
    for n, (fam, p, ss) in enumerate(parts):
        if fam in ("road", "track"):
            for s in ss:
                c = rails.find(s["x"], s["y"], 9)
                if c:
                    _, (m, dx, dy) = min(c, key=lambda q: q[0])
                    if abs(dx*s["dx"]+dy*s["dy"]) < .92:
                        over = s.get("bridge") or s.get("filled")
                        cross.append((s["x"], s["y"], there(s["x"], s["y"], 26), f"{segs[n]['id']} and {segs[m]['id']}"+(", on two levels" if over else ", same level or unmarked")))
    c = load("rail_stats.json")["crossings"]
    cross += [(q[1], q[2], True, f"in the game: {t}, {q[3]}") for key, t in (("level", "level crossing"), ("road_over", "road above rail"), ("road_under", "road below rail")) for q in c[key]]
    out += [["rail crossing", *q] for q in once(cross, 40)]
    from common import place
    return [[k, round(x), round(y), int(bool(b)), text, place(x, y)] for k, x, y, b, text in out]


# ---- files for the viewer -------------------------------------------------

LEVELS = ((1500, 0, 0), (6000, 9, 0), (60000, 40, 90))  # cell size, tolerance, shortest line shown


def put(name, value):
    path = STORE/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode(), 6, mtime=0))


def summary(segs):
    """Built and missing length per type and region. A highway drawn as two lines counts once."""
    rows = defaultdict(lambda: [0, 0, 0, 0, 0])  # built, missing, extra, uncertain, segments
    for s in segs:
        f = .5 if s["double"] else 1
        for key in ((s["type"], ""), (s["type"], s["region"]), ("", s["region"]), ("", "")):
            r = rows[key]
            r[4] += 1
            if s["status"] == "extra":
                r[2] += s["length"]*f
            elif s["status"] == "uncertain":
                r[3] += s["length"]*f
            else:
                r[0] += s["built"]*f
                r[1] += (s["length"]-s["built"])*f
    return [[*k, *(round(v) for v in r)] for k, r in sorted(rows.items())]


def write(segs, count, game_lines, marks, uncovered, faults, works, areas):
    for old in (STORE/"cells").glob("*.json.gz"):
        old.unlink()
    rows = [("s", n, TYPES.index(s["type"]), STATUS.index(s["status"]), int(s["tunnel"]), s["pts"]) for n, s in enumerate(segs)]
    # an extra line is itself the built line; the others show the game's own geometry
    rows += [("g", g["owner"] if g["owner"] is not None else -1, TYPES.index(g["type"]), 0, 0, g["pts"]) for g in game_lines]
    for z, (size, tol, least) in enumerate(LEVELS):
        cells = defaultdict(list)
        for uid, (layer, n, t, st, tun, pts) in enumerate(rows):
            if least and length(pts) < least:
                continue
            p = simplify(pts, tol) if tol and len(pts) > 2 else pts
            flat = [c for q in p for c in q]
            where = {(floor(x/size), floor(y/size)) for x, y in p} | {(floor(x/size), floor(y/size)) for x, y, *_ in walk(p, size/4)}
            for k in where:
                cells[k].append([uid, layer, n, t, st, tun, flat])
        for (i, j), c in cells.items():
            put(f"cells/{z}_{i}_{j}.json.gz", c)
    put("segments.json.gz", [[s["id"], TYPES.index(s["type"]), STATUS.index(s["status"]), s["length"], s["built"], s["conf"], s["region"], s["area"], int(s["double"]), int(s["tunnel"]),
                              [[segs[m]["id"] for m in side] for side in s["links"]], [s["pts"][0], s["pts"][len(s["pts"])//2], s["pts"][-1]], s["z"], s["note"]] for s in segs])
    put("icons.json.gz", marks)
    put("uncovered.json.gz", uncovered)
    put("unfinished.json.gz", faults)
    put("areas.json.gz", areas)
    put("structures.json.gz", [[w["id"], w["kind"], STATUS.index(w["status"]), TYPES.index(w["type"]), w["length"], w["region"], w["text"], w["owners"], w["r"], w["pts"]] for w in works])
    boxes = defaultdict(lambda: [1e9, 1e9, -1e9, -1e9])
    for s in segs:
        for key in (s["region"], s["area"]):
            if key:
                b = boxes[key]
                for x, y in s["pts"]:
                    b[:] = min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y)
    cfg = json.loads((ROOT/"config/regions.json").read_text("utf-8"))
    put("meta.json.gz", dict(version=int(time.time()), types=TYPES, statuses=STATUS, levels=[a[0] for a in LEVELS], area=game.AREA,
                             regions=sorted({s["region"] for s in segs}), areas={a: cfg.get(a, {}).get("title", a) for a in sorted({s["area"] for s in segs} - {""})}, boxes=boxes, summary=summary(segs),
                             counts=Counter(m[0] for m in marks)))


def why_dropped(dropped, raw):
    """Raw map lines that became no segment, with the reason."""
    from missing import TITLE
    out = []
    for n, k, p in dropped:
        ln = length(p)
        x, y = p[len(p)//2]
        if TITLE[0] < x < TITLE[2] and TITLE[1] < y < TITLE[3]:
            why = "printed map title"
        else:
            why = "grey edge of a building" if k == "tunnel" else "loose road-coloured mark" if k in ("road", "rail") else "part of an off-road area, or a thin brown or pale mark"
        out.append([k, why, round(ln), [(round(a), round(b)) for a, b in simplify(p, 3)]])
    return out


def key_of(paths):
    return sha1("|".join(f"{p.name}{p.stat().st_size}{p.stat().st_mtime_ns}" if p.exists() else p.name for p in paths).encode()).hexdigest()


def build(everything=False, report=print):
    start = time.time()
    if everything:
        for name in ("map_lines", "map_samples", "missing", "under", "patches", "trails"):
            (CACHE/f"{name}.pickle").unlink(missing_ok=True)
        (STORE/"state.json").unlink(missing_ok=True)
    STORE.mkdir(parents=True, exist_ok=True)
    drawn = game.build(report)

    def pictures():  # the map itself, from all the data
        import pe_latest_map
        import pe_map_tiles
        import pe_finished_map
        import pe_sea_border
        if pe_latest_map.build(report) or not pe_sea_border.OUT.exists():
            pe_sea_border.build(report)
        pe_map_tiles.build(report)
        pe_finished_map.build(report)
    from pe_map_things import build as things
    things(report)
    here = ROOT/"tools"
    ours = [here/n for n in ("pe_map_build.py", "pe_map_classify.py", "pe_map_game.py")]+[here/"road-survey"/n for n in ("trace_map.py", "compare_map.py", "missing.py", "under_missing.py", "patches.py", "trails.py", "mapcrop.py", "classes.py", "common.py", "complete.py", "sections.py")]
    inputs = [ROOT/"analysis/project_eagle_world.sqlite", ROOT/"analysis/map_correction/tiles.pickle", ROOT/"game/S&S/Cdimages/default/paths.img", ROOT/"config/regions.json", STORE/"game.json", ROOT/"analysis/regions/sea-floor/survey.pickle", *sorted((ROOT/"game/data/Paths").glob("tracks*.dat"))]
    key = key_of(inputs+ours)
    state = json.loads((STORE/"state.json").read_text()) if (STORE/"state.json").exists() else {}
    if state.get("key") == key and (STORE/"meta.json.gz").exists():
        pictures()
        report(f"nothing else changed ({time.time()-start:.0f} s)")
        return False
    report("matching the map with the game")
    survey, late = here/"road-survey", False
    for name, script in (("map_lines", "trace_map"), ("map_samples", "compare_map"), ("missing", "missing"), ("under", "under_missing"), ("patches", "patches"), ("trails", "trails")):
        kept = CACHE/f"{name}.pickle"  # each step uses the one before it
        late = late or kept.exists() and kept.stat().st_mtime < (survey/f"{script}.py").stat().st_mtime
        if late:
            kept.unlink(missing_ok=True)
    segs, count, lines_, parts, dropped, raw, kinds, have, stars = assemble()
    faults = shortfalls(have, segs, report)
    works = structures(segs, count, parts, kinds, have, stars, report)
    areas = grounds()
    marks = icons(segs, count, parts, kinds, works, areas)
    write(segs, count, lines_, marks, why_dropped(dropped, raw), faults, works, areas)
    (STORE/"state.json").write_text(json.dumps(dict(key=key, tiles=len(drawn))))
    pictures()
    report(f"{len(segs)} segments, {len(marks)} icons in {time.time()-start:.0f} s")
    return True


if __name__ == "__main__":
    build("--all" in sys.argv)
