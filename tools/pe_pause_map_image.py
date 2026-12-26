"""Save the pause-menu map, unmarked, as pictures: the whole world and the three large missing areas.

Writes to analysis/pause_map (the pictures are game art, so they stay local).
"""
from functools import lru_cache
from pathlib import Path
from struct import unpack_from

from pe_region_surfaces import index
from pe_simple_png import png
from pe_world_radar import palette

ROOT = Path(__file__).resolve().parents[1]
TILE, HALF, COLUMNS = 500, 24000, 96
VIEWS = {  # x0, y0, x1, y1 in world units, on tile borders; pixels per tile
    "whole_map": ((-5000, -10000, 18500, 15500), 128),
    "north_east": ((11000, 7500, 18500, 15500), 256),
    "north_west": ((-5000, 7000, 12000, 13500), 256),
    "south": ((2500, -9000, 11000, 500), 256),
}


def main():
    db = index(ROOT)
    raster = dict(db.execute("select digest,payload from radar_raster"))
    tile = dict(db.execute("select tile,digest from radar_tile"))

    @lru_cache(None)
    def rows(digest, size):
        """The 256-pixel tile, or its half-size average, as RGB rows."""
        data, full = raster[digest], [bytearray(768) for _ in range(256)]
        for block in range(4096):
            a, b, bits = unpack_from("<HHI", data, block*8)
            colors = [bytes(c[:3]) for c in palette(a, b)]
            y, x = block//64*4, block % 64*12
            for r in range(4):
                full[y+r][x:x+12] = b"".join(colors[bits >> 2*(4*r+c) & 3] for c in range(4))
        if size == 256:
            return full
        return [bytes((p[6*i+c]+p[6*i+3+c]+q[6*i+c]+q[6*i+3+c])//4 for i in range(128) for c in range(3)) for p, q in zip(full[::2], full[1::2])]

    out = ROOT/"analysis/pause_map"
    out.mkdir(parents=True, exist_ok=True)
    for name, ((x0, y0, x1, y1), size) in VIEWS.items():
        lines = []
        for j in range((HALF-y1)//TILE, (HALF-y0)//TILE):
            strip = [rows(tile[j*COLUMNS+i], size) for i in range((x0+HALF)//TILE, (x1+HALF)//TILE)]
            lines += [b"".join(t[r] for t in strip) for r in range(size)]
        png(out/f"{name}.png", lines)
        print(out/f"{name}.png", len(lines[0])//3, "x", len(lines))


if __name__ == "__main__":
    main()
