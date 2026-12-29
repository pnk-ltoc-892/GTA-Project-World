"""Zoom tiles for the map viewer's backgrounds: the pause map and the installed game seen from above.

A tile of level z covers 500 * 2**z units, counted from the map's north-west corner (-24000, 24000).
"""
from hashlib import sha1
from multiprocessing import Pool
from struct import pack, unpack_from
from zlib import compress, crc32
import json
import pickle

import pe_map_game as game
import pe_plan_map as plan
import pe_real_map as real
from mapcrop import corrected
from pe_region_surfaces import index
from pe_world_radar import palette

FOLDER, N = game.STORE/"tiles", 256
VERSION = 1
EMPTY = {"map": b"\x5a\x6e\x82", "old": b"\x5a\x6e\x82", "real": b"\x5a\x6e\x82", "plan": b"\x5a\x6e\x82", "game": b"\x34\x5c\x86"}  # open sea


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


def write(layer, z, x, y, rgb):
    (FOLDER/layer/f"{z}_{x}_{y}.png").write_bytes(png(rgb))


def part(job):
    """Draw the tiles of one 4000-unit part. Returns it at 128 pixels."""
    layer, px, py, wanted = job
    empty, base = EMPTY[layer], {}
    if layer != "game":
        new = {} if layer == "old" else corrected()
        if layer == "real":
            new = {**new, **real.tiles()}
        if layer == "plan":  # what stands and what is planned
            new = {**new, **real.tiles(), **plan.tiles()}
        for t, data in index(game.ROOT).execute("select t.tile,r.payload from radar_tile t join radar_raster r on r.digest=t.digest where t.tile/96 between ? and ? and t.tile%96 between ? and ?", (py*8, py*8+7, px*8, px*8+7)):
            base[t % 96, t//96] = new.get(t, data)

    def make(z, x, y):
        if z == 0:
            if layer != "game":
                rgb = unpacked(base[x, y])
                write(layer, 0, x, y, rgb)
                return half(rgb, 256)
            t = game.tile_of(x-48, 47-y)  # already 128 pixels; black is where nothing is placed
            return t and b"".join(c if c != b"\0\0\0" else empty for i in range(0, 3*128*128, 3) for c in (t[0][i:i+3],))
        parts = [make(z-1, 2*x+a, 2*y+b) for b in (0, 1) for a in (0, 1)]
        if not any(parts):
            return None
        rgb = join(parts, 128, empty)
        if wanted is None or any(a >> z == x and b >> z == y for a, b in wanted):
            write(layer, z, x, y, rgb)
        return half(rgb, 256)
    return px, py, make(3, px, py)


def build(report=print, workers=12):
    db = index(game.ROOT)
    keys = {"map": sha1(repr((VERSION, db.execute("select tile,digest from radar_tile order by tile").fetchall())).encode()).hexdigest()}
    if new := corrected():
        keys = {"map": sha1(keys["map"].encode()+pickle.dumps(sorted(new.items()))).hexdigest(), "old": keys["map"]}
    if not (real.FOLDER/"tiles.pickle").exists() or pickle.loads((real.FOLDER/"tiles.pickle").read_bytes())["key"] != real.key():
        real.build()
    keys["real"] = sha1(keys["map"].encode()+pickle.dumps(sorted(real.tiles().items()))).hexdigest()
    keys["plan"] = sha1(keys["real"].encode()+pickle.dumps(sorted(plan.tiles().items()))).hexdigest()
    tiles = json.loads((game.STORE/"game.json").read_text())
    state = game.STORE/"tiles.json"
    old = json.loads(state.read_text()) if state.exists() else {}
    for layer in (*keys, "game"):
        (FOLDER/layer).mkdir(parents=True, exist_ok=True)
        if layer in keys:
            if old.get(layer) == keys[layer]:
                continue
            wanted = None
        else:
            was = old.get("game", {}) if old.get("version") == VERSION else {}
            wanted = {(int(i)+48, 47-int(j)) for k, v in tiles.items() if was.get(k) != v for i, j in [k.split("_")]}
            if not wanted:
                continue
        parts = [(layer, x, y, wanted) for x in range(12) for y in range(12)]
        report(f"cutting the {layer} background into zoom tiles")
        with Pool(workers) as pool:
            got = {(x, y): p for x, y, p in pool.imap_unordered(part, parts)}
        for z in (4, 5):
            up = {}
            for x in range(96 >> z):
                for y in range(96 >> z):
                    four = [got.get((2*x+a, 2*y+b)) for b in (0, 1) for a in (0, 1)]
                    if any(four):
                        rgb = join(four, 128, EMPTY[layer])
                        write(layer, z, x, y, rgb)
                        up[x, y] = half(rgb, 256)
            got = up
    state.write_text(json.dumps(dict(version=VERSION, **keys, game=tiles)))


if __name__ == "__main__":
    build()
