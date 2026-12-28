"""Plan a region's city from real neighbourhoods: pe_neighbourhood_plan.py <region>

Every area of the region copies one real neighbourhood (config/region_builds.json, "areas"). Its lots are laid along our
streets in the order they have in the original, each with its front on the pavement line, its garage, fences and plants,
and its own ground. Nothing is picked from anywhere else: what stays free gets that neighbourhood's yard surface and plants.
Needs analysis/neighbourhoods/<city>.pickle from pe_neighbourhoods.py. Writes analysis/regions/<region>/city.json.
"""
from collections import Counter, defaultdict
from math import atan2, cos, floor, hypot, pi, sin
from pathlib import Path
from random import Random
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
from pe_plots import Builder, Mask, apart, area, edge, lamps, move, rings, samples, size  # noqa: E402
import pe_building_sound as sound  # noqa: E402
from pe_layers import Taken  # noqa: E402
from pe_house_plots import Plot, arrange, cover, fence, grow, steep  # noqa: E402
from city import inside  # noqa: E402
from pe_neighbourhoods import Ground, middle, settings as rule_book  # noqa: E402
from pe_paths import Surface  # noqa: E402

STEEP, UNLIKE, LIKE = 6., 1.6, .4  # height range of a lot that may be copied; most its ground may differ in shape from ours; a good match
SOLID = {"building", "building with ground", "structure", "small structure", "roof part"}
WIDEST = 40.  # anything wider belongs to a whole street, such as overhead wires
ROOM = 2.4  # least distance between two homes
APRON = .7  # paved edge around every house
ROUGH, UNEVEN, DOORSTEP = .35, 1.6, .4  # heights: original ground off a plane, ground moved for a house, step at the front
OPEN, HANGING = .2, .15  # shares of a side one may see through, or that end above the ground
BEND, STEP = .6, 2.  # a corner of a plot is a turn above BEND (radians) within a few units


def cities(names):
    """{city: (lots by id, places by id, original ground)}"""
    out = {}
    for name in names:
        data = pickle.loads((ROOT/f"analysis/neighbourhoods/{name}.pickle").read_bytes())
        places = json.loads((ROOT/f"data/city-survey/{name}/places.json").read_text("utf-8"))
        out[name] = {r["id"]: r for r in data["lots"]}, {p["id"]: p for p in places}, Ground(data["ground"])
    return out


def usable(lot, rule, places, road):
    """Whether a lot may be copied into an area: its own neighbourhood, level, with its ground known and no roadway on it."""
    if lot["span"][1]-lot["span"][0] > 125:
        return False
    if lot["main"]["district"] not in rule["districts"] or lot["main"]["model"] in rule.get("never", ()):
        return False
    if "uses" in rule and lot["main"]["use"] not in rule["uses"] and lot["main"]["model"] not in rule.get("must", ()):
        return False
    a, b = lot["main"]["ring"][:2]
    if sound.askew(atan2(b[1]-a[1], b[0]-a[0]), lot["out"]) > .1:
        return False  # stands at an angle to its own street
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


def spot(run, s, wide):
    """(middle of the lot's front, way out) for a lot of some width at a distance along a frontage, or None past its end."""
    i, j = s/STEP, (s+wide)/STEP
    if j > len(run)-1:
        return None
    at = lambda t: tuple(run[int(t)][c]+(run[min(int(t)+1, len(run)-1)][c]-run[int(t)][c])*(t-int(t)) for c in (0, 1))
    a, b = at(i), at(j)
    m, w = at((i+j)/2), atan2(b[1]-a[1], b[0]-a[0])
    inner = [run[k] for k in range(int(i), min(len(run), int(j)+2))]
    if any(abs((atan2(q[1]-p[1], q[0]-p[0])-w+pi) % (2*pi)-pi) > .2 for p, q in zip(inner, inner[1:]) if p != q) or any(abs((p[0]-m[0])*-sin(w)+(p[1]-m[1])*cos(w)) > 1. for p in inner):
        return None  # a bend: a house here would stand across it
    # On the inside of a bend the straight front would cross the pavement: step back to the deepest place.
    back = max(0., *((p[0]-m[0])*-sin(w)+(p[1]-m[1])*cos(w) for p in (a, b)))
    return (m[0]-sin(w)*back, m[1]+cos(w)*back), w-pi/2


class Planner:
    def __init__(self, region, settings, roads, plan):
        from pe_region_complete import pieces
        self.settings, self.roads = settings, roads
        self.street, land = Surface(roads["faces"]), Surface([dict(p=[q[:3] for q in tri], lift=(0, 0, 0), look="ground") for _, _, tri in pieces(roads, plan)])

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
        self.cities = cities({a["city"] for a in settings["areas"]})
        self.road = {t for c in rule_book()["cities"].values() for t in c["road"]}
        self.known, self.lacking, self.pads, self.shapes, self.banned, self.doors = {}, [], [], {}, set(), {}
        self.styles, self.rules = rule_book()["plots"], {a["name"]: a for a in settings["areas"]}
        self.empty = [[list(row) for row in m.rows] for m in self.masks]
        self.used, self.lots, self.random = defaultdict(list), [], Random(settings["seed"])

    def stand(self, rule, number, source, front, out):
        """Place one lot if its buildings fit the plot. Returns whether it did."""
        lots, places, _ = self.cities[rule["city"]]
        lot = lots[source]
        if number >= self.closed:  # an outline drawn by hand: it may overlap the pavement, so look for that from inside
            step = lambda d: (front[0]+cos(out)*d/2, front[1]+sin(out)*d/2)
            front = next((step(d) for d in range(-16, 20) if self.street(*step(d+3))), front)
        off = self.unlike(rule, source, front, out)
        if (source, number) in self.banned or off is None or off > UNLIKE:
            return False
        turn = out-lot["out"]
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
            pad = [house[0]-APRON, house[1]+APRON, max(house[2]-APRON, min(house[2], 0.)), house[3]+APRON]
            base = Plot(dict(front=front, out=out, pad=pad, top=None))
            if not all(apart(base.corners(house), Plot(r).corners(r["house"])) for r in self.lots if r["plot"] == number):
                continue
            seat = self.seat(rule, lot, [h for h, _ in keep], go, base)
            if seat:
                break
        else:
            return False
        for h, q in keep:
            parts = [places[i] for i in lot["parts"] if self.top(places, i) == h["id"] and places[i]["type"] not in ("interior", "water", "railway") and span(places[i], self.models) < max(WIDEST, 1.3*span(h, self.models))]
            self.builder.house(dict(brief(h, self.models), ring=h["ring"], level=lot["base"], parts=[brief(p, self.models) for p in parts]), turn, go, number, source, seat[0])
            mask.take(q, .4)
        self.used[source].append(go(lot["main"]["at"]))
        rows = [placed(h) for h, _ in keep]
        boxes = [[min(p[0] for p in r), max(p[0] for p in r), min(p[1] for p in r), max(p[1] for p in r)] for r in rows]
        self.lots.append(dict(unlike=off, source=source, city=rule["city"], area=rule["name"], plot=number, turn=turn, front=front, out=out, go=go, house=house, pad=pad, top=seat[1],
                              boxes=boxes, door=self.door(lot, shift)))
        return True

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
        if ahead[-1]-ahead[0] > 2*DOORSTEP or max(abs(d-lift) for _, d in around) > UNEVEN:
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
        good = {k: v for k, v in lots.items() if usable(v, rule, places, self.road)}
        for run in chains(self.plots[number], self.street):
            s, end, last = 0., (len(run)-1)*STEP, None
            while s < end-8:
                choice = []
                for k, lot in good.items():
                    if len(self.used[k]) >= rule.get("repeat", 2):
                        continue
                    place = spot(run, s, lot["span"][1]-lot["span"][0])
                    off = place and self.unlike(rule, k, *place)
                    if off is not None and off < UNLIKE:
                        beside = last is not None and good[last]["left"] == k and off < LIKE
                        choice.append((not beside, round(off/LIKE), len(self.used[k]), off, k, place))
                for *_, k, place in sorted(choice):
                    if self.stand(rule, number, k, *place):
                        s, last = s+good[k]["span"][1]-good[k]["span"][0], k
                        break
                else:
                    s, last = s+STEP, None

    def must(self, rule):
        """Buildings an area cannot do without get the first choice of frontage."""
        lots = self.cities[rule["city"]][0]
        for model in rule.get("must", ()):
            choice = [k for k, v in lots.items() if v["main"]["model"] == model and v["slope"] < 4]
            choice.sort(key=lambda k: lots[k]["slope"])
            for number, run in sorted(((n, r) for n in rule["plots"] for r in chains(self.plots[n], self.street)), key=lambda t: -len(t[1])):
                if any((place := spot(run, s, lots[k]["span"][1]-lots[k]["span"][0])) and self.stand(rule, number, k, *place) for k in choice for s in range(0, len(run)*2, 3)):
                    break
            else:
                self.lacking.append((model, rule["name"], [self.known.get(k) for k in choice]))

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
                arrange(p, dict(style, drive=style.get("drive_share", 0)), p.lot["door"], p.lot["boxes"][1:], dice, self.street)
                fence(p, style, dice, houses, free, stand)

    def within(self, number):
        """Whether a place belongs to a block: exactly by its outline, and never on a street."""
        ring, old, m = [p[:2] for p in self.plots[number]], self.empty[number], self.masks[number]
        def free(x, y):
            if number < self.closed:
                return inside(x, y, ring)
            i, j = floor(x-m.x), floor(y-m.y)
            return 0 <= i < m.w and 0 <= j < m.h and old[j][i] == 1 and not self.street(x, y)
        return free

    def settle(self):
        """Bound all plots, look at every house again with its finished ground, and replace the ones that don't look right."""
        from pe_region_complete import sound_buildings, terraced
        land = lambda x, y: None if (z := self.height(x, y)) is None else (z, "ground")
        self.bound(range(len(self.plots)))
        for turn in range(25):
            city = dict(lots=self.lots, objects=self.builder.rows)
            bad = {(r[1][0], r[1][1]) for r in sound_buildings(city, terraced(city, land), self.street)}
            wrong = {(o["block"], o["plot"]) for o in self.builder.rows if o["quad"] and tuple(round(v) for v in o["at"][:2]) in bad}
            wrong |= {(r["source"], r["plot"]) for r in self.lots if steep(Plot(r), self.height)}
            if not wrong:
                return
            self.banned |= wrong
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
                if turn < 4:  # later rounds only take away, so that nothing unfit is left at the end
                    self.fill(next(a for a in self.settings["areas"] if number in a["plots"]), number)
            self.bound(numbers)

    def furnish(self):
        """Garden plants of a house on its new lawn. Nothing else of the original surroundings comes along."""
        for lot in self.lots:
            lots, places, ground = self.cities[lot["city"]]
            plot = Plot(lot)
            a, b, c, d = lot["rect"]
            for i in lots[lot["source"]]["with"]:
                p = brief(places[i], self.models)
                if p["type"] != "plant" or abs(p["quat"][0])+abs(p["quat"][1]) > .15:
                    continue
                x, y = lot["go"](p["pos"])
                u, v = plot.local(x, y)
                if not (a+1 < u < b-1 and c+1 < v < d-1) or cover(plot, u, v) != "lawn" or any(r and plot.holds(x, y, r, .8) for r in (lot["path"], lot["drive"], *lot["boxes"])):
                    continue
                base = lots[lot["source"]]["base"]
                hit = ground.at(p["pos"][0], p["pos"][1], base+3, base-3)
                over = p["pos"][2]-(hit[0] if hit else base)
                land = self.height(x, y)
                if self.taken(x, y) or land is None or over+p["low"] > .3:
                    continue
                self.builder.put(p, lot["turn"], lot["go"], plot.height(x, y, land)+over, lot["plot"], lot["source"])
                self.masks[lot["plot"]].take([(x-.6, y-.6), (x+.6, y-.6), (x+.6, y+.6), (x-.6, y+.6)], 0)

    def owner(self, x, y):
        """The plot a place belongs to."""
        return next((n for n, r in enumerate(self.lots) if abs(x-r["front"][0]) < 110 and abs(y-r["front"][1]) < 110 and Plot(r).holds(x, y)), None)

    def green(self, rule, number):
        """Trees of the same neighbourhood on land no lot has taken."""
        lots, places, _ = self.cities[rule["city"]]
        kinds = Counter(places[i]["model"] for v in lots.values() if v["main"]["district"] in rule["districts"] for i in v["with"] if places[i]["type"] == "plant" and self.models[str(places[i]["model"])]["high"][2] > 3)
        kinds = [(m, n) for m, n in kinds.most_common(5)]
        mask, stood = self.masks[number], []
        free = [(mask.x+i+.5, mask.y+j+.5) for j, row in enumerate(mask.rows) for i, v in enumerate(row) if v]
        self.random.shuffle(free)
        want = len(free)/rule.get("tree_every", 260)
        for x, y in free:
            if len(stood) >= want or not kinds:
                break
            if all(mask.free(x+3*cos(k*pi/4), y+3*sin(k*pi/4)) for k in range(8)) and all(hypot(x-a, y-b) > 9 for a, b in stood) and self.owner(x, y) is None and not self.taken(x, y) and (z := self.height(x, y)) is not None:
                model = self.random.choices([m for m, _ in kinds], [n for _, n in kinds])[0]
                turn, m = self.random.uniform(0, 2*pi), self.models[str(model)]
                self.builder.put(dict(id=None, model=model, name=m["name"], type="plant", pos=(0, 0, 0), quat=(0, 0, 0, 1)), turn, move(turn, (0, 0), (x, y)), z-.05, number, None)
                stood.append((x, y))

    def run(self):
        self.models = json.loads((ROOT/"data/city-survey/models.json").read_text("utf-8"))
        kinds, notes = {}, []
        for rule in self.settings["areas"]:
            self.must(rule)
            for number in sorted(rule["plots"], key=lambda n: area(self.plots[n])):
                kinds[number] = rule["name"]
                if rule.get("build", True):
                    self.fill(rule, number)
        self.settle()
        self.taken = Taken(self.lots, self.street).by  # roads, houses, plots and fences stand; what follows gives way
        self.furnish()
        for rule in self.settings["areas"]:
            for number in rule["plots"]:
                self.green(rule, number)
                mine = [r for r in self.lots if r["plot"] == number]
                built = sum(size(r["quad"]) for r in self.builder.rows if r["plot"] == number and r["quad"])
                notes.append(dict(plot=number, area=rule["name"], land=round(-area(self.plots[number])), lots=len(mine), cover=round(built/-area(self.plots[number]), 2), pairs=self.pairs(mine, rule)))
        plants = [r["at"] for r in self.builder.rows if r["type"] == "plant"]
        lamps(self.roads, self.street, self.builder, lambda x, y: self.taken(x, y) or any(abs(q[0]-x) < .8 and abs(q[1]-y) < .8 for q in plants))
        left = [n for n in range(len(self.plots)) if n not in kinds]
        if left:
            raise SystemExit(f"Plots without an area: {left}")
        keep = ("unlike", "source", "city", "area", "plot", "turn", "front", "out", "house", "boxes", "pad", "top", "rect", "lawn", "path", "drive", "fence", "door")
        return dict(region=None, closed=self.closed, plots=[[[round(v, 2) for v in p] for p in r] for r in self.plots], kinds=[kinds[n] for n in range(len(self.plots))], notes=notes,
                    lots=[{k: r[k] for k in keep} for r in self.lots], lacking=self.lacking, objects=self.builder.rows)

    def pairs(self, mine, rule):
        """How many lots stand beside a lot that is their neighbour in the original too."""
        lots = self.cities[rule["city"]][0]
        near = lambda r: any(q["source"] in (lots[r["source"]]["left"], lots[r["source"]]["right"]) and hypot(q["front"][0]-r["front"][0], q["front"][1]-r["front"][1]) < 60 for q in mine)
        return sum(map(near, mine))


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


def main(region):
    settings = json.loads((ROOT/"config/region_builds.json").read_text("utf-8"))[region]
    roads = pickle.loads((ROOT/"analysis/regions"/settings["area"]/"roads.pickle").read_bytes())
    plan = pickle.loads((ROOT/"analysis/regions"/roads["area"]["plan"]/"plan.pickle").read_bytes())
    result = dict(Planner(region, settings, roads, plan).run(), region=region)
    folder = ROOT/"analysis/regions"/region
    folder.mkdir(parents=True, exist_ok=True)
    (folder/"city.json").write_text(json.dumps(result), "utf-8")
    for n in sorted(result["notes"], key=lambda n: n["plot"]):
        print(*n.values(), sep=" | ")
    print("not placed:", result["lacking"])
    print(len(result["lots"]), "lots,", sum(n["pairs"] for n in result["notes"]), "beside a true neighbour;", dict(Counter(r["type"] for r in result["objects"])))


if __name__ == "__main__":
    main(sys.argv[1])
