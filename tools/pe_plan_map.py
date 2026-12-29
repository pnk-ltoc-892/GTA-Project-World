"""The new map: the world as it will look when the plan is built. Kept apart from the pause map and from the Real-map.

  pause map   what the game's designers drew (never changed)
  Real-map    what stands in the game today (tools/pe_real_map.py)
  New map     Real-map plus everything still planned: highways, kept roads, compact interchanges, planned blocks and buildings;
              dropped roads are covered with the land beside them

pe_plan_map.py              draw it from data/region-plans and cut it into the viewer's tiles (layer "plan")
Saves analysis/plan_map/tiles.pickle. Never touches the game, the pause map or the Real-map.
"""
from collections import Counter, defaultdict
from hashlib import sha1
from math import hypot
from multiprocessing import Pool
from pathlib import Path
import gzip
import json
import os
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
import pe_real_map as real  # noqa: E402

FOLDER, PLANS = ROOT/"analysis/plan_map", ROOT/"data/region-plans"
LAND = ("dark green", "light green", "brown", "sand", "swamp", "water", "paving", "snow")
COVER = {"road": 15, "street": 15, "track": 9, "highway": 30, "ramp": 19}  # as wide as the pause map draws them, and a little
DRAW = {"highway": 25, "ramp": 9, "single": 12}


def ground():
    """A function that gives the kind of land the map shows at a place."""
    import mapcrop
    keep = [(k, real.COLOURS[k]) for k in LAND]
    def look(x, y):
        u, v = (x+24000)*real.PX, (24000-y)*real.PX
        if not (0 <= u < 96*256 and 0 <= v < 96*256):
            return None
        c = mapcrop.tile(int(u)//256, int(v)//256)[int(v) % 256][int(u) % 256]
        if sum(c) < 90 or min(c) > 235:  # a road or a building
            return None
        return min(keep, key=lambda k: sum((a-b)**2 for a, b in zip(k[1], c)))[0]
    return look


def cover(line, kind, look, step=24.):
    """Shapes that hide a drawn road under the land on both sides of it."""
    out, wide, last = [], COVER[kind], "light green"
    for a, b in zip(line, line[1:]):
        d = hypot(b[0]-a[0], b[1]-a[1])
        n = max(1, round(d/step))
        for k in range(n if d else 0):
            p, q = [(a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t) for t in (k/n, (k+1)/n)]
            u, v = (b[0]-a[0])/d, (b[1]-a[1])/d
            m = (p[0]+q[0])/2, (p[1]+q[1])/2
            near = Counter(s for o in (wide*.5+4, wide*.5+9, wide*.5+16) for w in (1, -1) if (s := look(m[0]-v*o*w, m[1]+u*o*w)))
            last = near.most_common(1)[0][0] if near else last
            out.append(dict(kind=last, line=[(p[0]-u, p[1]-v), (q[0]+u, q[1]+v)], width=wide))
    return out


def shapes():
    """Everything the plan changes on the map, in drawing order."""
    import plan_blocks as B
    choice = json.loads((PLANS/"choice.json").read_text("utf-8"))["choice"]
    done = set(json.loads((ROOT/"config/region_plans.json").read_text("utf-8")).get("built_regions", ()))  # the Real-map has them as they were built
    routes = [r for r in pickle.loads((PLANS/"cache/routes.pickle").read_bytes())["routes"] if r["region"] and r["region"] not in done]
    raised, look = json.loads((PLANS/"raised.json").read_text("utf-8")), ground()
    gone = [r for r in routes if r["kind"] in COVER and not choice.get(r["id"], [True])[0]]
    moved = [r for r in routes if r["kind"] in ("highway", "ramp")]
    out = [s for r in gone+moved for s in cover(r["points"], r["kind"], look)]
    plots, houses, roads = [], [], []
    for p in sorted(q for q in PLANS.glob("*.json.gz") if q.name.split(".")[0] not in done):
        plan = json.loads(gzip.open(p).read())
        kinds = {a["name"]: a["kind"] for a in plan["areas"]}
        plots += [dict(kind="light green" if kinds[q["area"]] == "homes" else "paving", area=q["ring"]) for q in plan["plots"]]
        houses += [dict(kind="building", area=B.corners(v["front"], v["out"], v["house"])) for v in plan["lots"]]
        roads += [dict(kind="road", line=[q[:2] for q in r["points"]], width=10) for r in plan["routes"] if r["kind"] in ("street", "road")]
        roads += [dict(kind="brown", line=[q[:2] for q in r["points"]], width=6) for r in plan["routes"] if r["kind"] == "track"]
    wide = []
    for job in (j for name, j in raised.items() if name not in done):
        for l in job["lines"].values():
            if l["of"][0][:2] == "HW":
                w = DRAW["highway"] if l["profile"] == "twin" else DRAW["single"]
                wide.append(dict(kind="road", line=l["points"], width=w))
                if l["profile"] == "twin":
                    wide.append(dict(kind="under", line=l["points"], width=4))
        for j in job["interchanges"]:
            for n in j["roads"]:
                if n in job["lines"]:
                    p = min((job["lines"][n]["points"][0], job["lines"][n]["points"][-1]), key=lambda q: hypot(q[0]-j["at"][0], q[1]-j["at"][1]))
                    if hypot(p[0]-j["at"][0], p[1]-j["at"][1]) < j["wide"]/2+90 and n not in j.get("through", ()):
                        wide.insert(0, dict(kind="road", line=[p, j["at"]], width=DRAW["highway"]))
    return out+plots+roads+wide+houses


def tiles():
    """{tile: picture} where the new map differs from the pause map."""
    file = FOLDER/"tiles.pickle"
    return pickle.loads(file.read_bytes())["tiles"] if file.exists() else {}


def picture(job):
    from pe_map_tiles import unpacked
    data, painted = job
    flat = unpacked(data)
    rows = [[tuple(flat[3*(256*v+u):3*(256*v+u)+3]) for u in range(256)] for v in range(256)]
    return real.redrawn(rows, data, painted)


def build(report=print):
    import mapcrop
    raster, number = mapcrop.store()
    now, painted = real.tiles(), real.paint(shapes())
    keys = sorted(painted)
    with Pool(max(2, min(12, (os.cpu_count() or 4)-2))) as pool:
        new = dict(zip(keys, pool.map(picture, [(now.get(t) or raster[number[t]], painted[t]) for t in keys], 8)))
    FOLDER.mkdir(parents=True, exist_ok=True)
    all_ = {**now, **new}
    (FOLDER/"tiles.pickle").write_bytes(pickle.dumps(dict(key=sha1(pickle.dumps(sorted(all_.items()))).hexdigest(), tiles=all_)))
    report(f"{len(new)} map images show something planned")


if __name__ == "__main__":
    import pe_map_tiles
    build()
    pe_map_tiles.build()
