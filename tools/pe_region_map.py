"""Mark every region worked on: a numbered map and a matching list.

Reads config/region_status.json, config/regions.json and the region plans. Writes the map to
analysis/regions/region_map.png (it shows the game's map, so it stays local) and docs/state/regions.md.
"""
from pathlib import Path
import json
import pickle

from pe_region_terrain import PauseMap, load
from pe_simple_png import Canvas

STATUS = dict(proposed=("Proposed", (60, 200, 255), "blue"), building=("Being built", (255, 150, 40), "orange"),
              review=("Waiting for review", (255, 220, 60), "yellow"), approved=("Approved", (60, 220, 110), "green"))
DIGITS = ("111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001",
          "111100111001111", "111100111101111", "111001001001001", "111101111101111", "111101111001111")
VIEW = (-4700, -9800, 18300, 15200)


def with_proposed(status, regions):
    """Titles and boxes missing from the region settings come from the status file."""
    return {name: {**next((r for r in status if r["region"] == name), {}), **regions.get(name, {})}
            for name in {**regions, **{r["region"]: r for r in status}}}


def ground(root, entry, box):
    """Grid step, origin and land cells of a region, from its plan or plans."""
    if entry.get("repair"):  # fixes to what is already there add no land
        return 25, box[:2], set()
    folder = root/"analysis/regions"
    paths = sorted(p for pattern in entry.get("plans", [entry["region"]]) for p in folder.glob(pattern+"/plan.pickle"))
    if not paths:  # proposed only: mark the whole box
        return 25, box[:2], {(i, j) for i in range(int(box[2]-box[0])//25) for j in range(int(box[3]-box[1])//25)}
    origin, land = None, set()
    for path in paths:
        plan = pickle.loads(path.read_bytes())
        step, (ox, oy) = plan["step"], plan["origin"]
        origin = origin or (ox, oy)
        i, j = round((ox-origin[0])/step), round((oy-origin[1])/step)
        land |= {(a+i, b+j) for a, b in plan["land"]}
    return step, origin, land


def rows(status, regions, areas):
    """The list as Markdown table lines."""
    lines = ["| No. | Region | Status | Mark | Area | X | Y | Done | Left | Installed |", "|---:|---|---|---|---:|---|---|---|---|---|"]
    for r in sorted(status, key=lambda r: r["number"]):
        title, _, mark = STATUS[r["status"]]
        region = regions[r["region"]]
        x, y, u, v = region["box"]
        lines.append(f"| {r['number']} | {region['title']} | {title} | {mark} | {areas[r['region']]:.1f} km² | {x} to {u} | {y} to {v} "
                     f"| {r['done']} | {r['left']} | {r['installed'] or 'no'} |")
    return lines


def number(canvas, x, y, value, size=5):
    text = str(value)
    q, r = int((x-canvas.x)/canvas.scale)-2*size*len(text), int((canvas.v-y)/canvas.scale)-5*size//2
    for a in range(-size, 4*size*len(text)):
        for b in range(-size, 6*size):
            canvas.put(q+a, r+b, (15, 18, 25))
    for n, digit in enumerate(text):
        for i, on in enumerate(DIGITS[int(digit)]):
            if on == "1":
                for a in range(size):
                    for b in range(size):
                        canvas.put(q+(4*n+i % 3)*size+a, r+i//3*size+b, (255, 255, 255))


def main(root, scale=16):
    status, regions = load(root/"config/region_status.json"), load(root/"config/regions.json")
    if missing := set(regions)-{r["region"] for r in status}:
        raise SystemExit(f"Add these regions to config/region_status.json: {sorted(missing)}")
    regions = with_proposed(status, regions)
    pause, canvas = PauseMap(root), Canvas(VIEW, scale)
    for q in range(canvas.w):
        for r in range(canvas.h):
            canvas.put(q, r, tuple(v*3//5 for v in pause.color(*canvas.world(q, r))[:3]))
    areas, spots = {}, []
    for entry in status:
        box, color = regions[entry["region"]]["box"], STATUS[entry["status"]][1]
        step, (ox, oy), land = ground(root, entry, box)
        areas[entry["region"]] = len(land)*step**2/1e6
        for q in range(int((box[0]-VIEW[0])/scale)-1, int((box[2]-VIEW[0])/scale)+2):
            for r in range(int((VIEW[3]-box[3])/scale)-1, int((VIEW[3]-box[1])/scale)+2):
                x, y = canvas.world(q, r)
                k = round((x-ox)/step), round((y-oy)/step)
                if k in land:
                    base = pause.color(x, y)[:3]
                    edge = any((k[0]+a, k[1]+b) not in land for a, b in ((2, 0), (-2, 0), (0, 2), (0, -2)))
                    canvas.put(q, r, color if edge else tuple((2*a+3*b)//5 for a, b in zip(base, color)))
        if "spots" in entry:  # scattered pieces: number the main ones
            spots += [(*spot, entry["number"]) for spot in entry["spots"]]
        else:
            spots.append((sum(k[0] for k in land)/len(land)*step+ox, sum(k[1] for k in land)/len(land)*step+oy, entry["number"]))
    for spot in spots:
        number(canvas, *spot)
    picture = root/"analysis/regions/region_map.png"
    canvas.save(picture)
    text = ["# Regions worked on", "",
            "Written by `tools/pe_region_map.py` from `config/region_status.json`. Edit that file and run the tool; don't edit this one.", "",
            *rows(status, regions, areas), "",
            "The numbered map is `analysis/regions/region_map.png` on the owner's PC. Marks: "+", ".join(f"{m} = {t.lower()}" for t, _, m in STATUS.values())+".", ""]
    (root/"docs/state/regions.md").write_text("\n".join(text), encoding="utf-8", newline="\n")
    print("\n".join(text[4:-3]))
    print(picture)


if __name__ == "__main__":
    main(Path(__file__).resolve().parents[1])
