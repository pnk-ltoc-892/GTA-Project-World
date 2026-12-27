"""Sort measured models into types, from shape and textures first and names second: sort_models.py"""
from collections import Counter
from functools import lru_cache
import re

from city import ROOT, index, load, save, settings

NATURE = re.compile(r"_fir_|^fir|foliage|branch|(?<!s)(?<!peach)tree|palm|bush|veg_|plant|hedge|grass(?!.*build)|flower|cedar|pine|elm|oak|locust|fern|ivy|weed|cactus|kb_|planter|pot_|ash1|hazel|log")
ROADS = re.compile(r"road|hiway|highway|freeway|rdsup|crossing|_rd|slip|ramp|overpass|flyover|junct")
WATER = re.compile(r"water|seabed|sea_|pool_|canal|fount")
LIGHTS = re.compile(r"lamp|light|traf|bollard.*light|streetl|lite|nitlit|_nt\b|neon")
SIGNS = re.compile(r"sign|bill|_ads?\d*\b|advert|poster|banner|logo|flag|awning|canopy|graf")
WIRES = re.compile(r"wire|cable|telegraph|telgr|telpole|tele_?pole|power|elec|pylon|gay_tele")
FENCE = re.compile(r"fence|fnce|railing|rail(?!.*way)|barrier|gate|barb|mesh|fen\b|hoard|wall(?!.*build)")
TRAIN = re.compile(r"railw|trainl|traint|rltrak|rail_|metro|train|trax|station")
ROOF = re.compile(r"roof|aircon|vent|aerial|antenn|dish|chimney|skylight|helipad|gutter|pipe")
SHADE = re.compile(r"shad(?!y)|alpha|decal|dirt(?!.*road)|litter|rubbish|overlay|_a\b")
USES = [  # building use, by name or texture
    ("house", r"hous|villa|mansion|bungalow|hse|home|cuntw|sanpedro|melrose.*house|rich|lae2_?house|ganghous|glenp|compfukhouse|tract"),
    ("apartments", r"apart|aprt|tenem|tower_?block|project|prosjmt|motel|condo|flats|resid"),
    ("hotel", r"hotel|\bhtl|inn\b"),
    ("garage or fuel", r"garage|petrol|gas_?station|fuel|carwash|autoshop|tyre|mechanic|modshop|carpark|parking|cpark"),
    ("industrial", r"ware|factory|indus|dock|crane|tank|silo|depot|shed|hangar|refin|container|crate|scrap|yard|plant\d|chem"),
    ("public", r"church|school|hosp|police|cop|fire_?st|library|city_?hall|court|museum|stad|cinema|theat|conf|gym|station|temple|cathed|observ|bank|prison"),
    ("shop", r"shop|store|market|mall|burger|pizza|cluck|donut|food|diner|cafe|bar\b|club|tattoo|barber|binco|sub_?urban|liquor|laundr|strip|restaur|retail"),
    ("office", r"office|tower|sky|corp|plaza|fighot|downt|glass|financ|laskyscrap|block")]
GROUND = re.compile(r"grass|sand|dirt|rock|cliff|mud|soil|desert|beach|bush|leaves|scrub|gravel")
PAVED = re.compile(r"road|pave|kerb|curb|sidew|tar_|concretenewb|asphalt|carpark|crossing|hiway|freew|slab|walk|junction|patio|tile")


def share(v, pattern):
    total = sum(a for _, a in v["textures"]) or 1
    return sum(a for t, a in v["textures"] if pattern.search(t))/total


THINGS = re.compile(r"submarine|freighter|scrapile|brdge|brig_|brdg|railbr|mystery?sgn|sign\d*$|rocks?\d|cntnr|continr|boxcar|train|tram|monorail|circus|_carn_|jump|ramp|quarry|belt|conv|digger|excav|bulldoz|crane|logs?\d|escape|fire_?esc|firees|scaff|radar|dish|wreck|junk\w*car|"
                    r"plane\d|aircraft|heli|yt_|yacht|galleon|pirate|pirtshp|tanker|barge|ferry\d|planter|plantbox|stadiumland|landbi|trailer(?!_large)|rubble|debris|cemet|grave|statue|monum|pump\b|oilp")
LEAVES = re.compile(r"(?<!s)(?<!peach)tree|bra?nch|leaf|leaves|elmdead|_bark|foliage|fir_|pine(?!apple)|bush")
FREIGHT = re.compile(r"frate|contain(?!er_h)|cargo")


@lru_cache(None)
def names_in(asset):
    """Texture names of a dictionary."""
    from struct import error
    import pe_world_formats as fmt
    row = index(ROOT).execute("select path,byte_offset,stored_bytes from asset where id=?", (asset,)).fetchone()
    try:
        with (ROOT/row[0]).open("rb") as f:
            f.seek(row[1] or 0)
            return {fmt.name(bytes(fmt.child(native, 1))[8:40]).lower() for tag, _, native in fmt.chunks(fmt.child(f.read(row[2]), 0x16)) if tag == 0x15}
    except (fmt.FormatError, error, IndexError, ValueError, TypeError):
        return set()


def textured(v, above):
    """Share of the surface whose texture really exists."""
    have = set().union(*(names_in(a) for a in (v["txd"], above.get(v["dictionary"])) if a))
    total = sum(a for _, a in v["textures"]) or 1
    return round(sum(a for t, a in v["textures"] if t in have)/total, 2)


def physical():
    """Models the game can knock over or break, from data/object.dat."""
    text = (ROOT/"game/data/object.dat").read_text("latin-1")
    return {l.split(",")[0].split()[0].lower() for l in text.splitlines() if l.strip() and l[0] not in ";*#"}


def kind(v, loose):
    if "unread" in v:
        return "unknown", "", "model cannot be read"
    n = v["name"]
    w, d, h = (v["high"][k]-v["low"][k] for k in range(3))
    small, big = min(w, d), max(w, d)
    if v["walls"]+v["up"] < .3*w*d and big > 12 and v["covered"] < .3 and v["section"] != "tobj" and not re.search(r"nitelite|nitlite|_nt\d*$|night|neon|nite", n):
        return ("fence or wall" if FENCE.search(n) else "detail layer"), "", "thin parts spread over a block"
    way = ROADS.search(n) or re.search(r"river|drain|tun\d|tunn|land\d|coast|canal|storm|sewer|under|bridge|brij|pier\d|dock\d|jetty|rnway|runway|subway|sbwy|tunl|contnr|cntner|container|crate|cargo|frate|hway|mount|cliff|contcr|billb|scaff|ship\b|boat|stairs?\b|steps", n)
    closed = v["tall"] >= .25 and v["walls"] >= .5*(small+big)*min(h, 6) and h >= 2.6 and small >= 3
    green, paved = share(v, GROUND), share(v, PAVED)
    if v["section"] == "tobj" or "nightlight" in v["dictionary"] or v["faces"] < 3 and h > 30 or re.search(r"nitelite|nitlite|_nt\d*$|night|neon|nite", n):
        return "night light", "", "shown only at some hours, or named as lights"
    if n in loose and big < 12:
        if LIGHTS.search(n):
            return "street object", "lamp or signal", "listed as a loose object"
        return ("plant", "", "listed as a loose object") if NATURE.search(n) else ("street object", "loose object", "listed as a loose object")
    if (NATURE.search(n) or v["category"] == "vegetation") and not closed or v["category"] == "vegetation":
        return "plant", "", "name"
    if share(v, LEAVES) > .5:
        return "plant", "", "tree textures"
    if WIRES.search(n) and v["tall"] < .3:
        return "street object", "pole or wires", "name"
    if SHADE.search(n) and h < 6 and v["tall"] < .4:
        return "overlay", "", "name and flat shape"
    if TRAIN.search(n) and not closed:
        return "railway", "", "name"
    if closed and v["outward"] < .45:
        return "interior", "", "its walls face inwards"
    if closed and share(v, re.compile("trail_wall|trail_side")) > .3:
        return "building", "house", "trailer home"
    if closed and (THINGS.search(n) or share(v, FREIGHT) > .3):
        return "structure", "", "name or freight textures"
    if closed and green+paved < .75 and not way:
        low = v["covered"]-v["tall"]
        text = n+" "+" ".join(t for t, _ in v["textures"][:8])
        use = next((u for u, p in USES if re.search(p, n)), None) or next((u for u, p in USES if re.search(p, text)), "unsorted")
        if small < 5 and big < 9:
            return "small structure", use, "closed walls, hut size"
        if h >= 45 and small >= 12:
            use = "high-rise"
        if use == "unsorted":  # nothing in the names: say only what the shape shows
            use = "small building" if w*d < 420 and h < 13 else "large low building" if h < 13 and w*d > 1500 else "low building" if h < 13 else "mid-height building"
        if v["roof"] < 2.6:
            return "small structure", use, "closed walls, very low"
        return ("building with ground" if low > .35 and w*d > 900 else "building"), use, "closed walls and a roof"
    if SIGNS.search(n) and big < 40:
        return "sign", "", "name"
    if LIGHTS.search(n) and big < 25:
        return "street object", "lamp or signal", "name"
    if ROOF.search(n) and big < 60:
        return "roof part", "", "name"
    if WATER.search(n):
        return "water", "", "name"
    if FENCE.search(n) and green+paved < .6:
        return "fence or wall", "", "name"
    if ROADS.search(n) or paved > .5 and big > 25 and v["up"] > v["walls"]:
        return "road or paving", "", "name or surface"
    if green > .35 and big > 25 or re.search(r"hill|cliff|terrain|land|mount|beach", n) and big > 25:
        return "ground", "", "surface"
    if big > 25 and v["up"] > 1.2*v["walls"]:
        return "road or paving", "", "large and flat"
    if small < 1.2 and big > 4 and h < 9:
        return "fence or wall", "", "long and thin"
    if big < 10:
        return "street object", "other", "small"
    return "structure", "", "none of the other types"


def parents():
    """Dictionaries that borrow textures from another: {child: asset of the parent}."""
    db, out = index(ROOT), {}
    for child, parent in db.execute("select lower(child),lower(parent) from txd_parent"):
        row = db.execute("select id from asset where stem=? and lower(coalesce(member,path)) like '%.txd'", (parent,)).fetchone()
        if row:
            out[child] = row[0]
    return out


def main():
    models, loose = load("models.json"), physical()
    fixes = {n: (t, u) for t, uses in settings().get("corrections", {}).items() for u, names in uses.items() for n in names.split()}
    above = parents()
    for v in models.values():
        v["type"], v["use"], v["why"] = kind(v, loose)
        if v["name"] in fixes:
            t, u = fixes[v["name"]]
            v["type"], v["use"], v["why"] = v["type"] if t == "same" else t, u, "checked by eye"
        if v["type"].startswith("building"):
            v["textured"] = textured(v, above)
            if v["textured"] < .6:
                v["type"], v["why"] = "unfinished model", "most of its textures are missing"
    save("models.json", models)
    print(Counter(v["type"] for v in models.values()).most_common())
    print(Counter(v["use"] for v in models.values() if v["type"].startswith("building")).most_common())


if __name__ == "__main__":
    main()
