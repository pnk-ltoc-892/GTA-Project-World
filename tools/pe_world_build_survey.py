"""Extract draft, level-aware survey evidence from the current world index."""
from contextlib import ExitStack, closing
import json
from math import isfinite

from pe_urban import InstalledAssets
from pe_urban_field import local_placements, survey_faces
from pe_urban_geometry import rect
from pe_world_build_geometry import extent, polygons
from pe_world_index import open_index


def extract(workspace, request, index_hash):
    domains = polygons(request["polygons"])
    if not domains:
        raise ValueError("Specify the polygons to survey")
    low,high = request["z_range"]
    if low>=high:
        raise ValueError("Survey elevation band must be ordered")
    if not all(map(isfinite,(low,high))):
        raise ValueError("Survey elevation band must be finite")
    x,y,u,v = extent([p for d in domains for p in d])
    evidence = {kind:{layer:[] for layer in ("render","collision")} for kind in ("road","terrain")}
    evidence.update(index_sha256=index_hash,approval=request.get("approval"),complete=[],
                    unknown=[],protected=list(request.get("protected",[])),water=[],diagnostics=[])
    overrides = {int(placement):kind for placement,kind in request.get("surface_overrides",{}).items()}
    if set(overrides.values())-{"terrain","road"} or overrides and not request.get("approval"):
        raise ValueError("Surface role overrides require surveyed IDs, valid categories and approval")
    source = workspace/"analysis/project_eagle_world.sqlite"
    with ExitStack() as stack:
        db = stack.enter_context(closing(open_index(source)))
        stock = InstalledAssets(workspace,db,stack)
        evidence["water"] = [[[p[0],p[1]] for p in json.loads(r[0])] for r in db.execute(
            "SELECT polygon FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=? ORDER BY id",(x,u,y,v))]
        for row in local_placements(db,(x,y,u,v)):
            bounds = [json.loads(row[k]) for k in ("mesh_bounds","col_bounds") if row[k]]
            if bounds and all(b[5]<low or b[2]>high for b in bounds):
                continue
            if bounds:
                a,b,c,d = (min(q[0] for q in bounds),min(q[1] for q in bounds),
                           max(q[3] for q in bounds),max(q[4] for q in bounds))
                footprint = [rect(a,b,c,d)] if a<c and b<d else list(domains)
            else:
                footprint = list(domains)
            category = overrides.get(row["id"],row["category"])
            if category not in ("terrain","road","bridge"):
                evidence["protected"].extend(footprint)
                continue
            try:
                render,collision = survey_faces(stock,row)
                group = evidence["terrain" if category=="terrain" else "road"]
                for name,faces in (("render",render),("collision",collision)):
                    group[name].extend(f for f in faces if max(p[2] for p in f)>=low and
                                       min(p[2] for p in f)<=high)
            except (KeyError,TypeError,ValueError,OSError) as exc:
                evidence["unknown"].extend(footprint)
                evidence["diagnostics"].append({"placement":row["id"],"issue":str(exc)})
        evidence["unbounded_candidates"] = db.execute("""SELECT count(*) FROM placement p
            LEFT JOIN placement_spatial s ON s.id=p.id WHERE s.id IS NULL AND p.interior=0 AND p.is_lod=0""").fetchone()[0]
        stock.source.verify()
        evidence["dependencies"] = list(stock.dependencies.values())
    if request.get("approval") and request.get("reviewed_complete"):
        evidence["complete"] = request["reviewed_complete"]
    return evidence
