"""Keep our own wetland plants away from roads: pe_wetland_clear.py <region> [<more areas>]   (reports only)

The wetland (pe_wetland.py) was planted before the roads: hundreds of plants are merged in each model "wl...", and single
large trees stand between them. No check of whole objects can see a plant inside such a model. cleared() takes away every plant
that breaks the rules of config/object_rules.json and moves the single trees aside; pe_road_cut.py calls it when it
writes a region's roads, so the plants go in the same release.
"""
from collections import Counter, defaultdict
from math import cos, floor, hypot, pi, sin
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
from pe_clear_zones import Zones, built  # noqa: E402

TAG = "wl"  # names of the merged plant models
SINGLE = ("swamptrees1", "swamptrees29", "swamptrees51")
FOOT, CROWN = 27.5, 21.  # a single tree's foot below its middle; how far its crown reaches
TALL = 12.  # a plant above this is a tree for the rules, a lower one a bush


def zones_of(areas):
    rows, spots, stars = [], [], []
    for a in areas:
        r, s, t = built(a)
        rows, spots, stars = rows+r, spots+s, stars+t
    return Zones(rows, spots, stars)


def box_of(zones, more=60.):
    rows = [r for v in zones.rows.values() for r in v]
    return min(r[2] for r in rows)-more, min(r[3] for r in rows)-more, max(r[2] for r in rows)+more, max(r[3] for r in rows)+more


def plants(mesh):
    """Whole plants of a merged model: [(face numbers, x, y, foot, height, reach)]."""
    points, faces, link = list(mesh.vertices()), mesh.faces(), {}
    def root(v):
        while link.setdefault(v, v) != v:
            link[v] = link[link[v]]
            v = link[v]
        return v
    name = [tuple(round(v, 2) for v in p) for p in points]
    for tri, *_ in faces:
        if len(set(tri)) == 3:
            a = root(name[tri[0]])
            for i in tri[1:]:
                link[root(name[i])] = a
    groups = defaultdict(list)
    for k, (tri, *_) in enumerate(faces):
        if len(set(tri)) == 3:  # the others are hidden already
            groups[root(name[tri[0]])].append(k)
    out = []
    for rows in groups.values():
        spots = [points[i] for k in rows for i in faces[k][0]]
        low, high = [min(p[a] for p in spots) for a in (0, 1, 2)], [max(p[a] for p in spots) for a in (0, 1, 2)]
        out.append((rows, (low[0]+high[0])/2, (low[1]+high[1])/2, low[2], high[2]-low[2], max(high[0]-low[0], high[1]-low[1])/2))
    return out


def breaks(zones, x, y, z, tall, wide):
    return zones.why(x, y, z, "tree" if tall > TALL else "bush", min(wide, 8.), tall)


def thinned(raw, origin, zones):
    """(the model without the plants that stand too close, how many went); the model keeps its size and layout."""
    from pe_original_trim import Mesh
    mesh = Mesh(bytearray(raw))
    gone, count = set(), 0
    for rows, x, y, z, tall, wide in plants(mesh):
        if breaks(zones, x+origin[0], y+origin[1], z+origin[2], tall, wide):
            gone |= set(rows)
            count += 1
    if gone:
        mesh.hide(gone)
    return bytes(mesh.raw), count


def aside(x, y, z, zones, ground, taken):
    """The nearest place for a single tree that keeps the rules, on dry or shallow ground."""
    for far in range(8, 200, 8):
        for k in range(16):
            a, b = x+far*cos(k*pi/8), y+far*sin(k*pi/8)
            h = ground(a, b)
            if h is not None and .3 < h and abs(h-z) < 6 and not breaks(zones, a, b, h, 55., CROWN) and all(hypot(a-p, b-q) > 34 for p, q in taken):
                return a, b, h
    return None


def cleared(parent, zones, ground):
    """(models with fewer plants {name: dict(dff, lod_dff)}, changed placement lists {path: bytes}, counts)."""
    from pe_tile_release import installed_tiles, members
    x0, y0, x1, y1 = box_of(zones, 200.)
    models, lists, counts, archives = {}, {}, Counter(), {}
    for name, tile in installed_tiles(parent, (x0, y0, x1, y1)).items():
        if not name.startswith(TAG) or "archive" not in tile:
            continue
        if tile["archive"] not in archives:
            archives[tile["archive"]] = members(parent.payloads[tile["archive"]])
        files = archives[tile["archive"]]
        near, count = thinned(files[name+".dff"], tile["origin"], zones)
        if count:
            models[name] = dict(dff=near, lod_dff=thinned(files[tile["lod"]+".dff"], tile["origin"], zones)[0])
            counts["plants"] += count
    for path in parent.manifest["coverage"]["regions"]["files"]:
        if not path.endswith(".ipl") or b"swamptrees" not in parent.payloads[path]:
            continue
        rows = parent.payloads[path].decode("ascii").split("\r\n")
        parts = {k: [v.strip() for v in r.split(",")] for k, r in enumerate(rows) if r.count(",") >= 10}
        trees = [k for k, p in parts.items() if p[1] in SINGLE and x0 < float(p[3]) < x1 and y0 < float(p[4]) < y1]
        taken = [(float(parts[k][3]), float(parts[k][4])) for k in trees]
        order = sorted(parts)  # a row names its distant copy by its place among the rows
        for k in trees:
            p = parts[k]
            x, y, z = map(float, p[3:6])
            if not breaks(zones, x, y, z-FOOT, 55., CROWN):
                continue
            spot = aside(x, y, z-FOOT, zones, ground, taken)
            if spot is None:
                counts["single trees without a free place"] += 1
                continue
            taken.append(spot[:2])
            counts["single trees moved"] += 1
            for m in (k, order[int(p[10])] if int(p[10]) >= 0 else None):
                if m is not None:
                    parts[m][3:6] = [f"{v:.6f}" for v in (spot[0], spot[1], spot[2]+FOOT-1.2)]
                    rows[m] = ", ".join(parts[m])
        new = "\r\n".join(rows).encode("ascii")
        if new != parent.payloads[path]:
            lists[path] = new
    return models, lists, counts


def main(areas):
    from pe_tile_release import parent_of
    zones = zones_of(areas)
    models, lists, counts = cleared(parent_of(ROOT)[1], zones, lambda x, y: 1.)
    print("+".join(areas), "wetland plants too close to roads:", counts["plants"], "in", len(models), "models; single trees too close:", sum(v for k, v in counts.items() if k != "plants"))
    return not counts


if __name__ == "__main__":
    raise SystemExit(0 if main(sys.argv[1:]) else 1)
