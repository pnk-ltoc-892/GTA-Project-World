"""Compare each traced map line with original surfaces. Writes cache/map_samples.pickle: per line, samples (x, y, flags, width)."""
from collections import Counter, defaultdict
from math import floor, hypot
from multiprocessing import Pool

from classes import kind, tally
from common import World, cached, load, network
from mapcrop import PX, pixel
from profiles import profiles
from trace_map import lines, sort, dusk, olive, warm, wood

EVERY = 12


def sample(p):
    """Points every 12 units along a line: x, y, direction."""
    out, left = [], EVERY/2
    for (x0, y0), (x1, y1) in zip(p, p[1:]):
        ln = hypot(x1-x0, y1-y0)
        while ln and left <= ln:
            t = left/ln
            out.append((x0+(x1-x0)*t, y0+(y1-y0)*t, (x1-x0)/ln, (y1-y0)/ln))
            left += EVERY
        left -= ln
    return out


def width(k, x, y, dx, dy):
    """Width of the drawn line in world units."""
    n = 1
    for s in (-1, 1):
        for d in range(1, 24):
            a, b = x-dy*s*d/PX/2, y+dx*s*d/PX/2
            seen = pixel(int((a+24000)*PX), int((24000-b)*PX))
            c = sort(seen)
            if c != k and not (k == "track" and (c == "faint" or wood(seen) or dusk(seen) or olive(seen) or c is None and warm(seen))):
                break
            n += 1
    return n/PX/2


def beside(x, y, dx, dy):
    """Distance to a second road line running alongside, or None. A light gap must lie between."""
    out = []
    for s in (-1, 1):
        gap = False
        for d in range(8, 46):
            a, b = x-dy*s*d, y+dx*s*d
            k = sort(pixel(int((a+24000)*PX), int((24000-b)*PX))) == "road"
            if not k:
                gap = True
            elif gap:
                out.append(d)
                break
    return min(out) if out else None


def work(job):
    (i, j), pts, votes, pieces = job
    world = World((i*500-22, j*500-22, i*500+522, j*500+522))
    out = []
    for key, k, x, y, dx, dy in pts:
        found = set()
        for o in (0, 5, -5, 10, -10, 16, -16):
            for h in world.at(x-dy*o, y+dx*o):
                if h[3] <= 0:
                    continue
                c = kind(h[1], votes)
                name = world.names[h[2]][0]
                if c in ("road", "rail", "track"):
                    found.add(c)
                elif h[1] in pieces and any(q in name for q in ("dirt", "diroad", "track")):
                    found.add("track")
                elif c == "hard":
                    found.add("hard")
                elif o == 0:
                    found.add("ground")
        out.append((key, found, width(k, x, y, dx, dy), beside(x, y, dx, dy) if k == "road" else None))
    return out


def make():
    votes = tally(cached("sections.pickle", None)[0])
    pieces = set(load("track_pieces.json"))
    jobs, all_ = defaultdict(list), []
    for n, (k, p) in enumerate(lines()):
        ss = sample(p)
        all_.append(ss)
        for m, s in enumerate(ss):
            jobs[floor(s[0]/500), floor(s[1]/500)].append(((n, m), k, *s))
    near = defaultdict(list)
    for r in profiles():
        if "width" in r and r["type"] != "off surface":
            near[floor(r["x"]/40), floor(r["y"]/40)].append(r)
    got = {}
    todo = sorted(((t, p, {a: b for a, b in votes.items() if b > 900}, pieces) for t, p in jobs.items()), key=lambda q: -len(q[1]))
    with Pool(14) as pool:
        for part in pool.imap_unordered(work, todo, chunksize=2):
            for key, *rest in part:
                got[key] = rest
    out = []
    for n, ss in enumerate(all_):
        row = []
        for m, (x, y, dx, dy) in enumerate(ss):
            found, w, second = got[n, m]
            link = any(abs((r["x"]-x)*r["dy"]-(r["y"]-y)*r["dx"]) < 20 and abs((r["x"]-x)*r["dx"]+(r["y"]-y)*r["dy"]) < r["length"]/2+15 and abs(r["dx"]*dx+r["dy"]*dy) > .6
                       for a in (-1, 0, 1) for b in (-1, 0, 1) for r in near.get((floor(x/40)+a, floor(y/40)+b), ()))
            row.append((x, y, dx, dy, found, w, second, link))
        out.append(row)
    return out


def samples():
    return cached("map_samples.pickle", make)


if __name__ == "__main__":
    c = defaultdict(Counter)
    for (k, _), row in zip(lines(), samples()):
        for s in row:
            c[k]["+".join(sorted(s[4])) or "none"] += EVERY/1000
    for k, v in c.items():
        print(k, {a: round(b, 1) for a, b in v.most_common(9)})
