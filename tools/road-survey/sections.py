"""Cut a cross-section through every original traffic link and store its profile.

Each record: centre, grade, lanes and runs outwards on both sides. A run is one texture: (texture, placement, t0, z0, t1, z1).
Negative t is left of the direction of travel. Writes data/road-network/cache/sections.pickle.
"""
from collections import defaultdict
from math import floor, hypot
from multiprocessing import Pool
import sys

from common import World, cached, is_held, network

TILE, REACH = 500, 60


def interp(p, t):
    return p[1] if p[2]-p[0] < 1e-9 else p[1]+(p[3]-p[1])*(t-p[0])/(p[2]-p[0])


def trace(pieces, z, reach=REACH, step=.8, slope=1.6):
    """Follow the surface from the centre outwards. Returns runs, and for each side why it stopped."""
    flat = [p for p in pieces if p[6] and p[2]-p[0] > .004]
    cuts = sorted({round(min(max(v, -reach), reach), 3) for p in flat for v in (p[0], p[2])} | {0.})
    spans = [(a, b) for a, b in zip(cuts, cuts[1:]) if b-a > .015]
    begin = [p for p in flat if p[0]-.02 <= 0 <= p[2]+.02 and abs(interp(p, 0)-z) < 2.5]
    if not begin:
        return None
    z0 = max((interp(p, 0) for p in begin), key=lambda v: (-round(abs(v-z), 1), v))
    sides, ends = [], []
    for sign in (-1, 1):
        todo = [s for s in spans if s[0] >= -.001] if sign > 0 else [s for s in reversed(spans) if s[1] <= .001]
        now, at, runs, end, hole = z0, 0., [], "reach", 0.
        for a, b in todo:
            m, near = (a+b)/2, a if sign > 0 else b
            far = b if sign > 0 else a
            best = None
            for p in flat:
                if p[0]-.001 <= m <= p[2]+.001:
                    zn = interp(p, near)
                    d = abs(zn-now)
                    if d <= step+slope*abs(near-at):
                        # On equal height prefer the piece already followed.
                        key = (round(d, 1), 0 if runs and runs[-1][1] == p[5] and runs[-1][0] == p[4] else 1, -zn)
                        if best is None or key < best[0]:
                            best = (key, p, zn, interp(p, far))
            if best is None:
                hole = abs(far-at)
                if hole > 3:
                    under = [interp(p, m) for p in flat if p[0] <= m <= p[2] and interp(p, m) < now]
                    over = [interp(p, m) for p in flat if p[0] <= m <= p[2] and interp(p, m) >= now]
                    end = ("drop", round(now-max(under), 2)) if under else ("rise", round(min(over)-now, 2)) if over else ("void", None)
                    break
                continue
            _, p, zn, zf = best
            if runs and runs[-1][0] == p[4] and runs[-1][1] == p[5] and abs(runs[-1][5]-zn) < .05 and abs(runs[-1][4]-near) < .05 \
                    and abs((zf-zn)/(far-near)-runs[-1][6]) < .03:
                r = runs[-1]
                runs[-1] = (*r[:4], far, zf, (zf-r[3])/(far-r[2]))
            else:
                runs.append((p[4], p[5], near, zn, far, zf, (zf-zn)/(far-near)))
            now, at = zf, far
        sides.append([tuple(v if isinstance(v, (str, int)) else round(v, 3) for v in r[:6]) for r in runs])
        ends.append(end)
    return z0, sides, ends


def section(world, x, y, z, dx, dy, reach=REACH):
    """Profile across direction (dx, dy). Offsets grow to the right of travel."""
    pieces = [p for p in world.cut(x, y, dy, -dx, reach) if abs(p[1]-z) < 45]
    got = trace(pieces, z, reach)
    if not got:
        return None
    z0, sides, ends = got
    col = world.at(x, y)
    below = sorted({round(z0-h[0], 2) for h in col if h[0] < z0-.25 and h[3] > 0})[:4]
    above = sorted({round(h[0]-z0, 2) for h in col if h[0] > z0+2.5})[:4]
    return dict(z=round(z0, 3), left=sides[0], right=sides[1], ends=ends, below=below, above=above)


def tile_work(job):
    (i, j), rows = job
    m = REACH+5
    world = World((i*TILE-m, j*TILE-m, (i+1)*TILE+m, (j+1)*TILE+m))
    out = []
    for a, b, x, y, z, dx, dy, length, rise in rows:
        s = section(world, x, y, z, dx, dy)
        rec = dict(a=a, b=b, x=x, y=y, dx=round(dx, 4), dy=round(dy, 4), length=length, rise=rise)
        if s:
            rec.update(s)
        out.append(rec)
    used = {r[1] for rec in out if "left" in rec for r in rec["left"]+rec["right"]}
    return out, {k: world.names[k] for k in used}, world.failed


def make():
    nodes, links = network()
    jobs = defaultdict(list)
    for a, row in links.items():
        n = nodes[a]
        if n[0] != "car":
            continue
        for b, *_ in row:
            if b not in nodes or b == a or (b < a and any(q[0] == a for q in links.get(b, ()))):
                continue
            o = nodes[b]
            length = hypot(o[1]-n[1], o[2]-n[2])
            if o[0] != "car" or not 3 < length < 400:
                continue
            x, y, z = ((p+q)/2 for p, q in zip(n[1:4], o[1:4]))
            if is_held(x, y):
                continue
            jobs[floor(x/TILE), floor(y/TILE)].append((a, b, x, y, z, (o[1]-n[1])/length, (o[2]-n[2])/length, round(length, 2), round(o[3]-n[3], 2)))
    out, names, failed = [], {}, {}
    with Pool() as pool:
        for rows, more, bad in pool.imap(tile_work, sorted(jobs.items(), key=lambda j: j[0]), chunksize=1):
            out += rows
            names.update(more)
            failed.update({b[1]: b[2] for b in bad})
    return out, names, failed


if __name__ == "__main__":
    out, names, failed = cached("sections.pickle", make)
    good = [r for r in out if "z" in r]
    print("links", len(out), "with a surface", len(good), "unreadable models", len(failed))
