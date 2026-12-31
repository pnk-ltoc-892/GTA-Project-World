"""Finish the half-built roads of a region: half_built.py <region> [--write]          (first step of "roads")

The plan calls a road half built where the pause map's line runs partly beside every surface (config/layout_choices.json, "finish").
Most of these stand after all, a little beside the line. Each break is looked at on the ground and gets one verdict:
  stands      a road, or a strip that looks like one, runs along within 30 of the line
  nowhere     the line ends in the open there: neither the original nor a new road of ours waits to be joined. Also everything
              in a region the owner removed
  open        a track that fades out on open land and goes on behind it: one drives across
  block       a street through a block of the original that has its own ground: the plan's line is wrong there, not the block
  in the way  something stands there
  steep       the two ends lie too far apart in height
  cut         our own ground lies there: a piece of ordinary road between the two ends. Where the original left an open slot for the
              road, it follows the middle of the slot, not the map's line
  by hand     a highway, whose width and halves a short road can't replace, or a road set by hand
  raised      original ground: a raised piece from one cut end to the other, which cuts nothing
"cut" and "raised" pieces go into the region's settings as fix-<road>-<n>. A cut one begins and ends on the edge of the standing roads, at their
height ("leads"), and pe_curves.py leaves it where it is. What is set by hand (same name, or the road under "by_hand" of the area) stays as it is.
Writes analysis/regions/<region>/half-built.json: every half-built road with its verdict, so that none gets lost.
"""
from collections import Counter
from math import hypot
import gzip
import json
import pickle
import sys

from base import ROOT
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
STEP, SIDE, LEAST = 6., 30, 9.  # places looked at along the line; how far beside it; a shorter break is none
SLOT = 8., 34.  # width of an open slot that was left for a road
ROOM = 9.  # from the middle of our road to the edge of original ground
SHORT, STEEP = 26., .16  # a shorter piece can't be cut; steeper than this isn't built
END = 26.  # how far from its line's end a standing road may lie
OURS = 40.  # the same for a new road of ours, whose end pe_curves.py may have moved
PLANTS = ("tree", "leaf", "bush", "palm", "shad", "wire", "fern", "branch", "bark")


def runs(flags, long):
    """[(first, last)] of the stretches without a flag, at least LEAST long. long: length that each place stands for."""
    out, start = [], None
    for i, f in enumerate([*flags, True]):
        if not f and start is None:
            start = i
        elif f and start is not None:
            if sum(long[start:i]) >= LEAST:
                out.append((start, i-1))
            start = None
    return out


def strip(row, most=16.):
    """Textures that lie as a strip across a line: 3 to `most` wide, with something else on both sides. row: [(offset, texture)]."""
    found, at = set(), 0
    while at < len(row):
        end = at
        while end+1 < len(row) and row[end+1][1] == row[at][1]:
            end += 1
        if at and end+1 < len(row) and row[at][1] and 3 <= row[end+1][0]-row[at][0] <= most:
            found.add(row[at][1])
        at = end+1
    return found


def middle(free, near=0.):
    """Where a road fits across a line: (offset, width of the slot or None). free: {offset: whether our own ground lies there and no
    original}. In a slot its middle; beside one edge of original ground ROOM away from it."""
    offs = sorted(free)
    inside_ = [o for o in offs if free[o]]
    if not inside_:
        return None, None
    o = min(inside_, key=lambda v: abs(v-near))
    i = j = offs.index(o)
    while i and free[offs[i-1]]:
        i -= 1
    while j+1 < len(offs) and free[offs[j+1]]:
        j += 1
    low, high = offs[i], offs[j]
    shut = i > 0, j+1 < len(offs)
    if all(shut) and high-low <= SLOT[1]:
        return ((low+high)/2, high-low) if high-low >= SLOT[0] else (None, None)
    if shut[0]:
        near = max(near, low+ROOM)
    if shut[1]:
        near = min(near, high-ROOM)
    return near, None


def even(values, rounds=3):
    """Offsets along a line without jumps from place to place."""
    v = list(values)
    for _ in range(rounds):
        v = [v[0], *((a+2*b+c)/4 for a, b, c in zip(v, v[1:], v[2:])), v[-1]] if len(v) > 2 else v
    return v


class Land:
    """What lies round a road: the original, and our own ground plans."""
    def __init__(self, points, plans):
        from common import World
        self.world = World((min(p[0] for p in points)-60, min(p[1] for p in points)-60, max(p[0] for p in points)+60, max(p[1] for p in points)+60))
        self.plans = plans

    def original(self, x, y, near=None):
        """(height, texture, kind) of the ground, without plants and what stands high above it."""
        rows = [(h[0], str(h[1]).lower(), self.world.names[h[2]][1]) for h in self.world.at(x, y) if not any(w in str(h[1]).lower() for w in PLANTS) and self.world.names[h[2]][1] != "vegetation"]
        return min(rows, key=lambda r: abs(r[0]-near)) if rows and near is not None else max(rows, default=None)

    def own(self, x, y):
        return next((z for g in self.plans if (z := g.under(x, y)[0]) is not None), None)

    def road(self, x, y):
        import earlier_roads  # those of the finished regions
        from pe_original_ends import roads
        return any(self.world.names[h[2]][1] == "road" or str(h[1]).lower() in roads() for h in self.world.at(x, y)) or bool(earlier_roads.heights(x, y))


def end_of_ours(lines, x, y, z, level=6.):
    """(point, height) of the nearest end of one of our own new roads within OURS of a place, or None. A road that leads on from it doesn't
    end in the open. lines: [{"points", "heights"}]"""
    found = [(hypot(p[0]-x, p[1]-y), list(map(float, p[:2])), h) for l in lines if len(l.get("heights") or ()) == len(l["points"]) for p, h in ((l["points"][0], l["heights"][0]), (l["points"][-1], l["heights"][-1]))]
    d, p, h = min((q for q in found if abs(q[2]-z) < level), default=(OURS, None, None), key=lambda q: q[0])
    return (p, h) if d < OURS else None


def judge(name, r, land, mask, old_edge, find, ours=()):
    """[dict(verdict, at, long, and the new line)] for the breaks of one road. ours: our own new roads, which it may lead on from."""
    from gap_survey import walk
    spots, kind, out = list(walk([p[:2] for p in r["points"]], STEP)), r["kind"], []
    heights = [min(r["points"], key=lambda p: hypot(p[0]-q[0], p[1]-q[1]))[2] for q in spots]
    flags = [any(land.road(x-dy*o, y+dx*o) for o in (0, -5, 5, -10, 10)) or bool(mask.beside(x, y, dx, dy, 12) & {1, 2}) for x, y, dx, dy, _ in spots]
    for n, (a, b) in enumerate(runs(flags, [q[4] for q in spots])):
        part, z = spots[a:b+1], heights[a:b+1]
        row = dict(at=[round(v) for v in part[len(part)//2][:2]], long=round(sum(q[4] for q in part)))
        out.append(row)
        def say(verdict, why=""):
            row.update(verdict=verdict, why=why)
        looks = Counter()
        for (x, y, dx, dy, _), h in zip(part, z):
            line = [(o, (land.original(x-dy*o, y+dx*o, h) or (0, "", ""))) for o in range(-SIDE, SIDE+1, 2)]
            looks.update(strip([(o, t[1]) for o, t in line]) | ({"a road"} if any(t[2] == "road" for _, t in line) else set()))
        if looks and (best := looks.most_common(1)[0])[1] >= .6*len(part):
            say("stands", best[0])
            continue
        def meets(end):
            i, j = (a, 0) if end == 0 else (b, len(spots)-1)
            if i != j:
                return True  # the road goes on there
            e = old_edge(*spots[j][:2], heights[j])
            return e is not None and e[0] < END or kind in ("road", "street", "track") and end_of_ours(ours, *spots[j][:2], heights[j]) is not None
        if not (meets(0) and meets(-1)):
            say("nowhere", "ends in the open")
            continue
        rows = []
        for (x, y, dx, dy, d), h in zip(part, z):
            free = {o: land.own(x-dy*o, y+dx*o) is not None and land.original(x-dy*o, y+dx*o) is None for o in range(-24, 25, 2)}
            o, wide = middle(free)
            rows.append(None if o is None else (x, y, dx, dy, o, wide, d))
        best, run = [], []
        for q in [*rows, None]:
            if q is None:
                best, run = max(best, run, key=len), []
            else:
                run.append(q)
        if sum(q[6] for q in best) >= SHORT and sum(q[6] for q in best) >= .5*row["long"]:
            offs = even([q[4] for q in best])
            pts = [[round(x-dy*o, 1), round(y+dx*o, 1)] for (x, y, dx, dy, *_), o in zip(best, offs)]
            tips, held, high = [], [], [land.own(*p) for p in pts]
            for end in (0, -1):
                e = old_edge(*pts[end], high[end] or z[0])
                held.append(not (e and e[0] < END) and end_of_ours(ours, *pts[end], high[end] or z[0]) or None)
                if held[-1]:  # it joins a road of ours there, so nothing holds it to an old one
                    tips.append(held[-1])
                    continue
                tips.append((list(map(float, e[1])), e[2]) if e and e[0] < 2*END else None)
            keep = [i for i in range(len(pts)) if all(t is None or hypot(t[0][0]-pts[i][0], t[0][1]-pts[i][1]) > 12 for t in tips)][::3]  # the last stretch runs straight on to the edge
            pts, high = [pts[i] for i in keep], [high[i] for i in keep]
            if tips[0]:
                pts, high = [tips[0][0], *pts], [tips[0][1], *high]
            if tips[1]:
                pts, high = [*pts, tips[1][0]], [*high, tips[1][1]]
            slot = [q[5] for q in best if q[5]]
            # "lead": a street without pavement of its own, which would lie across the pavement and the lanes of the streets it joins
            line = dict(type="track" if kind == "track" else "road" if slot or kind == "road" else "lead", points=[[round(v, 2) for v in p] for p in pts], heights=[round(h, 2) for h in high], curved=True)
            row.update(line=line, name=f"fix-{name.lower()}-{n+1}", leads=[[*(round(v, 2) for v in t[0]), round(t[1], 2)] for t, h in zip(tips, held) if t and not h])
            say("cut", f"slot {sum(slot)/len(slot):.0f} wide" if slot else "")
            continue
        seen = [land.original(x, y, h) for (x, y, *_), h in zip(part, z)]
        if kind == "track":
            say("open", "the land there can be driven")
            continue
        if kind in ("highway", "ramp") and row["long"] > 40:
            say("by hand", f"{kind}: join the two ends with a line of their width in the highway settings")
            continue
        if kind == "street":
            say("block", (seen[len(seen)//2] or ("", "no ground"))[1])
            continue
        ends = []
        for end, i in ((0, a), (-1, b)):
            q = find([p[:2] for p in r["points"]] if (i == 0 or i == len(spots)-1) else [s[:2] for s in (spots[i:] if end == 0 else spots[:i+1])], [heights[i]]*2, end) if b-a > 1 else None
            if q:
                into = q["way"]
                ends.append((q["at"], sum(q["z"])/2, into, q["wide"]))
            else:
                e = old_edge(*spots[i][:2], heights[i])
                ends.append((e[1], e[2], e[3], None) if e else None)
        if None in ends:
            say("nowhere", "no road's edge found")
            continue
        (p, zp, ip, wp), (q, zq, iq, wq) = ends
        inner = [[round(x, 1), round(y, 1)] for x, y, *_ in part if min(hypot(x-e[0], y-e[1]) for e in (p, q)) > 20][::3]
        pts = [[round(v, 2) for v in p[:2]], *inner, [round(v, 2) for v in q[:2]]]
        long = sum(hypot(u[0]-v[0], u[1]-v[1]) for u, v in zip(pts, pts[1:]))
        if abs(zp-zq) > STEEP*long:
            say("steep", f"{abs(zp-zq):.0f} up over {long:.0f}")
            continue
        tall = [h for x, y, *_ in part for h in land.world.at(x, y) if zp-1 < h[0]-(zq-zp)/2 and h[0] > max(zp, zq)+3 and not any(w in str(h[1]).lower() for w in PLANTS)]
        if len(tall) > 1:
            say("in the way", str(land.world.names[tall[0][2]][0]))
            continue
        line = dict(profile="road", points=pts, bend=25, gentle=True, head=[round(-v, 4) for v in ip], tail=[round(v, 4) for v in iq], **{"from": round(zp, 2), "to": round(zq, 2)})
        row.update(line=line, name=f"fix-{name.lower()}-{n+1}")
        say("raised", f"{long:.0f} long, {zp:.1f} to {zq:.1f}")
    return out or [dict(verdict="stands", why="no break of 9 or more", at=[round(v) for v in spots[len(spots)//2][:2]], long=0)]


def joint(q, short=15., level=.5):
    """A gap of a few steps between two ends of the same height is a joint of a road that stands: a deck there would lie on top of it."""
    line = q.get("line", {})
    if q["verdict"] != "raised" or abs(line.get("from", 0)-line.get("to", 99)) > level or sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(line["points"], line["points"][1:])) > short:
        return q
    return dict({k: v for k, v in q.items() if k not in ("line", "name")}, verdict="stands", why="a joint of the standing road")


def dry(q, lowest=1.):
    """A piece that would be dug into the bed of a river or the sea is no road: it needs a bridge."""
    if q["verdict"] != "cut" or sum(h < lowest for h in q["line"]["heights"]) < 2:
        return q
    return dict({k: v for k, v in q.items() if k not in ("line", "name", "leads")}, verdict="by hand", why="under water: needs a bridge, or a bridge of ours beside it is this road")


def kept(q, removed):
    """Nothing is built in a region the owner removed. removed(x, y): whether a place lies in one."""
    if not removed(*q["at"]):
        return q
    return dict({k: v for k, v in q.items() if k not in ("line", "name", "leads")}, verdict="nowhere", why="in a region the owner removed")


def main(region, write):
    from pe_map_regions import choice, region_at
    from ground_plans import names
    from pe_map_build import Mask
    from pe_original_ends import find
    from pe_raised_links import old_edge
    from pe_road_cut import Ground, ground_plan
    from pe_settings import save, settings
    plans = {r["id"]: r.get("of") or r["id"] for r in json.loads((ROOT/"config/region_plans.json").read_text("utf-8")).get("parts", ())}
    whole = plans.get(region, region)
    regions = json.loads((ROOT/"config/layout_choices.json").read_text("utf-8"))["regions"]
    chosen = regions.get(whole) or regions.get("10-redland-and-leftovers" if region.startswith("10") else "07-basin-port-shore" if region.startswith("07") else region, {})
    if whole != region:  # what was decided for this part alone since
        chosen = {**chosen, **regions.get(region, {})}
    rich = {r["id"]: r for r in json.loads(gzip.open(ROOT/f"data/region-plans/{region}.json.gz").read())["routes"]}
    area, net = settings(ROOT, "road_areas")[region], settings(ROOT, "highways")[region+"-highways"]
    table, mask, known = json.loads((ROOT/"data/region-plans/ground_plans.json").read_text("utf-8")), Mask(), {}
    def ground(name):
        if name not in known:
            known[name] = Ground(pickle.loads((ground_plan(ROOT, name)[0]/"plan.pickle").read_bytes()))
        return known[name]
    done, hand = {}, set(area.get("by_hand", ()))
    gone = {int(k) for k, v in choice().items() if v == "remove"}
    removed = lambda x, y: region_at(x, y) in gone
    ours = [l for n, l in area["add"].items() if not n.startswith("fix-")]
    left_out = {i for i, v in chosen.items() if v[0] in ("leave out", "stands", "beside", "look")}
    for i in sorted(i for i, r in rich.items() if r["state"] == "partly built" and r["kind"] not in ("rail", "runway") and i not in left_out and (r["kind"] in ("highway", "ramp") or i in chosen)):  # highways are not in the list of choices: all of them stay
        r = rich[i]
        if i in hand:
            done[i] = [dict(verdict="by hand", why="set in the by-hand file", at=[round(v) for v in r["points"][len(r["points"])//2][:2]], long=0)]
            continue
        plan = names(r["points"], table)
        done[i] = judge(i, r, Land(r["points"], [ground(n) for n in plan]), mask, old_edge, find, ours)
        done[i] = [kept(dry(joint(q)), removed) for q in done[i]]
        for q in done[i]:
            if q["verdict"] == "cut" and q["name"] not in area["add"]:
                area["add"][q["name"]] = q["line"]
                area["leads"].update({f"{q['name']} {k}": e for k, e in zip("ab", q["leads"])})
                area["leads_round"] = True
                area["plan"] = sorted({*area["plan"], *names(q["line"]["points"], table)})
            elif q["verdict"] == "raised" and q["name"] not in net["lines"]:
                net["lines"][q["name"]] = q["line"]
                net["ground"] = sorted({*net["ground"], *plan})
    for i, rows in done.items():
        for q in rows:
            print(f"{q['verdict']:10} {i} {rich[i]['kind']}, {q['long']} missing at {q['at'][0]}, {q['at'][1]}: {q['why']}")
    count = Counter(q["verdict"] for rows in done.values() for q in rows)
    print(len(done), "half-built roads:", dict(count))
    folder = ROOT/"analysis/regions"/region
    folder.mkdir(parents=True, exist_ok=True)
    (folder/"half-built.json").write_text(json.dumps(done, indent=0), "utf-8")
    if write:
        save(ROOT, "road_areas", region, area)
        save(ROOT, "highways", region+"-highways", net)


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
