"""Pictures of models without starting the game: a small textured renderer in plain Python.

It shows shape, textures and gaps. Lighting, fog and vegetation are only hinted at, so it doesn't replace a look in the game.
"""
from math import cos, floor, hypot, radians, sin, tan
from struct import unpack_from

import pe_world_formats as fmt
from pe_region_surfaces import index
from pe_simple_png import png
from pe_world_radar import palette


def picture(native):
    """(name, width, height, rows of (r, g, b, a)) of one native texture's largest level, or None."""
    data = fmt.child(native, 1)
    name = fmt.name(data[8:40]).lower()
    form, w, h, depth = unpack_from("<4s2HB", data, 76)
    size, at = unpack_from("<I", data, 88)[0], 92
    if form in (b"DXT1", b"DXT3", b"DXT5"):
        step = 8 if form == b"DXT1" else 16
        rows = [[(0, 0, 0, 0)]*w for _ in range(h)]
        for n in range((w+3)//4*((h+3)//4)):
            p = at+n*step
            c = p+step-8
            a, b, bits = unpack_from("<2HI", data, c)
            colors = [tuple(q) for q in palette(a, b)]
            alpha = None
            if form == b"DXT3":
                word = unpack_from("<Q", data, p)[0]
                alpha = [(word >> 4*k & 15)*17 for k in range(16)]
            elif form == b"DXT5":
                m, q = data[p], data[p+1]
                ramp = [m, q]+([(m*(7-k)+q*k)//7 for k in range(1, 7)] if m > q else [(m*(5-k)+q*k)//5 for k in range(1, 5)]+[0, 255])
                word = int.from_bytes(data[p+2:p+8], "little")
                alpha = [ramp[word >> 3*k & 7] for k in range(16)]
            x0, y0 = n % ((w+3)//4)*4, n//((w+3)//4)*4
            for k in range(16):
                i = bits >> 2*k & 3
                if y0+k//4 < h and x0+k % 4 < w:
                    rows[y0+k//4][x0+k % 4] = (*colors[i][:3], alpha[k] if alpha else 0 if a <= b and i == 3 else 255)
        return name, w, h, rows
    if depth == 32 and size >= 4*w*h:
        return name, w, h, [[(data[at+4*(y*w+x)+2], data[at+4*(y*w+x)+1], data[at+4*(y*w+x)], data[at+4*(y*w+x)+3]) for x in range(w)] for y in range(h)]
    return None


def textures(root, stems, wanted=None):
    """{name: (w, h, rows)} from the game's dictionaries, first dictionary wins."""
    db, found = index(root), {}
    for stem in stems:
        row = db.execute("select path,byte_offset,stored_bytes from asset where stem=? and member like '%.txd' order by priority desc", (stem.lower(),)).fetchone()
        if not row:
            continue
        with (root/row[0]).open("rb") as handle:
            handle.seek(row[1] or 0)
            raw = handle.read(row[2])
        for tag, _, native in fmt.chunks(fmt.child(raw, 0x16)):
            if tag != 0x15:
                continue
            name = fmt.name(fmt.child(native, 1)[8:40]).lower()
            if name not in found and (wanted is None or name in wanted):
                p = picture(native)
                if p:
                    found[name] = p[1:]
    return found


def render(path, faces, images, eye, target, size=(960, 600), field=60, sky=(150, 180, 205), far=2500):
    """faces: (a, b, c, texture, uv a, uv b, uv c[, color a, color b, color c]). Colours are rows of 0..255 rgb(a)."""
    w, h = size
    f = [t-e for t, e in zip(target, eye)]
    n = hypot(*f)
    f = [v/n for v in f]
    r = [f[1], -f[0], 0.]
    n = hypot(*r) or 1
    r = [v/n for v in r]
    if not any(r):
        r = [1., 0., 0.]
    u = [r[1]*f[2]-r[2]*f[1], r[2]*f[0]-r[0]*f[2], r[0]*f[1]-r[1]*f[0]]
    k = w/2/tan(radians(field)/2)
    depth = [0.]*(w*h)
    image = [bytearray(bytes(sky)*w) for _ in range(h)]
    shown = 0
    # Solid things first, so fading layers blend over them.
    for face in sorted(faces, key=lambda q: len(q) > 7 and min(c[3] for c in q[7:10]) < 255):
        cam = []
        for p, t in zip(face[:3], face[4:7]):
            d = [a-b for a, b in zip(p, eye)]
            cam.append((sum(a*b for a, b in zip(d, r)), sum(a*b for a, b in zip(d, u)), sum(a*b for a, b in zip(d, f)), *t))
        shades = face[7:10] if len(face) > 7 else ((128, 128, 128, 255),)*3
        cam = [(*c, *s) for c, s in zip(cam, shades)]
        if min(c[2] for c in cam) > far:
            continue
        poly = []
        for a, b in zip(cam, cam[1:]+cam[:1]):  # clip against the near plane
            if a[2] >= .3:
                poly.append(a)
            if (a[2] >= .3) != (b[2] >= .3):
                q = (.3-a[2])/(b[2]-a[2])
                poly.append(tuple(m+(o-m)*q for m, o in zip(a, b)))
        if len(poly) < 3:
            continue
        flat = [(w/2+k*c[0]/c[2], h/2-k*c[1]/c[2], 1/c[2], *(v/c[2] for v in c[3:])) for c in poly]
        tex = images.get(face[3])
        for a, b, c in ((flat[0], flat[i], flat[i+1]) for i in range(1, len(flat)-1)):
            area = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if area >= -1e-9:  # back side, or nothing
                continue
            y0, y1 = max(0, floor(min(a[1], b[1], c[1]))), min(h-1, floor(max(a[1], b[1], c[1])))
            for y in range(y0, y1+1):
                span = []
                yy = y+.5
                for p, q in ((a, b), (b, c), (c, a)):
                    if (p[1] <= yy) != (q[1] <= yy):
                        span.append(p[0]+(q[0]-p[0])*(yy-p[1])/(q[1]-p[1]))
                if len(span) != 2:
                    continue
                x0, x1 = max(0, int(min(span)+.5)), min(w-1, int(max(span)-.5))
                if x0 > x1:
                    continue
                e = ((x0+.5-a[0])*(c[1]-a[1])-(yy-a[1])*(c[0]-a[0]))/area
                g = ((b[0]-a[0])*(yy-a[1])-(b[1]-a[1])*(x0+.5-a[0]))/area
                de, dg = (c[1]-a[1])/area, -(b[1]-a[1])/area
                val = [p+e*(q-p)+g*(s-p) for p, q, s in zip(a[2:], b[2:], c[2:])]
                dv = [de*(q-p)+dg*(s-p) for p, q, s in zip(a[2:], b[2:], c[2:])]
                line, base = image[y], y*w
                for x in range(x0, x1+1):
                    iz = val[0]
                    if iz >= depth[base+x]*.99999:
                        z = 1/iz
                        if tex:
                            tw, th, rows = tex
                            px = rows[int(val[2]*z*th) % th][int(val[1]*z*tw) % tw]
                        else:
                            px = 200, 60, 200, 255
                        alpha = px[3]*val[6]*z/65025
                        if alpha > .02:
                            shown += 1
                            fog = min(1, z/far)**2
                            for m in range(3):
                                v = min(255, px[m]*val[3+m]*z/128)
                                v += (sky[m]-v)*fog
                                line[3*x+m] = int(max(0, min(255, line[3*x+m]*(1-alpha)+v*alpha)))
                            if alpha > .5:
                                depth[base+x] = iz
                    val = [p+q for p, q in zip(val, dv)]
    png(path, image)
    return shown


def camera(x, y, z, heading, pitch, distance=100):
    """Eye and target for a view from a point; heading in degrees clockwise from north, pitch below the horizon."""
    a, b = radians(heading), radians(pitch)
    return (x, y, z), (x+distance*sin(a)*cos(b), y+distance*cos(a)*cos(b), z-distance*sin(b))
