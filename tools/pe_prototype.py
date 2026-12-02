"""Build the approved Anne–Argal prototype and produce deterministic previews."""
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from html import escape
from math import ceil, cos, hypot, sin, atan2
from pathlib import Path
from tempfile import mkdtemp
import json
import re

import pe_world_formats as fmt
from pe_asset_registry import dump
from pe_prototype_formats import COL_MEMBER, bounds, col3, col_materials, dff, img, raster_names, validate_buffers
from pe_prototype_site import Site, offset_frames, side_at
from pe_road_geometry import point_heights, inside


NAMES = ("pe6argalroad","pe6argalfill")
PACKAGE_ROOT = "data/pe_phase6"
ROAD_TEXTURE = "mountainsfs_dt_road"
GROUND_TEXTURE = "grasslong256"


def hash_bytes(value):
    return sha256(value).hexdigest()


def frame_at(frames, index):
    low = min(int(index),len(frames)-2)
    return offset_frames(frames[low],frames[low+1],index-low)


def seam(site,offset,side):
    names = site.config["approaches"][side]
    frames = site.frames
    def contact(index):
        p = side_at(frame_at(frames,index),offset)
        hits = [(z,name) for name in names if (z:=site.contact(p,name)) is not None]
        return min(hits,key=lambda h:abs(h[0]-p[2]),default=None)
    mid = len(frames)//2
    order = range(mid,-1,-1) if side==0 else range(mid,len(frames))
    found = next(((float(i),hit) for i in order if (hit:=contact(i))),None)
    if found is None:
        raise ValueError(f"missing approach contact at lateral offset {offset}")
    supported,hit = found
    gap = supported+(1 if side==0 else -1)
    if contact(gap):
        raise ValueError("approach contact continues across intended seam")
    for _ in range(13):
        middle = (supported+gap)/2
        test = contact(middle)
        if test is None:
            gap = middle
        else:
            supported,hit = middle,test
    xy = side_at(frame_at(frames,gap),offset)[:2]
    touching = side_at(frame_at(frames,supported),offset)[:2]
    residual = hypot(xy[0]-touching[0],xy[1]-touching[1])
    return {"index":gap,"xyz":(*xy,hit[0]),"model":hit[1],"xy_residual":residual}


def as_mesh(rows,columns):
    points = [rows[i][j] for i in range(len(rows)) for j in columns]
    n = len(columns)
    faces = []
    for i in range(len(rows)-1):
        for j in range(n-1):
            a = i*n+j
            faces.extend(((a,a+n,a+n+1),(a,a+n+1,a+1)))
    return points,faces


def upper(face,points):
    a,b,c = (points[i] for i in face)
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def shape(site,survey):
    half,shoulder = site.config["half_width"],site.config["shoulder"]
    width = half+shoulder
    offsets = (-width,-half,-half/2,0,half/2,half,width)
    ends = [[seam(site,off,side) for off in offsets] for side in (0,1)]
    sections = max(3,ceil(max(b["index"]-a["index"] for a,b in zip(*ends))/1.5))
    rows = []
    for i in range(sections+1):
        t = i/sections
        rows.append([])
        for off,a,b in zip(offsets,*ends):
            l,r = a["index"],b["index"]
            xy = side_at(frame_at(site.frames,l+t*(r-l)),off)[:2]
            # Smoothstep gives flat approach tangents and a common road and terrain crest.
            z = a["xyz"][2]+(b["xyz"][2]-a["xyz"][2])*(t*t*(3-2*t))
            rows[-1].append((*xy,z))
    road = as_mesh(rows,range(1,6))
    shoulders = [as_mesh(rows,range(0,2)),as_mesh(rows,range(5,7))]
    # Derive sidewall toe references from the retained approach model envelopes.
    bases = [min(p["bounds"][2] for p in site.parts if p["name"] in names)
             for names in site.config["approaches"]]
    walls,wall_faces = [],[]
    for j in (0,6):
        start = len(walls)
        for i,row in enumerate(rows):
            top = row[j]
            walls.extend((top,(*top[:2],bases[0]+(bases[1]-bases[0])*i/sections)))
        for i in range(sections):
            a = start+2*i
            pair = [(a,a+1,a+3),(a,a+3,a+2)]
            wall_faces.extend(pair if j==0 else [f[::-1] for f in pair])
    terrain,faces = [],[]
    for vertices,part in [*shoulders,(walls,wall_faces)]:
        faces.extend(tuple(i+len(terrain) for i in face) for face in part)
        terrain.extend(vertices)
    grade = max(abs(a[2]-b[2])/hypot(a[0]-b[0],a[1]-b[1])
                for left,right in zip(rows,rows[1:]) for a,b in zip(left,right))
    if grade>site.config["max_grade"]:
        raise ValueError(f"prototype grade {grade:.4f} exceeds configured limit")
    for vertices,triangles in [road,*shoulders]:
        if any(upper(face,vertices)<1e-6 for face in triangles):
            raise ValueError("prototype surface contains inverted or degenerate triangles")
    x0,y0,x1,y1 = site.config["bounds"]
    if not all(x0<=x<=x1 and y0<=y<=y1 for x,y,_ in road[0]+terrain):
        raise ValueError("prototype mesh exceeds the approved XY footprint")
    if any(inside(*point[:2],poly) for _,poly in survey["water"] for row in rows for point in row):
        raise ValueError("prototype corridor intersects indexed water")
    # Check interior triangle centroids for contact with retained surfaces at crest height.
    overlaps = []
    for vertices,triangles in [road,*shoulders]:
        for face in triangles:
            center = tuple(sum(vertices[i][axis] for i in face)/3 for axis in range(3))
            for kind in ("render","collision"):
                for height,name,ident in site.heights(center,kind):
                    if abs(height-center[2])<=.3:
                        overlaps.append((kind,name,ident,center))
    if overlaps:
        first = overlaps[0]
        raise ValueError(f"prototype overlaps retained {first[0]} surface {first[1]} near {first[3]}")
    return road,(terrain,faces),rows,ends,grade,bases


def select_prop(site,rows,terrain):
    prop_id = site.config["prop_id"]
    rows_found = site.db.execute("""
        SELECT p.id,p.model_id,i.name,i.raw,b.dff_id,b.txd_id,c.asset_id AS col_asset,
               c.bounds AS col_bounds,m.bounds AS mesh_bounds,p.issues
        FROM placement p JOIN model_binding b ON p.binding_id=b.id JOIN ide i ON i.id=b.ide_id
        JOIN mesh m ON m.asset_id=b.dff_id JOIN collider c ON c.id=b.col_id
        WHERE p.model_id=? AND p.issues=0 AND p.lod_index=-1 AND p.interior=0
        ORDER BY p.id LIMIT 1
    """,(prop_id,)).fetchone()
    if rows_found is None:
        raise ValueError("reused furniture has no complete source binding")
    for key in ("dff_id","txd_id","col_asset"):
        site.read_asset(rows_found[key])
    mesh,collision = (json.loads(rows_found[k]) for k in ("mesh_bounds","col_bounds"))
    i = len(rows)//2
    near,far = rows[i][5:7]
    x,y = ((a+b)/2 for a,b in zip(near[:2],far[:2]))
    local_min = min(mesh[2],collision[2])
    vcase,fcase = terrain
    faces = [tuple(vcase[j] for j in f) for f in fcase if upper(f,vcase)>0]
    ground = list(point_heights(x,y,faces))
    if not ground:
        raise ValueError("reused furniture has no generated terrain contact")
    z = max(ground)-local_min
    a,b = rows[i-1][3],rows[i+1][3]
    yaw = atan2(b[1]-a[1],b[0]-a[0])
    authored = (0.,0.,-sin(yaw/2),cos(yaw/2))
    rotation = fmt.instance_rotation(authored,0)
    x0,y0,x1,y1 = site.config["bounds"]
    footprint = [fmt.transform((lx,ly,local_min),(x,y,z),rotation)
                 for lx in (min(mesh[0],collision[0]),max(mesh[3],collision[3]))
                 for ly in (min(mesh[1],collision[1]),max(mesh[4],collision[4]))]
    for fx,fy,fz in footprint:
        g = list(point_heights(fx,fy,faces))
        if not g or abs(max(g)-fz)>.08 or not (x0<=fx<=x1 and y0<=fy<=y1):
            raise ValueError("furniture footprint leaves the terrain shoulder or approved extent")
        if any(hz>=fz-.15 for hz,_,_ in site.heights((fx,fy,fz),"collision")):
            raise ValueError("furniture footprint conflicts with retained collision")
    return {"model_id":prop_id,"name":rows_found["name"],"position":(x,y,z),
            "quaternion":authored,"source_placement":rows_found["id"],"ide":rows_found["raw"],
            "footprint":footprint,"ground":max(ground)}


def check_id_reservations(site):
    ids = set(site.config["model_ids"])
    if len(ids)!=2 or any(i<=0 or i>=32768 for i in ids):
        raise ValueError("prototype model ID reservations must fit the tested COL hint range")
    existing = site.db.execute("""
        SELECT model_id FROM ide WHERE model_id IN (?,?)
        UNION SELECT model_id FROM placement WHERE model_id IN (?,?)
    """,[*sorted(ids),*sorted(ids)]).fetchall()
    if existing:
        raise ValueError("prototype model IDs already occur in indexed definitions or placements")
    for path in (site.workspace/"game").rglob("*"):
        if path.suffix.casefold()!=".ide" or not path.is_file():
            continue
        for match in re.finditer(r"^\s*(\d+)\s*[, ]",path.read_text(encoding="latin-1"),re.M):
            if int(match[1]) in ids:
                raise ValueError(f"prototype model ID conflicts with {path.name}")
    marks = {row["stem"] for row in site.assets.values()}
    if (set(NAMES)|{Path(COL_MEMBER).stem})&marks:
        raise ValueError("prototype model names already occur in the source inventory")


def register(data):
    if b"pe_phase6" in data.lower():
        raise ValueError("prototype already registered in the source manifest")
    separator = b"\r\n" if b"\r\n" in data else b"\n"
    rows = data.splitlines(keepends=True)
    noncomment = [row.lstrip().upper() for row in rows]
    try:
        i = max(n for n,row in enumerate(noncomment) if row.startswith(b"IMG "))
        d = max(n for n,row in enumerate(noncomment) if row.startswith(b"IDE "))
        p = max(n for n,row in enumerate(noncomment) if row.startswith(b"IPL "))
    except ValueError as error:
        raise ValueError("source manifest lacks expected IMG, IDE and IPL sections") from error
    if not i<d<p:
        raise ValueError("source manifest directives have unexpected ordering")
    path = PACKAGE_ROOT.replace("/","\\").encode("ascii")
    for index,extra in ((p+1,[b"IPL "+path+b"\\corridor.ipl"]),
                        (d+1,[b"IDE "+path+b"\\corridor.ide"]),
                        (i+1,[b"IMG "+path+b"\\corridor.img"])):
        rows[index:index] = [line+separator for line in extra]
    return b"".join(rows)


def render_svg(report,generated=None):
    x0,y0,x1,y1 = report["site"]["bounds"]
    scale = min(940/(x1-x0),570/(y1-y0))
    def xy(point):
        return f"{40+(point[0]-x0)*scale:.2f},{650-(point[1]-y0)*scale:.2f}"
    heading = "Anne–Argal South · staged terrain and road" if generated else "Anne–Argal South · observed baseline"
    body = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1030" height="750" viewBox="0 0 1030 750">',
        '<rect width="1030" height="750" fill="#101b24"/>',
        f'<text x="40" y="38" fill="#e1edf2" font-family="Segoe UI, sans-serif" font-size="24">{escape(heading)}</text>',
        '<defs><clipPath id="site"><rect x="40" y="80" width="940" height="570"/></clipPath></defs>',
        '<g clip-path="url(#site)">',
        '<rect x="40" y="80" width="940" height="570" fill="#172530"/>',
    ]
    for part in report["placements"]:
        if part["hull"]:
            points = " ".join(map(xy,part["hull"]))
            body.append(f'<polygon points="{points}" fill="#587080" fill-opacity=".15" stroke="#476679"><title>{escape(part["name"] or "?")}</title></polygon>')
    for _,_,x,y,xx,yy in report["navigation"]:
        body.append(f'<polyline points="{xy((x,y))} {xy((xx,yy))}" fill="none" stroke="#d2b477" stroke-width="2"/>')
    if generated:
        for mesh,color in zip(generated,("#78c8ef","#6dbf8a")):
            vertices,faces = mesh
            for a,b,c in faces:
                if upper((a,b,c),vertices)>0:
                    points = " ".join(xy(vertices[i]) for i in (a,b,c))
                    body.append(f'<polygon points="{points}" fill="{color}" fill-opacity=".75"/>')
    line = " ".join(map(xy,report["proposal"]))
    body.append(f'<polyline points="{line}" fill="none" stroke="#bba4e5" stroke-width="1.6" stroke-dasharray="5 4"/>')
    for p in report["observations"][::3]:
        color = "#73dfaa" if p["collision"] else "#ff9b76"
        x,y = xy(p["xyz"]).split(",")
        body.append(f'<circle cx="{x}" cy="{y}" r="2.1" fill="{color}"/>')
    body.extend(['</g>',
                 '<text x="40" y="684" fill="#c3d3df" font-family="Segoe UI, sans-serif" font-size="15">Green/orange dots show original COL hits or misses along one shoulder trace. Dashed line shows the navigation proposal.</text>',
                 f'<text x="40" y="710" fill="#9bb5c7" font-family="Segoe UI, sans-serif" font-size="14">X {x0}–{x1} · Y {y0}–{y1} · North up · Model footprints show indexed bounds.</text>',
                 '</svg>'])
    return "\n".join(body).encode("utf-8")

def seam_checks(site,rows):
    result = []
    for side in (0,1):
        edge,inner = (rows[0],rows[1]) if side==0 else (rows[-1],rows[-2])
        residuals = []
        for a,b,c,d in zip(edge,edge[1:],inner,inner[1:]):
            for n in range(10):
                t = n/10
                x,y,z = (u+t*(v-u) for u,v in zip(a,b))
                vx,vy = (u+t*(v-u) for u,v in zip(c[:2],d[:2]))
                distance = hypot(x-vx,y-vy)
                if not distance:
                    raise ValueError("degenerate transition at seam")
                candidates = []
                for step in (0,.01,.025,.05,.1,.15):
                    for sign in (1,-1):
                        p = (x+sign*step*(x-vx)/distance,y+sign*step*(y-vy)/distance,z)
                        for model in site.config["approaches"][side]:
                            height = site.contact(p,model)
                            if height is not None:
                                candidates.append((step,abs(z-height)))
                    if candidates:
                        break
                if not candidates:
                    raise ValueError("transition leaves a seam wider than .15 game units")
                residuals.append(min(candidates))
        height = max(dz for _,dz in residuals)
        if height>.025:
            raise ValueError("transition height exceeds .025 game units")
        result.append({"stations":len(residuals),"max_xy":max(xy for xy,_ in residuals),"max_z":height})
    return result


def stock_material(site, model):
    p = next(p for p in site.placements if p["name"]==model)
    return Counter(col_materials(site.read_asset(p["col_asset"]),p["record_offset"])).most_common(1)[0][0]


def surface_payloads(site, meshes, origin):
    models,packed,collision = [],[],[]
    bound = next(p for p in site.placements if p["name"]=="argls_road379")
    dictionary = raster_names(site.read_asset(bound["txd_id"]))
    for ident,title,(vertices,faces),texture,base in zip(
            site.config["model_ids"],NAMES,meshes,(ROAD_TEXTURE,GROUND_TEXTURE),
            ("argls_road379","argls_grass469")):
        if texture.casefold() not in dictionary:
            raise ValueError(f"{texture} missing from reused dictionary")
        local = [tuple(a-b for a,b in zip(p,origin)) for p in vertices]
        uv = [(p[0]/10,p[1]/10) if title==NAMES[0] or i<len(local)//2 else
              (p[0]/10,p[2]/10) for i,p in enumerate(local)]
        surface = stock_material(site,base)
        packed.append((title+".dff",dff(local,faces,uv,texture,title)))
        collision.append(col3(local,faces,title,ident,surface))
        models.append({"id":ident,"name":title,"texture_dictionary":bound["txd"],
                       "texture":texture,"surface":surface,"bounds":bounds(local),
                       "upper_faces":sum(upper(face,vertices)>1e-8 for face in faces),
                       "faces":len(faces),"vertices":len(vertices),"position":origin})
    archive = img([*packed,(COL_MEMBER,b"".join(collision))])
    checks = validate_buffers(archive,models)
    return archive,models,checks


def text_payloads(models,prop):
    definitions = ["objs",*(f"{m['id']}, {m['name']}, {m['texture_dictionary']}, 180, 0"
                           for m in models),"end",""]
    placement = ["inst"]
    for item in [*models,{"id":prop["model_id"],"name":prop["name"],
                          "position":prop["position"],"quaternion":prop["quaternion"]}]:
        values = (*item["position"],*item.get("quaternion",(0,0,0,1)))
        placement.append(f"{item['id']}, {item['name']}, 0, "+
                         ", ".join(f"{v:.9f}" for v in values)+", -1")
    placement.extend(("end",""))
    ide,ipl = ("\r\n".join(rows).encode("ascii") for rows in (definitions,placement))
    findings = []
    warn = lambda *args: findings.append(args)
    ids = [m["id"] for m in models]
    if [row[2] for row in fmt.ide(ide,warn)]!=ids:
        raise ValueError("IDE round-trip changed model identifiers")
    parsed = list(fmt.ipl(ipl,warn))
    if ([p.model for p in parsed]!=[*ids,prop["model_id"]] or
            any(p.lod!=-1 or p.flags for p in parsed) or findings):
        raise ValueError("IPL round-trip changed placement definitions")
    for item,spec in zip(parsed,[*models,prop]):
        if any(abs(a-b)>1e-8 for a,b in zip(item.position,spec["position"])):
            raise ValueError("IPL round-trip changed placement coordinates")
    return ide,ipl


def scene_payload(road,terrain,prop,rows):
    return {"road":{"vertices":road[0],"faces":road[1]},
            "terrain":{"vertices":terrain[0],"faces":terrain[1]},
            "prop":prop,"seams":[rows[0],rows[-1]],"centerline":[row[3] for row in rows]}


def build(workspace,index):
    workspace,index = Path(workspace).resolve(),Path(index).resolve()
    with ExitStack() as stack:
        site = Site(workspace,index,stack)
        check_id_reservations(site)
        before = site.evidence()
        road,terrain,rows,ends,grade,bases = shape(site,before)
        seams = seam_checks(site,rows)
        prop = select_prop(site,rows,terrain)
        origin = (round(rows[0][3][0]),round(rows[0][3][1]),40.)
        archive,models,round_trip = surface_payloads(site,(road,terrain),origin)
        ide,ipl = text_payloads(models,prop)
        original_path = workspace/"game/data/gta.dat"
        source_manifest = original_path.read_bytes()
        manifest_after = register(source_manifest)
        files = {"data/gta.dat":manifest_after,**{f"{PACKAGE_ROOT}/{name}":data
                 for name,data in (("corridor.img",archive),("corridor.ide",ide),("corridor.ipl",ipl))}}
        if any((workspace/"game"/path).exists() for path in files if path!="data/gta.dat"):
            raise ValueError("a prototype payload path already exists in the source game")
        if original_path.read_bytes()!=source_manifest:
            raise ValueError("source game manifest changed during stage build")
        site.verify()
        before["dependencies"] = sorted(site.dependencies.values(),key=lambda d:dump(d["source"]))
        before["engine"] = {
            "source_checksums": {
                path:hash_bytes((workspace/"game"/path).read_bytes())
                for path in ("gta_sa.exe","gta_pe.exe","data/default.dat",
                             "fastman92limitAdjuster_GTASA.ini","PECore.ini","modloader/modloader.ini")
            },
            "performance": "Baseline game frame time, streaming and peak memory pending working-copy launch."
        }
        scene = scene_payload(road,terrain,prop,rows)
        validation = {"road_samples":len(rows),"seams":seams,"profile_grade":grade,
                      "seam_anchors":[side[3]["xyz"] for side in ends],
                      "centerline_length":sum(hypot(a[3][0]-b[3][0],a[3][1]-b[3][1])
                                              for a,b in zip(rows,rows[1:])),
                      "sidewall_base_reference":bases,
                      "seam_max_design_xy":.15,"seam_max_design_z":.025,"protected_crest_intersections":0,
                      "round_trip":round_trip,"collision_registration":"streamed IMG member "+COL_MEMBER,
                      "runtime":"pending working-copy test",
                      "navigation":"observational only; project road publication retained",
                      "fill_scope":"local crest and sidewalls; deep terrain contact and streaming require game testing"}
        report = {"site":site.config,"validation":validation,"models":models,"placement":prop}
        docs = {"baseline.json":dump(before).encode("ascii"),"scene.json":dump(scene).encode("ascii"),
                "validation.json":dump(report).encode("ascii"),"before.svg":render_svg(before),
                "after.svg":render_svg(before,(road,terrain))}
        manifest = {"schema":2,"site":site.config["site"],"approval_scope":site.config["approval"],
                    "snapshot":site.snapshot,"road_publication":site.config["road_publication"],
                    "files":[{"path":path,"before":hash_bytes(source_manifest) if path=="data/gta.dat" else None,
                              "after":hash_bytes(data),"bytes":len(data)} for path,data in sorted(files.items())],
                    "evidence":{name:hash_bytes(value) for name,value in sorted(docs.items())}}
        bundle = {**docs,**{"payload/"+name:data for name,data in files.items()},
                  "backup/data/gta.dat":source_manifest,
                  "manifest.json":dump(manifest).encode("ascii")}
        return report,manifest,bundle


def stage(workspace,index,dry_run=False):
    from pe_world_index import redirected

    workspace = Path(workspace).resolve()
    report,manifest,bundle = build(workspace,index)
    ident = hash_bytes(bundle["manifest.json"])
    report["manifest_sha256"] = ident
    report["affected_files"] = manifest["files"]
    report["dry_run"] = dry_run
    if dry_run:
        return report
    analysis = workspace/"analysis"
    directory = analysis/"prototype_anne_argal"
    destination = directory/ident
    if redirected(analysis) or any(p.is_symlink() or (p.exists() and redirected(p)) for p in (directory,destination)):
        raise ValueError("prototype staging directory must be local and unaliased")
    directory.mkdir(exist_ok=True)
    if destination.exists():
        for key,value in bundle.items():
            path = destination/key
            if path.is_symlink() or path.read_bytes()!=value:
                raise ValueError(f"existing stage differs from regeneration: {key}")
    else:
        temporary = Path(mkdtemp(prefix=".stage-",dir=directory))
        for name,data in bundle.items():
            target = temporary/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
        temporary.rename(destination)
    report["stage"] = str(destination)
    return report
