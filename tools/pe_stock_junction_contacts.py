"""Recover the first paired stock render and collision contact on each junction trace."""
from argparse import ArgumentParser
from contextlib import closing, ExitStack
from math import dist
from pathlib import Path

import pe_world_formats as fmt
from pe_asset_registry import locator
from pe_landmass_atlas import write
from pe_road_geometry import point_heights
from pe_terrain_engine import height_at
from pe_terrain_material_contacts import collision_surfaces, render_uv
from pe_urban import InstalledAssets
from pe_urban_field import face_interval,local_placements
from pe_world_build import encoded,file_hash,load
from pe_world_index import open_index


def first_contact(samples,meshes):
    for a,b in zip(samples,samples[1:]):
        if b['s']<=a['s']: continue
        start,end=a['xy'],b['xy']
        candidates=[]
        for ident,(render,col) in meshes.items():
            visible=[(span,uv,tex) for face,uv,tex in render if (span:=face_interval(start,end,face))]
            solid=[(span,mat) for face,mat in col if (span:=face_interval(start,end,face))]
            for (lo,hi,face),uv,tex in visible:
                for (low,high,collision),surface in solid:
                    left,right=max(lo,low),min(hi,high)
                    if right-left<1e-6: continue
                    def xy(t): return [v+(w-v)*t for v,w in zip(start,end)]
                    def delta(t): return height_at(xy(t),face)-height_at(xy(t),collision)
                    dl,dr=delta(left),delta(right)
                    if abs(dl)>.15:
                        if dl*dr>0 and abs(dr)>.15: continue
                        left+=(right-left)*((.15 if dl>0 else -.15)-dl)/(dr-dl)
                    point=xy(left)
                    candidates.append(dict(s=a['s']+left*(b['s']-a['s']),xy=point,
                        render_z=height_at(point,face),collision_z=height_at(point,collision),
                        placement=ident,texture=tex,uv=uv,surface=surface))
        if candidates:
            return min(candidates,key=lambda c:(c['s'],abs(c['render_z']-c['collision_z']),c['placement']))


def cross_section(samples,station,meshes):
    center=[p for p in samples if p['offset']==0]
    for a,b in zip(center,center[1:]):
        if not a['s']<=station<b['s']: continue
        start,end=a['xy'],b['xy']
        length=dist(start,end)
        ux,uy=((v-u)/length for u,v in zip(start,end))
        x=start[0]+(station-a['s'])*ux
        y=start[1]+(station-a['s'])*uy
        section=[]
        for i in range(-64,65):
            offset=i/2
            point=(x-uy*offset,y+ux*offset)
            finishes=set()
            for ident,(render,col) in meshes.items():
                visible=[(z,tex) for face,_,tex in render for z in point_heights(*point,[face])]
                solid=[(z,mat) for face,mat in col for z in point_heights(*point,[face])]
                finishes.update((ident,tex,mat) for z,tex in visible for h,mat in solid if abs(z-h)<=.15)
            section.append(dict(offset=offset,materials=sorted(finishes)))
        return dict(station=station,center=[x,y],direction=[ux,uy],samples=section)
    raise ValueError('No published station beyond the stock attachment')


def stock_meshes(a,root,survey,ids,expected_index):
    meshes={}
    x,y=survey['origin'][:2]
    radius=survey['reach']+250
    index=a/'project_eagle_world.sqlite'
    if file_hash(index)!=expected_index: raise ValueError('Stock inventory changed')
    with ExitStack() as stack:
        db=stack.enter_context(closing(open_index(index)))
        stock=InstalledAssets(root,db,stack)
        for row in local_placements(db,(x-radius,y-radius,x+radius,y+radius)):
            if row['id'] not in ids: continue
            rot=fmt.instance_rotation(tuple(row[k] for k in ('qx','qy','qz','qw')),row['flags'])
            origin=[row[k] for k in 'xyz']
            def transform(p): return fmt.transform(p,origin,rot)
            def payload(k):
                asset=stock.rows[row[k]]
                return stock.read(locator(asset,asset['kind'].lstrip('.')))
            meshes[row['id']]=(list(render_uv(payload('dff_id'),transform,with_texture=True)),
                collision_surfaces(payload('col_asset'),row['record_offset'],row['col_name'],transform))
        stock.source.verify()
    if meshes.keys()!=set(ids): raise ValueError('Missing requested stock placements')
    return meshes


def measure(root,path,ids):
    a=root/'analysis'
    survey=load(path)
    live=load(a/'active_construction_receipt.json')
    ledger=load(a/'construction_backlog.json')
    if live['manifest_sha256']!=survey['manifest'] or live['receipt']!=ledger['active_installation_receipt']:
        raise ValueError('Junction survey belongs to another installed release')
    meshes=stock_meshes(a,root,survey,ids,ledger['index_sha256'])
    contacts={}
    for arm,rows in survey['arms'].items():
        contacts[arm]={str(o):first_contact([p for p in rows if p['offset']==o],meshes)
                       for o in sorted({p['offset'] for p in rows})}
    widths={}
    for arm,rails in contacts.items():
        if all(rails.values()):
            station=max(r['s'] for r in rails.values())+2
            widths[arm]=cross_section(survey['arms'][arm],station,meshes)
    dest=path.with_name(path.stem+'-contacts.json')
    write(dest,encoded(dict(parent=live['manifest_sha256'],source=file_hash(path),placements=sorted(ids),contacts=contacts,cross_sections=widths)))
    for arm,rails in contacts.items():
        print(arm,[(o,round(c['s'],2),c['texture'],c['surface']) if c else (o,None) for o,c in rails.items()])


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('survey',type=Path)
    parser.add_argument('placements',type=int,nargs='+')
    args=parser.parse_args()
    measure(Path(__file__).resolve().parents[1],args.survey,args.placements)
