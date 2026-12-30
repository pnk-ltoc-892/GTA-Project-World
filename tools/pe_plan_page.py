"""A page that shows a planned city from above, each area beside the real place it copies: pe_plan_page.py <region>

Needs city.json from pe_neighbourhood_plan.py. Writes analysis/regions/<region>/plan/index.html and its pictures. They hold
game art, so they stay on this computer.
"""
from collections import Counter
from functools import lru_cache
from html import escape
from multiprocessing import Pool
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
import pe_neighbourhoods as hoods  # noqa: E402
import pe_region_complete as build  # noqa: E402
import pe_road_cut as cut  # noqa: E402
import pe_world_formats as fmt  # noqa: E402
from pe_neighbourhood_plan import cities, towns_of  # noqa: E402
from pe_simple_png import png  # noqa: E402
from pe_topview import View  # noqa: E402

HIDDEN = {"ground", "road or paving", "water", "interior", "night light", "overlay", "unfinished model"}


@lru_cache(1)
def world(region):
    settings, city, roads, plan = build.load(ROOT, region)
    out, faces, _ = build.yards(ROOT, settings, city, roads, plan)
    base = [tuple(q[:3] for q in p) for n, k, p in build.pieces(roads, plan) if (n, k) not in out]
    return settings, city, roads, faces, base


def models(view, rows):
    """Draw placed models: (model, place, rotation)."""
    a, b, c, d = view.box
    near = [r for r in rows if a-40 < r[1][0] < c+40 and b-40 < r[1][1] < d+40]
    shapes = hoods.meshes({r[0] for r in near})
    for m, at, quat in near:
        faces, book = shapes.get(m, ((), ""))
        for corners, texture in faces:
            view.face([fmt.transform(q[:3], at, quat) for q in corners], [q[3:5] for q in corners], texture, book, [q[5] for q in corners])


def ours(region, box, scale):
    _, city, roads, faces, base = world(region)
    cut.use(roads["area"].get("looks"))  # the region's own road surfaces, not the standard ones
    view = View(box, scale)
    seen = lambda pts: max(p[0] for p in pts) > box[0] and min(p[0] for p in pts) < box[2] and max(p[1] for p in pts) > box[1] and min(p[1] for p in pts) < box[3]
    for f in roads["faces"]:
        if seen(f["p"]):
            view.face(f["p"], f["uv"], *cut.LOOKS[f["look"]][:2])
    for f in faces:
        if seen(f["p"]):
            view.face(f["p"], f["uv"], f["texture"], f["book"], f["day"])
    for p in base:
        if seen(p):
            view.face(p, ((0, 0),)*3, "", "", flat=(84, 112, 62))
    models(view, [(o["model"], o["at"], o["quat"]) for o in city["objects"]])
    return view


def original(name, box, scale):
    _, places, ground = cities([name])[name]
    view = View(box, scale)
    for f in ground.faces:
        if any(box[0] < p[0] < box[2] and box[1] < p[1] < box[3] for p in f[0]):
            view.face(*f[:5])
    models(view, [(p["model"], p["pos"], p["quat"]) for p in places.values() if p["type"] not in HIDDEN])
    return view


def draw(job):
    file, kind, name, box, scale = job
    (ours if kind == "ours" else original)(name, box, scale).save(file)
    return file


def frame(points, room=22, most=230):
    """A box round some places; around their middle when they are spread out."""
    xs, ys = sorted(p[0] for p in points), sorted(p[1] for p in points)
    x, y = (xs[0]+xs[-1])/2, (ys[0]+ys[-1])/2
    if max(xs[-1]-xs[0], ys[-1]-ys[0]) > most:
        x, y = max(((sum(abs(p[0]-q[0]) < most/2 and abs(p[1]-q[1]) < most/2 for q in points), p) for p in points))[1]
    r = min(most, max(xs[-1]-xs[0], ys[-1]-ys[0]))/2+room
    return x-r, y-r, x+r, y+r


def main(region):
    settings, city, *_ = build.load(ROOT, region)
    folder = ROOT/"analysis/regions"/region/"plan"
    folder.mkdir(parents=True, exist_ok=True)
    known = {n: v[0] for n, v in cities(towns_of(settings)).items()}
    jobs, cards = [], []
    for n, a in enumerate(settings["areas"]):
        lots = [r for r in city["lots"] if r["area"] == a["name"]]
        if not lots:
            continue
        mine, theirs = frame([r["front"] for r in lots]), frame([known[a["city"]][r["source"]]["line"] for r in lots])
        jobs += [(str(folder/f"a{n}.png"), "ours", region, mine, 560/(mine[2]-mine[0])), (str(folder/f"b{n}.png"), "original", a["city"], theirs, 560/(theirs[2]-theirs[0]))]
        what = Counter(known[a["city"]][r["source"]]["main"]["use"] for r in lots).most_common(3)
        cards.append(f"<section><h2>{escape(a['name'].capitalize())}</h2><p>{escape(a['like'])}. {len(lots)} lots: {', '.join(f'{c} {escape(u)}' for u, c in what)}.</p>"
                     f"<div><figure><img src='a{n}.png' alt=''><figcaption>Our plan</figcaption></figure><figure><img src='b{n}.png' alt=''><figcaption>The real place</figcaption></figure></div></section>")
    xs, ys = [p[0] for r in city["plots"] for p in r], [p[1] for r in city["plots"] for p in r]
    x0, y0, x1, y1 = min(xs)-20, min(ys)-20, max(xs)+20, max(ys)+20
    strips = [(str(folder/f"s{k}.png"), "ours", region, (x0+(x1-x0)*k/4, y0, x0+(x1-x0)*(k+1)/4, y1), 1600/(x1-x0)) for k in range(4)]
    with Pool(5) as pool:
        pool.map(draw, strips+jobs, 1)
    whole = "".join(f"<img src='s{k}.png' alt=''>" for k in range(4))
    (folder/"index.html").write_text(f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>{escape(settings['title'])}</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1200px;margin:2rem auto;padding:0 1rem;background:#f6f5f2;color:#222}}
.all{{display:flex}}.all img{{width:25%}}section div{{display:flex;gap:12px}}figure{{margin:0;flex:1}}figure img{{width:100%}}figcaption{{color:#555}}h2{{margin:2rem 0 0}}p{{margin:.2rem 0 .6rem}}
</style><h1>{escape(settings['title'])}</h1><p>Seen from above. Each area copies one real neighbourhood, with its houses, yards and plants.</p><div class="all">{whole}</div>{''.join(cards)}</html>""", "utf-8")
    print(folder/"index.html")


if __name__ == "__main__":
    main(sys.argv[1])
