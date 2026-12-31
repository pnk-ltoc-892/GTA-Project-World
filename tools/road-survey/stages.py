"""Divide the missing routes into building stages. Writes stages.json and data/road-network/pictures/stage_map.png."""
from collections import Counter, defaultdict
from math import dist, floor
import json

from common import ROOT, save
from mapcrop import PX, pixel
from missing import EVERY, final, share
from plan_numbers import regions
from pe_simple_png import png

STAGES = [
    ("Pilot: Los Santos extension", ["los-santos-east"], (230, 25, 75)),
    ("South, north half", ["south-north-west", "south-dry-north", "south-pilot"], (245, 130, 48)),
    ("South, cities and airport", ["south-east-city", "south-west-city"], (190, 150, 0)),
    ("South, hills, swamp and tip", ["south-hills", "south-swamp", "south-tip"], (60, 180, 75)),
    ("Argal river and bay peninsula", ["argal-river", "bay-peninsula"], (0, 130, 200)),
    ("Central city, farm belt and cape", ["north-farm-city", "north-cape"], (145, 30, 180)),
    ("Snowfield, runway mountain, green hills, basin town", ["north-snow", "north-runway", "north-green", "basin"], (0, 150, 150)),
    ("West city", ["north-west-coast"], (240, 50, 230)),
    ("North-east and east shore", ["north-east", "east-shore"], (120, 70, 20)),
    ("Vice City gaps and gaps in finished land", ["vice-gaps", None], (70, 70, 70)),
]
BASIN = (1750, 4562, 3687, 6062)
BULLWORTH = (13380, 11350, 14450, 12950)
FONT = {"0": "755557", "1": "262227", "2": "717747", "3": "717717", "4": "557711", "5": "747717", "6": "747757", "7": "711222", "8": "757757", "9": "757717"}


def stage_of():
    area = regions()
    home = {a: n for n, (_, names, _) in enumerate(STAGES) for a in names}

    def find(x, y):
        a = "basin" if BASIN[0] <= x <= BASIN[2] and BASIN[1] <= y <= BASIN[3] else area(x, y)
        return home.get(a, len(STAGES)-1)
    return find


def main():
    find, t = stage_of(), final()
    grid = defaultdict(float)
    for r in t:
        if r["kind"] in ("road", "highway"):
            grid[floor(r["x"]/125), floor(r["y"]/125)] += EVERY
    rows, dots, islands = [Counter() for _ in STAGES], [], Counter()
    for r in t:
        if r["state"] != "missing" or r["runway"]:
            continue
        if BULLWORTH[0] < r["x"] < BULLWORTH[2] and BULLWORTH[1] < r["y"] < BULLWORTH[3]:
            islands[r["kind"]] += share(r)
            continue
        n = find(r["x"], r["y"])
        town = r["kind"] == "road" and sum(grid.get((floor(r["x"]/125)+a, floor(r["y"]/125)+b), 0) for a in (-1, 0, 1) for b in (-1, 0, 1))/9 > 190
        k = "street" if town else "track" if r["kind"] == "snow" else r["kind"]
        later = k == "track" and r["land"] == "old"
        rows[n]["track on finished land" if later else k] += share(r)
        rows[n]["on finished land"] += 0 if later or r["land"] != "old" else share(r)
        dots.append((r["x"], r["y"], r["dx"], r["dy"], None if later else n))
    for c in json.loads((ROOT/"config/route_crossings.json").read_text("utf-8")):
        if c["deck"] < .5:
            rows[find(*c["at"])]["bridges over water"] += 1
    total = Counter()
    for (name, _, _), v in zip(STAGES, rows):
        print(name, {a: round(b, 1) for a, b in v.items()})
        total.update(v)
    print("TOTAL", {a: round(b, 1) for a, b in total.items()}, "Bullworth, left out", {a: round(b, 1) for a, b in islands.items()})
    save("stages.json", [dict(stage=n+1, name=name, **{a: round(b, 1) for a, b in v.items()}) for n, ((name, _, _), v) in enumerate(zip(STAGES, rows))])
    x0, y0, x1, y1, scale = -5000, -10000, 18500, 15500, 14
    w, h = int((x1-x0)/scale), int((y1-y0)/scale)
    img = []
    for v in range(h):
        row = bytearray()
        for u in range(w):
            c = pixel(int((x0+u*scale+24000)*PX), int((24000-y1+v*scale)*PX))
            row += bytes((205, 222, 238)) if c[2] > c[0]+30 and c[2] > 120 else bytes(244-(255-q)//12 for q in c)
        img.append(row)

    def put(u, v, c):
        if 0 <= u < w and 0 <= v < h:
            img[v][3*u:3*u+3] = bytes(c)
    for r in t:
        if r["state"] == "there":
            put(int((r["x"]-x0)/scale), int((y1-r["y"])/scale), (150, 150, 150))
    spread = defaultdict(list)
    for x, y, dx, dy, n in dots:
        if n is None:
            continue
        for d in (-5, 0, 5):
            u, v = int((x+dx*d-x0)/scale), int((y1-y-dy*d)/scale)
            for a in (0, 1):
                for b in (0, 1):
                    put(u+a, v+b, STAGES[n][2])
        spread[n].append((x, y))
    for n, ps in spread.items():
        near = Counter((floor(x/1500), floor(y/1500)) for x, y in ps)
        cells = [near.most_common(1)[0][0]] if n not in (3, 4, 5, 6) else [k for k, _ in near.most_common(9)][::4]
        for i, j in cells:
            here = [p for p in ps if (floor(p[0]/1500), floor(p[1]/1500)) == (i, j)]
            u, v = int((sum(p[0] for p in here)/len(here)-x0)/scale), int((y1-sum(p[1] for p in here)/len(here))/scale)
            text, s = str(n+1), 7
            wide = 4*s*len(text)+s
            for a in range(-3, wide+3):
                for b in range(-3, 8*s+3):
                    put(u+a-wide//2, v+b-4*s, STAGES[n][2] if not (0 <= a < wide and 0 <= b < 8*s) else (255, 255, 255))
            for k, ch in enumerate(text):
                for q, bits in enumerate(FONT[ch]):
                    for b in range(3):
                        if int(bits) >> 2-b & 1:
                            for a in range(s):
                                for c in range(s):
                                    put(u-wide//2+s+4*s*k+b*s+a, v-4*s+s+q*s+c, STAGES[n][2])
    png(ROOT/"data/road-network/pictures/stage_map.png", [bytes(r) for r in img])


if __name__ == "__main__":
    main()
