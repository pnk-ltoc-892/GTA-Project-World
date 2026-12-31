"""Plan a region's city from real neighbourhoods: pe_neighbourhood_plan.py <region>

Every area of the region copies one real neighbourhood (config/region_builds.json, "areas"). Its lots are laid along our
streets in the order they have in the original, each with its front on the pavement line, its garage, fences and plants,
and its own ground. Nothing is picked from anywhere else: what stays free gets that neighbourhood's yard surface and plants.
Needs analysis/neighbourhoods/<city>.pickle from pe_neighbourhoods.py. Writes analysis/regions/<region>/city.json.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import atan2, cos, floor, hypot, pi, sin
from pathlib import Path
from random import Random
import gzip
import json
import pickle
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
from pe_plots import Builder, Mask, apart, area, edge, lamps, move, rings, samples, size  # noqa: E402
import pe_building_sound as sound  # noqa: E402
from pe_clear_zones import Zones, built, kind_of  # noqa: E402
from pe_layers import Taken  # noqa: E402
from pe_object_clear import reaches  # noqa: E402
from pe_house_plots import PLATE, Plot, arrange, cover, fence, grow, steep, STREET_WALL, WIDE  # noqa: E402
from city import inside  # noqa: E402
from pe_yard_mix import at as ground_at, choose, misplaced, paving, soft, ways  # noqa: E402
from pe_neighbourhoods import Ground, middle, settings as rule_book  # noqa: E402
from pe_paths import Surface  # noqa: E402
from pe_settings import settings as saved  # noqa: E402

SHOWS = 2.8  # a building stands at least this high above its ground
STEEP, UNLIKE, LIKE = 6., 1.6, .4  # height range of a lot that may be copied; most its ground may differ in shape from ours; a good match
SOLID = {"building", "building with ground", "structure", "small structure", "roof part"}
WIDEST = 40.  # anything wider belongs to a whole street, such as overhead wires
ROOM = 2.4  # least distance between two homes
TRIES = 5  # places tried in one block for a service building before the next block
FULL = .3  # a block with a smaller share under buildings looks to other cities for more
CROWN = 45.  # a crown this wide spans a whole street
APRON = .7  # paved edge around every house
ROUGH, UNEVEN, DOORSTEP = .35, 1.6, .4  # heights: original ground off a plane, ground moved for a house, step at the front
OPEN, HANGING = .2, .15  # shares of a side one may see through, or that end above the ground
BEND, STEP = .6, 2.  # a corner of a plot is a turn above BEND (radians) within a few units


def cities(names, only=None):
    """{city: (lots by id, places by id, original ground)}. only: {city: models} for cities that give nothing but a few buildings;
    their other lots and the ground away from these are not kept in memory."""
    out = {}
    for name in names:
        data = pickle.loads((ROOT/f"analysis/neighbourhoods/{name}.pickle").read_bytes())
        places = json.loads((ROOT/f"data/city-survey/{name}/places.json").read_text("utf-8"))
        if only and name in only:
            lots = [r for r in data["lots"] if r["main"]["model"] in only[name]]
            spots = [r["main"]["at"] for r in lots]
            data = dict(lots=lots, ground=[f for f in data["ground"] if any(abs(f[0][0][0]-x) < 110 and abs(f[0][0][1]-y) < 110 for x, y, *_ in spots)])
        out[name] = {r["id"]: r for r in data["lots"]}, {p["id"]: p for p in places}, Ground(data["ground"])
    return out


@lru_cache(maxsize=1)
def sizes():
    return json.loads((ROOT/"data/city-survey/models.json").read_text("utf-8"))


def buried(over, tall):
    """Whether a building hardly shows above its ground: over is how far its top stands above it, tall its whole height.
    Such ones stand below their street in the original, or are no houses at all (legs of bridges, distant models)."""
    return over < min(SHOWS, .8*tall)


DOORS, LOOSE = re.compile("door", re.I), re.compile("pump|candy|sweetie|_till|ashtry|wine|vend|phone|bench|table|skip|dumpster|box|barrel|drum|pallet|hay|bale|trough", re.I)
AROUND = 24.  # how far from its building a loose piece still belongs to it


NO_HOUSE = re.compile("^sm_fir|bboard", re.I)


def asked(rule):
    """All models an area names in "must": each entry is one model, or a list of which one is enough."""
    return {m for row in rule.get("must", ()) for m in (row if isinstance(row, (list, tuple)) else [row])}


def belongings(lot, places, whole=False):
    """Loose pieces a building is not complete without: its doors, and for a service or a roadside stop its pumps, benches and boxes."""
    x, y = lot["main"]["at"][:2]
    near = lambda p: hypot(p["pos"][0]-x, p["pos"][1]-y) < AROUND
    return [i for i in lot["with"] if i in places and places[i]["type"] == "street object" and near(places[i]) and (DOORS.search(places[i]["name"]) or whole and LOOSE.search(places[i]["name"]))]


def usable(lot, rule, places, road):
    """Whether a lot may be copied into an area: its own neighbourhood, level, with its ground known and no roadway on it."""
    if lot["span"][1]-lot["span"][0] > 125:
        return False
    if lot["main"]["district"] not in rule["districts"] or lot["main"]["model"] in rule.get("never", ()):
        return False
    if "uses" in rule and lot["main"]["use"] not in rule["uses"] and lot["main"]["model"] not in asked(rule):
        return False
    a, b = lot["main"]["ring"][:2]
    if sound.askew(atan2(b[1]-a[1], b[0]-a[0]), lot["out"]) > .1:
        return False  # stands at an angle to its own street
    main = places[lot["id"]]
    if NO_HOUSE.search(main.get("name", "")):
        return False  # the survey takes some trees and boards for buildings
    size = sizes().get(str(lot["main"]["model"]))
    if size and buried(main["pos"][2]+size["high"][2]-lot["base"], size["high"][2]-size["low"][2]):
        return False
    base = [abs(places[i]["quat"][0])+abs(places[i]["quat"][1]) for i in (lot["id"], *lot["small"])]
    if abs(lot["base"]-lot["main"]["level"]) > 1.5:
        return False  # its ground was read from a bridge or bank beside it
    return lot["slope"] < STEEP and max(base) < .01


# ---- frontage ----
def chains(ring, street):
    """A plot's edge cut at its corners into frontages with a street in front: lists of places STEP apart, outward to the right."""
    ring = [p[:2] for p in ring]
    if area(ring) < 0:
        ring = ring[::-1]  # anticlockwise: out of the plot is to the right of the way we walk
    pts = []
    for a, b in zip(ring, ring[1:]+ring[:1]):
        n = max(1, round(hypot(b[0]-a[0], b[1]-a[1])/STEP))
        pts += [(a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n) for k in range(n)]
    n, look = len(pts), 3
    way = lambda i, j: atan2(pts[j % n][1]-pts[i % n][1], pts[j % n][0]-pts[i % n][0])
    turn = [abs((way(i, i+look)-way(i-look, i)+pi) % (2*pi)-pi) for i in range(n)]
    cuts = [i for i in range(n) if turn[i] > BEND and turn[i] >= max(turn[(i+k) % n] for k in range(-look, look+1))]
    cuts = sorted(set(cuts)) or [0]
    out = []
    for a, b in zip(cuts, cuts[1:]+[cuts[0]+n]):
        run = []
        for i in range(a, b+1):
            p, w = pts[i % n], way(i-1, i+1)
            faces = any(street(p[0]+sin(w)*k, p[1]-cos(w)*k) for k in (2, 5, 9))
            if faces:
                run.append(p)
            elif run:
                out.append(run)
                run = []
        if run:
            out.append(run)
    return sorted((r for r in out if len(r)*STEP > 10), key=len, reverse=True)


def spot(run, s, wide, bend=1.):
    """(middle of the lot's front, way out) for a lot of some width at a distance along a frontage, or None past its end.

    bend: how far the street may curve away from a straight front; more suits large houses that stand far back."""
    i, j = s/STEP, (s+wide)/STEP
    if j > len(run)-1:
        return None
    at = lambda t: tuple(run[int(t)][c]+(run[min(int(t)+1, len(run)-1)][c]-run[int(t)][c])*(t-int(t)) for c in (0, 1))
    a, b = at(i), at(j)
    m, w = at((i+j)/2), atan2(b[1]-a[1], b[0]-a[0])
    inner = [run[k] for k in range(int(i), min(len(run), int(j)+2))]
    if any(abs((atan2(q[1]-p[1], q[0]-p[0])-w+pi) % (2*pi)-pi) > .2*bend for p, q in zip(inner, inner[1:]) if p != q) or any(abs((p[0]-m[0])*-sin(w)+(p[1]-m[1])*cos(w)) > bend for p in inner):
        return None  # a bend: a house here would stand across it
    # On the inside of a bend the straight front would cross the pavement: step back to the deepest place.
    back = max(0., *((p[0]-m[0])*-sin(w)+(p[1]-m[1])*cos(w) for p in (a, b)))
    return (m[0]-sin(w)*back, m[1]+cos(w)*back), w-pi/2

def planned_rails(region, room=8.):
    """Whether a place lies on a railway that the region's plan still wants to lay, or None where it has none."""
    path = ROOT/f"data/region-plans/{region}.json.gz"
    routes = json.loads(gzip.open(path).read())["routes"] if path.exists() else ()
    squares = defaultdict(list)
    for r in routes:
        if r["kind"] == "rail" and r["state"] != "built":
            for a, b in zip(r["points"], r["points"][1:]):
                n = int(hypot(b[0]-a[0], b[1]-a[1])//4)+1
                for k in range(n+1):
                    x, y = a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n
                    squares[floor(x/room), floor(y/room)].append((x, y))
    if not squares:
        return None
    return lambda x, y: any(hypot(u-x, v-y) < room for i in (-1, 0, 1) for j in (-1, 0, 1) for u, v in squares.get((floor(x/room)+i, floor(y/room)+j), ()))


def viaducts(areas):
    """Whether a place lies below or right beside a raised road of some networks, as a function of x and y, or None."""
    squares, room = defaultdict(list), 3.
    for a in areas:
        path = ROOT/f"analysis/regions/{a}/highway.pickle"
        for l in pickle.loads(path.read_bytes())["lines"].values() if path.exists() else ():
            for p, q in zip(l["points"], l["points"][1:]):
                far = l["half"]+room
                for i in range(floor((min(p[0], q[0])-far)/25), floor((max(p[0], q[0])+far)/25)+1):
                    for j in range(floor((min(p[1], q[1])-far)/25), floor((max(p[1], q[1])+far)/25)+1):
                        squares[i, j].append((p[0], p[1], q[0]-p[0], q[1]-p[1], far))
    def near(x, y):
        for ax, ay, u, v, far in squares.get((floor(x/25), floor(y/25)), ()):
            t = max(0., min(1., ((x-ax)*u+(y-ay)*v)/(u*u+v*v or 1)))
            if hypot(ax+t*u-x, ay+t*v-y) < far:
                return True
        return False
    return near if squares else None


def towns_of(settings):
    """All cities the areas of a region copy from."""
    return {c["city"] for a in settings["areas"] for c in (a, *a.get("second", ()))}


def services_of(settings, table=None):
    """[(service, place wanted, [(city, model)])] of a region's plan. Lots of the cities the region copies anyway go first, the
    model of the plan before others; those of one more city follow, for where none of the first fits."""
    wanted = settings.get("essential") or ()
    if not wanted:
        return []
    table = table or json.loads((ROOT/"data/city-rules/service_lots.json").read_text("utf-8"))
    own, more, out = towns_of(settings), set(), []
    if not settings.get("own_parts"):  # the other cities that some service needs anyway can help with every other one
        for e in wanted:
            rows = [(c, m) for c, m, _ in table.get(e["service"], ())]
            if not any(c in own for c, _ in rows):
                more |= {r[0] for r in [r for r in rows if r[1] == e["model"]][:1] or rows[:1]}
    for e in wanted:
        rows = [(c, m) for c, m, _ in table.get(e["service"], ())]
        choice, others = [r for r in rows if r[0] in own], [r for r in rows if r[0] not in own]
        named = [r for r in others if r[1] == e["model"]][:1]
        spare = [r for r in others if r[0] in more and r not in named]+named or others[:1]
        if not settings.get("own_parts"):
            more |= {c for c, _ in spare}
            choice = sorted(choice, key=lambda r: r[1] != e["model"])+spare
        out.append((e["service"], e["at"] and tuple(e["at"]), choice))
    return out


def sources(settings, wanted=None):
    """The cities a region copies whole, and of the others only the lots that its services need."""
    extra, own = defaultdict(set), towns_of(settings)
    for _, _, rows in services_of(settings) if wanted is None else wanted:
        for c, m in rows:
            extra[c].add(m)
    return cities(own) | cities(set(extra)-own, extra)


def unlike(settings):
    """How much the ground of a lot may differ in shape from its original ground: as much as the walls round it may take up."""
    return max(UNLIKE, settings.get("wall_height", 0))


class Planner:
    def __init__(self, region, settings, roads, plan):
        from pe_original_blocks import borrowed
        from pe_region_complete import pieces
        self.settings, self.roads = settings, roads
        self.lines = defaultdict(list)  # street middle lines by square of 30, each also in the squares around it
        original = borrowed(settings.get("area", ""))  # streets of the original game beside our blocks
        for line in [*(e["points"] for e in roads["edges"].values()), *original["lines"]]:
            for a, b in zip(line, line[1:]):
                (ax, ay), (bx, by) = map(float, a[:2]), map(float, b[:2])
                for i in range(floor(min(ax, bx)/30)-1, floor(max(ax, bx)/30)+2):
                    for j in range(floor(min(ay, by)/30)-1, floor(max(ay, by)/30)+2):
                        self.lines[i, j].append(((ax, ay), (bx, by)))
        self.street, land = lru_cache(None)(Surface(roads["faces"]+original["faces"])), Surface([dict(p=[q[:3] for q in tri], lift=(0, 0, 0), look="ground") for _, _, tri in pieces(roads, plan)]+original["land"])

        @lru_cache(None)
        def height(x, y):
            return (land(x, y) or self.street(x, y) or (None,))[0]  # the finished ground, as it is around the built roads
        self.height, self.builder = height, Builder(height)
        plots = [r for r in rings(roads["rim"]) if area(r) < -settings["smallest"]]
        self.closed = len(plots)
        plots.sort(key=lambda r: (round(min(p[0] for p in r)), round(min(p[1] for p in r))))
        for row in settings["open"]:
            ring = [tuple(map(float, p)) for p in row["ring"]]
            plots.append(ring if area(ring) < 0 else ring[::-1])
        self.plots, self.masks = plots, [Mask(r) for r in plots]
        for mask in self.masks[self.closed:]:
            mask.close(lambda x, y: any(self.street(x+a, y+b) for a in (-1, 0, 1) for b in (-1, 0, 1)) or (height(x, y) or 0) < settings["lowest"])
        if original["busy"]:
            for mask in self.masks[self.closed:]:
                mask.close(lambda x, y: (floor(x), floor(y)) in original["busy"])
        rail = planned_rails(settings.get("area", ""))  # laid in the last round: nothing may stand on their line by then
        if rail:
            for mask in self.masks:
                mask.close(rail)
        self.most = unlike(settings)
        self.water = settings.get("water")  # ground below this height in any block, such as a canal, stays as it is
        if self.water is not None:
            for mask in self.masks:
                mask.close(lambda x, y: (height(x, y) or 0) < self.water)
        if above := viaducts(settings.get("clear", ())):  # a block may reach below a highway bridge: no building there
            for mask in self.masks:
                mask.close(above)
        self.alone = {k for k, e in enumerate(settings.get("essential") or ()) if e.get("alone")}  # large buildings, each in a block of its own
        self.kept = {}  # blocks without houses: {number: "park", "square" or "car park"}
        self.wanted, self.services, self.musts, self.by_spot = services_of(settings), {}, {}, False
        self.cities = sources(settings, self.wanted)
        self.road = {t for c in rule_book()["cities"].values() for t in c["road"]}
        self.known, self.lacking, self.pads, self.shapes, self.banned, self.doors = {}, [], [], {}, set(), {}
        self.styles, self.rules = rule_book()["plots"], {a["name"]: a for a in settings["areas"]}
        self.empty = [[list(row) for row in m.rows] for m in self.masks]
        self.used, self.lots, self.random = defaultdict(list), [], Random(settings["seed"])
        self.zones = zones(settings.get("clear", ()))

    def stand(self, rule, number, source, front, out):
        """Place one lot if its buildings fit the plot. Returns whether it did."""
        lots, places, _ = self.cities[rule["city"]]
        lot = lots[source]
        if number >= self.closed:  # an outline drawn by hand: it may overlap the pavement, so look for that from inside
            step = lambda d: (front[0]+cos(out)*d/2, front[1]+sin(out)*d/2)
            front = next((step(d) for d in range(-16, 20) if self.street(*step(d+3))), front)
        kerb = front
        if rule.get("back"):  # a wide building beside a street that bends a little
            front = front[0]-cos(out)*rule["back"], front[1]-sin(out)*rule["back"]
        off = self.unlike(rule, source, front, out)
        if self.barred(source, number, front) in self.banned or (source, number) in self.banned or off is None or off > self.most or not self.fronts(kerb, out):
            return False
        asked, turn = front, out-lot["out"]
        shift = (lot["span"][0]+lot["span"][1])/2
        c, s = cos(lot["out"]), sin(lot["out"])
        go = move(turn, (lot["line"][0]-s*shift, lot["line"][1]+c*shift), front)
        if any(hypot(go(lot["main"]["at"])[0]-x, go(lot["main"]["at"])[1]-y) < rule.get("apart", self.settings["apart"]) for x, y in self.used[source]) or len(self.used[source]) >= rule.get("repeat", 2):
            return False
        mask, own = self.masks[number], [places[i] for i in (source, *lot["small"])]
        quads = [[go(p) for p in h["ring"]] for h in own]
        if not self.clear(number, mask, quads[0]) or not self.roomy(rule, number, quads[0]):
            return False
        whole = [(h, q) for h, q in zip(own, quads) if h is own[0] or self.clear(number, mask, q)]
        placed = lambda h: [(u-shift, v) for u, v in (local(lot, p) for p in h["ring"])]
        for keep in ([whole, whole[:1]] if len(whole) > 1 else [whole]):  # with its garage, or alone where that doesn't fit
            spots = [p for h, _ in keep for p in placed(h)]
            house = [min(p[0] for p in spots), max(p[0] for p in spots), min(p[1] for p in spots), max(p[1] for p in spots)]
            loose = belongings(lot, places, rule.get("whole"))
            pad = [house[0]-APRON, house[1]+APRON, max(house[2]-APRON, min(house[2], 0.)), house[3]+APRON]
            for u, v in (local(lot, places[i]["pos"]) for i in loose):  # pumps stand on the same level ground as their building
                pad = [min(pad[0], u-shift-1), max(pad[1], u-shift+1), min(pad[2], max(v-1, .3)), max(pad[3], v+1)]
            base = Plot(dict(front=front, out=out, pad=pad, top=None, over=number in self.on_land))
            if not all(apart(base.corners(house), Plot(r).corners(r["house"])) for r in self.lots if r["plot"] == number):
                continue
            seat = self.seat(rule, lot, [h for h, _ in keep], go, base)
            if seat and self.settings.get("lot_rise"):  # no house up a slope or down in a hollow
                from pe_open_blocks import rise
                far = rise(Plot(dict(front=front, back=rule.get("back", 0), out=out, pad=pad, top=seat[1])), self.height, self.street)
                seat = seat if far is not None and far <= self.settings["lot_rise"] else None
            if seat:
                break
        else:
            return False
        for h, q in keep:
            parts = [places[i] for i in lot["parts"] if self.top(places, i) == h["id"] and places[i]["type"] not in ("interior", "water", "railway") and span(places[i], self.models) < max(WIDEST, 1.3*span(h, self.models))]
            self.builder.house(dict(brief(h, self.models), ring=h["ring"], level=lot["base"], parts=[brief(p, self.models) for p in (*parts, *((places[i] for i in loose) if h is own[0] else ()))]), turn, go, number, source, seat[0])
            mask.take(q, .4)
        self.used[source].append(go(lot["main"]["at"]))
        rows = [placed(h) for h, _ in keep]
        boxes = [[min(p[0] for p in r), max(p[0] for p in r), min(p[1] for p in r), max(p[1] for p in r)] for r in rows]
        self.lots.append(dict(unlike=off, source=source, city=rule["city"], area=rule["name"], plot=number, turn=turn, front=front, out=out, go=go, house=house, pad=pad, top=seat[1],
                              boxes=boxes, door=self.door(lot, shift), asked=asked, **({"over": True} if number in self.on_land else {}), **({"back": rule["back"]} if rule.get("back") else {})))
        return True

    def fronts(self, front, out):
        """Whether a front has a street right before it and runs along that street."""
        (x, y), c, s = front, cos(out), sin(out)
        if not any(self.street(x+c*d, y+s*d) for d in (1, 2, 3, 4)):
            return False
        def far(line):
            (ax, ay), (bx, by) = line
            t = max(0, min(1, ((x-ax)*(bx-ax)+(y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2 or 1)))
            return hypot(ax+t*(bx-ax)-x, ay+t*(by-ay)-y)
        near = self.lines.get((floor(x/30), floor(y/30)))
        if not near:
            return False
        a, b = min(near, key=far)
        return sound.askew(out, atan2(b[1]-a[1], b[0]-a[0])) <= .2

    def barred(self, source, number, front):
        """What is not tried again after a house looked wrong: the house in this whole block, or ("by_spot") only at this place."""
        return (source, number, round(front[0]/6), round(front[1]/6)) if self.settings.get("by_spot") or self.by_spot else (source, number)

    def door(self, lot, shift):
        """Where the front door is along the street, or the middle of the house."""
        h = lot["main"]
        if h["id"] not in self.doors:
            from pe_neighbourhoods import meshes
            import pe_world_formats as fmt
            found = []
            for corners, texture in meshes([h["model"]], ()).get(h["model"], ((), ""))[0]:
                if "door" in texture and "garage" not in texture:
                    q = [local(lot, fmt.transform(c[:3], h["pos"], h["quat"])) for c in corners]
                    if min(p[1] for p in q) < lot["house"][2]+5:
                        found.append((round(min(p[1] for p in q)), sum(p[0] for p in q)/3))
            self.doors[h["id"]] = min(found)[1] if found else (lot["house"][0]+lot["house"][1])/2
        return self.doors[h["id"]]-shift

    def relief(self, rule, source):
        """The shape of a lot's original ground: (place along the front, place to the back, height above the front middle)."""
        if source not in self.shapes:
            lots, _, original = self.cities[rule["city"]]
            lot = lots[source]
            c, s, (a, b), h = cos(lot["out"]), sin(lot["out"]), lot["span"], lot["house"]
            mid, rows = (a+b)/2, []
            for v in (.5, (h[2]+h[3])/2, min(lot["deep"], h[3]+2)):
                for u in (max(a, h[0]), mid, min(b, h[1])):
                    hit = original.at(lot["line"][0]-s*u-c*v, lot["line"][1]+c*u-s*v, lot["base"]+5, lot["base"]-5)
                    if hit:
                        rows.append((u-mid, v, hit[0]))
            level = sorted(z for _, v, z in rows if v == .5) or [lot["base"]]
            self.shapes[source] = [(u, v, z-level[len(level)//2]) for u, v, z in rows]
        return self.shapes[source]

    def unlike(self, rule, source, front, out):
        """How far the ground at a place differs in shape from a lot's original ground, or None off our land."""
        c, s, rows = cos(out), sin(out), []
        for u, v, z in self.relief(rule, source):
            here = self.height(front[0]-s*u-c*v, front[1]+c*u-s*v)
            if here is None:
                return None
            rows.append((v, here-z))
        if not rows:
            return None
        level = sorted(d for v, d in rows if v == .5) or sorted(d for _, d in rows)
        return max(abs(d-level[len(level)//2]) for _, d in rows)

    def seat(self, rule, lot, houses, go, plot):
        """(rise, pad surface) for a house on ground of its own, level with the street in front, or None where that can't look right.

        The pad has the slope of the original ground under the house, so doors and steps meet it."""
        original = self.cities[rule["city"]][2]
        for h in houses:
            if self.closed_up(rule, h, ())[0] > OPEN:
                return None
        spots = [(*go(p), (original.at(*p, lot["base"]+3, lot["base"]-3) or (lot["base"],))[0]) for h in houses for p in edge(h["ring"], 2., .5)]
        a, b, c = fitted(spots)
        if max(abs(a*x+b*y+c-z) for x, y, z in spots) > ROUGH:  # stepped ground: level, at the height of the front
            ahead = sorted(z for x, y, z in spots if plot.local(x, y)[1] < plot.pad[2]+APRON+1)
            if not ahead or not all(self.levels(rule, h, ahead[len(ahead)//2]) for h in houses):
                return None
            a, b, c = 0., 0., ahead[len(ahead)//2]
        around = []
        (u0, u1, v0, v1), n = plot.pad, 8
        for i in range(n+1):
            for u, v in ((u0+(u1-u0)*i/n, v0), (u0+(u1-u0)*i/n, v1), (u0, v0+(v1-v0)*i/n), (u1, v0+(v1-v0)*i/n)):
                x, y = plot.world(u, v)
                if (z := self.height(x, y)) is not None:
                    around.append((v == v0, z-a*x-b*y-c))
        ahead = sorted(d for f, d in around if f)
        if not ahead:
            return None
        lift = (ahead[0]+ahead[-1])/2+.04
        if plot.lot.get("over"):  # the original's own land can't be dug away: the house stands on top of its highest place
            inner = [(x, y, z) for i in range(n+1) for j in range(n+1) for x, y in (plot.world(u0+(u1-u0)*i/n, v0+(v1-v0)*j/n),) if (z := self.height(x, y)) is not None]
            lift = max([lift, *(d+PLATE for _, d in around), *(z-a*x-b*y-c+PLATE for x, y, z in inner)])
        hilly = self.settings.get("wall_height", 0)  # a city on hills: retaining walls, as in San Fierro
        doorstep = STREET_WALL-.05 if hilly and plot.pad[1]-plot.pad[0] > WIDE else DOORSTEP
        if ahead[-1]-ahead[0] > 2*doorstep or plot.lot.get("over") and lift-ahead[0] > 2*doorstep+PLATE or max(abs(d-lift) for _, d in around) > max(UNEVEN, hilly):
            return None
        return lift, [a, b, c+lift]

    def levels(self, rule, h, z):
        """Whether a house reaches the ground on every side when that is level."""
        key = h["id"], "level"
        if key not in self.known:
            self.known[key] = sound.looks(sound.moved(h["model"], h["pos"], h["quat"]), h["ring"], lambda x, y: z)[1] <= HANGING
        return self.known[key]

    def closed_up(self, rule, h, parts):
        """(open, hanging) of a building where it stands in the original."""
        if h["id"] not in self.known:
            original = self.cities[rule["city"]][2]
            faces = [t for p in (h, *(q for q in parts if q["type"] in SOLID)) for t in sound.moved(p["model"], p["pos"], p["quat"])]
            self.known[h["id"]] = sound.looks(faces, h["ring"], lambda x, y: (original.at(x, y, h["level"]+5, h["level"]-5) or (h["level"],))[0])
        return self.known[h["id"]]

    def roomy(self, rule, number, quad):
        """Homes need ground of their own on every side, for a yard and a fence."""
        if self.styles[rule["plot_style"]].get("paved"):
            return True
        wide = []
        for i, p in enumerate(quad):
            x, y = p
            for q in (quad[i-1], quad[(i+1) % 4]):
                n = hypot(p[0]-q[0], p[1]-q[1]) or 1
                x, y = x+(p[0]-q[0])/n*ROOM, y+(p[1]-q[1])/n*ROOM
            wide.append((x, y))
        return all(apart(wide, r["quad"]) for r in self.builder.rows if r["quad"] and r["plot"] == number)

    def clear(self, number, mask, quad):
        """Fits the plot, touches no roadway and none of the buildings that already stand there."""
        return (self.inside(mask, quad) and not any((hit := self.street(*p)) and hit[1] != "pave" for p in samples(quad, 2.))
                and all(apart(quad, r["quad"]) for r in self.builder.rows if r["quad"] and r["plot"] == number))

    @staticmethod
    def inside(mask, quad):
        """Fits the plot. Shops stand on the pavement line, so a hand's width over it is allowed."""
        mx, my = middle(quad)
        smaller = [(mx+(x-mx)*(1-1.2/max(2, hypot(x-mx, y-my))), my+(y-my)*(1-1.2/max(2, hypot(x-mx, y-my)))) for x, y in quad]
        return mask.free(mx, my) and all(mask.free(*p) for p in edge(smaller, 2.))

    @staticmethod
    def top(places, i):
        while places[i].get("part_of") in places:
            i = places[i]["part_of"]
        return i

    def fill(self, rule, number):
        """Lots along all frontages of a plot, the longest first.

        Every lot is chosen on its own for ground like its original ground. The original neighbour goes first only where its
        ground matches too.
        """
        lots, places, _ = self.cities[rule["city"]]
        refuse = tuple(self.settings.get("refuse", ()))  # beginnings of names, such as buildings that show a bare back to the street
        good = {k: v for k, v in lots.items() if usable(v, rule, places, self.road) and not (refuse and str(v["main"].get("name") or places[k]["name"]).lower().startswith(refuse))}
        for run in chains(self.plots[number], self.street):
            s, end, last = 0., (len(run)-1)*STEP, None
            while s < end-8:
                choice = []
                for k, lot in good.items():
                    if len(self.used[k]) >= rule.get("repeat", 2):
                        continue
                    place = spot(run, s, lot["span"][1]-lot["span"][0], rule.get("bend", 1.))
                    off = place and self.unlike(rule, k, *place)
                    if off is not None and off < self.most:
                        beside = last is not None and good[last]["left"] == k and off < LIKE
                        choice.append((not beside, round(off/LIKE), len(self.used[k]), off, k, place))
                for *_, k, place in sorted(choice):
                    if self.stand(rule, number, k, *place):
                        s, last = s+good[k]["span"][1]-good[k]["span"][0], k
                        break
                else:
                    s, last = s+STEP, None

    def must(self, rule):
        """Buildings an area cannot do without get the first choice of frontage. Those that stand already are left alone."""
        lots, here = self.cities[rule["city"]][0], {(r["source"], r["plot"]) for r in self.lots}
        for n, model in enumerate(rule.get("must", ())):
            if self.musts.get((rule["name"], n)) in here:
                continue
            self.lacking = [r for r in self.lacking if r[:2] != (model, rule["name"])]
            order = {m: i for i, m in enumerate(model if isinstance(model, (list, tuple)) else [model])}
            choice = [k for k, v in lots.items() if v["main"]["model"] in order and v["slope"] < 4]
            choice.sort(key=lambda k: (order[lots[k]["main"]["model"]], lots[k]["slope"]))
            for number, run in sorted(((p, r) for p in rule["plots"] for r in chains(self.plots[p], self.street)), key=lambda t: -len(t[1])):
                if any((place := spot(run, s, lots[k]["span"][1]-lots[k]["span"][0])) and self.stand(rule, number, k, *place) for k in choice for s in range(0, len(run)*2, 3)):
                    self.musts[rule["name"], n] = self.lots[-1]["source"], number
                    break
            else:
                self.lacking.append((model, rule["name"], [self.known.get(k) for k in choice]))

    def serve(self, only=None):
        """Every service of the plan that does not stand yet, such as a fuel station: on the frontage nearest to where the plan wants
        it. Runs before the houses, and again for blocks whose houses are replaced."""
        built = [a for a in self.settings["areas"] if a.get("build", True) and not a.get("roadside")]
        middle = {n: (sum(p[0] for p in self.plots[n])/len(self.plots[n]), sum(p[1] for p in self.plots[n])/len(self.plots[n])) for a in built for n in a["plots"]}
        rule_of = {n: a for a in built for n in a["plots"]}
        for k, (service, at, choice) in sorted(enumerate(self.wanted), key=lambda r: r[0] not in self.alone):  # the large ones first
            stands = self.services.get(k)
            if stands and any((r["city"], r["source"], r["plot"]) == stands["lot"] for r in self.lots):
                continue
            self.services.pop(k, None)
            if k in self.alone:
                near = self.roomiest(service, at, middle, rule_of) if only is None else []
            else:
                own_blocks = self.lone()
                near = [n for n in sorted(middle, key=lambda n: hypot(middle[n][0]-at[0], middle[n][1]-at[1]))[:30] if n not in own_blocks]
            own = towns_of(self.settings)
            for number, home in [(n, home) for home in (True, False) for n in near if only is None or n in only]:  # its own cities in every block before another city
                runs = sorted(chains(self.plots[number], self.street), key=len, reverse=True)
                hit = next(((city, i) for city, model in choice if (city in own) == home for i, v in self.cities[city][0].items()
                            if v["main"]["model"] == model and v["slope"] < 4 and usable(v, dict(districts=[v["main"]["district"]]), self.cities[city][1], self.road)
                            and any((place := spot(run, s, v["span"][1]-v["span"][0])) and self.stand(dict(rule_of[number], city=city, repeat=3, whole=True, **(dict(back=6.) if k in self.alone and number in self.on_land else {})), number, i, *place) for run in runs for s in range(0, len(run)*2, 4))), None)
                if hit:
                    self.services[k] = dict(service=service, lot=(*hit, number), at=[round(v) for v in self.lots[-1]["front"][:2]], name=self.cities[hit[0]][1][hit[1]]["name"])
                    break

    @property
    def old(self):
        """The blocks that lie between original streets (pe_original_blocks.py)."""
        return {self.closed+i for i, r in enumerate(self.settings.get("open") or ()) if r.get("by") in ("original", "land")}

    @property
    def on_land(self):
        """The blocks that lie on the original's own ground, where nothing of ours is."""
        return {self.closed+i for i, r in enumerate(self.settings.get("open") or ()) if r.get("by") == "land" or r.get("land")}

    def lone(self):
        """The blocks that belong to one large building and its car park."""
        return {v["lot"][2] for k, v in self.services.items() if k in self.alone}

    def roomiest(self, service, at, middle, rule_of):
        """Blocks in which a large building could stand alone: near the place the plan names, or else among the shops, the smallest first."""
        from pe_open_blocks import Frame, grade, rules, size as land
        r, busy, out = rules()["large"][service], {q["plot"] for q in self.lots}, []
        for n in middle:
            ring = [p[:2] for p in self.plots[n]]
            if (n < self.closed or n in self.old) and n not in busy and r["size"][0] <= land(ring) <= r["size"][1] and grade(ring, self.height, Frame(ring)) <= r["grade"]:
                kind = rule_of[n].get("like", "").split(" of ")[0]
                out.append((hypot(middle[n][0]-at[0], middle[n][1]-at[1]) if at else (kind not in ("shops", "downtown"), land(ring)), n))
        return [n for _, n in sorted(out)][:12]

    def serve_well(self):
        """The services and the buildings of the roadside communities, each looked at on its finished plot while the blocks are still empty, so that one that doesn't look right finds another place."""
        self.by_spot, tries = True, Counter()  # the same building may still stand elsewhere in the block, but not after TRIES failures
        for turn in range(40):
            self.serve()
            for rule in self.settings["areas"]:
                if rule.get("roadside"):
                    self.must(rule)
            numbers = {r["plot"] for r in self.lots}
            self.bound(numbers)
            wrong = self.wrong(numbers)
            if not wrong:
                break
            last = {r["plot"]: r["source"] for r in self.lots if (r["source"], r["plot"]) in wrong}  # two may only be too close: the first stays
            gone = wrong if turn > 30 else {(source, plot) for plot, source in last.items()}
            tries.update(gone)
            self.drop(gone)
            self.banned |= {q for q in gone if tries[q] >= TRIES}
        self.by_spot = False

    def bound(self, numbers):
        """Bounds, path, drive and fence of every plot in some blocks. Needs all their houses in place."""
        for number in numbers:
            mine = [r for r in self.lots if r["plot"] == number]
            plots, base = [Plot(r) for r in mine], self.empty[number]
            free = self.within(number)
            grow(plots, free, apart)
            stand, houses = [], [(p, r) for p in plots for r in p.lot["boxes"]]
            for p in plots:
                dice = Random(f"{p.lot['source']} {p.lot['front']}")
                style = self.styles[self.rules[p.lot["area"]]["plot_style"]]
                p.lot["lawn"] = dice.choice(style["lawn"])
                p.lot["ground"] = choose(self.rules[p.lot["area"]], style, p.lot, [r for r in self.lots if r is not p.lot])
                arrange(p, ways(self.rules[p.lot["area"]], style, p.lot["ground"]), p.lot["door"], p.lot["boxes"][1:], dice, self.street)
                fence(p, style, dice, houses, free, stand)

    def within(self, number):
        """Whether a place belongs to a block: exactly by its outline, and never on a street."""
        ring, old, m = [p[:2] for p in self.plots[number]], self.empty[number], self.masks[number]
        def free(x, y):
            if number < self.closed:
                return inside(x, y, ring) and (self.water is None or (self.height(x, y) or 0) >= self.water)
            i, j = floor(x-m.x), floor(y-m.y)
            return 0 <= i < m.w and 0 <= j < m.h and old[j][i] == 1 and not self.street(x, y)
        return free

    def settle(self):
        """Bound all plots, look at every house again with its finished ground, and replace the ones that don't look right."""
        numbers = set(range(len(self.plots)))  # blocks to look at: all of them first, then the ones that changed
        self.bound(numbers)
        for turn in range(25):
            wrong = self.wrong(numbers)
            if not wrong:
                return
            numbers = self.drop(self.gives_way(wrong))
            for number in numbers:
                if turn < self.settings.get("rounds", 4) and self.wanted:
                    self.serve({number})
                if turn < self.settings.get("rounds", 4) and (home := next((a for a in self.settings["areas"] if number in a["plots"] and a.get("roadside")), None)):
                    self.must(home)
                if turn < self.settings.get("rounds", 4) and number not in self.kept:  # later rounds only take away, so that nothing unfit is left at the end
                    self.fill(next(a for a in self.settings["areas"] if number in a["plots"]), number)
            self.bound(numbers)

    def wrong(self, numbers):
        """{(lot, block)} of the houses in some blocks that don't look right on their finished ground."""
        from pe_region_complete import sound_buildings, terraced
        land = lambda x, y: None if (z := self.height(x, y)) is None else (z, "ground")
        city = dict(lots=[r for r in self.lots if r["plot"] in numbers], objects=[o for o in self.builder.rows if o["plot"] in numbers])
        bad = {(r[1][0], r[1][1]) for r in sound_buildings(city, terraced(city, land), self.street)}
        wrong = {(o["block"], o["plot"]) for o in city["objects"] if o["quad"] and tuple(round(v) for v in o["at"][:2]) in bad}
        wrong |= {(r["source"], r["plot"]) for r in city["lots"] if steep(Plot(r), self.height, self.settings.get("wall_height", 1.))}
        return wrong | {(o["block"], o["plot"]) for o in city["objects"] if o["quad"] and self.on_road(o)}  # beside a bend a house can lean over the road

    def gives_way(self, wrong):
        """The same list, but a service that stood well while its block was empty stays: the house nearest to it goes instead, as long as there is one."""
        services, out = {v["lot"][1:] for v in self.services.values()}, set()
        for source, plot in wrong:
            mine = next((r for r in self.lots if (r["source"], r["plot"]) == (source, plot)), None)
            others = [r for r in self.lots if r["plot"] == plot and (r["source"], plot) not in services]
            if (source, plot) in services and mine and others:
                near = min(others, key=lambda r: hypot(r["front"][0]-mine["front"][0], r["front"][1]-mine["front"][1]))
                out.add((near["source"], plot))
            else:
                out.add((source, plot))
        return out

    def drop(self, wrong):
        """Take houses away again, and never try them there a second time. Returns their blocks."""
        self.banned |= {self.barred(r["source"], r["plot"], r["asked"]) for r in self.lots if (r["source"], r["plot"]) in wrong}
        for lot in [r for r in self.lots if (r["source"], r["plot"]) in wrong]:
            self.lots.remove(lot)
            spot = lot["go"](self.cities[lot["city"]][0][lot["source"]]["main"]["at"])
            self.used[lot["source"]] = [p for p in self.used[lot["source"]] if hypot(p[0]-spot[0], p[1]-spot[1]) > .1]
        self.builder.rows[:] = [o for o in self.builder.rows if (o["block"], o["plot"]) not in wrong]
        numbers = {n for _, n in wrong}
        for number in numbers:
            self.masks[number].rows = [type(row)(old) for row, old in zip(self.masks[number].rows, self.empty[number])]
            for o in self.builder.rows:
                if o["quad"] and o["plot"] == number:
                    self.masks[number].take(o["quad"], .4)
        return numbers

    def on_road(self, house):
        """The two tests of pe_region_complete.py: its outline on a roadway, or any part of it in the space over one."""
        return any((hit := self.street(*p)) and hit[1] != "pave" for p in samples(house["quad"], 2.)) or bool(self.zones and reaches(house, self.zones))

    def allowed(self, model, x, y, z):
        """Whether a plant may stand here by config/object_rules.json: far from highways, ramps, bridges and junctions."""
        if self.zones is None:
            return True
        return too_close(dict(model=model, at=(x, y, z)), self.models, self.zones) is None

    def taken_back(self):
        """Take the plant placed last away again when, as it stands, it is too close to a road or reaches into the space over one."""
        row = self.builder.rows[-1]
        if self.zones is None or not (too_close(row, self.models, self.zones) or reaches(row, self.zones)):
            return False
        self.builder.rows.pop()
        return True

    def tidy(self):
        """Loose pieces that came with a building, such as a container, go when they reach into a road."""
        gone = [r for r in self.builder.rows if self.zones and r["part_of"] and r["type"] in ("structure", "small structure", "street object", "fence or wall", "sign") and reaches(r, self.zones)]
        for r in gone:
            print("left out, it reaches into a road:", r["name"], [round(v) for v in r["at"]])
        self.builder.rows = [r for r in self.builder.rows if r not in gone]

    def furnish(self):
        """Garden plants of a house on its new lawn. Nothing else of the original surroundings comes along."""
        for lot in self.lots:
            lots, places, ground = self.cities[lot["city"]]
            plot = Plot(lot)
            a, b, c, d = lot["rect"]
            for i in lots[lot["source"]]["with"]:
                p = brief(places[i], self.models)
                if p["type"] != "plant" or abs(p["quat"][0])+abs(p["quat"][1]) > .15 or self.spread(p["model"]) >= CROWN:
                    continue
                x, y = lot["go"](p["pos"])
                u, v = plot.local(x, y)
                if not (a+1 < u < b-1 and c+1 < v < d-1) or cover(plot, u, v) != "lawn" or lot.get("ground") and not soft(ground_at(plot, None, "lawn", v)) or any(r and plot.holds(x, y, r, .8) for r in (lot["path"], lot["drive"], *lot["boxes"])):
                    continue
                base = lots[lot["source"]]["base"]
                hit = ground.at(p["pos"][0], p["pos"][1], base+3, base-3)
                over = p["pos"][2]-(hit[0] if hit else base)
                land = self.height(x, y)
                if self.taken(x, y) or land is None or over+p["low"] > .3 or not self.allowed(p["model"], x, y, land):
                    continue
                self.builder.put(p, lot["turn"], lot["go"], plot.height(x, y, land)+over, lot["plot"], lot["source"])
                if self.taken_back():
                    continue
                self.masks[lot["plot"]].take([(x-.6, y-.6), (x+.6, y-.6), (x+.6, y+.6), (x-.6, y+.6)], 0)

    def spread(self, model):
        """How wide a model is."""
        m = self.models[str(model)]
        return max(m["high"][k]-m["low"][k] for k in (0, 1))

    def rooted(self, model):
        """Whether a plant is a tree of its own whose trunk starts at the ground, not leaves for a planter or a whole copse."""
        low, high = self.models[str(model)]["low"], self.models[str(model)]["high"]
        return high[2] > 3 and low[2] < 1.4 and self.spread(model) < CROWN

    def owner(self, x, y):
        """The plot a place belongs to."""
        return next((n for n, r in enumerate(self.lots) if abs(x-r["front"][0]) < 110 and abs(y-r["front"][1]) < 110 and Plot(r).holds(x, y)), None)

    def green(self, rule, number):
        """Trees of the same neighbourhood on land no lot has taken."""
        lots, places, _ = self.cities[rule["city"]]
        kinds = Counter(places[i]["model"] for v in lots.values() if v["main"]["district"] in rule["districts"] for i in v["with"] if places[i]["type"] == "plant" and self.rooted(places[i]["model"]))
        kinds = [(m, n) for m, n in kinds.most_common(5)]
        mask, stood = self.masks[number], []
        free = [(mask.x+i+.5, mask.y+j+.5) for j, row in enumerate(mask.rows) for i, v in enumerate(row) if v]
        self.random.shuffle(free)
        want = len(free)/rule.get("tree_every", 260)
        for x, y in free:
            if len(stood) >= want or not kinds:
                break
            model = self.random.choices([m for m, _ in kinds], [n for _, n in kinds])[0]
            crown = self.spread(model)
            room = max(3., .4*crown)  # a crown stays off streets and roofs, and trees don't grow into one another
            if all(mask.free(x+r*cos(k*pi/4), y+r*sin(k*pi/4)) for r in {3., room} for k in range(8)) and all(hypot(x-a, y-b) > max(9., .35*(crown+c)) for a, b, c in stood) and self.owner(x, y) is None and not self.taken(x, y) and (z := self.height(x, y)) is not None:
                if not self.allowed(model, x, y, z):
                    continue
                turn, m = self.random.uniform(0, 2*pi), self.models[str(model)]
                self.builder.put(dict(id=None, model=model, name=m["name"], type="plant", pos=(0, 0, 0), quat=(0, 0, 0, 1)), turn, move(turn, (0, 0), (x, y)), z-.05, number, None)
                if not self.taken_back():
                    stood.append((x, y, crown))

    def share(self, number):
        """How much of a plot lies under buildings."""
        return sum(size(r["quad"]) for r in self.builder.rows if r["plot"] == number and r["quad"])/-area(self.plots[number])

    def run(self):
        self.models = json.loads((ROOT/"data/city-survey/models.json").read_text("utf-8"))
        kinds, notes = {}, []
        self.serve_well()
        from pe_open_blocks import fields, lay, leftover, reserve, slopes
        self.kept = places = reserve(self) | {n: "car park" for n in self.lone()} | fields(self)
        walks = slopes(self, places)
        for rule in self.settings["areas"]:
            self.must(rule)
            for number in sorted(rule["plots"], key=lambda n: area(self.plots[n])):
                kinds[number] = rule["name"]
                if rule.get("build", True) and number not in places:
                    self.fill(rule, number)
                    for more in rule.get("second", ()):  # nothing of its own neighbourhood fits, such as buildings from a steep street on flat ground
                        if self.share(number) < FULL:
                            self.fill(dict(rule, **more), number)
        self.settle()
        places |= leftover(self, places, walks)
        self.services = {k: v for k, v in self.services.items() if any((r["city"], r["source"], r["plot"]) == v["lot"] for r in self.lots)}
        print(f"{len(self.services)} of {len(self.wanted)} essential buildings stand; missing:", sorted(w[0] for k, w in enumerate(self.wanted) if k not in self.services))
        self.taken = Taken(self.lots, self.street).by  # roads, houses, plots and fences stand; what follows gives way
        self.tidy()
        grounds = lay(self, {n: "slope park" for n in walks} | places, walks)
        self.furnish()
        for rule in self.settings["areas"]:
            for number in rule["plots"]:
                if not any(inside(*p, [q[:2] for q in self.plots[number]]) for p in self.settings.get("bare", ())):  # an airfield: nothing grows there
                    self.green(dict(rule, tree_every=grounds[number]["trees"]) if number in grounds else rule, number)
                mine = [r for r in self.lots if r["plot"] == number]
                built = sum(size(r["quad"]) for r in self.builder.rows if r["plot"] == number and r["quad"])
                notes.append(dict(plot=number, area=rule["name"], land=round(-area(self.plots[number])), lots=len(mine), cover=round(built/-area(self.plots[number]), 2), pairs=self.pairs(mine, rule)))
        plants = [r["at"] for r in self.builder.rows if r["type"] == "plant"]
        if self.settings.get("street_things"):  # new regions: everything along the streets, as in the copied neighbourhoods
            from pe_street_things import furnish
            print("along the streets:", furnish(self))
        else:
            lamps(self.roads, self.street, self.builder, lambda x, y: self.taken(x, y) or any(abs(q[0]-x) < .8 and abs(q[1]-y) < .8 for q in plants))
        left = [n for n in range(len(self.plots)) if n not in kinds]
        if left:
            raise SystemExit(f"Plots without an area: {left}")
        concrete = paving(self.settings, kinds, self.lots, self.plots, [*range(self.closed), *sorted(self.old)], self.styles)
        concrete = {n: t for n, t in concrete.items() if n not in walks}
        bare = set(misplaced(self.lots, self.plots, concrete, self.builder.rows, self.street))
        self.builder.rows = [r for n, r in enumerate(self.builder.rows) if n not in bare]
        print(len(bare), "plants taken away that would grow out of concrete")
        keep = ("unlike", "source", "city", "area", "plot", "turn", "front", "out", "house", "boxes", "pad", "top", "rect", "lawn", "ground", "path", "drive", "fence", "door")
        return dict(region=None, closed=self.closed, old=sorted(self.old), finished=sorted(self.on_land), plots=[[[round(v, 2) for v in p] for p in r] for r in self.plots], kinds=[kinds[n] for n in range(len(self.plots))], notes=notes,
                    between=concrete, grounds=grounds,
                    lots=[{k: r[k] for k in (*keep, *(k for k in ("over", "back") if k in r))} for r in self.lots], lacking=self.lacking, objects=self.builder.rows,
                    services=list(self.services.values()), missing=[w[0] for k, w in enumerate(self.wanted) if k not in self.services])

    def pairs(self, mine, rule):
        """How many lots stand beside a lot that is their neighbour in the original too."""
        known = lambda r: self.cities[r["city"]][0][r["source"]]
        near = lambda r: any(q["source"] in (known(r)["left"], known(r)["right"]) and hypot(q["front"][0]-r["front"][0], q["front"][1]-r["front"][1]) < 60 for q in mine)
        return sum(map(near, mine))


def zones(areas):
    """The no-object zones of some road areas and highway networks, or None when the region names none."""
    if not areas:
        return None
    rows, spots, stars = [], [], []
    for a in areas:
        for whole, part in zip((rows, spots, stars), built(a)):
            whole += part
    if not rows:
        raise SystemExit(f"No finished roads for {', '.join(areas)}: build the roads before placing objects")
    return Zones(rows, spots, stars)


def too_close(row, models, zone):
    """The rule of config/object_rules.json that a plant breaks where it stands, or None. The check of a finished plan asks the same."""
    m = models[str(row["model"])]
    crown = min(6, max(m["high"][0]-m["low"][0], m["high"][1]-m["low"][1])/2)
    return zone.why(*row["at"][:3], kind_of(m["name"], "plant"), crown, m["high"][2]-m["low"][2])


def local(lot, p):
    """(along the street, back from the pavement) of an original place in the frame of its lot."""
    c, s = cos(lot["out"]), sin(lot["out"])
    dx, dy = p[0]-lot["line"][0], p[1]-lot["line"][1]
    return -dx*s+dy*c, -(dx*c+dy*s)


def fitted(spots):
    """The plane z = ax+by+c closest to some points."""
    n = len(spots)
    mx, my, mz = (sum(p[i] for p in spots)/n for i in (0, 1, 2))
    xx, xy, yy, xz, yz = (sum((p[i]-m)*(p[j]-k) for p in spots) for i, m, j, k in ((0, mx, 0, mx), (0, mx, 1, my), (1, my, 1, my), (0, mx, 2, mz), (1, my, 2, mz)))
    d = xx*yy-xy*xy
    a, b = (xz*yy-yz*xy)/d, (yz*xx-xz*xy)/d
    return a, b, mz-a*mx-b*my


def turned(quat, turn):
    """A placed rotation turned further about the upright."""
    c, s = cos(turn/2), sin(turn/2)
    x, y, z, w = quat
    return x*c-y*s, y*c+x*s, z*c+w*s, w*c-z*s


def span(p, models):
    """The longer side of a model on the ground."""
    m = models[str(p["model"])]
    return max(m["high"][0]-m["low"][0], m["high"][1]-m["low"][1])


def brief(p, models):
    m = models[str(p["model"])]
    return dict(id=p["id"], model=p["model"], name=p["name"], type=p["type"], pos=p["pos"], quat=p["quat"], low=m["low"][2], high=m["high"][2])


def remembered(planner, save=False):
    """What was found out about original buildings (doors, open sides) in earlier runs. It holds as long as the tools that measure it are the same."""
    from hashlib import sha256
    file = ROOT/"analysis/neighbourhoods/buildings_known.pickle"
    tools = sha256(b"".join((ROOT/"tools"/n).read_bytes() for n in ("pe_building_sound.py", "pe_neighbourhoods.py", "pe_neighbourhood_plan.py"))).hexdigest()
    old = pickle.loads(file.read_bytes()) if file.exists() else {}
    if old.get("tools") != tools:
        old = dict(tools=tools, known={}, doors={})
    if save:
        old["known"].update(planner.known)
        old["doors"].update(planner.doors)
        new = file.with_suffix(f".{planner.settings['seed']}")
        new.write_bytes(pickle.dumps(old, 4))
        new.replace(file)
    else:
        planner.known, planner.doors = dict(old["known"]), dict(old["doors"])


def main(region):
    settings = saved(ROOT, "region_builds")[region]
    roads = pickle.loads((ROOT/"analysis/regions"/settings["area"]/"roads.pickle").read_bytes())
    from pe_road_cut import ground_parts, joined
    plan = joined(ground_parts(ROOT, roads["area"]))
    planner = Planner(region, settings, roads, plan)
    remembered(planner)
    result = dict(planner.run(), region=region)
    remembered(planner, True)
    folder = ROOT/"analysis/regions"/region
    folder.mkdir(parents=True, exist_ok=True)
    (folder/"city.json").write_text(json.dumps(result), "utf-8")
    for n in sorted(result["notes"], key=lambda n: n["plot"]):
        print(*n.values(), sep=" | ")
    print("not placed:", result["lacking"])
    print(len(result["lots"]), "lots,", sum(n["pairs"] for n in result["notes"]), "beside a true neighbour;", dict(Counter(r["type"] for r in result["objects"])))


if __name__ == "__main__":
    main(sys.argv[1])
