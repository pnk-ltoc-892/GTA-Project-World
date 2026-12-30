"""Why houses are refused on the blocks of a planned city, counted by reason: why_refused.py <region>-city <block,block,...>

Run it before changing any limit. It only reads and prints."""
import sys, json, pickle, collections, time, inspect
sys.path[:0]=["tools","tools/road-survey","tools/city-survey","tools/city-rules"]
import pe_neighbourhood_plan as N
from pe_settings import settings as saved
from pe_road_cut import ground_parts, joined
region=sys.argv[1]; wanted=[int(v) for v in sys.argv[2].split(",")]
st=saved(N.ROOT,"region_builds")[region]; roads=pickle.loads((N.ROOT/"analysis/regions"/st["area"]/"roads.pickle").read_bytes())
p=N.Planner(region,st,roads,joined(ground_parts(N.ROOT,roads["area"]))); N.remembered(p); p.models=json.loads((N.ROOT/"data/city-survey/models.json").read_text("utf-8"))
C=collections.Counter
class Why:  # wraps the tests to count what refuses
    def __init__(s): s.c=C()
w=Why()
def wrap(name,label):
    f=getattr(p,name)
    def g(*a,**k):
        r=f(*a,**k)
        if r is None or r is False: w.c[label]+=1
        return r
    setattr(p,name,g)
for n,l in (("fronts","front not at a street"),("clear","does not fit the block"),("roomy","too near a neighbour"),("seat","ground not level enough"),("unlike","off our land")): wrap(n,l)
rule_of={n:a for a in st["areas"] for n in a["plots"]}
for n in wanted:
    rule=rule_of[n]; t=time.time(); runs=N.chains(p.plots[n],p.street); lots,places,_=p.cities[rule["city"]]
    good=[k for k,v in lots.items() if N.usable(v,rule,places,p.road)]
    w.c=C(); before=len(p.lots); p.fill(rule,n)
    print(n,rule["name"][28:],"land",round(-N.area(p.plots[n])),"runs",[len(r)*2 for r in runs],"| usable",len(good),"of",sum(v["main"]["district"] in rule["districts"] for v in lots.values()),"spare",sum(len(p.used[k])<rule.get("repeat",2) for k in good),"| stood",len(p.lots)-before,"share",round(p.share(n),2),dict(w.c.most_common()),round(time.time()-t),"s")
