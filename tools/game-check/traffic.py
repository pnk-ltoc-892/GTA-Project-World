"""Watch the cars and walkers near the player: traffic.py pid [seconds] [distance]

Reads the game's lists of peds and vehicles twice a second and changes nothing. For each one that moved it prints how
far it went and its average distance to the nearest of our own path points (analysis/paths/points.json).
"""
from collections import defaultdict
from math import hypot
from struct import unpack
from time import sleep, time
import json
import sys

from common import DATA, DRIVING, ROOT, STATE, fps, number, views

PEDS, CARS = (0xB74490, 0x7C4), (0xB74494, 0xA18)  # GTA SA 1.0 US: pointer to the list, size of one entry


def everyone(eye, where, size):
    """{handle: (x, y, z)} of the used entries of a list. People who sit in a car are left out."""
    start, flags, count = unpack("<3I", eye.read(number(eye, where), 12))
    if not 0 < count <= 20000:
        raise SystemExit("The game's lists are not where they should be")
    found = {}
    for n, flag in enumerate(eye.read(flags, count)):
        if flag & 128:
            continue
        entry = start+n*size
        if where == PEDS[0] and number(eye, entry+STATE) == DRIVING:
            continue
        x, y, z, matrix = unpack("<3f4xI", eye.read(entry+4, 20))
        if matrix:
            x, y, z = unpack("<3f", eye.read(matrix+0x30, 12))
        found[n, flag] = x, y, z
    return found


def main(pid, seconds=30, reach=300):
    eye, points = views.Eye(pid), json.loads((ROOT/"analysis/paths/points.json").read_text("utf-8"))
    kinds = {"walkers": [v for k, v in points.items() if "walk" in k], "cars": [v for k, v in points.items() if "car" in k]}
    seen, rates, end = {k: defaultdict(list) for k in kinds}, [], time()+seconds
    while time() < end:
        px, py, _ = eye.place()
        for kind, spot in (("walkers", PEDS), ("cars", CARS)):
            for who, p in everyone(eye, *spot).items():
                if hypot(p[0]-px, p[1]-py) < reach:
                    seen[kind][who].append(p)
        rates.append(fps(eye))
        sleep(.5)
    log = {}
    for kind, all_of in seen.items():
        rows = []
        for who, track in all_of.items():
            went = sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(track, track[1:]))
            near = [min((hypot(p[0]-q[0], p[1]-q[1]) for q in kinds[kind]), default=9999) for p in track]
            rows.append(dict(moved=round(went, 1), from_points=round(sum(near)/len(near), 1), first=[round(v, 1) for v in track[0]], last=[round(v, 1) for v in track[-1]]))
        rows.sort(key=lambda r: -r["moved"])
        log[kind] = rows
        print(kind, len(rows), "seen,", sum(r["moved"] > 5 for r in rows), "moved more than 5,", sum(r["moved"] > 5 and r["from_points"] < 12 for r in rows), "of them along our points")
        for r in rows[:8]:
            print("  ", r)
    print("frames per second", round(sum(rates)/len(rates)), "lowest", round(min(rates)))
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA/"log_traffic.json").write_text(json.dumps(log), "utf-8")


if __name__ == "__main__":
    main(int(sys.argv[1]), *map(float, sys.argv[2:4]))
