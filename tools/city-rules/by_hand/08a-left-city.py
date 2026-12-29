"""Decisions made by hand for 08a-left-city: applied once to its fresh settings by build_region.py 08a-left-city fresh. Run from the project root."""
import json
from math import hypot
p='config/region_settings/08a-left-city.json'; s=json.load(open(p,encoding='utf-8'))
net=next(iter(s['highways'].values())); road=next(iter(s['road_areas'].values())); add=road['add']; L=net['lines']
z=lambda n:[(*q[:2],h) for q,h in zip(L[n]['points'],L[n]['heights'])]
def line(rows,**k): return dict(points=[[r[0],r[1]] for r in rows],heights=[r[2] for r in rows],**k)
def near(rows,x,y): return min(range(len(rows)),key=lambda i:hypot(rows[i][0]-x,rows[i][1]-y))
def upto(rows,x,y): return rows[:near(rows,x,y)+1]
def since(rows,x,y): return rows[near(rows,x,y):]
def way(rows,a): return rows if hypot(rows[0][0]-a[0],rows[0][1]-a[1])<hypot(rows[-1][0]-a[0],rows[-1][1]-a[1]) else rows[::-1]  # so that it starts at a
def street(name,rows,type='street'): add[name]=dict(type=type,points=[list(r[:2]) for r in rows],heights=[r[2] for r in rows])
def lead(name,x,y,to,z=None):  # an open end on to a place, or to the nearest bend of a road
    l=add[name]
    if isinstance(to,str):
        o=add[to]; j=min(range(len(o['points'])),key=lambda j:hypot(o['points'][j][0]-x,o['points'][j][1]-y)); to,z=o['points'][j],o['heights'][j]
    first=hypot(l['points'][0][0]-x,l['points'][0][1]-y)<hypot(l['points'][-1][0]-x,l['points'][-1][1]-y); k=0 if first else len(l['points'])
    l['points'].insert(k,list(to[:2])); l['heights'].insert(k,z)
new={}
# hw6 and hw1: one highway from the end of our own twin road in the Los Santos extension to the avenue in the city
six,one=way(z('hw6'),(3810,-1747)),way(z('hw1'),(4093,-2256))
new['hw1']=line([(3793,-1722.3,7.4),(3825,-1740,8.2)]+upto(since(six,3850,-1800),4043,-2197)+[(4058,-2260,10.4),(4070,-2320,10.4)]+since(one,4078,-2393),profile='twin',gentle=True,head=[.88,-.47],**{'from':7.4})
row=way(z('hw2'),(3746,-2774)); row=since(row,3800,-2806); at=min(new['hw1']['points'],key=lambda q:hypot(q[0]-3773,q[1]+2789))
new['hw2']=line([(3773,-2789,42)]+upto(row,4860,-2836)+[(4925,-2842,9),(4990,-2850,8.3)],profile='twin',**{'from':'hw1'})
lead('OR-PZE2N',4937,-2716,(4975,-2760),8.1); lead('OR-PZE2N',4975,-2760,'OR-DZK64')
# the eastern crossing: two highways, one compact interchange
n=upto(way(z('hw27'),(5684,-5674)),5874,-5212)
new['hw27']=line([(5684.5,-5674,29.7)]+[q for q in n if hypot(q[0]-5684.5,q[1]+5674)>30]+[(5890,-5165,12.4),(5905,-5135,12.6),(5919,-5112,12.7)],profile='twin',**{'from':29.7,'to':12.7,'half_to':5.})
new['hw32']=line(way(z('hw32'),(5530,-5233))+[(6095,-5292,20)],profile='twin',to=20.,over=[[[5848,-5283],20.8]])
net['interchanges']=[dict(form='fork',name='hills',stem='hw2',through='hw1',reach=55,bent=True),dict(form='diamond',name='east',upper='hw32',lower='hw27',through=['hw32','hw27'],at=[5857,-5283])]
def cut(name,x,y,room):  # take a road's end back
    l=add[name]; k=[i for i,q in enumerate(l['points']) if hypot(q[0]-x,q[1]-y)>room]; l['points']=[l['points'][i] for i in k]; l['heights']=[l['heights'][i] for i in k]
    i=min((0,-1),key=lambda i:hypot(l['points'][i][0]-x,l['points'][i][1]-y)); return l['points'][i],round(l['heights'][i],2)
q,h=cut('OR-Q5QDG',5675,-5669,60); new['link-q5qdg']=dict(profile='road',points=[q,[5700,-5622],[5752,-5596]],gentle=True,bend=25,grade=.09,**{'from':h,'to':'hw27'})
q,h=cut('OR-DY5VH',5702,-5679,45); h=33.8; o=add['OR-DY5VH']; o['heights']=[max(v,33.8-.07*hypot(a[0]-q[0],a[1]-q[1])) for v,a in zip(o['heights'],o['points'])]
new['link-dy5vh']=dict(profile='road',points=[q,[5744,-5668],[5724,-5636]],gentle=True,bend=25,grade=.09,**{'from':h,'to':'hw27'})
cut('TR-WCN43',5653,-5698,112); lead('TR-WCN43',5580,-5615,'OR-Q5QDG')
for n in ('cr-j3bx7-b1','or-m4gnw-b1','or-2yajc-b1','or-r5fm1-b1','or-qgcc1-b1'): new[n]=dict(L[n],gentle=True,dry=True)
new['or-qgcc1-b1']['from']=18.4; new['or-qgcc1-b1']['to']=18.6
# avenues that the pause map leaves out: the ground is shaped for them and the side streets end at them
street('hand-avenue',[(3789,-3914,10.1),(3830,-3945,10.1),(3888,-4001,10.1),(3950,-4021,10.2),(4009,-4034,10.2),(4110,-4060,10.1),(4167,-4073,10.1),(4220,-4093,10)])
street('hand-middle',[(4110,-4060,10.1),(4097,-4134,10.1),(4079,-4216,9.9),(4100,-4262,9.8),(4155,-4284,9.7),(4224,-4290,9.7)])
street('hand-east',[(4735,-4077,23.8),(4743,-4126,19.7),(4718,-4165,17.4),(4712,-4222,13.3),(4710,-4257,10.8),(4710,-4320,9.8),(4710,-4394,10.9),(4712,-4450,10.9),(4714,-4474,10.5),(4710,-4503,9.4)])
street('hand-hill',[(4505,-3780,16.6),(4513,-3806,17.4),(4555,-3840,21),(4583,-3874,24.4),(4646,-3923,30.2)])
lead('CR-7P3P1',3815,-3987,(3888,-4001),10.1); lead('CR-M15BJ',4021,-4302,(4100,-4262),9.8); lead('CR-TZ927',4729,-4202,(4712,-4222),13.3)
lead('CR-7AZP5',4708,-4317,(4710,-4320),9.8); lead('CR-R68SF',4728,-4333,(4710,-4320),9.8); lead('CR-1FFC8',4728,-4474,(4714,-4474),10.5)
lead('OR-JGY6V',5026,-5048,(4968,-5005),34.9); lead('CR-E18JK',5427,-3425,'OR-WX7BX'); lead('OR-CCM37',5923,-2999,'OR-DGCYQ'); lead('OR-38F8C',4827,-876,'OR-T5NKY')
for a,x,y,b in (('TR-BEEJE',5642,-3417,'OR-ZKB3B'),('TR-P3GVP',5274,-3522,'OR-7AEMF'),('TR-8MA5Z',4747,-1452,'OR-7R9AZ'),('TR-E1QVB',5547,-3078,'OR-CCM37'),('TR-1ZDRF',5651,-2997,'TR-E1QVB')): lead(a,x,y,b)
for n in ('CR-CZDS4','CR-892KD','CR-JFNWT','CR-D5ZQM','CR-TDE48','CR-X32G8','CR-FWJJA','CR-NZB89','CR-FF8TM','CR-VQZBQ','CR-D80Q8','CR-FK4KE','CR-Z6Y0E','CR-49M3F','CR-TSN9B','CR-12T8Q','CR-EA5DE-2',
          'TR-TEG2B','TR-BY7EG','TR-Z67H0','TR-W34MS','TR-137AD','TR-6VERV','TR-MKRTQ','TR-7SR3J','TR-Y8H71','TR-3QY0Q','TR-MAXT0','TR-0FYP9','TR-6K00C','TR-AG5BE'): print(end='' if add.pop(n,None) else n+' is not there; ')
print('dropped raised',sorted(set(L)-set(new)))
net['lines']=new
roads=next(iter(s['road_areas'].values()))['add']; high=next(iter(s['highways'].values()))['lines']
roads['OR-1SJ14']['heights'][1:]=[67.,67.3,67.1,66.8,66.1,65.2,64.1,63.1,62.2,61.1,60.1,59.1,58.,56.9,55.8,54.6,53.5]  # the plan had it 8 below the ground all along
roads['OR-2YAJC-1']['heights'][-2:]=[22.4,21.5]; high['or-2yajc-b1'].update({'from':21.5}); high['or-2yajc-b1']['heights'][0]=21.5
next(iter(s['road_areas'].values()))['slopes']={'street':{'grade':.15,'landing':{'length':10,'grade':.06}},'road':{'grade':.13,'landing':{'length':12,'grade':.06}}}  # a hill city like San Fierro
roads.pop('TR-8MA5Z',None)  # a track along the edge of a cliff
for q in roads['CR-E9TC8']['points'][1:-1]: q[0]+=1.2  # a little away from the shore
b=net['lines']['cr-j3bx7-b1']; b['from']=2.2; b['heights'][0]=2.2  # low on the shore
q=roads['OR-PZE2N']; q['points']=q['points'][:-2]+[[4990,-2752],[5035,-2822],[5071,-2838]]; q['heights']=q['heights'][:len(q['points'])-3]+[8.4,8.2,8.1]  # joins behind the highway's end
q=roads['OR-DZK64']; k=next(i for i,p in enumerate(q['points']) if p[0]>5070); q['points'],q['heights']=[[4990,-2850],[5030,-2858],*q['points'][k:]],[8.3,8.2,*q['heights'][k:]]
roads['OR-HW3']=dict(type='road',points=[[5071.1,-2880.4],[5071,-2838],[5071,-2800]],heights=[8.2,8.2,8.2])  # Jackalope's highway hw3 ends here
q=roads['OR-VYK9Z']; q['points']+=[[6226,-3434],[6235,-3440]]; q['heights']+=[13.2,13.]  # meets Right city's OR-QVV1M
json.dump(s,open(p,'w',encoding='utf-8',newline='\n'),ensure_ascii=False,separators=(',',':'))
