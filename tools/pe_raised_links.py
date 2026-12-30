"""Connect ordinary roads and raised roads of a region where they are planned to meet: pe_raised_links.py <region> [--write]

The road builder cuts the ground, the highway builder stays above it, so each meeting place needs an owner:
  end on end    a raised road ends where a street ends: it takes that street's height and direction
  end on side   a raised road ends on a street: a short level piece of street goes out to meet it, the raised road narrows to it
                The same where several streets meet at the raised road's end. Where the street lies in a cutting, the piece of
                street goes on uphill until it is out of the ground: a raised road never digs
  side by end   a street ends at a highway's side: the street stops short, and a raised link climbs from there to the highway's edge.
                A road that points at a highway a little farther off is led on to it
  old road      a street stops short of the side of a standing road: a raised link goes on to that road's edge
Heights come from the last run of pe_highway.py when there is one. Whatever has "from"/"to" already is left alone, so it can
be run again. Street ends that meet nothing at all are named. Run it after pe_original_ends.py --write.
"""
from math import hypot
from pathlib import Path
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
from pe_highway import PROFILES  # noqa: E402
from pe_road_net import at, length  # noqa: E402
from pe_settings import save, settings  # noqa: E402

BEND = 24.  # how far back a sharp meeting is rounded off, on both roads
SAME, NEAR, BY, AHEAD, OLD = 8., 30., 48., 130., 70.  # one place; end on side; side by end, and when the road points there; to a standing road
ACROSS, CLEAR, SCRAP = 34., 5.5, 40.  # a road below a highway: how far apart its two ends may be, least height above it; a shorter street that cannot be joined goes
DEEP = 6.  # a highway end this far below the ground comes up with its street; deeper ones stand in a cutting on purpose
STUB, RUN, GRADE, STEEP, STUB_GRADE = 28., 24., .08, .095, .07  # least length of a stub; least length of a link; its slope as planned, and at most
HALF = {"street": 10., "road": 5., "track": 4., "alley": 4.}


def foot(p, line):
    """Nearest place on a line: (distance, how far along, (x, y))."""
    best, s = (1e9, 0, line[0]), 0.
    for a, b in zip(line, line[1:]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        d = hypot(dx, dy)
        if d > 0:
            t = max(0., min(1., ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/d/d))
            q = a[0]+dx*t, a[1]+dy*t
            best = min(best, (hypot(p[0]-q[0], p[1]-q[1]), s+t*d, q))
        s += d
    return best


def height(row, s):
    pts, z = row["points"], row.get("heights") or [0.]*len(row["points"])
    for a, b, u, v in zip(pts, pts[1:], z, z[1:]):
        d = hypot(b[0]-a[0], b[1]-a[1])
        if s <= d:
            return u+(v-u)*s/max(d, .01)
        s -= d
    return z[-1]


def cut(row, s0, s1):
    """The piece of a line between two distances, with its heights."""
    pts, out, s = row["points"], [], 0.
    ends = [[*map(lambda v: round(v, 2), at(pts, d)[0]), height(row, d)] for d in (s0, s1)]
    for a, b in zip(pts, pts[1:]):
        s += hypot(b[0]-a[0], b[1]-a[1])
        if s0+3 < s < s1-3:
            out.append([*b[:2], height(row, s)])
    out = [ends[0], *out, ends[1]]
    return dict(row, points=[p[:2] for p in out], **({"heights": [round(p[2], 2) for p in out]} if "heights" in row else {}))


def unit(a, b):
    d = hypot(b[0]-a[0], b[1]-a[1])
    return [round((b[0]-a[0])/d, 4), round((b[1]-a[1])/d, 4)]


def lift(row, end, dz):
    """Raise or lower one end of a planned road, fading out along it."""
    if "heights" not in row or abs(dz) < .02:
        return
    whole, s = length(row["points"]), 0.
    fade = min(whole, max(30., abs(dz)/.04))
    for i, p in enumerate(row["points"]):
        if i:
            s += hypot(p[0]-row["points"][i-1][0], p[1]-row["points"][i-1][1])
        row["heights"][i] = round(row["heights"][i]+dz*max(0., 1-(s if end == 0 else whole-s)/fade), 2)


def under(streets, raised, solved):
    """One road that passes below a highway is drawn as two that end at it: join them there. Returns what was joined, as text."""
    done, ends = [], [(m, e) for m in streets for e in (0, -1)]
    for i, (a, x) in enumerate(ends):
        for b, y in ends[i+1:]:
            if a == b or a not in streets or b not in streets:
                continue
            p, q = streets[a]["points"][x], streets[b]["points"][y]
            wide = hypot(p[0]-q[0], p[1]-q[1])
            if not .5 < wide < ACROSS:
                continue
            mid, z = [(p[0]+q[0])/2, (p[1]+q[1])/2], max(streets[a]["heights"][x], streets[b]["heights"][y])
            over = []
            for n, l in raised.items():
                far, s, _ = foot(mid, l["points"])
                if l["profile"] == "twin" and far < PROFILES["twin"]["half"]:
                    top = min(solved[n]["points"], key=lambda c: hypot(c[0]-mid[0], c[1]-mid[1]))[2] if solved and n in solved else height(l, s)
                    over += [n]*(top-z >= CLEAR)
            others = sum(hypot(p[0]-r["points"][e][0], p[1]-r["points"][e][1]) < SAME for m, r in streets.items() for e in (0, -1))
            if over and others <= 2:
                streets[a]["points"][x], streets[a]["heights"][x] = list(q), streets[b]["heights"][y]
                done.append(f"{a} and {b} meet below {over[0]} at {[round(v) for v in mid]}")
                if length(streets[a]["points"]) < 2:  # a short piece between two others is closed up by this
                    del streets[a]
    return done


def abutments(streets, raised, ground):
    """Bring the ends of bridges, and the streets that meet them, up to the ground where the plan had them in a cutting."""
    done = []
    for n, l in raised.items():
        bridge = l.get("gentle") == "bridge" and "heights" in l
        if l["profile"] == "ramp" or l.get("dry"):
            continue
        for key, end in (("from", 0), ("to", -1)):
            p, z = l["points"][end], l["heights"][end] if bridge else l.get(key)
            if not isinstance(z, (int, float)) or not bridge and not any(hypot(r["points"][e][0]-p[0], r["points"][e][1]-p[1]) < SAME for r in streets.values() if "heights" in r for e in (0, -1)):
                continue  # on a highway, or on a road that stands already
            q = l["points"][1 if end == 0 else -2]
            d = hypot(p[0]-q[0], p[1]-q[1]) or 1.
            u, v = (p[0]-q[0])/d, (p[1]-q[1])/d
            high = max(ground(p[0]-v*o, p[1]+u*o) for o in ((-5, 0, 5) if bridge else (-PROFILES[l["profile"]]["half"], 0, PROFILES[l["profile"]]["half"])))+.1  # across its whole width
            if high < z+.3 or high > z+DEEP and not bridge:
                continue
            if "heights" in l:
                l["heights"][end] = round(high, 2)
            if key in l and not isinstance(l[key], str):
                l[key] = round(high, 2)
            for r in streets.values():
                for e in (0, -1):
                    if "heights" in r and hypot(r["points"][e][0]-p[0], r["points"][e][1]-p[1]) < SAME and r["heights"][e] < high:
                        lift(r, e, high-r["heights"][e])
            done.append(f"{n} {key}: up from {z:.1f} to the ground at {high:.1f}")
    return done


def swing(streets, raised, ground=lambda x, y: -99.):
    """Where a raised road meets a street's end at a sharp angle, the street gives up its last stretch and the raised road bends into it."""
    done, left = [], []
    for n, l in raised.items():
        for key, end, turn in (("from", 0, "head"), ("to", -1, "tail")):
            if l["profile"] == "ramp" or not isinstance(l.get(key), (int, float)):
                continue
            p, whole = l["points"][end], length(l["points"])
            tips = [(m, e) for m, r in streets.items() for e in (0, -1) if hypot(p[0]-r["points"][e][0], p[1]-r["points"][e][1]) < 6]
            if len(tips) != 1:
                continue  # nothing here, or a junction
            m, e = tips[0]
            r = streets[m]
            corner, size = r["points"][e], length(r["points"])
            back, before = min(BEND, .4*size), min(BEND, .45*whole)
            tip = at(r["points"], back if e == 0 else size-back)[0]
            start = at(l["points"], before if end == 0 else whole-before)[0]
            a, b = unit(start, corner), unit(corner, tip)
            if a[0]*b[0]+a[1]*b[1] > .82:  # within 35 degrees
                continue
            if back < 10 or before < 10:
                left.append(f"{n} {key}: no room to bend into {m}")
                continue
            z0 = height(l, before if end == 0 else whole-before) if "heights" in l else None
            row = streets[m] = cut(r, back, size) if e == 0 else cut(r, 0, size-back)
            z = height(row, 0 if e == 0 else length(row["points"]))
            under = ground(*tip)+.1
            if 0 < under-z < 3:
                lift(row, e, under-z)
                z = under
            into = unit(tip, at(row["points"], 8 if e == 0 else length(row["points"])-8)[0])
            bend = [[round((1-t)**2*start[c]+2*t*(1-t)*corner[c]+t*t*tip[c], 2) for c in (0, 1)] for t in (0, .2, .4, .6, .8, 1)]
            kept = cut(l, before, whole) if end == 0 else cut(l, 0, whole-before)
            l["points"] = bend[::-1]+kept["points"][1:] if end == 0 else kept["points"][:-1]+bend
            if z0 is not None:
                rise = [round(z0+(z-z0)*t/5, 2) for t in range(6)]
                l["heights"] = rise[::-1]+kept["heights"][1:] if end == 0 else kept["heights"][:-1]+rise
            l[key], l[turn] = round(z, 2), into if end == -1 else [-into[0], -into[1]]
            done.append(f"{n} {key}: bends into {m} at {[round(v) for v in tip]}")
    return done, left


def connect(streets, raised, solved=None, old=lambda x, y, z: None, ground=lambda x, y: -99., joined=()):
    """joined: where streets go on in a finished region. old: the nearest edge of a standing road, (distance, (x, y), height, direction into it), or None."""
    # changes both sets of lines in place; returns what was done and what is left open, as text
    done, left = [], []
    names = [n for n, l in raised.items() if l["profile"] != "ramp"]
    for n in names:
        l = raised[n]
        for key, end, turn in (("from", 0, "head"), ("to", -1, "tail")):
            if key in l:
                continue
            p = l["points"][end]
            tips = sorted((hypot(p[0]-r["points"][e][0], p[1]-r["points"][e][1]), m, e) for m, r in streets.items() for e in (0, -1))
            arms = sum(t[0] < SAME for t in tips)
            if arms == 1:
                _, m, e = tips[0]
                r = streets[m]
                whole = length(r["points"])
                into = unit(r["points"][e], at(r["points"], 14 if e == 0 else max(0, whole-14))[0])  # along the street, away from its end
                l["points"][end] = list(r["points"][e])
                l[key] = round(height(r, 0 if e == 0 else whole), 2)
                l[turn] = into if end == -1 else [-into[0], -into[1]]
                if l["profile"] == "twin":
                    l["half_"+key] = 5.
                done.append(f"{n} {key}: end on end with {m}, height {l[key]}")
                continue
            sides = sorted((*foot(p, r["points"]), m) for m, r in streets.items())
            if sides and sides[0][0] < NEAR:
                _, s, q, m = sides[0]
                z, whole = height(streets[m], s), length(l["points"])
                start = tip_z = None
                for d in range(8, int(whole), 2):
                    t = at(l["points"], d if end == 0 else whole-d)[0]
                    gone = hypot(t[0]-q[0], t[1]-q[1])
                    if gone >= STUB:
                        top = max(ground(t[0]+i, t[1]+j) for i in (-6, 0, 6) for j in (-6, 0, 6))+.3
                        if top <= z+STUB_GRADE*gone:
                            start, tip_z = d, max(z, top)
                            break
                if start is None or whole-start < 40:
                    left.append(f"{n} {key}: too short to meet {m}")
                    continue
                whole_line = [list(p) for p in l["points"]]
                new = cut(l, start, whole) if end == 0 else cut(l, 0, whole-start)
                l["points"], tip = new["points"], new["points"][end]
                if "heights" in l:
                    l["heights"] = new["heights"]
                l[key] = round(tip_z, 2)
                near = at(l["points"], 6 if end == 0 else max(0, length(l["points"])-6))[0]
                l[turn] = unit(tip, near) if end == 0 else unit(near, tip)
                if l["profile"] == "twin":
                    l["half_"+key] = 5.
                old_line = cut(dict(points=whole_line), 0, start) if end == 0 else cut(dict(points=whole_line), whole-start, whole)
                way = [q, *(p for p in (old_line["points"] if end == 0 else old_line["points"][::-1]) if hypot(p[0]-q[0], p[1]-q[1]) > 10 and hypot(p[0]-tip[0], p[1]-tip[1]) > 5), tip]
                run = [0.]
                for a, b in zip(way, way[1:]):
                    run.append(run[-1]+hypot(b[0]-a[0], b[1]-a[1]))
                streets[f"stub-{n}-{key}"] = dict(type=streets[m]["type"], points=[[round(v, 2) for v in p] for p in way], heights=[round(z+(tip_z-z)*max(0., (r-8)/(run[-1]-8)), 2) for r in run])
                done.append(f"{n} {key}: ends on the side of {m}, height {l[key]}, over {start} of street")
    level = {n: [tuple(p) for p in solved[n]["points"]] for n in names if solved and n in solved}
    for m in list(streets):
        for end in (0, -1):
            r = streets[m]
            p = r["points"][end]
            if any(hypot(p[0]-x, p[1]-y) < 3 for x, y in joined):
                continue
            beside = any(foot(p, raised[n]["points"])[0] < PROFILES[raised[n]["profile"]]["half"]+20 for n in names)  # streets on both sides of a highway end close together, but do not meet
            reach = SAME if beside else 22
            if any(hypot(p[0]-o["points"][e][0], p[1]-o["points"][e][1]) < reach for k, o in streets.items() if k != m for e in (0, -1)) or any(foot(p, o["points"])[0] < min(reach, 20) for k, o in streets.items() if k != m):
                continue
            if any(key in l and hypot(p[0]-l["points"][e][0], p[1]-l["points"][e][1]) < SAME for l in raised.values() for key, e in (("from", 0), ("to", -1))):
                continue
            z = height(r, 0 if end == 0 else length(r["points"]))
            out = unit(at(r["points"], 14 if end == 0 else max(0, length(r["points"])-14))[0], p)
            by = []
            for n in names:
                d, _, q = foot(p, raised[n]["points"])
                far = d-PROFILES[raised[n]["profile"]]["half"]
                if far < BY or far < AHEAD and (q[0]-p[0])*out[0]+(q[1]-p[1])*out[1] > .6*d:
                    by.append((far, n))
            by.sort()
            edge = old(*p, z)
            if edge and (not by or edge[0] < by[0][0]):
                d, q, high, into = edge
                if d > 2:
                    if abs(high-z) > .07*d:  # the plan did not know the standing road's height
                        lift(r, end, (high-z)*(1-.07*d/abs(high-z)))
                        z = height(r, 0 if end == 0 else length(r["points"]))
                    raised[f"old-{m.lower()}-{'a' if end == 0 else 'b'}"] = dict(profile="road", points=[[round(v, 2) for v in p], [round(v, 2) for v in q]], bend=20, gentle=True, **(dict(head=out, tail=into) if d > 14 else {}), **{"from": round(z, 2), "to": round(high, 2)})
                    done.append(f"{m} at {[round(v) for v in p]}: led on to a standing road, {d:.0f} long, {z:.1f} to {high:.1f}")
                continue
            if not by:
                left.append(f"{m} ends at {[round(v) for v in p]}, height {z:.1f}, and meets nothing")
                continue
            n = by[0][1]
            l, half, whole = raised[n], PROFILES[raised[n]["profile"]]["half"], length(r["points"])
            for d in range(0, int(whole), 4):
                q = at(r["points"], d if end == 0 else whole-d)[0]
                far, s, on = foot(q, l["points"])
                top = min(level[n], key=lambda a: hypot(a[0]-on[0], a[1]-on[1]))[2] if n in level else height(l, s)
                low = height(r, d if end == 0 else whole-d)
                if far-half >= max(RUN, 14+abs(top-low)/GRADE):
                    break
            else:
                if whole < SCRAP:
                    del streets[m]
                    done.append(f"{m} at {[round(v) for v in p]}: left out, only {whole:.0f} long beside {n}")
                    break
                left.append(f"{m} at {[round(v) for v in p]}: no room to climb to {n}")
                continue
            if whole-d < 24:
                if whole < SCRAP:
                    del streets[m]
                    done.append(f"{m} at {[round(v) for v in p]}: left out, only {whole:.0f} long beside {n}")
                    break
                left.append(f"{m} at {[round(v) for v in p]}: too short to meet {n}")
                continue
            if s < 30 or length(l["points"])-s < 30:
                left.append(f"{m} at {[round(v) for v in p]}: meets {n} too near its end")
                continue
            new = streets[m] = cut(r, d, whole) if end == 0 else cut(r, 0, whole-d)
            tip = new["points"][end]
            under = ground(*tip)+.1
            if 0 < under-low < 2:
                lift(new, end, under-low)
                low = under
            into = unit(tip, at(new["points"], 14 if end == 0 else length(new["points"])-14)[0])
            turn = into[0]*unit(on, tip)[0]+into[1]*unit(on, tip)[1]  # below .6 the street runs along the highway: swing() bends the link into it
            raised[f"link-{m.lower()}-{'a' if end == 0 else 'b'}"] = dict(profile="road", points=[[round(v, 2) for v in on], tip], bend=25, grade=STEEP, gentle=True, **{"from": n, "to": round(low, 2)}, **(dict(tail=into) if turn > .6 else {}))
            done.append(f"{m} at {[round(v) for v in tip]}: linked to {n}, {far-half:.0f} long, {low:.1f} up to {top:.1f}")
    return done, left


def old_edge(x, y, z):
    from collections import defaultdict
    from common import World
    from pe_original_ends import HIGH, holds, surface
    sys.path.append(str(ROOT/"tools/city-rules"))
    from earlier_roads import around  # roads this project built before the regions
    faces = surface(World((x-OLD, y-OLD, x+OLD, y+OLD)), (x, y), z, True)+[(f, "", 0) for f in around(x, y, OLD) if abs(sum(p[2] for p in f)/3-z) < HIGH]
    if any(holds(t, x, y) for t, _, _ in faces):
        return 0, (x, y), z, (1, 0)
    count, best = defaultdict(int), None
    key = lambda p: tuple(round(v*16) for v in p)
    for t, _, _ in faces:
        for i in range(3):
            count[frozenset((key(t[i]), key(t[(i+1) % 3])))] += 1
    for t, _, _ in faces:
        for i in range(3):
            a, b, c = t[i], t[(i+1) % 3], t[(i+2) % 3]
            d = hypot(b[0]-a[0], b[1]-a[1])
            if d < .5 or count[frozenset((key(a), key(b)))] > 1:
                continue
            nx, ny = (b[1]-a[1])/d, -(b[0]-a[0])/d
            if nx*(c[0]-a[0])+ny*(c[1]-a[1]) < 0:
                nx, ny = -nx, -ny  # into the road
            u = max(0., min(1., ((x-a[0])*(b[0]-a[0])+(y-a[1])*(b[1]-a[1]))/d/d))
            q = a[0]+(b[0]-a[0])*u, a[1]+(b[1]-a[1])*u
            far = hypot(q[0]-x, q[1]-y)
            if far < OLD and (q[0]-x)*nx+(q[1]-y)*ny > .7*far and (best is None or far < best[0]):
                best = far, q, a[2]+(b[2]-a[2])*u, [round(nx, 4), round(ny, 4)]
    return best


def main(region, write):
    from pe_highway import Under
    from pe_road_cut import ground_plan
    areas, nets = settings(ROOT, "road_areas"), settings(ROOT, "highways")
    area, net = areas[region], nets[region+"-highways"]
    pts = [p for l in (*net["lines"].values(), *area["add"].values()) for p in l["points"]]  # some regions have no highway of their own
    box = [min(p[0] for p in pts)-40, min(p[1] for p in pts)-40, max(p[0] for p in pts)+40, max(p[1] for p in pts)+40]
    store = ROOT/f"analysis/regions/{region}-highways/highway.pickle"
    solved = pickle.loads(store.read_bytes())["lines"] if store.exists() else None
    ground = Under(box, [ground_plan(ROOT, n)[0]/"plan.pickle" for n in net["ground"]])
    raised = abutments(area["add"], net["lines"], ground)
    below = under(area["add"], net["lines"], solved)
    done, left = connect(area["add"], net["lines"], solved, old_edge, ground, area.get("joined", ()))
    bent, tight = swing(area["add"], net["lines"], ground)
    print("\n".join(["MET   "+t for t in raised+below+done+bent]+["LEFT  "+t for t in left+tight]) or "nothing to connect")
    if write:
        save(ROOT, "road_areas", region, area)
        save(ROOT, "highways", region+"-highways", net)


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
