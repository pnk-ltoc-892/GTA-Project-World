"""Recover star-shaped pavement openings, independently from placed render and collision faces."""
from argparse import ArgumentParser
from math import atan2,cos,dist,pi,sin
from pathlib import Path

from pe_landmass_atlas import write
from pe_stock_junction_contacts import stock_meshes
from pe_terrain_engine import area,cross,height_at
from pe_urban_field import face_interval
from pe_urban_geometry import edges,intersect_convex
from pe_world_build import encoded,file_hash,load


def opening(center,faces,radius):
    x,y,z=center
    nearby=[]
    angles={0.,2*pi}
    for ident,face in faces:
        if min(p[2] for p in face)>z+3 or max(p[2] for p in face)<z-3: continue
        if cross(*face)<0:face=face[::-1]
        if abs(cross(*face))<1e-8:continue
        if min(p[0] for p in face)>x+radius or max(p[0] for p in face)<x-radius or min(p[1] for p in face)>y+radius or max(p[1] for p in face)<y-radius:continue
        nearby.append((ident,face))
        angles.update(atan2(p[1]-y,p[0]-x)%(2*pi) for p in face)
    cuts=sorted(angles)
    sectors=[]
    open_arc=0.
    used=set()
    last_edge=None
    for lo,hi in zip(cuts,cuts[1:]):
        if hi-lo<1e-8:continue
        theta=(lo+hi)/2
        end=x+radius*cos(theta),y+radius*sin(theta)
        hits=[(iv[0],ident,f) for ident,f in nearby if (iv:=face_interval(center,end,f))]
        if not hits:
            open_arc+=(hi-lo)*radius
            if open_arc>.025:
                raise ValueError(f'Unbounded angular gap exceeds seam tolerance at {theta:.6f} rad')
            last_edge=None
            continue
        t,ident,face=min(hits)
        if t<1e-7:raise ValueError('Junction center already occupied')
        contact=x+t*(end[0]-x),y+t*(end[1]-y)
        viable=[(a,b) for a,b in edges(face) if cross(a,b,center)<0 and abs(cross(a,b,contact))<1e-6]
        if not viable:raise ValueError('No entering edge on stock pavement')
        # The last half-plane entered is the boundary, even for a near-vertex ray.
        a,b=max(viable,key=lambda edge:cross(*edge,center)/(cross(*edge,center)-cross(*edge,end)))
        used.add((ident,a,b))
        def endpoint(angle):
            u,v=cos(angle),sin(angle)
            dx,dy=b[0]-a[0],b[1]-a[1]
            distance=cross(a,b,center)/(dy*u-dx*v)
            p=(x+u*distance,y+v*distance)
            return (*p,height_at(p,face))
        if last_edge==(ident,a,b):
            sectors[-1]['b']=endpoint(hi)
        else:
            sectors.append(dict(placement=ident,a=endpoint(lo),b=endpoint(hi)))
        last_edge=(ident,a,b)
    if not sectors: raise ValueError('No enclosing edges')
    overlap=total=0.
    for sector in sectors:
        triangle=[center[:2],sector['a'][:2],sector['b'][:2]]
        total+=area(triangle)
        for _,face in nearby:
            common=intersect_convex(triangle,[p[:2] for p in face])
            if common: overlap+=area(common)
    jumps=[dist(v['b'][:2],w['a'][:2]) for v,w in zip(sectors,sectors[1:]+sectors[:1])]
    return dict(open_arc_bound=open_arc,area=total,overlap=overlap,sectors=sectors,max_radial_jump=max(jumps),
        contact_edges=[dict(placement=i,a=a,b=b) for i,a,b in sorted(used)])


def run(path):
    root=Path(__file__).resolve().parents[1]
    a=root/'analysis'
    survey=load(path)
    live=load(a/'active_construction_receipt.json')
    ledger=load(a/'construction_backlog.json')
    c=load(path.with_name(path.stem+'-contacts.json'))
    if live['receipt']!=ledger['active_installation_receipt'] or survey['manifest']!=live['manifest_sha256'] or c['source']!=file_hash(path):
        raise ValueError('Stale construction survey')
    meshes=stock_meshes(a,root,survey,c['placements'],ledger['index_sha256'])
    center=survey['origin']
    contacts=[v for arm in c['contacts'].values() for v in arm.values()]
    if not contacts or not all(contacts):
        raise ValueError('Incomplete stock contacts. Survey branch geometry before fitting.')
    radius=max(v['s'] for v in contacts)*2
    result={}
    for i,layer in enumerate(('render','collision')):
        result[layer]=opening(center,[(ident,row[0]) for ident,pair in meshes.items() for row in pair[i]],radius)
        r=result[layer]
        print(layer,round(r['area'],3),'sectors',len(r['sectors']),'overlap',r['overlap'],'max boundary jump',r['max_radial_jump'])
    dest=path.with_name(path.stem+'-opening.json')
    write(dest,encoded(dict(parent=live['manifest_sha256'],source=file_hash(path),layers=result)))


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('survey',type=Path)
    run(parser.parse_args().survey)
