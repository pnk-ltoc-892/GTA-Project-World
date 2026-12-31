"""The page of the map viewer: the latest map, its regions, and the owner's choice for each of them. Kept in a Python file so that the project's Git rules include it."""

from pathlib import Path
import json

NAMES = json.loads((Path(__file__).resolve().parents[1]/"config/map_names.json").read_text("utf-8"))["names"]
PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Project Eagle map</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">
<style>
:root{color-scheme:dark;scrollbar-color:#35506a #122433;scrollbar-width:thin;--bg:#081520;--panel:#122433;--line:#24394a;--ink:#ecf5fa;--dim:#9bb5c7;--hot:#59dcc2;--keep:#57d977;--gone:#ff6b5e}
*{box-sizing:border-box}
body{margin:0;height:100vh;display:flex;background:var(--bg);color:var(--ink);font:13px/1.45 "Segoe UI",system-ui,sans-serif;overflow:hidden}
aside{width:352px;flex:none;background:var(--panel);border-right:1px solid var(--line);display:flex;flex-direction:column}
#top{padding:12px 14px 10px;border-bottom:1px solid var(--line)}#list{overflow-y:auto;flex:1;padding:4px 8px 12px}
h1{font-size:16px;margin:0 0 8px}h2{font-size:15px;margin:0 0 2px}
main{flex:1;position:relative;min-width:0}
canvas#map{position:absolute;inset:0;width:100%;height:100%;cursor:grab;touch-action:none}canvas#map.drag{cursor:grabbing}
button,input[type=search]{background:#1a3144;color:var(--ink);border:1px solid var(--line);border-radius:5px;padding:5px 9px;font:inherit}
button{cursor:pointer}button:hover{border-color:var(--hot)}button:disabled{opacity:.5;cursor:default}
:focus-visible{outline:2px solid var(--hot);outline-offset:1px}
input[type=search]{width:100%}#hits button{display:block;width:100%;text-align:left;margin-top:4px}
.k[aria-pressed=true]{background:var(--keep);color:#06210e;border-color:var(--keep)}.r[aria-pressed=true]{background:var(--gone);color:#2b0703;border-color:var(--gone)}
.row{display:flex;gap:6px;flex-wrap:wrap}.row button{flex:1 1 auto}
label{display:inline-flex;align-items:center;gap:6px;margin-right:12px;cursor:pointer}input[type=checkbox]{accent-color:var(--hot);margin:0}
.note{color:var(--dim);margin:8px 0 0}
.it{display:flex;align-items:center;gap:6px;padding:4px 6px;border-radius:5px;cursor:pointer}.it:hover,.it.on{background:#1a3144}
.it b{width:24px;text-align:right;color:var(--dim);font-weight:600;font-variant-numeric:tabular-nums}.it span{flex:1;min-width:0}.it button{padding:2px 8px;font-size:12px}
#card{position:absolute;left:12px;top:12px;width:292px;background:#122433f2;border:1px solid var(--line);border-radius:8px;padding:12px 14px}
#card table{border-collapse:collapse;width:100%;margin:8px 0 10px;font-variant-numeric:tabular-nums}#card th,#card td{padding:3px 0;text-align:right;border-bottom:1px solid var(--line)}#card th{color:var(--dim);font-weight:500}#card th:first-child,#card td:first-child{text-align:left}
#card .x{position:absolute;right:8px;top:8px;padding:0 8px;font-size:16px}
#bar{position:absolute;left:12px;bottom:12px;background:#081520d9;border-radius:5px;padding:4px 9px;pointer-events:none;font-variant-numeric:tabular-nums}
#zoom{position:absolute;right:12px;bottom:12px;display:flex;flex-direction:column;gap:4px}#zoom button{width:32px;height:32px;font-size:17px;padding:0}
#tip{position:absolute;top:10px;left:50%;transform:translateX(-50%);background:#5a2430;padding:5px 12px;border-radius:5px}
[hidden]{display:none!important}
.picture aside,.picture #bar,.picture #zoom,.picture #card{display:none!important}
</style></head><body>
<aside><div id="top"><h1>Project Eagle: the map today</h1>
<input type="search" id="find" placeholder="Find a region or city" aria-label="Find a region or city"><div id="hits"></div>
<p class="note"><b style="color:#ff2fd0">Pink</b> is still to build, <b style="color:#ffaa28">amber</b> are town blocks with no buildings or only one or two. Everything else stands in the game. <b>Zoom in</b> on it to see the design: every house, tree, lamp and fence where it will stand.<br>Click a region and choose <b style="color:var(--keep)">Retain</b> or <b style="color:var(--gone)">Remove</b>. Each click is saved.</p>
<p class="note" id="sum" role="status"></p>
<div class="row" style="margin:8px 0"><button id="rest">Remove all not marked</button><button id="refresh">Refresh map</button></div>
<label title="How the map will look when the retained regions are complete, without marks"><input type="checkbox" id="shF">Finished map</label><label><input type="checkbox" id="shP" checked>Still to build</label><label><input type="checkbox" id="shR" checked>Regions</label>
<p class="note" id="state" role="status"></p></div><div id="list"></div></aside>
<main><canvas id="map"></canvas><div id="tip" role="alert" hidden></div><div id="card" hidden></div><div id="bar"></div>
<div id="zoom"><button id="zi" aria-label="Zoom in">+</button><button id="zo" aria-label="Zoom out">&minus;</button><button id="za" aria-label="Whole map">&#8962;</button></div></main>
<script>
"use strict";
const $=id=>document.getElementById(id),cv=$("map"),cx=cv.getContext("2d"),WORLD=24000,PINK="#ff2fd0",cities=/*NAMES*/[];
let now=null,regs=[],choice={},cam={x:6600,y:2000,s:.03},W=0,H=0,D=1,picked=null,over=null;
const get=async p=>{const r=await fetch(p);if(!r.ok)throw Error(p+" "+r.status);return r.json()};
const fail=m=>{$("tip").textContent=m;$("tip").hidden=!m};
const esc=t=>String(t).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));

// ---- drawing
const pics=new Map;let used=0,room=500; // room: never fewer than two screens of map images, or a large picture loses parts
function pic(z,x,y){
  const k=`${z}_${x}_${y}`;let p=pics.get(k);
  if(!p){p={img:new Image,ok:false};pics.set(k,p);p.img.onload=()=>{p.ok=true;kick()};p.img.src=`/tiles/latest/${k}.png?v=${now.version}`;
    if(pics.size>room+200)for(const[a]of[...pics].sort((m,n)=>m[1].used-n[1].used).slice(0,200))pics.delete(a)}
  p.used=++used;return p;
}
function backdrop(){
  const g=cx,s=cam.s,z=Math.max(0,Math.min(5,Math.floor(Math.log2(256/D/s/500)+.35))),S=500*2**z,n=Math.ceil(96/2**z),X=v=>W/2+(v-cam.x)*s,Y=v=>H/2-(v-cam.y)*s,R=v=>Math.round(v*D)/D;
  g.fillStyle="#7186ac";g.fillRect(0,0,W,H);g.imageSmoothingEnabled=s<.9;
  const x0=Math.max(0,Math.floor((cam.x-W/s/2+WORLD)/S)),x1=Math.min(n-1,Math.floor((cam.x+W/s/2+WORLD)/S)),y0=Math.max(0,Math.floor((WORLD-cam.y-H/s/2)/S)),y1=Math.min(n-1,Math.floor((WORLD-cam.y+H/s/2)/S));
  room=Math.max(500,2*(x1-x0+1)*(y1-y0+1));
  for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
    const p=pic(z,x,y),L=R(X(x*S-WORLD)),T=R(Y(WORLD-y*S)),w=R(X((x+1)*S-WORLD))-L,h=R(Y(WORLD-(y+1)*S))-T;
    if(p.ok){g.drawImage(p.img,L,T,w,h);continue}
    for(let u=z+1;u<=5;u++){const f=2**(u-z),q=pics.get(`${u}_${Math.floor(x/f)}_${Math.floor(y/f)}`);if(q&&q.ok){const e=256/f;g.drawImage(q.img,(x%f)*e,(y%f)*e,e,e,L,T,w,h);break}} // a coarser tile until the sharp one is here
  }
}
let paths=null; // what is still to build, one path for each region and sort
const gone=r=>choice[r]==="remove";
const done=h=>design&&design.regions.some(r=>h[0]>r.box[0]-30&&h[0]<r.box[2]+30&&h[1]>r.box[1]-30&&h[1]<r.box[3]+30); // shown by the design when near
function sort(){
  paths={};const at=(k,r)=>(paths[k]||={})[r]||=new Path2D,line=(p,c,shut)=>{p.moveTo(c[0],c[1]);for(let i=2;i<c.length;i+=2)p.lineTo(c[i],c[i+1]);if(shut)p.closePath()};
  for(const[k,c,r]of now.lines)line(at(k<3?"big":k===5?"track":k===6?"rail":"road",r),c);
  for(const h of now.homes)line(at(done(h)?"drawn":"home",h[8]),h.slice(0,8),true);
  for(const a of now.areas){const r=a[a.length-1];for(const l of a.slice(0,-1))line(at("area",r),l.flat(),true)}
  for(const b of now.bare||[])line(at("bare",0),b,true);
  for(const r of regs){r.path=new Path2D;for(const l of r.rings)line(r.path,l.flat(),true)}
}
function world(f){const s=cam.s;cx.save();cx.translate(W/2-cam.x*s,H/2+cam.y*s);cx.scale(s,-s);cx.lineJoin="round";f(cx,1/s);cx.restore();cx.setLineDash([])}
function marks(){
  const t=Math.max(.42,Math.min(1.9,.42+(cam.s-.02)*4.6)),each=(k,f)=>{for(const r in paths[k]||{})if(!gone(r))f(paths[k][r])};
  world((g,u)=>{
    g.fillStyle=PINK+"40";each("area",p=>g.fill(p,"evenodd"));
    g.fillStyle="#ffaa28a0";each("bare",p=>g.fill(p));
    g.fillStyle="#ff96e6";each("home",p=>g.fill(p));if(cam.s<NEAR)each("drawn",p=>g.fill(p));
    if(cam.s>.09){g.strokeStyle=PINK;g.lineWidth=u;each("home",p=>g.stroke(p));if(cam.s<NEAR)each("drawn",p=>g.stroke(p))}
    for(const[k,w]of[["track",2],["road",2.8],["rail",2.2],["big",4.6]]){const wide=w*t;g.setLineDash([]);g.strokeStyle="#081520c0";g.lineWidth=(wide+1.6)*u;each(k,p=>g.stroke(p));g.setLineDash(k==="rail"?[5*u,3*u]:[]);g.strokeStyle=PINK;g.lineWidth=wide*u;each(k,p=>g.stroke(p))}
  });
  const s=cam.s;cx.font="600 12px system-ui,sans-serif";cx.textBaseline="middle";cx.textAlign="left";
  if(s>.03)for(const[x,y,name,r]of now.places)if(!gone(r)){const a=W/2+(x-cam.x)*s,b=H/2-(y-cam.y)*s;if(a<-90||b<-20||a>W+20||b>H+20)continue;cx.beginPath();cx.arc(a,b,Math.max(3.5,Math.min(8,3+s*28)),0,7);cx.lineWidth=4;cx.strokeStyle="#081520";cx.stroke();cx.lineWidth=2;cx.strokeStyle=PINK;cx.stroke();
    if(s>.1){cx.lineJoin="round";cx.lineWidth=4;cx.strokeStyle="#081520";cx.strokeText(name,a+12,b);cx.fillStyle="#ffb3ee";cx.fillText(name,a+12,b)}}
}
// ---- the design: every object of a region still to build, where the builder will put it
let design=null;const LAND=["#b9b2a2","#5f9f4b","#c9bfae","#8d9096",null],DOT=["","#1f7a2e","#4fae46","#ffd23d","#e9e9e9","#6d4a2c","#b48cff"];
function shape(d){
  const poly=(p,c,shut=true)=>{p.moveTo(c[0],c[1]);for(let i=2;i<c.length;i+=2)p.lineTo(c[i],c[i+1]);if(shut)p.closePath()};
  for(const r of d.regions){
    let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;r.land=LAND.map(()=>new Path2D);r.yard=new Path2D;r.house=new Path2D;r.way=new Path2D;r.fence=new Path2D;r.cells=new Map;
    for(const[k,,c]of r.blocks){poly(r.land[k],c);for(let i=0;i<c.length;i+=2){x0=Math.min(x0,c[i]);x1=Math.max(x1,c[i]);y0=Math.min(y0,c[i+1]);y1=Math.max(y1,c[i+1])}}
    for(const[c,b,w,f]of r.lots){poly(r.yard,c);for(const q of b)poly(r.house,q);for(const q of w)poly(r.way,q);for(const q of f)poly(r.fence,q,false)}
    for(const o of r.things){const k=Math.floor(o[2]/50)+"_"+Math.floor(o[3]/50);if(!r.cells.has(k))r.cells.set(k,[]);r.cells.get(k).push(o)}
    r.box=[x0,y0,x1,y1];
  }
  return d;
}
const NEAR=.2,inView=r=>{const w=W/cam.s/2,h=H/cam.s/2;return r.box[0]<cam.x+w&&r.box[2]>cam.x-w&&r.box[1]<cam.y+h&&r.box[3]>cam.y-h};
const planned=(x,y)=>design&&cam.s>NEAR&&design.regions.some(r=>x>r.box[0]-60&&x<r.box[2]+60&&y>r.box[1]-60&&y<r.box[3]+60);
function* around(r){const s=cam.s,a=Math.floor((cam.x-W/s/2)/50),b=Math.floor((cam.x+W/s/2)/50),c=Math.floor((cam.y-H/s/2)/50),d=Math.floor((cam.y+H/s/2)/50);for(let i=a;i<=b;i++)for(let j=c;j<=d;j++)yield*(r.cells.get(i+"_"+j)||[])}
function drawDesign(){
  if(!design||cam.s<NEAR)return;const s=cam.s;
  for(const r of design.regions)if(inView(r)){
    world((g,u)=>{
      r.land.forEach((p,k)=>{if(LAND[k]){g.fillStyle=LAND[k];g.fill(p)}});g.setLineDash([4*u,3*u]);g.strokeStyle="#ffffff90";g.lineWidth=u;g.stroke(r.land[4]);g.setLineDash([]);
      g.fillStyle="#9fbf7a";g.fill(r.yard);g.strokeStyle="#5d6b4a";g.lineWidth=.8*u;g.stroke(r.yard);g.fillStyle="#d9d4c8";g.fill(r.way);
      g.fillStyle="#fff";g.fill(r.house);g.strokeStyle="#33241a";g.lineWidth=1.2*u;g.stroke(r.house);g.strokeStyle=DOT[5];g.lineWidth=Math.max(.5,1.6*u);g.stroke(r.fence);
      const dots=DOT.map(()=>new Path2D),big=[0,2.6,1.1,.9,.7,.6,.6];
      for(const o of around(r)){if(o[0]===0)continue;const q=Math.max(big[o[0]],1.3*u);dots[o[0]].moveTo(o[2]+q,o[3]);dots[o[0]].arc(o[2],o[3],q,0,7)}
      for(const k of[1,2,5,6,4,3]){g.fillStyle=DOT[k]+(k===1?"c8":"");g.fill(dots[k])}
    });
    if(s>.3){cx.font="600 12px system-ui,sans-serif";cx.textAlign="center";cx.textBaseline="middle";cx.lineJoin="round";const say=(n,x,y)=>{const a=W/2+(x-cam.x)*s,b=H/2-(y-cam.y)*s;cx.lineWidth=4;cx.strokeStyle="#081520";cx.strokeText(n,a,b);cx.fillStyle="#ffe9a8";cx.fillText(n,a,b)},mid=c=>{let x=0,y=0;for(let i=0;i<c.length;i+=2){x+=c[i];y+=c[i+1]}return[2*x/c.length,2*y/c.length]};
      for(const b of r.blocks)if(b[0]>0&&b[0]<4)say(design.grounds[b[0]],...mid(b[2]))}
  }
}
function under(x,y){ // the planned object under the mouse
  if(!planned(x,y)||!$("shP").checked)return"";let best=null,d=Math.max(3,7/cam.s);
  for(const r of design.regions)for(let i=-1;i<2;i++)for(let j=-1;j<2;j++)for(const o of r.cells.get((Math.floor(x/50)+i)+"_"+(Math.floor(y/50)+j))||[]){const e=Math.hypot(o[2]-x,o[3]-y);if(e<d){d=e;best=[r,o]}}
  if(!best){for(const r of design.regions)for(const l of r.lots)for(const q of l[1])if(within(q,x,y))return`  |  ${l[4]||"building"}, ${l[5]}`;return""}
  const[r,o]=best;return`  |  ${design.sorts[o[0]]} ${r.names[o[1]]} at ${o[2]}, ${o[3]}, height ${o[4]}, turned ${o[5]}°`;
}
const within=(q,x,y)=>{let c=false;for(let i=0,j=q.length-2;i<q.length;j=i,i+=2)if((q[i+1]>y)!==(q[j+1]>y)&&x<(q[j]-q[i])*(y-q[i+1])/(q[j+1]-q[i+1])+q[i])c=!c;return c};
function borders(){
  const hue=r=>choice[r.id]==="keep"?"#57d977":gone(r.id)?"#ff6b5e":"#ffe14d";
  world((g,u)=>{
    if(cam.s<=.3)for(const r of regs){if(gone(r.id)){g.fillStyle="#0b1218a8";g.fill(r.path,"evenodd")}else if(choice[r.id]==="keep"){g.fillStyle="#57d97726";g.fill(r.path,"evenodd")}if(r===over||r===picked){g.fillStyle="#ffffff24";g.fill(r.path,"evenodd")}}
    for(const r of regs){g.strokeStyle="#081520d0";g.lineWidth=5*u;g.stroke(r.path)}
    for(const k of["","keep","remove"])for(const r of regs)if((choice[r.id]||"")===k){g.strokeStyle=hue(r);g.lineWidth=2.4*u;g.stroke(r.path)}
    if(picked){g.strokeStyle="#fff";g.lineWidth=4*u;g.stroke(picked.path)}
  });
  const s=cam.s;if(s>.4)return;cx.textAlign="center";cx.textBaseline="middle";cx.lineJoin="round";
  const say=(t,x,y,font,c)=>{cx.font=font;cx.lineWidth=4;cx.strokeStyle="#081520";cx.strokeText(t,x,y);cx.fillStyle=c;cx.fillText(t,x,y)};
  for(const r of regs){
    const x=W/2+(r.at[0]-cam.x)*s,y=H/2-(r.at[1]-cam.y)*s;if(x<-120||y<-40||x>W+120||y>H+40)continue;
    say(r.id,x,y,`700 ${s>.045?17:14}px system-ui,sans-serif`,hue(r));
    if(s>.045)say(r.name,x,y+17,"600 12px system-ui,sans-serif","#fff");
    const c=choice[r.id];if(c&&s>.026)say(c==="keep"?"Retain":"Removed",x,y+(s>.045?32:15),"600 11px system-ui,sans-serif",hue(r));
  }
}
// ---- the finished map: what is still to build in the map's own colours, and nothing else
let finished=null;
function drawFinished(){
  world(g=>{for(const[c,w,p]of finished){if(w){g.lineCap=w>8?"round":"butt";g.strokeStyle=c;g.lineWidth=w;g.stroke(p)}else{g.fillStyle=c;g.fill(p,"evenodd")}}});
}
const forms=d=>d.draw.map(([c,w,...rings])=>{const p=new Path2D;for(const r of rings){p.moveTo(r[0],r[1]);for(let i=2;i<r.length;i+=2)p.lineTo(r[i],r[i+1]);if(!w)p.closePath()}return[c,w,p]});
let queued=false;
function kick(){if(!queued){queued=true;requestAnimationFrame(frame)}}
function frame(){queued=false;if(!now||!W)return;cx.setTransform(D,0,0,D,0,0);backdrop();if($("shF").checked&&finished){drawFinished();return}if($("shP").checked){drawDesign();marks()}if($("shR").checked)borders()}
function size(){const r=cv.getBoundingClientRect();W=r.width;H=r.height;D=Math.min(2,devicePixelRatio||1);const w=Math.round(W*D),h=Math.round(H*D);if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h}frame()} // drawn at once: a new size empties the canvas
new ResizeObserver(size).observe(cv);

// ---- moving about
const at=(px,py)=>[cam.x+(px-W/2)/cam.s,cam.y-(py-H/2)/cam.s];
function zoom(f,px=W/2,py=H/2){const[a,b]=at(px,py);cam.s=Math.max(.012,Math.min(3,cam.s*f));const[c,d]=at(px,py);cam.x+=a-c;cam.y+=b-d;kick();readout(px,py)}
function fit(b){cam.x=(b[0]+b[2])/2;cam.y=(b[1]+b[3])/2;cam.s=Math.max(.012,Math.min(1.2,.88*Math.min(W/Math.max(60,b[2]-b[0]),H/Math.max(60,b[3]-b[1]))));kick();readout()}
const whole=()=>fit([-5000,-11200,18500,15300]);
function readout(px=W/2,py=H/2){const p=at(px,py);$("bar").textContent=`${p[0].toFixed(0)}, ${p[1].toFixed(0)}`+(over?`  |  ${over.id} ${over.name}`:"")+under(...p)}
function inside(r,x,y){let c=false;for(const l of r.rings)for(let i=0,j=l.length-1;i<l.length;j=i++){const[a,b]=l[i],[d,e]=l[j];if((b>y)!==(e>y)&&x<(d-a)*(y-b)/(e-b)+a)c=!c}return c}
function regionAt(x,y){ // in the small gaps between the round shapes, the nearest region
  const r=regs.find(r=>inside(r,x,y));if(r)return r;let best=null,d=400;for(const q of regs)for(const l of q.rings)for(const p of l){const e=Math.hypot(p[0]-x,p[1]-y);if(e<d){d=e;best=q}}return best}
let drag=null;
cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);drag={x:e.offsetX,y:e.offsetY,moved:0}};
cv.onpointermove=e=>{
  if(drag){const dx=e.offsetX-drag.x,dy=e.offsetY-drag.y;drag.moved+=Math.abs(dx)+Math.abs(dy);if(drag.moved>4){cv.classList.add("drag");cam.x-=dx/cam.s;cam.y+=dy/cam.s;drag.x=e.offsetX;drag.y=e.offsetY;kick()}}
  else if($("shR").checked&&!$("shF").checked){const r=regionAt(...at(e.offsetX,e.offsetY));if(r!==over){over=r;kick()}}
  readout(e.offsetX,e.offsetY)};
cv.onpointerup=e=>{if(drag&&drag.moved<=4&&$("shR").checked&&!$("shF").checked)pick(regionAt(...at(e.offsetX,e.offsetY)));drag=null;cv.classList.remove("drag")};
cv.onpointercancel=()=>{drag=null;cv.classList.remove("drag")};cv.onpointerleave=()=>{if(over){over=null;kick()}};
cv.addEventListener("wheel",e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0016),e.offsetX,e.offsetY)},{passive:false});
$("zi").onclick=()=>zoom(1.6);$("zo").onclick=()=>zoom(1/1.6);$("za").onclick=whole;$("shF").onchange=$("shP").onchange=$("shR").onchange=()=>{const f=$("shF").checked;$("shP").disabled=$("shR").disabled=f;if(f){over=null;pick(null)}kick()};

// ---- regions and the owner's choice
async function mark(wanted){
  try{const r=await fetch("/choice",{method:"POST",body:JSON.stringify(wanted)});if(!r.ok)throw Error(await r.text());choice=await r.json();fail("")}catch(e){fail("The choice was not saved: "+e.message)}
  tell();kick();
}
const buttons=r=>["keep","remove"].map(v=>`<button class="${v[0]}" data-v="${v}" aria-pressed="${choice[r.id]===v}">${v==="keep"?"Retain":"Remove"}</button>`).join("");
const press=(el,r)=>{for(const b of el.querySelectorAll("button[data-v]"))b.onclick=e=>{e.stopPropagation();mark({[r.id]:choice[r.id]===b.dataset.v?"":b.dataset.v})}};
const box=r=>{const x=r.rings.flat().map(p=>p[0]),y=r.rings.flat().map(p=>p[1]);return[Math.min(...x)-150,Math.min(...y)-150,Math.max(...x)+150,Math.max(...y)+150]};
function pick(r,go){picked=r;if(r&&go)fit(box(r));tell();if(r)document.querySelector(`.it[data-r="${r.id}"]`)?.scrollIntoView({block:"nearest"});kick()}
function tell(){
  const f=r=>now.facts[r.id],n=v=>v.toLocaleString("en",{maximumFractionDigits:1}),k=v=>regs.filter(r=>(choice[r.id]||"")===v),c=$("card");
  $("sum").textContent=`${regs.length} regions: ${k("keep").length} retained, ${k("remove").length} removed, ${k("").length} not marked`;$("rest").disabled=!k("").length;
  const top=$("list").scrollTop;$("list").textContent="";
  for(const r of regs){const d=document.createElement("div"),b=f(r).build,left=b[0]+b[1]+b[2];d.className="it"+(r===picked?" on":"");d.dataset.r=r.id;d.innerHTML=`<b>${r.id}</b><span>${esc(r.name)}<br><small class="note">${left>1||f(r).buildings[1]?`to build: ${n(Math.round(left))} km, ${f(r).buildings[1]} buildings`:"nearly nothing to build"}</small></span>${buttons(r)}`;d.onclick=()=>pick(r,true);press(d,r);$("list").append(d)}
  $("list").scrollTop=top;c.hidden=!picked;if(!picked)return;
  const q=f(picked),row=(t,a,b)=>`<tr><td>${t}</td><td>${n(a)}</td><td>${n(b)}</td></tr>`;
  c.innerHTML=`<button class="x" aria-label="Close">&times;</button><h2>${picked.id}. ${esc(picked.name)}</h2><span class="note">${esc(picked.look)}, ${picked.km2} km&sup2; of land</span><table><tr><th></th><th>Stands</th><th>To build</th></tr>${row("Paved roads, km",q.stands[0],q.build[0])}${row("Off-road tracks, km",q.stands[1],q.build[1])}${row("Rails, km",q.stands[2],q.build[2])}${row("Buildings",...q.buildings)}</table><div class="row">${buttons(picked)}</div>`;
  c.querySelector(".x").onclick=()=>pick(null);press(c,picked);
}
$("rest").onclick=()=>{const left=regs.filter(r=>!choice[r.id]);if(confirm(`Mark ${left.length} regions as removed? You can change each one again.`))mark(Object.fromEntries(left.map(r=>[r.id,"remove"])))};
$("find").oninput=e=>{
  const q=e.target.value.trim().toLowerCase(),h=$("hits");h.textContent="";if(!q)return;const add=(t,f)=>{const b=document.createElement("button");b.textContent=t;b.onclick=f;h.append(b)};
  for(const r of regs)if((r.id+" "+r.name).toLowerCase().includes(q))add(r.id+". "+r.name,()=>pick(r,true));
  for(const c of cities)if(c.name.toLowerCase().includes(q)){const r=regionAt(...c.at);if(r)add(`${c.name}, in region ${r.id}`,()=>{pick(r);fit([c.at[0]-1400,c.at[1]-1400,c.at[0]+1400,c.at[1]+1400])})}
  if(!h.children.length)h.textContent="Nothing found";
};
$("find").onkeydown=e=>{if(e.key==="Enter")$("hits").querySelector("button")?.click()};

// ---- loading and refreshing
async function load(){
  const[a,b,c,e]=await Promise.all([get("/latest.json"),get("/regions.json"),get("/design.json").catch(()=>null),get("/finished.json").catch(()=>null)]);now=a;finished=e&&forms(e);$("shF").disabled=!e;design=c&&shape(c);regs=b.regions;choice=b.choice;pics.clear();sort();
  picked=picked&&regs.find(r=>r.id===picked.id)||null;tell();$("state").textContent="Map of "+new Date(now.version*1000).toLocaleString();kick();
}
$("refresh").onclick=async()=>{
  const b=$("refresh");b.disabled=true;
  try{let r=await(await fetch("/refresh",{method:"POST"})).json();while(r.running){$("state").textContent=r.line+"...";await new Promise(f=>setTimeout(f,700));r=await get("/status")}if(r.failed)throw Error(r.line);fail("");await load()}catch(e){fail("Refresh failed: "+e.message)}
  b.disabled=false;
};
if(/[?&](picture|finished)\b/.test(location.search)){$("shF").checked=true;$("shP").disabled=$("shR").disabled=true}if(/[?&]picture\b/.test(location.search))document.body.classList.add("picture"); // ?finished opens the finished map, ?picture shows it alone
load().then(()=>{size();whole();const h=location.hash.slice(1).split("/").slice(-3).map(Number);if(h.length===3&&h.every(isFinite)){cam={x:h[0],y:h[1],s:h[2]};kick();readout()}}).catch(e=>fail("Could not load the map: "+e.message)); // #x/y/scale opens a place
</script></body></html>
"""
PAGE = PAGE.replace("/*NAMES*/[]", json.dumps(NAMES))
