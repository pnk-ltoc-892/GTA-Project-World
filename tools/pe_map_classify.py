"""Decide the type of every line on the pause map: highway, interchange, runway, road, track or rail.

Rules from the owner (2026-12-27):
- A highway runs on. A short piece is joined to a highway near it, or becomes the kind of road around it.
- Star-shaped junctions of highways are a special kind of highway, because they need special work.
- Airport runways are their own type.
"""
from collections import Counter, defaultdict
from heapq import heappop, heappush
from math import dist, floor, hypot

STUB = 1500  # a highway end shorter than this must join another highway


class Lines:
    """The traced lines, with what each end touches."""
    def __init__(self, parts):
        self.parts = parts
        self.length = [sum(dist(a, b) for a, b in zip(p, p[1:])) for _, p, _ in parts]
        self.tips, self.body = defaultdict(list), defaultdict(list)
        for n, (fam, p, ss) in enumerate(parts):
            if fam in ("road", "tunnel") and not ss[0].get("inferred"):
                for e in (0, 1):
                    x, y = self.tip(n, e)
                    self.tips[floor(x/50), floor(y/50)].append((n, e, x, y, *self.out(n, e)))
                for s in ss:
                    self.body[floor(s["x"]/40), floor(s["y"]/40)].append((n, s["x"], s["y"], s["dx"], s["dy"]))

    def tip(self, n, e):
        return self.parts[n][1][-1 if e else 0]

    def out(self, n, e):
        """Direction in which a line leaves through an end."""
        p = self.parts[n][1][::-1] if e else self.parts[n][1]
        far = next((q for q in p[1:] if dist(q, p[0]) > 25), p[-1])
        d = dist(far, p[0]) or 1
        return (p[0][0]-far[0])/d, (p[0][1]-far[1])/d

    def near_tips(self, x, y, reach):
        i, j = floor(x/50), floor(y/50)
        return [t for a in (-1, 0, 1) for b in (-1, 0, 1) for t in self.tips.get((i+a, j+b), ()) if hypot(t[2]-x, t[3]-y) <= reach]

    def near_body(self, x, y, reach):
        i, j, n = floor(x/40), floor(y/40), floor(reach/40)+1
        return [t for a in range(-n, n+1) for b in range(-n, n+1) for t in self.body.get((i+a, j+b), ()) if hypot(t[1]-x, t[2]-y) <= reach]

    def carried_on(self, n, e, member):
        """Lines of a wanted kind that continue or cross an end. A twin carriageway alongside doesn't count."""
        x, y = self.tip(n, e)
        hx, hy = self.out(n, e)
        got = {m for m, _, _, _, gx, gy in self.near_tips(x, y, 45) if m != n and member(m) and hx*gx+hy*gy < -.4}
        return got | {m for m, _, _, dx, dy in self.near_body(x, y, 26) if m != n and member(m) and abs(hx*dx+hy*dy) < .88}


def runways(L):
    """Lines on a runway in the game, with everything joined only to them."""
    parts, found, seen = L.parts, set(), set()
    for n, (fam, _, ss) in enumerate(parts):
        if fam == "road" and sum(s.get("runway", False) for s in ss) > .4*len(ss):
            found.add(n)
    for first, (fam, _, _) in enumerate(parts):
        if fam != "road" or first in seen:
            continue
        group, queue = {first}, [first]
        for n in queue:
            for s in parts[n][2]:
                for m, *_ in L.near_body(s["x"], s["y"], 30):
                    if m not in group:
                        group.add(m)
                        queue.append(m)
            if len(group) > 60:
                break
        else:
            if group & found:
                found |= group
        seen |= group
    return found


def straight(ss):
    """All points lie along one line. The trace may run up one side of a runway and back down the other."""
    ps = [(s["x"], s["y"]) for s in ss]
    a = max(ps, key=lambda q: dist(q, ps[0]))
    b = max(ps, key=lambda q: dist(q, a))
    d = dist(a, b)
    return d > 130 and all(abs((x-a[0])*(b[1]-a[1])-(y-a[1])*(b[0]-a[0]))/d < 16 for x, y in ps)


def centre_lined(L):
    """Runways as the map draws them: a black band with a thin white line down the middle. No road looks like this."""
    from mapcrop import PX, pixel
    out = set()

    def lined(s):
        row = []
        for o in range(-26, 27, 2):
            c = pixel(int((s["x"]-s["dy"]*o+24000)*PX), int((24000-s["y"]-s["dx"]*o)*PX))
            row.append("w" if min(c) > 200 and max(c)-min(c) < 14 else "b" if max(c) < 70 else "-")
        text = "".join(row)
        return any(f"bb{gap}{'w'*n}{end}bb" in text for n in (1, 2, 3, 4) for gap in ("", "-", "--") for end in ("", "-", "--"))
    for n, (fam, _, ss) in enumerate(L.parts):
        if fam == "road" and L.length[n] > 140 and (straight(ss) or L.length[n] > 300 and dist(L.tip(n, 0), L.tip(n, 1)) < 5) and sum(map(lined, ss)) > .6*len(ss):
            out.add(n)
    for n, (fam, _, ss) in enumerate(L.parts):  # short pieces between and at the ends of runways
        if fam == "road" and n not in out and L.length[n] < 160 and sum(map(lined, ss)) >= .3*len(ss) and any(m in out for s in ss for m, *_ in L.near_body(s["x"], s["y"], 26)):
            out.add(n)
    return out


def apron(L, wide):
    """Straight wide strips on airport paving that no road carries on from."""
    from mapcrop import PX, pixel

    def paved(x, y):
        c = pixel(int((x+24000)*PX), int((24000-y)*PX))
        return max(c)-min(c) < 16 and 85 < sum(c)/3 < 215
    out = set()
    seen = set()
    for first in sorted(wide):
        if first in seen:
            continue
        group, queue = {first}, [first]
        for n in queue:  # wide lines in contact
            for s in L.parts[n][2]:
                for m, *_ in L.near_body(s["x"], s["y"], 28):
                    if m in wide and m not in group:
                        group.add(m)
                        queue.append(m)
            if len(group) > 30:
                break
        seen |= group
        total = sum(L.length[n] for n in group)
        if len(group) > 30 or not 350 < total < 6000:
            continue
        straight = sum(L.length[n] for n in group if dist(*(L.parts[n][1][k] for k in (0, -1))) > .985*L.length[n])
        ss = [s for n in group for s in L.parts[n][2]]
        grey = sum(any(paved(s["x"]-s["dy"]*o, s["y"]+s["dx"]*o) for o in (32, -32, 48, -48)) for s in ss)/len(ss)
        on = sum(bool(L.carried_on(n, e, lambda m: m not in group and L.length[m] > 60)) for n in group if L.length[n] > 150 for e in (0, 1))
        if straight > .8*total and grey > .5 and on <= 1:
            out |= group
    return out


def interchanges(L, kinds):
    """Star-shaped junctions: many joints between highways that run in different directions.

    Returns [dict(x, y, r, lines, ramps, ways)].
    """
    hw = lambda n: kinds[n] == "highway"
    hubs = []
    for n, (fam, _, _) in enumerate(L.parts):
        if fam != "road":
            continue
        for e in (0, 1):
            x, y = L.tip(n, e)
            if hw(n) or any(hw(m) for m, *_ in L.near_body(x, y, 26) if m != n):
                hubs.append((x, y, n))
    grid = defaultdict(list)
    for h, (x, y, _) in enumerate(hubs):
        grid[floor(x/110), floor(y/110)].append(h)
    left, out = set(range(len(hubs))), []
    dense = {h for h in left if sum(hypot(hubs[q][0]-hubs[h][0], hubs[q][1]-hubs[h][1]) < 110 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in grid.get((floor(hubs[h][0]/110)+a, floor(hubs[h][1]/110)+b), ())) >= 7}
    left &= dense
    while left:
        queue = [left.pop()]
        for h in queue:
            x, y, _ = hubs[h]
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    for q in grid.get((floor(x/110)+a, floor(y/110)+b), ()):
                        if q in left and hypot(hubs[q][0]-x, hubs[q][1]-y) < 75:
                            left.remove(q)
                            queue.append(q)
        x, y = (sum(hubs[h][k] for h in queue)/len(queue) for k in (0, 1))
        r = min(420, max(90, sorted(hypot(hubs[h][0]-x, hubs[h][1]-y) for h in queue)[int(.92*len(queue))]+25))
        ways, turns = Counter(), Counter()
        curved = set()
        for n, sx, sy, dx, dy in L.near_body(x, y, r+60):
            if hw(n) and L.length[n] > 60:
                ways[int((atan(dx, dy) % 180)//30)] += 1
            if hypot(sx-x, sy-y) < r:
                turns[int((atan(dx, dy) % 90)//10)] += 1
            p = L.parts[n][1]
            if 40 < L.length[n] < 900 and dist(p[0], p[-1]) < .93*L.length[n]:
                curved.add(n)
        # two highway directions at least 60 degrees apart, and curved ramps between them
        big = [k for k, v in ways.items() if v >= 6]
        crossing = any(2 <= min(abs(a-b), 6-abs(a-b)) for a in big for b in big)
        # a street grid keeps to one direction and its right angle; a star has arms in many
        grid_way = max((turns[k]+turns[(k+1) % 9]+turns[(k+2) % 9] for k in range(9)), default=0)
        star = 1-grid_way/max(1, sum(turns.values()))
        if len(queue) >= 8 and crossing and len(curved) >= 2 and star >= .3:
            out.append(dict(x=x, y=y, r=r, ramps=len(curved), star=star))
    return out


def atan(dx, dy):
    from math import atan2, degrees
    return degrees(atan2(dy, dx))


def classify(parts, town):
    """(type of each line or None for tunnels, notes by line, interchanges)"""
    L = Lines(parts)
    kinds, notes, wide = [], defaultdict(list), set()
    local = lambda n: "city road" if sum(town(s["x"], s["y"]) for s in parts[n][2])*2 > len(parts[n][2]) else "outer road"
    for n, (fam, p, ss) in enumerate(parts):
        real = [s for s in ss if "kind" in s]
        if fam != "road":
            kinds.append({"rail": "rail", "track": "off-road track"}.get(fam))
            continue
        ws = sorted(s["width"] for s in real)
        double = sum(s["kind"] == "highway" for s in real) > len(real)/2
        thick = ws[len(ws)//2] >= 24 and ws[len(ws)//5] >= 19
        if double or thick or ws[len(ws)//2] >= 18:
            wide.add(n)
        kinds.append("highway" if double or thick and L.length[n] > 60 else local(n))
    for n in runways(L) | apron(L, wide) | centre_lined(L):
        kinds[n] = "airport runway"
    hw = lambda n: kinds[n] in ("highway", "highway interchange")

    def settle_interchanges():
        found = interchanges(L, kinds)
        for q in found:
            q["lines"] = set()
            for n in {t[0] for t in L.near_body(q["x"], q["y"], q["r"]+40)}:
                ss = parts[n][2]
                if parts[n][0] != "road" or kinds[n] == "airport runway":
                    continue
                inside = sum(hypot(s["x"]-q["x"], s["y"]-q["y"]) < q["r"]+25 for s in ss) > .7*len(ss)
                joined = sum(bool(L.carried_on(n, e, hw)) or any(hw(m) for m, *_ in L.near_body(*L.tip(n, e), 26) if m != n) for e in (0, 1))
                if inside and (joined == 2 or hw(n)):
                    kinds[n] = "highway interchange"
                    q["lines"].add(n)
        return found
    settle_interchanges()

    def bridge_over(n, e, limit):
        """Shortest run of ordinary roads from a loose highway end, roughly straight on, to another highway."""
        heap, best = [(0, n, e, ())], {}
        while heap:
            d, m, f, path = heappop(heap)
            if (m, f) in best or d > limit:
                continue
            best[m, f] = d
            if path and L.carried_on(m, f, lambda q: hw(q) and q != n and q not in path):
                return path
            x, y = L.tip(m, f)
            hx, hy = L.out(m, f)
            for q, g, _, _, gx, gy in L.near_tips(x, y, 45):
                if q != m and not hw(q) and kinds[q] != "airport runway" and hx*gx+hy*gy < -.6:
                    turn = 1+hx*gx+hy*gy
                    heappush(heap, (d+L.length[q]*(1+turn), q, 1-g, (*path, q)))
        return ()
    for _ in range(3):  # join loose ends to the highways ahead
        change = False
        for n in [n for n in range(len(parts)) if kinds[n] == "highway"]:
            for e in (0, 1):
                if not L.carried_on(n, e, hw):
                    path = bridge_over(n, e, 1500 if L.length[n] > 500 else 500)
                    for m in path:
                        kinds[m], change = "highway", True
                        notes[m].append("Counted as highway: it joins two highway pieces.")
        if not change:
            break
    for _ in range(12):  # drop what still ends nowhere
        drop, seen = set(), set()
        for n in range(len(parts)):
            if kinds[n] != "highway" or n in seen:
                continue
            links = [L.carried_on(n, e, hw) for e in (0, 1)]
            if all(links):
                continue
            chain, at, total = {n}, n, L.length[n]
            come = set()
            while total < STUB:  # follow the highway from its loose end to the first fork
                nexts = {m for e in (0, 1) for m in L.carried_on(at, e, hw)}-chain-come
                if len(nexts) != 1:
                    break
                at = nexts.pop()
                if kinds[at] != "highway":
                    break
                chain.add(at)
                total += L.length[at]
            seen |= chain
            if total < STUB:
                drop |= chain
        if not drop:
            break
        for n in drop:
            kinds[n] = local(n)
            notes[n].append("Drawn like a highway, but too short and joined to none, so counted as a road.")
    seen = set()
    for first in range(len(parts)):  # a small group of highways on its own is a town's main street
        if not hw(first) or first in seen:
            continue
        group, queue = {first}, [first]
        for n in queue:
            for s in parts[n][2]:
                for m, *_ in L.near_body(s["x"], s["y"], 30):
                    if hw(m) and m not in group:
                        group.add(m)
                        queue.append(m)
        seen |= group
        if sum(L.length[n]*(.5 if n in wide and any(s.get("kind") == "highway" for s in parts[n][2]) else 1) for n in group) < 2500:
            for n in group:
                if parts[n][0] == "tunnel":
                    kinds[n] = None
                else:
                    kinds[n] = local(n)
                    notes[n].append("Drawn like a highway, but its group is short and joined to none, so counted as a road.")
    for n, (fam, _, ss) in enumerate(parts):  # the two halves of a divided highway have one type
        thin = n not in wide and kinds[n] == "outer road" and L.length[n] > 400  # each half drawn as a thin line; a street beside a highway is not a half
        if fam == "road" and (thin or n in wide and kinds[n] in ("city road", "outer road") and L.length[n] > 200):
            beside = sum(any(m != n and hw(m) and 10 < hypot(x-s["x"], y-s["y"]) and abs(dx*s["dx"]+dy*s["dy"]) > .9 for m, x, y, dx, dy in L.near_body(s["x"], s["y"], 70 if thin else 40)) for s in ss)
            ends = all(any(hw(m) and m != n for m, *_ in L.near_body(*L.tip(n, e), 60)) for e in (0, 1))
            if beside > (.9 if thin else .7)*len(ss) and (ends or not thin):
                kinds[n] = "highway"
                notes[n] = ["Counted as highway: it is the other half of a divided highway."]
    for n, k in enumerate(kinds):  # interchanges are found again now that the highways are settled
        if k == "highway interchange":
            kinds[n] = "highway"
    found = settle_interchanges()
    return kinds, notes, [q for q in found if q["lines"]], L
