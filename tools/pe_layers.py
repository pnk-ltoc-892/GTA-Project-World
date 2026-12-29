"""A region is built in layers, and a later layer gives way to every earlier one. This finds places where two layers clash.

roads > houses > plots (path, drive) > fences > plants > street objects. Traffic runs on the roads, which nothing may stand on.
"""
from collections import Counter
from functools import lru_cache
from math import cos, hypot, sin, atan2
from pathlib import Path
import json

LAYERS = ("roads", "houses", "plots", "fences", "plants", "street objects")
ROOM = {"houses": .4, "plots": .3, "fences": .5}  # least distance of a trunk or pole from each earlier layer


@lru_cache(None)
def feet():
    return json.loads((Path(__file__).resolve().parents[1]/"data/city-rules/feet.json").read_text("utf-8"))


def foot(row):
    """Where an object touches the ground. A signal's or lamp's origin lies beside its pole, often over the lane."""
    x, y, *_ = feet().get(row.get("name", "").lower(), (0, 0))
    if row["type"] not in ("street object", "sign") or hypot(x, y) < .3:
        return row["at"][:2]
    turn = 2*atan2(row["quat"][2], row["quat"][3])
    return [row["at"][0]+x*cos(turn)-y*sin(turn), row["at"][1]+x*sin(turn)+y*cos(turn)]


class Taken:
    """What the layers up to the fences occupy."""
    def __init__(self, lots, street):
        from pe_house_plots import Plot
        self.street, self.plots, self.posts = street, [Plot(r) for r in lots], []
        for p in self.plots:
            for f in p.lot.get("fence") or ():
                (a, b), (c, d) = (p.world(*q) for q in f["ends"])
                self.posts.append((a, b, c, d))

    def by(self, x, y):
        """The first layer that occupies a place, or None."""
        hit = self.street(x, y)
        if hit and hit[1] != "pave":
            return "roads"
        near = [p for p in self.plots if abs(p.x-x) < 110 and abs(p.y-y) < 110]
        if any(p.holds(x, y, r, ROOM["houses"]) for p in near for r in p.lot["boxes"]):
            return "houses"
        for p in near:
            for r in (p.lot["path"], p.lot["drive"]):
                if r and p.holds(x, y, [r[0], r[1], r[2]-12, r[3]], ROOM["plots"]) and (p.holds(x, y, r, ROOM["plots"]) or hit):
                    return "plots"  # also where the path or drive crosses the pavement
        for a, b, c, d in self.posts:
            if abs(a-x) < 4 and abs(b-y) < 4:
                t = max(0, min(1, ((x-a)*(c-a)+(y-b)*(d-b))/((c-a)**2+(d-b)**2 or 1)))
                if hypot(a+t*(c-a)-x, b+t*(d-b)-y) < ROOM["fences"]:
                    return "fences"
        return None


def clashes(lots, objects, street):
    """(count by pair of layers, examples) for plants and street objects that stand in an earlier layer or in each other."""
    taken, count, some = Taken(lots, street), Counter(), []
    loose = [(("street objects", "plants")[o["type"] == "plant"], *foot(o)) for o in objects if not o["quad"] and not o["part_of"] and o["type"] in ("plant", "street object", "sign")]
    for layer, x, y in loose:
        hit = taken.by(x, y)
        if hit is None and layer == "street objects" and any(k == "plants" and hypot(a-x, b-y) < .6 for k, a, b in loose):
            hit = "plants"
        if hit:
            count[f"{layer} in {hit}"] += 1
            some.append((layer, hit, [round(x), round(y)]))
    return count, some
