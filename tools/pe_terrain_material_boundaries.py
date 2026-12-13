"""Trace stock-connected radar patches inside deferred installed terrain cells."""
from collections import Counter, deque
from contextlib import closing
from itertools import groupby
from math import floor, hypot
from pathlib import Path
import json

from pe_interior_terrain import piece_bounds,piece_key
from pe_landmass_atlas import inferred_water,write
from pe_road_geometry import inside
from pe_world_build import encoded,file_hash,load
from pe_world_index import open_index
from pe_world_radar import RadarGrid,sample


def near_road(x,y,segment,radius):
    a,b,c,d=segment
    dx,dy=c-a,d-b
    t=max(0,min(1,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy))) if dx or dy else 0
    return hypot(x-a-t*dx,y-b-t*dy)<=radius


def trace(db,box,control,stock,rasters):
    grid=RadarGrid(48000,96)
    pitch=grid.tile_size/256
    a,b,c,d=[round(v/pitch) for v in box]
    seed=tuple(floor(v/pitch) for v in stock[:2])
    # Inspect a 32-pixel margin for routes around local breaks in the radar color.
    l,r=min(a,seed[0])-32,max(c,seed[0])+32
    lo,hi=min(b,seed[1])-32,max(d,seed[1])+32
    pad=8
    roads=list(db.execute('SELECT DISTINCT x1,y1,x2,y2 FROM road_spatial s JOIN road USING(id) WHERE s.maxx>=? AND s.minx<=? AND s.maxy>=? AND s.miny<=?',
                          (l*pitch-pad,r*pitch+pad,lo*pitch-pad,hi*pitch+pad)))
    water=[json.loads(row[0]) for row in db.execute('SELECT polygon FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=?',(l*pitch,r*pitch,lo*pitch,hi*pitch))]
    def category(i,j):
        x,y=(i+.5)*pitch,(j+.5)*pitch
        tile,u,v=grid.world_to_tile(x,y)
        if tile not in rasters:
            rasters[tile]=db.execute('SELECT payload FROM radar_tile JOIN radar_raster USING(digest) WHERE tile=?',(tile,)).fetchone()[0]
        rgb=sample(rasters[tile],int(256*u),int(256*v))
        if inferred_water(rgb) or any(inside(x,y,p) for p in water):return 'water'
        if any(near_road(x,y,line,pad) for line in roads):return 'road corridor'
        if max(abs(q-w) for q,w in zip(rgb,control))>24:return 'different radar color'
        return 'matching radar'
    labels={(i,j):category(i,j) for i in range(l,r) for j in range(lo,hi)}
    reached=set()
    queue=deque([seed])
    while queue:
        p=queue.popleft()
        if p in reached or labels.get(p)!='matching radar':continue
        reached.add(p)
        x,y=p
        queue.extend(((x+1,y),(x-1,y),(x,y+1),(x,y-1)))
    runs=[]
    counts=Counter()
    for j in range(b,d):
        for label,group in groupby(range(a,c),key=lambda i:'connected' if (i,j) in reached else labels[i,j]):
            indices=list(group)
            counts[label]+=len(indices)
            runs.append([j,indices[0],len(indices),label])
    # Merge identical spans across consecutive rows. Keep both materials in a
    # disjoint partition so a later mesh export can reuse the installed planes.
    rectangles=[]
    last={}
    for j,i,n,label in runs:
        material='stock candidate' if label=='connected' else 'retain'
        identity=(i,n,material)
        previous=last.get(identity)
        if previous is not None and rectangles[previous][3]==j:
            rectangles[previous][3]=j+1
        else:
            last[identity]=len(rectangles)
            rectangles.append([i,j,i+n,j+1,material])
    pixels={}
    for x,y,u,v,material in rectangles:
        for i in range(x,u):
            for j in range(y,v):
                if (i,j) in pixels:raise ValueError('Overlapping material rectangles')
                pixels[i,j]=material
    for i in range(a,c):
        for j in range(b,d):
            if pixels[i,j]!=('stock candidate' if (i,j) in reached else 'retain'):
                raise ValueError('Material partition differs from source mask')
    return dict(seed=seed,seed_class=labels[seed],counts=counts,runs=runs,rectangles=rectangles)


def survey(root):
    analysis=root/'analysis'
    pointer=load(analysis/'active_construction_receipt.json')
    ledger=load(analysis/'construction_backlog.json')
    receipt=load(analysis/pointer['receipt'])
    if (pointer['action']!='apply' or receipt['manifest_sha256']!=pointer['manifest_sha256']
        or ledger['active_installation_receipt']!=pointer['receipt']):
        raise ValueError('Terrain boundary survey requires the current installed receipt')
    rows={}
    index=analysis/'project_eagle_world.sqlite'
    if file_hash(index)!=ledger['index_sha256']:raise ValueError('World index changed')
    with closing(open_index(index)) as db:
        cache={}
        for style in receipt['coverage']['interiors']['styles']:
            path=analysis/style['fit']
            if file_hash(path)!=style['fit_digest']:raise ValueError('Style evidence changed')
            fit=load(path)
            leads=load(path.parent.parent/'terrain_materials.json')
            contacts=load(path.parent.parent/'material_contacts.json')
            for k in fit['deferred']:
                v=contacts['contacts'][k]
                box=piece_bounds(*piece_key(k if '/' in k else int(k)))
                ctr=leads['stock_controls'][v['control']]
                rows[k]=dict(region=fit['region'],texture=fit['texture'],**trace(db,box,ctr['radar'],v['stock_point'],cache))
    output=analysis/'phase9c_material_review'/pointer['manifest_sha256']
    output.mkdir(parents=True,exist_ok=True)
    write(output/'boundary_masks.json',encoded(dict(manifest=pointer['manifest_sha256'],pitch=500/256,
          units='pixel indices in world XY from (0,0), row, start column, count, class',road_buffer=8,rows=rows)))
    print({k:v['counts'].get('connected',0) for k,v in rows.items()})


if __name__=='__main__':
    survey(Path(__file__).resolve().parents[1])
