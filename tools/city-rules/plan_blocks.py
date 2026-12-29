"""Decide what every unfinished block becomes and which buildings stand in it, by the measured rules. Used by plan_region.py.

1. Kind of district: from the drawing, the distance to the centre and the shares of the city it copies.
2. Areas: neighbouring blocks of one kind, each copying one real neighbourhood that suits its slope.
3. Buildings along the pavement in the order of the original, with their own setback and gap, on ground that suits them.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import atan2, cos, dist, floor, hypot, pi, sin
from random import Random
import json
import pickle
import re

from base import CITIES, NAMES, ROOT, Grid, inside, kept, load, mid, places, q, survey
from streets import GROUPS
from not_buildings import refused
import pe_neighbourhood_plan as P
from pe_road_net import simple
from pe_settings import settings  # noqa: E402

WANT = {"homes": ("house", "small building"), "shops": ("shop", "mid-height building", "office", "garage or fuel", "apartments", "hotel", "low building"), "downtown": ("high-rise", "office", "hotel", "mid-height building", "shop", "public"),
        "industrial": ("industrial", "large low building", "low building", "garage or fuel"), "apartments": ("apartments", "house")}
CORE = {"homes": ("house",), "shops": ("shop",), "downtown": ("high-rise", "office", "mid-height building"), "industrial": ("industrial", "large low building"), "apartments": ("apartments",)}
APART = {"homes": 45, "apartments": 60, "shops": 130, "downtown": 150, "industrial": 80}
MOST = {"homes": 12, "apartments": 8, "shops": 4, "downtown": 3, "industrial": 6}  # times one building may stand in a region; a tower over 80 high only once
UNEVEN = 2.4
NOT_HOUSES = re.compile(r"brg|brig|lod(?!ge)|gate(?!way)|tank|crane|pylon|mast|aerial|antenna|trailer|fence|sign|billb|pier|wall|tunnel|road|ramp|steps|grass")  # filed as buildings, but parts of something else
FAMOUS = ("lahall", "citylights", "mansion1", "bigjay", "gazebo")


def clean(ring):
    """A block's outline without the steps of the drawing."""
    k = max(range(len(ring)), key=lambda i: dist(ring[0], ring[i]))
    out = simple(ring[:k+1], 3.5)[:-1]+simple(ring[k:]+ring[:1], 3.5)[:-1]
    return out if len(out) > 2 else ring


@lru_cache(None)
def stock(city):
    """Lots of a city that suit copying: [(lot, row)] with P.usable already checked."""
    lots, by = {v["id"]: v for v in kept(f"lots-{city}.pickle")}, {p["id"]: p for p in places(city)}
    names = survey("models.json")
    old = settings(ROOT, "region_builds")
    never = {m for r in old.values() if isinstance(r, dict) for a in r.get("areas", ()) for m in a.get("never", ())}
    out = {}
    for r in kept("lot-rows.pickle"):
        if r["city"] != city or r["model"] in never or r["model"] in refused() or names[str(r["model"])]["special"] or NOT_HOUSES.search(r["name"].lower()):
            continue
        v = lots[r["id"]]
        try:
            if P.usable(v, dict(districts=[r["district"]]), by, ()):
                out[r["id"]] = (v, r)
        except (KeyError, ValueError, ZeroDivisionError):
            pass
    return out


def standing_in(box):
    """Outlines of every original building or large structure in a box, as a grid by their middle: (ring, half its length)."""
    out, seen = Grid(100), set()
    for path in (ROOT/"data/city-survey").glob("*/places.json"):
        for p in json.loads(path.read_text("utf-8")):
            a, b, c, d = p["span"]
            if c < box[0] or a > box[2] or d < box[1] or b > box[3] or p["id"] in seen:
                continue
            if "ring" in p or p["type"] == "structure" and c-a > 6 and d-b > 6:
                seen.add(p["id"])
                out.add((a+c)/2, (b+d)/2, ([tuple(q[:2]) for q in p.get("ring") or [(a, b), (c, b), (c, d), (a, d)]], hypot(c-a, d-b)/2))
    return out


def overlap(a, b):
    """Two outlines of any form share ground: a corner or middle of one lies in the other, or edges cross."""
    middle = lambda r: (sum(p[0] for p in r)/len(r), sum(p[1] for p in r)/len(r))
    if any(inside(*p, b) for p in (*a, middle(a))) or any(inside(*p, a) for p in (*b, middle(b))):
        return True
    side = lambda p, q, r: (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return any(side(p, q, r)*side(p, q, s) < 0 and side(r, s, p)*side(r, s, q) < 0 for p, q in zip(a, a[1:]+a[:1]) for r, s in zip(b, b[1:]+b[:1]))


class Land:
    """Streets, ground and standing buildings of one region."""
    def __init__(self, segments, heights, levels=(), box=None):
        self.near, self.heights, self.levels = {}, {}, Grid(20)  # one grid for each road width, so a search looks no further than it must
        self.originals = standing_in(box) if box else Grid(100)
        for x, y, z in levels:  # finished heights of streets, planned and built
            self.levels.add(x, y, z)
        for kind, half, pts in segments:
            for a, b in zip(pts, pts[1:]):
                n = max(1, round(dist(a, b)/2.5))
                for k in range(n+1):
                    self.near.setdefault((kind, half), Grid(12)).add(a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n, 1)
        self.points, self.close = heights, None

    def street(self, x, y):
        return any(kind in ("street", "road", "track", "runway") and any(True for _ in g.near(x, y, half+4)) for (kind, half), g in self.near.items())

    def road_at(self, x, y, room=0):
        if room <= 6:  # most points are nowhere near a road
            if self.close is None:
                self.close = {(floor(u/6)+i, floor(v/6)+j) for (_, half), g in self.near.items() for rows in g.cells.values() for u, v, _ in rows for n in [floor((half+6)/6)+1] for i in range(-n, n+1) for j in range(-n, n+1)}
            if (floor(x/6), floor(y/6)) not in self.close:
                return False
        return any(half+room > 0 and any(True for _ in g.near(x, y, half+room)) for (_, half), g in self.near.items())

    def level(self, x, y):
        """Finished height of the street beside a point."""
        hit = min(self.levels.near(x, y, 34), default=None, key=lambda t: t[0])
        return hit and hit[1]

    def taken(self, quad):
        """An original building stands there already."""
        x, y = (quad[0][0]+quad[2][0])/2, (quad[0][1]+quad[2][1])/2
        reach = dist(quad[0], quad[2])/2
        return any(d < reach+half and overlap(quad, ring) for d, (ring, half) in self.originals.near(x, y, reach+160))

    def ground(self, block):
        if block not in self.heights:
            g = Grid(16)
            for x, y, z in self.points.get(block, ()):
                g.add(x, y, z)
            self.heights[block] = g
        g = self.heights[block]
        def at(x, y):
            for reach in (10, 20, 40):
                hit = min(g.near(x, y, reach), default=None, key=lambda t: t[0])
                if hit:
                    return hit[1]
        return at


# ---- districts ------------------------------------------------------------
def districts(blocks, styles, big):
    """{block id: kind} from drawing, place in the city and the shares of the finished city it copies."""
    land = survey("plan.json")["cities"]
    shares = next((land[NAMES[c]]["land"] for c in styles if NAMES[c] in land), survey("plan.json")["land"])
    if not big:
        shares = {"homes": .6, "shops": .4}
    shares = {k: shares.get(k, 0)+(shares.get("mixed", 0)*.6 if k == "shops" else shares.get("mixed", 0)*.4 if k == "apartments" else shares.get("public", 0) if k == "downtown" else 0) for k in WANT}
    total, whole = sum(shares.values()), sum(b["area"] for b in blocks)
    drawn = [b for b in blocks if b["guess"] == "downtown"] or blocks
    cx, cy = mid([b["at"][0] for b in drawn]), mid([b["at"][1] for b in drawn])
    far = sorted(dist(b["at"], (cx, cy)) for b in blocks)
    rank = {b["id"]: sum(f < dist(b["at"], (cx, cy)) for f in far)/len(far) for b in blocks}
    size = lambda b: mid([d["area"] for d in b["drawn"]]) if b["drawn"] else None
    steep = {b["id"]: (b.get("ground") or {}).get("range") or 0 for b in blocks}
    def score(b, k):
        i, s, g = b["id"], size(b), b["guess"]
        v = {"downtown": 1.4*(1-rank[i])+(.5 if g == "downtown" else 0)+(.3 if s and s > 900 else 0)-steep[i]/12, "industrial": .5*rank[i]+(1. if g == "industrial" else 0)+(.6 if b["mix"].get("rail", 0) > .01 else 0)+(.3 if b["water_side"] > 60 else 0)-steep[i]/8,
             "shops": .8*(1-rank[i])+(.3 if g == "mixed shops" else 0)-steep[i]/15, "apartments": .5*(1-abs(rank[i]-.45))+(.2 if s and 400 < s < 1200 else 0), "homes": .8*rank[i]+(.8 if g == "homes" else 0)+(.3 if s and s < 420 else 0)+steep[i]/20}
        # measured: 9 of 10 downtown blocks are at least 50 wide, shop blocks 45
        narrow = min(b["rect"][2:4])
        return v[k]-(1.5 if k == "downtown" and (narrow < 48 or b["area"] < 3000) or k in ("shops", "industrial") and narrow < 32 else 0)
    out = {}
    for k in ("downtown", "industrial", "shops", "apartments"):
        room = shares[k]/total*whole
        for b in sorted((b for b in blocks if b["id"] not in out), key=lambda b: -score(b, k)):
            if room <= b["area"]*.4 or score(b, k) < -.4:
                break
            out[b["id"]], room = k, room-b["area"]
    for b in blocks:
        out.setdefault(b["id"], "homes")
    at = Grid(200)
    for b in blocks:
        at.add(*b["at"], b)
    for _ in range(2):  # a single block of another kind among its neighbours is rare in the original
        for b in blocks:
            c = Counter(out[o["id"]] for d, o in at.near(*b["at"], 230) if o is not b)
            if len(c) and sum(c.values()) >= 4 and c[out[b["id"]]] == 0 and out[b["id"]] != "industrial":
                out[b["id"]] = c.most_common(1)[0][0]
    return out


def grouped(blocks, kinds, most=130000):
    """Neighbouring blocks of one kind, as areas the size of a real neighbourhood."""
    at, out, seen = Grid(200), [], set()
    for b in blocks:
        at.add(*b["at"], b)
    for b in sorted(blocks, key=lambda b: (b["at"][0], b["at"][1])):
        if b["id"] in seen:
            continue
        group, total, todo = [], 0, [b]
        seen.add(b["id"])
        while todo:
            a = min(todo, key=lambda c: dist(c["at"], b["at"]))
            todo.remove(a)
            if total and total+a["area"] > most:
                seen.discard(a["id"])
                continue
            group.append(a)
            total += a["area"]
            for d, o in at.near(*a["at"], 240):
                if o["id"] not in seen and kinds[o["id"]] == kinds[b["id"]]:
                    seen.add(o["id"])
                    todo.append(o)
        out.append((kinds[b["id"]], group))
    return out


def source(kind, group, styles, land, used, least=2, prefer=()):
    """The real neighbourhoods an area copies: the best one first, more of the same city only if it has too few buildings.
    styles: cities, or {city: wanted share of the ground}. prefer: {kind of block or "any": ["city/district", ...]}, taken first where it fits."""
    shares = styles if isinstance(styles, dict) else None
    size, first = sum(b["area"] for b in group), {d: n for k in (kind, "any") for n, d in enumerate((prefer or {}).get(k, ()))}
    total = sum(used["ground", c] for c in styles)+size
    late = lambda rank, city: 2.4*max(0., (used["ground", city]+size)/total-shares[city]/sum(shares.values())) if shares else .7*rank
    ranges = [(b.get("ground") or {}).get("range") or 0 for b in group]
    slope = mid([r/max(30, b["area"]**.5)*100 for r, b in zip(ranges, group)]) or 0
    rows = []
    for rank, city in enumerate(styles):
        by = defaultdict(list)
        for v, r in stock(city).values():
            by[r["district"]].append(r)
        for d, mine in by.items():
            core = [r for r in mine if r["use"] in CORE[kind]]
            models = {r["model"] for r in mine if r["use"] in WANT[kind]}
            share = len(core)/len(mine)
            if len(core) < least:
                continue
            grade = mid([r.get("grade", 0) for r in mine]) or 0
            rows.append((min(1., len(models)/12)+share*2.6-abs(grade-slope)/25-late(rank, city)-.45*used[city, d]+(1.8-.15*first[f"{city}/{d}"] if f"{city}/{d}" in first else 0), city, d, len(models)))
    if not rows:
        return None
    rows.sort(key=lambda r: -r[0])
    city, picked, have = rows[0][1], [], 0
    need = min(16, 4+sum(b["area"] for b in group)/6000)
    for s, c, d, n in rows:
        if c == city and have < need:
            picked.append(d)
            have += n
    used[city, picked[0]] += 1
    used["ground", city] += size
    return dict(city=city, districts=picked, models=have, slope=round(slope, 1))


# ---- buildings ------------------------------------------------------------
def corners(front, out, h):
    c, s = cos(out), sin(out)
    return [(front[0]-s*u-c*v, front[1]+c*u-s*v) for u, v in ((h[0], h[2]), (h[1], h[2]), (h[1], h[3]), (h[0], h[3]))]


class Filler:
    def __init__(self, land, seed):
        self.land, self.dice, self.used, self.lots, self.at = land, Random(seed), Counter(), [], Grid(80)
        self.refused = Counter()

    def fits(self, block, ring, front, out, v, r, kind, standing, walk):
        shift = (v["span"][0]+v["span"][1])/2
        h = [v["house"][0]-shift, v["house"][1]-shift, v["house"][2], v["house"][3]]
        quad = corners(front, out, h)
        if not all(inside(*p, ring) for p in quad) or not inside((quad[0][0]+quad[2][0])/2, (quad[0][1]+quad[2][1])/2, ring):
            return self.no("does not fit the block")
        room = .8 if kind == "homes" and not r["same_touch"] else -.4
        wide = corners(front, out, [h[0]-room, h[1]+room, h[2]-max(0, room), h[3]+max(0, room)])
        if not all(P.apart(wide, o) for o in standing):
            return self.no("too close to another building")
        if any(self.land.road_at(*p, max(0, walk-2)) for p in (*quad, *(((a[0]+b[0])/2, (a[1]+b[1])/2) for a, b in zip(quad, quad[1:]+quad[:1])))):
            return self.no("touches a street")
        nu, nv = max(1, round((h[1]-h[0])/7)), max(1, round((h[3]-h[2])/7))  # a track may also run right under the middle of a large building
        if any(self.land.road_at(*corners(front, out, [h[0]+(h[1]-h[0])*i/nu, 0, h[2]+(h[3]-h[2])*j/nv, 0])[0], 0) for i in range(nu+1) for j in range(nv+1)):
            return self.no("touches a street")
        apart = 50 if r.get("often") else max(110, APART[kind])
        for d, o in self.at.near(*front, apart):
            if o == r["model"]:
                return self.no("same building nearby")
        z = self.land.ground(block)
        rows = [z(*p) for p in quad]
        rows = [a for a in rows if a is not None]
        # a hillside building may stand where the ground falls as far as its own walls reach below the street
        room = max(UNEVEN+r["slope"]/100*20, .5-r.get("foot", 0))
        if rows and max(rows)-min(rows) > room:
            return self.no("ground too steep")
        if self.land.taken(quad):
            return self.no("an original building stands there")
        # the floor follows the street in front, as in the original; the plot is levelled to it
        street = self.land.level(front[0]+cos(out)*(walk+4), front[1]+sin(out)*(walk+4))
        floor_ = mid(rows) if rows else None
        if street is not None:
            floor_ = street+max(-.3, min(1.5, r.get("above_street", .15)))
            if rows and (min(rows) < floor_-max(room, 3) or max(rows) > floor_+max(room, 3)+1):
                return self.no("ground far above or below its street")
        return dict(quad=quad, house=h, z=None if floor_ is None else round(floor_, 2), street=street, ground=[min(rows), max(rows)] if rows else None)

    def no(self, why):
        self.refused[why] += 1

    def stand(self, block, area, kind, front, out, v, r, got, service=None):
        self.used[r["model"]] += 1
        self.at.add(*front, r["model"])
        self.lots.append(dict(plot=block, area=area, front=[round(c, 2) for c in front], out=round(out, 4), house=[round(c, 2) for c in got["house"]], model=r["model"], name=r["name"], use=r["use"], group=GROUPS.get(r["use"], "other"), roof=r["roof"],
                              source=r["id"], city=r["city"], district=r["district"], z=got["z"], street=got["street"], ground=got["ground"], **(dict(service=service) if service else {})))

    def fill(self, b, ring, area, kind, src):
        """Buildings along every frontage, the longest first; original neighbours follow one another where they fit."""
        own = [r for _, r in stock(src["city"]).values() if r["district"] in src["districts"]]
        often = sum(1 for r in own if r["twin"] and r["twin"] < 100) > .3*len(own)  # some neighbourhoods repeat their houses, most don't
        tall = q([r["roof"] for r in own], (.05, .95)) or (0, 999)
        good = {}
        for k, (v, r) in stock(src["city"]).items():
            near = r["district"] in src["districts"]
            if r["use"] in WANT[kind] and (near or r["group"] == kind and tall[0]*.8 <= r["roof"] <= tall[1]*1.1):
                good[k] = v, dict(r, near=near, often=often, same_touch=(r.get("gap_left", 9) < .6 or r.get("gap_right", 9) < .6))
        if not good:
            return
        xs = sorted(self.land_depth(ring))
        if len(good) > 70:  # enough choice; the own neighbourhood always stays in
            far = [k for k in good if not good[k][1]["near"]]
            keep = set(self.dice.sample(far, min(len(far), max(10, 70-(len(good)-len(far))))))
            good = {k: g for k, g in good.items() if g[1]["near"] or k in keep}
        standing = [corners(o["front"], o["out"], o["house"]) for o in self.lots if o["plot"] == b["id"]]
        for run in P.chains(ring, self.land.street):
            walk = 5. if kind in ("homes", "industrial") else 4.
            s, end, last = walk+.5, (len(run)-1)*P.STEP-walk, None
            while s < end-8:
                # the original neighbour first, then the same neighbourhood; big plots get big buildings, as in the original
                order = sorted(good, key=lambda k: (not (last is not None and good[last][0]["left"] == k), self.used[good[k][1]["model"]]*.5+(not good[k][1]["near"])*1.+(last is None and not good[k][1]["corner"])*.3
                                                    - (min(good[k][0]["house"][3], xs[0]*.8)/max(20, xs[0])+min(good[k][1]["front"], xs[1]*.45)/max(30, xs[1]*.45)*.7 if kind != "homes" else 0)*1.2
                                                    + (min(4, abs(good[k][0]["house"][2]-good[last][0]["house"][2]))*.35 if last is not None else 0)+self.dice.random()*.7))
                tried = 0
                for k in order:
                    v, r = good[k]
                    wide = v["span"][1]-v["span"][0]
                    if s+wide > end+walk+.5 or self.used[r["model"]] >= (1 if r["roof"] > 80 else MOST[kind]) or tried > 45:
                        continue
                    if last is not None and good[last][1]["model"] == r["model"] and kind != "industrial":
                        continue
                    place = P.spot(run, s, wide, 2.)
                    if not place:
                        continue
                    tried += 1
                    (x, y), out = place
                    front = x-cos(out)*walk, y-sin(out)*walk
                    got = self.fits(b["id"], ring, front, out, v, r, kind, standing, walk)
                    if got:
                        self.stand(b["id"], area, kind, front, out, v, r, got)
                        standing.append(got["quad"])
                        s, last = s+wide, k
                        break
                else:
                    s, last = s+4, None

    @staticmethod
    def land_depth(ring):
        """Rough width and length of a block."""
        best = None
        for a, b in zip(ring, ring[1:]+ring[:1]):
            n = hypot(b[0]-a[0], b[1]-a[1])
            if n < 8:
                continue
            c, s = (b[0]-a[0])/n, (b[1]-a[1])/n
            u, v = [p[0]*c+p[1]*s for p in ring], [p[1]*c-p[0]*s for p in ring]
            box = max(u)-min(u), max(v)-min(v)
            if best is None or box[0]*box[1] < best[0]*best[1]:
                best = box
        return best or (30, 30)

    def special(self, b, ring, area, service, model, at, size):
        """One essential building at the frontage nearest to where the drawing shows it."""
        (x0, y0, x1, y1), standing = size, [corners(o["front"], o["out"], o["house"]) for o in self.lots if o["plot"] == b["id"]]
        w, d = max(x1-x0, y1-y0), min(x1-x0, y1-y0)
        v = dict(span=(-w/2-1.5, w/2+1.5), house=(-w/2, w/2, .5, .5+d))
        names = survey("models.json")[str(model)]
        r = dict(id=None, model=int(model), name=names["name"], use=names["use"], roof=names["roof"], city=next((c for c, n in NAMES.items() if n == max(names["areas"], key=names["areas"].get, default="")), ""), district="", slope=0, same_touch=False)
        best = None
        for run in P.chains(ring, self.land.street):
            for s in range(5, max(6, int((len(run)-1)*P.STEP-w-3)), 6):
                place = P.spot(run, s, w+3, 2.)
                if place:
                    front = place[0][0]-cos(place[1])*4, place[0][1]-sin(place[1])*4
                    far = dist(front, at)
                    if best is None or far < best[0]:
                        got = self.fits(b["id"], ring, front, place[1], v, r, "shops", standing, 4.)
                        if got:
                            best = far, front, place[1], got
        if best:
            self.stand(b["id"], area, "shops", best[1], best[2], v, r, best[3], service)
        return bool(best)
