"""Where the pause map picture is drawn off its true place.

For every 1,000-unit window: the shift (game minus map) that best lays the map's road lines on the original traffic
paths. Prints the clear windows shifted by 12 or more and writes all of them to data/road-network/map_shift.json.
"""
from pathlib import Path
import json
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
from math import hypot,floor
from collections import defaultdict
from multiprocessing import Pool
W=1000;R=200  # window and search reach
def samples(p,every=16):
    out=[];left=0
    for a,b in zip(p,p[1:]):
        L=hypot(b[0]-a[0],b[1]-a[1])
        if L<1e-6:continue
        dx,dy=(b[0]-a[0])/L,(b[1]-a[1])/L;t=left
        while t<L:out.append((a[0]+dx*t,a[1]+dy*t,dx,dy));t+=every
        left=t-L
    return out
def solve(job):
    k,M,G=job
    g=defaultdict(list)
    for q in G:g[floor(q[0]/20),floor(q[1]/20)].append(q)
    def dist(x,y,dx,dy):
        best=20
        i,j=floor(x/20),floor(y/20)
        for a in(-1,0,1):
            for b in(-1,0,1):
                for q in g.get((i+a,j+b),()):
                    if abs(q[2]*dx+q[3]*dy)>.9:
                        d=abs((x-q[0])*q[3]-(y-q[1])*q[2])
                        if abs((x-q[0])*q[2]+(y-q[1])*q[3])<9 and d<best:best=d
        return best
    def score(u,v,s):return sum(20-dist(x+u,y+v,dx,dy) for x,y,dx,dy in s)/20/len(s)
    few=M[::max(1,len(M)//150)]
    grid={(u,v):score(u,v,few) for u in range(-R,R+1,10) for v in range(-R,R+1,10)}
    u,v=max(grid,key=lambda q:grid[q]-hypot(*q)*2e-4)
    second=max((s for q,s in grid.items() if hypot(q[0]-u,q[1]-v)>25),default=0)
    fine={(a,b):score(a,b,few) for a in range(u-9,u+10,3) for b in range(v-9,v+10,3)}
    u,v=max(fine,key=fine.get)
    return k,u,v,score(u,v,M),score(0,0,M),second,len(M)
def main():
    from missing import lines
    from pe_map_build import built
    raw=lines();have=built()
    M,G=defaultdict(list),defaultdict(list)
    for k,p in raw:
        if k=='road':
            for q in samples(p):M[floor(q[0]/W),floor(q[1]/W)].append(q)
    for fam,p,_,src in have:
        if src.startswith('traffic path'):
            for q in samples([r[:2] for r in p],16):
                for i in range(floor((q[0]-R-20)/W),floor((q[0]+R+20)/W)+1):
                    for j in range(floor((q[1]-R-20)/W),floor((q[1]+R+20)/W)+1):G[i,j].append(q)
    jobs=[(k,M[k],G[k]) for k in M if len(M[k])>=40 and len(G[k])>=40]
    print('windows',len(jobs))
    with Pool(12) as pool:res=pool.map(solve,sorted(jobs,key=lambda j:-len(j[1])),chunksize=2)
    rows=[dict(x=k[0]*W,y=k[1]*W,shift=[u,v],fit=round(f,2),fit_unshifted=round(z,2),clear=f>.45 and f-o>.08) for k,u,v,f,z,o,_ in sorted(res)]
    (ROOT/'data/road-network/map_shift.json').write_text(json.dumps(rows,indent=1))
    clear=[r for r in rows if r['clear']]
    print('clear',len(clear),'under 12:',sum(hypot(*r['shift'])<12 for r in clear))
    for r in clear:
        if hypot(*r['shift'])>=12:print(r['x'],r['y'],r['shift'],'fit',r['fit_unshifted'],'->',r['fit'])
if __name__=='__main__':main()
