"""A picture of the chosen surfaces of every city, to check them by eye: swatches.py [city ...]. Writes data/city-rules/swatches-<n>.png and prints what is where."""
import json
import pickle
import sys

from base import OUT, ROOT, load
from pe_region_surfaces import index
from pe_simple_png import png

S = 72


def tile(texture, book):
    from models import textures
    for (asset,) in index(ROOT).execute("select id from asset where stem=? and member like '%.txd' order by priority desc", (book,)):
        hit = textures(asset).get(texture)
        if hit:
            w, h, px = hit
            return [[(px[(y*h//S)*w+x*w//S] or (255, 0, 255))[:3] for x in range(S)] for y in range(S)]
    return None


if __name__ == "__main__":
    book = json.loads((ROOT/"config/neighbourhood_styles.json").read_text("utf-8"))
    done = load("surfaces.json")
    n, rows, text = 0, [], []
    for city in sys.argv[1:] or sorted(done):
        cells = [(k[:4], r["texture"], r["book"]) for k in ("highway", "street", "road", "track", "pavement", "crossing") for r in done[city]["roads"].get(k, [])[:1]]
        have = {f[2]: f[3] for f in pickle.loads((ROOT/f"analysis/neighbourhoods/{city}.pickle").read_bytes())["ground"]}
        for k, s in book["plots"].items():
            if k.startswith(city+"/"):
                for part in ("lawn", "path", "drive"):
                    t = s[part][0] if part == "lawn" else s[part]
                    if t and (t not in [c[1] for c in cells]):
                        cells.append((part, t, have.get(t)))
        for i in range(0, len(cells), 14):
            line = [tile(t, b) if b else None for _, t, b in cells[i:i+14]]
            text.append(f"{len(text)}: {city}: "+", ".join(f"{k} {t}{'' if got else ' (?)'}" for (k, t, _), got in zip(cells[i:i+14], line)))
            for y in range(S+6):
                rows.append(b"".join(bytes(c[y][x] if c and y < S and x < S else (30, 30, 30)) for c in line+[None]*(14-len(line)) for x in range(S+4)))
    for a in range(0, len(rows), 12*(S+6)):
        png(OUT/f"swatches-{n}.png", rows[a:a+12*(S+6)])
        n += 1
    print("\n".join(text), n, "pictures")
