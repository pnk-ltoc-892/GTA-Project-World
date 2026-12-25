"""Average colours of stock textures, used to tint reused ground towards its neighbours."""
from struct import unpack_from

import pe_world_formats as fmt


def rgb565(v):
    return ((v >> 11)*255/31, ((v >> 5) & 63)*255/63, (v & 31)*255/31)


def averages(dictionary, samples=600):
    """Yield (name, width, height, average RGB), reading an even spread of about `samples` blocks."""
    body = fmt.child(dictionary, 0x16)
    for tag, _, native in fmt.chunks(body):
        if tag != 0x15:
            continue
        data = bytes(fmt.child(native, 1))
        title = fmt.name(data[8:40]).lower()
        raster, compression = unpack_from("<I4s", data, 72)
        w, h, depth = unpack_from("<2HB", data, 80)
        flags = data[87]
        pos = 88
        palette = None
        if raster & 0x2000:
            palette = data[pos:pos+1024]
            pos += 1024
        size, = unpack_from("<I", data, pos)
        pixels = data[pos+4:pos+4+size]
        total, count = [0., 0., 0.], 0
        if compression in (b"DXT1", b"DXT3", b"DXT5") or flags & 8 and compression[:1] == b"D":
            step, first = (8, 0) if compression == b"DXT1" else (16, 8)
            for at in range(first, len(pixels)-7, step*(max(1, len(pixels)//step//samples) | 1)):
                a, b, bits = unpack_from("<HHI", pixels, at)
                p, q = rgb565(a), rgb565(b)
                table = (p, q, *([tuple((2*x+y)/3 for x, y in zip(p, q)), tuple((x+2*y)/3 for x, y in zip(p, q))]
                                 if a > b or compression != b"DXT1" else [tuple((x+y)/2 for x, y in zip(p, q)), (0, 0, 0)]))
                for i in range(16):
                    c = table[(bits >> 2*i) & 3]
                    for k in range(3):
                        total[k] += c[k]
                count += 16
        elif palette:
            for v in pixels[::max(1, len(pixels)//(16*samples)) | 1]:
                for k in range(3):
                    total[k] += palette[4*v+k]
                count += 1
        elif depth == 32:
            for at in range(0, len(pixels)-3, 4*(max(1, len(pixels)//(64*samples)) | 1)):
                for k in range(3):
                    total[k] += pixels[at+2-k]
                count += 1
        else:
            continue
        yield title, w, h, tuple(round(v/count, 1) for v in total)
