"""Screen graph junctions for enclosed gaps using nearby physical surfaces."""
from contextlib import closing,ExitStack
from math import cos,sin,pi
from pathlib import Path

from pe_landmass_atlas import write
from pe_road_geometry import point_heights
from pe_urban import InstalledAssets
from pe_urban_field import face_interval,local_placements,survey_faces
from pe_world_build import load,encoded,file_hash
from pe_world_index import open_index


def screen(root):
    a=root/'analysis'
    live=load(a/'active_construction_receipt.json')
    folder=a/'phase9c_primary_route_surveys'/live['manifest_sha256']
    queue=load(folder/'junction_queue.json')
    index=a/'project_eagle_world.sqlite'
    if file_hash(index)!=load(a/'construction_backlog.json')['index_sha256']:
        raise ValueError('Changed stock geometry index')
    results=[]
    with ExitStack() as stack:
        db=stack.enter_context(closing(open_index(index)))
        stock=InstalledAssets(root,db,stack)
        cache={}
        if queue['manifest']!=live['manifest_sha256']:
            raise ValueError('Stale junction inventory')
        for item in queue['bounded']+queue.get('forks',[]):
            xyz=item['origin']
            x,y=xyz[:2]
            level=sum(e['contact']['collision_z'] for e in item['arms'])/len(item['arms'])
            radius=min(160,max(12,item['longest']*2))
            rejected=[]
            center_hits=[]
            layers=[[],[]]
            for row in local_placements(db,(x-radius,y-radius,x+radius,y+radius)):
                ground=row['category'] in ('road','bridge','terrain')
                if row['id'] not in cache:
                    try:
                        cache[row['id']]=survey_faces(stock,row)
                    except (ValueError,KeyError,TypeError):
                        cache[row['id']]=None
                pair=cache[row['id']]
                if not pair:
                    rejected.append(row['id'])
                    continue
                heights=[sorted(set(point_heights(x,y,fs))) for fs in pair]
                if any(heights):
                    center_hits.append(dict(id=row['id'],model=row['label'],render=heights[0],collision=heights[1]))
                if not ground: continue
                for faces,output in zip(pair,layers):
                    for f in faces:
                        if min(p[2] for p in f)>level+2 or max(p[2] for p in f)<level-2:continue
                        if all(min(p[k] for p in f)<=xyz[k]+radius and max(p[k] for p in f)>=xyz[k]-radius for k in (0,1)):
                            output.append(f)
            distances=[]
            for i in range(32):
                angle=2*pi*i/32
                end=(x+radius*cos(angle),y+radius*sin(angle))
                distances.append([min((s[0]*radius for f in faces if (s:=face_interval(xyz,end,f))),default=None)
                                  for faces in layers])
            values=[v for pair in distances for v in pair if v is not None]
            results.append(dict(node=item['node'],branches=item.get('branches',[]),rays=distances,center_hits=center_hits,unresolved=rejected,level=level,
                                bounded=len(values)==64,minimum=min(values,default=None),maximum=max(values,default=None)))
        stock.source.verify()
    write(folder/'junction_surface_audit.json',encoded(dict(manifest=live['manifest_sha256'],results=results)))
    ready=[r for r in results if r['bounded'] and r['minimum']>1]
    print(len(results),len(ready))
    for row in sorted(ready,key=lambda r:-r['minimum'])[:12]:
        print(row['node'],round(row['minimum'],2),round(row['maximum'],2),len(row['unresolved']))


if __name__=='__main__':
    screen(Path(__file__).resolve().parents[1])
