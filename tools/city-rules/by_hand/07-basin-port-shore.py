"""Decisions made by hand for 07-basin-port-shore: applied once to its fresh settings by build_region.py 07-basin-port-shore fresh. Run from the project root."""
import json
from math import hypot
p='config/region_settings/07-basin-port-shore.json'; s=json.load(open(p,encoding='utf-8'))
net=next(iter(s['highways'].values())); area=next(iter(s['road_areas'].values())); roads=area['add']; L=net['lines']
z=lambda n:[(*q[:2],h) for q,h in zip(L[n]['points'],L[n]['heights'])]
street=lambda n:[(*q[:2],h) for q,h in zip(roads[n]['points'],roads[n]['heights'])]
def line(rows,**k): return dict(points=[[float(r[0]),float(r[1])] for r in rows],heights=[r[2] for r in rows],**k)
def near(rows,x,y): return min(range(len(rows)),key=lambda i:hypot(rows[i][0]-x,rows[i][1]-y))
def upto(rows,x,y): return rows[:near(rows,x,y)+1]
def since(rows,x,y): return rows[near(rows,x,y):]
new=dict(L)
def out(*names):
    for n in names: new.pop(n,None); roads.pop(n,None)
# one long highway: from the old road in the west, over the shoulder of the ridge, along the coast and round the town to the old road in the south
a,b,c,d=z('hw18'),z('hw1'),z('hw5'),z('hw12')[::-1]
over=[(11717,10666,32.2),(11730,10627,35.3),(11751,10565,40.2),(11766,10517,44.),(11785,10440,50.),(11812,10385,54.7),(11860,10350,59.2),(11920,10340,63.8),(11975,10345,68.),(12017,10356,71.3),(12053,10374,74.3),(12095,10392,77.8),(12140,10407,81.4)]
main=upto(a,11706,10756)+over+upto(since(b,12189,10417),15358,11071)+[(15404,11012,18.)]+upto(since(c,15446,10970),16608,10318)+[(16624,10275,13.5),(16642,10238,15.),(16668,10200,17.),(16703,10163,17.6)]+since(d,16759,10107)
main=[r for r,q in zip(main,[None,*main]) if q is None or hypot(r[0]-q[0],r[1]-q[1])>1]
# hw4: along the slope at an even height, not over the top of the ridge
hw4=[(11885,10346,61.),(11874,10300,60.5),(11862,10240,63.),(11852,10180,67.5),(11850,10120,74.),(11850,10060,78.5),(11850,10000,81.),(11850,9940,84.5),(11850,9880,89.),(11850,9820,92.5),(11850,9760,93.5),(11850,9700,91.),(11850,9640,87.),(11850,9580,82.),(11850,9520,77.),(11850,9460,72.),(11850,9400,67.),(11850,9340,62.),(11850,9280,57.),(11850,9220,52.),(11850,9160,48.5),(11850,9100,47.5),(11850,9040,50.5),(11850,8980,54.5),(11862,8920,51.5),(11878,8860,47.),(11888,8800,42.),(11882,8745,37.),(11846,8665,29.),(11823,8627,25.),(11812,8600,22.3)]
hw6=upto(z('hw6'),11912,10991)+[(11862,10936,22.8),(11818,10897,21.8),(11778,10876,21.5),(11717,10871,21.8)]
first={'hw1':line(main,profile='twin',grade=.082,to=10.3),'hw4':line(hw4,profile='twin',grade=.088,**{'from':'hw1','to':22.3}),'hw6':line(hw6,profile='twin',to='hw1',**{'from':16.47})}
first['hw49']=line([(16440,10474,14.)]+z('hw49')[1:-2]+[(16575,10739,21.6)],profile='twin',grade=.082,tail=[.275,.961],**{'from':'hw1','to':21.6})
first['hw66']=line([(13770,11147,4.5),(13768,11180,5.5),(13766,11203,6.5)],profile='road',to='hw1',**{'from':4.47})
first['hw72']=line([(14421,11140,8.2),(14427,11190,6.6),(14434,11240,5.),(14437,11287,4.6)],profile='road',to='hw1',**{'from':8.24})
out('hw1','hw4','hw5','hw6','hw7','hw12','hw17','hw18','hw21','hw32','hw49','hw60','hw66','hw67','hw69','hw70','hw72','end-hw1-to','end-hw5-to','end-hw12-to','end-hw21-to','end-hw60-from','end-hw66-to','stub-or-0wchr-b1-to','OR-0WCHR-1','or-0wchr-b1')
net['interchanges']=[dict(form='fork',name=n,stem=u,through='hw1',end=k,reach=55,bent=True) for n,u,k in (('ridge','hw4','from'),('west','hw6','to'),('east','hw49','from'))]
# roads the plan put inside an old mountain, and the bridges between them
out('OR-KYSAC-2','OR-KYSAC-3','or-kysac-b1','or-kysac-b2','or-kysac-b3','or-x84we-b1','OR-1K95M-1','or-1k95m-b1','OR-8CR21-1','or-8cr21-b1','OR-G4847','or-evhks-b1','OR-6CSX8-1','or-6csx8-b1','end-or-6csx8-b1-from','OR-2Q862-1','or-2q862-b1','OR-69X8Z-1','or-69x8z-b1','TR-MMAHV','TR-MQ2T8','TR-1AVQJ','or-707fd-b1','or-sbs45-b1','or-b775w-b1','or-ywc9x-b1','or-mwewm-b1','or-jv1g2-b1','or-ekqrx-b1','or-rmp32-b1')
# bridges above streets the old game has, and pieces that lead nowhere
out('or-by3x6-b1','or-t20ts-b1','or-27f0c-b1','or-9jp1n-b1','or-18a7g-b2','CR-4EMM2','CR-3P3AX','CR-7EGD0','CR-JH1MQ','OR-XNEP2','OR-D8WFV')
def part(n,keep):
    q=[r for r in street(n) if keep(*r)]; roads[n]=line(q,type=roads[n]['type'])
part('OR-KYSAC-1',lambda x,y,h:x<11820)          # now ends beside hw4, which it joins
out('OR-RMP32-1','OR-P0DJ9-1','or-p0dj9-b1','end-or-p0dj9-b1-from','cr-h3p84-b1','stub-cr-h3p84-b1-from')
# the old ramp above the town comes down to the highway
new['or-rmp32-b2']=line([(16743,10188,28.1),(16728,10186,26.3),(16715,10192,24.5),(16704,10204,22.7),(16695,10222,20.4),(16688,10244,18.),(16682,10262,16.3),(16668,10282,14.9),(16648,10287,14.1),(16624,10276,13.5)],profile='road',gentle='bridge',grade=.13,to='hw1',head=[-.92,-.39],**{'from':28.1})
# one bridge over the shallow bay, straight on from its street
roads['CR-8KNKC']=line([(15549,12204,4.4)]+[r for r in street('CR-8KNKC') if r[0]>15566],type='street')
new['cr-1qkka-b1']=line([(15549,12204,4.4),(15542,12226,5.2),(15537,12250,5.2),(15537,12272,4.5)],profile='road',gentle='bridge',head=[-.3,.954],tail=[.1758,.9844],**{'from':4.4,'to':4.5})
# two streets ran into a cliff; the bridge over the pass starts from the street beside it
out('CR-EXF1N','CR-MJ4XW','end-cr-2fa7d-b1-from','stub-cr-2fa7d-b1-from','cr-rtqgs-b1','stub-cr-rtqgs-b1-from','stub-cr-etg34-b1-from')
roads['CR-D8QF6']=line([r for r in street('CR-D8QF6') if r[0]<16480]+[(16487,12678,20.4)],type='street')
new['cr-2fa7d-b1']=line([(16487,12678,20.4),(16500,12703,23.9),(16514,12730,27.9),(16530,12760,32.7),(16546,12785,37.),(16563,12810,41.)],profile='road',gentle='bridge',grade=.15,head=[.46,.89],**{'from':20.4,'to':41.})
q=z('cr-etg34-b1'); roads['CR-ETG34-w']=line([(15671,12179,4.5),(15683,12174,4.4)],type='street')
new['cr-etg34-b1']=line([(15683,12174,4.4),(15698,12167,5.3)]+[r for r in q if r[0]>15708],**{k:v for k,v in new['cr-etg34-b1'].items() if k not in('points','heights','head')},head=[.91,-.42]); new['cr-etg34-b1']['from']=4.4
area['slopes']={'street':{'grade':.15,'landing':{'length':10,'grade':.06}},'road':{'grade':.13,'landing':{'length':12,'grade':.06}}}  # hills
roads['CR-68M3C']=line(street('CR-68M3C')[:-1]+[(16703,12930,17.9)],type='street')
# one bridge over the bay to the highway instead of a knot of short ones
bay=z('or-1mb38-b1')[:-1]+[(15022,8854,15.1),(15062,8879,15.1),(15107,8886,15.1),(15153,8886,16.),(15208,8886,18.5),(15288,8884,22.5),(15345,8874,25.),(15395,8850,27.5),(15430,8815,29.5),(15462,8764,30.5)]
hill=[(15974,8646,8.1),(15910,8690,12.),(15849,8718,16.),(15775,8712,21.),(15704,8690,26.),(15655,8740,31.),(15620,8800,35.5),(15587,8862,39.5)]
coast=z('or-q8enr-b1')[:-1]+[(15580,11180,8.),(15640,11145,12.),(15699,11100,16.),(15745,11060,20.),(15790,11030,23.5),(15844,11028,27.5),(15896,11047,31.),(15951,11085,34.5),(15992,11127,37.),(16035,11152,38.6),(16056,11159,39.2)]
out('or-411zn-b1','or-1q8fk-b1','or-h09gz-b1','or-wfmk8-b1','or-vxs4c-b1','or-njqbx-b1','cr-6r82j-b1','cr-kxgwy-b1','cr-719mz-b1','or-cnjq6-b1','or-y7svf-b1','or-7k1kp-b1','or-18a7g-b1','or-c5c4s-b1','or-0fe88-b1','or-h6bfg-b1')
new['or-1mb38-b1']=line(bay,profile='road',gentle='bridge',grade=.09,to='hw1',**{'from':12.2})
new['or-18a7g-b1']=line(hill,profile='road',gentle='bridge',grade=.1,to='hw1',**{'from':8.1})
new['or-q8enr-b1']=line(coast,profile='road',gentle='bridge',grade=.09,**{'from':3.6,'to':39.2})
# the two coast roads meet on the shore, not in the air
out('or-ywk6b-b1','or-rg303-b1')
new={**first,**new}
net['lines']=new
s['road_areas'][next(iter(s['road_areas']))]=area
# a road that must climb steeply and still lie level at its junctions gets the grade its plan needs, so that it doesn't pull the junctions off the ground
def needs(v):
    q,h=v['points'],v['heights']; run=[0]
    for a,b in zip(q,q[1:]): run.append(run[-1]+hypot(a[0]-b[0],a[1]-b[1]))
    level=14 if run[-1]>60 else 6
    m=[(max(r-level,0) if r<run[-1]-level else run[-1]-2*level) for r in run]  # distance left for climbing
    return max((abs(h[j]-h[i])/(m[j]-m[i]) for i in range(len(h)) for j in range(i+1,len(h)) if m[j]-m[i]>25),default=0)
for n,v in roads.items():
    g=needs(v)
    if v['type'] in('road','street') and g>.12: v['grade']=round(min(.2,g*1.12),3)
print({n:v['grade'] for n,v in roads.items() if v.get('grade')})
json.dump(s,open(p,'w',encoding='utf-8',newline='\n'),ensure_ascii=False,indent=1)
