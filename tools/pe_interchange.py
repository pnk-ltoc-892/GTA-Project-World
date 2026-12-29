"""Compact interchanges for config/highways.json, in place of the large star-shaped ones: pe_interchange.py <network> [--write]

Two forms, both narrow enough to leave the land around them free:
  diamond  two highways cross. One passes over the other. Four short ramps lie close beside the upper one and end on the
           lower one's edge. About 50 wide and 260 long; the cloverleaf it replaces was 470 by 470.
  fork     a highway ends on another. It meets it on the level, with a curved slip lane on both sides (the original joins
           highways on the level, at 24 to 58 degrees, in most of its 30 places).

A network names them in config/highways.json:  "interchanges": [{"form": "diamond", "name": "leo", "upper": "west",
"lower": "east", "at": [x, y]}, {"form": "fork", "name": "port", "stem": "a", "through": "b"}].  rows() gives the ramps
as ordinary lines; --write adds them to the settings. Heights, walls and surfaces come from pe_highway.py as for any line.
"""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
from pe_highway import PROFILES, STEP, THICK, swung  # noqa: E402
from pe_curves import tightest  # noqa: E402
from pe_road_net import smooth, spaced  # noqa: E402
from pe_settings import save, settings  # noqa: E402

RAMP = PROFILES["ramp"]["half"]
REACH = 135.  # how far from the crossing a ramp leaves the upper highway
TAPER = ((-30, -2*RAMP), (0, -3.4), (8, -1.4), (18, 0), (42, 0), (62, 2*THICK+.3))  # along the ramp: sideways from lying exactly beside; it grows out of the edge from no width
SIZES = (85., 100., 115., 130., 70., 54.)  # how far a fork's slip lanes may reach out, tried in this order
ROUND_ENOUGH = 45.  # the original's highway bends of about 90 degrees: 5% under 29, middle 64
SHARPEST = 20.  # the sharpest highway bend of the original; a slip lane that needs a sharper one is left out
RISE = 7.5  # the upper road's surface above the lower one's


def path(row):
    p = [tuple(map(float, a[:2])) for a in row["points"]]
    return spaced(p if row.get("exact") else smooth(p, 4, row.get("bend", 60.)), STEP)


def frame(points, at):
    """Distance along a line to a place, and a function from (along, left) to the map."""
    s = [0.]
    for a, b in zip(points, points[1:]):
        s.append(s[-1]+hypot(b[0]-a[0], b[1]-a[1]))
    best = None
    for k, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:])):
        n = s[k+1]-s[k]
        t = max(0., min(n, ((at[0]-ax)*(bx-ax)+(at[1]-ay)*(by-ay))/n))
        best = min(best or (1e18, 0), (hypot(ax+(bx-ax)*t/n-at[0], ay+(by-ay)*t/n-at[1]), s[k]+t))
    here = best[1]

    def place(along, left):
        d = min(max(here+along, 0.), s[-1])
        k = next(k for k in range(1, len(s)) if s[k] >= d-1e-9)
        (ax, ay), (bx, by) = points[k-1], points[k]
        n, t = s[k]-s[k-1], d-s[k-1]
        u, v = (bx-ax)/n, (by-ay)/n
        return ax+u*t-v*left, ay+v*t+u*left
    return here, s[-1], place


def bend(place, a, b):
    """How much a line turns between two distances, in radians."""
    p, q, r, s = place(a, 0), place(a+6, 0), place(b-6, 0), place(b, 0)
    return abs((atan2(s[1]-r[1], s[0]-r[0])-atan2(q[1]-p[1], q[0]-p[0])+pi) % (2*pi)-pi)


def crossing(a, b):
    """Where two lines of points cross, or None."""
    for (ax, ay), (bx, by) in zip(a, a[1:]):
        for (cx, cy), (dx, dy) in zip(b, b[1:]):
            det = (bx-ax)*(dy-cy)-(by-ay)*(dx-cx)
            if abs(det) > 1e-9:
                t, u = ((cx-ax)*(dy-cy)-(cy-ay)*(dx-cx))/det, ((cx-ax)*(by-ay)-(cy-ay)*(bx-ax))/det
                if 0 <= t <= 1 and 0 <= u <= 1:
                    return ax+(bx-ax)*t, ay+(by-ay)*t


def diamond(job, lines):
    """Four ramps between two crossing highways."""
    upper, lower = lines[job["upper"]], lines[job["lower"]]
    a, b = path(upper), path(lower)
    at = job.get("at") or crossing(a, b)
    here, whole, place = frame(a, at)
    wide, reach, out = PROFILES[upper["profile"]]["half"], job.get("reach", REACH), {}
    edge = PROFILES[lower["profile"]]["half"]
    for end, along in (("a", 1), ("b", -1)):
        if (whole-here if along > 0 else here) < reach+31:
            raise ValueError(f"{job['name']}: {job['upper']} is too short beyond the crossing for ramps")
        for side, left in (("left", 1), ("right", -1)):
            points = [place(along*(reach-d), left*(wide+RAMP+o)) for d, o in TAPER]
            last = TAPER[-1][1]
            for d in (reach*.55, reach*.75):
                if reach-d > edge+26:
                    points.append(place(along*(reach-d), left*(wide+RAMP+last)))
            points.append(place(along*(edge+12), left*(wide+RAMP+last)))
            out[f"{job['name']}-{end}-{side}"] = {"profile": "ramp", "points": [[round(v, 2) for v in p] for p in points], "beside_from": job["upper"], "to": job["lower"], "bend": 25}
    return out


def turn(first, last):
    """A real highway bend between the straight that leaves one road and the straight that joins the other."""
    from pe_curves import pick
    (px, py), (qx, qy) = first[-1], last[0]
    a, b = atan2(py-first[-2][1], px-first[-2][0]), atan2(last[1][1]-qy, last[1][0]-qx)
    angle = (b-a+pi) % (2*pi)-pi
    det = cos(a)*sin(b)-sin(a)*cos(b)
    if abs(angle) < .14 or abs(angle) > 2.6 or abs(det) < 1e-6:
        return []
    s, t = ((qx-px)*sin(b)-(qy-py)*cos(b))/det, ((qx-px)*sin(a)-(qy-py)*cos(a))/det  # to the corner, and from it
    if s < 8 or t > -8:
        return []
    pts, ta, _, _ = pick("highway", angle, s*.98, -t*.98)
    x, y = px+(s-ta)*cos(a), py+(s-ta)*sin(a)
    return [(x+u*cos(a)-v*sin(a), y+u*sin(a)+v*cos(a)) for u, v in pts]


def fork(job, lines):
    """Two slip lanes where a highway ends on another."""
    through, points = path(lines[job["through"]]), [p[:2] for p in lines[job["stem"]]["points"]]
    ends = [min(hypot(p[0]-q[0], p[1]-q[1]) for q in through) for p in (points[0], points[-1])]
    if job.get("end", "from" if ends[0] < ends[1] else "to") == "from":  # "end" says which one when both ends of the stem are on the same road
        points = points[::-1]
    at = points[-1]
    here, whole, on = frame(through, at)
    (cx, cy), (nx, ny) = on(0, 0), on(0, 1)
    side = 1 if (points[-2][0]-cx)*(nx-cx)+(points[-2][1]-cy)*(ny-cy) > 0 else -1
    wide = PROFILES[lines[job["through"]]["profile"]]["half"]
    at = on(0, side*wide)  # the builder lets the stem arrive square to the edge
    row = {k: v for k, v in lines[job["stem"]].items() if k in ("bend", "exact")} | dict(points=[*points[:-1], at])
    swung(row, -1, ((nx-cx)*side, (ny-cy)*side))  # as pe_highway.py will lay it
    stem = path(dict(lines[job["stem"]], points=row["points"]))
    _, _, back = frame(stem, at)
    ux, uy = stem[-1][0]-stem[-4][0], stem[-1][1]-stem[-4][1]
    px, py = on(0, 1)[0]-on(0, 0)[0], on(0, 1)[1]-on(0, 0)[1]
    near = -1 if ux*px+uy*py > 0 else 1  # the side of the through road the stem comes from
    half_s, half_t = PROFILES[lines[job["stem"]]["profile"]]["half"], PROFILES[lines[job["through"]]["profile"]]["half"]
    room = max(54., min(here, whole-here)-31)  # a little closer where the through road ends soon
    best = {}
    for size in dict.fromkeys([job.get("reach", SIZES[0]), *SIZES]):  # for each side the first size that is round enough, or else the roundest
        if size > room and size > SIZES[-1]:
            continue
        for name, row in slips(job, lines, min(size, room), here, whole, on, back, near, half_s, half_t, (ux, uy)).items():
            tight = tightest(path(row))
            if name not in best or best[name][0] < ROUND_ENOUGH and tight > best[name][0]*1.1:
                best[name] = tight, row
        if min(t for t, _ in best.values()) >= ROUND_ENOUGH:
            break
    return {n: row for n, (tight, row) in best.items() if tight >= SHARPEST}  # where a stem arrives at a slant, one side would turn back on itself: cars turn at the joint


def slips(job, lines, size, here, whole, on, back, near, half_s, half_t, way):
    """The two slip lanes of a fork that reach this far out."""
    (ux, uy), out = way, {}
    off = size+half_t
    while not job.get("bent") and off < size+120 and bend(back, -off-6, -off+24) > .05:  # start where the stem is straight, unless the settings say "bent": it turns too soon after the fork
        off += 6
    a, b = on(10, 0), on(-10, 0)
    ahead = 1 if (a[0]-b[0])*-uy+(a[1]-b[1])*ux > 0 else -1  # which way along the through road lies to the left of the stem
    for side, left in (("left", 1), ("right", -1)):
        along = ahead*left
        if (whole-here if along > 0 else here) < size+31:
            raise ValueError(f"{job['name']}: {job['through']} is too short beside the fork")
        first = [back(-off+d, left*(half_s+RAMP+o)) for d, o in TAPER[:4]]
        last = [on(along*(size+half_s-d), near*(half_t+RAMP+o)) for d, o in TAPER[3::-1]]
        out[f"{job['name']}-{side}"] = {"profile": "ramp", "points": [[round(v, 2) for v in p] for p in first+turn(first, last)+last], "beside_from": job["stem"], "beside_to": job["through"], "bend": 45}
    return out


FORMS = {"diamond": diamond, "fork": fork}


def rows(area):
    """Every ramp of a network's interchanges: {line name: settings}."""
    out = {}
    for job in area.get("interchanges", ()):
        out |= FORMS[job["form"]](job, area["lines"])
    return out


def size(ramps):
    """Width and length of the ground an interchange takes."""
    from pe_clear_zones import hull
    ring = hull([tuple(p) for r in ramps.values() for p in r["points"]])
    best = None
    for a, b in zip(ring, ring[1:]+ring[:1]):
        d = hypot(b[0]-a[0], b[1]-a[1]) or 1
        u, v = (b[0]-a[0])/d, (b[1]-a[1])/d
        s, t = [p[0]*u+p[1]*v for p in ring], [-p[0]*v+p[1]*u for p in ring]
        box = sorted((max(s)-min(s)+2*RAMP, max(t)-min(t)+2*RAMP))
        best = min(best or box, box, key=lambda q: q[0]*q[1])
    return [round(v) for v in best]


def main(name, write):
    area = settings(ROOT, "highways")[name]
    ramps = rows(area)
    print(name, len(ramps), "ramps:", *ramps)
    if write:
        old = {n for n, l in area["lines"].items() if l["profile"] == "ramp" and any(n.startswith(job["name"]+"-") for job in area.get("interchanges", ()))}
        save(ROOT, "highways", name, dict(area, lines={n: l for n, l in area["lines"].items() if n not in old} | ramps))


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
