"""Pause-map pixels: class of each pixel, and enlarged crops. mapcrop.py out.png scale x0,y0,size ... (world units)."""
from functools import lru_cache
from struct import unpack_from
import json
import pickle
import sys

from common import ROOT, index
from pe_simple_png import png
from pe_world_radar import palette, sample

PX = 256/500


ORIGINAL = False  # set to read the map as the game shipped it


def corrected():
    """{tile: picture} of the corrected map images while they are installed in the working copy (pe_map_install.py)."""
    folder = ROOT/"analysis/map_correction"
    receipt = folder/"receipt.json"
    if ORIGINAL or not receipt.exists() or not json.loads(receipt.read_text()).get("active"):
        return {}
    return pickle.loads((folder/"tiles.pickle").read_bytes())


@lru_cache(None)
def store():
    db = index(ROOT)
    raster, tiles = dict(db.execute("select digest,payload from radar_raster")), dict(db.execute("select tile,digest from radar_tile"))
    for number, picture in corrected().items():
        raster[number], tiles[number] = picture, number
    return raster, tiles


@lru_cache(64)
def tile(i, j):
    """256 rows of 256 RGB triples; i counts from the west, j from the north."""
    raster, tiles = store()
    data, full = raster[tiles[j*96+i]], [[None]*256 for _ in range(256)]
    for block in range(4096):
        a, b, bits = unpack_from("<HHI", data, block*8)
        c = [tuple(q[:3]) for q in palette(a, b)]
        y, x = block//64*4, block % 64*4
        for r in range(4):
            full[y+r][x:x+4] = [c[bits >> 2*(4*r+k) & 3] for k in range(4)]
    return full


def pixel(u, v):
    """Colour at map pixel u from the west edge, v from the north edge."""
    raster, tiles = store()
    return sample(raster[tiles[(v >> 8)*96+(u >> 8)]], u & 255, v & 255)


def main():
    out, scale = sys.argv[1], int(sys.argv[2])
    strips = []
    for a in sys.argv[3:]:
        x, y, size = map(float, a.split(","))
        u, v, n = int((x+24000)*PX), int((24000-y)*PX), int(size*PX)
        strips.append([b"".join(bytes(pixel(u+i, v+j))*scale for i in range(n)) for j in range(n) for _ in range(scale)])
    rows = [b"\xff\xff\xff\xff\xff\xff".join(q) for q in zip(*strips)]
    png(ROOT/out if ":" not in out else out, rows)
    print(len(rows[0])//3, "x", len(rows))


if __name__ == "__main__":
    main()
