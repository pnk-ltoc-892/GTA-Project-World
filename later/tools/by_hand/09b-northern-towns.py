"""Decisions made by hand for 09b-northern-towns: applied once to its fresh settings by build_region.py 09b-northern-towns fresh. Run from the project root."""
import json,sys
from math import hypot
sys.path[:0]=['tools','tools/road-survey']
p='config/region_settings/09b-northern-towns.json'; s=json.load(open(p,encoding='utf-8'))
net=next(iter(s['highways'].values())); A=next(iter(s['road_areas'].values()))['add']; L=net['lines']
z=lambda l:[(*q[:2],h) for q,h in zip(l['points'],l['heights'])]
def line(rows,**k): return dict(points=[[r[0],r[1]] for r in rows],heights=[r[2] for r in rows],**k)
def near(rows,x,y): return min(range(len(rows)),key=lambda i:hypot(rows[i][0]-x,rows[i][1]-y))
def out(*names):
    for m in names:
        if A.pop(m,None) is None: print(m,'is not there')
def lead(m,x,y,*more):
    l=A[m]; k=min((0,-1),key=lambda k:hypot(l['points'][k][0]-x,l['points'][k][1]-y))
    if k==0: l['points'].reverse(); l['heights'].reverse()
    l['points']+=[[u,v] for u,v,_ in more]; l['heights']+=[w for *_,w in more]
drop={'hw1','hw5','hw33','hw36','hw6','hw27','hw14','hw17','hw19','hw24','hw42','or-qdpq0-b1','or-qdpq0-b2','or-qdpq0-b3','or-qe1dr-b1','or-az0y1-b1','or-dcc97-b1','or-9bwqf-b1','or-rx8r2-b1','or-wj5f1-b1','or-qe6pd-b1'}
for k in drop:
    if L.pop(k,None) is None: print(k,'is not there')
for m in list(A):
    if m.startswith('stub-') and m[5:].rsplit('-',1)[0] in drop: A.pop(m)
r=z(L['hw10']); L['hw10']=line(r[:near(r,9970,12077)+1]+[(9973,11990,15.8),(9982,11945,18),(10002,11917,19.8),(10030,11901,21.6)],profile='twin',half_to=5.,to=21.6,tail=[1,.05])
A['hand-main']=dict(type='street',points=[[10030,11901],[10073,11903],[10128,11905],[10222,11908],[10361,11892],[10483,11877],[10574,11855],[10736,11813],[10834,11819],[10866,11826],[10888,11845]],heights=[21.6,23.2,25.6,26.6,23.7,22.7,25.6,35.9,40.9,42.4,43.5])
out('CR-BF8XW','OR-1TMWB'); lead('CR-ZP0SW',10067,11888,(10073,11903,23.2)); lead('OR-QM6NK',10079,11913,(10073,11903,23.2))
y=z(A['CR-YWTT0']); y=y if y[0][0]<y[-1][0] else y[::-1]; i=near(y,10297,11786); A['CR-YWTT0'].update(points=[list(q[:2]) for q in y[:i+1]],heights=[q[2] for q in y[:i+1]])
lead('CR-YWTT0',10297,11786,(10380,11778,22),(10440,11750,20.5),(10491,11696,19))
A['hand-tie']=dict(type='street',points=[[10491,11696],[10526,11685]],heights=[19,18.4])
k=z(A['OR-YKCCH-1']); q=k[near(k,10518,11620)]; lead('OR-H6F8Z',10655,11630,(10590,11614,19.5),q)
out('OR-WJ5F1-1','OR-QE6PD-1','OR-QE6PD-2','OR-Z8457','OR-RX8R2-1','OR-6DPG0','OR-TG8GT','OR-F0BP2','OR-7HDB5','OR-6W981','OR-RCGR4')
for m in [m for m in A if m.startswith('OR-WJ5F1')]: A.pop(m)
lead('OR-BB12J',6604,11210,(6645,11180,5.8),(6685,11134,5.7))
A['hand-zk']=dict(type='road',points=[[6771,11337],[6819,11323],[6856,11321],[6896,11321]],heights=[5.2,5.4,5.6,5.8])
k=z(A['OR-KPDKG']); k=k if k[0][0]<k[-1][0] else k[::-1]; i=near(k,3739,11029); A['OR-KPDKG'].update(points=[list(q[:2]) for q in k[:i+1]]+[[3705,11008],[3690,11001]],heights=[q[2] for q in k[:i+1]]+[84.3,84.6])
lead('OR-SJ46F',9819,12280,(9880,12236,8.8))
h=z(L['hw7']); L['hw7']=line([(1366,11927.5,68.4),(1420,11930,68.4),(1475,11938,68.4)]+h[near(h,1532,11946):],profile='twin',head=[1,.03],**{'from':68.4})
for (x0,y0,x1,y1) in ((2700,12380,3700,12460),(3400,11100,3800,11450),(5080,12500,5260,12570),(1360,11880,1520,11960)):
    for m in [m for m,l in A.items() if all(x0<=q[0]<=x1 and y0<=q[1]<=y1 for q in l['points'])]: print('scrap',m); A.pop(m)
for m in [m for m in A if m.startswith(('OR-V1FR7','OR-ZG8C3','TR-RPJGB'))]: A.pop(m)
L.pop('or-v1fr7-b1')
b=z(A['OR-BRF2E']); q=b[near(b,3231,8772)]; print('BRF2E',q)  # the original six-lane bridge that ends in the open meets our country road
L['hand-bridge']=line([q,(3300,8783,16),(3400,8803,27),(3470,8818,26),(3549,8841,18)],profile='twin',half_from=5.,grade=.1,to=18.,**{'from':q[2]})
k=z(A['OR-GW46Q']); k=k if k[0][1]<k[-1][1] else k[::-1]; k=[q for q in k if q[1]<11690]; A['OR-GW46Q'].update(points=[list(q[:2]) for q in k],heights=[q[2] for q in k])
lead('CR-WZED7',10302,11878,(10302,11898.79,25.1)); lead('OR-BVGSV',2944,8974,(2975,8985,50),(3006,9003,48.8),(3032,9026,47.1))
l=L['hw41']; l['points']=[[8994,12871],[8995,12890],[8995,12930]]; l['heights']=[15.74,15.4,14.6]
L['hw7']['gentle']=True
L['hw7']['heights'][-5:]=[109.6,106.,103.2,100.9,99.8]  # follows the ground down to its street
A.pop('OR-J3W2T')  # hw7 ends where its two country roads part
for n,rows in (('OR-623WQ',[(4398,12214,100.3),(4415.2,12203.5,98.6),(4425.4,12206.4,97.6)]),('OR-A3DNJ',[(4398,12214,100.3),(4405,12234,99.)])):
    k=rows+z(A[n])[len(rows):]; A[n].update(points=[list(q_[:2]) for q_ in k],heights=[q_[2] for q_ in k])
k=A['OR-BRF2E']; i=min(range(len(k['points'])),key=lambda i:hypot(k['points'][i][0]-3235,k['points'][i][1]-8720))
for d,up in ((0,1.1),(1,.7),(-1,.7),(2,.3),(-2,.3)):
    if 0<=i+d<len(k['heights']): k['heights'][i+d]=round(k['heights'][i+d]+up,2)
L['hand-bridge'].update({'from':12.5},gentle=True); L['hand-bridge']['heights'][0]=12.5
k,q=z(A['CR-3ET5C']),z(A['CR-KP4FW'])  # its first stretch only ran along the original highway: it starts at the next street
i=near(k,2290,8513); m=min(((hypot(a[0]-b[0],a[1]-b[1]),a) for a in [(u[0]+(v[0]-u[0])*t/20,u[1]+(v[1]-u[1])*t/20,u[2]+(v[2]-u[2])*t/20) for u,v in zip(q,q[1:]) for t in range(21)] for b in [(u[0]+(v[0]-u[0])*t/20,u[1]+(v[1]-u[1])*t/20) for u,v in zip(k,k[1:]) for t in range(21)]))[1]
k=[m]+[q_ for q_ in k if q_[0]>m[0]+4]; A['CR-3ET5C'].update(points=[list(q_[:2]) for q_ in k],heights=[q_[2] for q_ in k])
roads=next(iter(s['road_areas'].values()))['add']; high=next(iter(s['highways'].values()))['lines']
r=roads['OR-BAV5F-1']; r['points']=r['points'][:-2]; r['heights']=r['heights'][:-2]; r['heights'][-1]=13.4  # the bridge starts before the cliff edge
b=high['or-bav5f-b1']; b['points'][:0]=[r['points'][-1],[5737.,12529.1]]; b['heights'][:0]=[13.4,12.]
def ends(n,e,at,drop):  # a road's end moved to a common place, without the bends right before it
    l=roads[n]
    if e==0: l['points'][:drop+1]=[list(at[:2])]; l['heights'][:drop+1]=[at[2]]
    else: l['points'][-drop-1:]=[list(at[:2])]; l['heights'][-drop-1:]=[at[2]]
for n,e in (('OR-084AH',-1),('OR-6A2V5',-1),('OR-FMSBR',0),('OR-AAWT1',0)): ends(n,e,(6204,11669,9.6),1)
ends('CR-ATMEV',0,(10454,11881,22.8),22)  # its western half ran beside the main street
roads['OR-NPRTA']['grade']=.18  # a mountain road
next(iter(s['road_areas'].values()))['slopes']={'street':{'grade':.15,'landing':{'length':10,'grade':.06}},'road':{'grade':.13,'landing':{'length':12,'grade':.06}}}  # hills
r=roads['CR-WZED7']; r['points'][20:]=[[10345,11893.8]]; r['heights'][20:]=[24.1]  # straight up to the main street
roads['OR-KG693']['grade']=.17  # a mountain road as well
b=net['lines']['hand-bridge']; b['points'][:2]=[[3280.,8794.],[3322.,8797.]]; b['heights'][:2]=[14.9,15.6]; b['from']=14.9; b.pop('head',None)  # the bridge leaves at the next junction, where there is room
json.dump(s,open(p,'w',encoding='utf-8',newline='\n'),ensure_ascii=False,separators=(',',':'))
