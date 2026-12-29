"""Decisions made by hand for 06-central-city: applied once to its fresh settings by build_region.py 06-central-city fresh. Run from the project root."""
import json
from math import hypot
p='config/region_settings/06-central-city.json'; s=json.load(open(p,encoding='utf-8'))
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
# two long highways instead of the drawn pieces. hw9: in from the west, down past the city in a wide curve, and east to hw3
c,d,e=z('hw31')[::-1],z('hw9'),z('hw22')[::-1]
new={'hw3':new['hw3'],'hw1':new['hw1'],'hw9':line(upto(c,4932,10011)+[(4985,10020,16.6),(5035,10012,16.4),(5073,9985,16.5),(5094,9942,16.8),(5097,9890,17.2)]+since(d,5086,9823)[:near(since(d,5086,9823),8619,7538)+1]+[(8612,7480,11.),(8602,7435,11.2)]+since(e,8595,7393)[:-1]+[(8518,6452,12.9),(8508,6416,10.8)],profile='twin',to='hw3',**{'from':10.1})}|{k:v for k,v in new.items() if k!='hw9'}
# hw5: from hw9 past the harbour, round the north, and back to hw9 in the west
a,b=z('hw14'),z('hw5')
new.pop('hw5')
new={**{k:new[k] for k in ('hw3','hw1','hw9')},'hw5':line([(7150,8308,7.),(7171,8340,6.6),(7186,8376,6.4),(7184,8420,6.4),(7162,8478,6.7)]+[(x,y,17.3 if 8715<y<8775 else h) for x,y,h in a]+[(6858,11331,5.6)]+upto(b,5084,10118)+[(5064,10070,15.8),(5052,10006,16.4)],profile='twin',**{'from':'hw9','to':'hw9'}),**new}
new['hw25']=line(upto(z('hw25'),8979,8226)+[(9010,8262,8.),(9040,8290,7.)],profile='twin',**{'from':'hw9','to':'hw1'})
out('hw14','hw31','end-hw31-from','hw22','end-hw22-to','hw76','hw26','hw70','hw42','end-hw42-from')
for l in new.values():
    for k in ('from','to'):
        l[k]={'hw14':'hw5','hw31':'hw9','hw22':'hw9'}.get(l[k],l[k]) if k in l else None
        if l[k] is None: l.pop(k)
net['interchanges']=[dict(form='fork',name=n,stem=u,through=v,end=k,reach=55,bent=True) for n,u,v,k in (('north','hw5','hw9','from'),('west','hw5','hw9','to'),('bay','hw25','hw1','to'))]
# the old city's own highway ends at height 19 north of its harbour: from there on to hw5, instead of over the roofs
new['hw33']=line([(7081.5,10302,19.35),(7082,10340,19.4),(7083,10385,19.3),(7094,10440,17.3),(7117,10495,14.6),(7150,10550,11.4),(7181,10612,8.4)],profile='twin',to='hw5',head=[0.,1.],half_from=15.,**{'from':19.35})
# the harbour: the old city's street bridge goes on into the new streets, and three bridges reach the quay in one piece
out('cr-hreb7-b1','cr-jg8xd-b1','CR-HREB7-1','CR-A7ZTJ','cr-qy6wy-b1','cr-4njhr-b1','cr-p18kp-b1','end-cr-qy6wy-b1-from','hw35','stub-hw35-from','end-hw35-from','cr-cw9ya-b1','end-cr-cw9ya-b1-to','CR-8BW44','cr-w2tbh-b1','end-cr-7td5g-b1-from','cr-6ntnn-b1')
roads['CR-QUAY']=line([(6540,10230,14.2),(6540,10260,13.9),(6540,10300,12.8),(6540,10358,11.8)],type='street')
new['cr-8bw44-b1']=line([(6382,10007,11.35),(6383,10060,11.),(6385,10100,9.8),(6386,10144,8.5)],profile='road',gentle='bridge',grade=.08,head=[0.,1.],tail=[0.,1.],**{'from':11.35,'to':8.5})
new['cr-3gpqs-b1']=line([(6812,10211,10.8),(6812,10150,13.),(6812,10080,13.6),(6812,10012,12.2)],profile='road',gentle='bridge',grade=.08,head=[0.,-1.],tail=[0.,-1.],**{'from':10.8,'to':12.2})
q=[r for r in street('CR-B4HVB') if r[1]>10195]; roads['CR-B4HVB']=line(q,type='street'); top=q[-1]
new['cr-7td5g-b1']=line([top,(6987,10130,13.),(6987,10060,14.),(6987,9988,14.2)],profile='road',gentle='bridge',grade=.08,head=[0.,-1.],tail=[0.,-1.],**{'from':top[2],'to':14.2})
# bridges drawn above streets the old city already has, or above its hills
out('cr-jpwqw-b1','cr-yedsb-b1','cr-p39qx-b1','cr-tvx40-b1','end-cr-tvx40-b1-from','cr-vywcm-b1','cr-6jxcm-b1','or-24990-b1','or-24990-b2','or-7dz9h-b1','or-7dz9h-b2','or-8m2y8-b1','or-809j4-b1','or-c5xf6-b1','or-c5xf6-b2')
# the highway passes over this street
out('cr-anm3q-b1','CR-ZX88C')
roads['CR-ANM3Q']=line([(7104,8747,10.2),(7120,8745,9.9),(7142,8745,9.8),(7167,8745,9.85)],type='street'); roads.pop('CR-W06YZ',None)
q=new['or-2pvmc-b1']; q['points'][-1]=[8982.,6388.]; q['heights'][-1]=24.5; q['to']=24.5
# streets drawn through skyscrapers of the old city; the streets around them stay
out('CR-HT81T','CR-FYS6F','CR-45HMV','CR-1QE7Q','CR-AX6MZ','CR-7JNH2')
# streets that turn into the original street instead of past it
def ending(n,x,y,rows):
    q=street(n); back=hypot(q[0][0]-x,q[0][1]-y)<hypot(q[-1][0]-x,q[-1][1]-y); q=q[::-1] if back else q
    q=[r for r in q if hypot(r[0]-x,r[1]-y)>hypot(rows[0][0]-x,rows[0][1]-y)+6]+rows
    roads[n]=line(q[::-1] if back else q,type=roads[n]['type'])
ending('CR-4HXP7',6921,9952,[(6940,9954,12.4),(6928,9959,12.4),(6921.5,9971,12.4)])
ending('CR-B4H9K',4882,9817,[(4900,9813,21.8),(4886,9819,22.3),(4877,9831,23.3)])
ending('CR-FCNAH',7023,9003,[(7021,8985,5.4),(7014,8998,5.35),(7003,9003,5.3)])
q=since(z('hw57'),5390.7,8743.3); out('end-hw57-from')
new['hw57']=line([(5390,8755,12.3)]+q[1:],profile='road',to='hw9',**{'from':12.3})
# down from the plateau: the bridge starts at its edge, not after a deep cut
q=street('OR-3ZRV3-2'); q=q if q[0][0]<q[-1][0] else q[::-1]
b=q[near(q,7402,6259):]; q=[(x,y,h if x<7300 else 47.4-max(0,x-7340)*.085) for x,y,h in upto(q,7402,6259)]
roads['OR-3ZRV3-2']=line(q,type='road')
rows=b+since(z('or-3zrv3-b2'),7472,6275)[1:]; k=len(rows)-1; run=[0]
for (x,y,_),(u,v,_) in zip(rows,rows[1:]): run.append(run[-1]+hypot(u-x,v-y))
top=q[-1][2]; new['or-3zrv3-b2']=line([(x,y,round(top+(10.56-top)*c/run[-1],2)) for (x,y,_),c in zip(rows,run)],profile='road',gentle='bridge',grade=.13,**{'from':round(top,2),'to':10.56})
# along the foot of the old ridge instead of over its crest
q=street('OR-Y0A3T-1'); q=q if q[0][1]>q[-1][1] else q[::-1]
roads['OR-Y0A3T-1']=line(upto(q,3896,10688)+[(3890,10660,49.5),(3878,10630,49.5),(3866,10600,49.4),(3860,10570,49.),(3860,10535,48.3),(3862,10500,47.8),(3866,10465,47.2),(3872,10430,46.2),(3884,10406,45.6),(3902,10391,45.2),(3930,10384,44.9),(3957,10386,44.6),(3976,10380,43.8),(3987,10368,42.7),(3991,10355,41.5)],type='road')
# bridges that start on firm ground instead of on a high bank at the water
q=street('CR-2SAHR'); q=q if q[0][0]<q[-1][0] else q[::-1]
roads['CR-2SAHR']=line(upto(q,5943,9845)+[(5955,9845,5.2)],type='street')
new['cr-2sahr-b1']=line([(5955,9845,5.2),(5990,9845,7.3),(6028,9842,9.6),(6059,9833,10.9)],profile='road',gentle='bridge',grade=.08,head=[1.,0.],**{'from':5.2,'to':10.9})
n=next(k for k in roads if k.startswith('OR-3ZRV3-1') and hypot(roads[k]['points'][-1][0]-7136,roads[k]['points'][-1][1]-6053)<4)
q=upto(street(n),7122,6026); roads[n]=line(q,type='road')
b=new['or-3zrv3-b1']; b['points'][:1]=[list(q[-1][:2]),[7129.,6040.],[7136.,6053.]]; b['heights'][:1]=[q[-1][2],47.4,47.]; b['from']=q[-1][2]; b.pop('head',None)
# a short piece of the drawn highway is an ordinary road
q=z('hw84'); out('hw84'); roads['OR-HW84']=line(q,type='road')
out('CR-0JX5D','CR-MWAXV')  # squeezed between the water and the wall of the old quay
q=street('CR-RASCZ'); roads['CR-RASCZ']=line([r for r in q if r[0]<5938],type='street')  # it ends before the quay
for n in ('OR-2EX55','OR-MXV0J','OR-NEJXT','OR-P85J1'): roads[n]['grade']=.125  # these follow a steep hillside
# over a stream or a low quay on a short bridge, not down one bank and up the other
def bridged(n,a,b,za,zb):
    """The street n from place a to place b becomes a bridge between the heights za and zb."""
    q=street(n); i,j=near(q,*a),near(q,*b)
    if i>j: q=q[::-1]; i,j=len(q)-1-i,len(q)-1-j
    kind=roads.pop(n)['type']
    rows=[(*q[i][:2],za)]+q[i+1:j]+[(*q[j][:2],zb)]; run=[0]
    for u,v in zip(rows,rows[1:]): run.append(run[-1]+hypot(u[0]-v[0],u[1]-v[1]))
    new[n.lower()+'-w1']=line([(x,y,round(za+(zb-za)*r/run[-1],2)) for (x,y,_),r in zip(rows,run)],profile='road',gentle='bridge',grade=.08,**{'from':za,'to':zb})
    for tag,part,end,h in (('-1',q[:i+1],-1,za),('-2',q[j:],0,zb)):
        if len(part)>1:
            part=list(part); part[end]=(*part[end][:2],h); roads[n+tag]=line(part,type=kind)
bridged('CR-WFTCB',(5802,10388),(5802,10306),9.,8.3)
bridged('OR-1CQW8',(5568,10470),(5650,10470),8.2,8.8)
bridged('OR-TY7X5',(5850,10470),(5959,10470),6.8,11.)
roads['CR-YANBG']=line([r for r in street('CR-YANBG') if r[1]<9060],type='street')
out('CR-DKCAJ')  # a second way up the old quay, beside OR-DP1G8
bridged('OR-EYMBC',(6198,8870),(6332,8869),8.1,1.8)
# down from the plateau to the low ground at the foot, not to a bank of its own
q=new['or-z8vvh-b1']; q['grade']=.15; q['to']=4.2; q['heights'][-1]=4.2
for n in ('OR-3ZRV3-3','OR-Z7DR6'):
    roads[n]['heights']=[4.2 if hypot(x-7812,y-6308)<30 else h for (x,y),h in zip(roads[n]['points'],roads[n]['heights'])]
out('CR-826Z2','CR-JT74C')
# hw3 goes on where the old city's elevated highway stops, instead of running beside it
new['hw3']=line([(7363,6433,49.2),(7390,6455,47.5),(7424,6477,44.8),(7471,6500,40.9),(7522,6516,36.8),(7570,6527,32.9),(7618,6532,29.),(7661,6531,25.6),(7709,6526,21.8),(7755,6518,18.2),(7802,6509,15.)]+since(z('hw3'),7851,6498),profile='twin',grade=.082,head=[.766,.643],half_from=20.,**{'from':49.2})
# ends at the height of the original road they meet
new['or-y0a3t-b1']=line([(3991,10355,41.5),(3996,10342,39.3),(4001,10329,37.2)],profile='road',gentle='bridge',grade=.17,**{'from':41.5,'to':37.2})
roads['OR-Y0A3T-e']=line([(4001,10329,37.2),(4009,10310,36.7)],type='road',grade=.12)
net.setdefault('open',{})['cr-8bw44-b1 from']='the end of the old street bridge, which the survey does not know as a road'
for n in ('OR-G7H1Q','OR-KD1X3'):
    q=roads[n]; k=0 if hypot(q['points'][0][0]-4009,q['points'][0][1]-10310)<4 else -1; q['heights'][k]=36.7
for n in ('CR-JFYNG','CR-XK7HZ'): area['leads'].pop(n,None)  # a short piece of road joins these to the original one
out('CR-5SJGC','CR-YNJ1P')
out('CR-6FPC9','CR-CT3ME')  # these lie on the old city's own ground from end to end
net['lines']=new
q=roads['OR-7C4YK']; q['points'].insert(0,[4398,12214]); q['heights'][:1]=[100.3,98.4]  # meets the Northern towns' roads
json.dump(s,open(p,'w',encoding='utf-8',newline='\n'),ensure_ascii=False,indent=1)
