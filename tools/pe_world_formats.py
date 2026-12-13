"""Bounded readers for the formats used by the Project Eagle world."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from math import acos, cos, isfinite, sin, sqrt
import re
import struct

from audit_game_inventory import IMG_ENTRY, SECTOR, read_at


class FormatError(ValueError):
    pass


def name(data):
    return bytes(data).split(b"\0", 1)[0].decode("latin-1").strip()


def img_directory(handle, size):
    header = handle.read(8)
    if len(header) != 8 or header[:4] != b"VER2":
        raise FormatError("expected IMG VER2")
    count = struct.unpack_from("<I", header, 4)[0]
    end = 8 + count * IMG_ENTRY.size
    if end > size:
        raise FormatError("IMG directory exceeds file")
    for index, (offset, stream, archive, raw) in enumerate(IMG_ENTRY.iter_unpack(handle.read(end - 8))):
        offset *= SECTOR
        length = (archive or stream) * SECTOR
        if not length or offset < end or offset + length > size:
            raise FormatError(f"invalid IMG extent for member {index}")
        yield index, name(raw), offset, length


def section_rows(text):
    section = None
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip().strip("\ufeff")
        if not line or line.startswith((";", "//")):
            continue
        token = line.lower()
        if token == "end":
            section = None
        elif section is None and re.fullmatch(r"[a-z][a-z0-9_]*", token):
            section = token
        elif section:
            yield number, section, line


def fields(line):
    return re.split(r"[,\s]+", line.strip())


@dataclass(frozen=True, slots=True)
class Placement:
    slot: int
    line: int | None
    model: int
    authored_name: str | None
    flags: int
    position: tuple
    rotation: tuple
    lod: int


def ipl(data, report):
    if data[:4] == b"bnry":
        if len(data) < 76:
            raise FormatError("short binary IPL header")
        values = struct.unpack_from("<18I", data, 4)
        count, offset = values[0], values[6]
        if count and not 76 <= offset <= len(data) - count * 40:
            raise FormatError("binary IPL INST exceeds member")
        if any(values[i] for i in (1, 2, 3, 5)):
            report(None, "unsupported additional binary IPL sections")
        for slot, row in enumerate(struct.iter_unpack("<7fiIi", data[offset:offset + 40 * count])):
            if not all(map(isfinite, row[:7])):
                report(None, f"nonfinite binary INST at slot {slot}")
                continue
            yield Placement(slot, None, row[7], None, row[8], row[:3], row[3:7], row[9])
        return
    slot = 0
    for line, section, raw in section_rows(data.decode("latin-1")):
        if section != "inst":
            continue
        row = fields(raw)
        try:
            if len(row) != 11:
                raise ValueError
            values = tuple(map(float, row[3:10]))
            if not all(map(isfinite, values)):
                raise ValueError
            yield Placement(slot, line, int(row[0]), row[1], int(row[2]) & 0xffffffff,
                            values[:3], values[3:], int(row[10]))
        except ValueError:
            report(line, f"malformed text INST at slot {slot}: {raw}")
        slot += 1


OBJECT_SECTIONS = {"objs", "tobj", "tobjy", "anim", "hier", "cars", "peds", "weap"}


def ide(data, report):
    for line, section, raw in section_rows(data.decode("latin-1")):
        row = fields(raw)
        if section == "txdp" and len(row) >= 2:
            yield line, section, None, row[0], row[1], raw
        elif section in OBJECT_SECTIONS:
            try:
                if len(row) < 3:
                    raise ValueError
                yield line, section, int(row[0]), row[1], row[2], raw
            except ValueError:
                report(line, f"malformed IDE {section}: {raw}")
        elif row and row[0].lstrip("+-").isdigit() and section not in {"2dfx", "path"}:
            report(line, f"unrecognized numeric IDE section {section}")


def zones(data, report):
    for line, section, raw in section_rows(data.decode("latin-1")):
        if section != "zone":
            continue
        row = fields(raw)
        try:
            if len(row) < 9:
                raise ValueError
            a = tuple(map(float, row[2:5]))
            b = tuple(map(float, row[5:8]))
            if not all(map(isfinite, a+b)):
                raise ValueError
            yield (line, row[0], int(row[1]), int(row[8]), " ".join(row[9:]),
                   normalized_bounds(a+b), raw)
        except ValueError:
            report(line, f"malformed ZON: {raw}")


def normalized_bounds(bounds):
    return tuple(min(a, b) for a, b in zip(bounds[:3], bounds[3:])) + tuple(
        max(a, b) for a, b in zip(bounds[:3], bounds[3:]))


def chunks(data):
    data = memoryview(data)
    position = 0
    while position + 12 <= len(data):
        tag, size, version = struct.unpack_from("<III", data, position)
        if tag == size == version == 0:
            break
        start = position + 12
        position = start + size
        if position > len(data):
            raise FormatError("RenderWare chunk exceeds parent")
        yield tag, version, data[start:position]


def child(data, tag):
    return next((body for kind, _, body in chunks(data) if kind == tag), None)


def rw_version(version):
    if version & 0xffff0000:
        return (((version >> 14) & 0x3ff00) + 0x30000) | ((version >> 16) & 0x3f)
    return version << 8


def geometry_layout(data, version):
    body = child(data, 1)
    if body is None or len(body) < 16:
        raise FormatError("missing geometry structure")
    flags, faces, vertices, morphs = struct.unpack_from("<4I", body)
    start = 28 if rw_version(version) < 0x34000 else 16
    pos = start
    if not flags & 0x01000000:
        uv = (flags >> 16) & 255 or (2 if flags & 128 else 1 if flags & 4 else 0)
        pos += (4 if flags & 8 else 0) * vertices + 8 * uv * vertices
    return body, flags, faces, vertices, morphs, pos


def geometry(data, version):
    body, flags, faces, vertices, morphs, pos = geometry_layout(data, version)
    if not flags & 0x01000000:
        pos += 8 * faces
    if not morphs or pos+24 > len(body):
        return (), None
    x, y, z, radius, has_vertices, _ = struct.unpack_from("<4f2I", body, pos)
    pos += 24
    if has_vertices:
        end = pos + 12 * vertices
        if end > len(body):
            raise FormatError("geometry vertex array exceeds chunk")
        return struct.iter_unpack("<3f", body[pos:end]), None
    if radius >= 0 and all(map(isfinite, (x, y, z, radius))):
        return (), (x-radius, y-radius, z-radius, x+radius, y+radius, z+radius)
    return (), None


def box_corners(bounds):
    return product(*zip(bounds[:3], bounds[3:]))


def extrema(points):
    if not points:
        return None
    columns = list(zip(*points))
    return tuple(map(min, columns)) + tuple(map(max, columns))


def convex_hull(points):
    points = sorted(set(points))
    if len(points) < 3:
        return points

    def half(sequence):
        output = []
        for point in sequence:
            while len(output) >= 2:
                a, b = output[-2:]
                if (b[0]-a[0])*(point[1]-a[1]) > (b[1]-a[1])*(point[0]-a[0]):
                    break
                output.pop()
            output.append(point)
        return output[:-1]

    return half(points) + half(reversed(points))


def frame_point(frames, index, point):
    visited = 0
    while index >= 0:
        if index >= len(frames) or visited >= len(frames):
            raise FormatError("invalid DFF frame hierarchy")
        frame = frames[index]
        x, y, z = point
        point = tuple(x*frame[i] + y*frame[i+3] + z*frame[i+6] + frame[i+9] for i in range(3))
        index = frame[12]
        visited += 1
    return point


def dff_clumps(data):
    """Yield clump frames, geometry chunks, atomic references and collision payloads."""
    for tag, _, body in chunks(data):
        if tag != 0x10:
            continue
        frames, geos, atomics, collisions = [], [], [], []
        for kind, _, block in chunks(body):
            if kind == 0x0e:
                frame_body = child(block, 1)
                if frame_body is not None and len(frame_body) >= 4:
                    count = struct.unpack_from("<I", frame_body)[0]
                    if 4+56*count > len(frame_body):
                        raise FormatError("frame table exceeds chunk")
                    frames = list(struct.iter_unpack("<12fi4x", frame_body[4:4+56*count]))
            elif kind == 0x1a:
                for geo_tag, version, geo in chunks(block):
                    if geo_tag == 0x0f:
                        geos.append((version, geo))
            elif kind == 0x14:
                atomic = child(block, 1)
                if atomic is not None and len(atomic) >= 16:
                    atomics.append(struct.unpack_from("<2i", atomic))
            elif kind == 3:
                for extension, _, raw in chunks(block):
                    if extension == 0x0253f2fa:
                        collisions.append(raw)
            elif kind == 0x0253f2fa:
                collisions.append(block)
        yield frames, geos, atomics, collisions


def dff(data):
    """Return authored first-morph bounds, XY hull and embedded collision records."""
    points, collisions = [], []
    quality = "vertices"
    for frames, geos, atomics, collision_payloads in dff_clumps(data):
        for payload in collision_payloads:
            collisions.extend(col(payload))
        geos = [(tuple(vertices), sphere) for vertices, sphere in
                (geometry(geo, version) for version, geo in geos)]
        if not atomics and geos:
            quality = "geometry without atomic frames"
        for frame, index in atomics or [(-1, n) for n in range(len(geos))]:
            if not 0 <= index < len(geos):
                raise FormatError("invalid DFF atomic geometry index")
            vertices, sphere = geos[index]
            if not vertices and sphere:
                vertices = box_corners(sphere)
                quality = "includes sphere-derived bounds"
            for vertex in vertices:
                point = frame_point(frames, frame if frames else -1, vertex)
                if all(map(isfinite, point)):
                    points.append(point)
    return extrema(points), convex_hull((x, y) for x, y, _ in points), quality, collisions


def col(data):
    """Yield record names and COL1–4 model-space bounds."""
    data = memoryview(data)
    cursor = 0
    while cursor+4 <= len(data):
        magic = bytes(data[cursor:cursor+4])
        if magic == b"\0\0\0\0":
            return
        if magic not in (b"COLL", b"COL2", b"COL3", b"COL4") or cursor+72 > len(data):
            raise FormatError("unknown or truncated COL record")
        size, raw, ident = struct.unpack_from("<I22sH", data, cursor+4)
        if size < 64 or cursor+8+size > len(data):
            raise FormatError("COL record exceeds asset")
        pos = cursor + (48 if magic == b"COLL" else 32)
        bounds = struct.unpack_from("<6f", data, pos)
        valid = all(map(isfinite, bounds)) and all(a <= b for a, b in zip(bounds[:3], bounds[3:]))
        yield name(raw), ident, magic.decode("ascii"), cursor, bounds if valid else None
        cursor += 8 + size


def transform(point, origin, quaternion):
    qx, qy, qz, qw = quaternion
    length = sqrt(sum(v*v for v in quaternion))
    if length == 0:
        return tuple(a+b for a,b in zip(point, origin))
    qx, qy, qz, qw = (v/length for v in (qx, qy, qz, qw))
    x, y, z = point
    tx, ty, tz = 2*(qy*z-qz*y), 2*(qz*x-qx*z), 2*(qx*y-qy*x)
    return (origin[0]+x+qw*tx+qy*tz-qz*ty, origin[1]+y+qw*ty+qz*tx-qx*tz,
            origin[2]+z+qw*tz+qx*ty-qy*tx)


def footprint(bounds, hull, origin, quat):
    if bounds is None:
        return None, []
    if quat[:2] == (0, 0) and hull:
        polygon = [transform((x, y, 0), origin, quat)[:2] for x, y in hull]
        box = extrema(polygon)
        return (*box[:2], origin[2]+bounds[2], *box[2:], origin[2]+bounds[5]), polygon
    points = [transform(p, origin, quat) for p in box_corners(bounds)]
    return extrema(points), convex_hull(p[:2] for p in points)


def instance_rotation(authored, flags):
    """Convert the file quaternion using the engine's static instance convention."""
    x, y, z, w = authored
    if abs(x) > .05 or abs(y) > .05 or (flags & 512 and x and y):
        return -x, -y, -z, w
    half_yaw = acos(min(1, max(-1, w))) * (1 if z < 0 else -1)
    return 0, 0, sin(half_yaw), cos(half_yaw)


def fla4(data, tile):
    if len(data) < 32 or data[:8] != b"\xff\xff\xff\xffFLA4":
        raise FormatError("expected FLA4 node tile")
    total, vehicles, pedestrians, links, addresses = struct.unpack_from("<5I", data, 8)
    start = 28+44*total+24*links
    end = start + (1152+10*addresses if addresses else 0)
    if total != vehicles+pedestrians or end+4 > len(data) or data[end:end+4] != b"EOF\0":
        raise FormatError("invalid FLA4 counts or terminator")
    nodes, edges = [], []
    for index in range(total):
        pos = 28+44*index
        first, area, node = struct.unpack_from("<3H", data, pos+16)
        flags = struct.unpack_from("<I", data, pos+24)[0]
        count = flags & 15
        if (area, node) != (tile, index) or (count and first+count > addresses):
            raise FormatError(f"invalid FLA4 node address at {index}")
        xyz = tuple(v/8 for v in struct.unpack_from("<3i", data, pos+28))
        ident = tile*65536+index
        nodes.append((ident, tile, index, index < vehicles, *xyz, flags))
        for relation in range(first, first+count):
            to_tile, to_node = struct.unpack_from("<2H", data, start+4*relation)
            edges.append((ident, to_tile*65536+to_node))
    return nodes, edges


def fla4_node_heights(data, tile, changes):
    """Edit paired compact/extended Z fields only, preserving original tile addresses."""
    nodes,edges = fla4(data,tile)
    out = bytearray(data)
    for slot,(old,new) in changes.items():
        if (type(slot) is not int or not 0<=slot<len(nodes) or type(new) is not int
            or type(old) is not int or not -(1<<31)<=new<(1<<31)):
            raise FormatError("Invalid FLA4 height edit")
        pos = 28+44*slot
        compact = struct.unpack_from("<3H",data,pos+8)
        xyz = struct.unpack_from("<3i",data,pos+28)
        if xyz[2]!=old or compact!=tuple(v&65535 for v in xyz):
            raise FormatError("Original FLA4 position differs from expected paired fields")
        struct.pack_into("<H",out,pos+12,new&65535)
        struct.pack_into("<i",out,pos+36,new)
    decoded,after_edges = fla4(out,tile)
    if after_edges!=edges or any(result!=(*node[:6],changes.get(node[2],(0,node[6]*8))[1]/8,node[7])
                                 for node,result in zip(nodes,decoded)):
        raise FormatError("FLA4 height edit changed unrelated node fields or links")
    return bytes(out)

