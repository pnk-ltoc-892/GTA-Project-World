"""Save the pause map of the game in root/ as one picture: pe_pause_map_image.py [picture] (default artifacts/pause-map.png)

The picture is game art, so it stays local: artifacts/ is not in Git, and this makes it again from the game in half a minute.
"""
from pathlib import Path
from struct import unpack_from
import re
import sys

from pe_simple_png import png
from pe_where import game
from pe_world_formats import img_directory
from pe_world_radar import RadarGrid, palette

ROOT = Path(__file__).resolve().parents[1]
GRID = RadarGrid(48000, 96)
VIEW = -5000, -11500, 18500, 15500  # x0, y0, x1, y1 in world units, on tile borders: everything that isn't open sea


def half(raster):
    """A map tile at half its size, 128 rows of RGB: each 4x4 block gives 2x2 averages."""
    rows = [bytearray(384) for _ in range(128)]
    for block in range(4096):
        a, b, bits = unpack_from("<HHI", raster, block*8)
        colors = palette(a, b)
        down, across = block//64*2, block % 64*6
        for part, first in enumerate((0, 2, 8, 10)):
            four = [colors[bits >> 2*(first+k) & 3] for k in (0, 1, 4, 5)]
            at = across+part % 2*3
            rows[down+part//2][at:at+3] = bytes(sum(c[n] for c in four)//4 for n in range(3))
    return rows


def main(out):
    archive = game(ROOT)/"S&S/Cdimages/default/radar.img"
    x0, y0, x1, y1 = VIEW
    seen, lines = {}, []
    from pe_atlas_map import sea
    plain = [bytes(sea())*128]*128
    with archive.open("rb") as f:
        where = {int(m[1]): (start, size) for _, name, start, size in img_directory(f, archive.stat().st_size) if (m := re.fullmatch(r"radar(\d+)\.txd", name.lower()))}
        for y in range(y1-250, y0, -500):
            strip = []
            for x in range(x0+250, x1, 500):
                if (t := GRID.world_to_tile(x, y)[0]) not in where:  # open sea
                    strip.append(plain)
                    continue
                start, size = where[t]
                f.seek(start)
                raster = f.read(size)[28+116:28+116+32768]
                if raster not in seen:
                    seen[raster] = half(raster)
                strip.append(seen[raster])
            lines += [b"".join(t[r] for t in strip) for r in range(128)]
    out.parent.mkdir(parents=True, exist_ok=True)
    png(out, lines)
    print(out, len(lines[0])//3, "x", len(lines))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/"artifacts/pause-map.png")
