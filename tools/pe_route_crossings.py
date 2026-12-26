"""List where mapped roads and rails cross water, and which crossings already have a bridge deck.

Reads the last `pe_sea_floor.py survey` and the pause map. Writes config/route_crossings.json. About 20 seconds.
"deck" is the share of the crossing that an original object already spans, from any model, not only ground.
Lengths are the longest side of the crossing, bank heights the ground on the route just outside it. Both are
estimates on a 25-unit grid: measure the site before building. Lines drawn close together count as one crossing.
"""
from math import hypot
from multiprocessing import Pool
from pathlib import Path
import json
import pickle
import struct

import pe_world_formats as fmt
from pe_region_surfaces import Bins, index, upward, world_faces
from pe_region_terrain import PauseMap
from pe_sea_floor import AREA, FOLDER, STEP, bed, groups, spot

ROOT = Path(__file__).resolve().parents[1]


def lines(cells):
    """Cells that a mapped road or rail runs through, and whether it is drawn red (rail)."""
    pause, found = PauseMap(ROOT), {}
    for k in cells:
        x, y = spot(k)
        near = [(x+a, y+b) for a in (-10, 0, 10) for b in (-10, 0, 10)]
        hits = [pause.color(*p) for p in near if pause.route(*p)]
        if len(hits) >= 2:
            found[k] = sum(r > 1.8*max(g, b, 1) for r, g, b, *_ in (tuple(h) for h in hits)) > len(hits)/2
    return found


def decked(cells):
    """Share of cells with an original surface above the water, looking at every kind of object."""
    db, bins, xs, ys = index(ROOT), Bins(), [spot(k)[0] for k in cells], [spot(k)[1] for k in cells]
    unread = []
    for x, y, z, qx, qy, qz, qw, flags, path, offset, size, *box in db.execute("""select p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,a.path,a.byte_offset,a.stored_bytes,s.minx,s.miny,s.maxx,s.maxy
            from placement_spatial s join placement p on p.id=s.id join model_binding b on b.id=p.binding_id join asset a on a.id=b.dff_id
            where p.interior=0 and p.is_lod=0 and s.maxx>=? and s.minx<=? and s.maxy>=? and s.miny<=?""", (min(xs), max(xs), min(ys), max(ys))).fetchall():
        try:
            with (ROOT/path).open("rb") as handle:
                handle.seek(offset or 0)
                faces = list(world_faces(handle.read(size), (x, y, z), fmt.instance_rotation((qx, qy, qz, qw), flags or 0)))
        except (ValueError, IndexError, struct.error):
            unread.append(box)
            continue
        for f in faces:
            if upward(f) and max(p[2] for p in f) > 1:
                bins.add(f)
    covered = lambda x, y: any(1 < h < 80 for a in (-10, 0, 10) for b in (-10, 0, 10) for h, _ in bins.heights(x+a, y+b)) or any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in unread)
    return round(sum(covered(*spot(k)) for k in cells)/len(cells), 2)


def crossings():
    ground, _ = pickle.loads((FOLDER/"survey.pickle").read_bytes())
    # Water lies wherever the highest surface is below the sea; a deck above it means a bridge exists.
    open_water = {k for k, rows in ground.items() if rows[-1][0] < -1 and bed(rows) is not None}
    around = {(k[0]+a, k[1]+b) for k in open_water for a in range(-3, 4) for b in range(-3, 4)} & set(ground)
    cells = sorted(around)
    with Pool(8) as pool:
        route = {k: v for part in pool.map(lines, [cells[n::32] for n in range(32)]) for k, v in part.items()}
    found, cells_of = [], []
    for g in groups(set(route) & open_water):
        # A bridge has dry route at two sides at least; anything else is a line along the shore.
        banks = {(k[0]+a, k[1]+b) for k in g for a in range(-3, 4) for b in range(-3, 4)}-set(g)
        banks = [k for k in banks if k in route and ground[k][-1][0] > .5]
        sides = [s for s in groups(banks) if len(s) >= 2]
        length = max(hypot(a[0]-b[0], a[1]-b[1]) for a in g for b in g)*STEP+STEP
        if len(sides) < 2 or length < 50:
            continue
        x, y = (sum(spot(k)[c] for k in g)/len(g) for c in (0, 1))
        found.append(dict(at=[round(x), round(y)], length=round(length), depth=round(-min(bed(ground[k]) for k in g)),
                          banks=sorted(round(sorted(ground[k][-1][0] for k in s)[len(s)//2]) for s in sides), kind="rail" if sum(route[k] for k in g) > len(g)/2 else "road"))
        cells_of.append(g)
    with Pool(8) as pool:
        for row, share in zip(found, pool.map(decked, cells_of, 4)):
            row["deck"] = share
    return sorted(found, key=lambda c: -c["length"])


if __name__ == "__main__":
    rows = crossings()
    (ROOT/"config/route_crossings.json").write_text("[\n"+",\n".join(json.dumps(r) for r in rows)+"\n]\n", "utf-8", newline="\n")
    todo = [r for r in rows if r["deck"] < .5]
    print(len(rows), "crossings,", len(rows)-len(todo), "with a deck already;", len(todo), "to build,", sum(r["kind"] == "rail" for r in todo), "of them rail;",
          {f"over {n}": sum(r["length"] > n for r in todo) for n in (100, 200, 300)})
    for r in todo[:30]:
        print(r)
