"""Read every finished city lot by lot, with the same reader the region planner uses: lots.py [city ...]

Writes analysis/neighbourhoods/<city>.pickle for cities that have none yet, and data/city-rules/cache/lots-<city>.pickle without the ground.
"""
from multiprocessing import Pool
import json
import pickle
import sys
import time

from base import CITIES, OUT, ROOT, TOWNS, keep, load, places, workers
import pe_neighbourhoods as N

ALSO = ["detail layer", "interior", "structure", "unknown", "building with ground", "overlay"]


def one(city):
    start = time.time()
    saved = ROOT/f"analysis/neighbourhoods/{city}.pickle"
    hand = N.settings()["cities"].get(city)
    t = load("textures.json")[city]
    rules = hand or dict(road=t["road"], pavement=t["pavement"], also=ALSO)
    rows = places(city)
    if saved.exists():
        lots = pickle.loads(saved.read_bytes())["lots"]
    else:
        reader = N.Lots(city, rows, None, rules)
        lots = reader.build()
        temp = saved.with_suffix(".tmp")
        temp.write_bytes(pickle.dumps(dict(lots=lots, ground=reader.ground.faces), 4))
        temp.replace(saved)
    keep(f"lots-{city}.pickle", lots)
    return city, len([p for p in rows if p["type"] in N.HOUSES and not p.get("part_of")]), len(lots), sum(r["looks"] for r in lots), sum(r["bare"] > .3 for r in lots), round(time.time()-start)


if __name__ == "__main__":
    todo = sys.argv[1:] or CITIES+TOWNS
    with Pool(min(len(todo), workers(.8, 2))) as pool:
        for row in pool.imap_unordered(one, todo, chunksize=1):
            print("%s: %d buildings, %d lots, front agrees %d, no ground %d, %d s" % row, flush=True)
