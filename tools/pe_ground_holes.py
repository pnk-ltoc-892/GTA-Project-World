"""Places without any ground, original or ours, water not looked at: pe_ground_holes.py x0 y0 x1 y1 step out.json

Run it over a town after installing (4 to 6 units, 10 s). Places of one step are mostly seams; check the larger ones against the water.
"""
import sys,pickle,json,time
sys.path[:0]=['tools','tools/road-survey']
from pathlib import Path
from collections import defaultdict
from pe_tile_release import parent_of
from pe_terrain_guard import decoded,Field,once
from common import World
R=Path('.').resolve(); x0,y0,x1,y1=map(float,sys.argv[1:5]); step=float(sys.argv[5]); t=time.time()
import pe_world_formats as fmt
ptr,p=parent_of(R); files=p.manifest['coverage']['regions']['files']
# ours: every placed model that lies near and is no plant or lamp: use tiles with a distant copy plus models of our own
spots={}
for f in files:
    if f.endswith('.ipl'):
        for r in fmt.ipl(p.payloads[f],lambda *a:None):
            if x0-300<r.position[0]<x1+300 and y0-300<r.position[1]<y1+300 and tuple(round(v,3) for v in r.rotation[:3])==(0,0,0): spots.setdefault(r.authored_name.lower(),[]).append(r.position)
faces=[]
from io import BytesIO
from pe_road_geometry import render_triangles
n=0
for f in files:
    if f.endswith('.img'):
        d=p.payloads[f]
        for _,name,s,z in fmt.img_directory(BytesIO(d),len(d)):
            b=name[:-4].lower()
            if name.endswith('.dff') and b in spots and not b.startswith('lod'):
                try: tr=render_triangles(d[s:s+z])
                except Exception: continue
                for o in spots[b]: faces+=[tuple(tuple(a+c for a,c in zip(q,o)) for q in g) for g in tr]
                n+=1
print('ours',n,'models',len(faces),'faces',round(time.time()-t))
F=Field(faces); w=World((x0,y0,x1,y1)); miss=set()
i=0; X=[x0+step*k for k in range(int((x1-x0)/step))]; Y=[y0+step*k for k in range(int((y1-y0)/step))]
for a,x in enumerate(X):
    for b,y in enumerate(Y):
        if not F.at(x+.1,y+.1) and not w.at(x+.1,y+.1): miss.add((a,b))
print('empty',len(miss),'of',len(X)*len(Y),round(time.time()-t))
seen=set(); out=[]
for s in miss:
    if s in seen: continue
    g=[s]; seen.add(s)
    for c in g:
        for i in(-1,0,1):
            for j in(-1,0,1):
                q=(c[0]+i,c[1]+j)
                if q in miss and q not in seen: seen.add(q); g.append(q)
    out.append((len(g)*step*step,round(x0+step*min(c[0] for c in g)),round(y0+step*min(c[1] for c in g)),round(x0+step*max(c[0] for c in g)),round(y0+step*max(c[1] for c in g))))
out.sort(reverse=True); print(len(out),'places'); [print(o) for o in out[:45]]
json.dump(out,open(sys.argv[6],'w'))
