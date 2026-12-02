"""Survey the Phase 7 pilot and stage terrain through the tested streamed-COL route."""
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from dataclasses import replace
from pathlib import Path
from tempfile import mkdtemp
import json
import re

import pe_world_formats as fmt
from pe_asset_registry import catalogue_path, dump, open_registry, search_assets
from pe_prototype import hash_bytes, stock_material
from pe_prototype_formats import bounds, col3, dff, img, raster_names, validate_buffers
from pe_prototype_patch import package, walk_file
from pe_prototype_site import Site
from pe_road_geometry import contacts, distance_fraction, inside, point_heights
from pe_terrain_engine import (
    ElevationSolver, Landmass, TerrainGenerator, TerrainMaterialMapper, TerrainProfile,
    TerrainSeamValidator, area, cross, height_at, interpolate, triangle_overlap,
)
from pe_world_index import redirected

PACKAGE_ROOT = "data/pe_phase7"
COL_MEMBER = "pe7argal.col"
BASE_IPL = "data/pe_phase6/corridor.ipl"
BASE_PATHS = tuple(f"data/pe_phase6/corridor.{ext}" for ext in ("ide", "ipl", "img"))


def read_json(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return dump(value).encode("ascii")


def scene_rails(scene):
    road = scene["road"]["vertices"]
    fill = scene["terrain"]["vertices"]
    count = len(scene["centerline"])
    if len(road) != count*5 or len(fill) != count*8:
        raise ValueError("Unrecognized Phase 6 shoulder topology")
    rails = [tuple(map(tuple, (fill[i*2], *road[i*5:i*5+5], fill[count*2+i*2+1])))
             for i in range(count)]
    if rails[0] != tuple(map(tuple, scene["seams"][0])):
        raise ValueError("First station disagrees with the tested prototype seam")
    if rails[-1] != tuple(map(tuple, scene["seams"][-1])):
        raise ValueError("Last station disagrees with the tested prototype seam")
    if ([r[3] for r in rails] != list(map(tuple, scene["centerline"])) or
            any(row[1] != tuple(fill[i*2+1]) or row[5] != tuple(fill[count*2+i*2])
                for i, row in enumerate(rails))):
        raise ValueError("Phase 6 road and shoulder samples disagree")
    return rails


def envelope(rows, left, right):
    return [r[left] for r in rows]+[r[right] for r in reversed(rows)]


def intersects(a, b):
    edges = lambda p: zip(p, (*p[1:], p[0]))
    return (any(inside(*p[:2], b) for p in a) or any(inside(*p[:2], a) for p in b) or
            any(contacts(p, q, u, v) for p, q in edges(a) for u, v in edges(b)))


def landmass(site, rows, observations, subdivisions):
    if any(part["unknown"] for part in site.parts):
        raise ValueError("A retained local placement has unresolved geometry or collision")
    x0, y0, x1, y1 = site.config["bounds"]
    intended = envelope(rows, 0, -1)
    deck = envelope(rows, subdivisions, -subdivisions-1)
    features = [
        {"role": "local-design-mask", "provenance": "tested Phase 6 shoulders and road",
         "confidence": "qualified engineering footprint", "polygon": intended},
        {"role": "protected-road", "provenance": "tested Phase 6 road deck and occupied carriageway",
         "confidence": "verified", "polygon": deck},
        {"role": "ambiguous-boundary", "provenance": "radar imagery depicts water near the test stretch",
         "confidence": "review", "bounds": [x0, y0, x1, y1]},
    ]
    for ident, poly in observations["water"]:
        features.append({"role": "water", "provenance": f"indexed water surface {ident}",
                         "confidence": "verified data", "polygon": poly})
        if intersects(intended, poly):
            raise ValueError(f"Indexed water surface {ident} intersects the pilot land envelope")
    for part in site.parts:
        role = "retained-road" if part["role"] == "road" else "retained-mesh"
        features.append({"role": role, "provenance": part["source"],
                         "confidence": "verified DFF and COL triangles", "polygon": part["hull"],
                         "bounds": part["bounds"]})
    for z in site.db.execute("""SELECT code,type,label,minx,miny,maxx,maxy FROM zone WHERE
                               maxx>=? AND minx<=? AND maxy>=? AND miny<=? ORDER BY id""",
                             (x0, x1, y0, y1)):
        features.append({"role": "authored-zone", "provenance": [z["code"], z["type"], z["label"]],
                         "confidence": "verified zone record", "bounds": list(z)[3:]})
    states = (("missing",)*subdivisions+("protected",)*4+("missing",)*subdivisions,)
    return Landmass(states*(len(rows)-1), tuple(features))


def region_inputs(workspace, index, stack, config_path=None):
    config = read_json(config_path or workspace/"config/terrain_anne_argal.json")
    if config["schema"] != 1 or not re.fullmatch(r"[0-9a-f]{64}", config["source_phase6"]):
        raise ValueError("Unsupported terrain config schema")
    base = workspace/"analysis/prototype_anne_argal"/config["source_phase6"]
    _, prior, checksum = package(base)
    receipt = read_json(workspace/"analysis/phase6_runtime_receipt.json")
    if (checksum != config["source_phase6"] or receipt["manifest_sha256"] != checksum or
            prior["schema"] != 2 or prior["site"] != config["site"]):
        raise ValueError("Terrain pilot requires the exact tested Phase 6 package")
    site = Site(workspace, index, stack)
    if (site.snapshot != prior["snapshot"] or site.config["road_publication"] != prior["road_publication"]
            or site.config["site"] != config["site"] or site.config["region"] != config["region"]):
        raise ValueError("Terrain config, tested site, world index or road publication disagree")
    scene = read_json(base/"scene.json")
    report = read_json(base/"validation.json")
    rails = scene_rails(scene)
    divisions = config["shoulder_divisions"]
    if type(divisions) is not int or not 1 <= divisions <= 16:
        raise ValueError("Pilot shoulder divisions must be in 1..16")
    stations = range(len(rails))
    # Keep the retained lamp foundation on the original shoulder interpolation.
    footprint = scene["prop"]["footprint"]
    pinned = {i for i in stations if all(
        min(p[axis] for p in rails[i]) <= max(p[axis] for p in footprint)+2 and
        max(p[axis] for p in rails[i]) >= min(p[axis] for p in footprint)-2 for axis in (0, 1))}
    pinned.update((0, len(rails)-1))
    for chunk in config["chunks"]:
        for edge in (chunk["first"], chunk["last"]):
            pinned.update(i for i in range(edge-1, edge+2) if 0<=i<len(rails))
    profiles = {name: TerrainProfile(**item) for name, item in config["profiles"].items()}
    if len({p.uv_scale for p in profiles.values()}) != 1:
        raise ValueError("Adjacent profiles must share a common UV scale")
    topology = (divisions, 1, 1, 1, 1, divisions)
    current = ElevationSolver(rails, topology, config["seed"], profiles[config["profile"]], pinned)
    rows = [current.row(i) for i in stations]
    observations = read_json(base/"baseline.json")
    land = landmass(site, rows, observations, divisions)
    a, b = report["validation"]["sidewall_base_reference"]
    toes = {col: tuple(interpolate(a, b, i/(len(rails)-1)) for i in stations)
            for col in (0, len(rows[0])-1)}
    return config, base, prior, site, scene, report, profiles, current, land, toes


class SurfaceTiles:
    def __init__(self, surfaces, step=8):
        self.step = step
        self.tiles = defaultdict(set)
        self.faces = surfaces
        for i, (_, _, face) in enumerate(surfaces):
            for tile in self.keys(face):
                self.tiles[tile].add(i)

    def keys(self, triangle):
        x, y, _, u, v, _ = bounds(triangle)
        for i in range(int(x//self.step), int(u//self.step)+1):
            for j in range(int(y//self.step), int(v//self.step)+1):
                yield i, j

    def nearby(self, triangle):
        hits = self.tiles.get
        return (self.faces[i] for i in sorted(set().union(*(hits(k, ()) for k in self.keys(triangle)))))


def validate_contacts(site, meshes, scene):
    observed = [(part["name"], kind, tuple(face)) for part in site.parts
                for kind in ("render", "collision") for face in part[kind] if abs(cross(*face))>1e-8]
    road = [tuple(tuple(scene["road"]["vertices"][i]) for i in face) for face in scene["road"]["faces"]]
    tiles = SurfaceTiles(observed+[("protected deck", "render", f) for f in road])
    output = []
    for mesh in meshes:
        for face in mesh.faces[:len(mesh.faces)-mesh.sides]:
            output.append(tuple(mesh.vertices[i] for i in face))
    joins = 0
    max_join_width = 0.
    for top in output:
        for name, kind, source in tiles.nearby(top):
            overlap = triangle_overlap(top, source)
            if area(overlap) < 1e-6:
                continue
            delta = [height_at(p, top)-height_at(p, source) for p in overlap]
            if min(delta) <= .025 and max(delta) >= -.025:
                widths = [max(min(distance_fraction(p, a, b)[0] for a,b in zip(seam,seam[1:]))
                              for p in overlap)
                          for names,seam in zip(site.config["approaches"],scene["seams"]) if name in names]
                width = min(widths, default=float("inf"))
                if width > .15 or max(map(abs, delta)) > .025:
                    raise ValueError(f"Terrain intersects protected {kind} surface {name} near {overlap[0]}")
                joins += 1
                max_join_width = max(max_join_width, width)
    lamp = scene["prop"]
    errors = []
    modelled = output+road
    old_vertices = scene["terrain"]["vertices"]
    old_top = [tuple(old_vertices[i] for i in f) for f in scene["terrain"]["faces"]]
    for x, y, z in lamp["footprint"]:
        old = max(point_heights(x, y, old_top))
        new = max(point_heights(x, y, modelled), default=float("inf"))
        error = abs(new-old)
        if error > .025 or abs(new-z) > .08:
            raise ValueError(f"Terrain changes the retained lamp foundation at {(x, y)} "
                             f"(old {old:.4f}, new {new:.4f}, prop {z:.4f})")
        errors.append(error)
    return {"tested_retained_faces": len(observed), "generated_top_faces": len(output),
            "unapproved_overlaps": 0, "approach_contact_pairs": joins,
            "max_approach_contact_width": max_join_width, "lamp_max_contact_delta": max(errors)}


def reserve(site, chunks, col_member=COL_MEMBER, extra_ids=()):
    ids = sorted(c["id"] for c in chunks)
    names = {c["model"] for c in chunks}
    if (len(ids) != len(set(ids)) or len(names) != len(chunks) or
            any(not 0 < i < 32768 or i in (*site.config["model_ids"], *extra_ids) for i in ids) or
            any(not re.fullmatch(r"[a-z0-9_]{1,21}", title) for title in names)):
        raise ValueError("Terrain model identity reservation is invalid")
    sql = ",".join("?" for i in ids)
    if any(site.db.execute(f"SELECT model_id FROM {table} WHERE model_id IN ({sql})", ids).fetchone()
           for table in ("ide", "placement")):
        raise ValueError("Terrain model IDs conflict with the original world index")
    for path in (site.workspace/"game").rglob("*"):
        if path.is_file() and path.suffix.casefold() == ".ide":
            if any(int(m[1]) in ids for m in re.finditer(r"^\s*(\d+)\s*[, ]",
                                                        path.read_text(encoding="latin-1"), re.M)):
                raise ValueError(f"Terrain model ID conflicts with {path.name}")
    if (names | {Path(col_member).stem}) & {r["stem"] for r in site.assets.values()}:
        raise ValueError("Terrain member names conflict with the original world index")


def reuse_screen(site, generator, meshes):
    """Report registry candidates and evaluate local natural terrain shaped for this gap."""
    with closing(open_registry(catalogue_path(site.workspace, site.index), site.index)) as registry:
        candidates = search_assets(registry, category="terrain", terrain_extent=(30, 2), limit=12)
    tops = [replace(m, faces=m.faces[:-m.sides], sides=0,
                    edges=tuple((n,tuple(e for e in edges if isinstance(e[0],int)))
                                for n,edges in m.edges)) for m in meshes]
    local = []
    for part in site.parts:
        if part["role"] == "road":
            continue
        # Test the crest separately. The pilot also requires cliff faces.
        kind = {"render": part["render"], "collision": [f for f in part["collision"]
                                                         if abs(cross(*f))>1e-8],
                "placement": part["id"]}
        matches = [generator.select_mode(top, [kind])["mode"] for top in tops]
        local.append({"model": part["name"], "placement": part["id"],
                      "crest_fit": "asset-reuse" in matches})
    return {"registry_leads": candidates, "retained_instances": local,
            "decision": "Procedural shoulders and cliff skins for this bent, split corridor."}


class TerrainCollisionGenerator:
    def pack(self, mesh, origin, title, ident, surface):
        local = [tuple(a-b for a, b in zip(p, origin)) for p in mesh.vertices]
        quantized = [tuple(round(v*128)/128 for v in p) for p in local]
        for face in mesh.faces[:len(mesh.faces)-mesh.sides]:
            if cross(*(quantized[i] for i in face)) <= 1e-8:
                raise ValueError("COL3 quantization collapses or reverses a terrain top")
        return col3(local, mesh.faces, title, ident, surface), bounds(local)


class TerrainChunkExporter:
    def pack(self, generator, meshes, chunks, profile, wall, txd, origin, surface):
        models, render, collision = [], [], []
        for mesh, chunk in zip(meshes, chunks):
            title, ident = chunk["model"], chunk["id"]
            mapper = TerrainMaterialMapper()
            p, f, uv, normals, textures, assignments, vertices = mapper.map(mesh, profile, origin, wall)
            first, last = chunk["first"], chunk["last"]
            halo = generator.chunk(max(0, first-1), min(last+1, len(generator.solver.rails)-1))
            hp, _, _, hn, _, _, hi = mapper.map(halo, profile, origin, wall)
            shared_normals = {(hp[i], key[1]): hn[i] for key, i in hi.items()}
            for key, i in vertices.items():
                normals[i] = shared_normals[p[i], key[1]]
            col, extent = TerrainCollisionGenerator().pack(mesh, origin, title, ident, surface)
            collision.append(col)
            render.append((title+".dff", dff(p, f, uv, textures, title, normals=normals,
                                            face_materials=assignments)))
            models.append({"id": ident, "name": title, "texture_dictionary": txd,
                           "texture": textures[0], "textures": textures, "surface": surface,
                           "bounds": extent, "position": origin, "faces": len(f),
                           "upper_faces": len(f)-mesh.sides, "lod": None,
                           "vertices": len(p), "collision_vertices": len(mesh.vertices),
                           "matched_faces": True})
        archive = img([*render, (COL_MEMBER, b"".join(collision))])
        return archive, models, validate_buffers(archive, models, COL_MEMBER)


def register_terrain(data):
    return register_variant(data, PACKAGE_ROOT, "terrain")


def register_variant(data, root, basename, *, generated=True, resources=None):
    separator = b"\r\n" if b"\r\n" in data else b"\n"
    rows = data.splitlines(keepends=True)
    def normalized(row):
        return row.strip().lower().replace(b"\\", b"/")
    ipls = [i for i, row in enumerate(rows) if normalized(row) == ("ipl "+BASE_IPL).encode("ascii")]
    prefix = (root+"/"+basename+".").replace("/", "\\").encode("ascii")
    resource_names = (basename,) if resources is None else resources
    paths = [(root+"/"+name+".").replace("/", "\\").encode("ascii") for name in resource_names]
    if len(ipls) != 1 or any(path.lower() in data.lower() for path in (prefix,*paths)):
        raise ValueError("Expected one tested Phase 6 IPL registration and unused payload paths")
    rows[ipls[0]] = b"IPL "+prefix+b"ipl"+separator
    if generated:
        for kind, extension in ((b"IDE", b"ide"), (b"IMG", b"img")):
            n = max(i for i, row in enumerate(rows) if normalized(row).startswith(kind.lower()+b" "))
            rows[n+1:n+1] = [kind+b" "+path+extension+separator for path in paths]
    return b"".join(rows)


def text_exports(models, prior_ipl):
    definitions = ["objs", *(f"{m['id']}, {m['name']}, {m['texture_dictionary']}, 180, 0"
                             for m in models), "end", ""]
    ide = "\r\n".join(definitions).encode("ascii")
    old = prior_ipl.decode("ascii").splitlines()
    target = [row for row in old if row.startswith("30999, pe6argalfill,")]
    if len(target) != 1:
        raise ValueError("Tested prototype contains no unique replaceable fill placement")
    rows = []
    for m in models:
        xyz = ", ".join(f"{v:.9f}" for v in m["position"])
        rows.append(f"{m['id']}, {m['name']}, 0, {xyz}, 0, 0, 0, 1, -1")
    n = old.index(target[0])
    ipl = "\r\n".join([*old[:n], *rows, *old[n+1:], ""]).encode("ascii")
    warnings = []
    warn = lambda *items: warnings.append(items)
    ids = [m["id"] for m in models]
    old_inst, new_inst = list(fmt.ipl(prior_ipl, warn)), list(fmt.ipl(ipl, warn))
    if ([r[2] for r in fmt.ide(ide, warn)] != ids or [p.model for p in new_inst] != [30998,*ids,1294]
            or new_inst[0].position != old_inst[0].position
            or new_inst[-1].position != old_inst[-1].position
            or any(p.lod != -1 for p in new_inst) or warnings):
        raise ValueError("Terrain IDE or IPL round trip differs from the staged placements")
    return ide, ipl


def build(workspace, index, *, seed=None, profile=None, config_path=None):
    with ExitStack() as stack:
        config, base, prior, site, scene, previous, profiles, survey, land, toes = region_inputs(
            workspace, index, stack, config_path)
        selected = config["profile"] if profile is None else profile
        if selected not in profiles:
            raise ValueError(f"Unknown terrain profile {selected}")
        seed = config["seed"] if seed is None else seed
        if type(seed) is not int or not -(2**63) <= seed < 2**63:
            raise ValueError("Terrain seed must be a signed 64-bit integer")
        style = profiles[selected]
        solver = ElevationSolver(survey.rails, survey.divisions, seed, style, survey.pinned)
        generator = TerrainGenerator(solver, land, toes)
        specs = config["chunks"]
        if not specs or len({c["key"] for c in specs}) != len(specs):
            raise ValueError("Expected uniquely named terrain chunks")
        reserve(site, specs)
        meshes = [generator.chunk(c["first"], c["last"]) for c in specs]
        x0, y0, x1, y1 = site.config["bounds"]
        if any(not (x0<=x<=x1 and y0<=y<=y1) for mesh in meshes for x,y,_ in mesh.vertices):
            raise ValueError("Terrain exceeds its reviewed site footprint")
        required = {(i, j) for i, row in enumerate(land.states) for j, s in enumerate(row) if s == "missing"}
        seams = TerrainSeamValidator().validate(meshes, required)
        contact = validate_contacts(site, meshes, scene)
        bound = next(p for p in site.placements if p["name"] == "argls_road379")
        rasters = raster_names(site.read_asset(bound["txd_id"]))
        wall = config["wall_texture"]
        if {wall, *(p.texture for p in profiles.values())} - rasters:
            raise ValueError("At least one terrain profile raster is missing from the local TXD")
        origin = previous["models"][0]["position"]
        surface = stock_material(site, "argls_grass469")
        archive, models, round_trip = TerrainChunkExporter().pack(
            generator, meshes, specs, style, wall, bound["txd"], origin, surface)
        ide, ipl = text_exports(models, walk_file(base, "payload/"+BASE_IPL).read_bytes())
        baseline = walk_file(base, "payload/data/gta.dat").read_bytes()
        payload = {"data/gta.dat": register_terrain(baseline),
                   **{f"{PACKAGE_ROOT}/terrain.{ext}": data for ext, data in
                      (("img",archive), ("ide",ide), ("ipl",ipl))}}
        if any((site.workspace/"game"/path).exists() for path in payload if path != "data/gta.dat"):
            raise ValueError("Terrain payload path already exists in the original game")
        reuse = reuse_screen(site, generator, meshes)
        rows = [solver.row(i) for i in range(len(solver.rails))]
        observed_surfaces = []
        for part in site.parts:
            role = {"argls_mount436": "hill", "argls_grass465": "terrain underlay",
                    "argls_grass466": "terrain underlay", "argls_grass469": "terrain underlay"}.get(
                        part["name"], "road deck" if part["role"]=="road" else "unclassified")
            observations = {}
            for kind in ("render","collision"):
                faces = [f for f in part[kind] if abs(cross(*f))>1e-8]
                if faces:
                    elevations = [v[2] for f in faces for v in f]
                    observations[kind] = {"faces":len(faces),"elevation":[min(elevations),max(elevations)]}
            observed_surfaces.append({"role":role,"name":part["name"],"source":part["source"],**observations})
        chunks = [{"key": c["key"], "first": c["first"], "last": c["last"],
                   "model": c["model"], "id": c["id"], "bounds": bounds(m.vertices),
                   "vertices": m.vertices, "faces": m.faces, "sides": m.sides,
                   "slope": m.max_slope, "edges": m.edges, "cells": m.cells,
                   "mesh_sha256": hash_bytes(encoded([m.vertices, m.faces])), "validation": "offline passed"}
                  for c, m in zip(specs, meshes)]
        preview = {"site": config["site"], "bounds": site.config["bounds"], "rows": rows,
                   "mask": land.states, "features": land.features, "chunks": chunks,
                   "road": scene["road"], "centerline": scene["centerline"], "prop": scene["prop"],
                   "profiles": list(profiles), "profile": selected, "seed": seed,
                   "road_profile": {"source": "tested Phase 6 road deck",
                                    "left": [r[survey.divisions[0]] for r in rows],
                                    "right": [r[-survey.divisions[-1]-1] for r in rows],
                                    "center": scene["centerline"]}}
        report = {"site": config["site"], "phase6": config["source_phase6"], "profile": selected,
                  "seed": seed, "missing_cells": len(required), "protected_road_cells": sum(
                      Counter(row)["protected"] for row in land.states),
                  "seams": seams, "surface_validation": contact, "road_grade": previous["validation"]["profile_grade"],
                  "round_trip": round_trip, "asset_reuse": reuse, "models": models, "img_bytes": len(archive),
                  "observed_surfaces": observed_surfaces,
                  "indexed_water_in_bounds": sum(f["role"]=="water" for f in land.features),
                  "runtime": "Pending separate approval and game trial on a disposable copy"}
        site.verify()
        source = read_json(base/"baseline.json")
        source["checksums"] = {row["path"]: row["after"] for row in prior["files"] if row["path"] in BASE_PATHS}
        evidence = {"baseline.json": encoded(source), "scene.json": encoded(preview),
                    "validation.json": encoded(report), "config.json": encoded(config)}
        manifest = {"schema": 3, "site": config["site"], "phase6": config["source_phase6"],
                    "snapshot": site.snapshot, "road_publication": site.config["road_publication"],
                    "files": [{"path": p, "before": hash_bytes(baseline) if p=="data/gta.dat" else None,
                               "after": hash_bytes(data), "bytes": len(data)}
                              for p, data in sorted(payload.items())],
                    "evidence": {name: hash_bytes(data) for name, data in sorted(evidence.items())}}
        bundle = {**evidence, **{"payload/"+name: data for name, data in payload.items()},
                  "backup/data/gta.dat": baseline, "manifest.json": encoded(manifest)}
        report["manifest_sha256"] = hash_bytes(bundle["manifest.json"])
        return report, preview, bundle


def stage(workspace, index, *, dry_run=False, seed=None, profile=None, config_path=None):
    report, _, bundle = build(workspace, index, seed=seed, profile=profile, config_path=config_path)
    if dry_run:
        return report
    return publish(workspace, report, bundle)


def publish(workspace, report, bundle, directory_name="terrain_anne_argal"):
    analysis = workspace/"analysis"
    directory = analysis/directory_name
    destination = directory/report["manifest_sha256"]
    if any(p.is_symlink() or (p.exists() and redirected(p)) for p in (analysis, directory, destination)):
        raise ValueError("Stage must be local and unaliased")
    directory.mkdir(exist_ok=True)
    if destination.exists():
        for name, data in bundle.items():
            if walk_file(destination, name).read_bytes() != data:
                raise ValueError(f"Existing stage differs from regeneration: {name}")
    else:
        temporary = Path(mkdtemp(prefix=".stage-", dir=directory))
        for name, data in bundle.items():
            path = temporary/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        temporary.rename(destination)
    return {**report, "stage": str(destination)}
