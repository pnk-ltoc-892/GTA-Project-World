"""Two small things nothing else covers: which collision surface lies under each kind of ground (it decides grip, sound, dust and the plants
the game grows by itself), and the narrow back alleys. under.py

Writes data/city-rules/under.json.
"""
from collections import Counter, defaultdict
from math import floor
from multiprocessing import Pool

from base import CITIES, OUT, ROOT, TOWNS, Grid, cached, kept, load, mid, places, save, workers
from special import LAND, cover, mesh
from streets import GROUPS, Streets
from pe_prototype_formats import col_materials
from pe_region_surfaces import Bins, index
from pe_road_geometry import col_triangles
import pe_world_formats as fmt

NARROW = 7.5
HARD = {"grass": 9, "lawn": 9, "gard": 9, "forest": 9, "dirt": 6, "mud": 6, "stones": 6, "gravel": 6, "pavebsand": 4, "sand": 33}  # what tools/pe_yard_ground.py writes today


def collider(db, model):
    """[(triangle, surface)] of a model, in its own frame."""
    row = db.execute("select a.path,a.byte_offset,a.stored_bytes,c.record_offset,c.name,c.embedded from model_binding b join ide i on b.ide_id=i.id join collider c on c.id=b.col_id join asset a on a.id=c.asset_id where i.model_id=?", (model,)).fetchone()
    if not row or row[5]:
        return []
    with (ROOT/row[0]).open("rb") as f:
        f.seek(row[1] or 0)
        data = f.read(row[2])
    try:
        return list(zip(col_triangles(data, row[3], row[4]), col_materials(data, row[3])))
    except (fmt.FormatError, Exception):
        return []


def one(city):
    db, road, seen, out, tex = index(ROOT), set(load("textures.json")[city]["road"]), set(), defaultdict(Counter), defaultdict(Counter)
    for p in places(city):
        if p["type"] not in LAND or p["model"] in seen or len(seen) > 2500:
            continue
        seen.add(p["model"])
        faces, book = mesh(p["model"])
        hard = collider(db, p["model"])
        if not faces or not hard:
            continue
        bins = Bins(20)
        for corners, texture in faces:
            bins.add(tuple(c[:3] for c in corners), texture)
        for (a, b, c), s in hard:
            size = ((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
            if abs(size) < 4:
                continue
            x, y, z = ((a[i]+b[i]+c[i])/3 for i in range(3))
            hit = min(((abs(h-z), t) for h, t in bins.heights(x, y)), default=None)
            if hit and hit[0] < 1.5:
                kind = cover(hit[1], book, road)
                out[kind][s] += abs(size)
                tex[hit[1]][s] += abs(size)
    # back alleys: streets narrower than two lanes with buildings close on both sides
    st = Streets(city)
    lots = Grid(50)
    for v in kept(f"lots-{city}.pickle"):
        x, y = v["main"]["at"]
        lots.add(x, y, v)
    things = Grid(30)
    for o in kept(f"objects-{city}.pickle"):
        things.add(o["x"], o["y"], o["kind"])
    narrow, wide, look, kinds, n = 0, 0, Counter(), Counter(), Counter()
    for r in st.rows:
        if r["type"] not in ("street", "road"):
            continue
        near = [v for _, v in lots.near(r["x"], r["y"], 45)]
        sides = {(v["main"]["at"][0]-r["x"])*r["dy"]-(v["main"]["at"][1]-r["y"])*r["dx"] > 0 for v in near}
        if len(sides) < 2:
            continue
        run = r["length"]
        if r["width"] <= NARROW:
            narrow += run
            look[r["surface"]] += run
            kinds[r["lined"]] += run
            for d, k in things.near(r["x"], r["y"], 9):
                n[k] += 1
        else:
            wide += run
    return city, {k: [[s, round(v/sum(c.values()), 2)] for s, v in c.most_common(4)] for k, c in out.items() if sum(c.values()) > 3000}, {t: c.most_common(1)[0][0] for t, c in tex.items()}, dict(km=round(narrow/1000, 2), share=round(narrow/max(1, narrow+wide), 2), surfaces=[t for t, _ in look.most_common(3)], lined={k: round(v/max(1, narrow), 2) for k, v in kinds.most_common(4)}, things={k: v for k, v in n.most_common(8)})


if __name__ == "__main__":
    ground, alleys, surface = {}, {}, defaultdict(Counter)
    todo = CITIES+TOWNS
    with Pool(min(len(todo), workers(.7, 2)), maxtasksperchild=2) as pool:
        for city, g, t, a in pool.imap_unordered(one, todo, chunksize=1):
            ground[city], alleys[city] = g, a
            for name, s in t.items():
                surface[name][s] += 1
            print(city, g, a, flush=True)
    usual = {t: c.most_common(1)[0][0] for t, c in surface.items()}
    save("under.json", dict(ground=ground, alleys=alleys, by_texture=usual), None)
    print(len(usual), "textures with a surface of their own")
