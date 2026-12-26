"""Build one region from start to finish, or undo it, with a report after each step.

plan <region>     survey the map, plan the land, report low spots, steep roads and level sites
build <region>    plan water, package, check and install (close the game first)
report <region>   repeat the report on the saved plan
undo <region>     roll the region back and forget its planned water, ready for a new plan
Only the newest release can be undone. Look at analysis/regions/<region>/preview.png between plan and build.
"""
from argparse import ArgumentParser
from collections import deque
from math import floor, hypot
from pathlib import Path
import json
import pickle
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT/"config/regions.json"


def run(*args, show=8):
    """Run a project tool, print the end of what it says and stop if it fails."""
    done = subprocess.run([sys.executable, "-B", *args], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    lines = (done.stdout+(done.stderr if done.returncode else "")).splitlines()
    print("\n".join(line[:260] for line in lines[-show:]), flush=True)
    return done.returncode


def need(*args, **options):
    if run(*args, **options):
        raise SystemExit(f"{args[0]} failed; stopping")


def text_of(regions):
    """regions.json with number lists kept on one line."""
    text = json.dumps(regions, indent=2)
    return re.sub(r"\[\s+(-?[\d.]+(?:,\s+-?[\d.]+)*)\s+\]", lambda m: "["+re.sub(r"\s+", " ", m[1])+"]", text)+"\n"


def save(regions):
    CONFIG.write_text(text_of(regions), "utf-8", newline="\n")


def load(name):
    regions = json.loads(CONFIG.read_text("utf-8"))
    path = ROOT/"analysis/regions"/name/"plan.pickle"
    return regions, pickle.loads(path.read_bytes())


def low_spots(plan):
    """Land below 0.3 that is not beside the shore: [(points, x, y, height)], deepest first."""
    (ox, oy), step, z = plan["origin"], plan["step"], plan["z"]
    left, found = {k for k in plan["land"] if z[k] < .3 and plan["shore"][k] > 14}, []
    while left:
        queue = [left.pop()]
        for i, j in queue:
            for k in [(i+a, j+b) for a in range(-2, 3) for b in range(-2, 3) if (i+a, j+b) in left]:
                left.remove(k)
                queue.append(k)
        k = min(queue, key=z.get)
        found.append((len(queue), round(ox+k[0]*step), round(oy+k[1]*step), round(z[k], 1)))
    return sorted(found, key=lambda t: t[3])


def steep_routes(plan):
    """[(grade, x, y)] measured along mapped roads and rail over five steps, steepest first."""
    from pe_region_terrain import PauseMap
    pause = PauseMap(ROOT)
    (ox, oy), step, z = plan["origin"], plan["step"], plan["z"]
    lane = {k for k in plan["land"] if sum(pause.route(ox+k[0]*step+a, oy+k[1]*step+b) for a in (-4, 0, 4) for b in (-4, 0, 4)) >= 2}
    found = []
    for k in lane:
        steps, queue = {k: 0}, deque([k])
        while queue:
            a = queue.popleft()
            if steps[a] < 5:
                for n in [(a[0]+i, a[1]+j) for i in (-1, 0, 1) for j in (-1, 0, 1)]:
                    if n in lane and n not in steps:
                        steps[n] = steps[a]+1
                        queue.append(n)
        far = [(hypot(n[0]-k[0], n[1]-k[1])*step, n) for n, count in steps.items() if count == 5]
        if grades := [abs(z[n]-z[k])/length for length, n in far if length >= 16]:
            found.append((max(grades), round(ox+k[0]*step), round(oy+k[1]*step)))
    return sorted(found, reverse=True)


def report(name):
    from pe_hill_region import in_outline
    regions, plan = load(name)
    (ox, oy), step, z = plan["origin"], plan["step"], plan["z"]
    low, steep = low_spots(plan), steep_routes(plan)
    print(f"{len(plan['land'])*step**2/1e6:.2f} km2, heights {min(z[k] for k in plan['land']):.0f} to {max(z[k] for k in plan['land']):.0f}")
    print("low spots (points, x, y, height):", low[:8] or "none")
    if steep:
        print(f"mapped routes: {len(steep)} points, median {steep[len(steep)//2][0]:.0%}, {sum(g > .2 for g, *_ in steep)} above 20%; steepest", [(f"{g:.0%}", x, y) for g, x, y in steep[:3]])
    for title, height, outline in regions[name].get("cities", ()):
        inside = sorted(z[k] for k in plan["land"] if in_outline(ox+k[0]*step, oy+k[1]*step, outline))
        if inside:
            print(f"{title}: wanted {height}, got", [round(inside[int((len(inside)-1)*q)], 1) for q in (0, .05, .5, .95, 1)])


def water_seeds(name):
    """One starting point on every planned water body, written as the region's water_area."""
    from pe_region_terrain import PauseMap
    pause, (regions, plan) = PauseMap(ROOT), load(name)
    (ox, oy), step = plan["origin"], plan["step"]
    box = [floor(v/20)*20 for v in regions[name]["box"]]
    left, seeds, without = {k for k in plan["domain"] if k not in plan["land"]}, [], 0
    while left:
        queue = [left.pop()]
        for i, j in queue:
            for k in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                if k in left:
                    left.remove(k)
                    queue.append(k)
        for k in sorted(queue, key=lambda k: plan["shore"][k]):
            x, y = (floor((ox+k[0]*step)/20)+.5)*20, (floor((oy+k[1]*step)/20)+.5)*20
            if pause.wet(x, y) and box[0] < x < box[2] and box[1] < y < box[3]:
                seeds.append([int(x), int(y)])
                break
        else:
            without += 1
    regions[name]["water_area"] = dict(boxes=[box]+regions[name].get("sea", []), seeds=sorted(seeds))
    print(len(seeds), "waters,", without, "too small for a starting point")
    return regions


def main(action, name):
    folder = ROOT/"analysis/regions"/name
    if name not in json.loads(CONFIG.read_text("utf-8")):
        raise SystemExit(f"Add {name} to config/regions.json first")
    if action == "plan":
        (folder/"plan.pickle").unlink(missing_ok=True)  # the survey counts a saved plan as finished land
        need("tools/pe_world_survey.py", show=2)
        need("tools/pe_hill_region.py", name, show=5)
        report(name)
    elif action == "report":
        report(name)
    elif action == "build":
        save(water_seeds(name))
        need("tools/pe_water_plan.py", name)
        need("tools/pe_region_release.py", name, show=2)
        if run("tools/pe_region_check.py", name, show=30):
            print("Some checks failed. Judge them against KNOWN_ISSUES.md before keeping this build")
        need("tools/pe_region_install.py", "install", name)
    else:
        need("tools/pe_region_install.py", "rollback", name)
        regions = json.loads(CONFIG.read_text("utf-8"))
        for key in ("water", "water_area"):
            regions[name].pop(key, None)
        save(regions)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=("plan", "build", "report", "undo"))
    parser.add_argument("region")
    args = parser.parse_args()
    main(args.action, args.region)
