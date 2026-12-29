"""The surfaces of every city as the road builder needs them, and the yards and fences as the plot builder needs them: yards.py [city ...]

For each kind of road, its pavement and its crossings: texture, dictionary, units for one repeat, direction, day and night light.
For each neighbourhood: lawn, path, drive, paved edge, and which sides have which fence. Every texture is taken from where it
really lies in that city, so the builder finds it there. See-through textures are left out: the builder draws solid faces only.
Writes data/city-rules/surfaces.json and config/neighbourhood_styles.json (read by pe_neighbourhoods.py after the settings made by hand).
"""
from collections import Counter, defaultdict
from functools import lru_cache
from math import hypot
from multiprocessing import Pool
import json
import pickle
import re
import sys

from base import CITIES, NAMES, OUT, ROOT, TOWNS, cached, keep, kept, load, mid, places, q, save, survey, workers
import pe_house_study as H
import pe_neighbourhoods as N
import pe_world_formats as fmt
from pe_region_surfaces import index

SOFT = re.compile(r"grass|dirt|sand|gard|forest|mud|lawn|law?hus|grs|earth|mulch|gravel")
HEDGE, BOARDS = re.compile(r"hedge|ivy"), re.compile(r"board|wood|plank|timber|picket|fence")
CROSS = re.compile(r"cross|xing|zebra")
NOT_YARD = re.compile(r"hedge|fence|wall|kerb|curb|shadow|window|door|roof|water|brick|line$|parking|road|_rd|crossing|snpedtest|hiway|highway|freew")
HARD_WORDS = re.compile(r"conc|pave|slab|path|drive|tarmac|carpark|ground256|tile|flag|cobb|stone|brick|plaz|asph|cement|floor")


def facts(w, h, px):
    """What one texture shows: solid, plain, kind, step, rgb."""
    full = [p for p in px if p]
    if len(full) < .02*len(px):
        return dict(solid=False, plain=False, kind="hard", step=99)
    n = 8
    sums = [[[0, 0, 0, 0] for _ in range(n)] for _ in range(2)]
    for i, p in enumerate(px):
        if p:
            y, x = divmod(i, w)
            for band in (sums[0][x*n//w], sums[1][y*n//h]):
                band[0] += p[0]
                band[1] += p[1]
                band[2] += p[2]
                band[3] += 1
    r, g, b = (sum(v[i] for v in sums[0])/len(full) for i in range(3))
    step = max(abs(v[i]/v[3]-(r, g, b)[i]) for part in sums for v in part if v[3] for i in range(3))
    kind = "green" if g > r*1.03 and g > b*1.25 else "earth" if r > b*1.28 else "hard"
    return dict(solid=len(full) > .98*len(px), plain=step < 13, kind=kind, step=round(step), rgb=(round(r), round(g), round(b)))


@lru_cache(None)
def pages(asset):
    """Facts of every texture in one dictionary; each dictionary is read only once."""
    from models import textures
    return {name: facts(*t) for name, t in textures(asset).items()}


@lru_cache(None)
def assets(book):
    return [a for (a,) in index(ROOT).execute("select id from asset where stem=? and member like '%.txd' order by priority desc", (book,))]


@lru_cache(None)
def look(texture, book):
    """What a texture's picture shows. None if it can't be read. Names mislead: "sjmhoodlawn41" is a pavement.

    plain: no strip, line or kerb along an edge, so it can cover a yard; kind: green, earth or hard."""
    return next((pages(a)[texture] for a in assets(book) if texture in pages(a)), None)


def solid(texture, book):
    """Whether a texture has no holes. None if it can't be read."""
    hit = look(texture, book)
    return hit and hit["solid"]


def slopes(face):
    """(du/dx, du/dy, dv/dx, dv/dy) of a face."""
    (a, b, c), (s, t, r) = face[0], face[1]
    x1, y1, x2, y2 = b[0]-a[0], b[1]-a[1], c[0]-a[0], c[1]-a[1]
    d = x1*y2-x2*y1
    if abs(d) < 1e-4:
        return None
    return tuple(((t[k]-s[k])*w2-(r[k]-s[k])*w1)/d for k in (0, 1) for w1, w2 in ((y1, y2), (-x1, -x2)))


def tone(rows, k):
    """Usual light of faces: the middle of every colour channel."""
    return [mid([c[i] for f in rows for c in f[k]]) for i in range(3)] if rows else None


def measured(ground, spots):
    """Texture facts from (x, y, z, dx, dy, width) places where it lies along a road."""
    along, across, turned, books, faces = [], [], 0, Counter(), []
    for x, y, z, dx, dy, w in spots:
        hit = ground.at(x, y, z+1, z-1)
        if not hit:
            continue
        f = ground.faces[hit[1]]
        g = slopes(f)
        if not g:
            continue
        u, v = abs(g[0]*dx+g[1]*dy), abs(g[2]*dx+g[3]*dy)
        us, vs = abs(-g[0]*dy+g[1]*dx), abs(-g[2]*dy+g[3]*dx)
        if max(u, v) < 1e-3:
            continue
        turned += u > v
        along.append(1/max(u, v))
        across.append((vs if u > v else us)*w)
        books[f[3]] += 1
        faces.append(f)
    if len(faces) < 6:
        return None
    n = len(faces)
    return dict(book=books.most_common(1)[0][0], period=mid(along, 1), turned=turned > .6*n, full=mid(across) is not None and mid(across) < 1.4, day=tone(faces, 4), night=tone(faces, 5), seen=n)


def roads(city, ground):
    """{kind: facts} for highway, street, road, track, pavement and crossing."""
    name, known = NAMES[city], load("textures.json")[city]
    mine = [r for r in cached("profiles.pickle", None) if r["city"] == name]
    if not mine:  # places outside the named cities
        boxes = [p["at"] for p in places(city)]
        cells = {(int(x//150), int(y//150)) for x, y in boxes}
        mine = [r for r in cached("profiles.pickle", None) if (int(r["x"]//150), int(r["y"]//150)) in cells]
    out = {}
    for kind in ("highway", "street", "road", "track"):
        count = Counter()
        for r in mine:
            if r["type"] == kind and r.get("surface"):
                count[r["surface"]] += r["length"]
        rows = []
        for texture, n in count.most_common(5):
            spots = [(r["x"]-r["dy"]*o, r["y"]+r["dx"]*o, r["z"], r["dx"], r["dy"], r.get("width") or 10) for r in mine if r["type"] == kind and r.get("surface") == texture for o in (2., -2.)][:900]
            got = measured(ground, spots)
            if got:
                rows.append(dict(texture=texture, share=round(n/sum(count.values()), 2), width=mid([r["width"] for r in mine if r["type"] == kind and r.get("surface") == texture and "width" in r]), **got))
        if rows:
            out[kind] = rows[:3]
    count, spots = Counter(), defaultdict(list)
    for r in mine:
        if r["type"] == "street" and r.get("width"):
            for side in (1, -1):
                o = side*(r["width"]/2+2)
                x, y = r["x"]-r["dy"]*o, r["y"]+r["dx"]*o
                hit = ground.at(x, y, r["z"]+1, r["z"]-1)
                if hit and ground.faces[hit[1]][2] in known["pavement"]:
                    t = ground.faces[hit[1]][2]
                    count[t] += 1
                    spots[t].append((x, y, r["z"], r["dx"], r["dy"], 5))
    rows = [dict(texture=t, share=round(n/sum(count.values()), 2), **m) for t, n in count.most_common(4) if (m := measured(ground, spots[t][:900]))]
    if rows:
        out["pavement"] = rows[:3]
    cross = Counter()
    for f in ground.faces:
        if CROSS.search(f[2]) and not solid(f[2], f[3]) is False:
            (a, b, c) = f[0]
            cross[f[2], f[3]] += abs((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))/2
    if cross:
        (t, book), _ = cross.most_common(1)[0]
        some = [f for f in ground.faces if f[2] == t][:4000]
        out["crossing"] = [dict(texture=t, book=book, period=20., turned=False, full=False, day=tone(some, 4), night=tone(some, 5), seen=len(some))]
    return out


def fence_looks(city, lots, wanted, have):
    """Every fence texture of the city's houses: how high, how long one repeat, which part of the picture is used."""
    rows = [p for p in places(city) if p["type"] not in N.HOUSES and p["type"] not in ("plant", "street object", "interior", "water")]
    shapes, facts = N.meshes(sorted({p["model"] for p in rows})), defaultdict(lambda: dict(long=[], low=[], high=[], tall=[], books=Counter()))
    for faces, book in shapes.values():
        for c, texture in faces:
            if texture not in wanted:
                continue
            tall = max(x[2] for x in c)-min(x[2] for x in c)
            u, w = ([c[k][i]-c[0][i] for i in (0, 1, 2)] for k in (1, 2))
            n = u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]
            size = hypot(*n)/2
            if size < .05 or abs(n[2])/2/size > .2 or not .4 < tall < 3.5:
                continue
            f = facts[texture]
            low, high = min(c, key=lambda p: p[2]), max(c, key=lambda p: p[2])
            for a, b in ((c[0], c[1]), (c[1], c[2]), (c[2], c[0])):
                run = hypot(a[0]-b[0], a[1]-b[1])
                if run > .5 and abs(a[2]-b[2]) < .25*run and abs(a[3]-b[3]) > .05:
                    f["long"].append(run/abs(a[3]-b[3]))
            f["low"].append(low[4])
            f["high"].append(high[4])
            f["tall"].append(tall)
            f["books"][book] += 1
    out = {}
    for t, f in facts.items():
        if t not in have or len(f["tall"]) < 6 or not f["long"]:
            continue
        see = solid(t, have[t])
        a, b = mid([v % 1 if abs(v) > 1.01 else v for v in f["low"]]), mid([v % 1 if abs(v) > 1.01 else v for v in f["high"]])
        if a is None or abs(a-b) < .15:
            a, b = 1., 0.
        out[t] = dict(texture=t, height=round(min(2.4, max(.5, mid(f["tall"], 1))), 1), repeat=round(max(.8, min(12, mid(f["long"], 1))), 1), shape="hedge" if HEDGE.search(t) else "boards" if BOARDS.search(t) else "wall", v=[round(a, 2), round(b, 2)], solid=see)
    return out


def yards(city, lots, ground):
    """({style: facts}, {fence: look}) for every neighbourhood of a city, and one for each other kind of building."""
    from streets import GROUPS
    have, area = {}, Counter()
    for f in ground.faces:
        have.setdefault(f[2], f[3])
    known = load("textures.json")[city]
    never = set(known["road"])
    seen = lambda t: look(t, have[t]) or dict(solid=False, plain=False, kind="hard", step=99)
    soft = lambda t: seen(t)["kind"] != "hard" and not HARD_WORDS.search(t) or bool(SOFT.search(t)) and not HARD_WORDS.search(t)
    ok = lambda t: bool(t) and t in have and t not in never and not NOT_YARD.search(t) and seen(t)["solid"] and seen(t)["step"] < (18 if soft(t) else 15)
    study = json.loads((ROOT/f"data/city-survey/{city}/house_plots.json").read_text("utf-8")) if (ROOT/f"data/city-survey/{city}/house_plots.json").exists() else {}
    kinds = {t for d in study.values() for s in d["fences"].values() for t, _, _ in s["kinds"]}
    looks, styles = fence_looks(city, lots, kinds, have), {}
    surface = lambda rows: Counter({t: n for v in rows for t, n in v["surfaces"] if ok(t)})
    all_soft = [t for t, _ in surface(lots).most_common() if soft(t)]
    all_hard = [t for t, _ in surface(lots).most_common() if HARD_WORDS.search(t) and not soft(t)] or [t for t in known["pavement"] if ok(t)]
    if not all_hard:
        all_hard = [t for t in ("concretenewb256", "conc_slabgrey_256128", "newpavement") if t in have]
    walls = [t for t in ("concretenewb256", "concretebigb256128", "concretemanky", "stormdrain7", "ws_altz_wall10") if t in have]+[t for t in have if re.search(r"conc.*(wall|256)|wall.*conc", t) and solid(t, have[t]) is not False]+[t for t, r in looks.items() if r["shape"] == "wall" and r["solid"]]
    if not all_hard:
        all_hard = walls[:1]
    by = defaultdict(list)
    for v in lots:
        by[v["main"]["district"]].append(v)
    for d, r in study.items():
        near = surface(by[d])
        lawn = [t for t, n in near.most_common() if soft(t) and n > .08*sum(near.values())][:2]
        first = lambda rows, other: next((t for t, _ in rows if ok(t)), other)
        hard = next((t for t, _ in near.most_common() if HARD_WORDS.search(t) and not soft(t)), all_hard[0] if all_hard else None)
        path = first(r["path"]["textures"], hard)
        paved = not lawn
        pick = lambda *sides: [t for t in dict.fromkeys(t for s in sides for t, _, _ in r["fences"][s]["kinds"]) if t in looks and looks[t]["solid"]][:2]
        front, back = pick("front", "side"), pick("back", "side", "front")
        style = dict(lawn=lawn or [hard], path=path, drive=first(r["drive"]["textures"], path), apron=hard, front=r["fences"]["front"]["share"] if front else 0, side=r["fences"]["side"]["share"] if back else 0, back=r["fences"]["back"]["share"] if back else 0, drive_share=r["drive"]["share"])
        if r["path"]["share"] < .1 and r["drive"]["share"] < .1:
            style["no_path"] = True
        if front and back:
            style["fences"] = dict(front=[f"{city}/{t}" for t in front], back=[f"{city}/{t}" for t in back])
        if paved:
            style["paved"] = True
        style["seen"] = dict(houses=r["houses"], setback=r["setback"], beside=r["beside"], behind=r["behind"], path=r["path"]["share"], path_width=r["path"]["width"], drive_width=r["drive"]["width"], see_through=[t for s in ("front", "side", "back") for t, _, _ in r["fences"][s]["kinds"] if t in looks and looks[t]["solid"] is False][:3])
        styles[f"{city}/{d or 'open land'}"] = style
    for kind in ("homes", "apartments", "shops", "downtown", "industrial", "public"):
        near = surface([v for v in lots if GROUPS.get(v["main"]["use"]) == kind])
        rows = [t for t, n in near.most_common() if n > .05*sum(near.values())]
        mild, hard = [t for t in rows if soft(t)], [t for t in rows if not soft(t)]
        if not rows and not all_hard:
            continue
        base = (hard or all_hard or mild)[0]
        green = kind == "homes" and (mild or all_soft)
        share = sum(n for t, n in near.items() if soft(t))/max(1, sum(near.values()))
        style = dict(lawn=(mild or all_soft)[:2] if green else [base], path=base, drive=base, apron=base, front=0, side=0, back=0, drive_share=0, seen=dict(lots=sum(GROUPS.get(v["main"]["use"]) == kind for v in lots), green=round(share, 2)))
        if not green:
            style["paved"] = True
        homes = [s for k, s in styles.items() if k.startswith(city+"/") and s.get("fences") and "houses" in s["seen"]]
        if kind == "homes" and homes:
            best = max(homes, key=lambda s: s["seen"]["houses"])
            style.update({k: best[k] for k in ("front", "side", "back", "drive_share", "fences")})
        styles[f"{city}/{kind}"] = style
    for s in styles.values():
        s["wall"] = walls[0] if walls else s["apron"]
    opened = next((t for t, _ in surface(lots).most_common() if soft(t)), None)
    return styles, {f"{city}/{t}": {k: v for k, v in r.items() if k != "solid"} for t, r in looks.items() if r["solid"]}, dict(open_land="desgreengrass" if "desgreengrass" in have else opened, see_through=sorted(t for t, r in looks.items() if r["solid"] is False))


def one(city):
    data = pickle.loads((ROOT/f"analysis/neighbourhoods/{city}.pickle").read_bytes())
    ground = N.Ground(data["ground"])
    r = roads(city, ground)
    return city, r, *yards(city, data["lots"], ground)


def merge():
    """The saved cities put together in the two files."""
    done, styles, fences = {}, {}, {}
    for city in CITIES+TOWNS:
        if (OUT/f"cache/surfaces-{city}.pickle").exists():
            r, s, f, more = kept(f"surfaces-{city}.pickle")
            done[city] = dict(roads=r, **more)
            styles |= s
            fences |= f
    save("surfaces.json", done)
    known = load("textures.json")
    made = json.loads((ROOT/"config/neighbourhoods.json").read_text("utf-8"))["cities"]
    road = {t for c in (*(known[c] for c in done), *made.values()) for t in c["road"]}  # what is road anywhere can't be a yard: the check of a finished region looks for that
    for name, s in styles.items():
        city, usual = name.split("/")[0], Counter()
        for other, o in styles.items():
            if other.startswith(city+"/") and bool(o.get("paved")) == bool(s.get("paved")):
                usual.update(t for t in (o["path"], o["wall"], *(o["lawn"] if o.get("paved") else ())) if t not in road)
        swap = lambda t: t if t not in road else usual.most_common(1)[0][0]
        s["lawn"] = [t for t in s["lawn"] if t not in road] or [swap(s["lawn"][0])]
        s.update({k: swap(s[k]) for k in ("path", "drive", "apron", "wall")})
    book = dict(about="Measured by tools/city-rules/yards.py for every finished city; don't edit. Entries of the same name in neighbourhoods.json, made by hand, win.", cities={c: known[c] for c in sorted(done)}, fences=dict(sorted(fences.items())), plots=dict(sorted(styles.items())))
    (ROOT/"config/neighbourhood_styles.json").write_text(json.dumps(book, ensure_ascii=False, indent=1), "utf-8", newline="\n")
    print(len(done), "cities,", len(styles), "styles,", len(fences), "fences")


if __name__ == "__main__":
    if sys.argv[1:] == ["merge"]:
        raise SystemExit(merge())
    todo = sys.argv[1:] or CITIES+TOWNS
    with Pool(min(len(todo), workers(1.3, 2)), maxtasksperchild=1) as pool:
        for city, *rest in pool.imap_unordered(one, todo, chunksize=1):
            keep(f"surfaces-{city}.pickle", tuple(rest))
            print(city, {k: (v[0]["texture"], v[0]["period"]) for k, v in rest[0].items()}, len(rest[1]), "styles", len(rest[2]), "fences", flush=True)
    merge()
