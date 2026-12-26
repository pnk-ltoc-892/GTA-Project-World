"""Lamps, signals, signs, pedestrian paths, path point placement and collision. Writes function_stats.json."""
from collections import Counter, defaultdict
from math import dist, floor, hypot
from struct import iter_unpack, unpack_from
import random

from classes import kind, tally
from common import ROOT, World, cached, fmt, index, network, place, quantiles as Q, save
from profiles import profiles

rows = [r for r in profiles() if "width" in r and r["type"] != "off surface"]
out = {}
grid = defaultdict(list)
for r in rows:
    grid[floor(r["x"]/40), floor(r["y"]/40)].append(r)


def nearest(x, y, z=None):
    best = None
    i, j = floor(x/40), floor(y/40)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for r in grid.get((i+a, j+b), ()):
                if z is not None and abs(r["z"]-z) > 6:
                    continue
                t, s = (x-r["x"])*r["dy"]-(y-r["y"])*r["dx"], (x-r["x"])*r["dx"]+(y-r["y"])*r["dy"]
                if abs(s) <= r["length"]/2+6 and (best is None or abs(t) < abs(best[0])):
                    best = (t, r)
    return best


# Path points
nodes, links = network()
for t in ("street", "road", "highway", "track"):
    s = [r for r in rows if r["type"] == t]
    mid = [(r["R"]["edge"]-r["L"]["edge"])/2 for r in s if r["width"] < 45]
    out[f"path_{t}"] = dict(spacing=Q([r["length"] for r in s]), point_off_centre=Q(mid), lane_width=Q([r["width"]/sum(r["lanes"]) for r in s if r["lanes"] and sum(r["lanes"]) and r["width"] < 45]),
                            flags=Counter(hex(nodes[r["i"][0]][4] & 0xfffff0) for r in s).most_common(5))
    print(t, out[f"path_{t}"])
high = [nodes[r["i"][0]][3]/2+nodes[r["i"][1]][3]/2-r["z"] for r in rows]
out["path_height_above_surface"] = Q(high)
print("path height above surface", out["path_height_above_surface"])

# Objects beside roads
db = index(ROOT)
things = {"lamp": "%lamp%", "signal": "%traffic%", "sign": "%sign%", "barrier": "%barrier%"}
for name, like in things.items():
    got = db.execute("""select lower(i.name),p.x,p.y,p.z,p.mesh_bounds from placement p join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id
        where p.is_lod=0 and p.interior in (0,13) and lower(i.name) like ? and lower(i.name) not like '%neon%'""", (like,)).fetchall()
    off, types, spots = [], Counter(), defaultdict(list)
    models = defaultdict(Counter)
    for m, x, y, z, _ in got:
        n = nearest(x, y)
        if n:
            t, r = n
            edge = r["R" if t > 0 else "L"]["edge"]
            off.append(abs(t)-edge)
            types[r["type"]] += 1
            models[r["type"]][m] += 1
            spots[m, r["type"]].append((x, y))
    space = defaultdict(list)
    for (m, t), ps in spots.items():
        cells = defaultdict(list)
        for p in ps:
            cells[floor(p[0]/80), floor(p[1]/80)].append(p)
        for p in ps:
            d = [dist(p, q) for a in (-1, 0, 1) for b in (-1, 0, 1) for q in cells.get((floor(p[0]/80)+a, floor(p[1]/80)+b), ()) if q != p]
            if d:
                space[t].append(min(d))
    out[name] = dict(count=len(got), near_road=len(off), from_edge=Q(off), by_road=types, nearest_same={t: Q(v, (.25, .5, .75)) for t, v in space.items()}, models={t: c.most_common(6) for t, c in models.items()})
    print(name, out[name])
km = Counter()
for r in rows:
    km[r["type"]] += r["length"]/1000
print("lamps per km", {t: round(out["lamp"]["by_road"][t]/km[t], 1) for t in km})

# Pedestrian points beside roads
off, near = [], Counter()
peds = [v for v in nodes.values() if v[0] == "ped"]
rng = random.Random(1)
for v in rng.sample(peds, 25000):
    n = nearest(*v[1:4])
    if n:
        off.append(abs(n[0])-n[1]["R" if n[0] > 0 else "L"]["edge"])
        near[n[1]["type"]] += 1
out["pedestrian"] = dict(from_edge=Q(off), by_road=near, share_near_road=round(len(off)/25000, 2))
print("ped", out["pedestrian"])
with_ped = Counter()
cells = {(floor(v[1]/20), floor(v[2]/20)) for v in peds}
for r in rows:
    with_ped[r["type"]] += r["length"]/1000*any((floor(r["x"]/20)+a, floor(r["y"]/20)+b) in cells for a in (-1, 0, 1) for b in (-1, 0, 1))
out["roads_with_pedestrian_path"] = {t: round(with_ped[t]/km[t], 2) for t in km}
print("share of road with ped path", out["roads_with_pedestrian_path"])

# Collision under the road: height and surface material
records, _, _ = cached("sections.pickle", None)
votes = tally(records)
rng = random.Random(2)
picks = rng.sample(rows, 400)
db = index(ROOT)
gap, material, density = [], defaultdict(Counter), []
for r in picks:
    x, y, z = r["x"], r["y"], r["z"]
    for path, off_, size, rec, name, px, py, pz, a, b, c, d, fl in db.execute("""select a.path,a.byte_offset,a.stored_bytes,c.record_offset,c.name,p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags from placement_spatial s
            join placement p on p.id=s.id join model_binding b on b.id=p.binding_id join collider c on c.id=b.col_id join asset a on a.id=c.asset_id
            where p.is_lod=0 and p.interior in (0,13) and s.minx<=? and s.maxx>=? and s.miny<=? and s.maxy>=? and p.category in ('road','bridge','terrain') and c.embedded=0""", (x, x, y, y)).fetchall():
        with open(ROOT/path, "rb") as h:
            h.seek(off_ or 0)
            raw = h.read(size)
        head = {b"COL2": 108, b"COL3": 120}.get(raw[rec:rec+4])
        if not head:
            continue
        count = unpack_from("<H", raw, rec+76)[0]
        v0, f0 = (rec+4+q for q in unpack_from("<2I", raw, rec+96))
        quat = fmt.instance_rotation((a, b, c, d), fl or 0)
        memo = {}

        def pt(q):
            if q not in memo:
                memo[q] = tuple(fmt.transform([w/128 for w in unpack_from("<3h", raw, v0+6*q)], (px, py, pz), quat))
            return memo[q]
        for i, j, k, m, _ in iter_unpack("<3H2B", raw[f0:f0+8*count]):
            p, q, s = pt(i), pt(j), pt(k)
            e = (q[0]-p[0])*(s[1]-p[1])-(q[1]-p[1])*(s[0]-p[0])
            if abs(e) < 1e-6:
                continue
            u = ((x-p[0])*(s[1]-p[1])-(y-p[1])*(s[0]-p[0]))/e
            w = ((q[0]-p[0])*(y-p[1])-(q[1]-p[1])*(x-p[0]))/e
            if u >= 0 and w >= 0 and u+w <= 1:
                cz = p[2]+u*(q[2]-p[2])+w*(s[2]-p[2])
                if abs(cz-z) < 1.5:
                    gap.append(cz-z)
                    material[r["type"]][m] += 1
out["collision"] = dict(places=len(picks), hits=len(gap), height_difference=Q(gap), material={t: c.most_common(5) for t, c in material.items()})
print("collision", out["collision"])

# GPS file
raw = (ROOT/"game/data/pecore_gps_graph.pegg").read_bytes()
print("GPS", len(raw), raw[:64].hex(" ", 4), unpack_from("<16I", raw))
save("function_stats.json", out)
