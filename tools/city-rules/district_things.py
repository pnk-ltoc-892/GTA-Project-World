"""Street objects per km around every original neighbourhood: district_things.py  Writes data/city-rules/district_things.json."""
from collections import Counter
from multiprocessing import Pool

from base import CITIES, TOWNS, kept, save, workers
import layout as L


def one(city):
    s, out = L.Streets(city), {}
    L.Streets = lambda _: s  # the same streets serve every district of the city
    for d, n in Counter(r["district"] for r in kept("lot-rows.pickle") if r["city"] == city).items():
        if n >= 3:
            o = L.original(city, d)
            km = max(.3, sum(L.length(r["points"]) for r in o["streets"])/1000)
            out[d] = dict(km=round(km, 1), per_km={k: round(v/km, 1) for k, v in Counter(t["kind"] for t in o["objects"]).items()})
    return city, out


if __name__ == "__main__":
    with Pool(min(8, workers(.8, 2)), maxtasksperchild=1) as pool:
        out = dict(pool.imap_unordered(one, CITIES+TOWNS, chunksize=1))
    save("district_things.json", out)
    print({c: len(v) for c, v in out.items()})
