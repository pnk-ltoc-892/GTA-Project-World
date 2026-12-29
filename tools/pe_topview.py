"""Pictures straight from above, in plain Python: ground and models with small textures. Used to compare a plan with the real place it copies."""
from functools import lru_cache
from math import ceil, floor
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
from pe_region_surfaces import index  # noqa: E402
from pe_simple_png import png  # noqa: E402


@lru_cache(None)
def book(stem):
    from models import textures
    row = index(ROOT).execute("select id from asset where stem=? and member like '%.txd' order by priority desc", (stem.lower(),)).fetchone()
    return dict(textures(row[0])) if row else {}


class View:
    """A picture of a box of the world. Faces: three points, three uv, texture, dictionary, three colours."""
    def __init__(self, box, scale=4, back=(70, 74, 80)):
        self.box, self.scale = box, scale
        self.w, self.h = ceil((box[2]-box[0])*scale), ceil((box[3]-box[1])*scale)
        self.rows, self.depth = [bytearray(bytes(back)*self.w) for _ in range(self.h)], [[-1e9]*self.w for _ in range(self.h)]

    def face(self, pts, uv, texture, stem, shade=((128, 128, 128),)*3, flat=None, twosided=True):
        k = self.scale
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = [((p[0]-self.box[0])*k, (self.box[3]-p[1])*k, p[2]) for p in pts]
        d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
        if abs(d) < 1e-6:
            return
        x0, x1 = max(0, floor(min(ax, bx, cx))), min(self.w-1, ceil(max(ax, bx, cx)))
        y0, y1 = max(0, floor(min(ay, by, cy))), min(self.h-1, ceil(max(ay, by, cy)))
        if x0 > x1 or y0 > y1:
            return
        tex = None if flat else book(stem).get(texture)
        ua, va, ub, vb = (by-cy)/d, (cy-ay)/d, (cx-bx)/d, (ax-cx)/d
        for y in range(y0, y1+1):
            row, deep = self.rows[y], self.depth[y]
            for x in range(x0, x1+1):
                px, py = x+.5-cx, y+.5-cy
                u, v = ua*px+ub*py, va*px+vb*py
                if u < 0 or v < 0 or u+v > 1:
                    continue
                w = 1-u-v
                z = u*az+v*bz+w*cz
                if z < deep[x]:
                    continue
                if tex:
                    tw, th, data = tex
                    c = data[int((u*uv[0][1]+v*uv[1][1]+w*uv[2][1])*th) % th*tw+int((u*uv[0][0]+v*uv[1][0]+w*uv[2][0])*tw) % tw]
                    if c is None or not any(c):
                        continue
                else:
                    c = flat or (150, 90, 150)
                deep[x] = z
                for n in range(3):
                    s = u*shade[0][n]+v*shade[1][n]+w*shade[2][n]
                    row[3*x+n] = min(255, int(c[n]*(.45+.55*min(1.6, s/110))))

    def line(self, a, b, color=(255, 230, 60), wide=1):
        k = self.scale
        n = max(1, int(max(abs(b[0]-a[0]), abs(b[1]-a[1]))*k))
        for i in range(n+1):
            x, y = int((a[0]+(b[0]-a[0])*i/n-self.box[0])*k), int((self.box[3]-a[1]-(b[1]-a[1])*i/n)*k)
            for dx in range(wide):
                for dy in range(wide):
                    if 0 <= x+dx < self.w and 0 <= y+dy < self.h:
                        self.rows[y+dy][3*(x+dx):3*(x+dx)+3] = bytes(color)

    def save(self, path):
        png(str(path), self.rows)


def beside(views, gap=8):
    """Several pictures in one, side by side: the finished pixel rows."""
    h = max(v.h for v in views)
    out = [bytearray() for _ in range(h)]
    for n, v in enumerate(views):
        for y in range(h):
            out[y] += (v.rows[y] if y < v.h else bytes(3*v.w))+(bytes((255, 255, 255))*gap if n < len(views)-1 else b"")
    return out
