"""How finished cities look by day and night: light of the ground, light under lamps, lights built into models, colours of buildings next to
each other, signs and roof parts that belong to a building, timed objects, plants the ground grows by itself, sound and hiding zones. looks.py [city ...]

Writes data/city-rules/looks.json and data/city-rules/building_parts.json (which parts every building model carries, with their places).
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import atan2, cos, floor, hypot, pi, sin
from multiprocessing import Pool
from random import Random
from struct import unpack_from
import json
import pickle
import sys

from base import CITIES, OUT, ROOT, TOWNS, Grid, keep, kept, load, mid, places, q, save, survey, workers
from special import cover
from yards import look
from pe_region_surfaces import index

PARTS = ("roof part", "sign", "night light", "detail layer", "structure", "fence or wall", "small structure")


@lru_cache(None)
def models():
    return survey("models.json")


@lru_cache(None)
def colour(model):
    """Usual colour of a building's walls, from its largest textures."""
    m = models().get(str(model))
    if not m or not m.get("textures"):
        return None
    total, rgb = 0, [0, 0, 0]
    for name, size in m["textures"][:4]:
        hit = look(name.lower(), m["dictionary"].lower())
        if hit and "rgb" in hit:
            total += size
            rgb = [a+size*b for a, b in zip(rgb, hit["rgb"])]
    return tuple(round(v/total) for v in rgb) if total else None


def lights(models_):
    """{model name: [(colour, size of the glow, reach of the light, always on)]} for lights built into models, and other effects by type."""
    db, out, other = index(ROOT), {}, Counter()
    for m in models_:
        row = db.execute("select a.path,a.byte_offset,a.stored_bytes from model_binding b join ide i on b.ide_id=i.id join asset a on a.id=b.dff_id where i.model_id=?", (m,)).fetchone()
        if not row or row[2] > 900000:
            continue
        with (ROOT/row[0]).open("rb") as f:
            f.seek(row[1] or 0)
            d = f.read(row[2])
        i, found = d.find(b"\xf8\xf2\x53\x02"), []
        while i >= 0:
            size = unpack_from("<I", d, i+4)[0]
            if 4 <= size < 20000 and i+12+size <= len(d):
                count, at = unpack_from("<I", d, i+12)[0], i+16
                for _ in range(min(count, 200)):
                    if at+20 > len(d):
                        break
                    kind, n = unpack_from("<2I", d, at+12)
                    if kind == 0 and n >= 76 and at+20+n <= len(d):
                        r, g, b, _ = d[at+20:at+24]
                        far, reach, glow, shadow = unpack_from("<4f", d, at+24)
                        found.append(((r, g, b), round(glow, 1), round(reach, 1), d[at+40]))
                    elif n < 4000:
                        other[kind] += 1
                    at += 20+n
            i = d.find(b"\xf8\xf2\x53\x02", i+4)
        if found:
            out[m] = found
    return out, other


def one(city):
    data = pickle.loads((ROOT/f"analysis/neighbourhoods/{city}.pickle").read_bytes())["ground"]
    road, pave = (set(load("textures.json")[city][k]) for k in ("road", "pavement"))
    tone, cells = defaultdict(list), Grid(12)
    for n, f in enumerate(data):
        if n % 3:
            continue
        kind = "pavement" if f[2] in pave else cover(f[2], f[3], road)
        for p, a, b in zip(f[0], f[4], f[5]):
            tone[kind].append((sum(a[:3])/3, sum(b[:3])/3, b[0]-b[2], a[0]-a[2]))
            if kind in ("road", "pavement"):
                cells.add(p[0], p[1], (p[2], sum(b[:3])/3))
    pl = places(city)
    lamps = [p for p in pl if p["type"] == "street object" and any(w in p["name"].lower() for w in ("lamp", "streetl", "singlelight", "doublestreet"))]
    under, away = [], []
    spots = Grid(40)
    for p in lamps:
        spots.add(*p["at"], p)
    for p in lamps[:2500]:
        for d, (z, v) in cells.near(*p["at"], 12):
            if abs(z-p["pos"][2]) < 6:
                if d < 6:
                    under.append(v)
                elif all(e > 11 for e, _ in spots.near(*p["at"], 12) if e > 0):
                    away.append(v)
    light, other = lights({p["model"] for p in pl if p["type"] in ("street object", "building", "structure", "building with ground", "small structure")})
    names = {p["model"]: (p["name"].lower(), p["type"]) for p in pl}
    lamp_glow = Counter()
    for p in lamps:
        lamp_glow["with light" if p["model"] in light else "dark"] += 1
    shine = Counter()
    for p in pl:
        if p["type"] in ("building", "building with ground"):
            shine[p["model"] in light] += 1
    # colours of neighbours
    houses, dice, grid = [p for p in pl if p["type"] in ("building", "building with ground") and p["use"] in ("house", "apartments", "shop", "mid-height building", "low building", "small building")], Random(4), Grid(60)
    houses = [(p, c) for p in houses if (c := colour(p["model"]))]
    for h in houses:
        grid.add(*h[0]["at"], h)
    gap = lambda a, b: sum((x-y)**2 for x, y in zip(a, b))**.5
    next_door, same, town, by = [], [], [], defaultdict(list)
    for p, c in houses:
        by[p["district"]].append((p, c))
    for p, c in houses:
        near = [(d, w) for d, w in grid.near(*p["at"], 45) if w[0] is not p]
        if near:
            d, (o, e) = min(near, key=lambda t: t[0])
            same.append(o["model"] == p["model"])
            if o["model"] != p["model"]:
                next_door.append(gap(c, e))
                town.append(gap(c, dice.choice(by[p["district"]])[1]))
    # parts that belong to a building
    copies, parts = Counter(), defaultdict(list)
    where = {p["id"]: p for p in pl}
    for p in pl:
        if p["type"] in ("building", "building with ground"):
            copies[p["model"]] += 1
        if p.get("part_of") in where and p["type"] in PARTS:
            h = where[p["part_of"]]
            t = 2*atan2(h["quat"][2], h["quat"][3])
            u = 2*atan2(p["quat"][2], p["quat"][3])
            dx, dy = p["pos"][0]-h["pos"][0], p["pos"][1]-h["pos"][1]
            parts[h["model"]].append((p["model"], p["name"].lower(), p["type"], round(dx*cos(t)+dy*sin(t), 1), round(-dx*sin(t)+dy*cos(t), 1), round(p["pos"][2]-h["pos"][2], 1), round((u-t) % (2*pi), 2)))
    kinds = Counter(k[2] for v in parts.values() for k in v)
    owners = Counter(p["part_of"] for p in pl if p.get("part_of") in where and p["type"] in PARTS)
    n = sum(copies.values())
    return city, dict(ground={k: dict(day=mid([v[0] for v in r]), night=mid([v[1] for v in r]), night_range=q([v[1] for v in r], (.1, .9), 0), warm_night=mid([v[2] for v in r]), warm_day=mid([v[3] for v in r]), points=len(r)) for k, r in tone.items() if len(r) > 200},
                      under_lamps=dict(near=mid(under), between=mid(away), lamps=len(lamps)), lamps=dict(lamp_glow), buildings_with_lights=round(shine[True]/max(1, sum(shine.values())), 2), effects=dict(other),
                      neighbours=dict(pairs=len(same), same_model=round(sum(same)/max(1, len(same)), 2), colour_gap=q(next_door, (.25, .5, .75), 0), colour_gap_in_district=q(town, (.25, .5, .75), 0)),
                      parts=dict(buildings=n, with_parts=round(len(owners)/max(1, n), 2), kinds=dict(kinds))), {m: dict(copies=copies[m], parts=v) for m, v in parts.items()}, {names[m][0]: v for m, v in light.items() if names[m][1] == "street object"}


def rest():
    """Timed objects, ground plants, sounds, hiding boxes, doors and garages of the whole map."""
    db, hours = index(ROOT), Counter()
    for (raw,) in db.execute("select raw from ide where section='tobj'"):
        v = [t.strip() for t in raw.split(",")]
        if len(v) >= 7:
            hours[f"{v[-2]}-{v[-1]}"] += 1
    grown = defaultdict(list)
    for line in (ROOT/"game/data/procobj.dat").read_text("latin1").splitlines():
        v = line.split("#")[0].split(";")[0].split()
        if len(v) > 4:
            grown[v[0].lower()].append([v[1].lower(), float(v[2])])
    names = [l.split()[0].lower() for l in (ROOT/"game/data/surfinfo.dat").read_text("latin1").splitlines() if l.strip() and l[0] not in "#;"]
    blades = Counter(l.split()[0].lower() for l in (ROOT/"game/data/plants.dat").read_text("latin1").splitlines() if l.strip() and l[0] not in "#;")
    boxes, cities = defaultdict(list), Grid(400)
    for c in CITIES+TOWNS:
        for p in places(c)[::12]:
            cities.add(*p["at"], c)
    def owner(x, y):
        hit = min(cities.near(x, y, 400), default=None, key=lambda t: t[0])
        return hit[1] if hit else "elsewhere"
    count = defaultdict(Counter)
    for (path, member) in db.execute("select path,member from asset where kind='.ipl' and member is null"):
        on = None
        for l in (ROOT/path).read_text("latin1").splitlines():
            l = l.split("#")[0].strip()
            if on is None:
                on = l.lower() if l.isalpha() and len(l) < 6 else None
            elif l.lower().startswith("end"):
                on = None
            elif on in ("cull", "occl", "auzo", "enex", "grge") and l:
                v = [t.strip().strip('"') for t in l.split(",")]
                try:
                    if on == "auzo":
                        x, y, z = (float(v[3])+float(v[6]))/2 if len(v) > 7 else float(v[3]), (float(v[4])+float(v[7]))/2 if len(v) > 7 else float(v[4]), float(v[5])
                    else:
                        x, y, z = map(float, v[:3])
                except (ValueError, IndexError):
                    continue
                count[on]["inside a building" if z > 900 else owner(x, y)] += 1
    return dict(timed=hours.most_common(12), grown={k: v for k, v in grown.items()}, surface_numbers={n: i for i, n in enumerate(names)}, blades=dict(blades), zones={k: dict(v.most_common()) for k, v in count.items()})


def merge():
    cities, parts, lamps = {}, {}, {}
    for c in CITIES+TOWNS:
        if (OUT/f"cache/looks-{c}.pickle").exists():
            cities[c], p, l = kept(f"looks-{c}.pickle")
            lamps |= l
            for m, r in p.items():
                e = parts.setdefault(m, dict(copies=0, parts=[]))
                e["copies"] += r["copies"]
                e["parts"] += r["parts"]
    sets = {}
    for m, r in parts.items():
        groups = defaultdict(list)
        for p in r["parts"]:
            groups[p[0], round(p[3]/2), round(p[4]/2), round(p[5]/2)].append(p)
        rows = [dict(model=v[0][0], name=v[0][1], type=v[0][2], at=[v[0][3], v[0][4], v[0][5]], turn=v[0][6], in_copies=round(min(1, len(v)/max(1, r["copies"])), 2)) for v in groups.values()]
        rows = [p for p in rows if p["in_copies"] >= .5]
        if rows:
            sets[m] = dict(copies=r["copies"], parts=sorted(rows, key=lambda p: -p["in_copies"])[:40])
    save("building_parts.json", sets, None)
    save("looks.json", dict(cities=cities, lamp_lights={k: v[:3] for k, v in lamps.items()}, **rest()))
    return cities, sets


if __name__ == "__main__":
    todo = [a for a in sys.argv[1:] if a != "merge"] or ([] if "merge" in sys.argv else CITIES+TOWNS)
    if todo:
        with Pool(min(len(todo), workers(1.2, 2.5)), maxtasksperchild=2) as pool:
            for city, *r in pool.imap_unordered(one, todo, chunksize=1):
                keep(f"looks-{city}.pickle", tuple(r))
                print(city, r[0]["ground"].get("road"), r[0]["under_lamps"], r[0]["lamps"], r[0]["buildings_with_lights"], r[0]["neighbours"], r[0]["parts"], flush=True)
    cities, sets = merge()
    print(len(sets), "building models with parts of their own")
