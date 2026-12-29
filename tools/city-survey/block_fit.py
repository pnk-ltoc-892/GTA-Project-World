"""How many empty blocks a whole finished block would fit, by size and by where its buildings stand: block_fit.py  (measures only)"""
import json,glob,pickle,sys
from math import cos,sin,radians,hypot
from collections import Counter,defaultdict
from multiprocessing import Pool
def inside(x,y,r):
    c=False;j=len(r)-1
    for i in range(len(r)):
        a,b=r[i],r[j]
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:c=not c
        j=i
    return c
def load():
    B=json.load(open('data/city-survey/blocks.json'));W=set(i for b in B for i in b.get('buildings',()));sp={};lev=defaultdict(list)
    for f in glob.glob('data/city-survey/*/places.json'):
        for p in json.load(open(f)):
            if p['id'] in W:sp[p['id']]=p['span']
            if p['type']in('street object','lamp or signal','fence or wall','bin') and p.get('block'):lev[p['block']].append(p['pos'][2])
    S=[]
    for b in B:
        if b['state'] in('built','finished, unlike the map') and b.get('buildings') and b['area']<90000:
            z=lev.get(b['id'],[]);z.sort();r=(z[-1-len(z)//20]-z[len(z)//20]) if len(z)>3 else None
            S.append(dict(id=b['id'],rect=b['rect'],shape=b['shape'],place=b['place'],kind=b.get('kind'),n=len(b['buildings']),spans=[sp[i] for i in b['buildings'] if i in sp],slope=r,area=b['area']))
    T=[b for b in B if b['state'] in('empty','blank')]
    return S,T
def job(t):
    X,Y,L,H,A=t['rect'];L,H,A=(L,H,A) if L>=H else (H,L,A+90);best=[]
    c=[]
    for s in SRC:
        x,y,l,h,a=s['rect'];l,h,a=(l,h,a) if l>=h else (h,l,a+90)
        if l<=L*1.06 and h<=H*1.06 and l>=L*.72 and h>=H*.72:c.append((abs(1-l/L)+abs(1-h/H),s['id'],s,x,y,a))
    c.sort(key=lambda q:q[:2])
    for _,_,s,x,y,a in c[:25]:
        for turn in(0,180):
            d=radians(A-a+turn);C,Z=cos(d),sin(d);m=lambda p:(X+(p[0]-x)*C-(p[1]-y)*Z,Y+(p[0]-x)*Z+(p[1]-y)*C)
            pts=[q for u in s['spans'] for q in((u[0],u[1]),(u[2],u[1]),(u[2],u[3]),(u[0],u[3]),((u[0]+u[2])/2,(u[1]+u[3])/2))]
            if not pts:continue
            f=sum(inside(*m(p),t['shape']) for p in pts)/len(pts)
            e=sum(inside(*m(p),t['shape']) for p in s['shape'])/len(s['shape'])
            best.append((round(f,2),s['id'],s['kind'],s['slope'],round(s['area']/t['area'],2),s['place']))
    best.sort(key=lambda b:-b[0]);return t['id'],t['place'],t['state'],t['area'],t.get('kind') or '',(t.get('ground') or {}).get('range'),best[:12]
def init():
    global SRC;SRC=load()[0]
if __name__=='__main__':
    S,T=load();print(len(S),'finished source blocks up to 9 ha/10;',len(T),'empty')
    with Pool(5,init) as p:R=p.map(job,T,20)
    ok=lambda r,f:[b for b in r[6] if b[0]>=f and b[4]<=1.25 and b[4]>=.6]
    flat=lambda r,f:[b for b in ok(r,f) if b[3] is not None and b[3]<2.5]
    ha=lambda q:round(sum(r[3] for r in q)/1e4)
    for f in(.99,.95,.85):
        a=[r for r in R if ok(r,f)];b=[r for r in R if flat(r,f)];print('buildings inside >=',f,':',len(a),'blocks',ha(a),'ha | source known flat',len(b),ha(b),'ha of',len(R),ha(R))
    big=[r for r in R if not ok(r,.85)];print('no fit: by size',Counter('small <2000' if r[3]<2000 else 'to 1 ha' if r[3]<1e4 else 'to 3 ha' if r[3]<3e4 else 'over 3 ha' for r in big))
    pl=defaultdict(lambda:[0,0]);
    for r in R:pl[r[1]][0]+=1;pl[r[1]][1]+=bool(ok(r,.95))
    print(sorted(((v[1],v[0],k) for k,v in pl.items()),reverse=True)[:14])
    print('choices per fitted block',Counter(min(5,len({b[1] for b in ok(r,.95)})) for r in R if ok(r,.95)))
    print('distinct best sources',len({ok(r,.95)[0][1] for r in R if ok(r,.95)}))
    print('target ground range >2.5:',sum((r[5] or 0)>2.5 for r in R))
