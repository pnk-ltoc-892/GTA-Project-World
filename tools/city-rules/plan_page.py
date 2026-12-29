"""A map page of all region plans: plan_page.py  Writes data/region-plans/index.html and one small data file per region. Open it in a browser."""
import gzip
import json

from base import NAMES, ROOT
from plan_region import OUT
import plan_routes as R

PAGE = r"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Region plans</title><meta name="viewport" content="width=device-width">
<style>
:root{--bg:#f4f3ef;--ink:#23262b;--soft:#6a6f78;--line:#d6d3ca;--panel:#fff;--accent:#1f5f8b}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 "Segoe UI",system-ui,sans-serif;color:var(--ink);background:var(--bg);display:grid;grid-template-columns:360px 1fr;height:100vh}
aside{background:var(--panel);border-right:1px solid var(--line);overflow:auto;padding:16px}h1{font-size:18px;margin:0 0 10px}h2{font-size:13px;margin:18px 0 6px}
select{width:100%;font:inherit;padding:7px;border:1px solid var(--line);border-radius:6px;background:#fff}
label{display:flex;gap:8px;align-items:center;padding:2px 0}i.k{width:14px;height:10px;border-radius:2px;display:inline-block}
dl{display:grid;grid-template-columns:auto auto;gap:2px 12px;margin:0}dt{color:var(--soft)}dd{margin:0;text-align:right;font-variant-numeric:tabular-nums}
ul{margin:0;padding:0;list-style:none}li{padding:5px 6px;border-top:1px solid var(--line);cursor:pointer;border-radius:4px}li:hover,li:focus{background:#eef3f7;outline:none}li small{color:var(--soft);display:block}
main{position:relative;overflow:hidden}canvas{display:block;width:100%;height:100%;cursor:grab}
#tip{position:absolute;pointer-events:none;background:#23262bee;color:#fff;padding:6px 9px;border-radius:6px;font-size:12.5px;max-width:300px;display:none;white-space:pre-line}
#pos{position:absolute;right:10px;bottom:8px;background:#fffc;padding:2px 8px;border-radius:4px;font-size:12px;color:var(--soft);font-variant-numeric:tabular-nums}
@media(max-width:800px){body{grid-template-columns:1fr;grid-template-rows:45vh 55vh}main{order:-1}}
</style><aside><h1>Region plans</h1><select id="pick" aria-label="Region"></select><h2>Show</h2><div id="layers"></div><h2>In this plan</h2><dl id="sum"></dl><h2>Neighbourhoods copied</h2><ul id="areas"></ul><h2>To watch</h2><ul id="issues"></ul></aside>
<main><canvas id="c"></canvas><div id="tip"></div><div id="pos"></div></main>
<script>
const LIST=__LIST__,KIND={homes:"#e8c98d",apartments:"#dba06d",shops:"#a9c4dd",downtown:"#8a93b8",industrial:"#b9b2a5"},ROAD={highway:"#c2452d",ramp:"#dd7a5b",street:"#3b3f46",road:"#5d626b",track:"#9a6b3a",rail:"#7b2d6b",runway:"#1d1f22"};
const OPEN={"park":"#9fce8a","square":"#e6cfe0","car park":"#b9bec6","paved yard":"#dedbd3","green land with trees":"#b9d8a5","open grass or soil":"#dfe6cb","beach or sand":"#f0e2b0","site":"#d9b3e6"};
const LAY={built:["Built roads","#c9c7bf"],routes:["Planned routes","#3b3f46"],works:["Bridges and tunnels","#1b8fd1"],blocks:["Blocks by kind","#e8c98d"],lots:["Buildings","#7d4a2c"],things:["Street objects and plants","#3f8f4f"],signals:["Signals","#d11a2a"],sites:["Special places","#7a2f9c"],watch:["Points to watch","#b8860b"]};
const c=document.getElementById("c"),g=c.getContext("2d"),tip=document.getElementById("tip"),on={};let spot=null,D=null,v={x:0,y:0,s:.1},dirty=true;
for(const k in LAY){on[k]=true;const l=document.createElement("label");l.innerHTML=`<input type="checkbox" checked><i class="k" style="background:${LAY[k][1]}"></i>${LAY[k][0]}`;l.firstChild.onchange=e=>{on[k]=e.target.checked;dirty=true};layers.append(l)}
for(const [id,t] of LIST){const o=document.createElement("option");o.value=id;o.textContent=t;pick.append(o)}
const X=x=>(x-v.x)*v.s+c.width/2,Y=y=>(v.y-y)*v.s+c.height/2;
function load(id){const s=document.createElement("script");s.src=id+".js";s.onload=()=>{D=window.PLAN;fit(D.box);if(spot){v={x:spot[0],y:spot[1],s:spot[2]*devicePixelRatio};spot=null}side();s.remove()};document.body.append(s);if(!spot)location.hash=id}
function fit(b){v={x:(b[0]+b[2])/2,y:(b[1]+b[3])/2,s:Math.min(c.width/(b[2]-b[0]),c.height/(b[3]-b[1]))*.96};dirty=true}
function item(ul,head,sub,at,z){const li=document.createElement("li");li.tabIndex=0;li.append(head);const m=document.createElement("small");m.textContent=sub;li.append(m);li.onclick=()=>{v.x=at[0];v.y=at[1];v.s=z*devicePixelRatio;dirty=true};li.onkeydown=e=>{if(e.key=="Enter")li.onclick()};ul.append(li)}
function side(){sum.replaceChildren();for(const [a,b] of D.sum){const t=document.createElement("dt"),d=document.createElement("dd");t.textContent=a;d.textContent=b;sum.append(t,d)}areas.replaceChildren();for(const a of D.areas)item(areas,a.name,`${a.like} · ${a.n} buildings · ${a.ha} ha`,a.at,.9);issues.replaceChildren();for(const a of D.issues)item(issues,a.what,a.do,a.at,1.2)}
function path(p,w,col,dash){g.beginPath();for(let i=0;i<p.length;i++)i?g.lineTo(X(p[i][0]),Y(p[i][1])):g.moveTo(X(p[i][0]),Y(p[i][1]));g.lineWidth=Math.max(1.1*devicePixelRatio,w*v.s);g.strokeStyle=col;g.setLineDash(dash||[]);g.stroke();g.setLineDash([])}
function poly(p,col,edge){g.beginPath();p.forEach((q,i)=>i?g.lineTo(X(q[0]),Y(q[1])):g.moveTo(X(q[0]),Y(q[1])));g.closePath();g.fillStyle=col;g.fill();if(edge){g.lineWidth=1;g.strokeStyle=edge;g.stroke()}}
function draw(){if(!dirty)return requestAnimationFrame(draw);dirty=false;g.fillStyle="#f4f3ef";g.fillRect(0,0,c.width,c.height);g.lineJoin=g.lineCap="round";
if(D){if(on.blocks){for(const b of D.open)poly(b[1],OPEN[b[0]]||"#dfe3d2");for(const b of D.plots)poly(b[1],KIND[b[0]],"#0002")}
if(on.built)for(const r of D.built)path(r[1],r[0],"#c9c7bf");if(on.routes)for(const r of D.routes)path(r.p,r.w,ROAD[r.k],r.k=="rail"?[6,4]:r.k=="track"?[8,5]:null);
if(on.works)for(const w of D.works)path(w[1],w[2]*.45,w[0]=="bridge"?"#1b8fd1":"#111",w[0]=="tunnel"?[4,5]:null);
if(on.lots)for(const l of D.lots)poly(l.q,l.s?"#b5173d":"#7d4a2c",v.s>.4?"#fff8":null);
if(on.things&&v.s>.12){const r=Math.max(1.2*devicePixelRatio,1.1*v.s);for(const t of D.things){const x=X(t[1]),y=Y(t[2]);if(x<0||y<0||x>c.width||y>c.height)continue;g.fillStyle=t[0]==0?"#c79a00":t[0]==1?"#3f8f4f":"#5b6fb0";g.beginPath();g.arc(x,y,r,0,7);g.fill()}}
if(on.signals)for(const s of D.signals){g.fillStyle="#d11a2a";g.beginPath();g.arc(X(s[0]),Y(s[1]),Math.max(2.4*devicePixelRatio,3*v.s),0,7);g.fill()}
if(on.sites)for(const s of D.sites){g.fillStyle="#7a2f9c";g.beginPath();g.arc(X(s.at[0]),Y(s.at[1]),6*devicePixelRatio,0,7);g.fill();g.font=`${12*devicePixelRatio}px Segoe UI`;g.fillText(s.t.split(":")[0],X(s.at[0])+9*devicePixelRatio,Y(s.at[1])+4*devicePixelRatio)}
if(on.watch)for(const s of D.issues){g.strokeStyle="#b8860b";g.lineWidth=2*devicePixelRatio;g.beginPath();g.arc(X(s.at[0]),Y(s.at[1]),9*devicePixelRatio,0,7);g.stroke()}}
requestAnimationFrame(draw)}
function size(){c.width=c.clientWidth*devicePixelRatio;c.height=c.clientHeight*devicePixelRatio;dirty=true}
addEventListener("resize",size);let drag=null;const world=e=>{const r=c.getBoundingClientRect();return[v.x+((e.clientX-r.left)*devicePixelRatio-c.width/2)/v.s,v.y-((e.clientY-r.top)*devicePixelRatio-c.height/2)/v.s]};
c.onpointerdown=e=>{drag=[e.clientX,e.clientY];c.setPointerCapture(e.pointerId)};c.onpointerup=()=>drag=null;
const hit=(q,p)=>{let s=false;for(let i=0,j=q.length-1;i<q.length;j=i++)if((q[i][1]>p[1])!=(q[j][1]>p[1])&&p[0]<(q[j][0]-q[i][0])*(p[1]-q[i][1])/(q[j][1]-q[i][1])+q[i][0])s=!s;return s};
function near(l,p){let b=1e9;for(let i=1;i<l.length;i++){const[a,c]=[l[i-1],l[i]],dx=c[0]-a[0],dy=c[1]-a[1],t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy||1)));b=Math.min(b,Math.hypot(a[0]+t*dx-p[0],a[1]+t*dy-p[1]))}return b}
c.onpointermove=e=>{const p=world(e);pos.textContent=`${p[0].toFixed(0)}, ${p[1].toFixed(0)}`;if(drag){v.x-=(e.clientX-drag[0])*devicePixelRatio/v.s;v.y+=(e.clientY-drag[1])*devicePixelRatio/v.s;drag=[e.clientX,e.clientY];dirty=true;return}
let t="";if(D){const l=on.lots&&D.lots.find(l=>hit(l.q,p));if(l)t=l.t;else{const r=on.routes&&D.routes.find(r=>near(r.p,p)<Math.max(r.w/2,5/v.s));if(r)t=r.t;else{const b=on.blocks&&(D.plots.find(b=>hit(b[1],p))||D.open.find(b=>hit(b[1],p)));if(b)t=b[2]}}}
tip.style.display=t?"block":"none";tip.textContent=t;const r=c.getBoundingClientRect();tip.style.left=Math.min(e.clientX-r.left+14,r.width-310)+"px";tip.style.top=Math.min(e.clientY-r.top+14,r.height-90)+"px"};
c.onpointerleave=()=>tip.style.display="none";
c.addEventListener("wheel",e=>{e.preventDefault();const a=world(e),k=Math.exp(-e.deltaY*.0015);v.s=Math.max(.01,Math.min(12,v.s*k));const b=world(e);v.x+=a[0]-b[0];v.y+=a[1]-b[1];dirty=true},{passive:false});
pick.onchange=()=>load(pick.value);size();const [first,where]=location.hash.slice(1).split("@");spot=where?where.split(",").map(Number):null;if(LIST.some(l=>l[0]==first))pick.value=first;load(pick.value);draw();
</script></html>"""


def main():
    from plan_blocks import corners
    from base import survey
    shape, names, everything = {b["id"]: b["shape"] for b in survey("blocks.json")}, [], None
    for r in R.settings()["regions"]:
        path = OUT/f"{r['id']}.json.gz"
        if not path.exists():
            continue
        d = json.loads(gzip.open(path).read())
        names.append((d["id"], f"{d['id'].split('-')[0].lstrip('0')}. {d['title']}"))
        km = {}
        for x in d["routes"]:
            km[x["kind"]] = km.get(x["kind"], 0)+x["left"]/1000
        flat = lambda pts: [[round(p[0], 1), round(p[1], 1)] for p in pts]
        centre = lambda a: next(([sum(q[0] for q in p["ring"])/len(p["ring"]), sum(q[1] for q in p["ring"])/len(p["ring"])] for p in d["plots"] if p["area"] == a["name"]), [0, 0])
        kinds = {a["name"]: a for a in d["areas"]}
        like = lambda a: f"{NAMES[a['city']]}: {', '.join(x or 'outside the named districts' for x in a['districts'][:3])}"
        works, zone = [], {z["area"]: z["kind"] for z in reversed(d["zones"])}
        for x in d["routes"]:
            at = [0]
            for p, q in zip(x["points"], x["points"][1:]):
                at.append(at[-1]+((p[0]-q[0])**2+(p[1]-q[1])**2)**.5)
            for t, a, b, _ in x["works"]:
                part = [p for p, s in zip(x["points"], at) if a-7 <= s <= b+7]
                if t in ("bridge", "tunnel") and b-a >= 20 and len(part) > 1:
                    works.append([t, flat(part), x["width"]])
        box = d["box"]
        standing = [[s["width"], flat(s["points"])] for s in STANDING() if any(box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3] for p in s["points"][::4])]
        c = d["check"] or dict(passed=0, of=0)
        out = dict(box=box, sum=[*((f"{k}, km", round(v, 1)) for k, v in sorted(km.items(), key=lambda t: -t[1])), ("blocks to fill", len(d["plots"])), ("buildings", len(d["lots"])), ("essential buildings placed", len(d["essential"])), ("street objects and plants", len(d["objects"])), ("junctions with signals", sum(n["signals"] for n in d["nodes"])), ("rules kept", f"{c['passed']} of {c['of']}")],
                   areas=[dict(name=f"{a['kind']} · {a['place']}", like=like(a), n=sum(v["area"] == a["name"] for v in d["lots"]), ha=a["hectares"], at=centre(a)) for a in d["areas"]],
                   issues=[*d["issues"], *(dict(at=[(box[0]+box[2])/2, (box[1]+box[3])/2], what=x, do="choose a place by hand") for x in d["lacking"])],
                   plots=[[kinds[p["area"]]["kind"], flat(p["ring"]), f"{kinds[p['area']]['kind']} like {like(kinds[p['area']])}\nblock {p['id']}, ground {p['level']}, height difference {p['range']}\nyard {kinds[p['area']]['plot_style']}, zone {zone.get(p['area'])}"] for p in d["plots"]], open=[[o.get("site") and "site" or o["kind"], flat(shape[o["id"]]), (f"{o['site']}, copied as a whole" if o.get("site") else o["kind"])+f"\nblock {o['id']}, {o['area']/1e4:.1f} ha\n{', '.join(o['textures'])}"] for o in d["open_blocks"]],
                   sites=[dict(at=s["at"], t=f"{s['type']}: copy {NAMES[s['copy']['city']]} at {s['copy']['at'][0]}, {s['copy']['at'][1]}") for s in d["sites"]],
                   routes=[dict(p=flat(x["points"]), w=x["width"], k=x["kind"], t=f"{x['id']}: {x['kind']}, {x['length']} long, {x['width']} wide\nsurface {x['surface'] or 'to choose'} ({x['surface_from']})\nsteepest {x['steepest']}%") for x in d["routes"]], built=standing, works=works,
                   lots=[dict(q=flat(corners(v["front"], v["out"], v["house"])), s=int("service" in v), t=(f"{v['service']}: " if "service" in v else "")+f"{v['name']} ({v['use']})\nfrom {NAMES.get(v['city'], v['city'])} {v['district']}, {v['roof']} high") for v in d["lots"]],
                   things=[[0 if o["kind"] == "lamp" else 1 if o["kind"] in ("tree", "palm", "bush or hedge", "fir or pine", "bed or planter") else 2, o["x"], o["y"]] for o in d["objects"] if o["kind"] != "signal"], signals=[[o["x"], o["y"]] for o in d["objects"] if o["kind"] == "signal"])
        (OUT/f"{d['id']}.js").write_text("window.PLAN="+json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    (OUT/"index.html").write_text(PAGE.replace("__LIST__", json.dumps(names, ensure_ascii=False)), "utf-8")
    print(len(names), "regions;", OUT/"index.html")


def STANDING(kept=[]):
    if not kept:
        types, lines = R.read("meta")["types"], R.shapes()
        for k, s in enumerate(R.read("segments")):
            if s[2] in (0, 3, 4):
                kept.append(dict(width=R.WIDE[R.KIND[types[s[1]]]], points=lines.get(k) or s[11]))
    return kept


if __name__ == "__main__":
    main()
