"""What stands at a junction: signals, crossings, lamps, and how the arms are arranged. junctions.py  Writes data/city-rules/junctions.json."""
from collections import Counter, defaultdict
from math import atan2, degrees, hypot

from base import CITIES, TOWNS, Grid, cached, kept, mid, network, q, save
from streets import Streets


def main():
    nodes, links = network()
    stops = Grid(30)  # links where traffic waits: they lie one link before the junction, about 11 from its middle
    for a, row in links.items():
        for r in row:
            if r[4]:
                stops.add((nodes[a][1]+nodes[r[0]][1])/2, (nodes[a][2]+nodes[r[0]][2])/2, r[4])
    out, rows = {}, []
    for city in CITIES:
        s = Streets(city)
        things = Grid(30)
        for r in kept(f"objects-{city}.pickle"):
            things.add(r["x"], r["y"], r)
        seen = Grid(30)
        for x, y, arms, _ in [(x, y, *t) for c in s.joints.cells.values() for x, y, t in c]:
            hit = s.nearest(x, y, None, 20)
            if not hit or hit[2]["type"] not in ("street", "road") or any(True for _ in seen.near(x, y, 14)):
                continue
            seen.add(x, y, 1)
            flag = any(d <= 22 for d, _ in stops.near(x, y, 22))
            near = [(d, t) for d, t in things.near(x, y, 24)]
            c = Counter(t["kind"] for _, t in near)
            rows.append(dict(city=city, at=(round(x), round(y)), arms=min(arms, 5), lined=hit[2]["lined"], width=hit[2]["width"], signals=c["signal"], lamps=c["lamp"], hydrant=c["hydrant"], bins=c["street bin"], flag=flag,
                             how=[(round(d, 1), round(t.get("off", 9), 1), t["name"], t.get("over_road") and round(t["over_road"], 1), t.get("faces")) for d, t in near if t["kind"] == "signal"]))
    for scope in ("all", *CITIES):
        for arms in (3, 4):
            for g in ("homes", "shops", "downtown", "apartments", "industrial", "open"):
                m = [r for r in rows if r["arms"] == arms and r["lined"] == g and scope in ("all", r["city"])]
                if len(m) < 6:
                    continue
                with_ = [r for r in m if r["signals"]]
                out.setdefault(scope, {})[f"{arms} arms, {g}"] = dict(junctions=len(m), with_signals=round(len(with_)/len(m), 2), signals_when_any=Counter(r["signals"] for r in with_).most_common(4), lamps=q([r["lamps"] for r in m], (.25, .5, .75), 0),
                                                                     signal_from_middle=q([h[0] for r in with_ for h in r["how"]], (.25, .5, .75), 1), signal_from_kerb=q([h[1] for r in with_ for h in r["how"]], (.25, .5, .75), 1),
                                                                     traffic_stops_without_signal=round(sum(r["flag"] and not r["signals"] for r in m)/len(m), 2), signals_without_traffic_stop=round(sum(bool(r["signals"]) and not r["flag"] for r in m)/len(m), 2))
    save("junctions.json", out)
    for k, t in out["all"].items():
        print(k, t)
    for c in CITIES:
        for k, t in out.get(c, {}).items():
            if t["junctions"] > 25:
                print(c, k, t["junctions"], t["with_signals"], t["signals_when_any"])


if __name__ == "__main__":
    main()
