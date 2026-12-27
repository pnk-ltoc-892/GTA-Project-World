"""Measure every original model placed on the map into one catalogue: models.py [part parts]

Writes data/city-survey/models.json. Run it in parts (models.py 1 3, then 2 3, 3 3) to keep each run short; measured models are kept.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import atan2, cos, degrees, hypot, radians, sin, sqrt
from multiprocessing import Pool
from struct import unpack_from
import struct
import sys
import time

from city import DATA, ROOT, area_of, index, load, save, workers
import pe_world_formats as fmt
from pe_simple_png import png

W, H = 168, 126
FRONTS = ("door", "shop", "entr", "window", "win", "glass", "store", "garage", "shutter", "front")


def placements(area=None):
    """Exterior, full-detail original objects: of one survey area, or of the whole map."""
    return [r for r in index(ROOT).execute("""select p.id,p.model_id,lower(i.name),i.section,i.raw,p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.flags,p.category,p.lod_target,
        b.col_id,b.dff_id,b.txd_id,lower(i.txd),b.issues,s.minx,s.miny,s.maxx,s.maxy from placement p join model_binding b on b.id=p.binding_id
        join ide i on i.id=b.ide_id join placement_spatial s on s.id=p.id where p.is_lod=0 and p.interior in (0,13) order by p.id""")
        if not r[2].startswith("lod") and (area is None or area_of(r[5], r[6]) == area)]


def unpack565(v):
    return (v >> 11)*255//31, ((v >> 5) & 63)*255//63, (v & 31)*255//31


def pixels(data, compression, palette, depth, w, h, alpha):
    """One texture level as a list of RGB triples, None where it is see-through."""
    out = [None]*(w*h)
    if compression[:1] == b"D":
        step, first = (8, 0) if compression == b"DXT1" else (16, 8)
        at = 0
        for by in range(0, max(h, 4), 4):
            for bx in range(0, max(w, 4), 4):
                a, b, bits = unpack_from("<HHI", data, at+first)
                p, q = unpack565(a), unpack565(b)
                if a > b or first:
                    table = p, q, tuple((2*m+n)//3 for m, n in zip(p, q)), tuple((m+2*n)//3 for m, n in zip(p, q))
                else:
                    table = p, q, tuple((m+n)//2 for m, n in zip(p, q)), None if alpha else (0, 0, 0)
                clear = 0
                if compression == b"DXT3":
                    clear = int.from_bytes(data[at:at+8], "little")
                for k in range(16):
                    x, y = bx+k % 4, by+k//4
                    if x < w and y < h and not (compression == b"DXT3" and clear >> 4*k & 15 < 6):
                        out[y*w+x] = table[bits >> 2*k & 3]
                at += step
    elif palette:
        for k in range(w*h):
            v = data[k]
            if palette[4*v+3] > 90 or not alpha:
                out[k] = tuple(palette[4*v:4*v+3])
    elif depth == 32:
        for k in range(w*h):
            b, g, r, a = data[4*k:4*k+4]
            if a > 90 or not alpha:
                out[k] = r, g, b
    else:
        return None
    return out


@lru_cache(5)
def textures(asset):
    row = index(ROOT).execute("select path,byte_offset,stored_bytes from asset where id=?", (asset,)).fetchone() if asset else None
    if not row:
        return {}
    found = {}
    with (ROOT/row[0]).open("rb") as f:
        f.seek(row[1] or 0)
        body = fmt.child(f.read(row[2]), 0x16)
    for tag, _, native in fmt.chunks(body):
        if tag != 0x15:
            continue
        try:
            data = bytes(fmt.child(native, 1))
            raster, compression = unpack_from("<I4s", data, 72)
            w, h, depth = unpack_from("<2HB", data, 80)
            pos, palette = 88, None
            if raster & 0x2000:
                palette, pos = data[pos:pos+1024], pos+1024
            for level in range(max(1, data[85])):
                size, = unpack_from("<I", data, pos)
                if max(w, h) <= 64 or level == max(1, data[85])-1 or not size:
                    px = pixels(data[pos+4:pos+4+size], compression, palette, depth, w, h, (raster >> 8 & 15) in (1, 3, 5))
                    if px:
                        found[fmt.name(data[8:40]).lower()] = (w, h, px)
                    break
                pos += 4+size
                w, h = max(1, w//2), max(1, h//2)
        except (fmt.FormatError, struct.error, IndexError, ValueError):
            continue
    return found


def picture(faces, look, path, turn=None):
    """Draw a model from above one corner, in its real textures. `turn` puts that compass direction (radians) to the front."""
    a = radians(-35) if turn is None else -(turn+radians(90))-radians(28)
    ca, sa, tilt = cos(a), sin(a), radians(28)
    ct, st = cos(tilt), sin(tilt)

    def view(p):
        x, y = p[0]*ca-p[1]*sa, p[0]*sa+p[1]*ca
        return x, y*st+p[2]*ct, y*ct-p[2]*st  # right, up, away
    pts = [(view(f[0]), view(f[1]), view(f[2])) for f in faces]
    xs, ys = [p[0] for t in pts for p in t], [p[1] for t in pts for p in t]
    s = min((W-6)/max(.1, max(xs)-min(xs)), (H-6)/max(.1, max(ys)-min(ys)))
    ox, oy = W/2-s*(max(xs)+min(xs))/2, H/2+s*(max(ys)+min(ys))/2
    deep, img = [1e9]*(W*H), [bytearray((214, 224, 232)*W) for _ in range(H)]
    for t, f in zip(pts, faces):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = [(ox+s*p[0], oy-s*p[1], p[2]) for p in t]
        det = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(det) < .01:
            continue
        tex, (ua, va), (ub, vb), (uc, vc) = look.get(f[3]), *f[4:7]
        n = normal(f)
        light = .72+.28*abs(n[2])+.12*(n[0]*ca-n[1]*sa)
        for y in range(max(0, int(min(ay, by, cy))), min(H-1, int(max(ay, by, cy)))+1):
            yy, l, r = y+.5, 1e9, -1e9
            for ex, ey, fx, fy in ((ax, ay, bx, by), (bx, by, cx, cy), (cx, cy, ax, ay)):
                if (ey <= yy) != (fy <= yy):
                    xx = ex+(yy-ey)*(fx-ex)/(fy-ey)
                    l, r = min(l, xx), max(r, xx)
            for x in range(max(0, int(l+.5)), min(W-1, int(r-.5))+1):
                v, w = ((x+.5-ax)*(cy-ay)-(yy-ay)*(cx-ax))/det, ((bx-ax)*(yy-ay)-(by-ay)*(x+.5-ax))/det
                z = az+v*(bz-az)+w*(cz-az)
                if z >= deep[y*W+x]:
                    continue
                c = (150, 150, 150)
                if tex:
                    tu, tv = ua+v*(ub-ua)+w*(uc-ua), va+v*(vb-va)+w*(vc-va)
                    c = tex[2][int(tv % 1*tex[1]) % tex[1]*tex[0]+int(tu % 1*tex[0]) % tex[0]]
                    if c is None:
                        continue
                deep[y*W+x] = z
                img[y][3*x:3*x+3] = bytes(min(255, int(q*light)) for q in c)
    path.parent.mkdir(parents=True, exist_ok=True)
    png(path, img)


def normal(f):
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = f[:3]
    x, y, z = (by-ay)*(cz-az)-(bz-az)*(cy-ay), (bz-az)*(cx-ax)-(bx-ax)*(cz-az), (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
    n = sqrt(x*x+y*y+z*z) or 1
    return x/n, y/n, z/n, n/2


def measure(faces):
    """Shape and surface facts of one model, in its own axes."""
    pts = [p for f in faces for p in f[:3]]
    lo, hi = [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]
    walls, up, area, turn = 0, 0, Counter(), Counter()
    norms = [normal(f) for f in faces]
    for f, (x, y, z, a) in zip(faces, norms):
        area[f[3]] += a
        if abs(z) < .35:
            walls += a
            turn[round(degrees(atan2(y, x))) % 90] += a
        elif z > .35:
            up += a
    # Rooms are modelled from the inside: their walls face the middle.
    mx, my, out = (lo[0]+hi[0])/2, (lo[1]+hi[1])/2, 0
    for f, (x, y, z, a) in zip(faces, norms):
        if abs(z) < .35 and x*(sum(p[0] for p in f[:3])/3-mx)+y*(sum(p[1] for p in f[:3])/3-my) > 0:
            out += a
    # The direction most walls share, so sides can be named even when a model is drawn at an angle.
    best = max(range(90), key=lambda d: sum(turn[(d+k) % 90]*(3-abs(k)) for k in range(-2, 3))) if walls else 0
    axis = radians(best)
    ca, sa = cos(axis), sin(axis)
    us, vs = [p[0]*ca+p[1]*sa for p in pts], [p[1]*ca-p[0]*sa for p in pts]
    box = [min(us), min(vs), max(us), max(vs)]
    # How much of the footprint stands high, and how much is low ground beside it.
    n = 24
    w, d = max(box[2]-box[0], .01), max(box[3]-box[1], .01)
    top = [None]*(n*n)
    for f, (_, _, nz, _) in zip(faces, norms):
        if abs(nz) < .1:
            continue
        q = [((p[0]*ca+p[1]*sa-box[0])/w*n, (p[1]*ca-p[0]*sa-box[1])/d*n, p[2]) for p in f[:3]]
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = q
        det = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(det) < 1e-9:
            continue
        for r in range(max(0, int(min(ay, by, cy)-.5)), min(n-1, int(max(ay, by, cy)))+1):
            for c in range(max(0, int(min(ax, bx, cx)-.5)), min(n-1, int(max(ax, bx, cx)))+1):
                v, k = ((c+.5-ax)*(cy-ay)-(r+.5-ay)*(cx-ax))/det, ((bx-ax)*(r+.5-ay)-(by-ay)*(c+.5-ax))/det
                if v >= 0 and k >= 0 and v+k <= 1:
                    z = az+v*(bz-az)+k*(cz-az)
                    if top[r*n+c] is None or z > top[r*n+c]:
                        top[r*n+c] = z
    have = [z for z in top if z is not None]
    high = [z for z in have if z > lo[2]+2.5]
    # Doors, shop windows and glass within reach of the street, by side: 0 along the axis, then every 90 degrees.
    sides, plain = [0]*4, [0]*4
    for f, (x, y, z, a) in zip(faces, norms):
        if abs(z) < .35 and min(p[2] for p in f[:3]) < lo[2]+4.5:
            k = round((degrees(atan2(y, x))-best)/90) % 4
            plain[k] += a
            if any(t in f[3] for t in FRONTS):
                sides[k] += a
    return {"low": [round(v, 2) for v in lo], "high": [round(v, 2) for v in hi], "axis": best, "box": [round(v, 2) for v in box],
            "walls": round(walls, 1), "outward": round(out/walls, 2) if walls else 1,
            # On a shape closed all round the walls cancel out: near 0 is closed, 1 is a single wall.
            "gap": round(hypot(sum(n[0]*n[3] for n in norms if abs(n[2]) < .35), sum(n[1]*n[3] for n in norms if abs(n[2]) < .35))/walls, 2) if walls else 1, "up": round(up, 1), "covered": round(len(have)/(n*n), 3), "tall": round(len(high)/(n*n), 3),
            "roof": round(sorted(high)[len(high)//2]-lo[2], 2) if high else 0,
            "fronts": [round(v, 1) for v in sides], "wall_sides": [round(v, 1) for v in plain], "faces": len(faces),
            "textures": [[t, round(a, 1)] for t, a in area.most_common(12)]}


def work(job):
    from common import model_faces
    model, dff = job
    path, off, size = index(ROOT).execute("select path,byte_offset,stored_bytes from asset where id=?", (dff,)).fetchone()
    try:
        with (ROOT/path).open("rb") as f:
            f.seek(off or 0)
            faces = model_faces(f.read(size))
        return model, measure(faces) if faces else {"unread": "no faces"}
    except Exception as error:
        return model, {"unread": repr(error)[:90]}


def main(part=1, parts=1):
    start = time.time()
    old = load("models.json") if (DATA/"models.json").exists() else {}
    models, areas = {}, defaultdict(Counter)
    for r in placements():
        m = str(r[1])
        if m not in models:
            models[m] = {"name": r[2], "section": r[3], "category": r[13], "collision": bool(r[15]), "dictionary": r[18], "distant": False, "dff": r[16], "txd": r[17]}
        models[m]["distant"] |= r[14] is not None
        areas[m][area_of(r[5], r[6])] += 1
    for m, v in models.items():
        v["areas"], v["uses"] = dict(areas[m].most_common()), sum(areas[m].values())
        if m in old:
            models[m] = {**old[m], **v}
    jobs = [(m, v["dff"]) for m, v in models.items() if "gap" not in v and "unread" not in v]
    jobs = jobs[:len(jobs)//(parts-part+1)]
    with Pool(workers()) as pool:
        for m, found in pool.imap_unordered(work, jobs, chunksize=16):
            models[m].update(found)
    save("models.json", models)
    print(len(models), "models,", len(jobs), "measured now,", sum("gap" not in v and "unread" not in v for v in models.values()), "left,",
          sum("unread" in v for v in models.values()), "not readable,", round(time.time()-start), "s")
    print(Counter(v["unread"][:60] for v in models.values() if "unread" in v).most_common(4))


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
