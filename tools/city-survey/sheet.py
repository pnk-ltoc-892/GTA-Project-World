"""Put model pictures on one sheet: sheet.py <out.png> <columns> id id ..."""
import struct
import sys
import zlib

from city import DATA
from pe_simple_png import png


def read(path):
    data, at, body = path.read_bytes(), 8, b""
    while at < len(data):
        n, tag = struct.unpack_from(">I4s", data, at)
        if tag == b"IHDR":
            w, h = struct.unpack_from(">2I", data, at+8)
        elif tag == b"IDAT":
            body += data[at+8:at+8+n]
        at += n+12
    raw = zlib.decompress(body)
    return w, h, [raw[r*(3*w+1)+1:(r+1)*(3*w+1)] for r in range(h)]


def sheet(out, columns, ids):
    rows = []
    for k in range(0, len(ids), columns):
        line = [read(DATA/f"models/{m}.png")[2] for m in ids[k:k+columns]]
        line += [[b"\xff"*(168*3)]*126]*(columns-len(line))
        rows += [b"\0\0\0".join(r) for r in zip(*line)]
        rows.append(b"\0"*len(rows[0]))
    png(out, rows)


if __name__ == "__main__":
    sheet(sys.argv[1], int(sys.argv[2]), sys.argv[3:])
