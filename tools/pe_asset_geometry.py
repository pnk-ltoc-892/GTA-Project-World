"""Supplement the world index with bounded DFF metadata and road end sections."""
from collections import Counter
from math import hypot, isfinite
from struct import iter_unpack

import pe_world_formats as fmt


def road_sections(triangles):
    """Measure exposed end sections of upward-facing render triangles."""
    if not triangles:
        return None
    hull = fmt.convex_hull((x, y) for triangle in triangles for x, y, _ in triangle)
    if len(hull) < 3:
        return None
    sides = [(b[0]-a[0], b[1]-a[1]) for a, b in zip(hull, hull[1:]+hull[:1])]
    dx, dy = max(sides, key=lambda side: hypot(*side))
    length = hypot(dx, dy)
    ux, uy = dx/length, dy/length
    if ux < 0 or (ux == 0 and uy < 0):
        ux, uy = -ux, -uy
    projected = [[(x*ux+y*uy, -x*uy+y*ux, z) for x, y, z in face] for face in triangles]
    positions = [p[0] for face in projected for p in face]
    sections = []
    for station, sign in ((min(positions), -1), (max(positions), 1)):
        intervals, heights = [], []
        for face in projected:
            edge = [p for p in face if abs(p[0]-station) <= .05]
            if len(edge) >= 2:
                intervals.append((min(p[1] for p in edge), max(p[1] for p in edge)))
                heights.extend(p[2] for p in edge)
        if not intervals or max(heights)-min(heights) > .35:
            return None
        intervals.sort()
        left, right = intervals[0]
        for a, b in intervals[1:]:
            if a-right > .10:
                return None
            right = max(right, b)
        if right-left < 1:
            return None
        middle = (left+right)/2
        sections.append({
            "position": [station*ux-middle*uy, station*uy+middle*ux,
                         (min(heights)+max(heights))/2],
            "direction": [sign*ux, sign*uy], "width": right-left,
            "evidence": "exposed render triangle edges",
        })
    return sections


def mesh_metadata(payload, inspect_road=False, measure_bounds=False):
    counts = Counter()
    textures = set()
    triangles = []
    diagnostics = set()
    origins = []
    points = []
    for frames, geometries, atomics, _ in fmt.dff_clumps(payload):
        counts["clumps"] += 1
        counts["frames"] += len(frames)
        counts["atomics"] += len(atomics)
        for frame in frames:
            if frame[12] < 0:
                origins.append(list(frame[9:12]))
        for index, (version, geo) in enumerate(geometries):
            body, flags, faces, vertices, _, start = fmt.geometry_layout(geo, version)
            counts.update({"geometries": 1, "triangles": faces, "vertices": vertices})
            for kind, _, material_list in fmt.chunks(geo):
                if kind != 8:
                    continue
                for tag, _, material in fmt.chunks(material_list):
                    if tag != 7:
                        continue
                    counts["materials"] += 1
                    texture = fmt.child(material, 6)
                    if texture is not None:
                        raw = fmt.child(texture, 2)
                        if raw is not None:
                            textures.add(fmt.name(raw))
            if flags & 0x01000000:
                diagnostics.add("native geometry surface unsupported")
                continue
            if not (inspect_road or measure_bounds):
                continue
            vertices, _ = fmt.geometry(geo, version)
            vertices = list(vertices)
            frame_indices = [frame for frame, geometry in atomics if geometry == index]
            if not atomics:
                diagnostics.add("geometry has no atomic transform")
                frame_indices = [-1]
            end = start + faces*8
            if end > len(body):
                raise fmt.FormatError("DFF face array exceeds chunk")
            for frame in frame_indices:
                transformed = [fmt.frame_point(frames, frame if frames else -1, p) for p in vertices]
                if measure_bounds:
                    points.extend(p for p in transformed if all(map(isfinite, p)))
                if not inspect_road or not vertices:
                    continue
                for b, a, _, c in iter_unpack("<4H", body[start:end]):
                    if max(a, b, c) >= len(transformed):
                        raise fmt.FormatError("DFF triangle index exceeds vertex count")
                    p, q, r = (transformed[i] for i in (a, b, c))
                    ux, uy, uz = (y-x for x, y in zip(p, q))
                    vx, vy, vz = (y-x for x, y in zip(p, r))
                    nz = ux*vy-uy*vx
                    if nz > 1e-6 and hypot(uy*vz-uz*vy, uz*vx-ux*vz) < .7*nz:
                        triangles.append((p, q, r))
    if not counts:
        raise fmt.FormatError("DFF has no supported clump")
    sockets = road_sections(triangles) if inspect_road and not diagnostics else None
    return {"counts": dict(counts), "textures": sorted(textures, key=lambda t: (t.casefold(), t)),
            "diagnostics": sorted(diagnostics), "root_origins": origins,
            "bounds": fmt.extrema(points), "hull": fmt.convex_hull(p[:2] for p in points),
            "sockets": sockets}
