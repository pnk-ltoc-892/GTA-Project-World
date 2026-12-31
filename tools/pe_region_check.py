"""Check a staged region in one pass by decoding the packaged files themselves."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from io import BytesIO
from math import floor, hypot
from pathlib import Path
from struct import unpack_from
import json
import pickle

import pe_world_formats as fmt
from pe_history import need
from pe_region_surfaces import Bins, finished_faces, index, upward
from pe_region_terrain import installed_extras, region_config, standing_walls, wall_below, without_decks
from pe_road_geometry import col_triangles, render_triangles
from pe_where import game as game_folder

LIMITS = dict(img=512)


def decode(package, coverage):
    """Placed render and collision triangles from the package's region files."""
    paths = [package/"payload"/p for p in coverage["regions"]["files"]]
    spots, lods, render, solid, surfaces = {}, {}, {}, {}, Counter()
    for path in paths:
        if path.suffix == ".ipl":
            rows = list(fmt.ipl(path.read_bytes(), lambda *a: None))
            for row in rows:
                spots[row.authored_name] = row.position
                if row.lod >= 0:
                    lods[row.authored_name] = rows[row.lod].authored_name
    for path in paths:
        if path.suffix != ".img":
            continue
        data = path.read_bytes()
        for _, name, start, size in fmt.img_directory(BytesIO(data), len(data)):
            raw = data[start:start+size]
            if name.endswith(".dff"):
                render[name[:-4]] = render_triangles(raw)
            else:
                for title, _, _, offset, _ in fmt.col(raw):
                    solid[title] = col_triangles(raw, offset, title)
                    faces = offset+4+unpack_from("<I", raw, offset+100)[0]
                    surfaces.update(raw[faces+8*n+6] for n in range(len(solid[title])))
    def place(meshes):
        return {n: [tuple(tuple(a+b for a, b in zip(p, spots[n])) for p in f) for f in fs] for n, fs in meshes.items()}
    return spots, lods, place(render), place(solid), surfaces


def geometry(root, region, plan, decoded, stem, rule):
    """Rules about the shape of one planned piece of ground."""
    _, lods, render, solid, _ = decoded
    solid = {n: f for n, f in solid.items() if n.startswith(stem)}
    key = lambda p: tuple(round(v*128) for v in p)
    face = lambda f: min((f[i], f[(i+1) % 3], f[(i+2) % 3]) for i in range(3))
    def once(faces):  # fading layers repeat the triangle they lie on
        return list({face(tuple(map(key, f))): f for f in faces}.values())
    near = {n: once(f) for n, f in render.items() if n.startswith(stem)}
    rule("every tile has collision and a distant copy", set(near) == set(solid) and all(lods.get(n) == "lod"+n and len(once(render["lod"+n])) == len(f) for n, f in near.items()), f"{len(near)} tiles")
    drawn = {(n, face(tuple(map(key, f)))) for n, fs in near.items() for f in fs}
    solid_faces = {(n, face(tuple(map(key, (f[0], f[2], f[1]))))) for n, fs in solid.items() for f in fs}
    rule("collision matches what is drawn", drawn == solid_faces, f"{len(drawn ^ solid_faces)} of {len(drawn)} triangles differ")
    ours, edges = Bins(), defaultdict(list)
    for faces in near.values():
        for f in faces:
            ours.add(f)
            for a, b in zip(f, (*f[1:], f[0])):
                edges[key(a), key(b)].append(1)
    repeated = sum(len(v) > 1 for v in edges.values())
    border = {tuple(sorted(e)) for e in edges if (e[1], e[0]) not in edges}
    rule("no overlapping or doubled triangles", repeated == 0, f"{repeated} repeated edges")
    # Open edges inside the region would show as cracks; the rim and the river bed's outer side are expected.
    rim = {tuple(sorted((key((*a, plan["rim"].get(a, 0)))[:2], key((*b, plan["rim"].get(b, 0)))[:2]))) for a, b in plan["rim_segments"]}
    step, (ox, oy) = plan["step"], plan["origin"]
    stray = []
    finished = Bins()
    box = region["box"]
    around = (box[0]-60, box[1]-60, box[2]+60, box[3]+60)
    models = without_decks(finished_faces(root, around)[0]+installed_extras(root, around, region.get("keep_existing", ()), region.get("join_regions", False)), region.get("landings", ()))
    if plan.get("bridges") or plan.get("objects"):
        from pe_inner_gaps import without_raised
        models, decks = without_raised(models, plan["bridges"], plan["objects"])
        if region.get("also"):
            from pe_inner_gaps import without_buried, without_seabed
            node = lambda x, y: (round((x-ox)/step), round((y-oy)/step))
            models = without_seabed(models, lambda x, y: node(x, y) in plan["domain"])
            near = {(a+i, b+j) for a, b in plan["land"] for i in (-1, 0, 1) for j in (-1, 0, 1)}
            models = without_buried(models, lambda x, y: node(x, y) in near and plan["shore"].get(node(x, y), 0) > 18)
        above = Bins()
        for f in decks:
            if upward(f):
                above.add(f)
        low = [k for k in plan["land"] for x, y in [(ox+k[0]*step, oy+k[1]*step)] for z, _ in ours.heights(x, y) if any(z-3 < h < z+.3 for h, _ in above.heights(x, y))]
        rule("ground stays below bridges", len(low) <= .01*len(plan["land"]), f"{len(low)} points too high")
    walls = standing_walls(models) if region.get("far_banks_stand") else {}
    for pid, _, title, faces in models:
        if {title, pid} & set(region.get("do_not_join", ())):
            continue
        for f in faces:
            if upward(f):
                finished.add(f)
    for a, b in border:
        x, y, z = ((p+q)/256 for p, q in zip(a, b))
        if tuple(sorted((a[:2], b[:2]))) in rim or z < -.6:
            continue
        beside = [(x+i, y+j) for i in (-1.5, 1.5) for j in (-1.5, 1.5)]
        if all(any(True for _ in ours.heights(*p)) or any(True for _ in finished.heights(*p)) for p in beside):
            continue
        if wall_below(walls, x, y, max(a[2], b[2])/128+2):
            continue  # our ground ends against a finished wall
        stray.append((round(x), round(y), round(z, 1)))
    rule("no cracks or open edges above water", len(stray) <= 12, f"{len(stray)} short open edges {sorted(stray)}")
    flat = {tuple(sorted((a[:2], b[:2]))) for a, b in border}
    joined = sum(e in flat for e in rim)
    def closed(e):  # a hairline seam between two finished models, with ground on both sides
        x, y = ((p+q)/256 for p, q in zip(*e))
        return all(any(True for _ in finished.heights(x+i, y+j)) or any(True for _ in ours.heights(x+i, y+j)) for i in (-1.5, 1.5) for j in (-1.5, 1.5))
    joined += sum(closed(e) for e in rim-flat)
    loose = [tuple(round((p+q)/256) for p, q in zip(*e)) for e in sorted(rim-flat) if not closed(e)]
    rule("finished edges are joined", joined >= .97*len(rim), f"{joined} of {len(rim)} edge pieces, not joined at {loose[::max(1, len(loose)//8)]}")
    steps = []
    for (a, b) in plan["rim_segments"]:
        m = (a[0]+b[0])/2, (a[1]+b[1])/2
        length = hypot(b[0]-a[0], b[1]-a[1])
        nx, ny = (b[1]-a[1])/length, -(b[0]-a[0])/length
        for s in (.15, -.15):
            # Follow each side's own slope to the edge, so steep banks are not taken for steps.
            mine, inner = ([z for z, _ in ours.heights(m[0]+s*q*nx, m[1]+s*q*ny)] for q in (1, 2))
            theirs, outer = ([z for z, _ in finished.heights(m[0]-s*q*nx, m[1]-s*q*ny)] for q in (1, 2))
            if mine and theirs:
                here = 2*mine[0]-inner[0] if inner else mine[0]
                there = theirs+([2*t-o for t in theirs for o in outer])
                steps.append((min(abs(h-t) for h in (here, mine[0]) for t in there), round(m[0]), round(m[1])))
    steps.sort()
    bumps = [s for s in steps if s[0] > .6]
    rule("no steps where new meets finished ground", len(bumps) <= .02*len(steps), f"{len(steps)} places, median {steps[len(steps)//2][0] if steps else 0:.2f}, {len(bumps)} above 0.6 {bumps[-4:]}")
    holes, covered, over = [], 0, 0
    for k in plan["land"]:
        x, y = ox+k[0]*step+.3, oy+k[1]*step+.3
        mine, theirs = [z for z, _ in ours.heights(x, y)], [z for z, _ in finished.heights(x, y)]
        covered += bool(mine)
        over += bool(mine) and any(h > min(mine)-5 for h in theirs)  # sea bed buried deeper than this is harmless
        if not mine and not theirs:
            holes.append((round(x), round(y)))
    rule("no holes in the land", len(holes) <= 5, f"{covered} sample points covered, {len(holes)} holes {holes[:5]}")
    rule("new ground does not overlap finished ground", over <= 5, f"{over} overlapping samples")
    z = plan["z"]
    def grade(k):
        return max((abs(z[k]-z[n])/step for n in ((k[0]+1, k[1]), (k[0], k[1]+1)) if n in z), default=0)
    route = sorted(grade(k) for k in plan["routes"])
    steep = sum(g > .2 for g in route)
    rule("reserved roads and rail stay gentle", steep <= .06*len(route), f"{len(route)} points, median {route[len(route)//2] if route else 0:.1%}, {steep} above 20%")
    level = defaultdict(list)
    for k, site in plan["sites"].items():
        level[site].append(grade(k))
    rule("building sites are level", all(sorted(v)[int(.9*len(v))] < .03 for v in level.values()), {s: f"{sum(g < .03 for g in v)/len(v):.0%} level" for s, v in level.items()})


def check(root, name):
    region, recipe = region_config(root, name)
    folder = root/"analysis/regions"/name
    staged = json.loads((folder/"staged.json").read_text())
    package = need(root/staged["package"], root)
    manifest = json.loads((package/"manifest.json").read_text())
    with (folder/"plan.pickle").open("rb") as handle:
        plan = pickle.load(handle)
    stem = "".join(p[:3] for p in name.split("-"))
    decoded = decode(package, manifest["coverage"])
    surfaces = decoded[4]
    results = []
    def rule(title, passed, detail):
        results.append(dict(check=title, passed=bool(passed), detail=detail))
    if plan.get("keep_cells"):
        cells = plan["keep_cells"]
        region = dict(region, keep_existing=lambda x, y: (floor(x/62.5), floor(y/62.5)) in cells, join_regions=True, far_banks_stand=True)
    geometry(root, region, plan, decoded, stem, rule)
    known = {m["surface"] for path in (root/"config/recipes").glob("*.json") for m in json.loads(path.read_text()).get("materials", {}).values()}
    rule("collision surfaces come from the recipe", set(surfaces) <= known, dict(surfaces))
    texts = [p for p in (package/"payload").rglob("*.ipl")]
    current = json.loads((root/"analysis/active_construction_receipt.json").read_text())
    live = json.loads((root/"analysis"/current["receipt"]).read_text())["files"]
    count = lambda ps: sum(1 for p in ps for t in p.read_text("ascii").splitlines() if t.count(",") == 10)
    added = count(texts)
    installed = count(game_folder(root)/p for p in live if p.endswith(".ipl"))
    registry = (package/"payload/data/gta.dat").read_text("latin1").splitlines()
    imgs = sum(t.strip().upper().startswith("IMG ") for t in registry)
    rule("engine limits", added <= installed+500 and imgs < LIMITS["img"] and len(texts) < 1000, f"{added} project placements, {installed} installed now, {imgs} of {LIMITS['img']} archives")
    from pe_water_release import LIST_LIMIT, list_entries, rectangles
    water = package/"payload/data/water.dat"
    present = rectangles((water if water.exists() else game_folder(root)/"data/water.dat").read_bytes())
    waiting = [q for q in region.get("water", ()) if not any(q[0] < c and a < q[2] and q[1] < d and b < q[3] for a, b, c, d in present)]
    used = list_entries(present+waiting)
    rule("water list has room", used <= LIST_LIMIT, f"{used} of {LIST_LIMIT} entries; above the limit the game draws spikes or a black screen, so run pe_water_release.py water-tidy")
    ids = [r[2] for p in (package/"payload").rglob("*.ide") for r in fmt.ide(p.read_bytes(), lambda *a: None)]
    stock = {r[0] for r in index(root).execute("select distinct model_id from ide")}
    rule("model numbers are free", len(ids) == len(set(ids)) and not stock & set(ids), f"{len(ids)} project models")
    (folder/"check.json").write_text(json.dumps(results, indent=1))
    for r in results:
        print("PASS" if r["passed"] else "FAIL", "|", r["check"], "|", r["detail"])
    return all(r["passed"] for r in results)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("region")
    raise SystemExit(0 if check(Path(__file__).resolve().parents[1], parser.parse_args().region) else 1)
