"""Cuts places out of the map that is in the game, at its full size: closeups.py   Writes artifacts/launch/near-<place>.png, 1600x900 each.

It only reads root/. One pixel is 500/256 world units, so a picture shows 3125 x 1758 units.
"""
from multiprocessing import Pool
from pathlib import Path
from struct import unpack_from
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools"))
from pe_atlas_map import sea  # noqa: E402
from pe_simple_png import png  # noqa: E402
from pe_where import game  # noqa: E402
from pe_world_formats import img_directory  # noqa: E402
from pe_world_radar import RadarGrid, palette  # noqa: E402

GRID, N, W, H = RadarGrid(48000, 96), 256, 1600, 900
PLACES = {"right-city": (8000, -3500), "left-city": (4350, -4200), "argal-town": (12150, 3950), "vice-highways": (12650, -7150), "jackalope": (7100, 350), "basin-town": (2700, 5450)}


def tile(raster):
    rows = [bytearray(3*N) for _ in range(N)]
    for block in range(4096):
        a, b, bits = unpack_from("<HHI", raster, block*8)
        four = palette(a, b)
        for k in range(16):
            u = block % 64*4+k % 4
            rows[block//64*4+k//4][3*u:3*u+3] = bytes(four[bits >> 2*k & 3][:3])
    return rows


def cut(job):
    name, (cx, cy) = job
    left, top = round((cx+24000)*N/500-W/2), round((24000-cy)*N/500-H/2)  # in map pixels from the world's upper left corner
    archive = game(ROOT)/"S&S/Cdimages/default/radar.img"
    with archive.open("rb") as f:
        where = {int(m[1]): (start, size) for _, n, start, size in img_directory(f, archive.stat().st_size) if (m := re.fullmatch(r"radar(\d+)\.txd", n.lower()))}
        rows = []
        for j in range(top//N, (top+H-1)//N+1):
            strip = []
            for i in range(left//N, (left+W-1)//N+1):
                t = GRID.world_to_tile(-24000+i*500+250, 24000-j*500-250)[0]
                if t in where:
                    f.seek(where[t][0])
                    strip.append(tile(f.read(where[t][1])[28+116:28+116+32768]))
                else:
                    strip.append([bytes(sea())*N]*N)
            rows += [b"".join(bytes(s[r]) for s in strip) for r in range(N)]
    a, b = top % N, left % N
    png(ROOT/f"artifacts/launch/near-{name}.png", [r[3*b:3*(b+W)] for r in rows[a:a+H]])
    return name


if __name__ == "__main__":
    with Pool(4) as pool:
        print(*pool.imap_unordered(cut, PLACES.items()))
