"""Build the local review page, data/city-survey/index.html: page.py"""
from collections import Counter
import json

from city import DATA, load, settings, slug

HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><title>City survey</title><meta name="viewport" content="width=device-width">
<style>
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,sans-serif;background:#f4f5f3;color:#1d2420;height:100vh;display:flex;flex-direction:column}
header{display:flex;gap:6px;align-items:center;padding:8px 14px;background:#fff;border-bottom:1px solid #d5dad6;flex-wrap:wrap}
h1{font-size:16px;margin:0 14px 0 0}button,select,input{font:inherit;padding:5px 10px;border:1px solid #b9c1bb;border-radius:5px;background:#fff;color:inherit;max-width:100%}
button[aria-pressed=true]{background:#1f4d3a;color:#fff;border-color:#1f4d3a}main{flex:1;min-height:0}section{height:100%;display:none}section.on{display:flex}
.map{flex:1;min-width:0;background:#5a6e82;position:relative;overflow:hidden}.map svg{position:absolute;inset:0;width:100%;height:100%;cursor:grab;touch-action:none}
aside{width:350px;overflow:auto;background:#fff;border-left:1px solid #d5dad6;padding:12px 14px}aside h2{font-size:15px;margin:14px 0 6px}
.key{display:flex;gap:8px;align-items:center;margin:3px 0}.key i{width:14px;height:14px;border-radius:3px;flex:none}.key b{margin-left:auto;font-weight:500}
dl{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;margin:0}dt{color:#5d6a62}dd{margin:0;overflow-wrap:anywhere}
.wide{flex-direction:column;overflow:auto;padding:12px 14px}.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(178px,1fr));gap:10px}.card{background:#fff;border:1px solid #d5dad6;border-radius:6px;overflow:hidden;font-size:12px}
.card img{width:100%;display:block;aspect-ratio:4/3;background:#d6e0e8}.card div{padding:6px 8px}.card b{display:block;overflow-wrap:anywhere}.fits{display:grid;grid-template-columns:repeat(3,1fr);gap:5px}td .grid{grid-template-columns:repeat(5,150px)}.fits img{width:100%;border-radius:4px;background:#d6e0e8}
table{border-collapse:collapse;background:#fff}td,th{border:1px solid #d5dad6;padding:6px 9px;text-align:left;vertical-align:top}th{background:#eaeeea}td button{border:0;padding:0;background:none;color:#1f6b4d;text-decoration:underline;cursor:pointer;text-align:left}
@media(max-width:760px){section.on{flex-direction:column}aside{width:auto;height:45%;border-left:0;border-top:1px solid #d5dad6}}
</style>
<header><h1>City survey</h1><button data-tab="map">Map</button><button data-tab="places">Places to fill</button><button data-tab="stock">Catalogue</button><button data-tab="needs">What a city needs</button><button data-tab="recipes">District recipes</button></header>
<main></main><script src="data.js"></script><script>
const $=(t,p={},...c)=>{const e=document.createElement(t);for(const k in p)k in e&&k!='list'?e[k]=p[k]:e.setAttribute(k,p[k]);e.append(...c);return e},NS='http://www.w3.org/2000/svg',main=document.querySelector('main');
const S=(t,p)=>{const e=document.createElementNS(NS,t);for(const k in p)e.setAttribute(k,p[k]);return e},n=v=>Math.round(v||0).toLocaleString('en');
const TYPE={downtown:'#e4572e','mixed shops':'#f2b134',shops:'#f2b134',homes:'#4f9dde',apartments:'#2f6fae',industrial:'#8d6cab',stadium:'#d6407f',public:'#d6407f',mixed:'#c98a5a',park:'#3fa34d',beach:'#e8d27a','open land':'#a7b89a',paved:'#9aa3a0',verge:'#c9cfcb'};
const STATE={empty:'#e4572e',blank:'#d6407f','partly built':'#f2b134',built:'#3fa34d','finished, unlike the map':'#7fbf87','no buildings drawn':'#8fa7b5','nothing to build':'#c9cfcb'};
const SAY={blank:'empty city block, nothing drawn',empty:'empty, buildings drawn'},say=s=>SAY[s]||s,pic=m=>'models/'+m+'.png';
let view=[2700,-12200,6500,6000],show,focus;const put=(b)=>{view=[b[0]-150,-b[3]-150,b[2]-b[0]+300,b[3]-b[1]+300];show()};
(function(){const sec=$('section',{id:'map'}),box=$('div',{className:'map'}),side=$('aside'),svg=S('svg',{}),back=S('g',{}),layer=S('g',{}),top=S('g',{'pointer-events':'none'}),info=$('div'),legend=$('div');svg.append(back,layer,top);
 let by='state',bg='map',only=false,hidden=false,last,moved=false,from,live=new Map(),tiles=new Map();
 const colour=b=>by=='state'?STATE[b.s]:TYPE[b.k||b.g]||'#c9cfcb',pts=s=>s.map(p=>p[0]+','+-p[1]).join(' '),unit=()=>Math.max(view[2]/(svg.clientWidth||1000),view[3]/(svg.clientHeight||800));
 const todo=b=>b.s=='empty'||b.s=='blank'||b.s=='partly built';
 show=()=>{svg.setAttribute('viewBox',view.join(' '));const u=unit(),w=u*(svg.clientWidth||1000),h=u*(svg.clientHeight||800),x0=view[0]+view[2]/2-w/2,y0=view[1]+view[3]/2-h/2,z=Math.max(0,Math.min(5,Math.floor(Math.log2(u*256/500)+.6))),t=500*2**z,want=new Set();
  for(let i=Math.floor((x0+24000)/t);i<=(x0+w+24000)/t;i++)for(let j=Math.floor((y0+24000)/t);j<=(y0+h+24000)/t;j++){if(i<0||j<0)continue;const k=bg+'/'+z+'_'+i+'_'+j;want.add(k);if(!tiles.has(k)){const e=S('image',{x:i*t-24000,y:j*t-24000,width:t*1.002,height:t*1.002,href:'../road-network/viewer/tiles/'+k+'.png'});e.onerror=()=>e.remove();tiles.set(k,e);back.append(e)}}
  for(const[k,e]of tiles)if(!want.has(k)){e.remove();tiles.delete(k)}
  const fine=u<4.5;for(const b of D.blocks){const r=b.b,see=!hidden&&(!only||todo(b))&&r[2]>x0&&r[0]<x0+w&&-r[1]>y0&&-r[3]<y0+h&&b.s!='nothing to build'&&(u<14||todo(b));
   let e=live.get(b);if(!see){if(e){e.forEach(q=>q.remove());live.delete(b)}continue}
   if(!e){const p=S('polygon',{points:pts(b.shape),'fill-opacity':.5,'stroke-width':3});p.onclick=()=>{if(!moved)pick(b,p)};layer.append(p);e=[p];live.set(b,e)}
   e[0].setAttribute('fill',colour(b));e[0].setAttribute('stroke',colour(b));
   if(fine&&todo(b)&&e.length==1)for(const f of b.d){const q=S('polygon',{points:pts(f.p),fill:f.done?'#3fa34d':'#fff','fill-opacity':.75,stroke:'#222','stroke-width':1.5});top.append(q);e.push(q)}
   if(!fine)e.splice(1).forEach(q=>q.remove())}
  for(const s of D.sites){let e=live.get(s);const see=!hidden&&u<40;if(!see){if(e){e.forEach(q=>q.remove());live.delete(s)}continue}if(!e){e=s.d.map(f=>{const q=S('polygon',{points:pts(f.p),fill:'#e4572e','fill-opacity':.85,stroke:'#fff','stroke-width':3});q.onclick=()=>{if(!moved)pick(s,q)};layer.append(q);return q});live.set(s,e)}}};
 function paint(){legend.replaceChildren($('h2',{},by=='state'?'What is there now, whole map':'District type, whole map'));const c={};for(const b of D.blocks){if(b.s=='nothing to build')continue;const k=by=='state'?b.s:b.k||b.g;c[k]=(c[k]||0)+1}
  for(const k of Object.keys(c).sort((a,b)=>c[b]-c[a])){const i=$('i');i.style.background=(by=='state'?STATE:TYPE)[k]||'#c9cfcb';legend.append($('div',{className:'key'},i,say(k),$('b',{},n(c[k]))))}show()}
 function pick(b,e){if(last)last.setAttribute('stroke-width',3);last=e;e.setAttribute('stroke-width',10);const l=$('dl'),row=(a,v)=>v!==''&&v!=null&&l.append($('dt',{},a),$('dd',{},String(v)));
  row('Centre',b.at.join(', '));row('Belongs to',b.place);if(b.s){row('Size',n(b.a)+' square units');row('District',b.n);row('Type',b.k?b.k+' (from its buildings)':b.g+' (guess from the map)');row('Now',say(b.s));if(b.e){row('Ground',b.e.level+' high, varies by '+b.e.range);row('Surface',b.e.original>.5?'original ground':'terrain we built')}
   row('Streets',b.t.map(s=>s[0]+(s[2]==0?' built':s[2]==null?'':' not finished')).join(', ')||'none');row('Drawn buildings',b.d.length);row('Real buildings',b.r)}else row('Kind','buildings missing on open land');
  info.replaceChildren($('h2',{},(b.s?'Block ':'Site ')+b.id),l);const pl=D.plan.blocks[b.id];if(!pl)return;row('Filled as',pl.kind);
  const pics=ms=>{const g=$('div',{className:'fits'});ms.forEach(m=>g.append($('img',{src:pic(m),title:(D.models[m]||{}).n||m,alt:(D.models[m]||{}).n||m})));return g};
  const sh=Object.entries(pl.shapes).filter(([,s])=>s.pick);sh.sort((a,b)=>!!b[1].service-!!a[1].service);
  if(sh.length)info.append($('p',{},'First picture: suggested building. The rest: other choices.'));
  sh.slice(0,10).forEach(([i,s])=>{const f=b.d[i];info.append($('h2',{},(s.service?'Essential: '+s.service+', ':'')+f.w+' x '+f.h+' shape'),pics([s.pick,...s.others.slice(0,5)]))});if(sh.length>10)info.append($('p',{},(sh.length-10)+' more shapes'));
  if(pl.mix){info.append($('h2',{},'Nothing drawn: about '+pl.mix.count+(pl.mix.count==1?' building':' buildings')),$('p',{},'Usual mix: '+Object.entries(pl.mix.uses).map(q=>q[1]+' '+q[0]).join(', ')),pics(pl.mix.models));pl.mix.services.forEach(q=>info.append($('h2',{},'Essential: '+q[0]),pics([q[1]])))}
  info.append($('h2',{},'Objects for this block'));const ob=$('dl');for(const[k,o]of Object.entries(D.plan.objects[pl.kind])){const c=Math.round(o.per_hectare*b.a/1e4);if(c)ob.append($('dt',{},k),$('dd',{},c+': '+o.models.slice(0,3).map(m=>(D.names[m]||m)).join(', ')))}info.append(ob)}
 const btn=(t,on,f)=>{const b=$('button',{textContent:t});b.setAttribute('aria-pressed',on);b.onclick=()=>{const v=b.getAttribute('aria-pressed')!='true';b.setAttribute('aria-pressed',v);f(v)};return b};
 const jump=$('select',{ariaLabel:'Go to'});jump.append($('option',{value:'',textContent:'Go to a place'}));D.fill.forEach((f,i)=>jump.append($('option',{value:i,textContent:f.name})));jump.onchange=()=>{if(jump.value!=='')put(D.fill[jump.value].box)};
 side.append($('div',{className:'bar'},jump,btn('In-game picture',false,v=>{bg=v?'game':'map';show()}),btn('Colour by district type',false,v=>{by=v?'type':'state';paint()}),btn('Only blocks to fill',false,v=>{only=v;show()}),btn('Hide blocks',false,v=>{hidden=v;show()})),legend,info);
 info.append($('p',{},'Click a block for details. Scroll to zoom, drag to move. White shapes are buildings the map draws.'));
 svg.onpointerdown=e=>{from=[e.clientX,e.clientY,...view];moved=false};window.addEventListener('pointerup',()=>from=null);
 svg.onpointermove=e=>{if(!from)return;const u=unit();if(Math.hypot(e.clientX-from[0],e.clientY-from[1])>4)moved=true;if(!moved)return;view[0]=from[2]-(e.clientX-from[0])*u;view[1]=from[3]-(e.clientY-from[1])*u;show()};
 svg.addEventListener('wheel',e=>{e.preventDefault();const k=e.deltaY>0?1.25:.8,r=svg.getBoundingClientRect(),u=unit(),cx=view[0]+view[2]/2+(e.clientX-r.left-r.width/2)*u,cy=view[1]+view[3]/2+(e.clientY-r.top-r.height/2)*u;view=[cx-(cx-view[0])*k,cy-(cy-view[1])*k,view[2]*k,view[3]*k];show()},{passive:false});
 window.addEventListener('resize',()=>show());box.append(svg);sec.append(box,side);main.append(sec);focus=()=>paint()})();
(function(){const sec=$('section',{id:'places',className:'wide'}),t=$('table'),h=$('tr');['Place','Empty, buildings drawn','Empty, nothing drawn','Partly built','Groups on open land','Buildings to place','Block area (hectares)'].forEach(x=>h.append($('th',{},x)));t.append(h);
 D.fill.forEach(f=>{const b=$('button',{textContent:f.name});b.onclick=()=>{go('map');put(f.box)};t.append($('tr',{},$('td',{},b),...[f.empty,f.blank,f['partly built'],f.sites,f.shapes,f.area/1e4].map(v=>$('td',{},n(v)))))});
 sec.append($('p',{},'Everything the survey found unfinished, largest first. Click a name to see it on the map. "Buildings to place" counts only those the map draws. A hectare is 100 x 100 units.'),t);main.append(sec)})();
(function(){const sec=$('section',{id:'stock',className:'wide'}),bar=$('div',{className:'bar'}),grid=$('div',{className:'grid'}),count=$('span'),all=Object.entries(D.models);let limit=150;
 const tally=f=>{const c={};all.forEach(([,m])=>[].concat(f(m)||[]).forEach(k=>c[k]=(c[k]||0)+1));return Object.entries(c).sort((a,b)=>b[1]-a[1])};
 const list=(label,vals)=>{const s=$('select',{ariaLabel:label});s.append($('option',{value:'',textContent:label}));vals.forEach(v=>s.append($('option',{value:v[0],textContent:v[0]+' ('+n(v[1])+')'})));s.onchange=()=>{limit=150;draw()};return s};
 const type=list('All types',tally(m=>m.t)),use=list('All uses',tally(m=>m.u)),city=list('All cities',tally(m=>m.a.map(i=>D.areas[i]))),front=list('Any front',tally(m=>m.f)),find=$('input',{type:'search',placeholder:'Search name',ariaLabel:'Search name'}),more=$('button',{textContent:'Show more'});
 type.value='building';find.oninput=()=>{limit=150;draw()};more.onclick=()=>{limit+=300;draw()};
 function draw(){const c=D.areas.indexOf(city.value),q=find.value.toLowerCase(),hit=all.filter(([,m])=>(!type.value||m.t==type.value)&&(!use.value||m.u==use.value)&&(c<0||m.a.includes(c))&&(!front.value||m.f==front.value)&&m.n.includes(q));count.textContent=n(hit.length)+' models';
  grid.replaceChildren(...hit.slice(0,limit).map(([id,m])=>$('div',{className:'card'},$('img',{src:pic(id),loading:'lazy',alt:m.n}),$('div',{},$('b',{},m.n),(m.u||m.t)+(m.x?', kept unique':''),$('br'),m.s.join(' x ')+' units',$('br'),'used '+m.c+(m.c==1?' time':' times')+(m.f?', front '+m.f:''),$('br'),m.a.map(i=>D.areas[i]).slice(0,2).join(', ')))));more.hidden=hit.length<=limit}
 bar.append(city,type,use,front,find,count);sec.append(bar,grid,more);main.append(sec);draw()})();
(function(){const sec=$('section',{id:'needs',className:'wide'}),P=D.plan,table=(heads,rows)=>{const t=$('table'),h=$('tr');heads.forEach(x=>h.append($('th',{},x)));t.append(h);rows.forEach(r=>t.append($('tr',{},...r.map(x=>$('td',{},x instanceof Node?x:String(x))))));return t},pct=v=>v?Math.round(v*100)+'%':'-';
 const cs=Object.keys(P.cities),kinds=Object.keys(P.land),title=x=>$('h2',{},x);
 sec.append(title('How much of a finished city each district type takes'),table(['District type','All cities',...cs],[['Built land (hectares)',n(cs.reduce((a,c)=>a+P.cities[c].hectares,0)),...cs.map(c=>n(P.cities[c].hectares))],...kinds.map(k=>[k,pct(P.land[k]),...cs.map(c=>pct(P.cities[c].land[k]))])]));
 sec.append(title('Essential buildings found in finished cities'),$('p',{},'A dash means none was recognised, not that there is none: many buildings have no telling name. Entrance markers exist only in Los Santos, San Fierro and Las Venturas, so shops are counted best there. Rate: low figure counts all cities, high figure only those where one was found.'),
  table(['Building','Per 100 hectares',...cs],Object.entries(P.rate).map(([s,r])=>[s,r[0]==r[1]?r[0]:r[0]+' to '+r[1],...cs.map(c=>P.cities[c].services[s]||'-')])));
 const pick=$('select',{ariaLabel:'Place'}),out=$('div');Object.entries(P.places).filter(([,v])=>Object.keys(v.need).length).sort((a,b)=>b[1].hectares-a[1].hectares).forEach(([k])=>pick.append($('option',{value:k,textContent:k})));
 pick.onchange=()=>{const v=P.places[pick.value];out.replaceChildren($('p',{},n(v.hectares)+' hectares to fill'+(v.standing?', '+n(v.standing)+' already built':'')+'. Buildings are taken first from the nearest finished cities: '+v.style.join(', ')+'. Click a spot to see it.'),
  table(['Building','Already there','Still needed','Suggested spots'],Object.keys({...v.there,...v.need}).map(s=>{const g=$('div',{className:'grid'});(v.given[s]||[]).forEach(q=>{const i=$('img',{src:pic(q.model),loading:'lazy',alt:''}),b=$('button',{textContent:q.block});b.onclick=()=>{go('map');put([q.at[0]-200,q.at[1]-200,q.at[0]+200,q.at[1]+200])};g.append($('div',{className:'card'},i,$('div',{},$('b',{},(D.models[q.model]||{}).n||q.model),b)))});return[s,v.there[s]||0,v.need[s]||0,g]})))};
 sec.append(title('What each unfinished place needs'),$('div',{className:'bar'},pick),out);main.append(sec);if(pick.options.length)pick.onchange()})();
(function(){const sec=$('section',{id:'recipes',className:'wide'}),t=$('table'),h=$('tr');['District type','Blocks measured','Mostly in','Buildings per hectare','Share drawn as building','Height','Nearest side to middle of traffic lane','Main uses','Objects per hectare'].forEach(x=>h.append($('th',{},x)));t.append(h);
 const r=q=>q?`${q[1]} (${q[0]} to ${q[2]})`:'-',p=q=>q?`${Math.round(q[1]*100)}% (${Math.round(q[0]*100)} to ${Math.round(q[2]*100)}%)`:'-';
 for(const[k,v]of Object.entries(D.recipes))t.append($('tr',{},...[k,v.blocks,Object.keys(v.places).slice(0,3).join(', '),v.buildings_per_hectare,p(v.building_share),r(v.height),r(v.to_street),Object.entries(v.uses).slice(0,4).map(a=>a.join(' ')).join(', '),Object.entries(v.objects_per_hectare).filter(a=>!/building|road|ground|water/.test(a[0])).slice(0,5).map(a=>a.join(' ')).join(', ')].map(x=>$('td',{},String(x)))));
 sec.append($('p',{},'Measured on finished blocks of all cities: the middle value, with the range of most blocks or buildings in brackets (10% to 90%). A hectare is 100 x 100 units.'),t);main.append(sec)})();
const go=t=>{document.querySelectorAll('section').forEach(s=>s.classList.toggle('on',s.id==t));document.querySelectorAll('header button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.tab==t));if(t=='map')focus();history.replaceState(0,'','#'+t)};
document.querySelectorAll('header button').forEach(b=>b.onclick=()=>go(b.dataset.tab));go(['map','places','stock','needs','recipes'].includes(location.hash.slice(1))?location.hash.slice(1):'map');
</script></html>"""


def shape(d):
    out = {"p": [[round(q) for q in p] for p in d["shape"]], "w": round(d["rect"][2]), "h": round(d["rect"][3]), "done": d["built"] >= .4}
    return out


def main():
    blocks, sites, fill = load("blocks.json"), load("sites.json"), load("fill.json")
    todo = ("empty", "blank", "partly built")
    rows, spread = [], {}
    for b in blocks:
        xs, ys = [p[0] for p in b["shape"]], [p[1] for p in b["shape"]]
        box = [round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys))]
        if b["state"] in todo:
            spread.setdefault(b["place"], []).append(box)
        rows.append({"id": b["id"], "at": b["at"], "place": b["place"], "a": b["area"], "s": b["state"], "g": b["guess"], "k": b["kind"], "n": b["district"], "b": box, "e": b.get("ground"),
                     "t": [q for q in b["streets"] if q[0] != "other"][:5], "r": len(b["buildings"]), "shape": [[round(q) for q in p] for p in b["shape"]], "d": [shape(d) for d in b["drawn"]] if b["state"] in todo else []})
    for s in sites:
        spread.setdefault(s["place"], []).append([s["at"][0]-150, s["at"][1]-150, s["at"][0]+150, s["at"][1]+150])
    places = [{"name": k, **v, "box": settings()["fill_areas"].get(k) or [f(q[i] for q in spread[k]) for i, f in enumerate((min, min, max, max))]} for k, v in fill.items()]
    models = load("models.json")
    areas = [a for a, _ in Counter(a for v in models.values() for a in v["areas"]).most_common()]
    have = {p.stem for p in (DATA/"models").glob("*.png")}
    small = {k: {"n": v["name"], "t": v["type"], "u": v["use"] if v["type"].startswith(("building", "small")) else "", "s": [round(v["box"][2]-v["box"][0]), round(v["box"][3]-v["box"][1]), round(v["high"][2]-v["low"][2])],
                 "c": v["uses"], "f": v.get("front_sure", ""), "x": v.get("special", False), "a": [areas.index(a) for a in v["areas"]]} for k, v in models.items() if k in have}
    plan = load("plan.json")
    names = {m: models[m]["name"] for k in plan["objects"].values() for o in k.values() for m in o["models"]}
    text = json.dumps({"blocks": rows, "sites": [{"id": s["id"], "at": s["at"], "place": s["place"], "d": [shape(d) for d in s["drawn"]]} for s in sites],
                       "fill": places, "areas": areas, "models": small, "recipes": load("recipes.json"), "plan": plan, "names": names}, ensure_ascii=False, separators=(",", ":"))
    (DATA/"data.js").write_text("const D="+text, "utf-8")
    (DATA/"index.html").write_text(HTML, "utf-8")
    print("wrote", DATA/"index.html", len(text)//1024, "KB of data,", len(small), "pictures")


if __name__ == "__main__":
    main()
