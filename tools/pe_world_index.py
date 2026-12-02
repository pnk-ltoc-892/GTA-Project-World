"""Build a read-only spatial index of the local Project Eagle game."""
from collections import Counter, defaultdict
from contextlib import ExitStack
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
from math import floor, isfinite, isqrt
from pathlib import Path
import re
import sqlite3
import struct
import tempfile

from audit_game_inventory import inventory_files, inventory_manifests, read_at
import pe_world_formats as fmt
from pe_world_radar import RadarGrid, radar_texture

CELL = 250
SCHEMA_VERSION = 1
ISSUES = {"ide": 1, "dff": 2, "txd": 4, "col": 8, "name": 16, "ambiguous": 32}
REGION_NAMES = {1: "Los Santos", 2: "San Fierro", 3: "Las Venturas", 4: "Desert",
                5: "Liberty City", 6: "Vice City", 7: "Rose City", 8: "Carcer City",
                9: "Cheyenne / Frostwater", 10: "Independence", 11: "Jackalope",
                12: "Cottonmouth", 13: "Upstate Liberty", 14: "Bullworth"}
CLASSIFIERS = [
    ("placeholder", r"placeholder|dummy|unfinished|wip(?=_|$)|test(?:obj|cube|mesh)|temp(?:obj|mesh)"),
    ("bridge", r"bridge|viaduct|overpass"),
    ("vegetation", r"tree|bush|palm|vegetation|grass|shrub|pine|^veg[_0-9]"),
    ("road", r"road|street|freeway|highway|runway|asphalt|pavement|^rd_|[a-z]toprd"),
    ("terrain", r"terrain|seabed|shore|beach|cliff|mountain|land|^ground|hill"),
    ("building", r"build|tower|house|warehouse|apartm|hospital|hotel|office|store|shop|factory|garage|tenmnt"),
]
CLASSIFIERS = [(kind, re.compile(pattern, re.I)) for kind, pattern in CLASSIFIERS]

SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE manifest(ordinal INTEGER PRIMARY KEY, path TEXT, line INTEGER, command TEXT, target TEXT, requested TEXT);
CREATE TABLE asset(id INTEGER PRIMARY KEY, path TEXT, member TEXT, member_index INTEGER,
                   byte_offset INTEGER, stored_bytes INTEGER, kind TEXT, stem TEXT, priority INTEGER);
CREATE INDEX asset_stem ON asset(kind,stem);
CREATE TABLE diagnostic(asset_id INTEGER, line INTEGER, message TEXT);
CREATE TABLE ide(id INTEGER PRIMARY KEY, asset_id INTEGER, line INTEGER, section TEXT,
                 model_id INTEGER, name TEXT, txd TEXT, raw TEXT);
CREATE INDEX ide_model ON ide(model_id);
CREATE TABLE txd_parent(child TEXT, parent TEXT, asset_id INTEGER, line INTEGER);
CREATE TABLE mesh(asset_id INTEGER PRIMARY KEY, bounds TEXT, hull TEXT, quality TEXT);
CREATE TABLE collider(id INTEGER PRIMARY KEY, asset_id INTEGER, record_offset INTEGER, name TEXT,
                      model_hint INTEGER, version TEXT, bounds TEXT, embedded INTEGER);
CREATE INDEX collider_model ON collider(name COLLATE NOCASE);
CREATE TABLE model_binding(id INTEGER PRIMARY KEY, ide_id INTEGER, dff_id INTEGER, txd_id INTEGER,
                           col_id INTEGER, issues INTEGER, candidates TEXT, category TEXT, texture_name TEXT);
"""

def encode(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False) if obj is not None else None


def classify(model):
    label = model.casefold()
    for kind, pattern in CLASSIFIERS:
        if pattern.search(label):
            return kind
    return "other"


@dataclass(frozen=True, slots=True)
class Asset:
    id: int
    path: str
    member: str | None
    index: int | None
    offset: int
    length: int
    kind: str
    stem: str
    priority: int

    @property
    def label(self):
        return f"{self.path}::{self.member}" if self.member else self.path


class Builder:
    def __init__(self, workspace, db, files, stack):
        self.workspace, self.db, self.files = workspace, db, files
        self.stack = stack
        self.handles = {}
        self.assets = []
        self.index = defaultdict(list)
        self.definitions = defaultdict(list)
        self.parents = defaultdict(list)
        self.colliders = defaultdict(list)
        self.cells = defaultdict(Counter)
        self.names = {f["path"].casefold(): f for f in files}
        self.position_index = {}
        self.binary_families = defaultdict(set)
        self.stream_families = {}

    def handle(self, path):
        if path not in self.handles:
            self.handles[path] = self.stack.enter_context((self.workspace / path).open("rb"))
        return self.handles[path]

    def payload(self, asset):
        if asset.member is None:
            return (self.workspace / asset.path).read_bytes()
        return read_at(self.handle(asset.path), asset.offset, asset.length)

    def diagnostic(self, asset, line, message):
        self.db.execute("INSERT INTO diagnostic VALUES(?,?,?)", (asset.id if asset else None, line, message))

    def add_asset(self, path, priority, member=None, index=None, offset=0, length=None):
        member_path = Path(member if member is not None else path)
        asset = Asset(len(self.assets)+1, path, member, index, offset,
                      self.names[path.casefold()]["bytes"] if length is None else length,
                      member_path.suffix.lower(), member_path.stem.casefold(), priority)
        self.assets.append(asset)
        self.index[asset.kind, asset.stem].append(asset)
        return asset

    def discover(self):
        directives, _ = inventory_manifests(self.workspace, {k: r["path"] for k,r in self.names.items()})
        seen = set()
        for ordinal, row in enumerate(directives):
            if row["commented"] or not row["manifest_observed_in_log"]:
                continue
            command, path = row["command"], row["target"]
            self.db.execute("INSERT INTO manifest VALUES(?,?,?,?,?,?)",
                            (ordinal, row["manifest"], row["line"], command, path, row["requested"]))
            if path is None:
                self.diagnostic(None,row["line"],f"missing manifest target: {row['requested']}")
                continue
            if path in seen:
                continue
            seen.add(path)
            asset = self.add_asset(path, ordinal)
            if command == "IMG":
                handle = self.handle(path)
                handle.seek(0)
                try:
                    for index, name, offset, length in fmt.img_directory(handle, asset.length):
                        self.add_asset(path, ordinal, name, index, offset, length)
                except fmt.FormatError as error:
                    self.diagnostic(asset,None,str(error))
        for path in ("game/data/water.dat",):
            if path in self.names and path not in seen:
                self.add_asset(self.names[path]["path"],len(directives))
        self.db.executemany("INSERT INTO asset VALUES(?,?,?,?,?,?,?,?,?)",
                            ((a.id,a.path,a.member,a.index,a.offset,a.length,a.kind,a.stem,a.priority)
                             for a in self.assets))

    def parse_text_layers(self):
        for asset in self.assets:
            report = lambda line, issue: self.diagnostic(asset,line,issue)
            if asset.kind == ".ide":
                for line, section, model, name, texture, raw in fmt.ide(self.payload(asset),report):
                    if model is None:
                        child, parent = name.casefold(), texture.casefold()
                        self.parents[child].append(parent)
                        self.db.execute("INSERT INTO txd_parent VALUES(?,?,?,?)",(child,parent,asset.id,line))
                    else:
                        ide_id = self.db.execute("INSERT INTO ide VALUES(NULL,?,?,?,?,?,?,?)",
                                                 (asset.id,line,section,model,name,texture,raw)).lastrowid
                        self.definitions[model].append((ide_id, name, texture, asset.path, section))
            elif asset.kind == ".zon":
                self.db.executemany("INSERT INTO zone VALUES(NULL,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                    ((asset.id,line,code,kind,region,label,*bounds,raw)
                                     for line,code,kind,region,label,bounds,raw in fmt.zones(self.payload(asset),report)))
            elif asset.kind == ".dat" and asset.stem == "water" and asset.member is None:
                self.water(asset)

    def water(self, asset):
        for line, row in enumerate(self.payload(asset).decode("latin-1").splitlines(), 1):
            data = row.split("#",1)[0].strip()
            if not data or data.lower() in {"processed","end"}:
                continue
            fields = fmt.fields(data)
            try:
                if len(fields) not in (22, 29):
                    raise ValueError
                polygon = [tuple(map(float,fields[i:i+3])) for i in range(0,len(fields)-1,7)]
                if not all(isfinite(value) for point in polygon for value in point):
                    raise ValueError
                if len(polygon) == 4:
                    polygon[2],polygon[3] = polygon[3],polygon[2]
                x0,y0,_,x1,y1,_ = fmt.extrema(polygon)
                self.db.execute("INSERT INTO water VALUES(NULL,?,?,?,?,?,?,?,?)",
                                (asset.id,line,encode(polygon),int(fields[-1]),x0,x1,y0,y1))
            except ValueError:
                self.diagnostic(asset,line,"unrecognized processed water row")

    def register_collider(self, asset, record, embedded):
        name, model, version, offset, bounds = record
        col_id = self.db.execute("INSERT INTO collider VALUES(NULL,?,?,?,?,?,?,?)",
                                 (asset.id,offset,name,model,version,encode(bounds),embedded)).lastrowid
        self.colliders[name.casefold()].append((col_id,asset,bounds))
        return col_id,asset,bounds

    def scan_collision(self):
        for asset in self.assets:
            if asset.kind != ".col":
                continue
            try:
                for record in fmt.col(self.payload(asset)):
                    self.register_collider(asset,record,False)
            except fmt.FormatError as error:
                self.diagnostic(asset,None,str(error))

    @lru_cache(maxsize=None)
    def mesh(self, asset):
        try:
            bounds, hull, quality, records = fmt.dff(self.payload(asset))
            if bounds is None:
                self.diagnostic(asset,None,"DFF has no decoded bounds")
            self.db.execute("INSERT INTO mesh VALUES(?,?,?,?)",
                            (asset.id,encode(bounds),encode(hull),quality if bounds else "unavailable"))
            embedded = [self.register_collider(asset,record,True) for record in records]
            return bounds,hull,embedded
        except (fmt.FormatError,struct.error) as error:
            self.diagnostic(asset,None,str(error))
            return None,[],[]

    def rank(self, candidates, origin):
        source = Path(origin or ".").parent.parts
        def key(asset):
            target = Path(asset.path).parent.parts
            shared = 0
            for x,y in zip(source,target):
                if x.casefold() != y.casefold():
                    break
                shared += 1
            return -shared, asset.priority, asset.id
        return sorted(candidates,key=key)

    @lru_cache(maxsize=None)
    def bind(self, model, authored):
        matches = self.definitions[model]
        exact = [row for row in matches if authored and row[1].casefold() == authored.casefold()]
        definition = (exact or matches or [None])[0]
        ide_id, name, texture, origin, _ = definition or (None,authored or "",None,None,None)
        dffs = self.rank(self.index[".dff",name.casefold()],origin)
        txds = self.rank(self.index[".txd",texture.casefold()],origin) if texture else []
        parent_candidates = set()
        pending = [texture.casefold()] if texture else []
        while pending:
            parent = pending.pop()
            for candidate in self.parents[parent]:
                if candidate not in parent_candidates:
                    parent_candidates.add(candidate)
                    pending.append(candidate)
        inherited = [a.id for parent in sorted(parent_candidates) for a in self.index[".txd",parent]]
        dff = dffs[0] if dffs else None
        bounds,hull,embedded = self.mesh(dff) if dff else (None,[],[])
        colliders = [value for value in self.colliders[name.casefold()]
                     if value[1].kind == ".col" or value[1] == dff]
        colliders.extend(value for value in embedded if value not in colliders)
        colliders.sort(key=lambda row: (row[1] != dff, row[2] is None, row[1].path != (dff.path if dff else ""),row[1].priority,row[0]))
        col = colliders[0] if colliders else None
        issues = (
            (ISSUES["ide"] if not definition else 0) | (ISSUES["dff"] if not dff else 0) |
            (ISSUES["txd"] if texture and texture.lower() != "null" and not txds else 0) |
            (ISSUES["col"] if not col else 0) | (ISSUES["name"] if authored and definition and not exact else 0) |
            (ISSUES["ambiguous"] if len({v[1].casefold() for v in matches})>1 or
             max(len(dffs),len(txds),len(colliders))>1 else 0)
        )
        category = classify(name)
        alternatives = dict(ide=[r[0] for r in matches],dff=[a.id for a in dffs],
                            txd=[a.id for a in txds],col=[r[0] for r in colliders],txd_parents=inherited)
        binding_id = self.db.execute("INSERT INTO model_binding VALUES(NULL,?,?,?,?,?,?,?,?)",
                                     (ide_id,dff.id if dff else None,txds[0].id if txds else None,
                                      col[0] if col else None,issues,encode(alternatives),category,texture)).lastrowid
        return binding_id,category,issues,bounds,hull,col[2] if col else None

    def placements(self):
        source_ids = defaultdict(list)
        lod_requests = []
        pointed_to = set()
        grid = defaultdict(lambda: [0,0,0,0,0,0])
        for asset in self.assets:
            if asset.kind == ".ipl":
                source_ids[asset.stem].append(asset)
        for sources in source_ids.values():
            for asset in sources:
                report = lambda line, issue: self.diagnostic(asset,line,issue)
                try:
                    self.index_placements(asset, report, lod_requests)
                except (fmt.FormatError,struct.error) as error:
                    report(None,str(error))
        for ident, asset_id, parser_slot, lod_index, owner in lod_requests:
            target = self.position_index.get((owner.id,lod_index)) if owner else None
            if target is not None and target != ident:
                self.db.execute("UPDATE placement SET lod_target=?, lod_scope=? WHERE id=?",
                                (target,"local" if owner.id == asset_id else "stream parent",ident))
                pointed_to.add(target)
            else:
                self.db.execute("UPDATE placement SET lod_scope='unresolved' WHERE id=?", (ident,))
        self.db.executemany("UPDATE placement SET is_lod=1 WHERE id=?",((ident,) for ident in pointed_to))
        for row in self.db.execute("""
            SELECT x,y,category,issues,mesh_bounds,col_bounds FROM placement
            WHERE interior=0 AND is_lod=0
        """):
            x,y,category,issues,mesh_bounds,col_bounds = row
            item = grid[floor(x/CELL),floor(y/CELL)]
            item[0] += 1
            item[3] += int(bool(issues & 7))
            item[4] += int(category == "placeholder")
            for value,index in ((mesh_bounds if category=="terrain" else None,1),(col_bounds,2)):
                if value:
                    x0,y0,_,x1,y1,_ = json.loads(value)
                    left,right = floor(x0/CELL),floor(x1/CELL)
                    bottom,top = floor(y0/CELL),floor(y1/CELL)
                    if (right-left+1)*(top-bottom+1) <= 10000:
                        for i in range(left,right+1):
                            for j in range(bottom,top+1):
                                grid[i,j][index] += 1
        self.grid = grid

    def index_placements(self, asset, report, lod_requests):
        data = self.payload(asset)
        owner = asset
        if data[:4] == b"bnry":
            parent = re.sub(r"_stream\d+$", "", asset.stem)
            candidates = [candidate for candidate in self.index[".ipl",parent] if candidate.member is None]
            owner = candidates[0] if len(candidates) == 1 else None
        for p in fmt.ipl(data,report):
            ident,category,issues,bounds,hull,col = self.bind(p.model,p.authored_name)
            rotation = fmt.instance_rotation(p.rotation,p.flags)
            mesh_box,mesh_hull = fmt.footprint(bounds,hull,p.position,rotation)
            col_box,col_hull = fmt.footprint(col,None,p.position,rotation)
            placement = self.db.execute("""
                INSERT INTO placement(asset_id,source_slot,source_line,model_id,authored_name,flags,interior,
                  x,y,z,qx,qy,qz,qw,lod_index,binding_id,category,issues,mesh_bounds,mesh_hull,col_bounds,col_hull,is_lod)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,(asset.id,p.slot,p.line,p.model,p.authored_name,p.flags,p.flags&255,*p.position,*p.rotation,p.lod,
                 ident,category,issues,encode(mesh_box) if mesh_box else None,encode(mesh_hull) if mesh_hull else None,
                 encode(col_box) if col_box else None,encode(col_hull) if col_hull else None,
                 int(bool(p.authored_name and p.authored_name.casefold().startswith("lod"))))).lastrowid
            self.position_index[asset.id,p.slot] = placement
            if p.lod >= 0:
                lod_requests.append((placement,asset.id,p.slot,p.lod,owner))
            x,y,_ = p.position
            boxes = [(x,y,0,x,y,0)] + [b for b in (mesh_box,col_box) if b]
            self.db.execute("INSERT INTO placement_spatial VALUES(?,?,?,?,?)",
                            (placement,min(b[0] for b in boxes),max(b[3] for b in boxes),
                             min(b[1] for b in boxes),max(b[4] for b in boxes)))
        self.db.execute("""
            UPDATE placement SET is_lod=1 WHERE asset_id=? AND binding_id IN (
                SELECT model_binding.id FROM model_binding JOIN ide ON ide.id=model_binding.ide_id WHERE lower(ide.name) LIKE 'lod%'
            )
        """,(asset.id,))

    def roads(self):
        for asset in self.assets:
            match = re.fullmatch(r"nodes(\d+)",asset.stem)
            if asset.kind != ".dat" or asset.member is None or not match:
                continue
            try:
                nodes,edges = fmt.fla4(self.payload(asset), int(match[1]))
                self.db.executemany("INSERT INTO node VALUES(?,?,?,?,?,?,?,?)",nodes)
                self.db.executemany("INSERT INTO node_link VALUES(?,?)",edges)
            except (fmt.FormatError,sqlite3.IntegrityError) as error:
                self.diagnostic(asset,None,str(error))
        self.db.executescript("""
            CREATE INDEX node_link_source ON node_link(source);
            INSERT INTO road(src,dst,x1,y1,x2,y2)
            WITH connections AS (
                SELECT DISTINCT min(source,destination) src,max(source,destination) dst
                FROM node_link WHERE source<>destination
            )
            SELECT a.id,b.id,a.x,a.y,b.x,b.y FROM connections
              JOIN node a ON a.id=src JOIN node b ON b.id=dst
              WHERE a.vehicle=1 AND b.vehicle=1;
            INSERT INTO road_spatial SELECT id,min(x1,x2),max(x1,x2),min(y1,y2),max(y1,y2) FROM road;
        """)
        for x1,y1,x2,y2 in self.db.execute("SELECT x1,y1,x2,y2 FROM road"):
            self.grid[floor((x1+x2)/2/CELL),floor((y1+y2)/2/CELL)][5] += 1
        dangling = self.db.execute("SELECT count(*) FROM node_link LEFT JOIN node ON node.id=destination WHERE node.id IS NULL").fetchone()[0]
        if dangling:
            self.diagnostic(None,None,f"{dangling} FLA4 links have no indexed destination")

    def density(self):
        for factor in (1,4,16):
            totals = defaultdict(lambda: [0]*6)
            for (i,j),counts in self.grid.items():
                aggregate = totals[i//factor,j//factor]
                for index,count in enumerate(counts):
                    aggregate[index] += count
            self.db.executemany("INSERT INTO coverage VALUES(?,?,?,?,?,?,?,?,?)",
                                ((CELL*factor,i,j,*counts) for (i,j),counts in totals.items()))
        self.db.execute("""
            INSERT INTO region_summary(zone_id,objects,missing,placeholders,colliders,vehicle_nodes,review)
            SELECT z.id,coalesce(o.n,0),coalesce(o.missing,0),coalesce(o.placeholder,0),coalesce(o.col,0),
              (SELECT count(*) FROM node n WHERE n.vehicle=1 AND n.x BETWEEN z.minx AND z.maxx AND n.y BETWEEN z.miny AND z.maxy),
              CASE WHEN coalesce(o.n,0)>=5 AND o.placeholder>=3 THEN 'placeholder-named objects'
                   WHEN coalesce(o.n,0)>=8 AND o.missing*4>=o.n THEN 'many unresolved core references'
                   WHEN coalesce(o.n,0) BETWEEN 1 AND 8 AND (z.maxx-z.minx)*(z.maxy-z.miny)>=250000
                     THEN 'sparse exterior placements' END
            FROM zone z LEFT JOIN (
                SELECT z.id,count(*) n,sum((p.issues&7)!=0) missing,sum(p.category='placeholder') placeholder,
                       sum(p.col_bounds IS NOT NULL) col
                FROM zone z JOIN placement_spatial s ON s.maxx>=z.minx AND s.minx<=z.maxx AND s.maxy>=z.miny AND s.miny<=z.maxy
                JOIN placement p ON p.id=s.id WHERE z.type=3 AND p.interior=0 AND p.is_lod=0
                 AND p.x BETWEEN z.minx AND z.maxx AND p.y BETWEEN z.miny AND z.maxy
                GROUP BY z.id
            ) o ON o.id=z.id
            WHERE z.type=3
        """)

    def radar(self):
        ini = (self.workspace/"game/fastman92limitAdjuster_GTASA.ini").read_text(encoding="latin-1")
        size_match = re.search(r"^\s*Radar map size\s*=\s*(\d+)",ini,re.M|re.I)
        assets = [asset for asset in self.assets if asset.path.casefold().endswith("/radar.img") and asset.member]
        if not size_match or not assets:
            self.diagnostic(None,None,"radar archive or FLA radar size unavailable")
            return
        width = isqrt(len(assets))
        grid = RadarGrid(int(size_match[1]),width)
        tiles = {}
        cache = {}
        for asset in assets:
            match = re.fullmatch(r"radar(\d+)",asset.stem)
            if not match:
                continue
            tile = int(match[1])
            try:
                name,data = radar_texture(self.payload(asset))
                if not re.fullmatch(r"radar0*"+str(tile), name,re.I):
                    raise fmt.FormatError(f"radar texture {name} does not match tile {tile}")
            except fmt.FormatError as error:
                self.diagnostic(asset,None,str(error))
                continue
            digest = sha256(data).digest()
            if digest not in cache:
                cache[digest] = data
                self.db.execute("INSERT INTO radar_raster VALUES(?,?)",(digest,data))
            tiles[tile] = digest
            self.db.execute("INSERT INTO radar_tile VALUES(?,?,?)",(tile,asset.id,digest))
        if len(tiles) != width*width or set(tiles)!=set(range(width*width)):
            self.diagnostic(None,None,"radar tile indices do not form a complete square")
            return
        from pe_world_radar import sample
        ocean = {sample(cache[tiles[0]],x,y) for x in range(0,256,32) for y in range(0,256,32)}
        variants = {
            "east_x_north_y":lambda x,y:(x,y), "flip_x":lambda x,y:(-x,y),
            "flip_y":lambda x,y:(x,-y), "flip_both":lambda x,y:(-x,-y),
            "swap":lambda x,y:(y,x), "swap_flip_x":lambda x,y:(-y,x),
            "swap_flip_y":lambda x,y:(y,-x), "swap_flip_both":lambda x,y:(-y,-x),
        }
        scores = Counter({label:0 for label in variants})
        n = 0
        for x,y in self.db.execute("SELECT x,y FROM node WHERE vehicle=1 AND id%29=0"):
            n += 1
            for label, fn in variants.items():
                loc = grid.world_to_tile(*fn(x,y))
                if loc:
                    tile,u,v=loc
                    scores[label] += sample(cache[tiles[tile]],int(u*256),int(v*256)) not in ocean
        baseline = scores["east_x_north_y"]
        verified = n > 0 and baseline > max(v for k,v in scores.items() if k!="east_x_north_y") and baseline/n > .5
        info = dict(size=grid.size,columns=width,tile_size=grid.tile_size,
                    calibration=dict(samples=n,land_hits=dict(scores),orientation_validated=verified),
                    source=assets[0].path)
        self.meta("radar",info)
        if not verified:
            self.diagnostic(None,None,"radar orientation did not pass independent FLA4 land alignment")

    def meta(self,key,value):
        self.db.execute("INSERT INTO meta VALUES(?,?)",(key,encode(value)))


WORLD_SCHEMA = """
CREATE TABLE placement(
    id INTEGER PRIMARY KEY,asset_id INTEGER,source_slot INTEGER,source_line INTEGER,model_id INTEGER,
    authored_name TEXT,flags INTEGER,interior INTEGER,x REAL,y REAL,z REAL,qx REAL,qy REAL,qz REAL,qw REAL,
    lod_index INTEGER,lod_target INTEGER,lod_scope TEXT,binding_id INTEGER,category TEXT,issues INTEGER,
    mesh_bounds TEXT,mesh_hull TEXT,col_bounds TEXT,col_hull TEXT,is_lod INTEGER,
    UNIQUE(asset_id,source_slot)
);
CREATE INDEX placement_model ON placement(model_id);
CREATE INDEX placement_binding ON placement(binding_id);
CREATE INDEX ide_name ON ide(name COLLATE NOCASE);
CREATE VIRTUAL TABLE placement_spatial USING rtree(id,minx,maxx,miny,maxy);
CREATE TABLE zone(id INTEGER PRIMARY KEY,asset_id INTEGER,line INTEGER,code TEXT,type INTEGER,region INTEGER,
                  label TEXT,minx REAL,miny REAL,minz REAL,maxx REAL,maxy REAL,maxz REAL,raw TEXT);
CREATE TABLE water(id INTEGER PRIMARY KEY,asset_id INTEGER,line INTEGER,polygon TEXT,flags INTEGER,
                   minx REAL,maxx REAL,miny REAL,maxy REAL);
CREATE TABLE node(id INTEGER PRIMARY KEY,tile INTEGER,slot INTEGER,vehicle INTEGER,x REAL,y REAL,z REAL,flags INTEGER);
CREATE TABLE node_link(source INTEGER,destination INTEGER);
CREATE TABLE road(id INTEGER PRIMARY KEY,src INTEGER,dst INTEGER,x1 REAL,y1 REAL,x2 REAL,y2 REAL);
CREATE VIRTUAL TABLE road_spatial USING rtree(id,minx,maxx,miny,maxy);
CREATE TABLE coverage(size INTEGER,i INTEGER,j INTEGER,objects INTEGER,terrain INTEGER,colliders INTEGER,
                      missing INTEGER,placeholders INTEGER,roads INTEGER,PRIMARY KEY(size,i,j));
CREATE TABLE region_summary(zone_id INTEGER PRIMARY KEY,objects INTEGER,missing INTEGER,placeholders INTEGER,
                            colliders INTEGER,vehicle_nodes INTEGER,review TEXT);
CREATE TABLE radar_raster(digest BLOB PRIMARY KEY, payload BLOB);
CREATE TABLE radar_tile(tile INTEGER PRIMARY KEY,asset_id INTEGER,digest BLOB);
"""


def open_index(path):
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    db = sqlite3.connect(uri,uri=True)
    db.row_factory = sqlite3.Row
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version != SCHEMA_VERSION:
        db.close()
        raise ValueError(f"expected world index schema {SCHEMA_VERSION}, found {version}")
    return db


def redirected(path):
    stat = path.lstat()
    return path.is_symlink() or bool(getattr(stat,"st_file_attributes",0)&0x400)


def build(workspace, output, progress=print):
    workspace = Path(workspace).resolve()
    analysis = workspace/"analysis"
    output = Path(output).absolute()
    if output.parent != analysis or output.suffix.lower() != ".sqlite":
        raise ValueError("output must be a .sqlite file directly inside workspace analysis/")
    if any(path.exists() and redirected(path) for path in (analysis,output)):
        raise ValueError("output must use a real analysis directory and regular file")
    analysis.mkdir(exist_ok=True)
    before = sorted(inventory_files(workspace),key=lambda entry: entry["path"])
    with tempfile.NamedTemporaryFile(dir=analysis,suffix=".sqlite",delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with ExitStack() as stack:
            db = sqlite3.connect(temporary)
            stack.callback(db.close)
            db.executescript("PRAGMA journal_mode=DELETE; PRAGMA synchronous=OFF; PRAGMA temp_store=MEMORY;")
            db.executescript(SCHEMA+WORLD_SCHEMA+f"PRAGMA user_version={SCHEMA_VERSION};")
            builder = Builder(workspace,db,before,stack)
            for label, action in (
                ("Indexing configured archives",builder.discover),
                ("Reading definitions and scene layers",builder.parse_text_layers),
                ("Decoding collision records",builder.scan_collision),
                ("Resolving placements and geometry",builder.placements),
                ("Indexing FLA4 roads",builder.roads),
                ("Computing spatial coverage",builder.density),
                ("Decoding and calibrating radar",builder.radar),
            ):
                progress(label)
                action()
            summary = {table:db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                       for table in ("asset","ide","placement","mesh","collider","zone","water","node","node_link",
                                     "road","coverage","radar_tile","diagnostic")}
            builder.meta("counts",summary)
            builder.meta("schema_version",SCHEMA_VERSION)
            db.commit()
            if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("SQLite quick check failed")
        after = sorted(inventory_files(workspace),key=lambda entry: entry["path"])
        if before != after:
            raise ValueError("game inputs changed during the scan")
        temporary.replace(output)
        return summary
    finally:
        if temporary.exists():
            temporary.unlink()


