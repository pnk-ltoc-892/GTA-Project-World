"""The ground of a city block, drawn for the place itself: every house has its own shaped plot with lawn, path, drive and fence
(pe_house_plots.py), and the rest of the block has the neighbourhood's own yard surface.

Only surfaces listed in config/neighbourhoods.json are used. Every ground triangle of a block is shared out between its
plots; the parts inside a plot are cut along the plot's own lines, so that neighbouring pieces always share whole edges.
"""
from collections import Counter
from math import cos, floor, hypot, sin

SOFT = ("grass", "dirt", "sand", "gard", "forest", "mud", "lawn")
PAVED = ("conc", "carpark", "pave", "tarmac")
HARD = {"grass": 9, "lawn": 9, "gard": 9, "forest": 9, "dirt": 6, "mud": 6, "stones": 6, "gravel": 6, "pavebsand": 4, "sand": 33}  # collision surface by a word in the texture's name; else concrete
SMALLEST = 5e-4
WALL = "concretenewb256"  # sides of terraces
DEEP, LIP = .35, .01  # how far the edge of a plot goes on below the ground, and how far it stands above it, so that no line of sky shows
STEP = .05  # an edge lower than this has the look of the ground beside it, a higher one is a low wall
OPEN = "desgreengrass"  # what our own open land looks like
COUNTRY = {"sa-countryside", "sa-desert", "upstate-liberty", "cheyenne-frostwater"}  # towns in open country


def flat(poly):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(poly, poly[1:]+poly[:1])))/2


def split(poly, a, b):
    """A convex polygon cut by the line a>b: (left part, right part)."""
    side = [(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]) for p in poly]
    left, right = [], []
    for i, p in enumerate(poly):
        j = (i+1) % len(poly)
        if side[i] >= 0:
            left.append(p)
        if side[i] <= 0:
            right.append(p)
        if side[i]*side[j] < 0:
            t = side[i]/(side[i]-side[j])
            m = p[0]+(poly[j][0]-p[0])*t, p[1]+(poly[j][1]-p[1])*t
            left.append(m)
            right.append(m)
    return left, right


def carve(pieces, shape):
    """Pieces shared between the inside of a convex anticlockwise shape and the outside: (inside, outside)."""
    x0, x1 = min(p[0] for p in shape), max(p[0] for p in shape)
    y0, y1 = min(p[1] for p in shape), max(p[1] for p in shape)
    inside, outside = [], []
    for poly in pieces:
        if max(p[0] for p in poly) <= x0 or min(p[0] for p in poly) >= x1 or max(p[1] for p in poly) <= y0 or min(p[1] for p in poly) >= y1:
            outside.append(poly)
            continue
        cut, rest = [], poly
        for a, b in zip(shape, shape[1:]+shape[:1]):
            rest, away = split(rest, a, b)
            if len(away) > 2 and flat(away) > SMALLEST:
                cut.append(away)
            if len(rest) < 3 or flat(rest) <= SMALLEST:
                rest = None
                break
        if rest:
            inside.append(rest)
            outside += cut
        else:
            outside.append(poly)
    return inside, outside


def uppermost(triangles):
    """[(triangle, [pieces])] of ground whose layers lie on each other, such as a pavement over a meadow: every place once, with its highest layer."""
    out = []
    for n, tri in enumerate(triangles):
        left = [[p[:2] for p in anticlockwise(tri)]]
        box = [f(p[k] for p in tri) for f in (min, max) for k in (0, 1)]
        for m, other in enumerate(triangles):
            if m == n or max(p[0] for p in other) <= box[0] or min(p[0] for p in other) >= box[2] or max(p[1] for p in other) <= box[1] or min(p[1] for p in other) >= box[3]:
                continue
            under, left = carve(left, [p[:2] for p in anticlockwise(other)])
            for poly in under:
                middle = sum(p[0] for p in poly)/len(poly), sum(p[1] for p in poly)/len(poly)
                mine, its = (sum(w*q[2] for w, q in zip(weights(t, middle), t)) for t in (tri, other))
                if (mine, -n) > (its, -m):
                    left.append(poly)
        if left:
            out.append((tri, left))
    return out


def anticlockwise(shape):
    return shape if sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(shape, shape[1:]+shape[:1])) > 0 else shape[::-1]


def weights(tri, p):
    (ax, ay), (bx, by), (cx, cy) = (q[:2] for q in tri)
    d = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
    u, v = ((by-cy)*(p[0]-cx)+(cx-bx)*(p[1]-cy))/d, ((cy-ay)*(p[0]-cx)+(ax-cx)*(p[1]-cy))/d
    return u, v, 1-u-v


def plane(top, x, y):
    """Height of a terrace, given as z = ax+by+c."""
    return top[0]*x+top[1]*y+top[2]


def hard(texture):
    return next((n for word, n in HARD.items() if word in texture), 4)


def filler(rule, lots, ground, done={}):
    """(texture, dictionary, units for one repeat, light) of a neighbourhood's own yards."""
    key = rule["name"], rule.get("yard"), id(ground)
    if key in done:
        return done[key]
    count = Counter()
    for v in lots.values():
        if v["main"]["district"] in rule["districts"]:
            for name, n in v["surfaces"]:
                if name and (rule.get("yard") == name or "yard" not in rule and "hood" not in name and any(w in name for w in (PAVED if rule.get("paved") else SOFT))):
                    count[name] += n
    name = rule["yard"] if "yard" in rule else count.most_common(1)[0][0]
    rows = [f for f in ground.faces if f[2] == name]
    file = holder(name, Counter(f[3] for f in rows))
    def scale(f):
        (a, b, _), (s, t, _) = f[0], f[1]
        return hypot(b[0]-a[0], b[1]-a[1])/max(1e-3, hypot(t[0]-s[0], t[1]-s[1]))
    big = sorted(map(scale, rows))
    tone = lambda k: tuple(sorted(c[i] for f in rows for c in f[k])[len(rows)*3//2] for i in range(4))
    done[key] = name, file, max(2., min(20., big[len(big)//2])), tone(4), tone(5)
    return done[key]


def holder(texture, files, inside=None):
    """The dictionary to take a ground texture from: the one used most that really holds it. Some original ground gets its texture
    from the parent of its dictionary, which a new model with the same dictionary would not."""
    if inside is None:
        from pe_topview import book
        inside = lambda file: {t.lower() for t in book(file)}
    order = [f for f, _ in files.most_common()]
    return next((f for f in order if texture.lower() in inside(f)), order[0])


def used_in(ground, done={}):
    """The textures of a city's ground."""
    if id(ground) not in done:
        done[id(ground)] = ground, {f[2] for f in ground.faces}
    return done[id(ground)][1]


def pieces_of(poly, plot, lines):
    """A part of the terrain cut along the lines of a plot."""
    done = [poly]
    a, b, c, d = plot.rect
    for axis, values in enumerate(lines):
        for q in values:
            one, two = (plot.world(q, c-9), plot.world(q, d+9)) if axis == 0 else (plot.world(a-9, q), plot.world(b+9, q))
            done = [part for p in done for part in split(p, one, two) if len(part) > 2 and flat(part) > SMALLEST/100]
    return done


def keeps(area, built=1., sparse=0.):
    """Whether the land between the plots of an area stays as the terrain draws it: open land, and country towns, whose blocks are
    meadow and wood. Blocks of a real city are paved or mown between the plots,
    unless their plots cover less than the share "sparse" of them. "between": "terrain" or "yard" decides otherwise."""
    if "between" in area:
        return area["between"] == "terrain"
    if "yard" in area:
        return False  # its ground was chosen by hand
    return not area.get("build", True) or area["city"] in COUNTRY or built < sparse


def surfaces(city, areas, sources, pieces, styles, fences, water=None, terrain_look=None, sparse=0., original=()):
    """(ground pieces taken out, faces, land by block). Pieces: (number, piece, three points) of the terrain outside the roads.
    terrain_look(number): (texture, dictionary, units for one repeat, day, night) of a terrain triangle, for what is left of it beside a plot.
    original: triangles of the original's own ground. It stays; plots marked "over" lie on it as a plate, closed down to it all round."""
    from city import inside
    import pe_house_plots as hp
    from pe_yard_mix import TERRAIN, at as ground_at, soft
    between = {int(k): t for k, t in city.get("between", {}).items()}
    places = {int(k): v["shapes"] for k, v in city.get("grounds", {}).items()}  # parks, squares and car parks
    rows = [[p[:2] for p in r] for r in city["plots"]]
    boxes = [(min(p[0] for p in r), min(p[1] for p in r), max(p[0] for p in r), max(p[1] for p in r)) for r in rows]
    def known(area, texture):
        """The texture as its own city uses it; a house from a second city may stand on ground only that city has."""
        first = areas[area]["city"]
        for name in (first, *(n for n in sources if n != first)):
            if texture in used_in(sources[name][1]):
                return filler(dict(areas[area], yard=texture), *sources[name])
        raise ValueError(f"No copied city has the ground texture {texture} of {area}")
    def open_land(area):
        own = areas[area].get("own")  # our own ground of this place, exactly as the terrain draws it
        if not own:
            return known(area, OPEN)
        return own["texture"], own["book"], own["repeat"], (*own["day"], 255), (*own["night"], 255)
    def land_here(number, area):
        """Our own ground at a triangle of the terrain."""
        return terrain_look(number) if terrain_look is not None and "own" not in areas[area] else open_land(area)
    by, lines = {}, {}
    for lot in city["lots"]:
        plot = hp.Plot(lot)
        by.setdefault(lot["plot"], []).append(plot)
        lines[id(plot)] = hp.cuts(plot)
    built = {k: sum(flat(p.corners()) for p in plots)/max(1., flat(rows[k])) for k, plots in by.items()}
    out, faces, land, ground, edges, high, plate = set(), [], Counter(), {}, {}, {}, {}
    def add(k, points, uv, name, stem, day, night, upright=False, part="ground"):
        for i in range(1, len(points)-1):
            pick = (0, i, i+1)
            tri = [points[j] for j in pick]
            if upright or flat([p[:2] for p in tri]) > SMALLEST/100:
                faces.append(dict(p=tuple(tri), uv=tuple(uv[j] for j in pick), texture=name, book=stem, day=(day,)*3, night=(night,)*3, hard=hard(name), plot=k, upright=upright, part=part))
    finished = {*city.get("finished", ())} | {k for k, plots in by.items() if any(p.lot.get("over") for p in plots)}  # the ground of these blocks stays, also where it is ours
    for number, piece, tri in pieces:
        x, y = (sum(q[c] for q in tri)/3 for c in (0, 1))
        k = next((k for k, b in enumerate(boxes) if b[0] <= x <= b[2] and b[1] <= y <= b[3] and inside(x, y, rows[k])), None)
        if k is None or k in finished:
            continue
        corners, area = [tuple(q[:3]) for q in tri], city["kinds"][k]
        def height(p):
            return sum(a*c[2] for a, c in zip(weights(corners, p), corners))
        rest, used = [[p[:2] for p in anticlockwise(corners)]], []
        for plot in by.get(k, ()):
            got, rest = carve(rest, plot.corners())
            used += [(plot, p) for p in got]
        ways = []
        for plot in by.get(k, ()):  # path and drive go on to the pavement where the plot ends before it
            for name in ("path", "drive"):
                r = plot.lot[name]
                if r:
                    got, rest = carve(rest, plot.corners([r[0], r[1], r[2]-3, r[2]]))
                    ways += [(plot, name, p) for p in got]
        laid = []
        for s in places.get(k, ()):
            got, rest = carve(rest, [tuple(p) for p in s["ring"]])
            laid += [(s, p) for p in got]
        natural = terrain_look is not None and "own" not in areas[area] and keeps(areas[area], built.get(k, 0.), sparse)
        if natural and not used and not ways and not laid:
            continue  # nothing of ours on it: the terrain itself stays
        wild = k >= city["closed"] and k not in city.get("old", ())  # not between streets
        if wild and rest and sum(flat(p) for _, p in used)+sum(flat(p) for *_, p in ways) < .02*flat([c[:2] for c in corners]):
            continue  # open land keeps its own ground
        if water is not None and min(q[2] for q in tri) < water and not used and not ways:
            continue  # a canal and its banks
        out.add((number, piece))
        land[k] += flat([c[:2] for c in corners])
        for i in range(floor(min(q[0] for q in tri)/10), floor(max(q[0] for q in tri)/10)+1):
            for j in range(floor(min(q[1] for q in tri)/10), floor(max(q[1] for q in tri)/10)+1):
                ground.setdefault((i, j), []).append(corners)
        for plot, poly in used:
            style = styles[areas[plot.lot["area"]]["plot_style"]]
            for part in pieces_of(poly, plot, lines[id(plot)]):
                at = [plot.local(*p) for p in part]
                kind = hp.cover(plot, sum(p[0] for p in at)/len(at), sum(p[1] for p in at)/len(at))
                texture = ground_at(plot, style, kind, sum(p[1] for p in at)/len(at))
                own = texture == TERRAIN  # drawn as the land around it, so that no edge shows
                name, stem, repeat, day, night = land_here(number, plot.lot["area"]) if own else known(plot.lot["area"], texture)
                add(k, [(*p, plot.height(*p, height(p))) for p in part], [(u/repeat, v/repeat) for u, v in (part if own else at)], name, stem, day, night)
                border(edges.setdefault(id(plot), {}), [(*p, plot.height(*p, height(p)), height(p)) for p in part], dict(texture=name, book=stem, day=day, night=night, repeat=repeat))
        for plot, kind, poly in ways:
            name, stem, repeat, day, night = known(plot.lot["area"], ground_at(plot, styles[areas[plot.lot["area"]]["plot_style"]], kind, 0.))
            add(k, [(*p, height(p)) for p in poly], [(u/repeat, v/repeat) for u, v in (plot.local(*p) for p in poly)], name, stem, day, night)
        for s, poly in laid:
            name, stem, repeat, day, night = known(area, s["texture"])
            x, y, way, wide, long = s.get("frame") or (0., 0., 0., repeat, repeat)  # marked bays lie along their own row
            add(k, [(*p, height(p)) for p in poly], [(((p[0]-x)*cos(way)+(p[1]-y)*sin(way))/wide, ((p[1]-y)*cos(way)-(p[0]-x)*sin(way))/long) for p in poly], name, stem, day, night)
        name, stem, repeat, day, night = terrain_look(number) if natural else open_land(area) if wild else known(area, areas[area].get("yard") or between.get(k) or styles[areas[area]["plot_style"]]["lawn"][0])
        for poly in rest:
            add(k, [(*p, height(p)) for p in poly], [(p[0]/repeat, p[1]/repeat) for p in poly], name, stem, day, night)
    for k, plots in by.items():
        for plot in plots:
            if not plot.lot.get("over"):
                continue
            style, lawn = styles[areas[plot.lot["area"]]["plot_style"]], areas[plot.lot["area"]].get("yard")
            lawn = lawn or next((t for t in styles[areas[plot.lot["area"]]["plot_style"]]["lawn"] if t != TERRAIN), OPEN)
            shapes = [("plot", plot.corners())]+[(name, plot.corners([r[0], r[1], r[2]-3, r[2]])) for name in ("path", "drive") if (r := plot.lot[name])]  # path and drive go on to the pavement
            reach = [p for _, ring in shapes for p in ring]
            x0, y0, x1, y1 = (f(p[c] for p in reach) for f, c in ((min, 0), (min, 1), (max, 0), (max, 1)))
            near = [t for t in original if max(p[0] for p in t) > x0 and min(p[0] for p in t) < x1 and max(p[1] for p in t) > y0 and min(p[1] for p in t) < y1 and flat([p[:2] for p in t]) > SMALLEST]
            for corners, rest in uppermost(near):
                height = lambda p: sum(a*c[2] for a, c in zip(weights(corners, p), corners))
                for what, ring in shapes:
                    got, rest = carve(rest, ring)
                    for poly in got:
                        land[k] += flat(poly)
                        plate[id(plot)] = plate.get(id(plot), 0.)+(flat(poly) if what == "plot" else 0.)
                        for part in pieces_of(poly, plot, lines[id(plot)]) if what == "plot" else [poly]:
                            at = [plot.local(*p) for p in part]
                            v = sum(p[1] for p in at)/len(at)
                            texture = ground_at(plot, style, hp.cover(plot, sum(p[0] for p in at)/len(at), v), v) if what == "plot" else ground_at(plot, style, what, 0.)
                            name, stem, repeat, day, night = known(plot.lot["area"], lawn if texture == TERRAIN else texture)
                            top = [(*p, plot.height(*p, height(p)) if what == "plot" else height(p)+hp.PLATE) for p in part]
                            add(k, top, [(u/repeat, w/repeat) for u, w in at], name, stem, day, night)
                            if what == "plot":
                                border(edges.setdefault(id(plot), {}), [(*p, height(p[:2])) for p in top], dict(texture=name, book=stem, day=day, night=night, repeat=repeat))
            for i in range(floor(x0/10), floor(x1/10)+1):
                for j in range(floor(y0/10), floor(y1/10)+1):
                    high.setdefault((i, j), []).extend(near)
    for k in sorted(finished & set(places)):  # a park or square on finished ground: its walks and paving lie on top, the meadow between them stays
        paved = [tuple(p) for s in places[k] if not soft(s["texture"]) for p in s["ring"]]
        if not paved:
            continue
        x0, y0, x1, y1 = (f(p[c] for p in paved) for f, c in ((min, 0), (min, 1), (max, 0), (max, 1)))
        near = [t for t in original if max(p[0] for p in t) > x0 and min(p[0] for p in t) < x1 and max(p[1] for p in t) > y0 and min(p[1] for p in t) < y1 and flat([p[:2] for p in t]) > SMALLEST]
        for corners, rest in uppermost(near):
            for plot in by.get(k, ()):
                _, rest = carve(rest, plot.corners())
                for r in (plot.lot[name] for name in ("path", "drive") if plot.lot[name]):
                    _, rest = carve(rest, plot.corners([r[0], r[1], r[2]-3, r[2]]))
            for s in places[k]:
                got, rest = carve(rest, [tuple(p) for p in s["ring"]])
                if soft(s["texture"]):
                    continue
                name, stem, repeat, day, night = known(city["kinds"][k], s["texture"])
                x, y, way, wide, long = s.get("frame") or (0., 0., 0., repeat, repeat)
                for p in got:
                    land[k] += flat(p)
                    add(k, [(*q, sum(a*c[2] for a, c in zip(weights(corners, q), corners))+hp.PLATE) for q in p], [(((q[0]-x)*cos(way)+(q[1]-y)*sin(way))/wide, ((q[1]-y)*cos(way)-(q[0]-x)*sin(way))/long) for q in p], name, stem, day, night)
    bare = [(plot.lot["front"], round(plate.get(id(plot), 0.)/flat(plot.corners()), 2)) for plots in by.values() for plot in plots if plot.lot.get("over") and plate.get(id(plot), 0.) < .98*flat(plot.corners())]
    if bare:
        raise ValueError(f"Plots on original land that has holes: {bare[:5]}")
    def terrain(x, y):
        tops = [sum(a*c[2] for a, c in zip(w, tri)) for tri in high.get((floor(x/10), floor(y/10)), ()) if min(w := weights(tri, (x, y))) > -1e-4]
        if tops:
            return max(tops)
        for tri in ground.get((floor(x/10), floor(y/10)), ()):
            w = weights(tri, (x, y))
            if min(w) > -1e-4:
                return sum(a*c[2] for a, c in zip(w, tri))
        return None
    for k, plots in by.items():
        for plot in plots:
            def finished(x, y):
                z = terrain(x, y)
                return None if z is None else plot.height(x, y, z)
            for points, uv, look in hp.fence_faces(plot, fences, finished):
                name, stem, _, day, night = known(plot.lot["area"], look["texture"])
                add(k, points, uv, name, stem, day, night, True, "fence")
            paving = plot.lot.get("ground")  # the low wall is made of the yard's own concrete
            name, stem, _, day, night = known(plot.lot["area"], paving["apron"] if paving else areas[plot.lot["area"]].get("wall") or WALL)
            faces += [dict(f, plot=k, front=tuple(plot.lot["front"])) for f in sealed(edges.get(id(plot), {}).values(), dict(texture=name, book=stem, day=day, night=night, repeat=4.))]
    return out, faces, land


def border(edges, part, look):
    """Keep the sides of a plot's pieces that no other piece of the plot shares: its edge. part: (x, y, finished height, height of the land)."""
    for p, q in zip(part, part[1:]+part[:1]):
        key = frozenset((round(r[0], 2), round(r[1], 2)) for r in (p, q))
        if len(key) == 2 and edges.pop(key, None) is None:
            edges[key] = p, q, look


def sealed(edges, wall):
    """The edge of a plot, closed down into the ground along the very corners of its pieces: where the plot does not end level with the
    land a low wall, facing outward where the land lies lower and inward where it lies higher; elsewhere a thin strip that is seen from
    both sides. Without it a line of sky shows between the two, also where both have the same height."""
    rows = []
    for p, q, own in edges:
        dp, dq = p[2]-p[3], q[2]-q[3]
        thin = max(abs(dp), abs(dq)) < STEP
        look = own if thin else wall
        long = hypot(q[0]-p[0], q[1]-p[1])/look["repeat"]
        for sign in (1, -1):
            if not thin and max(sign*dp, sign*dq) <= 0:
                continue
            a, b = (p, q) if sign > 0 else (q, p)
            corners = []
            for r, along in ((a, 0.), (b, long)):
                top = max(r[2:])+LIP if thin else r[2] if sign > 0 else max(r[2:])
                low = min(r[2:])-DEEP
                corners.append(((*r[:2], low), (*r[:2], top), (along, low/look["repeat"]), (along, top/look["repeat"])))
            (al, at, ual, uat), (bl, bt, ubl, ubt) = corners
            for tri, uv in (((al, bl, bt), (ual, ubl, ubt)), ((al, bt, at), (ual, ubt, uat))):
                rows.append(dict(p=tri, uv=uv, texture=look["texture"], book=look["book"], day=(look["day"],)*3, night=(look["night"],)*3, hard=hard(look["texture"]), upright=True, part="thin" if thin else "wall"))
    return rows


def undrawn(lots, faces):
    """What was planned for the plots and is missing in their faces: (fence pieces planned, drawn, fronts of the plots whose edge is not closed all round)."""
    import pe_house_plots as hp
    fences, edge = sum(f["part"] == "fence" for f in faces), {}
    for f in faces:
        if f["part"] in ("thin", "wall"):
            a, b = f["p"][:2]
            edge.setdefault(f["front"], {})[round(a[0]+b[0], 2), round(a[1]+b[1], 2)] = hypot(a[0]-b[0], a[1]-b[1])  # both sides of a strip count once
    open_ = []
    for r in lots:
        a, b, c, d = hp.Plot(r).rect
        share = sum(edge.get(tuple(r["front"]), {}).values())/2/(b-a+d-c)
        if share < .9:  # a corner on the pavement or in open land is cut off
            open_.append((r["front"], round(share, 2)))
    return sum(len(r.get("fence") or ()) for r in lots), fences/hp.FACES, open_
