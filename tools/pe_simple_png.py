"""Write an RGB PNG from rows of bytes, without external libraries."""
from pathlib import Path
from struct import pack
import zlib


def png(path, rows):
    def chunk(tag, data):
        return pack(">I", len(data))+tag+data+pack(">I", zlib.crc32(tag+data))
    head = pack(">2I5B", len(rows[0])//3, len(rows), 8, 2, 0, 0, 0)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", head)
                           +chunk(b"IDAT", zlib.compress(b"".join(b"\0"+bytes(r) for r in rows), 6))+chunk(b"IEND", b""))


class Canvas:
    """A small map canvas in world coordinates."""
    def __init__(self, box, scale):
        self.x, self.y, self.u, self.v = box
        self.scale = scale
        self.w, self.h = round((self.u-self.x)/scale), round((self.v-self.y)/scale)
        self.rows = [bytearray(3*self.w) for _ in range(self.h)]

    def world(self, q, r):
        return self.x+(q+.5)*self.scale, self.v-(r+.5)*self.scale

    def put(self, q, r, color):
        if 0 <= q < self.w and 0 <= r < self.h:
            self.rows[r][3*q:3*q+3] = bytes(color)

    def dot(self, x, y, color, size=1):
        q, r = int((x-self.x)/self.scale), int((self.v-y)/self.scale)
        for a in range(-size+1, size):
            for b in range(-size+1, size):
                self.put(q+a, r+b, color)

    def line(self, a, b, color, size=1):
        n = max(1, int(max(abs(b[0]-a[0]), abs(b[1]-a[1]))/self.scale)+1)
        for k in range(n+1):
            self.dot(a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n, color, size)

    def save(self, path):
        png(path, self.rows)
