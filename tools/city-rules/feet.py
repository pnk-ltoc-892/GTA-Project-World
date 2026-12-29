"""Where each street object and plant really touches the ground, and which way it reaches: feet.py

A model's origin is often not at its pole. The foot is the middle of its lowest points; the reach is the way from the foot to the
middle of its top. Writes data/city-rules/feet.json: {model name: [foot x, foot y, lowest z, reach x, reach y, height]}.
"""
from collections import Counter
from multiprocessing import Pool

from base import CITIES, ROOT, TOWNS, places, save, workers
import pe_world_formats as fmt
from pe_region_surfaces import index


def one(rows):
    out, files = {}, {}
    for name, path, off, size in rows:
        try:
            if path not in files:
                files[path] = open(ROOT/path, "rb")
            files[path].seek(off or 0)
            pts = []
            for frames, geos, atoms, _ in fmt.dff_clumps(files[path].read(size)):
                for frame, mesh in atoms or [(-1, 0)]:
                    version, g = geos[mesh]
                    pts += [fmt.frame_point(frames, frame if frames else -1, p) for p in fmt.geometry(g, version)[0]]
        except Exception:  # an unreadable model has no foot
            continue
        if not pts:
            continue
        low, high = min(p[2] for p in pts), max(p[2] for p in pts)
        deep = low+max(.15, .06*(high-low))
        a, b = [p for p in pts if p[2] <= deep], [p for p in pts if p[2] >= high-.25*(high-low)]
        m = lambda s, k: (min(p[k] for p in s)+max(p[k] for p in s))/2
        fx, fy = m(a, 0), m(a, 1)
        out[name] = [round(v, 3) for v in (fx, fy, low, m(b, 0)-fx, m(b, 1)-fy, high-low)]
    for f in files.values():
        f.close()
    return out


if __name__ == "__main__":
    from objects import kind
    want = {}
    for c in CITIES+TOWNS:
        for p in places(c):
            if kind(p):
                want[p["name"].lower()] = p["model"]
    db, rows = index(ROOT), []
    for name, m in sorted(want.items()):
        r = db.execute("select a.path,a.byte_offset,a.stored_bytes from ide i join model_binding b on b.ide_id=i.id join asset a on a.id=b.dff_id where i.model_id=? and lower(i.name)=?", (m, name)).fetchone()
        if r:
            rows.append((name, *r))
    n = workers(.2, 2)
    out = {}
    with Pool(n) as pool:
        for part in pool.imap_unordered(one, [rows[k::4*n] for k in range(4*n)]):
            out.update(part)
    save("feet.json", out, None)
    print(len(want), "models,", len(out), "measured")
    for k in ("lamppost1", "lamppost3", "mlamppost", "lamppost2", "streetlamp1", "trafficlight1", "mtraffic1", "cj_traffic_light4", "telgrphpole02", "vegaslampost", "doublestreetlght1", "parkbench1", "fire_hydrant"):
        print(k, out.get(k))
