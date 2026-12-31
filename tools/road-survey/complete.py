"""How complete the built roads and railways are, measured in the game as installed.

Cuts a section across every built line each 25 units and looks at what lies beside, under and beyond it.
The standard is a road well inside a finished original city: beside it the ground carries on, or a wall, parapet or
bridge side closes the edge. A side that simply stops in the air is rare there, so elsewhere it means unfinished work.
Cracks and missing undersides were tried too, but finished cities have just as many.
Writes cache/complete.pickle: one record per sample and one per free line end.
"""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha1
from math import dist, floor, hypot
from multiprocessing import Pool
import json
import pickle
import sys

from classes import kind, tally
from common import CACHE, CITIES, ROOT, World, cached, fmt, network, place
from sections import interp, trace
sys.path.insert(0, str(ROOT/"tools"))
import pe_map_game as game  # noqa: E402

EVERY, REACH, VERSION = 25, 40, 4


class Installed(World):
    """Original geometry plus the project's own releases."""
    def __init__(self, box, extras, **more):
        super().__init__(box, **more)
        x, y, u, v = box
        for n, (name, pos, quat, path, off, size, _) in enumerate(extras):
            faces = game.model(path, off, size)
            if not faces:
                continue
            pid, memo, turn = -1-n, {}, fmt.instance_rotation(quat, 0)
            self.names[pid] = (name, "installed", *pos)

            def world(p):
                if p not in memo:
                    memo[p] = tuple(fmt.transform(p, pos, turn))
                return memo[p]
            for f in faces:
                p, q, r = map(world, f[:3])
                x0, x1, y0, y1 = min(p[0], q[0], r[0]), max(p[0], q[0], r[0]), min(p[1], q[1], r[1]), max(p[1], q[1], r[1])
                if x1 < x or x0 > u or y1 < y or y0 > v:
                    continue
                row = (p, q, r, f[3], pid)
                for i in range(floor(max(x0, x)/self.size), floor(min(x1, u)/self.size)+1):
                    for j in range(floor(max(y0, y)/self.size), floor(min(y1, v)/self.size)+1):
                        self.cells[i, j].append(row)


def touches(pieces, t, z):
    """Whether some other face carries on from a surface's end: a wall, parapet, bridge side or underside."""
    for a, za, b, zb, _, _, up in pieces:
        steep = abs(zb-za) > 1.5*abs(b-a)
        if not steep and up:
            continue
        if a-.8 <= t <= b+.8 and min(za, zb)-.8 <= z <= max(za, zb)+.8 and max(abs(zb-za), b-a) > .15:
            return True
    return False


def settle(end, runs):
    """trace() says "reach" also where nothing at all lies beyond the last surface; that is a void."""
    return ("void", None) if end == "reach" and abs(runs[-1][4]) < REACH-3 else end


def look(pieces, z, k, blind):
    """What closes each side of the road. Returns None where no surface carries the line."""
    t = trace(pieces, z, REACH)
    if not t:
        return None
    z0, sides, ends = t
    out = []
    for sign, runs, end in zip((-1, 1), sides, ends):
        if not runs:
            return None
        end = settle(end, runs)
        edge = 0.
        for n, r in enumerate(runs):
            if k(r[0]) in ("road", "track", "rail", "shadow") and abs(r[2])-edge < 1.5:
                edge = abs(r[4])
            else:
                break
        far, zf = abs(runs[-1][4]), runs[-1][5]
        what, depth = "ground", 0
        if end == "reach":
            pass
        elif end[0] == "rise":
            what = "wall"
        else:
            depth = end[1]
            what = "closed" if touches(pieces, runs[-1][4], zf) else "bare"
        resume = None  # how far on, and how much higher, the next surface at road height begins
        if what == "bare":
            for a, za, b, zb, _, _, up in pieces:
                on = min(a*sign, b*sign)-far
                near = za if a*sign < b*sign else zb
                if up and .2 < on < 14 and abs(near-zf) < 4 and (resume is None or on < resume):
                    resume = round(on, 1)
        out.append((what, round(edge, 1), round(far, 1), depth, resume, blind(sign*(far+2))))
    return round(z0, 2), out


def work(job):
    (i, j), points, tips, extras, votes = job
    box = i*500-60, j*500-60, i*500+560, j*500+560
    world = Installed(box, extras)
    k = lru_cache(None)(lambda t: kind(t, votes))
    failed = [r for r in game.index(ROOT).execute("select s.minx,s.miny,s.maxx,s.maxy from placement_spatial s where s.id in (%s)" % ",".join(str(f[0]) for f in world.failed))] if world.failed else []
    hidden = lambda x, y: any(a <= x <= c and b <= y <= d for a, b, c, d in failed)

    def height(x, y, z):
        hits = [h for h in world.at(x, y) if h[3] > 0]
        if z is None:
            hits = [h for h in hits if k(h[1]) in ("road", "track", "rail")]
            return max((h[0] for h in hits), default=None)
        return z
    solid = []

    def open_too(x, y, z, dx, dy, side, far):
        """Whether the collision surface stops as well."""
        if not solid:
            solid.append(World(box, collision=True))
        if not any(abs(h[0]-z) < 1 for h in solid[0].at(x, y)):
            return None  # no collision under the road itself, so it can't tell
        spots = [solid[0].at(x-dy*side*(far+o), y+dx*side*(far+o)) for o in (1, 2.5, 4)]
        return sum(any(abs(h[0]-z) < 2.5 for h in s) for s in spots) < 2
    rows, ends = [], []
    for line, n, x, y, z, dx, dy in points:
        z = height(x, y, z)
        if z is None:
            continue
        pieces = world.cut(x, y, -dy, dx, REACH+2)
        r = look(pieces, z, k, lambda t: hidden(x-dy*t, y+dx*t))
        if not r:
            rows.append((line, n, x, y, z, dx, dy, None, None, False))
            continue
        z0, sides = r
        sides = [(*q, open_too(x, y, z0, dx, dy, s, q[2]) if q[0] == "bare" else None) for s, q in zip((-1, 1), sides)]
        below = [z0-h[0] for h in world.at(x, y) if h[3] > 0 and z0-h[0] > 2.5]
        roof = any(3 < h[0]-z0 < 16 for h in world.at(x, y))
        rows.append((line, n, x, y, z0, dx, dy, sides, round(min(below), 1) if below else None, roof))
    for line, e, x, y, z, dx, dy in tips:  # does anything carry on beyond the end of a line?
        z = height(x, y, z)
        t = trace(world.cut(x, y, dx, dy, REACH+2), z, REACH) if z is not None else None
        if t and t[1][1]:
            runs, end = t[1][1], settle(t[2][1], t[1][1])
            far = abs(runs[-1][4])
            what = "goes on" if end == "reach" or end[0] == "rise" else "stops"
            ends.append((line, e, round(x), round(y), round(t[0], 1), what, round(far, 1), None if end == "reach" else end[1], hidden(x+dx*(far+2), y+dy*(far+2)),
                         touches(world.cut(x, y, dx, dy, REACH+2), runs[-1][4], runs[-1][5])))
    return (i, j), rows, ends


def measure(lines, report=print):
    """lines: [(family, points with height or None)]. Only tiles whose content changed are measured again."""
    extras, _ = game.installed()
    votes = {a: b for a, b in tally(cached("sections.pickle", None)[0]).items() if b > 900}
    share = defaultdict(int)
    for _, p, *_ in lines:
        for q in (p[0], p[-1]):
            share[round(q[0]), round(q[1])] += 1
    points, tips = defaultdict(list), defaultdict(list)
    for n, (fam, p, *_) in enumerate(lines):
        at, left, m = 0., EVERY/2, 0
        for a, b in zip(p, p[1:]):
            ln = hypot(b[0]-a[0], b[1]-a[1])
            while ln and left <= ln:
                f = left/ln
                z = None if a[2] is None or b[2] is None else a[2]+(b[2]-a[2])*f
                x, y = a[0]+(b[0]-a[0])*f, a[1]+(b[1]-a[1])*f
                points[floor(x/500), floor(y/500)].append((n, m, x, y, z, (b[0]-a[0])/ln, (b[1]-a[1])/ln))
                left += EVERY
                m += 1
            left -= ln
        for e, q in ((0, p), (1, p[::-1])):
            if share[round(q[0][0]), round(q[0][1])] == 1:
                far = next((s for s in q[1:] if dist(s[:2], q[0][:2]) > 15), q[-1])
                ln = dist(far[:2], q[0][:2])
                if ln:
                    x, y, z = q[0]
                    tips[floor(x/500), floor(y/500)].append((n, e, x, y, z, (x-far[0])/ln, (y-far[1])/ln))
    path = CACHE/"complete.pickle"
    old = pickle.loads(path.read_bytes()) if path.exists() else {}
    jobs, new = [], {}
    for t in sorted(set(points) | set(tips)):
        near = {repr(q): q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in extras.get((t[0]+a, t[1]+b), ())}
        shape = lambda rows: [r[2:] for r in rows]  # the line numbers may change; the places matter
        key = sha1(repr((VERSION, sorted(near), shape(points[t]), shape(tips[t]))).encode()).hexdigest()
        ids = [r[:2] for r in points[t]], [r[:2] for r in tips[t]]
        if t in old and old[t][0] == key and old[t][1] == ids:
            new[t] = old[t]
        else:
            jobs.append((t, points[t], tips[t], [near[q] for q in sorted(near)], votes))
            new[t] = [key, ids, None, None]
    if jobs:
        report(f"checking how complete the built lines are: {len(jobs)} tiles")
        jobs.sort(key=lambda q: -len(q[1]))
        with Pool(13) as pool:
            for t, rows, ends in pool.imap_unordered(work, jobs):
                new[t][2:] = rows, ends
        path.write_bytes(pickle.dumps(new, 4))
    return [r for v in new.values() for r in v[2]], [r for v in new.values() for r in v[3]]


KINDS = ["open slit", "no bank", "bare bridge side", "nothing beside", "open end"]


def unfinished(lines, report=print):
    """Places that fall short of the standard, and how often finished cities do so.

    Returns [(kind, family, points along the open edge, height, length, confirmed, text)] and {(family, inner?): [samples, open]}.
    """
    rows, ends = measure(lines, report)
    by = defaultdict(dict)
    for r in rows:
        by[r[0]][r[1]] = r
    found, rate = [], defaultdict(lambda: [0, 0])
    for n, q in sorted(by.items()):
        fam = "highway" if lines[n][2] else lines[n][0]
        for s, sign in ((0, -1), (1, 1)):
            run = []
            for m in range(max(q)+2):
                r = q.get(m)
                side = r[7][s] if r and r[7] else None
                if side:
                    rate[fam, bool(inner(r[2], r[3]))][0] += 1
                # wide ground beyond the road that ends somewhere else is not the road's edge
                if side and side[0] == "bare" and not side[5] and side[2]-side[1] <= 14 and (r[4] > -15 or fam == "rail"):
                    run.append(r)
                    continue
                if len(run) >= 2:
                    votes = defaultdict(int)
                    for r2 in run:
                        _, _, _, depth, resume, _, _ = r2[7][s]
                        both = r2[7][1-s][0] in ("bare", "closed")
                        votes["open slit" if resume is not None else "bare bridge side" if both and r2[8] else "no bank" if depth is not None and depth < 200 else "nothing beside"] += 1
                        rate[fam, bool(inner(r2[2], r2[3]))][1] += 1
                    what = max(votes, key=votes.get)
                    deep = sorted(d for r2 in run if (d := r2[7][s][3]) is not None and d < 200)
                    wide = sorted(w for r2 in run if (w := r2[7][s][4]) is not None)
                    text = f"slit about {wide[len(wide)//2]:.0f} wide" if what == "open slit" else f"drop of about {deep[len(deep)//2]:.0f}" if deep else "no ground found below"
                    pts = [(r2[2]-r2[6]*sign*r2[7][s][2], r2[3]+r2[5]*sign*r2[7][s][2]) for r2 in run]
                    sure = [r2[7][s][6] for r2 in run if r2[7][s][6] is not None]
                    found.append((what, fam, pts, run[len(run)//2][4], len(run)*EVERY, None if not sure else sum(sure)*2 > len(sure), text))
                run = []
    spots = defaultdict(list)
    for r in rows:
        spots[floor(r[2]/40), floor(r[3]/40)].append((r[0], r[2], r[3], r[4]))
    for n, e, x, y, z, what, far, depth, blind, closed in ends:
        # another line close by at the same height: the path was only split there
        if any(m != n and hypot(a-x, b-y) < 40 and abs(h-z) < 4 for i in (-1, 0, 1) for j in (-1, 0, 1) for m, a, b, h in spots.get((floor(x/40)+i, floor(y/40)+j), ())):
            continue
        if what == "stops" and not closed and not blind and z > -15 and (depth is None or depth > 1):
            found.append(("open end", "highway" if lines[n][2] else lines[n][0], [(x, y)], z, 0, None, f"drop of about {depth:.0f}" if depth is not None and depth < 200 else "no ground found beyond"))
    return found, {k: v for k, v in rate.items()}


def structures(lines, report=print):
    """Bridges and tunnels measured along the built lines: [(kind, family, points, height, length, clear height below, open sides)]."""
    by = defaultdict(dict)
    for r in measure(lines, report)[0]:
        by[r[0]][r[1]] = r
    out = []
    for n, q in sorted(by.items()):
        fam = "highway" if lines[n][2] else lines[n][0]

        def test(r):
            if not r or not r[7]:
                return None
            a, b = (s[0] for s in r[7])
            if r[9] and a in ("wall", "closed") and b in ("wall", "closed"):
                return "tunnel"
            # a deck: both sides end near the road, with something well below or nothing at all
            if a in ("closed", "bare", "wall") and b in ("closed", "bare", "wall") and (r[8] and r[8] > 3.5) and all(s[2]-s[1] < 14 for s in r[7]) and "wall" not in (a, b):
                return "bridge"
            return None
        kinds = {m: test(q.get(m)) for m in range(max(q)+1)}
        run, last = [], None
        for m in range(max(q)+3):
            k = kinds.get(m)
            if k is None and last and (kinds.get(m+1) == last):  # one odd sample inside a run
                k = last
            if k != last:
                if last and len(run) >= (2 if last == "bridge" else 3):
                    down = sorted(r[8] for r in run if r[8])
                    out.append((last, fam, [r[2:4] for r in run], run[len(run)//2][4], len(run)*EVERY, down[len(down)//2] if down else None, sum(any(s[0] == "bare" for s in r[7] or ()) for r in run)*EVERY))
                run, last = [], k
            if k and q.get(m):
                run.append(q[m])
    return out


def inner(x, y):
    """The finished city a place lies well inside of, or None."""
    p = place(x, y)
    return p if p in CITIES and all(place(x+a, y+b) == p for a in (-250, 0, 250) for b in (-250, 0, 250)) else None


if __name__ == "__main__":
    import time
    sys.path.insert(0, str(ROOT/"tools"))
    from pe_map_build import built
    start = time.time()
    lines = cached("built_lines.pickle", built)
    found, rate = unfinished(lines)
    print(len(lines), "lines,", len(found), "unfinished places in", round(time.time()-start), "s")
    for k in KINDS:
        some = [f for f in found if f[0] == k]
        print(f"  {k:18}{len(some):5} places {sum(f[4] for f in some)/1000:6.1f} km, collision agrees {sum(f[5] is True for f in some)}, disagrees {sum(f[5] is False for f in some)}")
    for k, (n, bad) in sorted(rate.items()):
        print(f"  {k[0]:8} {'inner city' if k[1] else 'elsewhere ':10} {100*bad/n:.2f}% of sides open")
