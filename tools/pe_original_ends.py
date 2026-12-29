"""Find where original roads stop, so that ours can go on from there: pe_original_ends.py <network> [--write]

For every open end of a raised road (config settings "highways") the nearest cut end of an original road surface is looked
for: its middle, width, height and direction, measured from the edge of the original faces. --write puts the end exactly
there, with "from"/"to" as the height and "head"/"tail" as the direction. Ends without one are named; those meet streets
of the same region, or need a look.
"""
from collections import defaultdict
from functools import lru_cache
from math import cos, hypot, radians
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
from pe_settings import save, settings  # noqa: E402

FAR, SIDE, TURN, HIGH, LEVEL = 75., 32., 50., 9., 3.  # how far from the planned end, how far beside the line, how much turned; how much higher or lower: looked at, and accepted
LEAST, FLAT = 5., .8  # narrowest road; upward part of a road face's direction
WELD = 16  # corners closer than 1/16 are one


ALSO = {"doroga_toportwash", "doroga_toportwash2", "sg_rodoviabordav3", "hiwayinside_256", "hiwayinside2_256", "hiwayinside4_256", "hiwayinside5_256", "hiwayoutside_256", "vgsnhighway.hiwayoutside_256", "vegasdirtyroad1_256", "vegasdirtyroad2_256",
        "lahillsroadscoast_tar_1line256hv", "road3_256", "dt2s_road", "der_paveroad_ruined", "key_road", "new road", "tar_1linetrans", "tar_1linetransfst", "tar_1line256hvtodirt", "tar_1line128hv", "phx_hiwaydirt", "cos_hiwayinsdirt", "dt_road22",
        "road_whiteline256hvclear", "pr_hiwayrd1b", "pr_hiwayrd1c", "roadnew4blend_256", "road_mostother"}  # lanes outside the cities, found on road models


@lru_cache(None)
def roads():
    """Textures the original roads use for lanes."""
    from pe_neighbourhoods import settings as rule_book
    book = {t.lower() for c in rule_book()["cities"].values() for t in c["road"]}
    looks = settings(ROOT, "highways")
    return book | ALSO | {k["texture"].lower() for n in looks.values() for name, k in n.get("looks", {}).items() if name in ("lane", "road", "median")}


def surface(world, near, z, both=False):
    """Road faces around a place: [(three corners, texture, placement)]. both: also faces wound the other way, which the game draws too."""
    out, seen = [], set()
    for cell in world.cells.values():
        for f in cell:
            if id(f) in seen or f[3].lower() not in roads():
                continue
            seen.add(id(f))
            a, b, c = f[:3]
            u, v = [q-p for p, q in zip(a, b)], [q-p for p, q in zip(a, c)]
            n = u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]
            size = hypot(*n)
            if size < 1e-6 or (abs(n[2]) if both else n[2])/size < FLAT or abs((a[2]+b[2]+c[2])/3-z) > HIGH or min(hypot(p[0]-near[0], p[1]-near[1]) for p in (a, b, c)) > FAR+30:
                continue
            out.append(((a, b, c), f[3].lower(), f[4]))
    return out


def holds(tri, x, y):
    (ax, ay, _), (bx, by, _), (cx, cy, _) = tri
    d = [(bx-ax)*(y-ay)-(by-ay)*(x-ax), (cx-bx)*(y-by)-(cy-by)*(x-bx), (ax-cx)*(y-cy)-(ay-cy)*(x-cx)]
    return min(d) > -1e-3 or max(d) < 1e-3


def rims(faces, way):
    """Cut ends that face against a direction of travel: [(middle, width, height left, height right, (dx, dy) into the road, texture, placement)]."""
    key = lambda p: tuple(round(v*WELD) for v in p)
    count, edges = defaultdict(int), []
    for tri, texture, place in faces:
        for i in range(3):
            a, b = tri[i], tri[(i+1) % 3]
            count[frozenset((key(a), key(b)))] += 1
            edges.append((a, b, tri[(i+2) % 3], texture, place))
    open_ = []
    for a, b, c, texture, place in edges:
        d = hypot(b[0]-a[0], b[1]-a[1])
        if count[frozenset((key(a), key(b)))] > 1 or d < .2:
            continue
        nx, ny = (b[1]-a[1])/d, -(b[0]-a[0])/d
        if nx*(c[0]-a[0])+ny*(c[1]-a[1]) > 0:
            nx, ny = -nx, -ny  # away from the face
        if nx*way[0]+ny*way[1] > -cos(radians(TURN)):
            continue
        x, y, z = (a[0]+b[0])/2+nx*.6, (a[1]+b[1])/2+ny*.6, (a[2]+b[2])/2
        if any(holds(t, x, y) and abs(sum(p[2] for p in t)/3-z) < 2.5 for t, _, _ in faces):
            continue  # another piece of road goes on here
        open_.append((a, b, (nx, ny), texture, place))
    groups = []
    for e in sorted(open_, key=lambda e: -hypot(e[1][0]-e[0][0], e[1][1]-e[0][1])):
        for g in groups:
            (nx, ny), p = g[0][2], g[0][0]
            if e[2][0]*nx+e[2][1]*ny > .94 and abs((e[0][0]-p[0])*nx+(e[0][1]-p[1])*ny) < 2.5 and any(hypot(q[0]-r[0], q[1]-r[1]) < 1.2 for f in g for q in e[:2] for r in f[:2]):
                g.append(e)
                break
        else:
            groups.append([e])
    out = []
    for g in groups:
        ends = [p for e in g for p in e[:2]]
        a, b = max(((p, q) for p in ends for q in ends), key=lambda t: hypot(t[0][0]-t[1][0], t[0][1]-t[1][1]))
        wide = hypot(a[0]-b[0], a[1]-b[1])
        if wide < LEAST:
            continue
        nx, ny = (b[1]-a[1])/wide, -(b[0]-a[0])/wide
        if nx*way[0]+ny*way[1] < 0:
            a, b, nx, ny = b, a, -nx, -ny
        out.append(dict(at=[(p+q)/2 for p, q in zip(a[:2], b[:2])], wide=wide, z=[a[2], b[2]], way=(nx, ny), texture=g[0][3], place=g[0][4]))
    return out


def joined(ends):
    """Ends of two models that lie side by side in one line are one road's end."""
    ends = [dict(r) for r in ends]
    while True:
        for i, a in enumerate(ends):
            (ux, uy), found = a["way"], None
            for b in ends[i+1:]:
                dx, dy = b["at"][0]-a["at"][0], b["at"][1]-a["at"][1]
                aside = -dx*uy+dy*ux
                if ux*b["way"][0]+uy*b["way"][1] > .985 and abs(dx*ux+dy*uy) < 1.5 and abs(abs(aside)-(a["wide"]+b["wide"])/2) < 1.5 and abs(sum(a["z"])-sum(b["z"]))/2 < .6:
                    found = b, 1 if aside > 0 else -1
                    break
            if found:
                b, side = found
                wide = a["wide"]+b["wide"]
                move = side*(wide-a["wide"])/2
                ends = [r for r in ends if r is not a and r is not b]+[dict(a if a["wide"] >= b["wide"] else b, at=[a["at"][0]-uy*move, a["at"][1]+ux*move], wide=wide, z=[sum(a["z"])/2, sum(b["z"])/2])]
                break
        else:
            return ends


def whole(rim, faces):
    """Is this the end of a road, and not a piece of the side of one that runs past? Nothing may go on beside it."""
    (x, y), (u, v), d = rim["at"], rim["way"], rim["wide"]/2
    for side in (1, -1):
        px, py = x-v*side*(d+1.5)+u*3, y+u*side*(d+1.5)+v*3
        if any(holds(t, px, py) for t, _, _ in faces):
            return False
    return True


def pair(ends):
    """The two carriageways of a highway as one end: middle of both, height, direction and half of the whole width."""
    best = None
    for i, a in enumerate(ends):
        for b in ends[i+1:]:
            (ux, uy), dx, dy = a["way"], b["at"][0]-a["at"][0], b["at"][1]-a["at"][1]
            along, apart = abs(dx*ux+dy*uy), abs(-dx*uy+dy*ux)
            if ux*b["way"][0]+uy*b["way"][1] > .97 and along < 12 and 8 < apart < 34 and abs(sum(a["z"])-sum(b["z"]))/2 < 1.5 and abs(a["wide"]-b["wide"]) < 4:
                if best is None or a["far"]+b["far"] < best[0]:
                    best = a["far"]+b["far"], a, b, apart
    if best:
        _, a, b, apart = best
        return dict(a, at=[(p+q)/2 for p, q in zip(a["at"], b["at"])], z=[sum(a["z"])/2, sum(b["z"])/2], half=(apart+(a["wide"]+b["wide"])/2)/2, wide=apart+(a["wide"]+b["wide"])/2)


def find(points, heights, end, twin=False):
    """The original road end that a line should meet at its first (0) or last (-1) point, or None."""
    from common import World
    x, y = points[end][:2]
    other = next((p for p in (points if end == 0 else points[::-1]) if hypot(p[0]-x, p[1]-y) > 40), points[-1 if end == 0 else 0])
    d = hypot(x-other[0], y-other[1])
    way = (x-other[0])/d, (y-other[1])/d  # out of our road, into the original one
    z = heights[end] if heights else 0.
    world = World((x-FAR-30, y-FAR-30, x+FAR+30, y+FAR+30))
    faces = surface(world, (x, y), z)
    found = []
    for r in joined(rims(faces, way)):
        dx, dy = r["at"][0]-x, r["at"][1]-y
        r["ahead"], r["beside"] = dx*way[0]+dy*way[1], abs(-dx*way[1]+dy*way[0])
        r["model"], r["far"] = world.names[r["place"]][0], abs(r["ahead"])+2*r["beside"]
        if hypot(dx, dy) < FAR and r["beside"] < SIDE and abs(sum(r["z"])/2-z) < LEVEL and whole(r, faces):
            found.append(r)
    if twin and (both := pair(found)):
        dx, dy = both["at"][0]-x, both["at"][1]-y
        both["ahead"], both["beside"] = dx*way[0]+dy*way[1], abs(-dx*way[1]+dy*way[0])
        return both
    return min(found, key=lambda r: r["far"]+(6 if r["wide"] < 9 else 0), default=None)


def moved(line, end, r):
    """Put an end of a line on an original end, and drop the planned points that would turn the road back."""
    key, turn, sign = ("from", "head", -1) if end == 0 else ("to", "tail", 1)
    at, way, high = [round(v, 3) for v in r["at"]], r["way"], line.get("heights")
    order = range(len(line["points"])) if end == 0 else range(len(line["points"])-1, -1, -1)
    keep = [i for i in order if (line["points"][i][0]-at[0])*-way[0]+(line["points"][i][1]-at[1])*-way[1] > 32]
    keep = sorted(i for i in order if i >= keep[0]) if end == 0 else sorted(i for i in order if i <= keep[0])
    square = [round(p-w*16, 3) for p, w in zip(at, way)]
    z = round(sum(r["z"])/2, 3)
    put = (lambda rest, a, b: [a, b, *rest]) if end == 0 else (lambda rest, a, b: [*rest, b, a])
    line["points"] = put([line["points"][i] for i in keep], at, square)
    if high:
        line["heights"] = put([high[i] for i in keep], z, min(z, high[keep[0 if end == 0 else -1]]))
    line[key], line[turn] = z, [round(v*sign, 4) for v in way]
    if line["profile"] == "twin":
        line["half_"+key] = round(r.get("half", r["wide"]/2), 2)


def shortened(line, original, step=6., least=30., high=LEVEL+1):
    """End the line where the original road already runs along it. original(x, y): heights of original lanes there.
    Returns {"from"/"to": length taken away}, or None if the original stands along the whole line."""
    pts, z_ = line["points"], line.get("heights")
    if not z_ or len(z_) != len(pts):
        return {}
    rows = []
    for (a, za), (b, zb) in zip(zip(pts, z_), list(zip(pts, z_))[1:]):
        d = hypot(b[0]-a[0], b[1]-a[1])
        n = max(1, round(d/step))
        rows += [(a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n, za+(zb-za)*k/n, d/n) for k in range(n)]
    rows.append((*pts[-1][:2], z_[-1], 0.))
    sides, enough = ((-15, -11, -7, 7, 11, 15), 3) if line["profile"] == "twin" else ((-3, 3), 2)  # the middle strip carries no lane
    on = []
    for i, (x, y, z, _) in enumerate(rows):
        a, b = rows[max(0, i-1)], rows[min(len(rows)-1, i+1)]
        d = hypot(b[0]-a[0], b[1]-a[1]) or 1.
        u, v = (b[0]-a[0])/d, (b[1]-a[1])/d
        on.append(sum(any(abs(h-z) < high for h in original(x-v*o, y+u*o)) for o in sides) >= enough)
    if sum(on) > .85*len(on):
        return None
    cut = {}
    for key, order in (("from", range(len(rows))), ("to", range(len(rows)-1, -1, -1))):
        if isinstance(line.get(key), str):
            continue
        run, last, miss = 0., None, 0
        for i in order:
            if on[i]:
                last, miss = i, 0
            else:
                miss += 1
                if miss > 2:
                    break
        if last is None:
            continue
        run = sum(r[3] for r in (rows[:last] if key == "from" else rows[last:]))
        if run >= least:
            cut[key] = run
    for key, run in cut.items():
        order = list(zip(line["points"], line["heights"]))
        order = order if key == "from" else order[::-1]
        while len(order) > 2 and run > 0:
            d = hypot(order[1][0][0]-order[0][0][0], order[1][0][1]-order[0][0][1])
            if d > run+1:
                t = run/d
                (a, za), (b, zb) = order[:2]
                order[0] = [a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t], za+(zb-za)*t
                break
            run -= d
            order.pop(0)
        order = order if key == "from" else order[::-1]
        line["points"], line["heights"] = [list(p) for p, _ in order], [round(z, 2) for _, z in order]
        for k in (key, "head" if key == "from" else "tail"):
            line.pop(k, None)
    return cut


def lanes():
    """original(x, y) for the whole map: the heights of the original lanes at a place."""
    from common import World
    sys.path.append(str(ROOT/"tools/city-rules"))
    from earlier_roads import heights as earlier  # roads this project built before the regions
    worlds = {}

    def original(x, y):
        cell = int(x//200), int(y//200)
        if cell not in worlds:
            worlds[cell] = World((cell[0]*200-5, cell[1]*200-5, cell[0]*200+205, cell[1]*200+205))
        w = worlds[cell]
        return [t[0] for t in w.at(x, y) if str(w.names.get(t[1], t[1])).lower() in roads()]+earlier(x, y)
    return original


def main(name, write):
    net = settings(ROOT, "highways")[name]
    original = lanes()
    for n, l in list(net["lines"].items()):
        cut = {} if l["profile"] == "ramp" else shortened(l, original)
        if cut is not None and l["profile"] == "road" and shortened(dict(l, points=list(l["points"]), heights=list(l.get("heights", ()))), original, high=10.) is None:
            cut = None  # a bridge planned a little above a road that exists
        if cut is None and not any(n in (o.get("from"), o.get("to")) for o in net["lines"].values()):
            print("STANDS", n, "the original already has this road; left out")
            del net["lines"][n]
        for key, run in (cut or {}).items():
            print("SHORT", n, key, f"{run:.0f} shorter: the original already runs there")
    for n, l in net["lines"].items():
        if l["profile"] == "ramp" and "beside_from" in l:
            continue
        for key, end in (("from", 0), ("to", -1)):
            if key in l:
                continue
            r = find(l["points"], l.get("heights"), end, l["profile"] == "twin")
            if not r:
                print("OPEN ", n, key, l["points"][end], "no original road stops near")
                continue
            print("MEETS", n, key, l["points"][end], "->", [round(v, 2) for v in r["at"]], f"{r['wide']:.1f} wide{' in two halves' if 'half' in r else ''}, height {r['z'][0]:.2f} {r['z'][1]:.2f}, {r['ahead']:.0f} ahead, {r['beside']:.0f} beside,", r["model"], r["texture"])
            if write:
                moved(l, end, r)
    if write:
        save(ROOT, "highways", name, net)


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
