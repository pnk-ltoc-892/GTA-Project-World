"""Build the roads of config/connections.json over the ground as it is installed: connect_ends.py <region> [name ... | stage | install]

Every joining road is an embanked road of pe_highway.py: it lies on the ground, cuts nothing and changes no tile, so one small release
holds all of them. Both ends are found on the surfaces of the working copy: where the standing road stops, and the edge of the road it
goes to, with their heights. The surface is that of the road it leads on from, when one of our regions uses the same, else a plain one.
Writes the settings config/region_settings/<region>.json, and highway.pickle, trim.pickle and roads.pickle of the region.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import cos, floor, hypot, pi, sin
from multiprocessing import Pool
from pathlib import Path
from time import perf_counter
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
PLAN = ROOT/"config/connections.json"
CELL, HALF, INTO, LEVEL = 120, 5., .6, 3.5  # size of a piece of the world; half the road; how far it lies on the road it meets; same floor
PROCESSES = 4  # side by side; each opens the world for itself
STEEP = .15  # more than this isn't built
PLAIN = dict(texture="rctarroad", book="cheyene", surface=1, period=6.9)
TRACK = dict(texture="dirttracksgrass256", book="ce_ground01", surface=27, period=11.4)
REST = dict(lane=dict(texture="cos_hiwaymid_256", book="cheyene", surface=1, period=10.5), median=dict(texture="lncntrysideconcrete", book="leoredl", surface=1, period=8.),
            concrete=dict(texture="lncntrysideconcrete", book="leoredl", surface=1, period=8.), bank=dict(texture="soilmud0091_1_350", book="leoredl", surface=27, period=5.))
LOOSE = ("tree", "leaf", "bush", "palm", "shad", "wire", "fern", "branch", "bark", "fence", "lamp", "light", "sign", "hedge", "grassy", "plant")


class Standing:
    """The surfaces of the working copy, original and ours, opened piece by piece."""
    def __init__(self):
        import pe_map_game as game
        from classes import kind, tally
        from common import cached
        self.extras = game.installed()[0]
        votes = {a: b for a, b in tally(cached("sections.pickle", None)[0]).items() if b > 900}
        self.kind = lru_cache(None)(lambda t: kind(t, votes))
        self.worlds = {}

    def world(self, x, y):
        from complete import Installed
        key = floor(x/CELL), floor(y/CELL)
        if key not in self.worlds:
            if len(self.worlds) > 60:
                self.worlds.pop(next(iter(self.worlds)))
            near = {repr(q): q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in self.extras.get((floor(x/500)+a, floor(y/500)+b), ())}
            self.worlds[key] = Installed((key[0]*CELL-2, key[1]*CELL-2, key[0]*CELL+CELL+2, key[1]*CELL+CELL+2), list(near.values()))
        return self.worlds[key]

    @lru_cache(400000)
    def at(self, x, y):
        """[(height, texture, kind)] of the surfaces to stand on over a place, plants and small things left out."""
        w, up, down = self.world(x, y), [], []
        for z, look, place, turned, *_ in w.at(x, y):
            look = str(look).lower()
            if not any(v in look or v in str(w.names.get(place, ("",))[0]) for v in LOOSE):
                (up if turned > 0 else down).append((z, look, self.kind(look)))
        # some original roads near Jackalope city have their faces turned down; they carry cars all the same
        return up+[r for r in down if r[2] == "road" and all(abs(r[0]-q[0]) > 1.5 for q in up)]

    def road(self, x, y, z, level=LEVEL, kinds=("road",)):
        """(height, texture) of the road surface near a height, or None."""
        near = [r for r in self.at(round(x, 2), round(y, 2)) if abs(r[0]-z) < level]
        rows = [r for r in near if r[2] in kinds] or [r for r in near if "concrete" in r[1] or "runway" in r[1]]  # some roads of the original are plain concrete, and a road may lead onto an airfield
        return min(rows, key=lambda r: abs(r[0]-z))[:2] if rows else None

    def floor(self, x, y, z):
        """Height of the road at a traffic point, which itself lies up to 5 above it; the solid surface where no road is drawn."""
        near = self.road(x, y, z-2, 5.) or self.road(x, y, z, 14.)
        return near[0] if near else self.ground(x, y, z)

    def ground(self, x, y, z=None):
        """Height of the solid ground near a height: earth, roads and pavements. Other things standing there are not ground (see over)."""
        rows = [r for r in self.at(round(x, 1), round(y, 1)) if z is None or r[0] < z+LEVEL+2]
        return max((r[0] for r in rows if r[2] in ("natural", "road", "track", "walk")), default=max((r[0] for r in rows), default=-20.))

    def over(self, x, y, z):
        """Names of what stands in the way of a car on a road at this height."""
        w = self.world(x, y)
        return {str(w.names.get(h[2], ("?",))[0]) for h in w.at(x, y) if z+.4 < h[0] < z+4.5}


def last_road(standing, x, y, z, way, start, stop, step=.4, **kinds):
    """How far a road surface reaches along a way, from `start` on: (distance, height, texture) of its last place, or None."""
    best, d = None, start
    while d <= stop:
        r = standing.road(x+way[0]*d, y+way[1]*d, best[1] if best else z, **kinds)
        if r:
            best = d, *r
        elif best and d-best[0] > 2.5:
            break
        d += step
    return best


def rim(standing, x, y, z, way, start, stop, **kinds):
    """The place where a new road should begin on a standing one: so far along the way that it lies on the road over its whole width."""
    rows = [(o, last_road(standing, x-way[1]*o, y+way[0]*o, z, way, start, stop, **kinds)) for o in (-HALF+.5, -2.5, 0, 2.5, HALF-.5)]
    rows = [(o, r) for o, r in rows if r]
    if not rows:
        return None
    d = min(r[0] for _, r in rows)-INTO
    high = [standing.road(x+way[0]*d-way[1]*o, y+way[1]*d+way[0]*o, z, **kinds) for o, _ in rows]
    high = [h[0] for h in high if h] or [r[1] for _, r in rows]
    looks = Counter(r[2] for _, r in rows)
    return (round(x+way[0]*d, 2), round(y+way[1]*d, 2)), round(sum(high)/len(high)+.03, 3), looks.most_common(1)[0][0], round(max(high)-min(high), 2)


def unit(a, b):
    d = hypot(b[0]-a[0], b[1]-a[1]) or 1.
    return (b[0]-a[0])/d, (b[1]-a[1])/d


def loop_of(p, way, turn, side, r):
    """A turning loop like a P: on from the end of a road, round to one side, and square into its own beginning. Two lines of points."""
    f = way[0]*cos(turn)-way[1]*sin(turn), way[0]*sin(turn)+way[1]*cos(turn)
    n = -f[1]*side, f[0]*side
    start = p[0]+way[0]*6, p[1]+way[1]*6
    q = start[0]+f[0]*(r+16), start[1]+f[1]*(r+16)
    c = q[0]+n[0]*r, q[1]+n[1]*r
    arc = [(c[0]-n[0]*r*cos(a)+f[0]*r*sin(a), c[1]-n[1]*r*cos(a)+f[1]*r*sin(a)) for a in (k*pi/12 for k in range(19))]
    foot = q[0]-f[0]*r, q[1]-f[1]*r
    steps = [(start[0]+f[0]*d, start[1]+f[1]*d) for d in range(6, r+12, 6)]
    return [p, start, *steps, *arc[:13]], [*arc[12:], foot], (-n[0], -n[1])


def loop_lines(row, ends, standing):
    """The two lines of a turning loop on the most level ground beside the end, with what was found, or the reason why not."""
    end = min(ends, key=lambda e: hypot(e["at"][0]-row["a"][0], e["at"][1]-row["a"][1]))
    first = rim(standing, *end["at"][:2], standing.floor(*end["at"]), end["way"], -9, 30)
    if not first:
        return None, "no road surface at its beginning"
    p, zp, look, twist = first
    found = []
    for r in (row["loop"], 13):
        for side in (1, -1):
            for turn in (0, .5, -.5, 1., -1.):
                one, two, into = loop_of(p, end["way"], turn, side, r)
                high = [standing.ground(*q, zp+8) for q in [*one, *two]]
                taken = sum(any(k in ("road", "walk", "hard") and abs(h-zp) < 5 for h, _, k in standing.at(round(q[0]+u, 1), round(q[1]+v, 1))) for q in [*one[3:], *two] for u, v in ((5, 0), (-5, 0), (0, 5), (0, -5)))
                taken += 5*sum(hypot(q[0]-u, q[1]-v) < 8 for q in [*one, *two] for u, v in row.get("avoid", ()))
                things = sum(bool(standing.over(*q, h)) for q, h in zip([*one, *two], high))
                found.append((max(max(high)-zp, zp-min(high))+(0 if r == row["loop"] else 1.)+3*taken+3*things, one, two, into))
    cost, one, two, into = min(found, key=lambda v: v[0])
    if cost > 8:
        return None, f"no level ground for a loop: {cost:.1f}"
    zm = round(max(standing.ground(one[-1][0]+u, one[-1][1]+v, zp+8) for u in (-6, 0, 6) for v in (-6, 0, 6))+.2, 2)
    away = unit(one[-2], one[-1])
    pts = lambda line: [[round(v, 2) for v in q] for q in line]
    base = dict(profile="road", bend=1, exact=True, gentle=True, grade=.12)
    return {row["name"]: dict(base, points=pts(one), head=[round(v, 4) for v in end["way"]], tail=[round(v, 4) for v in away], **{"from": zp, "to": zm}),
            row["name"]+"-back": dict(base, points=pts(two), head=[round(v, 4) for v in away], **{"from": zm, "to": row["name"]})}, dict(look=look, twist=twist)


def line_of(row, ends, standing):
    """The settings of one joining road for pe_highway.py, with what was found at its ends, or the reason why not."""
    a, on = row["a"], row.get("on", "")  # on: "a", "b" or "ab": this side lies on a road that goes on, not at an end
    if "a" in on:
        z = standing.floor(*a, row["z"])
        way = unit(a, row.get("via", [row["b"]])[0])
        r = standing.road(*a, z)
        first = r and (tuple(a), round(r[0]+.03, 3), r[1], 0.)
    else:
        end = min(ends, key=lambda e: hypot(e["at"][0]-a[0], e["at"][1]-a[1]))
        z, way = standing.floor(*end["at"]), end["way"]
        first = rim(standing, *end["at"][:2], z, way, -9, 30)
    if not first:
        return None, "no road surface at its beginning"
    p, zp, look, twist = first
    zp = round(zp+row.get("lift", 0), 3)
    b = row["b"]
    if isinstance(b, str):
        return dict(profile="road", points=[list(p), [round(v, 2) for v in p]], bend=20, gentle=True, head=[round(v, 4) for v in way], **{"from": zp, "to": b}), dict(look=look, twist=twist)
    via = [tuple(v) for v in row.get("via", ())]
    other = next((e for e in ends if "b" not in on and hypot(e["at"][0]-a[0], e["at"][1]-a[1]) > 4 and hypot(e["at"][0]-b[0], e["at"][1]-b[1]) < 4), None)
    if other:
        into = -other["way"][0], -other["way"][1]
        second = rim(standing, *other["at"][:2], standing.floor(*other["at"]), other["way"], -9, 30)
    else:
        before = via[-1] if via else p
        into = unit(before, b)
        zb = standing.road(*b, zp, 14.)
        second = zb and ((tuple(b), round(zb[0]+.03, 3), zb[1], 0.) if "b" in on else rim(standing, *b, zb[0], (-into[0], -into[1]), -3, 26))
    if not second:
        return None, "no road surface where it should end"
    q, zq, look2, twist2 = second
    zq = round(zq+row.get("lift", 0), 3)
    long = hypot(q[0]-p[0], q[1]-p[1])
    lead = min(14., long*.3)
    pts = [p]
    straight = unit(p, via[0] if via else q)
    if way[0]*straight[0]+way[1]*straight[1] > .2 and long > 20:
        pts.append((p[0]+way[0]*lead, p[1]+way[1]*lead))
    pts += via
    if long > 20 and into[0]*straight[0]+into[1]*straight[1] > .2 or via:
        pts.append((q[0]-into[0]*lead, q[1]-into[1]*lead))
    pts.append(q)
    total = sum(hypot(v[0]-u[0], v[1]-u[1]) for u, v in zip(pts, pts[1:]))
    grade = max(.08, min(STEEP, 1.25*abs(zq-zp)/total))
    head = way if way[0]*straight[0]+way[1]*straight[1] > .5 else straight
    last = unit(pts[-2], q)
    tail = into if into[0]*last[0]+into[1]*last[1] > .5 else last
    if abs(zq-zp) > STEEP*total:
        return None, f"{abs(zq-zp):.1f} up over {total:.0f}"
    return dict(profile="road", points=[[round(v, 2) for v in q_] for q_ in pts], bend=20, gentle=True, grade=round(grade, 3), head=[round(v, 4) for v in head], tail=[round(v, 4) for v in tail], **{"from": zp, "to": zq}), dict(look=look, look2=look2, twist=max(twist, twist2))


def landing(standing, before, end, kinds=("road",)):
    """Where a planned road meets a standing one near its end: ((point, height, texture, twist), way into it), or None."""
    x, y = end
    u, v = unit(before, end)
    level = standing.ground(x, y)
    for d in (0, 3, 6, 9, 12, 15, 18, 21, 24):
        for turn in (0, .5, -.5, 1., -1., 1.6, -1.6) if d else (0,):
            q = x+(u*cos(turn)-v*sin(turn))*d, y+(u*sin(turn)+v*cos(turn))*d
            rows = [r for r in standing.at(round(q[0], 1), round(q[1], 1)) if (r[2] in kinds or "runway" in r[1]) and abs(r[0]-level) < 6]
            if not rows:
                continue
            z, into = min(rows, key=lambda r: abs(r[0]-level))[0], unit(before, q)
            b = q[0]+into[0]*3, q[1]+into[1]*3
            got = rim(standing, *b, z, (-into[0], -into[1]), -3, 30, **({} if kinds == ("road",) else {"kinds": kinds}))
            if got and hypot(got[0][0]-before[0], got[0][1]-before[1]) > 8:
                return got, into
    return None


def planned_line(row, standing):
    """The settings of a road of the plan (missing_roads.py), its ends brought to the roads that stand there, or the reason why not."""
    pts, track = [tuple(p) for p in row["points"]], row["kind"] == "track"
    kinds = ("road", "track") if track else ("road",)
    if sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(pts, pts[1:])) < 50 and len(pts) > 2:
        pts = [pts[0], pts[-1]]
    def back(line):
        """The place 24 before the end of a line, or its middle when it is short."""
        gone, (x, y) = 0., line[-1]
        for a, b in zip(line[::-1], line[-2::-1]):
            d = hypot(b[0]-a[0], b[1]-a[1])
            if gone+d >= 24:
                return a[0]+(b[0]-a[0])*(24-gone)/d, a[1]+(b[1]-a[1])*(24-gone)/d
            gone += d
        return line[0]
    out = dict(profile="lane" if track else "road", bend=25, gentle=True, grade=.2 if track else .13)
    note = {}
    for end in ("from", "to"):
        if isinstance(row.get(end), str):
            out[end] = row[end]
            continue
        line = pts[::-1] if end == "from" else pts
        got = landing(standing, back(line), line[-1], kinds)
        if not got:
            return None, f"no standing road at its {'beginning' if end == 'from' else 'end'}"
        (q, z, look, twist), into = got
        inner = [p for p in line[:-1] if hypot(p[0]-q[0], p[1]-q[1]) > 14 and (p[0]-q[0])*into[0]+(p[1]-q[1])*into[1] < 0] or [line[0]]
        line = [*inner, q]
        pts = line[::-1] if end == "from" else line
        out[end], note["look2" if end == "to" else "look"], note["twist"] = z, look, max(twist, note.get("twist", 0))
        out["head" if end == "from" else "tail"] = [round(-v, 4) for v in into] if end == "from" else [round(v, 4) for v in into]
    out["points"] = [[round(v, 2) for v in p] for p in pts]
    note.setdefault("look", note.get("look2", ""))
    if track:
        note["look"] = "track"
    return out, note


def known_looks():
    """{texture: look} of the road surfaces that our regions use already: their books and lengths are proven."""
    from pe_settings import settings
    out = {"track": TRACK}
    for name, area in {**settings(ROOT, "highways"), **settings(ROOT, "road_areas")}.items():
        for kind in ("street", "road", "highway"):
            look = area.get("looks", {}).get(kind)
            if look and "texture" in look:
                out.setdefault(look["texture"].lower(), {k: look[k] for k in ("texture", "book", "surface", "period") if k in look})
    return out


def known_light(looks):
    """The brightness, by day and night, that finished regions gave to the picture books these looks use."""
    from pe_settings import settings
    out, books = {}, {v["book"] for v in looks.values()}
    for area in [*settings(ROOT, "road_areas").values(), *settings(ROOT, "highways").values()]:
        out.update({b: v for b, v in area.get("light", {}).items() if b in books and b not in out})
    return out


def meet(line, main):
    """Where a short road that joins another new one meets its middle line, square to it."""
    from pe_raised_links import foot
    p = line["points"][0]
    far = [p[0]+line["head"][0]*400, p[1]+line["head"][1]*400]
    q = min((foot([p[0]+line["head"][0]*d, p[1]+line["head"][1]*d], main["points"]) for d in range(5, 200, 5)), key=lambda f: f[0])[2]
    del far
    return [list(p), [round(v, 2) for v in q]]


def lifted(rows, near=14., by=.05):
    """Two joins that share an end lie on each other there: each later one a little higher, so that the picture doesn't flicker."""
    seen, out = [], []
    for r in rows:
        spots = [r[k] for k in "ab" if k in r and not isinstance(r[k], str)]
        n = max((m+1 for q, m in seen for s in spots if hypot(q[0]-s[0], q[1]-s[1]) < near), default=0)
        seen += [(s, n) for s in spots]
        out.append(dict(r, lift=round(n*by, 3)) if n else r)
    return out


def groups_of(rows):
    """The joins that must be solved together, neighbours after each other so that they share what is opened."""
    own = {r["name"]: r for r in rows}
    out = defaultdict(list)
    for r in rows:
        other = r.get("to") if "points" in r else r.get("b")
        while isinstance(other, str) and other in own and isinstance(own[other].get("to"), str) and own[other]["to"] in own and own[other]["to"] != r["name"]:
            other = own[other]["to"]
        out[other if isinstance(other, str) and other in own else r["name"]].append(r)
    where = lambda r: r["a"] if "a" in r else r["points"][0]
    return sorted(([own[k], *(r for r in v if r["name"] != k)] for k, v in out.items()), key=lambda g: (floor(where(g[0])[0]/500), where(g[0])[1]))


WORK = {}
PARTS = {"12-connections": dict(rows="joins", title="Joining roads", stem="join", numbers=[140600, 142599], streets=[120900, 120949]),
         "13-missing-roads": dict(rows="planned", title="Missing roads", stem="miss", numbers=[142600, 142929], streets=[120950, 120999]),
         "21-last-roads": dict(rows="last", title="Last roads: way into Vice City, airfields", stem="last", numbers=[129100, 129299], streets=[120860, 120869])}


def ready():
    import dead_ends
    WORK.update(standing=Standing(), ends=json.loads(dead_ends.OUT.read_text("utf-8")), looks=known_looks())


def solved_group(rows):
    """One join, with those that end on it: (lines, notes, reasons, faces, what pe_highway keeps of a line, looks used, seconds)."""
    from pe_highway import solve
    began, standing, looks = perf_counter(), WORK["standing"], WORK["looks"]
    lines, notes, failed, faces, kept, used = {}, {}, {}, [], {}, {}
    for row in rows:
        if "loop" in row:
            line, note = loop_lines(row, WORK["ends"], standing)
            if line is None:
                failed[row["name"]] = note
            else:
                lines.update(line), notes.update({n: dict(note) for n in line})
            continue
        line, note = planned_line(row, standing) if "points" in row else line_of(row, WORK["ends"], standing)
        if line is None:
            failed[row["name"]] = note
        else:
            lines[row["name"]], notes[row["name"]] = line, note
    for n in [n for n, l in lines.items() if isinstance(l.get("to"), str) and not n.endswith("-back")]:
        if lines[n]["to"] in lines and "points" in next(r for r in rows if r["name"] == n):
            continue  # planned up to the middle of the other road
        if lines[n]["to"] in lines:
            lines[n]["points"] = meet(lines[n], lines[lines[n]["to"]])
        else:
            failed[n] = "the road it joins isn't built"
            del lines[n], notes[n]
    if lines:
        top = max(v for l in lines.values() for v in (l.get("from"), l.get("to")) if isinstance(v, float))+12
        try:
            _, got, made, _ = solve(ROOT, "", lambda x, y: standing.ground(x, y, top), dict(lines=lines, looks={**REST, "road": PLAIN}))
        except (ValueError, IndexError, ZeroDivisionError, KeyError) as error:
            failed.update({n: f"not solved: {error!r}" for n in lines})
            return {}, {}, failed, [], {}, {}, perf_counter()-began
        first = notes[next(iter(lines))]
        look = looks.get(first["look"]) or looks.get(first.get("look2", "")) or PLAIN
        name = "road" if look == PLAIN else "road-"+look["texture"].lower()
        used[name] = look
        faces = [dict(f, look=name if f["look"] == "road" else f["look"]) for f in made]
        for n, v in got.items():
            kept[n] = dict(points=[(*p, z) for p, z in zip(v.pts, v.z)], dirs=v.dirs, kind=v.kind, half=v.shape["half"], halves=[v.half(k) for k in range(len(v.s))], high=v.high, open=v.open, ground=v.ground)
            notes[n].update(long=round(v.s[-1]), steep=round(v.steep, 3), high=round(max(a-b for a, b in zip(v.z, v.mean)), 1), buried=len(v.buried), surface=look["texture"])
            things = Counter()
            for k in range(1, len(v.pts)-1):
                things.update(set().union(*(standing.over(*v.place(k, o), v.z[k]) for o in (-4.5, -2.2, 0, 2.2, 4.5))))
            if things:
                notes[n]["over"] = dict(things.most_common(4))
    return lines, notes, failed, faces, kept, used, perf_counter()-began


def stage(region):
    """Pack the roads as one release on what is installed now; our own trees, lamps and poles that stand in their way go with it."""
    import pe_road_cut as cut
    import pe_tile_release as release
    from pe_make_way import MOST, unwanted, without
    from pe_settings import settings
    found = json.loads((ROOT/f"analysis/regions/{region}-highways/object_clear.json").read_text("utf-8"))["found"]
    onto = {n for r in json.loads(PLAN.read_text("utf-8"))[PARTS[region]["rows"]] for n in r.get("onto", ())}  # the bridge a road leads onto touches it, as it should
    found = [f for f in found if f["ours"] or f["name"] not in onto]
    todo = unwanted(found)+[f for f in found if f["ours"] and f["touch"] and f["kind"] in ("lamp", "pole", "sign")]
    if sum(f["kind"] == "building" for f in todo) > MOST or any(f["touch"] and f["kind"] == "building" and not f["ours"] for f in found):
        raise SystemExit("Buildings stand in the way: move the road")
    loaded, lists, taken = release.parent_of(ROOT), {}, []
    for path in loaded[1].manifest["coverage"]["regions"]["files"]:
        if path.endswith(".ipl"):
            new, rows = without(loaded[1].payloads[path], [(f["name"], *f["at"][:2]) for f in todo if f["ours"] in path])
            if rows:
                lists[path], taken = new, taken+rows
    built, extra, unlisted, further = cut.network(ROOT, f"{region}-highways", loaded[1].payloads)
    lines = settings(ROOT, "highways")[f"{region}-highways"]["lines"]
    package = release.stage(ROOT, region, {}, {k.removeprefix("h"): v for k, v in extra.items()}, dict(title=PARTS[region]["title"], roads=len(lines), model_ids=[built[0]["id"], built[-1]["lod_id"]], taken=[[p[1], *map(float, p[3:6])] for p in taken]), loaded, unlisted, {**further, **lists})
    print("staged", package.name[:12], len(lines), "roads,", len(built), "models", built[0]["id"], "to", built[-1]["lod_id"], ";", len(todo), "objects in the way,", len(taken), "rows taken")


def shapes(lines):
    """The new roads for the Real-map (pe_real_map.py)."""
    flat = lambda v: [[round(float(c), 1) for c in p[:2]] for p in v["points"]]
    return [dict(kind="brown" if n.startswith("track-") else "road", line=flat(v), width=8 if n.startswith("track-") else round(2*v["half"], 1)) for n, v in lines.items()]


def real_map(region):
    lines = pickle.loads((ROOT/f"analysis/regions/{region}-highways/highway.pickle").read_bytes())["lines"]
    file = ROOT/f"analysis/real_map/shapes/{region}.json"
    file.write_text(json.dumps(shapes(lines)), "utf-8")
    print(len(lines), "roads for the Real-map")


def install(region):
    """Everything in one go: the original engine limits, pack, install, traffic, our limits again."""
    from pe_patch import step
    if "gta_sa.exe" in __import__("subprocess").run(["tasklist"], capture_output=True, text=True).stdout.lower():
        raise SystemExit("Close the game first")
    good = step("pe_engine_limits.py", "restore")
    try:
        good = good and step("city-rules/connect_ends.py", region, "stage") and step("pe_region_install.py", "install", region) and step("pe_paths.py", "install")
    finally:
        limits = step("pe_engine_limits.py", "install")  # whatever happened: without them the game stops while loading
    if good:
        real_map(region)
    return good and limits


def main(region, only=()):
    began = perf_counter()
    rows = json.loads(PLAN.read_text("utf-8"))[PARTS[region]["rows"]]
    rows = [r for r in (lifted(rows) if PARTS[region]["rows"] == "joins" else rows) if not r.get("leave") and (not only or r["name"] in only)]
    jobs, lines, notes, failed, faces, solved, used, slow = groups_of(rows), {}, {}, {}, [], {}, {}, []
    with Pool(min(PROCESSES, len(jobs)), ready) as pool:
        for job, (a, b, c, d, e, f, took) in zip(jobs, pool.imap(solved_group, jobs, 3)):  # in order: the same result every time
            lines.update(a), notes.update(b), failed.update(c), solved.update(e), used.update(f)
            faces += d
            slow.append((round(took, 1), job[0]["name"]))
            print(f"{perf_counter()-began:.0f} s {job[0]['name']} took {took:.1f}", file=sys.stderr, flush=True)
    print("slowest:", *sorted(slow)[-4:])
    folder = ROOT/"analysis/regions"
    (folder/region).mkdir(parents=True, exist_ok=True)
    (folder/f"{region}-highways").mkdir(parents=True, exist_ok=True)
    looks_ = {**REST, "road": PLAIN, **used}
    kept = {n: l for n, l in lines.items() if n in solved}
    net = dict(title=PARTS[region]["title"], lines=kept, looks=looks_, light=known_light(looks_), trim=dict(parts={}), interchanges=[], ground=[], streets=region, stem=PARTS[region]["stem"]+"rd", model_ids=PARTS[region]["numbers"])
    area = dict(title=PARTS[region]["title"]+": streets", plan=[], box=[0, 0, 1, 1], add={}, leads={}, stem=PARTS[region]["stem"]+"st", model_ids=PARTS[region]["streets"], network=f"{region}-highways", looks={"street": PLAIN, "road": PLAIN}, light=known_light(looks_), meets=True)
    (ROOT/f"config/region_settings/{region}.json").write_text(json.dumps(dict(road_areas={region: area}, highways={f"{region}-highways": net}, region_builds={}, paths=dict(areas=[dict(area=region, leave=sorted(r["name"] for r in json.loads(PLAN.read_text("utf-8"))[PARTS[region]["rows"]] if r.get("traffic") is False), one_way={}, joins={}, raised=f"{region}-highways", unbuilt=[], ends=True, anywhere=True)])), indent=1)+"\n", "utf-8", newline="\n")
    (folder/f"{region}-highways/highway.pickle").write_bytes(pickle.dumps(dict(area=net, faces=faces, lines=solved), 4))
    (folder/f"{region}-highways/trim.pickle").write_bytes(pickle.dumps([], 4))
    (folder/region/"roads.pickle").write_bytes(pickle.dumps(dict(area=area, new=dict(points=[], weights=[]), changed={}, faces=[], moved=[], rim=[], bridges=[], edges={}, nodes=[]), 4))
    (folder/region/"notes.json").write_text(json.dumps(notes, indent=0), "utf-8")
    (folder/region/"failed.json").write_text(json.dumps(failed, indent=0), "utf-8")
    for n, v in sorted(notes.items(), key=lambda q: -q[1].get("high", 0)):
        print(f"{n}: {v}")
    for n, why in failed.items():
        print("NOT BUILT", n, "|", why)
    print(len(solved), "joining roads,", round(sum(notes[n]["long"] for n in solved)/1000, 2), "km,", len(faces), "faces;", len(failed), "not built")


if __name__ == "__main__":
    if sys.argv[2:] == ["install"]:
        raise SystemExit(0 if install(sys.argv[1]) else 1)
    if sys.argv[2:] == ["map"]:
        raise SystemExit(real_map(sys.argv[1]))
    stage(sys.argv[1]) if sys.argv[2:] == ["stage"] else main(sys.argv[1], sys.argv[2:])
