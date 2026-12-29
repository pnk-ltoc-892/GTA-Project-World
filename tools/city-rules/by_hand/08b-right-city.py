"""Decisions made by hand for 08b-right-city: applied once to its fresh settings by build_region.py 08b-right-city fresh. Run from the project root."""
import json
from math import hypot
p='config/region_settings/08b-right-city.json'; s=json.load(open(p,encoding='utf-8'))
net=next(iter(s['highways'].values())); road=next(iter(s['road_areas'].values())); add=road['add']; L=net['lines']
z=lambda n:[(*q[:2],h) for q,h in zip(L[n]['points'],L[n]['heights'])]
def line(rows,**k): return dict(points=[[r[0],r[1]] for r in rows],heights=[r[2] for r in rows],**k)
def near(rows,x,y): return min(range(len(rows)),key=lambda i:hypot(rows[i][0]-x,rows[i][1]-y))
def upto(rows,x,y): return rows[:near(rows,x,y)+1]
def since(rows,x,y): return rows[near(rows,x,y):]
print('raised',{n:(l['profile'],[round(v) for v in l['points'][0]],[round(v) for v in l['points'][-1]]) for n,l in L.items()})
# hw3, hw1 and hw10 are one highway round the north-west corner
a=upto(z('hw3'),6392,-3430); b=since(z('hw1'),6560,-3567); b=b[:near(b,7480,-3535)+1]; c=since(z('hw10'),7640,-3490)
new={}
new['hw10']=line(a+[(6396,-3480,20),(6415,-3525,21),(6455,-3556,22),(6510,-3567,22)]+b+c,**{k:v for k,v in L['hw10'].items() if k not in('points','heights')},**{'from':10.7})
# hw23 goes on south as the southern towns' hw5; hw5 ends on it as a fork and goes on north as hw21 into the country road
new['hw23']=line(upto(z('hw23'),8818,-3760)+[(8818,-3800,21.9),(8818,-3837,21.7)],profile='twin',**{'from':21.9,'to':21.7})
north=add['OR-6KYX5']['points'][-1]
new['hw5']=line([(north[0],north[1],add['OR-6KYX5']['heights'][-1])]+z('hw21')+upto(z('hw5')[::-1],8690,-3757)[near(z('hw5')[::-1],7912,-3060):]+[(8755,-3740,22),(8818,-3722,22)],profile='twin',to='hw23')
net['interchanges']=[*net.get('interchanges',[]),dict(form='fork',name='south',stem='hw5',through='hw23')]
g=add['OR-GM6DG']; new['link-gm6dg']=dict(profile='road',points=[g['points'][-1],[6385,-3590],[6425,-3535]],gentle=True,bend=25,grade=.09,**{'from':round(g['heights'][-1],2),'to':'hw10'})
new['or-5kps3-b1']=dict(L['or-5kps3-b1'],dry=True,gentle=True)
r=z('or-5kps3-b2'); add['or-5kps3-b2']=dict(type='road',points=[list(q[:2]) for q in r],heights=[round(r[0][2]+(r[-1][2]-r[0][2])*i/(len(r)-1),2) for i in range(len(r))])  # a hill: a cutting
# the valley west of hw5: both ends of the bridge up to the ground
w,e=add['OR-VVR3H-1'],add['OR-VVR3H-2']
for l,x,low in ((w,(7970,-3823),11.),(e,(8052,-3775),18.4)):
    l['heights']=[max(h,low) if hypot(q[0]-x[0],q[1]-x[1])<60 else h for q,h in zip(l['points'],l['heights'])]
new['or-vvr3h-b1']=dict(L['or-vvr3h-b1'],gentle=True)
new['or-vvr3h-b1']['heights'][0]=11.; new['or-vvr3h-b1']['heights'][-1]=18.4
for n in ('or-s2g99-b1','or-z8xdy-b1'): new[n]=L[n]
new['or-z8xdy-b1']['gentle']='bridge'  # its street ends in a cutting: both come up to the ground
# the street beside hw5 lies on flat ground at 22, not in a hollow
k=add['CR-KFVSP']; k['heights']=[round(max(h,22.3),2) for h in k['heights']]
rows=z('cr-kvg6s-b1')+z('cr-sb7er-b1')[1:]; t=add['CR-54JAH']; end=add['OR-VVR3H-2']['points'][-1],add['OR-VVR3H-2']['heights'][-1]
add['CR-54JAH']=dict(t,points=[list(q[:2]) for q in rows]+t['points'][1:]+[[8328,-3612],list(end[0])],heights=[22.3]*len(rows)+[22.2]*(len(t['points'])-1)+[22.1,end[1]])
h=add['CR-HJ0ZN']; n=add['OR-6KYX5']; i=0 if hypot(h['points'][0][0]-7796,h['points'][0][1]+2710)<2 else -1
h['points'].insert(0 if i==0 else len(h['points']),list(n['points'][0])); h['heights'].insert(0 if i==0 else len(h['heights']),n['heights'][0])
def lead(name,x,y,other):  # a track's open end on to the nearest end or bend of a road
    l=add[name]; o=add[other]; j=min(range(len(o['points'])),key=lambda j:hypot(o['points'][j][0]-x,o['points'][j][1]-y)); first=hypot(l['points'][0][0]-x,l['points'][0][1]-y)<2
    l['points'].insert(0 if first else len(l['points']),list(o['points'][j])); l['heights'].insert(0 if first else len(l['heights']),o['heights'][j]); print(name,'on to',other,o['points'][j],j,len(o['points']))
lead('TR-Y0ZBF',6144,-3077,'OR-Q0AYZ'); lead('TR-54H28',7235,-3101,'CR-25RF6')
for n in ('CR-0SPXF','CR-D3N89','CR-3T634','TR-7QE26','TR-Y70TW','TR-BHKHB','TR-SCNVF','TR-SA4TX','TR-4B73G','TR-NKAND'): print(end='' if add.pop(n,None) else n+' is not there; ')
print('dropped raised',sorted(set(L)-set(new)))
net['lines']=new
v=add['CR-V62C3']; print('V62C3',v['points'][:3],v['points'][-2:])
tip=min((0,-1),key=lambda i:hypot(v['points'][i][0]-8849,v['points'][i][1]+3767)); q=v['points'][tip]
new['link-v62c3']=dict(profile='road',points=[q,[8853,-3712],[8819,-3690]],gentle=True,bend=25,grade=.09,**{'from':round(v['heights'][tip],2),'to':'hw23'})
new['or-5kps3-b1']['from']=9.1
def ends(n): return [(tuple(add[n]['points'][i]),add[n]['heights'][i]) for i in (0,-1)]
y=min(ends('CR-YDZM2'),key=lambda e:e[0][0]); k=add['CR-K34P3']; i=0 if k['points'][0][0]>k['points'][-1][0] else len(k['points'])
print('K34P3',ends('CR-K34P3'),'to',y); k['points'].insert(i,list(y[0])); k['heights'].insert(i,y[1])
for n in ('CR-YDZM2','CR-W5A0N','CR-0B2XB','CR-SA6XB','OR-FYPA8','CR-PJEDM'): add.pop(n)
w=min(ends('CR-WF9R8'),key=lambda e:e[0][1]); b=add['CR-BQEMG']; print('BQEMG',ends('CR-BQEMG'),'to',w)
if b['points'][0][0]>b['points'][-1][0]: b['points'].reverse(); b['heights'].reverse()
b['points']+=[[7938,-2900],list(w[0])]; b['heights']+=[20.,w[1]]
roads=next(iter(s['road_areas'].values()))['add']
g=roads['OR-6R6S9']; q=roads['CR-QXRFE']; k=0 if abs(q['points'][0][0]-8081)<3 else -1  # through the valley beside the hill, from the next junction
last,top=g['points'][-1],g['heights'][-1]
g['points']=[list(q['points'][k]),[8088,-4640],[8091,-4665],[8091,-4700],last]; g['heights']=[q['heights'][k],27.,29.5,33.,top]
roads.pop('TR-54H28',None)  # folds over itself on a steep shore
for n in roads.values():  # an even slope up to the bend, whose height the cut takes from the road beyond it
    for i,p in enumerate(n['points']):
        for y,h in ((-4132,14.5),(-4119,15.7),(-4106,16.8),(-4094,17.5),(-4081,17.8)):
            if abs(p[0]-8569)<2 and abs(p[1]-y)<1.5: n['heights'][i]=h
k=roads['OR-4B78X']['heights']; k[-3:]=[18.1,17.9,17.8]
json.dump(s,open(p,'w',encoding='utf-8',newline='\n'),ensure_ascii=False,separators=(',',':'))
