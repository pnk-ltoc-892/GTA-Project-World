"""Decisions made by hand for 09a-west-city: applied once to its fresh settings by build_region.py 09a-west-city fresh. Run from the project root."""
import json
from math import hypot
p='config/region_settings/09a-west-city.json'; s=json.load(open(p,encoding='utf-8')); n=json.load(open('config/region_settings/09b-northern-towns.json',encoding='utf-8'))
net=next(iter(s['highways'].values())); A=next(iter(s['road_areas'].values()))['add']; L=net['lines']; far=json.load(open('tools/city-rules/by_hand/north-hw1.json'))
z=lambda l:[(*q[:2],h) for q,h in zip(l['points'],l['heights'])]
def line(rows,**k): return dict(points=[[r[0],r[1]] for r in rows],heights=[r[2] for r in rows],**k)
def near(rows,x,y): return min(range(len(rows)),key=lambda i:hypot(rows[i][0]-x,rows[i][1]-y))
def out(*names):
    for m in names:
        if A.pop(m,None) is None: print(m,'is not there')
new={k:v for k,v in L.items() if not k.startswith('hw')}
a,b=z(L['hw4']),z(L['hw3'])
new['hw4']=line(a[near(a,-1184,12032):][::-1][:-1]+[(-1184,12032,13.5)]+b[near(b,-1044,12037):],profile='twin')  # one highway from the city to the east
new['hw4']=line([(-2830,11134,12.4),(-2862,11160,12.5),(-2884,11215,12.7)]+z(new['hw4']),profile='twin',half_from=5.,to=68.4,over=[[[-3050,11970],22.5],[[-903,12041],17.5]])
a,b=far,z(L['hw2'])  # from the original's unfinished bridge over the hills to the city
new['hw2']=line([(222,8639,30),(170,8645,34.5)]+[q for q in a if -726<q[0]<130][::-1]+[(-726,8686,28.9),(-790,8735,26.5),(-832,8800,23.5),(-851,8880,20)]+b[1:],profile='twin',to=31.66,half_from=5.,**{'from':30.})
A['hand-start']=dict(type='road',points=[[331.9,8580.4],[316,8590],[300,8600],[281,8613],[262,8624],[242,8633],[222,8639]],heights=[18.06,19.6,21.5,23.7,25.9,28,30])  # cut into the slope behind the unfinished bridge
new['under-rail']=dict(profile='road',points=[[-1070.5,8977.5],[-1063.5,8993],[-1046,9009],[-1012,9032],[-965,9046],[-915,9044],[-866,9030]],to='hw2',gentle=True,dry=True,bend=40,grade=.09,below=[[-1004,9034,26]],head=[.42,.907],**{'from':14.15})
new['hand-east']=dict(profile='road',points=[[-2218,11306],[-2100,11307],[-1960,11308],[-1834,11308]],heights=[11.1,10.5,9.5,9.3],gentle='bridge',dry=True,grade=.09,**{'from':11.1,'to':9.3})
new['or-hrtyf-b1']=line([(-2072.2,9142.3,15.65),(-2070,9160,15.7),(-2050,9190,15.8),(-2032,9215,15.9),(-2029,9240,16)],profile='road',gentle='bridge',grade=.09,**{'from':15.65,'to':16.})
A['OR-HRTYF']=dict(type='road',points=[[-2029,9240],[-2029,9280],[-2029,9323]],heights=[16.,17.2,18.15])
for k in ('or-nfqxy-b1','or-aj1gb-b1','cr-1bttm-b1'): new.pop(k,None)
net['lines']=new; net['interchanges']=[]
net['ground']=sorted({*net['ground'],*next(iter(n['highways'].values()))['ground']})
out('CR-FAT55','CR-69M1H','CR-GC264','CR-KT652','OR-NJE68','OR-881TV','OR-5CWVM','OR-Q4JWB','OR-Q8VY4','CR-JQME3','CR-1BTTM-1','OR-T1EBP','OR-NX7E5','OR-XR03F','OR-FJDRE')
for m in list(A):
    if m.startswith('stub-or-nfqxy') or m.startswith('stub-hw10') or m.startswith('stub-hw1-'): A.pop(m)
q=A['CR-PZ4R9']; i=near(z(q),-2830,11126); keep=(lambda v:v[i:] if q['points'][0][0]<q['points'][-1][0] else v[:i+1]); q['points'],q['heights']=keep(q['points']),keep(q['heights'])
e=0 if q['points'][0][0]<q['points'][-1][0] else -1; q['points'][e]=[-2830,11134]; new['hw4']['from']=q['heights'][e]=12.4; new['hw4']['head']=[-.9,.45]
def lead(m,x,y,*more):  # carry the end nearest to x, y on through more places
    l=A[m]; k=min((0,-1),key=lambda k:hypot(l['points'][k][0]-x,l['points'][k][1]-y))
    if k==0: l['points'].reverse(); l['heights'].reverse()
    l['points']+=[[u,v] for u,v,_ in more]; l['heights']+=[w for *_,w in more]
lead('OR-D1C5Q',-1460,11440,(-1540,11425,11.8),(-1608,11358,11.6)); lead('CR-0SVHB',-1630,11308,(-1608,11358,11.6)); lead('OR-HXGD7',534,11054,(480,11062,16.7),(419,11077,16.3))
lead('OR-5EAWB',-903,11759,(-904,11850,19.6),(-905,11915,21.5),(-904,11985,19.5))
roads=next(iter(s['road_areas'].values()))['add']; high=next(iter(s['highways'].values()))['lines']
r=roads['OR-8VMET-1']; r['points'],r['heights']=r['points'][:4],[*r['heights'][:3],22.6]  # the bridge starts before the cliff edge
b=high['or-8vmet-b1']; b['points'][0:1]=[r['points'][-1],[886.,11077.],[895.8,11068.8]]; b['heights'][0:1]=[22.6,23.6,24.8]; b['from']=22.6; b.pop('head',None)
f=roads['OR-F7DSA']; f['points'][0]=list(r['points'][2]); f['heights'][0]=r['heights'][2]
next(iter(s['road_areas'].values()))['slopes']={'street':{'grade':.15,'landing':{'length':10,'grade':.06}},'road':{'grade':.13,'landing':{'length':12,'grade':.06}}}  # hills
roads['OR-S7K0C']['grade']=.13  # down to the ground beside the inlet
r=roads['OR-58K5B-2']; b=high['or-58k5b-b1']  # the bridge goes on to the top of the bank
r['points'],r['heights']=r['points'][2:],[9.2,*r['heights'][3:]]
b['points']+=[[-3182.,12049.],list(r['points'][0])]; b['heights']+=[7.5,9.2]; b['to']=9.2; b.pop('tail',None)
roads['OR-S7K0C']['grade']=.155
roads.pop('OR-8VMET-1',None); q=roads['OR-F7DSA']  # one junction north of the bridge
k=next(i for i,p in enumerate(q['points']) if p[0]>900); q['points'],q['heights']=[[872,11128],*q['points'][k:]],[23.4,*q['heights'][k:]]
for n,e in (('OR-ZD8GS-2',-1),('CR-FSB53',0),('CR-0H385',0),('OR-H252R',-1)): roads[n]['points'][e]=[-2833.,10216.]; roads[n]['heights'][e]=16.  # one junction behind the bridge
net['trim']['leave']={'ystone95':'the original road our underpass ends on','ystone101':'the original road the bridge ends on'}
next(iter(s['road_areas'].values()))['least']=[[round(-1176+3.*i,1),round(9446+.78*i,1),12.3] for i in range(16)]  # level crossing over the original railway
json.dump(s,open(p,'w',encoding='utf-8',newline='\n'),ensure_ascii=False,separators=(',',':'))
