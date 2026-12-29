"""Read how a finished city is put together, lot by lot: pe_neighbourhoods.py <city> [district ...]

A lot is one building with everything that belongs to it: garages and sheds behind it, fences, plants, and its strip of
original ground from the pavement to the back of the yard. Lots that stand side by side along one side of a street form a
row, in their real order. Which side of a building is the front is measured for each placed copy: the side whose way to the
original roadway is shortest. Writes analysis/neighbourhoods/<city>.pickle; never the game.
Settings are in config/neighbourhoods.json.
"""
from collections import Counter, defaultdict
from math import atan2, cos, floor, hypot, pi, sin
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
import pe_world_formats as fmt  # noqa: E402
from pe_region_surfaces import index  # noqa: E402
from pe_wetland import raw_faces  # noqa: E402

GROUND = {"ground", "road or paving"}
HOUSES = {"building", "building with ground"}
SMALL = {"garage or fuel", "small building"}
LOOSE = {"street object", "plant", "fence or wall", "small structure", "structure", "sign", "night light", "detail layer"}
CELL = 10


def settings():
    """The settings made by hand, and behind them those measured for every finished city (tools/city-rules/yards.py)."""
    made, more = json.loads((ROOT/"config/neighbourhoods.json").read_text("utf-8")), ROOT/"config/neighbourhood_styles.json"
    if more.exists():
        measured = json.loads(more.read_text("utf-8"))
        for part in ("cities", "fences", "plots"):
            made[part] = {**measured[part], **made[part]}
    return made


class Ground:
    """Triangles by place. Each is (three points, three uv, texture, dictionary, day colours, night colours)."""
    def __init__(self, faces=()):
        self.faces, self.cells = [], defaultdict(list)
        for f in faces:
            self.add(f)

    def add(self, f):
        n = len(self.faces)
        self.faces.append(f)
        xs, ys = [p[0] for p in f[0]], [p[1] for p in f[0]]
        for i in range(floor(min(xs)/CELL), floor(max(xs)/CELL)+1):
            for j in range(floor(min(ys)/CELL), floor(max(ys)/CELL)+1):
                self.cells[i, j].append(n)

    def at(self, x, y, below=1e9, above=-1e9):
        """(height, number) of the highest upward triangle at a place, between two heights."""
        best = None
        for n in self.cells.get((floor(x/CELL), floor(y/CELL)), ()):
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = self.faces[n][0]
            d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if d < 1e-6:
                continue
            u, v = ((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d, ((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d
            if u < -1e-4 or v < -1e-4 or u+v > 1.0001:
                continue
            z = u*az+v*bz+(1-u-v)*cz
            if above < z < below and (best is None or z > best[0]+.004):
                best = z, n
        return best


def meshes(models, types=GROUND):
    """{model: raw triangles} read from the original game."""
    db, out = index(ROOT), {}
    for m in models:
        row = db.execute("select a.path,a.byte_offset,a.stored_bytes,i.txd from ide i join model_binding b on b.ide_id=i.id join asset a on a.id=b.dff_id where i.model_id=?", (m,)).fetchone()
        if row:
            with (ROOT/row[0]).open("rb") as f:
                f.seek(row[1] or 0)
                try:
                    out[m] = list(raw_faces(f.read(row[2]))), row[3].lower()
                except (fmt.FormatError, IndexError, StopIteration):
                    pass
    return out


def flat(faces):
    """{texture: area seen from above}"""
    out = Counter()
    for c, texture in faces:
        out[texture] += abs((c[1][0]-c[0][0])*(c[2][1]-c[0][1])-(c[2][0]-c[0][0])*(c[1][1]-c[0][1]))/2
    return out


def hidden_roads(places, types, road):
    """Models the survey filed under another type although a good part of them is roadway."""
    rows = {p["model"] for p in places if p["type"] in types and (p["span"][2]-p["span"][0])*(p["span"][3]-p["span"][1]) > 400}
    out = set()
    for m, (faces, _) in meshes(rows).items():
        area = flat(faces)
        if sum(area[t] for t in road) > max(150, .25*sum(area.values())):
            out.add(m)
    return out


def original_ground(places, extra=()):
    """The ground and road pieces, with any extra models that belong to it."""
    rows = [p for p in places if p["type"] in GROUND or p["model"] in extra]
    shapes, ground = meshes({p["model"] for p in rows}), Ground()
    for p in rows:
        faces, book = shapes.get(p["model"], ((), ""))
        for corners, texture in faces:
            pts = tuple(tuple(fmt.transform(c[:3], p["pos"], p["quat"])) for c in corners)
            ground.add((pts, tuple(c[3:5] for c in corners), texture, book, tuple(c[5] for c in corners), tuple(c[6] for c in corners)))
    return ground


def middle(ring):
    return sum(p[0] for p in ring)/4, sum(p[1] for p in ring)/4


def size(ring):
    return hypot(ring[1][0]-ring[0][0], ring[1][1]-ring[0][1])*hypot(ring[3][0]-ring[0][0], ring[3][1]-ring[0][1])


class Lots:
    def __init__(self, city, places, models, rules):
        self.city, self.places, self.models = city, places, models
        self.road, self.pave = set(rules["road"]), set(rules["pavement"])
        # some cities have road pieces filed under other types; "also" in the settings names those types
        self.ground = original_ground(places, hidden_roads(places, rules["also"], self.road) if rules.get("also") else ())
        self.houses = [p for p in places if p["type"] in HOUSES and not p.get("part_of")]
        self.cells = defaultdict(list)
        for h in self.houses:
            self.cells[floor(h["at"][0]/60), floor(h["at"][1]/60)].append(h)

    def near(self, x, y):
        i, j = floor(x/60), floor(y/60)
        return [h for a in (-1, 0, 1) for b in (-1, 0, 1) for h in self.cells.get((i+a, j+b), ())]

    def kind(self, x, y, level):
        hit = self.ground.at(x, y, level+6, level-6)
        name = self.ground.faces[hit[1]][2] if hit else None
        return "road" if name in self.road else "pavement" if name in self.pave else name

    def ways(self, h):
        """For each side of a building with a free way to a roadway: (distance to the roadway, to the pavement, direction, point)."""
        ring, out = h["ring"], []
        (mx, my), others = middle(ring), [q for q in self.near(*h["at"]) if q is not h]
        from city import inside
        for k in range(4):
            a, b = ring[k], ring[(k+1) % 4]
            n = hypot(b[0]-a[0], b[1]-a[1]) or 1
            dx, dy = (b[1]-a[1])/n, -(b[0]-a[0])/n
            if dx*((a[0]+b[0])/2-mx)+dy*((a[1]+b[1])/2-my) < 0:
                dx, dy = -dx, -dy
            hits = []
            for t in (.25, .5, .75):
                x, y = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t
                walk = None
                for s in range(1, 90):
                    px, py = x+dx*s*.5, y+dy*s*.5
                    if any(inside(px, py, q["ring"]) for q in others):
                        break
                    kind = self.kind(px, py, h["level"])
                    if kind == "pavement":
                        walk = s*.5 if walk is None else walk
                    elif kind == "road":
                        hits.append((s*.5, walk if walk is not None and s*.5-walk < 9 else s*.5))
                        break
                    elif walk is not None and s*.5-walk > 2:
                        walk = None
            if len(hits) >= 2:
                hits.sort()
                far, walk = hits[len(hits)//2]
                out.append((far, walk, atan2(dy, dx), ((a[0]+b[0])/2, (a[1]+b[1])/2), (k-1) % 4))  # the survey counts sides from the second corner
        return sorted(out)

    def build(self):
        lots = []
        small = [h for h in self.houses if h["use"] in SMALL or size(h["ring"]) < 70]
        for h in self.houses:
            if h in small and any(q not in small and hypot(q["at"][0]-h["at"][0], q["at"][1]-h["at"][1]) < 32 for q in self.near(*h["at"])):
                continue  # belongs to a bigger neighbour
            ways = self.ways(h)
            if not ways:
                continue
            far, walk, out, spot, side = ways[0]
            same = [w for w in ways if w[0] < far+6 and w[4] == h["front"]]
            if same and h["sure"] != "unknown":  # a corner house: the side with doors and windows decides
                far, walk, out, spot, side = same[0]
            c, s = cos(out), sin(out)
            line = spot[0]+c*walk, spot[1]+s*walk  # where the lot meets the pavement
            lots.append(dict(id=h["id"], city=self.city, main=h, out=out, line=line, walk=walk, road=far, corner=len([w for w in ways if w[0] < 30]) > 1, looks=h["front"] == side))
        self.rows(lots)
        for lot in lots:
            self.fill(lot)
        return lots

    def local(self, lot, p):
        """(along the street, back from the pavement) of a world point. Along grows to the left of the way out."""
        c, s = cos(lot["out"]), sin(lot["out"])
        dx, dy = p[0]-lot["line"][0], p[1]-lot["line"][1]
        return -dx*s+dy*c, -(dx*c+dy*s)

    def rows(self, lots):
        """Neighbours along the same side of a street, and the borders between them."""
        for lot in lots:
            us = [self.local(lot, p) for p in lot["main"]["ring"]]
            lot["house"] = [min(u for u, _ in us), max(u for u, _ in us), min(v for _, v in us), max(v for _, v in us)]
        for lot in lots:
            best = {1: None, -1: None}
            for other in lots:
                if other is lot or hypot(other["line"][0]-lot["line"][0], other["line"][1]-lot["line"][1]) > 90:
                    continue
                if abs((other["out"]-lot["out"]+pi) % (2*pi)-pi) > .2:
                    continue
                u, v = self.local(lot, other["line"])
                if abs(v) > 6:
                    continue
                us = [self.local(lot, p)[0] for p in other["main"]["ring"]]
                gap = min(us)-lot["house"][1] if u > 0 else lot["house"][0]-max(us)
                if -2 < gap < 30:
                    k = 1 if u > 0 else -1
                    if best[k] is None or gap < best[k][0]:
                        best[k] = gap, other["id"]
            lot["left"], lot["right"] = best[1] and best[1][1], best[-1] and best[-1][1]
            lot["span"] = [lot["house"][0]-min(8., (best[-1][0] if best[-1] else 12)/2), lot["house"][1]+min(8., (best[1][0] if best[1] else 12)/2)]

    def fill(self, lot):
        """Depth of the lot and what stands on it."""
        a, b = lot["span"]
        back, level = lot["house"][3], lot["main"]["level"]
        c, s = cos(lot["out"]), sin(lot["out"])
        world = lambda u, v: (lot["line"][0]-s*u-c*v, lot["line"][1]+c*u-s*v)
        others = [h for h in self.near(*lot["main"]["at"]) if h is not lot["main"]]
        with_it, deep = [], back
        for h in others:
            u, v = self.local(lot, h["at"])
            vs = [self.local(lot, p)[1] for p in h["ring"]]
            if (h["use"] in SMALL or size(h["ring"]) < 70) and a-3 < u < b+3 and -1 < min(vs) and max(vs) < back+26:
                with_it.append(h)
                deep = max(deep, max(vs))
        end = deep
        from city import inside
        while end < deep+14:
            pts = [world(a+(b-a)*t, end+1) for t in (.15, .5, .85)]
            if any(inside(*p, h["ring"]) for p in pts for h in others if h not in with_it) or any(self.kind(*p, level) in ("road", "pavement", None) for p in pts):
                break
            end += 1
        lot["deep"], lot["small"] = end, [h["id"] for h in with_it]
        lot["with"] = []
        ids = {lot["id"], *lot["small"]}
        for p in self.places:
            if p["type"] in LOOSE and not p.get("part_of") and abs(p["pos"][0]-lot["line"][0]) < 90 and abs(p["pos"][1]-lot["line"][1]) < 90:
                u, v = self.local(lot, p["pos"])
                if a <= u <= b and -.3 <= v <= end and abs(p["pos"][2]-level) < 14:
                    lot["with"].append(p["id"])
        by = [p["id"] for p in self.places if p.get("part_of") in ids]
        lot["parts"] = by
        tone, high, walls = Counter(), [], [q["ring"] for q in (lot["main"], *with_it)]
        for i in range(int((b-a)/2)+1):
            for j in range(int(end/2)+1):
                spot = world(a+1+2*i, 1+2*j)
                if any(inside(*spot, w) for w in walls):
                    continue
                hit = self.ground.at(*spot, level+6, level-6)
                tone[self.ground.faces[hit[1]][2] if hit else None] += 1
                if hit:
                    high.append(hit[0])
        lot["surfaces"] = tone.most_common(6)
        high.sort()
        lot["slope"] = round(high[len(high)*19//20]-high[len(high)//20], 2) if high else 99
        lot["base"] = high[len(high)//2] if high else level
        lot["bare"] = round(tone[None]/max(1, sum(tone.values())), 2)


def main(city):
    folder = ROOT/"data/city-survey"/city
    places = json.loads((folder/"places.json").read_text("utf-8"))
    models = json.loads((ROOT/"data/city-survey/models.json").read_text("utf-8"))
    reader = Lots(city, places, models, settings()["cities"][city])
    lots = reader.build()
    out = ROOT/"analysis/neighbourhoods"
    out.mkdir(parents=True, exist_ok=True)
    (out/f"{city}.pickle").write_bytes(pickle.dumps(dict(lots=lots, ground=reader.ground.faces)))
    return reader, lots


if __name__ == "__main__":
    _, found = main(sys.argv[1])
    print(len(found), "lots; the front agrees with doors and windows at", sum(r["looks"] for r in found))
    by = defaultdict(list)
    for r in found:
        by[r["main"]["district"]].append(r)
    for d, rows in sorted(by.items(), key=lambda t: -len(t[1])):
        q = lambda k: sorted(round(k(r)) for r in rows)[len(rows)//2]
        print(f"{d}: {len(rows)} lots, in rows {sum(bool(r['left'] or r['right']) for r in rows)}, level {sum(r['slope'] < 1.5 for r in rows)}, house {q(lambda r: size(r['main']['ring']))}, setback {q(lambda r: r['house'][2])}, deep {q(lambda r: r['deep'])}, wide {q(lambda r: r['span'][1]-r['span'][0])}, no ground {sum(r['bare'] > .3 for r in rows)}", Counter(r["main"]["use"] for r in rows).most_common(4))
