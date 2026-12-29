"""Plan a drive along built roads: route.py area name x,y x,y     (start and end; the nearest junctions are used)

Adds the route to analysis/game-check/routes.json for drive.py. Roads joined by a bridge of the area's settings count as connected.
"""
from collections import defaultdict
from math import hypot
import heapq
import json
import pickle
import sys

from common import DATA, ROOT
from pe_settings import settings  # noqa: E402


def network(area):
    with open(ROOT/f"analysis/regions/{area}/roads.pickle", "rb") as f:
        roads = pickle.load(f)
    nodes, links = roads["nodes"], defaultdict(list)
    for e in roads["edges"].values():
        p = [tuple(map(float, q[:2])) for q in e["points"]]
        links[e["a"]].append((e["b"], e["length"], p))
        links[e["b"]].append((e["a"], e["length"], p[::-1]))
    loose = [n for n in links if len(links[n]) == 1]
    for bridge in settings(ROOT, "road_areas")[area].get("bridges", ()):
        x, y = bridge["at"]
        pairs = [(hypot((nodes[a][0]+nodes[b][0])/2-x, (nodes[a][1]+nodes[b][1])/2-y), a, b) for a in loose for b in loose
                 if a < b and 60 < hypot(nodes[a][0]-nodes[b][0], nodes[a][1]-nodes[b][1]) < 95]
        if pairs and min(pairs)[0] < 20:
            _, a, b = min(pairs)
            for s, e in ((a, b), (b, a)):
                links[s].append((e, hypot(nodes[a][0]-nodes[b][0], nodes[a][1]-nodes[b][1]), [nodes[s][:2], nodes[e][:2]]))
    return nodes, links


def path(nodes, links, start, end):
    a, b = (min(links, key=lambda n: hypot(nodes[n][0]-x, nodes[n][1]-y)) for x, y in (start, end))
    best, queue, back = {a: 0}, [(0, a)], {}
    while queue:
        d, n = heapq.heappop(queue)
        if n == b:
            break
        for m, length, p in links[n]:
            if d+length < best.get(m, 9e9):
                best[m], back[m] = d+length, (n, p)
                heapq.heappush(queue, (d+length, m))
    if b not in back:
        raise SystemExit("No road connects these two places")
    parts, n = [], b
    while n != a:
        n, p = back[n]
        parts.insert(0, p)
    points = []
    for q in (q for p in parts for q in p):
        if not points or hypot(q[0]-points[-1][0], q[1]-points[-1][1]) > 1.5:
            points.append(tuple(map(float, q[:2])))
    return points


if __name__ == "__main__":
    area, name = sys.argv[1:3]
    points = path(*network(area), *(tuple(map(float, a.split(","))) for a in sys.argv[3:5]))
    DATA.mkdir(parents=True, exist_ok=True)
    file = DATA/"routes.json"
    routes = json.loads(file.read_text()) if file.exists() else {}
    routes[name] = points
    file.write_text(json.dumps(routes))
    print(name, round(sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(points, points[1:]))), "units,", points[0], "to", points[-1])
