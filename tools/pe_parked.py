"""Parked cars of a new town, as rows of the "cars" section of its placement list: pe_region_complete.py stage calls rows().

Cars stand in a share of the marked bays of its car parks and on the drives of its houses, planes on the apron of its airfield. The
model -1 lets the game choose a car that fits the zone, as in Carcer City, whose list also shows the form: angles in radians.
"""
from math import cos, hypot, pi, sin
from random import Random

FULL, BAY = .35, 3.2  # share of the bays that are taken; width of one
PLANES = (593, 519, 593)  # dodo, shamal
ROOM = 2.4  # from the middle of a car to anything that stands


def spots(city, seed="parked"):
    """[(x, y, heading, model)]; heading: the direction the front looks, from the x axis."""
    from pe_house_plots import Plot
    from pe_open_blocks import rules
    book, dice, out = rules(), Random(seed), []
    bays = {a for a, _ in book["bays"]}
    for n, g in sorted(city.get("grounds", {}).items(), key=lambda r: int(r[0])):
        for s in g["shapes"]:
            if not s.get("frame"):
                continue
            x, y, way, _, long = s["frame"]
            along = max((p[0]-x)*cos(way)+(p[1]-y)*sin(way) for p in s["ring"])
            deep = max((p[1]-y)*cos(way)-(p[0]-x)*sin(way) for p in s["ring"])
            at = lambda u, v: (x+u*cos(way)-v*sin(way), y+u*sin(way)+v*cos(way))
            if s["texture"] in bays:
                for k in range(round(along/BAY)):
                    if dice.random() < FULL:
                        out.append((*at((k+.5)*BAY, long/2), way+dice.choice((pi/2, -pi/2)), -1))
            elif g["kind"] == "airfield" and s["texture"] == book["airfield"]["surfaces"]["apron"]:
                for k, model in enumerate(PLANES):
                    out.append((*at(along*(k+.5)/len(PLANES), deep*.72), way+pi/2, model))
    for r in city["lots"]:
        d = r.get("drive")
        if d and d[3]-d[2] > 5.5 and dice.random() < .7:
            p = Plot(r)
            out.append((*p.world((d[0]+d[1])/2, (d[2]+d[3])/2), r["out"], -1))
    return out


def rows(city, ground, seed="parked"):
    """Lines of the "cars" section. ground(x, y): (height, kind) or None. A car stays away where something stands or no ground is."""
    from pe_neighbourhood_plan import inside
    solid = [o["quad"] for o in city["objects"] if o["quad"]]
    things = [o["at"] for o in city["objects"] if not o["quad"] and not o["part_of"]]
    out = []
    for x, y, way, model in spots(city, seed):
        room = 9. if model > 0 else ROOM
        z = ground(x, y)
        if z is None or any(hypot(t[0]-x, t[1]-y) < room for t in things) or any(inside(x+a, y+b, q) for q in solid if abs(q[0][0]-x) < 120 for a, b in ((0, 0), (room, 0), (-room, 0), (0, room), (0, -room))):
            continue
        turn = (way-pi/2+pi) % (2*pi)-pi  # a car's front is its +y side
        out.append(f"{x:.3f}, {y:.3f}, {z[0]+(1.6 if model > 0 else .6):.3f}, {turn:.5f}, {model}, -1, -1, 0, 0, 0, -1, -1")
    return out
