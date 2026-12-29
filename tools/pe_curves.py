"""Give our roads the bends of the original game's roads: pe_curves.py <region> [--write]

Pieces that go on as each other (street, link, bridge) are taken as one road. Its line is simplified to a few straight
runs, and at each corner a real bend of the same kind of road with about the same turn is laid in (data/city-rules/curves.json,
made by tools/city-rules/curves.py): the widest that fits between the neighbouring corners. The road may move off its old
line, more in open country than in a city, but not onto water, a steep slope or another road. Ends that meet something stay,
and where a side road ended on a road that moved, its end follows. Heights go along with the road.
Works on the region's settings; run it before the links, interchanges and highways are solved. A second run changes nothing.
"""
from collections import defaultdict
from copy import deepcopy
from functools import lru_cache
from math import atan2, cos, degrees, hypot, pi, sin, tan
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
from pe_road_net import at, length, simple  # noqa: E402

KINDS = {"road": "road", "street": "street", "track": "track", "highway": "highway"}
SHIFT = {"road": (24., 18., 13., 9., 6., 4.), "highway": (24., 16., 9., 4.), "street": (24., 16., 9., 6., 4., 2.5), "track": (14., 9., 6., 4.)}  # how far a line may be simplified, the boldest first
GOAL = {"road": 60., "highway": 100., "street": 40., "track": 32.}  # a radius that needs no bolder change
KEEP = 16.  # the straight piece at an end that meets something
CLEAR = 28.  # the same where it leaves a highway, whose middle line it starts on: past the highway's edge and its rounded corner
BESIDE = 3.0  # the ground 8 beside a road may lie this far above or below it
TOUCH = 1.5  # ends this close go on as each other
CROWD = 9.  # a third end this close makes the place a junction (the road builder joins ends within 7)
STEP = 10.
wrap = lambda a: (a+pi) % (2*pi)-pi


@lru_cache(None)
def library():
    return json.loads((ROOT/"data/city-rules/curves.json").read_text("utf-8"))


def laid_out(bend, turn, scale=1.):
    """The bend's points from its start heading along x, turned by `turn` radians in all, and its two tangent lengths."""
    n = max(6, round(bend["length"]*scale/4))
    step, pts, x, y = bend["length"]*scale/n, [(0., 0.)], 0., 0.
    shares, parts = bend["shares"], len(bend["shares"])-1
    for k in range(n):
        u = (k+.5)/n*parts
        i = min(parts-1, int(u))
        a = turn*(shares[i]+(shares[i+1]-shares[i])*(u-i))
        x, y = x+step*cos(a), y+step*sin(a)
        pts.append((x, y))
    out = y/sin(turn)
    return pts, x-out*cos(turn), out


def pick(kind, turn, room_in, room_out):
    """The widest real bend for this turn that fits: (points, tangent in, tangent out, radius)."""
    angle, best = degrees(abs(turn)), None
    for b in library().get(kind, ()):
        if abs(b["turn"]-angle) > max(5., .15*angle):
            continue
        for scale in (1., .8, 1.25):
            pts, a, c = laid_out(b, turn, scale)
            if 0 < a <= room_in and 0 < c <= room_out:
                radius = b["radius"]*scale*b["turn"]/angle
                if best is None or radius > best[3]:
                    best = pts, a, c, radius
    room = min(room_in, room_out)
    arc = room/tan(abs(turn)/2)
    if best is None or arc < 25 and best[3] < arc*.7:  # nothing real fits: a plain arc over all the room there is
        flat = dict(length=arc*abs(turn), shares=[k/10 for k in range(11)])
        pts, a, c = laid_out(flat, turn)
        best = pts, a, c, arc
    return best


def curved(corners, kind):
    """The line through these corners with a real bend at each, and its tightest radius."""
    n, out, tight = len(corners), [corners[0]], 9999.
    size = [hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(corners, corners[1:])]
    head = [atan2(b[1]-a[1], b[0]-a[0]) for a, b in zip(corners, corners[1:])]
    turn = [0.]+[wrap(b-a) for a, b in zip(head, head[1:])]+[0.]
    want = [abs(tan(min(abs(t), 2.6)/2)) for t in turn]  # a sharper corner gets more of the straight between two
    for k in range(1, n-1):
        if abs(turn[k]) < .02:
            out.append(corners[k])
            continue
        a, c = size[k-1]*want[k]/(want[k-1]+want[k])*.98, size[k]*want[k]/(want[k+1]+want[k])*.98
        if abs(turn[k]) < .14:  # too little for a bend in the survey: one long easy arc
            r = min(min(a, c)/want[k], 400.)
            flat = dict(length=r*abs(turn[k]), shares=[i/10 for i in range(11)])
            pts, ta, tc, radius = *laid_out(flat, turn[k]), r
        else:
            pts, ta, tc, radius = pick(kind, turn[k], a, c)
        tight = min(tight, radius)
        x, y = corners[k][0]-ta*cos(head[k-1]), corners[k][1]-ta*sin(head[k-1])
        u, v = cos(head[k-1]), sin(head[k-1])
        out += [(x+p*u-q*v, y+p*v+q*u) for p, q in pts]
    return out+[corners[-1]], tight


def corners_of(pts, tolerance, fixed):
    """Simplified line whose ends keep their direction where they meet something."""
    whole = length(pts)
    keep, stay = (min(v, whole*.4 if v > KEEP else whole*.2) for v in fixed)
    first = [pts[0]]+([at(pts, keep)[0]] if keep else [])
    last = ([at(pts, whole-stay)[0]] if stay else [])+[pts[-1]]
    lo, hi = keep, whole-stay
    s, middle = 0., [at(pts, lo)[0]]
    for a, b in zip(pts, pts[1:]):
        s += hypot(b[0]-a[0], b[1]-a[1])
        if lo < s < hi:
            middle.append(tuple(b[:2]))
    middle.append(at(pts, hi)[0])
    row = [tuple(p) for p in first[:-1]+simple(middle, tolerance)+last[1:]]
    out = [row[0]]
    for p in row[1:]:
        if hypot(p[0]-out[-1][0], p[1]-out[-1][1]) > .5:
            out.append(p)
    return out


def radii(pts, arm=10.):
    """The radius over 20 units, every 5 along a line."""
    whole, s, out = length(pts), arm, []
    while s <= whole-arm:
        a, b, c = at(pts, s-arm)[0], at(pts, s)[0], at(pts, s+arm)[0]
        t = abs(wrap(atan2(c[1]-b[1], c[0]-b[0])-atan2(b[1]-a[1], b[0]-a[0])))
        out.append(arm/t if t > 1e-3 else 9999.)
        s += 5
    return out


def tightest(pts, arm=10.):
    return min(radii(pts, arm), default=9999.)


def sharpness(pts, goal):
    """All places tighter than the goal, added up: 0 where there is none."""
    return sum(max(0., goal/r-1) for r in radii(pts))


def fewer(corners, pts, most):
    """The same corners, each time without the one that costs least on the shortest straight: a zigzag has no room for round bends."""
    out, row = [], list(corners)
    while len(row) > 4 and len(out) < 6:
        n = len(row)
        k = min(range(1, n-2), key=lambda k: hypot(row[k+1][0]-row[k][0], row[k+1][1]-row[k][1]))
        found = []
        for i in {k, k+1} & set(range(2, n-2)):  # the first and last straight keep their direction
            new = row[:i]+row[i+1:]
            found.append((max(along(new, p)[0] for p in pts), new))
        if not found or min(found)[0] > most:
            break
        row = min(found)[1]
        out.append(row)
    return out


def refit(pts, kind, fixed, allowed, tolerances=None):
    """The best new line: the first change without a place tighter than the goal, or else the one with the least of them."""
    pts, goal = [tuple(p[:2]) for p in pts], GOAL[kind]
    now, before = tightest(pts), sharpness(pts, goal)
    if length(pts) < 40 or before == 0:
        return None
    best = None
    tries = [corners_of(pts, t, fixed) for t in sorted(tolerances or SHIFT[kind])]
    tries += fewer(tries[-1], pts, max(tolerances or SHIFT[kind])*1.25)
    for corners in tries:
        line, _ = curved(corners, kind)
        left = sharpness(line, goal)
        if left < (best[0] if best else before)*.92 and tightest(line) > now*.98 and allowed(pts, line):
            best = left, line
            if left == 0:
                break
    return best and best[1]


def resampled(line, step=STEP):
    whole = length(line)
    n = max(1, round(whole/step))
    return [at(line, whole*k/n)[0] for k in range(n+1)]


def along(pts, p):
    """(distance off, distance along) of the nearest place on a line."""
    best, s = (1e18, 0.), 0.
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        d = hypot(dx, dy)
        t = max(0., min(1., ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(d*d))) if d else 0.
        best = min(best, (hypot(a[0]+dx*t-p[0], a[1]+dy*t-p[1]), s+d*t))
        s += d
    return best


def high(row, s):
    """Height at a distance along a line with heights at its points."""
    run = 0.
    for k, (a, b) in enumerate(zip(row["points"], row["points"][1:])):
        d = hypot(b[0]-a[0], b[1]-a[1])
        if s <= run+d or k == len(row["points"])-2:
            return row["heights"][k]+(row["heights"][k+1]-row["heights"][k])*max(0., min(1., (s-run)/d if d else 0.))
        run += d


def chains(rows):
    """Pieces that go on as each other: [[(name, turned round)]]. Three ends in one place are a junction and end the chain."""
    cells = defaultdict(list)
    ends = [(n, e, r["points"][e]) for n, r in rows.items() for e in (0, -1)]
    for n, e, p in ends:
        cells[round(p[0]/4), round(p[1]/4)].append((n, e, p))
    mate = {}
    for n, e, p in ends:
        i, j = round(p[0]/4), round(p[1]/4)
        near = [(m, f) for a in (-1, 0, 1) for b in (-1, 0, 1) for m, f, q in cells.get((i+a, j+b), ()) if (m, f) != (n, e) and hypot(p[0]-q[0], p[1]-q[1]) < TOUCH]
        crowd = sum((m, f) != (n, e) and hypot(p[0]-q[0], p[1]-q[1]) < CROWD for a in range(-3, 4) for b in range(-3, 4) for m, f, q in cells.get((i+a, j+b), ()))
        if len(near) == 1 and crowd == 1 and near[0][0] != n:
            mate[n, e] = near[0]
    mate = {k: v for k, v in mate.items() if mate.get(v) == k}
    seen, out = set(), []
    for n in rows:
        if n in seen:
            continue
        m, e, walked = n, 0, {n}
        while (m, e) in mate and mate[m, e][0] not in walked:  # back to where the chain begins
            m, f = mate[m, e]
            walked.add(m)
            e = -1-f
        chain = []
        while True:
            chain.append((m, e == -1))
            seen.add(m)
            q = mate.get((m, -1-e))
            if q is None or q[0] in seen:
                break
            m, e = q
        out.append(chain)
    return out


class Land:
    """Where a road may move to: dry, about as high as before, and clear of what stands there."""
    def __init__(self, ground, lines):
        self.ground, self.cells = ground, defaultdict(list)
        for n, r in lines.items():
            for p in resampled([tuple(q[:2]) for q in r["points"]], 8.):
                self.cells[int(p[0]//30), int(p[1]//30)].append((n, p))

    def others(self, p, names):
        i, j = int(p[0]//30), int(p[1]//30)
        return min((hypot(p[0]-q[0], p[1]-q[1]) for a in (-1, 0, 1) for b in (-1, 0, 1) for n, q in self.cells.get((i+a, j+b), ()) if n not in names), default=99.)

    def allows(self, names, level=None):
        """level: the road's height at a distance along its old line, or None where it is not known."""
        def test(old, new):
            for p in resampled(new, 8.):
                far, s = along(old, p)
                if far < 1.:
                    continue
                q = at(old, s)[0]
                if far > 1.5 and self.others(p, names) < 14 and self.others(p, names) < self.others(q, names)-1:
                    return False  # nearer to another road than before
                a, b = self.ground(*p), self.ground(*q)
                if a < .6 < b or abs(a-b) > 1.+.1*far:
                    return False
                h = level and level(s)
                if h is not None:  # the ground beside it is within reach of the road, or no worse than before
                    worst = lambda c, up: max(abs(self.ground(c[0]+x, c[1]+y)-up) for x, y in ((8, 0), (-8, 0), (0, 8), (0, -8)))
                    now = worst(p, h+a-b)
                    if now > BESIDE and now > worst(q, h)+.2:
                        return False
            return True
        return test


def unjogged(row, most=25., turn=40.):
    """Take a jog out of a highway's line: one or two points beside an otherwise even line, a slip of the drawing. Returns how many went."""
    def bends(pts):
        return sum(abs(wrap(atan2(c[1]-b[1], c[0]-b[0])-atan2(b[1]-a[1], b[0]-a[0]))) for a, b, c in zip(pts, pts[1:], pts[2:]))
    gone, k = 0, 2
    while k < len(row["points"])-2:
        for span in (1, 2):
            pts = [tuple(p[:2]) for p in row["points"]]
            if k+span > len(pts)-2:
                break
            part, off = pts[k-2:k+span+2], max(along([pts[k-1], pts[k+span]], p)[0] for p in pts[k:k+span])
            if off <= most and bends(part)-bends(part[:2]+part[2+span:]) > turn*pi/180:
                for key in ("points", "heights"):
                    if key in row:
                        del row[key][k:k+span]
                gone += span
                k = max(1, k-2)
                break
        k += 1
    return gone


def fit(streets, raised, ground, leave=()):
    """Change the settings' lines in place. leave: roads that stay as they are. Returns what was done."""
    pool = {n: dict(r, kind=KINDS[r["type"]]) for n, r in streets.items() if r["type"] in KINDS and not r.get("done")}
    pool |= {n: dict(r, kind="road") for n, r in raised.items() if r["profile"] in ("road", "lane") and not r.get("exact")}
    both = {n for n in streets if n in raised}
    pool = {n: r for n, r in pool.items() if n not in both}
    for n, r in raised.items():
        if r["profile"] in ("twin", "single") and (gone := unjogged(r)):
            print(f"{n}: {gone} points of a jog taken out")
    land, done = Land(ground, {**streets, **raised}), []
    rank = {"highway": 0, "road": 1, "street": 2, "track": 3}
    groups = sorted(chains(pool), key=lambda c: (min(rank[pool[n]["kind"]] for n, _ in c), -sum(length(pool[n]["points"]) for n, _ in c)))
    tips = lambda n: (tuple(pool[n]["points"][0][:2]), tuple(pool[n]["points"][-1][:2]))
    joins = defaultdict(list)  # which ends lie on the side of a line: {line: [(name, end)]}
    for n in pool:
        for e, p in enumerate(tips(n)):
            for m in {m for a in (-1, 0, 1) for b in (-1, 0, 1) for m, _ in land.cells.get((int(p[0]//30)+a, int(p[1]//30)+b), ()) if m != n and m in pool}:
                off, s = along(pool[m]["points"], p)
                if off < 18 and 8 < s < length(pool[m]["points"])-8:
                    joins[m].append((n, -e))
    for chain in groups:
        names = {n for n, _ in chain}
        kind = min((pool[n]["kind"] for n, _ in chain), key=rank.get)
        rows_in = [(streets if n in streets else raised)[n] for n, _ in chain]
        if all(r.get("curved") for r in rows_in):
            continue
        if names & set(leave):
            for r in rows_in:
                r["curved"] = True
            continue
        for r in rows_in:
            r["curved"] = True
        whole, cuts = [], []
        for n, back in chain:
            pts = [tuple(p[:2]) for p in pool[n]["points"]]
            whole += (pts[::-1] if back else pts)[1 if whole else 0:]
            cuts.append(whole[-1])
        spans, run = [], 0.
        for n, back in chain:
            size = length([tuple(p[:2]) for p in pool[n]["points"]])
            spans.append((run, run+size, n, back))
            run += size
        def level(s):
            a, b, n, back = next((v for v in spans if s <= v[1]), spans[-1])
            row = streets.get(n)  # a raised road stands on pillars or banks of its own
            return high(row, b-s if back else s-a) if row and "heights" in row else None
        def hold(n, end):  # how much of the chain's end stays straight
            return CLEAR if n in raised and isinstance(raised[n].get(("from", "to")[end]), str) else KEEP
        line = refit(whole, kind, (hold(chain[0][0], int(chain[0][1])), hold(chain[-1][0], int(not chain[-1][1]))), land.allows(names, level))
        if not line:
            continue
        before, after, start = tightest(whole), tightest(line), 0.
        total = length(line)
        for k, (n, back) in enumerate(chain):
            stop = total if k == len(chain)-1 else along(line, cuts[k])[1]
            if stop-start < 6:
                break
            part = [at(line, start)[0], *(at(line, start+(stop-start)*i/m)[0] for m in [max(1, round((stop-start)/STEP))] for i in range(1, m)), at(line, stop)[0]]
            part = part[::-1] if back else part
            row = (streets if n in streets else raised)[n]
            for key, e in (("from", 0), ("to", -1)):  # no points on the highway itself: the builder starts the road at its edge
                if n in raised and isinstance(row.get(key), str):
                    tip = part[e]
                    part = [p for p in part if p is tip or hypot(p[0]-tip[0], p[1]-tip[1]) > min(CLEAR-2, length(part)*.4)]
            tips_ = [tuple(p[:2]) for p in (row["points"][0], row["points"][-1])]
            free = (k == len(chain)-1, k == 0) if back else (k == 0, k == len(chain)-1)  # ends of the whole road; the others are seams, which both pieces move alike
            lift = [0. if free[e] else ground(*part[-e])-ground(*tips_[e]) for e in (0, 1)]
            for key, e in (("from", 0), ("to", 1)):
                if n in raised and isinstance(row.get(key), (int, float)):
                    row[key] = round(row[key]+lift[e], 2)
            if "heights" in row:
                old = dict(points=[tuple(p[:2]) for p in row["points"]], heights=row["heights"])
                size, own, run = length(old["points"]), length(part), [0.]
                for a, b in zip(part, part[1:]):
                    run.append(run[-1]+hypot(b[0]-a[0], b[1]-a[1]))
                row["heights"] = [high(old, size*s/own) for s in run]
                if n in streets:  # up or down with the ground it has moved to, evenly, and not at its ends
                    rise = [(ground(*p)-ground(*at(old["points"], along(old["points"], p)[1])[0]))*min(1., s/40, (own-s)/40) for p, s in zip(part, run)]
                    rise = [r+lift[0]*max(0., 1-s/40)+lift[1]*max(0., 1-(own-s)/40) for r, s in zip(rise, run)]
                    for _ in range(4):
                        rise = [rise[0], *((a+2*b+c)/4 for a, b, c in zip(rise, rise[1:], rise[2:])), rise[-1]]
                    row["heights"] = [h+r for h, r in zip(row["heights"], rise)]
                else:  # a raised road goes along with its ends
                    row["heights"] = [h+lift[0]+(lift[1]-lift[0])*s/own for h, s in zip(row["heights"], run)]
                row["heights"] = [round(h, 2) for h in row["heights"]]
            row["points"] = [[round(v, 2) for v in p] for p in part]
            for key, a, b in (("head", 0, 1), ("tail", -2, -1)):
                if key in row and k in (0, len(chain)-1) or key in row:
                    d = hypot(part[b][0]-part[a][0], part[b][1]-part[a][1])
                    row[key] = [round((part[b][0]-part[a][0])/d, 4), round((part[b][1]-part[a][1])/d, 4)]
            pool[n]["points"] = row["points"]
            start = stop
        for n, _ in chain:  # side roads follow
            for m, e in joins.get(n, ()):
                if m in names or m not in streets:
                    continue
                r = streets[m]
                p = r["points"][e]
                off, s = along(pool[n]["points"], p)
                if off > .5:
                    q = at([tuple(v[:2]) for v in pool[n]["points"]], s)[0]
                    size, dx, dy = length(r["points"]), q[0]-p[0], q[1]-p[1]
                    fade, run, moved = min(80., size*.7), 0., []
                    row = r["points"] if e == 0 else r["points"][::-1]
                    for i, v in enumerate(row):
                        run += hypot(v[0]-row[i-1][0], v[1]-row[i-1][1]) if i else 0
                        w = max(0., 1-run/fade)
                        moved.append([round(v[0]+dx*w, 2), round(v[1]+dy*w, 2)])
                    if "heights" in r:  # its end comes up or down with the ground at the new place
                        up, rows, run = ground(*q)-ground(*p[:2]), r["heights"] if e == 0 else r["heights"][::-1], 0.
                        for i, v in enumerate(row):
                            run += hypot(v[0]-row[i-1][0], v[1]-row[i-1][1]) if i else 0
                            rows = [*rows[:i], round(rows[i]+up*max(0., 1-run/fade), 2), *rows[i+1:]]
                        r["heights"] = rows if e == 0 else rows[::-1]
                    r["points"] = moved if e == 0 else moved[::-1]
                    pool[m]["points"] = r["points"]
        done.append((chain[0][0], len(chain), kind, round(before), round(after), round(max(along(whole, p)[0] for p in line), 1)))
    return done


def junctions(region, area):
    """Where three or more roads meet, as the road builder will find them: [((x, y), names)]."""
    import pe_road_net as N
    saved = N.settings
    N.settings = lambda root, name: (area, saved(root, name)[1])
    try:
        net = N.plan(ROOT, region)[2]
    finally:
        N.settings = saved
    return [(net.nodes[n][:2], sorted({r[0] for r in rows})) for n, rows in net.arms().items() if len(rows) > 2]


def main(region, write):
    from pe_highway import Under
    from pe_road_cut import ground_plan
    from pe_settings import save, settings
    areas, nets = settings(ROOT, "road_areas"), settings(ROOT, "highways")
    area, net = areas[region], nets[region+"-highways"]
    pts = [p for l in (*net["lines"].values(), *area["add"].values()) for p in l["points"]]
    box = [min(p[0] for p in pts)-40, min(p[1] for p in pts)-40, max(p[0] for p in pts)+40, max(p[1] for p in pts)+40]
    ground = Under(box, [ground_plan(ROOT, n)[0]/"plan.pickle" for n in net["ground"]])
    before, hold = junctions(region, area), set(area.get("own_bends", ()))  # own_bends: roads on steep slopes, where every other line fails
    for _ in range(6):  # no junction may be lost: a road that would lose one stays as it was
        streets, raised = deepcopy(area["add"]), deepcopy(net["lines"])
        done = fit(streets, raised, ground, hold)
        after = junctions(region, dict(area, add=streets))
        lost = [n for (x, y), n in before if all(hypot(x-u, y-v) > SHIFT["road"][0]+4 for (u, v), _ in after)]
        if not lost:
            break
        hold |= {name.split("+")[0] for names in lost for name in names}
    else:
        raise SystemExit(f"Junctions fall apart: {lost}")
    if hold:
        print(len(hold), "roads stay as they were, to keep their junctions:", *sorted(hold))
    print(len(before), "junctions before,", len(after), "after")
    area["add"], net["lines"] = streets, raised
    for name, n, kind, a, b, off in sorted(done, key=lambda d: d[3])[:12]:
        print(f"{name} ({n} piece{'s' if n > 1 else ''}, {kind}): tightest radius {a} to {b}, moved up to {off}")
    print(region, len(done), "roads have new bends")
    if write:
        save(ROOT, "road_areas", region, area)
        save(ROOT, "highways", region+"-highways", net)


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
