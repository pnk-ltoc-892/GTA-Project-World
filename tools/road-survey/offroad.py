"""Off-road tracks: routes, climbs, ends and how they join roads. Writes offroad.json."""
from collections import Counter, defaultdict
from math import acos, degrees, dist, floor, hypot
from multiprocessing import Pool

from classes import TRACK
from common import World, index, ROOT, is_held, place, quantiles as Q, save
from network import by, chains, major, near, nodes
from profiles import profiles


def tile_work(cell):
    """Track texture area, near and away from traffic links."""
    i, j = cell
    world = World((i*500, j*500, i*500+500, j*500+500))
    seen, area = set(), defaultdict(float)
    for faces in world.cells.values():
        for f in faces:
            if id(f) in seen or not TRACK.search(f[3]):
                continue
            seen.add(id(f))
            a, b, c = f[:3]
            up = ((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
            x, y = (a[0]+b[0]+c[0])/3, (a[1]+b[1]+c[1])/3
            if up > .1 and floor(x/500) == i and floor(y/500) == j:
                area[floor(x/50), floor(y/50), f[3]] += up
    return dict(area)


def main():
    out = {}
    rows = [r for r in profiles() if r["type"] == "track" and "width" in r]
    print("textures", Counter(r["surface"] for r in rows).most_common(20))
    t = defaultdict(list)
    for r in rows:
        t[r["place"]].append(r)
    out["places"] = {p: dict(km=round(sum(r["length"] for r in v)/1000, 1), width=Q([r["width"] for r in v], (.1, .5, .9)), textures=Counter(r["surface"] for r in v).most_common(3), tilt=Q([abs(r["tilt"])*100 for r in v], (.5, .9))) for p, v in t.items() if len(v) > 20}
    for p, v in out["places"].items():
        print(p, v)
    # whole track routes: join chains whose major type is track
    routes = []
    for p in chains():
        if major(p) != "track":
            continue
        zs = [by[a, b]["z"] for a, b in zip(p, p[1:]) if (a, b) in by]
        ln = sum(dist(nodes[a][1:3], nodes[b][1:3]) for a, b in zip(p, p[1:]))
        if ln > 100 and len(zs) > 3 and not is_held(*nodes[p[0]][1:3]):
            ups = sum(max(0, b-a) for a, b in zip(zs, zs[1:]))
            downs = sum(max(0, a-b) for a, b in zip(zs, zs[1:]))
            turn = 0
            last = None
            for a, b in zip(zs, zs[1:]):
                s = b-a
                if abs(s) > .6 and last is not None and s*last < 0:
                    turn += 1
                if abs(s) > .6:
                    last = s
            routes.append((ln, max(zs)-min(zs), (ups+downs)/ln*100, turn/ln*100, round(nodes[p[0]][1]), round(nodes[p[0]][2]), place(*nodes[p[0]][1:3])))
    out["routes"] = dict(count=len(routes), length=Q([r[0] for r in routes]), height_range=Q([r[1] for r in routes]), climb_and_fall_per_100=Q([r[2] for r in routes]), reversals_per_100=Q([r[3] for r in routes]), examples=sorted(routes, reverse=True)[:12])
    print("routes", out["routes"])
    # joins with roads
    joins = []
    for n in near:
        ts = [(m, by.get((n, m))) for m in near[n]]
        tr = [(m, r) for m, r in ts if r and r["type"] == "track"]
        rd = [(m, r) for m, r in ts if r and r["type"] in ("road", "street", "highway")]
        if not tr or not rd or is_held(*nodes[n][1:3]):
            continue
        m, r = tr[0]
        u = [(nodes[k][1]-nodes[n][1], nodes[k][2]-nodes[n][2]) for k in (m, rd[0][0])]
        c = (u[0][0]*u[1][0]+u[0][1]*u[1][1])/(hypot(*u[0])*hypot(*u[1])+1e-9)
        ang = degrees(acos(max(-1, min(1, c))))
        path, at = [n, m], 0
        while at < 60 and len(near[path[-1]]) == 2:
            q = next(iter(near[path[-1]]-{path[-2]}), None)
            if q is None or q in path:
                break
            at += dist(nodes[path[-1]][1:3], nodes[q][1:3])
            path.append(q)
        seq = [by[a, b] for a, b in zip(path, path[1:]) if (a, b) in by]
        joins.append(dict(x=round(nodes[n][1]), y=round(nodes[n][2]), place=place(*nodes[n][1:3]), through=len(ts) == 2, angle=round(min(ang, 180-ang)), road=rd[0][1]["surface"], road_width=rd[0][1]["width"], road_type=rd[0][1]["type"], track=[q["surface"] for q in seq][:4], widths=[q.get("width") for q in seq][:4],
                          grade=round(abs(seq[0]["z"]-rd[0][1]["z"])/max(5, dist((seq[0]["x"], seq[0]["y"]), (rd[0][1]["x"], rd[0][1]["y"])))*100, 1) if seq else None, same_model=bool(seq) and seq[0]["model"] == rd[0][1]["model"]))
    out["joins"] = dict(count=len(joins), continue_same_line=sum(j["through"] for j in joins), side_angle=Q([j["angle"] for j in joins if not j["through"]]), first_grade=Q([j["grade"] for j in joins if j["grade"] is not None]), first_width=Q([j["widths"][0] for j in joins if j["widths"] and j["widths"][0]]),
                        road_surfaces=Counter(j["road"] for j in joins).most_common(15), examples=joins[::max(1, len(joins)//14)])
    print("joins", {k: v for k, v in out["joins"].items() if k != "examples"})
    for j in out["joins"]["examples"]:
        print("  ", j)
    ends = [(round(nodes[n][1]), round(nodes[n][2]), place(*nodes[n][1:3])) for n in near if len(near[n]) == 1 and (r := by.get((n, next(iter(near[n]))))) and r["type"] == "track"]
    out["ends"] = ends
    print("ends", len(ends), ends[:10])
    cells = sorted({(floor(x/500), floor(y/500)) for x, y in index(ROOT).execute("select x,y from placement where is_lod=0 and interior in (0,13) and category in ('road','bridge','terrain')")})
    with Pool(8) as pool:
        got = list(pool.imap(tile_work, cells, chunksize=4))
    links = {(floor(r["x"]/50)+a, floor(r["y"]/50)+b) for r in profiles() for a in (-1, 0, 1) for b in (-1, 0, 1)}
    total, away = Counter(), Counter()
    for g in got:
        for (i, j, tex), a in g.items():
            total[place(i*50, j*50)] += a
            if (i, j) not in links:
                away[place(i*50, j*50)] += a
    out["track_area"] = {p: [round(a), round(away[p])] for p, a in total.most_common()}
    print("track surface area and part away from traffic links", out["track_area"])
    save("offroad.json", out)


if __name__ == "__main__":
    main()
