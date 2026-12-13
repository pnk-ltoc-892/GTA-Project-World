"""Checkpoint stock road loops and screen their centers against the installed build."""
from collections import Counter
from contextlib import ExitStack,closing
from pathlib import Path

from pe_block_ground import loops
from pe_landmass_atlas import write
from pe_road_approach import active_package,installed_faces
from pe_road_geometry import point_heights
from pe_urban import InstalledAssets
from pe_urban_field import local_placements,survey_faces
from pe_world_build import load,digest,encoded,file_hash
from pe_world_build_geometry import Spatial
from pe_world_index import open_index


def classify(db,stock,box,installed):
    x,y,u,v=box
    cx,cy=(x+u)/2,(y+v)/2
    if any(next(point_heights(cx,cy,layer.query([(cx,cy)])),None) is not None for layer in installed):
        return 'installed center'
    if db.execute('SELECT 1 FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=?',(x,u,y,v)).fetchone():
        return 'indexed water'
    if db.execute('SELECT 1 FROM node WHERE vehicle=1 AND x BETWEEN ? AND ? AND y BETWEEN ? AND ?',(x,u,y,v)).fetchone():
        return 'vehicle graph'
    unknown=False
    for row in local_placements(db,(cx,cy,cx,cy)):
        try:
            layers=survey_faces(stock,row)
        except (ValueError,KeyError,TypeError):
            unknown=True
            continue
        if any(next(point_heights(cx,cy,fs),None) is not None for fs in layers):
            return 'stock center'
    if unknown:return 'unresolved center'
    if max(u-x,v-y)>120:return 'subdivision survey'
    return 'inspect perimeter'


def run(root):
    a=root/'analysis'
    live=load(a/'active_construction_receipt.json')
    index=a/'project_eagle_world.sqlite'
    ledger=load(a/'construction_backlog.json')
    if live['receipt']!=ledger['active_installation_receipt'] or file_hash(index)!=ledger['index_sha256']:
        raise ValueError('Stale ledger')
    base=a/'phase9c_construction_batch'
    parent=active_package(root,base,live['manifest_sha256'])
    texture=next(j for j in load(base/'plan.json')['jobs'] if j['kind']=='road')['material']['texture']
    overlay=installed_faces(a/'phase6_working_game',parent,texture)
    installed=[Spatial(fs,lambda f:f,size=64) for layers in overlay.values() for fs in layers.values()]
    out=a/'phase9c_block_ground'/parent.checksum
    out.mkdir(parents=True,exist_ok=True)
    records=[]
    with ExitStack() as stack:
        db=stack.enter_context(closing(open_index(index)))
        stock=InstalledAssets(root,db,stack)
        roads=list(db.execute("""SELECT p.*,coalesce(p.authored_name,i.name) AS label,
              b.dff_id,c.asset_id AS col_asset,c.name AS col_name,c.record_offset,c.embedded
              FROM placement p LEFT JOIN model_binding b ON b.id=p.binding_id
              LEFT JOIN ide i ON i.id=b.ide_id LEFT JOIN collider c ON c.id=b.col_id
              WHERE p.interior=0 AND p.is_lod=0 AND p.category='road' ORDER BY p.id"""))
        for start in range(0,len(roads),100):
            if live!=load(a/'active_construction_receipt.json'):raise ValueError('Build changed during survey')
            path=out/f'roads-{start:05}.json'
            group=roads[start:start+100]
            key=[parent.checksum,ledger['index_sha256'],[r['id'] for r in group],file_hash(Path(__file__)),file_hash(Path(__file__).with_name('pe_block_ground.py'))]
            if path.exists():
                cached=load(path)
                if cached['checksum']==digest(encoded([key,cached['rows']])):
                    records.extend(cached['rows'])
                    continue
            batch=[]
            for road in group:
                result=dict(placement=road['id'],model=road['label'],blocks=[])
                try:
                    _,collision=survey_faces(stock,road)
                    for box in loops(collision):
                        result['blocks'].append(dict(bounds=box,status=classify(db,stock,box,installed)))
                except (KeyError,ValueError,TypeError) as exc:
                    result['error']=str(exc)
                batch.append(result)
            stock.source.verify()
            write(path,encoded(dict(checksum=digest(encoded([key,batch])),rows=batch)))
            records.extend(batch)
            if start%500==0:print(len(records),len(roads),flush=True)
    stats=Counter(b['status'] for r in records for b in r['blocks'])
    report=dict(parent=parent.checksum,screened=len(records),unresolved=sum('error' in r for r in records),
                classifications=stats,scope='Rectangular road loops over 12 units wide. Center tests only.',
                roads=[r for r in records if r['blocks'] or 'error' in r])
    write(out/'inventory.json',encoded(report))
    print(report['screened'],report['unresolved'],stats)


if __name__=='__main__':
    run(Path(__file__).resolve().parents[1])
