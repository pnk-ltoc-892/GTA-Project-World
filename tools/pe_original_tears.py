"""Lowered points of trimmed originals (pe_original_trim.py) that an untrimmed neighbour shares: a gap would open there. pe_original_tears.py <region> [trim_after]"""
import pickle,sys
sys.path[:0]=['tools','tools/road-survey']
from pathlib import Path
from common import World
from pe_original_trim import Mesh,source
from pe_region_surfaces import index
r=sys.argv[1]; T=pickle.load(open(f'analysis/regions/{r}-highways/{sys.argv[2] if len(sys.argv)>2 else 'trim'}.pickle','rb')); names={m['name'].lower() for m in T}; db=index(Path('.').resolve())
for m in T:
    pid=[q[0] for q in db.execute("select p.id from placement p join ide i on i.model_id=p.model_id where lower(i.name)=? and p.is_lod=0",(m['name'].lower(),))]
    o=source(db,pid[0]); A=Mesh(o['mesh']).vertices(); B=Mesh(m['mesh']).vertices(); L=(m['x'],m['y'],m['z'])
    low=[(tuple(p+q for p,q in zip(a,L)),a[2]-c[2]) for a,c in zip(A,B) if a[2]-c[2]>.25]
    if not low: print(m['name'],'nothing lowered'); continue
    xs=[p[0][0] for p in low]; ys=[p[0][1] for p in low]; w=World((min(xs)-3,min(ys)-3,max(xs)+3,max(ys)+3)); V={}
    for c in w.cells.values():
        for f in c:
            n=w.names[f[4]][0].lower()
            if n not in names:
                for p in f[:3]: V.setdefault((round(p[0]),round(p[1])),[]).append((p,n))
    t=[(round(p[0]),round(p[1]),round(d,1),n) for p,d in low for i in(-1,0,1) for j in(-1,0,1) for q,n in V.get((round(p[0])+i,round(p[1])+j),()) if max(abs(p[k]-q[k]) for k in(0,1,2))<.15]
    print(m['name'],len(low),'lowered, most',round(max(d for _,d in low),1),'torn',len(set(t)),sorted(set(t),key=lambda q:-q[2])[:5])
