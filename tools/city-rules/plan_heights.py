"""Ground heights of our finished terrain inside every unfinished block: plan_heights.py [part of parts]  Writes data/region-plans/cache/heights-<part>.pickle."""
from collections import defaultdict
from math import floor
from multiprocessing import Pool
import json
import pickle
import sys

from base import ROOT, inside, survey, workers
from grade import levels


def todo():
    s = json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))
    places = {p for r in s["regions"] for p in r["places"]}
    return [b for b in survey("blocks.json") if b["place"] in places and b["state"] in ("empty", "blank", "partly built")]


if __name__ == "__main__":
    part, parts = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
    tiles = defaultdict(list)
    for b in todo():
        xs, ys = [q[0] for q in b["shape"]], [q[1] for q in b["shape"]]
        step = max(8, (b["area"]/500)**.5)
        for i in range(floor(min(xs)/step), floor(max(xs)/step)+1):
            for j in range(floor(min(ys)/step), floor(max(ys)/step)+1):
                x, y = (i+.5)*step, (j+.5)*step
                if inside(x, y, b["shape"]):
                    tiles[floor(x/400), floor(y/400)].append(((b["id"], round(x, 1), round(y, 1)), x, y))
    jobs = [((i*400, j*400, i*400+400, j*400+400), p) for (i, j), p in sorted(tiles.items())][part::parts]
    out = defaultdict(list)
    with Pool(workers(.6, 2.5)) as pool:
        for rows in pool.imap_unordered(levels, jobs, chunksize=1):
            for (name, x, y), zs in rows:
                if zs:
                    out[name].append((x, y, zs))
    for name, rows in out.items():  # originals may include decks and roofs: take the surface nearest the block's usual level
        low = sorted(min(zs)[0] for *_, zs in rows)
        usual = low[len(low)//2]
        out[name] = [(x, y, min(zs, key=lambda q: abs(q[0]-usual))[0]) for x, y, zs in rows]
    path = ROOT/f"data/region-plans/cache/heights-{part}.pickle"
    path.write_bytes(pickle.dumps(dict(out), 4))
    print(part, len(jobs), "squares,", len(out), "blocks,", sum(map(len, out.values())), "points")
