"""Drive a route by itself and measure it: drive.py pid route[:back] speed [picture at metre ...]

Steers along a route of route.py and logs position, speed, pitch, car health and frame rate to analysis/game-check. The player must be
in a car (car.py). It stops the car at the end, so end a route before water: it once turned into the river there.
"""
from math import atan2, hypot, pi
from pathlib import Path
from struct import unpack
from time import sleep, time
import json
import sys

from common import DATA, SHOTS, tour, views as v

DATA.mkdir(parents=True, exist_ok=True)
SHOTS.mkdir(parents=True, exist_ok=True)
eye=v.Eye(int(sys.argv[1]));name=sys.argv[2];goal=float(sys.argv[3]);shots=[float(a) for a in sys.argv[4:]]
R=json.load(open(DATA/'routes.json'))[name.split(':')[0]]
if name.endswith(':back'):R=R[::-1]
u=lambda a:unpack('<I',eye.read(a,4))[0];ped=u(0xB6F5F0)
if u(ped+0x530)!=50:raise SystemExit('not in a car')
car=u(ped+0x58C)
P=[]
for a,b in zip(R,R[1:]):
    L=hypot(b[0]-a[0],b[1]-a[1]);n=max(1,int(L/2))
    P+=[(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(n)]
P.append(tuple(R[-1]))
S=[0]
for a,b in zip(P,P[1:]):S.append(S[-1]+hypot(b[0]-a[0],b[1]-a[1]))
h=eye.game.front();down=set()
def key(c,on):
    if on!=(c in down):
        tour.user.keybd_event(ord(c),tour.user.MapVirtualKeyW(ord(c),0),0 if on else 2,0);(down.add if on else down.discard)(c)
def state():
    m=u(car+0x14);r=unpack('<16f',eye.read(m,64));s=unpack('<3f',eye.read(car+0x44,12))
    return r[12:15],r[4:7],r[8:11],[q*50 for q in s],unpack('<f',eye.read(car+0x4C0,4))[0]
log=[];t0=time();q0=state()[0];i=min(range(len(P)),key=lambda k:hypot(P[k][0]-q0[0],P[k][1]-q0[1]));first=i;stuck=time();why='end reached'
try:
    while True:
        p,f,up,vel,health=state();spd=hypot(vel[0],vel[1]);t=time()-t0
        i=min(range(i,min(len(P),i+15)),key=lambda k:hypot(P[k][0]-p[0],P[k][1]-p[1]))
        off=hypot(P[i][0]-p[0],P[i][1]-p[1])
        fps=unpack('<f',eye.read(0xB7CB50,4))[0]
        log.append((round(t,2),*[round(c,2) for c in p],round(spd,1),round(vel[2],2),round(f[2],3),round(up[2],3),round(S[i],1),round(off,1),round(fps),round(health)))
        if i>=len(P)-6:break
        if tour.user.GetForegroundWindow()!=h.value:why='game lost focus';break
        if spd>2:stuck=time()
        if time()-stuck>8:why='stuck';break
        if t>150:why='time';break
        look=min(len(P)-1,i+int((6+spd*.55)/2));a=atan2(P[look][1]-p[1],P[look][0]-p[0])-atan2(f[1],f[0]);a=(a+pi)%(2*pi)-pi
        far=min(len(P)-1,i+int((12+spd*1.6)/2));bend=abs((atan2(P[far][1]-P[look][1],P[far][0]-P[look][0])-atan2(f[1],f[0])+pi)%(2*pi)-pi) if far>look else 0
        want=goal if bend<.25 and abs(a)<.25 else min(goal,7)
        key('A',a>.05 and (abs(a)>.25 or len(log)%3<2));key('D',a<-.05 and (abs(a)>.25 or len(log)%3<2))
        key('W',spd<want);key('S',spd>want+4)
        if shots and S[i]>=shots[0]:
            for c in 'WASD':key(c,False)
            eye.game.shot(Path(SHOTS/f'd_{name.replace(":","_")}_{int(shots.pop(0))}.png'));stuck=time()
        sleep(.02)
finally:
    for c in 'WASD':key(c,False)
tour.user.keybd_event(32,57,0,0);sleep(1.5);tour.user.keybd_event(32,57,2,0)
json.dump(log,open(DATA/f'log_{name.replace(":","_")}.json','w'))
g=log[5:];print(name,why,'| drove',round(log[-1][8]-log[0][8]),'of',round(S[-1]),'in',log[-1][0],'s, top speed',max(q[4] for q in g),'| fps low/mid',min(q[10] for q in g),sorted(q[10] for q in g)[len(g)//2],'| car health',log[0][11],'->',log[-1][11])
on=[q for q in g if q[9]<6] or g
jump=sorted(((abs(b[6]-a[6]),b[1],b[2],b[8]) for a,b in zip(on,on[1:]) if b[0]-a[0]<.2),reverse=True)[:4];print(' biggest pitch jumps',jump)
print(' strongest fall/rise',min((q[5],q[8]) for q in on),max((q[5],q[8]) for q in on),'| least upright',min((q[7],q[8]) for q in on),'| furthest from line',max((q[9],q[8]) for q in g))
