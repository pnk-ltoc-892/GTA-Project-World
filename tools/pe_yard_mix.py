"""Which ground every house gets: a mix of concrete, pathway, gravel, lawn and our own terrain, another one than its neighbours have.

Owner's rule of 2026-12-29: never one brown layer round every house. Houses of towns and farmland change between concrete, pathway,
terrain and combinations of them; cities are mostly concrete, in different textures. The surfaces and combinations are in
config/yard_mixes.json. An area's "ground" decides otherwise: "country", "city", or "style" for the neighbourhood's single yard surface.
"""
from collections import Counter
from functools import lru_cache
from math import hypot
from pathlib import Path
from random import Random
import json

from pe_yard_ground import COUNTRY, flat

BOOK = Path(__file__).resolve().parents[1]/"config/yard_mixes.json"
NEAR = 60.  # houses closer than this should not have the same ground
TERRAIN = "terrain"
DRIVES = .25  # share of houses in towns and farmland that get a drive where there is room
BUILT = .35  # share of a city block its plots must cover before the land between them is paved too
GARDEN = .2  # share of city houses whose neighbourhood has gardens that keep some lawn


@lru_cache(maxsize=1)
def book():
    return json.loads(BOOK.read_text("utf-8"))


def kind(area):
    """"country" for towns and farmland, "city", or "style" where the old single surface stays."""
    return area.get("ground") or ("country" if area["city"] in COUNTRY else "city")


def surfaces(area):
    """The surfaces an area may use: those of the city its yards are copied from."""
    known, style = book()["surfaces"], area.get("plot_style", "").split("/")[0]
    return known.get(style) or known.get(area["city"])


def even(textures):
    """The textures that make no broad stripes when they are repeated over a large area, such as a square ("banded" in config/yard_mixes.json)."""
    return [t for t in textures if t not in book()["banded"]]


def soft(texture):
    """Whether garden plants may grow on a surface."""
    return texture == TERRAIN or any(w in texture for w in ("grass", "lawn", "dirt", "mud"))


def choose(area, style, lot, others):
    """{"mix", "front", "back", "path", "drive", "apron"} of a house, or None where the neighbourhood's style decides. others: houses with ground already."""
    have, what = surfaces(area), kind(area)
    if what == "style" or not have:
        return None
    dice = Random(f"ground {lot['source']} {lot['front']}")
    mixes = book()[what]
    if what == "city" and not style.get("paved") and have["grass"] and dice.random() < GARDEN:
        mixes = book()["garden"]
    near = [o["ground"] for o in others if o.get("ground") and hypot(o["front"][0]-lot["front"][0], o["front"][1]-lot["front"][1]) < NEAR]
    seen = Counter(g["mix"] for g in near), Counter(t for g in near for t in {g["front"], g["back"]} if t != TERRAIN)
    mixes = [m for m in mixes if all(have.get(m[k].split()[0]) or m[k] == TERRAIN for k in ("front", "back", "path", "drive"))]
    m = dice.choices(mixes, [m["share"]/(1+3*seen[0][m["name"]]) for m in mixes])[0]
    picked = {}
    def texture(name, avoid=()):
        if name == TERRAIN:
            return TERRAIN
        if name not in picked:
            group = have[name.split()[0]]
            rows = [t for t in group if t not in avoid] or group
            picked[name] = dice.choices(rows, [1/(1+3*seen[1][t]) for t in rows])[0]
        return picked[name]
    front = texture(m["front"])
    back = texture(m["back"], (front,))
    path = texture(m["path"], (front,))
    if path == front:  # a path must stand out from its yard
        path = next((t for group in ("paving", "concrete") for t in have[group] if t != front), path)
    return dict(mix=m["name"], front=front, back=back, path=path, drive=texture(m["drive"]), apron=texture("concrete"))


def paving(settings, kinds, lots, blocks, town, styles):
    """{block number: surface between its plots} for the city blocks that are built up; the others keep their green. town: numbers of the blocks between streets."""
    from pe_house_plots import Plot
    rules, full = {a["name"]: a for a in settings["areas"]}, Counter()
    for r in lots:
        full[r["plot"]] += flat(Plot(r).corners())
    rows = {n: between(rules[kinds[n]], styles[rules[kinds[n]]["plot_style"]], n) for n in town if full[n] > BUILT*flat([p[:2] for p in blocks[n]])}
    return {n: t for n, t in rows.items() if t}


def between(area, style, number):
    """Surface of the land between the plots of a city block, another one from block to block, or None for the neighbourhood's own."""
    have = surfaces(area)
    if kind(area) != "city" or not have or "yard" in area or not area.get("build", True):
        return None
    dice = Random(f"between {area['name']} {number}")
    if not style.get("paved") and dice.random() < .25:
        return None  # some blocks keep the lawn of their neighbourhood
    return dice.choice(even(have["concrete"]+have["paving"][:1]) or have["concrete"])


def ways(area, style, ground):
    """The style with its share of paths and drives. A house with a mix always gets its path, also in towns whose originals have none."""
    drive = style.get("drive_share", 0)
    if not ground:
        return dict(style, drive=drive)
    return dict(style, no_path=False, drive=max(drive, DRIVES if kind(area) == "country" else 0))


def misplaced(lots, blocks, between, objects, street=lambda x, y: None):
    """Plants that would grow out of concrete, paving or a path: numbers in objects. Street trees on the pavement are not meant."""
    from city import inside
    from pe_house_plots import Plot, cover
    plots, out = [(Plot(r), r) for r in lots if r.get("ground")], []
    hard = [(min(p[0] for p in blocks[int(k)]), min(p[1] for p in blocks[int(k)]), max(p[0] for p in blocks[int(k)]), max(p[1] for p in blocks[int(k)]), [p[:2] for p in blocks[int(k)]]) for k, t in between.items() if not soft(t)]
    every = [Plot(r) for r in lots]
    for n, o in enumerate(objects):
        if o["type"] != "plant":
            continue
        x, y = o["at"][:2]
        near = lambda p: abs(x-p.x) < 110 and abs(y-p.y) < 110 and p.holds(x, y)
        mine = next((p for p, _ in plots if near(p)), None)
        if mine:
            u, v = mine.local(x, y)
            if cover(mine, u, v) != "lawn" or not soft(at(mine, None, "lawn", v)):
                out.append(n)
        elif any(a < x < c and b < y < d and inside(x, y, ring) for a, b, c, d, ring in hard) and not any(map(near, every)) and not street(x, y):
            out.append(n)
    return out


def zone(plot, kind_, v):
    """Name of the ground at a depth v of a plot, from what pe_house_plots.cover says lies there."""
    return kind_ if kind_ != "lawn" else "front" if v < plot.pad[2] else "back"


def at(plot, style, kind_, v):
    """The texture that lies at a place of a plot."""
    ground = plot.lot.get("ground")
    if ground:
        return ground[zone(plot, kind_, v)]
    return plot.lot["lawn"] if kind_ == "lawn" else style[kind_]


def sameness(lots, most=.45):
    """Areas of ten houses and more in which one ground lies round too many of them. Houses without a mix of their own don't count."""
    out, by = [], {}
    for r in lots:
        if r.get("ground"):
            by.setdefault(r["area"], []).append((r["ground"]["mix"], r["ground"]["front"], r["ground"]["back"]))
    for area, rows in by.items():
        ground, n = Counter(rows).most_common(1)[0]
        if len(rows) >= 10 and n > most*len(rows):
            out.append((area, ground[0], n, len(rows)))
    return out
