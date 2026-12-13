"""Locate rail draw surfaces in mixed stock meshes without assigning the whole mesh to rail."""
from collections import Counter
from contextlib import ExitStack,closing
from pathlib import Path
from struct import iter_unpack
import json

import pe_world_formats as fmt
from pe_asset_registry import open_registry,locator
from pe_landmass_atlas import write
from pe_road_geometry import point_heights,col_triangles
from pe_terrain_engine import area
from pe_terrain_material_contacts import draw_faces,material_textures
from pe_urban import InstalledAssets
from pe_world_build import encoded,file_hash,load
from pe_world_build_geometry import Spatial
from pe_world_index import open_index


TEXTURES={'ws_traintrax1','railtrack_64','traintrack','cunte_traintraxx2',
          'pr_traintrax1','ws_traxonconcdirty','ws_traintrax1v2','railway_dirt64'}


def rail_faces(raw):
    for frames,geos,atomics,_ in fmt.dff_clumps(raw):
        for frame,mesh in atomics:
            version,geo=geos[mesh]
            textures=material_textures(geo)
            if not {str(t).lower() for t in textures}&TEXTURES:continue
            body,flags,count,_,_,start=fmt.geometry_layout(geo,version)
            if flags&0x01000000:raise ValueError('Native stock layout')
            points=[fmt.frame_point(frames,frame if frames else -1,p) for p in fmt.geometry(geo,version)[0]]
            triangles=iter_unpack('<4H',body[start:start+count*8])
            used=set()
            for b,a,m,c in draw_faces(geo,triangles,textures):
                key=tuple(sorted((a,b,c)))
                if m>=len(textures) or max(key)>=len(points):raise ValueError('Invalid stock face')
                if str(textures[m]).lower() in TEXTURES and key not in used:
                    used.add(key)
                    yield textures[m],tuple(points[i] for i in key)


def routes(root):
    segments=[];sources={}
    for path in sorted((root/'game/data/Paths').glob('tracks*.dat')):
        count,*lines=path.read_text().splitlines()
        points=[tuple(map(float,line.split()[:3])) for line in lines]
        if int(count)!=len(points) or any(len(p)!=3 for p in points):
            raise ValueError('Unknown track layout '+path.name)
        sources[path.name]=dict(points=len(points),sha256=file_hash(path))
        segments.extend((path.name,a,b) for a,b in zip(points,points[1:]))
    if not segments:raise ValueError('Missing rail path evidence')
    return sources,Spatial(segments,lambda s:s[1:],size=64)


def proximity(p,paths):
    x,y,z=p
    matches=[]
    for name,a,b in paths.query(((x-5,y-5),(x+5,y+5))):
        dx,dy=b[0]-a[0],b[1]-a[1]
        if not dx and not dy:continue
        t=min(1,max(0,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
        d=((x-a[0]-dx*t)**2+(y-a[1]-dy*t)**2)**.5
        dz=abs(z-a[2]-(b[2]-a[2])*t)
        if d<=5 and dz<=3:matches.append((d,dz,name))
    return min(matches) if matches else None


def measure(stock,row,paths):
    if row['issues'] or row['embedded'] or not row['dff_id'] or not row['col_asset']:
        raise ValueError('Unresolved geometry binding')
    def payload(k):
        asset=stock.rows[row[k]]
        return stock.read(locator(asset,asset['kind'].lstrip('.')))
    origin=tuple(row[t] for t in 'xyz')
    rot=fmt.instance_rotation(tuple(row[t] for t in ('qx','qy','qz','qw')),row['flags'])
    def transform(f):return [fmt.transform(p,origin,rot) for p in f]
    collision=Spatial((transform(f) for f in col_triangles(payload('col_asset'),row['record_offset'],
                                                         row['col_name'])),lambda f:f,size=16)
    result=[]
    for texture,f in rail_faces(payload('dff_id')):
        tri=transform(f)
        if area(tri)<1e-5:continue
        p=tuple(sum(axis)/3 for axis in zip(*tri))
        levels=list(point_heights(*p[:2],collision.query([p])))
        result.append(dict(texture=texture,vertices=tri,path=proximity(p,paths),
                           collision_delta=min((abs(p[2]-z) for z in levels),default=None)))
    if not result:raise ValueError('No projected rail draws')
    return result


def run(root):
    a=root/'analysis'
    index=a/'project_eagle_world.sqlite'
    ledger=load(a/'construction_backlog.json')
    live=load(a/'active_construction_receipt.json')
    if live['receipt']!=ledger['active_installation_receipt'] or file_hash(index)!=ledger['index_sha256']:
        raise ValueError('Stale survey index')
    sources,paths=routes(root)
    records=[];counts=Counter()
    with ExitStack() as stack:
        reg=stack.enter_context(closing(open_registry(a/'asset_registry.sqlite',index)))
        db=stack.enter_context(closing(open_index(index)))
        stock=InstalledAssets(root,db,stack)
        candidates={key for key,detail in reg.execute('SELECT key,detail FROM profile')
                    if TEXTURES & {t.lower() for t in (json.loads(detail).get('geometry') or {}).get('textures',[])}}
        ids={i for k,i in reg.execute('SELECT profile_key,placement_id FROM usage') if k in candidates}
        for i in sorted(ids):
            row=db.execute("""SELECT p.*,b.dff_id,c.asset_id AS col_asset,c.name AS col_name,
                               c.record_offset,c.embedded FROM placement p
                               LEFT JOIN model_binding b ON b.id=p.binding_id LEFT JOIN collider c ON c.id=b.col_id
                               WHERE p.id=? AND p.interior=0 AND p.is_lod=0""",(i,)).fetchone()
            if not row:continue
            item=dict(placement=i,category=row['category'])
            try:
                faces=measure(stock,row,paths)
                item.update(faces=faces)
                counts['measured']+=1
                counts['road_category']+=int(row['category']=='road')
                counts['triangles']+=len(faces)
                counts['path_near']+=sum(bool(f['path']) for f in faces)
                counts['supported']+=sum(f['collision_delta'] is not None and f['collision_delta']<=.2 for f in faces)
            except ValueError as e:
                item.update(error=str(e))
                counts['unresolved']+=1
            records.append(item)
            if len(records)%100==0:print(len(records),len(ids),flush=True)
        stock.source.verify()
    out=a/'phase9c_block_ground'/live['manifest_sha256']/'rail-inventory.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    write(out,encoded(dict(index=ledger['index_sha256'],manifest=live['manifest_sha256'],textures=sorted(TEXTURES),
                           sources=sources,counts=counts,records=records)))
    print(counts)


if __name__=='__main__':run(Path(__file__).resolve().parents[1])
