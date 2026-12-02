"""Build and query a local catalogue derived from the World Inspector index."""
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from hashlib import file_digest, sha256
import json
from math import degrees, atan2, isfinite, hypot, floor
from pathlib import Path, PurePosixPath
import re
import sqlite3
from statistics import median
from struct import error as StructError

import pe_world_formats as fmt
from pe_asset_geometry import mesh_metadata
from pe_world_index import ISSUES, open_index, redirected

SCHEMA_VERSION = 1
GEOMETRY_VERSION = 1
PROFILE_VERSION = 4
CATEGORIES = {
    "road": ("straight", "curve", "junction", "ramp", "bridge", "sidewalk", "shoulder", "unspecified"),
    "terrain": ("flat", "slope", "hill", "cliff", "coastal", "unspecified"),
    "building": ("residential", "commercial", "high-rise", "industrial", "public", "landmark",
                 "parking", "unspecified"),
    "environment": ("vegetation", "street furniture", "water", "decorative", "miscellaneous"),
    "population": ("vehicle", "pedestrian"),
    "support": ("lod", "other"),
}
ROLE_CUES = (
    ("road", "bridge", r"bridge|viaduct|overpass"),
    ("road", "sidewalk", r"sidewalk|pavement|footpath"),
    ("road", "shoulder", r"shoulder|verge"),
    ("road", "junction", r"junction|intersec|crossroad|roundabout"),
    ("road", "ramp", r"ramp|onramp|offramp"),
    ("road", "curve", r"curve|bend"),
    ("road", "straight", r"straight|str8"),
    ("terrain", "coastal", r"beach|shore|coast|seabed"),
    ("terrain", "cliff", r"cliff|rockface"),
    ("terrain", "hill", r"hill|mountain"),
    ("terrain", "slope", r"slope|embankment"),
    ("building", "parking", r"parking|carpark|parkade|grge|garage"),
    ("building", "public", r"hospital|school|police|firestat|library|outhouse"),
    ("building", "landmark", r"monument|statue|landmark"),
    ("building", "industrial", r"warehouse|whouse|factory|industrial|foundry"),
    ("building", "residential", r"house|residen|apartm|tenmnt|tenement|bungalow"),
    ("building", "commercial", r"office|shop|store|mall|hotel|market"),
    ("building", "high-rise", r"skyscraper|highrise|tower"),
    ("environment", "vegetation", r"tree|bush|palm|vegetation|grass|shrub"),
    ("environment", "street furniture", r"lamp|streetlight|bench|bollard|hydrant|trashcan"),
    ("environment", "water", r"water|buoy|fountain|dock|pier"),
    ("environment", "decorative", r"decor|ornament|banner|prop"),
)
ROLE_CUES = tuple((a, b, re.compile(c)) for a, b, c in ROLE_CUES)
ATTACHMENT = re.compile(r"fire.?esc|firescap|balcony|staircase|facade")
SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mesh_cache(
    key TEXT PRIMARY KEY, stamp TEXT NOT NULL, detail TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS profile(
    key TEXT PRIMARY KEY, model_id INTEGER, name TEXT NOT NULL, category TEXT NOT NULL,
    subtype TEXT NOT NULL, eligibility TEXT NOT NULL, width REAL, depth REAL, height REAL,
    basis TEXT NOT NULL, detail TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS profile_role ON profile(category,subtype);
CREATE INDEX IF NOT EXISTS profile_model ON profile(model_id);
CREATE TABLE IF NOT EXISTS usage(
    profile_key TEXT REFERENCES profile(key) ON DELETE CASCADE,
    placement_id INTEGER NOT NULL, PRIMARY KEY(profile_key,placement_id)
);
CREATE TABLE IF NOT EXISTS style(key TEXT PRIMARY KEY,detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS style_usage(
    style_key TEXT REFERENCES style(key) ON DELETE CASCADE,
    profile_key TEXT REFERENCES profile(key) ON DELETE CASCADE,
    count INTEGER NOT NULL, PRIMARY KEY(style_key,profile_key)
);
CREATE INDEX IF NOT EXISTS style_usage_asset ON style_usage(profile_key);
CREATE TABLE IF NOT EXISTS lod_dependency(
    profile_key TEXT REFERENCES profile(key) ON DELETE CASCADE,
    lod_key TEXT REFERENCES profile(key) ON DELETE CASCADE,
    PRIMARY KEY(profile_key,lod_key)
);
CREATE TABLE IF NOT EXISTS correction(
    key TEXT PRIMARY KEY, basis TEXT NOT NULL, category TEXT, subtype TEXT,
    sockets TEXT, note TEXT NOT NULL
);
"""


def dump(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def digest(value):
    return sha256(dump(value).encode("ascii")).hexdigest()


def locator(asset, kind, record=None):
    return [asset["path"].replace("\\", "/").casefold(), asset["member_index"],
            asset["member"], kind, record]


def public_asset(row):
    if row is None:
        return None
    return {"source": locator(row, row["kind"].lstrip(".")), "path": row["path"],
            "archive_member": row["member"], "offset": row["byte_offset"],
            "stored_bytes": row["stored_bytes"]}


def signature(stat):
    return [stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]


def catalogue_path(workspace, index=None):
    directory = Path(workspace).resolve() / "analysis"
    path = directory / "asset_registry.sqlite"
    if directory.exists() and redirected(directory):
        raise ValueError("asset registry requires a real analysis directory")
    db_files = [path, *(path.with_name(path.name+suffix) for suffix in ("-journal","-wal","-shm"))]
    for candidate in db_files:
        if candidate.is_symlink() or (candidate.exists() and (
                redirected(candidate) or candidate.stat().st_nlink != 1 or not candidate.is_file())):
            raise ValueError("asset registry requires regular, unaliased files")
    if index and Path(index).resolve() == path:
        raise ValueError("world index and asset registry must be distinct files")
    return path


def open_registry(path, index=None):
    db = sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            raise ValueError("unsupported asset registry schema")
        meta = dict(db.execute("SELECT key,value FROM meta"))
        if index is not None and dump(signature(Path(index).stat())) != meta.get("index_signature"):
            raise ValueError("world index replaced or changed; run assets-build")
        return db
    except BaseException:
        db.close()
        raise


class MeshCache:
    def __init__(self, workspace, output, assets, stack):
        self.root = workspace / "game"
        self.output = output
        self.assets = assets
        self.stack = stack
        self.handles = {}
        self.directories = {}
        self.stats = {}
        self.counts = Counter()
        self.seen = set()

    def version(self, relative):
        if relative not in self.stats:
            path = (self.root.parent / relative).resolve()
            if not path.is_relative_to(self.root.resolve()):
                raise ValueError(f"asset source outside game: {relative}")
            try:
                stamp = signature(path.stat())
            except OSError:
                stamp = None
            self.stats[relative] = path, stamp
        return self.stats[relative]

    def read(self, row):
        relative = row["path"]
        path, stamp = self.version(relative)
        if stamp is None:
            raise OSError("asset source unavailable")
        size = stamp[2]
        if relative not in self.handles:
            self.handles[relative] = self.stack.enter_context(path.open("rb"))
        handle = self.handles[relative]
        offset, extent = row["byte_offset"], row["stored_bytes"]
        if row["member"] is not None:
            if relative not in self.directories:
                handle.seek(0)
                self.directories[relative] = list(fmt.img_directory(handle, size))
            members = self.directories[relative]
            slot = row["member_index"]
            if slot is None or not 0 <= slot < len(members) or members[slot][1:] != (
                    row["member"], offset, extent):
                raise fmt.FormatError("IMG member differs from observation index; rebuild world index")
        if extent is None or offset < 0 or extent < 0 or offset + extent > size:
            raise fmt.FormatError("asset extent differs from observation index")
        handle.seek(offset)
        payload = handle.read(extent)
        if len(payload) != extent:
            raise fmt.FormatError("truncated asset")
        return payload

    def metadata(self, row, road, measure):
        key = digest([locator(row, "dff"), road, measure])
        stamp = dump([GEOMETRY_VERSION, self.version(row["path"])[1],
                      row["byte_offset"], row["stored_bytes"]])
        cached = self.output.execute("SELECT detail FROM mesh_cache WHERE key=? AND stamp=?",
                                     (key, stamp)).fetchone()
        if cached:
            self.counts["cached_meshes"] += key not in self.seen
            self.seen.add(key)
            return json.loads(cached[0])
        self.counts["decoded_meshes"] += 1
        self.seen.add(key)
        try:
            payload = self.read(row)
            detail = mesh_metadata(payload, road, measure)
            detail["payload_sha256"] = sha256(payload).hexdigest()
        except (OSError, ValueError, StructError) as error:
            detail = {"diagnostics": [str(error) if not isinstance(error, OSError)
                                      else "unable to read asset source"]}
        self.output.execute("INSERT OR REPLACE INTO mesh_cache VALUES(?,?,?)", (key, stamp, dump(detail)))
        return detail

    def input_version(self):
        paths = sorted({row["path"] for row in self.assets.values()
                        if row["kind"] in {".dff", ".txd", ".col", ".ipl", ".ide", ".zon"}})
        return digest([[path, self.version(path)[1]] for path in paths])

    def verify(self):
        for path, prior in self.stats.values():
            try:
                current = signature(path.stat())
            except OSError:
                current = None
            if current != prior:
                raise ValueError("game source changed during asset catalogue build")


def classify(name, texture, metadata, bounds, section, original, usage, lod_only):
    evidence = []
    if lod_only:
        return "support", "lod", "high", ["all observed placements are LOD targets"]
    if section in ("cars", "peds"):
        return "population", {"cars": "vehicle", "peds": "pedestrian"}[section], "high", ["IDE section"]
    if ATTACHMENT.search(name.casefold()):
        return "environment", "decorative", "low", ["model name suggests a building attachment"]
    text = " ".join((name, texture or "", *metadata.get("textures", ()))).casefold()
    cues = [(category, subtype) for category, subtype, regex in ROLE_CUES if regex.search(text)]
    defaults = {"road": ("road", "unspecified"), "bridge": ("road", "bridge"),
                "building": ("building", "unspecified"), "terrain": ("terrain", "unspecified"),
                "vegetation": ("environment", "vegetation")}
    default = defaults.get(original, ("environment", "miscellaneous"))
    aligned = [cue for cue in cues if cue[0] == default[0]]
    category, subtype = (aligned or (cues if original not in defaults else []) or [default])[0]
    if cues or original in defaults:
        evidence.append("model or texture naming")
    if usage:
        evidence.append(f"{usage} authored placements")
    if metadata.get("sockets") and category == "road":
        evidence.append("two exposed render end sections")
    if bounds:
        x, y, z = dimensions(bounds)
        if category == "building" and z >= 35 and subtype == "unspecified":
            subtype = "high-rise"
            evidence.append("vertical extent at least 35 game units")
        if category == "terrain" and z <= 1 and subtype == "unspecified":
            subtype = "flat"
            evidence.append("vertical extent within one game unit")
        if category == "building" and z >= 2 and min(x, y) >= 2:
            evidence.append("volumetric building envelope")
    corroborated = any("extent" in item or "sections" in item or "envelope" in item
                       for item in evidence)
    confidence = "medium" if corroborated and usage and len(set(cues)) <= 1 else "low"
    return category, subtype, confidence, evidence


def dimensions(bounds):
    return [b-a for a,b in zip(bounds[:3],bounds[3:])] if bounds else [None]*3


def large_building(name, x, y):
    if x is None or y is None:
        return False
    return (re.search(r"city.?block|city.?mesh|block.?mesh", name.casefold())
            or max(x,y) >= 120 or (min(x,y) >= 55 and x*y >= 6000))


def eligibility(category, subtype, bounds, detail, observed, assembly):
    reasons = []
    x, y, z = dimensions(bounds)
    if category in ("support", "population") or detail["index_category"] == "placeholder":
        return "excluded", "special purpose", ["outside static scenery placement"]
    if not bounds or not detail["geometry"].get("payload_sha256"):
        return "review", "geometry unknown", ["model geometry unavailable or decoder incomplete"]
    mode = "standalone candidate"
    if ATTACHMENT.search(detail["name"].casefold()):
        mode = "possible building attachment"
        reasons.append("attachment anchor requires review")
    if category == "terrain":
        mode = "location-specific terrain"
        reasons.append("terrain elevation and edges need a site survey")
    if category == "road":
        mode = "modular infrastructure candidate"
        if not detail["road"]["sockets"]:
            reasons.append("render end sections unknown")
        if subtype in ("bridge", "junction", "ramp"):
            mode = "infrastructure assembly"
    if category == "building" and large_building(detail["name"],x,y):
        return "excluded", "possible combined city mesh", ["horizontal envelope exceeds building screen"]
    if assembly:
        mode = "associated placement or LOD assembly"
        reasons.append("preserve and review associated placement transforms")
    if subtype in ("unspecified", "miscellaneous") or detail["confidence"] == "low":
        reasons.append("specific role unknown")
    if len(detail["alternatives"]["collision"]) > 1 and not detail["issues"] & ISSUES["ambiguous"]:
        reasons.append("multiple collision candidates")
    if detail["issues"]:
        reasons.extend(k for k, v in ISSUES.items() if detail["issues"] & v)
    if not observed:
        reasons.append("no placement observations")
    if category in ("road", "building", "terrain") and not detail["collision"]["bounds"]:
        reasons.append("collision envelope unknown")
    return ("review" if reasons else "candidate"), mode, reasons

def group_sources(world, assets):
    """Enumerate observed variants, unused definitions, and unbound DFF occurrences."""
    definitions = {row["id"]: row for row in world.execute("SELECT * FROM ide")}
    bindings = list(world.execute("SELECT * FROM model_binding ORDER BY id"))
    by_name = defaultdict(list)
    for asset in assets.values():
        by_name[asset["kind"], asset["stem"]].append(asset["id"])
    placements = defaultdict(list)
    for row in world.execute("SELECT id,binding_id,model_id,authored_name,is_lod,interior,"
                             "lod_target,lod_index,x,y,z,qx,qy,qz,qw,flags FROM placement ORDER BY id"):
        placements[row["binding_id"]].append(dict(row))
    groups, bound, dffs = [], set(), set()
    for binding in bindings:
        row = dict(binding)
        row["candidates"] = json.loads(row["candidates"])
        definition = definitions.get(row["ide_id"])
        observed = placements[row["id"]]
        name = definition["name"] if definition else next(
            (p["authored_name"] for p in observed if p["authored_name"]), "")
        model = definition["model_id"] if definition else next(
            (p["model_id"] for p in observed), None)
        bound.add(row["ide_id"])
        dffs.update(row["candidates"].get("dff", ()))
        groups.append((model, name, definition, row, observed))
    for definition in definitions.values():
        if definition["id"] in bound:
            continue
        name, texture = definition["name"], definition["txd"]
        models = by_name[".dff", name.casefold()]
        dictionaries = by_name[".txd", (texture or "").casefold()]
        dffs.update(models)
        issues = (ISSUES["dff"] if not models else 0)
        if texture and texture.casefold() != "null" and not dictionaries:
            issues |= ISSUES["txd"]
        if max(len(models), len(dictionaries)) > 1:
            issues |= ISSUES["ambiguous"]
        row = {"dff_id": models[0] if len(models)==1 else None,
               "txd_id": dictionaries[0] if len(dictionaries)==1 else None,
               "col_id": None, "issues": issues, "category": "other",
               "candidates": {"dff": models, "txd": dictionaries}}
        groups.append((definition["model_id"], name, definition, row, []))
    for asset in assets.values():
        if asset["kind"] == ".dff" and asset["id"] not in dffs:
            row = {"dff_id": asset["id"], "txd_id": None, "col_id": None,
                   "issues": ISSUES["ide"], "category": "other",
                   "candidates": {"dff": [asset["id"]]}}
            groups.append((None, asset["stem"], None, row, []))
    return groups


def lod_evidence(placement, target, assets):
    result = {"slot": placement["lod_index"], "target": None}
    if target:
        result.update(target=locator(assets[target["asset_id"]], "inst", target["source_slot"]),
                      model_id=target["model_id"], position=[target[a] for a in "xyz"],
                      quaternion=[target[a] for a in ("qx","qy","qz","qw")],
                      interior=target["interior"])
    return result


def create_profiles(world, out, cache):
    from pe_world_index import classify as index_classify

    assets = cache.assets
    definitions = {row["id"]: row for row in world.execute("SELECT * FROM ide")}
    meshes = {row["asset_id"]: row for row in world.execute("SELECT * FROM mesh")}
    colliders = {row["id"]: row for row in world.execute("SELECT * FROM collider")}
    collider_names = defaultdict(list)
    parents = defaultdict(set)
    dictionaries = defaultdict(list)
    for row in colliders.values():
        collider_names[row["name"].casefold()].append(row["id"])
    for row in world.execute("SELECT child,parent FROM txd_parent"):
        parents[row["child"]].add(row["parent"])
    for row in assets.values():
        if row["kind"] == ".txd":
            dictionaries[row["stem"]].append(row["id"])
    lods = {row["id"]: row for row in world.execute("SELECT * FROM placement WHERE is_lod=1")}
    for model, name, definition, row, observed in group_sources(world, assets):
        dff = assets.get(row["dff_id"])
        txd = assets.get(row["txd_id"])
        texture = definition["txd"] if definition else None
        ide_source = locator(assets[definition["asset_id"]], "ide", definition["line"]) if definition else None
        key = digest([model, name.casefold(), ide_source, locator(dff,"dff") if dff else None])
        candidates = row["candidates"]
        related_colliders = candidates.get("col") or [
            ident for ident in collider_names[name.casefold()]
            if not colliders[ident]["embedded"] or colliders[ident]["asset_id"] == row["dff_id"]
        ]
        col = colliders.get(row["col_id"]) or (colliders[related_colliders[0]]
              if len(related_colliders) == 1 else None)
        mesh = meshes.get(row["dff_id"])
        bounds = json.loads(mesh["bounds"]) if mesh else None
        hull = json.loads(mesh["hull"]) if mesh else []
        original = row["category"] if row["category"] != "other" else index_classify(name)
        road_hint = (original in {"road","bridge"} or any(
            kind == "road" and cue.search(f"{name} {texture or ''}".casefold())
            for kind, _, cue in ROLE_CUES))
        geo = cache.metadata(dff, road_hint, not bounds) if dff else {}
        if not bounds:
            bounds, hull = geo.get("bounds"), geo.get("hull", [])
        elif mesh["quality"] != "vertices":
            geo.setdefault("diagnostics", []).append(mesh["quality"])
        category, subtype, confidence, evidence = classify(
            name, texture, geo, bounds, definition["section"] if definition else None, original,
            len(observed), bool(observed) and all(p["is_lod"] for p in observed))
        x, y, z = dimensions(bounds)
        lod_links = [lod_evidence(p, lods.get(p["lod_target"]), assets)
                     for p in observed if p["lod_index"] >= 0]
        lod_links = sorted({dump(link): link for link in lod_links}.values(), key=dump)
        col_bounds = json.loads(col["bounds"]) if col else None
        parent_names, todo = set(), list(parents[(texture or "").casefold()])
        while todo:
            parent = todo.pop()
            if parent not in parent_names:
                parent_names.add(parent)
                todo.extend(parents[parent])
        col_candidates = [{"source": locator(assets[c["asset_id"]], "col", c["record_offset"]),
                           "name": c["name"], "version": c["version"], "embedded": bool(c["embedded"])}
                          for c in (colliders[i] for i in related_colliders)]
        exterior = sum(not p["is_lod"] and p["interior"] == 0 for p in observed)
        sockets = geo.pop("sockets", None) if category == "road" else None
        ends = [p["position"] for p in sockets] if sockets else None
        detail = {
            "key": key, "model_id": model, "name": name, "category": category, "subtype": subtype,
            "confidence": confidence, "evidence": evidence, "index_category": row["category"],
            "issues": row["issues"], "bounds": bounds, "dimensions": [x,y,z],
            "footprint_hull": hull, "local_origin": [0,0,0], "geometry": geo,
            "sources": {"ide": ide_source, "definition": definition["raw"] if definition else None,
                        "model": public_asset(dff), "txd": public_asset(txd), "texture_dictionary": texture},
            "alternatives": {
                "ide": [locator(assets[d["asset_id"]], "ide", d["line"])
                        for d in (definitions[i] for i in candidates.get("ide", ()))],
                "models": [public_asset(assets[a]) for a in candidates.get("dff", ())],
                "txds": [public_asset(assets[a]) for a in candidates.get("txd", ())],
                "txd_parents": {parent: [public_asset(assets[a]) for a in dictionaries[parent]]
                                for parent in sorted(parent_names)}, "collision": col_candidates},
            "collision": {"source": locator(assets[col["asset_id"]], "col", col["record_offset"]) if col else None,
                          "bounds": col_bounds, "dimensions": dimensions(col_bounds),
                          "surface_compatibility": None},
            "lod": lod_links,
            "usage": {"placements": len(observed), "exterior_non_lod": exterior},
            "road": {"sockets": sockets, "length": hypot(ends[1][0]-ends[0][0],ends[1][1]-ends[0][1]) if ends else None,
                     "elevation_difference": ends[1][2]-ends[0][2] if ends else None,
                     "lane_count": None, "road_class": None, "curvature": None, "junction_topology": None,
                     "marking_style": None},
            "building": {"height": z, "plot_envelope": [x,y], "frontage": None, "entrance": None,
                         "front_direction": None, "contact_plane": None, "architectural_style": None,
                         "district_types": []},
        }
        detail["road"] = detail["road"] if category == "road" else None
        detail["building"] = detail["building"] if category == "building" else None
        detail["eligibility"], detail["reuse_mode"], detail["reasons"] = eligibility(
            category, subtype, bounds, detail, observed, lod_links)
        if geo.get("diagnostics") and detail["eligibility"] == "candidate":
            detail["eligibility"] = "review"
            detail["reasons"].extend(geo["diagnostics"])
        basis = digest({k: detail[k] for k in (
            "sources", "geometry", "collision", "lod", "bounds", "alternatives")})
        existing = out.execute("SELECT detail FROM profile WHERE key=?", (key,)).fetchone()
        if existing:
            # One definition can be bound under several authored names.
            prior = json.loads(existing[0])
            if prior["sources"] != detail["sources"]:
                raise ValueError("asset source key collision")
            detail["usage"] = {k: v + prior["usage"][k] for k,v in detail["usage"].items()}
            detail["lod"] = sorted({dump(l): l for l in prior["lod"] + lod_links}.values(), key=dump)
            detail["issues"] |= prior["issues"]
            detail["eligibility"] = "review" if detail["eligibility"] != "excluded" else "excluded"
            detail["reasons"].append("multiple observed binding variants")
            basis = digest([basis, detail["lod"], detail["issues"]])
            out.execute("UPDATE profile SET eligibility=?,basis=?,detail=? WHERE key=?",
                        (detail["eligibility"], basis, dump(detail), key))
        else:
            out.execute("INSERT INTO profile VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                        (key, model, name, category, subtype, detail["eligibility"], x,y,z,basis,dump(detail)))
        out.executemany("INSERT INTO usage VALUES(?,?)", ((key,p["id"]) for p in observed))
    placement_keys = {row[1]: row[0] for row in out.execute("SELECT * FROM usage")}
    out.executemany("INSERT OR IGNORE INTO lod_dependency VALUES(?,?)", (
        (placement_keys[source], placement_keys[target])
        for source, target in world.execute("SELECT id,lod_target FROM placement WHERE lod_target IS NOT NULL")
        if source in placement_keys and target in placement_keys
    ))

def distribution(values):
    return {"sample_count": len(values), "min": min(values), "median": median(values),
            "max": max(values)} if values else None


def build_styles(world, out):
    from itertools import combinations

    profiles = {row["placement_id"]: row for row in out.execute("""
        SELECT u.placement_id,p.key,p.category,p.subtype,p.width,p.depth,p.height
        FROM usage u JOIN profile p ON p.key=u.profile_key
    """)}
    for zone in world.execute("SELECT * FROM zone WHERE type IN (0,3) ORDER BY id"):
        x0,y0,x1,y1 = (zone[f"{side}{axis}"] for side, axis in (
            ("min","x"),("min","y"),("max","x"),("max","y")))
        area = (x1-x0)*(y1-y0)
        if area <= 0:
            continue
        rows = [(profiles[p["id"]], p["x"], p["y"]) for p in world.execute("""
            SELECT p.id,p.x,p.y FROM placement_spatial s JOIN placement p ON p.id=s.id
            WHERE s.minx<=? AND s.maxx>=? AND s.miny<=? AND s.maxy>=?
              AND p.x BETWEEN ? AND ? AND p.y BETWEEN ? AND ? AND p.z BETWEEN ? AND ?
              AND p.interior=0 AND p.is_lod=0
        """, (x1,x0,y1,y0,x0,x1,y0,y1,zone["minz"],zone["maxz"])) if p["id"] in profiles]
        buildings = [row for row, _, _ in rows if row["category"] == "building"]
        if not rows:
            continue
        key = f"{'city' if zone['type']==3 else 'district'}:{zone['code']}:{zone['line']}"
        models = Counter(row["key"] for row,_,_ in rows)
        grids = defaultdict(Counter)
        for row,x,y in rows:
            grids[floor(x/50),floor(y/50)][f"{row['category']}/{row['subtype']}"] += 1
        combos = Counter(pair for cell in grids.values() for pair in combinations(sorted(cell),2))
        counts = Counter(f"{row['category']}/{row['subtype']}" for row,_,_ in rows)
        stats = {
            "key": key, "zone": zone["code"], "region": zone["region"], "bounds": [x0,y0,x1,y1],
            "method": "live index placement origins within authored zone volume; categories inferred",
            "measured": {
                "counts": dict(counts), "area_game_units_squared": area,
                "building_density_per_10000": len(buildings)*10000/area,
                "vegetation_density_per_10000": counts["environment/vegetation"]*10000/area,
                "street_furniture_density_per_10000": counts["environment/street furniture"]*10000/area,
                "building_heights": distribution([p["height"] for p in buildings if p["height"] is not None]),
                "building_bbox_area": distribution([p["width"]*p["depth"] for p in buildings if p["width"] is not None]),
                "neighbor_combinations": [{"categories": pair, "occupied_50_unit_cells": count}
                                          for pair,count in sorted(combos.items(),key=lambda x:(-x[1],x[0]))[:16]],
                "repeated_buildings": [{"key": k, "count": v} for k,v in
                                       sorted(Counter(p["key"] for p in buildings).items(),
                                              key=lambda x:(-x[1],x[0]))[:20]],
                "setback": None, "road_spacing": None, "block_area": None, "architectural_style": None,
            },
            "procedural_defaults": {},
            "unmeasured": ["setback requires confirmed frontage and road edge",
                           "road spacing and block area require a surveyed street topology",
                           "architectural styles require reviewed labels"],
        }
        out.execute("INSERT INTO style VALUES(?,?)", (key, dump(stats)))
        out.executemany("INSERT INTO style_usage VALUES(?,?,?)", ((key,k,v) for k,v in models.items()))


def build_registry(workspace, index):
    workspace, index = Path(workspace).resolve(), Path(index).resolve()
    path = catalogue_path(workspace, index)
    start = signature(index.stat())
    with index.open("rb") as handle:
        index_digest = file_digest(handle, "sha256").hexdigest()
    with ExitStack() as stack:
        world = stack.enter_context(closing(open_index(index)))
        world.execute("BEGIN")
        output = stack.enter_context(closing(sqlite3.connect(path)))
        output.row_factory = sqlite3.Row
        version = output.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, SCHEMA_VERSION):
            raise ValueError("unsupported asset registry schema")
        output.execute("PRAGMA foreign_keys=ON")
        output.executescript(SCHEMA)
        with output:
            output.execute("BEGIN IMMEDIATE")
            assets = {row["id"]: row for row in world.execute("SELECT * FROM asset ORDER BY id")}
            cache = MeshCache(workspace, output, assets, stack)
            input_version = cache.input_version()
            current = dict(output.execute("SELECT key,value FROM meta"))
            stamp = dump([SCHEMA_VERSION, GEOMETRY_VERSION, index_digest, input_version, PROFILE_VERSION])
            reused = current.get("input_version") == stamp
            if not reused:
                if (current and current.get("index_signature") == dump(start)
                        and json.loads(current["input_version"])[2] == index_digest
                        and json.loads(current["input_version"])[3] != input_version):
                    raise ValueError("asset sources changed without a rebuilt observation index")
                output.execute("DELETE FROM style")
                output.execute("DELETE FROM profile")
                create_profiles(world, output, cache)
                build_styles(world, output)
            if signature(index.stat()) != start:
                raise ValueError("world index changed during catalogue build")
            cache.verify()
            output.executemany("INSERT OR REPLACE INTO meta VALUES(?,?)",
                               (("input_version", stamp),("index_signature", dump(start)),
                                ("index_sha256",index_digest)))
            output.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            return {"reused_catalogue": reused, "decoded_meshes": cache.counts["decoded_meshes"],
                    "cached_meshes": cache.counts["cached_meshes"], "index_sha256": index_digest,
                    "profiles": output.execute("SELECT count(*) FROM profile").fetchone()[0],
                    "styles": output.execute("SELECT count(*) FROM style").fetchone()[0]}


def effective_profile(row):
    profile = json.loads(row["detail"])
    if row["note"] is not None:
        active = row["basis"] == row["correction_basis"]
        profile["correction"] = {"active": active, "note": row["note"]}
        if active and row["corrected_category"]:
            profile["category"],profile["subtype"] = row["corrected_category"],row["corrected_subtype"]
            profile["confidence"] = "reviewed label"
            if profile["category"] == "building" and large_building(
                    profile["name"], *profile["dimensions"][:2]):
                profile["eligibility"] = "excluded"
                profile["reuse_mode"] = "possible combined city mesh"
                profile["reasons"] = ["horizontal envelope or authored name indicates a combined mesh"]
        if active and row["sockets"]:
            profile["road"] = profile["road"] or {}
            a,b = sockets = json.loads(row["sockets"])
            position_a,position_b = a["position"],b["position"]
            profile["road"].update(sockets=sockets,
                                   length=hypot(position_b[0]-position_a[0],position_b[1]-position_a[1]),
                                   elevation_difference=position_b[2]-position_a[2])
    return profile


JOIN = """
    SELECT p.*,c.basis AS correction_basis,c.category AS corrected_category,
           c.subtype AS corrected_subtype,c.sockets,c.note
    FROM profile p LEFT JOIN correction c ON p.key=c.key
"""


def inspect_profile(db, key):
    row = db.execute(JOIN+" WHERE p.key=?", (key,)).fetchone()
    if row is None:
        raise ValueError("asset key not present in registry")
    profile = effective_profile(row)
    profile["usage"]["zones"] = [
        dict(row) for row in db.execute("""
            SELECT style_key,count FROM style_usage WHERE profile_key=? ORDER BY style_key
        """, (key,))
    ]
    profile["lod_dependencies"] = []
    for dependency in db.execute("""
        WITH RECURSIVE required(key) AS (
            SELECT lod_key FROM lod_dependency WHERE profile_key=?
            UNION
            SELECT lod_key FROM lod_dependency JOIN required ON profile_key=required.key
        )
        SELECT p.detail FROM profile p JOIN required ON p.key=required.key ORDER BY p.key
    """, (key,)):
        lod = json.loads(dependency[0])
        profile["lod_dependencies"].append({k:lod[k] for k in
                                            ("key","model_id","name","sources","alternatives","collision")})
    return profile


def search_assets(db, term="", category=None, subtype=None, plot=None, road_width=None,
                  heading=None, span=None, style=None, limit=50, include_rejected=False,
                  terrain_extent=None, max_relief=None):
    if not 1 <= limit <= 500:
        raise ValueError("asset limit must be between 1 and 500")
    numbers = list(plot or []) + list(terrain_extent or []) + [v for v in (road_width, span) if v is not None]
    if any(not isfinite(v) or v <= 0 for v in numbers) or (heading is not None and not isfinite(heading)):
        raise ValueError("asset dimensions must be positive and fit parameters finite")
    if max_relief is not None and (not isfinite(max_relief) or max_relief < 0):
        raise ValueError("maximum relief must be finite and nonnegative")
    predicates, params = [], []
    if term:
        predicates.append("(instr(lower(p.name), lower(?))>0 OR cast(p.model_id AS TEXT)=? OR p.key=?)")
        params.extend((term,term,term))
    for field, value in (("category", category),("subtype",subtype)):
        if value:
            predicates.append(f"CASE WHEN c.basis=p.basis THEN coalesce(c.{field},p.{field}) "
                              f"ELSE p.{field} END = ?")
            params.append(value)
    uses = {}
    if style:
        if not db.execute("SELECT 1 FROM style WHERE key=?", (style,)).fetchone():
            raise ValueError("unknown style profile")
        uses = dict(db.execute("SELECT profile_key,count FROM style_usage WHERE style_key=?", (style,)))
    where = " WHERE "+" AND ".join(predicates) if predicates else ""
    result = []
    for row in db.execute(JOIN + where, params):
        detail = effective_profile(row)
        sockets = (detail["road"] or {}).get("sockets") or []
        reasons, penalty = [], 0.
        if detail["eligibility"] == "excluded":
            reasons.extend(detail["reasons"])
        if plot:
            if detail["category"] != "building" or row["width"] is None:
                reasons.append("building plot envelope unavailable")
            elif min(row["width"],row["depth"],row["height"]) < 2:
                reasons.append("envelope is below the two-unit minimum on a building axis")
            elif not ((row["width"] <= plot[0] and row["depth"] <= plot[1]) or
                      (row["depth"] <= plot[0] and row["width"] <= plot[1])):
                reasons.append("plot envelope exceeds parcel in both orthogonal orientations")
        if terrain_extent or max_relief is not None:
            if detail["category"] != "terrain" or row["width"] is None:
                reasons.append("terrain extent unavailable")
            else:
                if terrain_extent and any(have < need for have,need in
                                          zip(sorted((row["width"],row["depth"])),sorted(terrain_extent))):
                    reasons.append("terrain envelope does not cover the requested extent")
                if max_relief is not None and row["height"] > max_relief:
                    reasons.append("terrain envelope exceeds maximum relief")
        if road_width is not None or heading is not None or span is not None:
            if detail["category"] != "road" or len(sockets) != 2:
                reasons.append("two road end sections required")
            else:
                a,b = sockets
                if road_width is not None:
                    penalty += max(abs(s["width"]-road_width) for s in sockets)/road_width
                    if penalty > .10:
                        reasons.append("one or both end widths differ by more than 10 percent")
                if heading is not None:
                    angle = degrees(atan2(a["direction"][1],a["direction"][0]))
                    difference = abs((angle-heading+90)%180-90)
                    penalty += difference/180
                    if difference > 10:
                        reasons.append("local road axis differs by more than ten degrees")
                if span is not None:
                    measured = hypot(b["position"][0]-a["position"][0], b["position"][1]-a["position"][1])
                    if detail["subtype"] != "bridge" or abs(measured-span) > span*.10:
                        reasons.append("bridge socket span must match within 10 percent")
                    penalty += abs(measured-span)/span
        if style and detail["key"] not in uses:
            reasons.append("no instances in selected style sample")
        if reasons and not include_rejected:
            continue
        answer = {k: detail[k] for k in ("key","model_id","name","category","subtype","dimensions",
                                         "eligibility","confidence","reasons")}
        answer.update(matches=not reasons, rejected_because=reasons,
                      match_basis=("local fit screen; requires site qualification" if numbers or heading is not None or max_relief is not None
                                   else "catalogue filters"),
                      style_occurrences=uses.get(detail["key"]))
        rank = (bool(reasons), detail["eligibility"] != "candidate", penalty,
                detail["confidence"] == "low", -uses.get(detail["key"],0),
                -detail["usage"]["exterior_non_lod"], detail["name"].casefold(),detail["key"])
        result.append((rank, answer))
    return [row for _,row in sorted(result, key=lambda entry: entry[0])[:limit]]


def corrections(db, key, category, subtype, sockets, note):
    if not note.strip():
        raise ValueError("a review note is required")
    if category and (category not in CATEGORIES or subtype not in CATEGORIES[category]):
        raise ValueError("choose a valid category and subtype")
    if bool(category) != bool(subtype) or (not category and sockets is None):
        raise ValueError("provide a category and subtype or two sockets")
    row = db.execute("SELECT basis,category FROM profile WHERE key=?", (key,)).fetchone()
    if row is None:
        raise ValueError("unknown asset key")
    if sockets is not None:
        if (category or row["category"]) != "road":
            raise ValueError("sockets belong to road assets")
        if not isinstance(sockets,list) or len(sockets) != 2:
            raise ValueError("a correction requires two sockets")
        normalized = []
        for socket in sockets:
            try:
                position, direction, width = socket["position"], socket["direction"], socket["width"]
                valid = (len(position)==3 and len(direction)==2 and
                         all(isfinite(v) for v in [*position,*direction,width]) and
                         width > 0 and hypot(*direction) > 0)
            except (KeyError, TypeError, ValueError, OverflowError):
                valid = False
            if not valid:
                raise ValueError("socket requires finite XYZ, nonzero XY direction and a positive width")
            d = hypot(*direction)
            normalized.append({"position":position,"direction":[v/d for v in direction],
                               "width":width,"evidence":"manual correction"})
        if normalized[0]["position"] == normalized[1]["position"]:
            raise ValueError("socket positions must be distinct")
        sockets = normalized
    current = db.execute("SELECT * FROM correction WHERE key=? AND basis=?", (key,row["basis"])).fetchone()
    if current:
        category, subtype = (category or current["category"], subtype or current["subtype"])
    saved_sockets = dump(sockets) if sockets is not None else (
        current["sockets"] if current and category in (None, "road") else None)
    db.execute("INSERT OR REPLACE INTO correction VALUES(?,?,?,?,?,?)",
               (key,row["basis"],category,subtype,saved_sockets,note))


def style_reports(db, key=None):
    if key:
        row = db.execute("SELECT detail FROM style WHERE key=?", (key,)).fetchone()
        if not row:
            raise ValueError("unknown style profile")
        return json.loads(row[0])
    return [dict(row) for row in db.execute("""
        SELECT key,json_extract(detail,'$.zone') AS zone,
               json_extract(detail,'$.region') AS region FROM style ORDER BY key
    """)]


def adjacent_modules(db, key, end, limit=20):
    """Search render end sections that can be rigidly aligned to the selected socket."""
    if end not in (0,1):
        raise ValueError("road end must be 0 or 1")
    if not 1 <= limit <= 500:
        raise ValueError("asset limit must be between 1 and 500")
    anchor = inspect_profile(db,key)
    sockets = (anchor["road"] or {}).get("sockets")
    if anchor["category"] != "road" or not sockets:
        raise ValueError("selected road has no measured or corrected sockets")
    socket = sockets[end]
    matches = []
    for row in db.execute(JOIN+""" WHERE p.category='road' OR c.category='road' """):
        profile = effective_profile(row)
        if profile["category"] != "road" or profile["eligibility"] == "excluded":
            continue
        for index, mate in enumerate((profile["road"] or {}).get("sockets") or []):
            error = abs(mate["width"]-socket["width"])
            if error > socket["width"]*.10:
                continue
            first = degrees(atan2(socket["direction"][1],socket["direction"][0]))
            second = degrees(atan2(mate["direction"][1],mate["direction"][0]))
            rotation = (first+180-second+180)%360-180
            matches.append({"key":profile["key"],"name":profile["name"],"end":index,
                            "rotation_degrees":rotation,"width_difference":error,
                            "eligibility":profile["eligibility"],
                            "basis":"rigid socket alignment; collision and site clearance require verification"})
    return sorted(matches,key=lambda m:(m["eligibility"]!="candidate",m["width_difference"],
                                       abs(m["rotation_degrees"]),m["key"],m["end"]))[:limit]


def save_correction(path, index, key, category, subtype, sockets, note):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+"?mode=rw", uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN IMMEDIATE")
        with closing(open_registry(path, index)):
            corrections(db, key, category, subtype, sockets, note)
