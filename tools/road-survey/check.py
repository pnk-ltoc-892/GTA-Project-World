"""Check the study and the skill: check.py [folder of a second run]. Prints PASS or FAIL for each check."""
from collections import Counter, defaultdict
from hashlib import sha256
from math import dist, floor
from multiprocessing import Pool
from pathlib import Path
import json
import random
import re
import sys

from classes import RAIL
from common import DATA, ROOT, World, index, load, network, quantiles as Q
from profiles import profiles
from rail import lines

TRACKS = set(load("track_pieces.json"))
SKILL = ROOT/".claude/skills/world-connectivity"


def collide(r):
    """Differences between a measured cross-section and the collision surface at the centre, both edges and just outside."""
    w = World((r["x"]-30, r["y"]-30, r["x"]+30, r["y"]+30), collision=True)
    ux, uy = r["dy"], -r["dx"]  # right-hand side
    out = []

    def height(o, z):
        hs = [h[0] for h in w.at(r["x"]+ux*o, r["y"]+uy*o)]
        return min((abs(h-z) for h in hs), default=None)
    out.append(("centre", height(0, r["z"])))
    for sign, k in ((-1, "L"), (1, "R")):
        s = r[k]
        if s.get("edge") and "z" in s:
            out.append(("road edge", height(sign*(s["edge"]-.2), s["z"])))
            if s.get("h") and 3 in s["h"] and s["edge"] < 25:
                # h is relative to the road edge in the profile
                out.append(("ground 3 out", height(sign*(s["edge"]+3), s["z"]+s["h"][3])))
    return out


def main():
    bad = 0

    def say(ok, text):
        nonlocal bad
        bad += not ok
        print("PASS" if ok else "FAIL", text)
    nodes, _ = network()
    n = Counter(v[0] for v in nodes.values())
    say(n["car"]+n["boat"] == 147175, f"traffic points {n['car']+n['boat']} (index: 147175), pedestrian {n['ped']}")
    rail = lines()
    say(len(rail) == 10, f"{len(rail)} rail path files; every point count equals its file header")

    rng = random.Random(7)
    rows = [r for r in profiles() if "width" in r and r["type"] != "off surface" and not r["below"]]
    with Pool(8) as pool:
        got = [q for part in pool.map(collide, rng.sample(rows, 400), chunksize=10) for q in part]
    by = defaultdict(list)
    for k, v in got:
        by[k].append(v)
    for k, v in by.items():
        have = [q for q in v if q is not None]
        close = sum(q < .15 for q in have)/len(have)
        say(close > .85, f"drawn against collision, {k}: {len(have)} of {len(v)} points have collision, {close:.0%} within 0.15, differences {Q(have)}")

    spots = [v[1:3] for v in nodes.values() if v[0] == "car"]+[p[:2] for ps in rail.values() for p in ps]
    db = index(ROOT)
    spots += db.execute("""select p.x,p.y from placement p join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id where p.is_lod=0 and
        (lower(i.name) like '%dirtroad%' or lower(i.name) like '%diroad%' or lower(i.name) like '%train%' or lower(i.name) like '%rail%')""").fetchall()
    grid = defaultdict(list)
    for p in spots:
        grid[floor(p[0]/100), floor(p[1]/100)].append(p)
    total, off = 0, []
    for f in sorted(SKILL.glob("*.md")):
        text = f.read_text("utf-8")
        for m in re.finditer(r"\((-?\d{1,5}), (-?\d{1,5})\)", text):
            x, y = map(int, m.groups())
            total += 1
            near = [dist((x, y), q[:2]) for a in (-1, 0, 1) for b in (-1, 0, 1) for q in grid.get((floor(x/100)+a, floor(y/100)+b), ())]
            if min(near, default=999) > 60:
                w = World((x-60, y-60, x+60, y+60))  # long pieces have their centre further away
                if not any(RAIL.search(t[3]) or t[3] in TRACKS for c in w.cells.values() for t in c):
                    off.append((f.name, x, y, round(min(near, default=999))))
    say(not off, f"{total} example locations in the skill have an original road, rail or track piece within 60; without: {off}")

    # Each place in the road tables of patterns.md must show the type of its section
    want = {"## City streets": ("street", "road"), "## Country roads": ("road",), "## Highways": ("highway",), "## Off-road tracks": ("track",)}
    head, wrong, seen = None, [], 0
    measured = [r for r in profiles() if "width" in r]
    for line in (SKILL/"patterns.md").read_text("utf-8").splitlines():
        head = line if line.startswith("## ") else head
        if head in want and line.startswith("|"):
            for m in re.finditer(r"\((-?\d{1,5}), (-?\d{1,5})\)", line):
                x, y = map(int, m.groups())
                near = [r["type"] for r in measured if abs(r["x"]-x) < 25 and abs(r["y"]-y) < 25]
                if not near:  # scenery track without traffic points
                    w = World((x-25, y-25, x+25, y+25))
                    near = ["track"] if any(t[3] in TRACKS for c in w.cells.values() for t in c) else []
                seen += 1
                if not set(near) & set(want[head]):
                    wrong.append((line.split("|")[1].strip(), x, y, sorted(set(near))))
    say(not wrong, f"{seen} pattern places show their road type; wrong: {wrong}")

    for s in ("A", "B"):
        p, r = load(f"predictions_{s}.json"), load(f"results_{s}.json")
        same = sha256(json.dumps(p["predictions"], sort_keys=True).encode()).hexdigest() == p["sha256"]
        older = (DATA/f"predictions_{s}.json").stat().st_mtime < (DATA/f"results_{s}.json").stat().st_mtime
        say(same and older, f"set {s} predictions unchanged since saved, and saved before measuring; {r['total'][0]} of {r['total'][1]} right")

    if len(sys.argv) > 1:
        second = Path(sys.argv[1])
        files = sorted(f.name for f in second.glob("*.json") if f.name != "holdout.json")
        diff = [f for f in files if (second/f).read_bytes() != (DATA/f).read_bytes()]
        say(files and not diff, f"second run: {len(files)} result files compared, different: {diff}")
    print("checks failed:", bad)


if __name__ == "__main__":
    main()
