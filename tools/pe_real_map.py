"""The Real-map: the map as we really built it, kept beside the pause map.

The pause map is only a reference. Where a region is built differently, its shapes are drawn here, on a copy of the pause map.
Everything else stays as on the pause map. The viewer shows it as "Real-map".

pe_real_map.py              rebuild analysis/real_map/tiles.pickle from all saved shapes
pe_real_map.py check        say whether it is up to date

Each region saves its shapes in analysis/real_map/shapes/<number>-<region>.json, drawn in the order of the file names:
  [{"kind": "light green", "area": [[x, y], ...]}, {"kind": "road", "line": [[x, y], ...], "width": 14}, ...]
First cover what the pause map shows and wasn't built, then draw what was. This never touches the game.
"""
from collections import defaultdict
from hashlib import sha1
from math import ceil, floor, hypot
from pathlib import Path
import json
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
from pe_map_correct import encode  # noqa: E402

FOLDER = ROOT/"analysis/real_map"
COLOURS = {'building': (255, 255, 255), 'paving': (152, 152, 152), 'dark green': (49, 101, 41), 'swamp': (0, 57, 8), 'light green': (123, 138, 57), 'brown': (115, 97, 82), 'water': (115, 134, 173), 'sand': (222, 190, 99), 'road': (0, 0, 0), 'rail': (74, 8, 8), 'under': (99, 105, 99), 'snow': (220, 232, 231)}
PX = 256/500


def outline(shape):
    """A shape's polygons in map pixels; a line becomes one box for each piece and a small square at each bend."""
    flat = lambda p: ((p[0]+24000)*PX, (24000-p[1])*PX)
    if "area" in shape:
        return [[flat(p) for p in shape["area"]]]
    points, r, out = [flat(p) for p in shape["line"]], max(.5, shape["width"]*PX/2), []
    for a, b in zip(points, points[1:]):
        d = hypot(b[0]-a[0], b[1]-a[1])
        if d:
            x, y = (a[1]-b[1])/d*r, (b[0]-a[0])/d*r
            out.append([(a[0]+x, a[1]+y), (b[0]+x, b[1]+y), (b[0]-x, b[1]-y), (a[0]-x, a[1]-y)])
    k = r*.7071
    return out+[[(x-k, y-k), (x+k, y-k), (x+k, y+k), (x-k, y+k)] for x, y in points[1:-1]]


def spans(ring):
    """(row, first pixel, end pixel) covered by a polygon; a pixel counts when its middle is inside."""
    for v in range(ceil(min(p[1] for p in ring)-.5), ceil(max(p[1] for p in ring)-.5)):
        y, cuts = v+.5, []
        for a, b in zip(ring, ring[1:]+ring[:1]):
            if (a[1] > y) != (b[1] > y):
                cuts.append(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]))
        cuts.sort()
        for a, b in zip(cuts[::2], cuts[1::2]):
            if ceil(b-.5) > ceil(a-.5):
                yield v, ceil(a-.5), ceil(b-.5)


def paint(shapes):
    """{tile: {(x, y): colour}} of everything the shapes cover; later shapes win."""
    out = defaultdict(dict)
    for shape in shapes:
        colour = COLOURS[shape["kind"]]
        for ring in outline(shape):
            for v, a, b in spans(ring):
                for u in range(a, b):
                    if 0 <= u < 96*256 and 0 <= v < 96*256:
                        out[(v >> 8)*96+(u >> 8)][u & 255, v & 255] = colour
    return out


def redrawn(rows, data, painted):
    """A map image with some pixels painted. Blocks of 4x4 that nothing touches keep their exact bytes."""
    out = bytearray(data)
    for x, y in {(u >> 2, v >> 2) for u, v in painted}:
        block = [painted.get((4*x+i, 4*y+j), rows[4*y+j][4*x+i]) for j in range(4) for i in range(4)]
        at = 8*(64*y+x)
        out[at:at+8] = encode(block)
    return bytes(out)


def saved():
    return [(f.stem, json.loads(f.read_text(encoding="utf-8"))) for f in sorted((FOLDER/"shapes").glob("*.json"))]


def key():
    """Changes whenever the pause map or a region's shapes change."""
    from mapcrop import corrected
    return sha1(pickle.dumps((sorted(corrected().items()), saved(), sorted(COLOURS.items())))).hexdigest()


def tiles():
    """{tile: picture} where the Real-map differs from the pause map."""
    file = FOLDER/"tiles.pickle"
    return pickle.loads(file.read_bytes())["tiles"] if file.exists() else {}


def build():
    import mapcrop
    raster, number = mapcrop.store()
    regions = saved()
    new = {t: redrawn(mapcrop.tile(t % 96, t//96), raster[number[t]], p) for t, p in paint(s for _, r in regions for s in r).items()}
    new = {t: d for t, d in new.items() if d != raster[number[t]]}
    (FOLDER/"shapes").mkdir(parents=True, exist_ok=True)
    (FOLDER/"tiles.pickle").write_bytes(pickle.dumps(dict(key=key(), tiles=new)))
    return regions, new


def main():
    file = FOLDER/"tiles.pickle"
    if sys.argv[1:] == ["check"]:
        fresh = file.exists() and pickle.loads(file.read_bytes())["key"] == key()
        raise SystemExit(print("up to date" if fresh else "out of date: run pe_real_map.py") or not fresh)
    regions, new = build()
    print(len(regions), "regions with their own shapes,", len(new), "map images differ from the pause map")


if __name__ == "__main__":
    main()
