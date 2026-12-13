"""Fit an open terrain front between a western land edge and southern/eastern curbs."""
from math import floor,dist
from statistics import median
import json

from pe_terrain_engine import area,cross,triangle_overlap,height_at
from pe_urban_field import local_placements,survey_faces


def perimeter(land,roads,window,collision):
    x,y,u,v,z=window
    if min(u-x,v-y)<12 or max(u-x,v-y)>180:
        raise ValueError('Invalid underpass window')
    west=sorted({p for f in land for p in f if abs(p[0]-x)<.05 and y-.05<p[1]<v+.05
                 and abs(p[2]-z)<1},key=lambda p:p[1])
    if len(west)<2 or abs(west[0][1]-y)>.05 or west[-1][1]-y<1:
        raise ValueError('Missing western grade')
    curb={p for f in roads for p in f if abs(p[2]-z)<.025}
    south=[p for p in curb if abs(p[1]-y)<.05 and x-1<p[0]<u+.05]
    east=sorted({p for p in curb if abs(p[0]-u)<.05 and y+.1<p[1]<v+.05},key=lambda p:p[1])
    if not south or not east or abs(east[-1][1]-v)>.05:
        raise ValueError('Missing street tie')
    bottom=max(p[1] for p in south)
    left=max(p[0] for p in west)
    right=min(p[0] for p in east)
    level=median(p[2] for p in south+east)
    if collision:
        left=right-floor((right-left)*128)/128
        if any(abs((p[i]-ref)*128-round((p[i]-ref)*128))>1e-5
               for p in east for i,ref in enumerate((right,bottom))):
            raise ValueError('Mixed eastern collision grids')
    else:
        left+=.00001
        bottom+=.00001
        right-=.00001
        east=sorted({(right,p[1],p[2]) for p in east})
    top=east[-1][1]
    points=[(left,bottom,west[0][2]),(right,bottom,level),*east,(left,top,west[-1][2])]
    points.extend((left,p[1],p[2]) for p in west[:0:-1] if p[1]<top-.01)
    center=(left+round((right-left)*64)/128,bottom+round((top-bottom)*64)/128,
            level+(west[-1][2]-level)/4)
    sectors=[]
    for j,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
        if cross(center,a,b)<=0 or abs(a[2]-b[2])>.06*dist(a[:2],b[:2]):
            raise ValueError('Unsupported underpass grade or winding')
        front=j==len(east)+1 or (a[0]==left and b[0]==left and a[1]>west[-1][1]+.01)
        sectors.append(dict(a=a,b=b,front=front))
    return dict(area=sum(area((center,s['a'],s['b'])) for s in sectors),sectors=sectors),center


def survey(world,road_ids,ground,window):
    x,y,u,v,z=window
    layers=[[],[]]
    overhead=[]
    meshes={}
    for row in local_placements(world._world,(x-.1,y-.1,u+.1,v+.1)):
        k=row['id']
        if row['mesh_bounds'] and row['col_bounds']:
            low=min(json.loads(row[t])[2] for t in ('mesh_bounds','col_bounds'))
            if low>z+7:
                overhead.append(dict(placement=k,lowest=low))
                continue
        meshes[k]=survey_faces(world.stock,row,include_undersides=True)
        for layer,fs in zip(layers,meshes[k]):
            layer.extend(f for f in fs if max(p[0] for p in f)>=x-.5 and min(p[0] for p in f)<=u+.5
                         and max(p[1] for p in f)>=y-.5 and min(p[1] for p in f)<=v+.5)
    if not {ground,*road_ids}<=meshes.keys():raise ValueError('Missing contact meshes')
    rings=[]
    for i in (0,1):
        ring,center=perimeter(meshes[ground][i],[f for k in road_ids for f in meshes[k][i]],window,i)
        rings.append(ring)
    return layers,rings,center,overhead


def clearance(surface,stock):
    lowest=None
    for f in stock:
        if abs(cross(*f))<1e-8:continue
        for g in surface:
            common=triangle_overlap(f,g)
            if area(common)<1e-8:continue
            gap=min(height_at(p,f)-height_at(p,g) for p in common)
            if gap<6:raise ValueError(f'Low stock clearance {gap:.6f}')
            lowest=gap if lowest is None else min(lowest,gap)
    if lowest is None:raise ValueError('No measured deck overhead')
    return lowest
