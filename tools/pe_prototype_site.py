"""Read the approved Phase 6 site and sample observed surface evidence."""
from contextlib import closing
from hashlib import file_digest, sha256
from math import ceil, hypot
import json
from struct import error as StructError

from pe_asset_registry import MeshCache, locator, signature
from pe_road_geometry import col_triangles, point_heights, render_triangles
from pe_road_network import open_roads, proposal
from pe_world_formats import col, dff_clumps, instance_rotation, transform
from pe_world_index import open_index


def stations(points, step=1):
    output = [tuple(points[0])]
    for a,b in zip(points,points[1:]):
        count = max(1,ceil(hypot(b[0]-a[0],b[1]-a[1])/step))
        output.extend(tuple(x+(y-x)*n/count for x,y in zip(a,b)) for n in range(1,count+1))
    return output


def local_frames(points):
    for n, p in enumerate(points):
        before,after = points[max(n-1,0)],points[min(n+1,len(points)-1)]
        dx,dy = after[0]-before[0],after[1]-before[1]
        length = hypot(dx,dy)
        if not length:
            raise ValueError("duplicate prototype centerline station")
        yield p,(-dy/length,dx/length)


def side_at(frame, offset):
    p,n = frame
    return (p[0]+offset*n[0],p[1]+offset*n[1],p[2])


def offset_frames(a,b,t):
    pa,na = a
    pb,nb = b
    center = tuple(x+t*(y-x) for x,y in zip(pa,pb))
    x,y = (x+t*(y-x) for x,y in zip(na,nb))
    length = hypot(x,y)
    return center,(x/length,y/length)


class Site:
    def __init__(self, workspace, index, stack):
        self.workspace = workspace
        self.index = index
        self.index_signature = signature(index.stat())
        self.io = stack
        self.config = json.loads((workspace/"config/prototype_anne_argal.json").read_text(encoding="utf-8"))
        with index.open("rb") as handle:
            self.snapshot = file_digest(handle,"sha256").hexdigest()
        export = workspace/"analysis"/f"road_target_{self.config['road_publication']}.json"
        with export.open("rb") as handle:
            self.graph_hash = file_digest(handle,"sha256").hexdigest()
            handle.seek(0)
            graph = json.load(handle)
        if (graph["publication"]!=self.config["road_publication"]
                or graph["snapshot"]!=self.snapshot
                or "14" not in graph["validation"]["intentional_isolation"]):
            raise ValueError("road publication does not match prototype source or isolation scope")
        self.target_summary = {
            "published_directed_edges":len(graph["edges"]),
            "reviewed_repairs":len(graph["repairs"]),
            "without_physical_width_or_class":sum(e["width"] is None or e["road_class"] is None
                                                  for e in graph["edges"]),
            "intentional_isolation":graph["validation"]["intentional_isolation"],
        }
        with open_roads(workspace,index) as roads:
            known = roads.execute("SELECT 1 FROM road_publication WHERE digest=?",
                                  (self.config["road_publication"],)).fetchone()
            if not known:
                raise ValueError("required logical road publication is missing")
            self.route = proposal(roads,self.config["road_proposal"])
        self.db = stack.enter_context(closing(open_index(index)))
        self.db.execute("BEGIN")
        self.assets = {row["id"]:row for row in self.db.execute("SELECT * FROM asset")}
        self.reader = MeshCache(workspace,None,self.assets,stack)
        self.dependencies = {}
        self.frames = list(local_frames(stations(self.route["points"])))
        self.placements = self.local_placements()
        self.parts = [self.decode(p) for p in self.placements]

    def read_asset(self, ident):
        record = self.assets[ident]
        payload = self.reader.read(record)
        key = tuple(locator(record,record["kind"].lstrip(".")))
        self.dependencies[key] = {"source":key,"path":record["path"],
                                  "sha256":sha256(payload).hexdigest(),"bytes":len(payload)}
        return payload

    def local_placements(self):
        x0,y0,x1,y1 = self.config["bounds"]
        rows = self.db.execute("""
            SELECT p.*,coalesce(p.authored_name,i.name) AS name,
                   b.dff_id,b.txd_id,i.txd,i.raw AS ide_raw,b.candidates,b.ide_id,
                   c.asset_id AS col_asset,c.name AS col_name,c.record_offset,c.embedded
            FROM placement_spatial s JOIN placement p USING(id)
            LEFT JOIN model_binding b ON b.id=p.binding_id
            LEFT JOIN ide i ON i.id=b.ide_id LEFT JOIN collider c ON c.id=b.col_id
            WHERE s.maxx>=? AND s.minx<=? AND s.maxy>=? AND s.miny<=?
              AND p.interior=0 AND p.is_lod=0
            ORDER BY p.id
        """,(x0,x1,y0,y1))
        return [dict(row) for row in rows]

    def decode(self,p):
        origin = tuple(p[k] for k in "xyz")
        rotation = instance_rotation(tuple(p[k] for k in ("qx","qy","qz","qw")),p["flags"])
        render,collision = [],[]
        unknown = []
        try:
            if not p["dff_id"]:
                raise ValueError("missing DFF binding")
            render = render_triangles(self.read_asset(p["dff_id"]))
        except (ValueError,OSError,StructError) as error:
            unknown.append(f"render: {type(error).__name__}: {error}")
        try:
            if not p["col_asset"]:
                raise ValueError("missing COL binding")
            payload = self.read_asset(p["col_asset"])
            if p["embedded"]:
                records = [body for _,_,_,blocks in dff_clumps(payload) for body in blocks
                           if any(name==p["col_name"] and at==p["record_offset"]
                                  for name,_,_,at,_ in col(body))]
                if len(records)!=1:
                    raise ValueError("ambiguous embedded COL")
                payload = records[0]
            collision = col_triangles(payload,p["record_offset"],p["col_name"])
        except (ValueError,OSError,StructError) as error:
            unknown.append(f"collision: {type(error).__name__}: {error}")
        if p["issues"]:
            unknown.append(f"asset binding issues {p['issues']}")
        if p["txd_id"]:
            self.read_asset(p["txd_id"])
        self.read_asset(p["asset_id"])
        lod = None
        if p["lod_target"] is not None:
            row = self.db.execute("""
                SELECT p.asset_id,p.source_slot,p.model_id,b.dff_id,b.txd_id FROM placement p
                JOIN model_binding b ON b.id=p.binding_id WHERE p.id=?
            """,(p["lod_target"],)).fetchone()
            if not row:
                raise ValueError("linked LOD binding missing")
            lod = {"source":locator(self.assets[row["asset_id"]],"inst",row["source_slot"]),
                   "model_id":row["model_id"]}
            for k in ("asset_id","dff_id","txd_id"):
                if row[k]:
                    self.read_asset(row[k])
        return {"id":p["id"],"name":p["name"],"model":p["model_id"],"role":p["category"],
                "source":locator(self.assets[p["asset_id"]],"inst",p["source_slot"]),
                "position":origin,"rotation":rotation,"lod":lod,"unknown":unknown,
                "hull":json.loads(p["mesh_hull"] or "null"),
                "bounds":json.loads(p["mesh_bounds"] or "null"),
                "render":[tuple(transform(v,origin,rotation) for v in f) for f in render],
                "collision":[tuple(transform(v,origin,rotation) for v in f) for f in collision]}

    def heights(self,point,kind):
        x,y,z = point
        values = []
        for part in self.parts:
            for height in point_heights(x,y,part[kind]):
                if z-100<=height<=z+12:
                    values.append((height,part["name"],part["id"]))
        return sorted(set(values),reverse=True)

    def contact(self,point,model):
        x,y,z = point
        part = next((p for p in self.parts if p["name"]==model),None)
        if part is None or part["unknown"]:
            raise ValueError(f"approach {model} lacks qualified render or collision")
        return max((h for h in point_heights(x,y,part["render"]) if abs(h-z)<4 and
                    any(abs(h-c)<.05 for c in point_heights(x,y,part["collision"]))),default=None)

    def evidence(self):
        x0,y0,x1,y1 = self.config["bounds"]
        navigation = [list(row) for row in self.db.execute("""
            SELECT r.src,r.dst,r.x1,r.y1,r.x2,r.y2 FROM road_spatial s JOIN road r USING(id)
            WHERE s.maxx>=? AND s.minx<=? AND s.maxy>=? AND s.miny<=? ORDER BY r.id
        """,(x0,x1,y0,y1))]
        water = [(row[0],json.loads(row[1])) for row in self.db.execute("""
            SELECT id,polygon FROM water
            WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=? ORDER BY id
        """,(x0,x1,y0,y1))]
        observations = []
        for frame in self.frames:
            for offset in (-4,0,4):
                p = side_at(frame,offset)
                observations.append({"xyz":p,"offset":offset,"render":self.heights(p,"render"),
                                     "collision":self.heights(p,"collision")})
        source_rows = [{k:v for k,v in part.items() if k not in ("render","collision")} for part in self.parts]
        return {"snapshot":self.snapshot,"publication":self.config["road_publication"],
                "target_sha256":self.graph_hash,"site":self.config,
                "navigation":navigation,"proposal":self.route["points"],"water":water,
                "placements":source_rows,"observations":observations,
                "capabilities":"Upward DFF triangles and COL triangle faces. Runtime and non-triangle shapes require separate evidence."}

    def verify(self):
        if signature(self.index.stat())!=self.index_signature:
            raise ValueError("world index changed during prototype build")
        self.reader.verify()
