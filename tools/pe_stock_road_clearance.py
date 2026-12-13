"""Check the recovered junction footprint against stock geometry and the installed overlay."""
from argparse import ArgumentParser
from contextlib import ExitStack, closing
from pathlib import Path
import json
from math import isfinite

from pe_landmass_atlas import write
from pe_road_approach import active_package,check_occupied,installed_faces,radar_check
from pe_terrain_engine import area,cross,triangle_overlap
from pe_urban import InstalledAssets
from pe_urban_field import local_placements
from pe_world_build import encoded,file_hash,load
from pe_world_build_geometry import extent,Spatial
from pe_world_index import open_index


def water_clearance(op,rows):
    """Bound the entire pavement from below and every indexed water face from above."""
    heights=[s[k][2] for layer in ('render','collision')
             for s in op['layers'][layer]['sectors'] for k in ('a','b')]
    result=[]
    for row in rows:
        polygon=json.loads(row['polygon'])
        if len(polygon)<3 or not all(len(p)==3 and all(map(isfinite,p)) for p in polygon):
            raise ValueError('Unknown indexed water geometry')
        high=max(p[2] for p in polygon)
        result.append(dict(id=row['id'],water_max=high,deck_min=min(heights),
                           clearance=min(heights)-high))
    return result


def audit(path):
    root=Path(__file__).resolve().parents[1]
    a=root/'analysis'
    src=load(path)
    op_path=path.with_name(path.stem+'-opening.json')
    op=load(op_path)
    live=load(a/'active_construction_receipt.json')
    ledger=load(a/'construction_backlog.json')
    if live['receipt']!=ledger['active_installation_receipt'] or op['source']!=file_hash(path) or op['parent']!=live['manifest_sha256']:
        raise ValueError('Stale junction opening')
    folder=a/'phase9c_construction_batch'
    package=active_package(root,folder,op['parent'])
    x,y=src['origin'][:2]
    sectors=op['layers']['render']['sectors']
    # The center is a designed level constrained by the surrounding pavement.
    z=sum(s[k][2] for s in sectors for k in ('a','b'))/(2*len(sectors))
    deck=[((x,y,z),s['a'],s['b']) for s in sectors]
    if any(cross(*f)<=0 for f in deck): raise ValueError('Invalid junction triangle')
    bounds=extent([v for f in deck for v in f])
    with ExitStack() as stack:
        db=stack.enter_context(closing(open_index(a/'project_eagle_world.sqlite')))
        stock=InstalledAssets(root,db,stack)
        rows=local_placements(db,bounds)
        obstacles=check_occupied(stock,rows,deck)
        radar=radar_check(db,deck)
        separation=water_clearance(op,db.execute('SELECT id,polygon FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=? ORDER BY id',(bounds[0],bounds[2],bounds[1],bounds[3])))
        water=[r['id'] for r in separation]
        stock.source.verify()
    road=next(j for j in load(folder/'plan.json')['jobs'] if j['kind']=='road')
    installed=installed_faces(a/'phase6_working_game',package,road['material']['texture'])
    spatial=Spatial(deck,lambda f:f,size=16)
    overlay={role:{layer:sum(area(triangle_overlap(f,q)) for f in faces for q in spatial.query(f)) for layer,faces in layers.items()} for role,layers in installed.items()}
    result=dict(parent=op['parent'],opening=file_hash(op_path),center_design_z=z,bounds=bounds,radar=radar,water=water,water_clearance=separation,installed_overlap=overlay,stock=obstacles)
    write(path.with_name(path.stem+'-clearance.json'),encoded(result))
    print('overlay',overlay,'water',water,'radar',radar['native_centers'],len(radar['water_like']))
    for r in obstacles:
        print(r['model'],r.get('unresolved') or {k:len(v) for k,v in r['deck_face_hits'].items()})


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('survey',type=Path)
    audit(parser.parse_args().survey)
