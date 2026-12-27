"""Local shift (game minus map) along the real roads, for pe_map_correct.py. Uses the lines traced from the map as it shipped."""
from pathlib import Path
import sys,pickle,json;R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'tools'),str(R/'tools/road-survey')]
from math import floor,hypot
from collections import defaultdict
from multiprocessing import Pool
from map_shift import samples
D=R/'data/road-network'
LINES=None
def load():
    global LINES
    if LINES is None:
        have,raw=pickle.load(open(D/'map_shift_lines.pickle','rb'));m=defaultdict(list)
        for k,p in raw:
            if k=='road':
                for q in samples(p,10):m[floor(q[0]/20),floor(q[1]/20)].append(q)
        LINES=m
    return LINES
def dist(x,y,dx,dy,m):
    best=20;i,j=floor(x/20),floor(y/20)
    for a in(-1,0,1):
        for b in(-1,0,1):
            for q in m.get((i+a,j+b),()):
                if abs(q[2]*dx+q[3]*dy)>.92 and abs((x-q[0])*q[2]+(y-q[1])*q[3])<7:
                    best=min(best,abs((x-q[0])*q[3]-(y-q[1])*q[2]))
    return best
def work(job):
    pts,near,cand=job;m=load();out=[]
    for x,y in pts:
        s=[q for q in near if hypot(q[0]-x,q[1]-y)<230]
        if len(s)<14:continue
        s=s[::max(1,len(s)//45)]
        f=lambda u,v:sum(20-dist(a-u,b-v,c,d,m) for a,b,c,d in s)/20/len(s)
        zero=f(0,0);u,v=max(cand,key=lambda c:f(*c))
        for st in(8,4,2):
            u,v=max(((u+a*st,v+b*st) for a in(-1,0,1) for b in(-1,0,1)),key=lambda c:f(*c))
        out.append((x,y,u,v,round(f(u,v),2),round(zero,2)))
    return out
def main():
    have,raw=pickle.load(open(D/'map_shift_lines.pickle','rb'))
    win={(r['x']//1000,r['y']//1000):tuple(r['shift']) for r in json.load(open(D/'map_shift_before.json')) if r['clear']}
    g=defaultdict(list)
    for f,p in have:
        for q in samples(p,20):g[floor(q[0]/500),floor(q[1]/500)].append(q)
    jobs=[]
    for (i,j),s in g.items():
        c={(0,0)}|{win[k] for a in(-2,-1,0,1,2) for b in(-2,-1,0,1,2) if (k:=(i//2+a,j//2+b)) in win}
        c={q for q in c if hypot(*q)>=12}|{(0,0)}
        near=[q for a in(-1,0,1) for b in(-1,0,1) for q in g.get((i+a,j+b),())]
        seen={}
        for q in s:seen.setdefault((floor(q[0]/80),floor(q[1]/80)),q[:2])
        if len(c)>1:jobs.append((list(seen.values()),near,sorted(c)))
    print('blocks near shifted areas',len(jobs),'points',sum(len(j[0]) for j in jobs))
    with Pool(12) as p:out=[q for r in p.imap_unordered(work,sorted(jobs,key=lambda j:-len(j[0])),chunksize=2) for q in r]
    pickle.dump(out,open(D/'map_shift_points.pickle','wb'))
    good=[q for q in out if q[4]>.6]
    print('points',len(out),'clear',len(good),'shifted 12+',sum(hypot(q[2],q[3])>=12 and q[4]-q[5]>.12 for q in good))
if __name__=='__main__':main()
