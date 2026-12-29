"""Put lamps, signals, poles, hydrants, trees and the rest along the streets by the measured rules. Used by plan_region.py."""
from collections import Counter, defaultdict
from functools import lru_cache
from math import atan2, cos, dist, hypot, pi, sin
from random import Random
import json

from base import ROOT, Grid, inside, kept, load, mid
from layout import length

# what may be scattered along a pavement, in the order that decides who gives way
ROW = ("wire pole", "hydrant", "bus stop", "phone", "news stand", "street bin", "post box", "letter box at a house", "bench or table", "road sign", "skip or dumpster", "rubbish", "billboard", "palm", "tree", "bush or hedge", "fir or pine", "bed or planter")
ROOM = {"palm": 3, "tree": 3.5, "lamp": 2, "skip or dumpster": 3, "billboard": 8, "bus stop": 4}
BACK = ("skip or dumpster", "rubbish", "billboard")
RULE = {"palm": "tree", "tree": "tree", "fir or pine": "tree", "bush or hedge": "bush", "bed or planter": "bush", "lamp": "lamp", "signal": "sign", "road sign": "sign", "wire pole": "pole", "billboard": "billboard", "skip or dumpster": "rubbish", "rubbish": "rubbish"}  # the words of config/object_rules.json


@lru_cache(None)
def table(city, group):
    t = load("objects.json")[city]["streets"]
    for g in (group, "shops", "homes", "open"):
        if g in t and t[g]["km"] >= 1.5:
            return t[g]["things"]
    return max(t.values(), key=lambda v: v["km"])["things"]


def along(pts, s):
    for a, b in zip(pts, pts[1:]):
        d = dist(a, b)
        if s <= d or b is pts[-1]:
            t = min(1, s/d) if d else 0
            return a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, (b[0]-a[0])/(d or 1), (b[1]-a[1])/(d or 1)
        s -= d


@lru_cache(None)
def rates(city, district):
    """Objects per km around one real neighbourhood."""
    return load("district_things.json").get(city, {}).get(district, {}).get("per_km", {})


class Things:
    def __init__(self, land, seed, zones=None):
        self.zones = zones  # pe_clear_zones.Zones of every road, standing or planned
        self.land, self.dice, self.rows, self.at, self.short = land, Random(seed), [], Grid(12), Counter()
        self.houses = Grid(60)

    def free(self, x, y, room, kind):
        if any(d < room for d, _ in self.at.near(x, y, room)):
            return False
        if self.zones and self.zones.why(x, y, None, RULE.get(kind, "furniture")):
            return False
        return not any(all((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) > -.3 for a, b in zip(o, o[1:]+o[:1])) or all((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) < .3 for a, b in zip(o, o[1:]+o[:1])) for _, o in self.houses.near(x, y, 95))

    def put(self, kind, name, x, y, face, off):
        self.rows.append(dict(kind=kind, name=name, x=round(x, 2), y=round(y, 2), turn=round(face % (2*pi), 3), from_kerb=round(off, 2)))
        self.at.add(x, y, kind)

    def beside(self, pts, s, side, half, off, kind, names, least=0):
        """One object at a distance along a street, off its kerb; moves on a little if something is in the way."""
        total = length(pts)
        for step in (0, 3, -3, 6, -6, 9):
            if not least <= s+step <= total-least:
                continue
            x, y, dx, dy = along(pts, s+step)
            nx, ny = dy*side, -dx*side
            px, py = x+nx*(half+off), y+ny*(half+off)
            if self.land.road_at(px, py, .15):
                continue
            if self.free(px, py, ROOM.get(kind, 1.2), kind):
                self.put(kind, self.dice.choice(names), px, py, atan2(-ny, -nx), off)
                return True
        return False

    def street(self, pts, half, city, group, district, clear=(14, 14)):
        """All objects of one street: as many as around the copied neighbourhood, placed as on that kind of street in its city."""
        t, total, own = table(city, group), length(pts), rates(city, district)
        if total < 24:
            return
        lamp = t.get("lamp")
        if lamp and lamp["per_km"] >= 3:
            gap = max(32, min(120, 2000/max(8, min(own.get("lamp", 0) or lamp["per_km"], 60))))  # per side; both sides, staggered by half a gap
            names = [m for m, _ in lamp["models"][:2]]
            off = min(1.4, max(.3, lamp["from_kerb"][2]))
            for side, start in ((1, clear[0]+2), (-1, clear[0]+2+gap/2)):
                s = start
                while s < total-clear[1]:
                    self.beside(pts, s, side, half, off, "lamp", names[:1], clear[0]*.7)
                    s += gap
        for kind in ROW:
            r = t.get(kind)
            if not r or r["count"] < 4 or kind in BACK:
                continue
            want = own.get(kind, 0 if own else r["per_km"])*total/1000+self.short[kind]
            n = int(want)
            self.short[kind] = want-n  # what a short street cannot hold goes to the next one
            if not n:
                continue
            names = [m for m, _ in r["models"][:4]]
            off = r["from_kerb"][2] if r["from_kerb"][2] > .2 else .6
            if kind == "wire pole":  # one line of poles on one side of the street
                gap = max(25, min(62, (r["next_same_side"] or [44, 44, 44])[1]))
                side, s = self.dice.choice((1, -1)), clear[0]+6
                while n and s < total-clear[1]:
                    n -= self.beside(pts, s, side, half, off, kind, names[:1], 10)
                    s += gap
                self.short[kind] += n
                continue
            for i in range(n):
                s = clear[0]+(total-clear[0]-clear[1])*((i+self.dice.random())/n) if total > sum(clear) else total/2
                side = self.dice.choice((1, -1))
                if not any(self.beside(pts, s, a, half, o, kind, names, 8 if total > 40 else 3) for a, o in ((side, off), (-side, off), (side, .8), (-side, .8))):
                    self.short[kind] += .5

    def behind(self, lots, rings, km, corners):
        """Bins, crates and hoardings stand beside and behind buildings, as many as around the copied neighbourhood."""
        by = defaultdict(list)
        for v in lots:
            by[v["city"], v["district"]].append(v)
        for (city, district), mine in by.items():
            if not district:  # essential buildings chosen on their own
                continue
            for kind in BACK:
                n = rates(city, district).get(kind, 0)*km*len(mine)/max(1, len(lots))+self.short[kind]
                r = next((t["things"][kind] for t in load("objects.json")[city]["streets"].values() if kind in t["things"]), None)
                if not r:
                    continue
                for _ in range(int(n)):
                    for _ in range(12):
                        v = self.dice.choice(mine)
                        a, b, near, far = v["house"]
                        u, w = self.dice.choice(((self.dice.uniform(a, b), far+1.6), (b+1.3, self.dice.uniform((near+far)/2, far)), (a-1.3, self.dice.uniform((near+far)/2, far))))
                        c, s = cos(v["out"]), sin(v["out"])
                        x, y = v["front"][0]-s*u-c*w, v["front"][1]+c*u-s*w
                        if self.free(x, y, 1.4, kind) and not self.land.road_at(x, y, 1):
                            self.put(kind, self.dice.choice([m for m, _ in r["models"][:4]]), x, y, v["out"]+pi, -1)
                            break
                self.short[kind] = n-int(n)

    def inside(self, ring, kind, names, count):
        """Plants or benches spread over a block, clear of buildings, streets and each other."""
        xs, ys, n = [p[0] for p in ring], [p[1] for p in ring], 0
        for _ in range(int(count*14)):
            if n >= count:
                break
            x, y = self.dice.uniform(min(xs), max(xs)), self.dice.uniform(min(ys), max(ys))
            if inside(x, y, ring) and not self.land.road_at(x, y, 5.5) and self.free(x, y, ROOM.get(kind, 2.5)+1, kind) and all(self.free(x+a, y+b, 1, kind) for a, b in ((2.2, 0), (-2.2, 0), (0, 2.2), (0, -2.2))):
                self.put(kind, self.dice.choice(names), x, y, self.dice.uniform(0, 6.28), -1)
                n += 1

    def junctions(self, nodes, city_of):
        """Signals at the share of junctions the source city has, the widest streets first: one on each arm, at the kerb on the right of arriving cars."""
        rules, by = load("junctions.json"), defaultdict(list)
        for n in nodes:
            by[city_of(n["x"], n["y"])].append(n)
        for city, mine in by.items():
            if not city:
                continue
            rule = rules.get(city) or rules["all"]
            pick = lambda arms: mid([v["with_signals"] for k, v in rule.items() if k.startswith(str(arms)) and "open" not in k]+[rules["all"][f"{arms} arms, shops"]["with_signals"]])
            for arms in (3, 4):
                these = sorted((n for n in mine if min(4, n["arms"]) == arms), key=lambda n: -sum(a[1] for a in n["ways"]))
                for n in these[:round(pick(arms)*len(these))]:
                    n["signals"] = True
                    for ang, half in n["ways"]:
                        other = max((h for a, h in n["ways"] if a != ang), default=half)
                        d = max(10.5, other+5)
                        # cars arrive against the arm's direction, so their right side is the arm's left
                        x, y = n["x"]+cos(ang)*d-sin(ang)*(half+.7), n["y"]+sin(ang)*d+cos(ang)*(half+.7)
                        if not self.land.road_at(x, y, .1) and self.free(x, y, .5, "signal"):
                            self.put("signal", "trafficlight1", x, y, ang, .7)
