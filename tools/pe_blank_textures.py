"""Textures that original models ask for and their own texture file lacks, so that they show blank: pe_blank_textures.py x0 y0 x1 y1 out.json"""
import sys,re,json
sys.path[:0]=['tools','tools/road-survey']
from pathlib import Path
from collections import defaultdict,Counter
import pe_original_trim as t, pe_world_formats as fmt
from pe_region_surfaces import index
R=Path('.').resolve(); db=index(R); x0,y0,x1,y1=map(float,sys.argv[1:5])
rows=db.execute("""select i.name,a.path,a.byte_offset,a.stored_bytes,b.txd_id,p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,b.texture_name from placement p join model_binding b on b.id=p.binding_id join ide i on i.id=b.ide_id join asset a on a.id=b.dff_id
 where p.is_lod=0 and p.x between ? and ? and p.y between ? and ?""",(x0,x1,y0,y1)).fetchall()
print(len(rows),'placements'); txd={}; out=defaultdict(lambda:[Counter(),0.,[],set()])
parents=dict(db.execute('select * from txd_parent').fetchall()) if len(db.execute('pragma table_info(txd_parent)').fetchall())==2 else {}
def names(i):
    if i not in txd:
        a=db.execute('select path,byte_offset,stored_bytes from asset where id=?',(i,)).fetchone()
        if not a: txd[i]=None
        else:
            f=open(a[0],'rb'); f.seek(a[1]); d=f.read(a[2]); s=set(); 
            for m in re.finditer(rb'\x15\0\0\0....\xff\xff..\x01\0\0\0',d,re.S): pass
            s={x.lower().decode('latin1') for x in re.findall(rb'([A-Za-z0-9_\-\. ]{2,31})\0',d)}; txd[i]=s
    return txd[i]
done={}
for n,path,at,size,tx,x,y,z,qx,qy,qz,qw,tn in rows:
    if n not in done:
        f=open(path,'rb'); f.seek(at); raw=f.read(size); 
        try: M=t.Mesh(bytearray(raw)); T=t.textures(raw); V=M.vertices(); F=M.faces()
        except Exception: done[n]=None; continue
        have=names(tx); a=Counter()
        for tri,k,_ in F:
            if T[k] and (have is None or T[k] not in have):
                p,q,r=(V[i] for i in tri); a[T[k]]+=abs((q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))/2
        done[n]=a
    for k,v in (done[n] or {}).items():
        o=out[k]; o[0][tn]+=1; o[1]+=v; o[2].append((round(x),round(y))); o[3].add(n)
for k,o in sorted(out.items(),key=lambda q:-q[1][1])[:40]: print(f"{k:24} flat area {o[1]:9.0f}  models {len(o[3]):3} in {dict(o[0])}  e.g. {sorted(o[3])[:3]} {o[2][:2]}")
json.dump({k:[sorted(o[3]),dict(o[0]),o[1]] for k,o in out.items()},open(sys.argv[5],'w'))
