"""How airports, harbours, stations, stadiums, parks, golf courses, fuel stations, farms and other special places are laid out inside. special.py [city ...]

The sites were found by their models' names (pieces that belong together, grouped) and are listed below by middle and half size.
For each: ground by kind and texture, buildings, objects, parked cars, ways in for cars and on foot, water beside it, and how
many placed parts a copy of the whole site has. Writes data/city-rules/special.json; "pictures" also draws every site from above.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import floor, hypot
from multiprocessing import Pool
import json
import re
import sys

from base import NAMES, OUT, ROOT, inside, keep, kept, load, mid, places, q, save, workers
from yards import HARD_WORDS, SOFT, look
from pe_region_surfaces import index
from pe_simple_png import png

SITES = {
    "airport": [("los-santos", 1790, -2440, 430, 280), ("san-fierro", -1400, -290, 370, 420), ("las-venturas", 1470, 1480, 240, 380), ("vice-city", 13840, -8450, 560, 610), ("liberty-city", 13066, 7604, 480, 320), ("upstate-liberty", 15844, 9986, 150, 150),
                ("cottonmouth", 10080, -5770, 330, 310), ("redland-05", 5138, 8328, 420, 380), ("rose-city", -1340, 7290, 220, 230)],
    "airstrip": [("sa-desert", 240, 2500, 260, 110), ("cheyenne-frostwater", 1174, 4374, 200, 200)],
    "harbour": [("los-santos", 2480, -2400, 390, 330), ("san-fierro", -1700, 0, 200, 390), ("vice-city", 14240, -8830, 360, 400), ("liberty-city", 15765, 7468, 190, 200), ("cottonmouth", 10114, -6470, 270, 300), ("carcer-city", 10146, 9417, 190, 130), ("independence", 11297, 5899, 130, 160)],
    "marina or pier": [("vice-city", 14860, -8765, 90, 180), ("redland-05", 7160, 9650, 120, 130), ("san-fierro", -1690, 1395, 130, 110), ("los-santos", 380, -1920, 100, 230)],
    "station": [("san-fierro", -1965, 138, 90, 100), ("los-santos", 1750, -1910, 130, 90), ("las-venturas", 1435, 2640, 130, 70), ("las-venturas", 2855, 1290, 80, 110), ("liberty-city", 15007, 7622, 80, 80)],
    "stadium": [("san-fierro", -2120, -440, 180, 170), ("las-venturas", 1354, 2160, 130, 120), ("las-venturas", 1097, 1600, 150, 160), ("los-santos", 2700, -1760, 180, 190), ("carcer-city", 10268, 10373, 170, 180), ("vice-city", 14051, -6240, 220, 200)],
    "sports ground": [("san-fierro", -2306, 150, 80, 110)],
    "park": [("los-santos", 1970, -1200, 150, 130), ("los-santos", 1479, -1663, 70, 80), ("liberty-city", 14915, 6563, 200, 220), ("carcer-city", 11050, 10794, 80, 80), ("vice-city", 13130, -5712, 180, 260), ("cottonmouth", 10948, -5113, 80, 90), ("san-fierro", -2573, -13, 60, 60), ("las-venturas", 2145, 1482, 70, 60), ("vice-city", 15387, -7727, 90, 80)],
    "beach": [("los-santos", 640, -1900, 330, 150), ("los-santos", 2850, -1850, 110, 250), ("vice-city", 15330, -8730, 130, 330)],
    "golf course": [("san-fierro", -2480, -270, 260, 180), ("las-venturas", 1270, 2790, 200, 100), ("vice-city", 15202, -7214, 190, 250), ("liberty-city", 12808, 8728, 160, 220), ("rose-city", -1084, 7032, 140, 110)],
    "fuel station": [("los-santos", 1939, -1773, 28, 28), ("san-fierro", -1680, 412, 40, 35), ("las-venturas", 2115, 920, 32, 32), ("vice-city", 15138, -8547, 30, 30), ("liberty-city", 15397, 8134, 30, 30), ("carcer-city", 10431, 11173, 28, 28), ("rose-city", -1269, 6454, 28, 28), ("redland-05", 6519, 9291, 28, 28),
                     ("sa-countryside", -1609, -2710, 40, 40), ("sa-countryside", 656, -565, 35, 35), ("upstate-liberty", 12950, 9574, 30, 30)],
    "truck stop": [("sa-desert", 617, 1691, 60, 55)],
    "farm": [("sa-countryside", -81, 60, 130, 230), ("sa-countryside", -1435, -1526, 110, 110), ("upstate-liberty", 14559, 9693, 470, 190), ("sa-countryside", 1052, -311, 80, 80)],
    "cemetery": [("los-santos", 880, -1090, 110, 80), ("cottonmouth", 11519, -5714, 80, 80)],
    "quarry": [("sa-countryside", 590, 870, 230, 190)],
    "refinery or tanks": [("los-santos", 2690, -2150, 130, 90), ("sa-desert", 219, 1435, 80, 90)],
    "fairground": [("vice-city", 15432, -7723, 60, 60)],
    "motel": [("las-venturas", 2620, 2210, 80, 80)],
    "trailer park": [("sa-countryside", -2065, -2532, 60, 60), ("sa-countryside", -76, 914, 110, 80), ("upstate-liberty", 12995, 9680, 65, 55), ("vice-city", 14156, -8346, 45, 100), ("redland-06", 9895, -3276, 110, 130), ("independence", 9428, 5911, 100, 65), ("jackalope", 4923, 549, 55, 60)],
    "military base": [("sa-desert", 210, 1880, 200, 210), ("san-fierro", -1370, 480, 180, 130)],
    "hospital": [("los-santos", 2030, -1410, 65, 60), ("los-santos", 1180, -1325, 60, 60), ("vice-city", 14951, -8501, 55, 70)],
    "prison": [("carcer-city", 10693, 8091, 190, 160)]}
PARKING = re.compile(r"car_?park|parking|cparkmark|parkbay|vgs_park")
SAND = re.compile(r"sand(?!stone)")
CELL = {"building": (196, 120, 84), "building with ground": (196, 120, 84), "plant": (30, 96, 40), "street object": (250, 220, 90), "structure": (150, 100, 170), "fence or wall": (120, 60, 40), "small structure": (220, 150, 80), "railway": (60, 60, 60)}


@lru_cache(None)
def tone(texture, book):
    hit = look(texture, book) if texture and book else None
    return hit["rgb"] if hit and "rgb" in hit else (128, 128, 128)


def cover(texture, book, road):
    """What a piece of ground is: road, parking, sand, grass, soil, paved."""
    if texture in road:
        return "road"
    if PARKING.search(texture):
        return "parking"
    if SAND.search(texture) and "grass" not in texture and "concrete" not in texture and "pave" not in texture:
        return "sand"
    hit = look(texture, book)
    kind = hit["kind"] if hit else "hard"
    if HARD_WORDS.search(texture):
        return "paved"
    return "grass" if kind == "green" or "grass" in texture or "lawn" in texture else "soil" if kind == "earth" or SOFT.search(texture) else "paved"


LAND = ("ground", "road or paving", "structure", "overlay", "unknown", "building with ground", "railway")


def every_piece():
    """All placed pieces that can be ground, whichever place the survey filed them under, by 250-unit square."""
    name = "ground-pieces.pickle"
    if (OUT/"cache"/name).exists():
        return kept(name)
    g = defaultdict(list)
    for path in sorted((ROOT/"data/city-survey").glob("*/places.json")):
        for p in json.loads(path.read_text("utf-8")):
            if p["type"] in LAND and p["pos"][2] < 900:
                x, y, u, v = p["span"]
                row = {k: p[k] for k in ("model", "type", "pos", "quat", "span")}
                for i in range(floor(x/250), floor(u/250)+1):
                    for j in range(floor(y/250), floor(v/250)+1):
                        g[i, j].append(row)
    keep(name, dict(g))
    return dict(g)


@lru_cache(700)
def mesh(model):
    import pe_neighbourhoods as N
    return N.meshes([model]).get(model, ((), ""))


def land(box, pieces):
    """The ground inside a box, from every piece that reaches into it."""
    import pe_neighbourhoods as N
    import pe_world_formats as fmt
    rows = {}
    for i in range(floor(box[0]/250), floor(box[2]/250)+1):
        for j in range(floor(box[1]/250), floor(box[3]/250)+1):
            for p in pieces.get((i, j), ()):
                s = p["span"]
                if s[0] < box[2] and s[2] > box[0] and s[1] < box[3] and s[3] > box[1]:
                    rows[p["model"], *p["pos"]] = p
    ground = N.Ground()
    for p in rows.values():
        faces, book = mesh(p["model"])
        for corners, texture in faces:
            pts = tuple(tuple(fmt.transform(c[:3], p["pos"], p["quat"])) for c in corners)
            if min(q[0] for q in pts) < box[2] and max(q[0] for q in pts) > box[0] and min(q[1] for q in pts) < box[3] and max(q[1] for q in pts) > box[1]:
                ground.add((pts, tuple(c[3:5] for c in corners), texture, book, tuple(c[5] for c in corners), tuple(c[6] for c in corners)))
    return ground


def parked_cars():
    """Every parked-car place, read once and kept."""
    if not (OUT/"cache/parked-cars.pickle").exists():
        from hidden import cars
        keep("parked-cars.pickle", cars())
    return kept("parked-cars.pickle")


def one(job):
    city, sites, draw = job
    import pe_neighbourhoods as N
    pieces = every_piece()
    road, items, db, out = set(load("textures.json")[city]["road"]), places(city), index(ROOT), []
    parked = [c[:2] for c in parked_cars()]
    for kind, (x, y, a, b) in sites:
        box = x-a, y-b, x+a, y+b
        within = lambda p: box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]
        mine = [p for p in items if within(p["at"]) and p["type"] not in ("interior", "water", "night light")]
        ground = land(box, pieces)
        level = mid([p["pos"][2] for p in mine if p["type"] == "street object"]) or mid([p["pos"][2] for p in mine]) or 10
        houses = [p for p in mine if p["type"] in N.HOUSES and "ring" in p]
        step = max(2, (4*a*b/9000)**.5)
        n, tex, wet, zs, roof, seen = Counter(), Counter(), 0, [], 0, 0
        for i in range(int(2*a/step)):
            for j in range(int(2*b/step)):
                p = box[0]+(i+.5)*step, box[1]+(j+.5)*step
                seen += 1
                if any(inside(*p, h["ring"]) for h in houses):
                    roof += 1
                    continue
                hit = ground.at(*p, level+45, level-90)
                if not hit:
                    wet += 1
                    continue
                f = ground.faces[hit[1]]
                n[cover(f[2], f[3], road)] += 1
                tex[f[2]] += 1
                zs.append(hit[0])
        zs.sort()
        ha, total = 4*a*b/1e4, max(1, sum(n.values()))
        nodes = db.execute("select vehicle,x,y,flags from node where x between ? and ? and y between ? and ?", (box[0], box[2], box[1], box[3])).fetchall()
        doors = {}
        for v in (1, 0):  # ways in: links that cross the outline
            rows = db.execute("select a.x,a.y from node a join node_link l on l.source=a.id join node b on b.id=l.destination where a.vehicle=? and a.x between ? and ? and a.y between ? and ? and not (b.x between ? and ? and b.y between ? and ?)",
                              (v, box[0], box[2], box[1], box[3], box[0], box[2], box[1], box[3])).fetchall()
            spots = []
            for r in rows:
                if all(hypot(r[0]-s[0], r[1]-s[1]) > 25 for s in spots):
                    spots.append(r)
            doors["cars" if v else "walkers"] = len(spots)
        count = Counter(p["type"] for p in mine)
        rec = dict(type=kind, city=city, at=[x, y], half=[a, b], hectares=round(ha, 1), ground={k: round(v/total, 2) for k, v in n.most_common()}, built=round(roof/seen, 2), water_or_empty=round(wet/seen, 2), height_range=round(zs[len(zs)*19//20]-zs[len(zs)//20], 1) if zs else None,
                   textures=[[t, round(v/total, 2)] for t, v in tex.most_common(6)], buildings=len(houses), building_models=[[k, v] for k, v in Counter(h["name"].lower() for h in houses).most_common(8)], uses=dict(Counter(h["use"] for h in houses).most_common(6)),
                   objects={k: v for k, v in count.most_common()}, object_models=[[k, v] for k, v in Counter(p["name"].lower() for p in mine if p["type"] in ("street object", "small structure")).most_common(10)], plant_models=[[k, v] for k, v in Counter(p["name"].lower() for p in mine if p["type"] == "plant").most_common(5)],
                   structures=[[k, v] for k, v in Counter(p["name"].lower() for p in mine if p["type"] in ("structure", "fence or wall")).most_common(8)], per_hectare={k: round(v/ha, 1) for k, v in count.items() if k in ("street object", "plant", "small structure", "structure", "fence or wall")},
                   parked=sum(within(c) for c in parked), car_points=sum(v for v, *_ in nodes), walk_points=sum(not v for v, *_ in nodes), ways_in=doors, parts=len(mine), different=len({p["model"] for p in mine}))
        out.append(rec)
        if draw:
            px = max(1., max(2*a, 2*b)/420)
            rows = []
            boxes = [(min(q[0] for q in h["ring"]), min(q[1] for q in h["ring"]), max(q[0] for q in h["ring"]), max(q[1] for q in h["ring"]), h["ring"]) for h in houses]
            for r in range(int(2*b/px)):
                line = bytearray()
                for c in range(int(2*a/px)):
                    p = box[0]+(c+.5)*px, box[3]-(r+.5)*px
                    if any(k[0] <= p[0] <= k[2] and k[1] <= p[1] <= k[3] and inside(*p, k[4]) for k in boxes):
                        line += bytes(CELL["building"])
                        continue
                    hit = ground.at(*p, level+45, level-90)
                    line += bytes(int(v) for v in tone(*ground.faces[hit[1]][2:4])) if hit else bytes((40, 70, 110))
                rows.append(line)
            for p in mine:
                if p["type"] in CELL and p["type"] not in N.HOUSES:
                    c, r = int((p["at"][0]-box[0])/px), int((box[3]-p["at"][1])/px)
                    for i in range(-1, 2):
                        for j in range(-1, 2):
                            if 0 <= r+j < len(rows) and 0 <= c+i < len(rows[0])//3:
                                rows[r+j][3*(c+i):3*(c+i)+3] = bytes(CELL[p["type"]])
            rec["picture"] = f"special/{kind.replace(' ', '-')}-{city}-{x}-{y}.png"
            (OUT/"special").mkdir(exist_ok=True)
            png(OUT/rec["picture"], rows)
    keep(f"special-{city}.pickle", out)
    return city, out


if __name__ == "__main__":
    draw, todo = "pictures" in sys.argv, [a for a in sys.argv[1:] if a != "pictures"]
    by = defaultdict(list)
    for kind, rows in SITES.items():
        for city, *box in rows:
            if not todo or city in todo:
                by[city].append((kind, tuple(box)))
    every_piece()
    with Pool(min(len(by), workers(.7, 2)), maxtasksperchild=1) as pool:
        for city, out in pool.imap_unordered(one, [(c, s, draw) for c, s in by.items()], chunksize=1):
            for r in out:
                print(r["type"], city, r["at"], r["hectares"], "ha", r["ground"], "built", r["built"], "none", r["water_or_empty"], "ways in", r["ways_in"], "parked", r["parked"], r["objects"], flush=True)
    done = [r for p in sorted((OUT/"cache").glob("special-*.pickle")) for r in kept(p.name)]
    save("special.json", done)
