"""Build, review and export a logical reconstruction over the read-only world index."""
from collections import Counter, defaultdict
from contextlib import ExitStack, closing, contextmanager
from math import hypot, isfinite
from pathlib import Path
import json
import sqlite3
from struct import unpack_from, error as StructError

from pe_asset_registry import (JOIN, MeshCache, catalogue_path, digest, dump, effective_profile,
                               locator, open_registry, signature)
from pe_road_geometry import (col_triangles, contacts, distance_fraction, finite_path, inside,
                              intersection, render_triangles, sections)
from pe_road_topology import (BoundsGrid, angle, components, direction, extent, graph, nav_key, neighbors,
                              proposals, reachable, segment_index)
from pe_world_formats import FormatError, col, dff_clumps, instance_rotation, transform
from pe_world_index import REGION_NAMES, open_index, redirected
from pe_road_raster import extract

VERSION = 1
ANALYSIS_VERSION = 3
SCHEMA = """
CREATE TABLE IF NOT EXISTS road_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS road_feature(
    id INTEGER PRIMARY KEY,key TEXT UNIQUE NOT NULL, layer TEXT NOT NULL,
    geometry TEXT NOT NULL,detail TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS road_layer ON road_feature(layer,key);
CREATE VIRTUAL TABLE IF NOT EXISTS road_extent USING rtree(id,minx,maxx,miny,maxy);
CREATE TABLE IF NOT EXISTS road_decision(
    revision INTEGER PRIMARY KEY,key TEXT NOT NULL,basis TEXT NOT NULL,
    status TEXT NOT NULL,detail TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS road_decision_lookup ON road_decision(key,basis,revision);
CREATE TABLE IF NOT EXISTS road_authored(
    key TEXT NOT NULL,basis TEXT NOT NULL,layer TEXT NOT NULL,
    geometry TEXT NOT NULL,detail TEXT NOT NULL,PRIMARY KEY(key,basis)
);
CREATE TABLE IF NOT EXISTS road_component(node INTEGER PRIMARY KEY,component INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS road_component_members ON road_component(component,node);
CREATE TABLE IF NOT EXISTS road_publication(
    digest TEXT PRIMARY KEY,basis TEXT NOT NULL,decisions TEXT NOT NULL,report TEXT NOT NULL,note TEXT NOT NULL
);
"""


def road_path(workspace, index):
    directory = Path(workspace).resolve()/"analysis"
    path = directory/"world_builder.sqlite"
    if not directory.is_dir() or redirected(directory):
        raise ValueError("road database requires a real analysis directory")
    paths = [path,*(path.with_name(path.name+s) for s in ("-journal","-wal","-shm"))]
    if any(p.is_symlink() or (p.exists() and (redirected(p) or not p.is_file()
           or p.stat().st_nlink!=1)) for p in paths) or Path(index).resolve() in paths:
        raise ValueError("road database requires separate regular, unaliased files")
    return path


@contextmanager
def open_roads(workspace, index, write=False, create=False):
    path = road_path(workspace,index)
    mode = ("rwc" if create else "rw") if write else "ro"
    with closing(sqlite3.connect(path.as_uri()+f"?mode={mode}",uri=True,timeout=15)) as db:
        db.row_factory = sqlite3.Row
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version!=VERSION and not (create and version==0):
            raise ValueError("unsupported road planning database schema")
        if create:
            db.executescript(SCHEMA)
        if write:
            with db:
                db.execute("BEGIN IMMEDIATE")
                if not create:
                    check_index(db,index)
                yield db
        else:
            db.execute("BEGIN")
            check_index(db,index)
            yield db


def check_index(db,index):
    meta = dict(db.execute("SELECT key,value FROM road_meta"))
    if meta.get("index_signature") != dump(signature(Path(index).stat())):
        raise ValueError("road analysis uses a different observation index; run roads-build")
    return meta


def add_feature(db,key,layer,geometry,detail):
    row = db.execute("INSERT INTO road_feature(key,layer,geometry,detail) VALUES(?,?,?,?)",
                     (key,layer,dump(geometry),dump(detail)))
    x0,y0,x1,y1 = extent(geometry)
    db.execute("INSERT INTO road_extent VALUES(?,?,?,?,?)",(row.lastrowid,x0,x1,y0,y1))


def authored_feature(db,key,layer,geometry,detail):
    add_feature(db,key,layer,geometry,detail)
    db.execute("INSERT INTO road_authored VALUES(?,?,?,?,?)",
               (key,read_basis(db),layer,dump(geometry),dump(detail)))


def features(db, layers, bounds=None, limit=None):
    if not layers:
        return
    slots = ",".join("?" for _ in layers)
    sql = f"SELECT f.key,f.layer,f.geometry,f.detail FROM road_feature f WHERE f.layer IN ({slots})"
    params = list(layers)
    if bounds is not None:
        x0,y0,x1,y1 = bounds
        sql += " AND f.id IN (SELECT id FROM road_extent WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=?)"
        params.extend((x0,x1,y0,y1))
    sql += " ORDER BY f.key"
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    for row in db.execute(sql,params):
        yield {"id":row[0],"layer":row[1],"points":json.loads(row[2]),**json.loads(row[3])}


def surface_assets(workspace, world, registry, db, stack):
    assets = {a["id"]:a for a in world.execute("SELECT * FROM asset")}
    cache = MeshCache(workspace,None,assets,stack)
    selected = {}
    for row in registry.execute(JOIN+" WHERE p.category='road' OR c.category='road'"):
        profile = effective_profile(row)
        if profile["category"]=="road":
            selected[profile["key"]] = profile
    by_placement = {row["placement_id"]:selected[row["profile_key"]] for row in registry.execute("""
        SELECT u.* FROM usage u JOIN profile p ON p.key=u.profile_key
        LEFT JOIN correction c ON c.key=p.key AND c.basis=p.basis
        WHERE coalesce(c.category,p.category)='road'
    """) if row["profile_key"] in selected}
    meshes, support, known = {},{},{}
    diagnostics = Counter()
    hulls, hull_grid = {},BoundsGrid(64)
    for p in world.execute("""
        SELECT p.*,b.dff_id,c.asset_id AS col_asset,c.name AS col_name,c.record_offset,c.embedded
        FROM placement p LEFT JOIN model_binding b ON b.id=p.binding_id
        LEFT JOIN collider c ON b.col_id=c.id
        WHERE p.interior=0 AND p.is_lod=0 ORDER BY p.id
    """):
        profile = by_placement.get(p["id"])
        if not profile and p["category"] not in ("road","bridge"):
            continue
        source = locator(assets[p["asset_id"]],"inst",p["source_slot"])
        key = digest(source)
        origin = [p[d] for d in "xyz"]
        hull = json.loads(p["mesh_hull"] or "null")
        bounds = json.loads(p["mesh_bounds"] or "null")
        subtype = profile["subtype"] if profile else p["category"]
        info = {"source":source,"model_id":p["model_id"],"model":p["authored_name"],"role":subtype,
                "binding_issues":p["issues"],"asset_profile":profile["key"] if profile else None,
                "road_class":"special_crossing_ramp" if subtype in ("bridge","ramp") else None}
        if hull and bounds and len(hull)>=3:
            hulls[key] = (hull,bounds[2],bounds[5])
            hull_grid.add(extent(hull),key)
            add_feature(db,key+":mesh","footprint",hull,
                        {**info,"confidence":"low","method":"indexed convex render footprint"})
        sockets = (profile["road"] or {}).get("sockets") if profile else None
        if not sockets or not p["dff_id"] or p["issues"] & 39:
            diagnostics["missing sockets or unresolved render binding"] += 1
            continue
        dff_id, col_id, offset = p["dff_id"],p["col_asset"],p["record_offset"]
        cache_key = (dff_id,col_id,offset,p["col_name"],digest(sockets))
        if cache_key not in support:
            if dff_id not in meshes:
                try:
                    meshes[dff_id] = render_triangles(cache.read(assets[dff_id]))
                except (OSError,ValueError,StructError):
                    meshes[dff_id] = []
            col_key = (col_id,offset,p["col_name"])
            if col_key not in known:
                triangles = []
                if col_id:
                    try:
                        payload = cache.read(assets[col_id])
                        if p["embedded"]:
                            blocks = [b for _,_,_,chunks in dff_clumps(payload) for b in chunks]
                            matching = [b for b in blocks if any(
                                row[0].casefold()==p["col_name"].casefold() and row[3]==offset
                                for row in col(b))]
                            if len(matching)!=1:
                                raise FormatError("ambiguous embedded collider")
                            payload = matching[0]
                        triangles = col_triangles(payload,offset,p["col_name"])
                    except (OSError,ValueError,StructError):
                        diagnostics["unsupported collider faces"] += 1
                known[col_key] = triangles
            support[cache_key] = sections(sockets,meshes[dff_id],known[col_key])
        render,collision,samples = support[cache_key]
        if not render:
            diagnostics["render section failed sampled corridor test"] += 1
            continue
        quat = instance_rotation(tuple(p[d] for d in ("qx","qy","qz","qw")),p["flags"])
        points = [list(transform(s["position"],origin,quat)) for s in sockets]
        info.update(nodes=[key+":0",key+":1"], direction="unknown", width=[s["width"] for s in sockets],
                    samples=samples, step_max=2, z_tolerance=.45, confidence="medium")
        add_feature(db,key+":render","physical",points,
                    {**info,"method":"sampled upward DFF render faces"})
        if collision:
            add_feature(db,key+":col","collision",points,
                        {**info,"method":"sampled COL2/COL3 contact on same model",
                         "collider":locator(assets[col_id],"col",offset)})
        else:
            add_feature(db,key+":contact","missing",points,
                        {**info,"kind":"surface_contact_unverified",
                         "detail":"sampled render deck exists; COL support unknown or inconsistent"})
    cache.verify()
    return hulls,hull_grid,dict(diagnostics)


def water_index(world):
    water,grid = {},BoundsGrid(250)
    for row in world.execute("SELECT id,polygon FROM water"):
        poly = json.loads(row["polygon"])
        if len(poly)>=3:
            water[row["id"]]=poly
            grid.add(extent(poly),row["id"])
    return water,grid


def gps_header(workspace):
    src = workspace/"game/data/pecore_gps_graph.pegg"
    if not src.is_file():
        return {"present":False}
    with src.open("rb") as file:
        header = file.read(32)
    result = {"path":"game/data/pecore_gps_graph.pegg","bytes":src.stat().st_size,
              "recognized":header[:4]==b"PEGG" and len(header)==32}
    if result["recognized"]:
        result["counts_at_20_24"] = list(unpack_from("<2I",header,20))
    result["coverage"] = "unknown; topology mapping requires verified record semantics"
    return result


def network(world):
    nodes,edges,stats = graph(world)
    weak,forward,reverse = neighbors(nodes,edges)
    membership,sizes = components(weak)
    return nodes,edges,stats,weak,forward,reverse,membership,sizes


def city_anchors(world,nodes,membership,sizes):
    grid = BoundsGrid(250)
    for ident,point in nodes.items():
        grid.add(extent([point]),ident)
    zones = defaultdict(set)
    labels = defaultdict(set)
    for row in world.execute("SELECT * FROM zone WHERE type=3 ORDER BY region,id"):
        region = str(row["region"])
        labels[region].add(row["code"])
        bounds = tuple(row[k] for k in ("minx","miny","maxx","maxy"))
        for ident in grid.query(bounds):
            x,y,z = nodes[ident]
            if bounds[0]<=x<=bounds[2] and bounds[1]<=y<=bounds[3] and row["minz"]<=z<=row["maxz"]:
                zones[region].add(ident)
    result = {}
    for region in sorted(labels,key=int):
        local = zones[region]
        counts = Counter(membership[n] for n in local)
        component = max(counts,key=lambda c:(counts[c],sizes[c],-c),default=None)
        anchor = min((n for n in local if membership[n]==component),default=None)
        result[region] = {"label":REGION_NAMES.get(int(region),f"Region {region}"),
                          "zones":sorted(labels[region]),"anchor":anchor, "nodes":len(local),
                          "component":component,"component_node_count":sizes.get(component,0)}
    return result


def filtered_fit(point,hulls,hull_grid):
    x,y,z = point
    return any(lo-2<=z<=hi+2 and inside(x,y,hull) for hull,lo,hi in
               (hulls[key] for key in hull_grid.query(extent([point]))))


def gap_screen(db, nodes, segments, hulls, hull_grid, weak, component):
    unconfirmed = 0
    for key,(a,b) in segments.items():
        midpoint = tuple((p+q)/2 for p,q in zip(a,b))
        if filtered_fit(midpoint,hulls,hull_grid):
            continue
        unconfirmed += 1
        add_feature(db,f"gap:{key[0]}:{key[1]}","missing",[a,b],
                    {"kind":"nav_without_mapped_road_footprint",
                     "confidence":"low","source":[nav_key(i) for i in key],
                     "component":component[key[0]],"detail":"screening lead; exact surface survey is pending"})
    for node,links in weak.items():
        if len(links)==1:
            other = next(iter(links))
            add_feature(db,f"end:{node}","broken",[nodes[other],nodes[node]],
                        {"kind":"navigation_end","source":nav_key(node),"component":component[node],
                         "confidence":"low","detail":"may be a legitimate end, carriageway, or ramp"})
    _,grid = segment_index(nodes,segments)
    for row in list(features(db,["physical"])):
        a,b = row["points"]
        midpoint = [(p+q)/2 for p,q in zip(a,b)]
        radius = max(row["width"])/2+3
        near = False
        for key in grid.query(extent([midpoint],radius)):
            c,d = segments[key]
            distance,t = distance_fraction(midpoint,c,d)
            if distance<=radius and abs(midpoint[2]-(c[2]+t*(d[2]-c[2])))<=2:
                near = True
                break
        if not near:
            add_feature(db,row["id"]+":nav","missing",row["points"],
                        {"kind":"sampled_render_without_close_vehicle_centerline",
                         "confidence":"medium","source":row["source"],
                         "detail":"review use, grade and traffic requirements"})
    return unconfirmed


def build_roads(workspace,index,dry_run=False):
    workspace,index = Path(workspace).resolve(),Path(index).resolve()
    path = catalogue_path(workspace,index)
    basis_stat = signature(index.stat())
    asset_stat = signature(path.stat())
    config = json.loads((workspace/"config/road_hierarchy.json").read_text(encoding="utf-8"))
    with ExitStack() as stack:
        world = stack.enter_context(closing(open_index(index)))
        world.execute("BEGIN")
        registry = stack.enter_context(closing(open_registry(path,index)))
        registry.execute("BEGIN")
        registry_identity = dict(registry.execute("SELECT * FROM meta"))
        asset_reviews = [tuple(row) for row in registry.execute("SELECT * FROM correction ORDER BY key")]
        basis = digest([VERSION,ANALYSIS_VERSION,registry_identity["index_sha256"],registry_identity["input_version"],
                        asset_reviews,config])
        if dry_run:
            db = stack.enter_context(closing(sqlite3.connect(":memory:")))
            db.executescript(SCHEMA)
        else:
            db = stack.enter_context(open_roads(workspace,index,write=True,create=True))
            existing = dict(db.execute("SELECT * FROM road_meta"))
            if existing.get("basis")==basis and existing.get("index_signature")==dump(basis_stat):
                return {"reused":True,**baseline(db)}
        db.execute("DELETE FROM road_extent")
        db.execute("DELETE FROM road_feature")
        db.execute("DELETE FROM road_component")
        nodes,edges,stats,weak,_,_,membership,sizes = network(world)
        db.executemany("INSERT INTO road_component VALUES(?,?)",sorted(membership.items()))
        segments,segment_grid = segment_index(nodes,edges)
        anchors = city_anchors(world,nodes,membership,sizes)
        water,water_grid = water_index(world)
        hulls,hull_grid,diagnostics = surface_assets(workspace,world,registry,db,stack)
        unmapped = gap_screen(db,nodes,segments,hulls,hull_grid,weak,membership)
        for a,b,points,detail in proposals(nodes,weak,membership,sizes,segments,segment_grid,water,water_grid):
            add_feature(db,f"proposal:{a}:{b}","proposed",points,
                        {**detail,"connections":[a,b],"nodes":[nav_key(a),nav_key(b)],
                         "direction":"unreviewed","road_class":None,"width":None,
                         "confidence":"low","source":"endpoint continuation",
                         "elevation":{"endpoints":[points[0],points[-1]],"interior":"solver pending"},
                         "corridor":{"minimum_width":None,"water_review":bool(detail["water_polygons"])}})
        for key,layer,geometry,detail in db.execute("""
            SELECT key,layer,geometry,detail FROM road_authored WHERE basis=?
            AND key NOT IN (SELECT key FROM road_feature) ORDER BY key
        """,(basis,)).fetchall():
            add_feature(db,key,layer,json.loads(geometry),json.loads(detail))
        layers = dict(db.execute("SELECT layer,count(*) FROM road_feature GROUP BY layer"))
        ped = world.execute("SELECT count(*) FROM node WHERE vehicle=0").fetchone()[0]
        report = {"basis":basis,"counts":layers,"vehicle_nodes":len(nodes),
                  "vehicle_directed_edges":len(edges),"self_links":stats["self_links"],
                  "duplicate_vehicle_links":stats["duplicate_links"],
                  "cross_tile_vehicle_links":sum(a//65536!=b//65536 for a,b in edges),
                  "pedestrian_nodes":ped,"component_count":len(sizes),
                  "largest_components":sorted(sizes.values(),reverse=True)[:10],
                  "unmapped_navigation_segments":unmapped,"diagnostics":diagnostics,"anchors":anchors,
                  "gps":gps_header(workspace),"hierarchy":config,
                  "radar":json.loads(world.execute("SELECT value FROM meta WHERE key='radar'").fetchone()[0])}
        if signature(index.stat())!=basis_stat or signature(path.stat())!=asset_stat:
            raise ValueError("world index or asset catalogue changed during road analysis")
        if not dry_run:
            db.executemany("INSERT OR REPLACE INTO road_meta VALUES(?,?)",
                           (("basis",basis),("index_signature",dump(basis_stat)),
                            ("snapshot",registry_identity["index_sha256"]),("report",dump(report))))
            db.execute(f"PRAGMA user_version={VERSION}")
            if db.execute("PRAGMA quick_check").fetchone()[0]!="ok":
                raise ValueError("road planning database integrity check failed")
        return {"reused":False,"dry_run":dry_run,**report}

def latest_decisions(db):
    rows = db.execute("""
        SELECT d.* FROM road_decision d JOIN road_meta m ON m.key='basis' AND m.value=d.basis
        WHERE d.revision=(SELECT max(r.revision) FROM road_decision r
                          WHERE r.key=d.key AND r.basis=d.basis)
        ORDER BY d.key
    """)
    return {row["key"]: {"revision":row["revision"],"status":row["status"],**json.loads(row["detail"])}
            for row in rows}


def proposal(db,key):
    row = db.execute("SELECT geometry,detail FROM road_feature WHERE key=? AND layer='proposed'",
                     (key,)).fetchone()
    if row is None:
        raise ValueError("unknown road proposal")
    item = {"id":key,"points":json.loads(row[0]),**json.loads(row[1])}
    item.update(latest_decisions(db).get(key,{}))
    return with_intent(db,item)


def proposal_list(db,limit=100):
    if not 1<=limit<=1000:
        raise ValueError("proposal limit must be 1–1000")
    reviews = latest_decisions(db)
    rows = [with_intent(db,{**row,**reviews.get(row["id"],{})}) for row in features(db,["proposed"])]
    return sorted(rows,key=lambda r:(r.get("status")=="rejected",r["score"],r["id"]))[:limit]


def read_basis(db):
    return db.execute("SELECT value FROM road_meta WHERE key='basis'").fetchone()[0]


def add_proposal(db,world,a,b,points,note):
    if a==b or not note.strip():
        raise ValueError("choose two distinct authored anchors and give an evidence note")
    geometry = []
    for n in (a,b):
        row = world.execute("SELECT x,y,z FROM node WHERE vehicle=1 AND id=?",(n,)).fetchone()
        if row is None:
            raise ValueError(f"unknown vehicle anchor {n}")
        geometry.append(list(row))
    for u,v in ((a,b),(b,a)):
        if world.execute("SELECT 1 FROM node_link WHERE source=? AND destination=?",(u,v)).fetchone():
            raise ValueError("retained vehicle link already connects these anchors")
    points = finite_path(points if points is not None else geometry)
    if [points[0],points[-1]]!=geometry:
        raise ValueError("path endpoints must exactly match the selected FLA4 XYZ anchors")
    if a>b:
        a,b,points = b,a,points[::-1]
    key = f"proposal:{a}:{b}"
    if db.execute("SELECT 1 FROM road_feature WHERE key=?",(key,)).fetchone():
        raise ValueError("these endpoints already have a proposal; adjust it in review")
    length = sum(hypot(p[0]-q[0],p[1]-q[1]) for p,q in zip(points,points[1:]))
    authored_feature(db,key,"proposed",points,
                {"connections":[a,b],"nodes":[nav_key(a),nav_key(b)],"source":note,
                 "confidence":"low","score":length,"direction":"unreviewed","width":None,
                 "road_class":None,"complexity":"manual corridor survey required",
                 "elevation":{"endpoints":[points[0],points[-1]],"interior":"solver pending"},
                 "corridor":{"minimum_width":None}})
    return proposal(db,key)


def with_intent(db,row):
    points = row["points"]
    nearby = list(features(db,["intended"],extent(points,30),300))
    matches = []
    for feature in nearby:
        line = feature["points"]
        tested = [min(distance_fraction(point,a,b)[0] for a,b in zip(line,line[1:]))
                  for point in points]
        ratio = sum(d<=20 for d in tested)/len(tested)
        if ratio>=.5:
            matches.append({"id":feature["id"],"near_fraction":ratio,
                            "source":feature["evidence"],"confidence":feature["confidence"]})
    matches.sort(key=lambda r:(-r["near_fraction"],r["id"]))
    row["intended_alignment"] = matches[:4]
    if matches:
        row["score"] = round(row["score"] - 15*matches[0]["near_fraction"],5)
    widths = []
    for end,other in ((points[0],points[1]),(points[-1],points[-2])):
        best = None
        for feature in features(db,["collision"],extent([end],20),100):
            a,b = feature["points"]
            dist,t = distance_fraction(end,a,b)
            bearing = angle(direction(end,other),direction(a,b))
            z = a[2]+t*(b[2]-a[2])
            if dist<=12 and abs(z-end[2])<=2 and min(bearing,180-bearing)<=35:
                width = feature["width"][0]+t*(feature["width"][1]-feature["width"][0])
                option = (dist,feature["id"],width)
                if best is None or option<best:
                    best = option
        widths.append({"distance":best[0],"source":best[1],"width":best[2]} if best else None)
    row["endpoint_width_observations"] = widths
    touched = []
    for feature in features(db,["footprint"],extent(points),400):
        outline = feature["points"]
        if (any(inside(*point[:2],outline) for point in points)
                or any(intersection(a,b,c,d) for a,b in zip(points,points[1:])
                       for c,d in zip(outline,outline[1:]+outline[:1]))):
            touched.append(feature["id"])
    row["existing_road_footprint_hits"] = touched
    row["development_impact"] = ("road footprint overlaps require level and attachment review" if touched else
                                 "survey developed-area, utility and property clearances before construction")
    return row


def review(db,world,key,status,note,points=None,direction=None,road_class=None,width=None):
    if status not in ("accepted","rejected","pending") or not isinstance(note,str) or not note.strip():
        raise ValueError("a valid review status and evidence note are required")
    current = proposal(db,key)
    path = finite_path(points if points is not None else current["points"])
    if path[0]!=current["points"][0] or path[-1]!=current["points"][-1]:
        raise ValueError("review edits must preserve both authored anchors")
    policy = baseline(db)["hierarchy"]["classes"]
    direction = direction or current["direction"]
    road_class = road_class or current["road_class"]
    width = current["width"] if width is None else width
    if road_class is not None and road_class not in policy:
        raise ValueError("unknown road hierarchy class")
    if width is not None and (not isinstance(width,(int,float)) or not isfinite(width) or width<=0):
        raise ValueError("width must be finite and positive")
    if direction not in ("forward","reverse","both","unreviewed"):
        raise ValueError("invalid connection direction")
    if status=="accepted":
        if direction=="unreviewed" or road_class not in policy or width is None:
            raise ValueError("acceptance requires direction, road class and corridor width")
        low,high = policy[road_class]["width"]
        if not low<=width<=high:
            raise ValueError("width is outside the provisional hierarchy range")
        a,b = current["connections"]
        for u,v in ((a,b),(b,a)):
            if world.execute("SELECT 1 FROM node_link WHERE source=? AND destination=?",(u,v)).fetchone():
                raise ValueError("proposed connection duplicates a retained link")
        others = [item for item in accepted(db) if item["id"]!=key]
        issues = validate_paths(world,[(key,current["connections"],path)],others)
        if issues:
            raise ValueError("; ".join(issues[:4]))
    row = db.execute("INSERT INTO road_decision(key,basis,status,detail) VALUES(?,?,?,?)",
                     (key,read_basis(db),status,dump({"points":path,"note":note,"direction":direction,
                                                    "road_class":road_class,"width":width})))
    return {"id":key,"revision":row.lastrowid,"status":status}


def accepted(db):
    decisions = latest_decisions(db)
    return [{**row,**decisions[row["id"]]} for row in features(db,["proposed"])
            if decisions.get(row["id"],{}).get("status")=="accepted"]


def validate_paths(world, edited, others=()):
    nodes,edges,_ = graph(world)
    segments,grid = segment_index(nodes,edges)
    anchor_keys = {key:key for key in segments}
    for row in others:
        for n,(a,b) in enumerate(zip(row["points"],row["points"][1:])):
            key = (-1,len(segments))
            segments[key] = a,b
            anchor_keys[key] = (row["connections"][0] if n==0 else None,
                                row["connections"][1] if n==len(row["points"])-2 else None)
            grid.add(extent((a,b)),key)
    issues = []
    for key, anchors, path in edited:
        if len({tuple(p[:2]) for p in path})!=len(path):
            issues.append(f"{key} repeats a path vertex")
        for i,(a,b) in enumerate(zip(path,path[1:])):
            for c,d in zip(path[i+2:],path[i+3:]):
                if contacts(a,b,c,d):
                    issues.append(f"{key} intersects itself")
        if tuple(anchors) in edges or tuple(reversed(anchors)) in edges:
            issues.append(f"{key} duplicates a retained connection")
        new_segments = []
        for n,(a,b) in enumerate(zip(path,path[1:])):
            start = anchors[0] if n==0 else None
            end = anchors[1] if n==len(path)-2 else None
            for other in grid.query(extent([a,b],.001)):
                c,d = segments[other]
                for t,s in contacts(a,b,c,d):
                    if abs(a[2]+t*(b[2]-a[2])-c[2]-s*(d[2]-c[2]))>=3:
                        continue
                    own = start if t<1e-6 else end if t>1-1e-6 else None
                    match = anchor_keys[other][0] if s<1e-6 else anchor_keys[other][1] if s>1-1e-6 else None
                    if own is None or own!=match:
                        issues.append(f"{key} crosses or overlaps another route without a shared junction")
            new_segments.append((a,b,start,end))
        for a,b,start,end in new_segments:
            index_key = (-1,len(segments))
            segments[index_key] = a,b
            anchor_keys[index_key] = start,end
            grid.add(extent((a,b)),index_key)
    return sorted(set(issues))


def baseline(db):
    report = json.loads(db.execute("SELECT value FROM road_meta WHERE key='report'").fetchone()[0])
    report["counts"] = dict(db.execute("SELECT layer,count(*) FROM road_feature GROUP BY layer"))
    report["archived_authored_features"] = db.execute(
        "SELECT count(*) FROM road_authored WHERE basis!=?",(report["basis"],)).fetchone()[0]
    return report


def terrain_constraints(world,path,policy,width):
    water,grid = water_index(world)
    wet = [key for key in sorted(grid.query(extent(path,width/2))) if
           any(inside(*p[:2],water[key]) for p in path) or
           any(intersection(a,b,c,d) for a,b in zip(path,path[1:])
               for c,d in zip(water[key],water[key][1:]+water[key][:1]))]
    return {"elevation_anchors":[path[0],path[-1]],"interior_z":"preview only: solve with terrain",
            "min_corridor_width":width,"geometry_envelope_xy":extent(path,width/2),
            "grade_limit_provisional":policy["max_grade"],
            "radius_minimum_provisional":policy["min_curve_radius"],
            "water_intersections":wet,"crossing_requirements":"survey bridge/elevated or tunnel clearance" if wet
            else "survey ground tie-in and obstruction clearance",
            "support":"surface survey required"}


def validate_target(db,world,repairs=None):
    stats = baseline(db)
    nodes,edges,_,_,_,_,_,_ = network(world)
    repairs = accepted(db) if repairs is None else repairs
    issues = validate_paths(world,((r["id"],r["connections"],r["points"]) for r in repairs)) if repairs else []
    for row in repairs:
        a,b = row["connections"]
        for edge in ((a,b),(b,a)):
            keep = (row["direction"]=="both" or
                    (row["direction"]=="forward" and edge==(a,b)) or
                    (row["direction"]=="reverse" and edge==(b,a)))
            if keep:
                if edge in edges:
                    issues.append(f"{row['id']} duplicates a directed edge")
                edges.add(edge)
    weak,forward,reverse = neighbors(nodes,edges)
    membership,sizes = components(weak)
    anchors = stats["anchors"]
    reference = max((a["anchor"] for a in anchors.values() if a["anchor"] is not None),
                    key=lambda n:(sizes[membership[n]],-n),default=None)
    out,back = reachable(forward,reference),reachable(reverse,reference)
    regions = {}
    for region,info in anchors.items():
        ident = info["anchor"]
        status = ("no_vehicle_anchor" if ident is None else "reachable_both_ways" if ident in out and ident in back
                  else "one_direction_only" if ident in out or ident in back else "disconnected")
        regions[region] = {**info,"state":status,"anchor_key":nav_key(ident) if ident is not None else None}
    regions_by_component = defaultdict(list)
    for region,value in regions.items():
        if value["anchor"] is not None:
            regions_by_component[membership[value["anchor"]]].append(region)
    all_components = [{"id":key,"anchor":nav_key(key),"nodes":sizes[key],
                       "selected_regions":regions_by_component.get(key,[]),
                       "review_state":"has region anchor" if key in regions_by_component else "unclassified"}
                      for key in sorted(sizes,key=lambda k:(-sizes[k],k))]
    dangling = world.execute("""
        SELECT count(*) FROM node_link l LEFT JOIN node a ON a.id=l.source
        LEFT JOIN node b ON b.id=l.destination WHERE a.id IS NULL OR b.id IS NULL
    """).fetchone()[0]
    if dangling:
        issues.append(f"observation index has {dangling} dangling nav references")
    return {"topology_issues":sorted(set(issues)), "weak_components":len(sizes),
            "components_largest":sorted(sizes.values(),reverse=True)[:10],"components":all_components,
            "reference":nav_key(reference) if reference is not None else None,
            "region_connectivity":regions,"accepted_repairs":len(repairs),
            "retained_directed_edges":stats["vehicle_directed_edges"],"target_directed_edges":len(edges),
            "note":"logical reachability from largest-network reference; physical traversal is a separate check"}


def publish(db,world,note,exceptions):
    if not note.strip():
        raise ValueError("publication requires a review note")
    repairs = accepted(db)
    report = validate_target(db,world,repairs)
    if report["topology_issues"]:
        raise ValueError("resolve topology issues before publishing the target")
    open_regions = {r for r,value in report["region_connectivity"].items()
                    if value["state"]!="reachable_both_ways"}
    if set(exceptions)!=open_regions or any(not note.strip() for note in exceptions.values()):
        raise ValueError("record intentional isolation exceptions for unresolved region IDs: "+
                         ", ".join(sorted(open_regions,key=int)))
    report["intentional_isolation"] = exceptions
    basis = read_basis(db)
    key = digest([basis,repairs,report,note])
    db.execute("INSERT OR IGNORE INTO road_publication VALUES(?,?,?,?,?)",
               (key,basis,dump(repairs),dump(report),note))
    return {"publication":key,"approval_note":note,"validation":report}


def target_graph(db,world,publication=None):
    stats = baseline(db)
    if publication:
        row = db.execute("SELECT * FROM road_publication WHERE digest=? AND basis=?",
                         (publication,read_basis(db))).fetchone()
        if row is None:
            raise ValueError("unknown publication for current source snapshot")
        repairs,report = json.loads(row["decisions"]),json.loads(row["report"])
        approval = row["note"]
    else:
        repairs = accepted(db)
        report = validate_target(db,world,repairs)
        approval = None
    nodes,edges,meta = graph(world)
    policy = stats["hierarchy"]["classes"]
    target_edges = [{"from":nav_key(a),"to":nav_key(b),"direction":"forward",
                     "source":"FLA4 vehicle navigation","centerline":[nodes[a],nodes[b]],
                     "width":None,"road_class":None} for a,b in sorted(edges)]
    for repair in repairs:
        a,b = repair["nodes"]
        path = repair["points"]
        if repair["direction"] in ("forward","both"):
            target_edges.append({"from":a,"to":b,"direction":"forward","centerline":path,
                                 "source":repair["id"],"width":repair["width"],
                                 "road_class":repair["road_class"]})
        if repair["direction"] in ("reverse","both"):
            target_edges.append({"from":b,"to":a,"direction":"forward","centerline":path[::-1],
                                 "source":repair["id"],"width":repair["width"],
                                 "road_class":repair["road_class"]})
    return {"schema":1,"authority":"logical target; retained FLA4 and explicitly reviewed repairs",
            "snapshot":db.execute("SELECT value FROM road_meta WHERE key='snapshot'").fetchone()[0],
            "basis":stats["basis"],"publication":publication,"approval_note":approval,
            "validation":report,"nodes":[{"id":nav_key(i),"xyz":xyz,"flags":meta["flags"][i]}
                                         for i,xyz in sorted(nodes.items())],
            "edges":target_edges,
            "repairs":[{**r,"constraints":terrain_constraints(world,r["points"],policy[r["road_class"]],r["width"])}
                       for r in repairs],"hierarchy":stats["hierarchy"]}


def raster_extract(db,world,bounds,color=None,save=False):
    if (len(bounds)!=4 or any(not isfinite(v) for v in bounds)
            or bounds[0]>=bounds[2] or bounds[1]>=bounds[3]):
        raise ValueError("bounds must be finite xmin ymin xmax ymax")
    x0,y0,x1,y1 = bounds
    controls = [(r["points"][0],r["points"][-1]) for r in features(db,["physical"], bounds, 2000)]
    vehicle = [((row[0],row[1]),(row[2],row[3])) for row in world.execute("""
        SELECT r.x1,r.y1,r.x2,r.y2 FROM road_spatial s JOIN road r ON r.id=s.id
        WHERE s.maxx>=? AND s.minx<=? AND s.maxy>=? AND s.miny<=? ORDER BY r.id LIMIT 4000
    """,(x0,x1,y0,y1))]
    items,metadata = extract(world,bounds,baseline(db)["radar"],controls+vehicle,color)
    nearby = BoundsGrid(32)
    segments = controls+vehicle
    for n,segment in enumerate(segments):
        nearby.add(extent(segment),n)
    footprints = [row["points"] for row in features(db,["footprint"],bounds,2000)]
    for item in items:
        covered = 0
        points = item["points"]
        for p in points:
            indices = nearby.query(extent([p],12))
            if (any(distance_fraction(p,*segments[i])[0]<=12 for i in indices)
                    or any(inside(*p[:2],poly) for poly in footprints)):
                covered += 1
        item["comparison"] = {"covered_vertices":covered,"sampled_vertices":len(points),
                              "state":"mapped evidence nearby" if covered else "intent-only screening lead"}
    if save:
        for item in items:
            if db.execute("SELECT 1 FROM road_feature WHERE key=?",(item["id"],)).fetchone():
                continue
            authored_feature(db,item["id"],"intended",item["points"],
                        {"confidence":"low","direction":"unknown","road_class":None,
                         "width":None,"evidence":item["evidence"],
                         "comparison":item["comparison"],
                         "nodes":["raster:"+digest(p) for p in (item["points"][0],item["points"][-1])]})
    return {"method":metadata,"saved":save,"features":items}


def add_intent(db, points, note, source=None):
    points = finite_path(points,unknown_z=True)
    if not isinstance(note,str) or not note.strip():
        raise ValueError("intent requires an evidence note")
    if source is not None and not db.execute(
            "SELECT 1 FROM road_feature WHERE key=? AND layer='intended'",(source,)).fetchone():
        raise ValueError("unknown intended source line")
    key = "intent:"+digest([source,note,points])
    if not db.execute("SELECT 1 FROM road_feature WHERE key=?",(key,)).fetchone():
        authored_feature(db,key,"intended",points,
                    {"confidence":"medium","direction":"unknown","road_class":None,"width":None,
                     "nodes":["intent:"+digest(p) for p in (points[0],points[-1])],
                     "evidence":{"note":note,"adjusts":source}})
    return {"id":key,"points":points,"adjusts":source}
