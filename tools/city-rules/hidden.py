"""The layers one doesn't see on a map: parked cars, named zones, population, distant copies, night windows, draw distances. hidden.py  Writes data/city-rules/hidden.json."""
from collections import Counter, defaultdict
from math import atan2, cos, hypot, pi, radians, sin
from struct import unpack_from
import re

from base import CITIES, NAMES, ROOT, TOWNS, Grid, kept, mid, places, q, save, survey
from pe_region_surfaces import index
from streets import Streets


def cars():
    """Every parked-car place: (x, y, z, angle in degrees, model)."""
    out = []
    for p, m, off, n in index(ROOT).execute("select path,member,byte_offset,stored_bytes from asset where kind='.ipl'"):
        if m:
            with open(ROOT/p, "rb") as f:
                f.seek(off)
                r = f.read(n)
            if r[:4] == b"bnry":
                count = unpack_from("<I", r, 4+16)[0]
                at = unpack_from("<I", r, 4+24+4*8)[0] if len(r) > 76 else 0
                starts = unpack_from("<12I", r, 28)
                for k in range(count):
                    out.append(unpack_from("<4fi", r, starts[8]+48*k))
                continue
            text = r.decode("latin1")
        else:
            text = open(ROOT/p, encoding="latin1").read()
        on = False
        for l in text.splitlines():
            l = l.split("#")[0].strip().lower()
            if l == "cars":
                on = True
            elif l == "end":
                on = False
            elif on and l.count(",") >= 5:
                v = [t.strip() for t in l.split(",")]
                out.append((*map(float, v[:4]), int(float(v[4]))))
    return out


def main():
    rows, db = cars(), index(ROOT)
    ok = [c for c in rows if abs(c[0]) < 24000 and abs(c[1]) < 24000 and -100 < c[2] < 800]
    out = {"parked cars": dict(all=len(rows), outdoors=len(ok))}
    print(out)
    for city in CITIES+("sa-countryside", "sa-desert"):
        s, lots = Streets(city), Grid(40)
        for v in kept(f"lots-{city}.pickle"):
            lots.add(*v["main"]["at"], v)
        got, where, off, along, use = 0, Counter(), [], Counter(), Counter()
        box = [min(r["x"] for r in s.rows), min(r["y"] for r in s.rows), max(r["x"] for r in s.rows), max(r["y"] for r in s.rows)]
        for x, y, z, a, m in ok:
            if not (box[0] < x < box[2] and box[1] < y < box[3]):
                continue
            hit = s.nearest(x, y, z, 45)
            got += 1
            if not hit:
                where["far from a street"] += 1
                continue
            t, _, r = hit
            edge, walk, _ = s.kerb(t, r)
            d = abs(t)-edge
            spot = "on the street, at the kerb" if d < 0 else "on the pavement" if d < 5 else "yard or car park"
            where[spot] += 1
            turn = a if abs(a) > 7 else a*180/pi
            angle = abs((turn+90-atan2(r["dy"], r["dx"])*180/pi+90) % 180-90)
            along["along" if angle < 25 else "across" if angle > 65 else "at an angle"] += 1
            if spot.startswith("on the street"):
                off.append(d)
            best = min(lots.near(x, y, 40), default=None, key=lambda v: v[0])
            use[best[1]["main"]["use"] if best else "none near"] += 1
        km = sum(r["length"] for r in s.rows if r["type"] in ("street", "road"))/1000
        out["parked cars"][city] = dict(count=got, per_km=round(got/km, 1), where=where, direction=along, from_kerb=q(off), beside=use.most_common(6))
        print(city, out["parked cars"][city])
    # distant copies and night windows
    far = {}
    for kind, n, lod, mean in db.execute("""select p.category,count(*),sum(p.lod_target is not null),avg(0) from placement p where p.is_lod=0 and p.interior in (0,13) group by p.category"""):
        far[kind] = dict(placed=n, with_distant_copy=round((lod or 0)/n, 2))
    out["distant copies"] = far
    models = survey("models.json")
    draw = defaultdict(list)
    for i, raw in db.execute("select model_id,raw from ide where section in ('objs','tobj')"):
        v = models.get(str(i))
        t = [x.strip() for x in raw.split(",")]
        if v and len(t) >= 5:
            try:
                d = float(t[3]) if len(t) in (5, 7) else float(t[4])
            except ValueError:
                continue
            draw[v["type"], v["use"] if v["type"] == "building" else ""].append((d, v["distant"]))
    out["draw distance"] = {" ".join(k).strip(): dict(models=len(v), distance=q([d for d, _ in v], digits=0), distant=round(sum(x for _, x in v)/len(v), 2)) for k, v in draw.items() if len(v) > 30}
    print(far)
    print(out["draw distance"])
    night = {}
    for c in CITIES:
        p = places(c)
        b = sum(x["type"] in ("building", "building with ground") for x in p)
        night[c] = dict(night_models=sum(x["type"] == "night light" for x in p), per_100_buildings=round(100*sum(x["type"] == "night light" for x in p)/b))
    out["night windows"] = night
    print(night)
    z = db.execute("select type,code,label,region,minx,miny,maxx,maxy from zone").fetchall()
    fill = survey("../city-survey/plan.json")["places"].keys()
    from city import settings
    zones = {}
    for name, (a, b, c, d) in settings()["fill_areas"].items():
        hits = [(r[1], r[2]) for r in z if r[0] == 0 and r[4] < c and r[6] > a and r[5] < d and r[7] > b and (r[6]-r[4])*(r[7]-r[5]) < 9e6]
        zones[name] = hits[:14]
    out["zones over the unfinished places"] = zones
    print(zones)
    save("hidden.json", out)


if __name__ == "__main__":
    main()
