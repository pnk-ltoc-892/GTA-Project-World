"""Zoom tiles for the map viewer's one background: the latest map (pe_latest_map.py), without its pink marks. The page draws those itself.

A tile of level z covers 500 * 2**z units, counted from the map's north-west corner (-24000, 24000).
"""
from hashlib import sha1
from multiprocessing import Pool
from struct import pack, unpack_from
from zlib import compress, crc32
import json
import pickle

import pe_map_game as game
import pe_latest_map as latest
from mapcrop import corrected
from pe_region_surfaces import index
from pe_world_radar import palette

FOLDER, N = game.STORE/"tiles/latest", 256
VERSION = 2
EMPTY = b"\x71\x86\xac"  # open sea


def png(rgb, n=N):
    chunk = lambda t, d: pack(">I", len(d))+t+d+pack(">I", crc32(t+d))
    rows = b"".join(b"\0"+rgb[i:i+3*n] for i in range(0, 3*n*n, 3*n))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", pack(">2I5B", n, n, 8, 2, 0, 0, 0))+chunk(b"IDAT", compress(rows, 6))+chunk(b"IEND", b"")


def mean(a, b):
    """Average of two equal byte strings, all bytes at once."""
    x, y = int.from_bytes(a, "little"), int.from_bytes(b, "little")
    return ((x & y)+(((x ^ y) & int.from_bytes(b"\xfe"*len(a), "little")) >> 1)).to_bytes(len(a), "little")


def half(rgb, n):
    """The picture at half size."""
    rows = [rgb[i:i+3*n] for i in range(0, 3*n*n, 3*n)]
    flat = mean(b"".join(rows[0::2]), b"".join(rows[1::2]))
    out = bytearray(len(flat)//2)
    for c in range(3):
        out[c::3] = mean(flat[c::6], flat[c+3::6])
    return bytes(out)


def join(parts, n, empty):
    """Four pictures of n pixels (NW, NE, SW, SE) as one."""
    blank = empty*(n*n)
    a, b, c, d = (p or blank for p in parts)
    w = 3*n
    return b"".join(p[i:i+w]+q[i:i+w] for p, q in ((a, b), (c, d)) for i in range(0, w*n, w))


def unpacked(data):
    """RGB of a 256-pixel DXT1 picture."""
    out, memo = [], {}
    for row in range(64):
        lines = ([], [], [], [])
        for at in range(row*512, row*512+512, 8):
            a, b = unpack_from("<2H", data, at)
            for k in range(4):
                key = a, b, data[at+4+k]
                if key not in memo:
                    p = palette(a, b)
                    memo[key] = bytes(c for s in (0, 2, 4, 6) for c in p[key[2] >> s & 3])
                lines[k].append(memo[key])
        out += [b"".join(q) for q in lines]
    return b"".join(out)


def write(z, x, y, rgb):
    (FOLDER/f"{z}_{x}_{y}.png").write_bytes(png(rgb))


def start():
    """Every process reads the changed pictures once."""
    global _new
    _new = {**corrected(), **latest.tiles()}


def part(job):
    """Draw the tiles of one 4000-unit part. Returns it at 128 pixels."""
    px, py, wanted = job
    base = {(t % 96, t//96): _new.get(t, data) for t, data in index(game.ROOT).execute("select t.tile,r.payload from radar_tile t join radar_raster r on r.digest=t.digest where t.tile/96 between ? and ? and t.tile%96 between ? and ?", (py*8, py*8+7, px*8, px*8+7))}

    def make(z, x, y):
        if z == 0:
            rgb = unpacked(base[x, y])
            if wanted is None or y*96+x in wanted:
                write(0, x, y, rgb)
            return half(rgb, 256)
        rgb = join([make(z-1, 2*x+a, 2*y+b) for b in (0, 1) for a in (0, 1)], 128, EMPTY)
        if wanted is None or any(t % 96 >> z == x and t//96 >> z == y for t in wanted):
            write(z, x, y, rgb)
        return half(rgb, 256)
    return px, py, make(3, px, py)


def build(report=print, workers=12):
    """Cuts what changed since the last time."""
    whole = sha1(pickle.dumps((VERSION, sorted(corrected().items())))).hexdigest()
    now = {str(t): sha1(p).hexdigest() for t, p in latest.tiles().items()}
    state = game.STORE/"tiles.json"
    old = json.loads(state.read_text()) if state.exists() else {}
    if old.get("whole") == whole:
        was = old["latest"]
        wanted = {int(t) for t in {**was, **now} if was.get(t) != now.get(t)}
        if not wanted:
            return
    else:
        wanted = None
    FOLDER.mkdir(parents=True, exist_ok=True)
    report("cutting the map into zoom tiles")
    with Pool(workers, start) as pool:  # a part with nothing new still gives its small picture for the coarse levels
        got = {(x, y): p for x, y, p in pool.imap_unordered(part, [(x, y, wanted) for x in range(12) for y in range(12)])}
    for z in (4, 5):
        up = {}
        for x in range(96 >> z):
            for y in range(96 >> z):
                rgb = join([got.get((2*x+a, 2*y+b)) for b in (0, 1) for a in (0, 1)], 128, EMPTY)
                write(z, x, y, rgb)
                up[x, y] = half(rgb, 256)
        got = up
    state.write_text(json.dumps(dict(whole=whole, latest=now)))


if __name__ == "__main__":
    build()
