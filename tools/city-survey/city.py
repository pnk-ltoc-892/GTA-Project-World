"""Shared readers for the city survey: places, map pictures and original models. Reads only; results go to data/city-survey."""
from functools import lru_cache
from math import floor
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
for folder in ("tools", "tools/road-survey"):
    sys.path.insert(0, str(ROOT/folder))
from pe_region_surfaces import index  # noqa: E402

DATA = ROOT/"data/city-survey"
MAP = 500/256  # world units per pause-map pixel
SETTINGS = ROOT/"config/city_survey.json"


@lru_cache(None)
def settings():
    return json.loads(SETTINGS.read_text("utf-8"))


def save(name, value, indent=None):
    path = DATA/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":")), "utf-8", newline="\n")


def load(name):
    return json.loads((DATA/name).read_text("utf-8"))


def workers(each=.6, keep=3.5, most=8):
    """How many processes to start: `each` GB apiece, always leaving `keep` GB free for the game and other sessions."""
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)]+[(n, ctypes.c_ulonglong) for n in ("total", "free", "a", "b", "c", "d", "e")]
    s = Status()
    s.size = ctypes.sizeof(s)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return max(1, min(most, int((s.free/2**30-keep)/each)))


def area_of(x, y):
    """Survey area of a point: a district region of the game, or Bullworth, which the game leaves unnamed."""
    from common import place
    return "Bullworth" if 13000 <= x < 15000 and 11000 <= y < 13000 else place(x, y)


def slug(name):
    return "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")


def map_grid(box):
    """Pause-map colours of a box as rows of RGB triples from the north, with the exact west and north edges."""
    from mapcrop import tile
    u0, v0 = floor((box[0]+24000)/MAP), floor((24000-box[3])/MAP)
    u1, v1 = floor((box[2]+24000)/MAP), floor((24000-box[1])/MAP)
    rows = []
    for v in range(v0, v1):
        row = []
        for i in range(u0 >> 8, (u1-1 >> 8)+1):
            line = tile(i, v >> 8)[v & 255]
            row += line[max(0, u0-i*256):u1-i*256]
        rows.append(row)
    return rows, u0*MAP-24000, 24000-v0*MAP


def game_picture(box, scale):
    """The installed game from above, `scale` world units per pixel."""
    from pe_map_game import PX, SIZE, tile_of
    cache = {}
    rows = []
    for r in range(round((box[3]-box[1])/scale)):
        y, row = box[3]-(r+.5)*scale, bytearray()
        j = floor(y/SIZE)
        for q in range(round((box[2]-box[0])/scale)):
            x = box[0]+(q+.5)*scale
            i = floor(x/SIZE)
            if (i, j) not in cache:
                cache[i, j] = tile_of(i, j)
            t = cache[i, j]
            at = 3*(int(((j+1)*SIZE-y)*PX/SIZE)*PX+int((x-i*SIZE)*PX/SIZE))
            row += t[0][at:at+3] if t else b"\0\0\0"
        rows.append(row)
    return rows


def inside(x, y, ring):
    hit = False
    for (a, b), (c, d) in zip(ring, ring[1:]+ring[:1]):
        if (b > y) != (d > y) and x < a+(y-b)*(c-a)/(d-b):
            hit = not hit
    return hit
