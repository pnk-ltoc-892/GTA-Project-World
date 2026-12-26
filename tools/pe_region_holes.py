"""Picture holes in and around a planned region, and list its separate waters.

Each view is x,y,size from its south-west corner. Up to three views per row, 420 pixels each.
Green = new ground, grey = finished ground, purple = finished ground under water,
red = land on the map with no ground (a hole), blue = water on the map with no bed.
"""
from argparse import ArgumentParser
from math import floor
from pathlib import Path
from struct import pack
import json
import pickle
import zlib

from pe_region_surfaces import Bins, finished_faces, upward
from pe_region_terrain import PauseMap, installed_extras

ROOT = Path(__file__).resolve().parents[1]
SIZE = 420


def waters(plan, least=6):
    """Bodies of open water in the plan, largest first: points and extent. A river in two pieces is broken."""
    left, bodies = {k for k, d in plan["shore"].items() if d < -3}, []
    while left:
        body = [left.pop()]
        for k in body:
            for n in ((k[0]+1, k[1]), (k[0]-1, k[1]), (k[0], k[1]+1), (k[0], k[1]-1)):
                if n in left:
                    left.remove(n)
                    body.append(n)
        if len(body) >= least:
            at = [[round(plan["origin"][c]+k[c]*plan["step"]) for k in body] for c in (0, 1)]
            bodies.append((len(body), min(at[0]), min(at[1]), max(at[0]), max(at[1])))
    return sorted(bodies, reverse=True)


def picture(region, views, path):
    plan = pickle.loads((ROOT/"analysis/regions"/region/"plan.pickle").read_bytes())
    stem, ours, sea = "".join(p[:3] for p in region.split("-")), Bins(), PauseMap(ROOT)
    for t in plan["triangles"]:
        ours.add([plan["points"][i][:3] for i in t])
    cells = plan.get("keep_cells", ())
    keep = lambda x, y: (floor(x/62.5), floor(y/62.5)) in cells
    rows = [bytearray() for _ in range(SIZE*((len(views)+2)//3))]
    for n, (x0, y0, size) in enumerate(views):
        area, other = (x0, y0, x0+size, y0+size), Bins()
        for _, _, title, faces in finished_faces(ROOT, area)[0]+installed_extras(ROOT, area, keep, True):
            if not str(title).startswith(stem):
                for f in faces:
                    if upward(f):
                        other.add(f)
        shade = lambda z: int(110+max(-60, min(100, z*1.5)))
        for j in range(SIZE):
            y, row = y0+size*(1-(j+.5)/SIZE), rows[(n//3)*SIZE+j]
            for i in range(SIZE):
                x = x0+size*(i+.5)/SIZE
                new, old = ([z for z, _ in b.heights(x, y)] for b in (ours, other))
                if not i or not j:
                    c = 0, 0, 0
                elif new:
                    c = shade(new[0])//2, shade(new[0]), shade(new[0])//2
                elif old:
                    c = (shade(max(old)),)*3 if max(old) > -.3 else (90, 90, 150)
                else:
                    c = (60, 110, 220) if sea.wet(x, y) else (230, 30, 30)
                row += bytes(c)
    wide = 3*SIZE
    data = b"".join(b"\0"+bytes(r)+bytes(wide*3-len(r)) for r in rows)
    chunk = lambda kind, body: pack(">I", len(body))+kind+body+pack(">I", zlib.crc32(kind+body))
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", pack(">2I5B", wide, len(rows), 8, 2, 0, 0, 0))+chunk(b"IDAT", zlib.compress(data))+chunk(b"IEND", b""))
    for body in waters(plan)[:15]:
        print("water", json.dumps(body))
    print(path)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("region")
    parser.add_argument("views", nargs="+", help="x,y,size")
    args = parser.parse_args()
    picture(args.region, [tuple(map(float, v.split(","))) for v in args.views], ROOT/"analysis/regions"/args.region/"holes.png")
