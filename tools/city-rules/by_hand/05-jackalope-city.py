"""Decisions made by hand for 05-jackalope-city: applied once to its fresh settings by build_region.py 05-jackalope-city fresh. Run from the project root."""
import json
from math import hypot
p='config/region_settings/05-jackalope-city.json'; s=json.load(open(p,encoding='utf-8'))
net=next(iter(s['highways'].values())); area=next(iter(s['road_areas'].values())); roads=area['add']; L=net['lines']
z=lambda n:[(*q[:2],h) for q,h in zip(L[n]['points'],L[n]['heights'])]
def line(rows,**k): return dict(points=[[float(r[0]),float(r[1])] for r in rows],heights=[r[2] for r in rows],**k)
def near(rows,x,y): return min(range(len(rows)),key=lambda i:hypot(rows[i][0]-x,rows[i][1]-y))
def upto(rows,x,y): return rows[:near(rows,x,y)+1]
def since(rows,x,y): return rows[near(rows,x,y):]
new=dict(L)
def out(*names):
    for n in names: new.pop(n,None); roads.pop(n,None)
# hw2: from Left city's country road in the hills to the original highway in the east. It passes over the older road near 7050
a=z('hw2'); a=since(upto(a,8562,-1324),5306,-1069)
a=[(x,y,max(h,26.) if 6990<x<7120 else h) for x,y,h in a]
new['hw2']=line([(5198,-1009,54.2),(5255,-1040,50.3)]+a+[(8625,-1284,16.),(8670,-1257,13.),(8717,-1240,11.87)],profile='twin',grade=.075,head=[.88,-.47],tail=[.98,.17],half_to=16.,over=[[[7056,-1333],25.6]],**{'from':54.2,'to':11.87})
# hw6: goes on in the south as Right city's hw10, and in the north as the original highway
b=since(z('hw6'),6275,-2368)
new['hw6']=line([(6233,-2507,10.7),(6236,-2462,10.),(6256,-2415,8.5)]+b,profile='twin',head=[-.106,.994],**{'from':10.7})
# hw3: from Left city's country road, ends on hw6
c=upto(z('hw3'),6109,-2415)
new['hw3']=line([(5071,-2800,7.5),(5073,-2745,7.5),(5078,-2690,7.4)]+c+[(6180,-2412,8.8),(6262,-2400,8.4)],profile='twin',to='hw6',head=[.03,1.],**{'from':7.5})
# hw18: Right city's hw23 goes on north and becomes the country road to the east highway; hw13 ends on it
d,e=z('hw13'),z('hw18')
new['hw18']=line([(8581,-2612.5,21.9),(8563,-2583,21.)]+e[::-1][2:-2]+[(8437,-2325,20.6),(8447,-2280,21.6)]+since(d,8466,-2227),profile='twin',head=[-.51,.86],**{'from':21.9,'to':23.93})
new['hw13']=line([(8003,-2836,21.5),(8002,-2795,21.7)]+since(upto(d,8395,-2312),8003,-2740)+[(8436,-2322,20.5)],profile='twin',to='hw18',head=[0.,1.],**{'from':21.5})
out('hw27','hw29','hw30','hw35','link-cr-f98hd-b','CR-F98HD','link-or-86647-b','OR-8ZNG2','link-cr-dq3nw-a','CR-DQ3NW','link-cr-qa4jt-a','CR-QA4JT')
net['interchanges']=[dict(form='diamond',name='main',upper='hw2',lower='hw6',through=['hw2','hw6'],at=[6648,-1342]),dict(form='fork',name='west',stem='hw3',through='hw6',reach=55,bent=True),dict(form='fork',name='south',stem='hw13',through='hw18',reach=55,bent=True)]
# the hill south of the canal: one junction on the ground, one bridge over the canal
out('or-5dkwe-b1','or-xszgh-b1','hw32')
for n in ('stub-or-e5e37-b1-to','end-or-e5e37-b1-to'): roads.pop(n,None)
new['or-e5e37-b1']=line([(7669,-1474,23.3),(7664,-1500,24.4),(7660,-1526,25.)],profile='road',gentle='bridge',grade=.09,**{'from':23.3,'to':25.})
# up the hill on its west side, where it is least steep
q=roads['OR-5DKWE-1']; rows=[(*x,h) for x,h in zip(q['points'],q['heights'])]
if rows[0][1]<rows[-1][1]: rows=rows[::-1]
rows=[(7659,-1552,26.),(7622,-1561,27.3),(7585,-1577,31.),(7572,-1602,34.6),(7566,-1628,38.8),(7565,-1650,42.3),(7572,-1668,45.4),(7588,-1683,49.),(7604,-1697,52.)]+since(rows,7612,-1712)
roads['OR-5DKWE-1']=line(rows,type=q['type'],grade=.17)
q=roads['OR-XSZGH-1']; e_=0 if hypot(q['points'][0][0]-7704,q['points'][0][1]+1548)<9 else -1
if e_==0: q['points'].insert(0,[7659,-1552]); q['heights'].insert(0,26.)
else: q['points'].append([7659,-1552]); q['heights'].append(26.)
roads['OR-CANAL']=dict(type='road',points=[[7660,-1526],[7659,-1552]],heights=[25.,26.])
# bridges the original game already has; the street in the north joins the original road beside it
out('or-tk0h4-b1','end-or-tk0h4-b1-to','or-9jewp-b1','cr-xe38b-b1','cr-wrq9j-b1','end-cr-wrq9j-b1-to')
q=roads['CR-WRQ9J-1']; k=0 if hypot(q['points'][0][0]-6752,q['points'][0][1]-1096)<9 else -1
more=[([6776.,1093.],33.),([6800.,1090.],31.),([6815.,1085.],29.3)]
for a_,h in more:
    if k==0: q['points'].insert(0,a_); q['heights'].insert(0,h)
    else: q['points'].append(a_); q['heights'].append(h)
# a bridge that led to nothing, and the short road to it
out('or-npb6j-b1')
for n in [n for n in roads if n.startswith(('stub-or-npb6j-b1','end-or-npb6j-b1'))]: roads.pop(n)
out('OR-NPB6J-1')  # two other streets already meet at its far end
# the street turns before the bridge in the east, not on it
q=roads['CR-EZ1DM-1']; k=0 if hypot(q['points'][0][0]-8760,q['points'][0][1]+1191)<9 else -1
if k==0: q['points'][:2]=[[8758.,-1202.],[8748.,-1191.]]; q['heights'][:2]=[15.7,15.]
else: q['points'][-2:]=[[8748.,-1191.],[8758.,-1202.]]; q['heights'][-2:]=[15.,15.7]
w=new['cr-ez1dm-b1']; w['points'][:2]=[[8758.,-1202.]]; w['heights'][:2]=[15.7]; w['from']=15.7; w['head']=[.55,-.835]
# from the end of the original road down to the end of the other one: a bridge, because the ground drops 14 at once
out('OR-NJXXB','CR-T8MAW')
new['or-njxxb-b1']=line([(6925,1167,45.4),(6913,1190,43.8),(6905,1215,42.2),(6902,1237,40.8),(6905,1255,39.6),(6912,1272,38.4),(6924.5,1288.3,37.6)],profile='road',gentle='bridge',grade=.09,tail=[.707,.707],**{'from':45.4,'to':37.6})
# this road meets one of the earlier roads on the level, on both sides of it
q=roads.pop('OR-GDN08'); rows=[(*x,h) for x,h in zip(q['points'],q['heights'])]
if rows[0][1]>rows[-1][1]: rows=rows[::-1]
roads['OR-GDN08']=line(upto(rows,8619,-1871)[:-1]+[(8619,-1871,21.6),(8628,-1852,23.3),(8635,-1829,25.2)],type=q['type'])
roads['OR-GDN08-n']=line([(8641,-1794,25.3),(8642,-1776,23.9),(8641,-1762,22.8)]+since(rows,8641,-1762)[1:],type=q['type'])
# two tracks end on the original road beside them
q=roads['TR-DN3NV']; k=near(q['points'],7869,399); q['points'].insert(k+1 if k else 0,[7874.,400.]); q['heights'].insert(k+1 if k else 0,14.1)
q=roads['TR-7PDGT']; rows=[(*x,h) for x,h in zip(q['points'],q['heights'])]
if rows[0][1]>rows[-1][1]: rows=rows[::-1]
roads['TR-7PDGT']=line(upto(rows,7989,1638)+[(7982,1650,18.6),(7970,1660,17.1),(7956,1666,15.2),(7937,1668,13.1)],type=q['type'],grade=.2)
# tracks over the ridges may be as steep as the original ones
roads['TR-5VKNX']['grade']=.27
# round the steep knob near 6745, -2050 instead of over it
def begins(n,x,y):
    rows=[(*p_,h) for p_,h in zip(roads[n]['points'],roads[n]['heights'])]
    return rows if hypot(rows[0][0]-x,rows[0][1]-y)<hypot(rows[-1][0]-x,rows[-1][1]-y) else rows[::-1]
roads['TR-YXNA8']=line([(6741,-2091,16.2),(6752,-2086,17.7),(6764,-2076,20.),(6772,-2064,21.4),(6780,-2050,20.5),(6787,-2036,18.6),(6794,-2024,16.)]+since(begins('TR-YXNA8',6741,-2091),6803,-2015),type='track',grade=.25)
roads['TR-SNQ36']=line([(6741,-2091,16.2),(6728,-2098,15.6),(6720,-2110,13.4),(6722,-2122,10.2),(6731,-2134,7.)]+since(begins('TR-SNQ36',6741,-2091),6743,-2153),type='track',grade=.3)
q=roads['TR-5VKNX']; k=near(q['points'],7710,-2048)
if k==0: q['points'][:0]=[[7664.,-2089.],[7682.,-2073.],[7697.,-2060.]]; q['heights'][:0]=[16.8,14.,10.]
else: q['points'][len(q['points']):]=[[7697.,-2060.],[7682.,-2073.],[7664.,-2089.]]; q['heights'][len(q['heights']):]=[10.,14.,16.8]
# the track sets off towards the original road it meets
q=roads['TR-8KJDP']; k=0 if hypot(q['points'][0][0]-8026,q['points'][0][1]+610)<9 else -1
if k==0: q['points'][:1]=[[8023.,-598.],[8030.,-608.]]; q['heights'][:1]=[12.8,12.6]
else: q['points'][-1:]=[[8030.,-608.],[8023.,-598.]]; q['heights'][-1:]=[12.6,12.8]
# the bridge in the west goes on to the junction on the other bank
w=new['or-t8rns-b1']; new['or-t8rns-b1']=line([(6403.5,-316.4,14.43),(6406,-340,12.5),(6411,-370,10.),(6414,-388,8.5)],profile='road',gentle='bridge',grade=.12,**{'from':14.43,'to':8.5})
for n in ('hw3','hw13'): new[n]=new.pop(n)  # a road that ends on another comes after it
new={**{n:l for n,l in new.items() if n in ('hw2','hw6','hw18','hw3','hw13')},**{n:l for n,l in new.items() if n not in ('hw2','hw6','hw18','hw3','hw13')}}
net['lines']=new
# two streets come down an original bank: square to the road below, and ending where it is level across their whole width
def ending(n,x,y,rows):
    q=[(*p_,h) for p_,h in zip(roads[n]['points'],roads[n]['heights'])]
    back=hypot(q[0][0]-x,q[0][1]-y)<hypot(q[-1][0]-x,q[-1][1]-y); q=q[::-1] if back else q
    q=[r for r in q if hypot(r[0]-x,r[1]-y)>hypot(rows[0][0]-x,rows[0][1]-y)+6]+rows
    roads[n]=line(q[::-1] if back else q,type=roads[n]['type'],grade=.16); area['leads'][n]=[*rows[-1]]
ending('CR-4QKCE',8872,-1288,[(8850,-1291,16.),(8862,-1293,14.9),(8871,-1289,13.3),(8881,-1280,12.35)])
ending('CR-7HE8C',8839,-1224,[(8833,-1209,14.),(8836,-1219,12.9),(8838,-1232,12.25)])
area['slopes']={'street':{'grade':.15,'landing':{'length':10,'grade':.06}},'road':{'grade':.13,'landing':{'length':12,'grade':.06}}}  # hills
s['road_areas'][next(iter(s['road_areas']))]=area
json.dump(s,open(p,'w',encoding='utf-8',newline='\n'),ensure_ascii=False,indent=1)
