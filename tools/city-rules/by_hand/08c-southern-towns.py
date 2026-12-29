"""Decisions made by hand for 08c-southern-towns: applied once to its fresh settings by build_region.py 08c-southern-towns fresh. Run from the project root."""
import json
p='config/region_settings/08c-southern-towns.json'; s=json.load(open(p,encoding='utf-8'))
net=next(iter(s['highways'].values())); road=next(iter(s['road_areas'].values())); add=road['add']; L=net['lines']
z=lambda n:[(*q[:2],h) for q,h in zip(L[n]['points'],L[n]['heights'])]
def line(rows,**k): return dict(points=[[r[0],r[1]] for r in rows],heights=[r[2] for r in rows],**k)
def upto(rows,x,y): i=min(range(len(rows)),key=lambda i:abs(rows[i][0]-x)+abs(rows[i][1]-y)); return rows[:i+1]
def since(rows,x,y): i=min(range(len(rows)),key=lambda i:abs(rows[i][0]-x)+abs(rows[i][1]-y)); return rows[i:]
new={}
new['hw5']=line(upto(z('hw5'),8802,-5178)+[(8870,-5214,8.5),(8945,-5214,10),(9030,-5180,11.5),(9100,-5152,12.6),(9157,-5126,13.2)],profile='twin',to=13.2,tail=[.86,.5])
new['hw1']=line(upto(z('hw1'),7188,-6358)+[(7290,-6402,57),(7383,-6413,53)]+upto(since(z('hw3'),7458,-6397),8802,-5396)+[(8895,-5330,8.5),(8968,-5265,9.5),(9000,-5192,10)],profile='twin',to='hw5',grade=.075,**{'from':20.})
new['hw12']=line(upto(z('hw18'),5632,-6470)+[(5700,-6520,14.6),(5790,-6545,15.6),(5880,-6525,16.8),(5960,-6485,17.6)]+upto(since(z('hw12'),6040,-6463),6778,-6944)+[(6822,-7035,28),(6845,-7140,35)]+upto(z('hw11'),6857,-7260)[::-1],profile='twin')
net['interchanges']=[dict(form='fork',name='south',stem='hw1',through='hw5')]
a,b=z('or-a0hb2-b1'),z('or-0dj1f-b1')  # one low bridge below the original highway bridge instead of two climbs to its side
new['or-a0hb2-b1']=line([(x,y,3.2) for x,y,_ in a+b],profile='road',dry=True,gentle=True); new['or-a0hb2-b1']['heights'][0]=a[0][2]; new['or-a0hb2-b1']['heights'][-1]=b[-1][2]
for n in ('or-bxzmc-b1','or-bxzmc-b2','or-j21qg-b1'): new[n]=dict(L[n],dry=True,gentle=True)
r=add['OR-RJWNE-1']  # a valley with a cliff beyond it: the bridge starts earlier and lands a little further south
if r['points'][0][1]<r['points'][-1][1]: r['points'].reverse(); r['heights'].reverse()
i=min(range(len(r['points'])),key=lambda i:abs(r['points'][i][0]-6747)+abs(r['points'][i][1]+4751)); r['points'],r['heights']=r['points'][:i+1],r['heights'][:i+1]
new['or-rjwne-b1']=line([(*r['points'][-1],r['heights'][-1]),(6823,-4772,30),(6900,-4788,36),(6965,-4796,44)],profile='road',gentle='bridge',dry=True,grade=.09,to=44.,**{'from':r['heights'][-1]})
add['OR-RJWNE-2']=dict(type='road',points=[[6965,-4796],[7001,-4797],[7034,-4796],[7067.0,-4794.0]],heights=[44,46.6,49.5,add['OR-RJWNE-2']['heights'][-1 if add['OR-RJWNE-2']['points'][-1][0]>7050 else 0]])
t=add['OR-7T245']; i=min((0,-1),key=lambda i:abs(t['points'][i][0]-5874)+abs(t['points'][i][1]+6423))
new['link-7t245']=dict(profile='road',points=[t['points'][i],[5866,-6480],[5856,-6532]],gentle=True,bend=25,grade=.09,**{'from':round(t['heights'][i],2),'to':'hw12'})
known=set(L); kept={'hw3','hw11','hw9','hw28','hw29','hw34','cr-2ymxr-b1','or-0dj1f-b1','or-jycn8-b1'}|set(new)
print('raised lines not looked at:',known-kept)
net['lines']=new
q=add['CR-2YMXR-1']
if q['points'][0][1]<q['points'][-1][1]: q['points'].reverse(); q['heights'].reverse()
q['points']+=[[7380,-6458],[7386,-6503]]; q['heights']+=[40.5,35.95]  # goes on below the highway into the town
g=add['CR-GGTW8']; print('GGTW8',g['points'],g['heights'])
v=add['OR-V4ND9']; print('V4ND9',v['points'][:3],v['points'][-3:],v['heights'][:3],v['heights'][-3:])
i=-1 if v['points'][-1][0]>7500 else 0
from math import hypot
if i==0: v['points'].reverse(); v['heights'].reverse()
while hypot(v['points'][-1][0]-7562,v['points'][-1][1]+6400)<36: v['points'].pop(); v['heights'].pop()
v['heights'][-1]=51.2; v['heights'][-2]=max(v['heights'][-2],50.6)
new['link-v4nd9']=dict(profile='road',points=[v['points'][-1],[7562,-6400]],gentle=True,bend=25,grade=.1,**{'from':round(v['heights'][-1],2),'to':'hw1'})
if g['points'][0][0]<g['points'][-1][0]: g['points'].reverse(); g['heights'].reverse()
while g['points'][-1][0]<6846: g['points'].pop(); g['heights'].pop()
for n in ('OR-E9BNF','CR-DBEAD','CR-NE1Q2','CR-7CCK2','CR-N4EFG','CR-Q567R','CR-Q94DH','CR-DMM1W','OR-0DJ1F-1',  # scraps beside the highways
          'OR-TZ59X','OR-SXW2P','OR-JP5VY',  # end in the open at the shore
          'TR-J9HQM','TR-FZF8H','TR-WNP55','TR-M687T','TR-6F420','TR-05MFD'): print(end='' if add.pop(n,None) else n+' is not there; ')
add.pop('CR-SX2A9')  # climbs 6 within 68: the cut would lift the whole junction
def follow(name,first,heights):  # planned heights that cut deep into the ground or stand high above it, from one bend on
    l=add[name]; i=min(range(len(l['points'])),key=lambda i:hypot(l['points'][i][0]-first[0],l['points'][i][1]-first[1]))
    assert hypot(l['points'][i][0]-first[0],l['points'][i][1]-first[1])<3,name
    l['heights'][i:i+len(heights)]=heights
follow('TR-AP37M',(7729,-6996),[37.8,39.,40.8,42.6,44.1,44.2,43.4,42.,40.5,39.,38.,37.3,37.1])
follow('OR-XRT7A',(8542,-6229),[19.2,19.4,19.6,19.8,19.7,19.4,19.3,19.4,19.])
follow('OR-JXGEY',(7641,-6699),[14.1,13.3,12.5,12.,12.,12.6,13.7,14.8,15.9,16.9,18.1])
follow('OR-5CHT0',(8012.4,-5825.3),[68.6,68.5,68.4,68.35])  # out of its cutting before the link to hw1
follow('OR-TPXPV',(6915,-6973),[31.2,31.,31.1])
s['road_areas']['08c-southern-towns']['own_bends']=['OR-JXGEY']  # steep: every other line moves the ground more than 6
json.dump(s,open(p,'w',encoding='utf-8',newline='\n'),ensure_ascii=False,separators=(',',':'))
