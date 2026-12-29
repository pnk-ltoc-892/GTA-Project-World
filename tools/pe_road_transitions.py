"""Proper transitions where different kinds of road meet, by config/road_transitions.json: used by pe_road_mesh.meshed().

taper(net, types)    {(line, end): (half width at the meeting point, length)} where one road goes on as another of another width
landing(net)         lines' ends that must be nearly level, because three or more roads meet there
problems(net, types) meetings that no original has: a surface change in the middle of a line, or a side road at a very sharp angle
"""
from functools import lru_cache
from math import atan2, degrees, pi
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
ORDER = ("highway", "street", "road", "track")
LIKE = {"ramp": "highway", "lead": "street", "link": "street"}


@lru_cache(None)
def rules():
    return json.loads((ROOT/"config/road_transitions.json").read_text("utf-8"))


def pair(a, b, part="goes_on"):
    """The rule for two types of road, or None for the same type."""
    a, b = LIKE.get(a, a), LIKE.get(b, b)
    names = f"{a}-{b}", f"{b}-{a}"
    return next((rules()[part][n] for n in names if n in rules()[part]), None)


def arms(net):
    """{junction: [(line, end, direction away from it)]}"""
    out = {}
    for name, e in net.edges.items():
        for end, node, pts in ((0, e["a"], e["points"]), (1, e["b"], e["points"][::-1])):
            far = next((p for p in pts[1:] if (p[0]-pts[0][0])**2+(p[1]-pts[0][1])**2 > 64), pts[-1])
            out.setdefault(node, []).append((name, end, atan2(far[1]-pts[0][1], far[0]-pts[0][0])))
    return out


def taper(net, types):
    out = {}
    for ways in arms(net).values():
        if len(ways) != 2:
            continue
        kinds = [net.edges[w[0]]["type"] for w in ways]
        halves, rule = [types[k]["half"] for k in kinds], pair(*kinds)
        if halves[0] == halves[1]:
            continue
        for (name, end, _), half in zip(ways, halves):
            out[name, end] = sum(halves)/2, min((rule or {}).get("taper", 20)/2, net.edges[name]["length"]*.6)
    return out


def landing(net, types={}):
    rule = rules()["landing"]
    own = lambda name: types.get(net.edges[name]["type"], {}).get("landing") or rule
    return {(name, end): (own(name)["length"], own(name)["grade"]) for ways in arms(net).values() if len(ways) > 2 for name, end, _ in ways}


def problems(net, types):
    out = []
    for node, ways in arms(net).items():
        at, kinds = tuple(round(v) for v in net.nodes[node][:2]), [net.edges[w[0]]["type"] for w in ways]
        if len(ways) == 2 and types[kinds[0]]["surface"] != types[kinds[1]]["surface"] and "track" not in kinds:
            out.append((at, f"{kinds[0]} becomes {kinds[1]} in the middle of a line: move the change to the nearest junction"))
        for i, (a, _, u) in enumerate(ways):
            for b, _, v in ways[i+1:]:
                angle = degrees(abs((u-v+pi) % (2*pi)-pi))
                if angle < 24:
                    out.append((at, f"{a} and {b} meet at {angle:.0f} degrees: the originals have 24 or more"))
    return out
