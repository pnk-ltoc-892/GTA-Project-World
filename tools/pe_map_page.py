"""The page of the map viewer. Kept in a Python file so that the project's Git rules include it."""

from pathlib import Path
import json

NAMES = json.loads((Path(__file__).resolve().parents[1]/"config/map_names.json").read_text("utf-8"))["names"]
PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Project Eagle road and rail map</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">
<style>
:root{color-scheme:dark;scrollbar-color:#35506a #122433;scrollbar-width:thin;--bg:#081520;--panel:#122433;--line:#24394a;--ink:#ecf5fa;--dim:#9bb5c7;--hot:#59dcc2}
*{box-sizing:border-box}
body{margin:0;height:100vh;display:flex;background:var(--bg);color:var(--ink);font:13px/1.45 "Segoe UI",system-ui,sans-serif;overflow:hidden}
aside{width:304px;flex:none;background:var(--panel);overflow-y:auto;padding:12px 14px;border-right:1px solid var(--line)}
#side{border:0;border-left:1px solid var(--line);width:404px}
#side[hidden]{display:none}
h1{font-size:15px;margin:0 0 8px}h2{font-size:12px;margin:16px 0 6px;color:var(--dim);font-weight:600}
main{flex:1;position:relative;min-width:0}
canvas#map{position:absolute;inset:0;width:100%;height:100%;cursor:grab;touch-action:none}
canvas#map.drag{cursor:grabbing}
button,select,input[type=search]{background:#1a3144;color:var(--ink);border:1px solid var(--line);border-radius:5px;padding:5px 9px;font:inherit}
button{cursor:pointer}button:hover{border-color:var(--hot)}button[aria-pressed=true]{background:var(--hot);color:#06201b;border-color:var(--hot)}
:focus-visible{outline:2px solid var(--hot);outline-offset:1px}
select,input[type=search]{width:100%}
.row{display:flex;gap:5px;flex-wrap:wrap}.row button{flex:1 1 auto}
label.sw{display:flex;align-items:center;gap:8px;padding:2px 0;cursor:pointer}
label.sw canvas{flex:none}label.sw span{flex:1}label.sw small{color:var(--dim)}
input[type=range]{width:100%;accent-color:var(--hot)}input[type=checkbox]{accent-color:var(--hot);margin:0}
#hits button{display:block;width:100%;text-align:left;margin-top:4px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:3px 3px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--dim);font-weight:500}
th:first-child,td:first-child{text-align:left;white-space:normal}
tr.go{cursor:pointer}tr.go:hover td{background:#1a3144}
dl{display:grid;grid-template-columns:92px 1fr;gap:4px 8px;margin:0}dt{color:var(--dim)}dd{margin:0;overflow-wrap:anywhere}
.id{font:600 17px Consolas,monospace}a.seg{color:var(--hot);cursor:pointer;font-family:Consolas,monospace;margin-right:8px;background:none;border:0;padding:0}
.note{color:var(--dim)}
#bar{position:absolute;left:12px;bottom:12px;background:#081520d9;border-radius:5px;padding:4px 9px;pointer-events:none;font-variant-numeric:tabular-nums}
#zoom{position:absolute;right:12px;bottom:12px;display:flex;flex-direction:column;gap:4px}
#zoom button{width:32px;height:32px;font-size:17px;padding:0}
#split{position:absolute;top:0;bottom:0;width:14px;margin-left:-7px;cursor:ew-resize;touch-action:none}
#split::before{content:"";position:absolute;left:6px;top:0;bottom:0;width:2px;background:#fff}
#split::after{content:"\2194";position:absolute;top:50%;left:-7px;width:28px;height:28px;border-radius:50%;background:#fff;color:#081520;display:grid;place-items:center}
.cap{position:absolute;top:10px;background:#081520d9;border-radius:5px;padding:3px 9px;pointer-events:none}
[hidden]{display:none!important}
#tip{position:absolute;top:10px;left:50%;transform:translateX(-50%);background:#5a2430;padding:5px 12px;border-radius:5px}
</style></head><body>
<aside id="left"><h1>Road and rail map</h1>
<input type="search" id="find" placeholder="City, region or segment ID" aria-label="Search by segment ID or region"><div id="hits"></div>
<h2>View</h2><div class="row" id="views"></div>
<p class="note" id="missnote"><b style="color:#ff2fd0">Pink</b>: still to build. Everything else is the map in its own colours.</p>
<div id="planbox" hidden><h2>New map: what the plan shows</h2><div id="plansw"></div><p class="note" id="planst"></p></div>
<h2>Background</h2><div class="row" id="backs"></div>
<label>Opacity <output id="opv">100%</output><input type="range" id="op" min="0" max="100" value="100"></label>
<h2>Region</h2><select id="region" aria-label="Region"></select>
<h2>Type</h2><div id="types"></div>
<label class="sw"><input type="checkbox" id="ars" checked><canvas id="arsw" width="104" height="36" style="width:52px;height:18px;background:#8fa3a8;border-radius:3px"></canvas><span>Off-road area</span><small id="arsn"></small></label>
<h2>Status</h2><div id="stats"></div>
<div id="thbox"><h2>Buildings and objects <button id="thall" style="padding:1px 8px;margin-left:6px" aria-pressed="true">Shown</button></h2><div id="thstate"></div><div id="thcat" style="margin-top:6px"></div><p class="note" id="thst"></p></div>
<h2>Icons <small>(filled = built, hollow = missing)</small></h2><div id="marks"></div>
<h2>Names</h2><label class="sw"><input type="checkbox" id="nam" checked><span>Cities: <b>white</b> finished, <b style="color:#ffd34d">yellow</b> still to build</span></label>
<h2>Check</h2><label class="sw"><input type="checkbox" id="unf" checked><span>Unfinished edges and ends of built roads</span><small id="unfn"></small></label><label class="sw"><input type="checkbox" id="unc"><span>Map lines no segment covers</span></label>
<h2>Data</h2><div class="row"><button id="refresh">Refresh</button><button id="sum" aria-pressed="true">Summary</button></div><p class="note" id="state" role="status"></p>
</aside>
<main><canvas id="map"></canvas><div id="split" hidden></div><div class="cap" id="capL" style="left:12px" hidden>Intended</div><div class="cap" id="capR" style="right:12px" hidden>Built</div>
<div id="tip" role="alert" hidden></div><div id="bar"></div><div id="zoom"><button id="zi" aria-label="Zoom in">+</button><button id="zo" aria-label="Zoom out">&minus;</button><button id="za" aria-label="Whole map">&#8962;</button></div></main>
<aside id="side"><div id="info" hidden></div><div id="table"></div></aside>
<script>
"use strict";
const $=id=>document.getElementById(id),cv=$("map"),cx=cv.getContext("2d");
const COL=["#e5262b","#ff7a1a","#b36bff","#2f7bff","#ffd21f","#a5672e","#111111"],PINK="#ff5fc8",MISS="#ff2fd0",WIDE=[4.2,4.2,4.6,2.6,2.8,2.4,2.6],RAIL=6;
const KNOWN=["highway","highway interchange","airport runway","city road","outer road","off-road track","rail"]; // colours go by this order
const VIEWS=["Missing","Intended","Built","Both","Swipe","Side by side","New map"],BACKS={map:"Pause map",real:"Real-map",plan:"New map",old:"Old map",game:"In-game now",plain:"Plain"};
const ICONS=["intersection","bridge","tunnel","ramp","station","rail crossing","dead end","interchange"],IW=[.16,.05,.045,.13,.03,.09,.13,.018];
const WORLD=24000;
let meta,segs,icons,faults=[],areas=[],works=[],showAreas=true,pickedArea=null,showUnf=true,pickedFault=null,uncovered=null,ids=new Map,view="Missing",back="map",opacity=1,region="",split=.5,picked=null,pickedIcon=null,showUnc=false;
let cam={x:6600,y:2000,s:.03},W=0,H=0,D=1;
const on={type:[1,1,1,1,1,1,1],stat:[1,1,1,1,1],icon:[0,1,1,0,1,0,0,1]};
const stats={frame:0,render:0};
const get=async p=>{const r=await fetch(p);if(!r.ok)throw Error(p+" "+r.status);return r.json()};
const fail=m=>{$("tip").textContent=m;$("tip").hidden=!m};

// ---- data in view
let cells=new Map,stamp=0;
const lod=()=>cam.s>.11?0:cam.s>.045?1:2;
function box(pad=0){const w=W/cam.s/2+pad,h=H/cam.s/2+pad;return[cam.x-w,cam.y-h,cam.x+w,cam.y+h]}
function want(){
  const z=lod(),S=meta.levels[z],[a,b,c,d]=box(150/cam.s),keys=[];
  for(let i=Math.floor(Math.max(a,meta.area[0]-2000)/S);i<=Math.floor(Math.min(c,meta.area[2]+2000)/S);i++)for(let j=Math.floor(Math.max(b,meta.area[1]-2000)/S);j<=Math.floor(Math.min(d,meta.area[3]+2000)/S);j++)keys.push(z+"_"+i+"_"+j);
  for(const k of keys){
    let c=cells.get(k);
    if(!c){c={k,rows:null,used:0};cells.set(k,c);const v=meta.version;get("/cells/"+k+".json?v="+v).then(r=>{if(v!==meta.version)return;c.rows=r;dirty()}).catch(()=>{cells.delete(k);fail("The viewer's server does not answer. Is it still running?")})}
    c.used=++stamp;
  }
  if(cells.size>260)for(const[k]of[...cells].sort((p,q)=>p[1].used-q[1].used).slice(0,cells.size-200))if(!keys.includes(k))cells.delete(k);
  return keys;
}
function inRegion(n){if(!region)return true;if(n<0)return false;const s=segs[n];return region[0]==="r"?s[6]===region.slice(2):s[7]===region.slice(2)}
let sets={key:"",rows:[],paths:{}};
function current(){
  const keys=want().filter(k=>cells.get(k).rows),key=keys.join()+"|"+region;
  if(sets.key!==key){
    const seen=new Set,rows=[];
    for(const k of keys)for(const r of cells.get(k).rows)if(!seen.has(r[0])){seen.add(r[0]);if(inRegion(r[2]))rows.push(r)}
    sets={key,rows,paths:{}};
  }
  return sets;
}
// which lines a view shows: status-styled segments, or the game's own geometry
function shown(r,v){
  if(!on.type[r[3]])return false;
  if(v==="Built")return r[1]==="g"?!!on.stat[0]:r[4]===3&&!!on.stat[3];
  return r[1]==="s"&&!!on.stat[r[4]]&&(v!=="Intended"||r[4]!==3);
}
function paths(v){
  const c=current(),key=v+on.type+on.stat;
  if(!c.paths[key]){
    const m={};
    for(const r of c.rows)if(shown(r,v)){
      const p=m[r[3]+"_"+r[4]]||=new Path2D,q=r[6];
      p.moveTo(q[0],q[1]);for(let i=2;i<q.length;i+=2)p.lineTo(q[i],q[i+1]);
    }
    if(Object.keys(c.paths).length>8)c.paths={};
    c.paths[key]=m;
  }
  return c.paths[key];
}

// ---- drawing
function style(g,p,t,st,s,w){ // s: screen pixels per path unit
  const u=v=>v/s,rail=t===RAIL,extra=st===3,color=st===4?PINK:COL[t];
  if(extra)w*=.55;
  const dash=st===1?[7,5]:st===2?[11,4,2,4]:[];
  g.lineCap="butt";g.lineJoin="round";g.globalAlpha=extra?.5:1;
  if(rail){
    g.setLineDash(dash.map(u));g.strokeStyle="#ffffffd0";g.lineWidth=u(w+2.4);g.stroke(p);
    g.strokeStyle=color;g.lineWidth=u(w*.75);g.stroke(p);
    g.setLineDash([u(1.6),u(6.4)]);g.strokeStyle="#ffffffd0";g.lineWidth=u(w*2.6+1.6);if(!extra)g.stroke(p);
    g.strokeStyle=color;g.lineWidth=u(w*2.6);g.stroke(p);
  }else{
    if(!extra&&w>2){g.setLineDash(dash.map(u));g.strokeStyle="#00000090";g.lineWidth=u(w+1.6);g.stroke(p)}
    g.setLineDash(dash.map(u));g.strokeStyle=color;g.lineWidth=u(w);g.stroke(p);
  }
  g.setLineDash([]);g.globalAlpha=1;
}
const thick=()=>Math.max(.42,Math.min(1.9,.42+(cam.s-.02)*4.6));
const ORDER=[5,4,3,2,0,1,6];
function lines(g,v,w,h){
  const s=cam.s;g.save();g.setTransform(D*s,0,0,-D*s,D*(w/2-cam.x*s),D*(h/2+cam.y*s));
  const m=paths(v),k=thick();
  for(const st of[3,0,2,1,4])for(const t of ORDER){const p=m[t+"_"+st];if(p)style(g,p,t,st,s,WIDE[t]*k)}
  g.restore();
}
function mark(g,k,x,y,r,full){
  g.save();g.translate(x,y);g.lineWidth=1.6;g.lineJoin="round";g.lineCap="round";g.beginPath();
  if(k===0)g.arc(0,0,r*.62,0,7);
  else if(k===1){g.moveTo(-r,r*.55);g.lineTo(-r,-r*.1);g.quadraticCurveTo(0,-r*1.35,r,-r*.1);g.lineTo(r,r*.55);g.lineTo(r*.55,r*.55);g.quadraticCurveTo(0,-r*.5,-r*.55,r*.55);g.closePath()}
  else if(k===2){g.moveTo(-r*.85,r*.8);g.lineTo(-r*.85,0);g.arc(0,0,r*.85,Math.PI,0);g.lineTo(r*.85,r*.8);g.closePath()}
  else if(k===3){g.moveTo(-r,r*.65);g.lineTo(r,r*.65);g.lineTo(r,-r*.75);g.closePath()}
  else if(k===4)g.rect(-r*.8,-r*.8,r*1.6,r*1.6);
  else if(k===5){g.moveTo(0,-r);g.lineTo(r,0);g.lineTo(0,r);g.lineTo(-r,0);g.closePath()}
  else if(k===7){for(let i=0;i<8;i++){const a=i*Math.PI/4,q=i%2?r*.5:r*1.15;g[i?"lineTo":"moveTo"](Math.sin(a)*q,-Math.cos(a)*q)}g.closePath()}
  else{g.rect(-r*.9,-r*.35,r*1.8,r*.7)}
  g.fillStyle=full?"#ffffff":"#08152099";g.fill();g.strokeStyle="#081520";g.lineWidth=3.2;g.stroke();if(full)g.fill();g.strokeStyle=full?"#081520":"#ffffff";g.lineWidth=1.5;g.stroke();
  if(k===4||k===5){g.beginPath();g.strokeStyle=full?"#081520":"#ffffff";if(k===4){g.moveTo(-r*.4,-r*.3);g.lineTo(r*.4,-r*.3);g.moveTo(0,-r*.3);g.lineTo(0,r*.45)}else{g.moveTo(-r*.35,-r*.35);g.lineTo(r*.35,r*.35);g.moveTo(r*.35,-r*.35);g.lineTo(-r*.35,r*.35)}g.stroke()}
  g.restore();
}
function iconShown(q,v){
  if(!on.icon[q[0]]||cam.s<IW[q[0]])return false;
  if(v==="Built"&&!q[3]||v==="Intended"&&(q[4].startsWith("in the game")||q[0]===4))return false;
  return !region||region[0]!=="r"||q[5]===region.slice(2);
}
function drawIcons(g,v,w,h){
  const s=cam.s,r=Math.min(10,5+s*9),X=w/s/2+20/s,Y=h/s/2+20/s;
  for(const q of icons)if(Math.abs(q[1]-cam.x)<X&&Math.abs(q[2]-cam.y)<Y&&iconShown(q,v))mark(g,q[0],w/2+(q[1]-cam.x)*s,h/2-(q[2]-cam.y)*s,r,q[3]);
}
const pics=new Map;let picStamp=0;
function pic(layer,z,x,y){
  const k=`${layer}/${z}_${x}_${y}`;let p=pics.get(k);
  if(!p){
    p={img:new Image,ok:false};pics.set(k,p);p.img.onload=()=>{p.ok=true;kick()};p.img.src=`/tiles/${k}.png?v=${meta.version}`;
    if(pics.size>700)for(const[a]of[...pics].sort((m,n)=>m[1].used-n[1].used).slice(0,200))pics.delete(a);
  }
  p.used=++picStamp;return p;
}
function backdrop(g,w,h){
  g.fillStyle=back==="plain"?"#dfe5e8":"#345c86";g.globalAlpha=1;
  if(back==="plain"){g.fillRect(0,0,w,h);return}
  g.fillStyle="#0b1a27";g.fillRect(0,0,w,h);
  g.globalAlpha=opacity;
  const s=cam.s,low=back==="game"?1:0,z=Math.max(low,Math.min(5,Math.floor(Math.log2(256/D/s/500)+.35))),S=500*2**z,px=S*s,n=Math.ceil(96/2**z);
  const X=v=>w/2+(v-cam.x)*s,Y=v=>h/2-(v-cam.y)*s;
  if(back==="game"){g.fillStyle="#345c86";g.fillRect(X(-WORLD),Y(WORLD),2*WORLD*s,2*WORLD*s)}
  g.imageSmoothingEnabled=s<.9;
  const x0=Math.max(0,Math.floor((cam.x-w/s/2+WORLD)/S)),x1=Math.min(n-1,Math.floor((cam.x+w/s/2+WORLD)/S)),y0=Math.max(0,Math.floor((WORLD-cam.y-h/s/2)/S)),y1=Math.min(n-1,Math.floor((WORLD-cam.y+h/s/2)/S));
  for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
    const p=pic(back,z,x,y),L=Math.round(X(x*S-WORLD)*D)/D,T=Math.round(Y(WORLD-y*S)*D)/D,R=Math.round(X((x+1)*S-WORLD)*D)/D,B=Math.round(Y(WORLD-(y+1)*S)*D)/D;
    if(p.ok){g.drawImage(p.img,L,T,R-L,B-T);continue}
    for(let u=z+1;u<=5;u++){ // a coarser tile until the sharp one is here
      const f=2**(u-z),q=pics.get(`${back}/${u}_${Math.floor(x/f)}_${Math.floor(y/f)}`);
      if(q&&q.ok){const e=256/f;g.drawImage(q.img,(x%f)*e,(y%f)*e,e,e,L,T,R-L,B-T);break}
    }
  }
  g.globalAlpha=1;
}
function selection(g,w,h){
  const s=cam.s,X=v=>w/2+(v-cam.x)*s,Y=v=>h/2-(v-cam.y)*s;
  if(picked!==null){
    g.save();g.lineCap=g.lineJoin="round";g.beginPath();
    for(const r of current().rows)if(r[1]==="s"&&r[2]===picked){const q=r[6];g.moveTo(X(q[0]),Y(q[1]));for(let i=2;i<q.length;i+=2)g.lineTo(X(q[i]),Y(q[i+1]))}
    g.strokeStyle="#59dcc2";g.globalAlpha=.65;g.lineWidth=11;g.stroke();g.globalAlpha=1;
    const[a,,b]=segs[picked][11];g.fillStyle="#fff";g.strokeStyle="#081520";g.lineWidth=2;for(const p of[a,b]){g.beginPath();g.arc(X(p[0]),Y(p[1]),4.5,0,7);g.fill();g.stroke()}
    g.restore();
  }
  if(pickedFault){const m=pickedFault[7][pickedFault[7].length>>1];g.strokeStyle="#59dcc2";g.lineWidth=3;g.beginPath();g.arc(X(m[0]),Y(m[1]),18,0,7);g.stroke()}
  if(pickedThing){const q=pickedThing.row;g.strokeStyle="#ff3df2";g.lineWidth=3;g.beginPath();if(q&&q.length>6){for(let i=4;i<12;i+=2)g[i>4?"lineTo":"moveTo"](X(q[i]),Y(q[i+1]));g.closePath()}else{const p=q?pickedThing.at:[pickedThing.place[2],pickedThing.place[3]];g.arc(X(p[0]),Y(p[1]),13,0,7)}g.stroke()}
  if(pickedIcon){g.strokeStyle="#59dcc2";g.lineWidth=3;g.beginPath();g.arc(X(pickedIcon[1]),Y(pickedIcon[2]),16,0,7);g.stroke()}
}
function leftover(g,w,h){
  if(!showUnc||!uncovered)return;
  const s=cam.s;g.lineWidth=2;g.setLineDash([2,3]);
  for(const[c,col]of[["#000000b0",3.4],["#7dffea",1.8]]){g.strokeStyle=c;g.lineWidth=col;g.beginPath();
  for(const u of uncovered){const q=u[3];if(u[2]<8/s)continue;q.forEach((p,i)=>g[i?"lineTo":"moveTo"](w/2+(p[0]-cam.x)*s,h/2-(p[1]-cam.y)*s))}g.stroke()}
  g.setLineDash([]);
}
// unfinished places lie on the open side of the road
const faultShown=(q,v)=>showUnf&&v!=="Intended"&&(!region||(region[0]==="r"?q[6]===region.slice(2):q[1]!==null&&segs[q[1]][7]===region.slice(2)))&&(q[1]===null||on.type[segs[q[1]][1]]);
const mineArea=q=>!region||(region[0]==="r"?q[5]===region.slice(2):q[6]===region.slice(2)),areaShown=(q,v)=>showAreas&&!!on.stat[q[1]]&&mineArea(q)&&(v==="Missing"?q[1]!==0:v!=="Built"||q[1]===0);
let hatch=null,hatchMiss=null;
function stripes(col){const c=document.createElement("canvas");c.width=c.height=8;const k=c.getContext("2d");k.strokeStyle=col;k.lineWidth=2;k.beginPath();k.moveTo(-2,10);k.lineTo(10,-2);k.moveTo(-2,2);k.lineTo(2,-2);k.moveTo(6,10);k.lineTo(10,6);k.stroke();return cx.createPattern(c,"repeat")}
function drawAreas(g,v,w,h){
  const s=cam.s,X=x=>w/2+(x-cam.x)*s,Y=y=>h/2-(y-cam.y)*s;
  if(!hatch){const c=document.createElement("canvas");c.width=c.height=8;const k=c.getContext("2d");k.strokeStyle="#ff9d3c";k.lineWidth=2;k.beginPath();k.moveTo(-2,10);k.lineTo(10,-2);k.moveTo(-2,2);k.lineTo(2,-2);k.moveTo(6,10);k.lineTo(10,6);k.stroke();hatch=g.createPattern(c,"repeat")}
  for(const q of areas)if(areaShown(q,v)){
    const reach=(q[3]/Math.max(4,q[4])+200)*s;if(q[3]*s*s<6||Math.abs(q[7][0]-cam.x)*s>w/2+reach||Math.abs(q[7][1]-cam.y)*s>h/2+reach)continue;
    g.beginPath();for(const l of q[8]){l.forEach((p,i)=>g[i?"lineTo":"moveTo"](X(p[0]),Y(p[1])));g.closePath()}
    const miss=v==="Missing",edge=miss?MISS:"#ff9d3c";if(miss&&!hatchMiss)hatchMiss=stripes(MISS);g.fillStyle=q[1]===0?"#a5672e99":miss?hatchMiss:hatch;g.fill("evenodd");g.lineWidth=q===pickedArea?4:1.2;g.setLineDash(q[1]===0||q===pickedArea?[]:[5,3]);g.strokeStyle=q===pickedArea?"#59dcc2":q[1]===0?"#6b3f17":edge;g.stroke();g.setLineDash([]);
  }
}
// bridges get rails on both sides, tunnels a dashed light cover
function drawWorks(g,v,w,h){
  const s=cam.s;if(s<.05)return;const X=x=>w/2+(x-cam.x)*s,Y=y=>h/2-(y-cam.y)*s;
  for(const q of works){
    const k=q[1]==="bridge"?1:q[1]==="tunnel"?2:7;if(!on.icon[k]||v==="Built"&&q[2]===1||v==="Intended"&&q[6].startsWith("in the game")||region[0]==="r"&&q[5]!==region.slice(2))continue;
    const p=q[9],m=p[p.length>>1],R=(q[4]+q[8]+50)*s;if(Math.abs(m[0]-cam.x)*s>w/2+R||Math.abs(m[1]-cam.y)*s>h/2+R)continue;
    const c=q[2]===0?"#ffffff":"#ffb0b0";g.beginPath();
    if(k===7){g.arc(X(m[0]),Y(m[1]),q[8]*s,0,7);g.lineWidth=2;g.setLineDash(q[2]===0?[]:[7,5]);g.strokeStyle="#081520";g.stroke();g.strokeStyle=c;g.lineWidth=1.2;g.stroke();g.setLineDash([]);continue}
    if(k===2){p.forEach((a,i)=>g[i?"lineTo":"moveTo"](X(a[0]),Y(a[1])));g.setLineDash([3,5]);g.strokeStyle=c;g.lineWidth=3;g.stroke();g.setLineDash([]);continue}
    const o=Math.max(4,9*s);for(const e of[-1,1])p.forEach((a,i)=>{const b=p[Math.max(0,i-1)],d=p[Math.min(p.length-1,i+1)],l=Math.hypot(d[0]-b[0],d[1]-b[1])||1;g[i?"lineTo":"moveTo"](X(a[0])-e*(d[1]-b[1])/l*o,Y(a[1])-e*(d[0]-b[0])/l*o)});
    g.strokeStyle="#081520";g.lineWidth=3.4;g.stroke();g.strokeStyle=c;g.lineWidth=1.7;g.stroke();
  }
}
function drawFaults(g,v,w,h){
  const s=cam.s,X=x=>w/2+(x-cam.x)*s,Y=y=>h/2-(y-cam.y)*s,r=Math.max(3,Math.min(6,2.5+s*6));g.lineCap=g.lineJoin="round";
  for(const q of faults)if(faultShown(q,v)){
    const p=q[7],m=p[p.length>>1];if(Math.abs(m[0]-cam.x)*s>w/2+q[2]*s+20||Math.abs(m[1]-cam.y)*s>h/2+q[2]*s+20)continue;
    if(p.length<2||q[2]*s<8){g.beginPath();g.arc(X(m[0]),Y(m[1]),r,0,7);g.fillStyle="#ff8a00";g.fill();g.strokeStyle="#fff";g.lineWidth=1.4;g.stroke();continue}
    g.beginPath();p.forEach((c,i)=>g[i?"lineTo":"moveTo"](X(c[0]),Y(c[1])));g.strokeStyle="#fff";g.lineWidth=r+2.6;g.stroke();g.strokeStyle="#ff8a00";g.lineWidth=r;g.stroke();
  }
}
// city names stay the same size; where two would touch, the place still to build keeps its name
const names=/*NAMES*/[];let showNames=true;
function drawNames(g,w,h){
  if(!showNames)return;const s=cam.s,size=Math.max(13,Math.min(24,11+s*60)),taken=[];
  g.save();g.font=`700 ${size}px system-ui,sans-serif`;g.textAlign="center";g.textBaseline="middle";g.lineJoin="round";
  for(const n of[...names].sort((a,b)=>a.built-b.built)){
    if(view==="Missing"&&n.built)continue;
    const x=w/2+(n.at[0]-cam.x)*s,y=h/2-(n.at[1]-cam.y)*s,r=g.measureText(n.name).width/2+4,t=size/2+3;
    if(x<-r||x>w+r||y<-t||y>h+t)continue;
    const spot=[0,1,-1,2,-2].map(k=>y+k*t*2).find(v=>!taken.some(q=>Math.abs(q[0]-x)<q[2]+r&&Math.abs(q[1]-v)<t*2));if(spot===undefined)continue;
    taken.push([x,spot,r]);g.strokeStyle="#081520";g.lineWidth=5;g.strokeText(n.name,x,spot);g.fillStyle=n.built?"#ffffff":"#ffd34d";g.fillText(n.name,x,spot);
  }
  g.restore();
}
function goName(n){const b=n.box||[n.at[0]-1200,n.at[1]-1200,n.at[0]+1200,n.at[1]+1200];fit([b[0]-150,b[1]-150,b[2]+150,b[3]+150])}
// line work is drawn once per position and moved as a picture while the map is in motion
const sheets={};let moving=0;
function sheet(v,w,h){
  const o=sheets[v]||=({c:document.createElement("canvas")}),key=[current().key,view,cam.x,cam.y,cam.s,w,h,D,on.type,on.stat,on.icon,showUnf,showAreas,pickedArea&&pickedArea[0],region,thingKey()].join("|");
  if(o.key!==key&&(!o.cam||!moving||o.cost<9||o.size!==w+"_"+h)){
    const t=performance.now();o.c.width=w*D;o.c.height=h*D;const g=o.c.getContext("2d");
    g.setTransform(D,0,0,D,0,0);drawAreas(g,v,w,h);drawThings(g,v,w,h);lines(g,v,w,h);g.setTransform(D,0,0,D,0,0);drawWorks(g,v,w,h);drawFaults(g,v,w,h);drawIcons(g,v,w,h);drawPlaces(g,v,w,h);
    o.key=key;o.cam={...cam};o.size=w+"_"+h;o.cost=performance.now()-t;stats.render=o.cost;
  }
  return o;
}
function pane(v,x,w,clip){
  cx.save();cx.setTransform(D,0,0,D,D*x,0);cx.beginPath();cx.rect(clip[0]-x,0,clip[1]-clip[0],H);cx.clip();
  backdrop(cx,w,H);
  if(v==="New map"){drawThings(cx,v,w,H);drawPlan(cx,w,H);drawPlaces(cx,v,w,H);selection(cx,w,H);cx.restore();return}
  if(v==="Missing"){drawAreas(cx,v,w,H);drawThings(cx,v,w,H);drawMissing(cx,w,H);drawPlaces(cx,v,w,H);selection(cx,w,H);drawNames(cx,w,H);cx.restore();return}
  const o=sheet(v,w,H),f=cam.s/o.cam.s;
  cx.globalAlpha=1;cx.imageSmoothingEnabled=true;
  cx.drawImage(o.c,w/2-w/2*f+(o.cam.x-cam.x)*cam.s,H/2-H/2*f-(o.cam.y-cam.y)*cam.s,w*f,H*f);
  leftover(cx,w,H);selection(cx,w,H);drawNames(cx,w,H);cx.restore();
}
let queued=false,settle=0;
function kick(){if(!queued){queued=true;requestAnimationFrame(frame)}}
function dirty(){kick()}
function motion(){moving=1;clearTimeout(settle);settle=setTimeout(()=>{moving=0;kick()},90);kick()}
function frame(){
  queued=false;if(!meta||!W)return;const t=performance.now();
  if(view==="Swipe"){const m=W*split;pane("Intended",0,W,[0,m]);pane("Built",0,W,[m,W])}
  else if(view==="Side by side"){const m=W/2;pane("Intended",0,m,[0,m]);pane("Built",m,m,[m,W]);cx.setTransform(D,0,0,D,0,0);cx.fillStyle="#fff";cx.fillRect(m-1,0,2,H)}
  else pane(view,0,W,[0,W]);
  stats.frame=performance.now()-t;
}
function size(){const r=cv.getBoundingClientRect();W=r.width;H=r.height;D=Math.min(2,window.devicePixelRatio||1);cv.width=W*D;cv.height=H*D;$("split").style.left=split*100+"%";kick()}
new ResizeObserver(size).observe(cv);

// ---- moving about
const half=()=>view==="Side by side"?W/2:W;
function at(px,py){const w=half();if(view==="Side by side"&&px>w)px-=w;return[cam.x+(px-w/2)/cam.s,cam.y-(py-H/2)/cam.s]}
function zoom(f,px=half()/2,py=H/2){const[a,b]=at(px,py);cam.s=Math.max(.012,Math.min(3,cam.s*f));const[c,d]=at(px,py);cam.x+=a-c;cam.y+=b-d;motion();readout(px,py)}
function fit(b){cam.x=(b[0]+b[2])/2;cam.y=(b[1]+b[3])/2;cam.s=Math.max(.012,Math.min(1.2,.88*Math.min(half()/Math.max(60,b[2]-b[0]),H/Math.max(60,b[3]-b[1]))));kick();readout()}
const whole=()=>fit([-5400,-11400,18700,15700]);
function readout(px,py){const p=px===undefined?[cam.x,cam.y]:at(px,py);$("bar").textContent=`${p[0].toFixed(0)}, ${p[1].toFixed(0)}  |  ${(1/cam.s).toFixed(cam.s>.5?1:0)} units per pixel`+(lod()===2?"  |  short lines hidden, zoom in":"")}
let drag=null;
cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);drag={x:e.offsetX,y:e.offsetY,moved:0}};
cv.onpointermove=e=>{if(drag){const dx=e.offsetX-drag.x,dy=e.offsetY-drag.y;drag.moved+=Math.abs(dx)+Math.abs(dy);if(drag.moved>4){cv.classList.add("drag");cam.x-=dx/cam.s;cam.y+=dy/cam.s;drag.x=e.offsetX;drag.y=e.offsetY;motion()}}readout(e.offsetX,e.offsetY)};
cv.onpointerup=e=>{if(drag&&drag.moved<=4)click(e.offsetX,e.offsetY);drag=null;cv.classList.remove("drag")};
cv.onpointercancel=()=>{drag=null;cv.classList.remove("drag")};
cv.addEventListener("wheel",e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0016),e.offsetX,e.offsetY)},{passive:false});
$("zi").onclick=()=>zoom(1.6);$("zo").onclick=()=>zoom(1/1.6);$("za").onclick=whole;
const sp=$("split");sp.onpointerdown=e=>sp.setPointerCapture(e.pointerId);
sp.onpointermove=e=>{if(sp.hasPointerCapture(e.pointerId)){split=Math.max(.02,Math.min(.98,(e.clientX-cv.getBoundingClientRect().left)/W));sp.style.left=split*100+"%";kick()}};

// ---- picking
function viewAt(px){return view==="Swipe"?px<W*split?"Intended":"Built":view==="Side by side"?px<W/2?"Intended":"Built":view}
function click(px,py){
  const[x,y]=at(px,py),v=viewAt(px),r=9/cam.s;let best=null,d0=r;
  pickedThing=null;const spot=placeAt(x,y,v,r);if(spot){thingInfo(spot);return}
  if(v==="New map"||v==="Missing"){if(!planClick(x,y,r)){const t=thingAt(x,y,v,r);if(t)thingInfo(t);else planArea(x,y)}return}
  for(const q of icons)if(iconShown(q,v)){const d=Math.hypot(q[1]-x,q[2]-y);if(d<d0){d0=d;best=q}}
  if(best){pickedIcon=best;picked=pickedFault=pickedArea=null;iconInfo(best);return}
  let near=null,d2=r;
  for(const q of faults)if(faultShown(q,v))for(const p of q[7]){const d=Math.hypot(p[0]-x,p[1]-y);if(d<Math.max(d2,near?0:Math.min(14,r*2))){d2=d;near=q}}
  if(near){faultInfo(near);return}
  const thing=thingAt(x,y,v,r);if(thing){thingInfo(thing);return}
  let hit=null,d1=r;
  for(const q of current().rows)if(shown(q,v)){const p=q[6];for(let i=2;i<p.length;i+=2){
    const ax=p[i-2],ay=p[i-1],bx=p[i],by=p[i+1],l=(bx-ax)**2+(by-ay)**2,t=l?Math.max(0,Math.min(1,((x-ax)*(bx-ax)+(y-ay)*(by-ay))/l)):0,d=Math.hypot(ax+t*(bx-ax)-x,ay+t*(by-ay)-y);if(d<d1){d1=d;hit=q}}}
  pickedIcon=pickedFault=pickedArea=null;
  if(!hit){const inside=q=>{let c=false;for(const l of q[8])for(let i=0,j=l.length-1;i<l.length;j=i++){const[a,b]=l[i],[d,e]=l[j];if((b>y)!==(e>y)&&x<(d-a)*(y-b)/(e-b)+a)c=!c}return c};const a=areas.find(q=>areaShown(q,v)&&inside(q));if(a){areaInfo(a);return}}
  if(hit&&hit[2]>=0)pick(hit[2]);else{picked=null;$("info").hidden=true;if(hit){$("info").hidden=false;$("side").hidden=false;$("info").innerHTML="<p class=note>A built line along a map line that no segment covers.</p>"}kick()}
}
const esc=t=>String(t).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const km=v=>(v/1000).toFixed(v<9950?2:1)+" km",pt=(p,z)=>p[0]+", "+p[1]+(z===null||z===undefined?"":", "+z);
function openInfo(html,copy){
  $("side").hidden=false;$("info").hidden=false;
  $("info").innerHTML=html+'<p class="row"><button id="copy">Copy coordinates</button><button id="close">Close</button></p>';$("side").scrollTop=0;
  $("copy").onclick=async()=>{let done=true;try{await navigator.clipboard.writeText(copy)}catch{const t=document.createElement("textarea");t.value=copy;document.body.append(t);t.select();done=document.execCommand("copy");t.remove()}$("copy").textContent=done?"Copied":"Copy failed";setTimeout(()=>{if($("copy"))$("copy").textContent="Copy coordinates"},1400)};
  $("close").onclick=()=>{picked=pickedIcon=pickedFault=pickedArea=pickedThing=null;$("info").hidden=true;$("side").hidden=$("sum").getAttribute("aria-pressed")!=="true";kick()};
  for(const a of $("info").querySelectorAll("a.seg"))a.onclick=()=>goId(a.textContent);
  kick();
}
function pick(n){
  picked=n;pickedFault=pickedArea=null;const s=segs[n],[a,m,b]=s[11],l=side=>side.length?side.map(i=>`<a class="seg" tabindex="0">${i}</a>`).join(""):s[2]===3?"not matched to the map":"nothing";
  const coords=`start ${pt(a,s[12][0])}\nmiddle ${pt(m,s[12][1])}\nend ${pt(b,s[12][2])}`;
  openInfo(`<p class="id">${s[0]}</p><dl><dt>Type</dt><dd>${meta.types[s[1]]}${s[9]?" (tunnel)":""}</dd><dt>Status</dt><dd>${meta.statuses[s[2]]}</dd><dt>Length</dt><dd>${s[3]} units${s[2]===2?`, ${s[4]} built`:""}</dd>
<dt>Start joins</dt><dd>${l(s[10][0])}</dd><dt>End joins</dt><dd>${l(s[10][1])}</dd><dt>Confidence</dt><dd>${Math.round(s[5]*100)}%</dd><dt>Region</dt><dd>${esc(s[6])}${s[7]?"; terrain area "+esc(meta.areas[s[7]]):""}</dd>
<dt>Start</dt><dd>${pt(a,s[12][0])}</dd><dt>Middle</dt><dd>${pt(m,s[12][1])}</dd><dt>End</dt><dd>${pt(b,s[12][2])}</dd>${s[13].length?`<dt>Notes</dt><dd>${s[13].map(esc).join("<br>")}</dd>`:""}</dl>`,s[0]+"\n"+coords);
}
const link=i=>`<a class="seg" tabindex="0">${i}</a>`,STATE=q=>q[2]===2&&q[1]==="bridge"?"partial or unfinished":meta.statuses[q[2]];
function workInfo(q){
  const p=q[9],m=p[p.length>>1];
  openInfo(`<p class="id">${q[0]}</p><dl><dt>Structure</dt><dd>${q[1]}</dd><dt>Carries</dt><dd>${meta.types[q[3]]}</dd><dt>Status</dt><dd>${STATE(q)}</dd><dt>Length</dt><dd>${q[4]} units${q[1]==="interchange"?" of road in all":""}</dd><dt>Details</dt><dd>${esc(q[6]||"none")}</dd><dt>Lines</dt><dd>${q[7].slice(0,40).map(n=>link(segs[n][0])).join("")||"none"}</dd><dt>Region</dt><dd>${esc(q[5])}</dd><dt>Start</dt><dd>${pt(p[0])}</dd><dt>Middle</dt><dd>${pt(m)}</dd><dt>End</dt><dd>${pt(p[p.length-1])}</dd></dl>`,`${q[0]}\nstart ${pt(p[0])}\nmiddle ${pt(m)}\nend ${pt(p[p.length-1])}`);
}
function areaInfo(q){
  pickedArea=q;picked=pickedIcon=pickedFault=null;
  openInfo(`<p class="id">${q[0]}</p><dl><dt>Type</dt><dd>off-road area (${q[2]})</dd><dt>Status</dt><dd>${meta.statuses[q[1]]}</dd><dt>Size</dt><dd>${q[3].toLocaleString("en")} square units, about ${q[4]} wide</dd><dt>Region</dt><dd>${esc(q[5])}</dd><dt>Position</dt><dd>${pt(q[7])}</dd>${q[9].length?`<dt>Notes</dt><dd>${q[9].map(esc).join("<br>")}</dd>`:""}</dl>`,q[0]+"\n"+pt(q[7]));
}
function around(ps,pad){const xs=ps.map(p=>p[0]),ys=ps.map(p=>p[1]);fit([Math.min(...xs)-pad,Math.min(...ys)-pad,Math.max(...xs)+pad,Math.max(...ys)+pad])}
function goWork(q){around(q[9],150+q[8]);picked=pickedFault=pickedArea=null;pickedIcon=icons.find(i=>i[4]===q[0])||null;workInfo(q)}
function goArea(q){around(q[8].flat(),120);areaInfo(q)}
function goId(i){if(ids.has(i))return go(ids.get(i));const w=works.find(q=>q[0]===i);if(w)return goWork(w);const a=areas.find(q=>q[0]===i);if(a)goArea(a)}
function iconInfo(q){const w=works.find(a=>a[0]===q[4]);if(w){workInfo(w);return}openInfo(`<p class="id">${ICONS[q[0]]}</p><dl><dt>Status</dt><dd>${q[3]?"built":"missing"}</dd><dt>Details</dt><dd>${esc(q[4]).replace(/[A-Z]{2}-[0-9A-Z]{5}/g,i=>ids.has(i)?`<a class="seg" tabindex="0">${i}</a>`:i)}</dd><dt>Region</dt><dd>${esc(q[5])}</dd><dt>Position</dt><dd>${q[1]}, ${q[2]}</dd></dl>`,q[1]+", "+q[2])}
function faultInfo(q){
  pickedFault=q;picked=pickedIcon=pickedArea=null;const p=q[7],m=p[p.length>>1];
  openInfo(`<p class="id">${q[0]}</p><dl><dt>Road</dt><dd>${q[1]===null?"unknown":`<a class="seg" tabindex="0">${segs[q[1]][0]}</a>`+meta.types[segs[q[1]][1]]}</dd>${q[2]?`<dt>Length</dt><dd>${q[2]} units</dd>`:""}<dt>Measured</dt><dd>${esc(q[4])}</dd><dt>Collision</dt><dd>${q[3]===null?"not checked":q[3]?"also open":"solid, only the drawing is open"}</dd><dt>Region</dt><dd>${esc(q[6])}</dd><dt>Start</dt><dd>${pt(p[0])}</dd><dt>Middle</dt><dd>${pt(m,q[5])}</dd><dt>End</dt><dd>${pt(p[p.length-1])}</dd></dl>`,`${q[0]}\nstart ${pt(p[0])}\nmiddle ${pt(m,q[5])}\nend ${pt(p[p.length-1])}`);
}
function goFault(q){const xs=q[7].map(p=>p[0]),ys=q[7].map(p=>p[1]);fit([Math.min(...xs)-130,Math.min(...ys)-130,Math.max(...xs)+130,Math.max(...ys)+130]);faultInfo(q)}
function go(n){const p=segs[n][11],xs=p.map(q=>q[0]),ys=p.map(q=>q[1]),m=Math.max(120,segs[n][3]*.35);fit([Math.min(...xs)-m,Math.min(...ys)-m,Math.max(...xs)+m,Math.max(...ys)+m]);pickedIcon=null;pick(n)}
$("find").oninput=e=>{
  const q=e.target.value.trim().toLowerCase(),h=$("hits");h.textContent="";if(!q)return;
  const add=(t,f)=>{const b=document.createElement("button");b.textContent=t;b.onclick=f;h.append(b)};
  for(const n of names)if(n.name.toLowerCase().includes(q))add(n.name+(n.built?"":", still to build"),()=>goName(n));
  const reg=[...$("region").options].filter(o=>o.value&&o.textContent.toLowerCase().includes(q)).slice(0,6);
  for(const o of reg)add(o.textContent,()=>setRegion(o.value));
  let c=0;for(const[id,n]of ids)if(id.toLowerCase().includes(q)&&c++<8)add(`${id}  ${meta.types[segs[n][1]]}, ${meta.statuses[segs[n][2]]}`,()=>go(n));
  for(const w of works)if(w[0].toLowerCase().includes(q)&&c++<8)add(`${w[0]}  ${w[1]}, ${STATE(w)}`,()=>goWork(w));
  for(const a of areas)if(a[0].toLowerCase().includes(q)&&c++<8)add(`${a[0]}  ${a[2]}, ${meta.statuses[a[1]]}`,()=>goArea(a));
  if(things){let k=0;for(const p of things.places)if(p[4].toLowerCase().includes(q)&&k++<8)add(`${p[4]}, ${things.areas[p[1]]}${p[0]===2?", missing":""}`,()=>{fit([p[2]-250,p[3]-250,p[2]+250,p[3]+250]);thingInfo({place:p})});
    k=0;if(q.length>3)for(const p of things.rows)if(things.names[p[3]].includes(q)&&k++<8)add(`${things.names[p[3]]}, ${things.areas[p[2]]}${p[1]===2?", missing":""}`,()=>{fit([p[4]-150,p[5]-150,p[4]+150,p[5]+150]);thingInfo({row:p,at:[(p[4]+p[8])/2,(p[5]+p[9])/2]})})}
  if(!h.children.length)h.textContent="Nothing found";
};
$("find").onkeydown=e=>{if(e.key==="Enter")$("hits").querySelector("button")?.click()};

// ---- switches
function choice(el,items,get,set){el.textContent="";for(const[k,t]of items){const b=document.createElement("button");b.textContent=t;b.dataset.k=k;b.onclick=()=>{set(k);for(const c of el.children)c.setAttribute("aria-pressed",c.dataset.k===get());kick()};b.setAttribute("aria-pressed",k===get());el.append(b)}}
function setView(v){
  if(v==="New map"&&view!==v){backWas=back;back="plan";loadPlan()}else if(v!=="New map"&&back==="plan")back=backWas;
  for(const c of $("backs").children)c.setAttribute("aria-pressed",c.dataset.k===back);
  if(v==="Missing"&&!prop&&meta)loadPlan();
  const plan=v==="New map",miss=v==="Missing";$("planbox").hidden=!plan;$("missnote").hidden=!miss;for(const i of ["types","stats","marks"])$(i).hidden=$(i).previousElementSibling.hidden=plan||miss&&i!=="types";$("ars").parentElement.hidden=plan;$("thstate").hidden=miss;for(const i of ["unf","unc"])$(i).parentElement.hidden=miss;$("unf").parentElement.previousElementSibling.hidden=miss;
  view=v;$("info").hidden=true;if(meta)table();counts();sp.hidden=v!=="Swipe";sp.style.left=split*100+"%";$("capL").hidden=$("capR").hidden=v!=="Swipe"&&v!=="Side by side";$("capR").style.right="12px"}
function sample(kind,i){
  const c=document.createElement("canvas");c.width=52*2;c.height=18*2;c.style.cssText="width:52px;height:18px;background:#8fa3a8;border-radius:3px";const g=c.getContext("2d");g.scale(2,2);
  if(kind==="icon"){mark(g,i,15,9,6.5,1);mark(g,i,37,9,6.5,0)}
  else{const p=new Path2D;p.moveTo(3,9);p.lineTo(49,9);if(kind==="type")style(g,p,i,0,1,WIDE[i]);else style(g,p,1,i,1,3)}
  return c;
}
function switches(el,kind,names,count){
  el.textContent="";names.forEach((t,i)=>{const l=document.createElement("label"),b=document.createElement("input"),s=document.createElement("span"),n=document.createElement("small");l.className="sw";b.type="checkbox";b.checked=!!on[kind][i];b.dataset.kind=kind;b.dataset.i=i;b.onchange=()=>{on[kind][i]=+b.checked;kick()};s.textContent=t[0].toUpperCase()+t.slice(1);n.textContent=count(i);l.append(b,sample(kind,i),s,n);el.append(l)});
}
function setRegion(v){region=v;pickedThing=null;$("region").value=v;picked=pickedIcon=pickedArea=null;$("info").hidden=true;if(v)fit(meta.boxes[v.slice(2)]);else whole();table();kick()}
$("region").onchange=e=>setRegion(e.target.value);
$("op").oninput=e=>{opacity=e.target.value/100;$("opv").textContent=e.target.value+"%";kick()};
$("nam").onchange=e=>{showNames=e.target.checked;kick()};
$("ars").onchange=e=>{showAreas=e.target.checked;kick()};
$("unf").onchange=e=>{showUnf=e.target.checked;kick()};
$("unc").onchange=async e=>{showUnc=e.target.checked;if(showUnc&&!uncovered)uncovered=await get("/uncovered.json");kick()};
$("sum").onclick=()=>{const v=$("sum").getAttribute("aria-pressed")!=="true";$("sum").setAttribute("aria-pressed",v);$("table").hidden=!v;$("side").hidden=!v&&$("info").hidden};

// ---- buildings, objects and special places: what stands (original or ours) and what the plans still lack
let things=null,thingCells=new Map,thingPaths={},pickedThing=null;
const HUE=["#ffe2a0","#b9f04a","#7cc8ff","#cfa8ff","#a9b4bd","#ffffff","#43b05c","#fff27a","#d9a878","#ffffff"],onT={cat:[1,1,1,1,1,1,1,1,1,1],state:[1,1,1]},SMALL=.16,OURS_EDGE="#00e5ff";
const thingOn=(c,st,area,v)=>!!onT.cat[c]&&(v==="Missing"?st===2:!!onT.state[st]&&(v!=="Built"||st<2))&&(!region||region[0]==="r"&&things.areas[area]===region.slice(2));
async function loadThings(){
  try{things=await get("/things.json")}catch{things=null;$("thst").textContent="No building data yet. Press Refresh.";return}
  thingCells=new Map;thingPaths={};pickedThing=null;const sum=things.cats.map(()=>[0,0,0]);for(const r of things.count)for(let i=0;i<3;i++)sum[r[1]][i]+=r[2+i];
  const line=(el,text,count,draw,get,set)=>{const l=document.createElement("label"),b=document.createElement("input"),c=document.createElement("canvas"),s=document.createElement("span"),n=document.createElement("small");l.className="sw";b.type="checkbox";b.checked=!!get();b.onchange=()=>{set(b.checked?1:0);kick()};
    c.width=68;c.height=24;c.style.cssText="width:34px;height:12px;background:#5d7f78;border-radius:3px";draw(c.getContext("2d"));s.textContent=text;n.textContent=count.toLocaleString("en");l.append(b,c,s,n);el.append(l)};
  const rect=(g,st,hue)=>{g.beginPath();g.rect(20,4,28,16);paint(g,st,hue,2)};
  $("thcat").textContent=$("thstate").textContent="";
  things.states.forEach((t,i)=>line($("thstate"),t,sum.reduce((a,r)=>a+r[i],0),g=>rect(g,i,HUE[0]),()=>onT.state[i],v=>onT.state[i]=v));
  things.cats.forEach((t,i)=>line($("thcat"),t,sum[i][0]+sum[i][1]+sum[i][2],g=>{if(i<things.buildings)rect(g,0,HUE[i]);else{g.beginPath();g.arc(34,12,i===things.cats.length-1?9:6,0,7);paint(g,0,HUE[i],2)}},()=>onT.cat[i],v=>onT.cat[i]=v));
  $("thst").textContent="Filled: stands in the game (bright edge: built by us). Pale, dashed: planned, still missing. Plants and small objects show when you zoom in.";
}
function paint(g,st,hue,u){ // one shape, already a path; u: one screen pixel
  g.lineJoin="round";if(st===2){g.fillStyle=hue+"66";g.fill();g.setLineDash([]);g.strokeStyle="#081520c0";g.lineWidth=2.8*u;g.stroke();g.setLineDash([4*u,2.5*u]);g.strokeStyle=hue;g.lineWidth=1.5*u;g.stroke();g.setLineDash([]);return}
  g.fillStyle=hue;g.fill();g.setLineDash([]);if(st===1){g.strokeStyle="#081520";g.lineWidth=2.6*u;g.stroke()}g.strokeStyle=st===1?OURS_EDGE:"#081520b0";g.lineWidth=(st===1?1.5:.9)*u;g.stroke();
}
function thingRows(){ // small objects in view
  if(!things||cam.s<SMALL)return[];const S=things.cell,[a,b,c,d]=box(20/cam.s),out=[];
  for(let i=Math.floor(a/S);i<=Math.floor(c/S);i++)for(let j=Math.floor(b/S);j<=Math.floor(d/S);j++){
    const k=i+"_"+j;let e=thingCells.get(k);
    if(!e){e={rows:null};thingCells.set(k,e);const mine=thingCells;get("/things/"+k+".json").then(r=>{e.rows=r;e.at=1;thingStamp++;if(mine===thingCells)kick()}).catch(()=>mine.delete(k))}
    if(e.rows)out.push(e.rows);
  }
  if(thingCells.size>150)for(const k of[...thingCells.keys()].slice(0,50))thingCells.delete(k);
  return out;
}
let thingStamp=0;
const thingKey=()=>[things?1:0,onT.cat,onT.state,cam.s<SMALL?0:thingStamp].join("|");
function drawThings(g,v,w,h){
  if(!things)return;const s=cam.s,X=x=>w/2+(x-cam.x)*s,Y=y=>h/2-(y-cam.y)*s,key=[v==="Built"?1:v==="Missing"?2:0,onT.cat,onT.state,region].join("|"),n=things.buildings;
  if(!thingPaths[key]){
    if(Object.keys(thingPaths).length>6)thingPaths={};const m=thingPaths[key]={};
    for(const r of things.rows)if(thingOn(r[0],r[1],r[2],v)){const p=m[r[1]+"_"+r[0]]||=new Path2D;p.moveTo(r[4],r[5]);p.lineTo(r[6],r[7]);p.lineTo(r[8],r[9]);p.lineTo(r[10],r[11]);p.closePath()}
  }
  g.save();g.translate(w/2-cam.x*s,h/2+cam.y*s);g.scale(s,-s);g.lineJoin="round";const m=thingPaths[key],far=s<.07,u=1/s;
  for(const st of[2,0,1])for(let c=0;c<n;c++){
    const p=m[st+"_"+c];if(!p)continue;const hue=v==="Missing"?MISS:HUE[c];
    if(far){g.fillStyle=g.strokeStyle=hue;g.lineWidth=(st===1?1.4:.9)*u;if(st===2){g.globalAlpha=.75;g.stroke(p);g.globalAlpha=1}else{g.fill(p);g.stroke(p)}continue}
    if(st===2){g.fillStyle=hue+"66";g.fill(p);g.strokeStyle="#081520c0";g.lineWidth=2.8*u;g.stroke(p);g.setLineDash([4*u,2.5*u]);g.strokeStyle=hue;g.lineWidth=1.5*u;g.stroke(p);g.setLineDash([]);continue}
    g.fillStyle=HUE[c];g.fill(p);if(st===1){g.strokeStyle="#081520";g.lineWidth=2.6*u;g.stroke(p)}g.strokeStyle=st===1?OURS_EDGE:"#081520b0";g.lineWidth=(st===1?1.5:.9)*u;g.stroke(p);
  }
  g.restore();
  const R=Math.max(1.6,Math.min(5,1+s*4));
  for(const rows of thingRows())for(const r of rows)if(thingOn(r[0],r[1],r[2],v)){
    const x=X(r[4]),y=Y(r[5]);if(x<-9||y<-9||x>w+9||y>h+9)continue;
    g.beginPath();if(r[0]===n)g.arc(x,y,R,0,7);else g.rect(x-R*.75,y-R*.75,R*1.5,R*1.5);
    if(r[1]===2){g.strokeStyle="#081520";g.lineWidth=2.4;g.stroke();g.strokeStyle=v==="Missing"?MISS:HUE[r[0]];g.lineWidth=1.2;g.stroke()}else{g.fillStyle=HUE[r[0]];g.fill();g.strokeStyle=r[1]===1?OURS_EDGE:"#081520";g.lineWidth=r[1]===1?1.1:.7;g.stroke()}
  }
}
function drawPlaces(g,v,w,h){ // special places and wishes, above the roads, with their names when near
  if(!things)return;const s=cam.s,c=things.cats.length-1,r=Math.max(3.5,Math.min(8,3+s*28)),taken=[];
  g.save();g.font="600 12px system-ui,sans-serif";g.textBaseline="middle";
  for(const q of things.places)if(thingOn(c,q[0],q[1],v)){
    const x=w/2+(q[2]-cam.x)*s,y=h/2-(q[3]-cam.y)*s;if(x<-150||y<-20||x>w+20||y>h+20)continue;
    if(q[6].length&&s>.05){g.setLineDash(q[0]===2?[7,5]:[]);g.strokeStyle="#081520";g.lineWidth=3;g.strokeRect(x-q[6][0]*s,y-q[6][1]*s,2*q[6][0]*s,2*q[6][1]*s);g.strokeStyle="#fff";g.lineWidth=1.3;g.strokeRect(x-q[6][0]*s,y-q[6][1]*s,2*q[6][0]*s,2*q[6][1]*s);g.setLineDash([])}
    g.beginPath();g.arc(x,y,r,0,7);g.fillStyle=q[0]===2?"#081520b0":"#ffffff";g.fill();g.strokeStyle="#081520";g.lineWidth=3;g.stroke();g.strokeStyle=q[0]===2?v==="Missing"?MISS:"#ffffff":"#081520";g.lineWidth=1.5;g.stroke();
    if(s>.06){const t=q[4]+(q[0]===2?" (missing)":""),wide=g.measureText(t).width;if(taken.some(a=>Math.abs(a[1]-y)<14&&x<a[0]+a[2]+16&&a[0]<x+wide+16))continue;taken.push([x,y,wide]);g.lineJoin="round";g.strokeStyle="#081520";g.lineWidth=4;g.strokeText(t,x+r+4,y);g.fillStyle=q[0]===2?v==="Missing"?"#ffb3ee":"#ffd34d":"#fff";g.fillText(t,x+r+4,y)}
  }
  g.restore();
}
function placeAt(x,y,v,r){
  if(!things)return null;const c=things.cats.length-1;let best=null,d=Math.max(r,9/cam.s);
  for(const q of things.places)if(thingOn(c,q[0],q[1],v)){const e=Math.hypot(q[2]-x,q[3]-y);if(e<d){d=e;best=q}}
  return best&&{place:best};
}
function thingAt(x,y,v,r){
  if(!things)return null;let best=null,d=Math.min(r,7/cam.s);
  for(const rows of thingRows())for(const q of rows)if(thingOn(q[0],q[1],q[2],v)){const e=Math.hypot(q[4]-x,q[5]-y);if(e<d){d=e;best=q}}
  if(best)return{row:best,at:[best[4],best[5]]};
  for(let i=things.rows.length-1;i>=0;i--){const q=things.rows[i];if(Math.abs(q[4]-x)>400||Math.abs(q[5]-y)>400||!thingOn(q[0],q[1],q[2],v))continue;
    let c=false;for(let a=4,b=10;a<12;b=a,a+=2)if((q[a+1]>y)!==(q[b+1]>y)&&x<(q[b]-q[a])*(y-q[a+1])/(q[b+1]-q[a+1])+q[a])c=!c;
    if(c)return{row:q,at:[(q[4]+q[8])/2,(q[5]+q[9])/2]}}
  return null;
}
function thingInfo(t){
  pickedThing=t;picked=pickedIcon=pickedFault=pickedArea=null;
  if(t.place){const q=t.place;openInfo(`<p class="id" style="font-family:inherit">${esc(q[4])}</p><dl><dt>Status</dt><dd>${q[0]===2?"missing":"stands in the game"}</dd>${q[5]?`<dt>Details</dt><dd>${esc(q[5])}</dd>`:""}<dt>Region</dt><dd>${esc(things.areas[q[1]])}</dd><dt>Position</dt><dd>${q[2]}, ${q[3]}</dd></dl>`,`${q[4]} ${q[2]}, ${q[3]}`);return}
  const q=t.row,name=things.names[q[3]],m=things.models[q[3]],p=t.at.map(v=>v.toFixed(0)).join(", ");
  openInfo(`<p class="id">${esc(name)}</p>${m?`<img src="/models/${m}.png" alt="" width="168" height="126" style="border-radius:5px;background:#1a3144" onerror="this.remove()">`:""}<dl><dt>Kind</dt><dd>${esc(things.cats[q[0]])}</dd><dt>Status</dt><dd>${["stands, from the original game","stands, built by us","missing, planned"][q[1]]}</dd><dt>Region</dt><dd>${esc(things.areas[q[2]])}</dd><dt>Position</dt><dd>${p}</dd></dl>`,`${name} ${p}`);
}
function thingTable(){
  if(!things)return"";const mine=region&&region[0]==="r"?things.areas.indexOf(region.slice(2)):-1;if(region&&region[0]!=="r")return"";
  const n=things.buildings,by=things.cats.map(()=>[0,0,0]),area=new Map;
  for(const r of things.count){if(!region||r[0]===mine)for(let i=0;i<3;i++)by[r[1]][i]+=r[2+i];if(r[1]<n){const a=area.get(r[0])||[0,0,0];for(let i=0;i<3;i++)a[i]+=r[2+i];area.set(r[0],a)}}
  const num=v=>v.toLocaleString("en"),head="<tr><th></th><th>Original</th><th>By us</th><th>Missing</th></tr>",row=(t,r,k)=>`<tr${k?` class="go" data-r="${esc(k)}" tabindex="0"`:""}><td>${esc(t)}</td>${r.map(v=>`<td>${num(v)}</td>`).join("")}</tr>`;
  let h=`<h2>Buildings and objects, ${esc(region?region.slice(2):"Whole map")}</h2><table>${head}${things.cats.map((t,i)=>row(t,by[i])).join("")}</table>`;
  h+=`<h2>Buildings by region</h2><table>${head}${[...area].sort((a,b)=>b[1][2]-a[1][2]||b[1][0]-a[1][0]).map(([a,r])=>row(things.areas[a],r,meta.regions.includes(things.areas[a])?"r:"+things.areas[a]:"")).join("")}</table><p class="note">Missing is what the plans of the regions still to build hold, and what the finished Right city and Southern towns still lack.</p>`;
  return h;
}

// ---- the new map: the plan, kept apart from the pause map and from what is built
let prop=null,backWas="map",planPick=null,planPaths={};
const PS=["What stands","Highways to build","Roads, tracks and rails to build","Roads left out","Links between highways","Interchanges","Objects on finished roads","Places and their style"],pon=[1,1,1,1,1,1,1,1];
const PCOL=["#dfe8ee","#e5262b","","#ff5fc8","#ff9d3c","#ffffff","#ff8a00","#ffd34d"];
async function loadPlan(){
  try{prop=await get("/proposal.json");planPaths={}}catch{$("planst").textContent="No plan data yet. Run tools/city-rules/plan_proposal.py.";return}
  const el=$("plansw");el.textContent="";PS.forEach((t,i)=>{const l=document.createElement("label"),b=document.createElement("input"),d=document.createElement("canvas"),s=document.createElement("span"),n=document.createElement("small");
    l.className="sw";b.type="checkbox";b.checked=!!pon[i];b.onchange=()=>{pon[i]=b.checked?1:0;kick()};d.width=68;d.height=24;d.style.cssText="width:34px;height:12px;background:#8fa3a8;border-radius:3px";const g=d.getContext("2d");
    g.lineWidth=i===0?4:7;g.strokeStyle=i===2?COL[4]:PCOL[i];g.setLineDash(i===3?[10,6]:[]);if(i<5){g.beginPath();g.moveTo(4,12);g.lineTo(64,12);g.stroke()}else if(i===7){g.strokeRect(12,4,44,16)}else{g.fillStyle=PCOL[i];g.strokeStyle="#081520";g.lineWidth=3;g.beginPath();g.arc(34,12,8,0,7);g.fill();g.stroke()}
    s.textContent=t;n.textContent=[prop.lines.filter(q=>q[1]===0).length,prop.lines.filter(q=>q[0]<2&&q[1]===1).length,prop.lines.filter(q=>q[0]>1&&q[1]===1).length,prop.lines.filter(q=>q[1]===2).length,prop.lines.filter(q=>q[1]===3).length,prop.crossings.length,prop.hits.length,prop.regions.length][i];l.append(b,d,s,n);el.append(l)});
  $("planst").textContent=(prop.approved?"Approved plan. ":"Proposal, not approved yet. ")+"Written "+new Date(prop.version*1000).toLocaleString()+". Nothing of it is in the game.";table();counts();kick();
}
const toBuild=q=>(q[1]===1||q[1]===3)&&!!on.type[q[0]]&&(!region||ids.has(q[2])&&inRegion(ids.get(q[2])));
const planShown=q=>view==="Missing"?toBuild(q):q[1]===0?pon[0]:q[1]===2?pon[3]:q[1]===3?pon[4]:q[0]<2?pon[1]:pon[2];
let missPaths={};
function counts(){ // beside the switches: only what is missing while that view is open
  if(!meta||!prop)return;const miss=view==="Missing",by=[0,0,0,0,0,0,0];for(const q of miss?prop.lines:segs)if(!miss||q[1]===1||q[1]===3)by[miss?q[0]:q[1]]++;
  $("types").querySelectorAll("small").forEach((e,i)=>e.textContent=by[i].toLocaleString("en"));$("arsn").textContent=miss?areas.filter(q=>q[1]!==0).length:areas.length;
  if(things){const sum=things.cats.map(()=>0);for(const r of things.count)sum[r[1]]+=miss?r[4]:r[2]+r[3]+r[4];$("thcat").querySelectorAll("small").forEach((e,i)=>e.textContent=sum[i].toLocaleString("en"))}
  $("thst").hidden=miss;
}
function drawMissing(g,w,h){ // what the plans of the remaining regions still build; roads they leave out are not marked
  if(!prop)return;const s=cam.s,key=[prop.version,meta.version,on.type,region].join("|"),k=thick();
  if(missPaths.key!==key){missPaths={key};for(const q of prop.lines)if(toBuild(q)){const p=missPaths[q[0]]||=new Path2D,c=q[4];p.moveTo(c[0],c[1]);for(let i=2;i<c.length;i+=2)p.lineTo(c[i],c[i+1])}}
  g.save();g.translate(w/2-cam.x*s,h/2+cam.y*s);g.scale(s,-s);g.lineJoin="round";
  for(const t of ORDER){const p=missPaths[t];if(!p)continue;const wide=(t<2?4.6:t===6?2.2:2.8)*k;
    g.setLineDash([]);g.strokeStyle="#081520c0";g.lineWidth=(wide+1.8)/s;g.stroke(p);g.setLineDash(t===6?[5/s,3/s]:[]);g.strokeStyle=MISS;g.lineWidth=wide/s;g.stroke(p)}
  g.restore();g.setLineDash([]);
  if(planPick){g.strokeStyle="#59dcc2";g.lineWidth=9;g.globalAlpha=.6;g.beginPath();for(let i=0;i<planPick.length;i+=2)g[i?"lineTo":"moveTo"](w/2+(planPick[i]-cam.x)*s,h/2-(planPick[i+1]-cam.y)*s);g.stroke();g.globalAlpha=1}
}
function drawPlan(g,w,h){
  if(!prop)return;const s=cam.s,X=x=>w/2+(x-cam.x)*s,Y=y=>h/2-(y-cam.y)*s,far=s<.035;
  if(!planPaths.done){planPaths={done:1};for(const q of prop.lines){const p=planPaths[q[1]+"_"+q[0]]||=new Path2D,c=q[4];p.moveTo(c[0],c[1]);for(let i=2;i<c.length;i+=2)p.lineTo(c[i],c[i+1])}}
  g.save();g.translate(w/2-cam.x*s,h/2+cam.y*s);g.scale(s,-s);g.lineJoin="round";const k=thick();
  const TYPE=[0,1,2,3,4,5,6];
  for(const st of[0,2,1,3])for(const t of[5,4,3,6,2,1,0]){
    const p=planPaths[st+"_"+t];if(!p||!planShown([t,st]))continue;
    const col=st===0?PCOL[0]:st===2?PCOL[3]:st===3?PCOL[4]:COL[TYPE[t]],wide=(st===0?1.1:st===2?1.7:t<2?4.6:st===3?3.4:2.4)*k;
    g.setLineDash([]);if(st!==2&&!(st===0&&far)){g.strokeStyle="#081520a0";g.lineWidth=(wide+1.6)/s;g.stroke(p)}
    g.setLineDash(st===2?[6/s,4/s]:[]);g.strokeStyle=col;g.lineWidth=wide/s;g.stroke(p);
  }
  g.restore();g.setLineDash([]);
  if(planPick){g.strokeStyle="#59dcc2";g.lineWidth=9;g.globalAlpha=.6;g.beginPath();for(let i=0;i<planPick.length;i+=2)g[i?"lineTo":"moveTo"](X(planPick[i]),Y(planPick[i+1]));g.stroke();g.globalAlpha=1}
  if(pon[5])for(const q of prop.crossings){const x=X(q[2]),y=Y(q[3]),r=Math.max(5,60*s);g.beginPath();g.arc(x,y,r,0,7);g.fillStyle="#ffffff40";g.fill();g.lineWidth=3.4;g.strokeStyle="#081520";g.stroke();g.lineWidth=1.8;g.strokeStyle="#fff";g.stroke();if(s>.05){g.beginPath();g.arc(x,y,q[4]/2*s,0,7);g.setLineDash([5,5]);g.strokeStyle=PCOL[3];g.lineWidth=1.6;g.stroke();g.setLineDash([])}}
  if(pon[5])for(const q of prop.repairs){g.beginPath();g.arc(X(q[1]),Y(q[2]),Math.max(7,80*s),0,7);g.strokeStyle="#59dcc2";g.lineWidth=3;g.stroke()}
  if(pon[6])for(const q of prop.hits){const x=X(q[0]),y=Y(q[1]),r=Math.max(3,Math.min(7,3+s*6));g.beginPath();g.moveTo(x,y-r);g.lineTo(x+r,y);g.lineTo(x,y+r);g.lineTo(x-r,y);g.closePath();g.fillStyle=PCOL[6];g.fill();g.strokeStyle="#081520";g.lineWidth=1.4;g.stroke()}
  if(pon[7]){
    const size=Math.max(12,Math.min(22,10+s*60)),taken=[];g.textAlign="center";g.textBaseline="middle";
    for(const r of prop.regions)for(const p of r.places)if(p.box){
      const[a,b,c,d]=p.box,x=X((a+c)/2),y=Y((b+d)/2);if(s>.02){g.setLineDash([8,6]);g.strokeStyle="#081520";g.lineWidth=3.4;g.strokeRect(X(a),Y(d),(c-a)*s,(d-b)*s);g.strokeStyle=PCOL[7];g.lineWidth=1.6;g.strokeRect(X(a),Y(d),(c-a)*s,(d-b)*s);g.setLineDash([])}
      const label=p.name.replace(/ \(south.*\)/,""),t=size*1.9;g.font=`700 ${size}px system-ui,sans-serif`;const wide=g.measureText(label).width/2+30;
      const spot=[0,1,-1,2,-2,3].map(k=>y+k*t).find(v=>!taken.some(q=>Math.abs(q[0]-x)<q[2]+wide&&Math.abs(q[1]-v)<t));if(spot===undefined)continue;taken.push([x,spot,wide]);
      for(const[text,dy,f,col]of[[label,-size*.42,`700 ${size}px system-ui,sans-serif`,PCOL[7]],[p.like,size*.6,`600 ${Math.max(10,size*.66)}px system-ui,sans-serif`,"#ffffff"]]){g.font=f;g.strokeStyle="#081520";g.lineWidth=4.5;g.lineJoin="round";g.strokeText(text,x,spot+dy);g.fillStyle=col;g.fillText(text,x,spot+dy)}
    }
  }
}
function planInfo(r){
  const f=v=>v.toFixed(1),row=(a,b)=>`<dt>${a}</dt><dd>${b}</dd>`,own=r.others_kept;
  openInfo(`<p class="id" style="font-family:inherit">${esc(r.title)}</p><dl>${r.places.map(p=>row(esc(p.name.replace(/ \(south.*\)/,"")),"like "+esc(p.resembles))).join("")}${row("Copies",r.sources.map(q=>`${esc(q[0])} ${q[1]}%`).join(", "))}${row("Effort",r.effort)}${row("Round",r.wave+(prop.waves[r.wave]?": "+esc(prop.waves[r.wave]):""))}${row("Highways",r.km.highway?f(r.km.highway[0])+" km, all kept":"none")}${row("Other roads",`${f(own[0])} of ${f(own[1])} km kept (${Math.round(100*own[0]/Math.max(.1,own[1]))}%)`)}${row("Rails",r.km.rail?f(r.km.rail[0])+" km":"none")}${row("Blocks",`${r.blocks}, with ${r.buildings} buildings and ${r.objects} street objects and plants`)}${row("Changes",r.layout.map(esc).join("<br>")||"none")}</dl>`,r.title);
}
function planClick(x,y,r){
  planPick=null;if(!prop)return false;const near=(l,i)=>l.map(q=>[Math.hypot(q[i]-x,q[i+1]-y),q]).sort((a,b)=>a[0]-b[0])[0];
  const whole_=view!=="Missing";if(whole_&&pon[6]){const h=near(prop.hits,0);if(h&&h[0]<r){openInfo(`<p class="id">${esc(h[1][2])}</p><dl><dt>Finding</dt><dd>${esc(h[1][3])}</dd><dt>Placed by</dt><dd>${h[1][4]?"us":"the original game"}</dd><dt>Position</dt><dd>${h[1][0]}, ${h[1][1]}</dd></dl>`,h[1].join(" "));return true}}
  if(whole_&&pon[5]){const c=near(prop.crossings,2);if(c&&c[0]<Math.max(r*1.4,70)){const q=c[1];openInfo(`<p class="id">${q[0]}</p><dl><dt>Was drawn</dt><dd>a star about ${q[4]} across (pink ring)</dd><dt>Becomes</dt><dd>${esc(q[5])}</dd><dt>Position</dt><dd>${q[2]}, ${q[3]}</dd></dl>`,q.join(" "));return true}
    const e=near(prop.repairs,1);if(e&&e[0]<Math.max(r*1.4,90)){openInfo(`<p class="id" style="font-family:inherit">${esc(e[1][0])}</p><dl><dt>Repair</dt><dd>${esc(e[1][3])}</dd></dl>`,e[1].join(" "));return true}}
  let hit=null,d1=r;for(const q of prop.lines)if(planShown(q)){const p=q[4];for(let i=2;i<p.length;i+=2){const ax=p[i-2],ay=p[i-1],bx=p[i],by=p[i+1],l=(bx-ax)**2+(by-ay)**2,t=l?Math.max(0,Math.min(1,((x-ax)*(bx-ax)+(y-ay)*(by-ay))/l)):0,d=Math.hypot(ax+t*(bx-ax)-x,ay+t*(by-ay)-y);if(d<d1){d1=d;hit=q}}}
  if(hit){planPick=hit[4];openInfo(`<p class="id">${esc(hit[2])}</p><dl><dt>Type</dt><dd>${meta.types[hit[0]]}</dd><dt>Decision</dt><dd>${["stands already","build","leave out","build as a highway link"][hit[1]]}</dd>${hit[3]?`<dt>Why</dt><dd>${esc(hit[3])}</dd>`:""}</dl>`,hit[2]);return true}
  return false;
}
function planArea(x,y){
  if(prop)for(const q of prop.regions)for(const p of q.places)if(p.box&&x>p.box[0]&&x<p.box[2]&&y>p.box[1]&&y<p.box[3]){planInfo(q);return}
  $("info").hidden=true;kick();
}
function planTable(){
  const f=v=>v.toFixed(0),names=["Highways","Ramps","Runways","City roads","Outer roads","Tracks","Rails"];
  let h=`<h2>New map, km to build</h2><table><tr><th></th><th>Build</th><th>Left out</th><th>Kept</th></tr>${prop.kinds.map((k,i)=>[names[i],...prop.total[k]]).filter(r=>r[2]).map(r=>`<tr><td>${r[0]}</td><td>${f(r[1])}</td><td>${f(r[2]-r[1])}</td><td>${Math.round(100*r[1]/r[2])}%</td></tr>`).join("")}</table><p class="note">${Math.round(100*prop.others)}% of the missing roads that are not highways are kept. A highway with two lanes each way counts once.</p>`;
  h+=`<h2>Regions, in building order</h2><table><tr><th>Round and region</th><th>Effort</th><th>Blocks</th></tr>${[...prop.regions].filter(r=>view!=="Missing"||r.effort!=="finished").sort((a,b)=>a.wave-b.wave||b.work-a.work).map(r=>`<tr class="go" data-p="${r.id}" tabindex="0"><td>${r.wave}. ${esc(r.title)}</td><td>${r.effort}</td><td>${r.blocks}</td></tr>`).join("")}</table><p class="note">Regions of one round can be planned and built side by side. Installing is done one at a time.</p>`;
  h+=thingTable();$("table").innerHTML=h;for(const e of $("table").querySelectorAll("tr.go")){e.onclick=()=>{const r=prop.regions.find(q=>q.id===e.dataset.p),b=r.places.filter(p=>p.box).map(p=>p.box);fit(b.length?[Math.min(...b.map(q=>q[0]))-200,Math.min(...b.map(q=>q[1]))-200,Math.max(...b.map(q=>q[2]))+200,Math.max(...b.map(q=>q[3]))+200]:r.box);planInfo(r)};e.onkeydown=k=>{if(k.key==="Enter")e.click()}}
}

// ---- summary
function table(){
  if((view==="New map"||view==="Missing")&&prop){planTable();return}
  const f=v=>(v/1000).toFixed(1),pc=r=>r[2]+r[3]?Math.round(100*r[2]/(r[2]+r[3]))+"%":"-";
  let rows=meta.summary,name="Whole map";
  if(region){name=$("region").selectedOptions[0].textContent;if(region[0]==="r")rows=rows.filter(r=>r[1]===region.slice(2));else rows=null}else rows=rows.filter(r=>!r[1]);
  if(!rows){ // terrain areas are added up here
    const t=[...meta.types,""].map(k=>[k,"",0,0,0,0,0]);
    for(const s of segs)if(s[7]===region.slice(2))for(const r of[t[s[1]],t[meta.types.length]]){const h=s[8]?.5:1;r[6]++;if(s[2]===3)r[4]+=s[3]*h;else if(s[2]===4)r[5]+=s[3]*h;else{r[2]+=s[4]*h;r[3]+=(s[3]-s[4])*h}}
    rows=t;
  }
  const line=(r,t,k)=>`<tr${k?` class="go" data-r="${esc(k)}" tabindex="0"`:""}><td>${esc(t)}</td><td>${f(r[2])}</td><td>${f(r[3])}</td><td>${pc(r)}</td><td>${f(r[4])}</td><td>${f(r[5])}</td></tr>`;
  const head="<tr><th></th><th>Built</th><th>Missing</th><th>Done</th><th>Extra</th><th>Unsure</th></tr>",by=t=>rows.find(r=>r[0]===t);
  let h=thingTable()+`<h2>${esc(name)}, km</h2><table>${head}${[...meta.types,""].map(t=>by(t)?line(by(t),t?t[0].toUpperCase()+t.slice(1):"All"):"").join("")}</table>`;
  h+=`<h2>By region, km</h2><table>${head}${meta.summary.filter(r=>!r[0]&&r[1]).sort((a,b)=>b[3]-a[3]).map(r=>line(r,r[1],"r:"+r[1])).join("")}</table><p class="note">1 km is 1,000 game units. A partial segment counts its built and missing lengths separately. A highway drawn as two lines counts once. Extra and unsure lengths are outside the percentage.</p>`;
  const W=works.filter(q=>region[0]==="r"?q[5]===region.slice(2):!region||q[7].length&&segs[q[7][0]][7]===region.slice(2)),A=areas.filter(mineArea),sq=v=>(v.reduce((a,q)=>a+q[3],0)/1e6).toFixed(2);
  h+=`<h2>Structures, ${esc(name)}</h2><table><tr><th></th><th>Built</th><th>Partial</th><th>Missing</th></tr>${["bridge","tunnel","interchange"].map(k=>`<tr><td>${k[0].toUpperCase()+k.slice(1)}s</td>${[0,2,1].map(z=>`<td>${W.filter(q=>q[1]===k&&q[2]===z).length}</td>`).join("")}</tr>`).join("")}</table>`;
  h+=`<h2>Off-road areas, ${esc(name)}</h2><table><tr><th></th><th>Built</th><th>Missing</th></tr><tr><td>Places</td>${[0,1].map(z=>`<td>${A.filter(q=>q[1]===z).length}</td>`).join("")}</tr><tr><td>Million square units</td>${[0,1].map(z=>`<td>${sq(A.filter(q=>q[1]===z))}</td>`).join("")}</tr></table>`;
  const X=W.filter(q=>q[1]==="interchange");if(X.length)h+=`<h2>Interchanges</h2><table>${X.slice(0,40).map(q=>`<tr class="go" data-w="${q[0]}" tabindex="0"><td>${q[0]}, ${esc(q[5])}</td><td>${meta.statuses[q[2]]}</td></tr>`).join("")}</table>`;
  const mine=faults.map((q,i)=>[q,i]).filter(([q])=>!region||(region[0]==="r"?q[6]===region.slice(2):q[1]!==null&&segs[q[1]][7]===region.slice(2))),kinds=[...new Set(mine.map(([q])=>q[0]))];
  h+=`<h2>Unfinished places, ${esc(name)}</h2>`+(mine.length?`<table><tr><th></th><th>Places</th><th>km</th></tr>${kinds.map(k=>{const v=mine.filter(([q])=>q[0]===k);return`<tr><td>${esc(k[0].toUpperCase()+k.slice(1))}</td><td>${v.length}</td><td>${k==="open end"?"-":f(v.reduce((a,[q])=>a+q[2],0))}</td></tr>`}).join("")}</table><h2>Longest</h2><table>${mine.slice(0,15).map(([q,i])=>`<tr class="go" data-f="${i}" tabindex="0"><td>${esc(q[0])}, ${esc(q[6])}</td><td>${q[2]||"end"}</td></tr>`).join("")}</table>`:'<p class="note">None found.</p>');
  $("table").innerHTML=h;for(const r of $("table").querySelectorAll("tr.go")){r.onclick=()=>r.dataset.w?goId(r.dataset.w):r.dataset.f?goFault(faults[r.dataset.f]):setRegion(r.dataset.r);r.onkeydown=e=>{if(e.key==="Enter")r.click()}}
}

// ---- loading and refreshing
async function load(){
  const m=await get("/meta.json");
  if(m.types.join()!==KNOWN.join()){ // this page is older or newer than the data: never draw one type as another
    if(!sessionStorage.reloaded){sessionStorage.reloaded=1;location.reload();return new Promise(()=>{})}
    throw Error("the page and the data have different road types. Press Refresh, then reload the page")}
  sessionStorage.removeItem("reloaded");
  const[s,i,u,ar,wk]=await Promise.all(["segments","icons","unfinished","areas","structures"].map(f=>get("/"+f+".json")));
  const keep=picked!==null&&segs?segs[picked][0]:null;
  meta=m;segs=s;faults=u;areas=ar;works=wk;pickedFault=pickedArea=null;$("arsn").textContent=ar.length;{const g=$("arsw").getContext("2d");g.fillStyle="#a5672e99";g.fillRect(8,8,40,20);g.strokeStyle="#ff9d3c";g.lineWidth=3;g.setLineDash([8,5]);g.strokeRect(58,8,38,20)}$("unfn").textContent=u.length;icons=i.map(q=>[ICONS.indexOf(q[0]),...q.slice(1)]);ids=new Map(s.map((q,n)=>[q[0],n]));cells=new Map;pics.clear();sets={key:"",rows:[],paths:{}};for(const k in sheets)delete sheets[k];
  await loadThings();if(prop||view==="Missing"||view==="New map")await loadPlan();
  uncovered=showUnc?await get("/uncovered.json"):null;picked=null;pickedIcon=null;
  const n=(k,v)=>s.filter(q=>q[k]===v).length;
  switches($("types"),"type",m.types,i=>n(1,i));switches($("stats"),"stat",m.statuses,i=>n(2,i));switches($("marks"),"icon",ICONS,i=>m.counts[ICONS[i]]||0);
  const r=$("region");r.textContent="";const add=(p,v,t)=>{const o=document.createElement("option");o.value=v;o.textContent=t;p.append(o)},g=t=>{const o=document.createElement("optgroup");o.label=t;r.append(o);return o};
  add(r,"","Whole map");const a=g("Game regions"),b=g("Terrain areas");for(const q of m.regions)add(a,"r:"+q,q);for(const k in m.areas)add(b,"a:"+k,m.areas[k]);
  r.value=region;if(r.value!==region){region="";r.value=""}
  table();counts();$("state").textContent="Data from "+new Date(m.version*1000).toLocaleString();if(keep&&ids.has(keep))pick(ids.get(keep));else $("info").hidden=true;kick();
}
$("thall").onclick=()=>{const v=$("thall").getAttribute("aria-pressed")!=="true";$("thall").setAttribute("aria-pressed",v);$("thall").textContent=v?"Shown":"Hidden";onT.cat.fill(v?1:0);for(const b of $("thcat").querySelectorAll("input"))b.checked=v;kick()};
$("refresh").onclick=async()=>{
  const b=$("refresh");b.disabled=true;
  try{
    let r=await(await fetch("/refresh",{method:"POST"})).json();
    while(r.running){$("state").textContent=r.line+"...";await new Promise(f=>setTimeout(f,700));r=await get("/status")}
    if(r.failed)throw Error(r.line);fail("");await load();
  }catch(e){fail("Refresh failed: "+e.message)}
  b.disabled=false;
};
choice($("views"),VIEWS.map(v=>[v,v]),()=>view,setView);choice($("backs"),Object.entries(BACKS),()=>back,k=>back=k);setView(view);
load().then(()=>{size();whole();const h=location.hash.slice(1).split("/"); // #new-map opens the plan, #built/x/y/scale a view at a place
  const v=VIEWS.find(t=>t.toLowerCase().replaceAll(" ","-")===h[0]);if(v){$("views").querySelector(`[data-k="${v}"]`).click();if(h.length>3){cam={x:+h[1],y:+h[2],s:+h[3]};kick();readout()}}}).catch(e=>fail("Could not load the map data: "+e.message));
</script></body></html>
"""
PAGE = PAGE.replace("/*NAMES*/[]", json.dumps(NAMES))
