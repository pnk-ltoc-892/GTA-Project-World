"""Planned streets that lie on a road which already stands, original or from an earlier phase: standing_streets.py [--write] <region ...>

The survey followed the pause map, so it planned some streets where the original game has a road under another route.
A place counts where a standing road's surface lies within RISE of the planned height. Parts of a street that stand are cut
off, a street that stands along its length is taken out, and an end left at a standing road gets that road's height. Without
--write it only lists them. build_region.py fresh runs it after the decisions made by hand. Reads the original files.
"""
import json
import sys
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
import earlier_roads  # noqa: E402
import pe_original_ends as ends  # noqa: E402

RISE, STEP, LEAST, TILE = 9., 8., 30., 400  # LEAST: a shorter overlap is a crossing, a shorter rest is nothing


def along(points, heights, step=STEP):
    """Places every few units along a line, with their planned heights."""
    out = []
    for (a, h), (b, k) in zip(zip(points, heights), zip(points[1:], heights[1:])):
        d = hypot(b[0]-a[0], b[1]-a[1])
        n = max(1, round(d/step))
        out += [(a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n, h+(k-h)*i/n) for i in range(n)]
    return [*out, (*points[-1][:2], heights[-1])]


def rests(line, look):
    """[(points, heights)] of the parts of a street that no road stands on; None if it may stay as it is."""
    if not line.get("heights") or len(line["points"]) < 2:
        return None
    places = along(line["points"], line["heights"])
    on = [any(abs(z-h) < RISE for h in look(x, y)) for x, y, z in places]
    runs, i = [], 0  # stretches that stand, long enough to be the same road rather than a crossing
    while i < len(on):
        j = i
        while j < len(on) and on[j] == on[i]:
            j += 1
        if on[i] and (j-i)*STEP >= LEAST:
            runs.append((i, j))
        i = j
    if not runs:
        return None
    out, at = [], 0
    for i, j in [*runs, (len(on), len(on))]:
        part = places[at:i]  # it ends just before the standing road; the links lead it on (pe_raised_links.py)
        if (i-at)*STEP >= LEAST:
            out.append(([[round(x, 2), round(y, 2)] for x, y, _ in part], [round(z, 2) for *_, z in part]))
        at = j
    return out


def settle(line, look):
    """Ends of a street on a standing road take that road's height."""
    for k in (0, -1):
        x, y = line["points"][k][:2]
        found = [h for h in look(x, y) if abs(h-line["heights"][k]) < RISE]
        if found:
            line["heights"][k] = round(min(found, key=lambda h: abs(h-line["heights"][k])), 2)


def looker():
    from common import World
    kinds, worlds = ends.roads(), {}

    def look(x, y):
        cell = int(x//TILE), int(y//TILE)
        if cell not in worlds:
            worlds.clear()
            worlds[cell] = World((cell[0]*TILE-20, cell[1]*TILE-20, (cell[0]+1)*TILE+20, (cell[1]+1)*TILE+20), small=0)
        w = worlds[cell]
        return [t[0] for t in w.at(x, y) if str(w.names.get(t[1], t[1])).lower() in kinds]+earlier_roads.heights(x, y)
    return look


def main(names, write):
    look = looker()
    for name in names:
        path = ROOT/f"config/region_settings/{name}.json"
        whole = json.loads(path.read_text("utf-8"))
        adds = next(iter(whole["road_areas"].values()))["add"]
        order = dict(sorted(adds.items(), key=lambda t: (t[1]["points"][0][0]//TILE, t[1]["points"][0][1]//TILE)))
        gone, parts, ends_ = [], {}, {n: (l["points"][0], l["points"][-1]) for n, l in adds.items()}
        for n, l in order.items():
            left = rests(l, look)
            if left is None:
                continue
            whole_, rest = (sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(q, q[1:])) for q in (l["points"], [p for r in left[:1] for p in r[0]]))
            print(f"{'PARTLY' if left else 'STANDS'} {name}: {l['type']} {n}, {whole_:.0f} long from {[round(v) for v in l['points'][0]]} to {[round(v) for v in l['points'][-1]]}{f'; {len(left)} part(s) left, the first {rest:.0f} long' if left else ''}")
            gone.append(n)
            for i, (points, heights) in enumerate(left):
                parts[n+(f"-r{i}" if i else "")] = dict(l, points=points, heights=heights)
                settle(parts[n+(f"-r{i}" if i else "")], look)
        if write and gone:
            for n in gone:
                del adds[n]
            adds.update(parts)
            for l in adds.values():
                if any(hypot(l["points"][k][0]-q[0], l["points"][k][1]-q[1]) < 9 for k in (0, -1) for n in gone for q in (ends_[n])):
                    settle(l, look)
            path.write_text(json.dumps(whole, ensure_ascii=False, indent=1), "utf-8", newline="\n")
        print(f"{name}: {len(gone)} streets lie on standing roads{', now taken out or shortened' if write and gone else ''}")


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if not a.startswith("--")], "--write" in sys.argv)
